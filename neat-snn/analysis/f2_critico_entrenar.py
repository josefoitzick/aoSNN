#!/usr/bin/env python3
"""Fase 2, §23: entrena el crítico «estado + mezcla -> progreso» de cada robot con corridas ya hechas de ESE robot y lo exporta para
el binario (--critic). No usa las semillas reservadas para la prueba (--holdout, por defecto 711–720).
  ~/neat-venv/bin/python analysis/f2_critico_entrenar.py --camino 2
Entrada: results/f2_estado_c<camino>.pkl (analysis/f2_estado_extraer.py). Salida: data/critic/<robot>_c<camino>.txt (árboles, escala,
mezclas candidatas dentro del rango cubierto por los datos) y results/f2_critico_<robot>_c<camino>.pkl (modelo de sklearn, para
comprobar que el binario predice igual: analysis/f2_critico_verificar.py)."""
import argparse, pickle, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.model_selection import GroupKFold
warnings.filterwarnings("ignore")
OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
S = ["frac", "L", "trend", "neur", "grow", "conns", "best_neur", "species", "silent", "Tb", "Tm"]; A = ["a_" + o for o in OPS]
ap = argparse.ArgumentParser(); ap.add_argument("--camino", type=int, default=2); ap.add_argument("--H", type=int, default=4)
ap.add_argument("--holdout", default="711-720"); ap.add_argument("--ncand", type=int, default=4000); ap.add_argument("--top", type=int, default=40)
ap.add_argument("--robots", default="idp,hopper,walker")
ap.add_argument("--estado", default="", help="variables de estado que el modelo puede usar (por defecto las 11); las demas se anulan al entrenar")
ap.add_argument("--tag", default="", help="sufijo de los archivos de salida, p. ej. _s4"); a = ap.parse_args()
USA = a.estado.split(",") if a.estado else S; assert all(u in S for u in USA) and (a.tag or USA == S)
h0, h1 = map(int, a.holdout.split("-")); H = a.H
d = pd.read_pickle(f"results/f2_estado_c{a.camino}.pkl"); G = d.G.mode()[0]
d = d[(d.G == G) & (d.islands == 1) & (d.max_hidden > 100) & ~d.seed.between(h0, h1)].copy()
d["lvl"] = 0.5 * (d.probe_gen + d.probe_best)
rng = np.random.default_rng(20261130)
for e in a.robots.split(","):
    g = d[d.env == e].sort_values(["dir", "k"]).copy(); gb = g.groupby("dir")
    scale = float(g[g.k == gb.k.transform("max")].lvl.quantile(0.9))
    g["L"] = g.lvl / scale; g["Tb"] = g.train_best / scale; g["Tm"] = g.train_mean / g.train_best.replace(0, np.nan)
    g["trend"] = g.L - gb.L.shift(H); g["grow"] = g.neur / gb.neur.shift(H); g["y"] = gb.L.shift(-H) - g.L
    for o in OPS:
        s = gb["p_" + o].shift(-1)
        for j in range(2, H + 1): s = s + gb["p_" + o].shift(-j)
        g["a_" + o] = s / H
    t = g.dropna(subset=["y", "a_perturb_w"])                  # trend y grow pueden faltar al inicio: el modelo acepta faltantes
    mk = lambda: HGB(max_iter=300, learning_rate=0.06, max_leaf_nodes=24, min_samples_leaf=40, l2_regularization=1.0, early_stopping=False, random_state=0)
    X = t[S + A].values.copy(); y = t.y.values; p = np.zeros(len(t))
    for j, v in enumerate(S):
        if v not in USA: X[:, j] = 0.0                         # columna constante: ningun arbol la usa; el binario no cambia
    for tr, te in GroupKFold(5).split(X, y, t.dir): p[te] = mk().fit(X[tr], y[tr]).predict(X[te])
    r2 = 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    m = mk().fit(X, y)
    lo = np.maximum(0.01, t[A].quantile(0.02).values); hi = t[A].quantile(0.98).values
    cand = []
    while len(cand) < a.ncand:
        c = rng.dirichlet(np.ones(11) * rng.choice([0.5, 1, 2, 4]), 4000); cand += list(c[((c >= lo) & (c <= hi)).all(1)])
    cand = np.array(cand[:a.ncand])
    out = f"data/critic/{e}_c{a.camino}{a.tag}.txt"
    with open(out, "w") as f:
        f.write(f"critico 1\nscale {scale!r}\nH {H}\nkmax {int(t.k.max())}\ntop {a.top}\ntrees {len(m._predictors)} {float(np.ravel(m._baseline_prediction)[0])!r}\n")
        for pr in m._predictors:
            nd = pr[0].nodes; f.write(f"{len(nd)}\n")
            for n in nd:
                f.write(f"{int(n['is_leaf'])} {int(n['feature_idx'])} {float(n['num_threshold'])!r} {int(n['missing_go_to_left'])} {int(n['left'])} {int(n['right'])} {float(n['value'])!r}\n")
        f.write(f"cands {len(cand)} 11\n")
        for c in cand: f.write(" ".join(repr(float(x)) for x in c) + "\n")
    pickle.dump(dict(model=m, S=S, A=A, scale=scale, lo=lo, hi=hi), open(f"results/f2_critico_{e}_c{a.camino}{a.tag}.pkl", "wb"))
    print(f"{e}: {t.dir.nunique()} corridas, {len(t)} transiciones, {t.arm.nunique()} brazos; escala {scale:.1f}; R² validación cruzada por corrida {r2:.3f}; "
          f"puntos de decisión 0–{int(t.k.max())}; {len(m._predictors)} árboles -> {out}")
    print("   rango de mezclas candidatas (%): " + " ".join(f"{o[:7]} {100*l:.0f}-{100*h:.0f}" for o, l, h in zip(OPS, lo, hi)))
