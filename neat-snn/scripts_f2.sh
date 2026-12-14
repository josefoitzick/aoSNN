#!/bin/bash
# FASE 2 — AOS con estado (docs/metodologia-aos.md §18). Selector `qmix`: inclinación por grupo de operadores (parámetros, crecimiento
# add_*, poda del_*) decidida cada ~500 hijos según el estado de la búsqueda, premiada por la mejora del cuartil superior de la
# población (crédito por generaciones, no por hijo). Binario congelado build/neat_snn_F2 (reproduce bit a bit F1P20 y F1B con static/mw).
#   TANDA=sel   selección, camino 2 (pob 20 × 7500), desde 1/11, semillas 701–710, péndulo/Hopper/Walker, 3 brazos:
#                 qmix_n_g0  (sin estado, gamma 0: bandido por generaciones; ablación del estado)
#                 qmix_s_g0  (estado completo, gamma 0: bandido contextual)
#                 qmix_s_g05 (estado completo, gamma 0.5: aprendizaje por refuerzo)
#               pareado en mullo con F1P20 ref_uniforme (caso 1), ref_optuna20 (caso 2) y mw_ranklin_e2 (AOS sin estado), mismas semillas.
#   Carpetas runs_cluster/F2P20_<robot>/<env>/<brazo>/s<semilla>. Relanzar = reanudar.
#   bash scripts_f2.sh     DRY=1 sólo cuenta   JOBS=90   RUN=parallel|slurm (PART, MAXCONC, TIME)   ARMS="..."   S0 S1   ROBOTS
# Lectura: ~/neat-venv/bin/python analysis/f2_lectura.py
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
source fenotipo_congelado.sh
TANDA=${TANDA:-sel}; RUN=${RUN:-parallel}; DRY=${DRY:-0}; ROBOTS=${ROBOTS:-idp hopper walker}; CAMINO=${CAMINO:-2}
# TANDA=sel2 (segunda vuelta, §19): binario neat_snn_F2b y siete brazos de cuatro hipótesis, mismas semillas y carpetas que sel.
# TANDA=crit (§23): AOS con estado = crítico entrenado fuera de línea por robot (--critic), binario neat_snn_F2d, semillas 711–720
# (reservadas: el crítico no las vio), desde 4–5 partidas: 1/11, Optuna (péndulo y Hopper) y las mezclas aleatorias 1, 3 y 5. En la
# misma tanda corren el AOS sin estado desde cada partida y las aleatorias fijas; 1/11 y Optuna fijas ya están en F1P20 (ref_*).
if [ "$TANDA" = crit ]; then BIN=${BIN:-build/neat_snn_F2d}; S0=${S0:-711}; S1=${S1:-720}
  ARMS=${ARMS:-crit_uni crit_opt crit_a1 crit_a3 crit_a5 mw_uni mw_opt mw_a1 mw_a3 mw_a5 fija_a1 fija_a3 fija_a5}
elif [ "$TANDA" = crit2 ]; then BIN=${BIN:-build/neat_snn_F2e}; S0=${S0:-711}; S1=${S1:-720}   # seccion 24: crítico de paso completo (crit1) y con decisión temprana (crite)
  ARMS=${ARMS:-crite_uni crite_opt crite_a1 crite_a3 crite_a5 crit1_uni crit1_opt crit1_a1 crit1_a3 crit1_a5}
elif [ "$TANDA" = crit4 ]; then BIN=${BIN:-build/neat_snn_F2d}; S0=${S0:-711}; S1=${S1:-720}   # seccion 31: critico con estado de 4 variables (avance, calidad, estancamiento, diversidad)
  ARMS=${ARMS:-crit4_uni crit4_opt crit4_a1 crit4_a3 crit4_a5}
elif [ "$TANDA" = critico ]; then BIN=${BIN:-build/neat_snn_F1i}; ARMS=${ARMS:-q_propio q_ajeno q_comun}
elif [ "$TANDA" = piso ]; then BIN=${BIN:-build/neat_snn_F1i}; ARMS=${ARMS:-mw_piso5 mw_piso7}
elif [ "$TANDA" = islas ]; then BIN=${BIN:-build/neat_snn_F1i}; ARMS=${ARMS:-islas_ctrl islas_libre islas_mw}
elif [ "$TANDA" = sel3 ]; then BIN=${BIN:-build/neat_snn_F2c}; ARMS=${ARMS:-mw_champ_e2 mw_champ_e1}
elif [ "$TANDA" = sel2 ]; then BIN=${BIN:-build/neat_snn_F2b}; ARMS=${ARMS:-freno freno_f timon mwg mw_rankcen_e2 sa_n sa_s}
else BIN=${BIN:-build/neat_snn_F2}; ARMS=${ARMS:-qmix_n_g0 qmix_s_g0 qmix_s_g05}; fi
[ -x "$BIN" ] || { echo "falta $BIN"; exit 1; }
# CAMINO=2: pob 20 × 7500, semillas 701–710, pareado con F1P20. CAMINO=1: pob 150 × 1000, semillas 501–510, pareado con F1B (1/11 y
# mw_ranklin_e2 de la búsqueda del camino 1, mismos flags; el caso 2 del camino 1 está en xi con otras semillas).
if [ "$CAMINO" = 1 ]; then S0=${S0:-501}; S1=${S1:-510}; GENS=${GENS:-1000}; else S0=${S0:-701}; S1=${S1:-710}; GENS=${GENS:-7500}; fi
if [ "$CAMINO" = 1 ]; then HALFW=3; else HALFW=25; fi     # ~500 hijos: 500/150 y 500/20
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909
start() {   # partida -> --probs
  case $1 in
    uni) echo "--probs $UNI" ;;
    opt) if [ "$CAMINO" = 1 ]; then f=data/rates/${R}_optuna2.txt; if [ -s "$f" ]; then echo "--probs $(tr -d ' \n' < "$f")"; else echo SKIP; fi; return; fi   # camino 1: caso 2 = Optuna v2 (archivos de xi)
         case $R in idp) echo "--probs $(tr -d ' \n' < data/rates/idp_optuna20_r3.txt)" ;; hopper) echo "--probs $(tr -d ' \n' < data/rates/hopper_optuna20.txt)" ;; *) echo SKIP ;; esac ;;
    a[0-9]) echo "--probs $(tr -d ' \n' < data/rates/aleatoria_${1#a}.txt)" ;;
    *) echo "partida desconocida: $1" >&2; exit 1 ;;
  esac
}
arm_flags() {
  case $1 in
    qmix_n_g0)  echo "--selector qmix --rl-state none --rl-gamma 0" ;;
    qmix_s_g0)  echo "--selector qmix --rl-state full --rl-gamma 0" ;;
    qmix_s_g05) echo "--selector qmix --rl-state full --rl-gamma 0.5" ;;
    # --- segunda vuelta (§19) ---
    freno)         echo "--selector freno --pmin 0.02" ;;                                             # H1: freno de crecimiento por estado
    freno_f)       echo "--selector freno --pmin 0.02 --brake-grow 0.05 --brake-period $HALFW" ;;     # H1, versión rápida (ventana y umbral a la mitad)
    timon)         echo "--selector timon --pmin 0.02" ;;                                             # H1 bidireccional
    mwg)           echo "--selector mwg --eta 2 --credit rank --lineage 3" ;;                         # H2: mw con compuerta por estancamiento
    mw_rankcen_e2) echo "--selector mw --eta 2 --credit rank --lineage 3 --lineage-mode centered" ;;  # H3: crédito por linaje centrado
    mw_champ_e2)   echo "--selector mw --eta 2 --credit champ" ;;
    mw_champ_e1)   echo "--selector mw --eta 1 --credit champ" ;;                                     # H5: crédito = mejora sobre el campeón reevaluado
    # --- arreglo de la fase 1: mezclas en competencia entre dos islas (§20) ---
    islas_ctrl)    echo "--selector static --islands 2 --island-mode none" ;;                         # control: sólo dividir la población
    islas_libre)   echo "--selector static --pmin 0.02 --islands 2 --island-mode free" ;;             # la isla que progresa menos copia la mezcla de la otra + cambio
    islas_mw)      echo "--selector mw --eta 2 --credit rank --lineage 3 --islands 2 --island-mode lambda" ;;  # cuánto confiar en el crédito lo decide la competencia
    # --- piso por operador: el AOS de la fase 1 sin poder apagar operadores (sin lanzar; espera visto bueno) ---
    mw_piso5)      echo "--selector mw --eta 2 --credit rank --lineage 3 --pmin 0.10" ;;              # ningún operador bajo ~5 %
    mw_piso7)      echo "--selector mw --eta 2 --credit rank --lineage 3 --pmin 0.14" ;;              # ningún operador bajo ~7 %
    # --- §22: mezclas fijas recomendadas por el modelo estado + mezcla -> progreso (analysis/f2_estado_mezclas.py) ---
    q_propio)      echo "--selector static --probs $(tr -d ' \n' < data/rates/q_propio_$R.txt)" ;;   # modelo del propio robot
    q_ajeno)       echo "--selector static --probs $(tr -d ' \n' < data/rates/q_ajeno_$R.txt)" ;;    # modelo entrenado sin ese robot
    q_comun)       echo "--selector static --probs $(tr -d ' \n' < data/rates/q_comun.txt)" ;;       # una mezcla para todos
    # --- §23: crítico fuera de línea. Sufijo = partida: uni (1/11), opt (Optuna pob 20), a<k> (data/rates/aleatoria_<k>.txt) ---
    crit_*)        echo "--selector static --critic data/critic/${R}_c2.txt $(start "${1#crit_}")" ;;
    crit4_*)       echo "--selector static --critic data/critic/${R}_c${CAMINO}_s4.txt $(start "${1#crit4_}")" ;;                                     # mismo critico, estado de 4 variables
    crit1_*)       echo "--selector static --critic data/critic/${R}_c2.txt --critic-alpha 1 $(start "${1#crit1_}")" ;;                       # paso completo en cada decisión
    crite_*)       echo "--selector static --critic data/critic/${R}_c2.txt --critic-early 25 --critic-early-alpha 1 $(start "${1#crite_}")" ;;  # decisión extra en la generación 25, paso completo; después igual que crit
    mw_uni|mw_opt|mw_a[0-9]) echo "--selector mw --eta 2 --credit rank --lineage 3 $(start "${1#mw_}")" ;;
    fija_*)        echo "--selector static $(start "${1#fija_}")" ;;
    sa_n)          echo "--selector sa --pmin 0.02" ;;                                                # H4: política heredada, sin estado
    sa_s)          echo "--selector sa --sa-state full --pmin 0.02" ;;                                # H4 con estado del individuo
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac
}
te=$((GENS / 20)); [ "$te" -ge 1 ] || te=1
if [ "$CAMINO" = 1 ]; then
  base() { echo "$(fenotipo "$1") --test-every 50 --checkpoint-every 50"; }; PFX=F2P150
else
  base() { local fl; fl=$(fenotipo "$1"); echo "${fl/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every $te --checkpoint-every $te"; }; PFX=F2P20
fi
NAME=F2_${TANDA}_c$CAMINO; [ "${SMOKE:-0}" = 1 ] && { PFX=${PFX}smoke; NAME=${NAME}_smoke; }
mkdir -p logs runs_cluster; ts=$(date +%Y%m%d_%H%M%S); tasks=logs/tasks_${NAME}_$ts.txt
for r in ${ORDEN:-$ROBOTS}; do for seed in $(seq "$S0" "$S1"); do for a in $ARMS; do
  env=$(fenotipo "$r" | awk '{print $2}'); d=runs_cluster/${PFX}_$r/$env/$a/s$seed
  [ -f "$d/best_genome.txt" ] && continue
  R=$r; fl=$(arm_flags "$a"); case "$fl" in *SKIP*) continue ;; esac; case "$fl" in *--probs*) ;; *) fl="$fl --probs $UNI" ;; esac
  echo "$BIN $(base "$r") $fl --seed $seed --gens $GENS --threads 2 --out $d --quiet"
done; done; done > "$tasks"
n=$(wc -l < "$tasks")
echo "$(date '+%F %T') $NAME: $n corridas ($ARMS; $ROBOTS; semillas $S0–$S1; camino $CAMINO, $GENS gens; $RUN)"
if [ "$DRY" = 1 ] || [ "$n" -eq 0 ]; then sed -n '1p' "$tasks" | sed 's/--obs-norm [^ ]* //; s/--encoder.*--test-episodes 100 //'; rm -f "$tasks"; exit 0; fi
if [ "$RUN" = slurm ]; then
  jid=$(sbatch --parsable --job-name="$NAME" --array=0-$((n - 1))%"${MAXCONC:-64}" --cpus-per-task=2 --mem-per-cpu=1G --time="${TIME:-72:00:00}" \
        --partition="${PART:-batch}" --output="logs/${NAME}_%A_%a.out" --export=ALL,TASKS="$tasks",ROOT="$ROOT" scripts_slurm_job.sh); where="SLURM $jid"
else
  echo "${JOBS:-90}" > logs/jobs_$NAME
  tmux new-session -d -s "$NAME" "cd $ROOT && nohup parallel -j logs/jobs_$NAME --joblog logs/joblog_${NAME}_$ts.txt < $tasks > logs/${NAME}.out 2>&1"; where="tmux $NAME"
fi
[ "${SMOKE:-0}" = 1 ] || echo "fecha=$(date '+%F %T') paso=$NAME maquina=$(hostname) commit=$(git rev-parse HEAD) binario_md5=$(md5sum $BIN | cut -d' ' -f1) brazos=\"$ARMS\" robots=\"$ROBOTS\" semillas=$S0-$S1 gens=$GENS corridas=$n" >> runs_cluster/F2_PROVENANCE.txt
echo "lanzado: $where. Avance: ls runs_cluster/${PFX}_*/*/*/s*/best_genome.txt | wc -l"
