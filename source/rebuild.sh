#!/bin/bash
# Single entry point. The output must not already exist.
set -euo pipefail
umask 077
if [[ -n "${2:-}" && "${2:-}" != --geometry-only ]]; then echo "Unknown option" >&2; exit 2; fi
cd "$(dirname "$0")"
source_dir=$PWD
project=$(dirname "$PWD")
platform="${HK_MAIN:-$HOME/road-world-model}"
version=9d997cd8e4ddb2cbf8e1687014442796790720f9
out=$(realpath -m "${1:?Use an absolute path to a new directory}")
[[ "$1" == /* && ! -e "$out" && ! -L "$out" && "$out" != "$project"* ]] || { echo 'Choose a new absolute path outside this project.' >&2; exit 2; }
test -f "$platform/.deps/roadworld-physx-build/libroadworld_physx.so"
git -C "$platform" cat-file -e "$version^{commit}"
(cd "$project" && sha256sum --quiet -c inputs.sha256)
mkdir "$out"
# Extract the shared compiler and runtime from the same immutable platform tree.
shared=(
  roadworld
  examples/cities/hk-island-north.plan.json
  tools/{generate_city_props,bake_city_asset,build_city_district,verify_district}.py
  tools/city_compiler/{__init__,geometry,inputs,models,overview,surfaces}.py
)
git -C "$platform" archive "$version" "${shared[@]}" | tar -x -C "$out"
git -C "$out" apply --no-index "$source_dir/wan-chai-assembly.patch"
run_stage(){
  local stage=$1
  echo "$(date --iso-8601=seconds) starting $stage"
  "$source_dir/isolate.sh" "$out" "$stage" > "$out/$stage.log" 2>&1 || { tail -n 30 "$out/$stage.log"; return 1; }
}
run_stage tools
run_stage base
if [[ "${2:-}" == --geometry-only ]]; then
  echo "Geometry only. No lighting, physics or final plates."
  exit 0
fi
run_stage bake
run_stage stage
run_stage photos &
photos=$!
run_stage refine || { wait "$photos"; exit 1; }
wait "$photos"
run_stage bind
run_stage physical &
physical=$!
run_stage master || { wait "$physical"; exit 1; }
wait "$physical"
run_stage export
echo "Result: $out/result"
