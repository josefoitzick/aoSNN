---
name: campaign-g-mjidp-w100
description: "Campaign G (mullo, 2026-11-02 13:20-14:45): MuJoCo InvertedDoublePendulum positions-only (`mjidp_p`), reseeded, SNN window 100 ms, static vs mw_rank_lin, 40 paired seeds, 1500 gens: AOS +24 % at g1500 (A12 0.77, p < 0.0001), gap growing from g150, +14 % on unseen states; the AOS wins by PRUNING (champions 16 neurons / 16 connections vs 48 / 117). Meets the pre-registered bar: third large-effect environment, library env untouched"
metadata:
  type: project
---

**Setup:** `mjidp_p` (Gymnasium InvertedDoublePendulum-v5 via MuJoCo 3.17, positions-only mask of Ni et al. 2022; [[mjidp-port]]),
`--episodes 4 --reseed --test-episodes 100 --window 100 --max-spikes 20 --max-hidden 512`, pop 150, 1500 gens, cap 1000 steps,
`static` vs `mw_rank_lin`, paired seeds 1-40, 20 concurrent x 4 threads, 0.2-0.3 h per run. Output `runs_cluster/mjidp_p_w100/`.
The window (100 ms) was chosen on the STATIC baseline ([[phenotype-window]]: at 100 ms the static mean drops 670 -> 540 but the
seed tail appears, cv 0.12 -> 0.33); the AOS arm uses the identical configuration.

**Result (40 pairs):**
| budget | static | mw_rank_lin | gap | A12 | Mann-Whitney p | Wilcoxon p | mw > static |
|---|---|---|---|---|---|---|---|
| g50 | 276 | 258 | -6 % | 0.36 | 0.034 | 0.024 | 13/40 |
| g150 | 327 | 339 | +4 % | 0.62 | 0.064 | 0.048 | 24/40 |
| g300 | 359 | 395 | +10 % | 0.71 | 0.0014 | 0.004 | 25/40 |
| g600 | 395 | 467 | +18 % | 0.81 | < 0.0001 | < 0.0001 | 32/40 |
| g1000 | 465 | 561 | +21 % | 0.77 | < 0.0001 | 0.0012 | 30/40 |
| **g1500** | **522** | **646** | **+124 (+24 %)** | **0.77** | **< 0.0001** | **0.0003** | **31/40** |
| MA50 of best at the end | 338 | 412 | +22 % | 0.76 | 0.0001 | 0.0004 | 30/40 |
| test, 100 unseen initial states | 255 | 292 | +14 % | 0.73 | 0.0004 | 0.0002 | 32/40 |
Seeds with best_ever >= 600: static 7, mw 21; >= 800: 4 vs 8; >= 1000: 0 vs 1. In task units: ~56 vs ~69 balanced decisions of
50 ms (2.8 vs 3.5 s) on the training states; on unseen states 1.4 vs 1.6 s. Nobody is near solving (9360).

**Mechanism here is PRUNING, not building:** AOS champions have 16.4 neurons (12 fixed + ~4 hidden) and 15.6 connections vs
static 47.7 / 117 (A12 0.07-0.08, p < 0.0001). The AOS learns to spend credit on del_conn/del_node and converges to a minimal,
almost reflex controller that balances longer AND generalises better; static keeps growing structure that does not pay at
this timescale. Opposite of dpole_nv/npcp (AOS builds larger recurrent estimators), same sign as lunar_wind (AOS champions
smaller, but there it did not translate into fitness). The AOS also runs 24 % faster (smaller nets).

**Status:** meets the pre-registered bar (p < 0.01, A12 >= 0.65, gap growing with generations, cola only in the AOS) on a
library environment with the library's own observation mask and no physics change. **Third large-effect environment.**
Caveats to state: window 100 ms (tuned on static; at 50 ms the same env ties, [[campaign-e-mjidp]]); 1500 gens (run 5000 to
check persistence, as done for dpole_nv/npcp); absolute performance low (seconds); the gain comes with a different
mechanism (pruning) which is a result in itself: the AOS adapts the operator mix to what the task rewards.

**Why:** the user's focus is MuJoCo (robotics); this is the first AOS win on a MuJoCo task. **How to apply:** report with the
window stated; next: 5000-gen persistence run (cheap: 0.2-0.3 h/run), 200 ms sweep (running), reaction ablation `_fs1/_fs2`,
then Hopper-P / Walker2d-P with the same recipe. Related: [[phenotype-window]], [[campaign-e-mjidp]], [[mjidp-port]], [[hidden-cap]].

**Learned MW policies across environments (analysis 2026-11-02 15:50, 40 runs each, mean prob by 300-gen block, g0-1500):**
| env (verdict) | perturb_w | add_conn | add_node | del_* | leader changes / 1500 gens | entropy |
|---|---|---|---|---|---|---|
| dpole_nv (+61 %) | 0.28 -> 0.18 | 0.16-0.17 | 0.06 -> 0.09 | 0.06 | 305 | 2.21 |
| npcp1 (+24 %) | 0.18 -> 0.14 | 0.18-0.20 | 0.06 -> 0.10 | 0.07 | 324 | 2.24 |
| mjidp_p 100 ms (+24 %) | **0.49-0.51 (not cut)** | 0.09 | 0.04 | 0.05 | 168 | 1.77 |
| mjidp_p 50 ms (tie) | 0.20 -> 0.15 | 0.18 | 0.07 -> 0.08 | 0.07 | 328 | 2.25 |
| lunar_wind (tie) | 0.43 | 0.11 | 0.05-0.07 | 0.06 | 88 | 1.92 |
| rp4 (transient) | 0.09 -> 0.11 | 0.22 -> 0.19 | 0.08 -> 0.12 | 0.07 | 326 | 2.25 |
The time-averaged policy does NOT separate wins from ties: mjidp_p@50 ms (tie) learns the same "cut perturb_w, favour
structure" policy as dpole_nv/npcp (wins), while mjidp_p@100 ms (win) keeps the static-like perturb_w 0.5 as lunar_wind (tie).
Pruning in the 100 ms champions is not done by del_* (2.5 % each): the MW simply keeps structural growth low (add_node 4 %)
and selection favours small nets. So the explanation of the gain must be temporal (when the mix changes), which only the
static_tuned control (running) and a per-run coupling analysis can show. The "which operator dominates" diagnostic is dead.
**Temporal coupling test (same runs):** rate of best_ever improvements in generations where the MW policy deviates most from its
run mean (top quartile of L1 deviation) vs the rest, simultaneous and lagged 1-10 gens. Median ratios: dpole_nv 1.14 / 1.09,
npcp1 0.77 / 0.87, mjidp_p@100 1.17 / 1.09, mjidp_p@50 0.99 / 0.98, lunar_wind 0.70 / 0.95, rp4 0.60 / 0.70; IQRs all straddle 1.
=> no usable signal: policy excursions do not predict improvements at the generation scale. The MW's advantage is not visible in
coarse per-generation policy statistics; the static_tuned control (fixed = mean MW policy) remains the only clean decomposition
("mean policy" vs "temporal adaptation"), and a finer diagnostic would need per-child credit traces (which operator produced each
improvement and what the policy was at that moment: available in lineage.csv/ops.csv `improved` columns; future work).

**static_tuned control (2026-11-02 16:40, 40 paired seeds, same config, `runs_cluster/mjidp_p_w100/mjidp_p/static_tuned/`):**
fixed rates = mean MW policy of Campaign G (perturb_w 0.506, reassign 0.090, add_conn 0.093, add_node 0.044, toggle 0.035,
flip 0.034, neuron_type 0.042, i_offset 0.061, tau 0.047, del_conn 0.025, del_node 0.023; the static defaults are 0.50 / 0.10 /
0.12 / 0.05 / 0.03 / 0.04 / 0.05 / 0.05 / 0.03 / 0.02 / 0.01). Result: tuned 494 / 680 at g600 / g1500 vs static 395 / 522
(A12 0.75-0.77, p < 0.001) and vs mw 467 / 646 (mw - tuned = -26 / -34, A12 0.50 / 0.45, p 0.99 / 0.41); test 300 vs 255 vs 292;
champions 16 neurons / 16 connections, identical to the AOS arm. **In MuJoCo the whole gain is the mean policy ("tuned rates");
temporal adaptation adds nothing (-5 %, n.s.).** The decisive change is tiny in probability but large in effect: net structural
growth per child halves (add_node - del_node 0.04 -> 0.021, add_conn 0.12 -> 0.093), which keeps the nets minimal. Contrast with
npcp (70 % tuned / 30 % temporal) and dpole_nv (Exp. 3b at 10 seeds: tuned did NOT reproduce the gain; 40-seed control running).
Thesis framing: the AOS is a *parameter-free way to find the right static mix per environment*; whether it also adds temporal
adaptation depends on the task (yes in dpole_nv, partly in npcp, no in mjidp_p).

**Persistence to 5000 gens (2026-11-03 08:20, `runs_cluster/mjidp_p_w100_5k/`, 40 pairs, same config):** gap KEEPS GROWING:
+18 % (g600, A12 0.81) -> +24 % (g1500, 0.77) -> +32 % (g3000, 0.80) -> **+42 % [+27, +59] at g5000 (616 vs 877, A12 0.82,
p < 0.0001, 32/40)**; MA50 367 vs 522 (+42 %); **test on unseen states 277 vs 353 (+27 % [+16, +39], A12 0.78, p < 0.0001)**;
per-seed best on unseen 716 vs 999. Champions: AOS 17 neurons / 17 connections vs static 156 / 456 (static keeps growing
structure that does not pay). In seconds: 3.3 vs 4.7 s on training states, 1.5 vs 1.9 s on unseen. Environment 3 is the
strongest and cleanest result of the thesis (library env, honest protocol, growing gap, verified generalisation).
