"""Continuous uncut observation drive on the inferred line with the parked taxi removed."""

import sys
import time
import json
import hashlib
import numpy as np
from roadworld.worlds import read_package
from .alignment import drive_shot
from .source import OUT, S, REV
from .camera import camera, draw

FPS = 15
COUNT = 528


def render(start, stop):
    folder = S / "sequence"
    folder.mkdir(exist_ok=True)
    world = read_package(OUT / "world", None)
    cam = camera(world, drive_shot(12), "taxi")
    for i in range(start, stop):
        s = 12 + 281 * i / (COUNT - 1)
        c = drive_shot(s)
        c["seconds"] = 1.5 + i / FPS
        t = time.perf_counter()
        shot = draw(cam, c)
        data = shot.jpeg(95)
        elapsed = time.perf_counter() - t
        c.update(
            frame=i,
            seconds_cpu=elapsed,
            sha256=hashlib.sha256(data).hexdigest(),
            valid_pixels=int(np.isfinite(shot.depth_z_m).sum()),
            foreground_holes=int(np.isnan(shot.depth_z_m[400:, :]).sum()),
        )
        (folder / f"{i:04d}.jpg").write_bytes(data)
        (folder / f"{i:04d}.json").write_text(json.dumps(c))
        if i % 20 == 0:
            print(i, flush=True)


def check():
    import subprocess

    folder = S / "sequence"
    rows = []
    for i in range(COUNT):
        row = json.loads((folder / f"{i:04d}.json").read_bytes())
        assert (
            row["frame"] == i
            and row["sha256"] == hashlib.sha256((folder / f"{i:04d}.jpg").read_bytes()).hexdigest()
        )
        rows.append(row)
    poses = np.asarray([c["world_from_camera"] for c in rows])
    steps = np.linalg.norm(np.diff(poses[:, :3, 3], axis=0), axis=1)
    angle = np.rad2deg(np.arccos(np.clip(np.sum(poses[:-1, :3, 2] * poses[1:, :3, 2], 1), -1, 1)))
    assert np.all((steps > 0.45) & (steps < 0.62)) and angle.max() < 4
    (REV / "drive.json").write_text(
        json.dumps(
            dict(
                mode="direct CPU district camera, offline, parked taxi absent",
                fps=FPS,
                frames=COUNT,
                max_step_m=steps.max(),
                min_step_m=steps.min(),
                max_direction_step_deg=angle.max(),
                max_lower_holes=max(c["foreground_holes"] for c in rows),
                poses=rows,
            ),
            ensure_ascii=False,
        )
    )
    print(
        "steps",
        steps.min(),
        steps.max(),
        "angle",
        angle.max(),
        "holes",
        max(c["foreground_holes"] for c in rows),
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-framerate",
            str(FPS),
            "-i",
            str(folder / "%04d.jpg"),
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-threads",
            "8",
            str(REV / "drive.mp4"),
        ],
        check=True,
    )
    result = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_entries",
            "stream=width,height,nb_read_frames,r_frame_rate,duration",
            "-of",
            "json",
            str(REV / "drive.mp4"),
        ]
    )
    assert int(json.loads(result)["streams"][0]["nb_read_frames"]) == COUNT
    (REV / "playback.json").write_bytes(result)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        render(*map(int, sys.argv[1:]))
    else:
        check()
