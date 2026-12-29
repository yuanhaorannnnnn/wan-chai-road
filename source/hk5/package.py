"""Compile the model into an isolated Roadworld district. Rebind inputs, never alter the A catalogue."""

from pathlib import Path
import shutil
from .base import A, D, STOCK, CACHE, STUDY, read, digest

MAPS = {
    "asphalt_diff": "clean_asphalt_diff_2k.jpg",
    "asphalt_rough": "clean_asphalt_rough_2k.jpg",
    "asphalt_nor_gl": "clean_asphalt_nor_gl_2k.jpg",
    "worn_diff": "worn_asphalt_diff_2k.jpg",
    "dome": "dome.jpg",
}

for key, stock in [
    ("grass", "aerial_grass_rock"),
    ("bark", "bark_brown_02"),
    ("wood", "brown_planks_04"),
]:
    for suffix in ("diff", "rough", "nor_gl"):
        MAPS[key + "_" + suffix] = stock + "_" + suffix + "_1k.jpg"
MAPS["sky"] = "kloppenheim_03_puresky_1k.hdr"


def playback(doc):
    # Like the street lamps and signal heads, keep all three authored vehicle
    # levels in the district's prop catalogue. The baseline trajectory is clear.
    family = "parked-red-cab"
    assert doc["trees"][family][0]["key"] == doc["layers"]["obstruction"][0]["key"]
    doc["layers"]["obstruction"] = []
    doc["experiment"]["parked_vehicle"] = dict(
        family=family,
        default_visible=False,
        space="Roadworld local metres",
        transform="world baked",
        obstacle="taxi",
        note="Activate this vehicle and its collider together. Never on the clear traverse.",
    )
    doc["experiment"]["comparison"] = {
        "runs": {k: {"events": []} for k in ("approach", "early_brake")},
        "crossing": {"runs": {k: [] for k in ("approach", "early_brake")}},
        "status": "unsupported",
        "note": "kinematic tracks, no measured merge or crossing event",
    }
    doc["reference"] = dict(
        horizontal="HK 1980 Grid (EPSG:2326)", vertical="PlanD source Z + fitted road"
    )
    doc["summary"] = dict(
        trees=len([i for i in doc["instances"] if i["family"].startswith("ficus")])
    )
    return doc


def graphics(cat):
    maps = {}
    for k, filename in MAPS.items():
        p = STOCK / filename
        key = f"textures/{k}" + p.suffix
        maps[key] = p
        cat.doc["textures"][k] = dict(key=key, sha256=digest(p), bytes=p.stat().st_size)
    read0 = cat.read
    cat.read = lambda r: maps[r["key"]].read_bytes() if r["key"] in maps else read0(r)
    nodes = {}
    for label, r in cat.groups["survey"]:
        if label != "survey":
            continue
        k = Path(r["key"]).stem.replace("Capture", "PlanD")
        nodes[k] = dict(
            box=[v[:2] for v in r["bounds"]], levels=[dict(r, level=10)], children=[]
        )
    cat.doc["survey"] = dict(
        schema="roadworld.survey-pyramid.v1", nodes=nodes, roots=list(nodes)
    )
    return cat


def install(root, poster, album=False, refined=False):
    if album and not refined:
        raise ValueError("the R5 album requires the registered dense surface")
    from .edition import bind, seal
    from tools.build_city_district import Writer, write_json
    from roadworld.district.package import linked_inputs
    from roadworld.worlds import read_package
    from .transfer import Installed
    from PIL import Image
    from tools.city_compiler.geometry import jpeg

    if root.exists():
        raise FileExistsError("choose a fresh install path: " + str(root))
    root.mkdir(parents=True)
    base = A / "world"
    current = read(base / "manifest.json")
    src = graphics(Installed())
    doc = playback(src.doc)
    label = "hk-wan-chai-282-r5"
    title = "香港 · 灣仔道  /  R5"
    credit = "HKSAR Planning Department survey · inferred alignment, synthetic street, shops, lights and service vehicles"
    current.update(id=label, title=title)
    doc["id"] = label
    # Refer only to self-contained assets. Physical and calibration input hashes stay identical to A.
    for file in ["calibration.json", "contact_mesh.npz", "coverage.npz"]:
        shutil.copyfile(base / file, root / file)
    sensor=CACHE/("refined" if refined else "sensor")
    current["lidar"]=read(sensor/"lidar.json")
    shutil.copyfile(sensor/"visible_surface.npz",root/"visible_surface.npz")
    w = Writer(root)
    if album:
        bind(doc, w, root)
    else:
        cover = Image.open(poster)
        raw = jpeg(cover)
        (root / "poster.jpg").write_bytes(raw)
        doc["plates"] = {}
        doc["plates"]["cover"] = dict(
            w.asset("plates/cover.jpg", raw),
            size=list(cover.size),
            station=0.0,
            name=title,
        )
    for row in [
        *(x for v in doc["layers"].values() for x in v),
        *(x for v in doc["trees"].values() for x in v),
        *doc["tracks"].values(),
        *doc["textures"].values(),
        *(x for v in doc["survey"]["nodes"].values() for x in v["levels"]),
    ]:
        content = src.read(row)
        v = w.asset(row["key"], content)
        if any(row[x] != v[x] for x in v):
            raise ValueError("manifest mismatch for " + row["key"])
    origin = read(base / "provenance.json")
    meta = origin["plan"]
    meta.update(id=label, title=title, credit=credit)
    origin["credit"] = credit
    origin.update(
        geometric_pilot="R5. An original model of the full inferred Wan Chai Road observation path, 282.034 m.",
        stationary_occluders=read(STUDY / "vehicle-fixtures.json"),
        additional_physics="For obstacles and shop shells use the matching D/roadside extension. Do not double load equivalent shapes.",
        input_world_manifest=digest(base / "manifest.json"),
        raw_survey_tiles=read(A / "review/sources.json"),
        surface_materials=read(STUDY / "transfer.json"),
        station_checks=read(STUDY / "stops.json"),
        rendering="stock Roadworld district, daylight radiance attribute at vertices, sky and direct sun at runtime, empty thin shop glass in native pass",
        synthetic_components=[
            "lane hypothesis",
            "static occlusion and lighting",
            "near buildings and all storefronts",
            "station fittings and trees",
            "optional red taxi",
            "two box trucks, three vans and six scooters as stationary geometry",
            "shopfront stock, maintenance scaffold, service bays, street lighting, weathering",
            "timed signals",
            "opaque return surface",
        ],
        script_sha256={
            p.name: digest(p) for p in sorted(Path(__file__).parent.glob("*.py"))
        },
        texture_sha256={
            p.name: digest(p) for p in sorted(STOCK.glob("*")) if p.is_file()
        },
    )
    write_json(root / "provenance.json", origin)
    sha = {p.name: digest(p) for p in sorted(root.iterdir()) if p.is_file()}
    current["derived_sha256"] = sha
    current["district"].update(asset_bytes=w.size, asset_count=w.count, label=credit)
    # synthetic=False is the district schema's measured-input registration flag.
    # Store the separate authored status and its boundaries alongside it.
    current["source"].update(
        dataset=credit,
        source_id=label,
        sha256=sha["provenance.json"],
        appearance_synthetic=True,
        alignment_inferred=True,
        observations_are_ground_truth=False,
    )
    doc.update(
        meta=current["district"],
        bindings=linked_inputs(current),
        proof=dict(source_inventory_sha256=sha["provenance.json"]),
    )
    seal(doc, album, refined)
    write_json(root / "district.json", doc)
    sha["district.json"] = digest(root / "district.json")
    write_json(root / "manifest.json", current)
    pack = read_package(root, None)
    directory = STUDY / "catalogue"
    if not album:
        tag='refined' if refined else 'working'
        for name in ("district","manifest"):
            shutil.copyfile(root/f"{name}.json",directory/f"{tag}.{name}.json")
    print(
        "INSTALLED",
        pack.manifest["id"],
        w.count,
        w.size,
        digest(root / "manifest.json"),
        flush=True,
    )


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser()
    cli.add_argument("--poster", type=Path)
    cli.add_argument("--album", action="store_true")
    cli.add_argument("--refined", action="store_true")
    cli.add_argument("--root", type=Path, default=D)
    cfg = cli.parse_args()
    if not cfg.album and not cfg.poster:
        cli.error("provide --poster or --album")
    install(cfg.root, cfg.poster, cfg.album, cfg.refined)
