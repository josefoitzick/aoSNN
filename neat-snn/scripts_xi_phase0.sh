#!/bin/bash
# FASE 0 EN xi, TODO DE UNA VEZ (2026-11-07 22:00). Cancela todos los jobs del usuario, borra lo parcial de la grilla y lanza limpio:
#   1) grilla lector x ganancia de péndulo (batch) y Ant (GPU: ganancias 10/20/40; batch: 80/160)            -> scripts_xi_grid.sh
#   2) calibración v0 de obs-norm de Hopper y Walker2d con observación completa (static sin normalizar)       -> scripts_xi_calib.sh launch
#   3) job dependiente (afterok de las dos calibraciones): construye data/obsnorm/mj{hopper,walker}_h0.txt y lanza la grilla de Hopper y Walker
# Reparto de núcleos (batch 128 + GPU 96): Ant GPU 24x4, Ant batch 10x4, péndulo 12x2, calibraciones 10x2 + 10x2 -> al terminar éstas, Hopper 12x2 y Walker 12x2.
#   bash scripts_xi_phase0.sh          (DRY=1 sólo muestra)
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
DRY=${DRY:-0}
run() { echo "+ $*"; [ "$DRY" = 1 ] || eval "$@"; }
echo "== 0. cancelar todo lo del usuario en xi y limpiar"
run "scancel -u \$USER; sleep 5"
run "rm -rf runs_cluster/G_* runs_cluster/CAL_* runs_cluster/_descartadas_P build/neat_snn_G"
run "cp build/neat_snn build/neat_snn_G"
echo "== 1. grilla: péndulo (batch) y Ant (GPU + batch)"
run "DRY=$DRY PARTITION=GPU ROBOTS=ant GAINS='10 20 40' MAXCONC_ant=24 bash scripts_xi_grid.sh"
run "DRY=$DRY ROBOTS=ant GAINS='80 160' MAXCONC_ant=10 bash scripts_xi_grid.sh"
run "DRY=$DRY ROBOTS=idp MAXCONC_idp=12 bash scripts_xi_grid.sh"
echo "== 2. calibración de Hopper y Walker2d (observación completa, sin normalizar)"
if [ "$DRY" = 1 ]; then echo "+ bash scripts_xi_calib.sh launch (ids simulados)"; JH=111; JW=222; else
  out=$(ROBOTS="hopper walker" MAXCONC=10 bash scripts_xi_calib.sh launch); echo "$out"
  JH=$(echo "$out" | awk '/array/{print $2}' | sed -n 1p); JW=$(echo "$out" | awk '/array/{print $2}' | sed -n 2p)
  [ -n "$JH" ] && [ -n "$JW" ] || { echo "no obtuve los ids de las calibraciones"; exit 1; }
fi
echo "== 3. job dependiente: build de obs-norm + grilla de Hopper y Walker (afterok $JH:$JW)"
run "sbatch --parsable --job-name=neat_CAL_build --dependency=afterok:$JH:$JW --cpus-per-task=2 --mem-per-cpu=1G --time=01:00:00 --output=logs/CAL_build_%j.out --wrap=\"cd $ROOT && bash scripts_xi_calib.sh build && MAXCONC_hopper=12 MAXCONC_walker=12 ROBOTS='hopper walker' bash scripts_xi_grid.sh\""
echo "== estado"
run "sleep 20; squeue -u \$USER -h -o '%j %T %R' | sort | uniq -c"
echo "Mañana: squeue -u \$USER -h -o '%j %T' | sort | uniq -c; ls runs_cluster/G_*/*/static/s*/best_genome.txt | wc -l; grep -E 'variables|sd' logs/CAL_build_*.out"
