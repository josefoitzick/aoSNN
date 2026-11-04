---
name: pause-2026-11-03-night
description: "Session close 2026-11-03 ~23:10 (mullo): what runs where, what to read first in the morning, decisions pending; state = one established environment (MuJoCo mjidp_p 100 ms + full-obs 200 ms variant), two to find"
metadata:
  type: project
---

**State.** One environment established: MuJoCo InvertedDoublePendulum sólo posiciones @100 ms (A12 0.73–0.82, examen +14 → +27 %) and its
full-obs 200 ms variant (+100 % examen, A12 0.75). dpole_nv fell on the xi replica (A12 0.50); npcp, rp4, lunar, vocp, Swimmer, Hopper,
Cheetah, Reacher-Gymnasium discarded; InvertedPendulum-P fs8 modest (+14 %, A12 0.66). **Two environments to find.** Candidates in flight:
dm_control reacher hard (best early signal), point_mass hard, ball_in_cup, cartpole swingup_sparse (weak), cartpole swingup dense (tie predicted).

**Running on mullo (load ~560 of 288 cores, user-approved):** tmux `dmc_cartpole`, `dmc_pointmass`, `dmc_reacher` (static, 20 seeds, 1500
gens, -P and full, window 50, `--test-every 100`; close ~02:00), `dmc_ballincup` (600 gens, close ~04:00), `dmc_pm_easy` (1500 gens, ~02:00).
Outputs `runs_cluster/dmc_*/`. Killed tonight: Reacher-Gymnasium probe (wall), chained `mjidp_winup2` (window 300/600 sweep; user: another
day; relaunch command in CLAUDE.md 22:30 entry).

**Running on xi (batch, 32 + 32 concurrent):** `X_mjidp_w200_5k` (persistence of the +100 % to 5000 gens) and `X_mjidp_p_w100_5k`
(independent replica of the main result), both with `--test-every 100 --reeval-top 10`; close 4–5 Nov. Review: paste the output of the
pandas-free paired script (as for I_dpole_reseed5k) or copy gen.csv/test.csv/generalization*.txt via git.

**Morning checklist.** (1) Run the filter on every dmc probe: held-out curve (test.csv) rising, cv ≥ 0.3 across seeds, test tracking,
static champion growth; script pattern in this session: group gen.csv + test.csv per env. (2) For each env that passes → 40 pairs static vs
mw_rank_lin, 1500 gens, same flags + `--reeval-top 10` (mullo, JOBS 25–40). (3) Update `dmc-port.md`, CLAUDE.md table, deck slide "condiciones".
(4) Export CSV (`analysis/export_results.py runs_cluster results_cluster` → `results/best_ever_by_run_mullo.csv`; `export_results.py` does not
yet read test.csv / generalization_reeval.txt: extend it). (5) Deck: https://claude.ai/artifact/JD6KdeSgRLbCCSCqb6aXkj (dpole slide already
says "gana en una réplica, empata en la otra").

Related: [[dmc-port]], [[reacher-port]], [[campaign-i-third-env]], [[campaign-h-reseeded]].
