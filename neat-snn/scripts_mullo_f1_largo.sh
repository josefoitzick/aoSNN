#!/bin/bash
# ¿Pasa un AOS la meseta de las mezclas fijas a presupuesto largo? (exploratorio; decisión del autor 2026-11-16 noche.)
# Péndulo, 1000 generaciones, semillas 101–140, fenotipo congelado, binario neat_snn_F1s. Cuatro brazos EN LA MISMA MÁQUINA y
# pareados por semilla: caso1 (1/11 fijo), caso2 (tasas de Optuna fijas), mw_c2 (mw_rank_lin partiendo de las tasas del caso 2),
# frrmab_w150 (FRRMAB ventana 150, desde 1/11, la configuración de las palancas). Semilla por fuera: los brazos avanzan parejos.
#   bash scripts_mullo_f1_largo.sh     DRY=1 sólo cuenta   JOBS=20 (corridas a la vez × 2 hebras)   ROBOTS=idp   GENS=1000   S0 S1   ARMS="..."
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; GENS=${GENS:-1000}; JOBS=${JOBS:-20}; DRY=${DRY:-0}; THR=2
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
arm_flags() {                                              # arm_flags <brazo> <robot>
  local c2; c2=$(tr -d ' \n' < "data/rates/$2_optuna.txt")
  case $1 in
    caso1)       echo "--selector static --probs $UNI" ;;
    caso2)       echo "--selector static --probs $c2" ;;
    mw_c2)       echo "--selector mw --credit rank --lineage 3 --probs $c2" ;;
    mw_c1)       echo "--selector mw --credit rank --lineage 3 --prior uniform" ;;
    frrmab_w150) echo "--selector frrmab --decay 1 --ucb-c 1 --aos-window 150" ;;
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac
}
ARMS=${ARMS:-caso1 caso2 mw_c2 frrmab_w150}
mkdir -p logs runs_cluster
tasks=logs/tasks_F1_largo_$(date +%Y%m%d_%H%M%S).txt
for seed in $(seq "${S0:-101}" "${S1:-140}"); do
  for r in ${ROBOTS:-idp}; do
    fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
    for arm in $ARMS; do
      d=runs_cluster/F1_largo_$r/$env/$arm/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "$BIN $fl --test-every 50 --checkpoint-every 50 --keep-checkpoints $(arm_flags "$arm" "$r") --seed $seed --gens $GENS --threads $THR --out $d --quiet"
    done
  done
done > "$tasks"
n=$(wc -l < "$tasks"); echo "$(date '+%F %T') F1 largo: $n corridas, $JOBS a la vez × $THR hebras, $GENS generaciones"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1,4p' "$tasks" | cut -c1-40,330-520; rm -f "$tasks"; exit 0; fi
sess=F1_largo
tmux has-session -t "$sess" 2>/dev/null && { echo "ya existe la sesión tmux $sess"; exit 1; }
echo "$JOBS" > logs/jobs_$sess
tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$(date +%Y%m%d_%H%M%S).txt < $tasks > logs/${sess}.out 2>&1"
echo "fecha=$(date '+%F %T') paso=largo maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario=$BIN binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS brazos=\"$ARMS\" semillas=${S0:-101}-${S1:-140}" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux '$sess'. Avance: ls runs_cluster/F1_largo_*/*/*/s*/best_genome.txt 2>/dev/null | wc -l  (meta $n)"
