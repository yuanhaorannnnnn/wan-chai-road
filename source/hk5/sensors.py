"""Probe the fixed vehicles through Roadworld's native LiDAR models at known metric poses.
A synthetic 11.6 cm disc proxy is not a laser survey. Report gaps, false coverage and tails.
"""
import numpy as np
from pathlib import Path
from collections import Counter
from roadworld.lidar import LidarConfig,LidarRenderer,VisibleGeometry
from roadworld.lidar_materials import Material
from tools.hk_pilot.alignment import drive_xy,height
from .base import A,D,STUDY,OUT,CACHE,digest,read,write
from .probe import Trace,catalogue,NAMES

def lens(c,p,dimensions,heading,nx=62,ny=46):
    radius=np.linalg.norm(p-c)
    v=(p-c)/radius
    x=np.cross(v,[0,0,1]);x/=np.linalg.norm(x)
    y=np.cross(v,x)
    corners=np.asarray([[a,b,d]for a in (-1.,1.)for b in (-1.,1.)for d in (-1.,1.)])*dimensions*.5
    u,w=np.cos(heading),np.sin(heading)
    points=p+corners@[[u,w,0],[-w,u,0],[0,0,1]]-c
    uv=(points@np.stack([x,y],1))/(points@v)[:,None]
    start=uv.min(0)*1.035
    end=uv.max(0)*1.035
    U,V=np.meshgrid(np.linspace(start[0],end[0],nx),np.linspace(start[1],end[1],ny))
    rays=np.c_[U.ravel(),V.ravel(),np.ones(U.size)]@np.stack([x,y,v],axis=0)
    return rays/np.linalg.norm(rays,axis=1)[:,None]

def observe(scene,tr,r,delta,seed,novel=False):
    s=r["s_m"]+delta
    eye=np.r_[drive_xy(s),height(s)+(1.412 if novel else 1.84)]
    directions=lens(eye,np.asarray(r["center_m"]),np.array(r["size_m"]),r["yaw_rad"])
    idx,expected,_,_=tr.cast(eye,directions,False)
    target=tr.names[idx]==r["id"]
    assert target.any()
    source=np.eye(4);source[:3,3]=eye
    n=len(directions)
    values={}
    for mode in ('geometric','physical'):
        cfg=LidarConfig(np.arange(n)/n,np.zeros(n,'i4'),np.arctan2(directions[:,1],directions[:,0]),
                np.arcsin(directions[:,2]),T_body_sensor=np.eye(4),max_range_m=45.,return_mode=mode,raydrop_seed=seed)
        sample=LidarRenderer(scene,cfg).render(0.,.025,lambda _:source)
        values[mode]=(sample.ranges_m,sample.status,sample.material_ids)
    geom,status,_=values["geometric"]
    physical,returns,mat=values["physical"]
    mask=target&(status=="hit")
    error=abs(geom[mask]-expected[mask])
    first_hit=mask&(abs(geom-expected)<=.15)
    ok=first_hit&(returns=='hit')
    assert np.allclose(physical[ok],geom[ok])
    materials=Counter(Material(int(x)).name for x in mat[ok])
    return dict(key=r["id"],s_m=s,seed=seed,origin_m=eye.tolist(),reference_pixels=int(target.sum()),
        same_depth_within_15cm=int(first_hit.sum()),static_hits=int(mask.sum()),
        unknown_or_nohit=int((target&~mask).sum()),
        physical_hits_close=int(ok.sum()),physical_materials=dict(materials),
        physical_status=dict(Counter(returns[target].tolist())),
        geometric_p50_m=float(np.median(error)),geometric_p95_m=float(np.percentile(error,95)),
        geometric_max_m=float(np.max(error))),dict(reference=expected,on_vehicle=target,
        geometric=geom,physical=physical,status=returns,materials=mat,beam=directions.astype('f4'))

def run(dest,source=None,novel=False):
    proxies=read(OUT/'D/vehicle-fixtures.json')
    files=Path(source) if source else D/'visible_surface.npz'
    rows=[]
    points=VisibleGeometry.from_npz(files)
    tr=Trace(catalogue('D',False),omit={'Glass','Glazing'})
    with np.load(files,allow_pickle=False) as data:
        names=data["proxy_name"].tolist()
        idx=data["proxy_id"]
        cls=data["semantic_class"]
        mat=data["material_class"]
        xyz=data["points"]
        assert len(idx)==len(mat)==len(cls)==len(xyz)
        assert not bool(data["coverage_complete"]) and np.isfinite(xyz).all()
        assert idx.max()<len(names) and max(mat)<len(Material) and 'models/taxi.glb' not in set(data["proxy_name"][np.unique(idx)])
    dest.mkdir(exist_ok=True,parents=True)
    results=[]
    for j,r in enumerate(proxies):
        hit=idx==names.index(r["id"])
        label="motor_scooter" if r["kind"]=="scooter" else "service_vehicle"
        assert hit.any() and np.all(cls[hit]==NAMES.index(label))
        assert np.all((mat[hit]>=3)&(mat[hit]<=8))
        records=[]
        offsets=((-8.317,-2.05,2.99,7.781) if novel else (-5.5,.48,5.5))
        for i,ds in enumerate(offsets):
            a,b=observe(points,tr,r,ds,(81273+j*4+i) if novel else (78311+j*3+i),novel)
            a["sample"]=Path(r["id"]).stem+f'-{i}.npz'
            np.savez_compressed(dest/a["sample"],**b)
            a["sha256"]=digest(dest/a["sample"])
            rows.append(a);records.append(a)
        total=sum(k['reference_pixels']for k in records)
        fraction=sum(k['same_depth_within_15cm']for k in records)/total
        assert sum(k['physical_hits_close']for k in records)>0
        results.append(dict(asset=r["id"],points=int(hit.sum()),rays=total,
            geometric_within_15cm_fraction=fraction,
            calibrated=False,physical_materials={m.name:int(np.sum(mat[hit]==int(m)))for m in Material if np.any(mat[hit]==int(m))}))
        print(r["id"],int(hit.sum()),round(fraction,4),flush=True)
    summary=dict(shots=len(rows),stations=len(proxies),reference_rays=sum(k['reference_pixels']for k in rows),
                    static_hits=sum(k['static_hits']for k in rows),
                    geometric_within_15cm=sum(k['same_depth_within_15cm']for k in rows),
                    unknown_or_nohit=sum(k["unknown_or_nohit"]for k in rows),physical_hits_close=sum(k['physical_hits_close']for k in rows))
    write(dest/'index.json',dict(summary=summary,heldout=novel,offsets=offsets,world=digest(D/'district.json'),source=digest(files),
          method="Fixed 62 x 46 ray grids aimed at each box from recorded stations on the driving path. Reference mask uses first mesh intersection, excludes thin Glass and Glazing. Geometric and physical use the installed ordered discs. Report every target ray. Depth agreement does not prove an actor ID. 15 cm is a diagnostic band near the disc spacing, not a measured range accuracy.",
          vehicles=results,rows=rows))
    print(summary)

if __name__=="__main__":
    import sys
    run(CACHE/'sensor-check' if '--draft' in sys.argv else STUDY/'physics'/'vehicle-observations')

