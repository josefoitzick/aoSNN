#!/bin/bash
# Sensibilidad a la mezcla de operadores (fase 0, pedido del autor 2026-11-17): ¿en qué configuración de NEAT la mezcla fija de tasas
# cambia de verdad el resultado? Sólo NEAT clásico (tasas fijas, --selector static), ningún AOS. Se elige la configuración ANTES de
# rehacer el caso 2 y de cualquier AOS, con la regla escrita en docs/metodologia-aos.md §9.
#   configuraciones: base (cruce 0.75, 11 operadores) · fino (+ perturb_w_fine, 1–2 pesos con σ 0.5) · sincruce (cruce 0) · fino_sincruce
#                    · pob50 (población 50 en vez de 150: menos hijos por generación; un tercio de las evaluaciones)
#                    · cruce05 (cruce 0.5: bajado, no eliminado; corre en mullo con scripts_mullo_s0_sens.sh)
#                    · pob30 (población 30 con 2 especies, 2500 gens = mismas evaluaciones que la base; mullo). Ojo: pob50 deja target_species 10
#   mezclas fijas:   uniforme (1/n) · defecto (tasas del proyecto) · pesos (cargada a operadores de pesos) · estructura (cargada a topología)
#   robots péndulo y Hopper · 500 generaciones · semillas 301–310 (disjuntas de 101–140, 201–240 y de las de Optuna) · examen de 100.
# Carpetas runs_cluster/S0_sens_<robot>/<env>/<config>__<mezcla>/s<semilla>. Relanzar = reanudar.
#   Observación parcial: PREFIX=S0P_sens CONFIGS=base ROBOTS="idp_p hopper_p walker_p" bash scripts_xi_s0_sens.sh  (Ant aparte: ROBOTS=ant_p PART=GPU)
#   bash scripts_xi_s0_sens.sh     DRY=1 sólo cuenta   AFTER=<jobid>   MAXCONC=64   ROBOTS="idp hopper"   S0=301 S1=310   GENS=500
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=${BIN:-build/neat_snn_F1s}; GENS=${GENS:-500}; DRY=${DRY:-0}; TIME=${TIME:-48:00:00}; MAXCONC=${MAXCONC:-64}; PART=${PART:-batch}
ROBOTS=${ROBOTS:-idp hopper}; AFTER=${AFTER:-}; PREFIX=${PREFIX:-S0_sens}
THR=0; for r in $ROBOTS; do t=2; case $r in ant|ant_p) t=4 ;; esac
  [ "$THR" -eq 0 ] || [ "$THR" -eq "$t" ] || { echo "Ant (4 hebras) se lanza aparte de los otros robots (2 hebras)"; exit 1; }; THR=$t; done
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
FINE=0.25   # tasa del operador fino cuando la configuración lo incluye
# orden de los 11: perturb_w reassign_w add_conn add_node toggle flip neuron_type i_offset tau del_conn del_node [+ perturb_w_fine]
mix() {        # mix <mezcla> <con_fino 0|1>
  case "$1:$2" in
    uniforme:0)   echo "1,1,1,1,1,1,1,1,1,1,1" ;;
    uniforme:1)   echo "1,1,1,1,1,1,1,1,1,1,1,1" ;;
    defecto:0)    echo "0.50,0.10,0.12,0.05,0.03,0.04,0.05,0.05,0.03,0.02,0.01" ;;
    defecto:1)    echo "0.25,0.10,0.12,0.05,0.03,0.04,0.05,0.05,0.03,0.02,0.01,0.25" ;;
    pesos:0)      echo "0.40,0.20,0.03,0.02,0.02,0.02,0.02,0.15,0.10,0.02,0.02" ;;
    pesos:1)      echo "0.20,0.20,0.03,0.02,0.02,0.02,0.02,0.15,0.10,0.02,0.02,0.20" ;;
    estructura:0) echo "0.05,0.03,0.25,0.15,0.10,0.10,0.07,0.03,0.02,0.10,0.10" ;;
    estructura:1) echo "0.03,0.03,0.25,0.15,0.10,0.10,0.07,0.03,0.02,0.10,0.10,0.02" ;;
  esac
}
cfg_flags() {  # cfg_flags <config> -> "flags con_fino"
  case $1 in
    base)          echo "--crossover 0.75|0" ;;
    fino)          echo "--crossover 0.75 --fine-rate $FINE --fine-sigma 0.5|1" ;;
    sincruce)      echo "--crossover 0|0" ;;
    fino_sincruce) echo "--crossover 0 --fine-rate $FINE --fine-sigma 0.5|1" ;;
    pob50)         echo "--crossover 0.75|0" ;;           # población 50 en vez de 150 (se reemplaza en las flags del fenotipo)
    cruce05)       echo "--crossover 0.5|0" ;;            # cruce bajado, no eliminado (mullo, 2026-11-18)
    pob30)         echo "--crossover 0.75 --target-species 2|0" ;;   # población 30, 2 especies (~15 por especie como 150/10); correr con GENS=2500 = mismas evaluaciones que 150 × 500
  esac
}
CONFIGS=${CONFIGS:-base fino sincruce fino_sincruce pob50}; MIXES=${MIXES:-uniforme defecto pesos estructura}
mkdir -p logs runs_cluster
tasks=logs/tasks_${PREFIX}_$(date +%Y%m%d_%H%M%S).txt
for seed in $(seq "${S0:-301}" "${S1:-310}"); do          # semilla por fuera: todas las celdas avanzan parejas
  for r in $ROBOTS; do
    fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
    for c in $CONFIGS; do
      cf=$(cfg_flags "$c"); cflags=${cf%|*}; fine=${cf#*|}; pfl=$fl
      [ "$c" = pob50 ] && pfl=${fl/--pop 150/--pop 50}
      [ "$c" = pob30 ] && pfl=${fl/--pop 150/--pop 30}
      for m in $MIXES; do
        d=runs_cluster/${PREFIX}_$r/$env/${c}__$m/s$seed
        [ -f "$d/best_genome.txt" ] && continue
        echo "$BIN $pfl $cflags --test-every 50 --checkpoint-every 50 --selector static --probs $(mix "$m" "$fine") --seed $seed --gens $GENS --threads $THR --out $d --quiet"
      done
    done
  done
done > "$tasks"
n=$(wc -l < "$tasks")
if [ -n "${EMIT:-}" ]; then mv "$tasks" "$EMIT"; echo "$n"; exit 0; fi   # sólo genera la lista de tareas (lanzador de mullo)
echo "$(date '+%F %T') S0 sensibilidad: $n corridas ($ROBOTS; $CONFIGS × $MIXES; $PART, $MAXCONC simultáneas × $THR hebras, $GENS generaciones)"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1p;6p' "$tasks" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$tasks"; exit 0; fi
dep=(); [ -n "$AFTER" ] && dep=(--dependency="afterany:$AFTER")
jid=$(sbatch --parsable --job-name=$PREFIX --array=0-$((n - 1))%"$MAXCONC" --cpus-per-task=$THR --mem-per-cpu=1G --time="$TIME" \
       --partition="$PART" "${dep[@]}" --output="logs/${PREFIX}_%A_%a.out" --export=ALL,TASKS="$tasks",ROOT="$ROOT" scripts_slurm_job.sh)
echo "trabajo $jid"
echo "fecha=$(date '+%F %T') paso=$PREFIX robots=\"$ROBOTS\" maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS configs=\"$CONFIGS\" mezclas=\"$MIXES\" trabajo=$jid" >> runs_cluster/F0_PROVENANCE_xi.txt
echo "Avance: ls runs_cluster/${PREFIX}_*/*/*/s*/best_genome.txt 2>/dev/null | wc -l   (meta $n de este envío)"
echo "Lectura: python3 analysis/s0_sens.py --prefix $PREFIX"
