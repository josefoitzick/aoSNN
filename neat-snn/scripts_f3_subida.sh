#!/bin/bash
# FASE 2, seccion 28 de docs/metodologia-aos.md: SUBIDA. El robot evoluciona en plano con el caso 2 (poblacion 20) y en la
# generacion 3750 el piso se inclina (entorno <env>_sl<k>, k = decimas de grado; gravedad girada, ver include/neat/slope.hpp).
#   TANDA=caida   bash scripts_f3_subida.sh   caida inmediata: campeones de g3750 (semillas 711-740) evaluados en cada pendiente -> results/f3_caida.csv
#   TANDA=piloto  bash scripts_f3_subida.sh   piloto de recuperacion: continuar desde g3750 (cont) y partir de cero en subida (cero), semillas 736-740
#   TANDA=espacio ANG="idp:K hopper:K walker:K" bash scripts_f3_subida.sh   prueba de espacio: desde g3750 en subida, 29 mezclas, semillas 711-720
#   DRY=1 cuenta; JOBS = corridas a la vez (2 hebras cada una); relanzar = reanudar.
# Bases: runs_cluster/F2R_<robot>/<env>/p50_base/s<semilla> (caso 2 hasta g3750, de scripts_f2_ramas.sh). Binario congelado neat_snn_F3
# (sin sufijo _sl bit a bit igual a F2e). Carpetas runs_cluster/F3_<robot>/<env>_sl<k>/<brazo>/s<semilla>.
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
BIN=${BIN:-build/neat_snn_F3}; GENS=7500; MID=3750; TE=375; ROBOTS=${ROBOTS:-idp hopper walker}; JOBS=${JOBS:-90}; TANDA=${TANDA:-piloto}
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
envof() { fenotipo "$1" | awk '{print $2}'; }
flags() { local fl; fl=$(fenotipo "$1"); fl="${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $TE --checkpoint-every $TE --keep-checkpoints --reeval-top 10 --selector static"
  local e; e=$(envof "$1"); [ "$2" = 0 ] || fl=${fl/--env $e /--env ${e}_sl$2 }; echo "$fl"; }   # la calibracion de --obs-norm sigue siendo la del entorno plano
mix() { awk -v n="$2" '$1==n{print $2}' data/rates/ramas_$1.txt; }
cont_task() {   # robot angulo mezcla semilla brazo : continua la base de g3750 en subida con esa mezcla
  local r=$1 k=$2 m=$3 s=$4 arm=$5 e; e=$(envof $r); local b=runs_cluster/F2R_$r/$e/p50_base/s$s d=runs_cluster/F3_$r/${e}_sl$k/$arm/s$s
  [ -f "$d/best_genome.txt" ] && return 0; [ -f "$b/checkpoint.txt" ] || { echo "falta la base $b" >&2; return 0; }
  echo "{ [ -d $d ] || { mkdir -p $(dirname $d) && cp -r $b $d.tmp && mv $d.tmp $d; }; } && $BIN $(flags $r $k) --probs $(mix $r $m) --seed $s --gens $GENS --threads 2 --out $d --quiet"; }
tasks() {
  case $TANDA in
    piloto) for s in $(seq 736 740); do for r in $ROBOTS; do for k in ${ANGS:-30 50 80}; do
        cont_task $r $k igual $s cont
        d=runs_cluster/F3_$r/$(envof $r)_sl$k/cero/s$s; [ -f "$d/best_genome.txt" ] || echo "$BIN $(flags $r $k) --probs $(mix $r igual) --seed $s --gens $MID --threads 2 --out $d --quiet"
      done; done; done ;;
    espacio) for s in $(seq ${S0:-711} ${S1:-720}); do for ra in ${ANG:?ANG=\"idp:K hopper:K walker:K\"}; do r=${ra%%:*}; k=${ra##*:}
        for m in $(awk '{print $1}' data/rates/ramas_$r.txt); do cont_task $r $k $m $s m_$m; done
        cont_task $r 0 igual $s plano   # referencia: seguir en plano (lleva sufijo _sl0 en la carpeta; entorno sin cambio)
        d=runs_cluster/F3_$r/$(envof $r)_sl$k/cero/s$s; [ -f "$d/best_genome.txt" ] || echo "$BIN $(flags $r $k) --probs $(mix $r igual) --seed $s --gens $MID --threads 2 --out $d --quiet"
      done; done ;;
    *) echo "TANDA desconocida: $TANDA" >&2; exit 1 ;;
  esac; }
if [ "$TANDA" = caida ]; then   # sin evolucion: 50 episodios nuevos por campeon y pendiente
  out=results/f3_caida.csv; echo "robot,semilla,angulo,media" > $out.tmp
  for r in $ROBOTS; do e=$(envof $r); for s in $(seq 711 740); do g=runs_cluster/F2R_$r/$e/base/s$s/best_genome.txt; [ -f $g ] || continue
    for k in ${ANGS:-0 5 10 15 20 25 30 40 50 80}; do echo "echo $r,$s,$k,\$($BIN $(flags $r $k) --eval-genome $g --eval-episodes 50 --threads 2 2>&1 | grep -o 'media [0-9.-]*' | cut -d' ' -f2)"; done; done; done > logs/tasks_F3_caida.txt
  [ "${DRY:-0}" = 1 ] && { wc -l < logs/tasks_F3_caida.txt; exit 0; }
  parallel -j $JOBS < logs/tasks_F3_caida.txt >> $out.tmp; mv $out.tmp $out; echo "escrito $out ($(wc -l < $out) lineas)"; exit 0
fi
name=F3_$TANDA; f=logs/tasks_${name}_$(date +%Y%m%d_%H%M%S).txt; tasks > "$f"; n=$(wc -l < "$f")
echo "$(date '+%F %T') $name: $n corridas ($ROBOTS; 2 hebras; $JOBS a la vez)"; [ "${DRY:-0}" = 1 ] && { head -n 2 "$f"; exit 0; }; [ "$n" -eq 0 ] && exit 0
mkdir -p logs runs_cluster; echo "$JOBS" > logs/jobs_$name
echo "fecha=$(date '+%F %T') paso=$name maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) robots=\"$ROBOTS\" tareas=$f" >> runs_cluster/F3_PROVENANCE.txt
tmux new-session -d -s $name "cd $ROOT && parallel -j logs/jobs_$name --joblog logs/joblog_${name}_$(date +%Y%m%d_%H%M%S).txt < $f > logs/$name.out 2>&1"
echo "lanzado: tmux $name (concurrencia en caliente: logs/jobs_$name)"
