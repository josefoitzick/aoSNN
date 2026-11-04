#!/bin/bash
# Sonda de palancas del fenotipo sobre la mejor base (mjidp completo, ventana 200 ms), NEAT clásico, 20 semillas, 600 gens, protocolo
# resembrado + examen de 100 + curva reservada. Una palanca por brazo; el brazo "base" se repite en xi porque xi y mullo no son réplicas
# bit a bit. Uso (xi): PARTITION=GPU MAXCONC=16 bash scripts_xi_levers.sh   -> runs_cluster/L_<brazo>/
set -e
PARTITION=${PARTITION:-GPU}; MAXCONC=${MAXCONC:-16}; NSEEDS=${NSEEDS:-20}; GENS=${GENS:-600}; TIME=${TIME:-24:00:00}
COMMON="--reseed --test-episodes 100 --test-every 100 --max-hidden 512"
arm() {   # nombre entorno flags
  PARTITION=$PARTITION MAXCONC=$MAXCONC TIME=$TIME OUT=runs_cluster/L_$1 ENVS=$2 CONDS=static NSEEDS=$NSEEDS GENS=$GENS \
  MJIDP_FLAGS="$COMMON $3" bash scripts_slurm_campaign.sh
}
arm base_w200   mjidp     "--episodes 4 --window 200 --max-spikes 40"
arm w400        mjidp     "--episodes 4 --window 400 --max-spikes 80"
arm w600        mjidp     "--episodes 4 --window 600 --max-spikes 120"
arm fs3_w200    mjidp_fs3 "--episodes 4 --window 200 --max-spikes 40"
arm imax40_w200 mjidp     "--episodes 4 --window 200 --max-spikes 40 --i-max 40"
arm ep8_w200    mjidp     "--episodes 8 --window 200 --max-spikes 40"
