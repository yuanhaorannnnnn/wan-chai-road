"""Build local comparisons only after camera, scene and pose checks pass."""

from pathlib import Path
import csv
import json
import zipfile
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from roadworld.scene import file_sha256
from roadworld.worlds import read_package
from .source import OUT, REV, RAW, archive
from .camera import views
from .alignment import TILES


def read(p):
    return json.loads(p.read_bytes())


def save(name, data):
    (REV / name).write_text(json.dumps(data, ensure_ascii=False, indent=2))


def measure(world):
    results = []
    for tile in TILES:
        k = "tile_" + tile
        with (RAW / "GridIdx_OBJ.csv").open(encoding="utf-16") as f:
            row = next(r for r in csv.DictReader(f, delimiter="\t") if r["GRID_NAME"] == k)
        with zipfile.ZipFile(archive(tile)) as z:
            assert z.testzip() is None
            row["transform"] = json.loads(z.read(k + "/config.json"))["model_transform"]
        row["sha256"] = file_sha256(archive(tile))
        assert read(REV / "mask.json")["references"][tile]["sha256"] == row["sha256"]
        for g in read(REV / "mask.json")["references"][tile]["groups"]:
            code = np.load(REV / f"mask-{tile}-{g['group']}.npz")["face_code"]
            assert np.bincount(code, minlength=4).tolist() == g["counts"]
        results.append(row)
    save(
        "sources.json",
        dict(
            version=world.version,
            tiles=results,
            license="PlanD, local review only, redistribution not assessed",
            frame="EPSG:2326 metric Z up, local origin [835500,815900,0]",
            directories_only=["cedd.json", "dop5000.json", "ib1000.json"],
        ),
    )
    assert (
        read(REV / "verification.json")["version"] == read(REV / "audit.json")["version"] == world.version
    )
    assert read(REV / "physics.json")["bodies"] == file_sha256(REV / "bodies.json")
    assert read(REV / "physics.json")["mesh"] == file_sha256(world.package / "contact_mesh.npz")
    assert read(REV / "physics.json")["runs"][1]["hits"][0]["id"] == "taxi"
    assert read(REV / "playback.json")["streams"][0]["nb_read_frames"] == "528"
    assert read(REV / "drive.json")["max_lower_holes"] == 0
    assert len(read(REV / "refined/cycles.json")) == 6
    assert max(r["max_error_px"] for r in read(REV / "refined/cycles.json").values()) < 0.1
    assert max(r["fitted_gap_m"] for r in read(REV / "feet.json")) < 0.001
    receipts = {}
    for k in [*views(), "matched"]:
        a = (REV / "first-drive.json") if k == "matched" else REV / f"original/{k}.json"
        b = REV / f"refined/{k}.json"
        c, d = read(a), read(b)
        assert all(
            c[field] == d[field] for field in ["K", "world_from_camera", "seconds", "width", "height"]
        )
        assert Image.open(a.with_suffix(".jpg")).size == Image.open(b.with_suffix(".jpg")).size
        receipts[k] = dict(
            before_sha256=file_sha256(a.with_suffix(".jpg")),
            after_sha256=file_sha256(b.with_suffix(".jpg")),
            same_pose=True,
        )
    save("matched.json", receipts)


def strip(name, paths, labels):
    size = 800
    canvas = Image.new("RGB", (size * len(paths), 506), "#101922")
    ink = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 23, index=2)
    for i, (path, label) in enumerate(zip(paths, labels)):
        image = Image.open(REV / path).convert("RGB")
        assert image.width * 9 == image.height * 16
        canvas.paste(image.resize((size, 450), Image.Resampling.LANCZOS), (i * size, 56))
        ink.text((i * size + 18, 10), label, font=font, fill="#e6eef5")
    canvas.save(REV / name, quality=96, subsampling=0)


if __name__ == "__main__":
    measure(read_package(OUT / "world", None))
    for k in ("forward", "driving", "shelter", "junction", "holdout"):
        strip(
            f"compare-{k}.jpg",
            [f"original/{k}.jpg", f"refined/{k}.jpg", f"refined/cycles-{k}.png"],
            ["PlanD 原始网格", "Roadworld CPU · 重建", "Cycles · 同机位离线渲染"],
        )
    strip(
        "taxi.jpg",
        ["refined/cycles-forward.png", "refined/cycles-clear.png"],
        ["16.50 秒   有合成的士", "16.50 秒   移除的士"],
    )
    strip(
        "first-pair.jpg",
        ["first-drive.jpg", "refined/matched.jpg"],
        ["原始基线   132 m", "同一镜头   Roadworld CPU"],
    )
    shutil.copyfile(Path(__file__).with_name("review.html"), REV / "index.html")
