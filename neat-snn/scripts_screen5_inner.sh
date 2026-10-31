#!/bin/bash
# Sondeo de dificultad de entornos candidatos: static vs mw_rank_lin, pocas semillas, 300 gens.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
SEEDS=${SEEDS:-"1 2 3 4 5 6 7 8"}
GENS=${GENS:-600}
OUT=${OUT:-runs/screen}
CANDS=${CANDS:-"dpole:--env dpole dpole_nv_gen:--env dpole_nv --episodes 4 cartpole_nv_gen:--env cartpole_nv --max-steps 2000 --episodes 4 cartpole_nv_5k:--env cartpole_nv --max-steps 5000"}
declare -A SEL=( [static]="--selector static" [mw_rank_lin]="--selector mw --credit rank --lineage 3" )
IFS=' ' read -r -a arr <<< "$CANDS"
# parse "name:flags..." tokens: a token containing ':' starts a new candidate
names=(); flags=()
for tok in "${arr[@]}"; do
  if [[ "$tok" == *:* ]]; then names+=("${tok%%:*}"); flags+=("${tok#*:}"); else flags[-1]+=" $tok"; fi
done
for i in "${!names[@]}"; do
  for sel in static mw_rank_lin; do
    for seed in $SEEDS; do
      d=$OUT/${names[$i]}/${sel}/s${seed}
      [ -f $d/best_genome.txt ] && continue
      ./build/neat_snn_screen4 ${flags[$i]} ${SEL[$sel]} --seed $seed --pop 150 --gens $GENS --out $d --quiet
    done
    echo "done ${names[$i]} $sel"
  done
done
echo "SCREEN5b COMPLETE"
