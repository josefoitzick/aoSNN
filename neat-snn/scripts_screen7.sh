#!/bin/bash
# Sondeo de dificultad de entornos candidatos: static vs mw_rank_lin, pocas semillas, 300 gens.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
SEEDS=${SEEDS:-"1 2 3 4 5 6 7 8 9 10"}
GENS=${GENS:-600}
OUT=${OUT:-runs/screen}
CANDS=${CANDS:-"memory:--env memory --episodes 8 popgym_rp4:--env popgym_rp4 --episodes 8 memory_long:--env memory_long --episodes 8 popgym_rp8:--env popgym_rp8 --episodes 8"}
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
      ./build/neat_snn_screen5 ${flags[$i]} ${SEL[$sel]} --seed $seed --pop 150 --gens $GENS --out $d --quiet
    done
    echo "done ${names[$i]} $sel"
  done
done
echo "SCREEN7 COMPLETE"
