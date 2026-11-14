#!/bin/bash
# Fase 0, repetición con la calibración v2 (docs/metodologia-fenotipo.md §4.4 y §11 D5): la verificación de punto fijo falló en los
# 4 robots, así que se recalibra UNA vez (data/obsnorm/<env>_v2.txt, 10 mejores campeones de la celda elegida) y se repite la
# configuración elegida (current + trace50) en los 4 robots, las 20 semillas, todo en mullo. MODE=strict sólo la ganancia elegida
# (80 corridas); MODE=vecinas añade la ganancia anterior y la siguiente de la escalera (240 corridas).
#   MODE=vecinas bash scripts_mullo_p0_v2.sh        JOBS_ANT=60 (×4 hebras)  JOBS_CHEAP=30 (×2 hebras)  DRY=1
# Carpetas runs_cluster/P0v2_<robot>_current_trace50_g<g>/ (no pisa la grilla). Relanzar = reanudar.
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
MODE=${MODE:-vecinas}; DRY=${DRY:-0}; JOBS_ANT=${JOBS_ANT:-60}; JOBS_CHEAP=${JOBS_CHEAP:-30}
C="--max-hidden 512 --episodes 4 --reseed --test-episodes 100 --test-every 50 --pop 150 --checkpoint-every 50 --keep-checkpoints"
FROZEN=build/neat_snn_P0
spec() {   # robot -> env hebras ventana max_spikes "ganancias (elegida primero)"
  case $1 in
    idp)    echo "mjidp 2 50 10 40 28 57" ;;
    hopper) echo "mjhopper_h0 2 8 2 28 20 40" ;;
    walker) echo "mjwalker_h0 2 8 2 40 28 57" ;;
    ant)    echo "mjant_h0 4 50 10 14 10 20" ;;
  esac
}
[ -x "$FROZEN" ] || { echo "falta $FROZEN"; exit 1; }
mkdir -p logs runs_cluster
launch() {   # nombre jobs robots...
  local name=$1 jobs=$2; shift 2
  local tasks=logs/tasks_P0v2_${name}_$(date +%Y%m%d_%H%M%S).txt
  for seed in $(seq 1 20); do for robot in "$@"; do
    read -r env thr win ms g0 g1 g2 <<< "$(spec "$robot")"
    [ -f "data/obsnorm/${env}_v2.txt" ] || { echo "falta data/obsnorm/${env}_v2.txt" >&2; exit 1; }
    gains=$g0; [ "$MODE" = vecinas ] && gains="$g0 $g1 $g2"
    for g in $gains; do
      d=runs_cluster/P0v2_${robot}_current_trace50_g${g}/$env/static/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "$FROZEN --env $env $C --obs-norm data/obsnorm/${env}_v2.txt --window $win --max-spikes $ms --i-max $g --encoder current --decode trace --decode-tau 50 --selector static --seed $seed --gens 150 --threads $thr --out $d --quiet"
    done
  done; done > "$tasks"
  local n; n=$(wc -l < "$tasks")
  echo "$(date '+%F %T') P0v2 $name ($MODE): $n corridas, $jobs a la vez"
  if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n 1p "$tasks"; rm -f "$tasks"; return; fi
  local sess=P0v2_$name
  tmux has-session -t "$sess" 2>/dev/null && { echo "ya existe la sesión tmux $sess"; return; }
  echo "$jobs" > logs/jobs_$sess
  tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$(date +%Y%m%d_%H%M%S).txt < $tasks > logs/${sess}.out 2>&1"
}
launch ant "$JOBS_ANT" ant
launch cheap "$JOBS_CHEAP" walker hopper idp
if [ "$DRY" != 1 ]; then
  { echo "fecha=$(date '+%F %T')"; echo "maquina=$(hostname)"; echo "grupo=P0v2 modo=$MODE"; echo "codigo_del_binario=608fa1e"; echo "binario_md5=$(md5sum "$FROZEN" | cut -d' ' -f1)";
    for e in mjidp mjhopper_h0 mjwalker_h0 mjant_h0; do echo "obsnorm_${e}_v2_md5=$(md5sum data/obsnorm/${e}_v2.txt | cut -d' ' -f1)"; done; echo "flags=$C"; } >> runs_cluster/P0_PROVENANCE_mullo.txt
  echo "Avance: ls runs_cluster/P0v2_*/*/static/s*/best_genome.txt | wc -l"
fi
