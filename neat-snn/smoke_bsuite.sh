#!/bin/bash
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
cmake --build build -j16 2>&1 | grep -E 'error|Built target neat_snn' | grep -v Wunused | head
cp build/neat_snn build/neat_snn_screen8
for e in bsuite_mem10 bsuite_mem30 bsuite_mem10b3; do
  echo "== $e"; ./build/neat_snn_screen8 --env $e --episodes 16 --seed 1 --pop 150 --gens 3 --out /tmp/smoke_$e --quiet && tail -1 /tmp/smoke_$e/gen.csv | cut -d, -f1-5,15
done
