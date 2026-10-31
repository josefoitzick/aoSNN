#!/bin/bash
# Campaña popgym_npcp horizonte largo (agenda paso 2 de CLAUDE.md), para el servidor "mullo".
# mullo NO tiene gestor de colas (ni SLURM ni módulos): es una sola máquina compartida
# (2x EPYC 9825, 288 núcleos / 576 hilos, 754 GB). Este script reparte las corridas con GNU parallel
# y nice, y debe lanzarse dentro de tmux para sobrevivir al cierre de la sesión:
#
#   tmux new -s npcp_long 'bash ~/aoSNN/neat-snn/scripts_npcp_long.sh 2>&1 | tee ~/aoSNN/neat-snn/logs/npcp_long.log'
#
# Diseño: 4 entornos (sigma 0.1/0.2 x tope 1000/2000) x 2 condiciones x 40 semillas = 320 corridas,
# pob. 150, 1500 gens, --episodes 4. Semillas pareadas entre condiciones.
# Reanudable: salta corridas con best_genome.txt. Variables ajustables por entorno:
#   JOBS     corridas simultáneas (def. 40)
#   THREADS  hilos OpenMP por corrida (def. 4)  -> uso total JOBS*THREADS hilos (def. 160 de 576)
#   GENS, NSEEDS, ENVS, CONDS (lista separada por espacios), DRY=1 sólo imprime los comandos.
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}
cd "$ROOT"
BIN=${BIN:-./build/neat_snn}
OUT=${OUT:-runs_cluster/npcp_long}
JOBS=${JOBS:-40}
THREADS=${THREADS:-4}
GENS=${GENS:-1500}
NSEEDS=${NSEEDS:-40}
ENVS=${ENVS:-"popgym_npcp1_l1000 popgym_npcp1_l2000 popgym_npcp2_l1000 popgym_npcp2_l2000"}
CONDS=${CONDS:-"static mw_rank_lin"}
mkdir -p logs "$OUT"
[ -x "$BIN" ] || { echo "falta $BIN: compilar primero"; exit 1; }

# Copia congelada del binario (se crea al lanzar): recompilar durante la campaña no afecta a las corridas.
FROZEN=build/neat_snn_npcp_long

flags_of() {
  case $1 in
    static)      echo "--selector static" ;;
    mw_rank_lin) echo "--selector mw --credit rank --lineage 3" ;;
    *) echo "condición desconocida: $1" >&2; exit 1 ;;
  esac
}

# Orden: semilla externa, para que una campaña a medias tenga ambas condiciones y todos los
# entornos con las mismas semillas (comparación pareada válida en cualquier momento).
TASKS=$(mktemp)
for seed in $(seq 1 "$NSEEDS"); do
  for env in $ENVS; do
    for cond in $CONDS; do
      d=$OUT/$env/$cond/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "nice -n 10 $FROZEN --env $env --episodes 4 $(flags_of "$cond") --seed $seed --pop 150 --gens $GENS --threads $THREADS --out $d --quiet > logs/npcp_long_${env}_${cond}_s$seed.log 2>&1"
    done
  done
done > "$TASKS"

n=$(wc -l < "$TASKS")
echo "$(date '+%F %T') pendientes: $n corridas; JOBS=$JOBS THREADS=$THREADS GENS=$GENS"
if [ "${DRY:-0}" = 1 ]; then head -5 "$TASKS"; rm -f "$TASKS"; exit 0; fi
[ -x "$FROZEN" ] || cp "$BIN" "$FROZEN"
if [ "$n" -gt 0 ]; then parallel --jobs "$JOBS" --joblog logs/npcp_long.$(date +%Y%m%d_%H%M%S).joblog < "$TASKS" || echo "AVISO: $? corridas fallaron (ver joblog)"; fi
rm -f "$TASKS"
echo "$(date '+%F %T') NPCP_LONG COMPLETE"
echo "Exportar: ~/neat-venv/bin/python analysis/export_results.py runs_cluster results_cluster"
