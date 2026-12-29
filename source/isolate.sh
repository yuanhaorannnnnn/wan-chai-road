#!/bin/bash
set -euo pipefail
# No finished files, preceding project directories, user caches or network mounted.
root="$(cd "$(dirname "$0")"/.. && pwd -P)"
platform="${HK_MAIN:-${MAIN:-$HOME/road-world-model}}"
engine="$platform/.artifacts/horizon-20261215/blender"
base="$(readlink -f "${CONDA_BASE:-$HOME/anaconda3}")"
[[ "$base" != / && -x "$base/bin/python3" && -f "$engine/bin/python" ]]
bp_link="$(readlink "$engine/bin/python")"
extra=()
if [[ "$bp_link" = /* && "$bp_link" != "$base/"* ]]; then extra+=(--symlink "$base" "$(dirname "$(dirname "$bp_link")")"); fi
out=$(realpath -e "$1")
shift
[[ -d "$out" && "$out" != / && "$out" != "$root"* ]]
mounts=()
for dep in adapters-env gis-env gsplat-env;do
 mounts+=(--ro-bind "$platform/.deps/$dep" "$platform/.deps/$dep")
done
exec bwrap --unshare-net --die-with-parent --new-session --clearenv \
 --ro-bind /usr /usr --ro-bind /etc /etc --ro-bind /sys /sys --proc /proc --dev-bind /dev /dev \
 --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --symlink usr/sbin /sbin \
 --tmpfs /tmp --dir /home/run --dir /var/tmp --dir /var/cache --ro-bind "$base" "$base" \
 "${extra[@]}" \
 --ro-bind "$engine" /blender "${mounts[@]}" \
 --ro-bind "$platform/.deps/roadworld-physx-build/libroadworld_physx.so" /libroadworld_physx.so \
 --ro-bind "$root/source" /input/source --ro-bind "$root/assets" /input/assets \
 --bind "$out" /build/work --symlink /build/work /work --chdir /work --setenv PATH "$base/bin:/usr/bin:/bin" --setenv HOME /work/env/home \
 --setenv LANG C.UTF-8 --setenv LC_ALL C.UTF-8 --setenv PYTHONDONTWRITEBYTECODE 1 --setenv PYTHONNOUSERSITE 1 \
 --setenv OPENBLAS_NUM_THREADS 1 --setenv OMP_NUM_THREADS 8 --setenv NUMBA_CACHE_DIR /work/env/numba \
 --setenv PYTHONPATH /work/tools/hk_wanchai/source:/work:/work/env/lib \
 --setenv ROADWORLD_PHYSX_LIB /libroadworld_physx.so --setenv HK_AD_ROOT /work/r5 \
 --setenv HK_MAIN /work/platform --setenv GP "$platform/.deps/adapters-env/bin/python" \
 --setenv GIS "$platform/.deps/gis-env/bin/python" --setenv BP /blender/bin/python \
 --setenv PYTHONUNBUFFERED 1 --setenv TZ Asia/Shanghai /bin/bash /input/source/pipeline.sh "$@"
