"""Fixed-pose interventions, lane/height and transition checks. No GPU or survey claims."""

import json
import hashlib
import time
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree
import cv2
from roadworld.worlds import read_package
from roadworld.district.geometry import primitives
from roadworld.lidar import VisibleGeometry, LidarConfig, LidarActor, LidarRenderer
from roadworld.lane_graph import LaneGraph
from roadworld.signals import SignalController
from .alignment import drive_xy, drive_offset, divider, position, height, shot, drive_shot
from .source import REV, OUT
from .camera import draw, camera, save


def load(path):
    return json.loads(path.read_bytes())


def driving(world):
    s = np.arange(12.0, 293.001, 0.05)
    xy = drive_xy(s)
    z, _ = world.surface.heights(xy)
    assert np.isfinite(z).all()
    d = drive_offset(s) - divider(s)
    assert np.all(d > 1)
    # Measure against the actual compiled longitudinal dashes, excluding arrows,
    # crossings and stop bars. Inspect the emitted geometry rather than a y constant.
    row = world.district.by_name["models/markings.glb"]
    pts = []
    for part in primitives(world.district.read(row)):
        if part.label != "Paint" or part.material["pbrMetallicRoughness"]["baseColorFactor"][2] < 0.3:
            continue
        quad = part.xyz.reshape(-1, 4, 3)
        lengths = np.linalg.norm(quad[:, 0, :2] - quad[:, 1, :2], axis=1)
        widths = np.linalg.norm(quad[:, 0, :2] - quad[:, 3, :2], axis=1)
        # Longitudinal strokes have nominal widths 0.128 and 0.136 m.
        sel = quad[(lengths > 0.41) & (widths > 0.122) & (widths < 0.141)]
        for u in np.linspace(0, 1, 14):
            pts.extend(sel[:, 0, :2] * (1 - u) + sel[:, 1, :2] * u)
            pts.extend(sel[:, 3, :2] * (1 - u) + sel[:, 2, :2] * u)
    tree = cKDTree(pts)
    dnew = tree.query(xy)[0]
    dold = tree.query(position(s, 1.75))[0]
    # Cross-tile continuity test on the original strips, evaluating only the road slice.
    from .source import arrays

    boundary = []
    for name in ["28_25", "29_25"]:
        v = arrays(name)[0]
        a = v[(abs(v[:, 0] - 1000) < 0.025) & (abs(v[:, 1] + 457.7) < 4)]
        boundary.append(a)
    gap = cKDTree(boundary[1]).query(boundary[0])[0]
    assert len(gap) > 0 and dnew.min() > 1.0
    poses = load(REV / "drive.json")["poses"]
    errors = [
        abs(
            world.surface.height_at(*np.asarray(p["world_from_camera"])[:2, 3])
            + 1.58
            - p["world_from_camera"][2][3]
        )
        for p in poses
    ]
    assert max(errors) < 0.01
    return dict(
        checked_stations=len(s),
        min_to_inferred_divider_m=d.min(),
        min_to_painted_dash_edge_m=dnew.min(),
        closest_station_m=s[dnew.argmin()],
        original_camera_min_to_painted_dash_edge_m=dold.min(),
        camera_height_max_error_m=max(errors),
        max_contact_vs_profile_m=float(abs(z - height(s)).max()),
        seam_vertices=[len(v) for v in boundary],
        seam_nearest_3d_p95_m=float(np.percentile(gap, 95)),
        seam_nearest_3d_max_m=gap.max(),
        seam_scope="PlanD vertices in +/-25 mm X, +/-4 m Y window, not lane ground truth",
    )


def occlusion(world):
    folder = REV / "refined"
    c = load(folder / "forward.json")
    assert c == load(folder / "clear.json")
    z = np.load(folder / "forward.npz")["depth_m"]
    z0 = np.load(folder / "clear.npz")["depth_m"]
    changed = np.isfinite(z) & ((~np.isfinite(z0)) | (z0 - z > 0.002))
    assert changed.sum() > 1000 and not (z > z0 + 0.001).any()
    cv2.imwrite(str(REV / "occlusion-mask.png"), changed.astype("u1") * 255)
    y, x = np.where(changed)
    # Co-located geometry probe on the camera's central pixel convention.
    u, v = np.meshgrid(np.arange(x.min(), x.max() + 1, 5), np.arange(y.min(), y.max() + 1, 5))
    u, v = u.ravel(), v.ravel()
    pose = np.asarray(c["world_from_camera"])
    K = np.asarray(c["K"])
    dirs = (np.column_stack((u + 0.5, v + 0.5, np.ones(len(u)))) @ np.linalg.inv(K).T) @ pose[:3, :3].T
    norms = np.linalg.norm(dirs, axis=1)
    cfg = LidarConfig(
        np.arange(len(u)) / len(u),
        np.zeros(len(u), int),
        np.arctan2(dirs[:, 1], dirs[:, 0]),
        np.arcsin(dirs[:, 2] / norms),
        T_body_sensor=np.eye(4),
        max_range_m=45,
    )
    origin = np.eye(4)
    origin[:3, 3] = pose[:3, 3]
    item = next(b for b in load(REV / "bodies.json") if b["id"] == "taxi")
    a = item["yaw_rad"]
    basis = np.eye(4)
    basis[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    basis[:3, 3] = item["center_m"]
    parts = primitives(world.district.read(world.district.by_name["models/taxi.glb"]))
    tri = np.concatenate([p.xyz[p.indices] for p in parts])
    local = (tri.reshape(-1, 3) - basis[:3, 3]) @ basis[:3, :3]
    taxi = LidarActor(item["id"], local, np.arange(len(local)).reshape(-1, 3), lambda t: basis)
    t = c["seconds"]

    def scan(scene, actors):
        return LidarRenderer(scene, cfg).render(t, t + 0.001, lambda _: origin, actors)

    scene = VisibleGeometry.from_npz(world.package / "visible_surface.npz")
    on, off = scan(scene, [taxi]), scan(scene, [])
    delivered = on
    hit = on.hit_actor_ids == "taxi"
    depths = on.ranges_m / norms
    good = hit & changed[v, u]
    err = np.abs(depths[good] - z[v[good], u[good]])
    assert good.sum() > 100 and np.nanmedian(err) < 0.002 and not (off.hit_actor_ids == "taxi").any()
    np.savez_compressed(
        REV / "occlusion-probe.npz",
        pixel_x=u,
        pixel_y=v,
        actor_hit=hit,
        actor_depth_m=depths,
        rgb_with=z[v, u],
        rgb_without=z0[v, u],
        package_status=delivered.status,
        without_actor=off.status,
    )
    med = np.median(z[changed])
    return dict(
        clock_s=t,
        synthetic_id="taxi",
        occluded_pixels=len(x),
        median_occluder_z_m=float(med),
        finite_revealed_pixels=int(np.isfinite(z0[changed]).sum()),
        median_revealed_z_m=float(np.nanmedian(z0[changed])),
        probed_rays=len(u),
        actor_hits=int(hit.sum()),
        remaining_static_hits=int((off.status == "hit").sum()),
        taxi_after_removal=int((off.hit_actor_ids == "taxi").sum()),
        actor_and_image=int(good.sum()),
        actor_depth_median_error_m=float(np.median(err)),
        actor_depth_p95_error_m=float(np.percentile(err, 95)),
        installed_surface_status=dict(Counter(delivered.status.tolist())),
    )


def optics(world):
    scenario = load(REV / "scenario.json")
    graph = LaneGraph.from_document(scenario["graph"])
    control = SignalController.from_document(scenario["clock"])
    assert set(lateral.signal_group_id for lateral in graph.lanes.values()) == set(control.groups)
    for c in load(REV / "drive.json")["poses"]:
        assert c["signal_states"] == {k: control.state_at(k, c["seconds"]) for k in control.groups}
    c = shot(62, width=960)
    t = time.perf_counter()
    cam = camera(world, c, "taxi")
    first = draw(cam, c)
    cold = time.perf_counter() - t
    save(REV, "green", c, first)
    late = dict(c, seconds=31.0)
    last = draw(cam, late)
    save(REV, "red", late, last)
    delta = np.any(first.rgb != last.rgb, axis=2)
    assert delta.any() and np.array_equal(first.depth_z_m, last.depth_z_m, equal_nan=True)
    cv2.imwrite(str(REV / "lamp-mask.png"), delta.astype("u1") * 255)
    ids = {}
    times = []
    for s in [
        40,
        45,
        50,
        55,
        60,
        65,
        70,
        75,
        80,
        85,
        90,
        95,
        100,
        105,
        110,
        115,
        120,
        125,
        130,
        135,
        140,
        145,
        150,
        155,
        160,
        165,
        170,
        175,
        180,
        185,
        190,
        195,
        200,
        205,
        210,
        215,
        220,
        225,
        230,
        235,
        240,
        245,
        250,
        255,
        260,
        265,
        270,
        275,
        280,
    ]:
        cc = drive_shot(s)
        t = time.perf_counter()
        f = draw(cam, cc)
        times.append(time.perf_counter() - t)
        if s in (40, 65, 85, 100, 120, 135, 155, 175, 220, 245, 265):
            ids[s] = hashlib.sha256(f.rgb.tobytes() + f.depth_z_m.tobytes()).hexdigest()
    for s in reversed(ids):
        f = draw(cam, drive_shot(s))
        assert ids[s] == hashlib.sha256(f.rgb.tobytes() + f.depth_z_m.tobytes()).hexdigest()
    return dict(
        lamps_changed_pixels=int(delta.sum()),
        lamp_depth_unchanged=True,
        before=c["signal_states"],
        after=late["signal_states"],
        poses_with_matching_return_hashes=ids,
        isolated_cpu_draw_s=times,
        cold_s=cold,
        p50_s=np.median(times),
        p95_s=np.percentile(times, 95),
    )


def main():
    world = read_package(OUT / "world", None)
    report = dict(version=world.version)
    for fn in [driving, occlusion, optics]:
        part = fn(world)
        print(fn.__name__, str(part)[:700], flush=True)
        report[fn.__name__] = part
        (REV / "audit.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
