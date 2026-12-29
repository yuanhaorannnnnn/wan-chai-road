"""One replayable measured-background pilot. Writes only below .artifacts/hk-pilot."""

from pathlib import Path
import argparse
import json
import tempfile
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from roadworld.district.geometry import primitives
from tools.build_city_district import assemble, write_json, tracks
from tools.city_compiler.inputs import Context
from tools.city_compiler.surfaces import Survey, SURFACES
from tools.city_compiler.overview import Overview
from tools.city_compiler.models import instances
from tools.city_compiler.geometry import jpeg, chunks
from .lights import bind
from .feet import fit_feet
from .forms import canopy
from tools.city_compiler.geometry import Mesh
from .source import OUT, BASE, S, REV, ROOT, archive
from .alignment import position, height, frame, TILES, drive_xy
from .background import project
from .street import road, frontages, railings, taxi, MOUTHS, TAXI_S, TAXI_Y, TAXI_HALF, junctions

SHARED = BASE / "_shared_props"
PROPS = {
    "bus_shelter": [(22, 7.24, 0), (262, 7.24, 0)],
    "streetlight_hk": [
        (s, k * 5.98, -90 * k)
        for s, k in [
            (8, 1),
            (32, -1),
            (58, 1),
            (74, -1),
            (101, 1),
            (119, -1),
            (143, 1),
            (170, -1),
            (199, 1),
            (222, -1),
            (242, 1),
            (261, -1),
            (287, 1),
        ]
    ],
    "tree_banyan_street": [
        (s, y, 0)
        for s, y in [
            (19, 7),
            (104, -7.33),
            (138, 6.92),
            (145, 8.55),
            (154, 8.64),
            (159, 8.65),
            (165, 7.15),
            (212, -7.25),
            (280, -8),
            (292, -8),
        ]
    ],
    "traffic_signal_mast": [(76, 5.92, -90), (167, 5.94, -90), (299, 5.93, -90)],
    "bollard": [(s, k * 5.93, 0) for s in [35, 49, 75, 144, 165, 298] for k in [-1, 1]],
    "bench": [(114, 7.64, 0), (222, 7.64, 0)],
}


def make_plan():
    base = json.loads((ROOT / "examples/cities/hk-island-north.plan.json").read_bytes())
    plan = {k: base[k] for k in ("schema", "crs", "origin_xy_m", "handedness", "traffic_convention")}
    plan.update(
        profile="fixture",
        id="hk-exterior-pilot",
        title="港島北岸 · 灣仔街段",
        entry_m=6.0,
        license="PlanD source terms pending redistribution review. Local inspection only.",
        credit="HKSAR Planning Department · inferred LHT alignment and reconstructed shopfronts",
        chapters=["西段街口", "彎道與巴士站", "東段街廓"],
        spacing_m=0.125,
        chunk_m=85.0,
        inputs=dict(frame="local", centerline_json="route.json", planimetrics_geojson="surfaces.geojson"),
        source_tiles=[archive(k).name for k in TILES],
        asset_catalog={},
        placements=[],
    )
    # The visible road axis includes extra geometry beyond both ends of the drive.
    s = np.arange(12.0, 293.01, 0.5)
    write_json(
        REV / "route.json",
        dict(
            points=np.column_stack((drive_xy(s), height(s))).tolist(),
            width_m=10.8,
            frame="local",
            evidence="inferred observation line from PlanD; not surveyed lane",
        ),
    )
    shapes = []

    def slab(a, b, lateral, r, kind):
        u = np.linspace(a, b, int((b - a) * 4) + 2)
        ring = np.vstack([position(u, lateral), position(u[::-1], r), position(a, lateral)])
        shapes.append(
            dict(
                type="Feature",
                properties=dict(kind=kind),
                geometry=dict(type="Polygon", coordinates=[ring.tolist()]),
            )
        )

    slab(0, 315, -5.47, 5.47, "roadbed")
    for side in [-1, 1]:
        last = 0
        for a, b, k in MOUTHS + [(315, 315, side)]:
            if k != side:
                continue
            if last < a:
                slab(last, a, 5.39 * side, 11.6 * side, "sidewalk")
                slab(last, a, 5.36 * side, 5.61 * side, "curb")
            if b > a:
                slab(a, min(b, 315), side * 5.28, side * 20, "roadbed")
            last = b
    write_json(REV / "surfaces.geojson", dict(type="FeatureCollection", features=shapes))
    catalog = json.loads((SHARED / "manifest.json").read_bytes())["asset_catalog"]
    for name, rows in PROPS.items():
        spec = catalog[name]
        plan["asset_catalog"][name] = dict(
            lods=[str(SHARED / k) for k in spec["lods"]], scale_m=spec["scale_m"]
        )
        points = []
        for s, y, angle in rows:
            _, d, _ = frame(s)
            a = float(np.degrees(np.arctan2(d[1], d[0])) + angle)
            points.append(
                dict(
                    type="Feature",
                    geometry=dict(type="Point", coordinates=position(s, y).tolist()),
                    properties=dict(angle_deg=a, station=s, lateral=y),
                )
            )
        path = f"{name}.geojson"
        write_json(REV / path, dict(type="FeatureCollection", features=points))
        plan["placements"].append(dict(asset=name, points_geojson=path))
    write_json(REV / "pilot.plan.json", plan)
    return plan


class Profile(Survey):
    def save(self, root, mesh):
        from .sensor import save

        return save(root, mesh, self.visual)

    def terrain(self, xy):
        s, _, d = project(xy)
        return height(np.clip(s, 0, 315)), np.zeros(len(s), "u2"), d


def catalog(ctx, w, survey, ortho, mesh, materials):
    layers = dict(ground=[], buildings=[], details=[], obstruction=[])
    pyramid = dict(schema="roadworld.survey-pyramid.v1", nodes={}, roots=[])
    for path in sorted(S.glob("*-PlanD.glb")):

        def add(p):
            raw = p.read_bytes()
            return w.asset("survey/" + p.name, raw, primitives(raw))

        layers["buildings"].append(add(path))
        r = add(path.with_name(path.name.replace("PlanD", "Capture")))
        k = path.stem
        pyramid["roots"].append(k)
        pyramid["nodes"][k] = dict(
            box=[v[:2] for v in r["bounds"]], levels=[dict(r, level=10)], children=[]
        )
    if not pyramid["roots"]:
        raise ValueError("run background first")
    for i, (label, color, _) in enumerate(SURFACES.values()):
        if not (materials == i).any():
            continue
        m = mesh.subset(materials == i)
        m.label, m.color = ("Asphalt" if i == 0 else label), color
        if i == 0:
            # Do not stretch the asphalt up the rasterised kerb. The raised
            # bevel has its own mesh; support still comes from the sparse grid.
            station, _, _ = project(m.xyz[:, :2])
            m.xyz[:, 2] = height(np.clip(station, 0, 315))
        for j, p in enumerate(chunks(m, ctx.width)):
            layers["ground"].append(w.model(f"ground/m{i}_{j}.glb", [p]))

    def emit(tag, g, layer="buildings"):
        layers[layer].append(w.model(f"models/{tag}.glb", list(g.meshes())))

    for i, g in enumerate(frontages()):
        emit(f"block_{i}", g)
    emit("markings", road(), "details")
    rails, bodies = railings()
    emit("barriers", rails)
    emit("returns", junctions())
    layers["obstruction"].append(w.model("models/taxi.glb", list(taxi())))
    families, props = instances(ctx, survey, w)
    # Retain the template and share one additional fine crown among instances.
    key = "tree_banyan_street"
    r = families[key][0]
    original = primitives((w.root / "city" / r["key"]).read_bytes())
    parts = [
        Mesh(
            p.xyz,
            p.indices,
            p.label,
            p.material["pbrMetallicRoughness"]["baseColorFactor"][:3],
            normals=p.normal,
            roughness=p.material["pbrMetallicRoughness"]["roughnessFactor"],
        )
        for p in original
    ]
    # The original family remains part of the catalogue and the instanced
    # high-detail family shares material definitions on the coarser tiers.
    new = [w.model("props/banyan_0.glb", parts + list(canopy(ctx.plan["asset_catalog"][key])))]
    for i in (1, 2):
        p = (w.root / "city" / families[key][i]["key"]).read_bytes()
        new.append(w.asset(f"props/banyan_{i}.glb", p, primitives(p)))
    families["banyan"] = new
    state = []

    def body(name, kind, s, lateral, z, size):
        xy, d, _ = frame(s)
        state.append(
            dict(
                id=name,
                kind=kind,
                center_m=[*position(s, lateral), height(s) + z],
                size_m=size,
                yaw_rad=float(np.arctan2(d[1], d[0])),
            )
        )

    for i, (s, lateral, z, a, b, c) in enumerate(bodies):
        body(f"rail-{i}", "guardrail", s, lateral, z, [a, b, c])
    body("taxi", "synthetic-parked", TAXI_S, TAXI_Y, TAXI_HALF[2], (np.array(TAXI_HALF) * 2).tolist())
    for p in props:
        if p["family"] == "bus_shelter":
            continue
        scale = p["scale_m"]
        if p["family"] == "bench":
            size = scale
        else:
            r = 0.35 if p["family"] == "tree_banyan_street" else 0.22
            size = [r, r, min(scale[2], 3.5)]
        state.append(
            dict(
                id=p["id"],
                kind=p["family"],
                center_m=(np.array(p["base_m"]) + [0, 0, size[2] / 2]).tolist(),
                size_m=size,
                yaw_rad=p["angle_rad"],
            )
        )
    for group in props:
        if group["family"] != "bus_shelter":
            continue
        # Three structural uprights, two seat supports and an opaque sign panel.
        a = group["angle_rad"]
        for idx, (u, v, width, depth, bottom, top) in enumerate(
            [
                (-1.87, 0.54, 0.2, 0.2, 0.0, 2.38),
                (0, 0.54, 0.2, 0.2, 0.0, 2.38),
                (1.87, 0.54, 0.2, 0.2, 0.0, 2.38),
                (-1.43, 0.19, 0.092, 0.22, 0.0, 0.438),
                (0.69, 0.19, 0.092, 0.22, 0.0, 0.438),
                (1.87, -0.073, 0.118, 1.15, 0.265, 2.195),
            ]
        ):
            xy = np.array(group["base_m"][:2]) + np.array(
                [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
            ) @ [u, v]
            base = group["base_m"][2]
            floor = ctx.surface.height_at(*xy) if not bottom else base + bottom
            cap = base + top
            state.append(
                dict(
                    id=group["id"] + "-post-" + str(idx),
                    kind="shelter-part",
                    center_m=[*xy, (floor + cap) / 2],
                    size_m=[width, depth, cap - floor],
                    yaw_rad=a,
                )
            )
    fit_feet(ctx, w, families, props)
    ctx.file("feet.json")
    for p in props:
        if p["family"] == "tree_banyan_street":
            p["family"] = "banyan"
    lights = bind(w, props, families, SHARED)
    write_json(REV / "scenario.json", lights)
    ctx.file("scenario.json")
    for i, s in enumerate([22, 262]):
        body(f"stop-{i}-post", "sign support", s + 3.1, 5.97, 1.61, [0.1, 0.1, 2.92])
    write_json(REV / "bodies.json", state)
    ctx.file("bodies.json")
    sky = np.linspace([55, 107, 168], [222, 234, 245], 256).astype("u1")
    textures = dict(
        dome=w.asset("textures/dome.jpg", jpeg(Image.fromarray(np.repeat(sky[:, None], 512, axis=1))))
    )
    rng = np.random.default_rng(335)
    grain = rng.normal(size=(1024, 1024))
    asphalt = (
        grain * 15
        + gaussian_filter(grain, 4, mode="wrap") * 59
        + gaussian_filter(grain, 27, mode="wrap") * 345
    )
    for name, arr in [
        ("asphalt_diff", np.clip(asphalt[:, :, None] + [91, 93, 96], 0, 255)),
        ("asphalt_rough", np.clip(asphalt[:, :, None] * 0.4 + [203] * 3, 0, 255)),
        ("asphalt_nor_gl", np.dstack([*np.gradient(asphalt), np.ones_like(grain) * 127]) + 128),
    ]:
        textures[name] = w.asset("textures/" + name + ".jpg", jpeg(Image.fromarray(arr.astype("u1"))))
    overview = Overview(ctx)
    overview.add(mesh)
    cover, size = overview.render()
    (w.root / "poster.jpg").write_bytes(cover)
    plates = dict(
        cover=dict(w.asset("plates/cover.jpg", cover), size=size, station=0.0, name=ctx.plan["title"])
    )
    breaks = np.linspace(0, ctx.length, 4).tolist()
    survey.visual = dict(
        schema="roadworld.district.v1",
        id=ctx.plan["id"],
        origin=ctx.origin.tolist(),
        layers=layers,
        light=dict(azimuth_from_east_deg=315.0, altitude_deg=63.0),
        trees=families,
        instances=props,
        survey=pyramid,
        tracks=tracks(ctx, w),
        textures=textures,
        plates=plates,
        chapters=[
            dict(name=n, from_m=a, to_m=b, focus_m=(a + b) / 2)
            for n, a, b in zip(ctx.plan["chapters"], breaks, breaks[1:])
        ],
        experiment=dict(pilot_signals=lights, kind="kinematic-preview", physics_recorded=False),
    )

    return survey.visual


def build(dest):
    ctx = Context(make_plan(), REV)
    for k in TILES:
        ctx.file(archive(k))
    for path in [REV / "mask.json", REV / "alignment.csv", *REV.glob("mask-*.npz")]:
        ctx.file(path)
    if dest.exists():
        raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=S) as t:
        meta = assemble(ctx, Path(t), survey_factory=Profile, catalogue_builder=catalog)
        print(meta)
        Path(t).rename(dest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--name", default="world")
    args = cli.parse_args()
    build(OUT / args.name)
