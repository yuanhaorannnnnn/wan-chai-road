"""Independent plan clearance and loaded tire/support measurements for the R5 curb vehicles."""
from .base import STUDY, A, D, CACHE, write, read, digest
import numpy as np
from .probe import catalogue
from roadworld.district.geometry import primitives
from roadworld.scene import RoadSurface
from tools.hk_pilot.alignment import drive_xy
from .mesh import matz

def axis(angle):
    c,s=np.cos(angle),np.sin(angle)
    return np.stack((np.stack([c,s],-1),np.stack([-s,c],-1)),-2)

def clearance(box, centers, basis, half):
    """Largest separating-axis margin in plan. Positive proves a lower bound for gap."""
    fixed=axis(box['yaw_rad'])
    d=centers-np.asarray(box['center_m'])[:2]
    lam=np.abs(basis@fixed.T)
    r=np.asarray(box["size_m"][:2])*.5
    local=abs(d@fixed.T)-(r+np.sum(lam*half[...,None],axis=1))
    moving=abs(np.sum(d[:,None]*basis,axis=2))-(half+lam@r)
    return np.maximum(local.max(1),moving.max(1))

def run(draft):
    cat=catalogue('D',draft)
    extras=read(STUDY/'vehicle-fixtures.json')
    ids={r['id']:r for r in read(STUDY/'service-vehicles.json')}
    sides=read(STUDY/'sidewalk-objects.json')+read(A/'review/bodies.json')
    ground=RoadSurface((A/'world' if draft else D)/'coverage.npz')
    known={r["key"]:r for group in cat.doc["layers"].values() for r in group}
    s=np.linspace(12,293,5621)
    u=drive_xy(s+.025)-drive_xy(s-.025)
    poses=drive_xy(s)
    basis=axis(np.arctan2(u[:,1],u[:,0]))
    from embreex.rtcore_scene import EmbreeScene
    from embreex.mesh_construction import TriangleMesh
    road=EmbreeScene()
    meshes=[]
    for key in known:
        if not key.startswith(('road/lane_','road/patches','road/markings','road/inspection_','road/rainwater','road/gutters')):continue
        for p in primitives(cat.read(known[key])):
            meshes.append(TriangleMesh(road,np.ascontiguousarray(p.xyz,'f4'),np.ascontiguousarray(p.indices,'i4')))
    table=[]
    for box in extras:
        key=box["id"]
        r=ids[key]
        ps=primitives(cat.read(known[key]))
        tyre=np.concatenate([p.xyz for p in ps if p.label=="Tyre"])
        local=(tyre-r['origin'])@np.asarray(r["rotation"])
        centers=np.asarray(r['tire_xy'])
        k=np.linalg.norm(local[:,None,:2]-centers,axis=2).argmin(axis=1)
        gaps=[]
        visible=[]
        tyre_floor=[]
        for i,xy in enumerate(centers):
            inds=np.flatnonzero((k==i)&(local[:,2]<.022))
            assert len(inds)>1,(key,i)
            points=tyre[inds]
            z=ground.heights(points[:,:2])[0]
            assert np.all(np.isfinite(z)),key
            t=road.run(np.ascontiguousarray(points+[0,0,.275],'f4'),np.tile(np.array([[0,0,-1]],'f4'),(len(points),1)),output=1)
            assert (t['geomID']>=0).all()
            gaps.append(1000*float(np.min(points[:,2]-z)))
            visible.append(1000*(float(t['tfar'].min())-.275))
            tyre_floor.append(len(inds))
        path=clearance(box,poses,basis,np.array([2.45,1.0]))
        others=[b for b in sides+extras if b["id"]!=key]
        existing=clearance(box,np.array([x['center_m'][:2]for x in others]),
                           axis(np.array([x['yaw_rad'] for x in others])),
                           np.array([x['size_m'][:2]for x in others])*.5)
        row=dict(id=key,sha256=known[key]["sha256"],wheels=len(gaps),
             min_tire_support_mm=gaps,min_tire_surface_mm=visible,
             tire_vertex_counts=tyre_floor,clearance_plan_bound_m=float(path.min()),critical_s_m=float(s[path.argmin()]),
             nearest_other_fixture=others[existing.argmin()]["id"],fixture_plan_bound_m=float(existing.min()))
        table.append(row)
        print(key, "support",np.round(gaps,2),"skin",np.round(visible,2),"margin",round(path.min(),3),round(existing.min(),3),row["nearest_other_fixture"],flush=True)
    total=dict(draft=draft,world_sha256=None if draft else digest(D/'district.json'),n_s=len(s),
               method="5 cm steps. Plan projection of a 4.90 x 2.00 m test envelope tangent to drive_xy. Axis separation is a lower bound at the sampled poses. No interpolation claim. For tires use actual Tyre vertices below 22 mm in the fitted frame. Positive is clearance, negative intersects support or visual surface.",
               vehicles=table,tires=sum(i["wheels"]for i in table),
               route_min_m=min(i['clearance_plan_bound_m']for i in table),
               other_min_m=min(i['fixture_plan_bound_m']for i in table),
               contact_abs_max_mm=max(abs(x)for row in table for x in row['min_tire_support_mm']),
               visual_abs_max_mm=max(abs(x)for row in table for x in row['min_tire_surface_mm']))
    write(CACHE/'curbside.json' if draft else STUDY/'physics/curbside.json',total)
    print({k:v for k,v in total.items() if k not in ('vehicles','method')})
    assert total['route_min_m']>0 and total['other_min_m']>0
    assert total['contact_abs_max_mm']<5 and total['visual_abs_max_mm']<10

if __name__=='__main__':
    import sys
    run('--draft' in sys.argv)
