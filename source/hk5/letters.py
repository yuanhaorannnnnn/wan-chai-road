"""Relief lettering, including counters and strokes around a convex street corner."""

import numpy as np
import cv2
from PIL import Image, ImageDraw
from functools import lru_cache
from .signs import font
from .mesh import tint
import mapbox_earcut


@lru_cache(maxsize=512)
def paths(char, style):
    im = Image.new("L", (296, 296), 0)
    f = font(style, 244)
    draw = ImageDraw.Draw(im)
    left, b, r, t = f.getbbox(char)
    draw.text(
        ((296 - r - left) / 2, (296 - b - t) / 2),
        char,
        font=f,
        fill=255,
        stroke_width=1 if style == "kai" else 0,
    )
    contours, hierarchy = cv2.findContours(
        (np.asarray(im) > 130).astype("u1"), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contours:
        return []
    paths = []
    h = hierarchy[0]
    for j, v in enumerate(contours):
        if h[j, -1] >= 0:
            continue
        rings = []
        ids = [j, *np.where(h[:, -1] == j)[0].tolist()]
        for k in ids:
            p = cv2.approxPolyDP(contours[k], 0.86, True)[:, 0].astype("f8")
            if len(p) < 3:
                continue
            p = (p - 148) * [1 / 244, -1 / 244]
            if (cv2.contourArea(p.astype("f4"), oriented=True) < 0) != (k != j):
                p = p[::-1]
            rings.append(p)
        if not rings:
            continue
        xy = np.ascontiguousarray(np.vstack(rings))
        groups = np.array([len(a) for a in rings], "u4")
        f = mapbox_earcut.triangulate_float64(xy, groups.cumsum(dtype="u4")).reshape(
            -1, 3
        )
        a, b, c = xy[f.T]
        rev = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (
            c[:, 0] - a[:, 0]
        ) < 0
        f[rev] = f[rev, ::-1]
        if len(f):
            paths.append((xy, f, rings))
    return paths


def relief(
    g,
    text,
    u,
    y,
    z,
    pitch,
    size,
    colour="e8daac",
    style="ming",
    deep=0.027,
    surface="Enamel",
    vertical=False,
):
    for i, char in enumerate(text):
        m = i - (len(text) - 1) * 0.5
        x = u if vertical else u + pitch * m
        h = z - pitch * m if vertical else z
        for xy, f, rings in paths(char, style):
            face = np.c_[
                x + xy[:, 0] * size, np.full(len(xy), y - deep), h + xy[:, 1] * size
            ]
            g.raw(face, f, surface, colour)
            for ring in rings:
                a = np.c_[
                    x + ring[:, 0] * size, np.full(len(ring), y), h + ring[:, 1] * size
                ]
                b = np.roll(a, -1, axis=0)
                d = np.array([0, -deep, 0])
                g.quads(np.stack([a, b, b + d, a + d], 1), surface, tint(colour, 0.69))
