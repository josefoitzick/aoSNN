#!/bin/bash
# Sondeo de dificultad de entornos candidatos: static vs mw_rank_lin, pocas semillas, 300 gens.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
SEEDS=${SEEDS:-"1 2 3 4 5 6 7 8"}
GENS=${GENS:-400}
OUT=${OUT:-runs/screen}
CANDS=${CANDS:-"acrobot:--env acrobot cartpole_su:--env cartpole_su acrobot_nv:--env acrobot_nv cartpole_su_nv:--env cartpole_su_nv"}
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
      ./build/neat_snn_screen3 ${flags[$i]} ${SEL[$sel]} --seed $seed --pop 150 --gens $GENS --out $d --quiet
    done
    echo "done ${names[$i]} $sel"
  done
done
echo "SCREEN3 COMPLETE"
