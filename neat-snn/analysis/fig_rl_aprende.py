#!/usr/bin/env python3
"""Qué aprendió el AOS con estado (metodología, sección 56): la tabla, casilla por casilla, y cuánto rinde cada tanda del entrenamiento.
  bash logs/trabajo/rl/trae_rl.sh; python3 analysis/fig_rl_aprende.py [q|sarsa]      en el notebook, después de traer las tablas y los exámenes de mullo
Escribe results/figs_azar100/rl_tabla_<algo>.png y rl_tandas.png. Descripción: lo que decide es la prueba en las 10 peores mezclas (analysis/rl_prueba.py)."""
import glob, os, re, sys; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OPS = "perturb_w reassign_w add_conn add_node toggle flip_polarity neuron_type i_offset tau del_conn del_node".split(); NOM = {"idp": ("Doble péndulo", "s"), "hopper": ("Hopper", "m"), "walker": ("Walker2d", "m")}
ES = dict(zip(OPS, "perturbar\npesos|reasignar\nun peso|agregar\nconexión|agregar\nneurona|apagar o\nprender conexión|invertir\nsigno|cambiar tipo\nde neurona|corriente\nbase|constante\nde tiempo|borrar\nconexión|borrar\nneurona".split("|")))
INK, TXT, BG, ORA, AZU, GRIS = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#1F5FA8", "#8E97A3"; algo = next((a for a in sys.argv[1:] if a in ("q", "sarsa")), "q")
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13.5, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False})
def tabla(f):
    L = open(f).read().split("\n"); i = next(k for k, l in enumerate(L) if l.startswith("tabla")); return np.array([[float(v) for v in l.split()] for l in L[i + 1: i + 10]])
def cual(r):
    """La tabla más nueva de ese robot: la final o la de la última tanda."""
    f = f"data/politica/rl/{algo}_{r}.txt"
    if os.path.exists(f): return f, "tabla final"
    g = sorted(glob.glob(f"data/politica/rl/{algo}_{r}_t?.txt")); return (g[-1], f"va en la tanda {g[-1][-5]} de 4") if g else (None, "")
C = {r: cual(r) for r in NOM}; R = [r for r in NOM if C[r][0]]; D = pd.read_csv("results/rl_decisiones.csv.gz") if os.path.exists("results/rl_decisiones.csv.gz") else None
if R:
    fig, axs = plt.subplots(1, len(R), figsize=(1.7 + 5.6 * len(R), 6.0), squeeze=False)
    for ax, r in zip(axs[0], R):
        f, q = C[r]; Q = tabla(f); V = np.zeros(9)
        if D is not None: d = D[(D.robot == r) & D.algo.isin(["azar", algo])]; V = np.bincount(np.digitize(d.neur, [1.25, 3], right=True) * 3 + np.digitize(d.conns, [.4, 1.5], right=True), minlength=9)
        for s in range(9):
            y, x = 2 - s // 3, s % 3; o = np.argsort(-Q[s]); vale = V[s] >= 50 or V.sum() == 0; ax.add_patch(plt.Rectangle((x + .03, y + .03), .94, .94, fc="#E4ECF5" if vale else "#EFEFEB", ec="none", zorder=1))
            ax.text(x + .5, y + .60, ES[OPS[o[0]]], ha="center", va="center", fontsize=14.5, color=AZU if vale else GRIS, fontweight="bold", zorder=3, linespacing=1.05); ax.text(x + .5, y + .19, f"{100 * V[s] / max(V.sum(), 1):.0f} % del tiempo" if V.sum() else "", ha="center", va="center", fontsize=11, color=TXT, zorder=3)
        ax.set_xlim(0, 3); ax.set_ylim(0, 3); ax.set_xticks([.5, 1.5, 2.5], ["pocas\n(menos de 0.4 veces)", "normales\n(0.4 a 1.5)", "muchas\n(más de 1.5)"]); ax.set_yticks([2.5, 1.5, .5], ["como al inicio\n(hasta 1.25 veces)", "más\n(hasta 3)", "muchas más"] if ax is axs[0][0] else ["", "", ""]); ax.tick_params(length=0); [ax.spines[k].set_visible(False) for k in ax.spines]
        ax.set_xlabel("conexiones de la red"); ax.set_title(NOM[r][0], loc="left", fontsize=18, color=INK, fontweight="bold", pad=26); ax.text(0, 3.06, q, fontsize=12.5, color=TXT, va="bottom")
    axs[0][0].set_ylabel("neuronas de la red"); fig.tight_layout(w_pad=2); s = f"results/figs_azar100/rl_tabla_{algo}.png"; fig.savefig(s, dpi=130); print(s)
else: print("todavía no hay tablas de", algo)
f = "results/rl_episodios.csv"
if os.path.exists(f):
    E = pd.read_csv(f); L = [r for r in NOM if len(E[(E.robot == r) & (E.algo == "azar")]) == 100]; ref = {"idp": (("repartir parejo", 15.4), ("Optuna", 36.4)), "hopper": (("Optuna", 11.5), ("repartir parejo", 12.6)), "walker": (("repartir parejo", 10.8),)}; COL = {"q": ("Q-learning", AZU), "sarsa": ("SARSA", "#4F7F6B"), "ppo": ("PPO", "#8A5FA8"), "gemelo": ("gemelo sin estado", GRIS)}
    if L:
        fig, axs = plt.subplots(1, len(L), figsize=(.8 + 6.4 * len(L), 5.0), squeeze=False)
        for ax, r in zip(axs[0], L):
            e = E[E.robot == r]; z = e[e.algo == "azar"].examen; ax.errorbar([0], [z.mean()], [z.std() / 10], fmt="o", ms=11, color=INK, lw=2, zorder=4); ax.text(-.22, z.mean(), f"{z.mean():.1f}", ha="right", va="center", color=INK, fontweight="bold"); fin = []
            for a, (nom, col) in COL.items():
                g = e[e.algo == a].groupby("tanda").examen.agg(["count", "mean", "std"]); g = g[g["count"] == 40]
                if not len(g): continue
                ax.errorbar([0, *g.index], [z.mean(), *g["mean"]], [0, *(g["std"] / 40 ** .5)], fmt="-o", ms=9, lw=2.4, color=col, zorder=5); fin.append((g["mean"].iloc[-1], g.index[-1], nom, col))
            alto = 45 if r == "idp" else 17; pos = []
            for m, x, nom, col in sorted(fin): y = max([m] + [p + .055 * alto for p in pos]); pos.append(y); ax.text(6.75, y, f"{nom} {m:.1f}", va="center", color=col, fontweight="bold", clip_on=False)      # nombres al margen, sin pisarse
            for nom, v in ref[r]: ax.axhline(v, color=TXT, lw=1.4, ls=(0, (5, 3)), zorder=1); ax.text(6.4, v, f"{nom} {v:.1f} {NOM[r][1]}", ha="right", va="bottom" if (nom, r) != ("Optuna", "hopper") else "top", fontsize=12)
            ax.set_xlim(-1.05, 6.5); ax.set_xticks(range(0, 7), ["al azar", *range(1, 7)]); ax.set_ylim(0, 45 if r == "idp" else 17); ax.set_xlabel("tanda de entrenamiento"); ax.set_ylabel("segundos en pie (de 50)" if r == "idp" else "metros recorridos"); ax.grid(axis="y", color="#E3E3DE", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0); ax.set_title(NOM[r][0], loc="left", fontsize=18, color=INK, fontweight="bold", pad=12)
        fig.tight_layout(w_pad=2.5); fig.savefig("results/figs_azar100/rl_tandas.png", dpi=130); print("results/figs_azar100/rl_tandas.png"); print(E.groupby(["robot", "algo", "tanda"]).examen.agg(["count", "mean"]).round(1).to_string())
