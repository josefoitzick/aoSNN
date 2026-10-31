#!/bin/bash
# cola: sondeo de memory, luego confirmación de pole2 0.03/0.075 con semillas 11-40
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
cmake --build build -j8 2>&1 | grep -E 'error|Built target neat_snn'
cp build/neat_snn build/neat_snn_screen5
bash scripts_screen7.sh
bash scripts_screen6.sh
echo "QUEUE COMPLETE"
