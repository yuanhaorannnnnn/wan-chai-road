"""Reproject immutable calibration into Cycles. The same lens, rig, light and response for both packages."""

import argparse
import json
import math
import time
import numpy as np
import bpy
from mathutils import Matrix, Vector
from roadworld.district.package import Catalogue
from tools.hk_pilot import plates
from .base import A, D, OUT, STOCK, STUDY, read, write, digest

plates.OUT = OUT  # generated images go to a private cache; no writes to A
WORLD_NAME = "kloppenheim_03_puresky_4k.hdr"
SUN = (315.0, 63.0)
FRAMES = (
    "shelter",
    "west",
    "corner",
    "driving",
    "forward",
    "clear",
    "junction",
    "reverse",
    "holdout",
    "seam",
    "east_offset",
    "east",
)
RUN = None


def daylight(scene, cfg):
    direction = getattr(cfg,"direction",None) or SUN
    az, el = np.deg2rad(direction)
    world = bpy.data.worlds.new("港島 / diffuse sky")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    link = world.node_tree.links.new
    bg = nodes.get("Background")
    dome = nodes.new("ShaderNodeTexEnvironment")
    dome.image = bpy.data.images.load(str(STOCK / WORLD_NAME))
    # Align the measured peak with the declared direction. Limit the sun disc in
    # the dome only; a finite analytic source represents the direct component.
    rot = nodes.new("ShaderNodeVectorRotate")
    rot.rotation_type = "EULER_XYZ"
    coord = nodes.new("ShaderNodeTexCoord")
    link(coord.outputs["Generated"], rot.inputs["Vector"])
    rot.inputs["Rotation"].default_value[2] = np.deg2rad(8.965)
    link(rot.outputs[0], dome.inputs[0])
    direct = nodes.new("ShaderNodeVectorMath")
    direct.operation = "MINIMUM"
    direct.inputs[1].default_value = (3.5, 3.7, 3.95)
    link(dome.outputs[0], direct.inputs[0])
    link(direct.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = cfg.sky
    world.cycles.sampling_method = "AUTOMATIC"
    sun = bpy.data.lights.new("日光", "SUN")
    sun.color = getattr(cfg,"solar_rgb",None) or (1.0, 0.906, 0.79)
    sun.energy = cfg.sun
    sun.angle = math.radians(getattr(cfg,"angle",1.82))
    lamp = bpy.data.objects.new("日光", sun)
    lamp.rotation_euler = (
        Vector((-math.cos(az), -math.sin(az), -math.tan(el)))
        .to_track_quat("-Z", "Y")
        .to_euler()
    )
    scene.collection.objects.link(lamp)
    if cfg.haze:
        humid_air(scene, cfg.haze)
    return dict(
        density_per_m=cfg.haze,
        sun_colour=list(sun.color),
        dome=WORLD_NAME,
        dome_sha256=digest(STOCK / WORLD_NAME),
        clip_rgb=[3.5, 3.7, 3.95],
        sun_direction=list(direction),
        sun_power=cfg.sun,
        angle=math.degrees(sun.angle),
        sky_multiplier=cfg.sky,
    )


def humid_air(scene, density):
    """Finite, neutral participating medium around the driving strip. Present in both rigs."""
    m = bpy.data.materials.new("港島 · Marine layer")
    m.use_nodes = True
    nodes = m.node_tree.nodes
    tree = m.node_tree
    nodes.remove(nodes.get("Principled BSDF"))
    vol = nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.77, 0.859, 0.985, 1)
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = 0.46
    tree.links.new(vol.outputs[0], nodes.get("Material Output").inputs["Volume"])
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(919, -496, 52))
    box = bpy.context.object
    box.name = "Wan Chai / air"
    box.scale = (293, 208, 84)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    box.data.materials.append(m)
    box.display_type = "WIRE"
    scene.cycles.volume_bounces = 1


def settings(scene, cfg):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = cfg.device
    prefs.get_devices()
    gpu = []
    for d in prefs.devices:
        d.use = d.type == cfg.device
        if d.use:
            gpu.append(d.name)
    if not gpu:
        raise RuntimeError("device not present")
    scene.cycles.device = "GPU"
    scene.cycles.samples = cfg.samples
    scene.cycles.seed = 329
    scene.cycles.use_animated_seed = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_use_gpu = True
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.use_adaptive_sampling = cfg.samples > 24
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.adaptive_min_samples = 16
    scene.cycles.max_bounces = 9
    scene.cycles.diffuse_bounces = 5
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = 6.0
    scene.cycles.use_light_tree = True
    scene.cycles.use_guiding = False
    scene.render.use_persistent_data = True
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 20
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 20
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = cfg.exposure
    return dict(
        engine="Cycles " + bpy.app.version_string,
        gpu=gpu,
        api=cfg.device,
        seed=329,
        spp=cfg.samples,
        exposure=cfg.exposure,
        agx=scene.view_settings.look,
        denoise="OIDN",
        width=cfg.width,
        adaptive=scene.cycles.use_adaptive_sampling,
        light=daylight(scene, cfg),
    )


def build_mesh(path, parts, mat):
    mesh = bpy.data.meshes.new(path)
    xyz = np.concatenate([p.xyz for p in parts])
    off = np.r_[0, np.cumsum([len(p.xyz) for p in parts])]
    faces = np.concatenate([p.indices + int(a) for a, p in zip(off, parts)]).astype(
        "i4"
    )
    mesh.vertices.add(len(xyz))
    mesh.vertices.foreach_set("co", xyz.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype="i4"))
    for p in parts:
        mesh.materials.append(mat(p))
    mi = np.repeat(np.arange(len(parts), dtype="i4"), [len(p.indices) for p in parts])
    mesh.polygons.foreach_set("material_index", mi)
    mesh.update()
    if any(p.uv is not None for p in parts):
        uv = np.concatenate(
            [
                p.uv if p.uv is not None else np.zeros((len(p.xyz), 2), "f4")
                for p in parts
            ]
        )
        uv[:, 1] = 1 - uv[:, 1]
        mesh.uv_layers.new(name="Meters").data.foreach_set(
            "uv", np.ascontiguousarray(uv[faces].ravel(), "f4")
        )
    if any(p.colors is not None for p in parts):
        linear = np.concatenate(
            [
                p.colors
                if p.colors is not None
                else np.full((len(p.xyz), 4), 255, "u1")
                for p in parts
            ]
        )
        attr = mesh.color_attributes.new("ink", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", linear.astype("f4").ravel() / 255)
    # Use the packed analytic normals as a shading attribute. No smoothing across wall returns.
    if all(p.normal is not None for p in parts) and path.split("/")[0] != "survey":
        normals = np.concatenate([p.normal for p in parts]).astype("f4")
        n = mesh.attributes.new("nrm", "FLOAT_VECTOR", "POINT")
        n.data.foreach_set("vector", normals.ravel())
    return mesh


def assemble(cfg):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    rig = settings(scene, cfg)
    print("RIG", json.dumps(rig), flush=True)
    cam = bpy.data.objects.new("Driver", bpy.data.cameras.new("Driver"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    cam.data.clip_start = 0.07
    cam.data.clip_end = 1500.0
    src = A / "world" if cfg.variant == "A" else D
    if cfg.work and cfg.variant == "D":
        from .cache import preview

        cat = preview()
    else:
        cat = Catalogue(src, read(src / "manifest.json"))
    from .base import place_taxi

    place_taxi(cat, True)
    rig["package_sha256"] = (
        digest(src / "district.json") if not cfg.work else "development"
    )

    def load(row):
        if cfg.variant == "A":
            return plates.convert(cat, row)
        from .pigment import material
        from .transfer import original

        return build_mesh(row["key"], original(cat.read(row)), material)

    families = {}
    groups = {}

    def add(name, shape, group):
        if group not in groups:
            sub = bpy.data.collections.new(group)
            groups[group] = sub
            scene.collection.children.link(sub)
        obj = bpy.data.objects.new(name, shape)
        groups[group].objects.link(obj)
        return obj

    for layer, rows in cat.doc["layers"].items():
        for r in rows:
            key = r["key"]
            if cfg.only and not any(k in key for k in cfg.only.split(",")):
                continue
            ob = add(key, load(r), key.split("/")[0] + " · " + layer)
            ob["source"] = r["key"]

    def family(f):
        if f not in families:
            families[f] = load(cat.doc["trees"][f][0])
        return families[f]

    for inst in cat.doc["instances"]:
        f = inst["family"]
        obj = add(inst["id"], family(f), "instances")
        obj.location = inst["base_m"]
        obj.scale = inst["scale_m"]
        obj.rotation_euler[2] = inst["angle_rad"]
    for phase in ["green", "yellow", "red"]:
        family("mast-" + phase).use_fake_user = True
    if cfg.variant == "D":
        from .pigment import fixtures

        fixtures(scene, cat)
    print(
        "LOADED",
        len(bpy.data.objects),
        len(bpy.data.materials),
        sum(len(m.polygons) for m in bpy.data.meshes),
        flush=True,
    )
    return scene, cam, cat, families, rig


def set_camera(scene, cam, c, width):
    f = width / c["width"] if width else 1.0
    w, h = round(c["width"] * f), round(c["height"] * f)
    k = np.array(c["K"], float)
    k[:2] *= f
    pose = np.array(c["world_from_camera"], float)
    pose[:3, 1:3] *= -1
    cam.matrix_world = Matrix(pose)
    cam.data.lens = 36 * k[0, 0] / w
    cam.data.shift_x = 0.5 - k[0, 2] / w
    cam.data.shift_y = (k[1, 2] - h / 2) / w
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    bpy.context.view_layer.update()
    proj = np.array(
        cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=w, y=h)
    )
    test = np.array(
        [
            (x * d, y * d, d, 1.0)
            for x in [-0.58, 0.12, 0.52]
            for y in [-0.23, 0.28]
            for d in [1.5, 8.0, 48.0]
        ]
    )
    world = test @ np.array(c["world_from_camera"]).T
    view = world @ np.linalg.inv(np.array(cam.matrix_world)).T
    uv = view @ proj.T
    pix = (uv[:, :2] / uv[:, 3:] * [0.5, -0.5] + 0.5) * [w, h]
    truth = test[:, :3] @ k.T
    err = np.linalg.norm(truth[:, :2] / truth[:, 2:] - pix, axis=1).max()
    if err > 0.25:
        raise RuntimeError(f"projection error {err}")
    return dict(
        width=w,
        height=h,
        K=k.tolist(),
        world_from_camera=c["world_from_camera"],
        max_projection_error_px=float(err),
    )


def jobs(cfg):
    drive = read(A / "review/drive.json")["poses"]
    for name in cfg.names or FRAMES:
        if name.startswith("drive:"):
            for i in range(*map(int, name.split(":")[1:])):
                yield f"{i:04}", drive[i], False
        elif name.isdigit():
            yield f"{int(name):04}", drive[int(name)], False
        elif (A / "review/refined" / f"{name}.json").is_file():
            yield name, read(A / "review/refined" / f"{name}.json"), name != "clear"
        else:
            c = read(STUDY / "poses" / f"{name}.json")
            yield name, c, c["taxi"]


def main(args=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("variant", choices=["A", "D"])
    parser.add_argument("names", nargs="*")
    parser.add_argument("--work", action="store_true")
    parser.add_argument("--only")
    parser.add_argument("--tag", default="test")
    parser.add_argument("--pack", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--width", type=int)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--sky", type=float, default=4.62)
    parser.add_argument("--sun", type=float, default=6.75)
    parser.add_argument("--haze", type=float, default=0.00069)
    parser.add_argument("--exposure", type=float, default=0.81)
    parser.add_argument("--device", default="OPTIX")
    parser.add_argument("--direction",nargs=2,type=float)
    parser.add_argument("--angle",type=float,default=1.82)
    parser.add_argument("--solar-rgb",nargs=3,type=float)
    cfg = parser.parse_intermixed_args(args)
    folder = (
        OUT / "scratch" / cfg.tag / cfg.variant
        if cfg.work or cfg.tag.startswith("test")
        else OUT / "outputs" / cfg.tag / cfg.variant
    )
    folder.mkdir(parents=True, exist_ok=True)
    scene, cam, cat, families, rig = assemble(cfg)
    write(folder / "rig.json", rig)
    for i, (name, c, taxi) in enumerate(jobs(cfg)):
        filepath = folder / (name + ".png")
        if cfg.resume and filepath.exists() and filepath.with_suffix(".json").exists():
            continue
        t = time.monotonic()
        for inst in cat.doc["instances"]:
            if inst.get("signal_group_id"):
                family = "mast-" + c["signal_states"][inst["signal_group_id"]]
                bpy.data.objects[inst["id"]].data = families[family]
        vehicle = bpy.data.objects.get("models/taxi.glb")
        if vehicle:
            vehicle.hide_viewport = vehicle.hide_render = not taxi
        calibration = set_camera(scene, cam, c, cfg.width)
        scene.render.filepath = str(filepath)
        if i == 0 and cfg.pack:
            scene["units"] = "Roadworld metres · HK1980 grid translated by scene origin"
            scene["epsg"] = 2326
            scene["origin_m"] = cat.doc["origin"]
            scene.render.filepath = "//renders/wan-chai.png"
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.file.pack_all()
            bpy.ops.wm.save_as_mainfile(
                filepath=str(OUT / cfg.variant / "WanChai.blend"), compress=True
            )
            scene.render.filepath = str(filepath)
        bpy.ops.render.render(write_still=True)
        write(
            filepath.with_suffix(".json"),
            dict(
                s_m=c["s_m"],
                seconds=c["seconds"],
                taxi_present=taxi,
                signals=c["signal_states"],
                **calibration,
                sha256=digest(filepath),
                elapsed=time.monotonic() - t,
            ),
        )
        print(
            "FRAME",
            name,
            round(c["s_m"], 2),
            round(calibration["max_projection_error_px"], 4),
            round(time.monotonic() - t, 2),
            flush=True,
        )
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    main()
