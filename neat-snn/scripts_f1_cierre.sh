#!/bin/bash
# CIERRE DE LA FASE 1 en péndulo, Hopper y Walker (plan del autor 2026-11-25; regla en docs/metodologia-aos.md §17, escrita antes de
# lanzar). Un solo AOS: mw_ranklin_e2 (el elegido en F1P20), con EXACTAMENTE los flags de sus corridas de búsqueda.
#
#   CAMINO=1  recursos amplios:   población 150, 1000 gens, flags de F1B / F0_casos.
#   CAMINO=2  recursos limitados: población 20, 2 especies, 7500 gens, flags de F1P20.
#
#   TANDA=conf    confirmación del AOS desde 1/11 con semillas que no se usaron para elegirlo, pareada con los casos 1 y 2 ya corridos:
#                 camino 1: semillas 101–120 en runs_cluster/F0_casos_<robot>/<env>/mw_ranklin_e2/   (casos 1 y 2 corridos en xi)
#                 camino 2: semillas 711–720 en runs_cluster/F1P20_<robot>/<env>/mw_ranklin_e2/, y en la misma tanda los casos 1 y 2
#                 (ref_uniforme; ref_optuna20 en péndulo y Hopper; en Walker caso 2 = 1/11) con esas semillas: donde ya existen (mullo)
#                 se saltan, en otra máquina se corren, así la confirmación queda pareada dentro de la máquina (xi no replica a mullo).
#   TANDA=caso3   caso 3 = mezcla aleatoria: las 5 mezclas de data/rates/aleatoria_<k>.txt, cada una fija y con el AOS partiendo
#                 de ella; semillas 101–110 (camino 1) o 701–710 (camino 2); runs_cluster/C3P150_<robot>/... o C3P20_<robot>/...
#                 <env>/alea<k>__{fija,aos}/s<semilla>. Los dos brazos de una mezcla corren siempre en la misma máquina.
#
# Ejecutor: RUN=parallel (mullo: tmux + GNU parallel, JOBS a la vez) o RUN=slurm (xi, ranokau, lascar: PART, MAXCONC, TIME).
#   CAMINO=2 TANDA=caso3 RUN=slurm PART=batch MAXCONC=64 bash scripts_f1_cierre.sh        DRY=1 sólo cuenta y muestra
#   humo:  SMOKE=1 GENS=4 S0=1 S1=1 CAMINO=2 TANDA=caso3 bash scripts_f1_cierre.sh       (carpetas *smoke*, no tocan las reales)
# Relanzar = reanudar (salta las corridas con best_genome.txt; las cortadas siguen desde su punto de control).
# Lectura: python3 analysis/caso3_lectura.py --camino <1|2>    y para conf:
#   camino 1: python3 analysis/f0_curvas.py --prefix F0_casos --a caso1 --b mw_ranklin_e2 --robots idp,hopper,walker   (y --a caso2v2)
#   camino 2: python3 analysis/caso3_lectura.py --camino 2 --conf
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
CAMINO=${CAMINO:?CAMINO=1 o 2}; TANDA=${TANDA:?TANDA=conf o caso3}; RUN=${RUN:-parallel}; DRY=${DRY:-0}; SMOKE=${SMOKE:-0}
ROBOTS=${ROBOTS:-idp hopper walker}; MIXES=${MIXES:-1 2 3 4 5}
BIN=${BIN:-build/neat_snn_F1s}; [ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
eval "$(sed -n '/^arm_flags() {/,/^}/p' scripts_mullo_f1b.sh)"
# AOS=mw (defecto, lo corrido hasta el 1 dic: mw_ranklin_e2, carpetas *__aos) o AOS=ap (versión final de la fase 1, decisión del
# autor del 1 dic, metodología sección 26: ap_ranklin_b08, carpetas *__ap, ap_caso1, ap_caso2v2).
AOS=${AOS:-mw}
case $AOS in
  mw) AOS_FLAGS=$(arm_flags mw_ranklin_e2); AOSN=aos
      [ "$AOS_FLAGS" = "--selector mw --eta 2 --credit rank --lineage 3" ] || { echo "flags de mw_ranklin_e2 cambiaron: $AOS_FLAGS"; exit 1; } ;;
  ap) AOS_FLAGS=$(arm_flags ap_ranklin_b08); AOSN=ap
      [ "$AOS_FLAGS" = "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3" ] || { echo "flags de ap_ranklin_b08 cambiaron: $AOS_FLAGS"; exit 1; } ;;
  *) echo "AOS=mw o ap"; exit 1 ;;
esac
declare -A MD5=([mjidp]=31a0ebb579af2801e73db28374d8cebb [mjhopper_h0]=a8b1383af6d01db2c29f5e8e5fc84b52 [mjwalker_h0]=80885ae8b09bfad59e004342ca61da35)
for r in $ROBOTS; do
  case $r in idp|hopper|walker) ;; *) echo "este lanzador es sólo para idp, hopper y walker (Ant va al final)"; exit 1 ;; esac
  env=$(fenotipo "$r" | awk '{print $2}')
  [ "$(md5sum data/obsnorm/${env}_v2.txt | cut -d' ' -f1)" = "${MD5[$env]}" ] || { echo "calibración v2 de $env distinta de la congelada"; exit 1; }
done
mix() { local f=data/rates/aleatoria_$1.txt; [ -s "$f" ] || { echo "falta $f" >&2; exit 1; }; tr -d ' \n' < "$f"; }

case $CAMINO in
  1) GENS=${GENS:-1000}; base() { echo "$(fenotipo "$1") --test-every 50 --checkpoint-every 50"; }
     case $TANDA in conf) S0=${S0:-101}; S1=${S1:-120}; PFX=F0_casos ;; caso3) S0=${S0:-101}; S1=${S1:-110}; PFX=C3P150 ;;
       casos12) [ "$AOS" = ap ] || { echo "TANDA=casos12 es sólo para AOS=ap"; exit 1; }; S0=${S0:-101}; S1=${S1:-110}; PFX=F0_casos ;; esac ;;
  2) GENS=${GENS:-7500}; te=$((GENS / 20)); [ "$te" -ge 1 ] || te=1
     base() { local fl; fl=$(fenotipo "$1"); echo "${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $te --checkpoint-every $te"; }
     case $TANDA in conf) S0=${S0:-711}; S1=${S1:-720}; PFX=F1P20 ;; caso3) S0=${S0:-701}; S1=${S1:-710}; PFX=C3P20 ;; esac ;;
  *) echo "CAMINO=1 o 2"; exit 1 ;;
esac
[ -n "${PFX:-}" ] || { echo "TANDA=conf, caso3 o casos12 (sólo camino 1)"; exit 1; }
[ "$SMOKE" = 1 ] && PFX=${PFX}smoke
NAME=F1cierre_c${CAMINO}_${TANDA}$([ "$AOS" = ap ] && echo _ap); [ "$SMOKE" = 1 ] && NAME=${NAME}_smoke

mkdir -p logs runs_cluster
ts=$(date +%Y%m%d_%H%M%S); tasks=logs/tasks_${NAME}_$ts.txt
emit() {  # emit <robot> <carpeta-brazo> <semilla> <flags del brazo>
  local env d; env=$(fenotipo "$1" | awk '{print $2}'); d=runs_cluster/${PFX}_$1/$env/$2/s$3
  [ -f "$d/best_genome.txt" ] && return 0
  echo "$BIN $(base "$1") $4 --seed $3 --gens $GENS --threads 2 --out $d --quiet" | tr -s ' '
}
for seed in $(seq "$S0" "$S1"); do                      # semilla por fuera: todo avanza parejo
  for r in $ROBOTS; do
    if [ "$TANDA" = casos12 ]; then          # AP desde los casos 1 y 2 del camino 1, pareado con F0_casos (caso1, caso2v2) en xi
      f=data/rates/${r}_optuna2.txt; [ -s "$f" ] || { echo "falta $f (Optuna v2 del camino 1; está en xi)" >&2; exit 1; }
      emit "$r" ap_caso1 "$seed" "$AOS_FLAGS --probs $UNI"
      emit "$r" ap_caso2v2 "$seed" "$AOS_FLAGS --probs $(tr -d ' \n' < "$f")"
    elif [ "$TANDA" = conf ]; then
      if [ "$CAMINO" = 2 ]; then             # casos 1 y 2 en las mismas semillas y máquina (en mullo ya existen y se saltan)
        emit "$r" ref_uniforme "$seed" "--selector static --probs $UNI"
        case $r in idp|hopper) emit "$r" ref_optuna20 "$seed" "--selector static --probs $(tr -d ' \n' < data/rates/${r}_optuna20$([ "$r" = idp ] && echo _r3).txt)" ;; esac
      fi
      emit "$r" mw_ranklin_e2 "$seed" "$AOS_FLAGS --probs $UNI"
    else for k in $MIXES; do
      emit "$r" "alea${k}__fija" "$seed" "--selector static --probs $(mix "$k")"
      emit "$r" "alea${k}__$AOSN"  "$seed" "$AOS_FLAGS --probs $(mix "$k")"
    done; fi
  done
done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') $NAME: $n corridas (camino $CAMINO, $TANDA, $ROBOTS, semillas $S0–$S1, $GENS gens, 2 hebras, $RUN)"
if [ "$DRY" = 2 ]; then cat "$tasks"; rm -f "$tasks"; exit 0; fi   # DRY=2: comandos completos (validación)
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1p;$p' "$tasks" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$tasks"; exit 0; fi

if [ "$RUN" = slurm ]; then
  PART=${PART:-batch}; MAXCONC=${MAXCONC:-64}; TIME=${TIME:-72:00:00}
  jid=$(sbatch --parsable --job-name="$NAME" --array=0-$((n - 1))%"$MAXCONC" --cpus-per-task=2 --mem-per-cpu=1G --time="$TIME" \
        --partition="$PART" --output="logs/${NAME}_%A_%a.out" --export=ALL,TASKS="$tasks",ROOT="$ROOT" scripts_slurm_job.sh)
  where="SLURM $jid ($PART, $MAXCONC a la vez)"
else
  JOBS=${JOBS:-100}; echo "$JOBS" > logs/jobs_$NAME
  tmux new-session -d -s "$NAME" "cd $ROOT && nohup parallel -j logs/jobs_$NAME --joblog logs/joblog_${NAME}_$ts.txt < $tasks > logs/${NAME}.out 2>&1"
  where="tmux $NAME ($JOBS a la vez; concurrencia en caliente: logs/jobs_$NAME)"
fi
[ "$SMOKE" = 1 ] || echo "fecha=$(date '+%F %T') paso=$NAME maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) camino=$CAMINO tanda=$TANDA aos=$AOS gens=$GENS semillas=$S0-$S1 robots=\"$ROBOTS\" mezclas_md5=$(cat data/rates/aleatoria_*.txt | md5sum | cut -c1-8) corridas=$n" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado: $where. Avance: ls runs_cluster/${PFX}_*/*/*/s*/best_genome.txt | wc -l"
