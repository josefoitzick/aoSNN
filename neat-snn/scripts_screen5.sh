#!/bin/bash
# Sondeo de dificultad de entornos candidatos: static vs mw_rank_lin, pocas semillas, 300 gens.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
SEEDS=${SEEDS:-"1 2 3 4 5 6 7 8 9 10"}
GENS=${GENS:-600}
OUT=${OUT:-runs/screen}
CANDS=${CANDS:-"dpole_nv_p075:--env dpole_nv --pole2 0.075 dpole_nv_p03:--env dpole_nv --pole2 0.03"}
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
echo "SCREEN5a COMPLETE"
# segunda parte: completar dpole_nv_hard a 40 semillas
SEEDS="$(seq 11 40)" CANDS="dpole_nv_hard:--env dpole_nv --pole2 0.1" bash scripts_screen5_inner.sh
echo "SCREEN5 COMPLETE"
