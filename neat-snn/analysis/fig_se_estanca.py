#!/usr/bin/env python3
"""Las mezclas que inflan la red dejan de mejorar (docs/notes/autoresearch-aos.md, 23 dic 2026). Descripción con corridas viejas, sin regla: fase 1, recursos limitados, 20 redes por 7500 generaciones, 20 semillas por línea.

  python3 analysis/fig_se_estanca.py [carpeta con F1P20_<robot>]      por defecto ../../datos_tesis/corridas/mullo; escribe results/figs_azar100/se_estanca.png y results/se_estanca.csv
Nivel = el mejor de cada generación en 20 episodios que la evolución no vio (cada 375 generaciones), promedio de las semillas y de tres sondas seguidas. Neuronas = tamaño medio de la población al final (mediana de las semillas).
"""
import glob, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else "../../datos_tesis/corridas/mullo"; P = {"idp": 187, "hopper": 125, "walker": 125}; E = {"idp": "mjidp", "hopper": "mjhopper_h0", "walker": "mjwalker_h0"}
NOM = {"idp": ("Doble péndulo", "segundos en pie"), "hopper": ("Hopper", "metros"), "walker": ("Walker2d", "metros")}; BR = {"ref_uniforme": "uniforme", "ref_defecto": "NEAT estándar", "ref_pesos": "cargada a los pesos"}


def lee(r, b, a, col):
    T = {}
    for f in sorted(glob.glob(f"{D}/F1P20_{r}/{E[r]}/{b}/s*/{a}")): t = pd.read_csv(f).drop_duplicates("gen", keep="last"); T[int(f.split("/s")[-1].split("/")[0])] = t.set_index("gen")[col]
    return pd.DataFrame(T)


C, N, F = {}, {}, []
for r in NOM:
    c = {b: lee(r, b, "test.csv", "probe_gen_best") / P[r] for b in BR}; s = sorted(set.intersection(*(set(x.columns) for x in c.values()))); assert len(s) == 20, (r, len(s))
    for b in BR:
        C[r, b] = c[b][s].rolling(3, center=True, min_periods=2).mean().mean(axis=1); n = lee(r, b, "gen.csv", "mean_neurons")[s]; N[r, b] = (n.iloc[0].median(), n.iloc[-1].median()); x = c[b][s]; k = x.index.to_numpy(); m = lambda g: x.iloc[np.argsort(abs(k - g))[:3]].mean()
        F.append((r, BR[b], 20, round(m(3750).mean(), 2), round(m(7500).mean(), 2), round(100 * (m(7500).mean() / m(3750).mean() - 1), 1), round(N[r, b][1])))
T = pd.DataFrame(F, columns="robot mezcla semillas nivel_g3750 nivel_g7500 mejora_pct neuronas_final".split()); T.to_csv("results/se_estanca.csv", index=False); print(T.to_string(index=False))

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; COL = {"ref_uniforme": "#14213D", "ref_defecto": "#D9661F", "ref_pesos": "#6F9DCC"}
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
fig, ax = plt.subplots(1, 3, figsize=(17.5, 5.2)); fig.subplots_adjust(left=.03, right=.872, top=.84, bottom=.13, wspace=.66)
for x, r in zip(ax, NOM):
    fin = {b: float(C[r, b].iloc[-1]) for b in BR}; top = max(v.max() for (q, _), v in C.items() if q == r) * 1.12; y = dict(fin); o = sorted(BR, key=lambda b: fin[b]); sep = .115 * top
    for a, b in zip(o, o[1:]):
        if y[b] - y[a] < sep: y[b] = y[a] + sep
    for b in BR:
        c = C[r, b]; x.plot(c.index, c, color=COL[b], lw=2.6, solid_capstyle="round"); x.plot(c.index[-1], c.iloc[-1], "o", ms=8, color=COL[b], mec=BG, mew=1.4)
        x.annotate(f"{BR[b]}\n", (c.index[-1], y[b]), xytext=(11, -9), textcoords="offset points", va="center", fontsize=13.5, color=INK, fontweight="bold", annotation_clip=False, linespacing=1.15)
        x.annotate(f"\n{N[r, b][1]:.0f} neuronas", (c.index[-1], y[b]), xytext=(11, -7), textcoords="offset points", va="center", fontsize=12.5, color=TXT, annotation_clip=False, linespacing=1.15)
    x.set_title(NOM[r][0], loc="left", fontsize=17, color=INK, fontweight="bold"); x.text(0, 1.0, f"{NOM[r][1]}; la red parte con {N[r, 'ref_uniforme'][0]:.0f} neuronas", transform=x.transAxes, fontsize=12.5, va="bottom"); x.set_title(NOM[r][0], loc="left", fontsize=17, color=INK, fontweight="bold", pad=24)
    x.set_ylim(0, top); x.set_xlim(0, 7600); x.set_xticks([0, 2500, 5000, 7500], ["0", "2500", "5000", "7500"]); x.set_xlabel("generaciones"); x.grid(axis="y", color="#E3E3DE", lw=.8); x.set_axisbelow(True); x.tick_params(length=0)
fig.savefig("results/figs_azar100/se_estanca.png", dpi=130); print("results/figs_azar100/se_estanca.png")
