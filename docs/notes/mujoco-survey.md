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
