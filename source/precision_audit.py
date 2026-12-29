"""Replay the same two vehicle tests using the installed optional native triangle actors."""
import sys
import numpy as np
from time import perf_counter
from hk5.base import D,OUT,STUDY,write,read,digest
import os
from pathlib import Path
os.environ['WAN_CHAI_DATA']=str(OUT/'D')
sys.path.insert(0,str(Path(__file__).with_name('checks')))
import observe

def validate(equal_origin=False):
    start=perf_counter()
    scene,actors,record=observe.load(D)
    record['load_s']=perf_counter()-start
    root=STUDY/'physics/sampling'
    for case in ('survey','heldout'):
        folder=root/(case+'-refined')
        data=read(folder/'index.json')
        assert data['source']==digest(D/'visible_surface.npz')
        results=[];residual=[];worst=None;all_errors=[]
        for r in data['rows']:
            file=folder/r['sample']
            assert digest(file)==r['sha256']
            with np.load(file,allow_pickle=False)as f:
                rays=f['beam'].astype('f8')
                expected=f['reference'].astype('f8')
                ref=f['on_vehicle']
            eye=np.asarray(r["origin_m"])
            if equal_origin:eye=eye.astype("f4").astype("f8")
            hit=observe.cast(scene,actors,eye,rays)
            phys=observe.cast(scene,actors,eye,rays,'physical',r['seed'])
            match=(hit.hit_actor_ids==r['key'])&ref
            delta=np.abs(expected-hit.ranges_m)
            measure=ref&np.isfinite(delta)
            n=int(np.sum(match&(delta<=.15)))
            residual.extend(delta[match])
            all_errors.extend(delta[measure])
            valid=(phys.hit_actor_ids==r['key'])&match
            assert np.allclose(hit.ranges_m[valid],phys.ranges_m[valid])
            assert (phys.material_ids[valid]>=3).all()and (phys.material_ids[valid]<=8).all()
            if worst is None or worst['error_m']<np.max(delta[measure]):
                idx=np.argmax(np.where(measure,delta,-1))
                worst=dict(sample=r['sample'],ray=int(idx),key=r['key'],error_m=float(delta[idx]),observed=hit.hit_actor_ids[idx])
            results.append(dict(asset=r['key'],sample=r['sample'],rays=int(ref.sum()),instance_hits=int(match.sum()),within_15cm=n,
                       nohit=int((ref&~measure).sum()),physical_hits=int(valid.sum()),raydrop=int(np.sum(match&(phys.status=='raydrop')))))
        def stats(g):
            return dict(zip(('median','p95','p99','max'),np.percentile(g,[50,95,99,100]).tolist()))
        total=sum(x['rays']for x in results)
        score=dict(records=len(results),reference=total,instance_hits=sum(x['instance_hits']for x in results),
             fraction_same_actor_and_depth=sum(x['within_15cm']for x in results)/total,
             no_hit=sum(x['nohit']for x in results),physical_hits=sum(x['physical_hits']for x in results),
             depth_abs_m=stats(all_errors),assigned_abs_m=stats(residual),worst=worst)
        print(case,score,flush=True)
        record[case]=dict(summary=score,results=results)
    record['interpretation']='Checks agreement of two ray kernels on the same synthetic asset. Thin glass skipped. No claim about actual sensor calibration or real-world geometry.'
    record["origin_precision"]="match Embree float32 origin" if equal_origin else "as-authored float64 origin"
    write(root/('equal-origin.json' if equal_origin else 'mesh.json'),record)

if __name__=='__main__':
    validate()
    validate(True)

