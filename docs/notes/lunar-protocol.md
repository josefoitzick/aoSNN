---
name: lunar-protocol
description: "Evaluation protocol for `lunar` (2026-10-31, mullo probes, seed 2, pop 150, 60 gens): 4 fixed episodes = memorization (train 266, test -42, saturates in 40 gens); 16 fixed or 8 reseeded episodes generalize (~60 % landings on 100 fresh episodes); --test-episodes added; Campaign D flags"
metadata:
  type: project
---

**Problem found right after the port:** with the default protocol of the other envs (`--episodes 4`, same 4 episode seeds every
generation) a static run (seed 2) reaches best_ever 225 at gen 20 and saturates at 266-271 from gen 40 to 300 (seed 1 is slower:
58 at gen 60). The champion evaluated on 100 NEVER-SEEN episodes (new `--test-episodes N`, writes `generalization.txt`) scores
mean -42, median -38, only 11 % landings: it memorised 4 terrains/initial forces. A ceiling at ~270 reached in 40 gens kills the
slow heavy-tailed progress the AOS needs (same failure mode as cartpole_nv / npcp cap 200).

**Protocol probes (static, seed 2, pop 150, 60 gens, 8 threads on a saturated mullo; test = 100 fresh episodes):**

| protocol | train best | test mean | test median | landings (>= 200) | s/gen |
|---|---|---|---|---|---|
| 4 fixed episodes (`--episodes 4`) | 266.6 | -42.1 | -38.5 | 11 % | 1.5 |
| 16 fixed (`--episodes 16`) | 237.4 | 156.5 | 238.3 | 61 % | 7.7 |
| 4 reseeded per generation (`--episodes 4 --reseed`) | 269.0 (noisy) | 97.4 | 138.7 | 23 % | 3.1 |
| 8 reseeded (`--episodes 8 --reseed`) | 252.5 | 175.9 | 225.2 | 62 % | 6.9 |

**Longer probes (static, 150 gens, 8 threads, test = 100 fresh episodes via `--eval-genome`, 2026-10-31 20:00):**
- 16 fixed episodes: seed 1 best_ever 82 (g25) -> 129 (g50) -> 187 (g100) -> 229 (g150), still climbing; seed 2 130 -> 211 ->
  252 -> 257 (plateau from g75). Generalisation: seed 1 mean 179 / median 217 / 63 % landings; seed 2 mean 138 / median 221 / 54 %.
  Slow sustained progress with seed-to-seed spread: the regime the AOS needs. ~9 s/gen on saturated mullo.
- `lunar_wind`, 8 fixed episodes: both seeds stall at 68 and 98 from gen ~50 to 150 (library heuristic itself averages 100 with
  wind); generalisation 0 % and 11 % landings. Too hard for a 1000-gen comparison: kept as a reserve variant, not Campaign D.

**Decision proposed for Campaign D:** primary `--episodes 8 --reseed --test-episodes 100` (fitness cannot saturate by
memorisation; `best_fit` per generation is an honest, noisy estimate of generalisation; `generalization.txt` gives the clean
end-point measure). Caveat for the AOS: with reseeding the child-vs-parent delta compares fitness measured on different episodes
(noisy credit); rank credit within a generation remains fair because all genomes of a generation share the same episodes.
Secondary (clean-credit, same protocol family as the other envs): `--episodes 16 --test-episodes 100`, `OUT=runs_cluster/lunar_e16`.
Both are one `scripts_slurm_campaign.sh` call each (80 runs each; 1000 gens ≈ 2-4 h per run at 4 CPUs). Analysis must report
both the training curve and the generalisation score, and compare `static` vs `mw_rank_lin` on the latter too.

**Why:** Fitness protocol determines whether lunar is a memorisation toy or a benchmark; it had to be fixed before the campaign.
**How to apply:** Never run `lunar` with few fixed episodes; always pass `--test-episodes 100`. Related: [[lunar-port]], [[round4-survival]].
