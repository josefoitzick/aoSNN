---
name: campaign-d-lunar
description: "Campaign D result (mullo, 2026-10-31 20:22 -> 2026-11-01 09:00): LunarLander (8 reseeded episodes/gen + 100-episode test), static vs mw_rank_lin, 40 paired seeds, 1000 gens: TIE on every measure (test mean 213 vs 217, landings 79 vs 81 %, training 263 vs 264, same time-to-threshold). Both solve the task in ~400 gens: no heavy tail, no room. Plus lunar_wind static probe: slow progress, heavy tail (cv 0.52) -> candidate"
metadata:
  type: project
---

**Setup:** `lunar --episodes 8 --reseed --test-episodes 100`, pop 150, 1000 gens, paired seeds 1-40, `static` vs `mw_rank_lin`,
mullo (80 runs, 32 x 4 threads, 20:22 -> 09:00; 1-3 h per run). Protocol rationale in `lunar-protocol.md` (4 fixed episodes =
memorisation). Raw runs `runs_cluster/lunar/`, per-run `generalization.txt`.

**Result: tie on every measure (n = 40 pairs).**

| measure | static | mw_rank_lin | A12 | Mann-Whitney p | Wilcoxon p |
|---|---|---|---|---|---|
| test mean (100 unseen episodes) | 213 ± 30 | 217 ± 40 | 0.56 | 0.37 | 0.21 |
| test median | 255 ± 12 | 253 ± 26 | 0.56 | 0.36 | 0.54 |
| landings (test >= 200) | 79 % ± 10 | 81 % ± 14 | 0.57 | 0.26 | 0.22 |
| training level (best_fit, 50-gen moving avg, g1000) | 263 ± 7 | 264 ± 8 | 0.54 | 0.55 | |
| gens to training 200 / 250 / 260 (median) | 89 / 318 / 444 | 100 / 310 / 534 | 0.50 / 0.51 / 0.43 | | |

Seeds with test mean >= 200: static 25/40, AOS 33/40 (AOS has a few worse outliers: min 77 vs 141). Champions: static 33 hidden
neurons, AOS 23. **Reading:** with full observation a small reactive controller suffices; NEAT-SNN reaches the plateau (~264
training, ~215 test, 80 % landings) in ~400 gens with little seed spread (sd 30-40), i.e. the cartpole_nv/npcp-cap-200 regime
where nothing is left for the AOS. Consistent with the mechanism note (`round4-survival.md`, `vocp-and-tuned-control.md`):
no large recurrent estimator to build, no heavy tail.

**`lunar_wind` static probe (20 seeds, 600 gens, same reseeded protocol; finished 2026-11-01 ~10:30):** training level 100 ± 52
(cv 0.52; sorted 1 23 33 ... 159 202), mean curve -24 / 17 / 37 / 52 / 70 / 82 / 101 at gens 50..600 (still climbing); test mean
36 ± 43, landings 28 % (7 %..63 %); champions 43 neurons. Slow sustained progress with a heavy tail: the regime where the AOS has
paid (dpole_nv, npcp). **Candidate for a 40-seed comparison** (static 21-40 + mw 1-40 = 60 runs, ~50 min each); the library's
own difficulty knob (`enable_wind=True`), so it stays a library environment. Pre-registered bar as in Campaign D.

**Why:** Needed to decide whether LunarLander is the third large-effect environment (it is not, as published) and whether its
wind variant can be.
**How to apply:** Report `lunar` as a documented tie that supports the mechanism; run the `lunar_wind` comparison before claiming
anything about it. Related: [[lunar-protocol]], [[lunar-port]], [[vocp-and-tuned-control]], [[pomdp-family]].
