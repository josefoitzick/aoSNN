#!/bin/bash
# Sondeo ronda 3 (candidatos de la pregunta 1): rp5, rp6, npcp (easy/med), pcp, memory_sparse. static vs mw_rank_lin, 10 semillas, 600 gens.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
run_chunk() {   # $1 = lista de entornos
  for e in $1; do
    for sel in static mw_rank_lin; do
      if [ $sel = static ]; then flags="--selector static"; else flags="--selector mw --credit rank --lineage 3"; fi
      for seed in 1 2 3 4 5 6 7 8 9 10; do
        d=runs/screen/$e/$sel/s$seed
        [ -f $d/best_genome.txt ] && continue
        ./build/neat_snn_screen7 --env $e --episodes 8 $flags --seed $seed --pop 150 --gens 600 --threads 5 --out $d --quiet
      done
      echo "done $e $sel"
    done
  done
}
run_chunk "popgym_npcp popgym_rp5 memory_sparse" &
run_chunk "popgym_npcp_med popgym_rp6 popgym_pcp" &
wait
echo "SCREEN9 COMPLETE"
