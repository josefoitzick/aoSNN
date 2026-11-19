#!/bin/bash
# Cierre de la fase 0 — LOS DOS CASOS BASE en xi (docs/metodologia-aos.md §8): caso 1 = los 11 operadores a 1/11; caso 2 = tasas
# afinadas con Optuna (data/rates/<robot>_optuna.txt). Lo ÚNICO que cambia entre casos es el vector de tasas: mismo camino del código
# (--selector static --probs), mismo binario, fenotipo congelado, población, generaciones, semillas y máquina.
# Semillas 101–140 (disjuntas de las de selección 201–240), 300 generaciones, puntos de control conservados cada 50 gens (evoviz).
# Relanzar = reanudar.
#   bash scripts_xi_f0_casos.sh       DRY=1 sólo cuenta   ROBOTS="idp hopper walker"   PART=batch   MAXCONC=64   S0=101 S1=140
#   Ant (4 hebras por corrida):       ROBOTS=ant TAG=ant bash scripts_xi_f0_casos.sh
#   Esperar a otros trabajos:         AFTER=1322843:1322933 bash scripts_xi_f0_casos.sh     (parte cuando esos terminen)
#   Confirmar el caso 2 rehecho (optuna2) a 1000 gens con 20 semillas, sólo ese brazo, carpeta propia:
#     RATES_TAG=optuna2 CASOS=caso2 CASO2_NAME=caso2v2 GENS=1000 S0=101 S1=120 TAG=conf bash scripts_xi_f0_casos.sh
#   ALARGAR corridas ya terminadas:   EXTEND=1 GENS=1000 TAG=largo bash scripts_xi_f0_casos.sh       (reanuda cada una desde su punto de control;
#     verificado bit a bit idéntico a una corrida nueva más larga; antes guarda el campeón y el examen de g300 como *_g300.txt)
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
BIN=${BIN:-build/neat_snn_F1s}; GENS=${GENS:-300}; DRY=${DRY:-0}; TIME=${TIME:-48:00:00}; MAXCONC=${MAXCONC:-64}; PART=${PART:-batch}; TAG=${TAG:-baratos}
ROBOTS=${ROBOTS:-walker hopper idp}; AFTER=${AFTER:-}
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909          # 1/11 con los mismos 6 decimales que usó Optuna en su prueba 1
tasas() {                                                          # tasas <robot> <caso>
  case $2 in
    caso1) echo "$UNI" ;;
    caso2) f=data/rates/$1_${RATES_TAG:-optuna}.txt; [ -s "$f" ] || { echo "falta $f (Optuna de $1 sin terminar o sin subir al repo)" >&2; return 1; }
           p=$(tr -d ' \n' < "$f"); [ "$(echo "$p" | tr ',' '\n' | wc -l)" -eq 11 ] || { echo "$f no tiene 11 tasas" >&2; return 1; }; echo "$p" ;;
  esac
}
declare -A MD5=([mjidp]=31a0ebb579af2801e73db28374d8cebb [mjhopper_h0]=a8b1383af6d01db2c29f5e8e5fc84b52 [mjwalker_h0]=80885ae8b09bfad59e004342ca61da35 [mjant_h0]=4fe3d06b3ad45b73fa19e9e7165e4f8e
         [mjidp_p]=6da38f7bef8550d160a2cfc73c52f538 [mjhopper_p_h0]=548b72f6d1fe0a650f5d3b3d35d830b4 [mjwalker_p_h0]=91f3268177617fdfd5145ae771084210 [mjant_p_h0]=70b87da6659314ef55c1ab998bba0569)
thr=0
for r in $ROBOTS; do
  env=$(fenotipo "$r" | awk '{print $2}')
  [ "$(md5sum data/obsnorm/${env}_v2.txt | cut -d' ' -f1)" = "${MD5[$env]}" ] || { echo "calibración v2 de $env distinta de la congelada"; exit 1; }
  case " ${CASOS:-caso1 caso2} " in *" caso2 "*) tasas "$r" caso2 > /dev/null ;; esac   # el caso 2 sólo se exige si se lanza
  t=2; case $r in ant|ant_p) t=4 ;; esac
  [ "$thr" -eq 0 ] || [ "$thr" -eq "$t" ] || { echo "Ant (4 hebras) se lanza aparte de los otros robots (2 hebras)"; exit 1; }
  thr=$t
done
mkdir -p logs runs_cluster
tasks=logs/tasks_F0_casos_${TAG}_$(date +%Y%m%d_%H%M%S).txt
for seed in $(seq "${S0:-101}" "${S1:-140}"); do           # semilla por fuera: los dos casos avanzan parejos en todo momento
  for r in $ROBOTS; do
    fl=$(fenotipo "$r"); env=$(echo "$fl" | awk '{print $2}')
    for caso in ${CASOS:-caso1 caso2}; do
      dname=$caso; [ "$caso" = caso2 ] && dname=${CASO2_NAME:-caso2}
      d=runs_cluster/F0_casos_$r/$env/$dname/s$seed
      pre=""
      if [ "${EXTEND:-0}" = 1 ]; then                        # alargue: sólo corridas terminadas a g300 que aún no llegan a GENS
        [ -f "$d/best_genome.txt" ] && [ -f "$d/checkpoint.txt" ] || continue
        [ "$(tail -n 1 "$d/test.csv" | cut -d, -f1)" -ge "$GENS" ] && continue
        pre="cp -n $d/best_genome.txt $d/best_genome_g300.txt; cp -n $d/generalization.txt $d/generalization_g300.txt; "
      else
        [ -f "$d/best_genome.txt" ] && continue
      fi
      echo "$pre$BIN $fl --test-every 50 --checkpoint-every 50 --keep-checkpoints --selector static --probs $(tasas "$r" "$caso") --seed $seed --gens $GENS --threads $thr --out $d --quiet"
    done
  done
done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') F0 casos [$TAG]: $n corridas ($ROBOTS; $PART, $MAXCONC simultáneas × $thr hebras, $GENS generaciones, semillas ${S0:-101}–${S1:-140})"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1p;2p' "$tasks"; rm -f "$tasks"; exit 0; fi
dep=(); [ -n "$AFTER" ] && dep=(--dependency="afterany:$AFTER")
sbatch --parsable --job-name="F0_casos_$TAG" --array=0-$((n - 1))%"$MAXCONC" --cpus-per-task="$thr" --mem-per-cpu=1G --time="$TIME" \
       --partition="$PART" "${dep[@]}" --output="logs/F0_casos_${TAG}_%A_%a.out" --export=ALL,TASKS="$tasks",ROOT="$ROOT" scripts_slurm_job.sh
rates=$(for r in $ROBOTS; do echo -n "$r:$(md5sum data/rates/${r}_optuna.txt | cut -c1-8) "; done)
echo "fecha=$(date '+%F %T') paso=casos_$TAG maquina=$(hostname) commit=$(git rev-parse HEAD) binario=$BIN binario_md5=$(md5sum $BIN | cut -d' ' -f1) gens=$GENS robots=\"$ROBOTS\" semillas=${S0:-101}-${S1:-140} tasas_md5=\"$rates\"" >> runs_cluster/F0_PROVENANCE_xi.txt
echo "Avance: ls runs_cluster/F0_casos_*/*/caso*/s*/best_genome.txt 2>/dev/null | wc -l   (meta $n)"
