#!/usr/bin/env bash
# Rebuilds every web model from the Blender sources: geometry, AO, contact shadow, meshopt, manifest.
# BLENDER_PY: python with bpy (official wheel), or: BLENDER_PY="blender -b --python" with "--" handled by build.py
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${BLENDER_PY:-python3}"; TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
CARS=("$@"); [ $# -gt 0 ] || CARS=(supra_jza80:toyota-supra-mk4 porsche_911_gt3rs_991:porsche-911-gt3-rs mercedes_amg_gt_r:mercedes-amg-gt audi_r8_42:audi-r8-v10 bugatti_chiron_s:bugatti-chiron \
  nissan_gtr_nismo:nissan-gt-r-r35 bmw_m4_g82:bmw-m4-competition ferrari_sf90:ferrari-sf90-stradale mclaren_720s:mclaren-720s lamborghini_revuelto:lamborghini-revuelto)
# share of triangles kept for the web: full model, lod1 (override with SI, SI1)
ratio() { case "$1" in nissan_gtr_nismo) echo 0.42 0.14;; bmw_m4_g82) echo 0.32 0.11;; bugatti_chiron_s) echo 0.6 0.22;; porsche_911_gt3rs_991|mercedes_amg_gt_r|audi_r8_42) echo 0.6 0.2;; *) echo 0.72 0.26;; esac; }
mkdir -p public/models public/tex
pack() { npx gltfpack -i "$1" -o "$2" -cc -kn -km "${@:3}"; }
for pair in "${CARS[@]}"; do
  mod="${pair%%:*}"; id="${pair##*:}"; read -r r0 r1 <<< "$(ratio "$mod")"
  $PY blender/build.py "$mod" --lo --step "${STEP:-.013}" --glb "$TMP/$id.glb" --wheels "$TMP/$id.w.glb" --ao "${AO:-24}" --shadow "public/tex/$id.shadow.webp"
  pack "$TMP/$id.glb" "public/models/$id.glb" -vp 15 -vn 12 -si "${SI:-$r0}" -se 0.002 & A=$!
  pack "$TMP/$id.glb" "public/models/$id.lod1.glb" -vp 14 -vn 10 -si "${SI1:-$r1}" -se 0.0025 & B=$!
  pack "$TMP/$id.w.glb" "public/models/$id.wheels.glb" -vp 14 -vn 10 -si 0.7 & C=$!
  wait $A; wait $B; wait $C     # one by one: a bare wait hides a failed pack
done
node -e '
const fs=require("fs"),d="public/models/",o={};
for(const f of fs.readdirSync(d)){const m=f.match(/^(.+?)(?:\.(lod1|wheels))?\.glb$/);if(m)(o[m[1]]??={})[m[2]??"glb"]=fs.statSync(d+f).size}
fs.writeFileSync("src/data/models.json",JSON.stringify(o)+"\n");console.log(o)'
