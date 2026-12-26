#!/bin/bash
# Segundo entrenamiento del Q-learning que rescata, de cero (metodología, sección 59). Relanzar = seguir donde iba.
#   tmux new-session -d -s VEZ2 "bash scripts_rl_vez2.sh idp"        avance: tail -n 20 logs/rl/rq2_idp.out
cd "$HOME/aoSNN/neat-snn"; export LC_ALL=C OMP_NUM_THREADS=1 PRIO2=${PRIO2:-14y7w1b1}; mkdir -p logs/rl data/politica/rescate2
for r in "$@"; do
  ( until [ "$(tail -n 1 "logs/rl/rq2_$r.out" 2>/dev/null | cut -c1-5)" = LISTA ]; do nice -n 5 "$HOME/neat-venv/bin/python" -W ignore analysis/rl_rescate_vez2.py entrena "$r" >> "logs/rl/rq2_$r.out" 2>&1 || { echo "$(date "+%F %T") se cayó el segundo entrenamiento, $r" >> logs/rl/caidas.txt; sleep 300; }; done ) &
done; wait
