#!/bin/bash
# Experimento 0: perfil de utilidad de operadores en NEAT-SNN plano.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
for env in dpole_nv pendulum; do
  for sel in static uniform; do
    for seed in 1 2 3 4 5; do
      ./build/neat_snn --env $env --selector $sel --seed $seed --pop 150 --gens 150 \
        --out runs/exp0b/${env}_${sel}_s${seed} --quiet
      echo "done $env $sel $seed: $(tail -1 runs/exp0b/${env}_${sel}_s${seed}/gen.csv | cut -d, -f5)"
    done
  done
done
