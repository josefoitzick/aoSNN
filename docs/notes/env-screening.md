---
name: env-screening
description: "Environment screening (2026-10-29): POPGym RepeatPrevious k=4 is the second env where AOS beats static (n=34, p=0.008, A12=0.69); rl-tools memory/memory_long and popgym_rp8 tie; pole2 0.03 and 0.075 did NOT replicate at n=40 (effect only at canonical 0.05); rank-reversal diagnostic; discarded envs"
metadata:
  type: project
---

Goal: thesis needs 3 environments where AOS (mw_rank_lin) beats static NEAT; dpole_nv is the first.

Screened and DISCARDED (runs/screen, static vs mw_rank_lin, 8 seeds):
- cartpole_nv (1000 or 2000 steps, 1 or 4 episodes): static solves it before gen 50 -> too easy.
- pendulum (rl-tools): all selectors tie (Exp 2).
- acrobot / acrobot_nv (shaped tip-height fitness) and cartpole_su / cartpole_su_nv (swing-up, shaped cos fitness): static plateaus by gen 150 with tiny seed variance (sd 1.6-4.5), AOS ties (A12 0.44-0.58). Shaped fitness + 50 ms rate decoding -> all seeds converge to the same behavioural attractor, no credit signal. First acrobot fitness (mean height) was degenerate (windmill = 50 for everyone).
- acrobot_bal (balance inverted): falls in 7 steps always (dt 0.2 too coarse). Dropped.

Lesson: AOS advantage needs slow sustained progress with high seed variance, i.e. survival-type fitness (steps survived). Precedent: Stanley & Miikkulainen 2002 use single pole, double pole with velocities, double pole without velocities as three benchmarks, so dpole variants count as separate benchmarks.

Survival-family screening (runs/screen, 600 gens): dpole (velocities, n=10) tie A12 0.46; dpole_nv_gen (4 episodes) tie 0.33; dpole_nv_hard (`--pole2 0.1`, n=40) tie A12 0.50. BUT pole2 sweep: `--pole2 0.03` A12 0.69 and `--pole2 0.075` A12 0.68 (n=10 each, confirmation with seeds 11-40 running) -> the AOS effect holds for pole2 <= 0.075 and vanishes at 0.1 (too hard). Diagnostic that explains it: in static runs, dpole_nv shows a RANK REVERSAL of operator utility over time (perturb_w P(improve) 63->53 per 1000 while reassign_w/neuron_type/i_offset rise 43->52); in dpole, dpole_nv_gen and dpole_nv_hard the ranking is stable (one operator best throughout, or everything decays together). The AOS selector does shift its probabilities in all cases; it only pays when an alternative operator actually becomes better.

User decision (2026-10-29): final triad = dpole_nv (validate vs Stanley's original code) + rl-tools `memory` (used directly, C++) + POPGym RepeatPrevious (episode bank dumped from the library with tools_popgym_dump.py into data/popgym/, env popgym_rp4/popgym_rp8). User prefers library environments to avoid "tailored environment" criticism. rl-tools headers define non-inline functions: all rl-tools envs must live in src/env_pendulum.cpp (one TU). Screening of memory/memory_long/popgym_rp4/popgym_rp8 (static vs AOS, 10 seeds, 600 gens, --episodes 8) queued in run_queue.sh. Full rl-tools review done (14 branches, 11 envs): nothing else usable (reacher trivial, flag sparse, car/l2f/hyperdrone/ant/bottleneck out of scope). New CLI flags: --pole2; envs acrobot, acrobot_nv, acrobot_bal(_nv), cartpole_su(_nv), memory, memory_long, popgym_rp4, popgym_rp8. Screening analysis: analysis/screen_analysis.py runs/screen.

Library-task results (600 gens, --episodes 8, mw_rank_lin vs static, paired seeds):
- rl-tools `memory` (n=10): -20.0 vs -20.8, A12 0.46 tie. `memory_long` (10 horizon, 60 steps, n=10): -72.0 vs -71.6, A12 0.49 tie. Both: perturb_w is top operator in every window (stable ranking) -> diagnostic predicted the tie.
- **popgym_rp4 (RepeatPrevious k=4): AOS WINS.** n=10: -0.085 vs -0.052 (A12 0.64); confirmation seeds 11-40 (scripts_screen8.sh): FINAL n=40 (paired seeds 1-40): static -0.100+-0.062 (median -0.112) vs AOS -0.068+-0.055 (median -0.073), p=0.008, A12=0.67, AOS better in 29/40 seeds; divergence present from gen 150 (-0.172 vs -0.124). Fitness scale: -1..+1, chance -0.5; nobody solves it, static curve still rising at gen 600. Diagnostic: perturb_w is the WORST useful operator (~80/1000, flat) while the static prior gives it 50%; i_offset leads (~148) and reassign_w/add_node/del_conn rise over time (76->109, 93->124, 67->96). AOS cuts perturb_w 0.45->0.09 from gen 150. So the second mechanism for AOS gain: static prior badly calibrated for the task + utility drift.
- popgym_rp8 (k=8, n=10): -0.165 vs -0.150, A12 0.53 tie (too hard for 600 gens).
- Pole2 confirmation: `--pole2 0.075` at n=37 A12 0.53 (p=0.71) -> the n=10 result (0.68) did NOT replicate; effect is specific to pole2 ~0.05 (canonical). `--pole2 0.03` also did NOT replicate: n=40 static 248+-147 vs AOS 217+-92, A12 0.48 (p=0.73). Both n=10 sweep points were noise. CONCLUSION: the dpole_nv AOS effect exists only at the canonical pole2=0.05 (n=40, p=0.002, A12 0.70); do not claim a difficulty range. Lesson: never trust n=10 A12~0.68, always confirm at n=40.
- Runs of popgym take ~8 min each when 3 chains share the CPU (3 min alone).

**Why:** Avoid re-screening the same dead ends; the "survival-type fitness" criterion is the key design insight for picking environments.
**How to apply:** New candidate envs should have steps-survived fitness or otherwise unbounded slow progress; check static_sd and static_g150 vs static_fin before investing 40 seeds. Related: [[exp3-findings]], [[thesis-aos-neat-snn]].
