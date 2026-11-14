#!/bin/bash
# Fase 1, paso 1: Optuna de tasas (caso 2) de péndulo, Hopper y Walker en mullo, encadenado al fin de la prueba de métodos
# (tmux F1_metodos), para usar las 160 hebras que libera. 100 pruebas por robot, 300 generaciones (docs/metodologia-aos.md §3).
# Reparto de hebras proporcional al costo: péndulo 4 pruebas a la vez, Hopper 8, Walker 14 (× 3 semillas × 2 hebras = 156).
#   bash scripts_mullo_f1_optuna_baratos.sh        # deja una sesión tmux que espera y lanza; relanzar = reanudar los estudios
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
PY=$HOME/neat-venv/bin/python
sess=F1_optuna_baratos
tmux has-session -t "$sess" 2>/dev/null && { echo "ya existe la sesión tmux $sess"; exit 1; }
tmux new-session -d -s "$sess" "cd $ROOT && nohup bash -c '
  while tmux has-session -t F1_metodos 2>/dev/null; do sleep 120; done
  echo \"\$(date +%F\ %T) prueba de métodos terminada: parte Optuna de tasas\" >> logs/F1_optuna_baratos.out
  $PY analysis/optuna_rates.py idp    --gens 300 --trials 100 --par 4  --threads 2 > logs/F1_optuna_idp.out 2>&1 &
  $PY analysis/optuna_rates.py hopper --gens 300 --trials 100 --par 8  --threads 2 > logs/F1_optuna_hopper.out 2>&1 &
  $PY analysis/optuna_rates.py walker --gens 300 --trials 100 --par 14 --threads 2 > logs/F1_optuna_walker.out 2>&1 &
  wait
  echo \"\$(date +%F\ %T) Optuna de tasas de los tres robots baratos terminado\" >> logs/F1_optuna_baratos.out
' > /dev/null 2>&1"
echo "fecha=$(date '+%F %T') paso=optuna_tasas robots=idp,hopper,walker (encadenado a F1_metodos) gens=300 pruebas=100 script_md5=$(md5sum analysis/optuna_rates.py | cut -d' ' -f1)" >> runs_cluster/F1_PROVENANCE.txt
echo "sesión tmux '$sess' esperando a F1_metodos. Logs: logs/F1_optuna_{idp,hopper,walker}.out"
