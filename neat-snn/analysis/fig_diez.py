#!/usr/bin/env python3
"""¿Qué tienen de distinto las 10 peores mezclas de cada robot? (docs/notes/autoresearch-aos.md, 23 dic 2026, 23:40). Descripción, sin regla escrita antes.  python3 analysis/fig_diez.py
Cuántos hijos, de cada 100, recibe cada operador en las 10 peores y en las otras 90 (data/rates/azar100_<robot>_peores10.txt). Lleno: la diferencia no sale eligiendo 10 mezclas cualesquiera (permutaciones, 95 %, corregido por los 11 operadores).
Escribe results/diez_peores.csv y results/figs_azar100/diez_peores.png. Un robot sin su lista definitiva no se dibuja."""
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
OPS = "perturb_w reassign_w add_conn add_node toggle flip_polarity neuron_type i_offset tau del_conn del_node".split(); NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}
ES = dict(zip(OPS, "perturbar pesos|reasignar un peso|agregar conexión|agregar neurona|apagar o prender conexión|invertir signo|cambiar tipo de neurona|corriente base|constante de tiempo|borrar conexión|borrar neurona".split("|"))); rng = np.random.default_rng(0)
M = {l.split()[0]: np.array([float(v) for v in l.split()[1].split(",")]) for l in open("data/rates/azar100.txt") if l.startswith("m")}; mz = sorted(M); X = 100 * np.array([M[m] for m in mz]); F = []; T = pd.read_csv("results/azar100_tamano.csv")
R = [r for r in NOM if os.path.exists(f"data/rates/azar100_{r}_peores10.txt")]; N = 20000; pm = np.array([rng.permutation(100)[:10] for _ in range(N)])
D = X[pm].mean(1); D = D - (X.sum(0) - 10 * D) / 90; s = D.std(0); tope = np.quantile(np.abs(D / s).max(1), .95)      # diferencia que da elegir 10 mezclas cualesquiera
for r in R:
    L = open(f"data/rates/azar100_{r}_peores10.txt").read().split(); I = np.array([m in L for m in mz]); a, b = X[I].mean(0), X[~I].mean(0); z = (a - b) / s; F += [(r, OPS[i], round(a[i], 1), round(b[i], 1), round(a[i] - b[i], 1), bool(abs(z[i]) > tope)) for i in range(11)]
    t = T[(T.robot == r) & T.semilla.isin([801, 802])].groupby("mezcla")[["neuronas", "conexiones"]].median(); d = t.loc[L]; o = t.drop(L)
    c = lambda x: f"más de 1.5 veces las neuronas {int((x.neuronas > 1.5).sum())}, menos de la mitad de las conexiones {int((x.conexiones < .5).sum())}, conservan el tamaño {int(((x.neuronas <= 1.5) & x.conexiones.between(.5, 2)).sum())}"
    print(f"{NOM[r]}: las 10 peores: {c(d)}\n{'':{len(NOM[r])}s}  las otras 90: {c(o)}")
T = pd.DataFrame(F, columns="robot operador peores otras diferencia fuera_del_azar".split()); T.to_csv("results/diez_peores.csv", index=False); print(T.pivot(index="operador", columns="robot", values=["diferencia", "fuera_del_azar"]).reindex(OPS).to_string())
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG, ORA, GRIS = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#8E97A3"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13.5, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": INK, "text.color": TXT, "axes.labelcolor": TXT, "figure.facecolor": BG, "axes.facecolor": BG})
orden = list(T.groupby("operador").diferencia.mean().sort_values().index); fig, axs = plt.subplots(1, len(R), figsize=(3.2 + 4.7 * len(R), 6.2), sharey=True, sharex=True, squeeze=False)
for ax, r in zip(axs[0], R):
    t = T[T.robot == r].set_index("operador").reindex(orden)
    for y, (p, q, f) in enumerate(zip(t.peores, t.otras, t.fuera_del_azar)):
        ax.plot([q, p], [y, y], color=ORA if f else "#D5D8DC", lw=5 if f else 3, solid_capstyle="round", zorder=1); ax.plot(q, y, "o", ms=9, color=GRIS, mec=BG, mew=1.4, zorder=3); ax.plot(p, y, "o", ms=12, color=ORA if f else BG, mec=ORA, mew=2, zorder=4)
        if f: ax.text(p + 1.6 * np.sign(p - q), y, f"{p:.0f} %", va="center", ha="left" if p > q else "right", color=ORA, fontweight="bold", fontsize=15); ax.text(q - 1.3 * np.sign(p - q), y, f"{q:.0f} %", va="center", ha="right" if p > q else "left", color=TXT, fontsize=13)
    ax.set_title(NOM[r], loc="left", fontsize=18, color=INK, fontweight="bold", pad=14); ax.set_yticks(range(11), [ES[o] for o in orden]); ax.set_xlim(-1.5, 38); ax.set_xticks([0, 10, 20, 30]); ax.set_ylim(-.6, 10.6); ax.grid(axis="x", color="#E3E3DE", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0); ax.set_xlabel("de cada 100 hijos, cuántos recibe"); [ax.spines[k].set_visible(False) for k in ax.spines]
h = [plt.Line2D([], [], marker="o", ls="", ms=12, color=ORA), plt.Line2D([], [], marker="o", ls="", ms=9, color=GRIS)]
fig.legend(h, ["las 10 peores mezclas", "las otras 90"], loc="upper right", ncol=2, frameon=False, fontsize=14, bbox_to_anchor=(.99, 1.0)); fig.tight_layout(rect=(0, 0, 1, .95), w_pad=2); fig.savefig("results/figs_azar100/diez_peores.png", dpi=130); print("results/figs_azar100/diez_peores.png")
