#!/bin/bash
# Experimento 1: AOS vs NEAT estático, presupuesto igualado (misma población y generaciones).
# Condiciones: nombre -> flags
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
SEEDS=${SEEDS:-"1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20"}
GENS=${GENS:-150}
OUT=${OUT:-runs/exp1}
declare -A COND=(
  [static]="--selector static"
  [uniform]="--selector uniform"
  [pm]="--selector pm"
  [ap]="--selector ap"
  [ucb]="--selector ucb"
  [pm_ext]="--selector pm --extreme"
  [ap_ext]="--selector ap --extreme"
  [ucb_ext]="--selector ucb --extreme"
  [pm_lin]="--selector pm --lineage 3"
  [ap_lin]="--selector ap --lineage 3"
  [pm_ext_lin]="--selector pm --extreme --lineage 3"
)
for env in dpole_nv pendulum; do
  for name in static uniform pm ap ucb pm_ext ap_ext ucb_ext pm_lin ap_lin pm_ext_lin; do
    for seed in $SEEDS; do
      d=$OUT/${env}/${name}/s${seed}
      [ -f $d/gen.csv ] && continue
      ./build/neat_snn --env $env ${COND[$name]} --seed $seed --pop 150 --gens $GENS --out $d --quiet
    done
    echo "done $env $name"
  done
done
