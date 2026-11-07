#!/bin/bash
# Lanzador genérico de campañas en mullo (nació para la ronda 4, docs/notes/round4-survival.md): por defecto SÓLO `static` para aplicar el diagnóstico
# de relevo de ranking (analysis/rankdiag.py sobre ops.csv) y medir la varianza entre semillas ANTES de invertir
# en la comparación static vs mw_rank_lin a 40 semillas. Servidor mullo (sin colas): tmux + GNU parallel.
#
#   tmux new -d -s round4 'bash ~/aoSNN/neat-snn/scripts_round4_static.sh 2>&1 | tee ~/aoSNN/neat-snn/logs/round4.log'
#   Diagnóstico:  ~/neat-venv/bin/python analysis/rankdiag.py runs_cluster/round4/<env>/static
#
# Variables: OUT (runs_cluster/<campaña>), ENVS, CONDS (def. static), NSEEDS (20), GENS (600), JOBS (10), THREADS (4), EXTRA, DRY=1,
# CKPT (50: --checkpoint-every; una corrida interrumpida se reanuda sola al relanzar; 0 = sin puntos de control).
# Campaña C:  OUT=runs_cluster/long ENVS="dpole_nv popgym_rp4" CONDS="static mw_rank_lin" NSEEDS=40 GENS=1500 JOBS=25 bash scripts_round4_static.sh
# Campaña D (lunar en mullo, 2026-10-31 20:10): OUT=runs_cluster/lunar ENVS=lunar CONDS="static mw_rank_lin" NSEEDS=40 GENS=1000 JOBS=32 THREADS=4 bash scripts_round4_static.sh
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}
cd "$ROOT"
BIN=${BIN:-./build/neat_snn}
OUT=${OUT:-runs_cluster/round4}
JOBS=${JOBS:-10}
THREADS=${THREADS:-4}
GENS=${GENS:-600}
POP=${POP:-150}                     # tamaño de población (palanca: Stanley usaba 1000 en dpole_nv)
NSEEDS=${NSEEDS:-20}
ENVS=${ENVS:-"pendulum_sb"}
CONDS=${CONDS:-"static"}
EXTRA=${EXTRA:-""}
mkdir -p logs "$OUT"
[ -x "$BIN" ] || { echo "falta $BIN: compilar primero"; exit 1; }
FROZEN=build/neat_snn_$(basename "$OUT")   # copia congelada por campaña

flags_env() {   # flags fijos por entorno (como en las campañas del PC)
  case $1 in
    popgym_rp*|popgym_bandit*)   echo "--episodes 8" ;;
    popgym_npcp*|popgym_vocp*)   echo "--episodes 4" ;;
    lunar*|pendulum_p*|pendulum_np*) echo "${LUNAR_FLAGS:---episodes 8 --reseed --test-episodes 100}" ;;   # protocolo POMDP resembrado (docs/notes/lunar-protocol.md)
    mjidp*|mjhopper*|mjwalker*|mjant*|mjpusher*|mjip*|mjswimmer*|mjhalfcheetah*|mjreacher*|dmc_*) echo "${MJIDP_FLAGS:---test-episodes 100}" ;;   # protocolo dpole_nv (1 episodio fijo por semilla) + generalización
    *) echo "" ;;
  esac
}
flags_of() {
  case $1 in
    static)      echo "--selector static" ;;
    mw_rank_lin) echo "--selector mw --credit rank --lineage 3" ;;
    mwctx3_rank_lin) echo "--selector mwctx --ctx 0.5,0.9 --credit rank --lineage 3" ;;   # AOS con estado (Exp. 4): contexto = rango del padre
    mw_rank_lin_uni) echo "--selector mw --credit rank --lineage 3 --prior uniform" ;;       # caso 1 del profesor: el AOS parte de 1/n
    mwctx3_rank_lin_uni) echo "--selector mwctx --ctx 0.5,0.9 --credit rank --lineage 3 --prior uniform" ;;
    static_tuned) echo "--selector static --probs ${PROBS:?PROBS=p1,...,p11 (política media del MW) requerido para static_tuned}" ;;
    *) echo "condición desconocida: $1" >&2; exit 1 ;;
  esac
}

TASKS=$(mktemp)
for seed in $(seq 1 "$NSEEDS"); do
  for env in $ENVS; do
    for cond in $CONDS; do
      d=$OUT/$env/$cond/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "nice -n 10 $FROZEN --env $env $(flags_env "$env") $EXTRA $(flags_of "$cond") --seed $seed --pop $POP --gens $GENS --threads $THREADS --checkpoint-every ${CKPT:-50} --out $d --quiet > logs/$(basename "$OUT")_${env}_${cond}_s$seed.log 2>&1"
    done
  done
done > "$TASKS"

n=$(wc -l < "$TASKS")
echo "$(date '+%F %T') $(basename "$OUT") pendientes: $n corridas; ENVS=$ENVS CONDS=$CONDS JOBS=$JOBS THREADS=$THREADS GENS=$GENS"
if [ "${DRY:-0}" = 1 ]; then head -3 "$TASKS"; rm -f "$TASKS"; exit 0; fi
[ -x "$FROZEN" ] || cp "$BIN" "$FROZEN"
if [ "$n" -gt 0 ]; then parallel --jobs "$JOBS" --joblog logs/$(basename "$OUT").$(date +%Y%m%d_%H%M%S).joblog < "$TASKS" || echo "AVISO: $? corridas fallaron (ver joblog)"; fi
rm -f "$TASKS"
echo "$(date '+%F %T') $(basename "$OUT" | tr a-z A-Z) COMPLETE"
