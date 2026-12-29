"""Inspect a trusted Blender 4.3 scene without executing embedded text."""
from pathlib import Path
import hashlib, json, sys
import bpy
import numpy as np

def normalized(x):
    if isinstance(x,(bool,int,float,str)) or x is None:return x
    if hasattr(x,'name'):return x.name
    return [normalized(i) for i in x]

def sha(x):
    return hashlib.sha256(x).hexdigest()

def signature(x):
    return sha(json.dumps(x,default=normalized,sort_keys=True,separators=(',',':')).encode())

def array(items,field,depth=1,dtype=np.float32):
    a=np.empty(len(items)*depth,dtype=dtype)
    if a.size:items.foreach_get(field,a)
    return sha(a.tobytes())

def fields(ob,keys):
    return {key:normalized(getattr(ob,key))for key in keys.split()if hasattr(ob,key)}

def mesh(m):
    geo=[array(m.vertices,'co',3),array(m.edges,'vertices',2,'i4'),
         array(m.loops,'vertex_index',1,'i4'),array(m.polygons,'loop_start',1,'i4'),
         array(m.polygons,'material_index',1,'i4'),array(m.polygons,'use_smooth',1,'?'),
         array(m.corner_normals,'vector',3),list(m.materials)]
    uv={uv.name:array(uv.data,'uv',2)for uv in m.uv_layers}
    colors={att.name:array(att.data,'color',4) for att in m.color_attributes}
    return [len(m.vertices),len(m.polygons),signature(geo),signature(uv),signature(colors)]

def graph(nt):
    if nt is None:return None
    result={}
    for n in nt.nodes:
        attrs=fields(n,'bl_idname operation image distribution extension interpolation attribute_name vector_type blend_type space projection uv_map color_space node_tree mute')
        attrs['inputs']=[(s.identifier,normalized(getattr(s,'default_value',None)))for s in n.inputs]
        attrs['outputs']=[(s.identifier,normalized(getattr(s,'default_value',None)))for s in n.outputs]
        if hasattr(n,'color_ramp'):attrs['ramp']=[(x.position,list(x.color))for x in n.color_ramp.elements]
        result[n.name]=attrs
    links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)for l in nt.links)
    return signature([result,links])

def animation(a):
    return signature([(f.data_path,f.array_index,f.extrapolation,
        [(p.interpolation,tuple(p.co),tuple(p.handle_left),tuple(p.handle_right))for p in f.keyframe_points])
        for f in a.fcurves])

def obj(o):
    return signature([fields(o,'type data parent matrix_basis matrix_parent_inverse hide_render hide_viewport'),
                      sorted(c.name for c in o.users_collection),o.animation_data.action if o.animation_data else None])

def scene(s):
    return dict(camera=s.camera.name,range=fields(s,'frame_start frame_end frame_step use_preview_range frame_preview_start frame_preview_end'),
        markers=[(m.name,m.frame,m.camera.name if m.camera else '') for m in sorted(s.timeline_markers,key=lambda m:m.frame)],
        render=fields(s.render,'engine fps fps_base resolution_x resolution_y resolution_percentage pixel_aspect_x pixel_aspect_y use_persistent_data use_motion_blur motion_blur_shutter film_transparent'),
        color=fields(s.view_settings,'view_transform look exposure gamma'),
        cycles=fields(s.cycles,'samples seed use_adaptive_sampling adaptive_threshold adaptive_min_samples use_denoising denoiser max_bounces diffuse_bounces glossy_bounces transmission_bounces transparent_max_bounces volume_bounces sample_clamp_indirect use_light_tree'),
        world=s.world.name,objects=sorted(o.name for o in s.objects))
path=Path(sys.argv[1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
d=bpy.data
res=dict(
    meshes={i.name:mesh(i)for i in d.meshes},
    transforms={i.name:obj(i)for i in d.objects},
    actions={i.name:animation(i)for i in d.actions},
    materials={i.name:signature([fields(i,'diffuse_color metallic roughness use_nodes'),graph(i.node_tree)])for i in d.materials},
    groups={i.name:graph(i)for i in d.node_groups},
    worlds={i.name:graph(i.node_tree)for i in d.worlds},
    lights={i.name:signature([fields(i,'type color energy shape size size_y angle spread shadow_soft_size'),graph(i.node_tree)])for i in d.lights},
    cameras={i.name:signature([fields(i,'type lens sensor_width sensor_height sensor_fit clip_start clip_end shift_x shift_y'),fields(i.dof,'use_dof focus_distance aperture_fstop aperture_blades focus_object')])for i in d.cameras},
    images={i.name:[sha(i.packed_file.data),i.colorspace_settings.name]for i in d.images if i.packed_file},
    scenes={s.name:scene(s)for s in d.scenes},
    deps=dict(external=sorted(set(bpy.utils.blend_paths(packed=False)) & set(bpy.utils.blend_paths(packed=True))-{''}),
        missing=sorted(i.name for i in d.images if i.source in {'FILE','SEQUENCE','MOVIE','TILED'}and not i.packed_file),
        linked=[l.name for l in d.libraries],startup=[t.name for t in d.texts if t.use_module]))
assert not any(res['deps'].values()),res['deps']
assert len(res['images'])==285
Path(sys.argv[2]).write_text(json.dumps(res,ensure_ascii=False,sort_keys=True,indent=1))
print({k:len(v)for k,v in res.items()})
bpy.ops.wm.read_factory_settings(use_empty=True)
