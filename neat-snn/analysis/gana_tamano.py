#!/usr/bin/env python3
"""¿Dónde gana un AOS? Donde le arregla el tamaño a la red (docs/notes/autoresearch-aos.md, punto 26 de «Por qué tiene sentido mirar el tamaño de la red»). Exploratorio: corridas viejas de la tabla de la tesis, recursos
limitados (20 redes, 7500 generaciones), ya leídas antes. Datos: results/gana_tamano/corridas_{mullo,xi}.csv (los saca results/gana_tamano/exporta.py en cada máquina).

Cada punto es una partida (uniforme, Optuna o aleatoria 1 a 5) con un AOS encima. Hacia arriba: cuánto ganó sobre la misma mezcla fija, en segundos o metros. Hacia la derecha: cuánto debería ganar si sólo contara el tamaño de la red
a media corrida, con la recta que ya estaba congelada para las 100 mezclas (analysis/azar100_tamano.py).

  python3 analysis/gana_tamano.py     tabla, números y results/figs_azar100/gana_tamano.png
"""
import os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OPT = {"idp": 36.8, "hopper": 13.3, "walker": 13.3}; UNI = {"idp": "s", "hopper": "m", "walker": "m"}; NOM = {"idp": "Péndulo doble", "hopper": "Hopper", "walker": "Walker2d"}
RECTA = {"idp": (.86, -.498, .289, -.250), "hopper": (.94, -.104, -.133, -.080), "walker": (.79, -.060, -.233, -.076)}                                    # base, neuronas de más, conexiones de más, conexiones de menos (por duplicación)
d = pd.concat([pd.read_csv(f"results/gana_tamano/corridas_{m}.csv").assign(maq=m) for m in ("mullo", "xi")])
def dice(r, n, c): a = RECTA[r]; n, c = np.log2(n), np.log2(np.maximum(c, 1e-3)); return a[0] + a[1] * np.clip(n, 0, None) + a[2] * np.clip(c, 0, None) + a[3] * np.clip(-c, 0, None)
d["dice"] = np.concatenate([dice(r, g.n_med, g.c_med) for r, g in d.groupby("robot", sort=False)]) if d.robot.is_monotonic_increasing else [dice(r, n, c) for r, n, c in zip(d.robot, d.n_med, d.c_med)]
G = d.groupby(["robot", "maq", "grupo", "brazo"]).agg(k=("examen", "size"), examen=("examen", "mean"), dice=("dice", "mean"), n=("n_med", "median"), c=("c_med", "median")); G = G[G.k >= 5]
def saca(r, m, *op): return next((G.loc[(r, m, g, b)] for g, b in op if (r, m, g, b) in G.index), None)
REF = {"uniforme": "ref_uniforme", "Optuna": "ref_optuna20"}; T = []
for r in OPT:
    for p, k in [("uniforme", "uni"), ("Optuna", "opt")] + [(f"aleatoria {i}", f"a{i}") for i in range(1, 6)]:
        i = k[1:]; fx = saca(r, "xi", ("F1N", k + "__fija"), ("C3P20", f"alea{i}__fija"), ("F1P20", REF.get(p, ""))); fm = saca(r, "mullo", ("F2P20", "fija_" + k), ("F1P20", REF.get(p, "")))
        for met, f, a in (("AOS sin estado (AP)", fx, saca(r, "xi", ("F1N", k + "__ap"))), ("AOS sin estado (variante MW)", fx, saca(r, "xi", ("C3P20", f"alea{i}__aos"))), ("AOS con estado (árboles)", fm, saca(r, "mullo", ("F2P20", "crit4_" + k))), ("AOS sin estado (variante MW)", fm, saca(r, "mullo", ("F2P20", "mw_" + k)))):
            if f is not None and a is not None: T.append([r, p, met, "xi" if f is fx else "mullo", f.examen, a.examen, a.examen - f.examen, (a.dice - f.dice) * OPT[r], f.n, f.c, a.n, a.c])
T = pd.DataFrame(T, columns="robot partida metodo maquina fija aos gana dice n_fija c_fija n_aos c_aos".split()); T.round(3).to_csv("results/gana_tamano/celdas.csv", index=False)
print(T.round(2).to_string(index=False)); o = T.robot.map(OPT); x, y = T.dice / o, T.gana / o; rng = np.random.default_rng(1)
cor = lambda a, b: np.corrcoef(a, b)[0, 1]                                                         # noqa: E731
def ic(t, a, b): L = [np.flatnonzero((t.robot == r) & (t.partida == p)) for r, p in {(r, p) for r, p in zip(t.robot, t.partida)}]; a, b = np.asarray(a), np.asarray(b); k = [cor(a[j], b[j]) for j in (np.concatenate([L[i] for i in rng.integers(0, len(L), len(L))]) for _ in range(4000))]; return np.percentile(k, [2.5, 97.5])
print(f"\nLo que gana sobre su mezcla fija contra lo que dice el tamaño: {len(T)} celdas, correlación {cor(x, y):+.2f} [{', '.join(f'{v:.2f}' for v in ic(T, x, y))}] (remuestrea las partidas)")
for k in ("metodo", "robot"):
    for q, t in T.groupby(k): print(f"  {q:30s} {len(t):3d} celdas  {cor(x[t.index], y[t.index]):+.2f}")
b = x > .10; print(f"Si le arregla el tamaño (más de 0.10 de Optuna): gana en {(y[b] > 0).sum()} de {b.sum()} celdas, {y[b].mean():+.2f} de Optuna en promedio. Si no: gana en {(y[~b] > 0).sum()} de {(~b).sum()}, {y[~b].mean():+.2f}")
P = []
for (r, p, m), t in T.groupby(["robot", "partida", "maquina"]):
    t = t.set_index("metodo"); w = "AOS sin estado (variante MW)"
    if w in t.index:
        for a in t.index.difference([w]): P.append([r, p, (t.dice[a] - t.dice[w]) / OPT[r], (t.aos[a] - t.aos[w]) / OPT[r]])
P = pd.DataFrame(P, columns="robot partida dice gana".split()); g = P.dice.abs() > .10
print(f"Dos AOS desde la misma partida y en la misma máquina: {len(P)} pares, correlación {cor(P.dice, P.gana):+.2f} [{', '.join(f'{v:.2f}' for v in ic(P, P.dice, P.gana))}]; cuando uno le arregla más el tamaño (más de 0.10), gana ése en {(np.sign(P.dice[g]) == np.sign(P.gana[g])).sum()} de {g.sum()}")
INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; COL = {"AOS sin estado (AP)": "#1F5FA8", "AOS sin estado (variante MW)": "#7FA6CF", "AOS con estado (árboles)": "#D9661F"}; MAR = {"AOS sin estado (AP)": "o", "AOS sin estado (variante MW)": "s", "AOS con estado (árboles)": "D"}
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False, "text.color": TXT})
fig, ax = plt.subplots(1, 3, figsize=(16, 6))
for x, r in zip(ax, OPT):
    t = T[T.robot == r]; lo = min(t.dice.min(), t.gana.min()); hi = max(t.dice.max(), t.gana.max()); e = .08 * (hi - lo); lo -= e; hi += e; x.plot([lo, hi], [lo, hi], color=TXT, lw=1.2, ls=(0, (4, 4)), alpha=.55, zorder=1); x.axhline(0, color=INK, lw=1, alpha=.35, zorder=0); x.axvline(0, color=INK, lw=1, alpha=.35, zorder=0)
    for q, c in COL.items(): s = t[t.metodo == q]; x.scatter(s.dice, s.gana, s=92, color=c, marker=MAR[q], edgecolors=BG, linewidths=1.6, zorder=3, label=q)
    x.set_xlim(lo, hi); x.set_ylim(lo, hi); x.set_aspect("equal"); x.grid(True, color="#E3E3DE", lw=.8); x.set_axisbelow(True); x.tick_params(length=0); x.set_title(NOM[r], loc="left", color=INK, fontweight="bold", fontsize=17)
    x.set_xlabel(f"lo que debería ganar por el tamaño de su red ({UNI[r]})"); x.xaxis.set_major_locator(plt.MaxNLocator(5)); x.yaxis.set_major_locator(plt.MaxNLocator(5))
    x.set_ylabel("lo que ganó sobre la mezcla fija (s)" if r == "idp" else "lo que ganó (m)")
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=14, handletextpad=.3, columnspacing=2.4); fig.tight_layout(rect=(0, .07, 1, 1)); fig.savefig("results/figs_azar100/gana_tamano.png", dpi=125); print("results/figs_azar100/gana_tamano.png")
