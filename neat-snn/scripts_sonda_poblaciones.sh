#!/bin/bash
# POBLACIONES PARA LA SONDA DE OPERADORES (22 dic 2026; hipótesis H0 de docs/notes/autoresearch-aos.md).
# Corre la mezcla uniforme (1/11) con recursos limitados hasta la generación 1875 y guarda la población completa cada 25 generaciones.
# No es una comparación: sólo produce poblaciones sanas de cada etapa. Semillas 841-850 (no usadas en ninguna otra parte).
#   JOBS=20 bash scripts_sonda_poblaciones.sh        (mullo: tmux + GNU parallel; 2 hebras por corrida)     DRY=1 muestra
#   MEZCLAS="alea1 alea3" ROBOTS="hopper walker" ...  poblaciones DAÑADAS para H6: la aleatoria 1 vacía la red y la 3 la infla
# Carpetas: runs_cluster/SONDA_<robot>/<env>/<mezcla>/s<semilla>/ckpt/gen_NNNNN.txt. Relanzar = reanudar (con GENS=7500 las alarga).
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
BIN=${BIN:-build/neat_snn_F1s}; GENS=${GENS:-1875}; JOBS=${JOBS:-20}; ROBOTS=${ROBOTS:-walker hopper idp}; S0=${S0:-841}; S1=${S1:-850}
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
MEZCLAS=${MEZCLAS:-uniforme}; SESS=${SESS:-SONDA_pob}
mkdir -p logs runs_cluster; ts=$(date +%Y%m%d_%H%M%S); T=logs/tasks_SONDA_pob_$ts.txt
for m in $MEZCLAS; do for r in $ROBOTS; do for s in $(seq "$S0" "$S1"); do
  case $m in uniforme) P=$UNI ;; alea[1-5]) P=$(tr -d ' \n' < "data/rates/aleatoria_${m#alea}.txt") ;; *) echo "mezcla desconocida $m" >&2; exit 1 ;; esac
  fl=$(fenotipo "$r"); e=$(echo "$fl" | awk '{print $2}'); d=runs_cluster/SONDA_$r/$e/$m/s$s
  [ -f "$d/.g$GENS" ] && continue
  echo "$BIN ${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every 375 --checkpoint-every 25 --keep-checkpoints --selector static --probs $P --seed $s --threads 2 --gens $GENS --out $d --quiet && echo $GENS > $d/.g$GENS"
done; done; done > "$T"
echo "$(date '+%F %T') $(wc -l < "$T") corridas, $JOBS a la vez"
[ "${DRY:-0}" = 1 ] && { head -1 "$T"; rm -f "$T"; exit 0; }
echo "fecha=$(date '+%F %T') paso=SONDA_poblaciones maquina=$(hostname) binario=$BIN md5=$(md5sum $BIN | cut -d' ' -f1) semillas=$S0-$S1 gens=$GENS mezclas=\"$MEZCLAS\" robots=\"$ROBOTS\"" >> runs_cluster/SONDA_PROVENANCE.txt
if [ "${RUN:-parallel}" = cola ]; then                # la agrega a la cola de mullo (scripts_mullo_cola.py) en vez de abrir una sesión propia
  mkdir -p logs/cola; q=logs/cola/${PRIO:-50}_${SESS}.txt; [ ! -e "$q" ] || { echo "$q ya existe"; exit 1; }
  { [ -z "${ESPERA:-}" ] || echo "# espera: $ESPERA"; cat "$T"; } > "$q.tmp" && mv "$q.tmp" "$q" && rm -f "$T"; echo "en la cola: $q"; exit 0
fi
J=logs/jobs_$SESS; [ "$SESS" = SONDA_pob ] && J=logs/jobs_SONDA; echo "$JOBS" > "$J"
tmux new-session -d -s "$SESS" "cd $ROOT && parallel -j $J --joblog logs/joblog_${SESS}_$ts.txt < $T > logs/$SESS.out 2>&1"
echo "tmux $SESS"
