"""Near-nadir PlanD inspection. This is not a true ortho product."""

import numpy as np
import cv2
from .source import REV
from .alignment import position
from .baseline import raw


def run():
    c = dict(
        world_from_camera=[[1.0, 0, 0, 937.5], [0, -1.0, 0, -495.0], [0, 0, -1.0, 20008.0], [0, 0, 0, 1.0]],
        width=3000,
        height=1520,
        K=[[160000.0, 0, 1500.0], [0, 160000.0, 760.0], [0, 0, 1.0]],
    )
    raw(dict(nadir=c), REV)
    img = cv2.imread(str(REV / "nadir.jpg"))
    for offset, color in [(0, (0, 200, 255)), (3.46, (0, 200, 255)), (1.75, (255, 255, 0))]:
        xy = position(np.arange(12.0, 293.1, 0.1), offset)
        pixels = ((xy - [937.5, -495]) * [8, -8] + [1500, 760]).round().astype("i4")
        cv2.polylines(img, [pixels], False, color, 2, cv2.LINE_AA)
    for i in range(20, 300, 20):
        xy = position(i, 1.75)
        x, y = ((xy - [937.5, -495]) * [8, -8] + [1500, 760]).round().astype("i4")
        cv2.line(img, (x, y), (x, y - 95), (255, 255, 255), 1)
        cv2.putText(
            img, str(i), (x - 18, y - 102), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 0, 0), 4, cv2.LINE_AA
        )
        cv2.putText(
            img, str(i), (x - 18, y - 102), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 2, cv2.LINE_AA
        )
    cv2.imwrite(str(REV / "alignment-overlay.jpg"), img, [1, 95])


def lanes():
    from .alignment import drive_offset, divider

    im = cv2.imread(str(REV / "nadir.jpg"))
    out = []
    for a in range(0, 300, 80):
        u, y = np.meshgrid(np.arange(a, a + 80, 1 / 16), np.arange(8, -8, -1 / 16))
        xy = (position(u, y) - [937.5, -495]) * [8, -8] + [1500, 760]
        c = cv2.remap(im, xy.astype("f4"), None, cv2.INTER_LINEAR)
        for j in range(0, 1280, 160):
            cv2.putText(
                c,
                str(int(a + j / 16)),
                (j, 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )
            cv2.line(c, (j, 24), (j, 250), (55, 155, 125), 1)
        for func, color in [
            (divider, (0, 185, 255)),
            (lambda s: 1.75, (0, 70, 255)),
            (drive_offset, (255, 255, 0)),
        ]:
            for j in range(0, 1280, 5):
                s = a + j / 16
                if 12 <= s <= 293:
                    cv2.circle(c, (j, round((8 - func(s)) * 16)), 1, color, -1)
        out.append(c)
    cv2.imwrite(str(REV / "driving-line.jpg"), np.vstack(out), [1, 97])


if __name__ == "__main__":
    run()
    lanes()
