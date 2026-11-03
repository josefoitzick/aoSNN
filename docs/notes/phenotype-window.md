---
name: phenotype-window
description: "2026-11-02: the SNN window (ms of simulated network per decision) sets the ceiling of every environment: on MuJoCo reseeded static, 10 ms -> 222, 20 ms -> 346, 50 ms -> 670 (mjidp_p); sweep upward (100/200 ms on mjidp, 25/100/200 ms on dpole_nv) launched; rule: controller hyperparameters are tuned per environment on the static baseline, then AOS competes with the same config"
metadata:
  type: project
---

**Context (user's point, 2026-11-02 11:00):** the winning environments are far from solved in task units (dpole_nv static 5 s,
AOS 9 s of balance; npcp 6 vs 7 s; Stanley's criterion is 33 min and the original NEAT solves dpole_nv in ~220 gens). The
phenotype (Izhikevich SNN, rate decoded) is the ceiling, and so far every environment was screened with one frozen config
(`--window 50 --max-spikes 10`). The user's decision: the window is a per-environment hyperparameter of the controller (same for
static and AOS), no need to revalidate other environments when it changes for one.

**Clarification of what the window is:** SNN-internal time per decision; the environment advances one step per decision
regardless. A shorter window does NOT make the controller react faster in env time; it gives fewer spikes per decision. The
knob for "decide more often" in MuJoCo is the library's frame_skip (own variant, ablation only; not implemented).

**Probe (static, 20 seeds, 1500 gens, reseeded 4 episodes, max_hidden 512, MuJoCo):**
| window / divisor | mjidp_p be1500 | test | mjidp be1500 | test |
|---|---|---|---|---|
| 10 ms / 10 | 222 | 124 | 227 | 130 |
| 10 ms / 2 (same 200 Hz scale) | 239 | 126 | 266 | 139 |
| 20 ms / 10 (9 seeds) | 346 | 176 | 344 | 178 |
| 50 ms / 10 (baseline) | 670 | 287 | 827 | 387 |
Fitness roughly doubles with each doubling of the window; 50 ms was never tuned, so 100 and 200 ms may be better still.
Scaling the divisor barely matters at 10 ms. Runs in `runs_cluster/mjidp_win{10,10s,20}/` (win20 stopped at 9 seeds).

**Sweep launched 11:12 (mullo, 12+12 concurrent):** tmux `mjidp_winup` -> `runs_cluster/mjidp_win{100,200}s/` (divisor 20, 40;
both envs, 20 seeds, 1500 gens, reseeded); tmux `dpole_win` -> `runs_cluster/dpole_win{25,100,200}s/` (divisor 5/20/40; dpole_nv
static, 20 seeds, 600 gens; baseline 50 ms = Campaign C static at g600: 197 steps mean). Decision rule: pick the window where the
static baseline climbs highest with a heavy tail; then rerun the 40-pair comparison of dpole_nv (and npcp) with that window and
`--max-hidden 512`; re-probe the "phenotype wall" ties (lunar_p, pendulum_p/np, mjidp_p) with it. Shaped-reward ties (rl-tools
pendulum/acrobot) and easy tasks (lunar, cartpole) are not expected to change.

**Why:** absolute performance matters for the defence (seconds of balance), and the window is the knob that moves the ceiling.
**How to apply:** report the window per environment; tune on static only; cost scales linearly with the window.
Related: [[campaign-e-mjidp]], [[hidden-cap]], [[round4-survival]], [[campaign-c-long-runs]].

**Decoding today (controller.cpp):** rate code by spike COUNT per output neuron over the window, `rate = min(1, count / max_spikes)`;
inputs are constant currents (split +/- per observation, `i_max` 20) held for the whole window; network state (membrane,
conductances) persists across decisions and is the only memory. Quantisation is coarse: 21 force levels at 50 ms / divisor 10,
fewer at short windows (consistent with the collapse at 10 ms). **Next hyperparameter to test after the window sweep (user,
2026-11-02 11:20):** decoding scheme: (a) first-spike latency, (b) exponentially filtered count (recent spikes weigh more, smooth
across windows), (c) output membrane potential at the end of the window (continuous read-out). All three are small changes in
`SnnController::act`; tune on static, then rerun the pairs.

**dpole_nv window sweep result (static, 20 seeds, 600 gens, divisor scaled; 2026-11-02 11:45):** 25 ms -> 177, 50 ms -> 197
(baseline, 40 seeds), 100 ms -> 171, 200 ms -> 139 steps. The window does NOT move dpole_nv's ceiling; 50 ms is already the best.
So the knob that doubles MuJoCo's fitness is irrelevant for dpole_nv: the ceiling there lies elsewhere (decoding/encoding).
Next: decoding probe (`--decode latency | trace | membrane`, implemented 11:30, `runs_cluster/dpole_dec_*/`).

**Decoding probe result (dpole_nv static, 20 seeds, 600 gens, 2026-11-02 11:50):** count 197 (cv 0.44, ~45 neurons) | **latency 240**
(range 191-337, cv 0.15, champions 21 neurons = almost no hidden) | trace 139 (cv 0.25) | membrane 40 (fails). Latency raises
the baseline 22 % but collapses seed variance and needs no structure: an easy attractor (lunar_v / pendulum pattern) where the
AOS is expected to tie. Cheap decisive test launched 11:52: `runs_cluster/dpole_latency/` = dpole_nv static vs mw_rank_lin, 40
paired seeds, 1500 gens, `--decode latency --max-hidden 512` (1-3 min per run). If the AOS gain vanishes with latency decoding,
the gain is tied to the count phenotype's long ladder; if it survives, latency becomes the per-environment config.

**Latency decoding, dpole_nv, static vs mw_rank_lin, 39 pairs, 1500 gens, max_hidden 512 (2026-11-02 13:05, `runs_cluster/dpole_latency/`):**
static 162/190/227/259/301 vs mw 157/184/239/296/346 at g150/300/600/1000/1500: TIE until g600 (A12 0.39-0.53), then the gap opens:
+37 (+14 %, A12 0.68, MW p 0.006) at g1000 and +46 (+15 %, A12 0.66, p 0.013) at g1500; AOS champions +37 % neurons, +42 % connections.
So the AOS gain survives a different decoder but is smaller and later; the static baseline is higher with latency (301 vs 272
with count at g1500) but the AOS arm is LOWER (346 vs 437): **count decoding + AOS is the best absolute controller so far**.
Latency's early advantage (easy attractor at ~240 by g600, cv 0.15) is exactly where the AOS has nothing to add; the gain
appears once that attractor is exhausted and structure starts to matter (champions grow from 21 to 52-71 neurons by g1500).
Conclusion for dpole_nv: keep count decoding and 50 ms; the phenotype knobs tested (window 25-200, trace, membrane, latency) do
not raise the ceiling of the AOS arm. The ceiling is elsewhere (encoding? population? the SNN itself).

**Latency decoding in MuJoCo (`mjidp_p`, 100 ms, static reseeded, 20 seeds, 1500 gens, 2026-11-02 16:15):** 258 (range 235-314,
cv 0.07), test 124, vs count 522 (cv 0.30), test 255. Latency HALVES the baseline and kills the tail: for a continuous push-pull
action the 2-level resolution of a first-spike time is too coarse. MuJoCo stays with count decoding. (In dpole_nv latency
raised the static base +22 % but lowered the AOS arm; nowhere does it beat count + AOS.)

**Window figure complete (2026-11-02 17:05, static reseeded, 20 seeds, 1500 gens):**
| window | mjidp_p be1500 (cv) | test | mjidp be1500 (cv) | test |
|---|---|---|---|---|
| 10 ms | 239 (0.06) | 126 | 266 (0.06) | 139 |
| 20 ms (9/8 seeds) | 346 (0.14) | 176 | 344 (0.17) | 178 |
| 50 ms | 670 (0.12) | 287 | 827 (0.18) | 387 |
| **100 ms** | 540 (**0.33**) | 252 | 1036 (0.22) | 464 |
| 200 ms | 332 (0.06) | 193 | **1265 (0.34, max 2200)** | 554 |
`mjidp_p`: 50 ms is the best mean but 100 ms is the only window with a seed tail (the AOS wins there, Campaign G); 200 ms collapses.
`mjidp` (full obs): keeps improving with the window (827 -> 1036 -> 1265) and at 200 ms shows a heavy tail (cv 0.34, max 2200 = 235
balanced decisions): the full-observation variant at 200 ms is itself a candidate for a 40-pair comparison (the AOS-as-mix mechanism
would be the expected one). Opposite directions for the two variants: hidden velocities need a SHORTER window than full observation. Figure: `analysis` TODO (bar per window with seed spread).

**Reaction ablation `mjidp_p_fs2` (2026-11-02 20:35, FINAL 20/20 seeds; interim numbers below updated in CLAUDE.md, static reseeded, window 100, cap 5000 decisions = 50 s):**
best_ever 4282 (cv 0.17, max 5839), test 1470, champions 47 neurons, 99 min/run. In seconds of balance (9.36 fitness per 20 ms
decision): **9.1 s vs 2.9 s with frame_skip 5**, test 3.1 s vs 1.3 s. Deciding every 20 ms of pendulum time instead of 50 ms
TRIPLES what the same SNN achieves: the reaction wall is confirmed as the main ceiling in MuJoCo. `frame_skip` is a constructor
argument of the Gymnasium env (`InvertedDoublePendulum-v5(frame_skip=2)`), i.e. a library configuration like POPGym's noise, not a
physics change; cost x2.5 per run. Candidate for a 40-pair comparison (AOS mechanism expected: mix); `_fs1` (10 ms) is the next
probe if budget allows (x5 cost).

**Population 1000 probe (dpole_nv static, 8/10 seeds, 600 gens, 2026-11-02 21:30, `runs_cluster/lever_pop1000/`):** best_ever 380
(range 151-734) vs 254 with pop 150 on the same seeds at 600 gens (+50 %), BUT at equal evaluations it is the same ceiling:
pop1000 x 600 gens = 600k evaluations ~ pop150 x 4000 gens, and static F1 reaches 328-374 at g3000-5000. Population size buys
evaluations, not ceiling: 16 min/run (6x). Not a lever. (It may still matter for the AOS, whose temporal adaptation needs
generations rather than population, so a pop-1000 AOS arm is NOT expected to help; untested.)

**Gruau fitness probe (dpole_nv static, 20 seeds, 600 gens, 2026-11-02 21:45, `runs_cluster/lever_gruau/`):** champions re-evaluated
in STEPS on 100 unseen initial states: Gruau-trained 60 (mean of per-seed means) vs steps-trained 66, Wilcoxon p 0.33. Not a lever.
Side finding: steps-trained champions score 222 on their fixed training state but 66 on unseen states -> dpole_nv under the
single-fixed-state protocol memorises too (Stanley tested generalisation on 625 states for this reason). Generalisation check of
Campaign C champions (static vs AOS) recorded in campaign-c-long-runs.md / CLAUDE.md.

**`fs1` FINAL (2026-11-02 22:25, 10/10 seeds; interim numbers: static reseeded, window 100, 600 gens, `runs_cluster/lever_fs1/`):** best_ever 7860
(range 6605-9529) = 8.4 s of balance (max 10.2 s), test 2728 = 2.9 s; vs `fs2` at g600 7.3 s and `fs5` 2.1 s. Deciding every 10 ms
adds little over 20 ms (+15 %) at 5x the SNN cost per simulated second: **`fs2` is the sweet spot** of the reaction lever.
Final `fs1` (10 seeds): best_ever 8496 (cv 0.13) = 9.1 s (max 10.9 s), test 2920 = 3.1 s, champions 38 neurons, 60 min/run.
vs `fs2` 7.3 s at g600 (9.1 s at g1500) and `fs5` 2.1 s. Verdict unchanged: fs2 is the sweet spot; fs1 costs 5x for +25 % at g600.
**`fs2` with window 50 ms (10 seeds, 600 gens, 2026-11-02 23:05, `runs_cluster/lever_fs2w50/`):** best_ever 3374 (cv 0.09) = 7.2 s,
test 1369 = 2.9 s, 37 neurons, **13 min/run** vs `fs2` + 100 ms: 7.3 s, ~2.9 s, **99 min/run**. Same performance at 1/7.5 of the
cost: with decisions every 20 ms the network needs only 50 ms of internal time per decision. **Recipe for the MuJoCo reaction
comparison: `mjidp_p_fs2 --window 50 --max-spikes 10`**; a 40-pair comparison at 1500 gens costs ~30 min/run -> ~2 h at 20
concurrent. Caveat: cv 0.09 at g600 (little tail); the 1500-gen tail is unknown.

**fs2 + window 50 COMPARISON (2026-11-03 08:20, `runs_cluster/mjidp_p_fs2_w50/`, 40 pairs, 1500 gens, reseeded): TIE.** Training
best_ever 4009 vs 4004 (8.6 s both), test 1568 vs 1542 (3.3 s both, A12 0.51); early +3 % at g600-1000 (A12 0.61, p 0.07) that
closes. AOS champions 20 neurons vs static 66 (same fitness with 1/3 of the net). So the reaction lever raises the base 3x for
BOTH methods and removes the AOS advantage: the "visible in seconds" bet fails. Reading: at fs2 the task becomes easy enough that
static finds the controller too (cv 0.11-0.15, no tail); the AOS gains only where the search is hard (fs5 @100 ms, cv 0.3).
