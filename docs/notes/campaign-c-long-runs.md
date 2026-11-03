---
name: campaign-c-long-runs
description: "Campaign C (mullo, 2026-10-31 22:19): dpole_nv and popgym_rp4 at 1500 gens, 40 paired seeds, static vs mw_rank_lin. dpole_nv gap keeps growing (+114 at g600 -> +165 at g1500, +61 %, A12 0.72, 2 AOS seeds hit the 1000 cap; g600 reproduces PC Exp. 3 exactly). rp4 gap SHRINKS (+0.047 at g50, A12 0.78 -> +0.016 at g1500, A12 0.55, p 0.45): the rp4 effect is speed, not asymptote"
metadata:
  type: project
---

**Setup:** `dpole_nv` and `popgym_rp4` (`--episodes 8`), pop 150, **1500 gens**, paired seeds 1-40, `static` vs `mw_rank_lin`;
mullo, `scripts_round4_static.sh` with `OUT=runs_cluster/long`, 160 runs, 17:59 -> 22:19, 25 jobs x 4 threads. Raw runs in mullo
`neat-snn/runs_cluster/long/`; summary in `neat-snn/results/best_ever_by_run_mullo.csv` (campaign `long`). Goal (plan-campanas.md):
thesis figures showing whether the gap keeps opening or saturates.

**dpole_nv (n = 40): the gap keeps opening.**

| gen | static | mw_rank_lin | gap | A12 | Mann-Whitney p |
|---|---|---|---|---|---|
| 50 | 92.7 | 96.4 | +4 | 0.51 | 0.84 |
| 150 | 130.2 | 139.9 | +10 | 0.55 | 0.41 |
| 300 | 152.9 | 194.9 | +42 | 0.65 | 0.022 |
| 450 | 175.9 | 255.9 | +80 | 0.69 | 0.004 |
| 600 | 197.2 | 311.1 | +114 | 0.70 | 0.002 |
| 1000 | 239.8 | 375.2 | +135 | 0.71 | 0.001 |
| 1500 | 271.8 (med 227, sd 148) | 437.2 (med 345, sd 248) | **+165 (+61 %)** | **0.72** | **0.0009** (Wilcoxon 0.0018) |

- AOS better in 29/40 seeds. Tail: seeds >= 300 steps static 7 vs AOS 26; >= 500: 4 vs 13; >= 800: 0 vs 4; **2 AOS seeds reach the
  1000-step cap** (none static; static max 768). Mean of the 5 best seeds: 619 static vs 885 AOS.
- **Reproducibility across machines**: at g600 mullo gives static 197.2 / AOS 311.1, the PC Exp. 3 gave 197.4 / 311.1 with the same
  seeds. The runs are deterministic given the seed (only `elapsed_s` differs); dpole_nv_gen chaos (dpole-validation note) does not
  affect this because the binary and libm are the same on both machines up to the 3rd decimal of the mean.
- Growth per 100 gens: ~+19 (g300-600), ~+5 (g600-1000), ~+6 (g1000-1500): still opening but linearly, no longer accelerating; the
  static curve also keeps climbing (+75 between g600 and g1500), so the task is not saturated at 1500 gens for either.

**popgym_rp4 (n = 40): the gap SHRINKS; static catches up.**

| gen | static | mw_rank_lin | gap (return) | ~cards of 47 | A12 | p |
|---|---|---|---|---|---|---|
| 50 | -0.222 | -0.175 | +0.047 | +1.1 | 0.78 | < 0.001 |
| 150 | -0.173 | -0.124 | +0.048 | +1.1 | 0.76 | < 0.001 |
| 300 | -0.146 | -0.095 | +0.050 | +1.2 | 0.77 | < 0.001 |
| 450 | -0.116 | -0.083 | +0.033 | +0.8 | 0.68 | 0.006 |
| 600 | -0.100 | -0.068 | +0.032 | +0.8 | 0.67 | 0.008 |
| 1000 | -0.061 | -0.037 | +0.024 | +0.6 | 0.61 | 0.09 |
| 1500 | -0.025 | -0.009 | +0.016 | +0.4 | 0.55 | 0.45 (Wilcoxon 0.26) |

- g600 reproduces the PC result exactly (-0.100 / -0.068, A12 0.67, p 0.008). By g1500 the AOS is better in only 23/40 seeds.
- Interpretation: in rp4 the stateless AOS is a **speed-up** (it reaches a given return ~2x sooner during the first 300 gens) but the
  asymptote is the same; with a long enough budget static converges to it. This is the opposite behaviour to dpole_nv and npcp long,
  where the gap grows with the budget. Consistent with the rank diagnostic: in rp4 the useful operator does not change over time
  (constant gap from g50 in the 600-gen runs), so the AOS only corrects a mis-calibrated static prior, which matters less and less.

**Consequences for the thesis.**
- Triad spectrum sharpened: dpole_nv (large, growing), npcp σ 0.1 cap 1000 (large, growing), rp4 (small, **transient**: early
  speed-up that vanishes by 1500 gens). rp4 stays as the contrast case but must be reported as a speed effect with its time course,
  not as an asymptotic gain; the 600-gen number (+0.8 cards, p 0.008) alone would overstate it.
- Report the budget explicitly in every claim: "at 600 gens" vs "at 1500 gens". For dpole_nv both budgets favour the AOS; for rp4
  only the short one. LunarLander (Campaign D, running) may replace rp4 as third environment if it gives a growing gap.
- Figure for the thesis: `neat-snn/results/figs/gap_vs_gens.png` (mean best_ever per generation, both conditions, and the gap, for
  dpole_nv, popgym_npcp1_l1000 and popgym_rp4; script `neat-snn/analysis/long_curves.py`).

**Why:** Plan C asked whether the gap saturates; the answer differs by environment, which is itself a result.
**How to apply:** Always give the gap at two budgets; use rp4 as the example of a transient effect; dpole_nv/npcp as growing effects.
Related: [[campaign-a-npcp-long]], [[exp3-findings]], [[round4-survival]].

**Generations to reach a threshold (added from the duplicate note of the VS Code session; median over 40 seeds, censored at 1500):**
- dpole_nv: to 200 steps static 854 gens (30/40 reach) vs AOS 407 (34/40), A12 0.70, p 0.002; to 300: >1500 (7/40) vs 826 (26/40),
  A12 0.74, p < 0.001; to 500: >1500 (4/40) vs >1500 (13/40), A12 0.62, p 0.010.
- rp4: to -0.10 static 744 gens (35/40) vs AOS 300 (36/40), A12 0.71, p 0.001; to -0.05: 1146 (25) vs 870 (29), A12 0.59, p 0.17;
  to -0.02 and 0.0: no difference (18 vs 19 and 14 vs 14 seeds reach). => rp4 = same asymptote, ~2.5x faster early convergence:
  the "convergence analysis" environment. Report time-to-threshold curves for every environment.

**GENERALISATION CHECK (2026-11-02 21:50, `--eval-genome` on 100 unseen initial states, `--eval-seed 999`):** the Campaign C
champions (dpole_nv, 1500 gens, single fixed initial state per seed = Stanley-style protocol) score static 272 / AOS 437 on their
training state but **65 / 67 steps on unseen states (A12 0.47, p 0.70)**: the +61 % does NOT transfer. Both arms memorise the
one trajectory they were evolved on (same as mjidp_p under the fixed-state protocol, Campaign E). Per-seed best on unseen
states: 136 vs 162 (A12 0.56, n.s.). Consequence: the dpole_nv result as reported measures search efficiency on a fixed
instance, not control ability; the honest version of environment 1 needs the reseeded protocol (`--episodes 4 --reseed
--test-episodes 100`) as in Campaign G. Static reseeded probe launched 21:50 (`runs_cluster/dpole_reseed/`, 20 seeds, 600 gens).
Stanley's original protocol also used one fixed start but required a 625-state generalisation test to declare success.
