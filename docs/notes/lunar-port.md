---
name: lunar-port
description: "C++ port of Gymnasium LunarLander-v3 (discrete) as NEAT env `lunar` (2026-10-31, mullo): Box2D 2.3 source from pybox2d, step-by-step validation against Gymnasium traces (12/12 episodes identical to float32 rounding), pitfalls (referenceAngle, Python.h shim), smoke/probe numbers, campaign D design for the SLURM cluster"
metadata:
  type: project
---

**Why LunarLander (decided 2026-10-31 with the user):** after re-reading the mechanism (see `round4-survival.md`, section on
what the AOS actually does: it cuts the destructive `perturb_w` from 0.5 to ~0.12-0.24 on average and re-raises it in bursts;
the "top operator must swap" diagnostic was looking at the wrong signal), the only new LIBRARY candidates with a real
chance of a large effect are Box2D LunarLander (first) and BipedalWalker (second, same dependency). Criteria: episode ends on
crash (implicit survival), reward has large discrete jumps (land +100 / crash -100) => two serial skills (controlled descent,
then touchdown), heavy tail across seeds known from NEAT practice, 4 discrete actions (rate-coded argmax), standard benchmark.
Risk: the shaping term is smooth; shaped fitness collapsed seed variance in pendulum/acrobot.

**Files:**
- `include/neat/lunar_sim.hpp`, `src/lunar_sim.cpp`: `LunarSim` = line-by-line translation of `LunarLander.reset()/step()`
  (gymnasium 1.4.0). Randomness (12 terrain heights U(0,H/2), initial force U(-1000,1000)^2, per-step engine dispersion
  U(-1,1)^2) is injected, so the NEAT env seeds it per episode and the test replays Python traces. Particles are not
  simulated (Gymnasium only creates them with render_mode and they never touch the lander).
- `src/env_lunar.cpp`: env `lunar`; fitness = library return (shaping + bonuses - fuel), averaged over `--episodes` (use 4);
  cap `--max-steps` 1000 (TimeLimit). Action = argmax of 4 output rates (ties -> lowest index, so a silent net does nothing).
  Obs rescaled to [-1,1]: x, y/1.5, vx/2, vy/2, angle/(pi/2), angular vel, leg contacts. solvedThreshold 200 (Gymnasium).
- Box2D: `external/pybox2d/` (git clone --depth 1 https://github.com/pybox2d/pybox2d, NOT versioned) built as static lib
  `box2d` from `external/pybox2d/Box2D/*.cpp` by our CMake. `third_party/pybox2d_shim/Python.h` (versioned) replaces the
  `<Python.h>` that pybox2d's `b2Settings.h` includes only for `b2Assert` (we print and abort instead).
  Box2D 2.4.1 (erincatto/box2d) was tried first: same bulk statistics but diverges step-by-step once the leg joints hit their
  limits (2.4 rewrote the revolute-joint limit solver). Using the exact 2.3 source that pybox2d wraps removes that.
- `tools_lunar_dump_trace.py` (needs `pip install Box2D pygame` in `~/neat-venv`; both installed on mullo): wraps
  `env.np_random` to record every uniform draw and writes `tests/data/lunar_traces.txt` (12 episodes: 6 heuristic landings,
  6 random crashes; 370 KB, versioned so the cluster can validate without Python Box2D).
- `tests/validate_lunar_vs_gym.cpp` -> `build/validate_lunar` (CMake target): replays the traces and compares obs/reward per
  step; `--heuristic N` runs the library's heuristic controller (ported) on N own episodes; `--verbose <ep>` prints both sides.

**Validation result (2026-10-31):** 12/12 episodes identical to Gymnasium to float32 rounding: max |delta obs| 5.4e-5,
max |delta reward| 4.9e-3 per step, total returns equal to 2 decimals, same episode lengths, same termination (+100 sleep
detection and -100 crashes). Heuristic controller: C++ mean +234, median +268, 91/100 landings vs Python mean +248, median
+264, 95/100 (different random episodes, same distribution). Same validation level as dpole_nv vs Stanley.

**Pitfall that cost an hour:** pybox2d's `revoluteJointDef(bodyA=..., bodyB=..., ...)` silently sets
`referenceAngle = bodyB.angle - bodyA.angle` (Box2D_joints.i) when the kwarg is absent; a plain C++ b2RevoluteJointDef leaves
it 0. Without it the legs start 0.05 rad off, reach the joint limit at step 16 instead of ~23, and everything diverges from there.

**Wind (added 2026-10-31 19:40):** `lunar_wind` = the library's `enable_wind=True` (wind_power 15, turbulence_power 1.5):
lateral force tanh(sin(0.02 i) + sin(0.01 pi i)) * 15 and torque * 1.5 applied each step while no leg touches the ground,
with the two phase indices drawn as integers in [-9999, 9999) at reset (after the initial force, before step(0)). Validated
with 10 extra wind traces: 9/10 identical; the 10th (748 steps, long hover with contacts) diverges at step 518 by a leg-contact
flicker, final return within 0.6. Library references (Python, 100 episodes): heuristic no wind mean 232 / 92 % landings, random
-189; heuristic WITH wind mean 100 / 51 % landings, random -276. Wind is the library's own difficulty knob (like noise_sigma
in POPGym npcp), so it does not count as a tailored environment.

**`--eval-genome <best_genome.txt> --eval-episodes N`** (main.cpp + `src/genome_io.cpp`, reads the saved genome format):
re-evaluates a saved genome on N unseen episodes (seeds eval_seed+k). Prints mean/median/min/max and fraction >= solvedThreshold.

**Cost / behaviour inside NEAT (mullo, saturated machine, 8 threads, pop 150):**
- 4 fixed episodes: 0.6-0.8 s/gen while episodes are short, 1.5-1.9 s/gen once the population hovers/lands. Static probes:
  seed 1 best_ever +58 at g60 (slow), seed 2 +256 at g23 and 267-271 from g27 to g300 (plateau = optimum on those 4 episodes);
  seeds 3-8 at g80: 234 176 259 246 272 252. => **with 4 fixed episodes the task saturates in 40-80 gens in 6/7 seeds: too easy
  for a static-vs-AOS comparison (cartpole_nv-like ceiling).**
- **Generalization of those genomes to 100 unseen episodes is poor**: means +9, -80, -169, +87, +18, +45 (seeds 3-8) and -70
  for the 300-gen seed-2 genome (train 271); landings 1-40 %. The evolved nets memorize the 4 terrains/initial forces. So the
  fitness definition "return on 4 fixed episodes" is the wrong task for LunarLander; it needs more episodes (16: ~3-4 s/gen
  here) and/or wind. Probes `runs_cluster/smoke/lunar_e16/` (16 fixed episodes, no wind) and `lunar_wind_e8/` (8 episodes, wind),
  static, seeds 1-2, 150 gens, launched 19:45; results below decide the Campaign D flags.

**Campaign D (SLURM cluster, 128 threads; scripts `scripts_cluster_setup.sh`, `scripts_slurm_campaign.sh`,
`scripts_slurm_job.sh`):** `lunar`, static vs mw_rank_lin, 40 paired seeds, 1000 gens, `--episodes 4`, 4 CPUs/run, 80 runs,
static first (so `analysis/rankdiag.py` and the seed-variance check can run before the array ends). Pre-registered success
(same bar as the other envs): n = 40, Mann-Whitney p < 0.01, A12 >= 0.65, mean gap >= 40 return points, plus the fraction of
seeds whose best_ever >= 200 (lands). If static alone already lands in most seeds by gen 300 (easy) or never lands (too hard),
say so before interpreting the comparison. BipedalWalker is only ported if lunar shows a heavy tail.

**Why:** User wants a third environment with a large effect from a library benchmark; LunarLander is the strongest candidate.
**How to apply:** `--env lunar --episodes 4`; always keep `tests/data/lunar_traces.txt` passing after touching lunar_sim.cpp.
Related: [[round4-survival]], [[dpole-validation]], [[env-screening]].
