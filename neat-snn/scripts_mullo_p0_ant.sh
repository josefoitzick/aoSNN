#!/bin/bash
# Grilla P0, ronda B de Ant en mullo (sin colas: tmux + GNU parallel). Mismas corridas, flags y carpetas que
# `scripts_xi_p0.sh round ant 11 20` / `round antconf 1 10`, con el binario compilado en mullo desde el commit de la
# procedencia de xi (build/neat_snn_P0) y la calibración v1 traída de xi (data/obsnorm/mjant_h0.txt).
# Desviación del preregistro anotada en docs/metodologia-fenotipo.md: semillas 1–10 de Ant en xi, 11–20 en mullo
# (máquina = bloque, balanceado entre celdas) y ronda B de Ant sin aplicar antes la regla E2.
#   bash scripts_mullo_p0_ant.sh ant 11 20        # 500 corridas, current × 5 lectores × 10 ganancias
#   bash scripts_mullo_p0_ant.sh antconf 1 10     # 60 corridas, poisson/population × count × ganancias 7 10 14
#   JOBS=75 (corridas a la vez, 4 hebras c/u)  DRY=1 (sólo cuenta)  OBSNORM_MD5=<md5 de xi> (verifica la calibración)
# Relanzar = reanudar (salta las que tienen best_genome.txt; las interrumpidas siguen desde su punto de control).
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
GRP=${1:-ant}; S0=${2:-11}; S1=${3:-20}
JOBS=${JOBS:-75}; DRY=${DRY:-0}
GENS=150
C="--max-hidden 512 --episodes 4 --reseed --test-episodes 100 --test-every 50 --pop 150 --checkpoint-every 50"
FENV="--obs-norm data/obsnorm/mjant_h0.txt --window 50 --max-spikes 10"
FROZEN=build/neat_snn_P0
DECS="count:--decode|count trace20:--decode|trace|--decode-tau|20 trace50:--decode|trace|--decode-tau|50 membrane:--decode|membrane latency:--decode|latency"
enc_flags() { case $1 in current) echo "--encoder current" ;; poisson) echo "--encoder poisson" ;; population) echo "--encoder population --pop-n 5" ;; *) exit 1 ;; esac; }

[ -x "$FROZEN" ] || { echo "falta $FROZEN (compilar el commit de la procedencia de xi)"; exit 1; }
[ -f data/obsnorm/mjant_h0.txt ] || { echo "falta data/obsnorm/mjant_h0.txt"; exit 1; }
if [ -n "${OBSNORM_MD5:-}" ]; then
  [ "$(md5sum data/obsnorm/mjant_h0.txt | cut -d' ' -f1)" = "$OBSNORM_MD5" ] || { echo "la calibración de Ant no es la de xi (md5 distinto)"; exit 1; }
fi
mkdir -p logs runs_cluster
tasks=logs/tasks_P0_mullo_${GRP}_s${S0}-${S1}_$(date +%Y%m%d_%H%M%S).txt
gen() {   # enc "gains" "decs"
  local enc=$1 gains=$2 decs=$3
  for dec in $decs; do
    local name=${dec%%:*} fl=${dec#*:}; fl=${fl//|/ }
    for g in $gains; do
      local d=runs_cluster/P0_ant_${enc}_${name}_g${g}/mjant_h0/static/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "$FROZEN --env mjant_h0 $C $FENV --i-max $g $(enc_flags "$enc") $fl --selector static --seed $seed --gens $GENS --threads 4 --out $d --quiet"
    done
  done
}
for seed in $(seq "$S0" "$S1"); do          # semilla por fuera, como en xi
  case $GRP in
    ant)     gen current "5 7 10 14 20 28 40 57 80 113" "$DECS" ;;
    antconf) for enc in poisson population; do gen $enc "7 10 14" "count:--decode|count"; done ;;
    *) echo "grupo desconocido: $GRP" >&2; exit 1 ;;
  esac
done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') P0 mullo $GRP semillas $S0–$S1: $n corridas, $JOBS a la vez × 4 hebras"
sed -n 1p "$tasks"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then rm -f "$tasks"; exit 0; fi
sess=P0_${GRP}_mullo
tmux has-session -t "$sess" 2>/dev/null && { echo "ya existe la sesión tmux $sess (tmux kill-session -t $sess para relanzar)"; exit 1; }
echo "$JOBS" > logs/jobs_$sess          # GNU parallel relee este archivo: editarlo cambia la concurrencia en caliente
tmux new-session -d -s "$sess" "cd $ROOT && parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$(date +%Y%m%d_%H%M%S).txt < $tasks > logs/${sess}.out 2>&1"
{ echo "fecha=$(date '+%F %T')"; echo "maquina=$(hostname)"; echo "grupo=$GRP semillas=$S0-$S1"; echo "commit_arbol=$(git rev-parse HEAD)";
  echo "binario_md5=$(md5sum "$FROZEN" | cut -d' ' -f1)"; echo "obsnorm_mjant_h0_md5=$(md5sum data/obsnorm/mjant_h0.txt | cut -d' ' -f1)"; echo "flags=$C $FENV"; } >> runs_cluster/P0_PROVENANCE_mullo.txt
echo "lanzado en tmux '$sess'. Avance: ls runs_cluster/P0_ant_*/mjant_h0/static/s{$S0..$S1}/best_genome.txt 2>/dev/null | wc -l"
