#!/bin/bash
# Fase 1 — corridas LARGAS en xi (exploratorio, 2026-11-13; docs/metodologia-aos.md §6): ¿la brecha del AOS se abre tarde?
# 4 brazos (uniform, default, mw_rank_lin, dyts) × péndulo/Hopper/Walker × semillas 201–220, 1500 generaciones, fenotipo congelado,
# todos los AOS desde 1/11. Todos los brazos en xi (no se mezclan con las corridas de mullo). Relanzar = reanudar.
#   bash scripts_xi_f1_largas.sh           DRY=1 sólo cuenta     MAXCONC_BATCH=64  MAXCONC_GPU=24  GENS=1500
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; GENS=${GENS:-1500}; DRY=${DRY:-0}; TIME=${TIME:-48:00:00}
[ -x "$BIN" ] || { echo "falta $BIN (compilar y copiar: cp build/neat_snn $BIN)"; exit 1; }
"$BIN" --help | grep -q "dyts" || { echo "$BIN no tiene los selectores nuevos: recompilar"; exit 1; }
for m in "31a0ebb579af2801e73db28374d8cebb mjidp" "a8b1383af6d01db2c29f5e8e5fc84b52 mjhopper_h0" "80885ae8b09bfad59e004342ca61da35 mjwalker_h0"; do
  set -- $m; [ "$(md5sum data/obsnorm/$2_v2.txt | cut -d' ' -f1)" = "$1" ] || { echo "calibración v2 de $2 distinta de la de mullo"; exit 1; }
done
arm_flags() {
  case $1 in
    uniform)     echo "--selector uniform" ;;
    default)     echo "--selector static" ;;
    mw_rank_lin) echo "--selector mw --credit rank --lineage 3 --prior uniform" ;;
    dyts)        echo "--selector dyts --ts-cap 100" ;;
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac
}
ARMS=${ARMS:-uniform default mw_rank_lin dyts}
mkdir -p logs runs_cluster
submit() {   # etiqueta partición maxconc robots...
  local tag=$1 part=$2 maxconc=$3; shift 3
  local tasks=logs/tasks_F1_largas_${tag}_$(date +%Y%m%d_%H%M%S).txt
  for seed in $(seq "${S0:-201}" "${S1:-220}"); do
    for r in "$@"; do
      local fl env; fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
      for arm in $ARMS; do
        local d=runs_cluster/F1_largas_$r/$env/$arm/s$seed
        [ -f "$d/best_genome.txt" ] && continue
        echo "$BIN $fl --test-every 50 --checkpoint-every 50 --keep-checkpoints $(arm_flags "$arm") --seed $seed --gens $GENS --threads 2 --out $d --quiet"
      done
    done
  done > "$tasks"
  local n; n=$(wc -l < "$tasks")
  echo "$(date '+%F %T') F1 largas [$tag]: $n corridas ($*; $part, $maxconc simultáneas × 2 hebras, $GENS generaciones)"
  if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n 1p "$tasks"; rm -f "$tasks"; return; fi
  sbatch --parsable --job-name="F1_largas_$tag" --array=0-$((n - 1))%"$maxconc" --cpus-per-task=2 --mem-per-cpu=1G --time="$TIME" \
         --partition="$part" --output="logs/F1_largas_${tag}_%A_%a.out" --export=ALL,TASKS="$tasks",ROOT="$ROOT" scripts_slurm_job.sh
}
submit walker batch "${MAXCONC_BATCH:-64}" walker
submit baratos GPU "${MAXCONC_GPU:-24}" idp hopper
[ "$DRY" = 1 ] || { echo "fecha=$(date '+%F %T') paso=largas maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS brazos=\"$ARMS\"" >> runs_cluster/F1_PROVENANCE_xi.txt; }
echo "Avance: ls runs_cluster/F1_largas_*/*/*/s*/best_genome.txt 2>/dev/null | wc -l   (meta 240);  squeue -u \$USER -h -o '%j %T' | sort | uniq -c"
