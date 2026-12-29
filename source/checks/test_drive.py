"""Exercise the actual Roadworld Session plus its component interface, without rendering or recording."""
from pathlib import Path
from dataclasses import replace
from functools import partial
import json
import math
import os, shutil, tempfile
from roadworld.engines import open_dynamics
from roadworld.runtime import Session
from roadworld.scene import file_sha256 as sha


def read(path):
    return json.loads(path.read_bytes())

def observe(probe, engines, configured):
    spawn=probe["spawn"]
    assert abs(engines.height_at(*spawn[:2])+.54-spawn[2])<.001
    start=(spawn,probe["yaw_rad"])
    # Change spawn only. Same Roadworld Session, native library, controls and delays.
    test=replace(engines,physics_factory=partial(engines.physics_factory,ego_pose=start),
                 spawn=spawn,yaw=probe["yaw_rad"])
    session=Session(test,"solo",sensors=False)
    try:
        if configured:
            assert len(session.physics.static)==365 and "taxi" not in session.physics.static
            assert not session.physics.state().actors
        for step in range(60):
            v=session.vehicle["bus"]["longitudinal_speed_mps"]
            throttle=float(max(0.,min(.56,(4.-v)*.39+.06)))
            session.advance({"control":{"brake":.7} if step<10 else {"throttle":throttle}})
            impacts=[e for e in session.journal["events"]if e['type']=="chassis_collision"]
            if impacts:
                hit=impacts[0]
                return dict(body=hit["contact"].get("fixture_id"),kind=hit["contact"].get("fixture_kind",hit["other"]),
                      impulse_Ns=math.hypot(*hit["contact"]["impulse"]),t_s=hit["time_s"],ego_m=session.vehicle["position"])
            if math.dist(spawn[:2],session.vehicle["position"][:2])>5.:
                break
        return dict(body=None,kind=None,ego_m=session.vehicle["position"],t_s=session.elapsed_ms*.001)
    finally:
        session.close()

def inspect():
    ROOT = Path(os.environ["WAN_CHAI_DATA"])
    current=open_dynamics(ROOT/'world')
    provider=current.status['physics']['provider']
    assert provider=='physx' and current.status['physics']['static_contacts']
    # Use an isolated road-only manifest for the negative controls.
    with tempfile.TemporaryDirectory() as scratch:
        base=Path(scratch)
        doc=read(ROOT/'world/manifest.json')
        doc['schema_version']=1
        static=doc['contact'].pop('static')
        for k in ('shell','boxes'):
            del doc['derived_sha256'][static[k]]
        for name in doc['derived_sha256']:
            shutil.copyfile(ROOT/'world'/name,base/name)
        (base/'manifest.json').write_text(json.dumps(doc))
        reference=open_dynamics(base)
        matched=open_dynamics(base,components={'simulator':{'provider':'roadworld.physx_adapter:PhysXSimulator','options':{'compound':False}}})
    start={}
    for scene in ('solo','straight'):
        sim=Session(current,scene,sensors=False)
        try:
            sim.advance({'steps':18,'control':{'throttle':.24}})
            n=len(sim.physics.state().actors)
            assert n==int(scene=='straight')
            assert not [e for e in sim.journal['events']if e['type']=='chassis_collision']
            assert sim.physics.vehicle.collider_model=='single_box'
            try:sim.physics.set_actor_target(next(iter(sim.physics.static)),[0,0,0],0)
            except ValueError:pass
            else:raise AssertionError('unexpected movable object')
            start[scene]=dict(moving_actors=n,fixtures=len(sim.physics.static),elapsed_ms=sim.elapsed_ms)
        finally:sim.close()
    data=read(ROOT/'world/static/probes.json')
    assert data['district']==sha(ROOT/'world/district.json')
    assert sorted(p['aim'] for p in data['tests'])==sorted(p['id'] for p in read(ROOT/'vehicle-fixtures.json'))
    pairs=[]
    for probe in data['tests']:
        hit=observe(probe,current,True)
        base=observe(probe,reference,False)
        same=observe(probe,matched,False)
        assert same['kind']is None and base['kind']is None, (probe['aim'],same,base)
        pairs.append(dict(aim=probe['aim'],mounted=hit,road_only=base,matched_without_geometry=same))
        assert hit['body']==probe['aim'] and hit['impulse_Ns']>0 and base['body']is None,pairs[-1]
    return dict(provider=provider,manifest=sha(ROOT/'world/manifest.json'),
        step_ms=10,controller_ms=50,profile="single_box",unmounted_profile="Roadworld stock",
        starts=start,probe_set=sha(ROOT/'world/static/probes.json'),mounted_vs_stock=pairs,
        test="11 targeted Session replays with and without R5 assets. Static returns are contact.fixture_id, never mobile scenario actors. Stock control may use a different ego collider. A second control holds the single box profile fixed and omits the static extension. Rendering disabled.")
if __name__=='__main__':
    print(json.dumps(inspect(),indent=2,ensure_ascii=False))
