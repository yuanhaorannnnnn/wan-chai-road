"""Direct district CPU camera, including same-pose intervention without reprojecting images."""

import copy
import json
import sys
import time
import numpy as np
from roadworld.district.camera import Camera
from roadworld.worlds import read_package
from .source import OUT, REV
from .alignment import shot, drive_shot
from .lights import expose, SignalController


def views(width=1280):
    return dict(
        forward=shot(132, width=width),
        driving=drive_shot(119, width=width),
        shelter=shot(14, 28, 0.4, width=width),
        junction=shot(148, -50, width=width),
        east_offset=shot(253, -24, -0.45, width=width),
        holdout=shot(216, 37, 0.7, width=width),
        west=shot(62, width=width),
        seam=shot(242, width=width),
        reverse=shot(183, 179, width=width),
        corner=shot(79, -13, width=width),
        east=shot(284, width=width),
    )


def camera(world, c, removed=None):
    cat = copy.copy(world.district)
    cat.doc = copy.deepcopy(cat.doc)
    if removed is not None:
        cat.doc["layers"]["obstruction"] = [
            r for r in cat.doc["layers"]["obstruction"] if r["key"] != f"models/{removed}.glb"
        ]
    cam = Camera(cat, dict(c, ego_from_camera=np.eye(4)), budget=2300 * 1024**2)
    cam.controller = SignalController.from_document(cat.doc["experiment"]["pilot_signals"]["clock"])
    return cam


def draw(cam, c):
    c["signal_states"] = expose(cam.instances, cam.controller, c["seconds"])
    return cam.draw(np.eye(4), c["seconds"], world_from_camera=np.array(c["world_from_camera"]))


def save(folder, name, c, frame):
    (folder / f"{name}.jpg").write_bytes(frame.jpeg(96))
    np.savez_compressed(folder / f"{name}.npz", depth_m=frame.depth_z_m, alpha=frame.alpha)
    (folder / f"{name}.json").write_text(json.dumps(c, indent=2))


def render(root, folder, width=1280):
    folder.mkdir(exist_ok=True)
    world = read_package(root, None)
    shots = views(width)
    cam = camera(world, shots["forward"])
    for name, c in shots.items():
        t = time.perf_counter()
        f = draw(cam, c)
        print(name, round(time.perf_counter() - t, 3), cam.misses, flush=True)
        save(folder, name, c, f)
    c = shot(132, width=960)
    assert np.allclose(
        c["world_from_camera"], json.loads((REV / "first-drive.json").read_text())["world_from_camera"]
    )
    save(folder, "matched", c, draw(camera(world, c), c))
    c = shots["forward"]
    save(folder, "clear", c, draw(camera(world, c, "taxi"), c))


if __name__ == "__main__":
    render(OUT / sys.argv[1], OUT / sys.argv[2], int(sys.argv[3]))
