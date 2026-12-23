#!/bin/bash
# ANT en mullo (2026-12-21): lo que en xi estaba en cola sin partir (scripts_xi_ant.sh, docs/metodologia-aos.md seccion 33).
# Reparto por bloques de semilla, para que todos los brazos de una semilla corran en la misma maquina (regla D1):
#   xi     camino 1 completo; camino 2, semillas 701-705
#   mullo  camino 2, semillas 706-710; y el Optuna de poblacion 20 (solo elige una mezcla: su medicion es c2opt)
# Mismos flags, carpetas y binario F1s que en xi. Las hebras no cambian el resultado (se reparte por genoma): 4 por corrida,
# 10 en la aleatoria 3 fija (red de ~580 neuronas, tres veces mas lenta) y en c2opt.
#   TANDA=c2      1/11 y aleatorias 1-5, fijas y con AP: 60 corridas
#   TANDA=optuna  retoma el estudio copiado de xi (12 pruebas listas, 10 a medias, 8 por correr) y al terminar lanza c2opt
#   TANDA=c2opt   mezcla de Optuna de poblacion 20, fija y con AP: 10 corridas (exige data/rates/ant_optuna20.txt)
#   DRY=1 muestra. JOBS=60 corridas a la vez de c2 (en caliente: logs/jobs_ANT_c2). PAR=10 pruebas a la vez, OTHR=5 hebras por corrida.
# Relanzar = reanudar desde los puntos de control, solo si no quedan procesos vivos: cerrar la sesion de tmux no los detiene (el
# script lo revisa y se niega). Las cinco uni__fija 706-710 repiten corridas que ya existen aqui (F1P20_ant/ref_uniforme): sirven
# de comprobacion de los flags y su resultado ya se conocia al repartir.
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"; source fenotipo_congelado.sh
TANDA=${TANDA:?TANDA=c2, optuna o c2opt}; DRY=${DRY:-0}; BIN=${BIN:-build/neat_snn_F1s}; PY=${PY:-$HOME/neat-venv/bin/python}
S0=${S0:-706}; S1=${S1:-710}; PRE=${PRE:-}; GENS2=${GENS2:-7500}; E=mjant_h0; JOBS=${JOBS:-60}; PAR=${PAR:-10}; OTHR=${OTHR:-5}
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
[ "$(md5sum data/obsnorm/${E}_v2.txt | cut -d' ' -f1)" = 4fe3d06b3ad45b73fa19e9e7165e4f8e ] || { echo "calibracion v2 de Ant distinta de la congelada"; exit 1; }
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
AP="--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3"; FIJ="--selector static"
OPT2=data/rates/ant_optuna20.txt; ESTUDIO=runs_cluster/F0_optuna20_ant
mix() { [ -s "$1" ] || { echo "falta $1" >&2; exit 1; }; tr -d ' \n' < "$1"; }
F=$(fenotipo ant); te=$((GENS2 / 20)); [ "$te" -ge 1 ] || te=1
B2="${F/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $te --checkpoint-every $te"
emit() {  # emit <carpeta> <brazo> <semilla> <hebras> <flags>
  local d=runs_cluster/${PRE}$1/$E/$2/s$3; [ -f "$d/best_genome.txt" ] && return 0
  echo "$BIN $B2 $5 --gens $GENS2 --seed $3 --threads $4 --out $d --quiet"
}
gen_c2() { local s k p t; p=$(mix data/rates/aleatoria_3.txt)
  for s in $(seq "$S0" "$S1"); do emit C3P20_ant alea3__fija "$s" 10 "$FIJ --probs $p"; done      # las mas largas parten primero
  for s in $(seq "$S0" "$S1"); do
    emit F1N_ant uni__fija "$s" 4 "$FIJ --probs $UNI"; emit F1N_ant uni__ap "$s" 4 "$AP --probs $UNI"
    for k in 1 2 3 4 5; do p=$(mix data/rates/aleatoria_$k.txt)
      [ "$k" = 3 ] || emit C3P20_ant alea${k}__fija "$s" 4 "$FIJ --probs $p"
      emit F1N_ant a${k}__ap "$s" 4 "$AP --probs $p"; done; done; }
gen_c2opt() { local s p; p=$(mix $OPT2); for s in $(seq "$S0" "$S1"); do
    emit F1N_ant opt__fija "$s" 10 "$FIJ --probs $p"; emit F1N_ant opt__ap "$s" 10 "$AP --probs $p"; done; }
mkdir -p logs runs_cluster; ts=$(date +%Y%m%d_%H%M%S)_$$
prov() { echo "fecha=$(date '+%F %T') paso=$1 maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) $2" >> runs_cluster/F1_PROVENANCE.txt; }
cola() {  # cola <parte> <a la vez>
  local t=logs/tasks_ANT_$1_$ts.txt n h h2 s=${PRE}ANT_$1; gen_$1 > "$t"; n=$(wc -l < "$t")
  if [ "$n" -eq 0 ]; then echo "$1: nada pendiente"; rm -f "$t"; return; fi
  h=$(head -n "$2" "$t" | grep -oE -- '--threads [0-9]+' | awk '{s+=$2} END{print s}')
  if [ "$DRY" = 1 ]; then echo "$1: $n corridas, $2 a la vez ($h hebras al partir)"; [ "${VER:-0}" = 1 ] && cat "$t"; rm -f "$t"; return; fi
  if tmux has-session -t "=$s" 2>/dev/null; then echo "ya existe la sesion $s"; rm -f "$t"; exit 1; fi
  h2=$(ps -u "$(id -un)" -o args= | grep -oE -- '--out [^ ]+' | grep -cFxf <(grep -oE -- '--out [^ ]+' "$t") || true)
  if [ "$h2" -ne 0 ]; then echo "$h2 corridas de $1 siguen vivas sin sesion: no relanzar"; rm -f "$t"; exit 1; fi
  echo "$2" > "logs/jobs_$s"
  tmux new-session -d -s "$s" "cd $ROOT && nohup parallel -j logs/jobs_$s --joblog logs/joblog_${s}_$ts.txt < $t > logs/$s.out 2>&1"
  [ -n "$PRE" ] || prov "ant_$1_mullo" "corridas=$n semillas=$S0-$S1"      # las pruebas cortas (PRE) no dejan procedencia
  echo "$1: $n corridas en tmux $s, $2 a la vez ($h hebras al partir)"
}
optuna() {
  if [ -s $OPT2 ]; then echo "optuna: ya existe $OPT2"; return; fi
  [ -f $ESTUDIO/COPIA_DE_XI.txt ] || { echo "$ESTUDIO no es la copia de xi (falta COPIA_DE_XI.txt)"; exit 1; }
  grep -q 'retomadas desde su punto de control' analysis/optuna_rates.py || { echo "analysis/optuna_rates.py es el anterior: no retoma pruebas a medias"; exit 1; }
  $PY -c "import optuna" || { echo "falta optuna en $PY"; exit 1; }
  local c="$PY analysis/optuna_rates.py ant --pop 20 --target-species 2 --gens 3750 --trials 30 --seeds-per-trial 3 --par $PAR --startup 10 --threads $OTHR --no-prune --tag optuna20 --prefix F0_optuna20 --bin $BIN"
  echo "optuna: $PAR pruebas a la vez x 3 semillas x $OTHR hebras = $((PAR * 3 * OTHR)) hebras; despues c2opt"
  if [ "$DRY" = 1 ]; then echo "  $c"; return; fi
  if tmux has-session -t "=ANT_optuna" 2>/dev/null; then echo "ya existe la sesion ANT_optuna"; exit 1; fi
  local vivos; vivos=$(ps -u "$(id -un)" -o args= | grep -E -- '--out runs_cluster/F0_optuna20_ant/|optuna_rates.py ant ' | grep -cv grep || true)     # contar sin -q: con pipefail, grep -q corta la tuberia y el if saldria falso
  if [ "$vivos" -ne 0 ]; then echo "el Optuna de Ant sigue vivo sin sesion: no relanzar"; exit 1; fi
  tmux new-session -d -s ANT_optuna "cd $ROOT && nohup $c > logs/F0_optuna20_ant_mullo.out 2>&1 && TANDA=c2opt bash scripts_mullo_ant.sh > logs/ANT_c2opt_lanza.out 2>&1"
  prov optuna20_ant_mullo "pruebas_a_la_vez=$PAR hebras=$OTHR retoma=estudio_de_xi"
}
case $TANDA in
  c2) cola c2 "$JOBS" ;;  c2opt) cola c2opt 10 ;;  optuna) optuna ;;
  *) echo "TANDA desconocida"; exit 1 ;;
esac
