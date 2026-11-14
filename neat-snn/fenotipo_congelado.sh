#!/bin/bash
# FENOTIPO CONGELADO — cierre de la fase 0 (2026-11-13). No editar: las fases 1, 2 y 3 comparan métodos de búsqueda sobre
# exactamente este controlador. Decisión, datos y desviaciones: docs/metodologia-fenotipo.md §11 y §12.
#   source fenotipo_congelado.sh; ./build/neat_snn $(fenotipo hopper) --selector static --seed 101 --gens 150 --threads 2 --out <carpeta>
# Común a los 4 robots: codificador de corriente, lector de traza (tau 50 ms), normalización k = 2 con la calibración v2,
# ventana = periodo de control de la librería, observación completa. Único ajuste por robot: la ganancia de entrada.
#
# robot    entorno       ventana  spikes  ganancia  examen NEAT clásico (20 semillas, 150 gens, 100 episodios nuevos)
# idp      mjidp          50 ms     10       28      27.9 s  (tope 50 s)
# hopper   mjhopper_h0     8 ms      2       40      10.9 m
# walker   mjwalker_h0     8 ms      2       57       9.5 m
# ant      mjant_h0       50 ms     10       14      47.1 m
FENOTIPO_COMUN="--encoder current --decode trace --decode-tau 50 --obs-norm-k 2 --max-hidden 512 --pop 150 --episodes 4 --reseed --test-episodes 100"
fenotipo() {
  local env win ms g
  case $1 in
    idp)    env=mjidp;       win=50; ms=10; g=28 ;;
    hopper) env=mjhopper_h0; win=8;  ms=2;  g=40 ;;
    walker) env=mjwalker_h0; win=8;  ms=2;  g=57 ;;
    ant)    env=mjant_h0;    win=50; ms=10; g=14 ;;
    *) echo "robot desconocido: $1 (idp | hopper | walker | ant)" >&2; return 1 ;;
  esac
  echo "--env $env --window $win --max-spikes $ms --i-max $g --obs-norm data/obsnorm/${env}_v2.txt $FENOTIPO_COMUN"
}
# md5 de la calibración v2 (verificar antes de lanzar una campaña):
#   31a0ebb579af2801e73db28374d8cebb  data/obsnorm/mjidp_v2.txt
#   a8b1383af6d01db2c29f5e8e5fc84b52  data/obsnorm/mjhopper_h0_v2.txt
#   80885ae8b09bfad59e004342ca61da35  data/obsnorm/mjwalker_h0_v2.txt
#   4fe3d06b3ad45b73fa19e9e7165e4f8e  data/obsnorm/mjant_h0_v2.txt
