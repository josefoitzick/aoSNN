---
name: hopper-port
description: "C++ port of Gymnasium Hopper-v5 (MuJoCo) as NEAT envs `mjhopper` (11 obs) and `mjhopper_p` (Hopper-P of Ni et al. 2022, 5 positions), validated bit-exact on 14 traces (2026-11-02 16:05); cost 9-13 s/gen at 4 threads; static reseeded probe launched; 6 output neurons = 3 push-pull torques"
metadata:
  type: project
---

**Why:** the user wants the thesis anchored in MuJoCo (robotics); after `mjidp_p` (Campaign G) the next step is the locomotion
benchmark of Ni et al. 2022 (pomdp-baselines): Hopper-P. Survival-type (terminates when unhealthy: z <= 0.7, |torso angle| >= 0.2),
reward = 1 per healthy step + forward velocity - 1e-3 |a|^2, TimeLimit 1000 (8 s), 3 continuous torques.

**Files:** `data/mujoco/hopper.xml` (byte copy of the gymnasium asset), `include/neat/mujoco_hopper.hpp` + `src/mujoco_hopper.cpp`
(`MjHopperSim`: reset(qpos[6], qvel[6]) with init_qpos = model qpos0, init_qvel = 0, noise U(-5e-3, 5e-3) injected by the env;
step(ctrl[3]) = 4 x mj_step + mj_rnePostConstraint; obs = qpos[1:] + clip(qvel, +-10); is_healthy as in the library incl. the
+-100 state check), `src/env_mjhopper.cpp` (`mjhopper`, `mjhopper_p`, optional `_fs<k>`; inputs: (z-1.25)*2, angles/3, qvel/10;
outputs 6 -> torques (r0-r1, r2-r3, r4-r5); fitness = library return; solvedThreshold 3800 = Gymnasium reward_threshold),
`tools_mjhopper_dump_trace.py` -> `tests/data/mjhopper_traces.txt` (14 episodes: 6 random 19-39 steps, 3 zero-action ~150 steps
return ~140, 5 sinusoidal ~32 steps), `tests/validate_mjhopper_vs_gym.cpp` -> `build/validate_mjhopper`. Scripts' `flags_env`
treat `mjhopper*` like `mjidp*` (MJIDP_FLAGS).

**Validation (2026-11-02 16:05):** 14/14 identical, |delta obs| 0, |delta reward| 0 (same libmujoco).

**Cost / first numbers:** smoke 10 gens, pop 150, 4 threads, window 100, 4 reseeded episodes: `mjhopper_p` best 437 at g10
(zero-action controller = ~140), 9 s/gen; `mjhopper` 417, 13 s/gen. Episodes are long (the hopper stands ~150 steps doing nothing)
so the SNN cost per episode is ~10x the double pendulum. **Static reseeded probe launched 16:10** (tmux `hopper`,
`runs_cluster/hopper_probe/`, 20 seeds x 2 envs, 600 gens, `--window 100 --max-spikes 20 --max-hidden 512`, 8 concurrent):
expected overnight. Decision rule as always: sustained progress + heavy tail with non-memorisable fitness -> 40-pair comparison.
Reference: PPO reaches ~3000 (hopping forward); "stand still" is 140; a controller that only survives 1000 steps scores ~1000.

**Why / how to apply:** `--env mjhopper_p --episodes 4 --reseed --test-episodes 100 --window 100 --max-spikes 20`; keep
`tests/data/mjhopper_traces.txt` passing after touching `mujoco_hopper.cpp`. Related: [[mjidp-port]], [[campaign-g-mjidp-w100]],
[[phenotype-window]].

**First finished run (2026-11-02 22:00, `mjhopper_p` static s4, 600 gens, 328 min):** best_ever 1037 reached by g150 (1031) and flat
thereafter (1034 at g300, 1037 at g600); test on unseen states 995. Reading: the SNN finds the "stand still for the whole episode"
attractor (healthy reward 1 x 1000 steps) within ~100 gens and never discovers forward hopping (forward reward ~0). No tail, no
progress after g150 -> tie predicted for the AOS; Hopper-P at this phenotype is a standing task, not a locomotion task. Wait for the
other 39 runs before closing, but the pattern is the lunar/vocp one (easy attractor, saturation).
**22:30, 5/20 `mjhopper_p` finished + 16 running:** every finished run sits at 1022-1098 (reached by g150, flat to g600), test 662-995;
running ones already at 1026-1086 at gen ~300 (one at 406 still climbing). `mjhopper` (full obs): 1022-1084 at gen ~400. Confirmed:
the "stand still for 1000 steps" attractor (fitness ~1000 = healthy reward only) is found by every seed in <150 gens and nobody
hops forward. No ladder beyond it at this phenotype -> AOS tie predicted; Hopper-P is not a locomotion task for the SNN as is.
A forward-motion ladder would need either a shaped survival bonus removed (reward = forward only, own variant) or a phenotype
that can coordinate 3 torques rhythmically (CPG-like structure); both are future work.

**`mjhopper_p_h0` (healthy_reward = 0) probe, interim 2026-11-02 23:58 (3/20 done, 17 at gen ~470):** best_ever clusters at 130-131
(fitness reached by g150 and flat: 3 runs) and 204-237 (reached by g150-300 and flat), test ~= training (127, 201: generalises).
Reading: two attractors of "fall forward as far as possible" (one lunge), no sustained progress after g300 and no hopping; the
reward is the distance covered before the fall (~0.1-0.2 m x velocity scale). No ladder -> tie predicted. Hopper-P without the
survival bonus is a long-jump task for this phenotype, not locomotion. Wait for 20/20, then close MuJoCo locomotion as a
phenotype limit (CPG-like rhythmic coordination of 3 torques is out of reach for the rate-coded SNN at 8 ms decisions).
**`mjhopper_p_h0` FINAL (2026-11-03 00:50, 20/20, static reseeded, 600 gens):** best_ever 171 / 189 / 197 at g150 / 300 / 600 (range
130-237, cv 0.20), test 188 (generalises). Flat after g300: the lunge attractor. Closed: Hopper-P, with or without the survival bonus,
is not a locomotion task for this phenotype; AOS tie predicted, no 40-pair run.
