#!/bin/bash
# GRILLA COMPLETA lector x ganancia (2026-11-07, xi/SLURM; decisión del autor: "la rigurosidad que necesitamos").
# 2026-11-07 21:30: OBSERVACIÓN COMPLETA en los 4 robots (decisión del autor: comparables con la literatura): mjhopper_h0 (11), mjwalker_h0 (17),
# mjidp (9), mjant_h0 (27). Calibración de Hopper/Walker completos: scripts_xi_calib.sh (sonda static sin normalizar -> volcado -> suma).
# NEAT clásico, 4 robots, ventana = periodo de control de la librería (Hopper/Walker2d 8 ms, doble péndulo/Ant 50 ms),
# normalización vigente, 10 semillas. Para cada robot: 4 lectores (count, trace tau fijo, membrane, latency) x 5 ganancias
# IGUALES en los 4 robots. Un job array por robot (hebras distintas: Ant 4, resto 2); binario congelado compartido build/neat_snn_G.
# Salida: runs_cluster/G_<robot>_<lector>_g<gain>/<env>/static/s<seed>/  (misma convención: probe_summary.py runs_cluster/G_hopper_*)
# Decisión: por robot, el mejor valor de cada lector sobre sus ganancias; lector único = mejor promedio normalizado en los 4.
#   DRY=1 bash scripts_xi_grid.sh                 # sólo cuenta y muestra ejemplos
#   bash scripts_xi_grid.sh                       # envía 4 arrays
#   ROBOTS="ant" bash scripts_xi_grid.sh          # sólo un robot (relanzar = reanudar: salta las que tienen best_genome.txt)
# Variables: GAINS (10 20 40 80 160), TAU (20 ms, traza), NSEEDS (10), ROBOTS (idp hopper walker ant), PARTITION, TIME (24:00:00),
#   MAXCONC_<robot> (idp 20, hopper 30, walker 30, ant 20), MEM_PER_CPU (1G), CKPT (50).
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
GAINS=${GAINS:-"10 20 40 80 160"}
TAU=${TAU:-20}
NSEEDS=${NSEEDS:-10}
ROBOTS=${ROBOTS:-"idp hopper walker ant"}
PARTITION=${PARTITION:-}
TIME=${TIME:-24:00:00}
MEM_PER_CPU=${MEM_PER_CPU:-1G}
SBATCH_EXTRA=${SBATCH_EXTRA:-""}
C="--max-hidden 512 --episodes 4 --reseed --test-episodes 100 --test-every 50 --pop 150 --checkpoint-every ${CKPT:-50}"
FROZEN=build/neat_snn_G
mkdir -p logs runs_cluster
[ -x build/neat_snn ] || { echo "falta build/neat_snn"; exit 1; }
[ -x "$FROZEN" ] || cp build/neat_snn "$FROZEN"
./"$FROZEN" --help | grep -q decode-tau || { echo "el binario congelado no tiene --decode-tau: rm $FROZEN y recompilar"; exit 1; }

robot_spec() {   # env gens cpus flags_env maxconc_default
  case $1 in
    idp)    echo "mjidp         300 2 --obs-norm|data/obsnorm/mjidp.txt|--window|50|--max-spikes|10 20" ;;
    hopper) echo "mjhopper_h0   150 2 --obs-norm|data/obsnorm/mjhopper_h0.txt|--window|8|--max-spikes|2 30" ;;
    walker) echo "mjwalker_h0   150 2 --obs-norm|data/obsnorm/mjwalker_h0.txt|--window|8|--max-spikes|2 30" ;;
    ant)    echo "mjant_h0      150 4 --obs-norm|data/obsnorm/mjant_h0.txt|--window|50|--max-spikes|10 20" ;;
    *) echo "robot desconocido: $1" >&2; exit 1 ;;
  esac
}
LECTORES="count:--decode|count trace:--decode|trace|--decode-tau|$TAU membrane:--decode|membrane latency:--decode|latency"

total=0
for robot in $ROBOTS; do
  read -r env gens cpus fenv mc_def <<< "$(robot_spec "$robot")"
  fenv=${fenv//|/ }
  mcvar=MAXCONC_${robot}; maxconc=${!mcvar:-$mc_def}
  TASKS=logs/tasks_G_${robot}_$(date +%Y%m%d_%H%M%S).txt
  for lect in $LECTORES; do
    name=${lect%%:*}; fl=${lect#*:}; fl=${fl//|/ }
    for g in $GAINS; do
      for seed in $(seq 1 "$NSEEDS"); do
        d=runs_cluster/G_${robot}_${name}_g${g}/$env/static/s$seed
        [ -f "$d/best_genome.txt" ] && continue
        echo "$FROZEN --env $env $C $fenv --i-max $g $fl --selector static --seed $seed --gens $gens --threads $cpus --out $d --quiet"
      done
    done
  done > "$TASKS"
  n=$(wc -l < "$TASKS"); total=$((total + n))
  echo "$(date '+%F %T') G_$robot: $n corridas pendientes ($env, $gens gens, $cpus hebras, $maxconc simultáneas)"
  if [ "${DRY:-0}" = 1 ]; then sed -n '1p;$p' "$TASKS"; rm -f "$TASKS"; continue; fi
  [ "$n" -gt 0 ] || { rm -f "$TASKS"; continue; }
  PART_OPT=""; [ -n "$PARTITION" ] && PART_OPT="--partition=$PARTITION"
  # shellcheck disable=SC2086
  sbatch --job-name="neat_G_$robot" --array=0-$((n - 1))%"$maxconc" --cpus-per-task="$cpus" --mem-per-cpu="$MEM_PER_CPU" --time="$TIME" \
         --output="logs/G_${robot}_%A_%a.out" $PART_OPT $SBATCH_EXTRA --export=ALL,TASKS="$TASKS",ROOT="$ROOT" scripts_slurm_job.sh
done
echo "total pendiente: $total corridas. Seguimiento: squeue -u \$USER | tail; avance: ls runs_cluster/G_*/*/static/s*/best_genome.txt | wc -l"
