"""Render frames from the packed native file without using the scene generator, original data or source maps.
Run with a Blender 4.3 Python. Separate directories are required for different camera/settings/master hashes.
"""
import os,sys,json,hashlib,tempfile,time,argparse
from pathlib import Path
import bpy

def digest(path):
    with path.open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()

def save(f,x):
    tmp=f.with_suffix('.tmp')
    tmp.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n')
    tmp.replace(f)

def render(args):
    out=Path(args.path).resolve()
    out.mkdir(exist_ok=True,parents=True)
    blend=Path(args.blend).resolve(strict=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result=bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    assert 'FINISHED' in result
    images=[i for i in bpy.data.images if i.source=='FILE']
    external=[i.filepath for i in images if not i.packed_file]
    assert not external and not list(bpy.data.libraries)
    assert not any(text.use_module for text in bpy.data.texts)
    assert len(bpy.data.scenes)==2
    scene=next(s for s in bpy.data.scenes if s.name.startswith('0'+str(args.scene)))
    bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    scene.frame_set(2)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    assert scene.camera is not None
    pref=bpy.context.preferences.addons['cycles'].preferences
    if args.cpu:
        scene.cycles.device='CPU'
        scene.cycles.denoising_use_gpu=False
        scene.render.threads=min(18,os.cpu_count())
        device=['CPU']
    else:
        pref.compute_device_type="OPTIX"
        pref.get_devices()
        device=[]
        for item in pref.devices:
            item.use=item.type=="OPTIX"
            if item.use:device.append(item.name)
        assert len(device)>0
        scene.cycles.device='GPU'
    scene.render.use_persistent_data=True
    if args.width:
        scene.render.resolution_x=args.width
        scene.render.resolution_y=args.width*9//16
    if args.samples:
        scene.cycles.samples=args.samples
        scene.cycles.adaptive_min_samples=min(args.samples,24)
        if args.samples<24:scene.cycles.use_adaptive_sampling=False
    if args.one_tile:scene.cycles.use_auto_tile=False
    if args.strict:
        assert (scene.render.resolution_x,scene.render.resolution_y)==(3840,2160)
        assert scene.cycles.samples==(128 if args.scene==2 else 224)
        assert scene.frame_start==1 and scene.frame_end==(780 if args.scene==2 else 587)
        assert scene.render.use_motion_blur==(args.scene==2)
        assert not args.cpu
    stamp=dict(file_sha256=digest(blend),blender=bpy.app.version_string,scene=scene.name,
              engine=scene.render.engine,world=scene['district_sha256'],seed=scene.cycles.seed,
              samples=scene.cycles.samples,minimum=scene.cycles.adaptive_min_samples,adaptive=scene.cycles.use_adaptive_sampling,
              threshold=scene.cycles.adaptive_threshold,denoiser=scene.cycles.denoiser,device=device,
              use_auto_tile=scene.cycles.use_auto_tile,film=scene.view_settings.view_transform,look=scene.view_settings.look,
              fps=scene.render.fps,exposure=scene.view_settings.exposure,use_motion_blur=scene.render.use_motion_blur,
              shutter=scene.render.motion_blur_shutter,frames=scene.frame_end,width=scene.render.resolution_x,
              height=scene.render.resolution_y,percentage=scene.render.resolution_percentage,
              external=external,packed=len(images),cameras=sum(o.type=='CAMERA'for o in scene.objects))
    if (out/'rig.json').exists():assert stamp==json.loads((out/'rig.json').read_bytes())
    else:save(out/'rig.json',stamp)
    print('RIG',stamp,flush=True)
    if args.frames:
        seq=args.frames
    else:
        seq=range(args.first,(args.last or scene.frame_end)+1)
    for f in seq:
        assert f>=1 and f<=scene.frame_end
        start=time.monotonic()
        path=out/('%04d.png'%f)
        side=path.with_suffix(".json")
        if side.exists() and path.exists():
            rec=json.loads(side.read_bytes())
            assert rec['frame']==f and rec['sha256']==digest(path),path
            continue
        scene.frame_set(f)
        bpy.context.view_layer.update()
        eye=scene.camera
        temp=out/('pending-%04d.png'%f)
        scene.render.filepath=str(temp)
        signals={o['controller']:o['state'] for o in scene.objects if o.get('controller') and not o.hide_render}
        assert len(signals)==3
        photo=eye.get('shot') if args.scene==2 else eye.get('source_view')
        package=dict(frame=f,eye=eye.name,key=photo,lens=eye.data.lens,sensor_width=eye.data.sensor_width,
             matrix=[list(row)for row in eye.matrix_world],
             signals=signals,dof=eye.data.dof.use_dof,focus_m=eye.data.dof.focus_distance,fstop=eye.data.dof.aperture_fstop)
        result=bpy.ops.render.render(write_still=True,scene=scene.name)
        if not 'FINISHED' in result or not temp.exists():raise RuntimeError(f)
        temp.replace(path)
        package.update(sha256=digest(path),elapsed=time.monotonic()-start)
        save(side,package)
        print("FRAME",f,photo,round(package['elapsed'],2),flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('blend')
    p.add_argument('path')
    p.add_argument('--scene',type=int,default=2,choices=[1,2])
    p.add_argument('--frames',nargs='+',type=int)
    p.add_argument('--first',type=int,default=1)
    p.add_argument('--last',type=int)
    p.add_argument('--samples',type=int)
    p.add_argument('--width',type=int)
    p.add_argument('--one-tile',action="store_true")
    p.add_argument('--cpu',action='store_true')
    p.add_argument('--strict',action='store_true')
    render(p.parse_args())

