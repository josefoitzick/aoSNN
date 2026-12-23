#!/usr/bin/env python3
"""Las 100 mezclas al azar: lo que se predijo sin correr el robot contra lo que salió (docs/notes/autoresearch-aos.md, «Predicción sin robot»; regla y números en azar100_sin_robot.py).

  python3 analysis/fig_sin_robot.py [examenes.csv]     results/figs_azar100/prediccion_sin_robot.png, un panel por robot con la primera vuelta completa
"""
import json, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
NOM = {"idp": ("Doble péndulo", "segundos en pie", 36.8, 45, 10), "hopper": ("Hopper", "metros", 13.3, 16, 4), "walker": ("Walker2d", "metros", 13.3, 16, 4)}      # la recta da el nivel como fracción de la mezcla de Optuna a corrida entera
P = json.load(open("data/prediccion/azar100_sin_robot.json")); E = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "results/azar100_examenes.csv")
INK, TXT, BG, ORA, LIG = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#9FB3C8"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False, "text.color": TXT})
L = []
for r in NOM:
    t = E[(E.robot == r) & E.mezcla.str.fullmatch(r"m\d{3}") & E.semilla.isin([801, 802])]
    if len(t) == 200: L.append((r, t.groupby("mezcla").examen_m.mean()))
if not L: sys.exit("ningún robot con la primera vuelta completa")
fig, ax = plt.subplots(1, len(L), figsize=(6.4 * len(L), 6.2), squeeze=False)
for x, (r, y) in zip(ax[0], L):
    nom, un, opt, tope, paso = NOM[r]; p = np.maximum([P[r][m] for m in y.index], 0) * opt; f = next((f for f in (f"data/rates/azar100_{r}_peores10.txt", f"data/rates/azar100_{r}_peores25.txt") if os.path.exists(f)), None)
    M = open(f).read().split() if f else list(y.nsmallest(10).index); s = np.array([m in M for m in y.index]); c = np.corrcoef(p, y)[0, 1]
    x.plot([0, tope], [0, tope], color=TXT, lw=1.2, ls=(0, (4, 4)), alpha=.6, zorder=1); x.text(tope * .97, tope * .985, "acierto\nperfecto", ha="right", va="top", fontsize=11.5, color=TXT, bbox=dict(fc=BG, ec="none", pad=1.5), zorder=2)
    x.scatter(p, y, s=62, c=np.where(s, ORA, LIG), edgecolors=BG, linewidths=1.3, zorder=3); x.set_xlim(-.02 * tope, tope); x.set_ylim(0, tope); x.set_xticks(range(0, tope + 1, paso)); x.set_yticks(range(0, tope + 1, paso)); x.set_aspect("equal")
    x.set_title(nom, loc="left", color=INK, fontweight="bold", fontsize=17, pad=26); x.text(0, 1.02, f"correlación {c:.2f}", transform=x.transAxes, fontsize=13, va="bottom"); x.set_xlabel(f"predicho sin correr el robot ({un.split()[0]})"); x.set_ylabel(f"medido en el robot ({un})")
    x.grid(True, color=TXT, alpha=.12); x.set_axisbelow(True); x.tick_params(length=0); print(nom, f"correlación {c:.2f}; en naranjo {len(M)} mezclas ({f})")
n = len(open(f).read().split()) if f else 10
fig.legend([plt.Line2D([], [], marker="o", ls="", ms=9, color=c) for c in (ORA, LIG)], [f"las {n} peores mezclas", "las demás"], loc="upper center", ncol=2, frameon=False, fontsize=13); fig.tight_layout(rect=(0, 0, 1, .94)); os.makedirs("results/figs_azar100", exist_ok=True); fig.savefig("results/figs_azar100/prediccion_sin_robot.png", dpi=130); print("results/figs_azar100/prediccion_sin_robot.png")
