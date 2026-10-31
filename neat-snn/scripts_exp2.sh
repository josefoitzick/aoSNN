#!/bin/bash
# Experimento 2: segunda iteración del AOS (selector multiplicativo con prior estático,
# crédito por rango, atribución sin cruce, horizonte más largo).
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
SEEDS=${SEEDS:-"1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20"}
GENS=${GENS:-300}
OUT=${OUT:-runs/exp2}
ENVS=${ENVS:-"dpole_nv pendulum"}
declare -A COND=(
  [static]="--selector static"
  [uniform]="--selector uniform"
  [mw_raw]="--selector mw"
  [mw_rank]="--selector mw --credit rank"
  [mw_rank_nox]="--selector mw --credit rank --credit-nox"
  [mw_rank_lin]="--selector mw --credit rank --lineage 3"
  [pm_rank]="--selector pm --credit rank"
  [ap_rank]="--selector ap --credit rank"
  [ucb_rank]="--selector ucb --credit rank"
  [static_x25]="--selector static --crossover 0.25"
  [mw_rank_x25]="--selector mw --credit rank --crossover 0.25"
)
for env in $ENVS; do
  for name in static uniform mw_raw mw_rank mw_rank_nox mw_rank_lin pm_rank ap_rank ucb_rank static_x25 mw_rank_x25; do
    for seed in $SEEDS; do
      d=$OUT/${env}/${name}/s${seed}
      [ -f $d/best_genome.txt ] && continue
      ./build/neat_snn --env $env ${COND[$name]} --seed $seed --pop 150 --gens $GENS --out $d --quiet
    done
    echo "done $env $name"
  done
done
