#!/bin/bash
# Fase 1, paso 3: Optuna de los AOS que pasaron la prueba de métodos (recpm y frrmab; docs/metodologia-aos.md §5 y §7), en mullo,
# encadenado al Optuna de tasas para no pasar el tope de hebras: recpm parte cuando terminan los estudios de péndulo y Hopper
# (libera 72 hebras), frrmab cuando termina el de Walker (84). Cada estudio: 60 pruebas, 4 a la vez × 9 corridas × 2 hebras = 72.
#   bash scripts_mullo_f1_optuna_aos.sh     # deja una sesión tmux que espera y lanza; los estudios son reanudables (mismo comando)
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
PY=$HOME/neat-venv/bin/python
sess=F1_optuna_aos
tmux has-session -t "$sess" 2>/dev/null && { echo "ya existe la sesión tmux $sess"; exit 1; }
tmux new-session -d -s "$sess" "cd $ROOT && nohup bash -c '
  until [ -f data/rates/idp_optuna.txt ] && [ -f data/rates/hopper_optuna.txt ]; do sleep 120; done
  echo \"\$(date +%F\ %T) tasas de péndulo y Hopper listas: parte Optuna de recpm\" >> logs/F1_optuna_aos.out
  $PY analysis/optuna_aos.py recpm --gens 300 --trials 60 --par 4 --threads 2 > logs/F1_optunaaos_recpm.out 2>&1 &
  until [ -f data/rates/walker_optuna.txt ]; do sleep 120; done
  echo \"\$(date +%F\ %T) tasas de Walker listas: parte Optuna de frrmab\" >> logs/F1_optuna_aos.out
  $PY analysis/optuna_aos.py frrmab --gens 300 --trials 60 --par 4 --threads 2 > logs/F1_optunaaos_frrmab.out 2>&1 &
  wait
  echo \"\$(date +%F\ %T) Optuna de recpm y frrmab terminado\" >> logs/F1_optuna_aos.out
' > /dev/null 2>&1"
echo "fecha=$(date '+%F %T') paso=optuna_aos metodos=recpm,frrmab (encadenado al Optuna de tasas) binario=build/neat_snn_F1s gens=300 pruebas=60 par=4 script_md5=$(md5sum analysis/optuna_aos.py | cut -d' ' -f1)" >> runs_cluster/F1_PROVENANCE.txt
echo "sesión tmux '$sess' esperando. Logs: logs/F1_optunaaos_{recpm,frrmab}.out"
