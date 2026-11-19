#!/bin/bash
# ¿Una mezcla construida con la utilidad real de los operadores le gana a 1/11? (fase 0, pedido del autor 2026-11-17)
# Mezcla "genealógica": tasas ∝ (sobre-representación del operador en la ascendencia del campeón)², medida en las 23 corridas del
# caso 1 del péndulo de F1_largo (mullo, semillas 101–123). Se prueba con semillas NUEVAS 401–420 contra 1/11, misma máquina,
# 1000 generaciones, configuración congelada (base). Regla escrita antes de lanzar: gana la genealógica si el IC 95 % de la razón de
# examen (genea / 1/11) queda entero sobre 1; empate si cruza 1; pierde si queda entero bajo 1.
#   orden: perturb_w reassign_w add_conn add_node toggle flip neuron_type i_offset tau del_conn del_node
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; GENS=1000; JOBS=${JOBS:-15}; DRY=${DRY:-0}
GENEA="0.0167,0.0857,0.1731,0.0609,0.0488,0.0451,0.0527,0.1637,0.1166,0.0682,0.1684"
UNI="1,1,1,1,1,1,1,1,1,1,1"
fl=$(fenotipo idp); env=mjidp
mkdir -p logs runs_cluster
tasks=logs/tasks_S0_genea_$(date +%Y%m%d_%H%M%S).txt
for seed in $(seq 401 420); do
  for arm in uniforme genea; do
    p=$UNI; [ $arm = genea ] && p=$GENEA
    d=runs_cluster/S0_genea_idp/$env/$arm/s$seed
    [ -f "$d/best_genome.txt" ] && continue
    echo "$BIN $fl --test-every 50 --checkpoint-every 50 --selector static --probs $p --seed $seed --gens $GENS --threads 2 --out $d --quiet"
  done
done > "$tasks"
n=$(wc -l < "$tasks"); echo "$(date '+%F %T') S0 genealógica: $n corridas, $JOBS a la vez × 2 hebras"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then rm -f "$tasks"; exit 0; fi
sess=S0_genea; echo "$JOBS" > logs/jobs_$sess
tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$(date +%Y%m%d_%H%M%S).txt < $tasks > logs/${sess}.out 2>&1"
echo "fecha=$(date '+%F %T') paso=S0_genea maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) genea=$GENEA" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux '$sess'. Lectura: python3 analysis/f0_curvas.py --prefix S0_genea --a uniforme --b genea --robots idp"
