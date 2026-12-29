"""Register native depth samples against the actual selected model geometry, including LOD and shop transparency.

This is a geometric label candidate, not a hidden segmentation channel of the native renderer.
Keep uncertain samples and the independent first optical surface as separate quantities.
"""

from copy import copy, deepcopy
import argparse
import numpy as np
from roadworld.district.camera import Camera
from roadworld.district.geometry import primitives
from roadworld.district.lod import driving_cut
from .base import A, D, OUT, STUDY, write, read, digest
from .probe import Trace, NAMES, catalogue, write_rays, views

DATA = OUT / "outputs"
IGNORE = ("Glazing", "Transient", "WaterCapture")
HOW = [
    "no_native_z",
    "same_first_surface",
    "behind_or_other",
    "instance_lod1",
    "instance_lod2",
    "ambiguous",
    "unmatched",
]
LIMIT = 0.005


def shadow(cat):
    result = copy(cat)
    result.doc = deepcopy(cat.doc)
    return result


def with_model(cat):
    plain = shadow(cat)
    model = plain.doc["layers"]
    model.pop("relief", None)
    seen = {r["key"] for sub in model.values() for r in sub}
    model["survey_fallback"] = [
        r for r in driving_cut(plain.doc["survey"]) if r["key"] not in seen
    ]
    plain.doc["instances"] = []
    return Trace(plain, omit=IGNORE)


def with_instances(cat, level):
    t = shadow(cat)
    t.doc["layers"] = {}
    for family, rows in t.doc["trees"].items():
        t.doc["trees"][family] = [rows[level]]
    return Trace(t, omit=IGNORE)


def validate_housings(cat):
    # Phase differences are emission, not dimensions. The canonical instance label covers all colours.
    for level in [1, 2]:
        shapes = []
        for phase in ["red", "green", "yellow"]:
            row = cat.doc["trees"]["mast-" + phase][level]
            ps = primitives(cat.read(row))
            tris = np.concatenate([p.xyz[p.indices].reshape(-1, 9) for p in ps])
            shapes.append(tris[np.lexsort(tris.T)])
        assert np.array_equal(shapes[0], shapes[1]) and np.array_equal(
            shapes[1], shapes[2]
        )


class Labeler:
    def __init__(self, v):
        self.v = v
        self.root = DATA / "labels" / v
        self.root.mkdir(exist_ok=True, parents=True)
        self.cat = catalogue(v, False)
        validate_housings(self.cat)
        self.queries = [
            with_model(self.cat),
            with_instances(self.cat, 1),
            with_instances(self.cat, 2),
        ]
        self.primitives = []
        self.lookup = {}
        self.bases = []
        for level, tree in enumerate(self.queries):
            self.bases.append(len(self.primitives))
            for item in tree.rows:
                gid = len(self.primitives) + 1
                record = dict(item, geometry_id=gid, level=level)
                self.primitives.append(record)
                self.lookup[(item["instance"], item["key"], item["primitive"])] = gid
        ids = [0]
        for r in read(STUDY / ("surfaces_" + v + ".json"))["primitives"]:
            if r["layer"] == "instances":
                ids.append(0)
            else:
                ids.append(
                    self.lookup.get((r["instance"], r["key"], r["primitive"]), 0)
                )
        assert len(self.primitives) < 65535
        assert max(self.lookup.values()) == len(self.primitives)
        self.mapping = np.asarray(ids, "<u2")
        self.labels = np.array(
            [0] + [r["class_id"] for r in self.primitives], dtype="u1"
        )
        self.cameras = {}

    def visible(self, c, taxi):
        key = c["width"], c["height"]
        if key not in self.cameras:
            camera = Camera(self.cat, dict(c, ego_from_camera=np.eye(4)), task=True)
            self.cameras[key] = (
                camera,
                {
                    id(mat): obj["id"]
                    for mat, obj in zip(
                        camera.transforms, camera.instances, strict=True
                    )
                },
            )
        camera, identities = self.cameras[key]
        camera.K = np.asarray(c["K"])
        pose = np.asarray(c["world_from_camera"])
        pairs = set()
        for _, r, mat, _fraction in camera._potential(pose):
            pairs.add((r["key"] if mat is None else identities[id(mat)], r["key"]))
        return np.asarray(
            [False]
            + [
                (r["instance"], r["key"]) in pairs
                and (r["layer"] != "obstruction" or taxi)
                for r in self.primitives
            ],
            bool,
        )

    def nominate(self, key, c, taxi):
        task = "task-drive" if key.isdigit() else "task"
        gpu = DATA / task / self.v / (key + ".npz")
        geo = DATA / "geometry" / self.v / (key + ".npz")
        visible = self.visible(c, taxi)
        with np.load(gpu, allow_pickle=False) as a:
            z = a["depth_z_m"]
        with np.load(geo, allow_pickle=False) as a:
            first = a["depth_z_m"]
            mapping = self.mapping[a["geometry_id"]]
        observed = np.isfinite(z)
        partial = np.isfinite(first) & observed & (mapping > 0) & visible[mapping]
        good = np.zeros(z.shape, bool)
        good[partial] = np.abs(first[partial] - z[partial]) <= LIMIT
        ids = np.where(good, mapping, 0).astype("<u2")
        source = good.astype(np.uint8)
        # For optically skipped panes and LOD changes, query the narrow interval around the
        # measured forward depth using the exact same camera. Never snap to arbitrary nearest objects.
        y, x = np.where(observed & ~good)
        if len(x):
            pose = np.asarray(c["world_from_camera"])
            dirs = (
                np.c_[x + 0.5, y + 0.5, np.ones(len(x))]
                @ np.linalg.inv(c["K"]).T
                @ pose[:3, :3].T
            )
            native = z[y, x].astype(float)
            start = np.maximum(0.01, native - LIMIT - 0.00025)
            near = pose[:3, 3] + dirs * start[:, None]
            found = np.zeros(len(x), np.uint16)
            type_id = np.full(len(x), 6, "u1")
            conflict = np.zeros(len(x), bool)
            for level, tree in enumerate(self.queries):
                i, step, _, _ = tree.cast(near, dirs, taxi and level == 0)
                cand = np.where(i < 0, 0, i + self.bases[level] + 1)
                usable = visible[cand] & (np.abs((step + start) - native) <= LIMIT)
                conflict |= (
                    usable & (found > 0) & (self.labels[found] != self.labels[cand])
                )
                use = usable & (found == 0)
                found[use] = cand[use]
                type_id[use] = 2 + level
            type_id[conflict] = 5
            found[conflict] = 0
            ids[y, x] = found
            source[y, x] = type_id
        cls = self.labels[ids]
        assert np.array_equal(cls > 0, (source >= 1) & (source <= 4))
        assert not (cls == 16).any() or taxi
        file = self.root / (key + ".npz")
        write_rays(file, geometry_id=ids, class_id=cls, status=source)
        counts = np.bincount(source.ravel(), minlength=len(HOW))
        return dict(
            key=key,
            source_depth=digest(gpu),
            first=digest(geo),
            sha256=digest(file),
            status=counts.tolist(),
            cab=int((cls == 16).sum()),
        )


def deliver(v, control):
    m = Labeler(v)
    rows = []
    for k, c, actor in views():
        if control and k not in control:
            continue
        row = m.nominate(k, c, actor)
        rows.append(row)
        if (
            control
            or k in ("clear", "forward", "matched")
            or (k.isdigit() and int(k) % 50 == 0)
        ):
            print("FRAME", k, row["status"], row["cab"], flush=True)
    if control:
        return
    expected=list(views())
    assert len(rows)==len(expected) and sum(k.isdigit() for k,c,actor in expected)==528
    assert len({r["key"] for r in rows})==len(rows)
    scores = {}
    for label, group in [
        ("drive", [r for r in rows if r["key"].isdigit()]),
        ("inspection", [r for r in rows if not r["key"].isdigit()]),
    ]:
        counts = np.sum([r["status"] for r in group], axis=0)
        n = int(counts[1:].sum())
        coverage = float(counts[1:5].sum() / n)
        scores[label] = dict(
            frames=len(group),
            total=int(counts.sum()),
            native_depth=n,
            assigned_fraction_of_finite=coverage,
            counts=counts.tolist(),
        )
        print("DONE", v, label, counts.tolist(), coverage, flush=True)
    meta = read(D / "district.json" if v == "D" else A / "world/district.json")
    write(
        m.root / "index.json",
        dict(
            source=meta["id"],
            frames=rows,
            variant=v,
            summary=scores,
            classes=NAMES,
            tolerance_z_m=LIMIT,
            status=HOW,
            primitives=m.primitives,
            meaning="Candidate native centre sample labels derived from measured render Z, not a segmentation buffer. Class and geometry ID zero mean unsupported. geometry_id in this folder is one based, index primitives[id-1]. Not interchangeable with LOD0 geometry IDs.",
            rules=[
                "Retain the authored first hit only when both visible and within 5 mm of the RGB renderer Z. Omit the same translucent shop and transient groups as the platform.",
                "For remaining native Z cast again over a narrow interval against opaque models and the two instance levels within the native frustum. Keep the first candidate from each group. Different classes across eligible groups are marked ambiguous. Tiers can have overlapping coverage.",
                "The primitive ID is illustrative for coplanar or overlapping surfaces. Housing geometry is invariant across red, yellow and green, and uses its canonical name. Stored frame metadata gives the actual phase. Mixed RGB edges and off-axis returns are not ground truth.",
                "The original geometry folder still includes the first glass surface. No sensor samples or RGB pixels are changed.",
            ],
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("variant", choices=["A", "D"])
    p.add_argument("keys", nargs="*")
    opt = p.parse_args()
    deliver(opt.variant, opt.keys)
