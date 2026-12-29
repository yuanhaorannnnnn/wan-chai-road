"""Mount static R5 collision assets at the official Roadworld simulator factory.

Use only with this package's launch file. The general Roadworld implementation still runs
the simulation. The adapter adds static inputs and restores separation between fixed fixtures
and the actors owned by the traffic scenario. No optional red taxi on the driving route.
"""
from pathlib import Path
import hashlib
import json
from types import SimpleNamespace

import numpy as np
from roadworld.physx_adapter import PhysXSimulator
from roadworld.protocol import WorldState

ROOT = Path(__file__).resolve().parent
ROADSIDE = ROOT / 'roadside'
WORLD = ROOT / 'world'

def sha(file):
    h = hashlib.sha256()
    with file.open('rb') as source:
        for chunk in iter(lambda: source.read(4 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

def assets(vertices, triangles):
    spec = json.loads((ROADSIDE/'index.json').read_bytes())
    for path, key in [(WORLD/'district.json','district'), (WORLD/'contact_mesh.npz','contact_sha256'),
                      (ROADSIDE/'shell.npz','shell_sha256'), (ROADSIDE/'fixtures.json','fixture_sha256')]:
        if sha(path) != spec[key]:
            raise ValueError(f'R5 package mismatch at {path.name}')
    with np.load(WORLD/'contact_mesh.npz', allow_pickle=False) as base:
        if not (np.array_equal(vertices,base['vertices']) and np.array_equal(triangles,base['triangles'])):
            raise ValueError('R5 static geometry must be mounted on its registered road surface')
    with np.load(ROADSIDE/'shell.npz', allow_pickle=False) as shell:
        new_vertices = np.vstack((vertices, shell['vertices']))
        new_faces = np.vstack((triangles, shell['triangles'] + len(vertices))).astype('u4')
    rows = json.loads((ROADSIDE/'fixtures.json').read_bytes())
    fixed = tuple(SimpleNamespace(id=row['id'], position=tuple(row['center_m']), yaw=row['yaw_rad'],
                                  half_extents=tuple(x * .5 for x in row['size_m']), kind=row['kind'])
                  for row in rows if row['id'] != spec['optional_cab_id'])
    if len(fixed) != spec['active_clear'] or len(fixed) != len({x.id for x in fixed}):
        raise ValueError('Missing or duplicate R5 fixture')
    return new_vertices, new_faces, fixed

class MountedScene(PhysXSimulator):
    """The same single-box profile as D/replay.py, including the ego body."""
    def __init__(self, vertices, triangles, spawn, yaw, *, actors):
        vertices, triangles, fixed = assets(vertices, triangles)
        movers = tuple(actors)
        self.moving_ids = frozenset(a.id for a in movers)
        self.static = {q.id:q.kind for q in fixed}
        if self.moving_ids.intersection(self.static):
            raise ValueError('Traffic ID collides with an R5 fixture')
        # Fixed boxes must not be approximated by the native saloon, tower or van templates.
        super().__init__(vertices, triangles, spawn, yaw, actors=movers + fixed, compound=False)

    def set_actor_target(self, actor_id, position, yaw):
        if actor_id not in self.moving_ids:
            raise ValueError('Only the active scenario can move an actor')
        super().set_actor_target(actor_id, position, yaw)

    def _world_state(self, native):
        state = super()._world_state(native)
        for contact in state.vehicle['chassis_contacts']:
            name = contact['actor_id']
            if name in self.static:
                contact.update(other='fixture', actor_id=None, fixture_id=name, fixture_kind=self.static[name])
        return WorldState(state.vehicle, {k:state.actors[k] for k in self.moving_ids})
