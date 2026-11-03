---
name: campaign-i-third-env
description: "Campaign I (mullo, launched 2026-11-03 08:25, machine empty, user: 'búsqueda agresiva del tercero'): three honest-protocol 40-pair comparisons in parallel: HalfCheetah-P (600 gens), mjidp full obs at 200 ms (1500 gens), and dpole_nv reseeded persistence at 5000 gens; selection criteria, costs, where results go"
metadata:
  type: project
---

**Context (2026-11-03 08:20):** after Campaign H, two environments have a verified control gain on unseen episodes (dpole_nv +30 %,
MuJoCo mjidp_p@100 ms +27 % at 5000 gens); npcp and rp4 are transient-acceleration contrasts. The user wants a third large-effect
environment and offered the whole machine (load 45 at launch). All runs: `--episodes 4 --reseed --test-episodes 100 --max-hidden 512`,
static vs mw_rank_lin, seeds 1-40, primary measure = test on 100 unseen episodes.

| campaign | env | gens | why | cost | tmux / out |
|---|---|---|---|---|---|
| I-cheetah | `mjhalfcheetah_p` (window 100, divisor 20) | 600 | only locomotion task where the SNN progresses (probe: 3057 of 4800 at g600, cv 0.16, test 2784, rising) | ~6 h/run, 40 concurrent -> ~12 h | `I_cheetah` / `runs_cluster/I_halfcheetah/` |
| I-mjidp200 | `mjidp` full obs, window 200, divisor 40 | 1500 | static probe showed a heavy tail (cv 0.34, max 2200) never compared | ~1.5-3 h/run, 40 concurrent -> ~5 h | `I_mjidp200` / `runs_cluster/I_mjidp_w200/` |
| I-dpole5k | `dpole_nv` reseeded | 5000 | persistence of environment 1 under the honest protocol (needed regardless) | ~1 h/run, 24 concurrent -> ~3 h | `I_dpole5k` / `runs_cluster/I_dpole_reseed5k/` |
Usage after launch: 451 cores ours, load 276 (rising to ~470). The HalfCheetah static probe (12/20 left) keeps running.
Pre-registered bar: A12 >= 0.65, p < 0.01 on the test measure, gap growing with budget. Not launched: Swimmer (solved by both,
cv 0.01-0.03), Hopper/InvertedPendulum (closed), npcp variants (honest tie).
Related: [[campaign-h-reseeded]], [[campaign-g-mjidp-w100]], [[mujoco-survey]], [[phenotype-window]].

## Results (2026-11-03 18:30, all 240 runs done)

| campaign | train gap (last gen) | test gap (100 unseen) | A12 train / test | champion size static -> AOS | verdict |
|---|---|---|---|---|---|
| I-mjidp200 (`mjidp` full obs, 200 ms, 1500 gens, 40 pairs) | 1238 -> 2375, **+92 % [+43, +158]**, 33/40 | 549 -> 1096, **+100 % [+27, +200]**, 30/40 | 0.83 / 0.75, p < 0.0001 / 0.0001 | 87 -> 53 neurons, 245 -> 103 conns | largest honest control gain so far; gap grows (+55 % g600 -> +92 % g1500). A variant of environment 2 (full obs instead of -P, 200 ms instead of 100): does not count as a third environment, reinforces the "minimal network" mechanism |
| I-cheetah (`mjhalfcheetah_p`, 600 gens, 40 pairs) | 3171 -> 3057, −4 % [−10, +4], 15/40 | 2931 -> 2895, −1 %, 16/40 | 0.45 / 0.49, n.s. (AOS below at g300: −10 %, A12 0.35, p 0.02, then closes) | 56 -> 61 neurons (AOS slightly larger) | **tie; discarded**. Low seed dispersion (cv 0.17), both arms grow the same networks: MuJoCo locomotion is not AOS territory (Swimmer, Hopper, Cheetah) |
| I-dpole5k (xi, `dpole_nv` reseeded, 5000 gens, 40 pairs, config identical to H) | g1500: 225 -> 250, +12 % [−9, +39], 17/40; g5000: 294 -> 330, +12 % [−16, +47], 20/40 | 132 -> 157, +19 % [−12, +62], 23/40 | **0.48–0.51 / 0.56, p 0.3–0.9** | 52 -> 23 neurons, 142 -> 50 conns (p 0.002) | **tie on this replica**. Campaign H (mullo, same config, 1500 gens) gave +35 % train / +30 % test with A12 0.68 / 0.67. Static arms agree across replicas (224 vs 225 at g1500); the AOS arm differs (302 vs 250): the AOS effect in dpole_nv is a heavy tail (2–6 seeds take off) and 40 seeds do not pin it down. Pooled 80 pairs at g1500 ≈ +23 %, A12 ≈ 0.58: below the bar |

**Consequences.** (1) Environment 1 (dpole_nv) is no longer a verified large effect: report it with both replicas and the pooled
interval, as a heavy-tail / "sometimes takes off" result; the only robust finding there is the network size (−55 %). (2) Environment 2
(MuJoCo `mjidp_p` @100 ms) is the strongest result: A12 0.73–0.82 across 1500 and 5000 gens, test +14 % -> +27 %; its full-obs variant at
200 ms doubles the test score. (3) InvertedPendulum-P fs8 is a modest, consistent gain (+14 %, A12 0.66). (4) Locomotion closed.
Thesis framing now: AOS pays in MuJoCo pendulum control with partial observation, where it finds the minimal network; elsewhere ties,
with dpole_nv as a heavy-tail case needing more seeds (80–100) to decide. Slides: https://claude.ai/artifact/JD6KdeSgRLbCCSCqb6aXkj
