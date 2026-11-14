#!/bin/bash
# Fase 1, paso 0: piloto de presupuesto (docs/metodologia-aos.md §2). NEAT clásico, fenotipo congelado, 600 generaciones,
# péndulo y Hopper, semillas 201–220, en mullo (tmux + GNU parallel). Relanzar = reanudar.
#   bash scripts_mullo_f1_piloto.sh        DRY=1 sólo cuenta     THR="idp:4 hopper:8"  JOBS=40
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1; GENS=600; JOBS=${JOBS:-40}; DRY=${DRY:-0}
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
mkdir -p logs runs_cluster
tasks=logs/tasks_F1_piloto_$(date +%Y%m%d_%H%M%S).txt
for seed in $(seq 201 220); do
  for rt in ${THR:-idp:4 hopper:8}; do
    r=${rt%%:*}; thr=${rt#*:}; fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
    d=runs_cluster/F1_piloto_$r/$env/static/s$seed
    [ -f "$d/best_genome.txt" ] && continue
    echo "$BIN $fl --test-every 50 --checkpoint-every 50 --keep-checkpoints --selector static --seed $seed --gens $GENS --threads $thr --out $d --quiet"
  done
done > "$tasks"
n=$(wc -l < "$tasks"); echo "$(date '+%F %T') piloto F1: $n corridas, $JOBS a la vez"; sed -n 1p "$tasks"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then rm -f "$tasks"; exit 0; fi
sess=F1_piloto
tmux has-session -t "$sess" 2>/dev/null && { echo "ya existe la sesión tmux $sess"; exit 1; }
echo "$JOBS" > logs/jobs_$sess
tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$(date +%Y%m%d_%H%M%S).txt < $tasks > logs/${sess}.out 2>&1"
{ echo "fecha=$(date '+%F %T') paso=piloto maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1)";
  for e in mjidp mjhopper_h0; do echo "obsnorm_${e}_v2_md5=$(md5sum data/obsnorm/${e}_v2.txt | cut -d' ' -f1)"; done; } >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux '$sess'. Avance: ls runs_cluster/F1_piloto_*/*/static/s*/best_genome.txt 2>/dev/null | wc -l  (meta $n)"
