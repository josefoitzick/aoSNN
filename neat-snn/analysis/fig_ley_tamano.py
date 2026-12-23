#!/usr/bin/env python3
"""La cuenta que explica el tamaño de la red (cuaderno, 23 dic 2026): neuronas ocultas = (probabilidad de agregar una neurona - probabilidad de borrarla) x generaciones.

Izquierda: corridas viejas con mezcla fija que agrega más de lo que borra, un punto por tarea y mezcla (results/ley_tamano.csv). Derecha: la misma medida sin ninguna tarea, con el puntaje sorteado al azar
(results/ley_tamano_sin_tarea.csv), con las especies de NEAT y con una sola especie, y en neat-python. Sale results/figs_azar100/ley_tamano.png. Las tasas salen de ops.csv: la línea «operators» de config.txt
trae siempre las tasas por defecto, aunque la corrida haya usado otras.
"""
import os
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INK, TXT, BG, GRIS = "#14213D", "#4A5568", "#F7F6F2", "#9AA3B2"; AZ, NA = "#2A7F8E", "#D9661F"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
A, S = pd.read_csv("results/ley_tamano.csv"), pd.read_csv("results/ley_tamano_sin_tarea.csv"); G = A[A.conexiones_iniciales >= 30]; fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5.6), width_ratios=[1.05, 1])
T4 = ["InvertedDoublePendulum", "Hopper", "Walker2d", "Ant"]; a.plot([4, 600], [4, 600], color=TXT, lw=1.6, ls=(0, (5, 4)), zorder=2)
for x, c, n in ((G[~G.tarea.isin(T4)], NA, "otras 10 tareas"), (G[G.tarea.isin(T4)], AZ, "los cuatro robots de la tesis")): a.scatter(x.ley, x.neuronas_ocultas, s=46, color=c, alpha=.75, lw=1, ec=BG, label=n, zorder=3)
q = G[G.tarea.str.startswith("ball")]; a.annotate("ball in cup", (q.ley.min(), q.neuronas_ocultas.min()), xytext=(0, 9), textcoords="offset points", fontsize=12)
a.set_xscale("log"); a.set_yscale("log"); K = [5, 10, 20, 50, 100, 200, 500]
a.set_xticks(K, K); a.set_yticks(K, K); a.minorticks_off(); a.set_xlim(4, 650); a.set_ylim(4, 650); a.set_xlabel("lo que dice la cuenta: (agregar − borrar) × generaciones"); a.set_ylabel("neuronas ocultas de la red"); a.set_title("La red crece lo que dice la mezcla, en las 14 tareas", color=INK, fontsize=16, loc="left")
a.grid(color="#E3E1DA", lw=.8); a.set_axisbelow(True); a.legend(frameon=False, loc="upper left", fontsize=12.5, handletextpad=.2)
a.text(620, 4.6, f"{len(G)} mezclas y tareas, {G.corridas.sum()} corridas\nredes de 30 conexiones iniciales o más\ncon tasas iguales la cuenta no vale", ha="right", va="bottom", fontsize=12)
S["r"] = S.neuronas_ocultas / S.ley; M = S.groupby(["programa", "especies", "conexiones_iniciales"]).r.agg(["mean", "sem"]).reset_index(); b.axhline(1, color=TXT, lw=1.6, ls=(0, (5, 4)), zorder=1)
for p, e, c, m, n, w in (("nuestro NEAT", "una sola", AZ, "o", "una sola especie", 1), ("nuestro NEAT", "las de siempre", NA, "o", "con las especies de NEAT", 1), ("neat-python", "las de siempre", INK, "D", "neat-python", 0)):
    x = M[(M.programa == p) & (M.especies == e)]
    if p == "neat-python": x = x[x.conexiones_iniciales < 400]
    b.errorbar(x.conexiones_iniciales, x["mean"], yerr=1.96 * x["sem"], fmt=m, ms=8, color=c, mec=BG, mew=1, lw=2, zorder=3, label=n)
    if w: b.plot(x.conexiones_iniciales, x["mean"], color=c, lw=2, zorder=2)
b.set_xscale("log"); K = [8, 20, 36, 132, 408, 864]; b.set_xticks(K, ["8", "20", "36\npéndulo", "132\nHopper", "408\nWalker2d", "864\nAnt"], fontsize=12.5); b.minorticks_off(); b.set_ylim(0, 1.5); b.set_xlabel("conexiones de la red inicial"); b.set_ylabel("veces lo que dice la cuenta")
b.set_title("Sin ninguna tarea que resolver pasa lo mismo", color=INK, fontsize=16, loc="left"); b.grid(axis="y", color="#E3E1DA", lw=.8); b.set_axisbelow(True); b.legend(frameon=False, loc="lower right", fontsize=12.5, handletextpad=.3)
fig.tight_layout(w_pad=2.5); s = "results/figs_azar100/ley_tamano.png"; fig.savefig(s, dpi=140); r = G.medido_entre_ley
print(s, f"| {len(G)} grupos, {G.corridas.sum()} corridas, {G.tarea.nunique()} tareas: medido / ley mediana {r.median():.2f}, 80 % entre {r.quantile(.1):.2f} y {r.quantile(.9):.2f}")
