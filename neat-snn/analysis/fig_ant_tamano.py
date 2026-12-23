#!/usr/bin/env python3
"""Ant, el robot que no se usó para nada de la explicación del tamaño: neuronas y conexiones calculadas sin correr el robot (NEAT con el puntaje al azar) contra las de verdad, a media corrida
(docs/notes/autoresearch-aos.md, punto 25). Datos: results/ant_tamano/{sin_robot,redes_mullo,redes_xi}.csv.

  python3 analysis/fig_ant_tamano.py     tabla y results/figs_azar100/ant_tamano.png
"""
import os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
P = pd.read_csv("results/ant_tamano/sin_robot.csv"); R = pd.concat([pd.read_csv(f"results/ant_tamano/redes_{m}.csv") for m in ("mullo", "xi")]); R["mezcla"] = R.mezcla.replace("uni__fija", "ref_uniforme"); R = R.dropna(subset=["n_g3750"])
QUIEN = {"ref_uniforme": "uniforme", "ref_defecto": "estándar", "ref_pesos": "pesos", "ref_estructura": "estructura", "opt__fija": "Optuna"} | {f"alea{k}__fija": f"aleatoria {k}" for k in range(1, 6)}
gm = lambda v: float(np.exp(np.mean(np.log(v))))                                                   # noqa: E731  (media geométrica: son tamaños que se multiplican)
rng = np.random.default_rng(0); T = []
for m, q in QUIEN.items():
    p, r = P[P.mezcla == m], R[R.mezcla == m]; r = r.drop_duplicates("semilla") if m != "ref_uniforme" else r; T.append([q, len(r)] + [f(v) for v, f in ((p.neuronas, gm), (r.n_g3750, gm), (p.conexiones, gm), (r.c_g3750, gm))] + [r.n_g3750.min(), r.n_g3750.max(), r.c_g3750.min(), r.c_g3750.max()])
T = pd.DataFrame(T, columns="mezcla corridas n_calc n_real c_calc c_real n1 n2 c1 c2".split()); print(T.round(0).to_string(index=False))
for a, b in (("n", "neuronas"), ("c", "conexiones")):
    x, y = np.log(T[a + "_calc"]), np.log(T[a + "_real"]); e = np.abs(np.exp(y - x) - 1); print(f"{b}: correlación (logaritmos) {np.corrcoef(x, y)[0, 1]:.3f}, error típico {100 * e.median():.0f} %, el mayor {100 * e.max():.0f} %")
INK, TXT, BG, ORA = "#14213D", "#4A5568", "#F7F6F2", "#D9661F"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False, "text.color": TXT})
fig, ax = plt.subplots(1, 2, figsize=(12.6, 6))
for x, (a, nom, lo, hi, tk, ver) in zip(ax, (("n", "Neuronas", 55, 800, (70, 140, 280, 560), {"estándar": (-10, 6, "right"), "estructura": (10, -6, "left"), "aleatoria 3": (-10, 4, "right"), "aleatoria 2": (10, -6, "left")}),
                                             ("c", "Conexiones", 18, 3000, (50, 200, 864, 2000), {"aleatoria 1": (10, -4, "left"), "aleatoria 3": (-10, 4, "right"), "estándar": (10, -6, "left")}))):
    x.set_xscale("log"); x.set_yscale("log"); x.plot([lo, hi], [lo, hi], color=TXT, lw=1.2, ls=(0, (4, 4)), alpha=.6, zorder=1)
    x.vlines(T[a + "_calc"], T[a + "1"], T[a + "2"], color=ORA, lw=1.6, alpha=.45, zorder=2); x.scatter(T[a + "_calc"], T[a + "_real"], s=74, color=ORA, edgecolors=BG, linewidths=1.4, zorder=3)
    for q, (dx, dy, al) in ver.items(): r = T[T.mezcla == q].iloc[0]; x.annotate(q, (r[a + "_calc"], r[a + "_real"]), (dx, dy), textcoords="offset points", ha=al, va="center", fontsize=12.5)
    ini = {"n": 70, "c": 864}[a]; x.axhline(ini, color=INK, lw=1, alpha=.35, zorder=0); x.text(hi * .97, ini * .97, f"red inicial: {ini}", ha="right", va="top", fontsize=11.5, color=INK)
    x.set_xlim(lo, hi); x.set_ylim(lo, hi); x.set_xticks(tk, [str(t) for t in tk]); x.set_yticks(tk, [str(t) for t in tk]); x.minorticks_off(); x.set_aspect("equal"); x.grid(True, color=TXT, alpha=.12); x.set_axisbelow(True); x.tick_params(length=0)
    x.set_title(nom, loc="left", color=INK, fontweight="bold", fontsize=17); x.set_xlabel("calculadas sin correr el robot"); x.set_ylabel("medidas en Ant, a media corrida")
fig.tight_layout(); fig.savefig("results/figs_azar100/ant_tamano.png", dpi=130); print("results/figs_azar100/ant_tamano.png")
