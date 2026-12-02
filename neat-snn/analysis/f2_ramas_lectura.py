#!/usr/bin/env python3
"""Seccion 25 de docs/metodologia-aos.md: examen de cada continuación / examen del control (misma mezcla), pareado por semilla.
  ~/neat-venv/bin/python analysis/f2_ramas_lectura.py [--top 8]"""
import argparse, glob, os, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--top", type=int, default=6); a = ap.parse_args()
ROB = [("idp", "mjidp", 187.0, "s"), ("hopper", "mjhopper_h0", 125.0, "m"), ("walker", "mjwalker_h0", 125.0, "m")]
rng = np.random.default_rng(0)
def exam(d):
    try:
        if not os.path.exists(d + "/best_genome.txt"): return np.nan
        for l in open(d + "/generalization.txt"):
            if l.startswith("test_mean="): return float(l.split("=")[1])
    except OSError: pass
    return np.nan
for r, e, u, un in ROB:
    b = f"runs_cluster/F2R_{r}/{e}"
    for pt in ("p25", "p50"):
        arms = sorted(os.path.basename(x)[len(pt) + 2:] for x in glob.glob(f"{b}/{pt}__*"))
        if not arms: continue
        X = {m: {s: exam(f"{b}/{pt}__{m}/s{s}") for s in range(711, 721)} for m in arms}
        C = X.get("igual", {}); rows = []; done = sum(not np.isnan(v) for m in arms for v in X[m].values())
        for m in arms:
            if m == "igual": continue
            k = [s for s in C if not np.isnan(C[s]) and not np.isnan(X[m][s])]
            if len(k) < 4: continue
            x = np.array([X[m][s] for s in k]); c = np.array([C[s] for s in k]); i = rng.integers(0, len(k), (4000, len(k)))
            bs = x[i].mean(1) / c[i].mean(1); rows.append((x.mean() / c.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), len(k), m, x.mean() / u))
        cv = [v for v in C.values() if not np.isnan(v)]
        print(f"\n{r} {pt}: {done} de {10 * len(arms)} terminadas; control {np.mean(cv) / u if cv else float('nan'):.1f} {un} (n {len(cv)})")
        if not rows: continue
        rows.sort(reverse=True); q = np.array([x[0] for x in rows])
        print(f"  {len(rows)} alternativas: mediana ×{np.median(q):.2f}, mejor ×{q.max():.2f}, peor ×{q.min():.2f}; con IC entero sobre 1: {sum(x[1] > 1 for x in rows)}; con IC entero bajo 1: {sum(x[2] < 1 for x in rows)}")
        for x in rows[:a.top]: print(f"    {x[4]:18s} {x[5]:5.1f} {un}  ×{x[0]:.2f} [{x[1]:.2f}, {x[2]:.2f}] n{x[3]}")
        print("    ...")
        for x in rows[-3:]: print(f"    {x[4]:18s} {x[5]:5.1f} {un}  ×{x[0]:.2f} [{x[1]:.2f}, {x[2]:.2f}] n{x[3]}")
