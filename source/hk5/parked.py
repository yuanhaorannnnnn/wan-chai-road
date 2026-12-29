"""Registered lighting for the optional stationary cab.

The clear catalogue remains authoritative. Only RGB vertex coefficients can change.
Both the base and the replacement are digest checked. No projection, depth offset,
ground plane or billboard is introduced. No texture or geometry changes.
"""

from hashlib import sha256
import numpy as np
from roadworld.district.geometry import primitives, _glb
from .base import A, OUT, digest, read, write
from .probe import Trace, catalogue
from .transfer import encode

DIR = OUT / "D" / "parked"
MANIFEST = DIR / "lighting.json"
CAB = "models/taxi.glb"


def visibility(tree, v, n, count, radius):
    # A point on the unit sphere + the unit normal gives a cosine-weighted hemisphere.
    q = np.arange(count)
    c = (q + 0.5) * 2 / count - 1
    a = q * 2.399963229728653
    r = np.sqrt(1 - c * c)
    strata = np.asarray(np.stack([np.cos(a) * r, np.sin(a) * r, c], -1), "f4")
    answer = []
    for i in range(0, len(v), 1536):
        p = v[i : i + 1536].astype("f4")
        w = n[i : i + 1536].astype("f4")
        d = w[:, None, :] + strata
        d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1.0e-7)
        origins = np.repeat(p + w * 0.0016, count, 0)
        res = tree.run(origins, d.reshape(-1, 3), output=1)
        dist = res["tfar"].reshape(len(w), count)
        near = np.clip(1.0 - np.minimum(dist, radius) / radius, 0.0, 1.0)
        clipped = np.where(res["geomID"].reshape(dist.shape) < 0, 0.0, near)
        answer.append(1.0 - np.mean(clipped * clipped, axis=1))
    return np.concatenate(answer)


def shade(tree, key, source, center):
    prim = primitives(source)
    doc, block = _glb(source)
    data = bytearray(block)
    total = 0
    lows = []
    for p, ob in zip(prim, doc["meshes"][0]["primitives"], strict=True):
        idx = ob["attributes"].get("COLOR_0")
        if idx is None or p.label in ("Lit", "Poster", "Face", "Decal", "LED", "Ink"):
            continue
        a = doc["accessors"][idx]
        assert a["type"] == "VEC4" and a["componentType"] == 5121 and a["normalized"]
        view = doc["bufferViews"][a["bufferView"]]
        color = np.frombuffer(
            data,
            count=len(p.xyz) * 4,
            dtype="u1",
            offset=view.get("byteOffset", 0) + a.get("byteOffset", 0),
        ).reshape(-1, 4)
        if key == CAB:
            light = visibility(tree, p.xyz, p.normal, 176, 1.6)
            # The only provided shader uses view-dependent sky reflection on glass.
            # Retain that response. Darkening is strongest at cavities and tyres.
            if p.label in ("Glass", "Glaze", "Mirror"):
                factor = 0.259 + 0.29 * light
            else:
                factor = 0.155 + 0.99 * np.maximum(light, 0.0) ** 1.56
                if p.label == "Taxi":
                    factor *= np.clip(0.984 + 0.217 * p.normal[:, 2], 0.58, 1.23)
                if p.label in ("Tyre", "Rubber"):
                    factor = 0.7 + 0.342 * light
                if p.label in ("Alloy", "Steel", "Chrome"):
                    factor *= 0.81
            mask = np.arange(len(color))
        else:
            r = np.linalg.norm(p.xyz[:, :2] - center, axis=1)
            mask = np.flatnonzero((r < 7.2) & (p.normal[:, 2] > 0.02))
            if not len(mask):
                continue
            light = visibility(tree, p.xyz[mask], p.normal[mask], 320, 8.0)
            factor = np.clip(0.029 + 0.971 * light**1.79, 0.028, 1.0)
        tint = color[mask, :3].astype("f4") * factor[:, None]
        color[mask, :3] = np.clip(tint + 0.5, 0.0, 255.0).astype("u1")
        total += len(mask)
        lows.append(float(np.min(factor)))
    if total == 0:
        return None
    result = encode(doc, data)
    for a, b in zip(prim, primitives(result), strict=True):
        assert a.label == b.label and a.material == b.material and a.photo == b.photo
        assert all(
            np.array_equal(getattr(a, f), getattr(b, f))
            for f in ["xyz", "indices", "uv", "normal"]
        )
        if a.colors is not None:
            assert np.array_equal(a.colors[:, 3], b.colors[:, 3])
    return result, total, float(min(lows))


def compile_parked():
    cat = catalogue("D", False)
    tr = Trace(cat)
    cab = next(r for r in read(A / "review/bodies.json") if r["id"] == "taxi")
    center = np.array(cab["center_m"][:2])
    rows = []
    for r in (
        cat.doc["layers"]["ground"]
        + cat.doc["layers"]["details"]
        + cat.doc["layers"]["obstruction"]
    ):
        key = r["key"]
        if key != CAB and not key.startswith("road/"):
            continue
        if "basecourse" in key or "footway" in key or "mouths" in key:
            continue
        lo, hi = np.array(r["bounds"])[:, :2]
        if np.linalg.norm(center - np.clip(center, lo, hi)) > 7.21:
            continue
        result = shade(tr.actor, key, cat.read(r), center)
        if result is None:
            continue
        raw, count, low = result
        target = DIR / key
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(raw)
        rows.append(
            dict(
                key=key,
                source_sha256=r["sha256"],
                bytes=len(raw),
                sha256=digest(target),
                queried_vertices=count,
                min_factor=low,
            )
        )
        print("SHADE", key, len(raw), count, low, flush=True)
    assert any(r["key"] == CAB for r in rows)
    assert any(r["key"] == "road/lane_3.glb" for r in rows)
    write(
        MANIFEST,
        dict(
            schema="hk_ad.stationary-visibility.v1",
            body=cab,
            rows=rows,
            note="Optional static exposure. Cosine-weighted ambient visibility to the actual vehicle mesh (320 samples on the road and 176 for the car) with distance attenuation. Only RGB vertex data vary. Not valid for moving actors. Not used by Cycles, physics or LiDAR.",
        ),
    )


def apply(cat):
    """Register the parked state in a private transient camera catalogue, never the signed source."""
    from roadworld.district.package import verified

    if not cat.doc["layers"].get("obstruction"):
        raise ValueError("select the parked actor first")
    manifest = read(MANIFEST)
    assert manifest["body"] == next(
        r for r in read(A / "review/bodies.json") if r["id"] == "taxi"
    )
    patch = {m["key"]: m for m in manifest["rows"]}
    by_key = {}
    for rows in cat.doc["layers"].values():
        for row in rows:
            if row["key"] not in patch:
                continue
            update = patch[row["key"]]
            if row["sha256"] != update["source_sha256"]:
                raise ValueError("mismatched car or ground")
            # Read the original digest before registering the second verified state.
            if sha256(cat.read(row)).hexdigest() != update["source_sha256"]:
                raise ValueError("source changed")
            row.update(sha256=update["sha256"], bytes=update["bytes"])
            by_key[row["key"]] = row
    if set(patch) != set(by_key):
        raise ValueError("parked visibility table not complete")
    base = cat.read

    def view(row):
        key = row["key"]
        if key not in by_key:
            return base(row)
        if row != by_key[key]:
            raise ValueError("unknown lighting state")
        return verified(DIR, row)

    cat.read = view
    return digest(MANIFEST)


if __name__ == "__main__":
    compile_parked()
