---
name: campaign-e-mjidp
description: "Campaign E result (mullo, 2026-11-01 19:37 -> 11-02 03:47): MuJoCo InvertedDoublePendulum, static vs mw_rank_lin, 40 paired seeds, 5000 gens, max_hidden 512: mjidp_p (positions only) = tie leaning negative, mjidp (full obs) = transient +38 % at 1500 gens that shrinks to +17 % n.s. at 5000; MuJoCo is NOT the third environment"
metadata:
  type: project
---

**Setup:** `mjidp_p` and `mjidp` (see [[mjidp-port]]), `static` vs `mw_rank_lin`, paired seeds 1-40, pop 150, 5000 gens,
cap 1000 steps, 1 fixed episode per seed (dpole_nv protocol) + `--test-episodes 100`, **`--max-hidden 512`** (first attempt with
the 64 cap stopped at 109/160, kept in `runs_cluster/mjidp/`; see [[hidden-cap]]). Output `runs_cluster/mjidp_h512/`, 160 runs,
24 concurrent x 4 threads; static 0.6 h/run, AOS 1.3 h/run (bigger nets). CSV exported.

**`mjidp_p` (positions only, the pre-registered "wins"): TIE, leaning negative.** best_ever static vs mw at g600/1500/3000/5000:
867/1185/1432/1587 vs 801/1146/1336/1446 (gap -7.5/-3.3/-6.7/-8.9 %), A12 0.46/0.47/0.43/0.42, Mann-Whitney p 0.52/0.60/0.27/0.20,
mw > static 16-18/40. Test on 100 unseen initial states 159 vs 141 (A12 0.38, p 0.055, Wilcoxon p 0.03). Seeds >= 2000: static 12,
mw 4. AOS champions +64 % neurons (220 vs 134) and +64 % connections, with no fitness return.

**`mjidp` (full observation, the pre-registered "ties"): transient advantage.** 682/858/1152/1295 vs 838/1183/1376/1515
(+23/+38/+19/+17 %), A12 0.61/0.66/0.60/0.58, MW p 0.08/0.012/0.14/0.23, Wilcoxon p 0.036/0.002/0.03/0.11. Gap by generation
(mean curves): +13 g50, +80 g300, +157 g600, +264 g1000, **+325 g1500 (peak)**, +294 g2000, +224 g3000, +261 g4000, +221 g5000.
Test 164 vs 156 (tie). Seeds >= 2000: 3 vs 7. Same size pattern (+52 % neurons).

**Verdict:** neither variant meets the bar (p < 0.01, A12 >= 0.65, gap still growing). `mjidp` behaves like rp4 (speed-up that
fades: significant at 1500, n.s. at 5000); `mjidp_p` is at best a tie. In task units nobody gets past ~170 balanced steps of
1000 (9.36 fitness per step); test performance (~150) shows memorisation of the single fixed initial state in both arms.
**MuJoCo InvertedDoublePendulum is not the third environment.** It also breaks the simple "-P wins" story: hidden velocities
are necessary but not sufficient; dpole_nv's pole-length asymmetry and 10 ms step (long horizon, slow fall) vs MuJoCo's 50 ms
step with a system that falls in 5-11 random steps may be the difference (too fast to estimate velocities from 50 ms windows).

**Compared with the capped first attempt (26/25 pairs):** same picture (P tie, full obs +23 % at 5000), so the 64 cap did not
create or hide the effect here; removing it made nets 2x bigger (134-220 neurons) with the same fitness.

**Why:** closes the MuJoCo candidate; the thesis stays with two large-effect environments + rp4 as convergence analysis unless
Campaign F or a new candidate changes it. **How to apply:** report as a second contrast case (fast, fully observable or not,
single-state fitness: transient or no gain). Related: [[mjidp-port]], [[hidden-cap]], [[campaign-d-lunar]], [[campaign-c-long-runs]].
