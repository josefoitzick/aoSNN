---
name: mujoco-survey
description: "Survey of all 11 Gymnasium MuJoCo envs (v5) against the criteria learned on 2026-11-02 (termination = survival, no trivial attractor such as 'stand still', hidden velocities via -P mask, reaction scale, cost), with a top-3 to probe: Hopper-P with healthy_reward=0 (forward-only, library kwarg), InvertedPendulum-P, Swimmer-P"
metadata:
  type: project
---

**Table (gymnasium 1.4, random policy over 5 episodes):**
| env | obs | act | dt | terminates | healthy reward | random: steps, return | fit |
|---|---|---|---|---|---|---|---|
| InvertedPendulum | 4 | 1 | 0.040 | yes | - | 5, 4 | survival, cheap; -P = 2 inputs; likely easy with full obs, mid with -P |
| InvertedDoublePendulum | 9 | 1 | 0.050 | yes | 10 | 7, 55 | done (env 3) |
| Hopper | 11 | 3 | 0.008 | yes | 1 | 23, 15 | with healthy_reward=1 collapses to "stand still" (probe 2026-11-02); with `healthy_reward=0` (constructor kwarg) reward = forward only + termination on fall: survival + progress, no trivial attractor |
| Walker2d | 17 | 6 | 0.008 | yes | 1 | 24, 1 | same as Hopper, bigger; after Hopper |
| HalfCheetah | 17 | 6 | 0.050 | no | - | 1000, -252 | no termination; forward reward; crawling attractor; expensive |
| Ant | 105 | 8 | 0.050 | yes | 1 | 88, -49 | 105 obs (contact forces), 8 actions: too big |
| Swimmer | 8 | 2 | 0.040 | no | - | 1000, 6 | no termination, forward reward, slow dynamics, 2 actions; -P = 3 angles; cheap locomotion without a standing attractor (dense reward: tie risk) |
| Reacher | 10 | 2 | 0.020 | no | - | 50, -42 | dense distance reward: pendulum-like, no |
| Pusher | 23 | 7 | 0.050 | no | - | 100, -154 | no |
| Humanoid | 348 | 17 | 0.015 | yes | 5 | 25, 118 | out of reach |
| HumanoidStandup | 348 | 17 | 0.015 | no | - | 1000, 32849 | out of reach |

**Top 3 to probe (static reseeded, 10-20 seeds, 600 gens, window 100, fs as library default):**
1. **Hopper-P, `healthy_reward=0`** (constructor kwarg of the library env, like frame_skip): fitness = forward progress - ctrl cost,
   episode ends on fall. Removes the stand-still attractor; the ladder is "move forward without falling" (survival + progress, the
   dpole_nv-like structure). Port cost: one parameter in `MjHopperSim` (`HEALTHY_REWARD` -> spec). Risk: the SNN never produces
   a gait (random return ~15 -> everything negative/near zero; progress may be nil).
2. **InvertedPendulum-P** (positions only: x, theta): the easy end of the MuJoCo balancing family; same code path as mjidp
   (XML inverted_pendulum.xml, nq 2, nv 2, nu 1, dt 0.04, terminates |theta| > 0.2). Expected: full obs saturates (1000) quickly;
   -P may show the velocity-estimation ladder at a scale where the SNN reaches a decent fraction of the cap (the "near the cap"
   case the user wants). Port cost ~1 h.
3. **Swimmer-P** (3 joint angles, 2 torques, dt 0.04): locomotion without termination and without a standing attractor; cheap;
   dense forward reward (tie risk per the pendulum/lunar pattern) but it is the only cheap locomotion task where "do nothing"
   scores ~0 and any coordination pays. Port cost ~2 h (reward = x velocity - 1e-4 ctrl^2, obs qpos[2:] + qvel).
Not proposed: Walker2d/Ant (same attractor problem as Hopper at larger cost), HalfCheetah (no termination, crawling attractor,
expensive), Reacher/Pusher (dense distance), Humanoid* (size).
Related: [[hopper-port]], [[mjidp-port]], [[campaign-g-mjidp-w100]], [[phenotype-window]].

**Probe results (2026-11-03 00:50):** InvertedPendulum: saturates at 1000 by g44 (full) / g63 (-P) -> killed, tie certain.
Hopper-P h0: 197 at g600, flat from g300, cv 0.20 -> closed (lunge attractor). **Swimmer (both variants, 40 runs, gen ~210-290 of 600):
best_ever already 314 (-P, range 225-348) and 324 (full, 278-353), rising from 256-304 at g150; random policy ~6, Gymnasium
reward_threshold 360 (PPO level).** The SNN swims: the only locomotion task where it does. Low spread so far (cv ~0.1-0.2); wait for
g600 and the test on unseen states (~03:00) before deciding on a 40-pair comparison.

**Swimmer FINAL (2026-11-03, 20+20 seeds, static reseeded, 600 gens):** Swimmer-P 345 (range 321-354, cv 0.03), test 341; full 356
(351-359, cv 0.01), test 353; reference 360. **Saturates at the PPO level with no spread -> tie certain, closed** (the lunar pattern:
the SNN solves it, so both methods will). First MuJoCo task the SNN solves outright.
**HalfCheetah interim (5/10 -P, 4/10 full done; ~6 h/run):** HalfCheetah-P 967 / 2270 / 3057 at g150 / 300 / 600 (range 2426-3714,
cv 0.16), test 2784 (cv 0.12), 63 neurons; full obs 3833 (cv 0.10), test 3632; reference 4800 (PPO). **The SNN runs**: 64 % of the
reference on positions only, still rising at g600, moderate spread, generalises. Best locomotion candidate; a 40-pair comparison
costs ~6 h/run (xi after the fs2 long run, or mullo overnight at 24 concurrent = ~20 h). Decide with the 20/20.

**InvertedPendulum-P difficulty ladder via library kwargs (2026-11-03 09:25, static reseeded, 10 seeds, 600 gens, window 100):**
`frame_skip` 5 (decision every 100 ms): ALL seeds at the cap 400 by g~500 -> saturates (too easy). `frame_skip` 10 (200 ms): 37 of 200,
flat from g150, test 16 -> wall (too hard); + reset noise 0.10: 33. No sweet spot between 5 and 10 at the first try; second rung
launched: fs7, fs8 and fs5 + reset_noise 0.30 (`runs_cluster/ip_ladder/`). New suffix `_rn<k>` = reset_noise k/100.
Cheetah comparison: ~70 gens/h at 80 concurrent -> done ~16:30 (static s1 at g64 identical to the probe: deterministic on the same machine).
**Ladder complete (09:50):** fs5 100 % of cap (saturates; +reset noise 0.30: 90 %, test 30 %), **fs7 57 % (119/134/162 at g150/300/600,
rising, cv 0.15, test 23 %)**, fs8 37 % (70/84/92, cv 0.13, test 16 %), fs10 19 % (wall). The sweet spot is fs7 (one decision per 140 ms):
sustained progress, headroom, partial generalisation; spread only moderate (cv 0.15, below the 0.3 that preceded the wins). Nets
minimal (10-11 neurons). Cheap (10 min/run) -> 40-pair comparisons launched for fs7 and fs8 (`runs_cluster/I_ip_mjip_p_fs7/`, `_fs8/`,
tmux `ip_cmp`, 24 concurrent, ~40 min each).

**InvertedPendulum-P fs7, 40-pair comparison FINAL (2026-11-03 10:35, 600 gens, reseeded, `runs_cluster/I_ip_mjip_p_fs7/`):** test on
100 unseen states 72.3 vs 79.8 (+10 % [0, +21], A12 0.64, Mann-Whitney p 0.037, Wilcoxon p 0.050, 27/40); training best_ever 168 vs
180 (+7 % [0, +15], A12 0.63, p 0.04); gap by generation +3/+6/+9/+10/+7/+9/+12 (g50..g600): small and flat, not growing. Seeds with
test >= 80: 13 vs 23. In seconds: 10.1 vs 11.2 s (cap 40 s). **Below the pre-registered bar (A12 >= 0.65, p < 0.01): a small marginal
gain, not a third large-effect environment.** The 21-pair interim (+19 %, A12 0.72) regressed to the mean: the usual 40-seed lesson.
Nets minimal in both arms (9-10 neurons). fs8 comparison running (24/80).
**InvertedPendulum-P fs8 FINAL (40 pairs, 2026-11-03 11:05):** see the line in CLAUDE.md 11:05; same picture as fs7 with a slightly
larger but still marginal gain. InvertedPendulum-P closed as a third-environment candidate.
