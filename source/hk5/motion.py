"""The film's cameras live in their own 24 fps scene. The 15 fps measurement rig is independent.
Static meshes and light sources share data. Only the taxi and the mast state controls are copied.
"""
import bpy
from mathutils import Matrix
import numpy as np
from .takes import CUTS,FPS,optical

STILL_NAME="01  灣仔道  ·  影集與行車"
MOVIE_NAME="02  灣仔道  ·  晨市"
QUALITY=dict(width=3840,height=2160,samples=128,threshold=.012,minimum=24,shutter=.415)

def linear(obj):
    if obj.animation_data and obj.animation_data.action:
        for curve in obj.animation_data.action.fcurves:
            for key in curve.keyframe_points:key.interpolation="LINEAR"

def activate(scene):
    # The depsgraph for a newly active scene is created lazily in bpy.
    bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    scene.frame_set(2)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    assert bpy.context.scene==scene

def cinema(scene,drive,car,signals,hidden):
    # In a Blender scene copy the master collection is new but its children are shared.
    dynamic=[car]+[o for group in signals.values()for o in group.values()]
    for ob in dynamic:
        for group in list(ob.users_collection): group.objects.unlink(ob)
        scene.collection.objects.link(ob)
    scene.name=STILL_NAME
    film=scene.copy()
    film.use_fake_user=True
    film.name=MOVIE_NAME
    film['role']='R5 photographic sequence. Kinematic cameras and staged parked taxi only.'
    film.camera=None
    for ob in [drive]+dynamic: film.collection.objects.unlink(ob)
    def copy(ob):
        clone=ob.copy();clone.name='Film · '+ob.name
        film.collection.objects.link(clone)
        return clone
    hero=copy(car)
    hero['film_parked']=True
    hero.hide_render=hero.hide_viewport=False
    mast={k:{name:copy(ob)for name,ob in grp.items()}for k,grp in signals.items()}
    film.render.filepath='//renders/film/wc-'
    film.render.resolution_x=QUALITY['width']
    film.render.resolution_y=QUALITY['height']
    film.render.fps=FPS
    film.render.fps_base=1.
    film.render.use_persistent_data=True
    film.render.use_motion_blur=True
    film.render.motion_blur_shutter=QUALITY['shutter']
    film.render.image_settings.compression=15
    film.cycles.samples=QUALITY['samples']
    film.cycles.adaptive_threshold=QUALITY['threshold']
    film.cycles.adaptive_min_samples=QUALITY['minimum']
    film.frame_start=1
    film.frame_end=sum(shot.count for shot in CUTS)
    cuts=[]
    j=1
    last={}
    for n,shot in enumerate(CUTS,1):
        eye=bpy.data.objects.new(f'Cam {n:02} · {shot.title} · 24p',drive.data.copy())
        eye.data.display_size=.115
        eye.data.lens=shot.lens
        eye.rotation_mode="QUATERNION"
        eye['shot']=shot.key
        film.collection.objects.link(eye)
        if n==1:film.camera=eye
        marker=film.timeline_markers.new(f'{n:02}   {shot.title}',frame=j)
        marker.camera=eye
        cuts.append(dict(shot=shot.key,title=shot.title,first=j,last=j+shot.count-1,lens_mm=shot.lens,fstop=shot.fstop))
        q0=None
        for f in range(1,shot.count+1):
            c=shot.pose(f)
            pose=np.array(c["world_from_camera"])
            pose[:3,1:3]*=-1.
            transform=Matrix(pose)
            q=transform.to_quaternion()
            if q0 is not None and q.dot(q0)<0:q.negate()
            eye.rotation_quaternion=q
            q0=q
            eye.location=transform.to_translation()
            optical(eye,c)
            eye.keyframe_insert(data_path='location',frame=j)
            eye.keyframe_insert(data_path='rotation_quaternion',frame=j)
            eye.data.keyframe_insert(data_path='dof.focus_distance',frame=j)
            for gid,state in c["signal_states"].items():
                if last.get(gid)==state:continue
                for name,ob in mast[gid].items():hidden(ob,name!=state,j)
                last[gid]=state
            j+=1
        linear(eye);linear(eye.data)
    activate(film)
    activate(scene)
    return dict(name=film.name,fps=FPS,frames=film.frame_end,seconds=film.frame_end/FPS,cuts=cuts,**QUALITY)

def inspect_film(scene):
    activate(scene)
    assert scene.render.fps==FPS and scene.render.use_motion_blur
    assert scene.render.resolution_x==QUALITY['width'] and scene.render.resolution_y==QUALITY['height']
    assert scene.frame_end==sum(s.count for s in CUTS) and len(scene.timeline_markers)==len(CUTS)
    signals=[o for o in scene.objects if o.get('controller')]
    frame=1
    pos=[];cosine=[];focus=[];rays=[]
    taxis=[o for o in scene.objects if o.get("film_parked")]
    assert len(taxis)==1 and not taxis[0].hide_render
    for s in CUTS:
        for i in range(1,s.count+1):
            c=s.pose(i);scene.frame_set(frame)
            eye=scene.camera
            assert eye.get('shot')==s.key,(frame,eye.name,s.key)
            assert abs(eye.data.lens-s.lens)<1.e-4 and abs(eye.data.dof.aperture_fstop-s.fstop)<1.e-4
            m=np.array(eye.matrix_world)
            m[:3,1:3]*=-1
            truth=np.array(c["world_from_camera"])
            pos.append(np.linalg.norm(m[:3,3]-truth[:3,3])*1000)
            cosine.append(np.linalg.norm(m[:3,:3]-truth[:3,:3],ord='fro'))
            focus.append(abs(eye.data.dof.focus_distance-c["focus_m"])*1e3)
            forward=np.array([[0,0,6,1],[2,1,8,1],[-2,-1,8,1]]).T
            v=np.linalg.inv(m)@truth@forward
            rays.append(np.max(np.linalg.norm(v[:2]/v[2]-forward[:2]/forward[2],axis=0))*3840*s.lens/36)
            states={o['controller']:o['state'] for o in signals if not o.hide_render}
            assert states==c['signal_states'] and sum(not o.hide_render for o in signals)==len(states)
            frame+=1
    assert max(pos)<.15 and max(cosine)<1.e-5 and max(focus)<.04 and max(rays)<.2
    return dict(timeline=scene.name,count=len(pos),max_position_mm=float(max(pos)),max_focus_mm=float(max(focus)),
                max_projection_error_px_at_4k=float(max(rays)),all_states_checked=True,fps=FPS)

