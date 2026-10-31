#!/bin/bash
cd /mnt/c/Users/user/Desktop/AOS_RL/neat-snn
~/neat-venv/bin/python tools_popgym_dump.py data/popgym/repeat_previous_k5.txt 5 64
~/neat-venv/bin/python tools_popgym_dump.py data/popgym/repeat_previous_k6.txt 6 64
~/neat-venv/bin/python -c "import gymnasium.envs.classic_control.cartpole as c, inspect; src=inspect.getsource(c.CartPoleEnv); i=src.find('def step'); print(src[i:i+2600]); j=src.find('def reset'); print(src[j:j+900])"
~/neat-venv/bin/pip download bsuite --no-deps -d /tmp/bs -q 2>&1 | tail -1; ls /tmp/bs 2>/dev/null
