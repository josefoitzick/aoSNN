#!/bin/bash
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release >/dev/null && cmake --build build -j4 2>&1 | grep -E 'error|Built target neat_snn'
for e in acrobot acrobot_nv; do
  ./build/neat_snn --env $e --gens 30 --pop 150 --seed 1 --out /tmp/acro_$e --quiet
  echo "== $e"; cut -d, -f1,3,4,8,15 /tmp/acro_$e/gen.csv | sed -n '1p;2p;11p;21p;31p'
done
