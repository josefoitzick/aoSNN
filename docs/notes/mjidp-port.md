---
name: mjidp-port
description: "C++ port of Gymnasium InvertedDoublePendulum-v5 (MuJoCo 3.17) as NEAT envs `mjidp` (9 obs) and `mjidp_p` (positions only, Ni et al. -P mask): why (library twin of dpole_nv), files, bit-exact validation against Gymnasium traces, cost, static probe numbers (2026-11-01, mullo), campaign design for cluster 2"
metadata:
  type: project
---

**Why (decided 2026-11-01 with the user, after `lunar_wind` tied):** the evidence profile of where the AOS pays
(`pomdp-family.md`, `round4-survival.md`): (1) hidden state that needs a large recurrent estimator (velocities of a coupled or
noisy system), (2) survival fitness without a near cap and with a heavy seed tail, (3) slow but non-zero static progress over
hundreds of generations. MuJoCo InvertedDoublePendulum with the positions-only mask is the LIBRARY twin of dpole_nv: it ends
when the tip falls (y_tip <= 1), TimeLimit 1000, one push-pull action, two coupled poles. If it wins, environment 1 is no
longer "our own environment". Pre-registered prediction: `mjidp_p` wins (same bar as the others: 40 paired seeds, Mann-Whitney
p < 0.01, A12 >= 0.65, gap >= 40 return points ~ 4 balanced steps... see below for the actual scale), `mjidp` (full obs) ties.

**Files:**
- `external/mujoco/` (NOT versioned, 95 MB): official prebuilt `mujoco-3.17.0-linux-x86_64.tar.gz` (include/ + lib/libmujoco.so);
  CMake imports it (`MUJOCO_DIR`), fatal error if missing, build RPATH points to its lib/ so no LD_LIBRARY_PATH is needed.
  `scripts_cluster_setup.sh` downloads it. Python side: `pip install mujoco imageio` in `~/neat-venv` (mujoco 3.17.0, gymnasium 1.4.0).
- `data/mujoco/inverted_double_pendulum.xml` (versioned): byte copy of gymnasium's asset (md5 5af13d94...). Found at runtime
  relative to cwd, then `NEAT_SOURCE_DIR` (compile definition), then `$NEAT_MJIDP_XML`.
- `include/neat/mujoco_idp.hpp`, `src/mujoco_idp.cpp`: `MjIdpSim` = `reset(qpos[3], qvel[3])` (mj_resetData + set + mj_forward,
  like `MujocoEnv.set_state`), `step(ctrl)` = 5 x mj_step (frame_skip 5, dt 0.05) + `mj_rnePostConstraint`, observation
  `[x, sin q1, sin q2, cos q1, cos q2, clip(qvel, +-10) x3, clip(qfrc_constraint[0], +-10)]`, reward
  `10*alive - (0.01 x_tip^2 + (y_tip-2)^2) - (1e-3 v1^2 + 5e-3 v2^2)`, terminated `y_tip <= 1`. One shared read-only mjModel,
  one `thread_local` mjData per OpenMP thread. Reset noise injected by the caller (qpos + U(-0.1,0.1), qvel + 0.1 N(0,1)).
- `src/env_mjidp.cpp`: envs `mjidp` (9 inputs: x, sin/cos as is, qvel/10, qfrc/10) and `mjidp_p` (5 inputs: x, sin/cos only).
  Action = r0 - r1 in [-1, 1] (ctrlrange, gear 500), like dpole. Fitness = library return (~9.36 per balanced step, max ~9360),
  solvedThreshold 9100 (Gymnasium's reward_threshold). `--max-steps` respected (default 1000).
- `tools_mjidp_dump_trace.py` -> `tests/data/mjidp_traces.txt` (versioned, 555 KB, 12 episodes: 6 with a numerically-linearised
  LQR + action noise 0.05-0.5, two of them the full 1000 steps; 6 random, 5-11 steps). Pitfall: a random search over linear gains
  never stabilises this system (max 17 steps); the LQR on finite-difference A, B of one env step does (1000 steps at zero noise).
- `tests/validate_mjidp_vs_gym.cpp` -> `build/validate_mjidp`: replays traces, tolerance 1e-6 obs / 1e-5 reward; `--lqr N` runs
  the fixed LQR gain on own episodes.

**Validation (2026-11-01):** 12/12 episodes identical, worst |delta obs| 0, worst |delta reward| 1.8e-15 (same libmujoco
binary on both sides, so bit-exact is expected; it confirms the wrapper logic: observation order, reward, termination, frame_skip,
rnePostConstraint, set_state). LQR C++: 12/20 episodes reach 1000 steps (9360) at noise 0-0.3.

**Cost / behaviour inside NEAT (mullo, saturated, 4 threads, pop 150, 1 fixed episode per seed = dpole_nv protocol,
`--test-episodes 100`):** 0.1 s/gen while episodes are short (600 gens in ~1 min). Random policy falls in 5-11 steps (0.25-0.5 s
of simulated time; dt 0.05 and gear 500 make it a fast system). Static, 8 seeds, 600 gens: `mjidp_p` best_ever 315-1017
(mean 565, sd 220, cv 0.39), i.e. the best genomes balance ~35-110 steps of 1000; `mjidp` (full obs) 352-661 (mean 504, cv 0.22).
Growth still linear at g600 (be150 467 -> be600 565 for `_p`). Test on 100 unseen initial conditions: 74-184 (memorisation of the
fixed initial state, same as dpole_nv's protocol). => condition (3) holds (slow sustained progress), the tail is heavier without
velocities, and full observation does NOT make it easy for the SNN: the controller itself (50 ms rate windows vs a 50 ms
env step) is the bottleneck. Long static probe (20 seeds, 3000 gens, both envs, `runs_cluster/mjidp_static3k/`,
finished 16:40): `mjidp_p` best_ever mean 894 / 1168 / 1404 at g600 / g1500 / g3000 (sd 570, cv 0.41, range 502-2455), `mjidp`
648 / 812 / 1176 (cv 0.48, range 587-2741). Still rising at g3000 in most seeds (nobody near 9360; best genomes balance ~150
steps), test on unseen initial states ~150 in both, champions large (73-77 neurons, 285-313 connections), 11 min per run at
4 threads on a saturated mullo. => all three conditions hold for `mjidp_p`; full observation does not make it easier for the
SNN, so `mjidp` is a clean control. Campaign E budget set to 5000 gens (curve still open at 3000).

**Why:** the user wants a third large-effect environment from a library, and a replication of dpole_nv in a foreign implementation.
**How to apply:** `--env mjidp_p --test-episodes 100` (scripts add it via `flags_env`); keep `tests/data/mjidp_traces.txt`
passing after touching `mujoco_idp.cpp`; compare against `mjidp` as the full-observation control. Related: [[lunar-port]],
[[pomdp-family]], [[dpole-validation]], [[round4-survival]].

**Campaign E, first run WITH the 64-hidden cap (mullo, 16:43-19:35 on 2026-11-01, stopped at 109/160 when the cap was
discovered, `runs_cluster/mjidp/`; see [[hidden-cap]]):** interim paired result, 26 pairs `mjidp_p` / 25 pairs `mjidp`, 5000 gens.
- `mjidp_p`: TIE at every budget (be600/1500/3000/5000: static 861/1186/1450/1617 vs mw 811/1141/1368/1582; A12 0.45-0.49,
  p > 0.5); test on unseen states 162 vs 147 (A12 0.37, p 0.11); AOS champions +22 % connections (p < 0.001).
- `mjidp` (full observation): AOS AHEAD at every budget: 647/815/1174/1303 vs 815/1092/1431/1602 (+26/+34/+22/+23 %),
  A12 0.67/0.71/0.66/0.65, Mann-Whitney p 0.046/0.013/0.048/0.078, Wilcoxon p 0.011/0.002/0.09/0.11, mw > static 17-19/25.
  Already visible at g600, i.e. before either arm reaches the cap.
- Opposite of the pre-registered prediction (P wins, full obs ties). Both arms memorise the single fixed initial state
  (test ~150-165 << train). Hypothesis to test on the cap-512 rerun (`runs_cluster/mjidp_h512/`, launched 19:37): with 9
  inputs the AOS gains from structural credit (more inputs to wire), while with 5 inputs the velocity-estimation burden makes
  all operators look alike. Treat as provisional until the 40-pair cap-512 run finishes.
