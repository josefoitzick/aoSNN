#!/bin/bash
# Coordinador del filtro de las 100 mezclas en SLURM (docs/metodologia-aos.md, sección 34). Corre solo, sin el notebook:
#   PASO=1  cuando termina la primera vuelta de ROBOT: si falta algo la relanza (retoma desde el punto de control); si está completa elige
#           las 25 peores, lanza la segunda vuelta (semillas 803-806) y se deja encadenado con PASO=2
#   PASO=2  cuando termina la segunda: elige las 10 y termina. La comparación de la sección 35 la reparte a mano el ciclo entre xi y mullo.
# Se lanza con dependencia de la tanda que espera:
#   sbatch --dependency=afterany:<id> --export=ALL,ROBOT=hopper,PASO=1,ROOT=$PWD scripts_azar100_coord.sh
#SBATCH --job-name=AZ100_coord
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=00:20:00
#SBATCH --output=logs/AZ100_coord_%j.out
set -euo pipefail
cd "${ROOT:?}"; : "${ROBOT:?}" "${PASO:?}"; INTENTO=${INTENTO:-1}; PART=${PART:-batch}; MAXCONC=${MAXCONC:-110}
lanza() { local o; o=$("$@"); echo "$o" >&2; echo "$o" | awk '$1=="SLURM"{print $2}'; }
sigue() { [ -n "$1" ] || { echo "no se lanzó nada que esperar"; exit 1; }
  sbatch --partition="$PART" --dependency=afterany:"$1" --export=ALL,ROBOT="$ROBOT",PASO="$2",INTENTO="$3",ROOT="$ROOT",PART="$PART",MAXCONC="$MAXCONC" scripts_azar100_coord.sh; }
export RUN=slurm ROBOTS=$ROBOT PART MAXCONC
echo "$(date '+%F %T') $ROBOT paso $PASO intento $INTENTO"
rc=0; python3 analysis/azar100_elegir.py "$ROBOT" "$PASO" || rc=$?
if [ $rc = 0 ]; then
  if [ "$PASO" = 2 ]; then
    echo "filtro de $ROBOT terminado: $(cat "data/rates/azar100_${ROBOT}_peores10.txt")"
    exit 0
  fi
  sigue "$(lanza env ETAPA=segunda LISTA="$(cat data/rates/azar100_${ROBOT}_peores25.txt)" S0=803 S1=806 bash scripts_azar100.sh)" 2 1
elif [ $rc = 3 ]; then
  [ "$INTENTO" -lt 5 ] || { echo "cinco intentos y siguen faltando corridas: revisar a mano"; exit 1; }
  if [ "$PASO" = 1 ]; then j=$(lanza env ETAPA=filtro S0=801 S1=802 bash scripts_azar100.sh)
  else j=$(lanza env ETAPA=segunda LISTA="$(cat data/rates/azar100_${ROBOT}_peores25.txt)" S0=803 S1=806 bash scripts_azar100.sh); fi
  sigue "$j" "$PASO" $((INTENTO + 1))
else exit $rc; fi
