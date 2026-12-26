#!/usr/bin/env python3
"""Redes del tamaño que se pida, el gráfico para explicar (docs/metodologia-aos.md, sección 40). Los números que deciden los da tamano.py leer.

  python3 analysis/fig_tamano.py [robot ...]              results/figs_azar100/tamano_pedido.png (o la ruta de SALIDA), con los robots que tengan sus 20 semillas en los nueve brazos
  SALIDA=<archivo> python3 analysis/fig_tamano.py inventado     con datos inventados; pide SALIDA para que nunca caiga en results/

Punto grande: promedio de 20 corridas con su intervalo de 95 % (t de Student). Puntos chicos: cada corrida.
"""
import csv, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.stats import t as T_
from azar100_lectura import SIN_EVOLUCIONAR
ROB = {"idp": ("Doble péndulo", "s", 36), "hopper": ("Hopper", "m", 132), "walker": ("Walker2d", "m", 408)}; INV = "inventado" in sys.argv; SAL = os.environ.get("SALIDA", "" if INV else "results/figs_azar100/tamano_pedido.png")
if not SAL: sys.exit("con datos inventados hay que decir SALIDA=<archivo fuera de results/>")
INK, TXT, BG, GRIS, AZU, VER = "#14213D", "#4A5568", "#F7F6F2", "#8E97A3", "#1F5FA8", "#4F7F6B"
G = lambda r: "n2c2" if r == "walker" else "n4c4"; SER = (("c012", "c025", "c050", "normal"), ("q012", "q025", "q050")); PED = {"012": .12, "025": .25, "050": .5}  # noqa: E731
if INV:
    g = np.random.default_rng(4); M = {"normal": 1, "c050": .97, "c025": .9, "c012": .7, "q050": .85, "q025": .6, "q012": .35, "n4": .5, "n4c4": .6, "n2c2": .8}; H = {"idp": 36, "hopper": 13.3, "walker": 13.3}; REF = H
    D = pd.DataFrame([[r, b, s, max(.3, H[r] * (m + g.normal(0, .17))), PED.get(b[1:], {"n4c4": 4, "n2c2": 2}.get(b, 1))] for r in ROB for b, m in M.items() if b not in ("n4c4", "n2c2") or b == G(r) for s in range(1401, 1421)], columns="robot brazo semilla examen conexiones".split())
else:
    v = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"][0]; D = pd.read_csv("results/tamano.csv"); D = D[D.semilla.between(1401, 1420) & ((D.version == v) | D.brazo.str.startswith("q"))].drop_duplicates(["robot", "brazo", "semilla"])
    if D.empty: v = "mantiene"; D = pd.read_csv("results/tamano.csv"); D = D[D.semilla.between(1401, 1420) & ((D.version == v) | D.brazo.str.startswith("q"))].drop_duplicates(["robot", "brazo", "semilla"])          # el péndulo corre con la segunda versión antes de que el piloto elija
    import glob; P = pd.concat([pd.read_csv(f) for f in glob.glob("results/peores10_*.csv")]).fillna({"mezcla": ""}); REF = {r: P[(P.robot == r) & ((P.brazo == "uniforme") & (P.mezcla != "") if r == "walker" else (P.brazo == "optuna") & (P.mezcla == ""))].examen.mean() for r in ROB}; print("AOS con estado simple:", v)
BR = lambda r: (*SER[0], *SER[1], "n4", G(r)); L = [r for r in ROB if all(D[(D.robot == r) & (D.brazo == b)].semilla.nunique() == 20 for b in BR(r)) and (r in sys.argv[1:] or not set(sys.argv[1:]) & set(ROB))]  # noqa: E731
if not L: sys.exit("ningún robot tiene todavía sus 20 semillas en los nueve brazos")
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
fig, axs = plt.subplots(1, len(L), figsize=(1.2 + 7.6 * len(L), 6.4), squeeze=False); j = np.random.default_rng(0)
for ax, r in zip(axs[0], L):
    nom, u, c0 = ROB[r]; d = D[D.robot == r]; X = {b: d[d.brazo == b].examen.to_numpy() for b in BR(r)}; m = {b: v.mean() for b, v in X.items()}; e = {b: T_.ppf(.975, len(v) - 1) * v.std(ddof=1) / len(v) ** .5 for b, v in X.items()}; pos = {**dict(zip(SER[0], range(4))), **dict(zip(SER[1], range(3))), "n4": 4.6, G(r): 6.1}
    tope = 50 if r == "idp" else 1.12 * max(max(v.max() for v in X.values()), REF[r])
    for S, col, dx in ((SER[0] + ("n4", G(r)), AZU, .07), (SER[1], GRIS, -.07)):
        q = [b for b in S if b in SER[0] + SER[1]]; ax.plot([pos[b] + dx for b in q], [m[b] for b in q], color=col, lw=2, zorder=3)
        for b in S:
            x = pos[b] + dx; ax.scatter(x + j.uniform(-.05, .05, 20), X[b], s=16, color=col, alpha=.28, lw=0, zorder=2); ax.plot([x, x], [m[b] - e[b], m[b] + e[b]], color=col, lw=4.5, alpha=.5, solid_capstyle="round", zorder=3); ax.scatter([x], [m[b]], s=110, color=col, edgecolor=BG, lw=1.6, zorder=4)
            ax.text(x + (.12 if col == AZU else -.12), m[b] + (.018 if col == AZU else -.018) * tope, f"{m[b]:.1f}", ha="left" if col == AZU else "right", va="bottom" if col == AZU else "top", color=INK, fontsize=13, fontweight="bold" if col == AZU else "normal", zorder=5, bbox=dict(fc=BG, ec="none", pad=.4, alpha=.8))
    ax.set_ylim(0, tope); ax.set_xlim(-.6, 6.6)
    ax.axhline(REF[r], color=VER, lw=2, ls=(0, (5, 3)), zorder=1); ax.text(6.6, REF[r] + .012 * tope, f"mejor mezcla conocida: {REF[r]:.1f} {u}", color=VER, ha="right", va="bottom", fontsize=12.5); ax.axhline(SIN_EVOLUCIONAR[r], color=TXT, lw=1.6, ls=(0, (5, 3)), zorder=1); ax.text(6.6, SIN_EVOLUCIONAR[r] + .012 * tope, f"sin evolucionar: {SIN_EVOLUCIONAR[r]:.1f} {u}", ha="right", va="bottom", fontsize=12.5)
    con = lambda b: f"{d[d.brazo == b].conexiones.median() * c0:.0f}"  # noqa: E731
    ax.set_xticks([0, 1, 2, 3, 4.6, 6.1], [con("c012"), con("c025"), con("c050"), con("normal") + "\n(la inicial)", con("n4") + "\ny 4 veces\nlas neuronas", con(G(r)) + f"\n({'el doble' if r == 'walker' else '4 veces'}\nde todo)"]); ax.tick_params(length=0); ax.grid(axis="y", color="#E3E3DE", lw=.8); ax.set_axisbelow(True)
    ax.set_title(nom, loc="left", fontsize=17, color=INK, fontweight="bold", pad=12); ax.set_xlabel("conexiones de la red", labelpad=8); ax.set_ylabel("segundos en pie (de 50)" if r == "idp" else "metros recorridos")
h = [plt.Line2D([], [], color=c, lw=2, marker="o", ms=10, mec=BG) for c in (AZU, GRIS)]; fig.tight_layout(rect=(0, 0, 1, .92 if len(L) > 1 else .87), w_pad=3); fig.legend(h, ["AOS con estado simple: mantiene el tamaño pedido y elige qué conexiones quedan", "Red sorteada de ese tamaño, sin tocar su estructura"], loc="upper left", bbox_to_anchor=(.01, .995), ncol=2 if len(L) > 1 else 1, frameon=False, fontsize=13.5, labelcolor=INK)
if INV: fig.text(.5, .5, "DATOS INVENTADOS", fontsize=46, color="#C4501A", alpha=.25, rotation=18, ha="center", va="center", fontweight="bold")
os.makedirs(os.path.dirname(os.path.abspath(SAL)), exist_ok=True); fig.savefig(SAL, dpi=130); print(SAL)
