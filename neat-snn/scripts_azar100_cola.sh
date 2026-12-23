#!/bin/bash
# Filtro de las 100 mezclas en la cola de mullo (docs/metodologia-aos.md, sección 34). Hace lo mismo que scripts_azar100_coord.sh en SLURM: sigue
# solo, sin el notebook. Cada paso es una tarea de la cola que espera a que existan las corridas que necesita.
#   bash scripts_azar100_cola.sh <robot> lanzar     vuelta 1 (semillas 801-802), referencias con 40 semillas y, en espera, el paso 1
#   paso 1 (lo llama la cola): elige las 25 peores, agrega la vuelta 2 (803-806) y deja en espera el paso 2
#   paso 2 (lo llama la cola): elige las 10 y agrega la comparación de la sección 35, con el AOS con estado simple (data/politica/elegida.txt) y menos el AOS sin estado, que queda en espera de data/ciclo/permiso_P10.txt
#   paso ap (lo llama la cola): con H5 leída y el permiso escrito (vacío, o --mascara si se adopta la corrección), agrega el AOS sin estado
# PRE es la prioridad en la cola; los pasos 1 y 2 llevan 00_ delante, para que no esperen turno detrás de corridas de otras pruebas. Repetir un paso no duplica nada.
# Se espera a generalization.txt (el examen, lo último que escribe la corrida) y no a best_genome.txt, que aparece antes (corregido el 23 dic 2026, 09:50).
# La vuelta 2 va con 5 hebras por corrida: son sólo 100, y todo lo que sigue la espera.
# PRE2 y PRE3 (opcionales): prioridad de la comparación de la sección 35 (paso 2), primera y segunda tanda, si no va junto al filtro.
# Los tres robots completos en mullo desde el 23 dic 2026, 05:10 (metodología, sección 34).
set -euo pipefail
cd "$(dirname "$0")"; export ROOT=$PWD; source fenotipo_congelado.sh
R=${1:?robot}; P=${2:?lanzar, 1, 2 o ap}; PRE=${PRE:-14z}; Q=logs/cola; B=runs_cluster/AZ100_$R/$(fenotipo "$R" | awk '{print $2}'); mkdir -p $Q
agrega() { local f=$1; shift; if [ -e "$Q/$f" ]; then echo "ya estaba: $f"; else env RUN=cola PRIO="${f%%_*}" "$@"; fi; }
espera() { [ -e "$Q/$1" ] && { echo "ya estaba: $1"; return; }; printf '# espera: %s %s\n%s\n' "$2" "$3" "$4" > "$Q/$1.tmp"; mv "$Q/$1.tmp" "$Q/$1"; echo "en espera: $1 ($3 corridas)"; }
echo "$(date '+%F %T') filtro de $R, paso $P"
case $P in
lanzar)
  agrega "${PRE}a_AZ100_filtro_$R.txt" ETAPA=filtro S0=801 S1=802 ROBOTS="$R" bash scripts_azar100.sh
  agrega "${PRE}f_AZ100_segunda_$R.txt" ETAPA=segunda LISTA="uniforme optuna" S0=803 S1=840 ROBOTS="$R" bash scripts_azar100.sh
  espera "00_${PRE}b_elegir25_$R.txt" "$B/m*/s80[12]/generalization.txt" 200 "PRE=$PRE bash scripts_azar100_cola.sh $R 1" ;;
1)
  python3 analysis/azar100_elegir.py "$R" 1
  agrega "${PRE}c_AZ100_segunda_$R.txt" HEB=${HEB2:-5} ETAPA=segunda LISTA="$(cat "data/rates/azar100_${R}_peores25.txt")" S0=803 S1=806 ROBOTS="$R" bash scripts_azar100.sh
  espera "00_${PRE}d_elegir10_$R.txt" "$B/m*/s80[3-6]/generalization.txt" 100 "PRE=${PRE2:-$PRE} PRE3=${PRE3:-${PRE2:-$PRE}} bash scripts_azar100_cola.sh $R 2" ;;
2)
  python3 analysis/azar100_elegir.py "$R" 2; python3 analysis/peores10.py prueba "$R" --sin-ap
  P3=${PRE3:-$PRE}      # primera tanda, con PRE: mezcla mala, uniforme, AOS sin estado, árboles y «mantiene»; son 250 corridas y caben a la vez. Segunda, con PRE3: la primera versión del simple, el quinto brazo de Hopper y las líneas del gráfico
  agrega "${PRE}e_P10_$R.txt" bash scripts_ciclo.sh "data/ciclo/P10_$R.txt"
  if [ -x build/neat_snn_R6 ]; then python3 analysis/peores10.py prueba "$R" --simple2; agrega "${PRE}eb_P10sim2_$R.txt" bash scripts_ciclo.sh "data/ciclo/P10sim2_$R.txt"; fi   # segunda versión del AOS con estado simple (cuaderno, 23 dic 2026, 05:16)
  if [ -f data/politica/elegida.txt ]; then python3 analysis/peores10.py prueba "$R" --simple; agrega "${P3}ec_P10sim_$R.txt" bash scripts_ciclo.sh "data/ciclo/P10sim_$R.txt"; fi   # la primera, mismas semillas
  [ ! -f "data/ciclo/P10uni_$R.txt" ] || agrega "${P3}f_P10uni_$R.txt" bash scripts_ciclo.sh "data/ciclo/P10uni_$R.txt"
  agrega "${P3}g_P10ref_$R.txt" bash scripts_ciclo.sh "data/ciclo/P10ref_$R.txt"
  espera "00_${PRE}h_P10ap_$R.txt" data/ciclo/permiso_P10.txt 1 "PRE=$PRE bash scripts_azar100_cola.sh $R ap" ;;
ap)
  python3 analysis/peores10.py prueba "$R" --solo-ap $(grep -v '^#' data/ciclo/permiso_P10.txt)
  agrega "${PRE}e2_P10ap_$R.txt" bash scripts_ciclo.sh "data/ciclo/P10ap_$R.txt" ;;
*) echo "paso desconocido: $P"; exit 1 ;;
esac
