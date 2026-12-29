"""Re-project independent depth through adjacent frames to flag temporal outliers.
The statistic is a diagnostic under changing visibility and texture, not a test against photographs.
"""

import argparse
import csv
import numpy as np
import cv2
from .base import A, OUT, STUDY, CACHE, read, write, digest
from .probe import NAMES

DATA = OUT / "outputs"
STABLE = [
    "road",
    "paint",
    "footway",
    "drain",
    "railing",
    "building",
    "shop",
    "sign",
    "shelter",
    "lamp",
    "street_furniture",
    "clutter",
    "service_vehicle","motor_scooter",
]
IDS = np.asarray([NAMES.index(k) for k in STABLE])
STEP = 4


def load(v, i, modes):
    key = f"{i:04}"
    with np.load(DATA / "task-drive" / v / (key + ".npz")) as measured:
        z = measured["depth_z_m"]
    with np.load(DATA / "geometry" / v / (key + ".npz")) as rendered:
        ids = rendered["geometry_id"]
        cls = rendered["class_id"]
        surface = rendered["depth_z_m"]
    valid = np.isfinite(z) & np.isfinite(surface)
    with np.errstate(invalid="ignore"):
        valid &= np.abs(surface - z) < 0.005
    valid &= np.isin(cls, IDS)
    ids[~valid] = 0
    images = {}
    for mode in modes:
        folder = "drive" if mode == "cycles" else "task-drive"
        f = DATA / folder / v / (key + ".png")
        img = cv2.imread(str(f), cv2.IMREAD_COLOR)
        assert img is not None and img.shape[:2] == (
            (1080, 1920) if mode == "cycles" else (540, 960)
        )
        images[mode] = img
    return z, ids, images


def project(a, b, first, next_frame):
    z, ids, _ = first
    back, ids2, _ = next_frame
    T = np.linalg.inv(b["world_from_camera"]) @ np.asarray(a["world_from_camera"])
    k = np.asarray(b["K"])
    y, x = np.where(ids[2::STEP, 2::STEP] != 0)
    x = x * STEP + 2
    y = y * STEP + 2
    start = np.stack([x + 0.5, y + 0.5, np.ones(len(x))], 1)
    rays = start @ np.linalg.inv(a["K"]).T
    q = (rays * z[y, x, None]) @ T[:3, :3].T + T[:3, 3]
    px = q @ k.T
    finite = px[:, 2] > 0.1
    uv = px[:, :2] / np.maximum(px[:, 2, None], 0.1) - 0.5
    height, width = z.shape
    ok = (
        finite
        & (uv[:, 0] >= 0)
        & (uv[:, 0] < width - 1)
        & (uv[:, 1] >= 0)
        & (uv[:, 1] < height - 1)
    )
    ux, vy = np.floor(uv[ok]).astype(int).T
    tx, ty = (uv[ok] - np.floor(uv[ok])).T
    ref = ids[y[ok], x[ok]]
    supported = np.ones(len(ref), bool)
    test_z = np.zeros(len(ref))
    for j, wj in [(0, 1.0 - ty), (1, ty)]:
        for i, wi in [(0, 1.0 - tx), (1, tx)]:
            supported &= ids2[vy + j, ux + i] == ref
            test_z += wi * wj * back[vy + j, ux + i]
    supported &= np.abs(test_z - q[ok, 2]) < 0.02
    p = start[ok][supported, :2] - 0.5
    target = uv[ok][supported]
    return p, target, len(start)


def colour(img, uv):
    scale = img.shape[1] / 960.0
    at = (uv + 0.5) * scale - 0.5
    x, y = np.floor(at).astype(int).T
    t, u = (at - np.floor(at)).T
    p = np.zeros((len(x), 3))
    for i, wi in [(0, 1.0 - t), (1, t)]:
        for j, wj in [(0, 1.0 - u), (1, u)]:
            p += img[y + j, x + i] * (wi * wj)[:, None]
    return p @ np.asarray([0.0722, 0.7152, 0.2126])


def weighted_percentile(hist, p):
    return int(np.searchsorted(hist.cumsum(), hist.sum() * p))


def run(v, mode, limit=None):
    modes = ["cycles", "task"] if mode == "both" else [mode]
    cameras = read(A / "review/drive.json")["poses"]
    if limit:
        cameras = cameras[:limit]
    target = CACHE / "motion" if limit else STUDY / "motion"
    target.mkdir(parents=True, exist_ok=True)
    results = []
    histograms = {k: np.zeros(256, dtype=np.int64) for k in modes}
    prev = load(v, 0, modes)
    for i, c in enumerate(cameras[1:], 1):
        current = load(v, i, modes)
        p, t, eligible = project(cameras[i - 1], c, prev, current)
        assert len(p) > 1000, (v, i, "no correspondences", len(p))
        flow = np.linalg.norm(t - p, axis=1)
        line = dict(
            frame=i,
            from_s_m=cameras[i - 1]["s_m"],
            to_s_m=c["s_m"],
            eligible=eligible,
            matched=len(p),
            flow_median_px=float(np.median(flow)),
            flow_p95_px=float(np.percentile(flow, 95)),
        )
        for key in modes:
            before = colour(prev[2][key], p)
            after = colour(current[2][key], t)
            err = np.abs(before - after)
            histograms[key] += np.bincount(np.rint(err).astype(int), minlength=256)
            line.update(
                {
                    key + "_median": float(np.median(err)),
                    key + "_p95": float(np.percentile(err, 95)),
                    key + "_large": int(np.count_nonzero(err >= 32.0)),
                }
            )
        results.append(line)
        prev = current
        if i % 100 == 0:
            print("FRAME", v, i, len(p), flush=True)
    csv_file = target / (v + "-" + mode + ".csv")
    with csv_file.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(results[0]))
        wr.writeheader()
        wr.writerows(results)
    summary = {}
    for key in modes:
        hist = histograms[key]
        ranked = sorted(
            results, key=lambda r: r[key + "_large"] / r["matched"], reverse=True
        )
        summary[key] = dict(
            median_luma8=weighted_percentile(hist, 0.50),
            p95_luma8=weighted_percentile(hist, 0.95),
            large_fraction=sum(r[key + "_large"] for r in results) / float(hist.sum()),
            worst_frames=[r["frame"] for r in ranked[:8]],
            histogram_rounded=hist.tolist(),
        )
    doc = dict(
        pairs=len(results),
        min_correspondences=min(r["matched"] for r in results),
        total=sum(r["matched"] for r in results),
        eligible=sum(r["eligible"] for r in results),
        classes=STABLE,
        checks=summary,
        csv_sha256=digest(csv_file),
        method="Square grid every fourth pixel in x and y, both depth buffers agree within 5 mm. Reproject through fixed poses. Four target samples must share the source LOD0 primitive and agree between depth buffers. Bilinear target GPU Z within 20 mm of projected Z. Large means absolute change of sRGB luma >=32/255. Not a realism score; moving reflections, source detail, shading changes and edge sampling can contribute.",
    )
    write(target / (v + "-" + mode + ".json"), doc)
    print(
        "DONE",
        v,
        len(results),
        doc["min_correspondences"],
        doc["total"],
        {
            k: [c["median_luma8"], c["p95_luma8"], c["worst_frames"][:2]]
            for k, c in summary.items()
        },
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("variant", choices=["A", "D"])
    p.add_argument("--mode", choices=["task", "cycles", "both"], default="both")
    p.add_argument("--limit", type=int)
    args = p.parse_args()
    run(args.variant, args.mode, args.limit)
