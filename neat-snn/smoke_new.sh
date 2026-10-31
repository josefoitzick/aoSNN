#!/bin/bash
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
cmake --build build -j16 2>&1 | grep -E 'error|warning: unused|Built target neat_snn' | head -20
cp build/neat_snn build/neat_snn_screen7
for e in popgym_rp5 popgym_rp6 popgym_pcp popgym_npcp popgym_npcp_med memory_sparse; do
  echo "== $e"; ./build/neat_snn_screen7 --env $e --episodes 8 --seed 1 --pop 150 --gens 3 --out /tmp/smoke_$e --quiet && tail -1 /tmp/smoke_$e/gen.csv | cut -d, -f1-5,15
done
