#!/usr/bin/env python3
"""Cuánto aguanta y cuánto cuesta correr la red que entrega cada forma de seguir (docs/metodologia-aos.md, sección 63.1, «Lo que cuesta correr cada red»). Descriptivo, sin regla previa.
  python3 analysis/fig_costo.py     lee results/siempre.csv (examen) y results/costo_red/siempre.csv (scripts_costo_red.sh siempre) -> results/figs_azar100/costo.png
Punto = una forma de seguir: promedio del examen de sus 40 corridas y mediana de las operaciones de sinapsis por segundo de sus 40 redes. Barras: 95 % (t para el examen, remuestreo para la mediana)."""
import os, sys, re; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from scipy.stats import t as TS
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patheffects import withStroke
INK, TXT, BG, ORA, AZU, GRI = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#2A5FA5", "#8A93A0"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "axes.edgecolor": "#C9CDD3", "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
# brazo, nombre, color, corrimiento del rótulo (puntos), alineación
BR = [("q", "AOS con estado\n(Q-learning)", AZU, (-14, -38), "right"), ("gemelo", "el mismo, sin\nmirar la red", GRI, (-14, -38), "right"), ("fija", "mezcla fija que\nborra lo mismo", GRI, (-14, 2), "right"), ("reparar", "mezcla fija\nescrita a mano", GRI, (14, 8), "left"), ("ap", "AOS sin estado", ORA, (-14, -26), "right"), ("parejo", "repartir parejo", GRI, (14, 8), "left"), ("seguir", "seguir con las\ntasas de NEAT", GRI, (-14, -38), "right")]
E = pd.read_csv("results/siempre.csv"); E = E[E.vuelta == 1]
C = pd.read_csv("results/costo_red/siempre.csv"); m = C.carpeta.str.extract(r"/p(\d+)__(\w+)_s(\d+)$"); C = C[m[0].notna()]; m = m[m[0].notna()]; C["poblacion"], C["brazo"], C["semilla"] = m[0].astype(int), m[1], m[2].astype(int)
D = E.merge(C[["poblacion", "brazo", "semilla", "eventos_por_s"]], on=["poblacion", "brazo", "semilla"], how="inner")
fig, a = plt.subplots(figsize=(9.2, 6.3)); fig.subplots_adjust(left=.085, right=.97, top=.8, bottom=.125); g = np.random.default_rng(1); F = []
for b, nom, col, off, ha in BR:
    d = D[D.brazo == b]; assert len(d) == 40, (b, len(d))
    y = d.examen; my = y.mean(); ey = y.std(ddof=1) / 40 ** .5 * TS.ppf(.975, 39); x = d.eventos_por_s.to_numpy(); mx = np.median(x); lo, hi = np.percentile([np.median(g.choice(x, 40)) for _ in range(4000)], [2.5, 97.5])
    a.plot([mx, mx], [my - ey, my + ey], color=col, lw=2.6, alpha=.45, solid_capstyle="round", zorder=2); a.plot([lo, hi], [my, my], color=col, lw=2.6, alpha=.45, solid_capstyle="round", zorder=2); a.plot(mx, my, "o", ms=15, color=col, mec=BG, mew=2, zorder=4)
    a.annotate(nom, (mx, my), xytext=off, textcoords="offset points", ha=ha, va="bottom", fontsize=13, color=col if col != GRI else TXT, fontweight="bold" if col != GRI else "normal", linespacing=1.05, zorder=5, path_effects=[withStroke(linewidth=4, foreground=BG)]); F.append((b, my, ey, mx, lo, hi))
a.set_xscale("log"); a.set_xlim(470, 60000); a.set_ylim(8, 40); a.set_xticks([1000, 3000, 10000, 30000], ["1 000", "3 000", "10 000", "30 000"]); a.xaxis.set_minor_locator(matplotlib.ticker.NullLocator()); a.set_yticks([10, 20, 30, 40]); a.tick_params(length=0); a.grid(color="#E3E3DE", lw=.8); a.set_axisbelow(True)
a.set_xlabel("operaciones de sinapsis por segundo de la red (cada raya, tres veces más)"); a.text(0, 1.02, "segundos en pie (de 50)", transform=a.transAxes, fontsize=13, color=TXT, ha="left", va="bottom")
fig.text(.02, .945, "La red arreglada aguanta más y trabaja menos", fontsize=17.5, color=INK, fontweight="bold"); fig.text(.02, .89, "Doble péndulo. 40 corridas normales de NEAT que se llenaron de neuronas, seguidas de siete formas", fontsize=14, color=TXT)
fig.savefig("results/figs_azar100/costo.png", dpi=110); print(pd.DataFrame(F, columns="brazo examen mas_menos costo bajo alto".split()).round(1).to_string(index=False))
