"""Use the real Roadworld GPU task camera, including its native GLB streaming and LOD path."""

import os
import time
from pathlib import Path
from copy import deepcopy
import argparse
import numpy as np
from PIL import Image
from roadworld.gpu import driver
from roadworld.gpu.camera import Camera as Runtime
from roadworld.signals import SignalController
from roadworld.district.camera import Camera as Source
from roadworld.worlds import read_package
from tools.hk_pilot.lights import expose
from .base import A, H, D, CACHE, OUT, digest, write
from .probe import views, write_rays
from .cache import Preview

if not driver.BINARY.exists():
    candidate = (
        Path(os.environ.get("HK_MAIN", H.parent.parent))
        / ".deps/roadworld-vision"
        / driver.BINARY.name
    )
    if candidate.exists():
        # driver.load still enforces the embedded source digest before opening any device.
        driver.BINARY = candidate


def factory(variant, work, c, visible, limit):
    if work:
        from .transfer import Installed

        cat = Installed() if os.environ.get("HK_TRANSFER") else Preview(True)
        from .package import graphics

        cat = graphics(cat)
    else:
        import copy

        cat = copy.copy(
            read_package(A / "world" if variant == "A" else D, None).district
        )
        cat.doc = deepcopy(cat.doc)
    from .base import place_taxi

    place_taxi(cat, visible)
    lighting = None
    if visible and variant == "D" and not work:
        from .parked import apply

        lighting = apply(cat)
    config = dict(c, ego_from_camera=np.eye(4))
    source = Source(cat, config, task=True)
    control = SignalController.from_document(
        cat.doc["experiment"]["pilot_signals"]["clock"]
    )
    cam = Runtime("district", source, config, {})
    cam.parked_lighting = lighting
    if limit:
        cam.scene.budget = int(limit) * 1024**2
    return cam, control


def run(args):
    folder = (CACHE if args.work else OUT / "outputs") / args.tag / args.variant
    folder.mkdir(exist_ok=True, parents=True)
    cam = None
    active_key = None
    report = []
    for name, c, taxi in views():
        if name not in args.names and (not args.drive or not name.isdigit()):
            continue
        key = c["width"], c["height"], taxi
        pose = np.array(c["world_from_camera"])
        prepare_s = 0.0
        if key != active_key:
            import gc

            cam = None
            gc.collect()
            t = time.monotonic()
            cam, control = factory(args.variant, args.work, c, taxi, args.budget)
            print(
                "DEVICE",
                cam.status["gpu"],
                cam.status["backend"],
                "K",
                key,
                "budget",
                cam.scene.budget,
                flush=True,
            )
            cam.prepare(np.eye(4), pose)
            print(
                "CACHE",
                cam.scene.bytes,
                "MiB",
                round(cam.scene.bytes / 1048576, 1),
                flush=True,
            )
            active_key = key
            prepare_s = time.monotonic() - t
        # Changing focal length does not require a second copy of the whole city on the GPU.
        # The source owns the culling frustum; the task camera owns the projection matrix.
        cam.source.K = np.asarray(c["K"], dtype=np.float64)
        cam.K = cam.source.K.copy()
        state = expose(cam.source.instances, control, c["seconds"])
        assert state == c["signal_states"], (state, c["signal_states"])
        before = cam.scene.misses
        t = time.monotonic()
        f = cam.draw(np.eye(4), c["seconds"], world_from_camera=pose)
        dt = time.monotonic() - t
        finite = np.isfinite(f.depth_z_m)
        assert f.rgb.shape[:2] == (c["height"], c["width"])
        image = folder / (name + ".png")
        if not args.benchmark:
            Image.fromarray(f.rgb).save(image, compress_level=2)
            if args.depth or not name.isdigit():
                write_rays(
                    image.with_suffix(".npz"), depth_z_m=f.depth_z_m, alpha=f.alpha
                )
        v = dict(
            name=name,
            asset=args.variant,
            taxi=taxi,
            parked_light_sha256=cam.parked_lighting,
            K=c["K"],
            world_from_camera=c["world_from_camera"],
            width=c["width"],
            height=c["height"],
            s_m=c["s_m"],
            seconds=c["seconds"],
            signals=state,
            render_readback_ms=round(dt * 1000, 3),
            prepare_s=round(prepare_s, 3),
            valid=int(finite.sum()),
            lower_invalid=int((~finite[int(len(finite) * 0.75) :]).sum()),
            gpu_resident_bytes=cam.scene.bytes,
            cache_misses=cam.scene.misses - before,
            sha256=digest(image) if not args.benchmark else None,
        )
        report.append(v)
        if not name.isdigit() or int(name) % 25 == 0:
            print(
                "NATIVE",
                name,
                int(dt * 1000),
                "ms",
                v["lower_invalid"],
                "holes",
                v["cache_misses"],
                "misses",
                flush=True,
            )
    if not report:
        raise ValueError("no input views")
    write(
        folder / "capture.json",
        dict(
            info=cam.status,
            only_timings=args.benchmark,
            source_sha256=None
            if args.work
            else digest((A / "world" if args.variant == "A" else D) / "district.json"),
            scene_cache_budget=cam.scene.budget,
            method="native district GPU diagnostic RGB, camera-z and support alpha; includes readback but not file I/O, no drive controller.",
            frames=report,
        ),
    )
    print(
        "DONE",
        len(report),
        "max lower invalid",
        max(r["lower_invalid"] for r in report),
        "median",
        np.median([r["render_readback_ms"] for r in report]),
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("variant", choices=["A", "D"])
    p.add_argument("names", nargs="*")
    p.add_argument("--tag", default="native")
    p.add_argument("--work", action="store_true")
    p.add_argument("--budget", type=int)
    p.add_argument("--depth", action="store_true")
    p.add_argument("--drive", action="store_true")
    p.add_argument("--benchmark", action="store_true")
    run(p.parse_intermixed_args())
