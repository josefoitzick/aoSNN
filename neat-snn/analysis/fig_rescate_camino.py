#!/usr/bin/env python3
"""La carrera entera del rescate: media corrida con la mezcla mala y, desde la generación 3750, cada forma de seguir (docs/metodologia-aos.md, sección 59, «Lectura del camino»).
  python3 analysis/fig_rescate_camino.py ["título" ["segunda línea"]]     lee results/rescate59_camino.csv y results/rescate59_antes.csv (rescate_camino.py exportar) -> results/figs_azar100/rescate59_camino.png
  python3 analysis/fig_rescate_camino.py inventado carpeta                lo mismo con datos inventados, con un aviso sobre la figura
Cada línea es el promedio de las 10 mezclas (12 poblaciones por mezcla) del nivel del mejor de la población en 20 episodios reservados, suavizado con cinco medidas (375 generaciones). Línea de arriba: empezar de nuevo con la mejor mezcla conocida."""
import os, sys; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, pandas as pd, lee_rescate as L, rescate_camino as C, genera_prueba as G
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; EST = dict(q=("AOS con estado (Q-learning)", "#1F5FA8", 3.4, "-"), reparar=("mezcla fija que repara", "#5A6675", 2.2, "-"), gemelo=("el mismo, sin mirar la red", "#7FA6CF", 2.2, "-"), optuna=("mezcla de Optuna", "#4F7F6B", 2.2, "-"), parejo=("repartir parejo", "#8E97A3", 2.2, "-"), ap=("AOS sin estado (AP)", "#D9661F", 3.4, "-"), seguir=("seguir con la mezcla mala", "#B4BAC3", 2.2, "-"))
inv = len(sys.argv) > 2 and sys.argv[1] == "inventado"
if inv:
    f = dict(seguir=.02, parejo=.35, ap=.3, q=.65, gemelo=.55, reparar=.65, optuna=.5); t = dict(seguir=9000, parejo=2200, ap=2200, q=900, gemelo=1650, reparar=1500, optuna=2500); D = C.inventa("idp", f, np.random.default_rng(1), t); H = pd.DataFrame([("idp", w, f"m{k:03d}", s, g, 1.5 + .3 * np.sin(g + k)) for w in (1, 2) for k in range(10) for s in G.SEM[w] for g in range(375, 3751, 375)], columns="robot vuelta mezcla poblacion gen nivel".split())
else: D, H = pd.read_csv(C.SALE), pd.read_csv(C.ANTES)
D = D[D.version.isin([0, 1])]; R = [r for r in L.ROB if (D.robot == r).any()]; assert R, "ningún robot completo"; K = [f"g{g}" for g in C.GENS]
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "text.color": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.edgecolor": "#C9CDD3", "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
fig, ax = plt.subplots(1, len(R), figsize=(8.6 * len(R) + 3.2, 6.6), squeeze=False); W = 8.6 * len(R) + 3.2; fig.subplots_adjust(left=.95 / W, right=1 - 3.3 / W, top=.77, bottom=.12, wspace=.5)
for a, r in zip(ax[0], R):
    d, N, u = D[D.robot == r], L.SANO[r][0], L.UN[r]; h = H[H.robot == r].groupby(["mezcla", "gen"]).nivel.mean().groupby("gen").mean(); a.plot(h.index, h, color=EST["seguir"][1], lw=2.2); y0 = float(h.iloc[-1]); fin = []
    for b, (nom, col, lw, ls) in EST.items():
        x = d[d.brazo == b]
        if not len(x): continue
        y = x.groupby("mezcla")[K].mean().mean().to_numpy(); y = np.r_[y0, y]; s = np.array([y[max(0, i - 4):i + 1].mean() for i in range(len(y))]); g = [G.GEN0] + C.GENS; a.plot(g, s, color=col, lw=lw, ls=ls, zorder=4 if b in ("q", "ap") else 3, solid_capstyle="round"); fin.append([s[-1], s[-1], nom, col, b])
    fin.sort(); alto = 1.15 * N; sep = alto * .062
    for i in range(1, len(fin)): fin[i][1] = max(fin[i][1], fin[i - 1][1] + sep)
    for y, yt, nom, col, b in fin: a.annotate(f"{nom}, {y:.0f} {u}" if r == "idp" else f"{nom}, {y:.1f} {u}", (7500, y), xytext=(7640, yt), fontsize=13.5, color=col if b in ("q", "ap") else TXT, fontweight="bold" if b in ("q", "ap") else "normal", va="center", annotation_clip=False, arrowprops=dict(arrowstyle="-", color="#C9CDD3", lw=.8) if abs(yt - y) > sep * .3 else None)
    a.axhline(N, color=INK, lw=1.3, ls=(0, (5, 3)), zorder=1); a.text(60, N + alto * .012, f"una corrida sana llega a {N:.0f} {u}" if r == "idp" else f"una corrida sana llega a {N:.1f} {u}", fontsize=12.5, color=INK, va="bottom"); a.axvline(G.GEN0, color="#C9CDD3", lw=1.2, zorder=0); a.text(G.GEN0 - 70, alto * .60, "aquí se cambia\nde método", ha="right", va="center", fontsize=12.5, color=TXT); a.text(G.GEN0 - 70, y0 + alto * .045, "media corrida con la mezcla mala", ha="right", va="bottom", fontsize=12.5, color=TXT)
    a.set_xlim(0, 7500); a.set_ylim(0, alto); a.set_xticks(range(0, 7501, 1875)); a.grid(axis="y", color="#E3E3DE", lw=.8); a.set_axisbelow(True); a.tick_params(length=0); a.set_xlabel("generación"); a.set_ylabel("segundos en pie (de 50)" if r == "idp" else "metros recorridos"); a.set_title(dict(idp="Doble péndulo", hopper="Hopper", walker="Walker2d")[r], loc="left", fontsize=17, color=INK, fontweight="bold", pad=10)
T = [x for x in sys.argv[1:] if not inv]; fig.text(.18 / W, .935, T[0] if T else "Rescatar una corrida que iba mal", fontsize=22, color=INK, fontweight="bold"); fig.text(.18 / W, .875, T[1] if len(T) > 1 else "Promedio de 120 redes dañadas por las 10 peores mezclas, seguidas de cada forma.", fontsize=14.5, color=TXT)
if inv: fig.text(.5, .5, "DATOS INVENTADOS", fontsize=46, color="#C0392B", alpha=.25, ha="center", va="center", rotation=18)
sal = os.path.join(sys.argv[2], "rescate59_camino.png") if inv else "results/figs_azar100/rescate59_camino.png"; fig.savefig(sal, dpi=110); print("->", sal)
