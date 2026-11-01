---
name: pause-2026-10-31-night
description: "State at session close 2026-10-31 ~23:15 (mullo): what is running overnight (lunar Campaign D, vocp 40-seed comparison, vocp cap-5000 chained, npcp static_tuned control), what was concluded today (npcp = env 2 at +24 %, dpole_nv +61 % at 1500 gens, rp4 = convergence speed-up, LunarLander ported/validated with new protocol), and the morning checklist"
metadata:
  type: project
---

**Concluded today (all documented):** Campaign A -> `popgym_npcp1_l1000` is environment 2 (+70 steps, +24 %, A12 0.72,
p 0.0009, gap growing; `campaign-a-npcp-long.md`). Campaign C -> dpole_nv +165 steps (+61 %) at 1500 gens, still diverging;
rp4 = same asymptote, 2.5x faster to -0.1 -> the "convergence analysis" environment (`campaign-c-long-runs.md`). LunarLander ported
and validated step-by-step vs Gymnasium, protocol fixed to 8 reseeded episodes + 100-episode test (`lunar-port.md`,
`lunar-protocol.md`). Mechanism re-read: AOS cuts destructive `perturb_w` and re-raises it in bursts (`round4-survival.md`).
Round 5: vocp_l2000 heavy-tailed candidate, bandit discarded.

**Running overnight on mullo (tmux sessions; all resumable by relaunching the same command; ~190-250 of our threads):**
| tmux | campaign | runs | ETA | then |
|---|---|---|---|---|
| `lunar` | D: `lunar --episodes 8 --reseed --test-episodes 100`, static vs mw_rank_lin, 40 seeds, 1000 gens | 80 (1 done at 23:00; first run: AOS s16 train 293, test mean 243, 89 % landings) | ~07:00 | paired analysis on best_ever AND on `generalization.txt` (test_mean, test_solved_fraction) |
| `vocp` | `popgym_vocp_l2000` static s21-40 + mw_rank_lin s1-40, 600 gens | 60 | ~02:00 | paired analysis at 40 seeds; ceiling check (seeds at 2000) |
| `vocp5000` | waits for vocp (80 best_genome) then `popgym_vocp_l5000` static + mw, 40 seeds, 600 gens, JOBS 16 | 80 | ~08:00 | confirmation without the 2000 ceiling |
| `npcp_tuned` | `static_tuned` on `popgym_npcp1_l1000`, 1500 gens, 40 seeds, `--probs` = MW average policy (perturb_w 0.134, reassign_w 0.163, add_conn 0.191, add_node 0.081, toggle 0.064, flip 0.069, neuron_type 0.074, i_offset 0.091, tau 0.067, del_conn 0.042, del_node 0.025), same frozen binary as Campaign A | 40 | ~05:00 | Exp-3b-style control for env 2: if static_tuned < mw_rank_lin, temporal adaptation confirmed on npcp too |

**Morning checklist:** (1) `tmux ls`, count best_genome.txt per campaign; (2) `~/neat-venv/bin/python analysis/export_results.py
runs_cluster results_cluster && cp results_cluster/best_ever_by_run.csv results/best_ever_by_run_mullo.csv`; (3) lunar paired
analysis (train + generalization) with the pre-registered bar (gap >= 40 points both, A12 >= 0.65, p < 0.01); (4) vocp paired
analysis; (5) npcp static_tuned vs static vs mw; (6) update README/CLAUDE.md/notes, stage. Cluster-2 scripts
(`scripts_cluster_setup.sh`, `scripts_slurm_campaign.sh`) remain for the lunar 16-fixed-episode second protocol.

**Why:** User closed the session at ~23:15 with jobs running; this is the hand-off.
**How to apply:** Start the next session with this note. Related: [[campaign-a-npcp-long]], [[campaign-c-long-runs]], [[lunar-protocol]].
