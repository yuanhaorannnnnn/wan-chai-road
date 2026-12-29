"""Matched Cycles CPU plates from the district GLBs, with linked reusable props."""

from pathlib import Path
import json
import sys
import math
import hashlib
import numpy as np
import bpy
from mathutils import Matrix, Vector
from roadworld.district.package import Catalogue
from roadworld.district.geometry import primitives
import os

OUT = Path(__file__).resolve().parents[2] / ".artifacts/hk-pilot"
if os.environ.get("HK_RUN"):
    label = os.environ["HK_RUN"]
    if not label.replace("-", "").isalnum():
        raise ValueError("expected a fresh, alphanumeric rebuild name")
    OUT = OUT / "runs" / label
MATS = {}


def material(p):
    raw = p.material["pbrMetallicRoughness"]
    name = p.label
    digest = hashlib.sha256(p.photo).hexdigest() if p.photo else ""
    key = name, str(raw), digest
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(name)
    MATS[key] = m
    m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    shader = nodes.get("Principled BSDF").inputs
    rgba = raw["baseColorFactor"]
    shader["Base Color"].default_value = rgba
    shader["Roughness"].default_value = raw["roughnessFactor"]
    shader["Metallic"].default_value = raw["metallicFactor"]
    if p.photo:
        file = OUT / "scratch" / (digest + ".jpg")
        if not file.exists():
            file.write_bytes(p.photo)
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(file))
        link(tex.outputs["Color"], shader["Base Color"])
        link(tex.outputs["Color"], shader["Emission Color"])
        shader["Emission Strength"].default_value = 0.22 if name == "PlanD" else 0.48
    elif name == "Glass":
        shader["IOR"].default_value = 1.5
        shader["Roughness"].default_value = 0.065
        shader["Metallic"].default_value = 0.38
        shader["Transmission Weight"].default_value = 0.16
    elif name == "Lit":
        shader["Emission Color"].default_value = rgba
        shader["Emission Strength"].default_value = 2.25
    elif name in ["Masonry", "Sidewalk", "Curb", "Asphalt", "Paint", "Iron", "Trim"]:
        coord = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 6 if name == "Asphalt" else 2
        noise.inputs["Detail"].default_value = 7
        link(coord, noise.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        rgb = np.array(rgba[:3]) if name != "Asphalt" else np.array([0.078, 0.084, 0.089])
        ramp.color_ramp.elements[0].position = 0.24
        ramp.color_ramp.elements[0].color = (*rgb * 0.48, 1.0)
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (*rgb * 1.34, 1.0)
        link(noise.outputs[0], ramp.inputs[0])
        link(ramp.outputs[0], shader["Base Color"])
        bump = nodes.new("ShaderNodeBump")
        grain = nodes.new("ShaderNodeTexNoise")
        grain.inputs["Scale"].default_value = 135
        grain.inputs["Detail"].default_value = 3
        link(coord, grain.inputs["Vector"])
        link(grain.outputs[0], bump.inputs["Height"])
        bump.inputs["Distance"].default_value = 0.002 if name in ("Paint", "Asphalt") else 0.0007
        bump.inputs["Strength"].default_value = 0.42
        link(bump.outputs[0], shader["Normal"])
    return m


def convert(cat, row):
    parts = primitives(cat.read(row))
    mesh = bpy.data.meshes.new(row["key"])
    xyz = np.concatenate([p.xyz for p in parts])
    off = np.r_[0, np.cumsum([len(p.xyz) for p in parts])]
    faces = np.concatenate([p.indices + int(a) for a, p in zip(off, parts)]).astype("i4")
    mesh.vertices.add(len(xyz))
    mesh.vertices.foreach_set("co", xyz.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype="i4"))
    for p in parts:
        mesh.materials.append(material(p))
    mesh.polygons.foreach_set(
        "material_index", np.repeat(np.arange(len(parts), dtype="i4"), [len(p.indices) for p in parts])
    )
    mesh.update()
    if any(p.uv is not None for p in parts):
        uv = np.concatenate([p.uv if p.uv is not None else np.zeros((len(p.xyz), 2), "f4") for p in parts])
        uv[:, 1] = 1 - uv[:, 1]
        mesh.uv_layers.new().data.foreach_set("uv", uv[faces].ravel())
    return mesh


def setup(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(sys.argv[3])
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.sample_clamp_indirect = 5
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.65
    world = bpy.data.worlds.new("Daylight")
    world.use_nodes = True
    nodes = world.node_tree.nodes
    bg = nodes.get("Background")
    bg.inputs[0].default_value = (0.66, 0.81, 1.0, 1)
    bg.inputs[1].default_value = 2.1
    scene.world = world
    cat = Catalogue(root, json.loads((root / "manifest.json").read_bytes()))
    sun = bpy.data.lights.new("Day", "SUN")
    sun.energy = 4.2
    sun.angle = 0.125
    lamp = bpy.data.objects.new("Day", sun)
    scene.collection.objects.link(lamp)
    az = math.radians(cat.doc["light"]["azimuth_from_east_deg"])
    el = math.radians(cat.doc["light"]["altitude_deg"])
    lamp.rotation_euler = (
        Vector((-math.cos(az), -math.sin(az), -math.tan(el))).to_track_quat("-Z", "Y").to_euler()
    )
    cam = bpy.data.objects.new("Driver", bpy.data.cameras.new("Driver"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    cam.data.clip_start = 0.109
    meshes = {}
    for rows in cat.doc["layers"].values():
        for r in rows:
            obj = bpy.data.objects.new(r["key"], convert(cat, r))
            scene.collection.objects.link(obj)
    for inst in cat.doc["instances"]:
        fam = inst["family"]
        if fam not in meshes:
            meshes[fam] = convert(cat, cat.doc["trees"][fam][0])
        obj = bpy.data.objects.new(inst["id"], meshes[fam])
        scene.collection.objects.link(obj)
        obj.location = inst["base_m"]
        obj.scale = inst["scale_m"]
        obj.rotation_euler[2] = inst["angle_rad"]
    return scene, cam, cat, meshes


def render():
    scene, cam, cat, meshes = setup(OUT / sys.argv[1])
    folder = OUT / sys.argv[2]
    proof_file = folder / "cycles.json"
    proof = json.loads(proof_file.read_bytes()) if proof_file.exists() else {}
    for name in sys.argv[4:]:
        c = json.loads((folder / f"{name}.json").read_text())
        for inst in cat.doc["instances"]:
            if inst.get("signal_group_id"):
                fam = "mast-" + c["signal_states"][inst["signal_group_id"]]
                if fam not in meshes:
                    meshes[fam] = convert(cat, cat.doc["trees"][fam][0])
                bpy.data.objects[inst["id"]].data = meshes[fam]
        bpy.data.objects["models/taxi.glb"].hide_render = name == "clear"
        pose = np.array(c["world_from_camera"])
        pose[:3, 1:3] *= -1
        cam.matrix_world = Matrix(pose)
        cam.data.lens = 36 * c["K"][0][0] / c["width"]
        scene.render.resolution_x = c["width"]
        scene.render.resolution_y = c["height"]
        scene.render.filepath = str(folder / f"cycles-{name}.png")
        bpy.context.view_layer.update()
        # Reproject independent off-axis fiducials using Blender's evaluated matrices.
        projection = np.array(
            cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=c["width"], y=c["height"])
        )
        test = np.array(
            [
                [x * d, y * d, d, 1]
                for x in [-0.6, 0.05, 0.56]
                for y in [-0.3, 0.24]
                for d in [2.0, 8.0, 40.0]
            ]
        )
        world = test @ np.array(c["world_from_camera"]).T
        clip = world @ np.linalg.inv(np.array(cam.matrix_world)).T @ projection.T
        xy = (clip[:, :2] / clip[:, 3, None] * [0.5, -0.5] + 0.5) * [c["width"], c["height"]]
        exact = test[:, :3] @ np.array(c["K"]).T
        err = float(abs(xy - exact[:, :2] / exact[:, 2, None]).max())
        assert err < 0.1, err
        proof[name] = dict(
            points=len(test),
            max_error_px=err,
            camera=np.array(cam.matrix_world).tolist(),
            samples=scene.cycles.samples,
        )
        bpy.ops.render.render(write_still=True)
        (folder / "cycles.json").write_text(json.dumps(proof, indent=2))


if __name__ == "__main__":
    render()
