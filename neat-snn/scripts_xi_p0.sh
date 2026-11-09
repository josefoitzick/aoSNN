#!/bin/bash
# FASE 0 — GRILLA DE SELECCIÓN DEL FENOTIPO (P0), lanzamiento único en xi (2026-11-09). Metodología: docs/metodologia-fenotipo.md.
# NEAT clásico (tasas por defecto), observación completa, ventana = periodo de control de la librería, 150 generaciones en los 4 robots.
# Candidatas: 3 codificadores (current, poisson, population N=5) x 5 lectores (count, trace tau 20 ms, trace tau 50 ms, membrane, latency);
# parámetro libre: ganancia, 10 niveles x√2 (5 7 10 14 20 28 40 57 80 113), iguales en los 4 robots. 20 semillas en dos rondas (1–10, 11–20).
# Carrera: tareas ordenadas con la SEMILLA por fuera (todas las celdas reciben la semilla k antes de la k+1: grilla balanceada en todo momento).
# Ant (instancia cara) sólo corre el codificador current (los otros dos, eliminados con el piloto; rebanada de confirmación aparte).
# Salida: runs_cluster/P0_<robot>_<enc>_<lector>_g<gain>/<env>/static/s<seed>/     Cuadro y decisión: python3 analysis/grid_table.py
#
#   bash scripts_xi_p0.sh            # TODO: cancela lo del usuario, recalibra los 4 robots con el piloto (scripts_xi_recal.sh), aparta el
#                                    # piloto en runs_cluster/_piloto_v0/, lanza la ronda A (semillas 1–10) y encadena la ronda B de los baratos
#   bash scripts_xi_p0.sh resume     # cancela y reenvía todo lo pendiente de las semillas 1–20 (relanzar = reanudar)
#   bash scripts_xi_p0.sh round <cheap|ant|antconf> <desde> <hasta>     # una ronda de semillas (uso interno y ronda B de Ant)
#   DRY=1 bash scripts_xi_p0.sh ...  # sólo cuenta
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
GAINS=${GAINS:-"5 7 10 14 20 28 40 57 80 113"}
GENS=${GENS:-150}
TIME=${TIME:-48:00:00}
MEM_PER_CPU=${MEM_PER_CPU:-1G}
C="--max-hidden 512 --episodes 4 --reseed --test-episodes 100 --test-every 50 --pop 150 --checkpoint-every ${CKPT:-50}"
FROZEN=build/neat_snn_P0
DRY=${DRY:-0}
mkdir -p logs runs_cluster
IDS=""

robot_spec() {   # env cpus flags_env(| = espacio)
  case $1 in
    idp)    echo "mjidp       2 --obs-norm|data/obsnorm/mjidp.txt|--window|50|--max-spikes|10" ;;
    hopper) echo "mjhopper_h0 2 --obs-norm|data/obsnorm/mjhopper_h0.txt|--window|8|--max-spikes|2" ;;
    walker) echo "mjwalker_h0 2 --obs-norm|data/obsnorm/mjwalker_h0.txt|--window|8|--max-spikes|2" ;;
    ant)    echo "mjant_h0    4 --obs-norm|data/obsnorm/mjant_h0.txt|--window|50|--max-spikes|10" ;;
    *) echo "robot desconocido: $1" >&2; exit 1 ;;
  esac
}
DECS="count:--decode|count trace20:--decode|trace|--decode-tau|20 trace50:--decode|trace|--decode-tau|50 membrane:--decode|membrane latency:--decode|latency"
enc_flags() { case $1 in current) echo "--encoder current" ;; poisson) echo "--encoder poisson" ;; population) echo "--encoder population --pop-n 5" ;; *) exit 1 ;; esac; }

submit_array() {   # robot enc "gains" "decs" seed_from seed_to partition maxconc tag
  local robot=$1 enc=$2 gains=$3 decs=$4 s0=$5 s1=$6 part=$7 maxconc=$8 tag=$9 env cpus fenv
  read -r env cpus fenv <<< "$(robot_spec "$robot")"; fenv=${fenv//|/ }
  local tasks; tasks=logs/tasks_P0_${robot}_${enc}_${tag}_s${s0}-${s1}_$(date +%Y%m%d_%H%M%S)_$RANDOM.txt
  for seed in $(seq "$s0" "$s1"); do          # semilla por fuera: carrera balanceada
    for dec in $decs; do
      local name=${dec%%:*} fl=${dec#*:}; fl=${fl//|/ }
      for g in $gains; do
        local d=runs_cluster/P0_${robot}_${enc}_${name}_g${g}/$env/static/s$seed
        [ -f "$d/best_genome.txt" ] && continue
        echo "$FROZEN --env $env $C $fenv --i-max $g $(enc_flags "$enc") $fl --selector static --seed $seed --gens $GENS --threads $cpus --out $d --quiet"
      done
    done
  done > "$tasks"
  local n; n=$(wc -l < "$tasks")
  echo "$(date '+%F %T') P0 $robot/$enc [$tag] semillas $s0–$s1: $n corridas ($env, $cpus hebras, $part, $maxconc simultáneas)" >&2
  if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then [ "$DRY" = 1 ] && sed -n '1p' "$tasks" >&2; rm -f "$tasks"; return; fi
  local jid
  jid=$(sbatch --parsable --job-name="P0_${robot}_${enc}_${tag}" --array=0-$((n - 1))%"$maxconc" --cpus-per-task="$cpus" --mem-per-cpu="$MEM_PER_CPU" \
        --time="$TIME" --partition="$part" --output="logs/P0_${robot}_${enc}_%A_%a.out" --export=ALL,TASKS="$tasks",ROOT="$ROOT" scripts_slurm_job.sh)
  echo "    array $jid" >&2
  IDS="$IDS${IDS:+:}$jid"
}

round() {   # grupo desde hasta
  local grp=$1 s0=$2 s1=$3
  case $grp in
    ant)      # instancia cara: sólo current. Ganancias bajas (corridas largas) en GPU, el resto en batch.
      submit_array ant current "5 7 10"                "$DECS" "$s0" "$s1" GPU   "${MAXCONC_ANT_GPU:-24}"   lo
      submit_array ant current "14 20 28 40 57 80 113" "$DECS" "$s0" "$s1" batch "${MAXCONC_ANT_BATCH:-16}" hi ;;
    antconf)  # rebanada de confirmación de los codificadores eliminados (lector count, 3 ganancias)
      for enc in poisson population; do submit_array ant $enc "${CONF_GAINS:-7 10 14}" "count:--decode|count" "$s0" "$s1" batch "${MAXCONC_ANT_BATCH:-8}" conf; done ;;
    cheap)
      for robot in idp hopper walker; do for enc in current poisson population; do
        submit_array $robot $enc "$GAINS" "$DECS" "$s0" "$s1" batch "${MAXCONC_CHEAP:-3}" all
      done; done ;;
    *) echo "grupo desconocido: $grp" >&2; exit 1 ;;
  esac
}

MODE=${1:-all}
if [ "$MODE" = round ]; then [ -x "$FROZEN" ] || { echo "falta $FROZEN"; exit 1; }; round "$2" "$3" "$4"; exit 0; fi
if [ "$MODE" = recal ]; then
  for rs in "idp mjidp" "hopper mjhopper_h0" "walker mjwalker_h0" "ant mjant_h0"; do set -- $rs; ROBOT=$1 ENV=$2 BIN=$FROZEN bash scripts_xi_recal.sh; done
  exit 0
fi

echo "== 0. cancelar todo lo del usuario"
[ "$DRY" = 1 ] || { scancel -u "$USER"; sleep 15; }
if [ "$MODE" = resume ]; then
  [ -x "$FROZEN" ] || { echo "falta $FROZEN"; exit 1; }
  round ant 1 20; round cheap 1 20
  echo "reenviado: squeue -u \$USER -h -o '%j %T' | sort | uniq -c"; exit 0
fi

echo "== 1. binario congelado y procedencia"
[ -x build/neat_snn ] || { echo "falta build/neat_snn"; exit 1; }
./build/neat_snn --help | grep -q -- "--encoder" || { echo "build/neat_snn no tiene --encoder: recompilar"; exit 1; }
if [ "$DRY" != 1 ]; then
  cp build/neat_snn "$FROZEN"
  if [ ! -d runs_cluster/_piloto_v0 ]; then
    echo "== 2. calibración v1 de los 4 robots con el piloto (misma receta; en un nodo de cómputo)"
    srun --cpus-per-task=4 --mem-per-cpu=1G --time=01:00:00 --job-name=P0_recal bash scripts_xi_p0.sh recal || bash scripts_xi_p0.sh recal
    echo "== 3. apartar el piloto"
    mkdir -p runs_cluster/_piloto_v0 && mv runs_cluster/G_* runs_cluster/_piloto_v0/
  else
    echo "== 2–3. piloto ya apartado: se conserva la calibración v1 vigente"
  fi
  { echo "fecha=$(date '+%F %T')"; echo "commit=$(git rev-parse HEAD)"; echo "cambios_sin_commit=$(git status --short | grep -v '^??' | wc -l)";
    echo "binario_md5=$(md5sum "$FROZEN" | cut -d' ' -f1)"; echo "gains=$GAINS"; echo "gens=$GENS"; echo "flags=$C";
    for f in mjidp mjhopper_h0 mjwalker_h0 mjant_h0; do echo "obsnorm_${f}_md5=$(md5sum data/obsnorm/$f.txt | cut -d' ' -f1)"; done; } > runs_cluster/P0_PROVENANCE.txt
  cat runs_cluster/P0_PROVENANCE.txt
fi
echo "== 4. ronda A (semillas 1–10)"
round ant 1 10; ANT_IDS=$IDS; IDS=""
round cheap 1 10; CHEAP_IDS=$IDS
if [ "$DRY" != 1 ]; then
  echo "== 5. ronda B de los robots baratos (semillas 11–20), encadenada al fin de su ronda A"
  sbatch --parsable --job-name=P0_roundB_cheap --dependency=afterany:"$CHEAP_IDS" --cpus-per-task=1 --mem-per-cpu=1G --time=00:30:00 \
         --output=logs/P0_roundB_cheap_%j.out --wrap="cd $ROOT && bash scripts_xi_p0.sh round cheap 11 20"
  sleep 20; squeue -u "$USER" -h -o '%j %T' | sort | uniq -c
fi
echo "Ronda B de Ant (tras aplicar la regla de eliminación con la ronda A): bash scripts_xi_p0.sh round ant 11 20"
echo "Cuadro: python3 analysis/grid_table.py"
