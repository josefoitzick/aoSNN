#!/bin/bash
# GRILLA G2 (2026-11-08, xi; el autor se va 5 días: "démosle más chance a codificadores y lectores, con más semillas").
# NEAT clásico, observación completa, ventana = periodo de control de la librería, normalización vigente (data/obsnorm/<env>.txt).
#   3 codificadores (current, poisson, population N=5) x 4 lectores (count, trace tau 20, membrane, latency)
#   x 9 ganancias en escala ×√2 (10 14 20 28 40 57 80 113 160) x 4 robots x 20 semillas = 8640 corridas.
# Reutiliza la grilla G del 7 nov: el codificador `current` escribe en las MISMAS carpetas G_<robot>_<lector>_g<gain>/ (semillas 1–10 ya
# hechas en las ganancias 10/20/40/80/160 se saltan). Los codificadores nuevos van a G_<robot>_<enc>_<lector>_g<gain>/.
# Un job array por robot y codificador (12 arrays), todos independientes; relanzar = reanudar.
# Regla de decisión (preregistrada): por robot y por (codificador, lector), su mejor ganancia (curva reservada g100; péndulo g300);
# normalizar por robot al mejor; promediar los 4 robots; codificador y lector únicos = mejor promedio; ganancia por robot = la de esa celda.
#   DRY=1 bash scripts_xi_grid2.sh                      # cuenta y muestra ejemplos
#   bash scripts_xi_grid2.sh                            # envía los 12 arrays
#   ROBOTS=ant ENCODERS=poisson bash scripts_xi_grid2.sh
# Variables: GAINS, TAU (20), NSEEDS (20), ROBOTS, ENCODERS, PARTITION_<robot> (ant GPU, resto batch), TIME (36:00:00),
#   MAXCONC_<robot>_<enc> (por defecto MAXCONC_<robot>: idp 8, hopper 8, walker 8, ant 8), MEM_PER_CPU (1G), CKPT (50).
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
GAINS=${GAINS:-"10 14 20 28 40 57 80 113 160"}
TAU=${TAU:-20}
NSEEDS=${NSEEDS:-20}
ROBOTS=${ROBOTS:-"idp hopper walker ant"}
ENCODERS=${ENCODERS:-"current poisson population"}
TIME=${TIME:-36:00:00}
MEM_PER_CPU=${MEM_PER_CPU:-1G}
SBATCH_EXTRA=${SBATCH_EXTRA:-""}
C="--max-hidden 512 --episodes 4 --reseed --test-episodes 100 --test-every 50 --pop 150 --checkpoint-every ${CKPT:-50}"
FROZEN=build/neat_snn_G2
mkdir -p logs runs_cluster
[ -x build/neat_snn ] || { echo "falta build/neat_snn"; exit 1; }
[ -x "$FROZEN" ] || cp build/neat_snn "$FROZEN"
./"$FROZEN" --help | grep -q -- "--encoder" || { echo "el binario congelado no tiene --encoder: rm $FROZEN y recompilar"; exit 1; }

robot_spec() {   # env gens cpus partition flags_env(| = espacio)
  case $1 in
    idp)    echo "mjidp         300 2 batch --obs-norm|data/obsnorm/mjidp.txt|--window|50|--max-spikes|10" ;;
    hopper) echo "mjhopper_h0   150 2 batch --obs-norm|data/obsnorm/mjhopper_h0.txt|--window|8|--max-spikes|2" ;;
    walker) echo "mjwalker_h0   150 2 batch --obs-norm|data/obsnorm/mjwalker_h0.txt|--window|8|--max-spikes|2" ;;
    ant)    echo "mjant_h0      150 4 GPU   --obs-norm|data/obsnorm/mjant_h0.txt|--window|50|--max-spikes|10" ;;
    *) echo "robot desconocido: $1" >&2; exit 1 ;;
  esac
}
LECTORES="count:--decode|count trace:--decode|trace|--decode-tau|$TAU membrane:--decode|membrane latency:--decode|latency"
enc_flags() { case $1 in current) echo "--encoder current" ;; poisson) echo "--encoder poisson" ;; population) echo "--encoder population --pop-n 5" ;; esac; }

total=0
for robot in $ROBOTS; do
  read -r env gens cpus part fenv <<< "$(robot_spec "$robot")"
  fenv=${fenv//|/ }
  pvar=PARTITION_${robot}; part=${!pvar:-$part}
  for enc in $ENCODERS; do
    mcvar=MAXCONC_${robot}_${enc}; mcrob=MAXCONC_${robot}; maxconc=${!mcvar:-${!mcrob:-8}}
    TASKS=logs/tasks_G2_${robot}_${enc}_$(date +%Y%m%d_%H%M%S).txt
    for lect in $LECTORES; do
      name=${lect%%:*}; fl=${lect#*:}; fl=${fl//|/ }
      for g in $GAINS; do
        for seed in $(seq 1 "$NSEEDS"); do
          if [ "$enc" = current ]; then camp=G_${robot}_${name}_g${g}; else camp=G_${robot}_${enc}_${name}_g${g}; fi
          d=runs_cluster/$camp/$env/static/s$seed
          [ -f "$d/best_genome.txt" ] && continue
          echo "$FROZEN --env $env $C $fenv --i-max $g $(enc_flags "$enc") $fl --selector static --seed $seed --gens $gens --threads $cpus --out $d --quiet"
        done
      done
    done > "$TASKS"
    n=$(wc -l < "$TASKS"); total=$((total + n))
    echo "$(date '+%F %T') G2 $robot/$enc: $n corridas pendientes ($env, $gens gens, $cpus hebras, partición $part, $maxconc simultáneas)"
    if [ "${DRY:-0}" = 1 ]; then sed -n '1p;$p' "$TASKS"; rm -f "$TASKS"; continue; fi
    [ "$n" -gt 0 ] || { rm -f "$TASKS"; continue; }
    # shellcheck disable=SC2086
    sbatch --job-name="neat_G2_${robot}_${enc}" --array=0-$((n - 1))%"$maxconc" --cpus-per-task="$cpus" --mem-per-cpu="$MEM_PER_CPU" --time="$TIME" \
           --partition="$part" --output="logs/G2_${robot}_${enc}_%A_%a.out" $SBATCH_EXTRA --export=ALL,TASKS="$TASKS",ROOT="$ROOT" scripts_slurm_job.sh
  done
done
echo "total pendiente: $total corridas. Avance: ls runs_cluster/G_*/*/static/s*/best_genome.txt | wc -l ; squeue -u \$USER -h -o '%j %T' | sort | uniq -c"
