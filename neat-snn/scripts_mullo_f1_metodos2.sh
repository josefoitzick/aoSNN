#!/bin/bash
# Fase 1, paso 2b: prueba de los métodos AOS sin Optuna EN EL CASO 2 (docs/metodologia-aos.md §5b): los mismos 9 AOS del §5 con la
# misma configuración, pero partiendo de las tasas de Optuna del robot (data/rates/<robot>_optuna.txt), más el brazo de referencia
# `optuna` (esas tasas fijas). 3 robots baratos × semillas 201–210, 300 generaciones, fenotipo congelado, binario neat_snn_F1c
# (pm/ap/mw/recpm parten de la distribución del caso; frrmab/aucmab/faucmab/dyts sortean con ella su primera generación).
# Cada robot espera a que termine su Optuna de tasas y usa las hebras que ese estudio libera. Relanzar = reanudar.
#   bash scripts_mullo_f1_metodos2.sh <idp|hopper|walker> [corridas a la vez]      DRY=1 sólo muestra (requiere el archivo de tasas)
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
r=${1:?robot}; JOBS=${2:-12}; BIN=build/neat_snn_F1c; GENS=300; THR=2; DRY=${DRY:-0}
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
sess=F1_metodos2_$r
gen_tasks() {   # escribe las tareas en $1 (requiere el archivo de tasas)
  local P; P=$(cat data/rates/${r}_optuna.txt)
  local fl env; fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
  arm_flags() {
    case $1 in
      optuna)      echo "--selector static --probs $P" ;;
      pm)          echo "--selector pm --prior static --probs $P --pmin 0.02 --aos-window 300" ;;
      ap)          echo "--selector ap --prior static --probs $P --pmin 0.02 --beta 0.3 --aos-window 300" ;;
      mw_rank_lin) echo "--selector mw --credit rank --lineage 3 --prior static --probs $P" ;;
      frrmab_c5)   echo "--selector frrmab --probs $P --ucb-c 5 --decay 1 --aos-window 300" ;;
      frrmab_c1)   echo "--selector frrmab --probs $P --ucb-c 1 --decay 1 --aos-window 300" ;;
      aucmab)      echo "--selector aucmab --probs $P --ucb-c 0.5 --decay 0.5 --aos-window 300" ;;
      faucmab)     echo "--selector faucmab --probs $P --ucb-c 0.5 --decay 0.5 --aos-window 300" ;;
      dyts)        echo "--selector dyts --probs $P --ts-cap 100" ;;
      recpm)       echo "--selector recpm --prior static --probs $P --recpm-gamma 0.46 --pmin 0.02" ;;
    esac
  }
  for seed in $(seq 201 210); do
    for arm in optuna pm ap mw_rank_lin frrmab_c5 frrmab_c1 aucmab faucmab dyts recpm; do
      d=runs_cluster/F1_metodos2_$r/$env/$arm/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "$BIN $fl --test-every 50 --checkpoint-every 50 --keep-checkpoints $(arm_flags "$arm") --seed $seed --gens $GENS --threads $THR --out $d --quiet"
    done
  done > "$1"
}
mkdir -p logs runs_cluster
tasks=logs/tasks_${sess}.txt
if [ "${INNER:-0}" = 1 ]; then          # dentro de tmux: esperar las tasas, generar y correr
  until [ -f data/rates/${r}_optuna.txt ]; do sleep 120; done
  sleep 60
  gen_tasks "$tasks"
  echo "fecha=$(date '+%F %T') paso=metodos_caso2 robot=$r binario=$BIN binario_md5=$(md5sum $BIN | cut -d' ' -f1) tasas=$(cat data/rates/${r}_optuna.txt) corridas=$(wc -l < "$tasks")" >> runs_cluster/F1_PROVENANCE.txt
  echo "$JOBS" > logs/jobs_$sess
  parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}.txt < "$tasks" > logs/${sess}.out 2>&1
  exit 0
fi
if [ "$DRY" = 1 ]; then gen_tasks "$tasks.dry"; wc -l < "$tasks.dry"; sed -n '1p;2p;5p' "$tasks.dry"; rm -f "$tasks.dry"; exit 0; fi
tmux has-session -t "$sess" 2>/dev/null && { echo "ya existe la sesión tmux $sess"; exit 1; }
tmux new-session -d -s "$sess" "cd $ROOT && INNER=1 nohup bash scripts_mullo_f1_metodos2.sh $r $JOBS > logs/${sess}_lanzador.out 2>&1"
echo "sesión tmux '$sess' esperando data/rates/${r}_optuna.txt. Avance: ls runs_cluster/F1_metodos2_$r/*/*/s*/best_genome.txt 2>/dev/null | wc -l (meta 100)"
