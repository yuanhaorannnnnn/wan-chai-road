"""Independent geometric ray inspection. Forward Z is metric, first surface includes glass."""

import argparse
import time
from collections import Counter
import numpy as np
from roadworld.district.geometry import primitives
from roadworld.district.package import Catalogue
from .base import A, D, CACHE, STUDY, OUT, read, write, digest
from .cache import preview

NAMES = [
    "no_hit",
    "road",
    "paint",
    "footway",
    "drain",
    "railing",
    "building",
    "glass",
    "shop",
    "sign",
    "light",
    "foliage",
    "wood",
    "shelter",
    "signal",
    "lamp",
    "cab",
    "street_furniture",
    "survey",
    "backdrop",
    "clutter",
    "water",
    "service_vehicle",
    "motor_scooter",
]


def meaning(key, mat):
    if key.startswith("road/gutters"):
        return "clutter"
    if key.startswith(("occupation/box-truck-", "occupation/van-")):
        return "service_vehicle"
    if key.startswith("occupation/scooter-"):
        return "motor_scooter"
    if key.endswith("taxi.glb"):
        return "cab"
    if "mast" in key:
        return "signal"
    if "shelter" in key:
        return "shelter"
    if "banyan" in key or "ficus" in key or "tree_banyan" in key:
        return "wood" if mat in ("Bark", "tree_banyan_street") else "foliage"
    if mat == "Leaf":
        return "foliage"
    if mat == "Bark":
        return "wood"
    if "streetlight" in key:
        return "lamp"
    if "rail_" in key or "barriers" in key:
        return "railing"
    if "survey/" in key:
        return "survey"
    if "datum" in key:
        return "backdrop"
    if mat in ("Glass", "Glaze", "Glazing"):
        return "glass"
    if mat in ("Box", "Sign", "Label", "Face", "Poster", "Decal"):
        return "sign"
    if mat in ("Lit", "LED", "Fluor"):
        return "light"
    if mat == "Puddle":
        return "water"
    if mat == "Paint":
        return "paint"
    if "inspection_" in key or "rainwater" in key or "tree-grates" in key:
        return "drain"
    if mat in ("Kerb", "Brick", "Sidewalk", "Curb") or "footway" in key:
        return "footway"
    if (
        mat in ("Asphalt", "RoadCourse", "Coal", "Tar", "Repair", "Bitumen")
        or "ground/m0" in key
        or "lane_" in key
    ):
        return "road"
    if key.startswith(("retail/", "models/block")):
        return "shop" if "retail" in key else "building"
    if key.startswith(("props/", "street/")):
        return "street_furniture"
    if key.startswith("occupation/"):
        return "clutter"
    if key.startswith("road/"):
        return "road"
    if key.startswith("expansion/"):
        return "backdrop"
    return "building"


def instances(cat):
    eye = np.eye(4)
    for layer, rows in cat.doc["layers"].items():
        for r in rows:
            yield r, eye, r["key"], layer
    for i in cat.doc["instances"]:
        t = i["angle_rad"]
        c, s = np.cos(t), np.sin(t)
        mat = np.eye(4)
        mat[:3, 3] = i["base_m"]
        mat[:3, :3] = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) * i["scale_m"]
        yield cat.doc["trees"][i["family"]][0], mat, i["id"], "instances"


class Trace:
    def __init__(self, cat, omit=()):
        from embreex.rtcore_scene import EmbreeScene
        from embreex.mesh_construction import TriangleMesh

        self.scene = EmbreeScene()
        self.actor = EmbreeScene()
        self.parts = []
        self.rows = []
        self.lookup = []
        self.faces = 0
        self.count = 0
        self.source = cat

        def install(row, mat, inst, layer, moving=False):
            e = self.actor if moving else self.scene
            for j, p in enumerate(primitives(cat.read(row))):
                if p.label in omit:
                    continue
                self.parts.append(
                    TriangleMesh(
                        e,
                        np.ascontiguousarray(p.xyz @ mat[:3, :3].T + mat[:3, 3], "f4"),
                        np.ascontiguousarray(p.indices, "i4"),
                    )
                )
                label = meaning(row["key"], p.label)
                self.lookup.append(NAMES.index(label))
                self.rows.append(
                    dict(
                        geometry_id=self.count,
                        key=row["key"],
                        primitive=j,
                        material=p.label,
                        class_id=self.lookup[-1],
                        instance=inst,
                        triangles=len(p.indices),
                        layer=layer,
                    )
                )
                self.faces += len(p.indices)
                self.count += 1

        pending = list(instances(cat))
        for r, m, i, layer in pending:
            if layer != "obstruction":
                install(r, m, i, layer)
        self.actor_offset = self.count
        for r, m, i, layer in pending:
            if layer == "obstruction":
                install(r, m, i, layer, True)
        self.labels = np.array(self.lookup + [0], dtype="u1")
        self.names = np.array([i["key"] for i in self.rows] + ["no_hit"])
        self.datum = self.names == "lateral/datum.glb"
        print(
            "catalogued", self.count, "primitives", self.faces, "triangles", flush=True
        )

    def cast(self, origin, dir, taxi=True, normal=False):
        d = np.ascontiguousarray(dir.reshape(-1, 3), "f4")
        p = np.array(np.broadcast_to(origin, d.shape), dtype="f4", order="C", copy=True)
        res = self.scene.run(p, d, output=1)
        z, ids, idx = res["tfar"], res["geomID"], res["primID"]
        if taxi:
            other = self.actor.run(p, d, output=1)
            choose = other["tfar"] < z
            z[choose] = other["tfar"][choose]
            ids[choose] = other["geomID"][choose] + self.actor_offset
            idx[choose] = other["primID"][choose]
            if normal:
                res["Ng"][choose] = other["Ng"][choose]
        z[ids < 0] = np.inf
        target = dir.shape[:-1]
        if normal:
            n = res["Ng"]
            n[ids < 0] = 0
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1.0e-9)
            n[(n * d).sum(1) > 0] *= -1
            normals = n.reshape(dir.shape)
        return (
            ids.reshape(target),
            z.reshape(target),
            idx.reshape(target),
            normals if normal else None,
        )

    def image(self, c, taxi=True, width=256, normals=False):
        k = np.array(c["K"]) * width / c["width"]
        h = round(c["height"] * width / c["width"])
        x, y = np.meshgrid(
            (np.arange(width) + 0.5 - k[0, 2]) / k[0, 0],
            (np.arange(h) + 0.5 - k[1, 2]) / k[1, 1],
        )
        p = np.array(c["world_from_camera"])
        rays = np.asarray(np.stack([x, y, np.ones_like(x)], -1) @ p[:3, :3].T, "f4")
        return (*self.cast(p[:3, 3], rays, taxi, normals), rays)


def catalogue(variant, draft):
    if draft:
        return preview()
    world = D if variant == "D" else A / "world"
    from .base import place_taxi

    return place_taxi(Catalogue(world, read(world / "manifest.json")), True)


def views(include_drive=True):
    for file in sorted((STUDY / "poses").glob("*.json")):
        yield file.stem, read(file), True
    for file in sorted((A / "review/refined").glob("*.json")):
        if file.stem == "cycles":
            continue
        yield file.stem, read(file), file.stem != "clear"
    if include_drive:
        for c in read(A / "review/drive.json")["poses"]:
            yield str(c["frame"]).zfill(4), c, False


def write_rays(file, **fields):
    from zipfile import ZipFile, ZIP_DEFLATED

    temporary = file.with_suffix(".part")
    with ZipFile(temporary, "w", compression=ZIP_DEFLATED, compresslevel=1) as z:
        for key, data in fields.items():
            with z.open(key + ".npy", "w") as buf:
                np.lib.format.write_array(
                    buf, np.ascontiguousarray(data), allow_pickle=False
                )
    temporary.replace(file)


def scan(variant, draft, width, skip):
    start = time.monotonic()
    tr = Trace(catalogue(variant, draft))
    results = []
    visible = Counter()
    root = OUT / "outputs" / "geometry" / variant
    if not draft:
        root.mkdir(exist_ok=True, parents=True)
    model = (
        digest((D if variant == "D" else A / "world") / "district.json")
        if not draft
        else None
    )
    for name, c, taxi in views():
        if name.isdigit() and int(name) % skip != 0:
            continue
        w = width if draft or name.isdigit() else c["width"]
        cache = root / (name + ".json")
        side = root / (name + ".npz")
        if not draft and cache.is_file() and side.is_file():
            meta = read(cache)
            if (
                meta["source"] == model
                and meta["camera"] == c
                and meta["record"]["taxi"] == taxi
                and meta["record"]["width"] == w
                and meta["sha256"] == digest(side)
            ):
                results.append(meta["record"])
                visible.update(meta["survey"])
                continue
        ids, z, tri, n, rays = tr.image(c, taxi, w)
        bins = Counter()
        semantic = tr.labels[ids]
        leak = (ids < 0) | tr.datum[ids]
        # Count *real* camera rays including glass. Distinguish overhead sky and unsupported geometry.
        count = int((leak & (rays[:, :, 2] < -0.01)).sum())
        r0 = int(leak[round(len(z) * 0.75) :].sum())
        regs = semantic == 18
        survey = 0
        for gid, num in zip(*np.unique(ids[regs], return_counts=True)):
            key = tr.rows[gid]["key"]
            visible[key] += int(num)
            bins[key] += int(num)
            survey += int(num)
        if not draft:
            assert tr.count < 65535
            write_rays(
                side,
                geometry_id=(ids + 1).astype("<u2"),
                class_id=semantic,
                depth_z_m=z,
            )
            if name.isdigit() and int(name) % 25 == 0:
                print("cast", name, round(time.monotonic() - start, 1), flush=True)
        results.append(
            dict(
                frame=name,
                station=c["s_m"],
                taxi=taxi,
                width=w,
                height=len(ids),
                lower_quarter=r0,
                down=count,
                survey=survey,
                hits=int((ids >= 0).sum()),
                pixels=int(ids.size),
                maxdepth=round(float(np.max(z[ids >= 0])), 1),
            )
        )
        if not draft:
            write(
                cache,
                dict(
                    record=results[-1],
                    camera=c,
                    sha256=digest(side),
                    source=model,
                    survey=bins,
                ),
            )
    dest = CACHE if draft else STUDY
    write(
        dest / f"visibility_{variant}.json",
        dict(
            drive_width=width,
            mode="primary visibility including glass, LOD0. native pose size for installed inspections",
            drive_skip=skip,
            survey=visible,
            elapsed_s=time.monotonic() - start,
            rows=results,
        ),
    )
    if not draft:
        write(
            STUDY / ("surfaces_" + variant + ".json"),
            dict(
                classes=NAMES,
                primitives=tr.rows,
                storage="camera-forward float32 metres or positive infinity. geometry_id in images = primitive geometry_id + 1. zero is no hit for both ids.",
                phase_note="fixed-geometry family for traffic heads, per-frame state comes from the scenario",
                authority="approximate static surface classes, not measured semantics",
            ),
        )
    for group in ("inspection", "drive"):
        seq = [e for e in results if e["frame"].isdigit() == (group == "drive")]
        for k in ["lower_quarter", "down", "survey"]:
            top = [(e["frame"], e[k]) for e in sorted(seq, key=lambda a: -a[k]) if e[k]]
            print(group, k, len(top), top[:12])
    print("seconds", time.monotonic() - start)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=["A", "D"])
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--width", type=int, default=224)
    ap.add_argument("--skip", type=int, default=1)
    cfg = ap.parse_args()
    scan(cfg.variant, cfg.draft, cfg.width, cfg.skip)
