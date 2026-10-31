#!/bin/bash
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
cmake --build build -j16 2>&1 | grep -E 'error|Built target neat_snn' | grep -v Wunused | head -20
cp build/neat_snn build/neat_snn_ctx
./build/neat_snn_ctx --env dpole_nv --selector mwctx --ctx 0.5,0.9 --credit rank --lineage 3 --seed 1 --pop 150 --gens 5 --threads 8 --out /tmp/smoke_ctx --quiet && tail -1 /tmp/smoke_ctx/gen.csv | cut -d, -f1-5 && head -3 /tmp/smoke_ctx/ctx_probs.csv && tail -1 /tmp/smoke_ctx/lineage.csv && awk -F, 'NR>1{c[$NF]++} END{for(k in c) print "ctx",k,c[k]}' /tmp/smoke_ctx/lineage.csv
./build/neat_snn_ctx --env dpole_nv --selector mw --credit rank --lineage 3 --seed 1 --pop 150 --gens 3 --threads 8 --out /tmp/smoke_mw --quiet && tail -1 /tmp/smoke_mw/gen.csv | cut -d, -f1-5
