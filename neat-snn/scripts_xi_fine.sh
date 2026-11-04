#!/bin/bash
# Palanca de búsqueda: operador perturb_w_fine (1–2 pesos, σ 0.5) sobre la base mjidp completo 200 ms. 20 semillas, 600 gens.
#   L_fine_w200/{static,mw_rank_lin}: portafolio de 12 (fine 0.15 restado a perturb_w)
#   L_base_w200/mw_rank_lin: AOS con el portafolio clásico de 11 (el static de la base ya lo lanza scripts_xi_levers.sh)
# Uso (xi): PARTITION=GPU MAXCONC=8 bash scripts_xi_fine.sh
set -e
PARTITION=${PARTITION:-GPU}; MAXCONC=${MAXCONC:-8}; NSEEDS=${NSEEDS:-20}; GENS=${GENS:-600}; TIME=${TIME:-24:00:00}
F="--episodes 4 --reseed --test-episodes 100 --test-every 100 --max-hidden 512 --window 200 --max-spikes 40"
PARTITION=$PARTITION MAXCONC=$MAXCONC TIME=$TIME OUT=runs_cluster/L_fine_w200 ENVS=mjidp CONDS="static mw_rank_lin" NSEEDS=$NSEEDS GENS=$GENS \
  MJIDP_FLAGS="$F --fine-rate 0.15" bash scripts_slurm_campaign.sh
PARTITION=$PARTITION MAXCONC=$MAXCONC TIME=$TIME OUT=runs_cluster/L_base_w200 ENVS=mjidp CONDS="mw_rank_lin" NSEEDS=$NSEEDS GENS=$GENS \
  MJIDP_FLAGS="$F" bash scripts_slurm_campaign.sh
