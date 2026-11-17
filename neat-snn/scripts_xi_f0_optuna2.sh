#!/bin/bash
# Caso 2 rehecho (fase 0, decisión del autor 2026-11-17): Optuna sobre las 11 tasas, por robot, en xi.
#   500 generaciones · objetivo = examen final (100 episodios nuevos) · 3 semillas NUEVAS por prueba (10000 + 10·prueba + i) ·
#   50 pruebas, la 0 = tasas por defecto y la 1 = 1/11 · sin poda · mejor prueba → data/rates/<robot>_optuna2.txt.
# Un trabajo SLURM por robot (el coordinador de Optuna corre DENTRO del trabajo, nunca en el nodo de entrada), encadenados.
# Relanzar = reanudar (el estudio y las corridas terminadas se conservan en runs_cluster/F0_optuna2_<robot>/).
#   ROBOTS="idp hopper walker" PART=batch CPUS=128 THREADS=2 bash scripts_xi_f0_optuna2.sh      (DRY=1 sólo muestra)
#   ROBOTS=ant PART=GPU CPUS=48 THREADS=4 bash scripts_xi_f0_optuna2.sh
#   AFTER=<jobid> espera a otro trabajo; TRIALS, GENS, SEEDS_PER_TRIAL, TIME ajustables.
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
PY=${PY:-python3}; BIN=${BIN:-build/neat_snn_F1s}
ROBOTS=${ROBOTS:-idp hopper walker}; PART=${PART:-batch}; CPUS=${CPUS:-128}; THREADS=${THREADS:-2}
TRIALS=${TRIALS:-50}; GENS=${GENS:-500}; K=${SEEDS_PER_TRIAL:-3}; TIME=${TIME:-48:00:00}; DRY=${DRY:-0}; AFTER=${AFTER:-}
PAR=$(( CPUS / (K * THREADS) ))
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
$PY -c "import optuna" 2>/dev/null || { echo "falta optuna en $PY: python3 -m pip install --user optuna"; exit 1; }
[ "$PAR" -ge 1 ] || { echo "CPUS=$CPUS no alcanza para $K semillas × $THREADS hebras"; exit 1; }
mkdir -p logs
prev=$AFTER
for r in $ROBOTS; do
  cmd="cd $ROOT && $PY analysis/optuna_rates.py $r --gens $GENS --trials $TRIALS --seeds-per-trial $K --par $PAR --threads $THREADS --no-prune --tag optuna2 --prefix F0_optuna2 --bin $BIN"
  echo "$r: $TRIALS pruebas × $K semillas, $PAR pruebas a la vez ($((PAR*K)) corridas × $THREADS hebras = $((PAR*K*THREADS)) de $CPUS), $PART, $GENS generaciones"
  if [ "$DRY" = 1 ]; then echo "  $cmd"; continue; fi
  dep=(); [ -n "$prev" ] && dep=(--dependency="afterany:$prev")
  jid=$(sbatch --parsable --job-name="F0_optuna2_$r" --partition="$PART" --nodes=1 --ntasks=1 --cpus-per-task="$CPUS" --mem=0 \
        --time="$TIME" "${dep[@]}" --output="logs/F0_optuna2_${r}_%j.out" --wrap "$cmd")
  echo "  trabajo $jid"
  echo "fecha=$(date '+%F %T') paso=optuna2_$r maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS pruebas=$TRIALS semillas_por_prueba=$K trabajo=$jid" >> runs_cluster/F0_PROVENANCE_xi.txt
  prev=$jid
done
echo "Avance: tail -n 3 logs/F0_optuna2_*.out"
