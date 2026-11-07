#!/bin/bash
# Calibración de arranque de --obs-norm para los robots con observación COMPLETA (2026-11-07, xi). Receta uniforme:
#   1) launch: sonda NEAT clásico SIN normalizar, 10 semillas, 100 gens, ventana de la librería, ganancia previa del robot
#      (Hopper 120, Walker2d 60) -> runs_cluster/CAL_<robot>/<env>/static/s<seed>/  (un job array por robot, 2 hebras)
#   2) build:  con los 10 campeones, --eval-genome --dump-obs en 30 episodios nuevos (eval-seed 4242) -> data/obsnorm/raw/<env>_s<seed>.txt
#              y suma columna a columna ('n suma suma2' por variable) -> data/obsnorm/<env>.txt
# Es la calibración v0; el paso 4 del protocolo (punto fijo) la recalibra con los campeones de la configuración final.
#   bash scripts_xi_calib.sh launch            # ROBOTS="hopper walker" por defecto; PARTITION, MAXCONC (10)
#   bash scripts_xi_calib.sh build             # cuando ls runs_cluster/CAL_*/*/static/s*/best_genome.txt | wc -l == 20
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
MODE=${1:?launch|build}
ROBOTS=${ROBOTS:-"hopper walker"}
NSEEDS=${NSEEDS:-10}; GENS=${GENS:-100}; MAXCONC=${MAXCONC:-10}
PARTITION=${PARTITION:-}; TIME=${TIME:-06:00:00}; MEM_PER_CPU=${MEM_PER_CPU:-1G}
EVAL_EPISODES=${EVAL_EPISODES:-30}; EVAL_SEED=${EVAL_SEED:-4242}
FROZEN=build/neat_snn_G
[ -x "$FROZEN" ] || cp build/neat_snn "$FROZEN"
spec() {  # env gain window max_spikes
  case $1 in
    hopper) echo "mjhopper_h0 120 8 2" ;;
    walker) echo "mjwalker_h0 60 8 2" ;;
    idp)    echo "mjidp 20 50 10" ;;
    ant)    echo "mjant_h0 20 50 10" ;;
    *) echo "robot desconocido: $1" >&2; exit 1 ;;
  esac
}
mkdir -p logs data/obsnorm/raw
for robot in $ROBOTS; do
  read -r env gain win ms <<< "$(spec "$robot")"
  OUT=runs_cluster/CAL_$robot
  if [ "$MODE" = launch ]; then
    TASKS=logs/tasks_CAL_${robot}_$(date +%Y%m%d_%H%M%S).txt
    for seed in $(seq 1 "$NSEEDS"); do
      d=$OUT/$env/static/s$seed; [ -f "$d/best_genome.txt" ] && continue
      echo "$FROZEN --env $env --max-hidden 512 --episodes 4 --reseed --test-episodes 100 --test-every 50 --pop 150 --checkpoint-every 50 --window $win --max-spikes $ms --i-max $gain --decode count --selector static --seed $seed --gens $GENS --threads 2 --out $d --quiet"
    done > "$TASKS"
    n=$(wc -l < "$TASKS"); echo "CAL_$robot: $n corridas ($env, ganancia $gain, ventana $win ms, sin normalizar)"
    [ "$n" -gt 0 ] || { rm -f "$TASKS"; continue; }
    PART_OPT=""; [ -n "$PARTITION" ] && PART_OPT="--partition=$PARTITION"
    # shellcheck disable=SC2086
    sbatch --job-name="neat_CAL_$robot" --array=0-$((n - 1))%"$MAXCONC" --cpus-per-task=2 --mem-per-cpu="$MEM_PER_CPU" --time="$TIME" \
           --output="logs/CAL_${robot}_%A_%a.out" $PART_OPT --export=ALL,TASKS="$TASKS",ROOT="$ROOT" scripts_slurm_job.sh
  else
    files=()
    for d in "$OUT"/$env/static/s*; do
      [ -f "$d/best_genome.txt" ] || { echo "falta $d/best_genome.txt"; continue; }
      seed=$(basename "$d"); raw=data/obsnorm/raw/${env}_$seed.txt
      ./"$FROZEN" --env "$env" --window "$win" --max-spikes "$ms" --i-max "$gain" --decode count --eval-genome "$d/best_genome.txt" \
          --eval-episodes "$EVAL_EPISODES" --eval-seed "$EVAL_SEED" --dump-obs "$raw" --threads 2 --quiet > /dev/null
      files+=("$raw")
    done
    [ ${#files[@]} -gt 0 ] || { echo "CAL_$robot: nada que sumar"; continue; }
    awk '{n[FNR]+=$1; s[FNR]+=$2; q[FNR]+=$3; if (FNR>m) m=FNR} END{for(i=1;i<=m;i++) printf "%d %.17g %.17g\n", n[i], s[i], q[i]}' "${files[@]}" > data/obsnorm/$env.txt
    echo "data/obsnorm/$env.txt: $(wc -l < data/obsnorm/$env.txt) variables de ${#files[@]} campeones; sd por variable:"
    awk '{m=$2/$1; v=$3/$1-m*m; printf "  v%-2d media %9.4f sd %9.4f\n", NR, m, (v>0?sqrt(v):0)}' data/obsnorm/$env.txt
  fi
done
