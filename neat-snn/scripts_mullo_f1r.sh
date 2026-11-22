#!/bin/bash
# FASE 1, exploración «partida mala» (decisión del autor 2026-11-20; regla en docs/metodologia-aos.md §13, escrita antes de lanzar).
# ¿Un AOS sin estado que PARTE de una mezcla mala de operadores se recupera? Cada mezcla mala corre fija (--selector static) y con
# 5 AOS (pm, ap, mw; los bandidos tipo frrmab no tienen mezcla inicial: su brazo de F1B ya es su resultado) partiendo de ella (--probs <mezcla>), mismo fenotipo congelado, población 150, cruce 0.75, 1000 gens.
# Mezclas (pruebas del Optuna v1 de tasas, results/optuna_<robot>.csv; las mismas en los 3 robots):
#   mala6 = prueba 6: mala en los tres (a g300, vs 1/11: péndulo ×0.42, Hopper ×0.78, Walker ×0.67)
#   mala7 = prueba 7: la peor del péndulo (×0.12) y normal en Hopper y Walker (×1.05, ×1.13): nadie sabe de antemano cuál es mala
# Semillas 501–510 = las de F1B, misma máquina: ref_uniforme de F1B queda pareada como nivel de referencia.
# Carpetas runs_cluster/F1R_<robot>/<env>/<mezcla>__<brazo>/s<semilla>. Relanzar = reanudar. Concurrencia en caliente: logs/jobs_F1R.
#   bash scripts_mullo_f1r.sh     DRY=1 sólo cuenta   JOBS=100   humo: SMOKE=1 GENS=2 S0=1 S1=1 bash scripts_mullo_f1r.sh
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; GENS=${GENS:-1000}; DRY=${DRY:-0}; JOBS=${JOBS:-100}; ROBOTS=${ROBOTS:-idp hopper walker}
PFX=F1R; [ "${SMOKE:-0}" = 1 ] && PFX=F1Rsmoke
MIXES=${MIXES:-mala6 mala7}; ARMS=${ARMS:-fija pm_ranklin_p02 pm_ext_p02 ap_ranklin_b08 mw_ranklin_e1 mw_rank_e2}
mix() {   # orden: perturb_w reassign_w add_conn add_node toggle flip neuron_type i_offset tau del_conn del_node
  case $1 in
    mala6) echo "0.012430,0.011960,0.103392,0.143544,0.240768,0.006937,0.010290,0.421035,0.004999,0.038711,0.005934" ;;
    mala7) echo "0.061790,0.301911,0.025921,0.017043,0.064718,0.068318,0.048131,0.045951,0.004999,0.303443,0.057775" ;;
    *) echo "mezcla desconocida: $1" >&2; exit 1 ;;
  esac
}
arm_flags() {   # mismos flags que los brazos homónimos de scripts_mullo_f1b.sh
  case $1 in
    fija)            echo "--selector static" ;;
    pm_ranklin_p02)  echo "--selector pm --pmin 0.02 --aos-window 300 --credit rank --lineage 3" ;;
    ap_ranklin_b08)  echo "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3" ;;
    mw_ranklin_e1)   echo "--selector mw --eta 1 --credit rank --lineage 3" ;;
    mw_rank_e2)      echo "--selector mw --eta 2 --credit rank" ;;
    pm_ext_p02)      echo "--selector pm --pmin 0.02 --aos-window 300 --credit raw --extreme" ;;
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac
}
mkdir -p logs runs_cluster
ts=$(date +%Y%m%d_%H%M%S); tasks=logs/tasks_${PFX}_$ts.txt
for seed in $(seq "${S0:-501}" "${S1:-510}"); do               # semilla por fuera: todas las celdas avanzan parejas
  for r in $ROBOTS; do
    fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
    for m in $MIXES; do for arm in $ARMS; do
      d=runs_cluster/${PFX}_$r/$env/${m}__$arm/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "$BIN $fl --test-every 50 --checkpoint-every 50 $(arm_flags "$arm") --probs $(mix "$m") --seed $seed --gens $GENS --threads 2 --out $d --quiet"
    done; done
  done
done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') $PFX: $n corridas ($MIXES × $(echo $ARMS | wc -w) brazos × $ROBOTS × semillas ${S0:-501}–${S1:-510}, $GENS gens), $JOBS a la vez × 2 hebras"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then head -n 1 "$tasks" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$tasks"; exit 0; fi
sess=$PFX; echo "$JOBS" > logs/jobs_$sess
tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$ts.txt < $tasks > logs/${sess}.out 2>&1"
[ "$PFX" = F1R ] && echo "fecha=$(date '+%F %T') paso=F1R_partida_mala maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS semillas=${S0:-501}-${S1:-510} robots=\"$ROBOTS\" mezclas=\"$MIXES\" brazos=\"$ARMS\"" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux $sess. Avance: ls runs_cluster/${PFX}_*/*/*/s*/best_genome.txt | wc -l (meta $n)"
