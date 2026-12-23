#!/usr/bin/env python3
"""Cómo trabaja el AOS con estado simple: dos de las 10 peores mezclas del péndulo doble, una que infla la red y otra que la deja sin conexiones, solas y con el AOS con estado encima (5 semillas cada una).
Descripción, sin regla: las corridas son las de la sección 35 de docs/metodologia-aos.md. Datos: results/como_trabaja.csv (una fila cada 75 generaciones: tamaño medio de la red y a qué fracción de los hijos le tocó cada operador).

  python3 analysis/fig_como_trabaja.py       → results/figs_azar100/como_trabaja.png
"""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = pd.read_csv("results/como_trabaja.csv"); P = pd.read_csv("results/peores10_mullo.csv"); P = P[P.robot == "idp"]
INK, TXT, BG, GRIS, AZU = "#14213D", "#4A5568", "#F7F6F2", "#9AA2AD", "#1F5FA8"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
OPS = (("add_conn", "agregar conexión"), ("del_conn", "borrar conexión"), ("add_node", "agregar neurona"), ("del_node", "borrar neurona"), ("otros", "los otros siete"))
FIL = (("m024", "Una mezcla que infla la red: agrega tres neuronas por cada una que borra"), ("m034", "Una mezcla que deja la red sin conexiones: borra 28 por cada una que agrega"))
MEZ = {l.split()[0]: dict(zip("perturb_w reassign_w add_conn add_node toggle flip neuron_type i_offset tau del_conn del_node".split(), map(float, l.split()[1].split(",")))) for l in open("data/rates/azar100.txt") if l.startswith("m")}
F, A = plt.subplots(2, 4, figsize=(14.6, 9.6), gridspec_kw=dict(width_ratios=(1, 1, .34, 1))); F.subplots_adjust(left=.05, right=.985, top=.775, bottom=.072, hspace=.66, wspace=.24); [x.remove() for x in A[:, 2]]; A = A[:, [0, 1, 3]]
for (m, tit), fila in zip(FIL, A):
    e = {b: P[(P.mezcla == m) & (P.brazo == b)].examen.mean() for b in ("fija", "mantiene")}
    y = fila[0].get_position().y1; F.text(.03, y + .088, tit, color=INK, fontsize=17, fontweight="bold"); F.text(.03, y + .057, f"Sola aguanta {e['fija']:.1f} s en pie; con el AOS con estado simple, {e['mantiene']:.1f} s".replace(".", ","), fontsize=14)
    for x, (c, nom, ini, ped) in zip(fila, (("neuronas", "Neuronas de la red", 20, 22), ("conexiones", "Conexiones de la red", 36, 36))):
        top = 0
        for b, col in (("fija", GRIS), ("mantiene", AZU)):
            q = T[(T.mezcla == m) & (T.brazo == b)].pivot(index="gen", columns="semilla", values=c); x.plot(q.index, q.values, color=col, lw=.8, alpha=.45); x.plot(q.index, q.mean(axis=1), color=col, lw=2.6); top = max(top, q.values.max())
        if top > 530 and c == "neuronas": x.text(7400, 548, "tope permitido", ha="right", fontsize=11.5)
        x.set_title(nom, loc="left", fontsize=13.5, color=INK); x.set_xlim(0, 7500); x.set_ylim(0, max(top * 1.12, ped * 1.45)); x.set_xticks([0, 2500, 5000, 7500], ["0", "2500", "5000", "7500"]); x.set_xlabel("generaciones"); x.grid(axis="y", color="#E3E3DE", lw=.8); x.set_axisbelow(True); x.tick_params(length=0)
    x = fila[2]; H = 100 * T[(T.mezcla == m) & (T.gen >= 75) & (T.gen < 7500)].groupby("brazo")[[o for o, _ in OPS]].mean(); w = .36      # la mezcla sola: lo que pide la mezcla; con el AOS, lo que repartió de verdad
    H.loc["fija"] = [100 * MEZ[m].get(o, 1 - sum(MEZ[m][k] for k, _ in OPS[:4])) for o, _ in OPS]
    for i, (o, nom) in enumerate(OPS):
        for b, col, d in (("fija", GRIS, -w / 2 - .02), ("mantiene", AZU, w / 2 + .02)): v = H.loc[b, o]; x.barh(i + d, v, height=w, color=col); x.text(v + 1, i + d, (f"{v:.0f}" if v >= 9.5 else f"{v:.1f}").replace(".", ","), va="center", fontsize=12, color=INK)
    x.set_yticks(range(5), [n for _, n in OPS], color=INK); x.invert_yaxis(); x.set_xlim(0, 88); x.set_xticks([]); x.spines["bottom"].set_visible(False); x.tick_params(length=0); x.set_title("De cada 100 hijos, a cuántos les toca", loc="left", fontsize=13.5, color=INK, x=-.02)
F.text(.03, .955, "El mismo método frena una red que se infla y sostiene una que se vacía", fontsize=20, color=INK, fontweight="bold")
F.legend(handles=[plt.Line2D([], [], color=GRIS, lw=6), plt.Line2D([], [], color=AZU, lw=6)], labels=["la mezcla sola", "la misma mezcla con el AOS con estado simple"], loc="upper left", bbox_to_anchor=(.022, .948), ncol=2, frameon=False, fontsize=13.5, handlelength=1.2)
F.savefig("results/figs_azar100/como_trabaja.png", dpi=130)
