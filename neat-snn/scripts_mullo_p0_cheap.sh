#!/bin/bash
# Grilla P0 en mullo para un robot barato (tmux + GNU parallel): mismas corridas, flags y carpetas que
# `scripts_xi_p0.sh round cheap`, restringidas a un robot y un rango de semillas. Binario build/neat_snn_P0 de mullo
# (código 608fa1e) y calibración v1 del repo. Desviación D3 en docs/metodologia-fenotipo.md §11.
#   bash scripts_mullo_p0_cheap.sh walker 16 20      # 750 corridas: 3 codificadores × 5 lectores × 10 ganancias × 5 semillas
#   ENCS="poisson population" TAG=_pp bash scripts_mullo_p0_cheap.sh walker 11 15   # 500 corridas (desviación D4)
#   JOBS=120 (corridas a la vez, 2 hebras c/u)  DRY=1 (sólo cuenta)
# Relanzar = reanudar (salta las que tienen best_genome.txt; las interrumpidas siguen desde su punto de control).
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
ROBOT=${1:?robot: idp | hopper | walker}; S0=${2:?semilla inicial}; S1=${3:?semilla final}
JOBS=${JOBS:-120}; DRY=${DRY:-0}
ENCS=${ENCS:-"current poisson population"}   # subconjunto de codificadores
TAG=${TAG:-}                                 # sufijo de la sesión tmux (para una segunda tanda del mismo robot)
GENS=150; GAINS="5 7 10 14 20 28 40 57 80 113"
C="--max-hidden 512 --episodes 4 --reseed --test-episodes 100 --test-every 50 --pop 150 --checkpoint-every 50"
FROZEN=build/neat_snn_P0
case $ROBOT in
  idp)    ENVN=mjidp;       FENV="--obs-norm data/obsnorm/mjidp.txt --window 50 --max-spikes 10";      MD5=b76367f266b2d70fdcb3d14c61131156 ;;
  hopper) ENVN=mjhopper_h0; FENV="--obs-norm data/obsnorm/mjhopper_h0.txt --window 8 --max-spikes 2";  MD5=61af0c23cb4c38068f425fed662736de ;;
  walker) ENVN=mjwalker_h0; FENV="--obs-norm data/obsnorm/mjwalker_h0.txt --window 8 --max-spikes 2";  MD5=341529977cbded238d53bdf89f5709ea ;;
  *) echo "robot desconocido: $ROBOT" >&2; exit 1 ;;
esac
DECS="count:--decode|count trace20:--decode|trace|--decode-tau|20 trace50:--decode|trace|--decode-tau|50 membrane:--decode|membrane latency:--decode|latency"
enc_flags() { case $1 in current) echo "--encoder current" ;; poisson) echo "--encoder poisson" ;; population) echo "--encoder population --pop-n 5" ;; *) exit 1 ;; esac; }
[ -x "$FROZEN" ] || { echo "falta $FROZEN"; exit 1; }
[ "$(md5sum data/obsnorm/$ENVN.txt | cut -d' ' -f1)" = "$MD5" ] || { echo "la calibración de $ENVN no es la de la procedencia de xi (md5 distinto)"; exit 1; }
mkdir -p logs runs_cluster
tasks=logs/tasks_P0_mullo_${ROBOT}${TAG}_s${S0}-${S1}_$(date +%Y%m%d_%H%M%S).txt
for seed in $(seq "$S0" "$S1"); do          # semilla por fuera, como en xi
  for enc in $ENCS; do
    for dec in $DECS; do
      name=${dec%%:*}; fl=${dec#*:}; fl=${fl//|/ }
      for g in $GAINS; do
        d=runs_cluster/P0_${ROBOT}_${enc}_${name}_g${g}/$ENVN/static/s$seed
        [ -f "$d/best_genome.txt" ] && continue
        echo "$FROZEN --env $ENVN $C $FENV --i-max $g $(enc_flags "$enc") $fl --selector static --seed $seed --gens $GENS --threads 2 --out $d --quiet"
      done
    done
  done
done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') P0 mullo $ROBOT semillas $S0–$S1: $n corridas, $JOBS a la vez × 2 hebras"
sed -n 1p "$tasks"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then rm -f "$tasks"; exit 0; fi
sess=P0_${ROBOT}_mullo$TAG
tmux has-session -t "$sess" 2>/dev/null && { echo "ya existe la sesión tmux $sess (tmux kill-session -t $sess para relanzar)"; exit 1; }
echo "$JOBS" > logs/jobs_$sess          # GNU parallel relee este archivo: editarlo cambia la concurrencia en caliente
tmux new-session -d -s "$sess" "cd $ROOT && parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$(date +%Y%m%d_%H%M%S).txt < $tasks > logs/${sess}.out 2>&1"
{ echo "fecha=$(date '+%F %T')"; echo "maquina=$(hostname)"; echo "grupo=$ROBOT semillas=$S0-$S1 codificadores=$ENCS"; echo "codigo_del_binario=608fa1e";
  echo "binario_md5=$(md5sum "$FROZEN" | cut -d' ' -f1)"; echo "obsnorm_${ENVN}_md5=$MD5"; echo "flags=$C $FENV"; } >> runs_cluster/P0_PROVENANCE_mullo.txt
echo "lanzado en tmux '$sess'. Avance: ls runs_cluster/P0_${ROBOT}_*/$ENVN/static/s{$S0..$S1}/best_genome.txt 2>/dev/null | wc -l"
