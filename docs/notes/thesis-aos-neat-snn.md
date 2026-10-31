---
name: thesis-aos-neat-snn
description: "User's thesis goal (adaptive operator selection + NEAT on Izhikevich SNN for control) and the design decisions agreed on 2026-10-28"
metadata:
  node_type: memory
  type: project
  originSessionId: 90ce137b-1d1c-4e88-9671-09b0ecdd9e01
  modified: 2026-10-29T00:40:26.723Z
---

Thesis: Adaptive Operator Selection (AOS) for NEAT evolving Izhikevich spiking networks on control tasks. Main goal: show measurable improvement over base NEAT. "Neuromorphic" means the Izhikevich neuron model only; no hardware deployment required.

Decisions agreed 2026-10-28:
- Implement NEAT ourselves in C++ on top of the colleague's SNN simulator (snn-simulator/), evaluate population with OpenMP on CPU. GPU explicitly out of scope.
- Environments: simple/cheap tasks where NEAT solves suboptimally, as a suite of ~3 (double pole without velocities, pendulum swing-up, acrobot). No bipedal walker. Cartpole only for debugging.
- Thesis argument: AOS pays off in SNN because the operator portfolio is large, untuned and non-stationary. Fallback narrative: robustness without per-task tuning.
- Planned contribution: lineage/eligibility-trace credit assignment for structural operators, per-species AOS, extreme-value credit, cost-normalised reward; later contextual AOS using SNN features (firing rate, silent fraction).
- First experiment ("Experimento 0"): profile per-operator fitness utility over generations in plain NEAT-SNN before building the AOS.
- Start deterministic: RateEncoder, neuron noise=0, fixed seeds per genome.

**Why:** User prioritises a defensible improvement over NEAT over environment complexity.
**How to apply:** Keep comparisons budget-matched (evaluations / simulated ms), >=20 seeds, include tuned static baseline and uniform-random-operator ablation. See [[snn-simulator-build-wsl]].
