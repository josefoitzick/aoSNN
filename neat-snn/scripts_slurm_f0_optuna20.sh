#!/bin/bash
# Caso 2 de la condición de población 20 (fase 0; acordado con el autor 2026-11-21): Optuna sobre las 11 tasas, por robot.
# Misma receta que el Optuna v2 (scripts_xi_f0_optuna2.sh) con población 20 y 2 especies:
#   3750 generaciones (la mitad del presupuesto de 7500, como 500 de 1000) · objetivo = examen (100 episodios nuevos) ·
#   3 semillas NUEVAS por prueba (10000 + 10·prueba + i) · 30 pruebas: 0 = defecto, 1 = 1/11, 2 = pesos, 3 = estructura · sin poda ·
#   10 pruebas a la vez y TPE desde la prueba 10 (el v2 con 21 a la vez fue en la práctica búsqueda al azar).
# Un trabajo SLURM por robot (el coordinador corre dentro del trabajo), encadenados. Relanzar = reanudar.
# Sirve en xi y en ranokau:   PART=<partición> bash scripts_slurm_f0_optuna20.sh     DRY=1 sólo muestra
#   ROBOTS="idp hopper walker"  PAR=10  THREADS=2  TRIALS=30  AFTER=<jobid>  TIME=72:00:00  PY=python3
# Salidas: data/rates/<robot>_optuna20.txt, results/optuna20_<robot>.csv, estudio en runs_cluster/F0_optuna20_<robot>/.
# Después: confirmación con 20 semillas nuevas a 7500 generaciones contra 1/11 (lanzador por escribir cuando existan las tasas).
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
PY=${PY:-python3}; BIN=${BIN:-build/neat_snn_F1s}; [ -x "$BIN" ] || BIN=build/neat_snn_S0POB; [ -x "$BIN" ] || BIN=build/neat_snn
ROBOTS=${ROBOTS:-idp hopper walker}; PART=${PART:-}; THREADS=${THREADS:-2}; PAR=${PAR:-10}
TRIALS=${TRIALS:-30}; GENS=${GENS:-3750}; K=${SEEDS_PER_TRIAL:-3}; TIME=${TIME:-72:00:00}; DRY=${DRY:-0}; AFTER=${AFTER:-}
CPUS=$(( PAR * K * THREADS ))
[ -x "$BIN" ] || { echo "falta el binario (build/neat_snn)"; exit 1; }
$PY -c "import optuna" 2>/dev/null || { echo "falta optuna en $PY: $PY -m pip install --user optuna"; exit 1; }
mkdir -p logs runs_cluster data/rates results
prev=$AFTER
for r in $ROBOTS; do
  cmd="cd $ROOT && $PY analysis/optuna_rates.py $r --pop 20 --target-species 2 --gens $GENS --trials $TRIALS --seeds-per-trial $K --par $PAR --startup 10 --threads $THREADS --no-prune --tag optuna20 --prefix F0_optuna20 --bin $BIN"
  echo "$r: $TRIALS pruebas × $K semillas, $PAR pruebas a la vez ($((PAR*K)) corridas × $THREADS hebras = $CPUS núcleos), población 20, $GENS generaciones, binario $BIN"
  if [ "$DRY" = 1 ]; then echo "  $cmd"; continue; fi
  [ -n "$PART" ] || { echo "falta PART=<partición de SLURM>"; exit 1; }
  dep=(); [ -n "$prev" ] && dep=(--dependency="afterany:$prev")
  jid=$(sbatch --parsable --job-name="F0_optuna20_$r" --partition="$PART" --nodes=1 --ntasks=1 --cpus-per-task="$CPUS" --mem-per-cpu=1G \
        --time="$TIME" "${dep[@]}" --output="logs/F0_optuna20_${r}_%j.out" --wrap "$cmd")
  echo "  trabajo $jid"
  echo "fecha=$(date '+%F %T') paso=optuna20_$r maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) poblacion=20 gens=$GENS pruebas=$TRIALS semillas_por_prueba=$K trabajo=$jid" >> runs_cluster/F0_PROVENANCE_optuna20.txt
  prev=$jid
done
echo "Avance: tail -n 3 logs/F0_optuna20_*.out"
