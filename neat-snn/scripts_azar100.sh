#!/bin/bash
# 100 MEZCLAS AL AZAR (pedido del profesor, 22 dic 2026; regla en docs/metodologia-aos.md sección 34, escrita antes de lanzar).
# Recursos limitados (población 20, 2 especies). Cada mezcla de data/rates/azar100.txt corre FIJA; en las mismas semillas y máquina
# corren también la uniforme (1/11) y la de Optuna, para ubicarlas dentro de la distribución.
#
#   ETAPA=filtro   primera vuelta: todas las mezclas con 2 semillas (801-802) hasta la generación 3750 (media corrida). Descontado el
#                  ruido de semilla, el orden de las mezclas a media corrida es casi el final (correlación 0.95 a 1.0, 22 dic 2026).
#   ETAPA=segunda  segunda vuelta: 4 semillas más (S0=803 S1=806) sólo para las 25 mezclas de menor examen medio, LISTA="m003 m017 ...".
#                  Se eligen las 10 de menor media con esas 6 semillas. Con LISTA=uniforme S0=803 S1=840 mide la referencia con 40.
#                  Ninguna corrida del filtro se usa en la comparación con los AOS: las 10 elegidas se repiten con semillas nuevas.
#   ETAPA=entera   alarga hasta 7500 las corridas ya hechas de LISTA (o de todas) desde su punto de control; antes copia el campeón,
#                  el examen y el punto de control de g3750 como *_g3750.txt.
#
#   ROBOTS="hopper walker" S0=801 S1=802 RUN=slurm PART=batch MAXCONC=70 bash scripts_azar100.sh     (xi)
#   ROBOTS=walker RUN=parallel JOBS=125 bash scripts_azar100.sh                                      (mullo: tmux + GNU parallel)
#   ROBOTS=walker RUN=cola PRIO=14za bash scripts_azar100.sh    (mullo: a la cola, bajo el tope de hebras; las dos vueltas solas: scripts_azar100_cola.sh)
#   HEB=5 da 5 hebras a cada corrida (el resultado no cambia; con 4 va 1.8 veces más rápido que con 2 y con 6, 2.5)
#   DRY=1 cuenta y muestra          SMOKE=1 RUN=local prueba corta (4 gens, 2 mezclas, 1 semilla) en serie
# Carpetas: runs_cluster/AZ100_<robot>/<env>/<mezcla>/s<semilla>. Relanzar = reanudar. Todo un robot en UNA sola máquina.
# Avance: ls runs_cluster/AZ100_*/*/*/s*/best_genome.txt | wc -l
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
BIN=${BIN:-build/neat_snn_F1s}; [ ! -x build/neat_snn_R5 ] || BIN=build/neat_snn_R5; [ ! -x build/neat_snn_R13 ] || BIN=build/neat_snn_R13   # R5 = los anteriores bit a bit, con el motor rápido (metodología, sección 41)
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
ROBOTS=${ROBOTS:-hopper walker}; ETAPA=${ETAPA:-filtro}; RUN=${RUN:-slurm}; DRY=${DRY:-0}; SMOKE=${SMOKE:-0}
S0=${S0:-801}; S1=${S1:-802}; MED=${MED:-3750}; FULL=${FULL:-7500}; TE=375; PFX=AZ100; LISTA=${LISTA:-}
F=data/rates/azar100.txt; MD5_AZ=5bc26a5bf8fc86a4182361b9c1372c3e
[ "$(md5sum $F | cut -d' ' -f1)" = "$MD5_AZ" ] || { echo "$F no es el sorteo original"; exit 1; }
[ "$SMOKE" = 1 ] && { MED=4; FULL=8; TE=2; PFX=AZ100smoke; S1=$S0; LISTA=${LISTA:-m001 m002}; }
declare -A MD5=([mjidp]=31a0ebb579af2801e73db28374d8cebb [mjhopper_h0]=a8b1383af6d01db2c29f5e8e5fc84b52 [mjwalker_h0]=80885ae8b09bfad59e004342ca61da35)
envof() { fenotipo "$1" | awk '{print $2}'; }
for r in $ROBOTS; do e=$(envof "$r"); [ "$(md5sum data/obsnorm/${e}_v2.txt | cut -d' ' -f1)" = "${MD5[$e]:-x}" ] || { echo "calibración v2 de $r distinta de la congelada"; exit 1; }; done
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
mix() { case $2 in uniforme) echo "$UNI" ;; optuna) case $1 in idp) f=data/rates/idp_optuna20_r3.txt ;; *) f=data/rates/$1_optuna20.txt ;; esac; tr -d ' \n' < $f ;;
        *) awk -v n="$2" '$1==n{print $2}' $F ;; esac; }
flags() { local fl; fl=$(fenotipo "$1"); echo "${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $TE --checkpoint-every $TE --keep-checkpoints --selector static"; }
todas="uniforme optuna $(cut -d' ' -f1 $F | tr '\n' ' ')"
case $ETAPA in filtro|entera) M=${LISTA:-$todas} ;; segunda) M=${LISTA:?ETAPA=segunda pide LISTA} ;; *) echo "ETAPA=filtro, segunda o entera"; exit 1 ;; esac
NAME=${PFX}_$ETAPA; mkdir -p logs runs_cluster; ts=$(date +%Y%m%d_%H%M%S); T=logs/tasks_${NAME}_$ts.txt
for s in $(seq "$S0" "$S1"); do for r in $ROBOTS; do for m in $M; do       # semilla por fuera: todas las mezclas avanzan parejo
  [ "$r" = walker ] && [ "$m" = optuna ] && continue                       # en Walker2d Optuna eligió la uniforme
  p=$(mix "$r" "$m"); [ -n "$p" ] || { echo "mezcla desconocida: $m" >&2; exit 1; }
  d=runs_cluster/${PFX}_$r/$(envof "$r")/$m/s$s; c="$BIN $(flags "$r") --probs $p --seed $s --threads ${HEB:-2} --out $d --quiet"
  if [ "$ETAPA" = entera ]; then
    [ -f "$d/best_genome.txt" ] || { [ -f "$d/best_genome_g$MED.txt" ] || { echo "falta la media corrida de $d" >&2; exit 1; }; }
    [ -f "$d/.entera" ] && continue
    echo "{ [ -f $d/best_genome_g$MED.txt ] || { cp $d/checkpoint.txt $d/checkpoint_g$MED.txt && cp $d/generalization.txt $d/generalization_g$MED.txt && mv $d/best_genome.txt $d/best_genome_g$MED.txt; }; } && $c --gens $FULL && touch $d/.entera"
  else [ -f "$d/best_genome.txt" ] || [ -f "$d/best_genome_g$MED.txt" ] && continue; echo "$c --gens $MED"; fi
done; done; done > "$T"
n=$(wc -l < "$T"); echo "$(date '+%F %T') $NAME: $n corridas ($ROBOTS; semillas $S0-$S1; $(echo $M | wc -w) mezclas; $RUN)"
if [ "$DRY" = 1 ] || [ "$n" = 0 ]; then sed -n '1p;$p' "$T" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$T"; exit 0; fi
if [ "$RUN" = local ]; then bash "$T"; echo "local: terminado"; exit 0; fi
echo "fecha=$(date '+%F %T') paso=$NAME maquina=$(hostname) commit=$(git rev-parse HEAD) binario=$BIN binario_md5=$(md5sum $BIN | cut -d' ' -f1) mezclas_md5=$MD5_AZ semillas=$S0-$S1 robots=\"$ROBOTS\" corridas=$n" >> runs_cluster/AZ100_PROVENANCE.txt
if [ "$RUN" = cola ]; then
  mkdir -p logs/cola; q=logs/cola/${PRIO:?RUN=cola pide PRIO}_${NAME}_$(echo $ROBOTS | tr ' ' '_').txt; [ ! -e "$q" ] || { echo "$q ya existe: usar otra PRIO"; exit 1; }
  cp "$T" "$q.tmp" && mv "$q.tmp" "$q" && rm -f "$T"; echo "en la cola: $q"; exit 0
fi
if [ "$RUN" = slurm ]; then
  jid=$(sbatch --parsable --job-name="$NAME" --array=0-$((n - 1))%"${MAXCONC:-64}" --cpus-per-task=2 --mem-per-cpu=1G --time="${TIME:-72:00:00}" \
        --partition="${PART:-batch}" --output="logs/${NAME}_%A_%a.out" --export=ALL,TASKS="$T",ROOT="$ROOT" scripts_slurm_job.sh); echo "SLURM $jid (${PART:-batch}, ${MAXCONC:-64} a la vez)"
else
  J=logs/jobs_$NAME; echo "${JOBS:-100}" > $J; N=${NAME}_$(echo $ROBOTS | tr ' ' '_')
  tmux new-session -d -s "$N" "cd $ROOT && nohup parallel -j $J --joblog logs/joblog_${N}_$ts.txt < $T > logs/$N.out 2>&1"; echo "tmux $N (concurrencia en caliente: $J)"
fi
