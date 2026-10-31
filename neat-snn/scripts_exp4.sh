#!/bin/bash
# Experimento 4: AOS con estado (mwctx, contexto = rango del padre, cuantiles 0.5/0.9) en la terna
# dpole_nv, popgym_rp4, popgym_npcp. 40 semillas, 600 gens. Las condiciones static y mw_rank_lin de
# dpole_nv (runs/exp3) y popgym_rp4 (runs/screen, 40 semillas) ya existen; para popgym_npcp se completan
# aquí las semillas 11-40. Una cadena por entorno, 5 hilos cada una.
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
BIN=./build/neat_snn_ctx
declare -A SEL=( [static]="--selector static" [mw_rank_lin]="--selector mw --credit rank --lineage 3" [mwctx3_rank_lin]="--selector mwctx --ctx 0.5,0.9 --credit rank --lineage 3" [mwctx2_rank_lin]="--selector mwctx --ctx 0.9 --credit rank --lineage 3" )
run() {  # env flags outroot conds seeds
  local env=$1 flags=$2 outroot=$3 conds=$4 seeds=$5
  for sel in $conds; do
    for seed in $seeds; do
      d=$outroot/$env/$sel/s$seed
      [ -f $d/best_genome.txt ] && continue
      $BIN --env $env $flags ${SEL[$sel]} --seed $seed --pop 150 --gens 600 --threads 5 --out $d --quiet
    done
    echo "done $env $sel"
  done
}
S40=$(seq 1 40 | tr '\n' ' '); S30=$(seq 11 40 | tr '\n' ' ')
( run dpole_nv "" runs/exp4 "mwctx3_rank_lin mwctx2_rank_lin" "$S40" ) &
( run popgym_rp4 "--episodes 8" runs/exp4 "mwctx3_rank_lin" "$S40" ) &
( run popgym_npcp "--episodes 8" runs/exp4 "mwctx3_rank_lin" "$S40"; run popgym_npcp "--episodes 8" runs/screen "static mw_rank_lin" "$S30" ) &
wait
echo "EXP4 COMPLETE"
