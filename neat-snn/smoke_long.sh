#!/bin/bash
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
cmake --build build -j16 2>&1 | grep -E 'error|Built target neat_snn' | grep -v Wunused | head
cp build/neat_snn build/neat_snn_screen10
for e in popgym_npcp1_l1000 popgym_npcp2_l1000; do
  echo "== $e"; ./build/neat_snn_screen10 --env $e --episodes 4 --seed 1 --pop 150 --gens 3 --threads 4 --out /tmp/smoke_$e --quiet && tail -1 /tmp/smoke_$e/gen.csv | cut -d, -f1-5,15
done
