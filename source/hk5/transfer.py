"""Compile a fixed daylight appearance for the stock native renderer, retaining physical source values.
Only view-independent light is encoded; geometric registration, indices, normals, instances are unchanged.
"""

from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import json
import struct
import numpy as np
from roadworld.district.geometry import _glb, primitives
from .base import CACHE, STOCK, STUDY, read, write, digest
from .cache import PACK, Preview
from hashlib import sha256

FIELD = CACHE / "radiance"
COMPILED = CACHE / "compiled"


def original(raw):
    """Read authoring values from unmodified or runtime compiled GLBs (works in the bpy interpreter)."""
    parts = primitives(raw)
    if not any("hk_ad" in p.tags for p in parts):
        return parts
    doc, bin0 = _glb(raw)

    def buf(j):
        v = doc["bufferViews"][doc["accessors"][j]["bufferView"]]
        return bin0[v["byteOffset"] : v["byteOffset"] + v["byteLength"]]

    out = []
    for p, entry in zip(parts, doc["meshes"][0]["primitives"]):
        t = p.tags.get("hk_ad")
        if not t:
            out.append(p)
            continue
        a = entry["attributes"]
        c = (
            np.frombuffer(buf(a["_REFLECTANCE"]), np.uint8).reshape(-1, 4)
            if "_REFLECTANCE" in a
            else p.colors
        )
        attrs = dict(label=t["name"], colors=c)
        if "_ROAD_COORD" in a:
            uv = np.frombuffer(buf(a["_ROAD_COORD"]), "<f4").reshape(-1, 2)
            attrs.update(uv=uv, photo=None, texture_type=None)
        out.append(replace(p, **attrs))
    return tuple(out)


def encode(doc, data):
    doc["buffers"][0]["byteLength"] = len(data)
    b = json.dumps(
        doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode()
    b += b" " * (-len(b) % 4)
    return (
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(b) + len(data), len(b), b"JSON")
        + b
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )


def addbytes(doc, bin0, values):
    i = len(doc["bufferViews"])
    doc["bufferViews"].append(
        dict(buffer=0, byteOffset=len(bin0), byteLength=len(values))
    )
    bin0.extend(values)
    bin0.extend(b"\x00" * (-len(bin0) % 4))
    return i


def accessor(doc, bin0, vals, kind):
    normalized = kind == "VEC4"
    v = addbytes(
        doc, bin0, np.asarray(vals, dtype="u1" if normalized else "<f4").tobytes()
    )
    doc["accessors"].append(
        dict(
            bufferView=v,
            count=len(vals),
            componentType=5121 if normalized else 5126,
            type=kind,
            normalized=normalized,
        )
    )
    return len(doc["accessors"]) - 1


@lru_cache(maxsize=4)
def load_texture(filename):
    import cv2

    return cv2.imread(str(STOCK / filename))


def binder(tile, p):
    """Albedo atlas from metric coordinates and the same two open scanned surfaces used in Cycles."""
    import cv2

    cv2.setNumThreads(2)
    s0 = -7 + 48 * tile
    # 75 texels per metre. Unwrap one 48 m interval minus an inset for clamped edges.
    w, h = 3600, 816
    x, y = np.meshgrid(
        s0 + (np.arange(w, dtype="f4") + 0.5) * (48 / w),
        5.44 - (np.arange(h, dtype="f4") + 0.5) * (10.88 / h),
    )

    def tex(f, x, y):
        data = load_texture(f)
        # Remap internally quantises texels to int16. Wrap in the unit square before scaling.
        return cv2.remap(
            data,
            np.remainder(x, 1.0) * data.shape[1],
            np.remainder(y, 1.0) * data.shape[0],
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_WRAP,
        ).astype("f4")

    m = tex("lane-response.png", (x + 8) / 336, (7 - y) / 14) / 255.0
    u = tex("clean_asphalt_diff_2k.jpg", x * 0.299, y * 0.299)
    v = tex("asphalt_02_diff_2k.jpg", x * 0.168 - y * 0.109, y * 0.168 + x * 0.109)
    grain = np.random.default_rng(442 + tile).normal(0.0, 5.0, x.shape).astype("f4")
    direct = u * 0.77 + v * 0.23
    level = (
        0.928 + 0.396 * m[:, :, 2] - 0.231 * m[:, :, 0] + 0.112 * (m[:, :, 1] - 0.51)
    )
    asphalt = direct * level[:, :, None] + grain[:, :, None]
    image = cv2.imencode(
        ".jpg", np.clip(asphalt, 0, 255).astype("u1"), [cv2.IMWRITE_JPEG_QUALITY, 95]
    )[1]
    uv = p.uv.copy()
    uv[:, 0] = np.clip((uv[:, 0] * 336 - 8 - s0) / 48, 0.000139, 0.999861)
    uv[:, 1] = np.clip((uv[:, 1] * 14 - 1.56) / 10.88, 0.000613, 0.999387)
    return uv, image.tobytes()


def response(p, L, key):
    # Linear response in the restricted shader. Suppress dark edge seams on small fillets
    # by a short one-ring average. The primary sun is shaded dynamically by Roadworld.
    c = (
        p.colors[:, :3].astype("f4") / 255.0
        if p.colors is not None
        else np.ones((len(p.xyz), 3), "f4")
    )
    if L is None:
        return c
    L = L.astype("f4")
    f = p.indices
    local_light = L.clip(0.0, 3.5)
    # Remove isolated spikes without sharing anything across disjoint surfaces or angles.
    adjacent = local_light[f].mean(1)
    i = f.reshape(-1)
    weight = np.maximum(np.bincount(i, minlength=len(c)), 1)
    mean = np.stack(
        [
            np.bincount(i, np.repeat(channel, 3), minlength=len(c)) / weight
            for channel in adjacent.T
        ],
        1,
    )
    field = local_light * 0.53 + 0.47 * mean
    if p.label == "Asphalt":
        return np.clip(0.26 + 1.132 * field, 0.17, 1.0)
    if p.label in (
        "Fluor",
        "Box",
        "Sign",
        "Lit",
        "LED",
        "Face",
        "Poster",
        "Cabinet",
        "Label",
    ):
        return c
    if p.label in ("Glass", "Mirror", "Glaze"):
        return c * np.clip(0.418 + field * 1.67, 0.394, 1.11)
    if p.label in ("Paint", "Puddle", "Drain", "Repair", "Coal", "Tar"):
        return c * np.clip(0.461 + field, 0.43, 1.04)
    if p.label in ("Alloy", "Steel", "Chrome", "Iron"):
        return c * np.clip(0.221 + np.power(field, 0.679) * 1.99, 0.193, 1.31)
    if key.startswith(("retail/", "occupation/")):
        tone = 0.172 + np.power(field, 0.682) * 2.371
    else:
        tone = 0.136 + np.power(field, 0.678) * 2.057
    return c * np.clip(tone, 0.136, 2.8) * [1.087, 1.0, 0.879]


def compile_part(key, raw):
    if key.startswith("survey/"):
        if "PlanD" not in key:
            return raw
        from tools.city_compiler.geometry import Mesh, glb

        p = primitives(raw)[0]
        # Both sizes are supplied by the same survey; only distant surfaces use this atlas.
        a = primitives((PACK / key.replace("PlanD", "Capture")).read_bytes())[0]
        return glb(
            [
                Mesh(
                    p.xyz,
                    p.indices,
                    "PlanD",
                    uv=p.uv,
                    normals=p.normal,
                    photo=bytes(a.photo),
                )
            ]
        )
    doc, base = _glb(raw)
    data = bytearray(base)
    path = FIELD / (key + ".npy")
    light = np.load(path) if path.exists() else None
    offset = 0
    for ob, p in zip(doc["meshes"][0]["primitives"], primitives(raw)):
        n = len(p.xyz)
        attrs = ob["attributes"]
        mat = doc["materials"][ob["material"]]
        pbr = mat["pbrMetallicRoughness"]
        ob.setdefault("extras", {})["hk_ad"] = dict(
            name=p.label, static_diffuse=light is not None
        )
        if p.label == "Glass" and key.startswith(
            ("retail/", "props/bus_shelter", "blocks/return", "expansion/return")
        ):
            # Native camera explicitly skips the transmission skin. Its interior is the actual mesh.
            mat["name"] = "Glazing"
            mat["alphaMode"] = "BLEND"
            pbr["baseColorFactor"][3] = 0.185
        if p.label == "Glass":
            mat.setdefault("extensions", {})["KHR_materials_transmission"] = dict(
                transmissionFactor=0.69
            )
            if "KHR_materials_transmission" not in doc.setdefault("extensionsUsed", []):
                doc["extensionsUsed"].append("KHR_materials_transmission")
        if p.label == "Taxi":
            mat.setdefault("extensions", {})["KHR_materials_clearcoat"] = dict(
                clearcoatFactor=0.94, clearcoatRoughnessFactor=0.076
            )
            if "KHR_materials_clearcoat" not in doc.setdefault("extensionsUsed", []):
                doc["extensionsUsed"].append("KHR_materials_clearcoat")
        per_vertex = light[offset : offset + n] if light is not None else None
        offset += n
        if (light is None or p.colors is None) and p.label != "Asphalt":
            continue
        if "COLOR_0" in attrs:
            attrs["_REFLECTANCE"] = attrs["COLOR_0"]
        res = response(p, per_vertex, key)
        if p.label == "Asphalt" and key.startswith("road/lane_"):
            mat["name"] = "RoadCourse"
            uv, photo = binder(int(Path(key).stem.rsplit("_", 1)[1]), p)
            attrs["_ROAD_COORD"] = attrs["TEXCOORD_0"]
            attrs["TEXCOORD_0"] = accessor(doc, data, uv, "VEC2")
            doc.setdefault("images", []).append(
                dict(bufferView=addbytes(doc, data, photo), mimeType="image/jpeg")
            )
            doc.setdefault("textures", []).append(dict(source=len(doc["images"]) - 1))
            pbr["baseColorTexture"] = dict(index=len(doc["textures"]) - 1)
        rgb = (res * 255 + 0.5).clip(1, 255).astype("u1")
        attrs["COLOR_0"] = accessor(
            doc, data, np.c_[rgb, np.full(n, 255, "u1")], "VEC4"
        )
    if light is not None and len(light) != offset:
        raise ValueError((key, len(light), offset))
    return encode(doc, data)


class Installed(Preview):
    def __init__(self):
        super().__init__(True)
        self.compiled = read(COMPILED / "records.json")

        def update(obj):
            if isinstance(obj, dict):
                if "key" in obj and obj["key"] in self.compiled:
                    obj.update(self.compiled[obj["key"]])
                else:
                    for v in obj.values():
                        update(v)
            elif isinstance(obj, list):
                for v in obj:
                    update(v)

        update(self.doc)
        update(self.groups)

    def read(self, row):
        if row["key"] in self.compiled:
            return (COMPILED / row["key"]).read_bytes()
        return super().read(row)


def compile_all(strict=True):
    cat = Preview(True)
    stats = {}
    checked = 0
    if strict:
        record = read(STUDY / "radiance.json")
        parts = {r["key"]: r["sha256"] for rows in cat.groups.values() for _, r in rows}
        if record["scene_parts"] != parts:
            raise ValueError("scene changed, rerun the light pass")
        for k, v in record["baked"].items():
            if digest(FIELD / (k + ".npy")) != v:
                raise ValueError("stale radiance for " + k)
    for group, rows in cat.groups.items():
        for layer, record in rows:
            k = record["key"]
            dst = COMPILED / k
            dst.parent.mkdir(parents=True, exist_ok=True)
            neutral = cat.read(record)
            if (
                strict
                and not k.startswith(("survey/", "props/", "models/"))
                and not (FIELD / (k + ".npy")).exists()
            ):
                raise FileNotFoundError("unbaked " + k)
            if strict and sha256(neutral).hexdigest() != parts[k]:
                raise ValueError("stale neutral " + k)
            raw = compile_part(k, neutral)
            dst.write_bytes(raw)
            stats[k] = dict(
                bytes=len(raw),
                sha256=sha256(raw).hexdigest(),
                materials=sorted({p.label for p in primitives(raw)}),
            )
            r = original(raw)
            src = primitives(neutral)
            assert len(r) == len(src)
            for x, y in zip(r, src):
                assert x.label == y.label and all(
                    np.array_equal(getattr(x, v), getattr(y, v))
                    for v in ("xyz", "indices", "normal", "uv", "colors")
                ), (k, x.label, y.label)
                if not k.startswith("survey/"):
                    assert x.photo == y.photo, (k, x.label)
                checked += len(y.indices)
        print("compiled", group, len(rows), "assets", flush=True)
    write(COMPILED / "records.json", stats)
    write(
        STUDY / "transfer.json",
        dict(
            assets=len(stats),
            triangles=checked,
            vertices_normals_indices_uv_base_colors="identical to neutral authoring values after readback",
            registration="The physical authoring data use _REFLECTANCE and _ROAD_COORD where COLOR_0 and TEXCOORD_0 carry baked illumination and the albedo atlas.",
            remote_surfaces="The PlanD perimeter has the same registration and uses the lower resolution original survey atlas in both runtime and master.",
        ),
    )


if __name__ == "__main__":
    compile_all()
