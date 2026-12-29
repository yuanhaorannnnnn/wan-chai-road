"""Uncalibrated geometric surface proxy. Do not infer laser power from a display material."""

import numpy as np
from roadworld.district.geometry import primitives
from tools.city_compiler.geometry import unit, normals


def static_parts(doc, root):
    def geometry(row, matrix):
        for p in primitives((root / "city" / row["key"]).read_bytes()):
            if p.label == "Glass":
                continue
            yield (p.xyz @ matrix[:3, :3].T + matrix[:3, 3])[p.indices]

    for row in doc["layers"]["buildings"]:
        if row["key"].startswith("survey/"):
            continue
        # The distant sightline closures are visual only.
        if row["key"] == "models/returns.glb":
            continue
        yield row["key"], geometry(row, np.eye(4))
    for item in doc["instances"]:
        a = item["angle_rad"]
        c, s = np.cos(a), np.sin(a)
        m = np.eye(4)
        m[:3, :3] = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) * item["scale_m"]
        m[:3, 3] = item["base_m"]
        yield item["id"], geometry(doc["trees"][item["family"]][1], m)


def save(root, mesh, doc):
    # The same sparse triangulation supports the vehicle and the ground returns.
    names = ["contact_mesh.npz"]
    xyz = [mesh.xyz]
    normal = [normals(mesh.xyz, mesh.faces).astype("f4")]
    ids = [np.zeros(len(mesh.xyz), "u2")]
    rng = np.random.default_rng(2914)
    for name, parts in static_parts(doc, root):
        names.append(name)
        for tri in parts:
            a, b, c = tri.transpose(1, 0, 2)
            cross = np.cross(b - a, c - a)
            area = np.linalg.norm(cross, axis=1) * 0.5
            # One deterministic sample per 0.18 m square on average.
            counts = np.floor(area / 0.18**2 + rng.random(len(area))).astype(int)
            idx = np.repeat(np.arange(len(tri)), counts)
            if not len(idx):
                continue
            st = rng.random((len(idx), 2))
            outside = st.sum(1) > 1
            st[outside] = 1 - st[outside]
            point = a[idx] + (b - a)[idx] * st[:, :1] + (c - a)[idx] * st[:, 1:]
            xyz.append(point.astype("f4"))
            normal.append(unit(cross)[idx].astype("f4"))
            ids.append(np.full(len(idx), len(names) - 1, "u2"))
    xyz = np.vstack(xyz)
    n = np.vstack(normal)
    ids = np.concatenate(ids)
    order = np.lexsort((*xyz.T, *np.floor(xyz.T / 3)))
    xyz, n, ids = xyz[order], n[order], ids[order]
    bounds = np.stack([xyz.min(0) - 0.16, xyz.max(0) + 0.16]).astype("f8")
    output = "visible_surface.npz"
    np.savez_compressed(
        root / output,
        points=xyz,
        normals=n,
        proxy_id=ids,
        proxy_name=np.array(names),
        radius_m=np.where(ids == 0, 0.093, 0.118).astype("f4"),
        rgb=np.full(xyz.shape, 145, "u1"),
        survey_class=np.zeros(len(xyz), "u1"),
        input_support_count=np.zeros(len(xyz), "i4"),
        spatial_order="roadworld.ordered-discs.v1",
        coverage_complete=False,
        lidar_valid_bounds=bounds,
    )
    return dict(
        surface=output,
        surfels=len(xyz),
        geometric_source="mesh-sampled",
        voxel_spacing_m=0.18,
        crop_bounds_xyz_m=bounds.tolist(),
        classes={"0": len(xyz)},
        unsupported_directions="unknown",
        proxy="contact vertices + opaque reconstructed frontages, rails and LOD1 props. Excludes PlanD background, glass, scenic closures and removable actors. No calibrated reflectance.",
    )
