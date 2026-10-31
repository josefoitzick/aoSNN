---
name: screening-round3
description: "Round-3 environment screening launched 2026-10-29 night: new envs popgym_rp5/rp6, POPGym (Noisy)PositionOnlyCartPole port, memory_sparse, bsuite MemoryChain port, T-maze; T-maze and bsuite_mem10 trivially solved; thread limit lesson"
metadata:
  type: project
---

Goal (user, 2026-10-29): "quiero tener 3 entornos listos" -> screen every candidate from the "what do the winners share" analysis; also user asked for effect sizes in env units (dpole_nv +114 steps mean/+58 %; rp4 +0.8 correct cards of 47, small).

New environments added (all in src/env_popgym.cpp unless noted; dispatch prefixes popgym/bsuite/tmaze in src/env_pendulum.cpp makeEnvironment + src/main.cpp):
- `popgym_rp5`, `popgym_rp6` (banks data/popgym/repeat_previous_k5/6.txt via tools_popgym_dump2.sh).
- `popgym_pcp` (PositionOnlyCartPole, sigma 0, 200 steps), `popgym_npcp` (sigma 0.1), `popgym_npcp_med` (0.2), `popgym_npcp_hard` (0.3): port of Gymnasium CartPole Euler physics + popgym obs [x, theta] + clipped Gaussian noise; fitness = steps survived (max 200). Smoke: static reaches ~160/200 by gen 490 on npcp -> good difficulty.
- `memory_sparse` (rl-tools Memory, HORIZON 10, 40 steps, INPUT_PROBABILITY 0.2; MemParams got a P10 template param). rl-tools has no COUNT_ODD mode (only COUNT_INPUT / COUNT_STEPS_SINCE_LAST_INPUT).
- `bsuite_mem<L>[b<B>]`: port of bsuite MemoryChain (memory_len/memory_size), source kept in external_src/bsuite/. `bsuite_mem10` solved at gen 3 (trivial: SNN holds a bit via persistent activity); mem30 / mem10b3 screened.
- `tmaze<N>` (Bakker 2002 T-maze): solved perfectly by gen 5 even N=30 -> DISCARDED as trivial (scripts_screen11.sh exists but not run).
- CountRecall (27-way count output) and Autoencode (watch 52 cards then recite reversed) judged unsuitable for rate-coded SNN outputs; not ported.

Running: scripts_screen9.sh (2 chains: npcp, rp5, memory_sparse | npcp_med, rp6, pcp) and scripts_screen10.sh (bsuite_mem10, mem10b3, mem30), 10 seeds, 600 gens, static vs mw_rank_lin, binaries build/neat_snn_screen7 / _screen8, launched ~23:35 2026-10-29. Analyze with analysis/screen_analysis.py runs/screen + the rank-reversal diagnostic (scratch rankdiag.py: P(improve|op) per 150-gen window from ops.csv applied_nox/improved_nox).

Results 2026-10-30 morning (n=10 paired, 600 gens; both background chains died overnight with exit 4 = WSL torn down, resumed with the same scripts):
- popgym_npcp (sigma 0.1, 200 steps): static 160.6+-9.8 vs AOS 170.2+-13.4 steps, A12 0.72, 7/10, p=0.10; gap grows 0 -> 4.8 -> 2.7 -> 7.1 -> 9.6 steps (gen 50..600) but the 200-step cap limits it (static already 80 % of max). Static rank diagnostic: perturb_w top in all windows.
- popgym_npcp_med (sigma 0.2): 110.1 vs 116.3 (+6), A12 0.63.
- popgym_rp5 (n=9): -0.137 vs -0.106 (~+0.7 cards), A12 0.64, 8/9. popgym_rp6: -0.164 vs -0.128 (~+0.8 cards), A12 0.68, 8/10. In rp4/rp6 the gap is constant from gen 50 (~0.03-0.05), it does NOT grow.
- bsuite_mem10 and bsuite_mem10b3: both selectors reach 1.0 (solved) -> trivial, discarded. mem30, pcp, memory_sparse still running.
- KEY CONTRAST: only dpole_nv has an accelerating gap (5 -> 11 -> 42 -> 79 -> 114 steps at gens 50/150/300/450/600) because its fitness is uncapped-ish (1000 steps) with a heavy tail (6/40 seeds >500). Hypothesis for a LARGE gap: survival task, long cap, heavy-tailed progress. Hence new variant `popgym_npcp<s10>_l<L>` = NoisyPositionOnlyCartPole(noise_sigma, max_episode_length) using the library's own kwarg; screening popgym_npcp1_l1000 and popgym_npcp2_l1000 (4 episodes, scripts_screen12.sh, binary neat_snn_screen10) launched ~10:10 2026-10-30.

Final round-3 (2026-10-30 ~16:00): popgym_npcp1_l1000 (sigma 0.1, 1000 steps, 4 eps) static 225+-37 vs AOS 246+-57 (+21 steps, +9 %), A12 0.57, 7/10, p=0.62 -> tie; gap peaked at gen 150 (+34) then shrank. popgym_npcp2_l1000 158 vs 164, A12 0.61 tie. memory_sparse -27.4 vs -27.5 tie. bsuite_mem30 trivial (1.0 both). popgym_pcp (no noise) left running, unimportant. Longer episodes did NOT create the dpole_nv-style heavy tail. CONCLUSION: stateless AOS wins big only on dpole_nv; small consistent wins (A12 0.63-0.72, <1 card / <10 steps) on all POPGym tasks; ties elsewhere.

**CONTEXTUAL DIAGNOSTIC (key finding for the state-based AOS phase)**: P(child improves parent | op, parent-fitness quantile) from static lineage.csv (non-crossover children), scratch script ctxdiag.py: perturb_w is the BEST operator for parents below the median and by far the WORST for top-10 % parents, in every environment: dpole_nv 155 vs 9 per 1000 (best elite op neuron_type 22, add_node 20); popgym_rp4 139 vs 2 (neuron_type 65); memory 230 vs 25 (neuron_type 44); popgym_npcp 162 vs 8 (i_offset 45, add_node 39). Size tertile and phase matter much less. The stateless selector averages over the population (mostly weak parents) so it keeps perturb_w ~0.5 also for the elite, where progress is decided. => state-based AOS conditioned on parent rank (e.g. "above p90: cut perturb_w, raise structure/neuron params") has a concrete, universal mechanism, present even where stateless AOS ties. Proposed to the user: pick 3 envs of different families where this pattern exists (dpole_nv, popgym_rp4, popgym_npcp) and let state-based AOS turn it into a gap; user has not yet decided.

**Why:** The binary is OpenMP-parallel (uses all 16 threads by default). Running 3 chains without `--threads` oversubscribed the CPU (1.2 s/gen, ~12 min/run); killed and relaunched with `--threads 5` per process.
**How to apply:** Always pass `--threads k` with k = 16 / number of parallel chains. Candidate must not be solvable in <10 gens (bit-holding tasks are trivial for this SNN). Related: [[env-screening]], [[exp3-findings]].
