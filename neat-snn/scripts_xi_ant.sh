#!/bin/bash
# ANT en la tabla camino x caso, fases 0 y 1 (docs/metodologia-aos.md seccion 33, escrita antes de lanzar). Para xi (SLURM), 4 hebras.
# Mismos flags, semillas y carpetas que pendulo, Hopper y Walker; AOS = ap_ranklin_b08; binario F1s (el de las corridas de Ant ya hechas).
#   TANDA=verif   el binario reproduce las primeras generaciones de F0_casos_ant/caso1/s101 de esta maquina (unos minutos, con srun)
#   TANDA=todo    encola las cuatro partes:
#     optuna   caso 2 del camino 2 (no existe): 30 pruebas x 3 semillas, 3750 gens, un trabajo de 120 nucleos -> data/rates/ant_optuna20.txt
#     c2       camino 2 (pob 20 x 7500), semillas 701-710: 1/11 fija y AP, aleatorias 1-5 fijas y AP (120 corridas)
#     c2opt    camino 2 desde la mezcla de Optuna, fija y AP (20 corridas; parten solas al terminar optuna)
#     c1       camino 1 (pob 150 x 1000), semillas 101-110: AP desde los casos 1 y 2, aleatorias 1-5 fijas y AP (120 corridas;
#              los casos 1 y 2 fijos ya existen en xi: F0_casos_ant/{caso1,caso2v2})
#   Cada parte tambien se puede lanzar sola (TANDA=c1 ...; c2opt sola exige que ya exista data/rates/ant_optuna20.txt).
#   DRY=1 cuenta y muestra. PART=batch  MAXC1=32 MAXC2=32 (corridas a la vez)  TIME=120:00:00. Relanzar con la cola vacia = reanudar.
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
TANDA=${TANDA:?TANDA=verif, todo, optuna, c1, c2 o c2opt}; DRY=${DRY:-0}; PART=${PART:-batch}; TIME=${TIME:-120:00:00}; THR=4
MAXC1=${MAXC1:-32}; MAXC2=${MAXC2:-32}; BIN=${BIN:-build/neat_snn_F1s}; PRE=${PRE:-}; GENS1=${GENS1:-1000}; GENS2=${GENS2:-7500}; E=mjant_h0
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
[ "$(md5sum data/obsnorm/${E}_v2.txt | cut -d' ' -f1)" = 4fe3d06b3ad45b73fa19e9e7165e4f8e ] || { echo "calibracion v2 de Ant distinta de la congelada"; exit 1; }
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
AP="--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3"; FIJ="--selector static"
OPT1=data/rates/ant_optuna2.txt; OPT2=data/rates/ant_optuna20.txt
mix() { [ -s "$1" ] || { echo "falta $1" >&2; exit 1; }; tr -d ' \n' < "$1"; }
F=$(fenotipo ant); B1="$F --test-every 50 --checkpoint-every 50"
te=$((GENS2 / 20)); [ "$te" -ge 1 ] || te=1
B2="${F/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $te --checkpoint-every $te"

if [ "$TANDA" = verif ]; then
  d=runs_cluster/F0_casos_ant/$E/caso1/s101; [ -f $d/gen.csv ] || { echo "no esta $d en esta maquina"; exit 1; }
  T=$(mktemp -d logs/verif_ant_XXXX)
  srun --partition="$PART" --cpus-per-task=$THR --mem-per-cpu=1G --time=01:00:00 $BIN $B1 $FIJ --probs $UNI --seed 101 --gens 3 --threads $THR --out $T/r --quiet
  if diff <(head -4 $d/gen.csv | cut -d, -f1-14) <(head -4 $T/r/gen.csv | cut -d, -f1-14); then echo VALIDADO; else echo "NO VALIDADO: no lanzar"; exit 1; fi
  exit 0
fi
emit() {  # emit <carpeta> <brazo> <semilla> <flags>
  local d=runs_cluster/${PRE}$1/$E/$2/s$3; [ -f "$d/best_genome.txt" ] && return 0
  echo "$BIN $4 --seed $3 --threads $THR --out $d --quiet"
}
gen_c1() { local s k p o; o=$(mix $OPT1); for s in $(seq 101 110); do
    emit F0_casos_ant ap_caso1 $s "$B1 $AP --probs $UNI --gens $GENS1"; emit F0_casos_ant ap_caso2v2 $s "$B1 $AP --probs $o --gens $GENS1"
    for k in 1 2 3 4 5; do p=$(mix data/rates/aleatoria_$k.txt)
      emit C3P150_ant alea${k}__fija $s "$B1 $FIJ --probs $p --gens $GENS1"; emit C3P150_ant alea${k}__ap $s "$B1 $AP --probs $p --gens $GENS1"; done; done; }
gen_c2() { local s k p; for s in $(seq 701 710); do
    emit F1N_ant uni__fija $s "$B2 $FIJ --probs $UNI --gens $GENS2"; emit F1N_ant uni__ap $s "$B2 $AP --probs $UNI --gens $GENS2"
    for k in 1 2 3 4 5; do p=$(mix data/rates/aleatoria_$k.txt)
      emit C3P20_ant alea${k}__fija $s "$B2 $FIJ --probs $p --gens $GENS2"; emit F1N_ant a${k}__ap $s "$B2 $AP --probs $p --gens $GENS2"; done; done; }
gen_c2opt() { local s p="\$(tr -d ' \\n' < $OPT2)"; for s in $(seq 701 710); do     # la mezcla se lee al partir la corrida
    emit F1N_ant opt__fija $s "$B2 $FIJ --probs $p --gens $GENS2"; emit F1N_ant opt__ap $s "$B2 $AP --probs $p --gens $GENS2"; done; }
mkdir -p logs runs_cluster; ts=$(date +%Y%m%d_%H%M%S)
envia() {  # envia <parte> <a la vez> [dependencia]
  local t=logs/tasks_ant_$1_$ts.txt n jid; gen_$1 > "$t"; n=$(wc -l < "$t")
  if [ "$n" -eq 0 ]; then echo "$1: nada pendiente"; rm -f "$t"; return; fi
  if [ "$DRY" = 1 ]; then echo "$1: $n corridas x $THR hebras, $2 a la vez"; [ "${VER:-0}" = 1 ] && cat "$t"; rm -f "$t"; return; fi
  jid=$(sbatch --parsable --job-name="ant_$1" --array=0-$((n - 1))%"$2" --cpus-per-task=$THR --mem-per-cpu=1G --time="$TIME" --partition="$PART" ${3:+--dependency=afterok:$3} \
        --output="logs/ant_$1_%A_%a.out" --export=ALL,TASKS="$t",ROOT="$ROOT" scripts_slurm_job.sh)
  echo "$1: $n corridas, trabajo $jid ($2 a la vez)${3:+, espera a $3}"
  echo "fecha=$(date '+%F %T') paso=ant_$1 maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) corridas=$n trabajo=$jid" >> runs_cluster/F1_PROVENANCE.txt
}
JOPT=""
optuna() {
  if [ -s $OPT2 ]; then echo "optuna: ya existe $OPT2"; return; fi
  local o; o=$(env -u GENS -u TIME ROBOTS=ant THREADS=4 PAR=10 BIN=$BIN PART="$PART" DRY="$DRY" TIME="$TIME" bash scripts_slurm_f0_optuna20.sh) || { echo "$o"; exit 1; }
  echo "$o"; JOPT=$(echo "$o" | awk '$1=="trabajo"{print $2}')
}
gen_c1 > /dev/null   # detecta de inmediato una mezcla que falte (ant_optuna2.txt solo esta en xi)
case $TANDA in
  todo) optuna; envia c2 "$MAXC2"; envia c2opt 20 "$JOPT"; envia c1 "$MAXC1" ;;
  optuna) optuna ;;
  c1) envia c1 "$MAXC1" ;;  c2) envia c2 "$MAXC2" ;;
  c2opt) [ -s $OPT2 ] || { echo "falta $OPT2"; exit 1; }; envia c2opt 20 ;;
  *) echo "TANDA desconocida"; exit 1 ;;
esac
