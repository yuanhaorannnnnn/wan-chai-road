"""Use Roadworld itself for both a registered actor test and time-sampled native LiDAR."""

from collections import Counter
import argparse
import numpy as np
from roadworld.beam_motion import BeamMotion
from roadworld.lidar import LidarActor, LidarConfig, LidarRenderer, VisibleGeometry
from roadworld.district.geometry import primitives
from roadworld.district.package import Catalogue
from .base import A, D, OUT, STUDY, read, write, digest


def vehicle(cat):
    item = next(b for b in read(A / "review/bodies.json") if b["id"] == "taxi")
    angle = item["yaw_rad"]
    pose = np.eye(4)
    u, v = np.cos(angle), np.sin(angle)
    pose[:2, :2] = [[u, -v], [v, u]]
    pose[:3, 3] = item["center_m"]
    parts = primitives(cat.read(cat.by_name["models/taxi.glb"]))
    points = np.concatenate([p.xyz[p.indices].reshape(-1, 3) for p in parts])
    triangles = np.arange(len(points)).reshape(-1, 3)
    kinds = dict(
        Taxi=0,
        Enamel=0,
        Glass=1,
        Glaze=1,
        Lens=3,
        Lit=3,
        Reflector=4,
        Steel=6,
        Chrome=6,
        Alloy=6,
        Copper=6,
        Iron=6,
        Tyre=7,
    )
    material = np.concatenate(
        [np.full(len(p.indices), kinds.get(p.label, 2), "u1") for p in parts]
    )
    local = (points - pose[:3, 3]) @ pose[:3, :3]
    return LidarActor("taxi", local, triangles, lambda t: pose, material_kinds=material)


def co_locate(scene, cat, folder, variant):
    root = OUT / "outputs" / "geometry" / variant
    c = read(root / "forward.json")["camera"]
    assert c == read(root / "clear.json")["camera"]
    with np.load(root / "forward.npz") as v:
        z = v["depth_z_m"]
        taxi = v["class_id"] == 16
    with np.load(root / "clear.npz") as v:
        z0 = v["depth_z_m"]
        assert not (v["class_id"] == 16).any()
    changed = (z < z0 - 0.002) & np.isfinite(z)
    assert (z <= z0 + 0.0001).all() and np.array_equal(taxi, changed)
    y, x = np.where(changed)
    # The exact same integer lattice for both variations (not different vehicle bounding boxes).
    xx, yy = np.meshgrid(np.arange(0, c["width"], 5), np.arange(0, c["height"], 5))
    xx, yy = xx.ravel(), yy.ravel()
    p = np.asarray(c["world_from_camera"])
    k = np.asarray(c["K"])
    directions = (
        np.stack([xx + 0.5, yy + 0.5, np.ones(len(xx))], -1) @ np.linalg.inv(k).T
    ) @ p[:3, :3].T
    length = np.linalg.norm(directions, axis=1)
    cfg = LidarConfig(
        np.arange(len(xx)) / len(xx),
        np.zeros(len(xx), "i4"),
        np.arctan2(directions[:, 1], directions[:, 0]),
        np.arcsin(directions[:, 2] / length),
        T_body_sensor=np.eye(4),
        max_range_m=45.0,
    )
    source = np.eye(4)
    source[:3, 3] = p[:3, 3]
    # Constant pose; no simulated movement over the exposure interval.
    t = float(c["seconds"])
    sensor = LidarRenderer(scene, cfg)
    actor = vehicle(cat)
    off = sensor.render(t, t + 0.001, lambda _: source)
    on = sensor.render(t, t + 0.001, lambda _: source, [actor])
    actor_hit = on.hit_actor_ids == "taxi"
    assert not (off.hit_actor_ids == "taxi").any()
    aligned = actor_hit & changed[yy, xx]
    err = np.abs(on.ranges_m[aligned] / length[aligned] - z[yy[aligned], xx[aligned]])
    # Only the dynamic mesh is shared exactly. Background samples are disc approximations.
    assert len(err) > 500 and np.median(err) < 0.002
    assert np.allclose(
        on.ranges_m[~actor_hit], off.ranges_m[~actor_hit], equal_nan=True
    )
    np.savez_compressed(
        folder / "co_located.npz",
        x=xx,
        y=yy,
        actor_hit=actor_hit,
        ranges_with_m=on.ranges_m,
        ranges_without_m=off.ranges_m,
        status_with=on.status,
        status_without=off.status,
        depth_m=z[yy, xx],
        depth_clear_m=z0[yy, xx],
        instance_reference=taxi[yy, xx],
        cosine=1.0 / length,
    )
    result = dict(
        station=c["s_m"],
        seconds=t,
        pixels_with_taxi=int(len(x)),
        box_xyxy=[int(x.min()), int(y.min()), int(x.max()), int(y.max())],
        revealed_finite_pixels=int(np.isfinite(z0[taxi]).sum()),
        median_front_m=float(np.median(z[taxi])),
        median_revealed_m=float(np.median(z0[taxi & np.isfinite(z0)])),
        probed=len(xx),
        geometry_hits=int(changed[yy, xx].sum()),
        lidar_hits=int(actor_hit.sum()),
        both=len(err),
        iou=float(len(err) / (actor_hit | changed[yy, xx]).sum()),
        median_abs_axial_error_m=float(np.median(err)),
        p95_abs_axial_error_m=float(np.percentile(err, 95)),
        status_with=dict(Counter(on.status.tolist())),
        status_without=dict(Counter(off.status.tolist())),
        rule="45 m geometric sensor and LOD0 ray-camera. Every fifth pixel in x and y. Vehicle glass treated as a surface in both. Lateral parallax and real instrument accuracy are not assessed.",
    )
    print("co-located", result, flush=True)
    return result


def sweep(scene, folder, variant):
    source = STUDY / "physics" / variant / "vehicle-clear.csv"
    data = np.loadtxt(source, delimiter=",")
    assert np.allclose(np.diff(data[:, 0]), 0.01)
    # A and D share this retained Vehicle2 history. Recorded yaw only; pitch/roll are not inferred.
    yaw = data[:, 5]
    q = np.stack([yaw * 0, yaw * 0, np.sin(yaw / 2), np.cos(yaw / 2)], -1)
    poses = [dict(position=r[2:5], orientation=t) for r, t in zip(data, q)]

    def scalar(t):
        raise RuntimeError("expected per-beam retained poses")

    motion = BeamMotion(
        scalar, lambda i: poses[i], int(round(data[-1, 0] * 1e3)), 10, len(data)
    )
    extrinsic = np.eye(4)
    extrinsic[2, 3] = 1.412
    cfg = LidarConfig.preview(
        360,
        T_body_sensor=extrinsic,
        max_range_m=48.0,
        return_mode="physical",
        raydrop_seed=80431,
    )
    spin = LidarRenderer(scene, cfg)
    records = []
    status = Counter()
    names = [
        "unknown_coverage",
        "outside_valid_domain",
        "below_min_range",
        "no_return",
        "raydrop",
        "hit",
    ]
    for i in range(0, len(data) - 10, 10):
        t, t1 = data[i, 0], data[i + 10, 0]
        scan = spin.render(t, t1, motion)
        good = scan.status == "hit"
        if not np.array_equal(np.isfinite(scan.ranges_m), good):
            raise ValueError("invalid range support")
        if not np.isfinite(scan.intensities[good]).all():
            raise ValueError("invalid response")
        status.update(scan.status.tolist())
        idx = np.full(len(scan.status), 255, "u1")
        for j, a in enumerate(names):
            idx[scan.status == a] = j
        if (idx == 255).any():
            raise ValueError("unexpected status")
        records.append(
            dict(
                station_m=data[i, 1],
                start_s=t,
                status=idx,
                return_range_m=scan.ranges_m.astype("f4"),
                relative_intensity=scan.intensities.astype("f4"),
                material=scan.material_ids,
                xyz_world_m=scan.points_world_m.astype("f4"),
            )
        )
        if len(records) % 100 == 0:
            print("spins", len(records), flush=True)
    report = folder / "spins.npz"
    np.savez_compressed(
        report,
        **{name: np.stack([v[name] for v in records]) for name in records[0]},
        status_names=names,
        beam_phase=cfg.beam_phase,
        ring=cfg.ring,
        azimuth_rad=cfg.azimuth_rad,
        elevation_rad=cfg.elevation_rad,
        T_body_sensor=cfg.T_body_sensor,
    )
    return dict(
        sha256=digest(report),
        trajectory_sha256=digest(source),
        mode=cfg.return_mode,
        scans=len(records),
        beams_per_scan=len(cfg.ring),
        status=dict(status),
        first_s=float(records[0]["start_s"]),
        last_s=float(records[-1]["start_s"] + 0.1),
        rule="8 rings, 360 azimuths, 10 Hz. 100 Hz retained clear trace with yaw and translation. Approximate material response, seed 80431. Not a calibrated sensor, sky and unsupported gaps keep their native labels.",
    )


def run(v, static=False):
    root = A / "world" if v == "A" else D
    folder = OUT / "outputs" / "lidar" / v
    folder.mkdir(parents=True, exist_ok=True)
    cat = Catalogue(root, read(root / "manifest.json"))
    scene = VisibleGeometry.from_npz(root / "visible_surface.npz")
    summary = co_locate(scene, cat, folder, v)
    summary["static_lidar_sha256"] = digest(root / "visible_surface.npz")
    if not static:
        summary["sweep"] = sweep(scene, folder, v)
        print(v, summary["sweep"])
    write(folder / "audit.json", summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("variant", choices=["A", "D"])
    p.add_argument("--static", action="store_true")
    cfg = p.parse_args()
    run(cfg.variant, cfg.static)
