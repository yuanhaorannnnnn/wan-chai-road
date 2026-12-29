"""Bake camera-independent diffuse light at the asset vertices. No screen projection and no direct sun bake."""

import argparse
import time
from pathlib import Path
import numpy as np
import bpy
from .studio import assemble
from .base import STUDY, CACHE, write

FIELD = CACHE / "radiance"


def bake(cfg, keys):
    scene, cam, cat, families, rig = assemble(cfg)
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.diffuse_bounces = 3
    scene.cycles.max_bounces = 6
    for ob in scene.objects:
        if ob.type == "LIGHT" and ob.data.type == "SUN":
            ob.data.energy = 0.0
        if ob.name == "models/taxi.glb":
            ob.hide_render = True
    objects = [
        ob
        for ob in scene.objects
        if ob.type == "MESH" and ob.name.startswith(tuple(keys))
    ]
    objects = sorted(objects, key=lambda ob: ob.name)
    if not objects:
        raise ValueError("nothing to bake")
    bpy.ops.object.select_all(action="DESELECT")
    index = {}
    begin = 0
    for ob in objects:
        ob.select_set(True)
        v = ob.data.vertices
        a = ob.data.attributes.new("origin_id", "INT", "POINT")
        a.data.foreach_set("value", np.arange(begin, begin + len(v), dtype="i4"))
        index[ob.name] = (begin, begin + len(v))
        begin += len(v)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    mesh = ob.data
    a = mesh.color_attributes.new("Bounce", "FLOAT_COLOR", "POINT")
    mesh.color_attributes.active_color = a
    mesh.color_attributes.render_color_index = mesh.color_attributes.find("Bounce")
    scene.render.bake.target = "VERTEX_COLORS"
    print(
        "BAKE",
        keys,
        len(index),
        len(mesh.vertices),
        len(mesh.polygons),
        mesh.color_attributes.active_color.name,
        flush=True,
    )
    start = start_bake = time.monotonic()
    op = bpy.ops.object.bake(
        type="DIFFUSE",
        pass_filter={"DIRECT", "INDIRECT"},
        use_clear=True,
        target="VERTEX_COLORS",
    )
    pixels = np.empty((len(mesh.vertices), 4), "f4")
    mesh.color_attributes["Bounce"].data.foreach_get("color", pixels.ravel())
    order = np.zeros(len(mesh.vertices), "i4")
    mesh.attributes["origin_id"].data.foreach_get("value", order)
    assert np.array_equal(np.sort(order), np.arange(len(order))), (
        len(order),
        order.min(),
        order.max(),
    )
    light = np.empty_like(pixels[:, :3])
    light[order] = pixels[:, :3]
    print(
        "DONE", op, len(mesh.vertices), "elapsed", time.monotonic() - start, flush=True
    )
    print(
        np.round(
            np.percentile(light, [0, 5, 25, 50, 75, 95, 98, 99.9, 100], axis=0), 4
        ),
        flush=True,
    )
    for key, (start, stop) in index.items():
        dst = FIELD / (key + ".npy")
        rgb = light[start:stop].clip(0.0, 20)
        assert np.isfinite(rgb).all()
        dst.parent.mkdir(exist_ok=True, parents=True)
        np.save(dst, rgb.astype("f2"))
    # Record the actual neutral digests, including any casters outside the bake selection.
    from .base import digest

    signatures = {
        r["key"]: r["sha256"] for group, rows in cat.groups.items() for layer, r in rows
    }
    inputs = {
        k.name: digest(k)
        for k in (
            Path(__file__).parent / "pigment.py",
            Path(__file__).parent / "studio.py",
            Path(__file__).parent / "bounce.py",
            STUDY / "shop-lamps.json",
        )
    }
    write(
        STUDY / "radiance.json",
        dict(
            scene_parts=signatures,
            inputs=inputs,
            baked={k: digest(FIELD / (k + ".npy")) for k in index},
            vertices=begin,
            triangles=len(mesh.polygons),
            seconds=time.monotonic() - start_bake,
            samples=cfg.samples,
            rig=rig,
            components="diffuse indirect plus sky and local sources. Direct sun, fog and optional red taxi excluded. Stationary service vehicles present. No view or image projection.",
        ),
    )
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="+")
    ap.add_argument("--samples", type=int, default=32)
    cfg = ap.parse_args()
    cfg.variant = "D"
    cfg.work = True
    cfg.only = None
    cfg.exposure = 0.81
    cfg.sky = 4.62
    cfg.haze = 0.0
    cfg.sun = 0.0
    cfg.width = 0
    cfg.device = "OPTIX"
    bake(cfg, cfg.keys)
