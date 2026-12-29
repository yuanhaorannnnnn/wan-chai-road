#!/usr/bin/env python3
"""Run the Hong Kong R5 Roadworld/PhysX Vehicle2 controls with the full roadside extension.
A runtime with roadworld and the matching native library is required. No editor or display is needed.
This program reads only the files in this directory and the installed runtime.
"""
from pathlib import Path
import os
import sys
import json
import hashlib
import math
import argparse
import numpy as np

HERE=Path(__file__).resolve().parent

def read(p):
    return json.loads(p.read_bytes())

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as stream:
        for q in iter(lambda:stream.read(4<<20),b''):h.update(q)
    return h.hexdigest()

def platform():
    candidates=([Path(os.environ["HK_MAIN"])]if os.getenv("HK_MAIN")else [])+list(HERE.parents)
    for root in candidates:
        lib=root/'.deps/roadworld-physx-build/libroadworld_physx.so'
        if lib.is_file() and (root/'roadworld').is_dir():
            os.environ.setdefault("ROADWORLD_PHYSX_LIB",str(lib))
            break

def load(blocked,world=None):
    platform()
    from roadworld.worlds import read_package
    folder=HERE/'roadside'
    world=world or HERE/'world'
    runtime=read_package(world,None)
    spec=read(folder/'index.json')
    if runtime.manifest['id']!='hk-wan-chai-282-r5':raise ValueError('not the R5 world')
    for path,field in (
         (world/'district.json','district'),(world/'contact_mesh.npz','contact_sha256'),
         (folder/'shell.npz','shell_sha256'),(folder/'fixtures.json','fixture_sha256'),
         (folder/'pursuit.npz','controller_table_sha256')):
        if sha(path)!=spec[field]:raise ValueError('unmatched '+str(path))
    rows=[r for r in read(folder/'fixtures.json') if blocked or r['id']!='taxi']
    shapes=[(r["center_m"],np.array(r["size_m"])*.5,r["yaw_rad"])for r in rows]
    if len(rows)!=len(set(x["id"]for x in rows)):raise ValueError('duplicate actors')
    with np.load(world/'contact_mesh.npz')as road,np.load(folder/'shell.npz')as shell:
        v0=road['vertices']
        v=np.vstack((v0,shell['vertices']))
        f=np.vstack((road["triangles"],shell["triangles"]+len(v0))).astype('u4')
    return world,v,f,shapes,rows

def run(blocked=False,world=None):
    world,verts,tris,shapes,rows=load(blocked,world)
    from roadworld.physics import PhysXVehicle,library_path
    from roadworld.scene import RoadSurface
    road=RoadSurface(world/'coverage.npz')
    with np.load(HERE/'roadside/pursuit.npz')as data:
        axis=data['station'];path=data['xy'];grade=data['grade']
    origin=path[0]
    start_yaw=math.atan2(*(path[10]-origin)[::-1])
    spawn=[*origin,road.height_at(*origin)+.54]
    trace=[]
    actor=None
    first=None
    event=0.
    with PhysXVehicle(verts,tris,spawn=spawn,yaw=start_yaw,obstacles=shapes,compound=False) as vehicle:
        state=vehicle.state()
        for _ in range(5600):
            xy=np.array(state["position"][:2])
            d=path-xy
            sq=np.sum(d*d,axis=1)
            i=int(np.argmin(sq))
            distance=float(np.sqrt(sq[i]))
            v=state["bus"]["longitudinal_speed_mps"]
            yaw=state["yaw"]
            station=axis[i]
            rear=xy-1.38*np.array([math.cos(yaw),math.sin(yaw)])
            delta=path[min(len(path)-1,i+int(94+max(v,0)*4))]-rear
            lateral=delta@[-math.sin(yaw),math.cos(yaw)]
            steer=np.clip(2.81*2*lateral/max(delta@delta,.01)/.52,-.86,.86)
            speed=min(8.,np.sqrt(max(.2,3.7*(293-station))))
            cmd=(speed-v)*.44+np.clip(grade[i],-.12,.12)*1.5+.06
            state=vehicle.step(throttle=float(np.clip(cmd,0,.67)),brake=float(np.clip(-cmd*.59,0,.8)),steer=float(steer))
            wheels=sum(bool(w['contact'])for w in state['wheels'])
            trace.append([state["time"],station,*state["position"],state["yaw"],v,wheels,distance,steer])
            if state["chassis_contacts"]:
                first=state["chassis_contacts"][0]
                ident=first["obstacle_index"]
                actor=rows[ident]['id']if ident is not None else 'static_surface'
                event=float(np.linalg.norm(first["impulse"]))
                break
            if station>292.5 or distance>3.:break
    trajectory=np.asarray(trace)
    steady=int(np.min(trajectory[50:,7])) if len(trace)>50 else 0
    ok=bool((actor=="taxi" and event>0.) if blocked else
            (actor is None and station>=292.5 and steady==4))
    return dict(run="obstructed"if blocked else "clear",ok=ok,frames=len(trace),step_s=.01,
          seconds=float(trace[-1][0]),last_s_m=float(station),min_settled_contacts=steady,
          first_body=actor,impulse_magnitude_Ns=event,spawn_m=spawn,yaw_rad=start_yaw,
          active_shapes=len(rows),triangles=len(tris),adapter_sha256=sha(Path(library_path())),
          world_sha256=sha(world/'district.json')),trajectory

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--mode',choices=('clear','obstructed','both'),default='both')
    opt=cli.parse_args()
    rows=[run(k=='obstructed')[0]for k in ('clear','obstructed')if opt.mode in ('both',k)]
    print(json.dumps(rows,indent=2,ensure_ascii=False))
    sys.exit(0 if all(k['ok']for k in rows)else 1)

