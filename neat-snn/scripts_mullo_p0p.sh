#!/bin/bash
# Piloto de observación parcial (fase 0, 2026-11-18; regla en docs/metodologia-aos.md §10, escrita antes de lanzar).
# Fenotipo congelado con los 4 robots SIN velocidades (fenotipo idp_p | hopper_p | walker_p | ant_p): la ganancia congelada y sus dos
# vecinas de la escalera de la fase 0 (×/÷ √2), NEAT clásico con las tasas por defecto (--selector static, como la grilla P0),
# 150 generaciones, semillas 1–10 (las de selección de la fase 0), examen de 100 episodios nuevos.
# Sirve para: (1) medir cómo rinde NEAT clásico sin velocidades, (2) comprobar que la ganancia congelada no queda claramente mal,
# (3) el diagnóstico de punto fijo de la calibración (scripts_p0_fixedpoint.sh con PREFIX=P0P).
# Carpetas runs_cluster/P0P_<robot>_current_trace50_g<g>/<env>/static/s<semilla> (mismo formato que la grilla P0).
# Dos colas tmux: P0P_cheap (péndulo, Hopper, Walker; 2 hebras por corrida) y P0P_ant (Ant; 4 hebras). Relanzar = reanudar.
# Concurrencia en caliente: logs/jobs_P0P_cheap y logs/jobs_P0P_ant (GNU parallel los relee).
#   bash scripts_mullo_p0p.sh        DRY=1 sólo cuenta     JOBS_CHEAP=5 JOBS_ANT=9
# Lectura: ~/neat-venv/bin/python analysis/p0p_gain.py
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=build/neat_snn_F1s; GENS=150; DRY=${DRY:-0}; JOBS_CHEAP=${JOBS_CHEAP:-5}; JOBS_ANT=${JOBS_ANT:-9}
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
declare -A GAINS=([idp_p]="20 28 40" [hopper_p]="28 40 57" [walker_p]="40 57 80" [ant_p]="10 14 20")
mkdir -p logs runs_cluster
ts=$(date +%Y%m%d_%H%M%S); tc=logs/tasks_P0P_cheap_$ts.txt; ta=logs/tasks_P0P_ant_$ts.txt; : > "$tc"; : > "$ta"
for seed in $(seq 1 10); do                      # semilla por fuera: las tres ganancias avanzan parejas
  for r in idp_p hopper_p walker_p ant_p; do
    fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}'); g0=$(echo "$fl" | grep -o -- '--i-max [0-9]*' | awk '{print $2}')
    case " ${GAINS[$r]} " in *" $g0 "*) ;; *) echo "la ganancia congelada de $r ($g0) no está en ${GAINS[$r]}"; exit 1 ;; esac
    thr=2; out=$tc; [ "$r" = ant_p ] && { thr=4; out=$ta; }
    for g in ${GAINS[$r]}; do
      d=runs_cluster/P0P_${r}_current_trace50_g$g/$env/static/s$seed
      [ -f "$d/best_genome.txt" ] && continue
      echo "$BIN ${fl/--i-max $g0 /--i-max $g } --test-every 50 --checkpoint-every 50 --keep-checkpoints --selector static --seed $seed --gens $GENS --threads $thr --out $d --quiet" >> "$out"
    done
  done
done
nc=$(wc -l < "$tc"); na=$(wc -l < "$ta")
echo "$(date '+%F %T') P0P piloto sin velocidades: $nc corridas baratas ($JOBS_CHEAP a la vez × 2 hebras) + $na de Ant ($JOBS_ANT a la vez × 4 hebras), $GENS generaciones"
if [ "$DRY" = 1 ] || [ $((nc + na)) -eq 0 ]; then head -n 1 "$tc"; head -n 1 "$ta"; rm -f "$tc" "$ta"; exit 0; fi
for q in cheap ant; do
  t=$tc; j=$JOBS_CHEAP; [ $q = ant ] && { t=$ta; j=$JOBS_ANT; }
  [ -s "$t" ] || { rm -f "$t"; continue; }
  sess=P0P_$q; echo "$j" > logs/jobs_$sess
  tmux new-session -d -s "$sess" "cd $ROOT && nohup parallel -j logs/jobs_$sess --joblog logs/joblog_${sess}_$ts.txt < $t > logs/${sess}.out 2>&1"
done
echo "fecha=$(date '+%F %T') paso=P0P_piloto maquina=$(hostname) commit_arbol=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS semillas=1-10 ganancias=\"idp_p ${GAINS[idp_p]} | hopper_p ${GAINS[hopper_p]} | walker_p ${GAINS[walker_p]} | ant_p ${GAINS[ant_p]}\" calibracion_md5=\"$(md5sum data/obsnorm/mj*_p*_v2.txt | cut -c1-8 | tr '\n' ' ')\"" >> runs_cluster/F1_PROVENANCE.txt
echo "lanzado en tmux P0P_cheap y P0P_ant. Avance: ls runs_cluster/P0P_*/*/static/s*/best_genome.txt | wc -l (meta 120)"
echo "Lectura: ~/neat-venv/bin/python analysis/p0p_gain.py"
