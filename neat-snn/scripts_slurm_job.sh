#!/bin/bash
# Elemento del job array de scripts_slurm_campaign.sh: ejecuta la línea $SLURM_ARRAY_TASK_ID (base 0) del archivo $TASKS.
# Recibe TASKS y ROOT por --export. Si el cluster necesita módulos (gcc/cmake), exportar MODULES="gcc/13 cmake" al lanzar.
set -euo pipefail
cd "${ROOT:?}"
if [ -n "${MODULES:-}" ]; then module load $MODULES; fi
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-4}
cmd=$(sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" "${TASKS:?}")
[ -n "$cmd" ] || { echo "sin tarea para el índice $SLURM_ARRAY_TASK_ID"; exit 0; }
[ -z "${HEBRAS:-}" ] || cmd=$(sed -E "s/--threads [0-9]+/--threads $HEBRAS/" <<< "$cmd")   # scripts_xi_cola.py decide las hebras; el resultado no cambia
echo "$(date '+%F %T') $(hostname) $cmd"
eval "$cmd"
echo "$(date '+%F %T') fin"
