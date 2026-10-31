---
name: exp2-findings
description: "Experiment 2 result (2026-10-29): mw + rank credit + lineage-3 is the first AOS variant that beats static NEAT on dpole_nv (p=0.051, A12=0.68); pendulum does not discriminate; Exp 3 launched to confirm"
metadata:
  node_type: memory
  type: project
  originSessionId: 90ce137b-1d1c-4e88-9671-09b0ecdd9e01
  modified: 2026-10-29T04:20:06.812Z
---

Experiment 2 (runs/exp2: 11 conditions x 20 seeds x 300 gens, dpole_nv + pendulum):
- **dpole_nv**: `mw_rank_lin` (`--selector mw --credit rank --lineage 3`) mean 224.6 / median 190.5 vs static 164.9 / 146, p=0.051, A12=0.68. It tracks static until ~gen 150 then diverges upward; its perturb_w prob drops 0.45->0.23 while add_conn, reassign_w, i_offset rise (matches Exp 0 utility profile). `mw_rank` without lineage bloats networks (46 neurons) and does not improve; `ucb_rank` is the worst (p=0.001, A12=0.20); static_x25 187.8 n.s.
- **pendulum**: all 11 conditions tie (no p<0.25). The environment does not discriminate between selectors, so it is only a robustness check, not the headline benchmark.
- Plots: runs/exp2/plots/convergence_dpole_nv.png, runs/exp2/plots/probs_mw_rank_lin.png.

Experiment 3 (runs/exp3, launched 2026-10-29 via `run_exp3.sh` -> `scripts_exp3.sh`): dpole_nv only, 600 gens, 40 seeds (4 chunks of 10), conditions static, static_x25, mw_rank_lin, mw_rank_lin_x25, mw_rank_lin5 (lineage 5, gamma 0.7), mw_raw_lin, uniform. Analyze with `exp1_analysis.py runs/exp3` and `prob_traj.py`.

**Why:** This is the thesis' candidate headline result; it needs the 40-seed/600-gen confirmation before being written up. Lineage (delayed) credit is what makes rank credit work: it stops the selector from over-rewarding cheap structural ops.
**How to apply:** Keep dpole_nv as the main benchmark; report pendulum as "no harm". If Exp 3 confirms, the writeup should emphasize late-phase divergence and the operator-probability trajectory. Launching WSL scripts in background must be done from PowerShell (Git Bash rewrites /mnt/c paths). Related: [[exp1-findings]], [[exp0-findings]], [[thesis-aos-neat-snn]].
