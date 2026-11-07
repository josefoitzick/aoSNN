#!/bin/bash
# Lanzador de campañas para un cluster con SLURM (segundo cluster, 128 hebras). Enumera las corridas pendientes
# (salta las que ya tienen best_genome.txt: relanzar = reanudar), las escribe en un archivo de tareas y envía UN
# job array cuyo elemento i ejecuta la línea i (scripts_slurm_job.sh). Misma convención de salida que mullo:
#   $OUT/<env>/<cond>/s<seed>/   ->  analysis/export_results.py runs_cluster results_cluster
#
# Campaña D (LunarLander, docs/plan-campanas.md):
#   cd ~/aoSNN/neat-snn && bash scripts_slurm_campaign.sh                      # defaults = Campaña D
#   DRY=1 bash scripts_slurm_campaign.sh                                       # sólo lista lo pendiente
#   LUNAR_FLAGS="--episodes 16 --test-episodes 100" OUT=runs_cluster/lunar_e16 bash scripts_slurm_campaign.sh   # protocolo B
# Campaña E (MuJoCo InvertedDoublePendulum sin velocidades, 2026-11-01; docs/notes/mjidp-port.md): 160 corridas, ~0.1-0.5 s/gen
#   OUT=runs_cluster/mjidp ENVS="mjidp_p mjidp" CONDS="static mw_rank_lin" NSEEDS=40 GENS=3000 bash scripts_slurm_campaign.sh
# Campaña F (xi, partición GPU usada como CPU mientras batch esté drenado; 2026-11-01): ¿hasta dónde llega la brecha? 5000 gens, tope 10 000
#   PARTITION=GPU MAXCONC=24 TIME=96:00:00 OUT=runs_cluster/long10k_dpole ENVS=dpole_nv EXTRA="--max-steps 10000" CONDS="static mw_rank_lin" NSEEDS=40 GENS=5000 bash scripts_slurm_campaign.sh
#   PARTITION=GPU MAXCONC=24 TIME=96:00:00 OUT=runs_cluster/long10k_npcp ENVS=popgym_npcp1_l10000 CONDS="static mw_rank_lin" NSEEDS=40 GENS=5000 bash scripts_slurm_campaign.sh
# Variables: OUT (runs_cluster/lunar), ENVS (lunar), CONDS (static mw_rank_lin), NSEEDS (40), GENS (1000),
#   CPUS (4 hebras por corrida), TIME (12:00:00; lunar con 8 episodios tarda ~7 s/gen a 8 hilos en mullo saturado -> 1000 gens ≈ 2-4 h), PARTITION (vacío = la del cluster por defecto), MAXCONC (32 =
#   corridas simultáneas del array; 128 hebras / 4), EXTRA (flags adicionales), SBATCH_EXTRA (p.ej. "--account=x"), MEM_PER_CPU (1G; los procesos usan < 1 GB).
# Antes de la primera campaña: bash scripts_cluster_setup.sh (dependencias, compilación, validación, humo).
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}
cd "$ROOT"
BIN=${BIN:-./build/neat_snn}
OUT=${OUT:-runs_cluster/lunar}
ENVS=${ENVS:-"lunar"}
CONDS=${CONDS:-"static mw_rank_lin"}
NSEEDS=${NSEEDS:-40}
GENS=${GENS:-1000}
POP=${POP:-150}                     # tamaño de población (palanca: Stanley usaba 1000 en dpole_nv)
CPUS=${CPUS:-4}
TIME=${TIME:-12:00:00}
PARTITION=${PARTITION:-}
MAXCONC=${MAXCONC:-32}
EXTRA=${EXTRA:-""}
SBATCH_EXTRA=${SBATCH_EXTRA:-""}
MEM_PER_CPU=${MEM_PER_CPU:-1G}     # xi asigna ~5 GB/CPU por defecto y la memoria, no los núcleos, limitaba a 6 corridas por nodo (2026-11-01)
# Protocolo de lunar (docs/notes/lunar-protocol.md): con 4 episodios fijos el campeón memoriza (266 train / -42 test) y la
# tarea se satura en 40 gens. Por defecto 8 episodios NUEVOS por generación + test de generalización de 100 episodios.
# Alternativa de crédito limpio (episodios fijos): LUNAR_FLAGS="--episodes 16 --test-episodes 100" OUT=runs_cluster/lunar_e16
LUNAR_FLAGS=${LUNAR_FLAGS:-"--episodes 8 --reseed --test-episodes 100"}
mkdir -p logs "$OUT"
[ -x "$BIN" ] || { echo "falta $BIN: correr scripts_cluster_setup.sh"; exit 1; }
CAMP=$(basename "$OUT")
FROZEN=build/neat_snn_$CAMP          # copia congelada del binario por campaña (recompilar no afecta lo que corre)

flags_env() {   # flags fijos por entorno (idénticos a los scripts de mullo)
  case $1 in
    popgym_rp*|popgym_bandit*)   echo "--episodes 8" ;;
    popgym_npcp*|popgym_vocp*)   echo "--episodes 4" ;;
    lunar*)                      echo "$LUNAR_FLAGS" ;;
    mjidp*|mjhopper*|mjwalker*|mjant*|mjpusher*|mjip*|mjswimmer*|mjhalfcheetah*|mjreacher*|dmc_*) echo "${MJIDP_FLAGS:---test-episodes 100}" ;;   # protocolo dpole_nv (1 episodio fijo por semilla) + generalización
    *) echo "" ;;
  esac
}
flags_of() {
  case $1 in
    static)       echo "--selector static" ;;
    mw_rank_lin)  echo "--selector mw --credit rank --lineage 3" ;;
    mwctx3_rank_lin) echo "--selector mwctx --ctx 0.5,0.9 --credit rank --lineage 3" ;;   # AOS con estado (Exp. 4): contexto = rango del padre
    mw_rank_lin_uni) echo "--selector mw --credit rank --lineage 3 --prior uniform" ;;       # caso 1 del profesor: el AOS parte de 1/n
    mwctx3_rank_lin_uni) echo "--selector mwctx --ctx 0.5,0.9 --credit rank --lineage 3 --prior uniform" ;;
    static_tuned) echo "--selector static --probs ${PROBS:?PROBS=p1,...,p11 requerido para static_tuned}" ;;
    *) echo "condición desconocida: $1" >&2; exit 1 ;;
  esac
}

TASKS=logs/tasks_${CAMP}_$(date +%Y%m%d_%H%M%S).txt
for cond in $CONDS; do            # static primero: el diagnóstico (rankdiag) puede correrse antes de que acabe el array
  for env in $ENVS; do
    for seed in $(seq 1 "$NSEEDS"); do
      d=$OUT/$env/$cond/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "$FROZEN --env $env $(flags_env "$env") $EXTRA $(flags_of "$cond") --seed $seed --pop $POP --gens $GENS --threads $CPUS --checkpoint-every ${CKPT:-50} --out $d --quiet"
    done
  done
done > "$TASKS"

n=$(wc -l < "$TASKS")
echo "$(date '+%F %T') $CAMP pendientes: $n corridas; ENVS=$ENVS CONDS=$CONDS NSEEDS=$NSEEDS GENS=$GENS CPUS=$CPUS MAXCONC=$MAXCONC"
if [ "${DRY:-0}" = 1 ]; then head -3 "$TASKS"; rm -f "$TASKS"; exit 0; fi
[ "$n" -gt 0 ] || { echo "nada pendiente"; rm -f "$TASKS"; exit 0; }
[ -x "$FROZEN" ] || cp "$BIN" "$FROZEN"
PART_OPT=""; [ -n "$PARTITION" ] && PART_OPT="--partition=$PARTITION"
# shellcheck disable=SC2086
sbatch --job-name="neat_$CAMP" --array=0-$((n - 1))%"$MAXCONC" --cpus-per-task="$CPUS" --mem-per-cpu="$MEM_PER_CPU" --time="$TIME" \
       --output="logs/${CAMP}_%A_%a.out" $PART_OPT $SBATCH_EXTRA \
       --export=ALL,TASKS="$TASKS",ROOT="$ROOT" scripts_slurm_job.sh
echo "tareas en $TASKS ; seguimiento: squeue -u \$USER ; avance: ls $OUT/*/*/s*/best_genome.txt | wc -l"
