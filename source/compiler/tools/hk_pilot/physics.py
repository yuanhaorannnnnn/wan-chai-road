"""Replay the exact support mesh through native Vehicle2. No images, no sockets."""

import os
import math
import json
import sys
import numpy as np
from scipy.spatial import cKDTree
from .source import MAIN, REV, OUT
from .alignment import drive_xy, height
from roadworld.physics import PhysXVehicle, library_path
from roadworld.scene import file_sha256, RoadSurface

os.environ.setdefault(
    "ROADWORLD_PHYSX_LIB", str(MAIN / ".deps/roadworld-physx-build/libroadworld_physx.so")
)


def run(root, folder, blocked=False):
    with np.load(root / "contact_mesh.npz") as a:
        v, f = a["vertices"], a["triangles"]
    surf = RoadSurface(root / "coverage.npz")
    ids = []
    obs = []
    for item in json.loads((REV / "bodies.json").read_bytes()):
        if not blocked and item["id"] == "taxi":
            continue
        ids.append(item["id"])
        obs.append((item["center_m"], np.array(item["size_m"]) / 2, item["yaw_rad"]))
    ss = np.arange(12.0, 293.001, 0.05)
    route = drive_xy(ss)
    tree = cKDTree(route)
    xy = route[0]
    yaw = math.atan2(*(route[10] - xy)[::-1])
    data = []
    hits = []
    z = surf.height_at(*xy)
    with PhysXVehicle(v, f, spawn=[*xy, z + 0.54], yaw=yaw, obstacles=obs, compound=False) as car:
        state = car.state()
        for tick in range(5600):
            pos = np.array(state["position"][:2])
            distance, i = tree.query(pos)
            vel = state["bus"]["longitudinal_speed_mps"]
            a = state["yaw"]
            rear = pos - 1.38 * np.array([math.cos(a), math.sin(a)])
            aim = route[min(len(ss) - 1, i + int(94 + max(vel, 0) * 4))]
            delta = aim - rear
            lat = delta @ [-math.sin(a), math.cos(a)]
            steer = np.clip(2.81 * 2 * lat / max(delta @ delta, 0.01) / 0.52, -0.86, 0.86)
            speed = min(8.0, np.sqrt(max(0.2, 3.7 * (293 - ss[i]))))
            grade = np.clip(height(ss[i], 1), -0.12, 0.12)
            cmd = (speed - vel) * 0.44 + grade * 1.5 + 0.06
            state = car.step(
                throttle=float(np.clip(cmd, 0, 0.67)),
                brake=float(np.clip(-cmd * 0.59, 0, 0.8)),
                steer=float(steer),
            )
            contacts = sum(w["contact"] for w in state["wheels"])
            row = [state["time"], ss[i], *state["position"], state["yaw"], vel, contacts, distance, steer]
            data.append(row)
            for contact in state["chassis_contacts"]:
                k = contact["obstacle_index"]
                hits.append(
                    dict(s=ss[i], t=state["time"], id=ids[k] if k is not None else "road", **contact)
                )
            if hits or ss[i] > 292.5 or distance > 3:
                break
    tag = "obstructed" if blocked else "clear"
    np.savetxt(
        folder / f"vehicle-{tag}.csv",
        data,
        fmt="%.6f",
        delimiter=",",
        header="time_s,s_before_step,x,y,z,yaw_rad,speed_before_step_mps,wheel_contacts,tracking_error_m,steer",
    )
    a = np.array(data)
    return dict(
        name=tag,
        steps=len(a),
        station_end_m=a[-1, 1],
        path_error_max_m=a[:, 8].max(),
        steps_with_4_wheel_contacts=int((a[:, 7] == 4).sum()),
        min_contacts_after_settle=int(a[50:, 7].min()),
        stalled=bool(a[-1, 1] < 292.5 and not hits),
        hits=hits[:3],
    )


if __name__ == "__main__":
    root, folder = [OUT / v for v in sys.argv[1:3]]
    doc = dict(
        backend=str(library_path()),
        sha256=file_sha256(library_path()),
        mesh=file_sha256(root / "contact_mesh.npz"),
        bodies=file_sha256(REV / "bodies.json"),
        note="100 Hz Vehicle2, pilot box proxies. No reactive traffic, signal braking, or GPU.",
        runs=[run(root, folder, b) for b in (False, True)],
    )
    (folder / "physics.json").write_text(json.dumps(doc, indent=2))
    print(doc)
