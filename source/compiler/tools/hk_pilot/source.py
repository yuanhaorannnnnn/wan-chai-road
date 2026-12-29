"""Read only selected PlanD OBJ groups. Cache indices in the pilot scratch directory."""

from pathlib import Path
import os
import json
import zipfile
import sys
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parents[2]
MAIN = Path(os.environ.get("HK_MAIN", Path.home() / "road-world-model"))
BASE = MAIN / ".artifacts/cities"
RAW = BASE / "hk-island-north/raw"
OUT = ROOT / ".artifacts/hk-pilot"
if os.environ.get("HK_RUN"):
    label = os.environ["HK_RUN"]
    if not label.replace("-", "").isalnum():
        raise ValueError("expected a fresh, alphanumeric rebuild name")
    OUT = OUT / "runs" / label
S = OUT / "scratch"
REV = OUT / "review"
ORIGIN = np.array([835500.0, 815900.0, 0.0])
cv2.setNumThreads(1)


def archive(tile):
    return RAW / f"tile_{tile}_OBJ.zip"


def decode(tile):
    S.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(archive(tile)) as z:
        key = next(k for k in z.namelist() if k.endswith(".obj"))
        m = np.array(json.loads(z.read(f"tile_{tile}/config.json"))["model_transform"])
        data = z.read(key).replace(b"\r", b"")

        def numbers(token, dim):
            i = data.index(b"\n" + token) + 1
            j = data.index(b"\n\n", i)
            a = np.fromstring(data[i:j].replace(token, b""), sep=" ", dtype=np.float64)
            return a.reshape(-1, dim)

        xyz = numbers(b"v ", 3) @ m[:3, :3].T + (m[:3, 3] - ORIGIN)
        uv = numbers(b"vt ", 2)
        uv[:, 1] = 1 - uv[:, 1]
        print(tile, xyz.min(0), xyz.max(0), len(xyz), flush=True)
        np.save(S / f"{tile}-v", xyz.astype("f4"))
        np.save(S / f"{tile}-uv", uv.astype("f4"))
        for i, block in enumerate(data.split(b"\nusemtl mat_tex_")[1:]):
            k, rest = block.split(b"\n", 1)
            assert int(k) == i
            block = rest.split(b"\n\n")[0]
            f = (
                np.fromstring(
                    block.replace(b"f ", b"").replace(b"/", b" "), sep=" ", dtype=np.int32
                ).reshape(-1, 3, 2)
                - 1
            )
            assert f.min() >= 0 and f[:, :, 0].max() < len(xyz) and f[:, :, 1].max() < len(uv)
            np.save(S / f"{tile}-f{i}", f)
            (S / f"{tile}-{i}.jpg").write_bytes(z.read(key[:-4] + f"_tex_{i}.jpg"))
        assert sum(len(np.load(f, mmap_mode="r")) for f in S.glob(f"{tile}-f*.npy")) == data.count(b"\nf ")


def arrays(tile):
    return [np.load(S / f"{tile}-{k}.npy", mmap_mode="r") for k in ("v", "uv")]


def groups(tile):
    for k in sorted(S.glob(f"{tile}-f*.npy")):
        i = int(k.stem.split("-f")[-1])
        yield i, np.load(k, mmap_mode="r"), S / f"{tile}-{i}.jpg"


def map_view(tile):
    v, uv = arrays(tile)
    w = 1250
    xy = (v[:, :2] - v[:, :2].min(0)) * w / 250
    x, y = np.clip(xy.astype(int), 0, w - 1).T
    y = w - 1 - y
    height = np.full((w, w), -1e3, "f4")
    np.maximum.at(height, (y, x), v[:, 2])
    img = np.zeros((w, w, 3), np.uint8)
    for i, f, jpg in groups(tile):
        t = cv2.imread(str(jpg), cv2.IMREAD_REDUCED_COLOR_2)
        a, b = f.reshape(-1, 2).T
        keep = v[a, 2] == height[y[a], x[a]]
        a, b = a[keep], b[keep]
        u, q = np.clip((uv[b] * t.shape[0]).astype(int), 0, len(t) - 1).T
        img[y[a], x[a]] = t[q, u]
    _, idx = cv2.distanceTransformWithLabels(
        (height < -999).astype("u1"), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    full = img[height > -999][idx - 1]
    cv2.imwrite(str(S / f"map{tile}.jpg"), full)
    cv2.imwrite(str(S / f"small{tile}.jpg"), cv2.resize(full, (500, 500), interpolation=cv2.INTER_AREA))


if __name__ == "__main__":
    for tile in sys.argv[1:]:
        decode(tile)
        map_view(tile)
