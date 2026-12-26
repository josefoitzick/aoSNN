#!/bin/bash
# Cuánto trabajan las redes ya evolucionadas (impulsos y eventos de sinapsis por segundo; cuaderno, punto 27), para las secciones 40, 42 y 50 de la metodología. En mullo, desde neat-snn:
#   bash scripts_costo_red.sh usual|tamano|siempre|rescate59|peores10|suite [hebras 8]      -> results/costo_red/<nombre>.csv, una fila por corrida; relanzar agrega sólo las que falten
# No evoluciona nada: repite al campeón de cada corrida en 5 episodios nuevos. El programa se compila solo la primera vez (analysis/costo_red.cpp) contra las bibliotecas de SRC.
set -euo pipefail
cd "$(dirname "$0")"; N=${1:?usual, tamano, pedido, siempre, rescate59, peores10 o suite}; H=${2:-8}; SRC=${SRC:-$HOME/aoSNN_r10src/neat-snn}; X=build/costo_red; O=results/costo_red/$N.csv; mkdir -p results/costo_red
[ -x $X ] || g++ -O3 -march=native -std=gnu++17 -fopenmp $(sed -n 's/^CXX_INCLUDES = //p' "$SRC/build/CMakeFiles/neat_snn.dir/flags.make") analysis/costo_red.cpp "$SRC/build/libneat.a" "$SRC/build/libsnn_core.a" "$SRC/build/libbox2d.a" external/mujoco/lib/libmujoco.so.3.17.0 -Wl,-rpath,"$PWD/external/mujoco/lib" -lpthread -o $X
case $N in
  usual)  P="runs_cluster/AR_USUAL*/*/*/s* runs_cluster/AR_P10ref_*/*/*/s* runs_cluster/AR_P10ctl_*/*/neat2002/s*" ;;
  pedido) P="runs_cluster/AR_PEDIDO*/*/*/s* runs_cluster/AR_PIL[fm]*/*/uni__*/s*" ;;
  tamano) P="runs_cluster/AR_TAMANO*_*/*/*/s*" ;;
  siempre|rescate59)      # aquí el campeón que cuenta es el posterior al cambio (best_genome_post.txt): se mide desde carpetas con enlaces, sin tocar las corridas; en «siempre» va además la red que cada corrida ya tenía
          Q=runs_cluster/_costo/$N; mkdir -p "$Q"; [ $N = siempre ] && D="runs_cluster/AR_SIEMPRE_idp_idp/mjidp/*/s* runs_cluster/AR_SIEMPREf_idp_idp/mjidp/*/s*" || D="runs_cluster/AR_RESCATE59*_idp/mjidp/*/s*"
          for d in $D; do [ -f "$d/generalization_post.txt" ] || continue; e=$Q/$(basename "$(dirname "$d")")_$(basename "$d"); mkdir -p "$e"; ln -sfn "$PWD/$d/config.txt" "$e/config.txt"; ln -sfn "$PWD/$d/best_genome_post.txt" "$e/best_genome.txt"; done
          P="$Q/*"; [ $N = siempre ] && P="$P runs_cluster/AR_P10ref_idp_idp/mjidp/estandar/s*" ;;
  peores10) P="runs_cluster/AR_P10*_*/*/*__*/s*" ;;
  suite)  P="runs_cluster/AR_SUITE_*/*/*/s* runs_cluster/AR_SUITEant_*/*/*/s*" ;;
  *) echo "no conozco $N"; exit 1 ;;
esac
L=$(mktemp); touch $O; for d in $P; do [ -f "$d/best_genome.txt" ] && ! grep -q "^$d," $O && echo "$d"; done > "$L" || true
n=$(wc -l < "$L"); echo "$(date '+%F %T') $N: $n corridas por medir, $H hebras"; [ "$n" = 0 ] || { nice $X "$L" "$O.nuevo" 5 "$H"; if [ -s $O ]; then tail -n +2 "$O.nuevo" >> $O; rm "$O.nuevo"; else mv "$O.nuevo" $O; fi; }
rm -f "$L"; echo "$(date '+%F %T') $(($(wc -l < $O) - 1)) corridas en $O"
