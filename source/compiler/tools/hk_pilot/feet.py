"""Seat low vertices of rigid street fixtures on the same grid as the wheels."""

import numpy as np
from tools.city_compiler.geometry import Mesh
from roadworld.district.geometry import primitives
from .source import REV
from tools.build_city_district import write_json


def fit_feet(ctx, w, families, props):
    results = []
    for item in props:
        fam = item["family"]
        if fam not in ("bus_shelter", "bench"):
            continue
        angle = item["angle_rad"]
        rot = np.array([[np.cos(angle), np.sin(angle)], [-np.sin(angle), np.cos(angle)]])
        base = np.array(item["base_m"])
        scale = np.array(item["scale_m"])
        local_family = item["id"] + "-seated"
        levels = []
        for i, row in enumerate(families[fam]):
            parts = []
            for p in primitives((w.root / "city" / row["key"]).read_bytes()):
                v = p.xyz * scale
                xy = v[:, :2] @ rot + base[:2]
                ground, _ = ctx.surface.heights(xy)
                assert np.isfinite(ground).all()
                diff = ground - base[2]
                low = v[:, 2] < 0.005
                # Extend or shorten the foot up to the first crosspiece, preserving
                # roof, overhead beam, seat height and display geometry.
                band = 0.365 if fam == "bus_shelter" else 0.32
                v[:, 2] += diff * np.clip(1 - v[:, 2] / band, 0, 1)
                if low.any():
                    results.append(
                        dict(
                            id=item["id"],
                            tier=i,
                            points=int(low.sum()),
                            initial_gap_m=float(np.abs(diff[low]).max()),
                            fitted_gap_m=float(
                                abs((v[low, 2] / scale[2]).astype("f4") * scale[2] - diff[low]).max()
                            ),
                        )
                    )
                pbr = p.material["pbrMetallicRoughness"]
                parts.append(
                    Mesh(
                        v / scale,
                        p.indices,
                        p.label,
                        tuple(pbr["baseColorFactor"][:3]),
                        roughness=pbr["roughnessFactor"],
                        metallic=pbr["metallicFactor"],
                        normals=p.normal,
                    )
                )
            levels.append(w.model(f"props/{local_family}-{i}.glb", parts))
        families[local_family] = levels
        item["family"] = local_family
    write_json(REV / "feet.json", results)
