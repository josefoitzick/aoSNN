#!/usr/bin/env python3
"""Fase 2, análisis previo (§22): mezclas que recomienda el modelo «estado + mezcla -> progreso» aprendido de corridas ya hechas.
  ~/neat-venv/bin/python analysis/f2_estado_mezclas.py --camino 2
Por robot escribe tres mezclas fijas en data/rates/:
  q_propio_<robot>.txt  modelo entrenado con las corridas de ESE robot (cota de lo que se puede aprender entre corridas por entorno)
  q_ajeno_<robot>.txt   modelo entrenado SIN ese robot, aplicado a los estados de ese robot (¿se traslada lo aprendido?)
  q_comun.txt           modelo con todos los robots, una sola mezcla para todos (¿hay una mezcla mejor que 1/11 en general?)
Las candidatas se sortean dentro del rango de mezclas que los datos cubren (percentiles 2–98 por operador, piso 0.01) y se elige el
promedio del 1 % mejor según el progreso predicho sobre estados reales del robot."""
import argparse, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
warnings.filterwarnings("ignore")
OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
ap = argparse.ArgumentParser(); ap.add_argument("--camino", type=int, default=2); ap.add_argument("--H", type=int, default=4); a = ap.parse_args()
d = pd.read_pickle(f"results/f2_estado_c{a.camino}.pkl"); G = d.G.mode()[0]
d = d[(d.G == G) & (d.islands == 1) & (d.max_hidden > 100)].copy()
d["lvl"] = 0.5 * (d.probe_gen + d.probe_best)
scale = d[d.k == d.groupby("dir").k.transform("max")].groupby("env").lvl.quantile(0.9)
d["L"] = d.lvl / d.env.map(scale); d["Tb"] = d.train_best / d.env.map(scale); d["Tm"] = d.train_mean / d.train_best.replace(0, np.nan)
d = d.sort_values(["dir", "k"]); gb = d.groupby("dir"); H = a.H
d["trend"] = d.L - gb.L.shift(H); d["grow"] = d.neur / gb.neur.shift(H); d["y"] = gb.L.shift(-H) - d.L
for o in OPS:
    s = gb["p_" + o].shift(-1)
    for j in range(2, H + 1): s = s + gb["p_" + o].shift(-j)
    d["a_" + o] = s / H
t = d.dropna(subset=["y", "trend", "a_perturb_w"]).copy()
S = ["frac", "L", "trend", "neur", "grow", "conns", "best_neur", "species", "silent", "Tb", "Tm"]; A = ["a_" + o for o in OPS]
fit = lambda df: HGB(max_iter=300, learning_rate=0.06, max_leaf_nodes=24, min_samples_leaf=40, l2_regularization=1.0, random_state=0).fit(df[S + A].values, df.y.values)
rng = np.random.default_rng(20261129)
lo = np.maximum(0.01, t[A].quantile(0.02).values); hi = t[A].quantile(0.98).values
cand = []
while len(cand) < 20000:                                  # mezclas dentro del rango cubierto por los datos
    m = rng.dirichlet(np.ones(11) * rng.choice([0.5, 1, 2, 4]), 4000)
    m = m[((m >= lo) & (m <= hi)).all(1)]; cand += list(m)
cand = np.array(cand[:20000]); uni = np.full(11, 1 / 11)
print("rango de mezclas cubierto por los datos (%):", " ".join(f"{o[:7]} {100*l:.0f}-{100*h:.0f}" for o, l, h in zip(OPS, lo, hi)))


def recomienda(model, states):
    X = states[S].values; sc = np.zeros(len(cand))
    for i in range(0, len(cand), 500):
        for j, m in enumerate(cand[i:i + 500]):
            Xm = np.hstack([X, np.tile(m, (len(X), 1))]); sc[i + j] = model.predict(Xm).mean()
    Xu = np.hstack([X, np.tile(uni, (len(X), 1))]); base = model.predict(Xu).mean()
    top = np.argsort(-sc)[:200]; m = cand[top].mean(0); m /= m.sum()
    return m, sc[top].mean() - base


robots = [e for e in ("idp", "hopper", "walker") if e in set(t.env)]
allm = fit(t); out = {}
for e in robots:
    st = t[t.env == e].sample(400, random_state=1)
    out[("propio", e)] = recomienda(fit(t[t.env == e]), st)
    out[("ajeno", e)] = recomienda(fit(t[t.env != e]), st)
stc = t[t.env.isin(robots)].groupby("env", group_keys=False).apply(lambda g: g.sample(150, random_state=1))
out[("comun", "todos")] = recomienda(allm, stc)
print("\nmezclas recomendadas (%), y progreso predicho por tramo frente a 1/11 (en % de la escala del robot):")
print(f"  {'':16s} " + " ".join(f"{o[:7]:>7s}" for o in OPS) + "   ganancia")
for (kind, e), (m, gain) in out.items():
    print(f"  {kind:7s} {e:8s} " + " ".join(f"{100*x:7.1f}" for x in m) + f"   {100*gain:+.2f}")
    fn = "data/rates/q_comun.txt" if kind == "comun" else f"data/rates/q_{kind}_{e}.txt"
    open(fn, "w").write(",".join(f"{x:.6f}" for x in m) + "\n")
