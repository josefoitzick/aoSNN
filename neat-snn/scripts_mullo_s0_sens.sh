#!/bin/bash
# Sensibilidad a la mezcla en mullo (pedido del autor 2026-11-18): configuración cruce05 (cruce 0.5: bajado, no eliminado) en péndulo
# y Hopper, mezclas uniforme / defecto / pesos, semillas 301–310, 500 gens. Misma lista de tareas que scripts_xi_s0_sens.sh (mismas
# mezclas, flags y carpetas runs_cluster/S0_sens_<robot>/...), lanzada con tmux + GNU parallel. La razón mezcla/uniforme es pareada
# dentro de mullo; el nivel se compara con la base de xi sólo de forma aproximada (las máquinas no replican semilla a semilla).
#   pob30: CONFIGS=pob30 MIXES="uniforme defecto" ROBOTS=idp GENS=2500 JOBS=5 SESS=S0_pob30 bash scripts_mullo_s0_sens.sh
#   bash scripts_mullo_s0_sens.sh   DRY=1 sólo cuenta   JOBS=35   CONFIGS=cruce05   MIXES="uniforme defecto pesos"
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
JOBS=${JOBS:-35}; DRY=${DRY:-0}; BIN=build/neat_snn_F1s
export CONFIGS=${CONFIGS:-cruce05} MIXES=${MIXES:-uniforme defecto pesos} ROBOTS=${ROBOTS:-idp hopper} BIN
mkdir -p logs runs_cluster
tasks=logs/tasks_S0_sensm_$(date +%Y%m%d_%H%M%S).txt
n=$(EMIT="$tasks" bash scripts_xi_s0_sens.sh)
echo "$(date '+%F %T') S0 sensibilidad (mullo): $n corridas ($ROBOTS; $CONFIGS × $MIXES), $JOBS a la vez × 2 hebras"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1p' "$tasks" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$tasks"; exit 0; fi
sess=${SESS:-S0_sensm}; echo "$JOBS" > logs/jobs_$sess
tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$(date +%Y%m%d_%H%M%S).txt < $tasks > logs/${sess}.out 2>&1"
echo "fecha=$(date '+%F %T') paso=S0_sens_mullo maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=${GENS:-500} configs=\"$CONFIGS\" mezclas=\"$MIXES\"" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux '$sess'. Avance: ls runs_cluster/S0_sens_*/*/${CONFIGS}__*/s*/best_genome.txt | wc -l (meta $n). Lectura: ~/neat-venv/bin/python analysis/s0_sens.py"
