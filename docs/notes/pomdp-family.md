---
name: pomdp-family
description: "The '-P / -V' partially-observable family (Ni et al. 2022 pomdp-baselines; POPGym) as the frame for where the stateless AOS pays; champion-size evidence across 6 envs; new envs lunar_p, lunar_v, pendulum_p, pendulum_np and their static probes (2026-11-01): lunar_p too hard (nobody learns), lunar_v learns with low spread, pendulum_(n)p slow with tiny nets -> the -P mask alone is not sufficient; need survival-type fitness + heavy tail + a large estimator to build"
metadata:
  type: project
---

**Frame (2026-11-01 morning, user's observation):** the AOS wins exactly where the task forces the net to infer hidden
velocities. In the memory-RL literature this is the "-P" (position-only) / "-V" (velocity-only) family of Gymnasium classic
control and Box2D tasks (Ni, Eysenbach, Salakhutdinov, ICML 2022, `pomdp-baselines` wrappers: Pendulum-P/V, CartPole-P/V,
LunarLander-P/V, Hopper-P/V, ...). POPGym names them StatelessCartPole (-P), NoisyStatelessCartPole, VelocityOnlyCartPole (-V),
PositionOnlyPendulum, NoisyPositionOnlyPendulum. Our dpole_nv is the NEAT-original DoublePole-P (Stanley 2002).

**Champion-size evidence (static / mw_rank_lin, 40 seeds each, final gen):**

| env | obs | hidden neurons | connections | result |
|---|---|---|---|---|
| dpole_nv (DoublePole-P) | 3 of 6 | 50 / 57 | 211 / 289 | AOS +61 % |
| npcp1_l1000 (CartPole-P noisy) | 2 of 4 | 39 / 55 | 157 / 261 | AOS +24 % |
| rp4 (4-step memory) | - | 44 / 62 | 201 / 424 | speed-up only |
| pendulum_sb (full obs) | 3 | 14 / 19 | 82 / 93 | tie |
| lunar (full obs) | 8 | 33 / 23 | 188 / 125 | tie |
| vocp_l5000 (CartPole-V) | 2 of 4 | 13 / 15 | 48 / 59 | AOS loses |

Where the AOS wins the champions are large recurrent estimators (50+ hidden) and the AOS builds them bigger (+15..65 %
connections) by cutting the destructive `perturb_w` and spending on structural ops. Where a small reactive controller (full
obs) or a trivial accumulator (-V, bit memory) suffices, there is nothing to build: tie or loss.

**New envs (2026-11-01, `src/env_lunar.cpp`, `src/env_pendulum.cpp`):** `lunar_p` (keeps obs 0,1,4,6,7 = x, y, angle, legs),
`lunar_v` (2,3,5,6,7), `pendulum_p` (cos, sin; rl-tools physics = Pendulum-v1: g 10, dt 0.05, max speed 8, torque 2),
`pendulum_np` (+ N(0, 0.1) clipped). Protocol `--episodes 8 --reseed --test-episodes 100`. Pre-registered prediction: lunar_p and
pendulum_(n)p win, lunar_v ties or loses.

**Static probes (20 seeds, 600 gens; table from the partial 12:00 snapshot; final 20-seed numbers at 13:46: lunar_p training
-5.8 ± 13.1 / test -57.5 / solved 1 %; lunar_v 184 ± 32 (cv 0.17) / test 103 / 42 %; pendulum_p -868 ± 76 (cv 0.09) / test -963 /
3 %; pendulum_np -942 ± 28 (cv 0.03) / test -1037 / 0 %: same verdicts):**
| env | training level (MA50, g600) | curve g50..g600 | test mean | solved | champion neurons | reading |
|---|---|---|---|---|---|---|
| lunar_p | -6 ± 12 (range -24..14) | -42 -24 -15 -12 -7 -8 -6 (flat after g200) | -53 ± 15 | 1 % | 35 | **nobody learns**: too hard for 600 gens (the rp8 / pole2-0.1 regime); prediction fails for the "no progress" reason |
| lunar_v | 190 ± 18 (cv 0.10) | 49 120 144 161 182 182 190 | 104 ± 16 | 44 % | 36 | learns, narrow spread: predicted tie/loss (like vocp) |
| pendulum_p | -849 ± 73 (cv 0.09) | -1100 -1013 -957 -934 -910 -884 -849 (still rising) | -950 ± 54 | 4 % | **9** | slow but tiny nets (3 hidden) and shaped reward -> small spread: predicted tie |
| pendulum_np | -937 ± 26 (cv 0.03) | -1110 .. -938 | -1035 ± 57 | 0 % | 9 | same, harder: predicted tie |
| lunar_wind (full obs + wind) | 100 ± 52 (cv 0.52) | -24 17 37 52 70 82 101 (rising) | 36 ± 43 | 28 % | 43 | **heavy tail + slow sustained progress: the winning regime** -> compare at 40 |

**Conclusion of the probe round:** the -P mask alone is NOT the criterion. Three things must hold at once: (1) the task needs a
large internal estimator (partial observability of velocities under noise/coupling), (2) survival-type, unbounded fitness that
gives a heavy tail across seeds, (3) static NEAT makes slow but non-zero progress. lunar_p fails (3), pendulum_(n)p fail (2)
(shaped return, tiny nets), lunar_v fails (1). lunar_wind passes (2) and (3) with full observation: wind makes the reactive
controller insufficient (it must anticipate gusts), which plays the role of (1). Next: 40-seed comparison on lunar_wind
(pre-registered: gap >= 40 return points on test mean and training, A12 >= 0.65, p < 0.01).

**Why:** User asked whether library POMDPs exist that fit without hand-made variants; they do, and this round tested them.
**How to apply:** Pick candidates by the three conditions, not by the -P label; always run the static-first probe. Related:
[[campaign-d-lunar]], [[vocp-and-tuned-control]], [[round4-survival]], [[campaign-a-npcp-long]].
