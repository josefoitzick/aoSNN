#!/bin/bash
# Fase 1 — exploración de PALANCAS de los AOS sin estado, ronda 1, en xi (docs/metodologia-aos.md §5c; exploratorio).
# Cada brazo cambia UNA cosa respecto de la configuración de la prueba de métodos (§5); se repiten en xi las cuatro bases y 1/11
# para comparar dentro de la misma máquina. Caso 1 (todos desde 1/11), péndulo/Hopper/Walker, semillas 201–210, 300 generaciones,
# fenotipo congelado, binario neat_snn_F1s. Relanzar = reanudar.
# Brazos extra (no están en la lista por defecto): mw_ext, pm_ext (crédito por valor extremo), p. ej. TAG=r1c ARMS="mw_ext pm_ext".
#   bash scripts_xi_f1_palancas.sh        DRY=1 sólo cuenta    MAXCONC=64    PART=batch,GPU    ARMS="..."    TAG=r1
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; GENS=300; DRY=${DRY:-0}; TIME=${TIME:-24:00:00}; MAXCONC=${MAXCONC:-64}; PART=${PART:-batch,GPU}; TAG=${TAG:-r1}
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
for m in "31a0ebb579af2801e73db28374d8cebb mjidp" "a8b1383af6d01db2c29f5e8e5fc84b52 mjhopper_h0" "80885ae8b09bfad59e004342ca61da35 mjwalker_h0"; do
  set -- $m; [ "$(md5sum data/obsnorm/$2_v2.txt | cut -d' ' -f1)" = "$1" ] || { echo "calibración v2 de $2 distinta de la de mullo"; exit 1; }
done
MW="--selector mw --prior uniform"; FR="--selector frrmab --decay 1"; PM="--selector pm --prior uniform"; RP="--selector recpm --prior uniform"
arm_flags() {
  case $1 in
    uniform)       echo "--selector uniform" ;;
    mw_base)       echo "$MW --credit rank --lineage 3" ;;
    mw_eta05)      echo "$MW --credit rank --lineage 3 --eta 0.5" ;;
    mw_eta2)       echo "$MW --credit rank --lineage 3 --eta 2" ;;
    mw_pmin02)     echo "$MW --credit rank --lineage 3 --pmin 0.02" ;;
    mw_raw)        echo "$MW --credit raw --lineage 3" ;;
    mw_nolin)      echo "$MW --credit rank --lineage 0" ;;
    frrmab_base)   echo "$FR --ucb-c 1 --aos-window 300" ;;
    frrmab_c03)    echo "$FR --ucb-c 0.3 --aos-window 300" ;;
    frrmab_c3)     echo "$FR --ucb-c 3 --aos-window 300" ;;
    frrmab_w150)   echo "$FR --ucb-c 1 --aos-window 150" ;;
    frrmab_w600)   echo "$FR --ucb-c 1 --aos-window 600" ;;
    pm_base)       echo "$PM --pmin 0.02 --aos-window 300" ;;
    pm_pmin005)    echo "$PM --pmin 0.005 --aos-window 300" ;;
    pm_pmin05)     echo "$PM --pmin 0.05 --aos-window 300" ;;
    pm_rank)       echo "$PM --pmin 0.02 --aos-window 300 --credit rank" ;;
    recpm_base)    echo "$RP --recpm-gamma 0.46 --pmin 0.02" ;;
    recpm_g08)     echo "$RP --recpm-gamma 0.8 --pmin 0.02" ;;
    recpm_pmin005) echo "$RP --recpm-gamma 0.46 --pmin 0.005" ;;
    mw_ext)        echo "$MW --credit raw --lineage 3 --extreme" ;;          # crédito por valor extremo: mejor salto de la ventana
    pm_ext)        echo "$PM --pmin 0.02 --aos-window 300 --extreme" ;;
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac
}
ARMS=${ARMS:-uniform mw_base mw_eta05 mw_eta2 mw_pmin02 mw_raw mw_nolin frrmab_base frrmab_c03 frrmab_c3 frrmab_w150 frrmab_w600 pm_base pm_pmin005 pm_pmin05 pm_rank recpm_base recpm_g08 recpm_pmin005}
mkdir -p logs runs_cluster
tasks=logs/tasks_F1_palancas_${TAG}_$(date +%Y%m%d_%H%M%S).txt
for seed in $(seq "${S0:-201}" "${S1:-210}"); do          # semilla por fuera: grilla balanceada en todo momento
  for r in ${ROBOTS:-walker hopper idp}; do
    fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
    for arm in $ARMS; do
      d=runs_cluster/F1_palancas_$r/$env/$arm/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "$BIN $fl --test-every 50 --checkpoint-every 50 $(arm_flags "$arm") --seed $seed --gens $GENS --threads 2 --out $d --quiet"
    done
  done
done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') F1 palancas [$TAG]: $n corridas ($PART, $MAXCONC simultáneas × 2 hebras, $GENS generaciones)"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1p;2p' "$tasks"; rm -f "$tasks"; exit 0; fi
sbatch --parsable --job-name="F1_palancas_$TAG" --array=0-$((n - 1))%"$MAXCONC" --cpus-per-task=2 --mem-per-cpu=1G --time="$TIME" \
       --partition="$PART" --output="logs/F1_palancas_${TAG}_%A_%a.out" --export=ALL,TASKS="$tasks",ROOT="$ROOT" scripts_slurm_job.sh
echo "fecha=$(date '+%F %T') paso=palancas_$TAG maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS brazos=\"$ARMS\"" >> runs_cluster/F1_PROVENANCE_xi.txt
echo "Avance: ls runs_cluster/F1_palancas_*/*/*/s*/best_genome.txt 2>/dev/null | wc -l   (meta $n)"
echo "Tabla:  python3 analysis/f1_metodos.py --prefix F1_palancas --out results/f1_palancas_xi.csv"
