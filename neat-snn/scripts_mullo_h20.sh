#!/bin/bash
# ¿Por qué con población 20 la mezcla 1/11 falla en el péndulo y no en Hopper ni Walker? Pruebas de una sola variable
# (pedido del autor 2026-11-23, en las hebras sobrantes de mullo; hipótesis y predicciones en docs/metodologia-aos.md §16).
# Todo con población 20, 2 especies, 7500 generaciones, fenotipo congelado salvo la variable de la prueba, semillas 701–710.
#   A  tope     péndulo, 1/11 y defecto con --max-hidden 16        ¿la red inflada es la CAUSA de la caída?
#   C  ventana  Hopper (sin bono) con ventana 50 ms / 10 spikes     ¿es la ventana del controlador (péndulo 50 ms, Hopper 8 ms)?
#   B  bono     Hopper y Walker con la recompensa por defecto de la librería (con bono por seguir sano): ¿es lo que se premia?
#   E  ventana8 péndulo con ventana 8 ms / 2 spikes (la de Hopper), 1/11 y pesos: el espejo de C
#   D  nodos    péndulo, 1/11 quitando operadores que tocan neuronas (2026-11-23 noche, tras leer A): sin neuron_type, sin del_node,
#               sin add_node, y sin los tres. ¿Lo que rompe a 1/11 es el recambio de neuronas y no el tamaño de la red?
# Carpetas runs_cluster/H20_<prueba>_<robot>/<env>/<mezcla>/s<semilla>. Referencias: las de F1P20 (mismas semillas y máquina).
#   bash scripts_mullo_h20.sh    DRY=1 sólo cuenta   JOBS=45   TESTS="A C B"   humo: SMOKE=1 GENS=3 bash scripts_mullo_h20.sh
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; POP=20; NSP=2; GENS=${GENS:-7500}; DRY=${DRY:-0}; JOBS=${JOBS:-45}; TESTS=${TESTS:-A C B}
PFX=H20; [ "${SMOKE:-0}" = 1 ] && PFX=H20smoke
eval "$(sed -n '/^ref_flags() {/,/^}/p' scripts_mullo_f1p20.sh)"; UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
S1=${S1:-710}; [ "${SMOKE:-0}" = 1 ] && S1=701
mkdir -p logs runs_cluster
ts=$(date +%Y%m%d_%H%M%S); tasks=logs/tasks_${PFX}_$ts.txt; te=$((GENS / 20)); [ "$te" -ge 1 ] || te=1
line() {  # line <prueba> <robot> <mezcla> <semilla> <sustitución sed sobre los flags del fenotipo>
  local fl env d; fl=$(fenotipo "$2"); fl=$(echo "$fl" | sed "$5"); env=$(echo "$fl" | awk '{print $2}'); d=runs_cluster/${PFX}_$1_$2/$env/$3/s$4
  [ -f "$d/best_genome.txt" ] && return 0
  local pf; case $3 in
    sin_tipo)    pf="--selector static --probs 1,1,1,1,1,1,0,1,1,1,1" ;;
    sin_delnodo) pf="--selector static --probs 1,1,1,1,1,1,1,1,1,1,0" ;;
    sin_addnodo) pf="--selector static --probs 1,1,1,0,1,1,1,1,1,1,1" ;;
    sin_nodos)   pf="--selector static --probs 1,1,1,0,1,1,0,1,1,1,0" ;;
    *)           pf=$(ref_flags "ref_$3") ;;
  esac
  echo "$BIN ${fl/--pop 150/--pop $POP} --target-species $NSP --crossover 0.75 --test-every $te --checkpoint-every $te $pf --seed $4 --gens $GENS --threads 2 --out $d --quiet"
}
for t in $TESTS; do for seed in $(seq 701 "$S1"); do
  case $t in
    A) for m in uniforme defecto; do line tope idp "$m" "$seed" 's/--max-hidden 512/--max-hidden 16/'; done ;;
    C) for m in uniforme pesos; do line ventana hopper "$m" "$seed" 's/--window 8 --max-spikes 2/--window 50 --max-spikes 10/'; done ;;
    E) for m in uniforme pesos; do line ventana8 idp "$m" "$seed" 's/--window 50 --max-spikes 10/--window 8 --max-spikes 2/'; done ;;
    D) for m in sin_tipo sin_delnodo sin_addnodo sin_nodos; do line nodos idp "$m" "$seed" 's/XXnadaXX//'; done ;;
    B) for r in hopper walker; do for m in uniforme pesos defecto estructura; do line bono "$r" "$m" "$seed" 's/--env mj\([a-z]*\)_h0/--env mj\1/'; done; done ;;
  esac
done; done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') $PFX: $n corridas (pruebas $TESTS, semillas 701–$S1), $JOBS a la vez × 2 hebras"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then for k in 1 21 41; do sed -n "${k}p" "$tasks" | cut -c20-420; done; rm -f "$tasks"; exit 0; fi
sess=${SESS:-$PFX}; echo "$JOBS" > logs/jobs_$sess
tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$ts.txt < $tasks > logs/${sess}.out 2>&1"
[ "$PFX" = H20 ] && echo "fecha=$(date '+%F %T') paso=H20_hipotesis maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) pruebas=\"$TESTS\" corridas=$n" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux $sess. Avance: ls runs_cluster/${PFX}_*/*/*/s*/best_genome.txt | wc -l (meta $n)"
