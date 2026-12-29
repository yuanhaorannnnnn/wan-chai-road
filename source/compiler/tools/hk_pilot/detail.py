"""Extra checks on retained observations and actual asset instances."""

import json
import numpy as np
from roadworld.worlds import read_package
from roadworld.district.geometry import primitives
from roadworld.district.lod import tree_tiers
from tools.build_city_district import write_json
from .alignment import TILES, height
from .background import project
from .source import REV, OUT, arrays, groups


def masks():
    counts = {}
    for tile in TILES:
        v = arrays(tile)[0]
        for group, faces, _ in groups(tile):
            stem = f"{tile}-{group}"
            code = np.load(REV / f"mask-{stem}.npz")["face_code"]
            idx = np.flatnonzero((code == 2) | (code == 3))
            centre = v[faces[idx, :, 0]].mean(1)
            s, y, _ = project(centre[:, :2])
            dz = centre[:, 2] - height(np.clip(s, 0, 315))
            # Height gates only. No instance segmentation or claims of identity.
            vehicles = idx[(dz > 0.55) & (dz < 4.5) & (abs(y) < 5.7)]
            footway = idx[(abs(y) > 5.7) & (abs(y) < 8.6) & (dz > 0.45) & (dz < 2.25)]
            floating = idx[(dz >= 4.5) & (abs(y) < 6.1)]
            np.savez_compressed(
                REV / f"candidates-{stem}.npz",
                road_obstructions=vehicles,
                footway_clutter=footway,
                high_fragments=floating,
            )
            counts[stem] = [len(a) for a in (vehicles, footway, floating)]
    write_json(
        REV / "candidates.json",
        dict(
            order=["road_obstructions", "footway_clutter", "high_fragments"],
            note="Original triangle indices within material. Spatial candidates, not verified people or vehicle instances.",
            groups=counts,
        ),
    )


def check():
    world = read_package(OUT / "world", None)
    rows = []
    for item in world.district.doc["instances"]:
        fam = item["family"]
        if not fam.startswith(("bus_shelter", "bench")):
            continue
        a = item["angle_rad"]
        rot = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        for tier, r in enumerate(world.district.doc["trees"][fam]):
            v = np.vstack([p.xyz for p in primitives(world.district.read(r))]) * item["scale_m"]
            coords = v[:, :2] @ rot + item["base_m"][:2]
            z, _ = world.surface.heights(coords)
            assert np.isfinite(z).all()
            low = v[:, 2] < 0.21
            residual = v[low, 2] + item["base_m"][2] - z[low]
            rows.append(
                dict(
                    id=item["id"],
                    tier=tier,
                    min_m=float(residual.min()),
                    n_touching=int((abs(residual) < 0.001).sum()),
                )
            )
            assert rows[-1]["n_touching"] >= 4 and residual.min() > -0.001
    poses = json.loads((REV / "drive.json").read_bytes())["poses"]
    positions = np.asarray([c["world_from_camera"] for c in poses])[:, :2, 3]
    rings = {}
    for item in world.district.doc["instances"]:
        if not item["family"].startswith(("banyan", "streetlight", "bus_shelter")):
            continue
        dist = np.linalg.norm(positions - item["base_m"][:2], axis=1)
        samples = np.flatnonzero((dist > 55) & (dist < 80))
        if not len(samples):
            continue
        tiers = np.array([tree_tiers(dist[i]) for i in samples])
        assert np.allclose(tiers[:, 0, 1], -tiers[:, 1, 1]) and np.all(
            (tiers[:, 0, 1] > 0) & (tiers[:, 0, 1] < 1)
        )
        rings[item["id"]] = dict(in_transition=len(samples), closest_m=dist.min(), farthest_m=dist.max())
    write_json(
        REV / "details.json",
        dict(
            ground_contacts=rows,
            transition_rings=rings,
            limit="Static foliage. Deterministic tier selection, not wind or GPU image stability.",
        ),
    )
    print(len(rows), len(rings))


if __name__ == "__main__":
    masks()
    check()
