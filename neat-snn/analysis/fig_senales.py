#!/usr/bin/env python3
"""¿Cuánto tarda en aprenderse cada señal? (docs/notes/autoresearch-aos.md, 24 dic 2026). Descripción con corridas ya hechas, sin regla escrita antes.  python3 analysis/fig_senales.py
Para cada señal, cuántas generaciones hacen falta para separar el mejor operador del peor (80 % de acierto, 5 % de error, comparación de dos promedios: n = 2 (2.8 desvío / diferencia)^2 por operador, once operadores).
  premio de AP: rango de la mejora del hijo dentro de su generación, hijo por hijo, 9 corridas de repartir parejo por robot hasta la generación 3750 (results/rango_hijo.csv, sacado en mullo).
  avance del robot: cuánto sube el mejor de la generación en 75 generaciones. Desvío por tramo: corridas de las cien mezclas (logs/trabajo/rl/estado_avance.csv). Diferencia: regresión sobre las cien mezclas
  (results/que_empuja.csv), repartida en los 50 tramos de media corrida, si el operador elegido recibe la mitad de los hijos. La diferencia entre el mejor y el peor sale exagerada por elegirlos después: es un mínimo.
Escribe results/senales.csv y results/figs_azar100/senales.png."""
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}; Z = 2.8; F = []
H = pd.read_csv("results/rango_hijo.csv"); E = pd.read_csv("logs/trabajo/rl/estado_avance.csv"); Q = pd.read_csv("results/que_empuja.csv")
for r in NOM:
    h = H[H.robot == r].sort_values("media"); a, b = h.iloc[-1], h.iloc[0]; n = Z ** 2 * (a.desvio ** 2 + b.desvio ** 2) / (a.media - b.media) ** 2; ap = 11 * n / h.hijos_gen.iloc[0]
    e = E[(E.robot == r) & (E.k > 0)].copy(); e["r"] = e.b1 - e.b0; e["r"] -= e.groupby("k").r.transform("mean"); s = e.r.std(); q = Q[Q.robot == r].efecto_10; d = (.5 - 1 / 11) / .1 * (q.max() - q.min()) / 50; m = 2 * (Z * s / d) ** 2
    F.append(dict(robot=r, ap_hijos=n, ap_generaciones=ap, avance_desvio=s, avance_diferencia=d, avance_decisiones=11 * m, avance_generaciones=75 * 11 * m, avance_corridas=11 * m / 100))
T = pd.DataFrame(F).round(3); T.to_csv("results/senales.csv", index=False); print(T.to_string(index=False))

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG, AP, AV = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#1F6FB2"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "text.color": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": INK, "figure.facecolor": BG, "axes.facecolor": BG})
fig, x = plt.subplots(figsize=(13.2, 6.0)); fig.subplots_adjust(left=.135, right=.965, top=.735, bottom=.175); x.set_xscale("log"); x.set_xlim(2, 2.6e6); x.set_ylim(-.62, 2.62)
x.axvspan(7500, 2.6e6, color="#ECE9E0", zorder=0); x.axvline(7500, color=INK, lw=1.6, zorder=1); x.text(7500 * .86, 2.50, "aquí termina una corrida", ha="right", va="center", fontsize=13, color=INK); x.text(7500 * 1.16, 2.50, "no cabe en una corrida", ha="left", va="center", fontsize=13, color=TXT)
for i, r in enumerate(NOM):
    t = T[T.robot == r].iloc[0]; y = 2 - i; x.plot([t.ap_generaciones, t.avance_generaciones], [y, y], color="#C9CDD3", lw=2.4, zorder=2)
    x.plot(t.ap_generaciones, y, "o", ms=15, color=AP, mec=BG, mew=2, zorder=3); x.plot(t.avance_generaciones, y, "o", ms=15, color=AV, mec=BG, mew=2, zorder=3)
    x.text(t.ap_generaciones, y - .27, f"{t.ap_generaciones:.0f} generaciones", ha="center", va="center", fontsize=14, color=INK, fontweight="bold"); x.text(t.avance_generaciones, y - .27, f"{t.avance_corridas:.0f} corridas enteras", ha="center", va="center", fontsize=14, color=INK, fontweight="bold")
x.text(T.ap_generaciones[0], 2.24, "premio del AOS sin estado", ha="center", va="center", fontsize=13, color=TXT); x.text(T.avance_generaciones[0], 2.24, "avance del robot", ha="center", va="center", fontsize=13, color=TXT)
x.set_yticks([2, 1, 0], list(NOM.values()), fontsize=16); x.set_xticks([10, 100, 1000, 1e4, 1e5, 1e6], ["10", "100", "1000", "10 mil", "100 mil", "1 millón"]); x.minorticks_off(); x.tick_params(length=0); [x.spines[k].set_visible(False) for k in x.spines]; x.grid(axis="x", color="#DEDCD4", lw=.8); x.set_axisbelow(True)
x.set_xlabel("generaciones que hacen falta para separar el mejor operador del peor", fontsize=14, labelpad=9)
fig.text(.02, .945, "La señal que cabe en una corrida no es la que le sirve al robot", fontsize=22, color=INK, fontweight="bold", va="center")
fig.text(.02, .868, "El premio del AOS sin estado (cuánto mejora el hijo sobre su padre) se aprende en pocas generaciones, pero dice casi lo mismo en los tres.", fontsize=13.2, va="center")
fig.text(.02, .822, "El avance del robot es lo que de verdad interesa, pero cambia tanto por azar que una corrida no alcanza para aprenderlo.", fontsize=13.2, va="center")
fig.savefig("results/figs_azar100/senales.png", dpi=130); print("results/figs_azar100/senales.png")
