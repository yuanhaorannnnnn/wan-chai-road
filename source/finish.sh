# Invoked by pipeline.sh inside the offline namespace only.
working=$D/scratch/work/wan-chai
refined=$D/scratch/work/refined-district
poster=$D/study/frontage-survey.png
case "$1" in
stage)
 hk transfer
 hk lidar
 export HK_AD_PACKAGE=$working
 hk package --root "$working" --poster "$poster"
 step python3 -m tools.verify_district "$working" --out "$D/study/catalogue/verify-working.json"
 ;;
refine)
 export HK_AD_PACKAGE=$working
 hk support physics
 hk refine
 export HK_AD_PACKAGE=$refined
 hk package --root "$refined" --poster "$poster" --refined
 step python3 -m tools.verify_district "$refined" --out "$D/study/catalogue/verify-refined.json"
 ;;
photos)
 export HK_AD_PACKAGE=$working
 read -ra shots <<<"$(python3 -m hk5.album)"
 bp takes stills --width 3840 --samples 224 --tag plates --resume "${shots[@]}"
 ;;
bind)
 hk package --refined --album --root "$D/D/world"
 step python3 -P /input/source/camera_contract.py
 step python3 -P /input/source/attribution.py
 step python3 -m tools.verify_district "$D/D/world" --out "$D/study/verify-final.json"
 ;;
physical)
 hk probe D --width 224
 hk clearance
 hk roadside
 step python3 -P /input/source/probes.py
 hk support D
 ;;
master)
 bp project
 bp project --inspect "$D/D/WanChai.blend"
 step "$BP" -P /input/source/complete.py
 ;;
export)
 step python3 -P /input/source/export.py
 step python3 -P /input/source/package_dataset.py "$D" /work/result/Roadworld
 ;;
*) echo "Unknown stage: $1" >&2; exit 2;;
esac
