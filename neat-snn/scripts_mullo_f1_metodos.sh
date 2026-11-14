#!/bin/bash
# Fase 1, paso 2: prueba de los métodos AOS sin Optuna (docs/metodologia-aos.md §5). 11 brazos × 3 robots baratos × semillas 201–210,
# 300 generaciones, fenotipo congelado, todos desde 1/11. mullo: tmux + GNU parallel. Relanzar = reanudar.
#   bash scripts_mullo_f1_metodos.sh      DRY=1 sólo cuenta   JOBS=80 (corridas a la vez × 2 hebras)   ROBOTS="idp hopper walker"
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; GENS=300; JOBS=${JOBS:-80}; DRY=${DRY:-0}; THR=2
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
arm_flags() {
  case $1 in
    uniform)     echo "--selector uniform" ;;
    default)     echo "--selector static" ;;
    pm)          echo "--selector pm --prior uniform --pmin 0.02 --aos-window 300" ;;
    ap)          echo "--selector ap --prior uniform --pmin 0.02 --beta 0.3 --aos-window 300" ;;
    mw_rank_lin) echo "--selector mw --credit rank --lineage 3 --prior uniform" ;;
    frrmab_c5)   echo "--selector frrmab --ucb-c 5 --decay 1 --aos-window 300" ;;
    frrmab_c1)   echo "--selector frrmab --ucb-c 1 --decay 1 --aos-window 300" ;;
    aucmab)      echo "--selector aucmab --ucb-c 0.5 --decay 0.5 --aos-window 300" ;;
    faucmab)     echo "--selector faucmab --ucb-c 0.5 --decay 0.5 --aos-window 300" ;;
    dyts)        echo "--selector dyts --ts-cap 100" ;;
    recpm)       echo "--selector recpm --prior uniform --recpm-gamma 0.46 --pmin 0.02" ;;
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac
}
ARMS=${ARMS:-uniform default pm ap mw_rank_lin frrmab_c5 frrmab_c1 aucmab faucmab dyts recpm}
mkdir -p logs runs_cluster
tasks=logs/tasks_F1_metodos_$(date +%Y%m%d_%H%M%S).txt
for seed in $(seq "${S0:-201}" "${S1:-210}"); do
  for r in ${ROBOTS:-idp hopper walker}; do
    fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
    for arm in $ARMS; do
      d=runs_cluster/F1_metodos_$r/$env/$arm/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "$BIN $fl --test-every 50 --checkpoint-every 50 --keep-checkpoints $(arm_flags "$arm") --seed $seed --gens $GENS --threads $THR --out $d --quiet"
    done
  done
done > "$tasks"
n=$(wc -l < "$tasks"); echo "$(date '+%F %T') métodos F1: $n corridas, $JOBS a la vez × $THR hebras"; sed -n 3p "$tasks"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then rm -f "$tasks"; exit 0; fi
sess=F1_metodos
tmux has-session -t "$sess" 2>/dev/null && { echo "ya existe la sesión tmux $sess"; exit 1; }
echo "$JOBS" > logs/jobs_$sess
tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$(date +%Y%m%d_%H%M%S).txt < $tasks > logs/${sess}.out 2>&1"
{ echo "fecha=$(date '+%F %T') paso=metodos maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario=$BIN binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS brazos=\"$ARMS\""; } >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux '$sess'. Avance: ls runs_cluster/F1_metodos_*/*/*/s*/best_genome.txt 2>/dev/null | wc -l  (meta $n)"
