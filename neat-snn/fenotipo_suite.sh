#!/bin/bash
# Las cinco tareas MuJoCo de Gymnasium que faltaban en la tesis (docs/metodologia-aos.md, sección 50). Agrega cinco nombres a la función `fenotipo` de fenotipo_congelado.sh; las cuatro de siempre no cambian.
#   source fenotipo_congelado.sh; source fenotipo_suite.sh; fenotipo swimmer
# Misma receta de la fase 0: ventana = periodo de control de la librería, impulsos a 200 Hz, y calibración v2 y ganancia sacadas con NEAT estándar por scripts_suite.sh (data/suite/ganancia_<tarea>.txt).
suite_tarea() {   # entorno, ventana en ms, impulsos por ventana
  case $1 in
    ip)      echo "mjip 40 8" ;;             # InvertedPendulum-v5
    swimmer) echo "mjswimmer 40 8" ;;        # Swimmer-v5
    cheetah) echo "mjhalfcheetah 50 10" ;;   # HalfCheetah-v5
    reacher) echo "mjreacher 20 4" ;;        # Reacher-v5
    pusher)  echo "mjpusher 50 10" ;;        # Pusher-v5
    *) return 1 ;;
  esac
}
SUITE_TAREAS="ip swimmer cheetah reacher pusher"
declare -F fenotipo_tesis > /dev/null || eval "fenotipo_tesis() $(declare -f fenotipo | tail -n +2)"
fenotipo() {
  local t e w s g
  t=$(suite_tarea "$1") || { fenotipo_tesis "$1"; return; }
  read -r e w s <<< "$t"; g=data/suite/ganancia_$1.txt; [ -s "$g" ] || { echo "falta $g (scripts_suite.sh)" >&2; return 1; }
  echo "--env $e --window $w --max-spikes $s --i-max $(cat "$g") --obs-norm data/obsnorm/${e}_v2.txt $FENOTIPO_COMUN"
}
