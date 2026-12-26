#!/bin/bash
# LANZADOR DEL CICLO DE INVESTIGACIÓN (docs/notes/autoresearch-aos.md). Una prueba = un archivo data/ciclo/<prueba>.txt, escrito antes de lanzar:
#   # robots: hopper walker          # semillas: 701-710          # gens: 7500          # te: 375 (opcional, sonda y punto de control)
#   # desde: runs_cluster/SONDA_{robot}/{env}/uniforme/s{s}@1875   (opcional: ramas desde ese punto de control; agrega --adopt)
#   # reeval: 10   (opcional: al final elige campeón entre los 10 mejores de la última población y el histórico con 30 episodios nuevos; medida secundaria)
#   brazo | opciones del programa        (@uniforme, @optuna, @optuna2, @alea1..5 o @m001..m100 se reemplazan por sus 11 tasas; @optuna2 es la de recursos amplios)
#   brazo | [robots] opciones            (opcional: sólo para esos robots, p. ej. «| [hopper] --selector ...»)
#   brazo | {s+1015} opciones            (opcional: ese brazo usa la semilla de la cabecera más 1015; sirve para dar semillas propias a cada mezcla)
#   brazo | {h=6} opciones               (opcional: ese brazo usa 6 hebras en vez de 2; el resultado no cambia. Para los que inflan la red y retrasan la lectura)
#   brazo | {de=m092} opciones           (opcional: en «# desde:», {de} se reemplaza por m092; sirve para que cada brazo parta de las poblaciones de otra mezcla)
#   brazo | {sde=802} opciones           (opcional: en «# desde:», {s} se reemplaza por 802 y no por la semilla del brazo; sirve para seguir varias veces la misma población con otro azar)
#   # binario: build/neat_snn_R3       (opcional; si no, R1. El AOS con estado que aprende solo, --selector forma, necesita R3)
#   # ocultas: 128                     (opcional: tope de neuronas ocultas distinto del de siempre, 512; sólo para corridas de entrenamiento)
#   # camino: amplios                    (opcional: población 150 y 10 especies, como la fase 1 con recursos amplios; usar gens 1000 y te 50)
# Sin esa línea: recursos limitados (población 20, 2 especies). Fenotipo congelado, 2 hebras por corrida. La semilla va por fuera: los brazos avanzan parejo.
#   RUN=parallel JOBS=20 bash scripts_ciclo.sh data/ciclo/<prueba>.txt     (mullo, tmux AR_<prueba>)
#   RUN=cola PRIO=20 bash scripts_ciclo.sh data/ciclo/<prueba>.txt        (mullo: la agrega a logs/cola/, scripts_mullo_cola.py la corre bajo el tope)
#            ESPERA="<patrón> <n>" la deja esperando a que existan n archivos con ese patrón (p. ej. las poblaciones de las que parte)
#   RUN=slurm PART=batch MAXCONC=40 bash scripts_ciclo.sh ...              (xi; NICE=5000 la deja detrás de lo demás)          DRY=1 cuenta y muestra     SMOKE=1 RUN=local prueba corta
# Carpetas: runs_cluster/AR_<prueba>_<robot>/<env>/<brazo>/s<semilla>. Relanzar = reanudar. Avance: ls runs_cluster/AR_<prueba>_*/*/*/s*/best_genome.txt | wc -l
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh; [ ! -f fenotipo_suite.sh ] || source fenotipo_suite.sh   # la suite agrega cinco tareas (sección 50); las cuatro de la tesis no cambian
P=${1:?archivo de la prueba}; NOM=$(basename "$P" .txt)
cab() { sed -n "s/^# *$1: *//p" "$P" | head -1 | sed 's/ *(.*//'; }
BIN=${BIN:-$(cab binario)}; BIN=${BIN:-build/neat_snn_R1}; case $BIN in *_R[1-4]) [ ! -x build/neat_snn_R5 ] || BIN=build/neat_snn_R5 ;; esac   # R5 = los anteriores bit a bit, con el motor rápido (metodología, sección 41); R6 = R5 más el modo «mantiene»
case $BIN in *_R[1-9]|*_R1[0-2]) [ ! -x build/neat_snn_R13 ] || BIN=build/neat_snn_R13 ;; esac   # R13 = todos los anteriores bit a bit; agregar conexión ya no se vuelve lento con la red grande (sección 41.1)
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
ROBOTS=${ROBOTS:-$(cab robots)}; SEM=$(cab semillas); S0=${S0:-${SEM%-*}}; S1=${S1:-${SEM#*-}}; GENS=${GENS:-$(cab gens)}; TE=${TE:-$(cab te)}; TE=${TE:-375}; DESDE=$(cab desde); REE=$(cab reeval); CAM=$(cab camino); OCU=$(cab ocultas); RUN=${RUN:-parallel}; PFX=AR
[ "${SMOKE:-0}" = 1 ] && { GENS=8; TE=4; S1=$S0; PFX=ARsmoke; [ -z "$DESDE" ] || GENS=$(( ${DESDE##*@} + 8 )); }
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
mix() { case $2 in uniforme) echo "$UNI" ;; optuna) case $1 in idp) f=data/rates/idp_optuna20_r3.txt ;; *) f=data/rates/$1_optuna20.txt ;; esac; tr -d ' \n' < "$f" ;;
        optuna2) tr -d ' \n' < "data/rates/$1_optuna2.txt" ;;     # la de recursos amplios
        alea[1-5]) tr -d ' \n' < "data/rates/aleatoria_${2#alea}.txt" ;; m[0-9]*) awk -v n="$2" '$1==n{print $2}' data/rates/azar100.txt ;; *) return 1 ;; esac; }
mkdir -p logs runs_cluster; ts=$(date +%Y%m%d_%H%M%S); T=logs/tasks_${PFX}_${NOM}_$ts.txt; : > "$T"
case ${CAM:-limitados} in limitados) POB="--target-species 2" ;; amplios) POB="" ;; *) echo "camino desconocido: $CAM"; exit 1 ;; esac
for s0 in $(seq "$S0" "$S1"); do for r in $ROBOTS; do fl=$(fenotipo "$r"); e=$(echo "$fl" | awk '{print $2}'); [ -z "$POB" ] || fl=${fl/--pop 150/--pop 20}; [ -z "$OCU" ] || fl=${fl/--max-hidden 512/--max-hidden $OCU}
  while IFS='|' read -r b o; do b=$(echo "$b" | tr -d ' '); [ -n "$b" ] || continue; s=$s0
    if [[ $o =~ ^\ *\[([^]]*)\](.*)$ ]]; then o=${BASH_REMATCH[2]}; [[ " ${BASH_REMATCH[1]} " == *" $r "* ]] || continue; fi
    if [[ $o =~ \{s\+([0-9]+)\} ]]; then s=$((s0 + BASH_REMATCH[1])); o=${o/"${BASH_REMATCH[0]}"/}; fi
    h=2; if [[ $o =~ \{h=([0-9]+)\} ]]; then h=${BASH_REMATCH[1]}; o=${o/"${BASH_REMATCH[0]}"/}; fi
    de=""; if [[ $o =~ \{de=([a-z0-9_]+)\} ]]; then de=${BASH_REMATCH[1]}; o=${o/"${BASH_REMATCH[0]}"/}; fi
    sde=$s; if [[ $o =~ \{sde=([0-9]+)\} ]]; then sde=${BASH_REMATCH[1]}; o=${o/"${BASH_REMATCH[0]}"/}; fi
    for m in $(echo "$o" | grep -oE '@[a-z0-9]+' | sort -u); do v=$(mix "$r" "${m#@}") && [ -n "$v" ] || { echo "mezcla desconocida $m en $b" >&2; exit 1; }; o=${o//$m/$v}; done
    d=runs_cluster/${PFX}_${NOM}_$r/$e/$b/s$s; [ -s "$d/generalization${REE:+_reeval}.txt" ] && continue      # terminada = con su examen hecho (el campeón se escribe antes)
    c="$BIN $fl ${POB:+$POB }--crossover 0.75 --test-every $TE --checkpoint-every $TE ${REE:+--reeval-top $REE --reeval-episodes 30 }$o --seed $s --threads $h --gens $GENS --out $d --quiet"
    if [ -n "$DESDE" ]; then
      a=${DESDE%@*}; g=${DESDE##*@}; a=${a//\{robot\}/$r}; a=${a//\{env\}/$e}; a=${a//\{s\}/$sde}; a=${a//\{de\}/$de}; k=$(printf '%s/ckpt/gen_%05d.txt' "$a" "$g")
      [ -f "$k" ] || [ -n "${ESPERA:-}" ] || [ "${DRY:-0}" = 1 ] || { echo "falta $k" >&2; exit 1; }
      echo "{ [ -f $d/checkpoint.txt ] || { mkdir -p $d && cp $a/gen.csv $a/ops.csv $a/lineage.csv $a/test.csv $d/ && cp $k $d/checkpoint.tmp && mv $d/checkpoint.tmp $d/checkpoint.txt; }; } && $c --adopt" >> "$T"
    else echo "$c" >> "$T"; fi
  done < <(grep -vE '^ *(#|$)' "$P")
done; done
n=$(wc -l < "$T"); echo "$(date '+%F %T') $NOM: $n corridas ($ROBOTS; semillas $S0-$S1; hasta la generación $GENS; $RUN)"
if [ "${DRY:-0}" = 1 ] || [ "$n" = 0 ]; then sed -n '1p;$p' "$T" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$T"; exit 0; fi
if [ "$RUN" = local ]; then bash "$T"; echo "local: terminado"; exit 0; fi
echo "fecha=$(date '+%F %T') prueba=$NOM maquina=$(hostname) binario=$BIN md5=$(md5sum "$BIN" | cut -d' ' -f1) archivo_md5=$(md5sum "$P" | cut -d' ' -f1) semillas=$S0-$S1 gens=$GENS robots=\"$ROBOTS\" corridas=$n" >> runs_cluster/AR_PROVENANCE.txt
if [ "$RUN" = cola ]; then
  mkdir -p logs/cola; q=logs/cola/${PRIO:-50}_$NOM.txt; [ ! -e "$q" ] || { echo "$q ya existe: usar otro nombre o borrarlo a mano"; exit 1; }
  { [ -z "${ESPERA:-}" ] || echo "# espera: $ESPERA"; cat "$T"; } > "$q.tmp" && mv "$q.tmp" "$q" && rm -f "$T"; echo "en la cola: $q"; exit 0
fi
if [ "$RUN" = slurm ]; then
  jid=$(sbatch --parsable --job-name="AR_$NOM" --array=0-$((n - 1))%"${MAXCONC:-40}" --cpus-per-task="$(grep -oE -- '--threads [0-9]+' "$T" | awk '{print $2}' | sort -n | tail -n 1)" --mem-per-cpu=1G --time="${TIME:-72:00:00}" --partition="${PART:-batch}" ${NICE:+--nice=$NICE} \
        --output="logs/AR_${NOM}_%A_%a.out" --export=ALL,TASKS="$T",ROOT="$ROOT" scripts_slurm_job.sh); echo "SLURM $jid (${PART:-batch}, ${MAXCONC:-40} a la vez)"
else
  J=logs/jobs_AR_$NOM; echo "${JOBS:-20}" > "$J"
  tmux new-session -d -s "AR_$NOM" "cd $ROOT && parallel -j $J --joblog logs/joblog_AR_${NOM}_$ts.txt < $T > logs/AR_$NOM.out 2>&1"; echo "tmux AR_$NOM (concurrencia en caliente: $J)"
fi
