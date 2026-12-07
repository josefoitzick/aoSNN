#!/bin/bash
# FASE 2, seccion 27 de docs/metodologia-aos.md: CONFIRMACION de la prueba de ramas (seccion 25) con 20 semillas nuevas (721-740),
# toda en una maquina (xi; SLURM). Poblacion 20, 7500 gens, caso 2 como base (mezcla `igual` de data/rates/ramas_<robot>.txt).
#   base      caso 2 hasta g3750 guardando copias de cada punto de control (g1875 y g3750 salen de la misma corrida)
#   p25__<m>  desde g1875 se continua con la mezcla m      p50__<m>  desde g3750      (m = igual es el control de cada punto)
#   ini__<m>  la mezcla m fija desde la generacion 0 (separa «conviene cambiar a mitad de corrida» de «habia una mezcla fija mejor»;
#             su control es p50__igual, que es el caso 2 corrido entero)
# Candidatas = las 3 mejores por robot y punto en la lectura final de las ramas (7 dic, n 10); en pendulo p50 se agrega baja_del_node
# (segunda por estimacion pero con n 4 por el recorte del 2 dic).
#   PART=batch bash scripts_f2_confirma.sh        DRY=1 cuenta y muestra        SMOKE=1 RUN=local prueba corta (40 gens) en serie
# Carpetas runs_cluster/F2C_<robot>/<env>/<brazo>/s<semilla>. Relanzar = reanudar. Lectura: analysis/f2_confirma_lectura.py
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
BIN=${BIN:-build/neat_snn_F1s}; [ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }   # para --selector static, F1s es bit a bit igual a F2e (el binario de las ramas)
ROBOTS=${ROBOTS:-idp hopper walker}; S0=${S0:-721}; S1=${S1:-740}; PFX=${PFX:-F2C}; RUN=${RUN:-slurm}
GENS=7500; G25=1875; G50=3750; TE=375
[ "${SMOKE:-0}" = 1 ] && { GENS=40; G25=10; G50=20; TE=10; PFX=F2Csmoke; S0=721; S1=721; }
cand() {   # robot punto -> mezclas candidatas
  case $1:$2 in
    idp:p25)    echo "baja_del_node baja_tau sube_toggle" ;;
    idp:p50)    echo "a1 baja_tau sube_add_node baja_del_node" ;;
    hopper:p25) echo "otra sube_del_node baja_add_conn" ;;
    hopper:p50) echo "sube_perturb_w otra baja_i_offset" ;;
    walker:p25) echo "a5 sube_perturb_w sube_flip" ;;
    walker:p50) echo "baja_reassign_w baja_perturb_w baja_del_conn" ;;
  esac; }
envof() { fenotipo "$1" | awk '{print $2}'; }
flags() { local fl; fl=$(fenotipo "$1"); echo "${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $TE --checkpoint-every $TE --selector static"; }
mix() { local p; p=$(awk -v n="$2" '$1==n{print $2}' data/rates/ramas_$1.txt); [ -n "$p" ] || { echo "sin mezcla $2 para $1" >&2; exit 1; }; echo "$p"; }
base_tasks() { for s in $(seq $S0 $S1); do for r in $ROBOTS; do d=runs_cluster/${PFX}_$r/$(envof $r)/base/s$s
    [ -f "$d/best_genome.txt" ] && continue
    echo "$BIN $(flags $r) --keep-checkpoints --probs $(mix $r igual) --seed $s --gens $G50 --threads 2 --out $d --quiet"; done; done; }
rama_tasks() { for s in $(seq $S0 $S1); do for r in $ROBOTS; do b=runs_cluster/${PFX}_$r/$(envof $r)
    for p in p25 p50; do [ $p = p25 ] && g=$G25 || g=$G50; ck=$(printf 'gen_%05d.txt' $g)
      for m in igual $(cand $r $p); do d=$b/${p}__$m/s$s; [ -f "$d/best_genome.txt" ] && continue
        echo "{ [ -d $d ] || { mkdir -p $b/${p}__$m && cp -r $b/base/s$s $d.tmp && rm -rf $d.tmp/ckpt $d.tmp/best_genome.txt $d.tmp/generalization.txt && cp $b/base/s$s/ckpt/$ck $d.tmp/checkpoint.txt && mv $d.tmp $d; }; } && $BIN $(flags $r) --probs $(mix $r $m) --seed $s --gens $GENS --threads 2 --out $d --quiet"
      done; done; done; done; }
ini_tasks() { for s in $(seq $S0 $S1); do for r in $ROBOTS; do b=runs_cluster/${PFX}_$r/$(envof $r)
    for m in $(echo $(cand $r p25) $(cand $r p50) | tr ' ' '\n' | sort -u); do d=$b/ini__$m/s$s; [ -f "$d/best_genome.txt" ] && continue
      echo "$BIN $(flags $r) --probs $(mix $r $m) --seed $s --gens $GENS --threads 2 --out $d --quiet"; done; done; done; }
mkdir -p logs runs_cluster; st=$(date +%Y%m%d_%H%M%S)
for k in base rama ini; do ${k}_tasks > logs/tasks_${PFX}_${k}_$st.txt; done
nb=$(wc -l < logs/tasks_${PFX}_base_$st.txt); nr=$(wc -l < logs/tasks_${PFX}_rama_$st.txt); ni=$(wc -l < logs/tasks_${PFX}_ini_$st.txt)
echo "$(date '+%F %T') $PFX: bases $nb, ramas $nr, desde el inicio $ni (semillas $S0-$S1; $ROBOTS; $GENS gens; 2 hebras)"
[ "${DRY:-0}" = 1 ] && { head -n 1 logs/tasks_${PFX}_rama_$st.txt; exit 0; }
echo "fecha=$(date '+%F %T') paso=$PFX maquina=$(hostname) commit=$(git rev-parse HEAD) binario=$BIN binario_md5=$(md5sum $BIN | cut -d' ' -f1) semillas=$S0-$S1 bases=$nb ramas=$nr inicio=$ni" >> runs_cluster/F2_PROVENANCE.txt
if [ "$RUN" = local ]; then for k in base ini rama; do bash logs/tasks_${PFX}_${k}_$st.txt; done; echo "local: terminado"; exit 0; fi
PART=${PART:-batch}; TIME=${TIME:-96:00:00}
sub() {   # nombre archivo tope [dependencia]
  local n; n=$(wc -l < "$2"); [ "$n" -gt 0 ] || { echo ""; return 0; }
  sbatch --parsable --job-name="$1" --array=0-$((n - 1))%"$3" --cpus-per-task=2 --mem-per-cpu=1G --time="$TIME" --partition="$PART" ${4:+--dependency=afterok:$4} \
         --output="logs/${1}_%A_%a.out" --export=ALL,TASKS="$2",ROOT="$ROOT" scripts_slurm_job.sh; }
jb=$(sub ${PFX}_base logs/tasks_${PFX}_base_$st.txt ${MAXCONC_BASE:-60})
ji=$(sub ${PFX}_ini  logs/tasks_${PFX}_ini_$st.txt  ${MAXCONC_INI:-68})
jr=$(sub ${PFX}_rama logs/tasks_${PFX}_rama_$st.txt ${MAXCONC_RAMA:-128} "$jb")
echo "enviado: bases $jb, desde el inicio $ji, ramas $jr (parten cuando terminen las bases)"
echo "avance: ls runs_cluster/${PFX}_*/*/*/s*/best_genome.txt | wc -l   (meta $((nb + nr + ni)))"
