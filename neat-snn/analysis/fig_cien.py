#!/usr/bin/env python3
"""Las 100 mezclas al azar, fijas y con el AOS con estado simple encima, entre las dos cotas (docs/metodologia-aos.md, sección 36). Es el gráfico para explicar; los números que deciden los da azar100_aos.py.

  python3 analysis/fig_cien.py [simple|mantiene] [exámenes del filtro.csv] [exámenes del método.csv]     results/figs_azar100/cien_con_y_sin_<nombre>.png, un panel por robot completo

Cada punto es el promedio de las semillas 801 y 802, con y sin el AOS. El orden sale de la mezcla fija, así que las de la izquierda se ven algo peores de lo que son; el promedio de las 100 no tiene ese sesgo.
"""
import os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from azar100_lectura import NOMBRE, UN, SIN_EVOLUCIONAR
a = [x for x in sys.argv[1:] if x in ("simple", "mantiene")]; nom = a[0] if a else "simple"; c = [x for x in sys.argv[1:] if x.endswith(".csv")]
F = pd.read_csv(c[0] if c else "results/azar100_examenes.csv"); E = pd.read_csv(c[1] if len(c) > 1 else f"results/azar100_aos_{nom}.csv"); L = []
for r in NOMBRE:
    x, y = (T[(T.robot == r) & T.mezcla.str.fullmatch(r"m\d{3}") & T.semilla.isin([801, 802])] for T in (F, E)); q = F[(F.robot == r) & (F.mezcla == ("uniforme" if r == "walker" else "optuna"))].examen_m      # en Walker2d lo mejor que dio Optuna fue la uniforme
    if len(x) == 200 and len(y) == 200 and len(q): L.append((r, x.groupby("mezcla").examen_m.mean().sort_values(), y.groupby("mezcla").examen_m.mean(), q.mean()))
    else: print(f"{NOMBRE[r]}: incompleto ({len(x)} y {len(y)} de 200, {len(q)} de la cota)")
if not L: sys.exit()
INK, TXT, BG, GRIS, VER, AZU = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8", "#4F7F6B", "#1F5FA8"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
fig, axs = plt.subplots(1, len(L), figsize=(7.2 * len(L), 5.4), squeeze=False)
for ax, (r, x, y, arr) in zip(axs[0], L):
    y = y[x.index]; k = np.arange(1, 101); u = UN[r]; aba = SIN_EVOLUCIONAR[r]
    ax.vlines(k, x, y, color=np.where(y >= x, AZU, GRIS), lw=1, alpha=.25, zorder=2); ax.scatter(k, x, s=32, color=GRIS, edgecolor=BG, lw=.7, zorder=3); ax.scatter(k, y, s=38, color=AZU, edgecolor=BG, lw=.7, zorder=4)
    ax.axhline(arr, color=VER, lw=2, ls=(0, (5, 3)), zorder=1); ax.axhline(aba, color=TXT, lw=1.6, ls=(0, (5, 3)), zorder=1); t = max(arr, x.max(), y.max()) * 1.16
    ax.text(1, t * .995, f"mezcla afinada con Optuna: {arr:.1f} {u}", va="top", ha="left", color=VER, fontsize=13.5); ax.text(101, aba, f"red sin evolucionar: {aba:.1f} {u}", va="bottom", ha="right", color=TXT, fontsize=13)
    ax.set_ylim(0, t); ax.set_xlim(-1, 102); ax.set_xticks([1, 25, 50, 75, 100]); ax.grid(axis="y", color="#E3E3DE", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    ax.set_title(NOMBRE[r], loc="left", fontsize=17, color=INK, fontweight="bold"); ax.set_xlabel("las 100 mezclas al azar, de peor a mejor"); ax.set_ylabel("segundos en pie (de 50)" if r == "idp" else "metros recorridos")
    print(f"{NOMBRE[r]}: mezcla fija {x.mean():.1f} {u}, con el AOS con estado simple {y.mean():.1f} {u}; las 25 peores {x[:25].mean():.1f} → {y[:25].mean():.1f}; sube en {(y > x).sum()} de 100")
fig.legend([plt.Line2D([], [], marker="o", ls="", ms=8, color=c) for c in (GRIS, AZU)], ["mezcla fija", "la misma, con el AOS con estado simple"], loc="upper center", ncol=2, frameon=False, fontsize=14)
fig.tight_layout(w_pad=2.5, rect=(0, 0, 1, .94)); s = f"{os.environ.get('SALIDA', 'results/figs_azar100')}/cien_con_y_sin_{nom}.png"; os.makedirs(os.path.dirname(s), exist_ok=True); fig.savefig(s, dpi=140); print(s)
