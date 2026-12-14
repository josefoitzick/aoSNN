#!/bin/bash
# Seccion 30 de docs/metodologia-aos.md: PORTAFOLIO v2 (6 operadores-estrategia: afinar, sacudir, recablear, crecer, podar, neuronas).
# Camino 2 (poblacion 20, 2 especies, 7500 gens), pendulo / Hopper / Walker, semillas 701-710 (pareadas con F1P20 de mullo:
# ref_uniforme = 1/11 clasico, ref_optuna20 = caso 2, ap_ranklin_b08 = AP clasico). Binario congelado neat_snn_F4.
#   TANDA=p1  prueba 1: v2_uni (1/6 fijo), v2_esp_<op> (ese operador al 50 %, el resto al 10 %), v2_ap (AP de la fase 1 desde 1/6),
#             v2_apx (AP con credito por valor extremo)
#   TANDA=p2  vuelta 2 (seccion 30.1, binario neat_snn_F4b): podar sin borrar la conexion mas debil (--prune-fallback 0), tres umbrales:
#             v2b_uni_p05 / _p01 / _p00 (1/6 fijo, --prune-frac 0.05 / 0.01 / 0) y v2b_ap_p05 / _p01 / _p00 (AP de la fase 1)
#   ARMS="..." limita los brazos; DRY=1 cuenta; JOBS corridas a la vez (2 hebras). Relanzar = reanudar.
# Carpetas runs_cluster/F4_<robot>/<env>/<brazo>/s<semilla>
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
TANDA=${TANDA:-p1}; [ "$TANDA" != p1 ] && BIN=${BIN:-build/neat_snn_F4b}
BIN=${BIN:-build/neat_snn_F4}; GENS=${GENS:-7500}; TE=375; ROBOTS=${ROBOTS:-walker hopper idp}; JOBS=${JOBS:-215}
S0=${S0:-701}; S1=${S1:-710}; TANDA=${TANDA:-p1}; NAME=${NAME:-F4_$TANDA}
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
OPS=(afinar sacudir recablear crecer podar neuronas)
envof() { fenotipo "$1" | awk '{print $2}'; }
base() { local fl; fl=$(fenotipo "$1"); echo "${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $TE --checkpoint-every $TE --keep-checkpoints --portfolio v2"; }
esp() { local out="" i; for i in 0 1 2 3 4 5; do [ "${OPS[$i]}" = "$1" ] && out+="0.5," || out+="0.1,"; done; echo "${out%,}"; }
AP="--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --prior uniform"
arm_flags() {
  case $1 in
    v2_uni)   echo "--selector static" ;;
    v2_esp_*) echo "--selector static --probs $(esp ${1#v2_esp_})" ;;
    v2_ap)    echo "$AP --credit rank --lineage 3" ;;
    v2_apx)   echo "$AP --credit raw --extreme" ;;
    v2b_uni_p*) echo "--selector static --prune-fallback 0 --prune-frac 0.${1#v2b_uni_p}" ;;
    v2b_pes_p*) echo "--selector static --probs 0.15,0.40,0.12,0.04,0.04,0.25 --prune-fallback 0 --prune-frac 0.${1#v2b_pes_p}" ;;
    v2b_ap_p*)  echo "$AP --credit rank --lineage 3 --prune-fallback 0 --prune-frac 0.${1#v2b_ap_p}" ;;
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac; }
case $TANDA in
  p1) DEF="v2_uni v2_ap v2_apx $(for o in "${OPS[@]}"; do echo -n "v2_esp_$o "; done)" ;;
  p2) DEF="v2b_uni_p05 v2b_uni_p01 v2b_uni_p00 v2b_ap_p05 v2b_ap_p01 v2b_ap_p00" ;;
  p3) DEF="v2b_pes_p00" ;;
  *) echo "TANDA desconocida" >&2; exit 1 ;;
esac
ARMS=${ARMS:-$DEF}
mkdir -p logs runs_cluster; f=logs/tasks_${NAME}_$(date +%Y%m%d_%H%M%S).txt
for a in $ARMS; do for s in $(seq $S0 $S1); do for r in $ROBOTS; do d=runs_cluster/F4_$r/$(envof $r)/$a/s$s
  [ -f "$d/best_genome.txt" ] && continue
  echo "$BIN $(base $r) $(arm_flags $a) --seed $s --gens $GENS --threads 2 --out $d --quiet"
done; done; done > "$f"
n=$(wc -l < "$f"); echo "$(date '+%F %T') $NAME: $n corridas ($ROBOTS; brazos: $ARMS; semillas $S0-$S1; $JOBS a la vez)"
[ "${DRY:-0}" = 1 ] && { head -n 1 "$f" | cut -c1-500; exit 0; }; [ "$n" -eq 0 ] && exit 0
echo "$JOBS" > logs/jobs_$NAME
echo "fecha=$(date '+%F %T') paso=$NAME maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) brazos=\"$ARMS\" semillas=$S0-$S1 tareas=$f" >> runs_cluster/F4_PROVENANCE.txt
tmux new-session -d -s $NAME "cd $ROOT && parallel -j logs/jobs_$NAME --joblog logs/joblog_${NAME}_$(date +%Y%m%d_%H%M%S).txt < $f > logs/$NAME.out 2>&1"
echo "lanzado: tmux $NAME. Avance: ls runs_cluster/F4_*/*/*/s*/best_genome.txt | wc -l"
