#!/bin/bash
# Galería de videos de campeones (mullo, sin pantalla: EGL de Mesa por software). Requiere las trazas de trace_runs.py en
# render/traces/<grupo>/ (ver render/README.md). Salida: render/videos/<nombre>.mp4 y .png (cuadro de portada).
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-$HOME/neat-venv/bin/python}
T=render/traces; V=render/videos; mkdir -p $V
export MUJOCO_GL=egl LP_NUM_THREADS=${LP_NUM_THREADS:-4}
r() { local name=$1; shift; nice $PY render/render_mj.py $V/$name.mp4 --poster $V/$name.png "$@" 2>&1 | grep -v -i warning | grep . || true; }
r walker_best    $T/walker_static20/static_s14.json --title "Walker2d · mejor campeón NEAT clásico (episodio mediano)" &
r walker_lanes20 $T/walker_static20/*.json --title "Walker2d · 20 semillas de NEAT clásico" &
r walker_cmp10   $T/walker_cmp10/*.json --title "Walker2d · NEAT clásico vs AOS (semillas 21-30)" &
r hopper_lanes20 $T/hopper20/*.json --speed 0.5 --title "Hopper · 20 semillas de NEAT clásico (cámara lenta 0.5x)" &
r idp_cmp10      $T/idp_cmp10/*.json --title "Doble péndulo · NEAT clásico vs AOS (semillas 1-10)" &
r cheetah_best   $T/cheetah_best/*.json --max-seconds 25 --title "HalfCheetah · mejor campeón NEAT clásico" &
r cheetah_lanes6 $T/cheetah6/*.json --max-seconds 20 --title "HalfCheetah · 6 semillas de NEAT clásico" &
r ant_s5         $T/ant_s5/*.json --max-seconds 30 --title "Ant · campeón de NEAT clásico (ganancia 80)" &
wait
ls -la $V
