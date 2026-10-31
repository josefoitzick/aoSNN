"""Resumen del sondeo de entornos: por candidato, static vs mw_rank_lin.
Uso: python analysis/screen_analysis.py runs/screen"""
import sys, glob, os
import pandas as pd, numpy as np
from scipy.stats import mannwhitneyu

base = sys.argv[1]
rows = []
for cand in sorted(os.listdir(base)):
    if cand == "plots": continue
    data = {}
    for sel in ("static", "mw_rank_lin"):
        curves = []
        for d in sorted(glob.glob(f"{base}/{cand}/{sel}/s*")):
            f = f"{d}/gen.csv"
            if os.path.exists(f):
                g = pd.read_csv(f)
                if len(g) > 1: curves.append(g.set_index("gen").best_ever)
        if curves: data[sel] = pd.concat(curves, axis=1)
    if "static" not in data: continue
    st = data["static"]; fin_s = st.iloc[-1].values
    gmax = st.index[-1]
    row = dict(cand=cand, n=len(fin_s), gens=gmax,
               static_g50=round(st.loc[min(50, gmax)].mean(), 1),
               static_g150=round(st.loc[min(150, gmax)].mean(), 1),
               static_fin=round(fin_s.mean(), 1), static_sd=round(fin_s.std(), 1))
    if "mw_rank_lin" in data and data["mw_rank_lin"].shape[1] >= 3:
        aos = data["mw_rank_lin"]; fin_a = aos.iloc[-1].values
        n = min(len(fin_a), len(fin_s))
        p = mannwhitneyu(fin_a, fin_s, alternative="two-sided").pvalue
        a12 = np.mean([[(x > y) + 0.5 * (x == y) for y in fin_s] for x in fin_a])
        row.update(aos_n=len(fin_a), aos_fin=round(fin_a.mean(), 1), aos_sd=round(fin_a.std(), 1),
                   p=round(p, 3), A12=round(a12, 2),
                   aos_g150=round(aos.loc[min(150, gmax)].mean(), 1))
    rows.append(row)
df = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(df.to_string(index=False))
