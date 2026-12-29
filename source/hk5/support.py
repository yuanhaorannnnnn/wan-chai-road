"""Independent validation of registration to the contact mesh, using actual road and actor faces."""

from pathlib import Path
import argparse
import shutil
import numpy as np
from roadworld.scene import RoadSurface
from roadworld.district.geometry import primitives
from tools.hk_pilot.alignment import height, drive_xy
from .probe import catalogue, Trace
from .base import A, D, STUDY, OUT, CACHE, write, read, digest


def summary_mm(m):
    x = np.asarray(m)
    finite = np.isfinite(x)
    return dict(
        n=x.size,
        missing=int((~finite).sum()),
        **{
            name: float(np.percentile(abs(x[finite]) * 1000, p))
            for name, p in [("median", 50), ("p95", 95), ("max", 100)]
        },
    )


def check_support(variant, draft=False):
    world = A / "world" if variant == "A" or draft else D
    cat = catalogue(variant, draft)
    pavement = RoadSurface(world / "coverage.npz")
    # Unobstructed driving corridor. Probe three longitudinal profiles on the visual mesh.
    hit = Trace(cat)
    s = np.linspace(12.0, 293.0, 2811)
    t = drive_xy(s + 0.05) - drive_xy(s - 0.05)
    n = t[:, ::-1] * [-1.0, 1.0] / np.linalg.norm(t, axis=1, keepdims=True)
    xy = (
        drive_xy(s)[:, None, :]
        + np.array([-0.82, 0.0, 0.82])[None, :, None] * n[:, None, :]
    )
    reference = pavement.heights(xy.reshape(-1, 2))[0].reshape(xy.shape[:2])
    xyz = np.concatenate([xy, reference[..., None] + 0.59], axis=2)
    directions = np.broadcast_to([0.0, 0.0, -1.0], xyz.shape).astype("f4")
    origins = np.ascontiguousarray(xyz.reshape(-1, 3), "f4")
    result = hit.scene.run(origins, directions.reshape(-1, 3).copy(), output=1)
    ids = result["geomID"].reshape(len(s), 3)
    z = origins[:, 2].reshape(len(s), 3).astype("f8") - result["tfar"].reshape(
        len(s), 3
    )
    bad = (ids < 0) | hit.datum[ids]
    z[bad] = np.nan
    error = z - reference
    surface = hit.labels[ids]
    keys, counts = np.unique(surface, return_counts=True)
    from .probe import NAMES

    summary = dict(
        stations=len(s),
        interval_m=0.1,
        lateral_m=[-0.82, 0.0, 0.82],
        all_absolute_mm=summary_mm(error),
        by_strip_mm=[summary_mm(e) for e in error.T],
        labels={NAMES[int(k)]: int(n) for k, n in zip(keys, counts)},
        fit_to_physics_mm=summary_mm(reference[:, 1] - height(s)),
    )
    # The car's box is fixed by A, inspect actual glass, body, wheels and mirrors independently.
    cab = next(item for item in read(A / "review/bodies.json") if item["id"] == "taxi")
    raw = cat.read(cat.doc["layers"]["obstruction"][0])
    parts = primitives(raw)
    angle = cab["yaw_rad"]
    u, v = np.cos(angle), np.sin(angle)
    p = np.array(cab["center_m"])
    basis = np.array([[u, -v, 0], [v, u, 0], [0.0, 0.0, 1.0]])
    points = np.concatenate([m.xyz for m in parts if m.label != "Shadow"])
    local = (points - p) @ basis
    a, b = local.min(0), local.max(0)
    visual = dict(
        id="taxi",
        collision_size_m=cab["size_m"],
        visual_min_rel_m=a.tolist(),
        visual_max_rel_m=b.tolist(),
        protrusion_per_axis_m=(
            np.max(abs(local), axis=0) - np.array(cab["size_m"]) / 2
        ).tolist(),
        note="World-aligned up, yaw only box. Trim, roof light, antenna, pitch and mirrors can protrude. Shape is intentionally fixed for the two trials.",
    )
    if variant == "D":
        tyre = np.concatenate([m.xyz for m in parts if m.label == "Tyre"])
        local = (tyre - p) @ basis
        d = tyre[:, 2] - pavement.heights(tyre[:, :2])[0]
        low = [
            float(np.nanmin(d[(local[:, 0] * side > 0) & (local[:, 1] * wheel > 0)]))
            for side in (-1, 1)
            for wheel in (-1, 1)
        ]
        visual.update(tyre_min_z_minus_road_mm=[round(x * 1000, 3) for x in low])
    folder = CACHE if draft else STUDY
    stem = folder / ("support_" + variant)
    np.savez_compressed(
        stem.with_suffix(".npz"),
        s_m=s,
        xy_m=xy,
        contact_m=reference,
        visual_m=z,
        class_id=surface,
    )
    write(
        stem.with_suffix(".json"),
        dict(
            source=variant,
            clear=summary,
            parked=visual,
            domain="metres on the fixed alignment. Surface registration versus the package collision mesh, not versus surveyed ground truth.",
        ),
    )
    print(variant, summary, visual, flush=True)
    return summary


def test_physics():
    from tools.hk_pilot import physics

    lib = physics.library_path()
    hashes = {
        file: digest(A / "world" / file)
        for file in ("calibration.json", "coverage.npz", "contact_mesh.npz")
    }
    for k, v in hashes.items():
        assert digest(D / k) == v
    for file in ("scenario.json", "bodies.json", "alignment.csv", "drive.json"):
        shutil.copyfile(A / "review" / file, OUT / "D" / file)
    shutil.copyfile(
        STUDY / "sidewalk-objects.json", OUT / "D" / "sidewalk-objects.json"
    )
    # Preserve the pilot bodies as the comparison control. The R5 collision bundle combines both sets.
    shutil.copyfile(STUDY / "vehicle-fixtures.json", OUT / "D" / "vehicle-fixtures.json")
    data = {}
    for variant, root in [("A", A / "world"), ("D", D)]:
        folder = STUDY / "physics" / variant
        folder.mkdir(exist_ok=True, parents=True)
        runs = [physics.run(root, folder, blocked=b) for b in (False, True)]
        for r in runs:
            r["trace_sha256"] = digest(folder / ("vehicle-" + r["name"] + ".csv"))
        assert (
            not runs[0]["hits"]
            and runs[0]["min_contacts_after_settle"] == 4
            and runs[0]["station_end_m"] >= 292.5
        )
        assert runs[1]["hits"][0]["id"] == "taxi"
        data[variant] = runs
        print(variant, runs[0]["steps"], runs[1]["hits"][0], flush=True)
    identical = data["A"] == data["D"]
    write(
        STUDY / "physics" / "evidence.json",
        dict(
            backend="PhysX Vehicle2",
            step_s=0.01,
            library=str(lib),
            sha256=digest(Path(lib)),
            calibration_and_support=hashes,
            obstacle_sha256=digest(OUT / "D" / "bodies.json"),
            count=len(read(OUT / "D" / "bodies.json")),
            phase_control=False,
            identical_traces=identical,
            data=data,
            note="Independent pure pursuit runs at 100 Hz, target 8 m/s. Uses fixed box proxies from A. Additional sidewalk OBBs not active. Driver on the film is kinematic. No visual policy evaluation.",
        ),
    )
    assert identical


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("task", choices=["A", "D", "physics", "all"])
    p.add_argument("--draft", action="store_true")
    args = p.parse_args()
    if args.task in ("physics", "all"):
        test_physics()
    for k in ["A", "D"]:
        if args.task in (k, "all"):
            check_support(k, args.draft)
