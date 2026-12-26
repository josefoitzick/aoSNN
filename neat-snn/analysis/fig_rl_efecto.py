#!/usr/bin/env python3
"""Qué le queda al robot después de usar cada operador UN tramo (75 generaciones, la mitad de los hijos). Decisiones al azar del entrenamiento (tanda 0, 100 medias corridas por robot; metodología, sección 58.2).
  en mullo: python analysis/rl_pasos.py efecto <robot>   escribe results/rl_efecto.csv        aquí: python3 analysis/fig_rl_efecto.py   dibuja los robots que ya estén
Escribe results/figs_azar100/lo_que_queda.png. Banda = más y menos un error estándar."""
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
NOM = {"idp": ("Doble péndulo", "segundos"), "hopper": ("Hopper", "metros"), "walker": ("Walker2d", "metros")}; F = pd.read_csv("results/rl_efecto.csv"); F = F[F.tramos <= 10]; R = [r for r in NOM if (F.robot == r).any()]
INK, TXT, BG, GRI = "#14213D", "#4A5568", "#F7F6F2", "#C9CDD3"
C = {"add_conn": ("#1F6FB2", "agregar conexión"), "add_node": ("#D9661F", "agregar neurona"), "del_node": ("#7A4FA3", "borrar neurona"), "del_conn": ("#1E8E6E", "borrar conexión")}
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "text.color": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG})
n = len(R); fig, X = plt.subplots(1, n, figsize=(13.2, 6.4), squeeze=False); fig.subplots_adjust(left=.075, right=.80 if n == 1 else .895, top=.74 if n == 1 else .70, bottom=.135, wspace=.62)
for x, r in zip(X[0], R):
    d = F[F.robot == r]; hs = sorted(d.tramos.unique()); p = d.pivot(index="tramos", columns="operador", values="efecto"); e = d.pivot(index="tramos", columns="operador", values="error"); lim = 1.06 * max((abs(p) + e).to_numpy().max(), .01)
    for o in p:
        if o not in C: x.plot(hs, p[o], color=GRI, lw=1.6, zorder=2)
    fin = {o: p[o].iloc[-1] for o in C}; orden = sorted(fin, key=fin.get); pos = {}; sep = .085 * 2 * lim
    for k, o in enumerate(orden): pos[o] = fin[o] if not k else max(fin[o], pos[orden[k - 1]] + sep)
    sube = max(0, pos[orden[-1]] - lim * .96); pos = {o: v - sube for o, v in pos.items()}
    for o, (c, t) in C.items():
        x.fill_between(hs, p[o] - e[o], p[o] + e[o], color=c, alpha=.13, lw=0, zorder=3); x.plot(hs, p[o], "-o", color=c, lw=2.6, ms=8, mec=BG, mew=1.6, zorder=4)
        x.annotate(f"{t}  {fin[o]:+.1f}".replace("-", "−"), (hs[-1], fin[o]), xytext=(hs[-1] + .55, pos[o]), fontsize=13.5 if n == 1 else 11.5, color=INK, va="center", arrowprops=dict(arrowstyle="-", color=c, lw=1.4, shrinkA=0, shrinkB=5) if abs(pos[o] - fin[o]) > .02 * lim else None, annotation_clip=False)
    x.axhline(0, color=INK, lw=1.1, zorder=1); x.set_ylim(-lim, lim); x.set_xlim(.6, hs[-1] + .3); x.set_xticks(hs, [str(h) for h in hs]); x.tick_params(length=0); [x.spines[k].set_visible(False) for k in x.spines]; x.grid(axis="y", color="#E3E1DA", lw=1); x.set_axisbelow(True)
    x.set_title(f"{NOM[r][0]}, cambio en {NOM[r][1]}", loc="left", fontsize=15, color=INK, pad=12); x.set_xlabel("tramos de 75 generaciones desde que se usó", fontsize=13, labelpad=8)
fig.text(.02, .945, "Lo que un operador sube en el momento no es lo que queda después", fontsize=22, color=INK, fontweight="bold", va="center")
fig.text(.02, .878, "Cada operador se usó un solo tramo, sorteado al azar. «Agregar neurona» es el que más sube en el momento y cae apenas se deja;", fontsize=12.6, va="center")
fig.text(.02, .836, "«agregar conexión» sube menos al principio y es el que más deja. En gris, los otros siete operadores. Banda: un error estándar.", fontsize=12.6, va="center")
fig.savefig("results/figs_azar100/lo_que_queda.png", dpi=130); print("results/figs_azar100/lo_que_queda.png", R)
