---
name: exp1-findings
description: "Experiment 1 result (first AOS iteration failed to beat static NEAT) and the diagnosis that drove the second iteration, 2026-10-28"
metadata:
  node_type: memory
  type: project
  originSessionId: 90ce137b-1d1c-4e88-9671-09b0ecdd9e01
  modified: 2026-10-29T02:12:08.343Z
---

Experiment 1 (runs/exp1: 11 conditions x 20 seeds x 150 gens, dpole_nv + pendulum, raw credit, window 50): no AOS variant beat static NEAT; pm_lin significantly worse in dpole_nv (p=0.03, A12=0.30). Static had the lowest variance.

Diagnosis (analysis/exp1_diag.py):
- PM/AP flatten probabilities toward near-uniform (top operator only 13-18%) because mean positive credits are almost equal across operators (only 2-4% of children improve on parent). Near-uniform selection = more structural ops -> networks twice as large (30 vs 14 neurons) -> worse, same as the `uniform` ablation.
- UCB converged to ~50% perturb_w, i.e. rediscovered the static baseline, hence a tie.
- Curves still rising at gen 150: horizon too short to see late-phase effects.

Second iteration (Experiment 2, runs/exp2, 300 gens): `mw` selector (multiplicative weights over the static prior, exactly baseline when uninformative), `--credit rank` (within-generation normalized rank), `--credit-nox` (ignore crossover children), window 300, plus crossover 0.25 ablations.

**Why:** Prevents repeating a naive AOS; the thesis needs the credit signal to be sharp and the selector to keep the baseline as prior.
**How to apply:** Any new selector must contain the baseline in its policy space and be evaluated against both static and uniform. Related: [[exp0-findings]], [[neat-snn-layer-status]].
