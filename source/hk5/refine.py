"""Refine only the stationary vehicle discs. Use independent sweeps, never color or camera-depth projections."""
from pathlib import Path
import numpy as np
from tools.hk_pilot.alignment import height,position
from roadworld.lidar_materials import Material
from .base import OUT,STUDY,CACHE,D,read,write,digest
from .probe import catalogue,Trace,NAMES
from .lidar import transport_surface
from .sensors import lens,run

# Two public station sets for paired validation. None of these locations are training inputs.
CHECK=STUDY/'physics/sampling'
BASE=CACHE/'sensor'
NEW=CACHE/'refined'

def acquire(folder):
    folder.mkdir(parents=True,exist_ok=True)
    tr=Trace(catalogue('D',False),omit={'Glass','Glazing'})
    materials=np.array([transport_surface(x["material"]) for x in tr.rows]+[0],dtype="u1")
    name=BASE/'visible_surface.npz'
    fields=('points','normals','radius_m','semantic_class','proxy_id','material_class')
    with np.load(name,allow_pickle=False)as source:
        names=source["proxy_name"].tolist()
        kept=~np.isin(source['semantic_class'],[NAMES.index('motor_scooter'),NAMES.index('service_vehicle')])
        base={key:[source[key][kept]] for key in fields}
        meta={key:source[key]for key in source.files if key not in fields+('input_support_count','survey_class')}
    rng=np.random.default_rng(356392)
    log=[]
    for row in read(STUDY/'vehicle-fixtures.json'):
        s,side=row['s_m'],np.sign(row['lateral_m'])
        light=row['kind']=='scooter'
        width,height_px,spacing=(205,136,.012) if light else (341,182,.022)
        dst=np.array(row["center_m"])
        group=[];eyes=[]
        for j,offset in enumerate([-9.437,-6.849,-4.614,-3.338,-2.883,-1.772,-1.147,-.636,-.148,.938,
                                   1.719,2.271,3.466,4.176,4.617,6.359,8.103,11.239]):
            # Distinct stations on the motor carriageway. Height sweep includes low oblique grazing views.
            q=s+offset
            y=(.97 if j%3==1 else -1.196 if j%3==0 else .058)*side+rng.uniform(-.287,.224)
            eye=np.r_[position(q,y),height(q)+rng.uniform(.876,2.391)]
            eyes.append(eye.tolist())
            rays=lens(eye,dst,np.array(row['size_m']),row['yaw_rad'],width,height_px)
            ids,z,_,normal=tr.cast(eye,rays,False,True)
            choose=(tr.names[ids]==row['id']) & np.isfinite(z)
            group.append(((eye+rays[choose]*z[choose,None]).astype('f4'),normal[choose],ids[choose]))
        xyz,n,ids=[np.concatenate(values)for values in zip(*group)]
        vox=np.floor((xyz-dst)/spacing).astype('i8')+512
        _,keep=np.unique((vox[:,0]<<22)+(vox[:,1]<<11)+vox[:,2],return_index=True)
        data=dict(points=xyz[keep],normals=n[keep],radius_m=np.full(len(keep),spacing*.982,'f4'),
                  semantic_class=tr.labels[ids[keep]],proxy_id=np.full(len(keep),names.index(row['id']),'u2'),
                  material_class=materials[ids[keep]])
        for key in fields:base[key].append(data[key])
        log.append(dict(key=row["id"],origins=eyes,rays_per_origin=width*height_px,hits=len(xyz),
                        spacing_m=spacing,radius_m=spacing*.982,surfels=len(keep)))
        print(row["id"],len(xyz),'raw',len(keep),'discs',flush=True)
    rows={k:np.concatenate(v)for k,v in base.items()}
    pts=rows['points']
    order=np.lexsort((*pts.T,*np.floor(pts.T/3)))
    assert np.isfinite(pts).all()
    assert np.all(pts<=meta["lidar_valid_bounds"][1])and np.all(pts>=meta["lidar_valid_bounds"][0])
    file=folder/'visible_surface.npz'
    np.savez_compressed(file,**{k:v[order]for k,v in rows.items()},**meta,
        survey_class=np.zeros(len(pts),'u1'),input_support_count=np.zeros(len(pts),'i4'))
    meta=read(BASE/'lidar.json')
    meta.update(surfels=len(pts),classes={0:len(pts)},
                material_counts={Material(int(k)).name:int(v)for k,v in zip(*np.unique(rows["material_class"],return_counts=True))},
                stationary_vehicle_override=dict(scooter_m=.012,van_and_truck_m=.022,spacing_rule='other classes unchanged at base voxel spacing',
                    raycast_origins=sum(len(k['origins'])for k in log),
                    raw_hits=sum(k['hits']for k in log),seed=356392,
                    new_static_points=sum(k['surfels']for k in log)))
    write(folder/'lidar.json',meta)
    write(CHECK/'acquisition.json',dict(source=digest(name),refined=digest(file),other_points_retained=int(kept.sum()),objects=log))

def compare():
    a=BASE/'visible_surface.npz'
    b=NEW/'visible_surface.npz'
    meta=dict(before=digest(a),after=digest(b),tests={})
    for mode,novel in [('survey',False),('heldout',True)]:
        baseline=CHECK/(mode+'-base')
        refined=CHECK/(mode+'-refined')
        for dest,source in ((baseline,a),(refined,b)):
            if not (dest/'index.json').is_file() or read(dest/'index.json')['source']!=digest(source):
                run(dest,source,novel)
        stats=[]
        old=read(baseline/'index.json')
        new=read(refined/'index.json')
        for group in [old,new]:
            r=group['summary']
            r['fraction']=r['geometric_within_15cm']/r['reference_rays']
            relative=[]
            for record in group['rows']:
                target=(baseline if group is old else refined)/record['sample']
                assert digest(target)==record['sha256']
                with np.load(target,allow_pickle=False) as z:
                    valid=z["on_vehicle"]&np.isfinite(z['geometric'])
                    relative.extend(np.abs(z['reference'][valid]-z['geometric'][valid]).tolist())
            r['matched_ray_abs_error_m']=dict(zip(('p50','p90','p95','p99','max'),np.percentile(relative,[50,90,95,99,100]).tolist()))
            stats.append(r)
        assert stats[0]['reference_rays']==stats[1]['reference_rays']
        for r,q in zip(old['rows'],new['rows'],strict=True):
            assert r['key']==q['key'] and r['origin_m']==q['origin_m']
            with np.load(baseline/r['sample'])as l,np.load(refined/q['sample'])as m:
                for key in ('beam','reference','on_vehicle'):
                    assert np.array_equal(l[key],m[key])
        print('COMPARED',mode,stats,flush=True)
        meta['tests'][mode]=stats
    write(CHECK/'summary.json',meta)

if __name__=='__main__':
    import sys
    if '--compare-only'not in sys.argv:acquire(NEW)
    compare()

