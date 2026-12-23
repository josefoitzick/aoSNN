#!/bin/bash
# SONDA DE OPERADORES (22 dic 2026; hipótesis H0 y regla en docs/notes/autoresearch-aos.md, escrita antes de leer).
# Sobre las poblaciones guardadas por scripts_sonda_poblaciones.sh aplica cada operador de data/sonda/menu_sonda.txt a los mismos padres
# y evalúa padre e hijos en 8 episodios nuevos. No evoluciona. Una salida CSV por población: runs_cluster/SONDA_csv/<robot>_s<semilla>_g<gen>.csv
#   JOBS=10 bash scripts_sonda_operadores.sh          (mullo; 4 hebras por sonda)     DRY=1 cuenta
#   RUN=cola PRIO=12 ESPERA="<patrón> <n>" ...        (a la cola, cuando existan las poblaciones)     DSEED=1000 N=300 OUT=... repite con otros hijos
#   MEZ="alea1 alea3" ...                             (poblaciones dañadas de H6; el nombre del CSV lleva la mezcla delante)
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
BIN=${BIN:-build/neat_snn_sonda}; MENU=${MENU:-data/sonda/menu_sonda.txt}; ROBOTS=${ROBOTS:-walker hopper idp}; GENS=${GENS:-0 25 75 150 375 750 1125 1500 1875}
S0=${S0:-841}; S1=${S1:-850}; N=${N:-60}; JOBS=${JOBS:-10}; THR=${THR:-4}; OUT=${OUT:-runs_cluster/SONDA_csv}; MEZ=${MEZ:-uniforme}
mkdir -p logs "$OUT"; ts=$(date +%Y%m%d_%H%M%S); T=logs/tasks_SONDA_op_$ts.txt; SESS=${SESS:-SONDA_op}
for g in $GENS; do for s in $(seq "$S0" "$S1"); do for r in $ROBOTS; do for m in $MEZ; do      # etapa por fuera: las primeras etapas de los tres robots salen antes
  fl=$(fenotipo "$r"); e=$(echo "$fl" | awk '{print $2}'); p=""; [ "$m" = uniforme ] || p=${m}_; c=$(printf 'runs_cluster/SONDA_%s/%s/%s/s%s/ckpt/gen_%05d.txt' "$r" "$e" "$m" "$s" "$g"); o=$OUT/$p${r}_s${s}_g$g.csv
  [ -f "$o" ] && continue; [ -f "$c" ] || [ -n "${ESPERA:-}" ] || { echo "falta $c" >&2; continue; }
  echo "$BIN ${fl/--pop 150/--pop 20} --target-species 2 --seed $((s + ${DSEED:-0})) --threads $THR --quiet --opprobe $MENU --opprobe-ckpt $c --opprobe-children $N --opprobe-episodes 8 --opprobe-out $o.tmp --out $OUT/tmp/$p${r}_s${s}_g$g && mv $o.tmp $o"   # --out: para que scripts_mullo_tope.py cuente sus hebras
done; done; done; done > "$T"
echo "$(date '+%F %T') $(wc -l < "$T") sondas, $JOBS a la vez × $THR hebras"
[ "${DRY:-0}" = 1 ] && { head -1 "$T"; rm -f "$T"; exit 0; }
echo "fecha=$(date '+%F %T') paso=SONDA_operadores maquina=$(hostname) binario=$BIN md5=$(md5sum $BIN | cut -d' ' -f1) menu_md5=$(md5sum $MENU | cut -d' ' -f1) hijos=$N" >> runs_cluster/SONDA_PROVENANCE.txt
if [ "${RUN:-parallel}" = cola ]; then                # la agrega a la cola de mullo (scripts_mullo_cola.py) en vez de abrir una sesión propia
  mkdir -p logs/cola; q=logs/cola/${PRIO:-50}_${SESS}.txt; [ ! -e "$q" ] || { echo "$q ya existe"; exit 1; }
  { [ -z "${ESPERA:-}" ] || echo "# espera: $ESPERA"; cat "$T"; } > "$q.tmp" && mv "$q.tmp" "$q" && rm -f "$T"; echo "en la cola: $q"; exit 0
fi
echo "$JOBS" > logs/jobs_$SESS
tmux new-session -d -s "$SESS" "cd $ROOT && parallel -j logs/jobs_$SESS --joblog logs/joblog_${SESS}_$ts.txt < $T > logs/$SESS.out 2>&1"; echo "tmux $SESS"
