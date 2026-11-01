---
name: campaign-c-long
description: "Campaign C result (mullo, 2026-10-31 22:40): dpole_nv and popgym_rp4 at 1500 gens, 40 paired seeds. dpole_nv: 272 -> 437 steps (+165, +61 %), A12 0.72, p 0.0009, gap still growing (+114 at g600 -> +165 at g1500), seeds > 500: 4 vs 13. rp4: the gain is a SPEED-UP, not a final gain: AOS reaches -0.1 at median gen 300 vs 744 (A12 0.71, p 0.001) but at g1500 both tie (-0.025 vs -0.009, A12 0.55, p 0.45)"
metadata:
  type: project
---

**Setup:** `dpole_nv` and `popgym_rp4 --episodes 8`, pop 150, **1500 gens**, paired seeds 1-40, `static` vs `mw_rank_lin`
(`scripts_round4_static.sh`, OUT=runs_cluster/long, 160 runs, mullo 17:59 -> 22:30). Summary CSV: `results/best_ever_by_run_mullo.csv`.

**dpole_nv (entorno 1) at 1500 gens — the effect keeps growing:**

| | static | mw_rank_lin |
|---|---|---|
| best_ever g1500, mean ± sd (median) | 272 ± 150 (226) | **437 ± 240 (344)** |
| gap | | **+165 steps (+61 %)**, A12 0.72, Mann-Whitney p = 0.0009, Wilcoxon p = 0.0018, AOS better 29/40 |
| gap by gens 150/300/600/900/1200/1500 | | +11 / +42 / +114 / +129 / +152 / +165 |
| means by gens | 130 153 197 230 256 272 | 141 195 311 359 408 437 |
| seeds > 300 / > 500 steps | 7 / 4 | 26 / 13 |
| p10 / p50 / p90 | 151 / 226 / 491 | 169 / 344 / 785 |
| gens to reach 200 / 300 / 500 (median; seeds reaching) | 854 (30) / >1500 (7) / >1500 (4) | 407 (34) / 826 (26) / >1500 (13) |

The 600-gen result (+114, +58 %) was not a transient: at 1500 gens the gap is +165 and the curves are still diverging. Static needs
~2x the generations to reach 200 steps and most static seeds never reach 300.

**popgym_rp4 at 1500 gens — the gain is convergence speed, not final performance:**

| | static | mw_rank_lin |
|---|---|---|
| best_ever g1500 (return in [-1, 1]) | -0.025 ± 0.065 | -0.009 ± 0.074 |
| gap | | +0.016 (+0.4 cards of 47), A12 0.55, p = 0.45, AOS better 23/40 → **tie at 1500** |
| gap by gens 150/300/600/900/1200/1500 | | +0.048 / +0.050 / +0.032 / +0.027 / +0.022 / +0.016 (shrinking) |
| gens to reach -0.10 (median; seeds reaching) | 744 (35/40) | **300 (36/40)**, A12 0.71, p = 0.001 |
| gens to reach -0.05 | 1146 (25) | 870 (29), A12 0.59, p = 0.17 |
| gens to reach -0.02 / 0.0 | >1500 (18 / 14) | >1500 (19 / 14): no difference |

The 600-gen result (+0.032, p = 0.008, A12 0.67, `env-screening.md`) was real but it measures a head start: the AOS gets to the
same plateau ~2.5x faster (300 vs 744 gens to -0.1) and static catches up by ~1200 gens. **rp4 is therefore the "convergence
analysis" environment the user asked for**: same final quality, faster convergence. Report it with time-to-threshold curves, not
with final best_ever. It is NOT a third environment with a large final gain.

**Why:** Long runs were needed to tell a persistent gain (dpole_nv, npcp) from a head start (rp4).
**How to apply:** For every environment report both final gap and generations-to-threshold; in the thesis, dpole_nv and npcp
are the "large persistent effect" cases, rp4 the "faster convergence, same asymptote" case. Related: [[campaign-a-npcp-long]],
[[exp3-findings]], [[env-screening]].
