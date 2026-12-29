"""Inferred LHT observation path over the north side of the visible street."""

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline, PchipInterpolator
from .source import REV, arrays

TILES = ["28_25", "29_25"]
# PlanD road-axis picks, top-down on a 5 px/m grid, west=750, north=-400
PICKS = np.array(
    [
        [140, 715],
        [250, 670],
        [330, 633],
        [426, 590],
        [505, 550],
        [554, 521],
        [600, 480],
        [665, 424],
        [731, 377],
        [800, 338],
        [861, 317],
        [915, 311],
        [984, 310],
        [1075, 309],
        [1160, 306],
        [1238, 292],
        [1300, 273],
        [1395, 251],
        [1480, 226],
        [1560, 204],
        [1594, 190],
    ],
    float,
)
xy = PICKS * [0.2, -0.2] + [750, -400]
axis = CubicSpline(np.r_[0, np.linalg.norm(np.diff(xy, axis=0), axis=1).cumsum()], xy)
t = np.arange(0, axis.x[-1], 0.1)
arc = np.r_[0, np.linalg.norm(np.diff(axis(t), axis=0), axis=1).cumsum()]
L = arc[-1]


def frame(s):
    a = np.interp(s, arc, t)
    d = axis(a, 1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return axis(a), d, d[..., ::-1] * [-1, 1]


def position(s, lateral=0.0):
    c, d, n = frame(s)
    return c + np.asarray(lateral)[..., None] * n


def prepare():
    from scipy.spatial import cKDTree
    from scipy.ndimage import median_filter, gaussian_filter1d

    tree = cKDTree(position(t))
    near = []
    for tile in TILES:
        v = arrays(tile)[0]
        near.append(v[tree.query(v[:, :2], distance_upper_bound=6)[0] < 6])
    pts = np.vstack(near)
    tree = cKDTree(pts[:, :2])
    station = np.arange(0, L, 1.0)
    hh = pts[tree.query(position(station, 0.5), k=70)[1], 2]
    raw = np.percentile(hh, 20, axis=1)
    h = gaussian_filter1d(median_filter(raw, size=7), 3.0)
    data = np.c_[station, position(station, 1.75), raw, h, np.percentile(hh, 80, axis=1)]
    np.savetxt(
        REV / "alignment.csv", data, fmt="%.5f", delimiter=",", header="station_m,x_m,y_m,z20_m,fit_m,z80_m"
    )
    print(data[::10].round(2))
    print("seam", [(s, position(s)) for s in station if abs(position(s)[0] - 1000) < 1])


if __name__ == "__main__":
    prepare()
ztable = np.loadtxt(REV / "alignment.csv", delimiter=",")
height = PchipInterpolator(ztable[:, 0], ztable[:, 4])


def shot(s, yaw=0.0, side=0.0, pitch=-3.2, width=1280):
    p, d, n = frame(s)
    center = p + (1.75 + side) * n
    z = height(s) + 1.58
    a = np.arctan2(d[1], d[0]) + np.deg2rad(yaw)
    b = np.arctan(height(s, 1)) + np.deg2rad(pitch)
    right = np.array([np.sin(a), -np.cos(a), 0])
    forward = np.array([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)])
    pose = np.eye(4)
    pose[:3, :3] = np.column_stack((right, np.cross(forward, right), forward))
    pose[:3, 3] = [*center, z]
    h = width * 9 // 16
    f = width * 0.61
    return dict(
        s_m=s,
        yaw_offset_deg=yaw,
        lateral_offset_m=side,
        width=width,
        height=h,
        eye_height_m=1.58,
        seconds=s / 8,
        world_from_camera=pose.tolist(),
        K=[[f, 0, width / 2], [0, f, h / 2], [0, 0, 1]],
    )


# Picks in the unwrapped PlanD projection. y=(128-row)/16, positive north/left.
# Use the north through lane between opposing traffic and the lay-by, never the taxi
# or a missing surface to steer. This curve is separate from shot(), the fixed views.
divider = PchipInterpolator(
    [0, 12, 40, 75, 95, 105, 119, 132, 142, 158, 174, 190, 205, 226, 241, 254, 271, 287, 300, 315],
    [
        -2.0,
        -1.35,
        -1.35,
        -1.44,
        -1.0,
        0.04,
        1.04,
        1.72,
        1.38,
        0.23,
        -1.1,
        -0.22,
        0.58,
        0.34,
        -0.4,
        -1.0,
        -0.48,
        -0.68,
        -0.79,
        -0.72,
    ],
)


def drive_offset(s):
    return np.interp(s, FIT_S, FIT_Y)


FIT_S = np.arange(0, 316, 0.1)
FIT_Y = gaussian_filter1d(divider(FIT_S) + 1.67, 38)


def drive_xy(s):
    return position(s, drive_offset(s))


def drive_shot(s, width=960):
    d = drive_xy(s + 0.25) - drive_xy(s - 0.25)
    yaw = np.arctan2(d[1], d[0])
    a = frame(s)[1]
    delta = np.arctan2(np.sin(yaw - np.arctan2(a[1], a[0])), np.cos(yaw - np.arctan2(a[1], a[0])))
    slope = (height(s + 4) - height(s - 4)) / 8
    c = shot(
        s,
        np.degrees(delta),
        drive_offset(s) - 1.75,
        -3.2 + np.degrees(np.arctan(slope) - np.arctan(height(s, 1))),
        width,
    )
    c.update(path="inferred-north-through", offset_from_axis_m=float(drive_offset(s)))
    return c
