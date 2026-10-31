---
name: exp0-findings
description: "Results of Experiment 0 (operator utility profiling in plain NEAT-SNN, 2026-10-28) that motivate the AOS design"
metadata:
  node_type: memory
  type: project
  originSessionId: 90ce137b-1d1c-4e88-9671-09b0ecdd9e01
  modified: 2026-10-29T01:03:34.473Z
---

Experiment 0 (runs/exp0b, 5 seeds x {dpole_nv, pendulum} x {static, uniform}, pop 150, 150 gens, FIXED episode seeds across generations):
- With per-generation reseeding (runs/exp0) the operator credit was pure environment noise (all operators moved together). Fixed seeds are now the default (`--reseed` to override). Lesson: credit = child - parent fitness is only meaningful under identical evaluation conditions.
- Clear non-stationarity in dpole_nv: perturb_w has the best P(improve) (~9-11%) in gens 0-40 then collapses to ~2%, below i_offset/add_node. Spearman rank stability between 10-gen windows: 0.39 (dpole_nv), 0.63 (pendulum).
- perturb_w (sigma 2 on 90% of connections) has the highest P(improve) but by far the worst mean delta (-44 dpole, -136 pendulum): high-variance operator. Motivates extreme-value credit vs mean credit.
- Delayed credit (best descendant within 5 gens) reorders operators: del_node, add_conn, tau rise to the top in both envs; add_node gains most in pendulum.
- Baselines after 150 gens: dpole_nv best ~157/1000 steps (static) vs 128 (uniform); pendulum ~-699 vs -694 (optimum ~-150). Lots of headroom for AOS.

**Why:** These are the figures that justify AOS in the thesis (Figura 1 = utility_dpole_nv.png).
**How to apply:** Next: implement selectors PM / AP / UCB-DMAB with credit variants (immediate mean, extreme value, lineage-discounted), per-species option; compare budget-matched with >=20 seeds. Related: [[neat-snn-layer-status]], [[thesis-aos-neat-snn]].
