"""Reopen the files with the Blender importer in a clean CPU process, independent of the authoring process."""

from pathlib import Path
import argparse
import time
import numpy as np
import bpy
from .base import D, OUT, STUDY, digest, read, write


def init():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def metrics():
    bpy.context.view_layer.update()
    mesh = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    per_mesh = {o.data.name: len(o.data.polygons) for o in mesh}
    bounds = []
    for o in mesh:
        points = np.array(o.bound_box)
        # Blender skips dependency-graph evaluation of disabled light-phase objects.
        m = np.array(
            o.matrix_basis if o.hide_viewport and not o.parent else o.matrix_world
        )
        v = points @ m[:3, :3].T + m[:3, 3]
        bounds.extend((v.min(0), v.max(0)))
    xyz = np.asarray(bounds)
    assert np.isfinite(xyz).all()
    images = [i for i in bpy.data.images if i.source == "FILE"]
    missing = [i.name for i in images if not i.packed_file]
    if missing:
        raise RuntimeError("External images: " + str(missing[:12]))
    return dict(
        blender=bpy.app.version_string,
        objects=len(mesh),
        meshes=len(per_mesh),
        materials=len(bpy.data.materials),
        images=len(images),
        unpacked=len(missing),
        triangles_distinct=sum(per_mesh.values()),
        triangles_instanced=sum(per_mesh[o.data.name] for o in mesh),
        bounds_m=[xyz.min(0).tolist(), xyz.max(0).tolist()],
    )


def import_glbs(directory):
    root = read(directory / "registration.json")
    result = {}
    for key in ("vehicle", "scene"):
        init()
        start = time.monotonic()
        expect = root[key]
        path = directory / expect["key"]
        assert expect["sha256"] == digest(path)
        with bpy.context.temp_override(scene=bpy.context.scene):
            status = bpy.ops.import_scene.gltf(
                filepath=str(path),
                merge_vertices=False,
                import_pack_images=True,
                loglevel=40,
            )
        if status != {"FINISHED"}:
            raise RuntimeError(status)
        v = metrics()
        v.update(sha256=expect["sha256"], seconds=time.monotonic() - start)
        print(key, v, flush=True)
        assert v["triangles_instanced"] == expect["triangles_instanced"]
        assert v["meshes"] == expect["meshes"]
        if key == "vehicle":
            x, y, z = np.ptp(v["bounds_m"], axis=0)
            assert 4.4 < x < 4.9 and 1.7 < y < 2.2 and 1.5 < z < 1.9
        else:
            assert v["images"] > 120 and v["objects"] > 350
            scene = bpy.context.scene
            models = {o.name: o for o in scene.objects}
            src = read(
                (D if D.exists() else OUT.parent / "hk-pilot/world") / "district.json"
            )
            delta = []
            m = np.asarray(root["city_gltf_to_district"])
            for r in src["instances"]:
                ob = models[r["id"]]
                x, y, z = ob.matrix_world.translation
                w = np.array([x, z, -y, 1])
                err = np.linalg.norm((m @ w)[:3] - r["base_m"])
                delta.append(err)
            v.update(instances=len(delta), max_instance_m=float(max(delta)))
            assert max(delta) < 0.001
        result[key] = v
    write(directory / "blender.json", result)
    init()


def check_project(path):
    init()
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    data = metrics()
    scene = bpy.context.scene
    assert scene.camera is not None and scene.render.engine == "CYCLES"
    assert data["images"] >= 120
    assert data["objects"] > 350
    assert bpy.data.objects.get("models/taxi.glb")
    assert np.allclose(list(scene["origin_m"]), [835500, 815900, 0])
    data.update(
        sha256=digest(path),
        size=path.stat().st_size,
        camera=scene.camera.name,
        eye_m=list(scene.camera.matrix_world.translation),
        lens_mm=scene.camera.data.lens,
        lights=len(bpy.data.lights),
        resolution=[scene.render.resolution_x, scene.render.resolution_y],
        samples=scene.cycles.samples,
    )
    print("project", data, flush=True)
    write(STUDY / "blend.json", data)
    init()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path)
    ap.add_argument("--project", type=Path)
    cli = ap.parse_args()
    if cli.source:
        import_glbs(cli.source)
    if cli.project:
        check_project(cli.project)
