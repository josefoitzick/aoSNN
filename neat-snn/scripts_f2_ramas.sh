#!/bin/bash
# FASE 2, seccion 25 de docs/metodologia-aos.md: ¿hay algo que ganar cambiando la mezcla durante la corrida?
# El caso 2 (mejor mezcla fija de cada robot; Walker = 1/11) se corre hasta el 25 % y el 50 % de la corrida; desde cada punto, con la
# misma población, se continúa hasta el final con la misma mezcla (control) y con otras 28 (data/rates/ramas_<robot>.txt).
#   bash scripts_f2_ramas.sh            lanza todo encadenado en tmux F2_ramas (relanzar = reanudar)
#   ETAPA=base25|base50|ramas PUNTO=p25|p50 DRY=1    uso interno / conteo
# Carpetas runs_cluster/F2R_<robot>/<env>/{base,p25_base,p50_base,p25__<mezcla>,p50__<mezcla>}/s<semilla>
# Semillas de las ramas 711-720; las bases se corren también para 721-740 (reservadas para la confirmación).
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
BIN=${BIN:-build/neat_snn_F2e}; GENS=7500; TE=375; ROBOTS=${ROBOTS:-walker hopper idp}; TOPE=${TOPE:-275}
flags() { local fl; fl=$(fenotipo "$1"); echo "${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $TE --checkpoint-every $TE --selector static"; }
envof() { fenotipo "$1" | awk '{print $2}'; }
mix() { awk -v n="$2" '$1==n{print $2}' data/rates/ramas_$1.txt; }
gen_of() { [ -f "$1/test.csv" ] && tail -n1 "$1/test.csv" | cut -d, -f1 || echo 0; }
base_tasks() {   # $1 = generación objetivo, $2 = hebras
  for seed in $(seq 711 740); do for r in $ROBOTS; do d=runs_cluster/F2R_$r/$(envof $r)/base/s$seed
    [ "$(gen_of $d)" -ge "$1" ] 2>/dev/null && continue
    echo "$BIN $(flags $r) --probs $(mix $r igual) --seed $seed --gens $1 --threads $2 --out $d --quiet"
  done; done; }
snapshot() {     # $1 = p25|p50
  for r in $ROBOTS; do b=runs_cluster/F2R_$r/$(envof $r); for s in $b/base/s*; do t=$b/$1_base/$(basename $s)
    [ -d "$t" ] || { mkdir -p $b/$1_base; cp -r "$s" "$t.tmp"; rm -f "$t.tmp/best_genome.txt" "$t.tmp/generalization.txt"; mv "$t.tmp" "$t"; }; done; done; }
rama_tasks() {   # $1 = p25|p50
  for seed in $(seq 711 720); do for r in $ROBOTS; do b=runs_cluster/F2R_$r/$(envof $r)
    for m in $(awk '{print $1}' data/rates/ramas_$r.txt); do d=$b/$1__$m/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "{ [ -d $d ] || { mkdir -p $b/$1__$m && cp -r $b/$1_base/s$seed $d.tmp && mv $d.tmp $d; }; } && $BIN $(flags $r) --probs $(mix $r $m) --seed $seed --gens $GENS --threads 2 --out $d --quiet"
    done; done; done; }
run() { local name=$1 jobs=$2 f=logs/tasks_$1_$(date +%Y%m%d_%H%M%S).txt; cat > "$f"; local n; n=$(wc -l < "$f"); echo "$(date '+%F %T') $name: $n tareas"
  [ "$n" -eq 0 ] && return 0; echo "$jobs" > logs/jobs_$name; parallel -j logs/jobs_$name --joblog logs/joblog_${name}_$(date +%Y%m%d_%H%M%S).txt < "$f" > logs/$name.out 2>&1 || true; }
case "${ETAPA:-todo}" in
  cuenta) base_tasks 1875 6 | wc -l; for r in $ROBOTS; do wc -l < data/rates/ramas_$r.txt; done ;;
  interno)
    base_tasks 1875 6 | run F2R_base25 90; snapshot p25
    ( rama_tasks p25 | run F2R_p25 $((TOPE - 90)) ) &
    base_tasks 3750 2 | run F2R_base50 90; snapshot p50
    ( while pgrep -u $USER -f 'F2R_.*/p25__' > /dev/null; do n=$(pgrep -u $USER -f 'neat_snn_F2e .*/p25__' | wc -l); echo $((TOPE - n > 20 ? TOPE - n : 20)) > logs/jobs_F2R_p50; sleep 120; done; echo $TOPE > logs/jobs_F2R_p50 ) &
    rama_tasks p50 | run F2R_p50 90; wait
    echo "$(date '+%F %T') F2R terminado" ;;
  todo)
    [ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }; mkdir -p logs runs_cluster
    echo "fecha=$(date '+%F %T') paso=F2_ramas maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) robots=\"$ROBOTS\" semillas_ramas=711-720 semillas_base=711-740" >> runs_cluster/F2_PROVENANCE.txt
    tmux new-session -d -s F2_ramas "cd $ROOT && ETAPA=interno TOPE=$TOPE bash scripts_f2_ramas.sh > logs/F2_ramas.out 2>&1"; echo "lanzado: tmux F2_ramas (logs/F2_ramas.out)" ;;
esac
