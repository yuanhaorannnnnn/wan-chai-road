"""Development part cache, kept outside the immutable input package. Works in the Blender interpreter."""

from .base import A, CACHE, read, write, digest

PACK = CACHE / "parts"
GROUPS = [
    "survey",
    "ground",
    "rails",
    "street",
    "shells",
    "facades",
    "retail",
    "props",
    "trees",
    "cab",
    "loose",
    "deep",
    "motor",
    "yards",
]


def save(group, sequence):
    import time
    import numpy as np
    from .mesh import G, glb_rgb
    from roadworld.district.geometry import primitives

    t = time.monotonic()
    stores = []
    for layer, key, geo in sequence:
        if isinstance(geo, bytes):
            data = geo
        else:
            parts = list(geo.meshes()) if isinstance(geo, G) else list(geo)
            if not parts:
                continue
            data = glb_rgb(parts)
        sub = primitives(data)
        v = sum(len(p.xyz) for p in sub)
        f = sum(len(p.indices) for p in sub)
        row = dict(
            key=key + ".glb",
            faces=f,
            vertices=v,
            bytes=len(data),
            materials=sorted({p.label for p in sub}),
            bounds=[
                np.min([p.xyz.min(0) for p in sub], 0).tolist(),
                np.max([p.xyz.max(0) for p in sub], 0).tolist(),
            ],
        )
        assert row["bytes"] < 64 * 1024**2, (group, row["key"], row["bytes"])
        path = PACK / row["key"]
        path.parent.mkdir(exist_ok=True, parents=True)
        path.with_suffix(".part").write_bytes(data)
        path.with_suffix(".part").replace(path)
        row["sha256"] = digest(path)
        stores.append([layer, row])
    write(PACK / (group + ".json"), stores)
    print(
        "built",
        group,
        len(stores),
        sum(r["faces"] for _, r in stores),
        "faces",
        int(sum(r["bytes"] for _, r in stores) / 1048576),
        "MiB",
        round(time.monotonic() - t, 2),
        "s",
        flush=True,
    )


def compiled():
    for group in GROUPS:
        file = PACK / (group + ".json")
        if file.is_file():
            yield group, read(file)


class Preview:
    """Mix in components for local drafting. Final renders use Catalogue from the installed D directory."""

    def __init__(self, production=False):
        self.doc = read(A / "world/district.json")
        layers = self.doc["layers"]
        trees = self.doc["trees"]
        self.keys = set()
        self.groups = dict(compiled())
        if production and set(self.groups) != set(GROUPS):
            raise ValueError("missing " + str(set(GROUPS) - set(self.groups)))

        def erase(layer, cond):
            layers[layer] = [r for r in layers[layer] if not cond(r["key"])]

        if "ground" in self.groups:
            layers["ground"] = []
            layers["details"] = []
        if "survey" in self.groups:
            erase("buildings", lambda k: k.startswith("survey/"))
        if "cab" in self.groups:
            layers["obstruction"] = []
        if "rails" in self.groups:
            erase("buildings", lambda k: "barriers" in k)
        if "street" in self.groups:
            erase("buildings", lambda k: "returns" in k)
        if "facades" in self.groups or "retail" in self.groups:
            erase("buildings", lambda k: "block_" in k)
        for group, rows in self.groups.items():
            for layer, r in rows:
                if r["key"] in self.keys:
                    raise ValueError("duplicate part " + r["key"])
                self.keys.add(r["key"])
                if layer.startswith("inst/"):
                    _, family, lod = layer.split("/")
                    if family not in trees:
                        trees[family] = [None, None, None]
                    trees[family][int(lod)] = r
                elif layer == "survey":
                    continue
                else:
                    layers[layer].append(r)
        if "trees" in self.groups:
            for i, ob in enumerate(self.doc["instances"]):
                if ob["family"] == "banyan":
                    ob["family"] = "ficus" + str(
                        2
                        if ob["id"]
                        in {
                            "tree_banyan_street-16",
                            "tree_banyan_street-22",
                            "tree_banyan_street-23",
                            "tree_banyan_street-24",
                        }
                        else i % 2
                    )
        if "parked-red-cab" in trees:
            trees["parked-red-cab"][0] = layers["obstruction"][0]
        used = {e["family"] for e in self.doc["instances"]} | {
            "mast-red",
            "mast-green",
            "mast-yellow",
            "parked-red-cab",
        }
        self.doc["trees"] = {k: t for k, t in trees.items() if k in used}

    def read(self, row):
        return (
            (PACK if row["key"] in self.keys else A / "world/city") / row["key"]
        ).read_bytes()


def preview():
    return Preview()


if __name__ == "__main__":
    from importlib import import_module
    import sys

    for task in sys.argv[1:] or GROUPS:
        module = import_module(__package__ + "." + task)
        save(task, module.build())
