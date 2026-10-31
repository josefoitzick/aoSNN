#!/bin/bash
# Experimento 3: confirmación de mw + rank + linaje (hallazgo del Exp 2) con más semillas
# y horizonte más largo, más variantes del crédito por linaje.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
SEEDS=${SEEDS:-"1 2 3 4 5 6 7 8 9 10"}
GENS=${GENS:-600}
OUT=${OUT:-runs/exp3}
ENVS=${ENVS:-"dpole_nv"}
CONDS=${CONDS:-"static static_x25 mw_rank_lin mw_rank_lin_x25 mw_rank_lin5 mw_raw_lin uniform"}
declare -A COND=(
  [static]="--selector static"
  [static_x25]="--selector static --crossover 0.25"
  [uniform]="--selector uniform"
  [mw_rank_lin]="--selector mw --credit rank --lineage 3"
  [mw_rank_lin_x25]="--selector mw --credit rank --lineage 3 --crossover 0.25"
  [mw_rank_lin5]="--selector mw --credit rank --lineage 5 --gamma 0.7"
  [mw_raw_lin]="--selector mw --lineage 3"
)
for env in $ENVS; do
  for name in $CONDS; do
    for seed in $SEEDS; do
      d=$OUT/${env}/${name}/s${seed}
      [ -f $d/best_genome.txt ] && continue
      ./build/neat_snn --env $env ${COND[$name]} --seed $seed --pop 150 --gens $GENS --out $d --quiet
    done
    echo "done $env $name seeds[$SEEDS]"
  done
done
