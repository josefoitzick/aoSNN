---
name: campaign-h-reseeded
description: "Campaign H (launched 2026-11-02 23:58 on the user's go): the honest re-run of environments 1 and 2 under the reseeded protocol (4 new episodes per generation + test on 100 unseen), dpole_nv and popgym_npcp1_l1000, static vs mw_rank_lin, 40 paired seeds, 1500 gens, max_hidden 512; motivated by the finding that the fixed-episode gains (+61 %, +24 %) do not transfer to unseen episodes (65 vs 67, 59 vs 58); static reseeded probe numbers"
metadata:
  type: project
---

**Why:** 2026-11-02 21:50: `--eval-genome` on 100 unseen episodes showed that the Campaign C (dpole_nv) and A (npcp) champions of
both arms memorise their fixed training episodes: on new episodes static 65 / AOS 67 (dpole_nv) and 59 / 58 (npcp). The only gain
that transfers is Campaign G (mjidp_p, reseeded). So environments 1 and 2 must be redone with the reseeded protocol.

**Static reseeded probes (20 seeds, 600 gens, 2026-11-02 22:00, `runs_cluster/dpole_reseed/`, `runs_cluster/npcp_reseed/`):**
| env | best_ever g150/300/600 | range, cv | MA50 of best | test (100 new) | champion neurons | min/run |
|---|---|---|---|---|---|---|
| dpole_nv (4 ep/gen) | 131 / 151 / 169 | 100-250, 0.32 | 121 | 93 (68-116, cv 0.18; per-seed max 186) | 15 | 5 |
| npcp1_l1000 (4 ep/gen) | 183 / 193 / 221 | 186-282, 0.13 | 140 | 73 (53-100, cv 0.16; max 267) | 10 | 3 |
Honest performance is ~2 s of balance on unseen states for both; nets stay minimal (10-15 neurons: with a non-memorisable
fitness, structure does not pay at 600 gens); progress slow but non-zero. The fixed-episode champions (197 / 232 training) scored
60-65 on new episodes, so the reseeded static is already a better controller than the memorised one.

**Campaign H launched 2026-11-02 23:58** (tmux `campH_dpole`, `campH_npcp`; `runs_cluster/H_dpole_reseed/`, `H_npcp_reseed/`; config.txt
verified: episodes 4, reseed 1, test_episodes 100, max_hidden 512; 12+12 concurrent; expected done ~03:00). **Design:** `dpole_nv --episodes 4 --reseed --test-episodes 100 --max-hidden 512`
and `popgym_npcp1_l1000 --reseed --test-episodes 100 --max-hidden 512` (npcp already uses 4 episodes), static vs mw_rank_lin,
seeds 1-40, 1500 gens, 12+12 concurrent. Cost ~15 and ~8 min per run -> ~3 h for both. Primary measure: test on 100 unseen
episodes (as in G); secondary: training best_ever by budget, MA50. Pre-registered bar unchanged (A12 >= 0.65, p < 0.01, gap on
the test measure). Commands:

```bash
cd ~/aoSNN/neat-snn
echo 12 > logs/jobs_H1; tmux new-session -d -s campH_dpole "cd $PWD && OUT=runs_cluster/H_dpole_reseed ENVS=dpole_nv CONDS='static mw_rank_lin' NSEEDS=40 GENS=1500 EXTRA='--max-hidden 512 --episodes 4 --reseed --test-episodes 100' JOBS=logs/jobs_H1 THREADS=4 bash scripts_round4_static.sh 2>&1 | tee logs/H_dpole_reseed.log"
echo 12 > logs/jobs_H2; tmux new-session -d -s campH_npcp "cd $PWD && OUT=runs_cluster/H_npcp_reseed ENVS=popgym_npcp1_l1000 CONDS='static mw_rank_lin' NSEEDS=40 GENS=1500 EXTRA='--max-hidden 512 --reseed --test-episodes 100' JOBS=logs/jobs_H2 THREADS=4 bash scripts_round4_static.sh 2>&1 | tee logs/H_npcp_reseed.log"
```
Related: [[campaign-c-long-runs]], [[campaign-a-npcp-long]], [[campaign-g-mjidp-w100]], [[phenotype-window]].

**npcp1_l1000 reseeded, FINAL (2026-11-03 00:57, 40 pairs, 1500 gens):** training best_ever static 263 vs AOS 272 (+4 %, IC [-0, +8],
A12 0.57, Wilcoxon p 0.09); MA50 156 vs 159; **test on 100 unseen episodes 84.1 vs 86.4 (+3 %, IC [-3, +8], A12 0.55, p 0.49)**;
per-seed best on unseen 293 vs 309 (A12 0.58, n.s.). Early speed-up only: +11 % at g300 (A12 0.70, Mann-Whitney p 0.002) that fades
by g600 (+4 %, A12 0.58). Champions minimal in both arms (11-12 neurons, 18-19 connections). **Verdict: under the honest protocol
npcp is a TIE on control (rp4-like transient acceleration); the +24 % of Campaign A was memorisation efficiency on 4 fixed episodes.**
Environment 2 drops from the "large effect" list; it becomes a contrast case (fast search, same asymptote, ~1.7 s of balance on
unseen episodes for both).

**dpole_nv reseeded, FINAL (2026-11-03 08:20, 40 pairs, 1500 gens): THE AOS WINS ON CONTROL.** Test on 100 unseen initial states
static 112 vs AOS 146 steps (+30 % [+7, +58], A12 0.67, Mann-Whitney p 0.010, Wilcoxon p 0.023, 24/40) = 2.2 vs 2.9 s; per-seed
best on unseen 253 vs 343 (+36 %, A12 0.65, p 0.019). Training best_ever 224 vs 302 (+35 % [+6, +70], A12 0.68, p 0.007), MA50
154 vs 203 (+32 %, A12 0.64, p 0.036). Gap grows with budget: +5 % (g300) -> +13 % (g600) -> +18 % (g1000) -> +35 % (g1500).
Champions SMALLER with the AOS (14 vs 25 neurons, 24 vs 54 connections, p < 0.001): under the honest protocol the AOS prunes here
too. Bar: A12 0.67 (>= 0.65 yes), p 0.007 on training / 0.010 on test (at the 0.01 line), gap growing: **environment 1 survives as
a control result, with smaller magnitude than the memorised +61 % and a wide CI.** Two independent realisations now agree in
direction (fixed-state C/F1 and reseeded H).
**Summary of H:** dpole_nv +30 % on unseen states (keeps), npcp tie (drops).
