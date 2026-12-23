#!/bin/bash
# Cuánto trabajan las redes ya evolucionadas (impulsos y eventos de sinapsis por segundo; cuaderno, punto 27), para las secciones 40, 42 y 50 de la metodología. En mullo, desde neat-snn:
#   bash scripts_costo_red.sh usual|pedido|suite [hebras 8]      -> results/costo_red/<nombre>.csv, una fila por corrida; relanzar agrega sólo las que falten
# No evoluciona nada: repite al campeón de cada corrida en 5 episodios nuevos. El programa se compila solo la primera vez (analysis/costo_red.cpp) contra las bibliotecas de SRC.
set -euo pipefail
cd "$(dirname "$0")"; N=${1:?usual, pedido o suite}; H=${2:-8}; SRC=${SRC:-$HOME/aoSNN_r10src/neat-snn}; X=build/costo_red; O=results/costo_red/$N.csv; mkdir -p results/costo_red
[ -x $X ] || g++ -O3 -march=native -std=gnu++17 -fopenmp $(sed -n 's/^CXX_INCLUDES = //p' "$SRC/build/CMakeFiles/neat_snn.dir/flags.make") analysis/costo_red.cpp "$SRC/build/libneat.a" "$SRC/build/libsnn_core.a" "$SRC/build/libbox2d.a" external/mujoco/lib/libmujoco.so.3.17.0 -Wl,-rpath,"$PWD/external/mujoco/lib" -lpthread -o $X
case $N in
  usual)  P="runs_cluster/AR_USUAL*/*/*/s* runs_cluster/AR_P10ref_*/*/*/s* runs_cluster/AR_P10ctl_*/*/neat2002/s*" ;;
  pedido) P="runs_cluster/AR_PEDIDO*/*/*/s* runs_cluster/AR_PIL[fm]*/*/uni__*/s*" ;;
  suite)  P="runs_cluster/AR_SUITE_*/*/*/s* runs_cluster/AR_SUITEant_*/*/*/s*" ;;
  *) echo "no conozco $N"; exit 1 ;;
esac
L=$(mktemp); touch $O; for d in $P; do [ -f "$d/best_genome.txt" ] && ! grep -q "^$d," $O && echo "$d"; done > "$L" || true
n=$(wc -l < "$L"); echo "$(date '+%F %T') $N: $n corridas por medir, $H hebras"; [ "$n" = 0 ] || { nice $X "$L" "$O.nuevo" 5 "$H"; if [ -s $O ]; then tail -n +2 "$O.nuevo" >> $O; rm "$O.nuevo"; else mv "$O.nuevo" $O; fi; }
rm -f "$L"; echo "$(date '+%F %T') $(($(wc -l < $O) - 1)) corridas en $O"
