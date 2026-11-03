---
name: campaign-a-npcp-long
description: "Campaign A result (mullo, 2026-10-31 21:30): POPGym NoisyPositionOnlyCartPole with 1000-step cap, 1500 gens, 40 paired seeds: sigma 0.1 static 289 vs mw_rank_lin 360 steps (+70, +24 %), A12 0.72, p 0.0009, gap grows linearly 17 -> 70; sigma 0.2 +27 steps (+15 %), A12 0.73, p 0.0004. Pre-registered bar met: second environment confirmed"
metadata:
  type: project
---

**Setup:** `popgym_npcp1_l1000`, `popgym_npcp1_l2000` (NoisyPositionOnlyCartPole, library default noise_sigma 0.1, max_episode_length
1000 / 2000) and `popgym_npcp2_l1000` (sigma 0.2); `--episodes 4`, pop 150, 1500 gens, paired seeds 1-40, `static` vs
`mw_rank_lin`; mullo, `scripts_npcp_long.sh` (240 runs, 15:51 -> 21:20, ~20-90 min each at 4 threads on a saturated machine).
Raw runs in mullo `runs_cluster/npcp_long/`; compact summary in `neat-snn/results/best_ever_by_run_mullo.csv`.

**Pre-registered success criterion (docs/plan-campanas.md, Campaign A):** gap of tens of steps over hundreds (~20 % or more),
p < 0.01, A12 >= 0.65, gap growing with generations.

**Results (best_ever at gen 1500, n = 40 pairs):**

| env | static | mw_rank_lin | gap | A12 | Mann-Whitney p | Wilcoxon paired p | AOS better | gap g150/300/600/900/1200/1500 |
|---|---|---|---|---|---|---|---|---|
| npcp sigma 0.1, cap 1000 | 289 ± 54 (median 284) | 360 ± 96 (median 349) | **+70 steps (+24 %)** | 0.72 | 0.0009 | 0.0005 | 30/40 | +17 +29 +40 +53 +66 +70 |
| npcp sigma 0.1, cap 2000 | 289 ± 54 | 360 ± 96 | +71 (+24 %) | 0.71 | 0.0010 | 0.0005 | 30/40 | identical to cap 1000 seed by seed: nobody exceeds 1000 steps |
| npcp sigma 0.2, cap 1000 | 178 ± 24 (median 179) | 205 ± 34 (median 203) | +27 (+15 %) | 0.73 | 0.0004 | < 0.0001 | 33/40 | +9 +17 +20 +23 +25 +27 |

- Quantiles sigma 0.1 (p10/p50/p90): static 223/284/359, AOS 245/349/478; seeds above 300 steps: static 17/40, AOS 27/40.
  The AOS shifts the whole distribution and stretches the upper tail (p90 +119 steps), as in dpole_nv.
- The gap grows roughly linearly with generations and has not saturated at 1500 gens (same signature as dpole_nv: +5 -> +114
  between gens 50 and 600). With the 200-step library cap the same task gave only +8 steps (n = 10-23): the cap was hiding the effect.
- sigma 0.2 is harder (static 178 vs 289), the effect is smaller in steps but just as consistent (33/40). Report sigma 0.1 (the
  library default) as the environment and sigma 0.2 as a robustness check.

**Verdict:** the pre-registered bar is met: **popgym_npcp (sigma 0.1, cap 1000) is the second environment** of the thesis, with a
moderate-to-large effect (+24 %, growing). The triad is now dpole_nv (+58 %) / npcp long (+24 %) / rp4 (small, consistent), with
LunarLander (Campaign D) running as a possible upgrade of the third slot.

**Pending controls (cluster 2):** `static_tuned` with the MW's average policy on npcp sigma 0.1 cap 1000 (40 seeds; if it loses to
`mw_rank_lin` as in dpole_nv, the temporal-adaptation story is confirmed on the second environment too).

**Why:** Hypothesis of Campaign A ("the 200-step cap crushes the tail where the AOS gain lives") confirmed.
**How to apply:** Use `popgym_npcp1_l1000 --episodes 4` as the canonical second environment; cap 2000 is redundant. Related:
[[screening-round3]], [[round4-survival]], [[exp3-findings]], [[lunar-protocol]].

**GENERALISATION CHECK (2026-11-02 21:55, `--eval-genome` on 100 unseen episodes, `--eval-seed 999`, same `--episodes 4`):** Campaign A
champions (npcp1_l1000, 1500 gens, 4 FIXED episodes per run) score static 289 / AOS 359 on their training episodes but **59 / 58 steps
on unseen episodes (A12 0.46, p 0.51)**: the +24 % does NOT transfer; both arms memorise the 4 training episodes (noise sequences
and initial states are seeded, so the same 4 episodes repeat every generation). Same picture as dpole_nv (Campaign C) and as
mjidp_p under the fixed-state protocol. Only Campaign G (mjidp_p, reseeded 4 episodes/gen) has a gain that survives on unseen
states (+14 %, A12 0.73). Static reseeded probe launched 21:55 (`runs_cluster/npcp_reseed/`, 20 seeds, 600 gens,
`--reseed --test-episodes 100`) to see whether the search still shows a tail under an honest, non-memorisable fitness.
