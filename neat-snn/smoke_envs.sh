#!/bin/bash
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release >/dev/null && cmake --build build -j4 2>&1 | grep -E 'error|Built target neat_snn'
run() { ./build/neat_snn "$@" --gens 40 --pop 150 --seed 1 --out /tmp/smoke_$2 --quiet; echo "== $*"; cut -d, -f1,3,4,8,15 /tmp/smoke_$2/gen.csv | sed -n '2p;11p;21p;31p;41p'; }
run --env popgym_rp4 --episodes 8
run --env popgym_rp8 --episodes 8
