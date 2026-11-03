---
name: campaign-i-third-env
description: "Campaign I (mullo, launched 2026-11-03 08:25, machine empty, user: 'búsqueda agresiva del tercero'): three honest-protocol 40-pair comparisons in parallel: HalfCheetah-P (600 gens), mjidp full obs at 200 ms (1500 gens), and dpole_nv reseeded persistence at 5000 gens; selection criteria, costs, where results go"
metadata:
  type: project
---

**Context (2026-11-03 08:20):** after Campaign H, two environments have a verified control gain on unseen episodes (dpole_nv +30 %,
MuJoCo mjidp_p@100 ms +27 % at 5000 gens); npcp and rp4 are transient-acceleration contrasts. The user wants a third large-effect
environment and offered the whole machine (load 45 at launch). All runs: `--episodes 4 --reseed --test-episodes 100 --max-hidden 512`,
static vs mw_rank_lin, seeds 1-40, primary measure = test on 100 unseen episodes.

| campaign | env | gens | why | cost | tmux / out |
|---|---|---|---|---|---|
| I-cheetah | `mjhalfcheetah_p` (window 100, divisor 20) | 600 | only locomotion task where the SNN progresses (probe: 3057 of 4800 at g600, cv 0.16, test 2784, rising) | ~6 h/run, 40 concurrent -> ~12 h | `I_cheetah` / `runs_cluster/I_halfcheetah/` |
| I-mjidp200 | `mjidp` full obs, window 200, divisor 40 | 1500 | static probe showed a heavy tail (cv 0.34, max 2200) never compared | ~1.5-3 h/run, 40 concurrent -> ~5 h | `I_mjidp200` / `runs_cluster/I_mjidp_w200/` |
| I-dpole5k | `dpole_nv` reseeded | 5000 | persistence of environment 1 under the honest protocol (needed regardless) | ~1 h/run, 24 concurrent -> ~3 h | `I_dpole5k` / `runs_cluster/I_dpole_reseed5k/` |
Usage after launch: 451 cores ours, load 276 (rising to ~470). The HalfCheetah static probe (12/20 left) keeps running.
Pre-registered bar: A12 >= 0.65, p < 0.01 on the test measure, gap growing with budget. Not launched: Swimmer (solved by both,
cv 0.01-0.03), Hopper/InvertedPendulum (closed), npcp variants (honest tie).
Related: [[campaign-h-reseeded]], [[campaign-g-mjidp-w100]], [[mujoco-survey]], [[phenotype-window]].
