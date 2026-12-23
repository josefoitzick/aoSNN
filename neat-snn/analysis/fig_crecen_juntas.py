#!/usr/bin/env python3
"""Las 20 redes de una población crecen juntas, y por eso la selección no puede quedarse con las chicas (docs/notes/autoresearch-aos.md, punto 28). Corridas viejas, recursos limitados, 5 semillas por método.
Cada franja va de la red más chica a la más grande de la población, cada 25 generaciones (results/crecen_juntas.csv, sacado de lineage.csv).

  python3 analysis/fig_crecen_juntas.py      results/figs_azar100/crecen_juntas.png
"""
import os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
d = pd.read_csv("results/crecen_juntas.csv"); ROB = {"idp": "Péndulo doble", "hopper": "Hopper", "walker": "Walker2d"}
MET = {"ref_defecto": ("NEAT estándar", "#8A8F98"), "crit4_uni": ("AOS con estado (árboles)", "#4C84BF")}; INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 3, figsize=(16, 5.6), sharey=True)
for x, (r, nom) in zip(ax, ROB.items()):
    for b, (m, col) in MET.items():
        t = d[(d.robot == r) & (d.brazo == b)]
        for s, q in t.groupby("semilla"): x.fill_between(q.gen, q.minimo - .4, q.maximo + .4, color=col, alpha=.75, lw=0, label=m if s == t.semilla.min() else None, zorder=2)
        a = (t.maximo - t.minimo)[t.gen > 0]; print(f"{nom:14s} {m:26s} entre la más chica y la más grande: mediana {a.median():.0f} neuronas ({100 * (a / t.promedio[t.gen > 0]).median():.1f} % del promedio); red media al final {t[t.gen == t.gen.max()].promedio.mean():.0f}")
    q = d[(d.robot == r) & (d.brazo == "ref_defecto") & (d.gen > 0)]; k = (q.maximo - q.minimo).median(); x.text(.04, .93, f"de la más chica a la más grande\nhay {k:.0f} {'neurona' if round(k) == 1 else 'neuronas'} de diferencia", transform=x.transAxes, va="top", color=TXT, fontsize=13)
    x.set_title(nom, loc="left", color=INK, fontweight="bold", fontsize=17); x.grid(True, color="#E3E3DE", lw=.8); x.set_axisbelow(True); x.tick_params(length=0); x.set_xlim(0, 7500); x.set_ylim(0, None); x.set_xticks([0, 2500, 5000, 7500]); x.set_xticklabels(["0", "2500", "5000", "7500"]); x.set_xlabel("generación")
ax[0].set_ylabel("neuronas de cada red"); h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=14, columnspacing=2.4); fig.tight_layout(rect=(0, .07, 1, 1)); fig.savefig("results/figs_azar100/crecen_juntas.png", dpi=125); print("results/figs_azar100/crecen_juntas.png")
