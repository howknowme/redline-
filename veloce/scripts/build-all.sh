#!/usr/bin/env bash
# Everything from source for one or more cars: high-poly .blend, web models, site renders.
#   BLENDER_PY=python-with-bpy scripts/build-all.sh module:site-id ...
set -euo pipefail
cd "$(dirname "$0")/.."; PY="${BLENDER_PY:-python3}"
for pair in "$@"; do
  mod="${pair%%:*}"; id="${pair##*:}"
  $PY blender/build.py "$mod" --step "${STEP_HI:-.015}" --blend "blender/blend/$id.blend"
  $PY blender/renders.py "blender/blend/$id.blend" "$id" public/renders "${KINDS:-card,side,hero}" "${SPP:-40}"
  [ -n "${NO_WEB:-}" ] || STEP="${STEP:-.015}" scripts/build-models.sh "$pair"
done
