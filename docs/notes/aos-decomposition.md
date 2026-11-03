---
name: aos-decomposition
description: "static_tuned decomposition of the AOS gain in the three large-effect environments (2026-11-02): dpole_nv = ~100 % temporal adaptation (tuned rates = static), npcp1 = 70 % tuned / 30 % temporal, mjidp_p@100ms = 100 % tuned rates / 0 % temporal; what this means for the thesis and for improving the bandit"
metadata:
  type: project
---

**Method:** `static_tuned` = static selector with the 11 operator rates fixed to the time-average of the MW policy learned by
`mw_rank_lin` in the same campaign (`--probs`, normalised). Same seeds, budget, config as the static and AOS arms. If tuned
reproduces the AOS gain, the gain is "finding the right static mix"; the remainder is "changing the mix over time".

| environment (campaign) | static | tuned | mw_rank_lin | tuned vs static | mw vs tuned | share: mix / temporal |
|---|---|---|---|---|---|---|
| dpole_nv, 1500 gens, cap 1000 (C + control 2026-11-02, 38 pairs) | 275 | 290 (A12 0.52, p 0.72) | 442 (A12 0.68 vs tuned, p 0.008) | +15 | **+153** | **9 % / 91 %** (at g600: -4 % / 104 %) |
| popgym_npcp1_l1000, 1500 gens (A + control 2026-11-01) | 289 | 339 (A12 0.67, p 0.01) | 359 (A12 0.56 vs tuned, p 0.38) | +50 | +20 n.s. | 70 % / 30 % |
| mjidp_p 100 ms, 1500 gens (G + control 2026-11-02, 40 pairs) | 522 | 680 (A12 0.77, p < 0.001) | 646 (A12 0.45 vs tuned, p 0.41) | +158 | -34 n.s. | **100 % / 0 %** |

**Reading.** The same AOS wins in all three, for different reasons. In dpole_nv the mean policy (perturb_w 0.21, add_conn 0.17,
add_node 0.07 ...) applied statically does nothing (tuned champions are even bigger, 70 neurons / 331 connections, without
fitness return): the gain is entirely in WHEN the operators are used (bursts, leader changes ~300 per 1500 gens). In mjidp_p a
tiny shift of the static mix (net structural growth per child halved: add_node 0.05 -> 0.044, del_node 0.01 -> 0.023, add_conn
0.12 -> 0.093) reproduces everything; the AOS's value there is to have found that mix without any manual sweep. npcp is in between.
Thesis sentence: "AOS wins in all three environments; in all it finds the operator mix the environment rewards without manual
tuning, and in dpole_nv (fully) and npcp (partly) it additionally exploits changing that mix during the search."

**Consequences for improving the bandit (frente 2):** (1) where the gain is the mix (mjidp_p), a faster/lower-variance
convergence of the MW to its mean policy is the lever (eta, window, p_min); (2) where it is temporal (dpole_nv), the lever is
credit/timing (lineage, rank credit, burst dynamics), and a state-aware AOS (search phase) is the natural next variant; (3) the
per-environment split itself is a diagnostic: run static_tuned before designing anything.
Related: [[campaign-g-mjidp-w100]], [[campaign-c-long-runs]], [[vocp-and-tuned-control]], [[round4-survival]].

**Size-aware credit implemented (2026-11-02 17:25, `--size-penalty <lambda>`, default 0 = off):** in `Population::assignCredit`,
after the rank credit, a child that did NOT gain rank (credit < 0.5; < 0 for raw credit) gets `credit -= lambda * growth`, where
growth = max(0, dHidden/parentHidden) + max(0, dConns/parentConns) relative to its fitter parent (new fields `parent_hidden`,
`parent_conns` in Genome). Children that improved are never penalised, so structure that pays keeps its credit; structure that
does not is charged to the operator that added it. Recorded in config.txt. Smoke (dpole_nv, 40 gens, seed 1): lambda 0.5 ->
best 115 vs 50, champion 9 vs 13 neurons (one seed, indicative only). **Probe launched 17:27**: dpole_nv `mw_rank_lin`,
`--max-hidden 512 --size-penalty 0.5`, 40 seeds, 1500 gens (tmux `dpole_sp`, `runs_cluster/dpole_sp05/`, 16 concurrent); compare
with the uncapped AOS arm of F1 (222 / 376 at g600 / g1500), the cap-64 arm of C (311 / 437) and the cap-128 arm (running).

**Size-penalty probe result (2026-11-02 19:35, `runs_cluster/dpole_sp05/`, dpole_nv AOS, cap 512, lambda 0.5, 40 seeds):** 261 / 400
at g600 / g1500, champions 83 neurons / 312 connections. vs the uncapped AOS arm of F1 (222 / 376): +41 / +29, A12 0.57 / 0.53,
Wilcoxon p 0.16 / 0.57 (n.s.); vs cap-64 AOS (311 / 437): -37 n.s. Gap vs static (C): +33 % [+10, +59] at g600, +48 % [+15, +86] at
g1500. **No measurable gain**; nets only slightly smaller. Keep the option (default 0) and do not adopt it. Since the cap
hypothesis was withdrawn (see campaign-f-long10k.md), there is no evidence that early over-growth is what limits the AOS in dpole_nv.
