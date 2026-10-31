#!/bin/bash
# Sondeo T-maze (Bakker 2002): static vs mw_rank_lin, 10 semillas, 600 gens, 8 episodios.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
for e in tmaze10 tmaze30; do
  for sel in static mw_rank_lin; do
    if [ $sel = static ]; then flags="--selector static"; else flags="--selector mw --credit rank --lineage 3"; fi
    for seed in 1 2 3 4 5 6 7 8 9 10; do
      d=runs/screen/$e/$sel/s$seed
      [ -f $d/best_genome.txt ] && continue
      ./build/neat_snn_screen9 --env $e --episodes 8 $flags --seed $seed --pop 150 --gens 600 --threads 5 --out $d --quiet
    done
    echo "done $e $sel"
  done
done
echo "SCREEN11 COMPLETE"
