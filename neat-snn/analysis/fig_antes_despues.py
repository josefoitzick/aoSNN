#!/usr/bin/env python3
"""¿Importa con qué mezcla se parte? Un punto por mezcla de partida: a la derecha, lo que rinde fija; hacia arriba, lo que rinde con un AOS encima.
Sobre la diagonal, el AOS mejora la partida; una nube plana quiere decir que da lo mismo con qué mezcla se parta.
Recursos limitados, 10 semillas por punto y las mismas a los dos lados. AOS sin estado (AP): xi, semillas 701-710 (F1N_*, C3P20_*). AOS con estado (crítico de 4
variables): mullo, 711-720 (F2P20_*, F1P20_*). Lee ../../datos_tesis/indice.csv. Uso (desde neat-snn/): python3 analysis/fig_antes_despues.py [salida.png]"""
import collections, csv, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INK, TXT, BG, LIG, ORA = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8", "#D9661F"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
SAL = sys.argv[1] if len(sys.argv) > 1 else "results/figs_azar100/antes_despues_borrador.png"
D = collections.defaultdict(dict)
for r in csv.DictReader(open("../../datos_tesis/indice.csv", encoding="utf-8")):
    if r["examen"] and r["redes"] == "20": D[r["carpeta"].split("/")[0], r["brazo"], r["cluster"]][int(r["semilla"])] = float(r["examen"])
PART = {"uni": "uniforme", "opt": "Optuna", "a1": "azar 1", "a2": "azar 2", "a3": "azar 3", "a4": "azar 4", "a5": "azar 5"}


def par(A, B, S):
    A, B = ({s: D[k][s] for s in S if s in D[k]} for k in (A, B)); return (np.mean(list(A.values())), np.mean(list(B.values()))) if len(A) == len(B) == len(S) else None


fig, axs = plt.subplots(1, 3, figsize=(13, 5.3))
for ax, (r, nom, un, top) in zip(axs, (("idp", "Doble péndulo", "s de 50", 45), ("hopper", "Hopper", "m en 8 s", 18), ("walker", "Walker2d", "m en 8 s", 18))):
    P = {"ap": {}, "crit": {}}
    for p in PART:
        a = par((f"F1N_{r}", f"{p}__fija", "xi") if p in ("uni", "opt") else (f"C3P20_{r}", f"alea{p[1]}__fija", "xi"), (f"F1N_{r}", f"{p}__ap", "xi"), range(701, 711))
        ref = {"uni": "ref_uniforme", "opt": "ref_optuna20"}.get(p); c = par((f"F1P20_{r}", ref, "mullo") if ref else (f"F2P20_{r}", f"fija_{p}", "mullo"), (f"F2P20_{r}", f"crit4_{p}", "mullo"), range(711, 721))
        if a: P["ap"][p] = a
        if c: P["crit"][p] = c
    ax.plot([0, top], [0, top], color=LIG, lw=1.5, ls=(0, (5, 4)), zorder=1); ax.text(top * 0.36, top * 0.33, "igual que sin AOS", rotation=45, rotation_mode="anchor", ha="center", va="top", fontsize=11, color=TXT)
    for k, c, m, n in (("ap", ORA, "o", "AOS sin estado"), ("crit", INK, "D", "AOS con estado")):
        X = np.array(list(P[k].values())); ax.scatter(X[:, 0], X[:, 1], s=80 if m == "o" else 62, color=c, marker=m, edgecolor=BG, linewidth=1.5, zorder=3, label=n)
        print(f"{nom:14s} {n}: " + "  ".join(f"{PART[p]} {x:.1f}→{y:.1f}" for p, (x, y) in P[k].items()) + f"   | fija de {X[:, 0].min():.1f} a {X[:, 0].max():.1f}; con AOS, de {X[:, 1].min():.1f} a {X[:, 1].max():.1f}")
    ax.set_xlim(0, top); ax.set_ylim(0, top); ax.set_aspect("equal"); ax.set_title(nom, color=INK, fontsize=16, loc="left"); ax.set_xlabel(f"mezcla de partida, fija ({un})"); ax.grid(color="#E3E1DA", lw=0.8); ax.set_axisbelow(True)
axs[0].set_ylabel("la misma mezcla, con un AOS encima"); h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=13); fig.tight_layout(rect=(0, 0.08, 1, 1))
os.makedirs(os.path.dirname(SAL) or ".", exist_ok=True); fig.savefig(SAL, dpi=130); print(SAL)
