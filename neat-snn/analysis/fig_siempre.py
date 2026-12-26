#!/usr/bin/env python3
"""Rescatar al NEAT de siempre (docs/metodologia-aos.md, sección 63): examen de cada forma de seguir desde las mismas 40 corridas normales de NEAT que terminaron con la red llena.
  python3 analysis/fig_siempre.py                      lee results/siempre.csv (siempre.py exportar) -> results/figs_azar100/siempre.png
  python3 analysis/fig_siempre.py inventado carpeta    lo mismo con datos inventados, con un aviso sobre la figura
Punto chico = una corrida (con dos semillas, su promedio); punto grande = promedio de las 40; barra = intervalo t de 95 %. Líneas: lo que esa corrida ya tenía (su mejor red, de antes de llenarse) y empezar de nuevo con una mezcla sana."""
import os, sys; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, pandas as pd
from scipy.stats import t as TS
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patheffects import withStroke
INK, TXT, BG, ORA, AZU, GRI, CLA = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#2A5FA5", "#8A93A0", "#C3C8CE"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "xtick.color": TXT, "ytick.color": INK, "text.color": TXT, "axes.labelcolor": TXT, "axes.edgecolor": "#C9CDD3", "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
BR = [("q", "AOS con estado (Q-learning)", AZU), ("gemelo", "el mismo, sin mirar la red", GRI), ("fija", "mezcla fija que borra lo mismo", GRI), ("reparar", "mezcla fija escrita a mano", GRI), ("ap", "AOS sin estado", ORA), ("parejo", "repartir parejo", GRI), ("seguir", "seguir con las tasas de NEAT", GRI)]
inv = len(sys.argv) > 2 and sys.argv[1] == "inventado"; SANO = 36.4
if inv:
    r = np.random.default_rng(4); D = pd.DataFrame([(1, p, b, float(np.clip(v + r.normal() * 9, 1, 48)), 25.4) for b, v in dict(q=30, gemelo=22, fija=30, reparar=24, ap=14, parejo=20, seguir=9).items() for p in range(40)], columns="vuelta poblacion brazo examen antes".split())
else: D = pd.read_csv("results/siempre.csv")
dos = {b for b in D.brazo.unique() if (D[D.brazo == b].groupby("poblacion").vuelta.nunique() == 2).all()}; D = D.groupby(["poblacion", "brazo"], as_index=False)[["examen", "antes"]].mean(); br = [b for b in BR if (D.brazo == b[0]).any()]; assert all((D.brazo == b[0]).sum() == 40 for b in br), "algún brazo no tiene las 40"
fig, a = plt.subplots(figsize=(9.2, 1.9 + .66 * len(br))); H = fig.get_figheight(); fig.subplots_adjust(left=.345, right=.965, top=1 - 1.2 / H, bottom=.72 / H); F = []; g = np.random.default_rng(1)
ant = D[D.brazo == "q"].antes.mean()
for x, et in ((ant, "lo que ya\ntenían"), (SANO, "empezar\nde nuevo")): a.plot([x, x], [-.5, len(br) - .36], color=INK, lw=1.2, ls=(0, (4, 3)), zorder=1); a.text(x, len(br) - .32, et, ha="center", va="bottom", fontsize=12, color=TXT, linespacing=1.05)
for k, (b, nom, col) in enumerate(reversed(br)):
    x = D[D.brazo == b].examen; m = x.mean(); e = x.std(ddof=1) / len(x) ** .5 * TS.ppf(.975, len(x) - 1); a.plot(x, k - .02 + g.uniform(-.16, .16, len(x)), "o", ms=5, color=CLA, mec=BG, mew=.6, zorder=2); a.plot([m - e, m + e], [k, k], color=col, lw=3.4, solid_capstyle="round", zorder=3); a.plot(m, k, "o", ms=14, color=col, mec=BG, mew=2, zorder=4)
    a.annotate(f"{m:.1f} s", (m, k), xytext=(0, 11), textcoords="offset points", ha="center", va="bottom", fontsize=13, color=INK, fontweight="bold", zorder=5, path_effects=[withStroke(linewidth=4, foreground=BG)]); F.append((nom, m, m - e, m + e, len(x)))
a.set_xlim(0, 50); a.set_ylim(-.5, len(br) + .3); a.set_xticks(range(0, 51, 10)); a.set_yticks(range(len(br)), [n for _, n, _ in reversed(br)]); a.tick_params(length=0); a.grid(axis="x", color="#E3E3DE", lw=.8); a.set_axisbelow(True); a.set_xlabel("segundos en pie (de 50)")
for t, (b, n, c) in zip(a.get_yticklabels(), reversed(br)): t.set_color(c if c != GRI else TXT); t.set_fontweight("bold" if c != GRI else "normal")
fig.text(.02, 1 - .48 / H, "DATOS INVENTADOS: así se verá" if inv else "Una corrida normal de NEAT que se llenó de neuronas: ¿quién la arregla?", fontsize=17.5, color=INK, fontweight="bold"); fig.text(.02, 1 - .82 / H, "Doble péndulo. Las mismas 40 corridas siguen un cuarto más" + (" (las cuatro de arriba, dos veces)" if len(dos) == 4 else ""), fontsize=14.5, color=TXT)
sale = os.path.join(sys.argv[2], "siempre_inventado.png") if inv else "results/figs_azar100/siempre.png"; fig.savefig(sale, dpi=110); print(pd.DataFrame(F, columns="brazo examen bajo alto corridas".split()).round(1).to_string(index=False)); print("->", sale)
