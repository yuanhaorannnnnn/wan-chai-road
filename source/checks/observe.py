"""Roadworld LiDAR precision mode for the fixed R5 vehicles.
Keep the standard ordered background. Replace the selected vehicles' discs with the
same district's opaque triangles, as fixed LidarActors. Do not stack with another copy.
"""
import argparse
from pathlib import Path
from time import perf_counter
import json
import numpy as np
from roadworld.district.geometry import primitives
from roadworld.lidar import VisibleGeometry,LidarActor,LidarConfig,LidarRenderer
from roadworld.worlds import read_package
from roadworld.scene import file_sha256

import os
ROOT=Path(os.environ["WAN_CHAI_DATA"])
# Material_kinds indices accepted by Roadworld's vehicle_materials.
KINDS={"Taxi":0,"Enamel":0,"PVC":0,"Decal":0,"Powder":0,
       "Glaze":1,"Mirror":1,"Reflector":4,"LED":3,"Lit":3,"Lens":3,
       "Alloy":6,"Steel":6,"Chrome":6,"Iron":6,"Copper":6,"Tyre":7}

def load(world=None):
    world=Path(world)if world else ROOT/"world"
    pkg=read_package(world,None)
    if pkg.manifest["id"]!="hk-wan-chai-282-r5":raise ValueError('expected Roadworld Wan Chai R5')
    source=world/pkg.manifest["lidar"]["surface"]
    if file_sha256(source)!=pkg.district.doc['bindings'][source.name]:raise ValueError("stale LiDAR surface")
    rows=json.loads((ROOT/"vehicle-fixtures.json").read_bytes())
    if rows!=json.loads((world/'provenance.json').read_bytes())['stationary_occluders']:
        raise ValueError("fixture list does not match this world")
    names=[v["id"]for v in rows]
    with np.load(source,allow_pickle=False)as data:
        lut=data["proxy_name"].tolist()
        banned=np.asarray([lut.index(k)for k in names])
        selected=np.isin(data['proxy_id'],banned)
        labels=data["semantic_names"].tolist()
        if not np.array_equal(selected,np.isin(data['semantic_class'],[labels.index('service_vehicle'),labels.index('motor_scooter')])):
            raise ValueError('inconsistent static surface ownership')
        keep=~selected
        background=VisibleGeometry(points=data['points'][keep],normals=data['normals'][keep],
               radius_m=data['radius_m'][keep],material_class=data['material_class'][keep],
               bounds=data["lidar_valid_bounds"],coverage_complete=bool(data['coverage_complete']),
               spatial_order=data['spatial_order'].item())
    actors=[]
    counts={}
    for r in rows:
        key=r['id']
        pose=np.eye(4)
        pose[:3,3]=r['center_m']
        entry=pkg.district.by_name[key]
        raw=pkg.district.read(entry)
        parts=[q for q in primitives(raw)if q.label not in ("Glass","Glazing")]
        vertices=[];faces=[];kinds=[];offset=0
        for part in parts:
            vertices.append(part.xyz-pose[:3,3])
            faces.append(part.indices.astype('i8')+offset)
            kinds.append(np.full(len(part.indices),KINDS.get(part.label,2),'u1'))
            offset+=len(part.xyz)
        counts[key]=sum(len(f)for f in faces)
        actors.append(LidarActor(key,np.vstack(vertices),np.vstack(faces),
            lambda _,matrix=pose:matrix,material_kinds=np.concatenate(kinds)))
    info=dict(world=file_sha256(world/'district.json'),background_count=int(keep.sum()),
         removed_discs=int(selected.sum()),triangle_counts=counts,actors=len(actors),
         note="Fixed 11-actor mesh query. Transparent Glass and Glazing skipped. Other static surfaces remain discs. The optional red taxi is absent.")
    return background,actors,info

def cast(scene,actors,eye,rays,mode="geometric",seed=4891):
    rays=rays/np.linalg.norm(rays,axis=1)[:,None]
    source=np.eye(4)
    source[:3,3]=eye
    n=len(rays)
    cfg=LidarConfig(np.arange(n)/n,np.zeros(n,'i4'),np.arctan2(rays[:,1],rays[:,0]),
            np.arcsin(rays[:,2]),T_body_sensor=np.eye(4),max_range_m=45.,return_mode=mode,raydrop_seed=int(seed))
    return LidarRenderer(scene,cfg).render(0.,.025,lambda _:source,actors)

def inspect(world=None):
    begin=perf_counter()
    source,actors,meta=load(world)
    meta['open_s']=perf_counter()-begin
    drive=json.loads((ROOT/'drive.json').read_bytes())['poses']
    counts={}
    for i in (0,30,72,173,195,306,355,409,464,490):
        p=np.array(drive[i]['world_from_camera'])
        h=np.radians(np.linspace(-38,18,48))
        a=np.linspace(-np.pi,np.pi,440,endpoint=False)
        az,el=np.meshgrid(a,h)
        rays=np.stack([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)],2).reshape(-1,3)
        sample=cast(source,actors,p[:3,3],rays)
        for actor in actors:
            key=actor.actor_id
            counts[key]=counts.get(key,0)+int(sum(sample.hit_actor_ids==key))
    meta['sampled_hits']=counts
    if not all(counts.values()):raise RuntimeError(counts)
    return meta

if __name__=='__main__':
    print(json.dumps(inspect(),indent=2,ensure_ascii=False))

