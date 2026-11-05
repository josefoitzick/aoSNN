---
name: walker-port
description: Walker2d-v5 (Gymnasium MuJoCo) ported bit-exact; static probe of Walker-P with and without the healthy bonus launched 2026-11-04 15:01
metadata:
  type: project
---

**Port (2026-11-04).** `mjwalker` (17 inputs) and `mjwalker_p` (8 positions, Walker-P mask of Ni et al. 2022), 12 outputs = 6 torques.
Files: `include/neat/mujoco_walker.hpp`, `src/mujoco_walker.cpp`, `src/env_mjwalker.cpp`; XML = Gymnasium `walker2d_v5.xml` copied to
`data/mujoco/walker2d.xml`. Library constructor arguments as suffixes: `_h0` (healthy_reward 0), `_fs<k>` (frame_skip), `_rn<k>`
(reset_noise_scale k/1000, library 5e-3). Validation: `build/validate_mjwalker tests/data/mjwalker_traces.txt` (dump with
`tools_mjwalker_dump_trace.py`): **14/14 episodes identical** (max |Δobs| 0, |Δr| 3e-18). Zero action stands ~110–130 steps (+90–105).

**Why Walker2d.** Closest Gymnasium task to what made `mjidp_p` pay: balance with termination (survival ladder), velocities hidden, long
horizon (1000 steps), bigger body than Hopper (6 actuators) so the search for a gait should have a longer ladder and more seed spread.
Risk: "standing still" attractor with the healthy bonus (as in Hopper) → the `_h0` arm removes it (only forward progress counts).

**Probe launched 2026-11-04 15:01 (mullo, tmux `walker_probe`)**: `mjwalker_p` and `mjwalker_p_h0`, static, 20 seeds, 600 gens,
`--episodes 4 --reseed --test-episodes 100 --test-every 100 --max-hidden 512 --window 100 --max-spikes 20`, 40 × 2 threads →
`runs_cluster/walker_probe/`. Smoke (4 threads): 9–12 s/gen; g10 best 400 (bonus) / 128 (h0). Filter for 40 pairs: held-out curve
still rising at g600, cv ≥ 0.3, test tracks training, network grows while the curve flattens; no plateau at the standing attractor.
