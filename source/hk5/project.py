"""The editable offline scene. A script-free Blender time line uses the signed poses and signals."""

from argparse import ArgumentParser, Namespace
from pathlib import Path
import json
import numpy as np
import bpy
from mathutils import Matrix
from .base import OUT, CACHE, write, digest
from .studio import assemble, jobs, set_camera
from .album import PLATES, names
from .takes import optical,take_pose,labels,settings
from .motion import cinema,inspect_film,MOVIE_NAME,STILL_NAME
TITLES=names()


def sequence():
    choices=[]
    for key in TITLES:
        if key in labels():choices.append((key,take_pose(key),True))
        else:choices.extend(jobs(Namespace(names=[key])))
    return choices+list(jobs(Namespace(names=["drive:0:528"])))


def setup_signals(cat, families):
    signals = {}
    for i in cat.doc["instances"]:
        if not i.get("signal_group_id"):
            continue
        src = bpy.data.objects[i["id"]]
        block = {}
        for j, state in enumerate(("red", "green", "yellow")):
            ob = src
            if j:
                ob = src.copy()
                src.users_collection[0].objects.link(ob)
            ob.data = families["mast-" + state]
            ob.name = i["id"] + " / " + state
            ob["controller"] = i["signal_group_id"]
            ob["state"] = state
            block[state] = ob
        signals[i["signal_group_id"]] = block
    return signals


def hidden(ob, value, frame):
    if frame != 1 and ob.hide_render == value:
        return
    ob.hide_viewport = ob.hide_render = value
    ob.keyframe_insert(data_path="hide_render", frame=frame)
    ob.keyframe_insert(data_path="hide_viewport", frame=frame)


def appearance(scene, eye):
    # Start in solid camera view. F12 renders the real materials and registered light rig.
    for area in (a for s in bpy.data.screens for a in s.areas if a.type == "VIEW_3D"):
        v = area.spaces.active
        v.camera = eye
        v.clip_start = 0.055
        v.clip_end = 3800.0
        v.overlay.show_overlays = False
        v.shading.type = "SOLID"
        v.shading.color_type = "VERTEX"
        v.shading.show_cavity = True
        v.shading.cavity_type = "WORLD"
        v.region_3d.view_perspective = "CAMERA"
        v.region_3d.view_camera_zoom = 12.0
        v.region_3d.view_location = (901.0, -465.0, 10.0)
        v.region_3d.view_distance = 22.0
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    bpy.context.view_layer.objects.active = eye
    eye.select_set(True)
    scene.camera = eye


def make(draft=False):
    cfg=settings(draft=draft,width=3840,samples=224)
    scene, drive, cat, families, rig = assemble(cfg)
    scene.name = STILL_NAME
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene["units"] = "Roadworld / metres, X east, Y north, Z up"
    scene["origin_m"] = cat.doc["origin"]
    scene["epsg"] = 2326
    scene["district_sha256"] = rig["package_sha256"]
    scene.render.filepath = "//renders/wan-chai-"
    scene.render.fps = 15
    scene.render.fps_base = 1.0
    seq = sequence()
    start = len(TITLES) + 1
    scene.frame_start = 1
    scene.frame_end = len(seq)
    scene.frame_preview_start = start
    scene.frame_preview_end = len(seq)
    scene.use_preview_range = False
    scene.render.use_persistent_data = True
    intro = bpy.data.texts.new("ABOUT.txt")
    intro.write(f"""灣仔道 · R5    /    282.034 m

01 · 影集與行車
01–{len(PLATES)}    影集。F12 渲染目前機位，使用 Cycles、AgX 和晨光照明。
{len(PLATES)+1}–{len(PLATES)+2}    同一機位，停靠及移走紅的士。
{len(PLATES)+3}–{start-1}    建築、車身及街道檢查機位。
{start}–{len(seq)}    定軌前視相機，15 fps。標定及三組燈號跟隨原始取樣時刻。
02 · 晨市
獨立的 24 fps 短片，有實際攝影機運動、對焦、光圈和動態模糊。
兩個場景共享建築、街道、固定車輛、燈光及材質。停靠的士與燈控各自管理。
渲染工作區可預覽內嵌封面。請在渲染前按本機情況選擇 Cycles 的 GPU 或 CPU。
燈光是攝影設定，定軌回放無閉環控制。碰撞和觀測測試另見配套的 Roadworld 場景。
香港規劃署 PlanD 兩塊航測為區域依據。街軸為擬合，建物、商戶和陳列為虛構補全。
本地研究使用。材質包括 Poly Haven，詳情及授權範圍見 SOURCES.md。
XYZ 單位為米。局部座標加 {cat.doc["origin"]} 得到 HK 1980 Grid 的平面座標及源高程框架。
""")
    signals = setup_signals(cat, families)
    car = bpy.data.objects["models/taxi.glb"]
    film = cinema(scene,drive,car,signals,hidden)
    assert scene is bpy.context.scene
    collection = bpy.data.collections.new(f"01–{start-1} · 檢查機位")
    scene.collection.children.link(collection)
    drive.name = f"{start}–{len(seq)} · 行駛相機"
    drive["survey_camera"]=True
    drive.rotation_mode = "QUATERNION"
    drive.data.display_size = 0.17
    marker_rows = []
    active = None
    vehicle = True
    states = {}
    for j, (key, c, visible) in enumerate(seq, 1):
        if j < start:
            eye = bpy.data.objects.new(
                "Cam " + str(j).zfill(2) + " · " + TITLES[key], drive.data.copy()
            )
            eye["source_view"] = key
            eye.data.display_size = 0.21
            collection.objects.link(eye)
            set_camera(scene, eye, c, cfg.width)
            optical(eye,c)
            if j == 1:
                active = eye
        else:
            eye = drive
            if j == start:
                set_camera(scene, drive, c, cfg.width)
            pose = np.array(c["world_from_camera"])
            pose[:3, 1:3] *= -1
            eye.matrix_world = Matrix(pose)
            eye.keyframe_insert(data_path="location", frame=j)
            eye.keyframe_insert(data_path="rotation_quaternion", frame=j)
        if j <= start:
            title = TITLES[key] if j < start else "全线行驶  ·  15 fps"
            marker = scene.timeline_markers.new(f"{j:02}  {title}", frame=j)
            marker.camera = eye
        if j == 1 or visible != vehicle:
            hidden(car, not visible, j)
            vehicle = visible
        for group, phase in c["signal_states"].items():
            if phase != states.get(group):
                for name, ob in signals[group].items():
                    hidden(ob, phase != name, j)
                states[group] = phase
        marker_rows.append(
            dict(
                frame=j,
                name=key,
                s_m=c["s_m"],
                seconds=c["seconds"],
                taxi=visible,
                signals=c["signal_states"],
            )
        )
    for curve in drive.animation_data.action.fcurves:
        for k in curve.keyframe_points:
            k.interpolation = "LINEAR"
    scene.frame_set(1)
    appearance(scene, active)
    # Rendering workspace contains the packed finished image. The Layout viewport remains editable.
    hero=OUT/'outputs/plates/D'/(next(iter(PLATES))+'.png')
    if hero.exists():
        cover=bpy.data.images.load(str(hero))
        cover.name='R5 · 灣仔道 · 4K'
        cover.use_fake_user=True
        cover.pack()
        for screen in bpy.data.screens:
            if screen.name.startswith('Rendering'):
                for area in screen.areas:
                    if area.type=='IMAGE_EDITOR':
                        area.spaces.active.image=cover
                        area.spaces.active.use_image_pin=True
    # Store active camera, geometry and every packed external resource, with no install-specific paths.
    scene.render.resolution_x=cfg.width
    scene.render.resolution_y=cfg.width*9//16
    # The project never asks the recipient to execute code on loading.
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    for im in bpy.data.images:
        if im.source=="FILE":
            if not im.packed_file:raise ValueError("unpacked "+im.name)
            im.filepath_raw="//embedded/"+Path(im.filepath).name
    dist = CACHE / "project" if draft else OUT / "D"
    dist.mkdir(parents=True, exist_ok=True)
    path = dist / "WanChai.blend"
    if path.exists():
        raise FileExistsError(path)
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    write(
        dist / "timeline.json",
        dict(
            sha256=digest(path),
            still_count=len(TITLES),
            drive_start=start,
            frame_rate=15,
            poses=marker_rows,
            movie=film,
            rig=rig,
        ),
    )
    print("PACKED", path, path.stat().st_size, flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)


def inspect(path):
    from .check_blender import metrics

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    meta = metrics()
    scene = bpy.context.scene
    assert scene.name==STILL_NAME
    drive = next(i for i in scene.objects if i.get("survey_camera"))
    car = scene.objects["models/taxi.glb"]
    signal = [o for o in scene.objects if o.get("controller")]
    data = sequence()
    errors = []
    assert len(data) == scene.frame_end and scene.render.fps == 15
    for j, (key, c, visible) in enumerate(data, 1):
        scene.frame_set(j)
        cam = scene.camera
        if j <= len(TITLES):
            assert cam.get("source_view") == key, (j, key, cam.name)
        else:
            assert cam == drive, (j, cam.name)
        assert car.hide_render == (not visible) and car.hide_viewport == (
            not visible
        ), (j, car.hide_render)
        for obj in signal:
            if not obj.hide_render:
                assert np.allclose(
                    obj.matrix_world.translation, obj.location, atol=1.0e-4
                )
        state = {o["controller"]: o["state"] for o in signal if not o.hide_render}
        assert state == c["signal_states"] and len(state) == sum(
            not o.hide_render for o in signal
        ), (j, state, c["signal_states"])
        if c.get("fstop"):
            assert cam.data.dof.use_dof
            assert abs(c["fstop"]-cam.data.dof.aperture_fstop)<1e-4
            assert abs(c["focus_m"]-cam.data.dof.focus_distance)<1e-4
        actual = np.array(cam.matrix_world)
        actual[:3, 1:3] *= -1
        rays = np.array(
            [
                [x * d, y * d, d, 1.0]
                for x in [-0.55, 0.55]
                for y in [-0.27, 0.27]
                for d in [1.5, 8.0, 48.0]
            ]
        )
        sample = (np.linalg.inv(actual) @ np.array(c["world_from_camera"]) @ rays.T).T
        pixels = sample[:, :2] / sample[:, 2:3] * (
            2560 * cam.data.lens / cam.data.sensor_width
        ) + [1280, 720]
        k = np.array(c["K"])
        target = rays[:, :3] @ k.T
        err = np.linalg.norm(
            pixels - target[:, :2] / target[:, 2:3] * (2560 / c["width"]), axis=1
        )
        errors.append(float(err.max()))
    assert max(errors) < 0.25 and meta["unpacked"] == 0
    film=bpy.data.scenes[MOVIE_NAME]
    bpy.context.window.scene=film
    movie=inspect_film(film)
    bpy.context.window.scene=scene
    meta.update(
        movie=movie,
        camera_frames=len(errors),
        markers=len(scene.timeline_markers),
        max_error_px_at_2560=max(errors),
        sha256=digest(path),
        per_frame_vehicle_and_phase=True,
    )
    assert (
        meta["sha256"]
        == json.loads((path.parent / "timeline.json").read_text())["sha256"]
    )
    write(path.parent / "checked.json", meta)
    print("REOPENED", meta, flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("--draft", action="store_true")
    cli.add_argument("--inspect", type=Path)
    cfg = cli.parse_args()
    if cfg.inspect:
        inspect(cfg.inspect)
    else:
        make(cfg.draft)
