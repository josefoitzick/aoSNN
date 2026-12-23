"""Escalera de poblacion en segundos y metros (lamina 10 del 22 de diciembre). Uso, desde neat-snn/: python3 analysis/fig_escalera.py"""
import collections
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, TXT, BG, GRI, ORA = "#14213D", "#4A5568", "#F7F6F2", "#71809F", "#D9661F"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 17, "axes.edgecolor": "#B9BDC6", "xtick.color": TXT, "ytick.color": TXT, "axes.labelcolor": TXT, "text.color": TXT,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
V = collections.defaultdict(list)
for r in csv.DictReader(x for x in open("results/escalera_examenes.csv") if not x.startswith("#")):
    V[r["robot"], int(r["redes"]), r["mezcla"]].append(float(r["valor"]))
P = [150, 30, 20]
fig, axs = plt.subplots(1, 3, figsize=(16.6, 5.9))
for ax, (r, n, eje, top, marcas) in zip(axs, [("idp", "Doble péndulo", "segundos en equilibrio (máximo 50)", 50, range(0, 51, 10)), ("hopper", "Hopper", "metros avanzados", 18, range(0, 19, 3)), ("walker", "Walker2d", "metros avanzados", 18, range(0, 19, 3))]):
    a, b = ([np.mean(V[r, p, m]) for p in P] for m in ("uniforme", "pesos"))
    for y, c, z in ((a, GRI, 3), (b, ORA, 4)):
        ax.plot(range(3), y, color=c, lw=3, marker="o", ms=11, mec=BG, mew=2, zorder=z)
    for i in range(3):
        for y, o in ((a[i], b[i]), (b[i], a[i])):
            sube = y >= o
            ax.annotate(f"{y:.1f}", (i, y), (0, 13 if sube else -13), textcoords="offset points", ha="center", va="bottom" if sube else "top", color=INK, fontsize=17, fontweight="bold")
    ax.set_title(n, loc="left", color=INK, fontsize=22, fontweight="bold", pad=14); ax.set_ylabel(eje); ax.set_ylim(0, top); ax.set_yticks(list(marcas)); ax.set_xlim(-0.3, 2.3)
    ax.set_xticks(range(3), ["150 redes", "30 redes", "20 redes"]); ax.grid(axis="y", color="#E3E1D9", lw=1); ax.set_axisbelow(True); ax.tick_params(length=0)
fig.legend(handles=[plt.Line2D([], [], color=c, lw=3, marker="o", ms=11, label=t) for c, t in ((GRI, "Mezcla uniforme"), (ORA, "Mezcla que cambia sobre todo pesos"))], loc="upper left", ncol=2, frameon=False, fontsize=18, bbox_to_anchor=(0.03, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=3); fig.savefig("results/figs_22dic/escalera_niveles.png", dpi=150)
