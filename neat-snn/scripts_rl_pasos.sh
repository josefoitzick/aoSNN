#!/bin/bash
# Deja entrenando solo el Q-learning de 10 pasos en mullo (metodología, sección 58.2): un proceso por algoritmo y robot, que casi siempre duerme esperando su tanda.
#   tmux new-session -d -s RL "bash scripts_rl_pasos.sh qn:idp qn:hopper qn:walker"        avance: tail -n 20 logs/rl/qn_idp.out        relanzar = seguir
cd "$HOME/aoSNN/neat-snn"; export LC_ALL=C OMP_NUM_THREADS=1; mkdir -p logs/rl
for z in "$@"; do a=${z%%:*}; r=${z##*:}
  ( until [ -s "data/politica/rl/${a}_$r.txt" ]; do nice -n 5 "$HOME/neat-venv/bin/python" -W ignore analysis/rl_pasos.py entrena "$a" "$r" >> "logs/rl/${a}_$r.out" 2>&1 || { echo "$(date "+%F %T") se cayó $a $r" >> logs/rl/caidas.txt; sleep 300; }; done ) &
done; wait
