#!/bin/bash
# Escalera de población (fase 0, segunda condición; decisión del autor 2026-11-20; regla en docs/metodologia-aos.md §12).
# ¿La mezcla fija de operadores importa más cuando NEAT tiene menos hijos por generación?
#   población 150 (10 especies, estándar) · 30 (2 especies) · 20 (2 especies), con las MISMAS evaluaciones (150 000):
#   1000 / 5000 / 7500 generaciones. Mezclas fijas uniforme (1/11) · defecto · pesos · estructura. Péndulo, Hopper, Walker
#   (observación completa, fenotipo congelado, cruce 0.75, 11 operadores). Semillas 601–620. Examen de 100 episodios nuevos.
# Cualquier cluster SLURM (un array; 2 hebras por corrida). Relanzar = reanudar (salta las corridas con best_genome.txt).
#   PART=<partición> bash scripts_slurm_s0_pob.sh        DRY=1 sólo cuenta    MAXCONC=150    TIME=72:00:00    MODULES="gcc cmake"
#   POPS="150 30 20"  ROBOTS="idp hopper walker"  MIXES="uniforme defecto pesos estructura"  S0=601 S1=620
# Carpetas runs_cluster/S0POB_<robot>/<env>/pob<N>__<mezcla>/s<semilla>. Lectura: python3 analysis/s0_sens.py --prefix S0POB
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
DRY=${DRY:-0}; TIME=${TIME:-72:00:00}; MAXCONC=${MAXCONC:-150}; PART=${PART:-}; AFTER=${AFTER:-}; THR=2
POPS=${POPS:-150 30 20}; ROBOTS=${ROBOTS:-idp hopper walker}; MIXES=${MIXES:-uniforme defecto pesos estructura}; PREFIX=${PREFIX:-S0POB}
# binario de la campaña: copia congelada del compilado en esta máquina (no se recompila encima a mitad de campaña)
BIN=${BIN:-build/neat_snn_S0POB}
if [ ! -x "$BIN" ]; then src=build/neat_snn_F1s; [ -x "$src" ] || src=build/neat_snn; [ -x "$src" ] || { echo "falta build/neat_snn: correr scripts_cluster_setup.sh"; exit 1; }; cp "$src" "$BIN"; fi
for e in mjidp mjhopper_h0 mjwalker_h0; do [ -s data/obsnorm/${e}_v2.txt ] || { echo "falta la calibración data/obsnorm/${e}_v2.txt"; exit 1; }; done
mix() {   # orden: perturb_w reassign_w add_conn add_node toggle flip neuron_type i_offset tau del_conn del_node
  case $1 in
    uniforme)   echo "1,1,1,1,1,1,1,1,1,1,1" ;;
    defecto)    echo "0.50,0.10,0.12,0.05,0.03,0.04,0.05,0.05,0.03,0.02,0.01" ;;
    pesos)      echo "0.40,0.20,0.03,0.02,0.02,0.02,0.02,0.15,0.10,0.02,0.02" ;;
    estructura) echo "0.05,0.03,0.25,0.15,0.10,0.10,0.07,0.03,0.02,0.10,0.10" ;;
    *) echo "mezcla desconocida: $1" >&2; exit 1 ;;
  esac
}
popcfg() {  # popcfg <población> -> "generaciones especies"   (población × generaciones = 150 000 evaluaciones)
  case $1 in 150) echo "1000 10" ;; 30) echo "5000 2" ;; 20) echo "7500 2" ;; *) echo "población no prevista: $1" >&2; exit 1 ;; esac
}
mkdir -p logs runs_cluster
tasks=logs/tasks_${PREFIX}_$(date +%Y%m%d_%H%M%S).txt
for seed in $(seq "${S0:-601}" "${S1:-620}"); do            # semilla por fuera: todas las celdas avanzan parejas
  for r in $ROBOTS; do
    fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
    for p in $POPS; do
      set -- $(popcfg "$p"); gens=$1; nsp=$2
      for m in $MIXES; do
        d=runs_cluster/${PREFIX}_$r/$env/pob${p}__$m/s$seed
        [ -f "$d/best_genome.txt" ] && continue
        echo "$BIN ${fl/--pop 150/--pop $p} --target-species $nsp --crossover 0.75 --test-every $((gens / 20)) --checkpoint-every $((gens / 20)) --selector static --probs $(mix "$m") --seed $seed --gens $gens --threads $THR --out $d --quiet"
      done
    done
  done
done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') $PREFIX escalera de población: $n corridas ($ROBOTS; poblaciones $POPS; $MIXES; semillas ${S0:-601}–${S1:-620}), $MAXCONC a la vez × $THR hebras"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1p;5p;9p' "$tasks" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$tasks"; exit 0; fi
[ -n "$PART" ] || { echo "falta PART=<partición de SLURM> (ver: sinfo -s)"; rm -f "$tasks"; exit 1; }
dep=(); [ -n "$AFTER" ] && dep=(--dependency="afterany:$AFTER")
jid=$(sbatch --parsable --job-name="$PREFIX" --array=0-$((n - 1))%"$MAXCONC" --cpus-per-task=$THR --mem-per-cpu=1G --time="$TIME" \
       --partition="$PART" "${dep[@]}" --output="logs/${PREFIX}_%A_%a.out" --export=ALL,TASKS="$tasks",ROOT="$ROOT" scripts_slurm_job.sh)
echo "trabajo $jid"
echo "fecha=$(date '+%F %T') paso=$PREFIX maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) poblaciones=\"$POPS\" robots=\"$ROBOTS\" mezclas=\"$MIXES\" semillas=${S0:-601}-${S1:-620} trabajo=$jid" >> runs_cluster/S0POB_PROVENANCE.txt
echo "Avance: ls runs_cluster/${PREFIX}_*/*/*/s*/best_genome.txt 2>/dev/null | wc -l   (meta $n)"
echo "Lectura: python3 analysis/s0_sens.py --prefix $PREFIX"
