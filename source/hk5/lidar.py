"""Derive static ordered discs by casting through actual compiled geometry at virtual sensor locations."""

import numpy as np
from roadworld.lidar_materials import Material
from tools.hk_pilot.alignment import height, position, drive_offset
from .base import CACHE, write
from .probe import Trace, NAMES
from .transfer import Installed
from .package import graphics


def transport_surface(part):
    if part in ("Steel","Alloy","Iron","Chrome","Copper"):
        surface=Material.vehicle_metal
    elif part in ("Glaze","Glass","Glazing","Mirror"):
        surface=Material.vehicle_glass
    elif part in ("Tyre",):
        surface=Material.vehicle_tire
    elif part in ("LED","Lens","Reflector","Lit"):
        surface=Material.vehicle_lamp
    elif part in ("Taxi","Decal","Enamel","Powder","PVC"):
        surface=Material.vehicle_paint
    else:
        surface=Material.vehicle_trim
    return int(surface)

def capture(cat, out, skip=1):
    from time import monotonic

    clock = monotonic()
    tr = Trace(cat, omit={"Glass", "Glazing"})
    labels = tr.labels
    # Pre-register only complete semantic assignment apart from discarded backdrops.
    materials = np.zeros(len(NAMES), "u1")
    for key, material in [
        ("road", 1),
        ("water", 1),
        ("paint", 2),
        ("foliage", 10),
        ("wood", 10),
        ("building", 9),
        ("shop", 9),
        ("shelter", 9),
        ("glass", 9),
    ]:
        materials[NAMES.index(key)] = material
    names = np.unique([r["instance"] for r in tr.rows]).tolist()
    instances = np.array(
        [names.index(a["instance"]) for a in tr.rows] + [0], dtype="u2"
    )
    valid = np.array(
        [
            not i["key"].startswith(
                (
                    "survey/",
                    "expansion/",
                    "lateral/datum",
                    "road/basecourse",
                    "models/taxi",
                )
            )
            and i["material"] not in ("Glass", "Glazing")
            for i in tr.rows
        ]
        + [False]
    )

    def keys(p):
        x, y, z = np.floor((p - [697.0, -703.0, -12.0]) / 0.116).astype("i8").T
        return (x << 28) + (y << 13) + z

    def reduce(pts, normal, ids):
        _, idx = np.unique(keys(pts), return_index=True)
        return pts[idx], normal[idx], ids[idx]

    def merge(batch):
        return reduce(*[np.concatenate(f) for f in zip(*batch)])

    buckets = []
    local = []
    rng = np.random.default_rng(64522)
    s = np.arange(0.38, 315.0, 0.87 * skip)
    count = 0
    for j, x in enumerate(s):
        y = drive_offset(x) if j % 2 == 0 else -1.968
        origin = np.r_[position(x, y), height(x) + (2.03 if j % 2 == 0 else 1.63)]
        az = np.arange(780) * (np.pi / 390) + rng.uniform(-0.004, 0.004)
        # geometric sample pattern; not a manufacturer beam table
        el = np.deg2rad(np.linspace(-74.0, 74.0, 176) + rng.uniform(-0.326, 0.326))
        v, h = np.meshgrid(az, el)
        rays = np.ascontiguousarray(
            np.stack([np.cos(v) * np.cos(h), np.sin(v) * np.cos(h), np.sin(h)], -1),
            "f4",
        )
        ids, z, _, normal = tr.cast(origin, rays, False, True)
        hit = valid[ids] & (z > 0.095) & (z < 48.0)
        p = (origin + rays[hit] * z[hit, None]).astype("f4")
        n = normal[hit]
        idx = ids[hit]
        count += len(p)
        local.append(reduce(p, n, idx))
        if (j + 1) % 10 == 0 or j == len(s) - 1:
            buckets.append(merge(local))
            local = []
        if (j + 1) % 60 == 0:
            print(
                "virtual scans",
                j + 1,
                "raw",
                count,
                "s",
                round(monotonic() - clock, 2),
                flush=True,
            )
    pts, normal, ids = merge(buckets)
    del buckets
    order = np.lexsort((*pts.T, *np.floor(pts.T / 3)))
    xyz, n, ii = pts[order], normal[order], ids[order]
    classes = labels[ii]
    # Keep stationary props in the registered static cloud. Separate material from object ID.
    lookup=materials[labels].copy()
    for number,row in enumerate(tr.rows):
        if NAMES[row["class_id"]] not in ("service_vehicle","motor_scooter"): continue
        surface=transport_surface(row["material"])
        lookup[number]=int(surface)
    material=lookup[ii]
    ids = instances[ii]
    bounds = np.stack([xyz.min(0) - 0.168, xyz.max(0) + 0.168]).astype("f8")
    file = out / "visible_surface.npz"
    # Radius closes gaps between neighboring discs. Fully unknown directions stay unknown.
    radius = np.where((classes == 1) | (classes == 2), 0.095, 0.104).astype("f4")
    np.savez_compressed(
        file,
        points=xyz,
        normals=n,
        radius_m=radius,
        material_class=material,
        proxy_name=np.array(names),
        proxy_id=ids,
        semantic_class=classes,
        semantic_names=np.array(NAMES),
        survey_class=np.zeros(len(xyz), "u1"),
        input_support_count=np.zeros(len(xyz), "i4"),
        coverage_complete=False,
        lidar_valid_bounds=bounds,
        spatial_order="roadworld.ordered-discs.v1",
    )
    meta = dict(
        surface=file.name,
        surfels=len(xyz),
        geometric_source="mesh-sampled",
        voxel_spacing_m=0.116,
        crop_bounds_xyz_m=bounds.tolist(),
        classes={0: len(xyz)},
        material_counts={
            Material(int(k)).name: int(v)
            for k, v in zip(*np.unique(material, return_counts=True))
        },
        unsupported_directions="unknown",
        coverage_complete=False,
        proxy="Synthetic, ideal first opaque intersections, metric ordered discs. Skips transparent Glass and Glazing surfaces, optional taxi, raw survey and distant closures. Includes fixed vans, trucks, scooters and opaque reflective glazing. Material IDs are uncalibrated simulation classes, not measured intensity.",
        acquisition=dict(
            synthetic=True,
            locations=len(s),
            seed=64522,
            rays_per_location=780 * 176,
            hits=count,
            range_limit_m=48.0,
            pitch_degrees=[-74.0, 74.0],
            adjacent_origin_spacing_m=0.87 * skip,
        ),
    )
    print(meta, "seconds", round(monotonic() - clock, 2))
    write(out / "lidar.json", meta)
    return meta


if __name__ == "__main__":
    out = CACHE / "sensor"
    out.mkdir(exist_ok=True, parents=True)
    capture(graphics(Installed()), out)
