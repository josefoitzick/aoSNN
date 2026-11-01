---
name: pause-2026-11-01-night
description: "State at the 2026-11-01 evening pause: what runs overnight on mullo (Campaign E, MuJoCo, max-hidden 512) and on xi (Campaign F, dpole_nv/npcp cap 10000, max-hidden 512), what was closed today (lunar_wind tie, MuJoCo port, hidden-cap finding), and the morning checklist"
metadata:
  type: project
---

**Closed today (2026-11-01):** `lunar_wind` 40-pair comparison = tie (campaign-d-lunar.md) -> LunarLander closed. Profile of
the environment where the AOS pays (pomdp-family.md / mjidp-port.md). MuJoCo InvertedDoublePendulum-v5 ported and validated
bit-exact (`mjidp`, `mjidp_p`; mjidp-port.md); static probe 20 seeds x 3000 gens. **Finding: `max_hidden = 64` binds in long
runs** (hidden-cap.md): new `--max-hidden` flag, recorded in config.txt; Campaigns E and F relaunched with 512. xi cluster
installed and validated; its `batch` nodes are drained (Prolog error, since 10-30/31) -> tell the admin; we run on the GPU
nodes as CPU (`PARTITION=GPU`, `--mem-per-cpu=1G` now default in scripts_slurm_campaign.sh, 24 concurrent x 4 threads).

**Running overnight:**
- mullo, tmux `mjidp_h512`: Campaign E = `mjidp_p` + `mjidp`, static vs mw_rank_lin, 40 paired seeds, 5000 gens, cap 1000
  steps, `--max-hidden 512 --test-episodes 100`, 24 concurrent (jobs file `logs/jobs_mjidp_h512`). 23/160 at 20:55, ETA
  01:00-02:00. Output `runs_cluster/mjidp_h512/`. The cap-64 first attempt (109/160) is kept in `runs_cluster/mjidp/` as a record;
  its interim: `mjidp_p` tie, `mjidp` AOS +23 % (A12 0.65-0.71, p 0.01-0.08) -> opposite of the pre-registered prediction.
  Uncapped nets reach ~170 neurons by gen 3800 (vs 76 at the cap).
- xi, arrays `long10k_dpole` (F1) and `long10k_npcp` (F2): 5000 gens, `--max-hidden 512`, dpole_nv with `--max-steps 10000`,
  `popgym_npcp1_l10000`; 40 paired seeds each (160 runs). F1 since 19:45, ETA tomorrow 08:00-10:00; F2 queued behind, 1-2 days.
  Follow: `squeue -u $USER -h -t R | wc -l ; ls runs_cluster/long10k_*/*/*/s*/best_genome.txt | wc -l`.

**Morning checklist:**
1. mullo: `ls runs_cluster/mjidp_h512/*/*/s*/best_genome.txt | wc -l` (160?). Paired analysis with the scratch script logic
   (per budget 600/1500/3000/5000: Mann-Whitney, Wilcoxon, A12, gap in fitness and in equivalent steps = fitness/9.36, test on
   unseen states, champion size, seeds >= 2000). Pre-registered bar: p < 0.01, A12 >= 0.65, growing gap. Write
   `docs/notes/campaign-e-mjidp.md`, update CLAUDE.md state table + README results, export CSV, stage.
2. xi: when F1 is complete, `pip install --user pandas; python3 analysis/export_results.py runs_cluster results_cluster` there,
   bring `results_cluster/best_ever_by_run.csv` to the repo as `neat-snn/results/best_ever_by_run_xi.csv` (commit from xi or paste),
   analyse the gap at 600/1500/3000/5000 and the fraction of seeds >= 1000 / >= 10000 steps per method; compare with Campaign C
   (cap 1000, max_hidden 64) at g1500.
3. Decide the third environment from E: if `mjidp` (full obs) wins and `mjidp_p` ties, the "hidden state" story needs the
   nuance written in mjidp-port.md; if neither, candidates left are Hopper-P / Walker2d-P (MuJoCo, not ported).
4. Report every result beyond ~1000 gens with the max_hidden value used.

Related: [[hidden-cap]], [[mjidp-port]], [[campaign-d-lunar]], [[pomdp-family]], [[campaign-c-long-runs]], [[campaign-a-npcp-long]].
