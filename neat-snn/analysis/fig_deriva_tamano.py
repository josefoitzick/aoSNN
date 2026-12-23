#!/usr/bin/env python3
"""Por qué el AOS con estado mira el tamaño de la red (cuaderno, 23 dic 2026). Corridas viejas con mezcla fija y recursos limitados; no decide nada.

Izquierda: la red crece lo que dicta la mezcla (results/deriva_tamano.csv, una fila por corrida). Derecha: dentro de una generación, el tamaño no se relaciona con el fitness, ni siquiera cuando la red ya se
infló (results/deriva_seleccion.csv, desde lineage.csv de 410 corridas de mullo). Sale results/figs_azar100/por_que_mirar_tamano.png.
"""
import os
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; COL = {"idp": ("Doble péndulo", "#2A7F8E"), "hopper": ("Hopper", "#D9661F"), "walker": ("Walker2d", INK)}
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
A, S = pd.read_csv("results/deriva_tamano.csv"), pd.read_csv("results/deriva_seleccion.csv"); fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 5.2), width_ratios=[1.05, 1]); A["neto"] = 100 * (A.p_agregar - A.p_borrar); A["por100"] = 100 * A.crecimiento
a.plot([-20, 0, 22], [0, 0, 22], color=TXT, lw=1.6, ls=(0, (5, 4)), zorder=2); a.text(12.6, 14.8, "lo que daría la\nmutación sola", fontsize=12, ha="right")
for r, (n, c) in COL.items(): X = A[A.robot == r]; a.scatter(X.neto, X.por100, s=16, color=c, alpha=.45, lw=0, label=n, zorder=3)
a.set_xlim(-20, 22); a.set_ylim(-1, 22); a.set_xlabel("de cada 100 hijos: los que agregan menos los que borran una neurona"); a.set_ylabel("neuronas que gana la red en 100 generaciones"); a.set_title("La red crece lo que dicta la mezcla…", color=INK, fontsize=16, loc="left"); a.grid(color="#E3E1DA", lw=.8); a.set_axisbelow(True)
a.legend(frameon=False, loc="upper left", markerscale=2, fontsize=12.5, handletextpad=.2)
K = ["1", "1.05-1.5", "1.5-3", "3-10", "10+"]; b.axhline(0, color=TXT, lw=1.3)
for j, (r, (n, c)) in enumerate(COL.items()):
    X = S[S.robot == r].set_index("clase").loc[K]; x = np.arange(5) + .16 * (j - 1); b.errorbar(x, X.correlacion, yerr=1.96 * X.ee, fmt="o", ms=8, color=c, mec=BG, mew=1, lw=2)
b.set_ylim(-1, 1); b.set_yticks([-1, -.5, 0, .5, 1]); b.set_xticks(range(5), ["en su\ntamaño", "hasta\n1.5 veces", "hasta\n3 veces", "hasta\n10 veces", "más de\n10 veces"], fontsize=12); b.grid(axis="y", color="#E3E1DA", lw=.8); b.set_axisbelow(True)
b.text(4.45, .93, "las redes grandes rinden mejor", ha="right", va="top", fontsize=12); b.text(4.45, -.93, "las redes grandes rinden peor", ha="right", va="bottom", fontsize=12)
b.set_xlabel("cuánto creció la red"); b.set_ylabel("relación entre tamaño y fitness\ndentro de una generación"); b.set_title("…y la evolución no lo nota", color=INK, fontsize=16, loc="left")
fig.tight_layout(w_pad=2.5); s = "results/figs_azar100/por_que_mirar_tamano.png"; fig.savefig(s, dpi=140); print(s, len(A), "corridas a la izquierda,", int(S.corridas.sum()), "a la derecha (una corrida cuenta en cada tamaño por el que pasó)")
