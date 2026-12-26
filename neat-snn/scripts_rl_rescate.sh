#!/bin/bash
# Deja entrenando solo el AOS con estado que aprende a rescatar corridas dañadas, en mullo (metodología, sección 59): un proceso por algoritmo y robot, que casi siempre duerme esperando su tanda.
#   tmux new-session -d -s RESCATE "bash scripts_rl_rescate.sh rq:idp rq:walker rq:hopper"        avance: tail -n 20 logs/rl/rq_idp.out        relanzar = seguir donde iba
cd "$HOME/aoSNN/neat-snn"; export LC_ALL=C OMP_NUM_THREADS=1; mkdir -p logs/rl data/politica/rescate
for z in "$@"; do a=${z%%:*}; r=${z##*:}
  ( until [ "$(tail -n 1 "logs/rl/${a}_$r.out" 2>/dev/null | cut -c1-5)" = LISTA ]; do nice -n 5 "$HOME/neat-venv/bin/python" -W ignore analysis/rl_rescate.py entrena "$a" "$r" >> "logs/rl/${a}_$r.out" 2>&1 || { echo "$(date "+%F %T") se cayó $a $r (rescate)" >> logs/rl/caidas.txt; sleep 300; }; done ) &
done; wait
