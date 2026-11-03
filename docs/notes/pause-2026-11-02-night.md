---
name: pause-2026-11-02-night
description: "State at the 2026-11-03 01:20 pause: what runs overnight on mullo (Campaign H dpole_nv reseeded, mjidp_p fs2 comparison, Swimmer and HalfCheetah probes, MuJoCo persistence) and on xi (mjidp_p fs2 at 5000 gens), what was closed on 2026-11-02 (MuJoCo port validations, phenotype levers, decomposition, memorisation finding, npcp = tie in control), the deck for the 14:00 meeting, and the morning checklist"
metadata:
  type: project
---

**Closed 2026-11-02:** Campaign G (mjidp_p @100 ms: +24 %, A12 0.77, test +14 %) = environment 3; static_tuned decomposition in the
three envs (dpole 100 % temporal, npcp 70/30, mjidp 100 % mix); phenotype levers (window, decode, pop 1000, Gruau, cap 128/512,
size-penalty: none moves dpole_nv; reaction fs2 triples MuJoCo; fs2+window 50 same at 1/7 cost); **memorisation finding**: Campaign C
and A champions do not transfer to unseen episodes (65 vs 67, 59 vs 58); Campaign H launched; **H npcp = tie in control** (test 84 vs
86); Hopper (with/without bonus), InvertedPendulum: closed (attractors / saturation); Swimmer swims (314 of 360 at g250); HalfCheetah
ported and validated; MuJoCo survey (mujoco-survey.md). F1 on xi final: +46 % at 5000 gens (fixed-state protocol). Deck for the
14:00 meeting: https://claude.ai/artifact/6ju16PG7ffi5NrtQ9UwNnv (14 slides, matplotlib figures in neat-snn/results/figs/).

**Running overnight (mullo, ~345 threads):**
- tmux `campH_dpole`: dpole_nv reseeded, static vs AOS, 40 pairs, 1500 gens (`runs_cluster/H_dpole_reseed/`), ~01:30.
- tmux `mjidp_fs2cmp`: mjidp_p_fs2 window 50, reseeded, 40 pairs, 1500 gens (`runs_cluster/mjidp_p_fs2_w50/`), ~03:00.
- tmux `top3_swim`: Swimmer-P + full, static 20 seeds, 600 gens (`runs_cluster/top3_swimmer/`), ~03:00.
- tmux `top3_hc`: HalfCheetah-P + full, static 10 seeds, 600 gens (`runs_cluster/top3_halfcheetah/`), ~06:00.
- tmux `mjidp_5k`: mjidp_p @100 ms persistence 5000 gens (`runs_cluster/mjidp_p_w100_5k/`), 76/80, ~02:00.
**xi:** F2 cancelled (fixed-episode npcp = memorisation); launched `mjidp_fs2_long` = mjidp_p_fs2 window 50 reseeded, static vs AOS,
40 pairs, **5000 gens** (`runs_cluster/mjidp_fs2_long/`, GPU partition, 24 concurrent), ~tomorrow afternoon.

**Morning checklist (before the 14:00 meeting):**
1. H dpole_nv final (40 pairs): paired analysis on the test measure (scratch script pattern in campaign-h-reseeded.md); update
   campaign-h-reseeded.md, CLAUDE.md state table, deck slide `rigor` (and `siguientes` if the framing changes).
2. mjidp_p fs2 comparison (40 pairs): same analysis; if the AOS keeps its gain on a 9-s base, it is the "visible in seconds" result.
3. Swimmer and HalfCheetah probes: progress curve, test on unseen, cv; decide 40-pair runs (Swimmer looked like it saturates near 360
   with low spread -> likely tie; HalfCheetah unknown).
4. Persistence 5k of mjidp_p @100 ms: gap at 600/1500/3000/5000.
5. Export CSV (`analysis/export_results.py runs_cluster results_cluster`), stage; the deck: refresh figures if numbers change.
6. xi: check `squeue`; the long run will not be ready before the meeting.
Related: [[campaign-h-reseeded]], [[campaign-g-mjidp-w100]], [[phenotype-window]], [[mujoco-survey]], [[aos-decomposition]].
