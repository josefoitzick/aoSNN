#!/bin/bash
# Sondeo NoisyPositionOnlyCartPole con episodio largo (max_episode_length 1000, kwarg de la librería): static vs mw_rank_lin, 10 semillas, 600 gens, 4 episodios.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
for e in popgym_npcp1_l1000 popgym_npcp2_l1000; do
  for sel in static mw_rank_lin; do
    if [ $sel = static ]; then flags="--selector static"; else flags="--selector mw --credit rank --lineage 3"; fi
    for seed in 1 2 3 4 5 6 7 8 9 10; do
      d=runs/screen/$e/$sel/s$seed
      [ -f $d/best_genome.txt ] && continue
      ./build/neat_snn_screen10 --env $e --episodes 4 $flags --seed $seed --pop 150 --gens 600 --threads 4 --out $d --quiet
    done
    echo "done $e $sel"
  done
done
echo "SCREEN12 COMPLETE"
