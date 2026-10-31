---
name: exp4-contextual-aos
description: "Experiment 4 RESULT (2026-10-30): state-based AOS mwctx (contextual MW, parent-rank buckets) learned the expected policy (perturb_w cut for elite parents) but did NOT beat stateless mw_rank_lin on any env; on dpole_nv it is much worse (240 vs 311 steps). Design, numbers, hypotheses for why, next options"
metadata:
  type: project
---

Design (neat-snn): `ContextualSelector` (`--selector mwctx --ctx 0.5,0.9`) = one independent MWSelector per context, context = parent fitness-rank bucket (<p50 / p50-p90 / top 10 %), each starting at the static prior; ctx stored in Genome, logged as last column of lineage.csv, per-run ctx_probs.csv (gen,ctx,op_id,op_name,prob). Binary build/neat_snn_ctx; script scripts_exp4.sh; runs in runs/exp4/<env>/mwctx3_rank_lin (and mwctx2 = --ctx 0.9 on dpole_nv), 40 seeds each, 600 gens, pop 150.

Results (paired seeds, best_ever at gen 600, analysis script scratchpad exp4_analysis.py):
- dpole_nv: static 197 / mw_rank_lin 311 / mwctx3 240 / mwctx2 223 steps. mwctx3 vs static p=0.24 A12 0.55 (23/40); mwctx3 vs mw p=0.98 A12 0.37. mwctx2 vs static p=0.024 A12 0.63 but far below mw. Heavy tail shrinks: top-5 mean 735 (mw) vs 562 (mwctx3) vs 404 (mwctx2).
- popgym_rp4: static -0.100 / mw -0.068 / mwctx3 -0.072. mwctx3 vs static p=0.012 A12 0.65; vs mw tie (A12 0.47).
- popgym_npcp (baselines still partial, 23 static / 10 mw seeds): mwctx3 169 vs static 162 (A12 0.64, +7 steps); vs mw tie/worse (A12 0.39, n=10).
- Learned policy (mean prob gens 300-600, dpole_nv): perturb_w 0.17 (<p50) -> 0.13 -> 0.09 (top 10 %); add_conn 0.17 -> 0.19 -> 0.22. Same direction in npcp (0.13 -> 0.08). In rp4 contexts are indistinguishable (all ~0.08). So the selector DID learn the diagnostic's signal, yet it does not translate into better best_ever.
- All MW variants flatten perturb_w from 0.5 to ~0.1-0.2 and raise add_conn/reassign_w to ~0.2.

Hypotheses for the failure: (1) data split 3 ways -> each MW sees 1/3 the evidence, slower/noisier temporal tracking, and Exp 3b showed the stateless gain IS temporal adaptation; (2) top-10 % context has ~25 children/gen; (3) rank credit is computed population-wide, so a per-context MW gets a biased reward scale (elite parents' children rarely improve -> all ops look bad in that context); (4) the per-individual signal may already be captured implicitly by population dynamics (elite children that fail just die).

**Why:** Needed to know whether state-based AOS is the missing piece for the 3-environment story. Answer so far: not in this form.
**How to apply:** Do not present mwctx as a win. Options if the user wants to keep the state-based line: hierarchical/shared MW (global weights + small per-context offset), per-context rank credit, 2 buckets with window 600, or Q-learning over (parent bucket, phase) — but any of these must beat mw_rank_lin, not static. Triad still = dpole_nv (large) + popgym_rp4 and popgym_npcp (small, consistent) unless a new mechanism appears. Related: [[screening-round3]], [[feedback-effect-size-bar]], [[exp3-findings]].
