#!/bin/bash
# Verificación de punto fijo de la calibración (docs/metodologia-fenotipo.md §4.4), paso 1: volcado por campeón.
# En CADA máquina que tenga corridas de la celda elegida: evalúa a todos sus campeones (30 episodios nuevos, eval-seed 4242,
# con su propia configuración) y deja por campeón un archivo "n suma suma2" por variable en data/obsnorm/fp/, con la máquina,
# la semilla y el examen en el nombre. Luego `python3 analysis/p0_fixedpoint.py` junta las máquinas, toma los 10 de mayor
# examen y compara la sd de cada variable con la calibración v1 (umbral 25 %).
#   bash scripts_p0_fixedpoint.sh <maquina> <robot> <codificador> <lector> <ganancia>
#   bash scripts_p0_fixedpoint.sh xi hopper current trace50 28
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
MACH=${1:?maquina}; ROBOT=${2:?robot}; ENC=${3:?codificador}; DEC=${4:?lector}; G=${5:?ganancia}
BIN=${BIN:-build/neat_snn_P0}; THREADS=${THREADS:-4}
PREFIX=${PREFIX:-P0}; FP=${FP:-data/obsnorm/fp}   # observación parcial: PREFIX=P0P FP=data/obsnorm/fp_p BIN=build/neat_snn_F1s
mkdir -p "$FP"
n=0
for d in runs_cluster/${PREFIX}_${ROBOT}_${ENC}_${DEC}_g${G}/*/static/s*; do
  [ -f "$d/best_genome.txt" ] && [ -f "$d/generalization.txt" ] || continue
  c=$d/config.txt; get() { { grep "^$1=" "$c" || true; } | cut -d= -f2; }
  env=$(get env); seed=${d##*/s}; exam=$(grep '^test_mean=' "$d/generalization.txt" | cut -d= -f2)
  tau=$(get decode_tau); tau=${tau:-0}; on=$(get obs_norm)
  raw=$FP/${env}_${ENC}_${DEC}_g${G}__${MACH}_s${seed}_e${exam}.txt
  [ -s "$raw" ] && { n=$((n + 1)); continue; }
  # shellcheck disable=SC2086
  ./"$BIN" --env "$env" --window "$(get window_ms)" --max-spikes "$(get max_spikes)" --i-max "$(get i_max)" --decode "$(get decode)" \
      --decode-tau "$tau" --encoder "$ENC" --pop-n 5 --obs-norm "$on" --eval-genome "$d/best_genome.txt" --eval-episodes 30 --eval-seed 4242 \
      --dump-obs "$raw" --threads "$THREADS" --quiet > /dev/null
  n=$((n + 1))
done
echo "$ROBOT $ENC $DEC g$G en $MACH: $n campeones volcados en $FP/"
