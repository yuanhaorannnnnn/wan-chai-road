"""Final manual editorial settings, replayed on the newly generated master only."""
from pathlib import Path
import bpy
from hk5.base import OUT

source = OUT/'D/WanChai.blend'
target = Path('/work/result/Visual/WanChai.blend')
target.parent.mkdir(parents=True,exist_ok=True)
if target.exists():raise FileExistsError(target)
bpy.ops.wm.read_factory_settings(use_empty=True)
assert not bpy.data.objects
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=True,use_scripts=False)
book,film=sorted(bpy.data.scenes,key=lambda s:s.name)
assert len(bpy.data.lights)==188, "Incomplete shop lighting"
assert book.frame_end==587 and film.frame_end==780 and film.render.fps==24
bpy.context.window.scene=book
for scene in (book,film):
    scene.render.use_persistent_data=False
film.use_preview_range=True
film.frame_preview_start=1
film.frame_preview_end=240
about=bpy.data.texts['ABOUT.txt']
about.clear()
about.write("""灣仔道 · 香港　｜　R5　｜　282.034 m
01　影集與行車
六幅選片對應第 1、2、3、6、10、14 幀。相機視圖下以 F12 進行 Cycles 渲染。
第 17、18 幀對應紅的士停靠和移走。第 60–587 幀為全程行車機位，15 fps。
02　晨市
已設定 10 秒預覽範圍，第 1–240 幀，24 fps。完整編輯時間線可在取消預覽範圍後查看。
兩個場景均已關閉 Persistent Data，以避免信號燈可見性變更導致體積散射時明時暗。

Blender 4.3.0 · Cycles · R5
模型、貼圖、燈光和相機均可直接使用。仿真資產獨立交付。
香港規劃署 PlanD 航測提供遠景和位置參考。街道細節、人物活動痕跡和交通為創作推斷。部分材質來自 Poly Haven。
原始資料及其複本的知識產權歸香港特區政府及相關機構所有。資料來自香港規劃署、運輸署及 DATA.GOV.HK。
https://data.gov.hk/en/terms-and-conditions
材質來自 Poly Haven (CC0)。創作場景，非測量成果。
""")
bpy.context.preferences.filepaths.save_version=0
assert all(not text.use_module for text in bpy.data.texts)
assert sum(bool(i.packed_file)for i in bpy.data.images)==285
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True,relative_remap=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
