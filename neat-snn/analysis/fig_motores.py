#!/usr/bin/env python3
"""Las cien mezclas en el péndulo como están (dos neuronas de motor), con seis neuronas de motor y con ningún sensor suelto, entre las dos cotas (docs/metodologia-aos.md, sección 61). Es el gráfico para explicar; lo que decide lo da motores.py leer.

  python3 analysis/fig_motores.py [archivo.csv]     results/figs_azar100/motores.png (o la carpeta de SALIDA)

Cada punto es una mezcla: el promedio de sus semillas 801 y 802. La banda gris son las mismas cien como están hoy. Cada color va en su propio orden, de peor a mejor: así ninguno queda favorecido por haber ordenado con otro.
No dibuja nada si falta alguna de las 880 corridas. Con doce neuronas de motor hay una sola semilla y no se dibuja: está en la tabla de motores.py. Si la tabla no es results/motores.csv, el dibujo dice «datos inventados» y se llama motores_inventado.png.
"""
import os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import motores as M
from azar100_lectura import SIN_EVOLUCIONAR
f = next((x for x in sys.argv[1:] if x.endswith(".csv")), "results/motores.csv"); real = os.path.abspath(f) == os.path.abspath("results/motores.csv"); D, _, falta = M.carga(f)
if falta: sys.exit("No se dibuja, la regla pide las 880 corridas: " + "; ".join(falta))
T = M.Tabla(D); arr, aba = T.ref("examen", "dos", "optuna").mean(), SIN_EVOLUCIONAR["idp"]
INK, TXT, BG, GRIS, VER, VIO, OCR = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8", "#4F7F6B", "#6B3FA0", "#B07A00"          # naranja y azul quedan para los dos AOS, sin estado y con estado, que aquí no salen
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
fig, ax = plt.subplots(figsize=(9.2, 6.0)); k = np.arange(1, 101); L = []
for i, (c, nom, col) in enumerate([("dos", "dos neuronas de motor, como está", GRIS), ("x3", "seis neuronas de motor", VIO), ("atado", "ningún sensor suelto", OCR)]):
    y = np.sort(T.mez("examen", c).mean(1)); print(f"{nom:34s} {y.mean():5.1f} s en promedio; las 25 peores {y[:25].mean():.1f}, las 25 mejores {y[-25:].mean():.1f}")
    if c == "dos": L += ax.plot(k, y, color=col, lw=8, solid_capstyle="round", zorder=2, label=nom); continue
    for j in (0, 1): q = (k + i) % 2 == j; ax.scatter(k[q], y[q], s=40, color=col, edgecolor=BG, lw=.7, zorder=3 + j)      # los dos colores se turnan arriba: si van juntos se ven los dos
    L.append(plt.Line2D([], [], marker="o", ls="", ms=8, color=col, label=nom))
ax.axhline(arr, color=VER, lw=2, ls=(0, (5, 3)), zorder=1); ax.axhline(aba, color=TXT, lw=1.6, ls=(0, (5, 3)), zorder=1)
ax.text(1, arr + .5, f"mezcla afinada con Optuna: {arr:.1f} s", va="bottom", ha="left", color=VER, fontsize=13.5); ax.text(100, aba + .4, f"red sin evolucionar: {aba:.1f} s", va="bottom", ha="right", color=TXT, fontsize=13)
ax.set_ylim(0, 50); ax.set_xlim(-1, 102); ax.set_xticks([1, 25, 50, 75, 100]); ax.set_yticks(range(0, 51, 10)); ax.grid(axis="y", color="#E3E3DE", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
ax.set_title("Doble péndulo", loc="left", fontsize=17, color=INK, fontweight="bold", pad=14); ax.set_xlabel("las 100 mezclas al azar, de peor a mejor (cada color en su orden)"); ax.set_ylabel("segundos en pie (de 50)")
if not real: ax.text(.5, .5, "datos inventados", transform=ax.transAxes, ha="center", va="center", fontsize=44, color="#D9D8D2", rotation=18, zorder=0)
fig.legend(handles=L, loc="upper center", ncol=3, frameon=False, fontsize=13.5, handlelength=1.3, handletextpad=.5, columnspacing=1.8); fig.tight_layout(rect=(0, 0, 1, .94)); s = f"{os.environ.get('SALIDA', 'results/figs_azar100')}/motores{'' if real else '_inventado'}.png"; os.makedirs(os.path.dirname(s), exist_ok=True); fig.savefig(s, dpi=140); print(s)
