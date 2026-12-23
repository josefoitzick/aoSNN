#!/usr/bin/env python3
"""Gráfico con cota superior e inferior (pedido del profesor, 22 dic 2026). Recursos limitados: población 20, 7500 generaciones.

  python3 analysis/figs_cotas.py            borrador con las cinco mezclas al azar que ya estaban corridas -> results/figs_azar100/cotas_borrador.png

Cota inferior: la misma mezcla, fija. Cota superior: la mejor mezcla fija conocida. Al medio, la uniforme. Lee ../../datos_tesis/indice.csv (los datos
locales, fuera del repositorio). Barras: promedio; línea: IC 95 % remuestreando corridas. En el borrador los brazos no comparten semillas y la cota
superior es la mejor entre unas 40 mezclas probadas (queda algo inflada): en la comparación definitiva se vuelve a medir con semillas nuevas.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

INK, TXT, BG, LIG, ORA = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8", "#D9661F"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
D = pd.read_csv("../../datos_tesis/indice.csv", low_memory=False); D = D[(D.redes == 20) & (D.generaciones == 7500)]; rng = np.random.default_rng(1)
SUP = {"hopper": [("F2C_hopper", "ini__sube_del_node")], "walker": [("F2C_walker", "ini__a5"), ("F2P20_walker", "fija_a5"), ("C3P20_walker", "alea5__fija")]}
SIN = {"hopper": 0.7, "walker": 0.3}                                    # red sin evolucionar, metros


def toma(*pares):
    x = pd.concat([D[(D.carpeta == c) & (D.brazo == b)] for c, b in pares]).drop_duplicates(["cluster", "semilla", "brazo"]).examen.to_numpy(float)
    return x


def ic(x):
    return np.percentile(x[rng.integers(0, len(x), (4000, len(x)))].mean(1), [2.5, 97.5])


def main():
    fig, axs = plt.subplots(1, 2, figsize=(12.6, 5.0), sharey=True)
    for ax, (r, nom) in zip(axs, (("hopper", "Hopper"), ("walker", "Walker2d"))):
        F = {k: toma((f"C3P20_{r}", f"alea{k}__fija"), (f"F2P20_{r}", f"fija_a{k}")) for k in range(1, 6)}; orden = sorted(F, key=lambda k: F[k].mean())
        sup, uni = toma(*SUP[r]), toma((f"F1P20_{r}", "ref_uniforme"), (f"F1N_{r}", "uni__fija")); w = 0.29
        lo, hi = ic(sup); ax.axhspan(lo, hi, color=INK, alpha=0.08, lw=0); ax.axhline(sup.mean(), color=INK, lw=1.6); ax.axhline(uni.mean(), color=TXT, lw=1.3, ls=(0, (2, 3)))
        for g, k in enumerate(orden):
            for i, (x, c) in enumerate(((F[k], LIG), (toma((f"F1N_{r}", f"a{k}__ap")), ORA), (toma((f"F2P20_{r}", f"crit4_a{k}")), INK))):
                p = g + (i - 1) * w
                if not len(x): ax.text(p, 0.35, "sin\ncorrer", ha="center", va="bottom", fontsize=8.5, color=TXT); continue
                ax.bar(p, x.mean(), w * 0.88, color=c, zorder=2); a, b = ic(x); ax.plot([p, p], [a, b], color="#8C95A3" if i == 2 else INK, lw=1.2, zorder=3)
                ax.text(p, 0.35, f"{x.mean():.1f}", ha="center", va="bottom", fontsize=10, color=INK if i == 0 else "white", zorder=4)
                print(f"{nom} aleatoria {k} {('fija', 'AOS sin estado', 'AOS con estado')[i]:15s} n {len(x):2d}  {x.mean():5.2f} [{a:.2f}, {b:.2f}]")
        ax.set_xticks(range(len(orden))); ax.set_xticklabels([f"mezcla\nal azar {k}" for k in orden], fontsize=11.5); ax.set_xlim(-0.55, 4.55); ax.set_ylim(0, 17); ax.tick_params(length=0)
        ax.set_title(nom, fontsize=16, color=INK, fontweight="bold", loc="left"); ax.yaxis.grid(True, color=TXT, alpha=0.12, lw=0.8); ax.set_axisbelow(True)
        ax.text(1.0, 1.025, f"cota superior {sup.mean():.1f} m   ·   uniforme {uni.mean():.1f} m", transform=ax.transAxes, ha="right", va="bottom", fontsize=12, color=TXT)
        print(f"{nom} cota superior n {len(sup)} {sup.mean():.2f} [{lo:.2f}, {hi:.2f}]; uniforme n {len(uni)} {uni.mean():.2f}; sin evolucionar {SIN[r]}")
    axs[0].set_ylabel("distancia en 8 s (m)", fontsize=12.5)
    h = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (LIG, ORA, INK)] + [plt.Line2D([], [], color=INK, lw=1.6), plt.Line2D([], [], color=TXT, lw=1.3, ls=(0, (2, 3)))]
    fig.legend(h, ["mezcla fija (cota inferior)", "AOS sin estado", "AOS con estado", "mejor mezcla fija conocida (cota superior)", "uniforme"], loc="upper center", ncol=5, frameon=False,
               fontsize=11.5, bbox_to_anchor=(0.5, 1.0), columnspacing=1.6, handlelength=1.6)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); os.makedirs("results/figs_azar100", exist_ok=True); fig.savefig("results/figs_azar100/cotas_borrador.png", dpi=170); print("results/figs_azar100/cotas_borrador.png")


if __name__ == "__main__":
    main()
