#!/usr/bin/env python3
"""Costo del crítico (docs/metodologia-aos.md seccion 23): R2 del progreso que viene, en corridas que el modelo no vio,
según cuántas corridas previas del robot se usan para entrenarlo. Sólo análisis, no lanza corridas.
  ~/neat-venv/bin/python analysis/f2_critico_costo.py"""
import warnings, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
warnings.filterwarnings("ignore")
OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
H = 4
d = pd.read_pickle("results/f2_estado_c2.pkl")
d = d[(d.G == d.G.mode()[0]) & (d.islands == 1) & (d.max_hidden > 100)].copy()
d["lvl"] = 0.5 * (d.probe_gen + d.probe_best)
scale = d[d.k == d.groupby("dir").k.transform("max")].groupby("env").lvl.quantile(0.9)
d["L"] = d.lvl / d.env.map(scale); d["Tb"] = d.train_best / d.env.map(scale); d["Tm"] = d.train_mean / d.train_best.replace(0, np.nan)
d = d.sort_values(["dir", "k"]); gb = d.groupby("dir")
d["trend"] = d.L - gb.L.shift(H); d["grow"] = d.neur / gb.neur.shift(H); d["y"] = gb.L.shift(-H) - d.L
for o in OPS:
    s = gb["p_" + o].shift(-1)
    for j in range(2, H + 1): s = s + gb["p_" + o].shift(-j)
    d["a_" + o] = s / H
t = d.dropna(subset=["y", "a_perturb_w"])
F = ["frac", "L", "trend", "neur", "grow", "conns", "best_neur", "species", "silent", "Tb", "Tm"] + ["a_" + o for o in OPS]
def fit(X, y): return HGB(max_iter=300, learning_rate=0.06, max_leaf_nodes=24, min_samples_leaf=40, l2_regularization=1.0, early_stopping=False, random_state=0).fit(X, y)
def r2(y, p): return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()
print("R2 en corridas no vistas (semillas 711-720 si existen; si no, 20 % al azar), media de 5 submuestras [min, max]")
for e, g in t.groupby("env"):
    if e == "ant": continue
    te = g[g.seed.between(711, 720)]
    runs = np.array(sorted(g[~g.seed.between(711, 720)].dir.unique())); rng = np.random.default_rng(1)
    if te.dir.nunique() < 20:
        pick = rng.choice(runs, len(runs) // 5, replace=False); te = g[g.dir.isin(pick)]; runs = np.setdiff1d(runs, pick)
    print(f"{e}: {len(runs)} corridas para entrenar, {te.dir.nunique()} de prueba")
    for n in (25, 50, 100, 200, 400, len(runs)):
        if n > len(runs): continue
        v = []
        for rep in range(1 if n == len(runs) else 5):
            tr = g[g.dir.isin(rng.choice(runs, n, replace=False))]
            v.append(r2(te.y.values, fit(tr[F].values, tr.y.values).predict(te[F].values)))
        print(f"  {n:4d} corridas: R2 {np.mean(v):.3f} [{min(v):.3f}, {max(v):.3f}]", flush=True)
