#!/usr/bin/env python3
"""Las cien configuraciones de NEAT al azar, solas y con cada AOS encima, entre las dos cotas (docs/metodologia-aos.md, sección 55). Es el gráfico para explicar; los números que deciden los da conf_robot.py leer.

  python3 analysis/fig_conf_robot.py [inventado]     results/figs_azar100/conf_robot_<robot>.png por cada robot completo (SALIDA=<carpeta> para otra carpeta; obligatorio con datos inventados)

Un punto por configuración, una corrida cada uno. El orden sale de la configuración sola, así que las de la izquierda se ven algo peores de lo que son; el promedio de las cien no tiene ese sesgo.
"""
import csv, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from azar100_lectura import SIN_EVOLUCIONAR
from conf_robot import CSV, NOM, ROB, inventa, tabla
from nivel_sano import NUEVO, SANO
inv = sys.argv[1:] == ["inventado"]; F = inventa("gana", np.random.default_rng(1)) if inv else list(csv.DictReader(open(CSV))); E = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]; est = E[0] if len(E) == 2 and not inv else "mantiene"
if inv and "SALIDA" not in os.environ: sys.exit("con datos inventados hay que dar SALIDA=<carpeta>")
INK, TXT, BG, GRIS, VER, AZU, NAR = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8", "#4F7F6B", "#1F5FA8", "#C8702A"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
for r, (nr, _, u, *_) in ROB.items():
    D, B, falta = tabla(F, r, est)
    if falta or (r not in NUEVO and not inv): print(f"{nr}: sin figura. Falta: " + ("; ".join(falta) or "el nivel sano con 40 semillas")); continue
    V = {b: {k: float(l["examen"]) for k, l in D[b].items()} for b in ("sola", "ap", est)}; K = sorted(V["sola"], key=V["sola"].get); x = np.array([V["sola"][k] for k in K]); k = np.arange(1, 101); aba, arr = SIN_EVOLUCIONAR[r], SANO[r]; t = max(max(v.values()) for v in V.values()) * 1.14
    fig, axs = plt.subplots(1, 2, figsize=(14.4, 5.6), sharey=True)
    for ax, b, c in zip(axs, ("ap", est), (NAR, AZU)):
        y = np.array([V[b][q] for q in K]); ax.vlines(k, x, y, color=np.where(y >= x, c, GRIS), lw=1, alpha=.25, zorder=2); ax.scatter(k, x, s=32, color=GRIS, edgecolor=BG, lw=.7, zorder=3); ax.scatter(k, y, s=38, color=c, edgecolor=BG, lw=.7, zorder=4)
        ax.axhline(arr, color=VER, lw=2, ls=(0, (5, 3)), zorder=1); ax.axhline(aba, color=TXT, lw=1.6, ls=(0, (5, 3)), zorder=1)
        ax.set_title("Con el " + NOM[b][0].replace(" (AP)", ""), loc="left", fontsize=17, color=INK, fontweight="bold", pad=30); ax.text(0, 1.03, f"{x.mean():.1f} {u} → {y.mean():.1f} {u} en promedio", transform=ax.transAxes, color=TXT, fontsize=14)
        ax.set_ylim(0, t); ax.set_xlim(-1, 102); ax.set_xticks([1, 25, 50, 75, 100]); ax.grid(axis="y", color="#E3E3DE", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0); ax.set_xlabel("las 100 configuraciones de NEAT al azar, de peor a mejor")
    axs[1].text(101, aba, f"red sin evolucionar: {aba:.1f} {u}", va="bottom", ha="right", color=TXT, fontsize=12.5)
    axs[0].text(1, t * .995, f"NEAT bien configurado{', con la mezcla de Optuna' if r == 'idp' else ''}: {arr:.1f} {u}", va="top", ha="left", color=VER, fontsize=13.5); axs[0].set_ylabel("segundos en pie (de 50)" if r == "idp" else "metros recorridos")
    fig.legend([plt.Line2D([], [], marker="o", ls="", ms=8, color=c) for c in (GRIS, NAR, AZU)], ["la configuración sola", "con el AOS sin estado", "con el AOS con estado simple"], loc="upper center", ncol=3, frameon=False, fontsize=14)
    fig.tight_layout(w_pad=2.5, rect=(0, 0, 1, .94)); s = f"{os.environ.get('SALIDA', 'results/figs_azar100')}/conf_robot_{r}.png"; os.makedirs(os.path.dirname(s), exist_ok=True); fig.savefig(s, dpi=140); plt.close(fig); print(s)
