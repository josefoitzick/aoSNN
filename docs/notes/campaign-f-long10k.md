---
name: campaign-f-long10k
description: "Campaign F on xi (GPU nodes as CPU, 2026-11-01 19:45 ->): dpole_nv (F1) and popgym_npcp1 (F2) at 5000 gens, cap 10 000 steps, max_hidden 512, static vs mw_rank_lin, 40 paired seeds; F1 interim at 39 pairs: gap +8 % (g600) -> +33 % (g1500) -> +46 % (g3000) -> +49 % (g5000), A12 0.65, Wilcoxon p 0.005; 5 AOS seeds > 1000 steps vs 0; early gap smaller than Campaign C (cap-64 effect?)"
metadata:
  type: project
---

**Setup:** xi, partition GPU used as CPU (2 x 48 cores, `--mem-per-cpu=1G`, 24 concurrent x 4 threads), arrays
`long10k_dpole` (F1: `dpole_nv --max-steps 10000 --max-hidden 512`) and `long10k_npcp` (F2: `popgym_npcp1_l10000 --max-hidden 512`),
5000 gens, pop 150, seeds 1-40, `static` vs `mw_rank_lin`. Relaunched 2026-11-01 19:45 after the hidden-cap finding ([[hidden-cap]]).
Output stays on xi (`runs_cluster/long10k_*`); CSV via `analysis/export_results.py` (marks up to g5000) -> `results/best_ever_by_run_xi.csv`.

**F1 dpole_nv, FINAL 2026-11-02 19:50 (40 pairs; s10 AOS = 1597, the best of the campaign; static s10 = 1405):** final row below the interim table.
| budget | static mean (median) | mw mean (median) | gap | A12 | MW p | Wilcoxon p | mw > static | seeds >= 500 | seeds >= 1000 |
|---|---|---|---|---|---|---|---|---|---|
| g600 | 205 (184) | 222 (192) | +17 (+8 %) | 0.57 | 0.26 | 0.40 | 22/39 | 1 vs 1 | 0 vs 0 |
| g1500 | 282 (229) | 376 (317) | +94 (+33 %) | 0.63 | 0.045 | 0.005 | 24/39 | 4 vs 9 | 0 vs 0 |
| g3000 | 321 (242) | 468 (375) | +147 (+46 %) | 0.65 | 0.022 | 0.004 | 26/39 | 6 vs 15 | 0 vs 2 |
| g5000 | 348 (291) | 518 (419) | **+170 (+49 %)** | **0.65** | 0.025 | **0.005** | 26/39 | 6 vs 15 | **0 vs 5** |
In task units (1 step = 0.02 s): static 7 s, AOS 10 s of balance on average; best static 1405 (28 s), best AOS 1597+ (32 s);
cap 10 000 (200 s) never reached. The gap keeps opening up to 5000 gens (no asymptote), as in Campaign C, and the tail that the
cap 1000 was cutting in C is now visible (5 AOS seeds > 20 s vs 0 static).

**Final (40 pairs):** g600 205 vs 238, +16 % [-6, +44], A12 0.58, n.s.; g1500 287 vs 396, +38 % [+18, +60], A12 0.63, Wilcoxon p 0.003;
g3000 328 vs 491, +50 % [+22, +82], A12 0.65, p 0.002; **g5000 374 vs 545, +46 % [+21, +77], A12 0.64, Mann-Whitney p 0.03, Wilcoxon
p 0.003, mw > static 27/40, seeds >= 1000 steps: 1 vs 6 (static s10 = 1405, AOS s10 = 1597).**

**Difference from Campaign C at equal budget:** C (cap 1000, max_hidden 64) had +58 % at g600 and +61 % at g1500 (A12 0.70-0.72);
F1 (cap 10 000, max_hidden 512) has +8 % at g600 and +33 % at g1500. The static arm is the same (197 vs 205 at g600); the AOS arm is
slower early (311 vs 222 at g600) and catches up later. Hypothesis: without the 64-hidden cap the AOS grows nets faster and larger
early (as seen in MuJoCo: 170 neurons by g3800 uncapped), which costs weight-tuning time; the cap acted as an unintended
regulariser. To check with the CSV (champion size at g600 per arm) and, if confirmed, it argues for a moderate cap (e.g. 128) or
for a size-aware credit in the AOS. Either way the final verdict at 5000 gens matches C's direction and magnitude (+49 % vs +61 %).

**F2 npcp:** 5/80 at 17:00 (6-12 h per run); expected 2026-11-04.
Related: [[campaign-c-long-runs]], [[campaign-a-npcp-long]], [[hidden-cap]], [[aos-decomposition]].

**Cap check (2026-11-02 17:15):** champion size at g600, 40 seeds each: C (cap 64) static 36 neurons / 117 connections, AOS 41 / 144;
F1 (cap 512) static 33 / 106, AOS **53 / 186**. Static arms identical (fitness 197 vs 205, p 0.54); AOS arm 311 (C) vs 222 (F1) at
g600 (Mann-Whitney p 0.056), 437 vs 376 at g1500 (p 0.32). `maxFitness/solvedThreshold` are not used by the algorithm (only logged),
so the only difference acting below 1000 steps is max_hidden. Direction confirmed: uncapped, the AOS builds ~30 % bigger nets early
and pays for it in fitness; the gap recovers by g3000. Proposed check: 40 AOS seeds with `--max-hidden 128` at 1500 gens on dpole_nv
(0.3-0.5 h/run) to see whether a moderate cap recovers C's early gap; if so, a size-aware credit (penalise growth without rank gain)
is a concrete AOS improvement for the "temporal" environments.

**Cap hypothesis WITHDRAWN (2026-11-02 19:35, `runs_cluster/dpole_h128/`):** 40 paired seeds, AOS with cap 128 vs cap 64 (C):
311 / 437 at g600 / g1500 in both (bit-identical trajectories until the cap first binds, gen 179-1394, then diverge in both
directions; A12 0.51, Wilcoxon p 0.81 at g1500). Static with cap 128: 197 / 278 (= C). So the cap does not change the AOS arm.
The C vs F1 difference has another cause: **xi runs are not replicas of mullo runs** (same seed, different trajectories from gen 0:
1/40 static and 0/39 AOS seeds share best_ever at g600; different compiler/libstdc++ -> different floating-point/RNG paths).
C and F1 are therefore two independent 40-seed realisations of the same experiment, and their disagreement measures the
sampling noise of the gap: bootstrap 95 % CI of the relative gap, C: +58 % [+23, +98] at g600, +61 % [+23, +108] at g1500;
F1: +8 % [-9, +29] at g600, +33 % [+15, +55] at g1500. The heavy-tailed seed distribution makes 40-seed gap estimates wide; the
direction is stable (p < 0.01 in both at g1500) but the magnitude should be reported with its CI (and ideally pooled over
replicates: ~+45 % at g1500). Reproducibility note added to cluster.md.
