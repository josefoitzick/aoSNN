#!/bin/bash
# FASE 1 DESDE CERO — búsqueda bruta de AOS sin estado (decisión del autor 2026-11-19: "probar todo lo posible", luego el mejor pasa a
# Optuna). Fenotipo congelado, observación completa, NEAT con cruce 0.75 y población 150; TODOS parten de 1/11 (caso 1) por el mismo
# camino del código (--probs 1/11); referencias fijas en la misma máquina y semillas: ref_uniforme (= caso 1) y ref_defecto.
# Robots péndulo, Hopper, Walker (Ant sólo finalistas); 1000 gens; semillas 501–510 (nuevas). Carpetas runs_cluster/F1B_<robot>/<env>/<brazo>/s<semilla>.
#   bash scripts_mullo_f1b.sh       DRY=1 sólo cuenta    JOBS=175    ROBOTS="idp hopper walker"   S0=501 S1=510   GENS=1000
#   humo: SMOKE=1 GENS=2 ROBOTS=hopper S0=1 S1=1 bash scripts_mullo_f1b.sh   (carpetas F1Bsmoke_*)
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; GENS=${GENS:-1000}; DRY=${DRY:-0}; JOBS=${JOBS:-175}; ROBOTS=${ROBOTS:-idp hopper walker}; THR=${THR:-2}   # THR=4 para Ant
PFX=F1B; [ "${SMOKE:-0}" = 1 ] && PFX=F1Bsmoke
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
arm_flags() {
  case $1 in
    ref_uniforme)      echo "--selector static" ;;
    ref_defecto)       echo "--selector static --probs 0.50,0.10,0.12,0.05,0.03,0.04,0.05,0.05,0.03,0.02,0.01" ;;
    pm_raw_p02)        echo "--selector pm --pmin 0.02 --aos-window 300 --credit raw" ;;
    pm_raw_p05)        echo "--selector pm --pmin 0.05 --aos-window 300 --credit raw" ;;
    pm_rank_p02)       echo "--selector pm --pmin 0.02 --aos-window 300 --credit rank" ;;
    pm_rank_p05)       echo "--selector pm --pmin 0.05 --aos-window 300 --credit rank" ;;
    pm_ranklin_p02)    echo "--selector pm --pmin 0.02 --aos-window 300 --credit rank --lineage 3" ;;
    pm_ranklin_p05)    echo "--selector pm --pmin 0.05 --aos-window 300 --credit rank --lineage 3" ;;
    pm_ext_p02)        echo "--selector pm --pmin 0.02 --aos-window 300 --credit raw --extreme" ;;
    pm_ext_p05)        echo "--selector pm --pmin 0.05 --aos-window 300 --credit raw --extreme" ;;
    ap_raw_b03)        echo "--selector ap --pmin 0.02 --beta 0.3 --aos-window 300 --credit raw" ;;
    ap_raw_b08)        echo "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit raw" ;;
    ap_rank_b03)       echo "--selector ap --pmin 0.02 --beta 0.3 --aos-window 300 --credit rank" ;;
    ap_rank_b08)       echo "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank" ;;
    ap_ranklin_b03)    echo "--selector ap --pmin 0.02 --beta 0.3 --aos-window 300 --credit rank --lineage 3" ;;
    ap_ranklin_b08)    echo "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3" ;;
    mw_raw_e1)         echo "--selector mw --eta 1 --credit raw" ;;
    mw_raw_e2)         echo "--selector mw --eta 2 --credit raw" ;;
    mw_rank_e1)        echo "--selector mw --eta 1 --credit rank" ;;
    mw_rank_e2)        echo "--selector mw --eta 2 --credit rank" ;;
    mw_ranklin_e1)     echo "--selector mw --eta 1 --credit rank --lineage 3" ;;
    mw_ranklin_e2)     echo "--selector mw --eta 2 --credit rank --lineage 3" ;;
    mw_ext_e1)         echo "--selector mw --eta 1 --credit raw --extreme" ;;
    mw_ext_e2)         echo "--selector mw --eta 2 --credit raw --extreme" ;;
    ucb_raw_c05)       echo "--selector ucb --ucb-c 0.5 --aos-window 300 --credit raw" ;;
    ucb_raw_c2)        echo "--selector ucb --ucb-c 2 --aos-window 300 --credit raw" ;;
    ucb_rank_c05)      echo "--selector ucb --ucb-c 0.5 --aos-window 300 --credit rank" ;;
    ucb_rank_c2)       echo "--selector ucb --ucb-c 2 --aos-window 300 --credit rank" ;;
    frrmab_c03_w150)   echo "--selector frrmab --ucb-c 0.3 --decay 1 --aos-window 150" ;;
    frrmab_c03_w300)   echo "--selector frrmab --ucb-c 0.3 --decay 1 --aos-window 300" ;;
    frrmab_c1_w150)    echo "--selector frrmab --ucb-c 1 --decay 1 --aos-window 150" ;;
    frrmab_c1_w300)    echo "--selector frrmab --ucb-c 1 --decay 1 --aos-window 300" ;;
    aucmab_c01)        echo "--selector aucmab --ucb-c 0.1 --decay 0.5 --aos-window 300" ;;
    aucmab_c05)        echo "--selector aucmab --ucb-c 0.5 --decay 0.5 --aos-window 300" ;;
    faucmab_c01)       echo "--selector faucmab --ucb-c 0.1 --decay 0.5 --aos-window 300" ;;
    faucmab_c05)       echo "--selector faucmab --ucb-c 0.5 --decay 0.5 --aos-window 300" ;;
    dyts_c100)         echo "--selector dyts --ts-cap 100" ;;
    dyts_c1000)        echo "--selector dyts --ts-cap 1000" ;;
    recpm_g046)        echo "--selector recpm --recpm-gamma 0.46 --pmin 0.02" ;;
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac
}
ARMS=${ARMS:-ref_uniforme ref_defecto pm_raw_p02 pm_raw_p05 pm_rank_p02 pm_rank_p05 pm_ranklin_p02 pm_ranklin_p05 pm_ext_p02 pm_ext_p05 ap_raw_b03 ap_raw_b08 ap_rank_b03 ap_rank_b08 ap_ranklin_b03 ap_ranklin_b08 mw_raw_e1 mw_raw_e2 mw_rank_e1 mw_rank_e2 mw_ranklin_e1 mw_ranklin_e2 mw_ext_e1 mw_ext_e2 ucb_raw_c05 ucb_raw_c2 ucb_rank_c05 ucb_rank_c2 frrmab_c03_w150 frrmab_c03_w300 frrmab_c1_w150 frrmab_c1_w300 aucmab_c01 aucmab_c05 faucmab_c01 faucmab_c05 dyts_c100 dyts_c1000 recpm_g046}
mkdir -p logs runs_cluster
ts=$(date +%Y%m%d_%H%M%S); tasks=logs/tasks_${PFX}_$ts.txt
for seed in $(seq "${S0:-501}" "${S1:-510}"); do               # semilla por fuera: todos los brazos avanzan parejos
  for r in $ROBOTS; do
    fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
    for arm in $ARMS; do
      d=runs_cluster/${PFX}_$r/$env/$arm/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      af=$(arm_flags "$arm"); probs="--probs $UNI"; [[ "$af" == *"--probs"* ]] && probs=""
      echo "$BIN $fl --test-every 50 --checkpoint-every 50 $af $probs --seed $seed --gens $GENS --threads $THR --out $d --quiet"
    done
  done
done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') $PFX: $n corridas ($(echo $ARMS | wc -w) brazos × $ROBOTS × semillas ${S0:-501}–${S1:-510}, $GENS gens), $JOBS a la vez × $THR hebras"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then head -n 1 "$tasks" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$tasks"; exit 0; fi
sess=${SESS:-$PFX}; echo "$JOBS" > logs/jobs_$sess
tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$ts.txt < $tasks > logs/${sess}.out 2>&1"
[ "$PFX" = F1B ] && echo "fecha=$(date '+%F %T') paso=F1B_busqueda_bruta maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS semillas=${S0:-501}-${S1:-510} robots=\"$ROBOTS\" brazos=$(echo $ARMS | wc -w)" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux $sess. Avance: ls runs_cluster/${PFX}_*/*/*/s*/best_genome.txt | wc -l (meta $n)"
