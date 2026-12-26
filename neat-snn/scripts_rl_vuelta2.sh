#!/bin/bash
# Segunda vuelta del rescate (metodología, sección 59), adelantada: espera a que exista la política final del Q-learning de un robot (ya anotada con su md5 y con la prueba de la primera vuelta en la cola) y encola
# sus corridas y las de su gemelo en las 60 poblaciones nuevas. No abre ningún resultado. En mullo:  tmux new-session -d -s VUELTA2 "bash scripts_rl_vuelta2.sh idp 14y7w0af0a6"
cd "$HOME/aoSNN/neat-snn" || exit 1; export LC_ALL=C; r=$1; PR=$2; P=data/politica/rescate; p=RESCATE59bv1_$r
[ -n "$PR" ] || { echo "faltan el robot y la prioridad"; exit 1; }
until [ -s "$P/rq_$r.txt" ] && grep -q "$P/rq_$r.txt" logs/rl/rescate_md5.txt 2>/dev/null && ls logs/cola/*_RESCATE59v1_"$r".txt >/dev/null 2>&1; do sleep 60; done
sleep 30
if grep -q "__gemelo" "data/ciclo/RESCATE59v1_$r.txt"; then G=(--gemelo "$P/rg_{robot}.txt"); else G=(--sin-gemelo "$r"); fi
if [ ! -f "data/ciclo/$p.txt" ]; then python3 analysis/genera_prueba.py --version 1 --q "$P/rq_{robot}.txt" "${G[@]}" --vuelta 2 --robots "$r" --sale data/ciclo || exit 1; fi
ls logs/cola/*_"$p".txt >/dev/null 2>&1 || RUN=cola PRIO=$PR bash scripts_ciclo.sh "data/ciclo/$p.txt"
date "+%F %T segunda vuelta de $r en la cola"
