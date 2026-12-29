#!/bin/bash
set -euo pipefail
cd /work
mkdir -p "$HOME"
S=/work/tools/hk_wanchai/source
A=/work/.artifacts/hk-pilot
D=/work/r5
C=$HK_MAIN/.artifacts/cities
raw=$C/hk-island-north/raw
step(){ echo "==== $(date -Iseconds) $*"; "$@"; }
pilot(){ step "$GP" -m "tools.hk_pilot.$1" "${@:2}"; }
hk(){ step python3 -m "hk5.$1" "${@:2}"; }
bp(){ step "$BP" -m "hk5.$1" "${@:2}"; }
case "$1" in
tools)
 "$BP" -c 'import bpy;print(bpy.app.version_string)'
 "$GP" -c 'import scipy,cv2,roadworld;print(scipy.__version__)'
 "$GIS" -c 'import pyproj;print(pyproj.__version__)'
 python3 -c 'import cv2,scipy,numpy;print(cv2.__version__, scipy.__version__,numpy.__version__)'
 ;;
base)
 mkdir -p "$S" "$raw" "$D"/{scratch,study,D,outputs,review} "$A"/{scratch,review} env/lib
 cp -r /input/source/compiler/tools/hk_pilot /work/tools/
 cp -r /input/source/hk5 "$S"
 cp -r /input/source/runtime/. "$D"
 cp -r /input/assets/textures "$D"/material
 cp /input/assets/survey/tile* /input/assets/survey/GridIdx* "$raw/"
 cp /input/assets/survey/td.zip "$D/study"
 python3 - <<'PY'
import glob,zipfile
for path in sorted(glob.glob('/input/assets/wheels/*.whl')):
 with zipfile.ZipFile(path) as archive:archive.extractall('/work/env/lib')
import embreex.rtcore_scene, mapbox_earcut
PY
 step "$BP" -c 'import bpy; bpy.ops.wm.read_factory_settings(use_empty=True);assert not bpy.data.objects and not bpy.data.meshes; print("Empty Blender",bpy.app.version_string)'
 step "$BP" -m tools.generate_city_props --out "$C/_shared_props"
 pilot source 28_25 29_25
 pilot alignment
 pilot background
 pilot build
 step "$GP" /input/source/derive.py
 step "$GIS" -m hk5.transit
 hk survey
 hk views
 hk takes plan
 hk cache
 python3 -c 'from hk5.base import STUDY,read;assert len(read(STUDY/"shop-lamps.json"))==187'
 ;;
bake)
 bp bounce --samples 192 blocks/ expansion/ lateral/ occupation/ retail/ road/ street/
 ;;
*) source /input/source/finish.sh "$1";;
esac
