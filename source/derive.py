"""Recreate the upstream camera & tile inputs, without relying on old renders."""
import csv, json, zipfile
from tools.hk_pilot.source import OUT, REV, RAW, archive
from tools.hk_pilot.camera import views, SignalController, expose
from tools.hk_pilot.drive import COUNT, FPS, drive_shot
from tools.hk_pilot.alignment import TILES
from roadworld.worlds import read_package
from roadworld.scene import file_sha256

world = read_package(OUT/'world',None)
clock = SignalController.from_document(world.district.doc['experiment']['pilot_signals']['clock'])
def stamp(c):
    c['signal_states']=expose(world.district.doc['instances'],clock,c['seconds'])
    return c
def save(name,d):
    (REV/name).write_text(json.dumps(d,ensure_ascii=False,indent=2))
(REV/'refined').mkdir()
shots=views(1600)
shots['clear']=shots['forward']
for name,c in shots.items():
    save('refined/'+name+'.json',stamp(c))
rows=[]
for j in range(COUNT):
    c=drive_shot(12+281*j/(COUNT-1))
    c.update(seconds=1.5+j/FPS,frame=j)
    rows.append(stamp(c))
save('drive.json',dict(fps=FPS,frames=COUNT,poses=rows))
tiles=[]
for tile in TILES:
    k='tile_'+tile
    with (RAW/'GridIdx_OBJ.csv').open(encoding='utf-16')as f:
        row=next(x for x in csv.DictReader(f,delimiter='\t')if x['GRID_NAME']==k)
    with zipfile.ZipFile(archive(tile))as z:
        row['transform']=json.loads(z.read(k+'/config.json'))['model_transform']
    row['sha256']=file_sha256(archive(tile))
    tiles.append(row)
save('sources.json',dict(version=world.version,tiles=tiles,license='PlanD, local review only, redistribution not assessed',frame='EPSG:2326 metric Z up, local origin [835500,815900,0]',directories_only=['cedd.json','dop5000.json','ib1000.json']))
