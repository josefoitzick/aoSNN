---
name: neat-snn-layer-status
description: "State of the NEAT+AOS layer Claude built in AOS_RL/neat-snn (what exists, how to build/run, open issues) as of 2026-10-28"
metadata:
  node_type: memory
  type: project
  originSessionId: 90ce137b-1d1c-4e88-9671-09b0ecdd9e01
  modified: 2026-10-29T00:58:38.639Z
---

AOS_RL/neat-snn/ is Claude-written C++17 NEAT over the colleague's SNN core (own CMake, links neuron.cpp+network.cpp directly, needs CLI11 + rl-tools). Build in WSL: `cmake -S . -B build && cmake --build build -j16`; binary `build/neat_snn --env {cartpole,cartpole_nv,dpole,dpole_nv,pendulum} --selector {static,uniform} --seed N --out runs/x`.

Key design choices (see neat-snn/README.md): genome separate from phenotype; one operator per offspring chosen by OperatorSelector (AOS hook: select/reward/endGeneration); 11-operator portfolio with deliberately untuned static rates; magnitude+polarity separate; membrane state persists across env steps; same episode seeds for all genomes in a generation; logs gen.csv/ops.csv/lineage.csv per run.

Performance: ~0.015-0.06 s per generation with pop 150 (16 threads). cartpole solved in ~5 gens (debug only); dpole_nv best ~115/1000 steps after 30 gens; pendulum stuck ~-570 after 30 gens. Both leave room for AOS.

Open issues: species count oscillates (random representative each gen); AOS selectors (PM/AP/UCB/lineage credit) not yet written; Experiment 0 launched via scripts_exp0.sh, analysis in analysis/exp0_analysis.py (Python venv at ~/neat-venv in WSL with pandas/matplotlib/scipy). Helper scripts check.sh/setup_venv.sh are throwaway.

Simulator changes made to colleague's code: per-synapse weight moved into Synapse (synapse.hpp/network.hpp/network.cpp), getNeuronMut() added, regression test appended to tests/core/networkTests.cpp. One pre-existing colleague test fails (FS ISI ratio, calibration).

**Why:** Avoid re-deriving the architecture each session.
**How to apply:** Extend via new OperatorSelector subclasses in selector.cpp; keep baseline comparisons budget-matched. Related: [[thesis-aos-neat-snn]], [[snn-simulator-build-wsl]].
