#!/bin/bash
~/neat-venv/bin/pip install -q popgym 2>&1 | tail -2
~/neat-venv/bin/python - <<'PY'
import popgym, gymnasium
from popgym.envs.repeat_previous import RepeatPreviousEasy
from popgym.envs.noisy_position_only_cartpole import NoisyPositionOnlyCartPoleEasy
e=RepeatPreviousEasy(); o,_=e.reset(seed=1); print("popgym ok, gymnasium", gymnasium.__version__, "RepeatPrevious obs", o, "len", e.max_episode_length)
c=NoisyPositionOnlyCartPoleEasy(); o,_=c.reset(seed=1); print("cartpole obs", o)
PY
