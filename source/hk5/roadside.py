"""Optional D roadside collision geometry. Leaves the fixed A/D support and replay untouched."""

from collections import Counter
from pathlib import Path
import math
import argparse
import os
import numpy as np
from scipy.spatial import cKDTree
from roadworld.district.geometry import primitives
from roadworld.physics import PhysXVehicle, library_path
from roadworld.scene import RoadSurface
from tools.hk_pilot.alignment import drive_xy, frame, position, height
from .base import H, D, OUT, STUDY, read, write, digest
from .probe import write_rays

ROAD = OUT / "D"
ROOT = ROAD / "roadside"
EVIDENCE = STUDY / "physics" / "roadside"
SKIN = ROOT / "shell.npz"
FIXED = ROOT / "fixtures.json"
ORIGINAL = ROAD / "bodies.json"
EXTRAS = ROAD / "sidewalk-objects.json"
SERVICE = ROAD / "vehicle-fixtures.json"
ROAD_SURFACE = D / "contact_mesh.npz"
RECORD = ROOT / "index.json"
# Surface groups chosen for road-height rigid contact. Loose displays, thin lettering, cloth, leaves and road decals are not solids.
SOLIDS = {
    "Wall",
    "Concrete",
    "Tile",
    "Terrazzo",
    "Stone",
    "Glazing",
    "Glaze",
    "Glass",
    "Garage",
    "Roller",
    "Alloy",
    "Steel",
    "Iron",
    "Powder",
    "TimberHK",
    "Enamel",
    "Box",
}
PREFIXES = ("blocks/roof_", "blocks/facade_", "blocks/return_", "blocks/banquet_", "retail/front_")
os.environ.setdefault(
    "ROADWORLD_PHYSX_LIB",
    str(
        Path(os.environ.get("HK_MAIN", H.parents[1]))
        / ".deps/roadworld-physx-build/libroadworld_physx.so"
    ),
)


def inventory():
    metadata = read(STUDY / "surfaces_D.json")["primitives"]
    doc = read(D / "district.json")
    known = {e["key"]: e for layer in doc["layers"].values() for e in layer}
    s = np.arange(0, 315.001, 0.125)
    profile = cKDTree(position(s))
    road_z = height(s)
    offset = 0
    raw_v = []
    raw_f = []
    lookup = []
    trace = []
    count = Counter()
    shop_keys = set()
    # Keep the exact geometry of large and small storefront objects, including radiused returns.
    by_file = {}
    for row in metadata:
        if row["key"].startswith(PREFIXES) and row["material"] in SOLIDS:
            by_file.setdefault(row["key"], []).append(row)
    for key, parts in sorted(by_file.items()):
        path = D / "city" / key
        assert digest(path) == known[key]["sha256"]
        objs = primitives(path.read_bytes())
        for row in parts:
            ob = objs[row["primitive"]]
            assert row["material"] == ob.label
            t = ob.indices
            v = ob.xyz
            # Preserve elements that actually cross the street-level envelope. Coordinates are never displaced.
            _, idx = profile.query(v[:, :2])
            h = (v[:, 2] - road_z[idx])[t]
            a, b, c = v[t].transpose(1, 0, 2)
            tri_area = np.linalg.norm(np.cross(b - a, c - a), axis=1) * 0.5
            good = (h.min(1) <= 4.6) & (h.max(1) >= 0.145) & (tri_area >= 0.00035)
            face_id = np.flatnonzero(good)
            if not len(face_id):
                continue
            idx, local = np.unique(t[face_id], return_inverse=True)
            raw_v.append(v[idx])
            raw_f.append((local.reshape(-1, 3) + offset).astype("<u4"))
            offset += len(idx)
            trace.append(face_id.astype("<u4"))
            lookup.append(np.full(len(face_id), row["geometry_id"] + 1, dtype="<u2"))
            count[ob.label] += len(face_id)
            if key.startswith("retail/"):
                shop_keys.add(key)
    # Weld only exactly coincident positions. Retain each triangle's original mesh and primitive.
    xyz = np.vstack(raw_v)
    verts, back = np.unique(xyz, axis=0, return_inverse=True)
    f = back.reshape(-1)[np.vstack(raw_f)].astype("<u4")
    geom, original = np.concatenate(lookup), np.concatenate(trace)
    _, keep = np.unique(np.sort(f, axis=1), axis=0, return_index=True)
    keep.sort()
    f, geom, original = f[keep], geom[keep], original[keep]
    assert len(shop_keys) == 37 and len(verts) > 0 and np.isfinite(verts).all()
    write_rays(
        SKIN,
        vertices=verts.astype("<f4"),
        triangles=f,
        geometry_id=geom,
        source_face=original,
    )
    extras = read(EXTRAS) + read(SERVICE)
    original_boxes = read(ORIGINAL)
    assert len(read(EXTRAS)) == 119 and len(read(SERVICE)) == 11 and len(original_boxes) == 236
    assert len({r["id"] for r in extras + original_boxes}) == len(
        extras + original_boxes
    )
    gaps = []
    snaps = {}
    for row in extras:
        p = D / "city" / row["id"]
        assert digest(p) == known[row["id"]]["sha256"]
        pts = np.concatenate([g.xyz for g in primitives(p.read_bytes())], axis=0)
        c, sn = np.cos(row["yaw_rad"]), np.sin(row["yaw_rad"])
        rotation = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]])
        local = (pts - np.asarray(row["center_m"])) @ rotation
        half = np.asarray(row["size_m"]) * 0.5
        err = float(max(abs(local.max(0) - half).max(), abs(local.min(0) + half).max()))
        assert err < 0.0002
        gaps.append(err)
        snaps[row["id"]] = dict(bounds_max_error_m=err, sha256=digest(p))
    write(FIXED, original_boxes + extras)
    table=np.arange(12.,293.001,.05)
    np.savez_compressed(ROOT/"pursuit.npz",station=table,xy=drive_xy(table),grade=height(table,1))
    write(
        RECORD,
        dict(
            schema="hk_ad.roadside.v1",
            version="R5",
            parked_service_count=len(read(SERVICE)),
            district=digest(D / "district.json"),
            frame="district right handed metres, yaw around +Z, angles in radians; coordinates match contact_mesh.npz",
            gravity_axis="-Z",
            district_position_to_grid_add=doc["origin"],
            optional_cab_id="taxi",
            default_cab=False,
            legacy_count=len(original_boxes),
            added_count=len(extras),
            active_clear=len(original_boxes) + len(extras) - 1,
            fixture_sha256=digest(FIXED),
            controller_table_sha256=digest(ROOT/"pursuit.npz"),
            fixtures_by_kind=dict(Counter(r["kind"] for r in original_boxes + extras)),
            contact_sha256=digest(ROAD_SURFACE),
            shell_sha256=digest(SKIN),
            table_sha256=digest(STUDY / "surfaces_D.json"),
            shell_vertices=len(verts),
            shell_triangles=len(f),
            shell_sources=len(np.unique(geom)),
            shop_fronts=len(shop_keys),
            shell_rule=dict(
                prefixes=PREFIXES,
                solid_labels=sorted(SOLIDS),
                threshold_m2=0.00035,
                min_relative_m=0.145,
                max_relative_m=4.6,
                triangles_before_deduplication=sum(count.values()),
            ),
            max_added_box_extent_error_mm=max(gaps) * 1000,
            added_bounds_validation=snaps,
            loading=[
                "The controlled baseline uses ../bodies.json only. For the R5 collision package load fixtures.json INSTEAD, not in addition. Omit 'taxi' unless its matching visual and LiDAR actor is present. Use size_m/2 and yaw_rad for a kinematic shape.",
                "For static solids append shell.npz to the base world/contact_mesh.npz. Offset the shell triangle indices by the original vertex count. Original support is not duplicated. Geometry ID minus one indexes study/surfaces_D.json. source_face indexes that primitive directly.",
                "The current single mesh PhysX adapter labels shell contacts as road. That label is not a drivability mask. Keep this shell separate in a consumer which supports a chassis-only query mask. No kinematic entry is deformable or breakable.",
                "Only street-level shop and building surfaces are included. Thin contents and upper architecture have no collision contract. Fixtures use boxes, including air between spokes and between branches. Shape checks measure agreement with modeled data, not surveyed positions.",
            ],
        ),
    )
    print(
        "BUILT optional",
        len(f),
        "triangles",
        len(original_boxes) + len(extras),
        "fixtures",
        max(gaps) * 1000,
        "mm",
        flush=True,
    )


def pack(cab=False):
    spec = read(RECORD)
    for file, key in (
        (SKIN, "shell_sha256"),
        (FIXED, "fixture_sha256"),
        (ROAD_SURFACE, "contact_sha256"),
        (D / "district.json", "district"),
    ):
        if digest(file) != spec[key]:
            raise ValueError(f"changed {file.name}")
    rows = [r for r in read(FIXED) if cab or r["id"] != "taxi"]
    shapes = [
        (r["center_m"], np.asarray(r["size_m"]) * 0.5, r["yaw_rad"]) for r in rows
    ]
    with np.load(ROAD_SURFACE) as original, np.load(SKIN) as shell:
        v0 = original["vertices"]
        f = np.vstack([original["triangles"], shell["triangles"] + len(v0)]).astype(
            np.uint32
        )
        v = np.vstack([v0, shell["vertices"]])
    return v, f, shapes, rows


def describe(contacts, rows):
    res = []
    for event in contacts:
        i = event["obstacle_index"]
        res.append(
            dict(
                **event,
                id=rows[i]["id"] if i is not None else "static_surface",
                type=rows[i]["kind"] if i is not None else "road_or_shell",
                impulse_magnitude_Ns=float(np.linalg.norm(event["impulse"])),
            )
        )
    return res


def run_drive(cab):
    # Independent load of D's optional geometry, exact pilot controller (100Hz).
    verts, tris, shapes, rows = pack(cab)
    surf = RoadSurface(D / "coverage.npz")
    s_grid = np.arange(12.0, 293.001, 0.05)
    route = drive_xy(s_grid)
    tree = cKDTree(route)
    pos = route[0]
    yaw = math.atan2(*(route[10] - pos)[::-1])
    data = []
    contacts = []
    with PhysXVehicle(
        verts,
        tris,
        spawn=[*pos, surf.height_at(*pos) + 0.54],
        yaw=yaw,
        obstacles=shapes,
        compound=False,
    ) as vehicle:
        state = vehicle.state()
        for _ in range(5600):
            pos = np.array(state["position"][:2])
            dist, i = tree.query(pos)
            s = s_grid[i]
            v = state["bus"]["longitudinal_speed_mps"]
            angle = state["yaw"]
            rear = pos - 1.38 * np.array([math.cos(angle), math.sin(angle)])
            delta = route[min(len(s_grid) - 1, i + int(94 + max(v, 0) * 4))] - rear
            lat = delta @ [-math.sin(angle), math.cos(angle)]
            steer = np.clip(
                2.81 * 2 * lat / max(delta @ delta, 0.01) / 0.52, -0.86, 0.86
            )
            speed = min(8.0, np.sqrt(max(0.2, 3.7 * (293 - s))))
            cmd = (speed - v) * 0.44 + np.clip(height(s, 1), -0.12, 0.12) * 1.5 + 0.06
            state = vehicle.step(
                throttle=float(np.clip(cmd, 0, 0.67)),
                brake=float(np.clip(-cmd * 0.59, 0, 0.8)),
                steer=float(steer),
            )
            hits = sum(w["contact"] for w in state["wheels"])
            data.append(
                [
                    state["time"],
                    s,
                    *state["position"],
                    state["yaw"],
                    v,
                    hits,
                    dist,
                    steer,
                ]
            )
            contacts = describe(state["chassis_contacts"], rows)
            if contacts or s > 292.5 or dist > 3:
                break
    name = "obstructed" if cab else "clear"
    file = EVIDENCE / ("vehicle-" + name + ".csv")
    np.savetxt(
        file,
        data,
        fmt="%.6f",
        delimiter=",",
        header="time_s,s_before_step,x,y,z,yaw_rad,speed_before_step_mps,wheel_contacts,tracking_error_m,steer",
    )
    reference = STUDY / "physics/D" / file.name
    same = digest(file) == digest(reference)
    frozen = np.loadtxt(reference, delimiter=",")
    actual = np.loadtxt(file, delimiter=",")
    assert actual.shape == frozen.shape and np.array_equal(actual[:, 0], frozen[:, 0])
    deviation = np.linalg.norm((actual - frozen)[:, 2:5], axis=1)
    assert deviation.max() < 0.03
    check = dict(
        n=len(deviation),
        max_mm=float(1000 * deviation.max()),
        p95_mm=float(1000 * np.percentile(deviation, 95)),
        matched_wheel_contacts=bool(np.array_equal(actual[:, 7], frozen[:, 7])),
    )
    if cab:
        assert (
            contacts
            and contacts[0]["id"] == "taxi"
            and contacts[0]["impulse_magnitude_Ns"] > 0
        )
    else:
        assert (
            not contacts and data[-1][1] >= 292.5 and min(x[7] for x in data[50:]) == 4
        )
    report = dict(
        name=name,
        steps=len(data),
        last_s=data[-1][1],
        last_t=data[-1][0],
        boxes=len(rows),
        contacts=contacts,
        distance_from_paired_control_by_time=check,
        identical_csv_to_fixed_support=same,
        sha256=digest(file),
        min_contacts_after_settle=min(x[7] for x in data[50:]),
    )
    print("DONE", name, same, len(data), data[-1][1], flush=True)
    return report


def shell_evidence(outputs):
    """Resolve a static contact by proximity to the two separately retained types of triangles.
    PhysX reports both as one static actor. A positive separation can still have a contact impulse.
    """
    with np.load(SKIN) as d:
        triangles = d["vertices"][d["triangles"]]
        ids = d["geometry_id"]
        faces = d["source_face"]
    table = read(STUDY / "surfaces_D.json")["primitives"]
    lower, upper = triangles.min(1), triangles.max(1)
    base = RoadSurface(D / "coverage.npz")
    for row in outputs:
        e = row["first"]
        if not e or row["result"] != "static_surface":
            continue
        p = np.asarray(e["position"])
        near = np.flatnonzero(((p >= lower - 0.25) & (p <= upper + 0.25)).all(1))
        road_z = base.height_at(*p[:2])
        row["static_check"] = dict(height_above_support_m=float(p[2] - road_z))
        if not len(near):
            continue
        a, b, c = triangles[near].astype("f8").transpose(1, 0, 2)
        n = np.cross(b - a, c - a)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        inside = np.ones(len(near), dtype=bool)
        dist = np.full(len(near), np.inf)
        for v, w in ((a, b), (b, c), (c, a)):
            edge = w - v
            inside &= (np.cross(edge, p - v) * n).sum(1) >= 0
            ratio = ((p - v) * edge).sum(1) / (edge * edge).sum(1)
            test = np.linalg.norm(
                p - (v + edge * ratio.clip(0.0, 1.0)[:, None]), axis=1
            )
            dist = np.minimum(dist, test)
        dist[inside] = np.abs(((p - a) * n).sum(1))[inside]
        i = dist.argmin()
        source = int(near[i])
        part = table[int(ids[source]) - 1]
        row["static_check"].update(
            nearest_shell_m=float(dist[i]),
            file=part["key"],
            primitive=part["primitive"],
            material=part["material"],
            face=int(faces[source]),
        )
        if dist[i] < 0.05 and p[2] - road_z > 0.2:
            row["result"] = "inferred_shop_contact"


def crossings():
    """Exercise the reported shapes in situ. A target may be shielded by a rail, pole or another object."""
    v, t, shapes, rows = pack(False)
    road = RoadSurface(D / "coverage.npz")
    added = read(EXTRAS) + read(SERVICE)
    outside = [r["id"] for r in added if not 12.0 <= r["s_m"] <= 293.0]
    probes = [
        (r["id"], r["s_m"], int(np.sign(r["lateral_m"])))
        for r in added
        if r["id"] not in outside
    ]
    probes.extend(
        (f"section-{s}-{side}", s, side) for s in range(14, 294, 8) for side in (-1, 1)
    )
    outputs = []
    found = {row["id"] for row in added}
    seed = drive_xy(12)
    with PhysXVehicle(
        v,
        t,
        spawn=[*seed, road.height_at(*seed) + 0.54],
        yaw=0.0,
        obstacles=shapes,
        compound=False,
    ) as vehicle:
        for label, s, side in probes:
            origin, _, normal = frame(s)
            aim = np.asarray(normal) * side
            yaw = float(math.atan2(aim[1], aim[0]))
            spawn = [*origin, road.height_at(*origin) + 0.54]
            state = vehicle.reset(spawn=spawn, yaw=yaw)
            first = None
            j = 0
            for j in range(520):
                v0 = state["bus"]["longitudinal_speed_mps"]
                throttle = float(np.clip((4.0 - v0) * 0.39 + 0.06, 0, 0.56))
                state = vehicle.step(
                    throttle=throttle if j >= 50 else 0.0,
                    brake=0.7 if j < 50 else 0.0,
                    steer=0.0,
                )
                travel = float((np.asarray(state["position"][:2]) - origin) @ aim)
                impacts = describe(state["chassis_contacts"], rows)
                if any(e["impulse_magnitude_Ns"] > 0.1 for e in impacts):
                    first = max(impacts, key=lambda k: k["impulse_magnitude_Ns"])
                    break
                if travel > 10.5:
                    break
            if first:
                group = (
                    "new_fixture"
                    if first["id"] in found
                    else "static_surface"
                    if first["id"] == "static_surface"
                    else "pilot_fixture"
                )
                assert first["id"] != "taxi"
            else:
                group = "passed_limit" if travel > 10.5 else "timeout"
            outputs.append(
                dict(
                    aim=label,
                    s_m=float(s),
                    side=side,
                    spawn=spawn,
                    yaw_rad=yaw,
                    steps=j + 1,
                    outwards_m=travel,
                    ego=state["position"],
                    result=group,
                    first=first,
                    target_contact=bool(first and first["id"] == label),
                )
            )
    shell_evidence(outputs)
    kind = Counter(r["result"] for r in outputs)
    assert len(outputs) == len(probes) and kind["new_fixture"] > 0
    summary = dict(
        count=len(outputs),
        results=kind,
        aimed_at_extra=len(added) - len(outside),
        present_but_no_lateral_spawn_outside_route=outside,
        kinds_impacted=dict(
            Counter(r["first"]["type"] for r in outputs if r["result"] == "new_fixture")
        ),
        directly_reached=sum(int(r["target_contact"]) for r in outputs),
        unique_extra=len(
            {r["first"]["id"] for r in outputs if r["result"] == "new_fixture"}
        ),
        note="Native Vehicle2, stationary fixture list and combined mesh. Short orthogonal checks, not extra roads or driver traces. The first contact with an impulse >0.1 Ns is kept. Other objects may be shielded. The adapter presents one static actor. A likely shop contact is within 50 mm of retained triangles and more than 200 mm above the support. This is geometric attribution only. Beyond 10.5 m means test limit, not a legal passage.",
    )
    print("DONE", summary, flush=True)
    write(
        EVIDENCE / "across.json",
        dict(roadside_sha256=digest(RECORD), summary=summary, checks=outputs),
    )
    return summary


def test():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    trials = [run_drive(False), run_drive(True)]
    write(
        EVIDENCE / "longitudinal.json",
        dict(
            roadside=digest(RECORD),
            backend=str(library_path()),
            library=digest(Path(library_path())),
            trials=trials,
        ),
    )
    crossings()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--build-only", action="store_true")
    opt = p.parse_args()
    ROOT.mkdir(exist_ok=True, parents=True)
    inventory()
    if not opt.build_only:
        test()
