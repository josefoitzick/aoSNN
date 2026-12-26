#!/bin/bash
# Deja entrenando solo el AOS con estado por refuerzo en mullo (metodología, sección 56): un proceso por algoritmo y robot, que casi siempre duerme esperando su tanda.
#   tmux new-session -d -s RL "bash scripts_rl_entrena.sh q gemelo sarsa ppo"        avance: tail -n 20 logs/rl/q_idp.out        relanzar = seguir
# PPO necesita el binario R14 (variables de estado 11 y 12): espera a que esté instalado.
cd "$HOME/aoSNN/neat-snn"; export LC_ALL=C; mkdir -p logs/rl
for a in "$@"; do for r in idp hopper walker; do
  ( if [ "$a" = ppo ]; then until [ -x build/neat_snn_R14 ]; do sleep 60; done; P="analysis/rl_ppo.py entrena $r"; else P="analysis/rl_aos.py entrena $a $r"; fi
    until [ -s "data/politica/rl/${a}_$r.txt" ]; do nice -n 5 "$HOME/neat-venv/bin/python" $P >> "logs/rl/${a}_$r.out" 2>&1 || { echo "$(date '+%F %T') se cayó $a $r" >> logs/rl/caidas.txt; sleep 300; }; done ) &
done; done; wait
