---
name: snn-simulator-build-wsl
description: "How to build/run the colleague's snn-simulator on this machine (WSL Ubuntu, no sudo, CLI11 missing, manual g++ command works)"
metadata:
  node_type: memory
  type: project
  originSessionId: 90ce137b-1d1c-4e88-9671-09b0ecdd9e01
  modified: 2026-10-29T00:40:38.526Z
---

The snn-simulator (colleague's WANN-style Izhikevich SNN, C++17) builds in WSL Ubuntu 24.04 (g++ 13, cmake 3.28), not on Windows (no gcc/cmake on PATH). Project path inside WSL: /mnt/c/Users/user/Desktop/AOS_RL/snn-simulator.

State on 2026-10-28:
- external/rl-tools was an empty folder (submodule not copied); cloned it with --depth 1 from github.com/rl-tools/rl-tools.
- CMake requires CLI11 (find_package REQUIRED) which is not installed; apt needs sudo password that Claude cannot supply, and the auto-mode classifier blocks building CLI11/Catch2 from source. User must run: `sudo apt install libcli11-dev catch2` to use the CMake build.
- Workaround that works: compile targets directly with g++, e.g.
  `g++ -std=c++17 -O3 -march=native -fopenmp -Iinclude -Iexternal/rl-tools/include src/core/{neuron,network,simulator}.cpp src/decoding/decoder.cpp src/encoding/*.cpp src/rl/pendulum_eval.cpp -o build_manual/snn_pendulum`
  Do NOT include src/decoding/rlDecoder.cpp: it duplicates decoder.cpp (CMake only uses decoder.cpp).
- Measured: 3 pendulum episodes (600 env steps, 50 ms SNN each, 6-neuron net) run in ~0.1 s wall including WSL startup.
- Simulator has per-synapse weights but they break after topology mutation (documented in network.hpp); must be fixed before NEAT.

**Why:** Saves re-diagnosing the environment each session.
**How to apply:** Prefer the manual g++ build (or own CMake for the NEAT layer that does not require CLI11) until the user installs the apt packages. Related: [[thesis-aos-neat-snn]].
