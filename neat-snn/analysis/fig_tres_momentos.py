#!/usr/bin/env python3
"""Los tres momentos en que se puede poner un AOS, en el doble péndulo (docs/metodologia-aos.md, secciones 59.2, 59.3 y 63): desde el inicio, a mitad de corrida con la red dañada y al final de una corrida normal con la red llena.
  python3 analysis/fig_tres_momentos.py     lee results/peores10_mullo.csv, results/rescate59.csv y results/siempre.csv -> results/figs_azar100/tres_momentos.png
Barra = promedio en segundos en pie; raya fina = intervalo t de 95 % (la unidad es la mezcla en los dos primeros y la corrida en el tercero). Línea de puntos = mezcla de Optuna, corrida entera."""
import os, sys; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, pandas as pd
from scipy.stats import t as TS
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patheffects import withStroke
INK, TXT, BG, ORA, AZU, GRI = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#2A5FA5", "#A3ABB5"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "xtick.color": TXT, "ytick.color": INK, "text.color": TXT, "axes.edgecolor": "#C9CDD3", "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "axes.facecolor": BG, "figure.facecolor": BG})
BR = [("q", "AOS con estado\n(Q-learning)", AZU), ("ap", "AOS sin estado\n(AP)", ORA), ("parejo", "repartir\nparejo", GRI), ("seguir", "seguir igual", GRI), ("reparar", "mezcla fija\nescrita a mano", GRI)]
P = pd.read_csv("results/peores10_mullo.csv"); P = P[(P.robot == "idp")]; OPT = P[P.brazo == "optuna"].examen.mean(); P = P[P.brazo.isin(["fija", "uniforme", "ap", "rlrq", "reparar"])]; P = P[(P.semilla - 1001) % 15 < 5]; P["brazo"] = P.brazo.replace({"fija": "seguir", "uniforme": "parejo", "rlrq": "q"})
R = pd.read_csv("results/rescate59.csv"); S = pd.read_csv("results/siempre.csv"); S = S.groupby(["poblacion", "brazo"], as_index=False).mean(numeric_only=True)     # con dos semillas, el promedio de cada población
def res(D, u):
    F = {}
    for b, *_ in BR:
        x = D[D.brazo == b]
        if not len(x): continue
        y = x.groupby(u).examen.mean() if u else x.examen; F[b] = (y.mean(), y.std(ddof=1) / len(y) ** .5 * TS.ppf(.975, len(y) - 1), len(x))
    return F
A = [("Desde el inicio", "10 peores mezclas", res(P, "mezcla")), ("A mitad de corrida", "la red ya está dañada", res(R, "mezcla")), ("Al final de una normal", "la red se llenó de neuronas", res(S, None))]
for (t, _, F), n in zip(A, (50, 120, 40)): assert all(v[2] == n for v in F.values()), (t, {b: v[2] for b, v in F.items()})
fig, X = plt.subplots(1, 3, figsize=(12.6, 5.6), sharey=True); fig.subplots_adjust(left=.145, right=.985, top=.70, bottom=.118, wspace=.07)
for a, (t, s, F) in zip(X, A):
    a.plot([OPT, OPT], [-.6, len(BR) - .45], color=INK, lw=1.1, ls=(0, (2, 3)), zorder=1)
    for k, (b, nom, c) in enumerate(reversed(BR)):
        if b not in F: a.text(1, k, "corriendo", va="center", fontsize=12.5, color=TXT, style="italic"); continue
        m, e, _ = F[b]; a.barh(k, m, height=.56, color=c, zorder=2); a.plot([max(m - e, 0), m + e], [k, k], color=INK, lw=1.3, zorder=3); a.text(m + e + 1.1, k, f"{m:.1f}", va="center", fontsize=15, fontweight="bold" if c != GRI else "normal", color=INK, zorder=4, path_effects=[withStroke(linewidth=4, foreground=BG)])
    a.set_xlim(0, 50); a.set_ylim(-.6, len(BR) - .3); a.set_xticks(range(0, 50, 10)); a.tick_params(length=0); a.grid(axis="x", color="#E3E3DE", lw=.8); a.set_axisbelow(True)
    a.text(0, 1.165, t, transform=a.transAxes, fontsize=16, fontweight="bold", color=INK); a.text(0, 1.09, s, transform=a.transAxes, fontsize=13)
X[0].set_yticks(range(len(BR)), [n for _, n, _ in reversed(BR)]); X[1].set_xlabel("segundos en pie (el episodio dura 50)", color=TXT, labelpad=8)
for l, (_, _, c) in zip(X[0].get_yticklabels(), reversed(BR)): l.set_color(c if c != GRI else TXT); l.set_fontweight("bold" if c != GRI else "normal"); l.set_linespacing(1.05)
for a in X: a.annotate("Optuna", (OPT, len(BR) - .45), xytext=(0, 1), textcoords="offset points", ha="center", va="bottom", fontsize=12, color=TXT)
fig.text(.012, .93, "El AOS sin estado sirve si está desde el comienzo; el AOS con estado, también después", fontsize=18.5, fontweight="bold", color=INK)
fig.savefig("results/figs_azar100/tres_momentos.png", dpi=110)
for t, _, F in A: print(t, {b: f"{m:.1f} ± {e:.1f}" for b, (m, e, _) in F.items()})
