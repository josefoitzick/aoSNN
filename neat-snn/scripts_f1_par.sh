#!/bin/bash
# FASE 1 REHECHA (docs/metodologia-aos.md sección 26, escrita antes de lanzar). Camino 2 (población 20, 2 especies, cruce 0.75).
# AOS nuevo `ppm` = crédito pareado (hijo contra su padre reevaluado en los mismos episodios; hijos neutros fuera; éxito 0/1) +
# emparejamiento de probabilidades sobre la tasa de éxito, encogida hacia la media y relajada desde la mezcla vigente (sin ancla).
# Variante `ppmd` = lo mismo con crédito retrasado (--credit pardelay --delay 25: el hijo no neutro cobra 1 si algún genoma del
# cuartil superior desciende de él 25 generaciones después). Referencia sin ancla: ap_ranklin_b08 (el único AOS de la búsqueda que pasó los criterios 1 y 2 de la sección 26).
#
# Partidas: uni (1/11), opt (Optuna pob 20; no en Walker: su caso 2 es 1/11), a1..a5 (data/rates/aleatoria_<k>.txt).
# Carpetas runs_cluster/F1N_<robot>/<env>/<partida>__{ppm,ap,fija}/s<semilla>. Las fijas de a1..a5 ya existen en xi
# (C3P20_<robot>/<env>/alea<k>__fija, mismas semillas 701–710, misma máquina) y no se repiten; las de uni y opt sí se corren aquí.
#
#   TANDA=piloto  (mullo) ppm desde uni, a1, a3, a5; semillas 701–703; 1500 gens: ¿olvida la partida? ¿cambia por robot?
#   TANDA=xi      (xi)    ppm y ap desde las 7 partidas, fijas de uni y opt; semillas 701–710; 7500 gens (ppm: mismo número de
#                         evaluaciones, --max-evals 150020; el crédito pareado gasta ~3.5 evaluaciones extra por generación)
#
# Ejecutor: RUN=parallel (mullo, JOBS a la vez) o RUN=slurm (xi: PART, MAXCONC, TIME). DRY=1 cuenta y muestra; DRY=2 comandos.
#   TANDA=xi RUN=slurm PART=batch MAXCONC=128 bash scripts_f1_par.sh
# Relanzar = reanudar (salta las corridas con best_genome.txt). Lectura: python3 analysis/f1n_lectura.py
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
TANDA=${TANDA:?TANDA=verif, piloto, piloto2 o xi}; RUN=${RUN:-parallel}; DRY=${DRY:-0}
ROBOTS=${ROBOTS:-idp hopper walker}
BIN=${BIN:-build/neat_snn_F1n}; [ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
# En mullo el binario congelado tiene md5 275fb2d2; en otra máquina se compila allí (cmake --build build --target neat_snn &&
# cp build/neat_snn build/neat_snn_F1n) y se valida con TANDA=verif antes de lanzar.
[ "$(hostname -s)" != mullo ] || [ "$(md5sum "$BIN" | cut -d' ' -f1)" = 275fb2d2db55e5f0ef738144a3f1bb27 ] || { echo "$BIN no es el binario congelado F1n"; exit 1; }
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
declare -A MD5=([mjidp]=31a0ebb579af2801e73db28374d8cebb [mjhopper_h0]=a8b1383af6d01db2c29f5e8e5fc84b52 [mjwalker_h0]=80885ae8b09bfad59e004342ca61da35)
for r in $ROBOTS; do
  env=$(fenotipo "$r" | awk '{print $2}')
  [ "$(md5sum data/obsnorm/${env}_v2.txt | cut -d' ' -f1)" = "${MD5[$env]}" ] || { echo "calibración v2 de $env distinta de la congelada"; exit 1; }
done
PPM="--selector ppm --credit par --lineage 0 --pmin 0.01 --beta 0.05 --aos-window 100 --ppm-k 10"
PPMD="--selector ppm --credit pardelay --delay 25 --lineage 0 --pmin 0.01 --beta 0.05 --aos-window 100 --ppm-k 10"
PPME="$PPM --ppm-temp 0.15"; PPMED="$PPMD --ppm-temp 0.15"
AP="--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3"
mix() {  # mix <robot> <partida>
  case $2 in
    uni) echo "$UNI" ;;
    opt) tr -d ' \n' < data/rates/${1}_optuna20$([ "$1" = idp ] && echo _r3).txt ;;
    a[1-5]) tr -d ' \n' < data/rates/aleatoria_${2#a}.txt ;;
  esac
}
if [ "$TANDA" = verif ]; then
  # Validación en la máquina de destino: el binario nuevo debe reproducir las primeras 40 generaciones de las corridas del caso 3
  # que ya están en ESA máquina (fija y MW desde la aleatoria 1, semilla 701), y el crédito pareado debe poder cortarse y reanudarse.
  fail=0; T=$(mktemp -d logs/verif_F1p_XXXX)
  for r in $ROBOTS; do
    env=$(fenotipo "$r" | awk '{print $2}'); te0=375
    b0="$(fenotipo "$r")"; b0="${b0/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $te0 --checkpoint-every $te0"
    for arm in "alea1__fija|--selector static" "alea1__aos|--selector mw --eta 2 --credit rank --lineage 3"; do
      d=runs_cluster/C3P20_$r/$env/${arm%%|*}/s701
      [ -f "$d/gen.csv" ] || { echo "no está $d en esta máquina: no se puede validar $r"; fail=1; continue; }
      "$BIN" $b0 ${arm#*|} --probs "$(mix "$r" a1)" --seed 701 --gens 40 --threads 2 --out "$T/$r/${arm%%|*}" --quiet
      if diff <(head -41 "$d/gen.csv" | cut -d, -f1-14) <(head -41 "$T/$r/${arm%%|*}/gen.csv" | cut -d, -f1-14) >/dev/null; then echo "ok  $r ${arm%%|*}: 40 generaciones idénticas"
      else echo "MAL $r ${arm%%|*}: difiere de la corrida guardada"; fail=1; fi
    done
  done
  echo "carpeta de prueba: $T (se puede borrar)"; [ "$fail" = 0 ] && echo "VALIDADO" || echo "NO VALIDADO: no lanzar"; exit "$fail"
fi
case $TANDA in
  piloto) S0=701; S1=703; GENS=1500; PFX=F1Npiloto; STARTS="uni a1 a3 a5"; ARMS=${ARMS:-ppm} ;;
  piloto2) S0=701; S1=703; GENS=2500; PFX=F1Npiloto2; STARTS="uni a1 a3 a5"; ARMS=${ARMS:-ppme ppmed} ;;
  xi)     S0=701; S1=710; GENS=7500; PFX=F1N;       STARTS="uni opt a1 a2 a3 a4 a5"; ARMS=${ARMS:-ap fija} ;;   # decisión del 1 dic: la fase 1 se cierra con AP
  *) echo "TANDA=piloto o xi"; exit 1 ;;
esac
te=375; [ "$TANDA" = piloto ] && te=75; [ "$TANDA" = piloto2 ] && te=125
base() { local fl; fl=$(fenotipo "$1"); echo "${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $te --checkpoint-every $te"; }
NAME=F1N_$TANDA
mkdir -p logs runs_cluster
ts=$(date +%Y%m%d_%H%M%S); tasks=logs/tasks_${NAME}_$ts.txt
emit() {  # emit <robot> <carpeta> <semilla> <flags>
  local env d; env=$(fenotipo "$1" | awk '{print $2}'); d=runs_cluster/${PFX}_$1/$env/$2/s$3
  [ -f "$d/best_genome.txt" ] && return 0
  echo "$BIN $(base "$1") $4 --seed $3 --threads 2 --out $d --quiet" | tr -s ' '
}
for seed in $(seq "$S0" "$S1"); do
  for r in $ROBOTS; do
    for st in $STARTS; do
      [ "$st" = opt ] && [ "$r" = walker ] && continue
      p=$(mix "$r" "$st")
      for a in $ARMS; do
        case $a in
          ppm)  if [ "$TANDA" = xi ]; then emit "$r" "${st}__ppm" "$seed" "$PPM --probs $p --gens 9000 --max-evals 150020"
                else emit "$r" "${st}__ppm" "$seed" "$PPM --probs $p --gens $GENS"; fi ;;
          ppmd) if [ "$TANDA" = xi ]; then emit "$r" "${st}__ppmd" "$seed" "$PPMD --probs $p --gens 9000 --max-evals 150020"
                else emit "$r" "${st}__ppmd" "$seed" "$PPMD --probs $p --gens $GENS"; fi ;;
          ppme|ppmed) fl=$PPME; [ "$a" = ppmed ] && fl=$PPMED
                if [ "$TANDA" = xi ] || [ "$r" = idp ]; then emit "$r" "${st}__$a" "$seed" "$fl --probs $p --gens 9000 --max-evals 150020"
                else emit "$r" "${st}__$a" "$seed" "$fl --probs $p --gens $GENS"; fi ;;
          ap)   emit "$r" "${st}__ap" "$seed" "$AP --probs $p --gens $GENS" ;;
          fija) case $st in uni|opt) emit "$r" "${st}__fija" "$seed" "--selector static --probs $p --gens $GENS" ;; esac ;;
        esac
      done
    done
  done
done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') $NAME: $n corridas ($ROBOTS, semillas $S0–$S1, $RUN)"
if [ "$DRY" = 2 ]; then cat "$tasks"; rm -f "$tasks"; exit 0; fi
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1p;$p' "$tasks" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$tasks"; exit 0; fi
if [ "$RUN" = slurm ]; then
  PART=${PART:-batch}; MAXCONC=${MAXCONC:-128}; TIME=${TIME:-72:00:00}
  jid=$(sbatch --parsable --job-name="$NAME" --array=0-$((n - 1))%"$MAXCONC" --cpus-per-task=2 --mem-per-cpu=1G --time="$TIME" \
        --partition="$PART" --output="logs/${NAME}_%A_%a.out" --export=ALL,TASKS="$tasks",ROOT="$ROOT" scripts_slurm_job.sh)
  where="SLURM $jid ($PART, $MAXCONC a la vez)"
else
  JOBS=${JOBS:-40}; echo "$JOBS" > logs/jobs_$NAME
  tmux new-session -d -s "$NAME" "cd $ROOT && nohup parallel -j logs/jobs_$NAME --joblog logs/joblog_${NAME}_$ts.txt < $tasks > logs/${NAME}.out 2>&1"
  where="tmux $NAME ($JOBS a la vez)"
fi
echo "fecha=$(date '+%F %T') paso=$NAME maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) semillas=$S0-$S1 robots=\"$ROBOTS\" corridas=$n" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado: $where. Avance: ls runs_cluster/${PFX}_*/*/*/s*/best_genome.txt | wc -l"
