#!/bin/bash
# Cierre de la tanda de Ant repartida entre xi y mullo (2026-12-21). Se corre desde el notebook, por ssh.
#   bash neat-snn/scripts_ant_cierre.sh estado    que corre en cada maquina y por que generacion va (solo lectura)
#   bash neat-snn/scripts_ant_cierre.sh mezcla    cuando el Optuna de mullo termine: trae su mezcla al repositorio, la copia a xi y lanza
#                                                 alla la mezcla de Optuna en las semillas 701-705 (mullo lanza solo las 706-710)
set -euo pipefail
REPO=$(cd "$(dirname "$0")" && pwd); R='aoSNN/neat-snn'
sx() { ssh -o ConnectTimeout=20 xi "cd ~/$R && $1"; }
sm() { ssh -o ConnectTimeout=20 mullo "cd ~/$R && $1"; }
case ${1:-estado} in
estado)
    echo "== xi"; sx 'squeue -u $USER -h -r -o "%j %T %P" | sort | uniq -c; echo "camino 1: $(ls runs_cluster/{F0_casos,C3P150}_ant/mjant_h0/*/s1*/generalization.txt 2>/dev/null | wc -l) examenes"; sinfo -h -N -p batch,GPU -o "%N ocupados/libres/otros/total: %C"'
    echo "== mullo"; sm 'uptime; tmux ls | grep ANT; tail -n 1 logs/ANT_tope.log 2>/dev/null; grep "^prueba" logs/F0_optuna20_ant_mullo.out | tail -n 3
        tail -qn1 runs_cluster/{F1N,C3P20}_ant/mjant_h0/*/s7*/gen.csv | cut -d, -f1 | sort -n | awk "{a[NR]=\$1} END{print \"camino 2: \" NR \" corridas, gen min \" a[1] \" mediana \" a[int((NR+1)/2)] \" max \" a[NR] \" de 7499\"}"' ;;
mezcla)
    sm '[ -s data/rates/ant_optuna20.txt ] && [ -s results/optuna20_ant.csv ]' || { echo "el Optuna de mullo todavia no termina"; exit 1; }
    if [ "$(sx 'ls -d runs_cluster/F1N_ant/mjant_h0/opt__*/s70[1-5] 2>/dev/null | wc -l')" -gt 0 ] && [ "${FORZAR:-0}" != 1 ]; then echo "xi ya tiene carpetas opt__* 701-705: revisar antes (FORZAR=1 para seguir)"; exit 1; fi
    scp -q mullo:$R/data/rates/ant_optuna20.txt "$REPO/data/rates/"; scp -q mullo:$R/results/optuna20_ant.csv "$REPO/results/"; scp -q "$REPO/data/rates/ant_optuna20.txt" xi:$R/data/rates/
    a=$(sm 'md5sum < data/rates/ant_optuna20.txt'); b=$(md5sum < "$REPO/data/rates/ant_optuna20.txt"); c=$(sx 'md5sum < data/rates/ant_optuna20.txt')
    [ "$a" = "$b" ] && [ "$b" = "$c" ] || { echo "la mezcla no coincide entre maquinas"; exit 1; }
    sx 'C2S0=701 C2S1=701 TANDA=c2opt PART=GPU bash scripts_xi_ant.sh; C2S0=702 C2S1=705 TANDA=c2opt PART=batch bash scripts_xi_ant.sh; squeue -u $USER -h -r -o "%j %T %P %C" | sort | uniq -c' ;;
*) echo "uso: $0 estado | mezcla"; exit 1 ;;
esac
