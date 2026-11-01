---
name: vocp-and-tuned-control
description: "Overnight results 2026-11-01 (mullo): (1) popgym_vocp (VelocityOnlyCartPole) 40 paired seeds, 600 gens: the AOS LOSES (cap 2000: 1407 -> 1208 steps, -14 %, A12 0.38, p 0.07; cap 5000: 1923 -> 1582, -18 %, A12 0.37, p 0.04) - first environment where mw_rank_lin is worse than static; (2) npcp static_tuned control: fixed MW-average rates recover 50 of the 70 steps (339 vs 289, A12 0.67, p 0.01); mw vs tuned +20, A12 0.56, p 0.38 (n.s.)"
metadata:
  type: project
---

## 1. popgym_vocp: the AOS loses (negative result, 40 paired seeds, 600 gens, `--episodes 4`)

| env | static | mw_rank_lin | gap | A12 | Mann-Whitney p | Wilcoxon p | AOS better | gap by gens 50/150/300/450/600 | seeds at cap |
|---|---|---|---|---|---|---|---|---|---|
| vocp cap 2000 | 1407 ± 430 (median 1406) | 1208 ± 501 (1132) | **-199 (-14 %)** | 0.38 | 0.067 | 0.066 | 16/40 | -85 -122 -173 -214 -199 | static 6, AOS 4 |
| vocp cap 5000 | 1923 ± 966 (1736) | 1582 ± 1074 (1201) | **-340 (-18 %)** | 0.37 | 0.039 | 0.12 | 16/40 | -88 -206 -310 -249 -340 | static 0, AOS 1 |

The direction is consistent at both caps and at every generation mark: on VelocityOnlyCartPole `mw_rank_lin` is WORSE than
static NEAT. This is the first environment with a reversed sign (all earlier non-wins were ties).

**Mechanism (static profile, 10 seeds; MW policy, 10 seeds):** `perturb_w` is destructive here too (child/parent 0.52, 4 %
top-10 %), but the MW does NOT cut it much (0.38 vs static 0.5; in npcp/dpole it went to 0.13-0.24). Structural ops have the
highest rank credit (add_conn 18 %, tau 20 % top-10 % hits) and the AOS champions are bigger (21.1 neurons / 59 conns vs 18.5 /
48 for static). Hypothesis: integrating velocities is solved best by small nets with finely tuned weights; rank credit rewards
"safe" structural children, which bloats the nets without helping the task. In dpole_nv/npcp the extra structure IS useful
(memory of hidden state), so the same bias pays there. To be tested (not yet): rank credit vs raw credit on vocp, and a
bloat-penalised variant. For the thesis: vocp is the documented case where the stateless AOS hurts; it bounds the claim.

## 2. npcp1_l1000 tuned-static control (Exp 3b protocol on environment 2; 40 paired seeds, 1500 gens)

`static_tuned` = fixed rates equal to the MW's run-average policy on this env (perturb_w 0.134, reassign_w 0.163, add_conn 0.191,
add_node 0.081, toggle 0.064, flip 0.069, neuron_type 0.074, i_offset 0.091, tau 0.067, del_conn 0.042, del_node 0.025).

| comparison | means | gap | A12 | Mann-Whitney p | Wilcoxon p | better in |
|---|---|---|---|---|---|---|
| static_tuned vs static | 289 -> 339 | **+50** | 0.67 | 0.011 | 0.010 | 28/40 |
| mw_rank_lin vs static_tuned | 339 -> 359 | +20 | 0.56 | 0.38 | 0.33 | 25/40 |
| mw_rank_lin vs static | 289 -> 359 | +70 | 0.72 | 0.0009 | 0.0005 | 30/40 |

Means by gens 150/300/600/900/1200/1500: static 183 208 241 263 280 289; tuned 210 251 287 312 329 339; mw 200 237 281 317 346 359.
Champion size at g1500: static 44.5 neurons, tuned 63.4, mw 60.8.

**Reading:** unlike dpole_nv (Exp 3b: tuned static did NOT beat static and lost clearly to the AOS), on npcp ~70 % of the AOS gain
(50 of 70 steps) is reproduced by the fixed rates the AOS discovered; the remaining +20 (temporal adaptation) is in the right
direction but not significant at 40 seeds. The AOS still wins against the only thing a practitioner has a priori (the default
rates), and it found those rates without tuning; but the thesis must say that on npcp the mechanism is mostly "automatic rate
tuning", while on dpole_nv it is temporal adaptation. The gap mw-vs-tuned grows with gens (0 at g300, +20 at g1500); longer
runs could separate them.

**Why:** Overnight runs queued at the 2026-10-31 close; both change how the thesis states its claims.
**How to apply:** Report vocp as the negative case; report npcp with the tuned control alongside; keep dpole_nv as the clean
temporal-adaptation case. Related: [[campaign-a-npcp-long]], [[exp3-findings]], [[round4-survival]].
