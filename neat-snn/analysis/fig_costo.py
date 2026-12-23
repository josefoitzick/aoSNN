#!/usr/bin/env python3
"""¿Cuánto trabaja la red final de cada método? (docs/notes/autoresearch-aos.md, punto 27 de «Por qué tiene sentido mirar el tamaño de la red»). Recursos limitados (20 redes, 7500 generaciones), corridas viejas ya leídas.
Trabajo = eventos de sinapsis por segundo de robot: cada impulso llega a todas las conexiones activas que salen de su neurona. Los cuenta analysis/costo_red.cpp repitiendo al campeón en 5 episodios nuevos.

  python3 analysis/fig_costo.py      tabla, razones con intervalo y results/figs_azar100/costo_red.png
"""
import os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
rng = np.random.default_rng(27); d = pd.read_csv("results/costo_red/corridas_viejas.csv")
ROB = {"idp": ("Péndulo doble", "s"), "hopper": ("Hopper", "m"), "walker": ("Walker2d", "m")}
MET = {"NEAT estándar": (("F1P20", "ref_defecto"), "#8A8F98", "s"), "AOS sin estado (AP)": (("F1N", "uni__ap"), "#1F5FA8", "o"), "AOS con estado (árboles)": (("F2P20", "crit4_uni"), "#D9661F", "o"), "mezcla de Optuna": (("F1P20", "ref_optuna20"), "#14213D", "D"), "mezcla uniforme": (("F1P20", "ref_uniforme"), "#B9A15A", "^")}
def saca(r, m): (c, b) = MET[m][0]; return d[(d.robot == r) & (d.campana == c) & (d.brazo == b)]
def ic(v, f): v = np.asarray(v, float); return np.percentile(f(v[rng.integers(0, len(v), (10000, len(v)))], axis=1), [2.5, 97.5])
INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 3, figsize=(16, 5.8))
for x, (r, (nom, u)) in zip(ax, ROB.items()):
    print(f"\n{nom}"); base = saca(r, "NEAT estándar")
    for m, (_, col, mk) in MET.items():
        t = saca(r, m)
        if t.empty: continue
        e, ex = t.eventos_por_s.median(), t.examen.mean(); a, b = ic(t.eventos_por_s, np.median), ic(t.examen, np.mean)
        k = 10000; q = np.median(base.eventos_por_s.values[rng.integers(0, len(base), (k, len(base)))], axis=1) / np.median(t.eventos_por_s.values[rng.integers(0, len(t), (k, len(t)))], axis=1); lo, hi = np.percentile(q, [2.5, 97.5])
        print(f"  {m:26s} n {len(t):2d}  {ex:5.1f} {u} [{b[0]:.1f}, {b[1]:.1f}]   neuronas {t.neuronas.median():5.0f}  conexiones {t.conexiones_activas.median():5.0f}   eventos/s {e:7.0f} [{a[0]:.0f}, {a[1]:.0f}]   estándar / éste {base.eventos_por_s.median() / e:5.1f} [{lo:.1f}, {hi:.1f}]")
        x.plot(a, [ex, ex], color=col, lw=1.6, alpha=.55, zorder=2); x.plot([e, e], b, color=col, lw=1.6, alpha=.55, zorder=2); x.scatter([e], [ex], s=150, color=col, marker=mk, edgecolors=BG, linewidths=1.8, zorder=3, label=m)
    x.set_xscale("log"); x.set_ylim(0, None); x.grid(True, color="#E3E3DE", lw=.8); x.set_axisbelow(True); x.tick_params(length=0, which="both"); x.set_title(nom, loc="left", color=INK, fontweight="bold", fontsize=17)
    lo, hi = {"idp": (600, 2.2e4), "hopper": (2200, 6e4), "walker": (1.1e4, 1.1e5)}[r]; x.set_xlim(lo, hi); T = [v for v in (1000, 3000, 10000, 30000, 100000) if lo <= v <= hi]; x.set_xticks(T); x.set_xticklabels([f"{v // 1000} mil" for v in T]); x.minorticks_off()
    x.set_xlabel("sinapsis activadas por segundo"); x.set_ylabel("examen (s)" if u == "s" else "examen (m)"); x.yaxis.set_major_locator(plt.MaxNLocator(5))
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=5, frameon=False, fontsize=14, handletextpad=.3, columnspacing=2.0); fig.tight_layout(rect=(0, .07, 1, 1)); fig.savefig("results/figs_azar100/costo_red.png", dpi=125); print("\nresults/figs_azar100/costo_red.png")
