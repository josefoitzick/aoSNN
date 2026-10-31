#!/bin/bash
# Experimento 3b: control "estático afinado": NEAT con tasas fijas iguales a la política que aprendió
# mw_rank_lin en el Exp 3 (promedio de toda la corrida, y promedio de gens 300-600), 40 semillas, 600 gens.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
SEEDS=${SEEDS:-$(seq 1 40)}
GENS=${GENS:-600}
OUT=${OUT:-runs/exp3}
declare -A COND=(
  [static_tuned]="--selector static --probs 0.2501,0.1447,0.1642,0.0596,0.0578,0.0603,0.0582,0.0825,0.0625,0.0357,0.0244"
  [static_late]="--selector static --probs 0.2174,0.1452,0.1710,0.0641,0.0593,0.0628,0.0654,0.0884,0.0632,0.0389,0.0242"
)
for name in static_tuned static_late; do
  for seed in $SEEDS; do
    d=$OUT/dpole_nv/${name}/s${seed}
    [ -f $d/best_genome.txt ] && continue
    ./build/neat_snn --env dpole_nv ${COND[$name]} --seed $seed --pop 150 --gens $GENS --out $d --quiet
  done
  echo "done $name"
done
echo "EXP3B COMPLETE"
