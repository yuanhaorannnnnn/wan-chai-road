"""Exterior photography. One reproducible morning rig, different from the locked calibration control.
Each shot has continuous world-space motion, fixed focal length and a measured moving focus distance.
"""
from argparse import Namespace
from dataclasses import dataclass
from math import sin,pi
from functools import lru_cache
import numpy as np
from .base import OUT,STUDY,A,read,write,digest
import hashlib
from pathlib import Path
FPS=24

def settings(draft=False,width=3840,samples=128):
    return Namespace(variant='D',work=draft,only=None,device='OPTIX',width=width,samples=samples,
            sky=3.92,sun=8.2,exposure=.744,direction=(44,41),angle=1.19,haze=.000855,solar_rgb=(1,.921,.847))

@dataclass(frozen=True)
class Shot:
    key:str
    title:str
    duration:float
    lens:float
    fstop:float
    start:tuple
    end:tuple
    # slight dolly offset along a horizontal arc and vertical crane
    arc:tuple=(0.,0.,0.)
    @property
    def count(self):return round(self.duration*FPS)
    def pose(self,f):
        return ledger()[self.key][f-1]
    def compile(self,f):
        from .views import view
        # ease into the moving view with a constant residual velocity through the cut
        x=(f-1)/(self.count-1)
        t=x-.43*sin(x*2*pi)/(2*pi)
        p=np.array(self.start)*(1-t)+np.array(self.end)*t
        p[:3]+=np.asarray(self.arc)*np.sin(pi*t)
        result=view(*p[:3],p[3:6].tolist(),self.lens)
        result.update(fstop=self.fstop,focus_m=float(p[6]),title=self.title,source=self.key,
                      role='photographic inspection, synthetic camera')
        return result

CUTS=[
   Shot('wake','克街站前',4.,30,7.1,(11.8,1.59,4.36,43.6,-1.21,7.201,23.14),
        (19.69,.484,2.117,56.3,1.482,4.5,24.73),(.059,.184,-.271)),
   Shot('delivery','送貨電單車',3.,48,4.,(25.503,-1.58,1.488,30.138,-4.232,.859,5.16),
        (26.514,-.361,1.013,30.468,-4.341,.797,5.246),(.046,.069,-.091)),
   Shot('flower','花舍',3.,58,4.,(51.417,6.657,1.59,55.003,8.619,1.478,3.684),
        (52.727,6.485,1.417,55.117,8.49,1.529,3.026),(-.015,-.062,.037)),
   Shot('bays','轉角早茶',4.25,49,6.3,(93.76,-2.183,5.629,75.321,-10.957,7.964,20.51),
        (88.853,-4.14,3.073,76.657,-9.928,3.81,13.461),(.416,-.032,-.052)),
   Shot('meter','紅的士',3.75,40,5.6,(133.633,.125,1.037,141.411,3.567,.945,7.092),
        (136.289,-1.423,1.538,141.18,3.385,.971,6.261),(.325,.103,-.167)),
   Shot('crossing','街角新光',4.,29,6.3,(151.606,2.146,1.707,166.036,-9.228,5.935,18.04),
        (158.66,1.422,2.386,166.981,-10.202,4.722,12.91),(.12,.243,-.046)),
   Shot('paper','竹棚下',3.5,39,5.6,(211.423,2.001,3.186,227.139,-8.862,8.176,19.26),
        (216.353,1.502,2.465,226.143,-9.218,6.754,14.54),(.28,-.163,.114)),
   Shot('citrus','順景果欄',3.,48,4.,(240.826,6.342,1.579,243.251,8.856,1.222,3.134),
        (242.113,6.437,1.327,243.785,8.78,1.21,2.571),(.011,-.181,-.011)),
   Shot('far','天樂里',4.5,40,8.,(263.108,1.2,1.811,291.752,-3.25,3.287,29.77),
        (272.514,.23,4.217,297.425,-5.7,9.135,27.34),(.162,-.069,-.351))]
ALTS=[
   Shot('coffeehouse','新都冰室',3.,50,4.,(31.255,2.517,2.281,24.522,6.822,6.393,8.647),
        (30.103,3.605,2.073,24.666,6.934,6.454,7.816)),
   Shot('freight','港島鮮果',3.25,41,6.3,(64.011,1.056,1.621,56.224,4.111,1.341,7.239),
        (63.473,-1.72,1.443,56.422,3.974,1.543,8.021)),
   Shot('gilded','燈籠與金字',3.5,48,5.6,(88.44,-5.834,2.853,77.343,-11.154,3.446,12.046),
        (86.26,-4.073,1.916,77.501,-10.463,2.801,10.371)),
   Shot('teashop','騎樓',3.,55,4.,(80.862,-11.95,1.69,78.965,-16.674,2.645,4.356),
        (80.911,-13.261,1.543,78.968,-17.142,2.59,3.352)),
   Shot('lunch','街市',3.,40,5.6,(174.435,3.242,1.327,189.821,7.723,3.47,15.27),
        (178.371,4.291,1.71,200.261,6.297,3.831,18.521)),
   Shot('clocks','太平鐘錶',3.,54,5.6,(259.974,-2.257,1.935,270.05,-6.975,6.74,12.36),
        (261.567,-3.509,1.273,270.02,-7.088,6.685,10.683))]

by_key={q.key:q for q in CUTS+ALTS}
ORDER=['wake','coffeehouse','delivery','bays','meter','crossing','lunch','citrus','far']
CUTS=[by_key[k] for k in ORDER]
ALTS=[q for k,q in by_key.items()if k not in ORDER]

def save_path():
    write(STUDY/'cameras.json',dict(
        frame_rate=FPS,duration_frames=sum(q.count for q in CUTS),
        order=[q.key for q in CUTS],shots={s.key:[s.compile(k) for k in range(1,s.count+1)]for s in CUTS+ALTS},
        definitions=hashlib.sha256(repr(CUTS+ALTS).encode()).hexdigest()))

@lru_cache(None)
def ledger():
    doc=read(STUDY/'cameras.json')
    assert doc['definitions']==hashlib.sha256(repr(CUTS+ALTS).encode()).hexdigest()
    return doc['shots']

def labels():
    return {s.key:s.title for s in CUTS+ALTS}

def take_pose(key):
    s=next(q for q in CUTS+ALTS if q.key==key)
    return s.pose(s.count//2)

def optical(cam,c):
    cam.data.dof.use_dof=bool(c.get("fstop"))
    cam.data.dof.aperture_fstop=c.get("fstop",8.)
    cam.data.dof.aperture_blades=9
    cam.data.dof.focus_distance=c.get("focus_m",10.)

def render_takes(cfg,jobs,folder):
    import bpy, time
    from .studio import assemble,set_camera
    scene,cam,cat,families,rig=assemble(cfg)
    folder.mkdir(parents=True,exist_ok=True)
    write(folder/'rig.json',rig)
    for key,c,taxi in jobs:
        start=time.monotonic()
        out=folder/(key+'.png')
        if cfg.resume and out.exists() and out.with_suffix('.json').exists():
            if read(out.with_suffix('.json'))['sha256']==digest(out):continue
        for inst in cat.doc['instances']:
            if inst.get('signal_group_id'):
                name='mast-'+c['signal_states'][inst['signal_group_id']]
                bpy.data.objects[inst['id']].data=families[name]
        actor=bpy.data.objects.get('models/taxi.glb')
        if actor:actor.hide_viewport=actor.hide_render=not taxi
        optical(cam,c)
        calibration=set_camera(scene,cam,c,cfg.width)
        scene.render.filepath=str(out)
        bpy.ops.render.render(write_still=True)
        write(out.with_suffix('.json'),dict(s_m=c['s_m'],seconds=c['seconds'],taxi_present=taxi,
                signals=c['signal_states'],focus_m=c.get("focus_m"),fstop=c.get("fstop"),**calibration,
                elapsed=time.monotonic()-start,sha256=digest(out)))
        print('FRAME',key,round(time.monotonic()-start,2),flush=True)

def frames(args):
    from .studio import jobs
    if args.mode=='board':
        for s in CUTS+ALTS:
            if args.keys and s.key not in args.keys:continue
            for suffix,t in zip(('i','m','o'),(1,s.count//2,s.count)):
                yield s.key+'-'+suffix,s.pose(t),True
    elif args.mode=='stills':
        for key in args.keys:
            if key in labels():yield key,take_pose(key),True
            else:yield from jobs(Namespace(names=[key]))

if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=['board','stills','plan'])
    cli.add_argument('keys',nargs='*')
    cli.add_argument('--work',action='store_true')
    cli.add_argument('--resume',action='store_true')
    cli.add_argument('--tag',default="plates")
    cli.add_argument('--width',type=int,default=1280)
    cli.add_argument('--samples',type=int,default=16)
    args=cli.parse_intermixed_args()
    if args.mode=='plan':
        save_path()
        raise SystemExit(0)
    cfg=settings(args.work,args.width,args.samples)
    cfg.resume=args.resume
    path=OUT/'scratch'/args.tag/'D' if args.work else OUT/'outputs'/args.tag/'D'
    render_takes(cfg,frames(args),path)

