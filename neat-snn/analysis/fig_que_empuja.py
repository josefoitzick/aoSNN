#!/usr/bin/env python3
"""¿El AOS sin estado empuja lo que le conviene al robot? (docs/notes/autoresearch-aos.md, 23 dic 2026). Descripción con corridas viejas, sin regla escrita antes.  python3 analysis/fig_que_empuja.py
Barras: a qué operador le da los hijos el AOS sin estado (AP), promedio hasta la generación 3750, 10 corridas por robot (logs/trabajo/mecanismo/mezcla_ap.csv; se saca en mullo con mezcla_ap.py).
Puntos: cuánto cambia el examen a media corrida si ese operador recibe 10 puntos más y los otros bajan parejo; regresión sobre las cien mezclas al azar (semillas 801 y 802), intervalo de 95 % remuestreando mezclas.
Escribe results/que_empuja.csv y results/figs_azar100/que_empuja.png."""
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
OPS = "perturb_w reassign_w add_conn add_node toggle flip_polarity neuron_type i_offset tau del_conn del_node".split(); NOM = {"idp": ("Doble péndulo", "segundos"), "hopper": ("Hopper", "metros"), "walker": ("Walker2d", "metros")}
ES = dict(zip(OPS, "perturbar pesos|reasignar un peso|agregar conexión|agregar neurona|apagar o prender conexión|invertir signo|cambiar tipo de neurona|corriente base|constante de tiempo|borrar conexión|borrar neurona".split("|"))); rng = np.random.default_rng(0)
M = {l.split()[0]: np.array([float(v) for v in l.split()[1].split(",")]) for l in open("data/rates/azar100.txt") if l.startswith("m")}; mz = sorted(M); X = np.array([M[m] for m in mz])
E = pd.read_csv("results/azar100_examenes.csv"); E = E[E.semilla.isin([801, 802])]; A = pd.read_csv("logs/trabajo/mecanismo/mezcla_ap.csv"); A = A[(A.brazo == "ap_ranklin_b08") & (A.tramo < 3)].copy(); A["w"] = A.tramo.map({0: 375, 1: 1125, 2: 2250}); A["v"] = A.prob * A.w; F = []
for r in NOM:
    y = E[E.robot == r].groupby("mezcla").examen_m.mean().reindex(mz).to_numpy(); assert not np.isnan(y).any(); g = A[A.robot == r].groupby("op")[["v", "w"]].sum(); p = (g.v / g.w).reindex(OPS).to_numpy()
    def b(I): Z = X[I] - X[I].mean(0); q = np.linalg.solve(Z.T @ Z + .05 * np.eye(11), Z.T @ (y[I] - y[I].mean())); return .1 * (q - (q.sum() - q) / 10)
    q = b(np.arange(100)); B = np.array([b(rng.integers(0, 100, 100)) for _ in range(4000)]); lo, hi = np.percentile(B, [2.5, 97.5], axis=0); F += [(r, OPS[i], round(100 * p[i], 1), round(q[i], 2), round(lo[i], 2), round(hi[i], 2)) for i in range(11)]
T = pd.DataFrame(F, columns="robot operador parte_ap efecto_10 bajo alto".split()); T.to_csv("results/que_empuja.csv", index=False); print(T.pivot(index="operador", columns="robot", values=["parte_ap", "efecto_10"]).reindex(OPS).to_string())

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG, AP = "#14213D", "#4A5568", "#F7F6F2", "#D9661F"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": INK, "text.color": TXT, "axes.labelcolor": TXT, "figure.facecolor": BG, "axes.facecolor": BG})
z = T.assign(k=T.efecto_10 / T.groupby("robot").efecto_10.transform(lambda v: v.abs().max())).groupby("operador").k.mean().sort_values(); orden = list(z.index); Y = np.arange(11)
fig = plt.figure(figsize=(17.5, 6.6)); g = fig.add_gridspec(1, 8, width_ratios=[1, 1.35, .16, 1, 1.35, .16, 1, 1.35], left=.135, right=.985, top=.80, bottom=.12, wspace=.10)
for j, r in enumerate(NOM):
    t = T[T.robot == r].set_index("operador").reindex(orden); a, c = fig.add_subplot(g[3 * j]), fig.add_subplot(g[3 * j + 1])
    a.barh(Y, t.parte_ap, height=.62, color=[AP if o == "del_node" else "#EBB48F" for o in orden]); a.set_xlim(0, 100); a.set_xticks([])
    for i, v in enumerate(t.parte_ap): a.text(v + 2.5, i, f"{v:.0f} %", va="center", fontsize=12, color=INK if orden[i] == "del_node" else TXT, fontweight="bold" if orden[i] == "del_node" else "normal")
    for i, (v, l, h) in enumerate(zip(t.efecto_10, t.bajo, t.alto)): s = l > 0 or h < 0; c.plot([l, h], [i, i], color=INK if s else "#A9B0BA", lw=2.2, solid_capstyle="round"); c.plot(v, i, "o", ms=9, color=INK if s else BG, mec=INK if s else "#8B93A0", mew=1.8)
    m = 1.08 * max(t.alto.max(), -t.bajo.min()); c.set_xlim(-m, m); c.axvline(0, color="#8B93A0", lw=1); c.grid(axis="x", color="#E3E3DE", lw=.8); c.set_axisbelow(True); c.set_xlabel(f"{NOM[r][1]} que gana o pierde el robot")
    for x in (a, c): x.set_ylim(-.6, 10.6); x.tick_params(length=0); [x.spines[k].set_visible(False) for k in x.spines]
    a.set_yticks(Y, [ES[o] for o in orden] if j == 0 else [""] * 11); c.set_yticks(Y, [""] * 11); a.set_title("hijos que le da\nel AOS sin estado", loc="left", fontsize=12.5, color=TXT); c.set_title("lo que le hace al robot\nusarlo 10 puntos más", loc="left", fontsize=12.5, color=TXT); a.text(0, 1.155, NOM[r][0], transform=a.transAxes, fontsize=18, color=INK, fontweight="bold")
fig.savefig("results/figs_azar100/que_empuja.png", dpi=130); print("results/figs_azar100/que_empuja.png")
