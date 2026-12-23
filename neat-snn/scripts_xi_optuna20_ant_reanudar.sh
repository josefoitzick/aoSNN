#!/bin/bash
# Reanuda el Optuna de poblacion 20 de Ant (trabajo 1328000, cortado el 2026-12-20 por el limite de 5 dias con 12 de 30 pruebas).
#   1) las corridas a medias siguen desde su punto de control como tareas sueltas de 2 hebras (parten apenas hay 2 nucleos libres);
#   2) al terminar, el coordinador (analysis/optuna_rates.py, que desde el 2026-12-20 retoma las pruebas a medias con su numero y
#      semillas) las anota y corre las 8 pruebas que faltan: 8 a la vez x 3 semillas x 2 hebras = 48 nucleos.
# Mismo binario, mezclas, semillas y generaciones; el resultado no depende de en cuantos trabajos se reparta.
# Usar solo con el coordinador detenido.   DRY=1 muestra sin lanzar.   PART=batch  TIME=15-00:00:00
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
PART=${PART:-batch}; TIME=${TIME:-15-00:00:00}; DRY=${DRY:-0}; BIN=build/neat_snn_F1s; B=runs_cluster/F0_optuna20_ant
[ ! -f $B/MOVIDO_A_MULLO.txt ] || { echo "el estudio sigue en mullo (scripts_mullo_ant.sh); no reanudarlo aqui"; exit 1; }
if squeue -u "$USER" -h -o '%j' | grep -qE '^(F0_optuna20_ant|opt20_ant)'; then echo "ya hay un trabajo del Optuna de Ant en la cola"; exit 1; fi
F=$(fenotipo ant); F="${F/--pop 150/--pop 20} --target-species 2"
mkdir -p logs; T=logs/tasks_opt20_ant_$(date +%Y%m%d_%H%M%S).txt; : > "$T"
for d in $B/t*/mjant_h0/static/s*; do
  [ -f "$d/best_genome.txt" ] && continue
  [ -s "$d/checkpoint.txt" ] || { echo "sin punto de control: $d"; exit 1; }
  p=$(tr -d ' \n' < "${d%%/mjant_h0*}/probs.txt")
  echo "$BIN $F --test-every 50 --checkpoint-every 50 --selector static --probs $p --seed ${d##*/s} --gens 3750 --threads 2 --out $d --quiet" >> "$T"
done
n=$(wc -l < "$T"); echo "corridas a medias: $n"; [ "$n" -gt 0 ] || { echo "nada a medias: usar scripts_slurm_f0_optuna20.sh"; exit 1; }
if [ "$DRY" = 1 ]; then head -1 "$T"; rm -f "$T"; ROBOTS=ant PAR=8 THREADS=2 BIN=$BIN PART=$PART TIME=$TIME DRY=1 bash scripts_slurm_f0_optuna20.sh; exit 0; fi
jid=$(sbatch --parsable --job-name=opt20_ant --array=0-$((n - 1)) --cpus-per-task=2 --mem-per-cpu=1G --time="$TIME" --partition="$PART" \
      --output="logs/opt20_ant_%A_%a.out" --export=ALL,TASKS="$T",ROOT="$ROOT" scripts_slurm_job.sh)
echo "corridas a medias: trabajo $jid"
ROBOTS=ant PAR=8 THREADS=2 BIN=$BIN PART=$PART TIME=$TIME AFTER=$jid bash scripts_slurm_f0_optuna20.sh
