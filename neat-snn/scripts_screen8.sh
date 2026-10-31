#!/bin/bash
# Confirmación popgym_rp4: semillas 11-40, dos chunks en paralelo (la cola principal sigue en serie).
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
cp build/neat_snn build/neat_snn_screen6
run_chunk() {
  for sel in static mw_rank_lin; do
    if [ $sel = static ]; then flags="--selector static"; else flags="--selector mw --credit rank --lineage 3"; fi
    for seed in $1; do
      d=runs/screen/popgym_rp4/$sel/s$seed
      [ -f $d/best_genome.txt ] && continue
      ./build/neat_snn_screen6 --env popgym_rp4 --episodes 8 $flags --seed $seed --pop 150 --gens 600 --out $d --quiet
    done
  done
}
run_chunk "11 12 13 14 15 16 17 18 19 20 21 22 23 24 25" &
run_chunk "26 27 28 29 30 31 32 33 34 35 36 37 38 39 40" &
wait
echo "SCREEN8 COMPLETE"
