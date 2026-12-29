"""Assemble only final deliverables. The model and district must already have been built."""
from pathlib import Path
import shutil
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
