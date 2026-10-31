#!/bin/bash
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
~/neat-venv/bin/python tools_popgym_dump.py data/popgym/repeat_previous_k4.txt 4 64
~/neat-venv/bin/python tools_popgym_dump.py data/popgym/repeat_previous_k8.txt 8 64
head -c 200 data/popgym/repeat_previous_k4.txt
