#!/usr/bin/env bash
# Use the installed simulator, independent of the build, original imagery and Blender.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
platform="${HK_MAIN:-$HOME/road-world-model}"
engine="${HK_ADAPTER:-$platform/.deps/adapters-env/bin/python}"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$platform"
export ROADWORLD_PHYSX_LIB="${ROADWORLD_PHYSX_LIB:-$platform/.deps/roadworld-physx-build/libroadworld_physx.so}"
scratch="$(mktemp -d -t wanchai-validation.XXXXXXXX)"
export NUMBA_CACHE_DIR="$scratch"
trap '[[ "$scratch" == /*/wanchai-validation.???????? && ! -L "$scratch" ]] && rm -rf -- "$scratch"' EXIT
case "${1:-both}" in
    clear|obstructed|both) "$engine" "$here/replay.py" --mode "${1:-both}";;
    lidar) "$engine" "$here/observe.py";;
    mounted) "$engine" "$here/test_drive.py";;
    *) printf 'Usage: %s [both|clear|obstructed|lidar|mounted]\n' "$0" >&2;exit 2;;
esac

