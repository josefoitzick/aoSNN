---
name: exp3-findings
description: "Experiment 3 (2026-10-29) CONFIRMS the headline result: mw + rank credit + lineage-3 beats static NEAT on dpole_nv with 40 fresh seeds, 600 gens (p=0.002, A12=0.70); rank credit is necessary, lineage 5 and crossover 0.25 are not better"
metadata:
  type: project
---

Experiment 3 (runs/exp3/dpole_nv, 7 conditions x 40 seeds (1-40) x 600 gens):
- `mw_rank_lin` mean 311.1 / median 254.5 vs static 197.4 / 179, MWU p=0.002, A12=0.70. Only significant condition. 6/40 seeds >= 500 steps (static 0/40). Mean best-ever at gen 100/150/300/450/600: AOS 122/141/195/256/311 vs static 116/130/153/177/197: curves coincide until ~gen 150 then diverge and the gap keeps growing (not saturated at 600).
- Neighbours point the same way but n.s.: mw_rank_lin_x25 259.8 (A12 0.59), mw_rank_lin5 (lineage 5, gamma 0.7) 226.0 (A12 0.59). mw_raw_lin 172.2 (A12 0.40): raw credit fails, rank credit is necessary. static_x25 230.8 n.s., uniform 189.9 n.s. (bloats to 57 neurons).
- Learned policy (ops.csv): perturb_w 0.50->0.21, add_conn 0.12->0.17, reassign_w 0.10->0.15, i_offset 0.05->0.09. Networks 37 vs 32 neurons (static).
- Plots: runs/exp3/plots/convergence_dpole_nv.png, boxplot_dpole_nv.png, runs/exp3/dpole_nv/mw_rank_lin/probs.png.

Experiment 3b (tuned-static control, `--probs` flag, scripts_exp3b.sh, 40 seeds x 600 gens): static with the AOS's run-average policy (`static_tuned`) 206.1/177 and with its late policy (`static_late`) 227.3/190.5. Neither beats static (p=0.91, 0.38) and both lose to the AOS (vs static_tuned p=0.004 A12=0.69; vs static_late p=0.031 A12=0.64). Fixed "late" rates from gen 0 bloat networks (44/40 neurons vs 37). => the gain is from TEMPORAL adaptation, not from better fixed rates. This is the strongest form of the thesis claim.

**Why:** This is the thesis' central result, confirmed on fresh seeds after Exp 2 generated the hypothesis. Three ingredients are all needed: multiplicative weights over the static prior (baseline floor), within-generation rank credit (scale-free signal), lineage-3 delayed credit (pays structural ops late).
**How to apply:** Write this up as the main contribution. Tuned-static control DONE (see above). Remaining candidates: longer horizon (1000 gens), per-species/contextual AOS. Related: [[exp2-findings]], [[exp1-findings]], [[exp0-findings]], [[thesis-aos-neat-snn]].
