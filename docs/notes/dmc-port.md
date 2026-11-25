---
name: dmc-port
description: "DeepMind Control Suite (dm_control) ported to C++ (2026-11-03 night): cartpole swingup/swingup_sparse/balance, point_mass easy/hard, reacher easy/hard as dmc_* environments, validated bit-exact (72/72 episodes); why these three, the full survey of dm_control branches, and the static probes launched on mullo (100 threads each)"
metadata:
  type: project
---

**Survey (2026-11-03, dm_control installed in `~/neat-venv` without labmaze; works with our MuJoCo 3.17).** suite = 51 tasks in 20 domains
(acrobot, ball_in_cup, cartpole ×6, cheetah, dog ×5, finger ×3, fish ×2, hopper ×2, humanoid ×4, humanoid_CMU ×3, lqr ×2, manipulator ×4,
pendulum, point_mass ×2, quadruped ×4, reacher ×2, stacker ×2, swimmer ×2, walker ×3); manipulation = 25 Jaco-arm tasks (reach/lift/place/
stack/reassemble, features or vision); locomotion = CMU humanoid / rodent in corridors, walls, gaps, mazes (needs labmaze), mocap tracking,
soccer. Episodes 1000 control steps, reward per step in [0,1] via `rewards.tolerance`, random initial state per episode. Zero/random
baselines (return of 1000 steps): cartpole swingup 0/20, swingup_sparse 0/0, balance_sparse 339/63, two_poles 1/21, ball_in_cup 332/309
(ball sometimes starts in the cup), point_mass easy 0/0, hard 0/0, reacher easy 333/24, hard 0/20, pendulum 0/0, acrobot 6/6, finger spin
0/0.3, turn_hard 0/179. Excluded: locomotion (closed by Swimmer/Hopper/Cheetah ties and 10× scale), manipulator/stacker/manipulation
(contact, 44–63+ inputs), finger (contact), acrobot (no gradient), pendulum (small nets, ties before), lqr.

**Top 3 and why:** (1) **cartpole swingup_sparse -P**: balance family (where AOS wins) plus a long ladder (swing up, then hold), sparse
survival-in-zone reward, ceiling far away; dense `swingup` as fallback. (2) **point_mass hard**: hidden state by design (actuator gains
re-mixed every episode: the controller must identify the plant online); `easy` as calibration. (3) **reacher hard**: sparse sibling of the
Gymnasium Reacher already probed (reward 1 only inside a 0.015 + 0.01 radius).

**Port.** `include/neat/mujoco_dmc.hpp`, `src/mujoco_dmc.cpp` (DmcSim: per-thread private `mj_copyModel` because point_mass/reacher modify
the model per episode; legacy stepping of dm_control: Euler = mj_step2 + mj_step1, RK4 = mj_step + mj_step1; reset = mj_resetData +
forward with actuation disabled, initialize, forward again; `dmcTolerance` = rewards.tolerance with gaussian/quadratic sigmoids),
`src/env_dmc.cpp` (DmcEnv; names `dmc_cartpole_{swingup,swingup_sparse,balance,balance_sparse}`, `dmc_pointmass_{easy,hard}`,
`dmc_reacher_{easy,hard}`, suffix `_p` drops velocities; inputs: cartpole x/1.8, cos, sin, ẋ/5, θ̇/10; point_mass x,y/0.3, v/0.5;
reacher remainder(θ)/π, wrist/2.8, to_target/0.44, θ̇/10; actions push-pull), XMLs + common includes in `data/mujoco/dmc/`,
`tests/validate_dmc_vs_dmc.cpp` (`validate_dmc <task> traces`), traces `tests/data/dmc_<task>_traces.txt` from `tools_dmc_dump_trace.py
<domain> <task> <out> [steps]` (records qpos, qvel, per-episode model params: wrap_prm ×4 or target x,y). **Validation: 6 variants × 12
episodes × 400 steps, 0 differences, max |Δr| 4e-16.** Cost: ~1.1 s/gen at 16 threads (1000 steps × 50 ms window): 1500 gens ≈ 1.7 h at 4 threads.

**Smoke (10 gens, static, window 50):** swingup_sparse_p 0 (no signal yet), swingup_p 305 train / 266 test, point_mass hard_p 154 train / 6
test, hard 232 train / 0 test, reacher hard_p 453 best_ever / 3 test: in point_mass-hard and reacher-hard the 4-episode training fitness is
dominated by lucky gains/targets (winner's curse); the held-out test and `--test-every` curve are the honest measures.

**Probes launched 2026-11-03 20:00 (mullo, 100 threads each; user: "acelerar la búsqueda de entornos").** tmux `dmc_cartpole`
(`dmc_cartpole_swingup_sparse_p`, `dmc_cartpole_swingup_p`), `dmc_pointmass` (`dmc_pointmass_hard_p`, `dmc_pointmass_hard`),
`dmc_reacher` (`dmc_reacher_hard_p`, `dmc_reacher_hard`): static, 20 seeds, 1500 gens, `--episodes 4 --reseed --test-episodes 100
--test-every 100 --max-hidden 512 --window 50 --max-spikes 10`, JOBS=25 × 4 threads → `runs_cluster/dmc_{cartpole,pointmass,reacher}/`.
Filter for 40 pairs: sustained progress on the held-out curve (test.csv), cv ≥ 0.3 across seeds, static champion growing while the curve
flattens. Scripts: `dmc_*` added to the MuJoCo flag case in both campaign scripts.
Related: [[reacher-port]], [[mujoco-survey]], [[campaign-i-third-env]].

**ball_in_cup catch added (2026-11-03 23:00).** `dmc_ballincup_catch[_p]`: cup (cup_x, cup_z) actuated, ball on a string; obs qpos ×4 +
qvel ×4; reward 1 while the ball is inside the cup's target site; control 20 ms = 10 sub-steps of 2 ms (Euler legacy); ball starts at x
U(−.2,.2), z U(.2,.5) resampled until no contact. Validated 12/12 episodes, 0 differences. Cost 4.8 s/gen at 16 threads (contacts + 10
sub-steps): 600 gens ≈ 3–5 h at 4 threads. Smoke: best_ever 459 at g10 with best-of-gen 0 and test 50: the "ball starts in the cup"
attractor is real (a third of episodes); the held-out curve is the honest measure.

**Early signals of the first three probes (g100–200, held-out 20 episodes, 12–13 seeds):** reacher hard 268 → 355 (full) and 282 → 407 (-P),
cv ≈ 0.5, max 629, rising → best candidate; point_mass hard 35–48 (cv 0.8–1.0, max 121), very slow with a heavy tail; cartpole swingup
dense -P flat at 381 from g100 (cv 0.04, 12-neuron nets) → tie predicted; swingup_sparse -P 12–17 (cv 0.83), almost no signal.

**Launched 23:00 (user: "si ves sondas que ya no vale la pena, manda otras; estamos a 500 hebras"):** tmux `dmc_ballincup`
(`dmc_ballincup_catch_p`, `dmc_ballincup_catch`, 20 seeds, 600 gens, JOBS 16) → `runs_cluster/dmc_ballincup/`; tmux `dmc_pm_easy`
(`dmc_pointmass_easy_p`, `dmc_pointmass_easy`, 20 seeds, 1500 gens, JOBS 12; calibration: tells whether point_mass-hard's difficulty is the
hidden gains or the task itself) → `runs_cluster/dmc_pointmass_easy/`. The cartpole dense runs were left to finish (clean negative, ~2 h).

**Morning read 2026-11-04 09:55 (static, held-out 20-episode curve; later marks biased toward finished seeds).**
| env | held-out g100 → g300 → g600 → g1500 | test | cv test | champion size g300 → end | verdict |
|---|---|---|---|---|---|
| cartpole swingup dense -P | 378 → 380 → 389 → 396 | 389 | 0.04 | 12 → 15 | flat, no dispersion, tiny nets → tie predicted; closed |
| cartpole swingup_sparse -P | 13 → 17 → 18 → 23 | 25 | 0.43 | 45 → 70 | near-wall (2 % of max); killed at 7/20 |
| point_mass easy (calibration) | 772 → 864 → 879 → 890 | 891 | 0.01 | 19 → 46 | saturates: the difficulty of `hard` is the hidden gains; killed |
| point_mass hard / -P | 33–42 → 35–48 → 32 → 41–45 | 52–63 | 0.45 | 22–28 → 60 | flat curve while nets double: bloat without return; little progress; maybe |
| reacher hard -P | 272 → 397 → 379 → 445 | 362 | 0.35 | 23 → 52 | rising, dispersion, growth → **candidate** |
| reacher hard (full) | 296 → 378 → 409 → 409 | 375 | 0.18 | 29 → 59 | rising, less dispersion → candidate (second choice) |
| ball_in_cup catch / -P (600 gens) | 92–114 → 139–208 → 180–198 | 181–196 | 0.70–0.87 | 65–76 → 86–99 | rising, heavy tail (max 575), big nets → **candidate** |

**2026-11-04 15:50 — ball_in_cup -P stopped (no signal).** Paired held-out curve, 16 pairs: +18 % (g200), −2 % (g300), −10 % (g400, 13 pairs),
−13 % (g500, 6 pairs), A12 0.42–0.56. Test of the finished runs ~128 (static) vs ~137 (AOS). Compute released (~128 threads). Five finished
runs kept in `runs_cluster/J_dmc_ballincup_p/`.

## hopper stand and walker stand (2026-11-23)

Ported for the author's "balance vs locomotion" idea (see CLAUDE.md 2026-11-23 11:00). Environments `dmc_hopper_stand` (15 inputs,
8 outputs = 4 motors x 2) and `dmc_walker_stand` (24 inputs, 12 outputs = 6 motors x 2); `_p` drops the velocities (8 / 15 inputs).
Classes `DmcHopper`, `DmcWalker` in `src/mujoco_dmc.cpp`; models copied unchanged from dm_control 1.0 suite into
`data/mujoco/dmc/hopper.xml`, `walker.xml`. Validation: `./build/validate_dmc hopper_stand tests/data/dmc_hopper_stand_traces.txt`
and `walker_stand ...`: 12/12 episodes identical each (max |dobs| 8.9e-16, max |dr| 1.1e-16); the seven earlier tasks still pass.

**What the tasks really are (read from `suite/hopper.py`, `suite/walker.py`):**
- Both call `randomize_limited_and_rotational_joints` at reset: every limited joint is uniform in its range and the unlimited root
  hinge is uniform in [-pi, pi]. So the robot starts in an arbitrary pose (often lying or upside down) and must GET UP and then hold.
  It is not "start upright and keep balance". `DmcSim::randomizeJoints` reproduces that rule from the model's joint table.
- Hopper stand reward per step: 1{0.6 <= torso height - foot height <= 2} x (4 + mean(1 - u^2)) / 5. All or nothing on height:
  0 while not standing, 0.8-1 while standing. Control 20 ms (4 substeps of 5 ms), 1000 steps.
- Walker stand reward per step: (3 x tolerance(torso height >= 1.2, margin 0.6) + (1 + torso_zz) / 2) / 4. Graded; a walker lying
  still already collects part of the "upright" term. Control 25 ms (10 substeps of 2.5 ms), 1000 steps. No termination in either.

**Smoke (population 150, 4 threads, loaded mullo, untuned gain 40 and window 20, no obs-norm):** hopper stand ~12 s per generation,
best of generation 0-3.6 of 1000 in the first 6 generations (hard exploration: the reward is zero until it stands); walker stand
~31 s per generation, best ~257 and mean ~142 of 1000 from generation 0 (reward available without standing).
Phase 0 for these (gain ladder, calibration) has not been done; hand scales in `src/env_dmc.cpp` only bound the inputs to [-1, 1].
