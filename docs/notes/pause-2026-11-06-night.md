---
name: pause-2026-11-06-night
description: State at the 2026-11-06 midnight pause — obs-norm lever results, decision for 4 envs (IDP, Hopper, Walker2d, Ant), weekend AOS plan
metadata:
  type: project
---
# Pause 2026-11-06, midnight

mullo stopped at 00:00 by `neat-snn/logs/stop_midnight.sh`. The author is lending the server to a colleague tonight, and there is a
university power cut on 7 Nov. xi: the author pauses it and checks it after the power cut.

When stopped, the script wrote **`pause-2026-11-06-night-status.txt`** with the held-out curve and exam of every probe. It also
exported the CSV and ran `git add -A`.

**The binary has no checkpointing.** A probe that did not finish restarts from gen 0 when relaunched with the same command, because
finished runs are skipped. The `test.csv` files of unfinished runs remain: the held-out curve every 100 gens.

## Author's decisions (6 Nov evening)
- **The thesis uses 4 environments, ordered by robot complexity.** The thesis question is how the AOS behaves as the body gets more
  complex.

  | env | body |
  |---|---|
  | InvertedDoublePendulum | 1 motor, balance |
  | Hopper | 1 leg, 3 motors, planar |
  | Walker2d | biped, 6 motors, planar |
  | Ant | quadruped, 8 motors, 3D |

  If compute runs short, Ant is the one that drops to an "extension". HalfCheetah is out.
- **No more env surveys or lever rounds.** On the weekend of 7–8 Nov we freeze one configuration per env and go to the AOS.
  - Arms, 40 pairs each:
    1. static NEAT;
    2. `mw_rank_lin` (stateless);
    3. `mwctx3_rank_lin` (stateful);
    4. the professor's **case 1**: the MW starts from a uniform 1/n prior. This needs a `--prior uniform` flag, not implemented yet.
  - Case 2 (Optuna) only if there is time left.
- Before the 40 pairs: **implement checkpointing.** Save the population, RNG and AOS state every 50 gens and resume. Ant runs last
  ~17 h, and further power cuts or pauses would otherwise lose them.

## obs-norm lever (static NEAT; held-out = test.csv column 3)

| env | without obs-norm | with obs-norm |
|---|---|---|
| Hopper-P h0 | exam 3.18 m (g160 w100) | exam g20 8.05 m, g40 9.27 m (16/20), g80 9.68 m (7/20); held-out g200: g120 9.27 m, g160 8.09 m |
| Hopper-P h0, full observation, g120 | exam 9.16 m (cv 0.51) | — |
| Walker2d-P h0, gain 60 | N static: held-out 2.24 m (g100), 3.82 m (g200); exam 8.84 m | held-out **9.57 m (g100)**, 9.78 m (g200) |
| **IDP full, gain 60, 200 ms** | K static: held-out 3.1 s (g100), 5.0 s (g200); exam 24.0 s. K AOS: 3.2 s (g100), 9.0 s (g200), exam 32.1 s | held-out **40.3 s (g100)**, 43.2 s (g200), out of 50 s |

- Walker2d with obs-norm reaches in 100 gens what took 600 gens without it.
- Gains 40 and 80 for Walker2d, and the Ant obs-norm probes (g20, g40; calibrated on a single 7.5 m champion), were cut at midnight.
  Read them in the status file.
- **The IDP calibration** is `data/obsnorm/mjidp.txt`, built from the 40 K static champions (re-evaluation 4713 vs exam 4488). At
  gain 60, one sd of each variable gives 3–5 of input current, except cart position (20).

**Consequence for env 1 (to decide on 7 Nov).** With obs-norm, static NEAT almost solves IDP by g100. That is the ceiling regime
where the AOS tied (K gain 80: 38.7 vs 40.1 s). Options:
- (a) keep env 1 without obs-norm, the configuration where the AOS gains +34 %. Report obs-norm as a lever that solves the task for
  both arms.
- (b) use obs-norm in all 4 envs, so the controller recipe is the same everywhere, and measure the AOS on speed (generations to reach
  45 s).
- (c) normalized `mjidp_p` (positions only, hidden state), the harder variant.

## Ant round 1 (no obs-norm, 10 seeds, held-out at g100)
| config | held-out g100 | held-out g200 |
|---|---|---|
| g40 w200 | 19.7 m (max 34.9) | — |
| g60 w200 | 15.2 m | — |
| g60 w100 | 11.0 m | 14.5 m |

M_ant g80 does not walk. Low gain wins in Ant.

## Compute for the weekend (40 pairs × 4 arms, mean hours per run at 2 threads)
| env | hours per run | campaign |
|---|---|---|
| IDP | static 1.4 h, AOS 2.2 h (max 9.5 h) | — |
| Hopper, obs-norm | ~7 h | ≈ 2200 thread-hours |
| Walker2d, obs-norm | ~10 h | ≈ 3200 thread-hours |
| Ant | ~17 h at 4 threads | → xi |

## New tool
`neat-snn/analysis/probe_summary.py <campaign dirs>` prints the held-out curve by generation and the exam, in env units. It works on
unfinished runs.
