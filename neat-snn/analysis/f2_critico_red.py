#!/usr/bin/env python3
"""Crítico (docs/metodologia-aos.md seccion 23): ¿una red neuronal predice el progreso que viene mejor que los árboles?
Misma tabla, mismas variables; se entrena sin las semillas 711-720 y se mide R2 en ellas. Sólo análisis.
  ~/neat-venv/bin/python analysis/f2_critico_red.py"""
import warnings, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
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
S = ["frac", "L", "trend", "neur", "grow", "conns", "best_neur", "species", "silent", "Tb", "Tm"]; F = S + ["a_" + o for o in OPS]
def r2(y, p): return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()
def prep(X, med):            # la red no acepta datos faltantes: mediana + indicador de faltante; colas largas con log
    X = X.copy(); miss = np.isnan(X[:, [2, 4, 10]]).astype(float)
    for j in (3, 4, 5, 6): X[:, j] = np.log(np.clip(X[:, j], 1e-3, None))
    i = np.where(np.isnan(X)); X[i] = np.take(med, i[1]); return np.hstack([X, miss])
print("R2 del progreso que viene en las semillas 711-720 (no vistas al entrenar)")
print(f"{'robot':7s} {'árboles':>8s} {'red 64-64':>10s} {'red 128-128-64':>15s} {'red 32':>7s}   (cada red = promedio de 5 redes con distinta semilla)")
for e, g in t.groupby("env"):
    if e == "ant": continue
    te = g[g.seed.between(711, 720)]; tr = g[~g.seed.between(711, 720)]
    pt = HGB(max_iter=300, learning_rate=0.06, max_leaf_nodes=24, min_samples_leaf=40, l2_regularization=1.0, early_stopping=False, random_state=0).fit(tr[F].values, tr.y.values).predict(te[F].values)
    Xtr = tr[F].values.astype(float); Xte = te[F].values.astype(float)
    for j in (3, 4, 5, 6): pass
    med = np.nanmedian(np.where(np.isin(np.arange(Xtr.shape[1]), (3, 4, 5, 6)), np.log(np.clip(Xtr, 1e-3, None)), Xtr), axis=0)
    A = prep(Xtr, med); B = prep(Xte, med); sc = StandardScaler().fit(A); A = sc.transform(A); B = np.clip(sc.transform(B), -6, 6)
    ym, ys = tr.y.mean(), tr.y.std(); out = []
    for hid in ((64, 64), (128, 128, 64), (32,)):
        p = np.mean([MLPRegressor(hidden_layer_sizes=hid, alpha=1e-2, learning_rate_init=1e-3, max_iter=400, early_stopping=True, validation_fraction=0.15, n_iter_no_change=25, random_state=s)
                     .fit(A, (tr.y.values - ym) / ys).predict(B) for s in range(5)], axis=0) * ys + ym
        out.append(r2(te.y.values, p))
    print(f"{e:7s} {r2(te.y.values, pt):8.3f} {out[0]:10.3f} {out[1]:15.3f} {out[2]:7.3f}   entrenamiento {tr.dir.nunique()} corridas / {len(tr)} filas, prueba {te.dir.nunique()} corridas", flush=True)
