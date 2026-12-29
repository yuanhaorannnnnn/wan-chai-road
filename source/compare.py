"""Independent check after construction. Read reference and rebuilt directories only."""
import argparse, json, sys, hashlib, os, subprocess, tempfile
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image

def load(p):
    return json.loads(p.read_bytes())

def sha(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()

def plates(a,b):
    out={}
    assert {p.name for p in a.glob('*.png')}=={p.name for p in b.glob('*.png')}
    for x in sorted(a.glob('*.png')):
        with Image.open(x)as left, Image.open(b/x.name)as right:
            assert left.size==right.size==(3840,2160)
            delta=np.abs(np.asarray(left.convert('RGB'),dtype='i2')-np.asarray(right.convert('RGB'),dtype='i2'))
            out[x.name]=dict(mean=float(delta.mean()),max=int(delta.max()),p99=float(np.percentile(delta,99)),
                             identical=sha(x)==sha(b/x.name))
    assert len(out)==6
    return out

def inspect(bp,master):
    with tempfile.TemporaryDirectory()as t:
        target=Path(t)/'readback.json'
        subprocess.run([bp,'-B',str(Path(__file__).with_name('inspect_blend.py')),str(master),str(target)],check=True)
        return load(target)

def compare_scene(a,b):
    assert set(a)==set(b)
    return {k:dict(total=len(a[k]),different=sorted(x for x in set(a[k])|set(b[k]) if a[k].get(x)!=b[k].get(x)))for k in a}

def world(a,b):
    from roadworld.district.geometry import primitives
    from hk5.transfer import original
    def allparts(base):
        return {str(x.relative_to(base)) for x in (base/'world/city').rglob('*.glb')}
    keys=allparts(a)
    assert keys==allparts(b)
    different=[]
    colors=Counter()
    byte_identical=0
    for key in sorted(keys):
        u,v=(p.joinpath(key).read_bytes() for p in (a,b))
        if u==v:
            byte_identical+=1
            continue
        left,right=original(u),original(v)
        if len(left)!=len(right):
            different.append([key,'primitive count'])
            continue
        for x,y in zip(left,right):
            for k in ('xyz','normal','indices','uv','colors','label','photo','material'):
                if not np.array_equal(getattr(x,k),getattr(y,k)):
                    different.append([key,k])
        for x,y in zip(primitives(u),primitives(v)):
            if x.colors is None or y.colors is None or x.colors.shape!=y.colors.shape:continue
            diff=np.abs(x.colors.astype('i2')-y.colors.astype('i2'))
            colors.update({i:int(n)for i,n in enumerate(np.bincount(diff.ravel()))if n})
    def asset(root,path):
        return root/path if (root/path).exists() else root/path.replace('roadside/', 'world/static/')
    hashes={}
    for path in ['world/contact_mesh.npz','world/coverage.npz','world/visible_surface.npz',
                 'world/calibration.json','roadside/fixtures.json','roadside/pursuit.npz',
                 'roadside/shell.npz','vehicle-fixtures.json']:
        hashes[path]=sha(asset(a,path))==sha(asset(b,path))
    for folder in (a,b):
        assert sha(folder/'world/district.json')==load(asset(folder,'roadside/index.json'))['district']
    poses=[load(p/'drive.json')['poses']for p in (a,b)]
    assert len(poses[0])==len(poses[1])==528
    matches=sum(all(x[k]==y[k]for k in ('K','world_from_camera','frame','seconds','signal_states'))for x,y in zip(*poses))
    return dict(glb=len(keys),glb_identical=byte_identical,authoring_differences=different,changed_files_color_delta_bins=dict(colors),
                exact_inputs=hashes,matched_drive_poses=matches)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('reference',type=Path)
    ap.add_argument('rebuilt',type=Path)
    ap.add_argument('report',type=Path)
    args=ap.parse_args()
    a,b=args.reference.resolve(),args.rebuilt.resolve()
    assert a!=b and not a.samefile(b)
    bp=os.environ.get('BP','python3')
    sys.path.insert(0,str(Path(os.environ['HK_MAIN'])))
    data={'photos':plates(a/'Visual',b/'Visual'),'roadworld':world(a/'Roadworld/D',b/'Roadworld/D')}
    data['scene']=compare_scene(*(inspect(bp,p/'Visual/WanChai.blend') for p in (a,b)))
    data['files']={k:{str(x.relative_to(d)):sha(x) for x in list(sorted((d/'Visual').iterdir()))+[d/'Roadworld/D/world/manifest.json']}for k,d in [('release',a),('rebuild',b)]}
    args.report.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    w=data['roadworld']
    assert not w['authoring_differences'] and w['matched_drive_poses']==528 and all(w['exact_inputs'].values())
    assert all(not row['different'] for name,row in data['scene'].items()if name!='images')
    assert set(data['scene']['images']['different'])<= {'R5 · 灣仔道 · 4K'}
    assert max(x['max']for x in data['photos'].values())<=1
    print('Header and container digests are diagnostic. Content checks passed.')

if __name__=='__main__':main()
