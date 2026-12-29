"""Assemble only final deliverables. The model and district must already have been built."""
from pathlib import Path
import os, shutil, subprocess, json
from hk5.base import digest, OUT, STUDY, read, write
from hk5.album import PLATES

target = Path('/work/result')
vis = target / 'Visual'
assert (vis/'WanChai.blend').is_file()
selected={'wake':'01 克街站前','coffeehouse':'02 新都冰室','delivery':'03 速递电单车',
          'bays':'04 锦华大楼','meter':'05 红的士','citrus':'06 顺景果栏'}
assert [list(PLATES).index(key)+1 for key in selected]==[1,2,3,6,10,14]
for key,title in selected.items():
    image=OUT/'outputs/plates/D'/(key+'.png')
    assert read(image.with_suffix('.json'))['sha256']==digest(image)
    shutil.copyfile(image,vis/(title+'.png'))

rw=target/'Roadworld'
shutil.copytree(Path('/input/source/runtime'),rw)
for sub in ['world','roadside']:
    shutil.copytree(OUT/'D'/sub,rw/'D'/sub)
(rw/'study').mkdir()
shutil.copyfile(STUDY/'surfaces_D.json',rw/'study/surfaces_D.json')
assert digest(rw/'study/surfaces_D.json')==read(rw/'D/roadside/index.json')['table_sha256']
for name in ['drive.json','vehicle-fixtures.json','bodies.json']:
    shutil.copyfile(OUT/'D'/name,rw/'D'/name)
assert len(read(rw/'D/drive.json')['poses'])==528
version=digest(rw/'D/world/manifest.json')
verification=read(STUDY/'verify-final.json')
assert verification['verified'] and verification['version']==version
def invoke(script,*args):
    raw=subprocess.check_output([os.environ['GP'],str(rw/'D'/script),*args])
    return json.loads(raw)
mounted=invoke('test_drive.py')
taxi=invoke('replay.py','--mode','both')
lidar=invoke('observe.py')
assert len(mounted['mounted_vs_stock'])==11
assert all(r['mounted']['body']==r['aim'] and r['matched_without_geometry']['body'] is None for r in mounted['mounted_vs_stock'])
assert len(taxi)==2 and all(r['ok']for r in taxi) and taxi[0]['first_body'] is None and taxi[1]['first_body']=='taxi'
assert len(lidar['sampled_hits'])==11 and min(lidar['sampled_hits'].values())>0
write(rw/'verification.json',dict(world=verification,checks=dict(mounted=mounted,clear_and_obstructed=taxi,lidar=lidar),scope='Independent build. Simulated contacts and geometry only. No field calibration.'))
files=sorted(p for p in rw.rglob('*') if p.is_file())
(rw/'SHA256SUMS').write_text(''.join(f'{digest(f)}  {f.relative_to(rw)}\n' for f in files))
print(version,len(files),'runtime files verified')
