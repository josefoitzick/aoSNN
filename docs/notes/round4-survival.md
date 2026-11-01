---
name: round4-survival
description: "Round-4 screening (mullo, 2026-10-31): survival-fitness reformulations of existing tasks (pendulum_sb, cartpole_sb) to test the prediction 'stateless AOS pays on uncapped survival fitness with two serial skills'; cartpole_sb dead (no swing-up), pendulum_sb promising; static-first protocol"
metadata:
  type: project
---

**Hypothesis under test (stated before running, 2026-10-31):** the stateless AOS (`mw_rank_lin`) beats `static` when (1) the
fitness is survival-type (steps, high cap, slow progress, heavy-tailed across seeds) and (2) the task chains two skills in series so
the best operator changes mid-search (rank reversal, `analysis/rankdiag.py`). With shaped fitness on the same physics it ties.
Evidence so far: dpole_nv (steps) wins big, dpole_nv_gen (Gruau fitness, same physics) ties; npcp capped at 200 wins small;
pendulum/acrobot/cartpole_su with shaped fitness tie. Campaign A (npcp cap 1000-2000) is the same lever applied to npcp.

**Methodological rule:** this is a fitness-design lever, so to avoid "tailored environment" criticism: (a) state the hypothesis first,
(b) run BOTH the shaped and the survival version of the same physics and report both, (c) fix n = 40, p < 0.01, A12 >= 0.65,
gap >= 20 % in steps before running the comparison, (d) prefer measures already used in the EC literature (steps balanced after swing-up).

**New environments (src/env_pendulum.cpp, src/env_cartpole.cpp, flags in main.cpp):**
- `pendulum_sb`: rl-tools pendulum physics and observation (cos θ, sin θ, θ̇/8), start hanging (θ = -π ± 0.1, θ̇ = 0), fitness =
  steps with |θ| < 12°; after first reaching upright the episode ends when |θ| > 36°; cap `--max-steps` (default 1000, dt 0.05 s).
- `cartpole_sb`, `cartpole_sb_nv`: same on the Wieland single-pole cart (CartPoleSpec.balance), start hanging, force ±10 N.

**Probes (static, seed 1, pop 150, 60 gens, mullo):**
- `cartpole_sb` and `cartpole_sb_nv`: best_ever = 0 for 60 gens. Cause: the shaped `cartpole_su` plateaued at ~60/100 in the
  earlier screening (n = 8), i.e. the SNN never swings the pole up with ±10 N even when guided; with survival fitness there is no
  gradient at all. **Discarded** (code kept; negative result).
- `pendulum_sb`: best 0 -> 38 (gen 10) -> 42 (30) -> 62 (40..60), population mean ~5: slow progress, heavy tail. **Candidate.**
  Shaped `pendulum` tied at n = 40 (static -660 vs mw_rank_lin -646).

**Protocol (cheap on mullo):** phase 1 = `scripts_round4_static.sh`: static only, 20 seeds, 600 gens -> seed variance + rank-reversal
diagnostic (`rankdiag.py runs_cluster/round4/pendulum_sb/static`). Only if heavy tail AND reversal: phase 2 = static vs mw_rank_lin,
40 seeds (same script with `CONDS="static mw_rank_lin" NSEEDS=40`). The diagnostic is thus used as a *prediction* before the comparison.

**Phase 1 result (pendulum_sb, static, 20 seeds, 600 gens; done 2026-10-31 16:35, ~12 min/run):**
- Final best_ever per seed: 51 56 57 58 61 61 64 65 66 67 70 80 | 554 628 633 656 678 759 762 800. **Strongly bimodal**: 12/20
  seeds never learn to hold (50-80 balanced steps), 8/20 cross to 550-800. Mean best_ever 70 (g50) -> 118 (g150) -> 130 (g300)
  -> 270 (g450) -> 311 (g600), sd 308: progress is late and the search is alive at 600 gens. Heavier tail than dpole_nv.
- Rank-reversal diagnostic (P(improve|op) x1000, 150-gen windows): perturb_w 145 146 135 116 106 is the top operator in EVERY
  window; all others decay together (i_offset 129->88, add_node 118->39, add_conn 117->72, reassign_w 100->61). **No reversal.**
- **Pre-registered prediction before phase 2:** by the diagnostic, stateless AOS should TIE or win small (A12 < 0.6) on pendulum_sb
  despite the heavy tail. If instead it wins big, the "reversal" criterion is wrong and the tail criterion alone suffices; if it ties,
  the diagnostic is confirmed on a new task. Either way phase 2 is a test of the diagnostic, not a hunt for a result. Success criteria
  if run: n = 40 paired, p < 0.01, A12 >= 0.65, mean gap >= 20 %, plus fraction of seeds crossing 300.

**Phase 2 result (pendulum_sb, static vs mw_rank_lin, 40 paired seeds, 600 gens; done 2026-10-31 18:05): TIE, prediction confirmed.**
- gen 600: static mean 366.6 (median 95) vs mw_rank_lin 395.9 (median 545); gap +29 (+8 %); A12 0.52; Mann-Whitney p = 0.78;
  Wilcoxon paired p = 0.58; AOS better in 24/40 seeds; seeds crossing 300: static 19/40, AOS 21/40.
- Gap over time: +38 (g150), +63 (g300), +15 (g450), +29 (g600): no growth, noise around zero. A12 0.50-0.52 at every mark.
- Both distributions are the same bimodal (half the seeds at 50-80 balanced steps, half at 500-800). The AOS does not move more
  seeds into the high mode. Rank diagnostic on the AOS runs not needed: the static one already showed no reversal.
- **Interpretation (key for the thesis):** heavy-tailed survival fitness is NECESSARY but NOT SUFFICIENT; without rank reversal the
  stateless AOS learns the same policy static already has (perturb_w dominant throughout) and ties. This is the first case where the
  diagnostic was used as a *prediction* on a new task and held. Together with dpole_nv_gen (same physics as dpole_nv, shaped fitness,
  tie) it brackets the mechanism from both sides: fitness type controls whether the tail exists; task structure controls the reversal.
- pendulum_sb is closed as a documented predicted tie. Raw runs in mullo `runs_cluster/round4/`; summary in `results/best_ever_by_run_mullo.csv`.

## Round 5: library candidates (the right focus; launched 2026-10-31 ~18:45)

User correction (18:30): the goal is to DEFINE the environments of the triad, and new candidates must come from libraries
(user's criterion against "tailored environments"); round 4b (variants of dpole_nv) was killed after ~10 min, runs deleted, code
kept only as possible ablation material. New library candidates after reading POPGym sources (`~/neat-venv` has popgym installed):
- `popgym_vocp`, `popgym_vocp_l<L>`: POPGym VelocityOnlyCartPole (observes only ẋ, θ̇; must integrate), survival fitness, library
  cap 200 (trivial: solved by gen 30), long cap via `max_episode_length`. Sibling of npcp with the complementary observation.
  Probe seed 1 static 60 gens: l1000 reaches 519 and still climbing -> screening with l2000.
- `popgym_bandit`: POPGym MultiarmedBanditEasy (10 arms, 200 steps). Bank of per-episode payout probabilities dumped from the
  library (`tools_popgym_dump_bandit.py` -> `data/popgym/bandit10.txt`, 64 episodes); payouts sampled in C++. Obs = last payout bit +
  one-hot previous action (library's PreviousAction wrapper). Return in [-1, 1], optimum ≈ +0.81. Two serial skills: explore, then
  exploit. Probe: 0.55 at gen 60, slowing. `--episodes 8` (stochastic payouts).
- Rejected: POPGym mazes (LabyrinthEscape/Explore): the library itself raises a DeprecationWarning "solvable without memory, MLP
  outperforms LSTM, do not use as POMDP benchmarks". HigherLower: rp4-like, small effect expected, low priority. PositionOnlyPendulum:
  shaped reward -> predicted tie (pendulum_sb already covered the survival version of the same physics). Battleship/MineSweeper:
  64-way grid actions, unsuitable for rate-coded SNN outputs. rl-tools: exhausted (11 envs reviewed earlier). bsuite/T-maze: trivial.
Phase 1 = `runs_cluster/round5/`, static only, 20 seeds, 600 gens (`scripts_round4_static.sh`, JOBS from logs/jobs_round5).
Pre-registered rule as in round 4: compare at n = 40 only with heavy tail AND rank reversal (or explicitly as a prediction test).

**Round 5 phase-1 results (2026-10-31 22:40):**
- `popgym_vocp_l2000` (static, 20 seeds, 600 gens): best_ever 350 829 983 1002 1069 1096 1102 1133 1154 1362 1397 1545 1561
  1596 1621 1776 1821 2000 2000 2000; mean 1370, sd 430 (cv 0.31); mean best_ever by gens 50/150/300/450/600 = 436 / 713 /
  1040 / 1240 / 1370: slow sustained progress, wide spread, **3/20 seeds hit the 2000 cap** (ceiling risk; the library allows a
  larger `max_episode_length`). Old P(improve) diagnostic: add_node decays 160 -> 68, tau/i_offset rise late (some reordering).
  **Candidate for a 40-seed comparison** (static 21-40 + mw 1-40 = 60 runs, ~30-60 min each); consider cap 5000 to avoid the ceiling.
- `popgym_bandit` (static, 19/20 seeds, 600 gens): best_ever 0.32 .. 0.78, mean 0.65, sd 0.10 (cv 0.16), optimum ~0.81; progress
  0.55 -> 0.65 over 600 gens. Narrow spread, slow: predicted small effect (rp4-like). Low priority.

## Round 4b (KILLED 2026-10-31 18:30, off-focus): a second skill on top of dpole_nv

Rationale: dpole_nv is the only task with rank reversal; the reversal comes from two serial skills (balance, then fine control with
memory). Adding a third demand (robustness) on the same validated physics keeps survival fitness and may create/strengthen reversal.
Variants (name suffixes parsed in main.cpp, fields in CartPoleSpec, code in env_cartpole.cpp; plain dpole_nv verified bit-identical):
- `dpole_nv_n1`, `dpole_nv_n2`: Gaussian noise σ 0.1 / 0.2 on each normalized observation (same recipe as popgym_npcp) = "dpole_nv + noise" hybrid.
- `dpole_nv_g5`: wind gusts of ±5 N on the cart, P = 0.02 per step, 10 steps long (0.2 s): must recover.
- `dpole_nv_a1`: actuator noise N(0, 1 N) on the force.
5-gen smoke (static, seed 1): best 39 / 36 / 35 / 33 steps (dpole_nv ~37): harder but alive.
Phase 1 = static only, 20 seeds, 600 gens, `runs_cluster/round4b/` (JOBS read from logs/jobs_round4b, raised when Campaign A ends).
**Pre-registered rule:** compare at n = 40 only the variants that show BOTH a heavy tail (several seeds > 300) AND a rank reversal in
`rankdiag.py`; variants with stable ranking are predicted ties and closed without comparison (unless used as a further test).

Campaign C (dpole_nv + popgym_rp4, 1500 gens, 40 seeds, static vs mw_rank_lin, `runs_cluster/long/`) launched 2026-10-31 17:59 (tmux `long`).

**Why:** User asked whether the dpole_nv "signal" could be engineered elsewhere; answer: the measure (fitness) is the lever, and it must be tested as a prediction, not tuned post hoc.
**How to apply:** Any new candidate: survival fitness, high cap, two serial skills; run static-first, check diagnostic, then compare. Related: [[env-screening]], [[screening-round3]], [[dpole-validation]].
