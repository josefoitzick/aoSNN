#!/bin/bash
# Calibración y ganancia de las cinco tareas nuevas, con la receta de la fase 0 (docs/metodologia-aos.md, sección 50). Corre en la cola de mullo, paso a paso y sin decidir nada a mano.
#   bash scripts_suite.sh piloto          agrega la vuelta 1: sin normalizar, ganancias 28, 57 y 113, semillas 1-10; y deja en espera el paso v1 de cada tarea
#   bash scripts_suite.sh v1 <tarea>      (lo llama la cola) los 10 campeones de mayor examen de la vuelta 1 -> calibración v1; agrega la escalera de ganancias (10 a 80), semillas 1-10
#   bash scripts_suite.sh v2 <tarea>      (lo llama la cola) los 10 campeones de mayor examen entre la mejor ganancia y sus vecinas -> calibración v2; agrega esa ganancia y sus dos vecinas, semillas 1-20
#   bash scripts_suite.sh elige <tarea>   (lo llama la cola) ganancia final = la de mayor examen medio de las tres; si queda en un extremo se anota (data/suite/nota_<tarea>.txt) y no se sigue buscando
# El campeón de cada corrida se elige reevaluando a los 10 mejores en 30 episodios nuevos. Si dos ganancias empatan, queda la más cercana a 28.
# Todo con NEAT estándar (las tasas por defecto), población 150 por 150 generaciones, codificador de corriente, lector de traza de 50 ms: lo mismo que la fase 0. DRY=1 sólo cuenta.
set -euo pipefail; export LC_ALL=C      # sin esto, con idioma español awk y sort leen «-7.61» como -7
cd "$(dirname "$0")"; source fenotipo_congelado.sh; source fenotipo_suite.sh
P=${1:?piloto, v1, v2 o elige}; PRE=${PRE:-14y8bz}; Q=logs/cola; BIN=build/neat_snn_R11; [ ! -x build/neat_snn_R13 ] || BIN=build/neat_snn_R13; CAL=build/calibra_R11; ESC="10 14 20 28 40 57 80"; mkdir -p $Q data/suite data/obsnorm/raw
[ -x $CAL ] || cp $BIN $CAL                                         # el volcado usa una copia con otro nombre para que el tope de hebras no lo ponga en pausa
corrida() {   # tarea etapa ganancia semilla calibración
  local e w s d; read -r e w s <<< "$(suite_tarea "$1")"; d=runs_cluster/SUITE0_$1/$e/$2_g$3/s$4; [ -s "$d/generalization_reeval.txt" ] && return 0
  echo "$BIN --env $e --window $w --max-spikes $s --i-max $3 ${5:+--obs-norm $5 }$FENOTIPO_COMUN --test-every 50 --checkpoint-every 50 --reeval-top 10 --reeval-episodes 30 --selector static --seed $4 --gens 150 --threads 2 --out $d --quiet"
}
encola() {    # archivo (lee las órdenes de la entrada)
  local n; [ -e "$Q/$1" ] && { cat > /dev/null; echo "ya estaba: $1"; return; }; cat > "$Q/$1.tmp"; n=$(wc -l < "$Q/$1.tmp"); [ "${DRY:-0}" = 1 ] && { head -n 1 "$Q/$1.tmp"; echo "$n corridas"; rm "$Q/$1.tmp"; return; }; mv "$Q/$1.tmp" "$Q/$1"; echo "en la cola: $1 ($n)"
}
espera() { [ "${DRY:-0}" = 1 ] && return; [ -e "$Q/$1" ] && { echo "ya estaba: $1"; return; }; printf '# espera: %s %s\n%s\n' "$2" "$3" "$4" > "$Q/$1.tmp"; mv "$Q/$1.tmp" "$Q/$1"; echo "en espera: $1 ($3 corridas)"; }
notas() { python3 - "$1" "$2" <<'PY'
import glob, re, sys, time                                          # examen de cada corrida: «examen etapa ganancia carpeta», de mayor a menor; espera a que estén los n exámenes completos
while True:
    R = [(float(m[1]), *re.search(r"/(\w+)_g(\d+)/s\d+/", g).groups(), g.rsplit("/", 1)[0]) for g in glob.glob(sys.argv[1] + "/s*/generalization_reeval.txt") if (m := re.search(r"^test_mean=(\S+)", open(g).read(), re.M))]
    if len(R) >= int(sys.argv[2]): break
    print(time.strftime("%F %T"), f"faltan exámenes: {len(R)}/{sys.argv[2]}, espero", file=sys.stderr, flush=True); time.sleep(30)
for r in sorted(R, key=lambda r: (-r[0], r[3])): print(*r)
PY
}
media() { awk '{s[$3]+=$1; n[$3]++} END{for (g in s) printf "%.4f %d %d %.4f\n", s[g]/n[g], g, n[g], (g+0>28 ? g/28 : 28/g)}' | sort -k1,1gr -k4,4g | cut -d' ' -f1-3; }   # «examen medio, ganancia, corridas», la mejor primero
calibra() {   # carpetas de los 10 campeones por la entrada -> archivo de calibración
  local sal=$1 d f=() c raw k; get() { { grep "^$1=" "$c" || true; } | cut -d= -f2; }
  while read -r d; do c=$d/config.txt; raw=data/obsnorm/raw/$(echo "$d" | sed 's|runs_cluster/||; s|/|_|g').txt; k=$(get obs_norm)
    $CAL --env "$(get env)" --window "$(get window_ms)" --max-spikes "$(get max_spikes)" --i-max "$(get i_max)" --encoder current --decode trace --decode-tau 50 $([ -z "$k" ] || [ "$k" = none ] || echo "--obs-norm $k") \
      --eval-genome "$d/best_genome_reeval.txt" --eval-episodes 30 --eval-seed 4242 --dump-obs "$raw" --threads 4 --quiet > /dev/null < /dev/null; f+=("$raw"); done
  [ ${#f[@]} = 10 ] || { echo "se esperaban 10 campeones y hay ${#f[@]}"; exit 1; }
  awk '{n[FNR]+=$1; s[FNR]+=$2; q[FNR]+=$3; if (FNR>m) m=FNR} END{for(i=1;i<=m;i++) printf "%d %.17g %.17g\n", n[i], s[i], q[i]}' "${f[@]}" > "$sal.tmp" && mv "$sal.tmp" "$sal"; echo "$sal: $(wc -l < "$sal") variables, md5 $(md5sum "$sal" | cut -d' ' -f1)"
}
echo "$(date '+%F %T') suite, paso $P ${2:-}"
if [ "$P" = piloto ]; then
  for s in $(seq 1 10); do for t in $SUITE_TAREAS; do for g in 28 57 113; do corrida "$t" piloto $g "$s"; done; done; done | encola "${PRE}a_SUITE0piloto.txt"
  for t in $SUITE_TAREAS; do e=$(suite_tarea "$t" | cut -d' ' -f1); espera "00_${PRE}b_suite_v1_$t.txt" "runs_cluster/SUITE0_$t/$e/piloto_g*/s*/generalization_reeval.txt" 30 "PRE=$PRE bash scripts_suite.sh v1 $t"; done; exit 0
fi
t=${2:?tarea}; e=$(suite_tarea "$t" | cut -d' ' -f1); D=runs_cluster/SUITE0_$t/$e
case $P in
v1)
  notas "$D/piloto_g*" 30 | media | tee data/suite/piloto_$t.txt
  notas "$D/piloto_g*" 30 | awk 'NR <= 10 {print $4}' | calibra data/obsnorm/${e}_v1.txt
  for s in $(seq 1 10); do for g in $ESC; do corrida "$t" escalera "$g" "$s" data/obsnorm/${e}_v1.txt; done; done | encola "${PRE}c_SUITE0escalera_$t.txt"
  espera "00_${PRE}d_suite_v2_$t.txt" "$D/escalera_g*/s*/generalization_reeval.txt" 70 "PRE=$PRE bash scripts_suite.sh v2 $t" ;;
v2)
  notas "$D/escalera_g*" 70 | media | tee data/suite/escalera_$t.txt; g=$(head -n 1 data/suite/escalera_$t.txt | awk '{print $2}')
  V=$(echo $ESC | tr ' ' '\n' | awk -v g="$g" '{a[NR]=$1; if ($1==g) k=NR} END{for(i=k-1;i<=k+1;i++) if (i in a) print a[i]}'); n=$(echo "$V" | wc -l)
  notas "$D/escalera_g*" 70 | awk -v v=" $(echo $V) " 'index(v, " " $3 " ") && ++k <= 10 {print $4}' | calibra data/obsnorm/${e}_v2.txt      # los 10 mejores de la ganancia elegida y sus vecinas
  for s in $(seq 1 20); do for x in $V; do corrida "$t" vecinas "$x" "$s" data/obsnorm/${e}_v2.txt; done; done | encola "${PRE}e_SUITE0vecinas_$t.txt"
  espera "00_${PRE}f_suite_elige_$t.txt" "$D/vecinas_g*/s*/generalization_reeval.txt" $((20 * n)) "bash scripts_suite.sh elige $t" ;;
elige)
  notas "$D/vecinas_g*" "$(($(ls -d "$D"/vecinas_g* | wc -l) * 20))" | media | tee data/suite/vecinas_$t.txt; head -n 1 data/suite/vecinas_$t.txt | awk '{print $2}' > data/suite/ganancia_$t.txt; echo "ganancia de $t: $(cat data/suite/ganancia_$t.txt)$(awk '{print $2}' data/suite/vecinas_$t.txt | sort -n | sed -n '1p;$p' | grep -qx "$(cat data/suite/ganancia_$t.txt)" && echo " (en un extremo de las que se probaron; no se sigue buscando)")" | tee data/suite/nota_$t.txt ;;
*) echo "paso desconocido: $P"; exit 1 ;;
esac
