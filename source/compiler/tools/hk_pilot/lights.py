"""Scenario-only lamp binding. Reuse Roadworld's clock and lane IDs, never mutate shared templates."""

import numpy as np
from roadworld.lane_graph import Lane, LaneGraph
from roadworld.signals import SignalGroup, SignalController
from tools.city_compiler.geometry import Mesh
from .alignment import drive_xy, height


def bind(writer, props, families, shared):
    groups = [
        SignalGroup(f"hk-{i}", (("green", 25.0), ("yellow", 3.0), ("red", 15.0)), offset_s=o)
        for i, o in enumerate((0.0, -8.0, -19.0))
    ]
    control = SignalController(groups, {f"stop-{i}": [g.id] for i, g in enumerate(groups)})
    lanes = []
    ends = [12, 78, 171, 310]
    for i, (light, group) in enumerate(
        zip((p for p in props if p["family"] == "traffic_signal_mast"), groups, strict=True)
    ):
        light["signal_group_id"] = group.id
        light["family"] = "mast-" + control.state_at(group.id, 0)
        a, b = ends[i : i + 2]
        s = np.arange(a, b + 0.01, 0.5)
        pts = drive_xy(s)
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        lanes.append(
            Lane(
                f"east-{i}",
                np.column_stack((pts, height(s))),
                3.32,
                successors=[f"east-{i + 1}"] if i < 2 else [],
                predecessors=[f"east-{i - 1}"] if i else [],
                signal_group_id=group.id,
                stop_line_s_m=float(np.interp([72.2, 163.2, 302.2][i], s, arc)),
            )
        )
    for phase in ("red", "yellow", "green"):
        levels = []
        for i in range(3):
            parts = []
            with np.load(shared / f"traffic_signal_mast-lod{i}.npz") as pack:
                xyz, faces = pack["vertices"], pack["triangles"]
                for slot, pbr in enumerate(pack["pbr"]):
                    mask = pack["material_ids"] == slot
                    lamp = {0: "green", 3: "yellow", 5: "red"}.get(slot)
                    if not mask.any():
                        continue
                    # Keep the separate pedestrian element static, outside this movement group.
                    elevated = xyz[faces, 2].mean(1) > 0.6
                    for active, selection in [(True, mask & elevated), (False, mask & ~elevated)]:
                        if not selection.any():
                            continue
                        rgb = tuple(map(float, pbr[:3]))
                        label = "Mast"
                        if lamp and active:
                            if phase == lamp:
                                rgb = dict(
                                    green=(0.018, 1.0, 0.246),
                                    red=(1.0, 0.016, 0.004),
                                    yellow=(1.0, 0.59, 0.01),
                                )[phase]
                                label = "Lit"
                            else:
                                rgb = (0.009, 0.013, 0.014)
                        parts.append(
                            Mesh(
                                xyz,
                                faces,
                                label,
                                rgb,
                                normals=pack["normals"],
                                roughness=float(pbr[3]),
                                metallic=float(pbr[4]),
                            ).subset(selection)
                        )
            levels.append(writer.model(f"props/mast-{phase}-{i}.glb", parts))
        families["mast-" + phase] = levels
    return dict(
        note="hypothetical timed preview only, pedestrian colour static",
        clock=control.to_document(),
        graph=LaneGraph(lanes).to_document(),
    )


def expose(items, control, time_s):
    states = {}
    for t in items:
        key = t.get("signal_group_id")
        if key:
            states[key] = control.state_at(key, time_s)
            t["family"] = "mast-" + states[key]
    return states
