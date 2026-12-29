"""Verify asset topology, links and the delivery-time physics and camera contract."""
import os,sys,json,subprocess
from pathlib import Path
import numpy as np
from hk5.base import A,D,H,OUT,STUDY,read,write,digest
from roadworld.worlds import read_package
from roadworld.district.geometry import primitives

def triangles(path,inspect_edges=False):
    with np.load(path)as z:
        v=z['vertices'];t=z['triangles']
        assert np.isfinite(v).all()and 0<=t.min()<=t.max()<len(v)
        tri=v[t].astype('f8')
        cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        area=np.linalg.norm(cross,axis=1)*.5
        rec=dict(source=digest(path),vertices=len(v),triangles=len(t),min_area_m2=float(area.min()),
                 flat_or_collapsed=int((area<1.e-12).sum()),xyz=[v.min(0).tolist(),v.max(0).tolist()])
        assert rec['flat_or_collapsed']==0
        if inspect_edges:
            edge=np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[0,2]]])
            x,y=np.min(edge,axis=1),np.max(edge,axis=1)
            _,n=np.unique(x.astype('i8')*len(v)+y,return_counts=True)
            rec.update(boundary_edges=int((n==1).sum()),nonmanifold_edges=int((n>2).sum()),non_upward=int((cross[:,2]<=0).sum()),
                 material_triangles={str(int(a)):int(b)for a,b in zip(*np.unique(z['material_ids'],return_counts=True))})
            assert not rec['nonmanifold_edges']and not rec['non_upward']
    return rec

def inspect():
    pkg=read_package(D,None)
    source=read(D/'provenance.json')
    doc=pkg.district.doc
    world=pkg.manifest
    assert world['id']==doc['id']=='hk-wan-chai-282-r5'
    assert abs(world['route_length_m']-282.034)<.001
    for k,sha in world['derived_sha256'].items():assert digest(D/k)==sha,(k,sha)
    for k,sha in doc['bindings'].items():
        assert digest(D/k)==sha
        if k!='visible_surface.npz':
            assert digest(A/'world'/k)==sha
    for k,v in source['texture_sha256'].items():assert digest(OUT/'material'/k)==v,k
    if '--trial' not in sys.argv:
        for k,v in source['script_sha256'].items():assert digest(OUT/'source/hk5'/k)==v,k
    # Actual indices, seam ownership and geometric winding, without display assumptions.
    road=triangles(D/'contact_mesh.npz',True)
    shell=triangles(OUT/'D/roadside/shell.npz')
    skin=read(OUT/'D/roadside/index.json')
    for file,sha in [('shell.npz','shell_sha256'),('fixtures.json','fixture_sha256'),('pursuit.npz','controller_table_sha256')]:
        assert digest(OUT/'D/roadside'/file)==skin[sha]
    assert skin['district']==digest(D/'district.json')
    metadata=read(STUDY/'surfaces_D.json')["primitives"]
    # Sample the retained triangles, including both extremes of each source interval.
    valid=0
    with np.load(OUT/'D/roadside/shell.npz')as z:
        v=z['vertices'];t=z['triangles'];own=z['geometry_id'];ids=z['source_face']
        assert own.min()>0 and own.max()<=len(metadata)
        leaf=None;objs=None
        for gid in np.unique(own):
            source=metadata[int(gid)-1]
            key=source['key']
            if key!=leaf:
                objs=primitives(pkg.district.read(pkg.district.by_name[key]))
                leaf=key
            ob=objs[source['primitive']]
            subset=np.flatnonzero(own==gid)
            assert len(ob.indices)>ids[subset].max()
            corners=ob.xyz[ob.indices[ids[subset]]]
            assert np.array_equal(v[t[subset]],corners),key
            valid+=len(subset)
    assert valid==shell['triangles']
    shell['source_triangle_matches']=valid
    with np.load(D/'coverage.npz')as z:
        x,y=z['x_m'],z['y_m']
        a=z['valid_cells_flat'];cells=z['cell_material_ids']
        assert np.all(np.diff(a)>0)and np.isfinite(z['vertex_z_m']).all()
        assert len(cells)==len(a)and 2*len(a)==road['triangles']
        assert a[0]>=0 and a[-1]<(len(x)-1)*(len(y)-1)
        assert np.allclose(np.diff(x),.125)and np.allclose(np.diff(y),.125)
        ids=world['contact']['material_ids']
        known={ids[str(k)]:int(n)for k,n in zip(*np.unique(cells,return_counts=True))}
        cover=dict(xy_shape=[len(x),len(y)],step_m=.125,area_m2=len(a)*.125*.125,
            unsupported=int((len(x)-1)*(len(y)-1)-len(a)),classes=known,station_m=[12.,293.])
    with np.load(D/'visible_surface.npz')as z:
        p=z['points'];n=z['normals'];r=z['radius_m']
        assert len(p)==world['lidar']['surfels']==len(r)==len(n)
        assert np.isfinite(p).all()and np.isfinite(n).all()and np.isfinite(r).all()and r.min()>0
        assert np.allclose(np.linalg.norm(n,axis=1),1,rtol=.0001)
        lidar=dict(ordered=str(z['spatial_order']),points=len(p),
            counts_by_radius_mm={str(round(1000*float(k),3)):int(v)for k,v in zip(*np.unique(r,return_counts=True))},
            coverage_complete=bool(z['coverage_complete']),sensor_inputs=world['lidar']['material_counts'])
    out=dict(world=world['id'],schema=world['schema_version'],manifest_sha256=digest(D/'manifest.json'),
           district_sha256=digest(D/'district.json'),origin_m=doc['origin'],route_m=world['route_length_m'],
           station_coverage=cover,mesh=road,shell=shell,lidar=lidar,assets=len(pkg.district.by_name),spawn=world['spawn'])
    print('TOPOLOGY',road,'support',cover,'shell',valid,'LiDAR',len(p),flush=True)
    if '--trial' not in sys.argv:write(STUDY/'topology.json',out)

if __name__=='__main__':inspect()

