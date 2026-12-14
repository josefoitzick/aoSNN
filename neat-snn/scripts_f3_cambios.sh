#!/bin/bash
# FASE 2, seccion 29 de docs/metodologia-aos.md: CAMBIOS QUE PIDEN OTRO OPERADOR. El robot evoluciona con el caso 2 (poblacion 20) hasta
# la generacion 3750 y desde ahi el entorno cambia (sufijos de include/neat/slope.hpp):
#   signo    pendulo: motor del carro invertido (mjidp_inv); Hopper y Walker: caminar hacia atras (<env>_bk)
#   gravedad pendulo: gravedad de la Luna, 0.17 g (mjidp_gv17); Hopper y Walker: gravedad de Marte, 0.4 g (<env>_gv40)
# Desde la poblacion de g3750 se continua hasta g7500 con 33 mezclas (data/rates/cambio_<robot>.txt = las 29 de las ramas + 4 por grupo
# de operadores: g_pesos, g_estructura, g_signo, g_dinamica, cada grupo x3) y se agrega `cero` (desde cero en el entorno cambiado,
# 3750 gens). Semillas 711-720. Campeon elegido por reevaluacion en el entorno cambiado (--reeval-top 10).
#   bash scripts_f3_cambios.sh        DRY=1 cuenta     CAMBIOS="signo gravedad" ROBOTS="idp hopper walker" JOBS=275
# Carpetas runs_cluster/F3_<robot>/<env><sufijo>/<brazo>/s<semilla>. Binario congelado neat_snn_F3b. Relanzar = reanudar.
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
BIN=${BIN:-build/neat_snn_F3b}; GENS=7500; MID=3750; TE=375; ROBOTS=${ROBOTS:-walker hopper idp}; CAMBIOS=${CAMBIOS:-signo gravedad}
JOBS=${JOBS:-275}; S0=${S0:-711}; S1=${S1:-720}; NAME=${NAME:-F3_cambios}
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
envof() { fenotipo "$1" | awk '{print $2}'; }
suf() { case $1:$2 in signo:idp) echo _inv ;; signo:*) echo _bk ;; gravedad:idp) echo _gv17 ;; gravedad:*) echo _gv40 ;; esac; }
flags() { local fl e; fl=$(fenotipo "$1"); e=$(envof "$1")
  fl="${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $TE --checkpoint-every $TE --keep-checkpoints --reeval-top 10 --selector static"
  echo "${fl/--env $e /--env $e$2 }"; }   # la calibracion de --obs-norm sigue siendo la del entorno original
mix() { local p; p=$(awk -v n="$2" '$1==n{print $2}' data/rates/cambio_$1.txt); [ -n "$p" ] || { echo "sin mezcla $2 para $1" >&2; exit 1; }; echo "$p"; }
tasks() { for s in $(seq $S0 $S1); do for r in $ROBOTS; do e=$(envof $r); b=runs_cluster/F2R_$r/$e/p50_base/s$s
    [ -f "$b/checkpoint.txt" ] || { echo "falta la base $b" >&2; continue; }
    for c in $CAMBIOS; do x=$(suf $c $r); top=runs_cluster/F3_$r/$e$x
      for m in $(awk '{print $1}' data/rates/cambio_$r.txt); do d=$top/m_$m/s$s; [ -f "$d/best_genome.txt" ] && continue
        echo "{ [ -d $d ] || { mkdir -p $top/m_$m && cp -r $b $d.tmp && mv $d.tmp $d; }; } && $BIN $(flags $r $x) --probs $(mix $r $m) --seed $s --gens $GENS --threads 2 --out $d --quiet"; done
      d=$top/cero/s$s; [ -f "$d/best_genome.txt" ] || echo "$BIN $(flags $r $x) --probs $(mix $r igual) --seed $s --gens $MID --threads 2 --out $d --quiet"
    done; done; done; }
mkdir -p logs runs_cluster; f=logs/tasks_${NAME}_$(date +%Y%m%d_%H%M%S).txt; tasks > "$f"; n=$(wc -l < "$f")
echo "$(date '+%F %T') $NAME: $n corridas (cambios: $CAMBIOS; $ROBOTS; semillas $S0-$S1; 2 hebras; $JOBS a la vez)"
[ "${DRY:-0}" = 1 ] && { head -n 1 "$f" | cut -c1-400; exit 0; }; [ "$n" -eq 0 ] && exit 0
echo "$JOBS" > logs/jobs_$NAME
echo "fecha=$(date '+%F %T') paso=$NAME maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) cambios=\"$CAMBIOS\" robots=\"$ROBOTS\" semillas=$S0-$S1 tareas=$f" >> runs_cluster/F3_PROVENANCE.txt
tmux new-session -d -s $NAME "cd $ROOT && parallel -j logs/jobs_$NAME --joblog logs/joblog_${NAME}_$(date +%Y%m%d_%H%M%S).txt < $f > logs/$NAME.out 2>&1"
echo "lanzado: tmux $NAME (concurrencia en caliente: logs/jobs_$NAME). Avance: ls runs_cluster/F3_*/*_{inv,bk,gv17,gv40}/*/s*/best_genome.txt | wc -l"
