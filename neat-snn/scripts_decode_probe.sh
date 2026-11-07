#!/usr/bin/env bash
# Sonda de DECODIFICADOR en tiempo real (2026-11-07, mullo): ventana = periodo de control de la librería (Hopper/Walker 8 ms,
# Ant/doble péndulo 50 ms), NEAT clásico, 10 semillas, 150 gens (péndulo 300), normalizado con la ganancia vigente.
# Lectores: count (max-spikes escalado a 200 Hz), trace (tau 50 ms fijo; en Hopper además 20 y 100), membrane, latency.
# Criterio del autor: UN lector para los 4 robots = el de mejor suma de resultados. Salida: runs_cluster/D_<robot>_<lector>/
# Uso: bash scripts_decode_probe.sh            (DRY=1 sólo imprime)
set -u
cd "$(dirname "$0")"
C="--max-hidden 512 --episodes 4 --reseed --test-episodes 100 --test-every 50"
launch() {  # robot env gens threads flags_env lector flags_lector
  local robot=$1 env=$2 gens=$3 thr=$4 fenv=$5 lector=$6 flect=$7
  local out=runs_cluster/D_${robot}_${lector}
  local cmd="OUT=$out ENVS=$env CONDS=static NSEEDS=10 GENS=$gens JOBS=10 THREADS=$thr MJIDP_FLAGS=\"$C $fenv $flect\" bash scripts_round4_static.sh"
  if [ "${DRY:-0}" = 1 ]; then echo "$cmd"; return; fi
  mkdir -p logs
  tmux new -d -s "D_${robot}_${lector}" "cd $PWD && $cmd 2>&1 | tee logs/D_${robot}_${lector}.log"
  echo "lanzado tmux D_${robot}_${lector}"
}
for lect in "count --decode count" "trace --decode trace --decode-tau 50" "membrane --decode membrane" "latency --decode latency"; do
  name=${lect%% *}; fl=${lect#* }
  launch idp    mjidp         300 2 "--i-max 20  --obs-norm data/obsnorm/mjidp.txt         --window 50 --max-spikes 10" $name "$fl"
  launch hopper mjhopper_p_h0 150 2 "--i-max 120 --obs-norm data/obsnorm/mjhopper_p_h0.txt --window 8  --max-spikes 2"  $name "$fl"
  launch walker mjwalker_p_h0 150 2 "--i-max 60  --obs-norm data/obsnorm/mjwalker_p_h0.txt --window 8  --max-spikes 2"  $name "$fl"
  launch ant    mjant_h0      150 4 "--i-max 20  --obs-norm data/obsnorm/mjant_h0.txt       --window 50 --max-spikes 10" $name "$fl"
done
# sensibilidad del tau sólo en Hopper
launch hopper mjhopper_p_h0 150 2 "--i-max 120 --obs-norm data/obsnorm/mjhopper_p_h0.txt --window 8 --max-spikes 2" trace20  "--decode trace --decode-tau 20"
launch hopper mjhopper_p_h0 150 2 "--i-max 120 --obs-norm data/obsnorm/mjhopper_p_h0.txt --window 8 --max-spikes 2" trace100 "--decode trace --decode-tau 100"
