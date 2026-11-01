---
name: dpole-validation
description: "dpole_nv physics validated step-by-step against Stanley's original NEAT 1.2.1 code (2026-10-31, mullo): equations/RK4/limits identical to rounding; deliberate deviations listed (initial state, fitness, inputs, cap)"
metadata:
  type: project
---

Done 2026-10-31 on mullo (agenda item 4, "validar dpole_nv contra el código original de Stanley").

Reference: NEAT C++ 1.2.1, `experiments.cpp` / `experiments.h`, class `CartPole` (physics by Faustino Gomez from Wieland 1991).
Two GitHub mirrors (F3R70/NEAT, afcarl/neat) are byte-identical in `performAction/step/rk4/outsideBounds`.
Test: `neat-snn/tests/validate_dpole_vs_stanley.cpp` (both physics transcribed verbatim, same initial state, same action sequence).

**Result: the physics is identical up to floating-point rounding.**
- Same constants: g = -9.8, cart 1.0, pole1 0.1 kg / 0.5 m half-length, pole2 0.01 kg / 0.05 m, force ±10, MUP 2e-6 (MUC defined but
  unused in both), TAU 0.01 with 2 RK4 sub-steps per action (0.02 s per control step), failure |x| > 2.4 or |θ| > 36°
  (original 0.628329 vs ours 36π/180 = 0.628319; 1e-5 rad, below one step of drift).
- Same equations (Wieland), same RK4 (Numerical-Recipes style; original sets position derivs from velocities by hand, ours in derivs()).
- 4 short trajectories (random action, zero force, toy PD; 6–23 steps): max |state diff| 1e-16..1e-15, failure at the same step.
- Long trajectory (linear controller found by random search, 1942 steps in the original): the two implementations diverge
  exponentially from 1e-16 (×100 every 20 steps) and disagree on the failure step at 160. Control: the original vs itself with
  θ1 perturbed by 1 ulp (1.4e-17) diverges at the same rate and disagrees with itself at step 169. So the divergence is numerical
  chaos of the task (marginal controller, short pole near the 36° limit), not an implementation difference. Consequence: results are not
  bit-reproducible across implementations/compilers, only statistically; this is inherent to the benchmark.

**Deliberate deviations from the original protocol (design choices, not bugs; document in the thesis):**
| aspect | original NEAT 1.2.1 (non-Markov run) | ours (`dpole_nv`) |
|---|---|---|
| initial state | deterministic: θ1 = 0.07 rad (≈4°), rest 0 (randomization commented out) | θ1 = 0.0785 (4.5°) + U(−0.02, 0.02), x ~ U(−0.1, 0.1), θ2 ~ U(−0.02, 0.02); seeded per episode, same seeds for all genomes of a generation |
| fitness | Gruau's: 0.1·balanced/1000 + 0.9·0.75/jiggle (anti-oscillation, 1000 steps), champion then tested 100 000 steps + 625-state generalization test | steps survived, cap 1000 (`--max-steps`); no generalization test. (`dpole_nv_gen` with 4 episodes was tried and tied) |
| inputs | x/4.8, θ1/0.52, θ2/0.52, bias 0.5 (not clipped) | x/2.4, θ1/0.628, θ2/0.628, clipped to [−1, 1], then rate-encoded into the SNN |
| action | one sigmoid output a ∈ [0,1], force = (a − 0.5)·20 | two output rates, force = (r0 − r1)·10; same range [−10, 10], push-pull |
| Markov variant cap | 100 000 steps | 1000 (`dpole`) |

The initial-state randomization and the steps fitness are the two deviations that matter for comparability with the literature: the
original's "solved" criterion (Gruau fitness + generalization) is not what we report; our number is "mean steps survived over 1000"
with a slightly randomized start, which is the ESP/CoSyNE-style survival measure. Keep as is (changing it now would invalidate Exp. 0–4),
state it explicitly in the thesis.

**Why:** User asked (2026-10-31) to be sure dpole_nv is implemented correctly before launching Campaign A; the thesis calls it the canonical NEAT benchmark.
**How to apply:** Cite "physics identical to NEAT 1.2.1 up to rounding, verified by tests/validate_dpole_vs_stanley.cpp"; list the protocol deviations in the methods chapter. Related: [[env-screening]], [[thesis-aos-neat-snn]].
