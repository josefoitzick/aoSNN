---
name: pause-2026-11-05-night
description: State at the 2026-11-05 22:15 pause — Campaign K closed, Walker2d 40 pairs running, gain probes on MuJoCo robots, xi persistence
metadata:
  type: project
---
# Pause 2026-11-05 22:15

## Author's direction
- Thesis is **MuJoCo only, centred on robotics** (Gymnasium robots you can watch move). Env 1 = InvertedDoublePendulum. dm_control is
  secondary. Arms (Reacher, Pusher) are walls with any gain or window. Humanoid is out (too slow).
- The main result is the configuration with the biggest AOS gain. Controller levers (input gain `--i-max`, window) are tuned on
  static NEAT, then AOS competes with the same configuration. Report the full ladder.
- Visualisation (champion videos) comes AFTER the 3 envs are fixed.
- Optuna: optional hardening on InvertedDoublePendulum only, later.

## Closed today
- **Campaign K** (mjidp full, 200 ms, 40 pairs, 600 gens, mullo).
  - Gain 60: exam **24.0 → 32.1 s (+34 %)**, median 23 → 38 s, **A12 0.65, Wilcoxon p 0.011**, 26/40. Re-evaluated +33 %.
  - Gain 60, champion size: AOS 30 neurons / 62 connections, static 46 / 114 (p < 0.001).
  - Gain 60, held-out curve: +103 % (g300) → +53 % (g600, A12 0.68).
  - Gain 80: tie, 38.7 → 40.1 s (A12 0.58, p 0.47). Seeds at ≥ 48 s: 8 static, 14 AOS.
  - Reading: AOS pays far from the ceiling.
- **xi `X_mjidp_w200_5k`** (gain 20, 5000 gens; 38 pairs):
  - exam **+65 % (A12 0.79)**; held-out at g5000 +79 % (A12 0.88);
  - static plateaus from g1500; gap grows with budget;
  - 2 runs left.
- **xi `X_mjidp_p_w100_5k`** (mjidp_p, 100 ms, gain 20): exam +32 % (A12 0.83), held-out at g5000 +40 % (A12 0.86).
- **Pusher-v5 ported** (12/12 identical to Gymnasium): `mjpusher`, `mjpusher_p`.
  - Wall: flat at −36 from g100, cv 0.03, at gains 20 and 60 and windows 50 and 100.
  - Probes killed at 21:37; they can be resumed.
- **Gain ladders (static).** Reacher-P (xi): wall at gains 20, 60 and 80. Hopper-P h0 (xi): exam 178 → 210 → 259 at gains 20 → 60 → 80, cv 0.33.
- **mjidp_p 100 ms, gain 60** (static): exam 355, cv 0.25. Small rise compared with the full 200 ms version.
- **point_mass hard-P, gain 60** (static): held-out 34 → 86 at g500.

## Running
| machine | job | ETA |
|---|---|---|
| mullo | **N**: `mjwalker_p_h0`, w100, gain 60, static vs mw_rank_lin, 40 pairs, 600 gens, `--reeval-top 10` (tmux `N_walker`, `runs_cluster/N_walker_p_h0_g60/`) | 6 Nov 09:00–13:00 |
| mullo | Walker2d-P h0 static, gains 60 and 80, w100 (`M_walker_g60`, `M_walker_g80`); held-out at g600: 8.6 m vs 2.5 m at gain 20 | ~23:30 |
| mullo | Walker2d-P h0 static, w200, gain 60 (`M_walker_w200_g60`) | 6 Nov afternoon |
| mullo | Hopper-P h0 static, w200, gain 80 (`M_hopper_w200_g80`) | 6 Nov afternoon |
| mullo | ball_in_cup-P static, gain 60 (`M_dmc_g60`); held-out 147 → ~507 | 01:00–03:00 |
| mullo | Ant h0 static, gain 80, w200, 8 seeds, 300 gens (`M_ant_g80`); not walking yet at g140 | 6 Nov ~07:30 |
| xi | `X_K_imax60_w200_1500`: persistence of K, 40 pairs, 1500 gens, 64 concurrent | 7–8 Nov |
| xi | `H2_hopper_g120` (static) | 6 Nov afternoon |
| xi | `H2_cheetah_g60`, `H2_cheetah_g80` (static); held-out at g300: 3014 and 2862, cv 0.20 | 6 Nov morning |
| xi | `X_mjidp_w200_5k`: last 2 runs | tonight |
| PC | Ant h0, w200, gains 60 and 120, 4 seeds each, 300 gens (`runs_pc/ant_g*`) | ~6 Nov |

## Tomorrow
1. Read N: does AOS win on Walker2d at gain 60? It lost at gain 20.
2. HalfCheetah gains 60 and 80: discard if cv stays at ~0.2 and the curve is flat.
3. Ant (mullo and PC), ball_in_cup closure.
4. Afternoon: Walker and Hopper at w200, Hopper at gain 120. Choose the 3rd robot and propose its 40 pairs.

## xi commands
- `squeue -u $USER -h -o "%j %T" | sort | uniq -c`
- The numpy-only status script given in the 5 Nov session reads `X_*` and `H2_*`; scipy is broken on xi.
- Raise the K throttle once xi frees up: `scontrol update JobId=<id> ArrayTaskThrottle=80`.

Launcher fix: `mjant*` and `mjpusher*` were added to the env case in `scripts_round4_static.sh`. Without that fix, `MJIDP_FLAGS` was ignored.
