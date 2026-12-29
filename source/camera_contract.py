"""Complete the district manifest at packaging time for the live Roadworld camera.

The district reader and task camera accept an earlier schema that omitted the validity text.
The API status builder requires it. Neither geometry nor calibration changes in this step.
"""
from hk5.base import D,OUT,STUDY,read,write,digest
import json
from roadworld.worlds import read_package

SCOPE=('Authored street exteriors along the 282.034 m Wan Chai route, with inferred near-field '
       'geometry and distant survey context. Synthetic colours, shadows, thin-glass approximation '
       'and incomplete far depth. No photometric ground truth or off-route coverage guarantee.')
def finalize():
    if D!=(OUT/'D/world').resolve() or (OUT/'DELIVERED.sha256').exists():
        raise ValueError('Expected a new, unsealed R5 district')
    path=D/'manifest.json'
    old=digest(path)
    manifest=read(path)
    assert manifest['id']=='hk-wan-chai-282-r5' and manifest['rgb']['renderer']=='district'
    assert all(digest(D/q)==v for q,v in manifest['derived_sha256'].items())
    if manifest['rgb'].get('validity')==SCOPE:return
    if 'validity' in manifest['rgb']:raise ValueError('Unexpected existing camera claim')
    olddoc=read(path)
    manifest['rgb']['validity']=SCOPE
    tmp=path.with_suffix('.camera.tmp')
    with tmp.open('xb') as out:
        out.write((json.dumps(manifest,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode())
    check=read(tmp)
    assert check['rgb'].pop('validity')==SCOPE and check==olddoc
    assert digest(path)==old
    tmp.replace(path)
    result=read_package(D,None)
    assert result.manifest['rgb']['validity']==SCOPE
    write(STUDY/'catalogue/camera-contract.json',dict(initial=old,version=digest(path),district=digest(D/'district.json'),
            fields_changed=['rgb.validity'],scope=SCOPE,derived_sha256=manifest['derived_sha256']))
    print('Camera coverage text bound',digest(path))
if __name__=='__main__':finalize()
