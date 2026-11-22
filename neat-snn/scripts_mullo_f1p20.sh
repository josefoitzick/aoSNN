#!/bin/bash
# FASE 1, segunda condición — búsqueda bruta de AOS sin estado con POBLACIÓN 20 (decisión del autor 2026-11-21; regla en
# docs/metodologia-aos.md §14, escrita antes de lanzar). Idéntica a F1B (scripts_mullo_f1b.sh: mismos 37 AOS, mismos flags, todos
# desde 1/11) cambiando sólo la población: 20 individuos, 2 especies, 7500 generaciones = las mismas 150 000 evaluaciones que
# 150 × 1000 (igual que la escalera de ranokau, scripts_slurm_s0_pob.sh). Fenotipo congelado, cruce 0.75, 11 operadores.
# Referencias fijas en la misma máquina: ref_uniforme (1/11), ref_defecto, ref_pesos, ref_estructura (las 4 mezclas de ranokau),
# con 20 semillas (701–720) y PRIMERO en la cola; los AOS con 10 semillas (701–710).
# Carpetas runs_cluster/F1P20_<robot>/<env>/<brazo>/s<semilla>. Relanzar = reanudar. Concurrencia en caliente: logs/jobs_F1P20.
#   bash scripts_mullo_f1p20.sh    DRY=1 sólo cuenta   JOBS=250   humo: SMOKE=1 GENS=20 S0=1 S1=1 R1=1 bash scripts_mullo_f1p20.sh
# Lectura: ~/neat-venv/bin/python analysis/f1_metodos.py --prefix F1P20 --ref ref_uniforme   (y --ref ref_pesos)
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; POP=20; NSP=2; GENS=${GENS:-7500}; DRY=${DRY:-0}; JOBS=${JOBS:-250}; ROBOTS=${ROBOTS:-idp hopper walker}
PFX=F1P20; [ "${SMOKE:-0}" = 1 ] && PFX=F1P20smoke
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
eval "$(sed -n '/^arm_flags() {/,/^}/p' scripts_mullo_f1b.sh)"        # los brazos de F1B, sin copiarlos: mismos flags por construcción
AOS=$(sed -n 's/^ARMS=${ARMS:-\(.*\)}$/\1/p' scripts_mullo_f1b.sh | tr ' ' '\n' | grep -v '^ref_' | tr '\n' ' ')
[ "$(echo $AOS | wc -w)" = 37 ] || { echo "no leí los 37 AOS de scripts_mullo_f1b.sh"; exit 1; }
ref_flags() {   # orden: perturb_w reassign_w add_conn add_node toggle flip neuron_type i_offset tau del_conn del_node
  case $1 in
    ref_uniforme)   echo "--selector static --probs $UNI" ;;
    ref_defecto)    echo "--selector static --probs 0.50,0.10,0.12,0.05,0.03,0.04,0.05,0.05,0.03,0.02,0.01" ;;
    ref_pesos)      echo "--selector static --probs 0.40,0.20,0.03,0.02,0.02,0.02,0.02,0.15,0.10,0.02,0.02" ;;
    ref_estructura) echo "--selector static --probs 0.05,0.03,0.25,0.15,0.10,0.10,0.07,0.03,0.02,0.10,0.10" ;;
  esac
}
REFS_ARMS="ref_uniforme ref_pesos ref_defecto ref_estructura"
mkdir -p logs runs_cluster
ts=$(date +%Y%m%d_%H%M%S); tasks=logs/tasks_${PFX}_$ts.txt; te=$((GENS / 20)); [ "$te" -ge 1 ] || te=1
line() {  # line <robot> <brazo> <semilla> <flags del brazo>
  local fl env d; fl=$(fenotipo "$1"); env=$(echo "$fl" | awk '{print $2}'); d=runs_cluster/${PFX}_$1/$env/$2/s$3
  [ -f "$d/best_genome.txt" ] && return 0
  echo "$BIN ${fl/--pop 150/--pop $POP} --target-species $NSP --crossover 0.75 --test-every $te --checkpoint-every $te $4 --seed $3 --gens $GENS --threads 2 --out $d --quiet"
}
{
  for seed in $(seq "${S0:-701}" "${R1:-720}"); do for r in $ROBOTS; do for a in $REFS_ARMS; do line "$r" "$a" "$seed" "$(ref_flags "$a")"; done; done; done
  for seed in $(seq "${S0:-701}" "${S1:-710}"); do for r in $ROBOTS; do for a in $AOS; do line "$r" "$a" "$seed" "$(arm_flags "$a") --probs $UNI"; done; done; done
} > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') $PFX: $n corridas (4 referencias × semillas ${S0:-701}–${R1:-720} + 37 AOS × semillas ${S0:-701}–${S1:-710}; $ROBOTS; población $POP, $GENS gens), $JOBS a la vez × 2 hebras"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1p;$p' "$tasks" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$tasks"; exit 0; fi
sess=$PFX; echo "$JOBS" > logs/jobs_$sess
tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$ts.txt < $tasks > logs/${sess}.out 2>&1"
[ "$PFX" = F1P20 ] && echo "fecha=$(date '+%F %T') paso=F1P20_busqueda_bruta_pob20 maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) poblacion=$POP especies=$NSP gens=$GENS semillas_aos=${S0:-701}-${S1:-710} semillas_ref=${S0:-701}-${R1:-720} robots=\"$ROBOTS\" corridas=$n" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux $sess. Avance: ls runs_cluster/${PFX}_*/*/*/s*/best_genome.txt | wc -l (meta $n)"
