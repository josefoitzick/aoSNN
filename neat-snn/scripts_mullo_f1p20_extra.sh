#!/bin/bash
# Camino 2 (población 20, 2 especies, 7500 gens), lo que faltaba para completarlo (visto bueno del autor 2026-11-23;
# docs/metodologia-aos.md §15). Mismas carpetas y lectura que F1P20 (scripts_mullo_f1p20.sh).
#  (a) CASO 2 medido: la mezcla de Optuna de población 20, fija, semillas 701–720, péndulo y Hopper (brazo ref_optuna20). El caso 1
#      (ref_uniforme) con esas semillas ya está corrido en mullo; Walker no se corre: su mejor prueba de Optuna fue 1/11.
#      Péndulo: tasas de la prueba 25 con 3 decimales (data/rates/idp_optuna20_r3.txt; el archivo exacto está en xi).
#  (b) ANT con población 20: 4 mezclas fijas + mw_ranklin_e2 y mw_raw_e1 desde 1/11, semillas 701–710, 4 hebras por corrida.
#   bash scripts_mullo_f1p20_extra.sh    DRY=1 sólo cuenta   JOBS_A=40 JOBS_B=60   humo: SMOKE=1 GENS=3 bash scripts_mullo_f1p20_extra.sh
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; POP=20; NSP=2; GENS=${GENS:-7500}; DRY=${DRY:-0}; JOBS_A=${JOBS_A:-40}; JOBS_B=${JOBS_B:-60}
PFX=F1P20; [ "${SMOKE:-0}" = 1 ] && PFX=F1P20smoke
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
eval "$(sed -n '/^arm_flags() {/,/^}/p' scripts_mullo_f1b.sh)"
eval "$(sed -n '/^ref_flags() {/,/^}/p' scripts_mullo_f1p20.sh)"
rates() { local p; p=$(tr -d ' \n' < "$1"); [ "$(echo "$p" | tr ',' '\n' | wc -l)" -eq 11 ] || { echo "$1 no tiene 11 tasas" >&2; exit 1; }; echo "$p"; }
mkdir -p logs runs_cluster
ts=$(date +%Y%m%d_%H%M%S); ta=logs/tasks_${PFX}_caso2_$ts.txt; tb=logs/tasks_${PFX}_ant_$ts.txt; te=$((GENS / 20)); [ "$te" -ge 1 ] || te=1
line() {  # line <robot> <brazo> <semilla> <hebras> <flags del brazo>
  local fl env d; fl=$(fenotipo "$1"); env=$(echo "$fl" | awk '{print $2}'); d=runs_cluster/${PFX}_$1/$env/$2/s$3
  [ -f "$d/best_genome.txt" ] && return 0
  echo "$BIN ${fl/--pop 150/--pop $POP} --target-species $NSP --crossover 0.75 --test-every $te --checkpoint-every $te $5 --seed $3 --gens $GENS --threads $4 --out $d --quiet"
}
SA=${SA:-720}; SB=${SB:-710}; [ "${SMOKE:-0}" = 1 ] && { SA=701; SB=701; }
for seed in $(seq 701 "$SA"); do
  line idp    ref_optuna20 "$seed" 2 "--selector static --probs $(rates data/rates/idp_optuna20_r3.txt)"
  line hopper ref_optuna20 "$seed" 2 "--selector static --probs $(rates data/rates/hopper_optuna20.txt)"
done > "$ta"
for seed in $(seq 701 "$SB"); do
  for a in ref_uniforme ref_pesos ref_defecto ref_estructura; do line ant "$a" "$seed" 4 "$(ref_flags "$a")"; done
  for a in mw_ranklin_e2 mw_raw_e1; do line ant "$a" "$seed" 4 "$(arm_flags "$a") --probs $UNI"; done
done > "$tb"
na=$(wc -l < "$ta"); nb=$(wc -l < "$tb")
echo "$(date '+%F %T') $PFX extra: caso 2 $na corridas ($JOBS_A a la vez × 2 hebras) + Ant $nb corridas ($JOBS_B a la vez × 4 hebras), población $POP, $GENS gens"
if [ "$DRY" = 1 ]; then head -n 1 "$ta" | cut -c1-330; head -n 1 "$tb" | cut -c1-330; rm -f "$ta" "$tb"; exit 0; fi
for q in caso2 ant; do
  t=$ta; j=$JOBS_A; [ $q = ant ] && { t=$tb; j=$JOBS_B; }
  [ -s "$t" ] || continue
  sess=${PFX}_$q; echo "$j" > logs/jobs_$sess
  tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$ts.txt < $t > logs/${sess}.out 2>&1"
done
[ "$PFX" = F1P20 ] && echo "fecha=$(date '+%F %T') paso=F1P20_extra_caso2_y_ant maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) poblacion=$POP gens=$GENS caso2=$na ant=$nb tasas_idp=$(rates data/rates/idp_optuna20_r3.txt) tasas_hopper=$(rates data/rates/hopper_optuna20.txt)" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux ${PFX}_caso2 y ${PFX}_ant"
