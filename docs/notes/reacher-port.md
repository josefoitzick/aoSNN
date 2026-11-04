---
name: reacher-port
description: "Reacher-v5 (Gymnasium MuJoCo) ported to C++ on MjGymSim as mjreacher / mjreacher_p (2026-11-03 night), validated bit-exact (12/12 episodes); why it is the candidate for the third environment, first static probe (windows 50/100/200, 20 seeds, 1500 gens) and the filter it must pass"
metadata:
  type: project
---

**What.** `mjreacher` (obs 10: cos θ×2, sin θ×2, target xy, θ̇×2, fingertip−target xy) and `mjreacher_p` (drops the two joint
velocities: obs 8), 4 outputs = 2 torques (push-pull, ctrlrange ±1, gear 200), frame_skip 2 (dt 0.02 s), 50 steps per episode
(Gymnasium `max_episode_steps`), no termination. Reward per step = −|fingertip − target| − |a|² (Gymnasium 1.4 code defaults
`reward_dist_weight = 1`, `reward_control_weight = 1`; the docstring says 0.1 but the registry passes no kwargs, so 1 is what the
library runs). Reset: qpos = qpos0 + U(±0.1) (nq 4), target resampled U(±0.2)² until |goal| < 0.2, qvel = U(±0.005) with target
velocities 0. Suffixes `_fs<k>` and `_rn<k>` work as for the other MjGym envs. XML copied from Gymnasium assets to
`neat-snn/data/mujoco/reacher.xml`. Code: `include/neat/mujoco_gym.hpp` (MjReacherSim; body ids via mj_name2id, `get_body_com`
= body xpos), `src/mujoco_gym.cpp`, `src/env_mjgym.cpp` (MjReacherEnv; inputs: cos/sin raw, target /0.2, θ̇ /10, tip−target /0.4),
dispatch in `src/main.cpp` (default max_steps 50), `tests/validate_mjgym_vs_gym.cpp mjreacher`, traces
`tests/data/mjreacher_traces.txt` (`tools_mjgym_dump_trace.py Reacher-v5 … 50`). **Validation: 12/12 episodes identical, max |Δobs| 0,
|Δr| 2e-16.** `solvedThreshold` = −3.75 (Gymnasium reward_threshold); `maxFitness` 0.

**Why Reacher.** Different task family from the pendulums (reaching, not balancing) inside the same library; the target is new every
episode so the fitness is non-memorizable by construction; precision control where a minimal network should suffice and bloat should
hurt (the mechanism behind the AOS wins). Risks: dense distance reward (not survival), may saturate quickly for NEAT, and the control
cost (weight 1) dominates: doing nothing scores ≈ −9 per 50-step episode, random torques ≈ −44, sine ≈ −21; solved is −3.75.

**Cost.** Tiny: 150 × 4 episodes × 50 steps; 30 gens in 5 s at 16 threads → 1500 gens ≈ 10 min at 4 threads.

**Probe launched 2026-11-03 19:40 (mullo, tmux `reacher_probe`).** static, 20 seeds, 1500 gens, `--episodes 4 --reseed --test-episodes 100
--max-hidden 512`, windows 50/100/200 ms (max_spikes 10/20/40), both `mjreacher_p` and `mjreacher` → `runs_cluster/reacher_w{50,100,200}/`.
Filter (as for every candidate): sustained progress, test tracks training, cv ≥ 0.3 across seeds, and the static champion keeps growing
while the curve flattens. If one window passes → 40 pairs static vs mw_rank_lin at 1500 gens (~2 h). Next knobs if it saturates:
`_fs4`/`_fs8` (slower decisions), `_rn30`.

**Also tonight: InvertedPendulum-P fs8 window sweep (static, 20 seeds, 600 gens).** 50 ms: best_ever 84 (cv 0.12), test 32; 100 ms: 92
(cv 0.19), test 39; 200 ms: 83 (cv 0.13), test 40. No window opens a seed tail → IP-P fs8 stays a modest, consistent gain (+14 %,
A12 0.66 at 100 ms); not a large-effect candidate.

Related: [[mujoco-survey]], [[campaign-i-third-env]], [[phenotype-window]].

**Probe result (2026-11-03 22:30): Gymnasium Reacher is a wall for the phenotype → discarded.** Window 50 (20/20 seeds, 1500 gens):
best-of-generation −6.8 at g300, g600 and g1500 (no progress), test −7.8 (cv 0.07; doing nothing scores ≈ −9, solved −3.75), champions bloated
(69 neurons / 229 conns) without gain; window 100 identical so far (−6.5, cv 0.05). Fails the filter on every count (no progress, no
dispersion). Probe killed at 22:30 (windows 100/200 unfinished) to give the cores to the dm_control probes. The control cost (weight 1)
dominates the reward: moving costs more than it earns at this control precision.
