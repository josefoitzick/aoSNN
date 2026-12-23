#!/usr/bin/env python3
"""Las 10 peores mezclas al azar, el gráfico para explicar (docs/metodologia-aos.md, sección 35): una fila por método, entre las dos cotas. Los números que deciden los da peores10.py leer.

  python3 analysis/fig_peores10.py [csv ...] [--las-dos]     results/figs_azar100/peores10_simple.png (o la ruta de SALIDA)

Punto grande: promedio de las 10 mezclas, con su intervalo de 95 % (se remuestrean las mezclas y las semillas dentro de cada una). Puntos chicos: cada mezcla. El AOS con estado simple es la versión elegida
(data/politica/elegida.txt; sin decidir, la segunda); --las-dos muestra ambas.
"""
import glob, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from azar100_lectura import NOMBRE, UN, SIN_EVOLUCIONAR
c = [a for a in sys.argv[1:] if a.endswith(".csv")] or glob.glob("results/peores10_*.csv"); T = pd.concat([pd.read_csv(f) for f in c]).fillna({"mezcla": ""}); rng = np.random.default_rng(0)
f = "data/politica/elegida.txt"; e = next((l.split()[0] for l in open(f) if l.strip() and not l.startswith("#")), "") if os.path.exists(f) and os.environ.get("ELEGIDA", "") == "" else os.environ.get("ELEGIDA", ""); bueno = "mantiene" if e == "mantiene" else "simple"
INK, TXT, BG, GRIS, ORA, AZU, VER, CEL = "#14213D", "#4A5568", "#F7F6F2", "#8E97A3", "#D9661F", "#1F5FA8", "#4F7F6B", "#7FA6CF"
FILA = [("fija", "Seguir con la mezcla mala", GRIS), ("uniforme", "Uniforme", GRIS), ("ap", "AOS sin estado", ORA), ("critico", "AOS con estado (árboles)", CEL)]
FILA += [("simple", "AOS con estado simple, versión 1", AZU), ("mantiene", "AOS con estado simple, versión 2", AZU)] if "--las-dos" in sys.argv else [(bueno, "AOS con estado simple", AZU)]
L = [r for r in ("idp", "hopper", "walker") if len(T[(T.robot == r) & (T.brazo == "fija")])]; FILA = [x for x in FILA if any(len(T[(T.robot == r) & (T.brazo == x[0])]) for r in L)]


def ic(v, n=4000):
    """v: lista de arreglos (semillas de cada mezcla); con uno solo, remuestrea sólo semillas."""
    q = [np.mean([v[i][rng.integers(0, len(v[i]), len(v[i]))].mean() for i in (rng.integers(0, len(v), len(v)) if len(v) > 1 else [0])]) for _ in range(n)]; return np.percentile(q, [2.5, 97.5])


plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": INK, "text.color": TXT, "axes.labelcolor": TXT, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
fig, axs = plt.subplots(1, len(L), figsize=(3.4 + 6.2 * len(L), 1.9 + .72 * (len(FILA) + 1)), squeeze=False, sharey=True)
for ax, r in zip(axs[0], L):
    t = T[T.robot == r]; u = UN[r]; ref = t[(t.brazo == ("optuna" if r == "idp" else "mejor")) & (t.mezcla == "")].examen; est = t[(t.brazo == "estandar") & (t.mezcla == "")].examen; arr, aba = ref.mean(), SIN_EVOLUCIONAR[r]; tope = 50 if r == "idp" else None; print(NOMBRE[r])
    for k, (b, nom, col) in enumerate(FILA + [("estandar", "NEAT con las tasas estándar", GRIS)]):
        y = -k - (.35 if b == "estandar" else 0); v = [g.examen.to_numpy() for _, g in t[(t.brazo == b) & (t.mezcla != "")].groupby("mezcla")] if b != "estandar" else [est.to_numpy()]
        if not v or not len(v[0]): continue
        m = np.mean([x.mean() for x in v]); lo, hi = ic(v); print(f"  {nom:34s} {m:5.1f} {u} [{lo:.1f}, {hi:.1f}]  ({len(v)} mezclas, {sum(map(len, v))} corridas)")
        if len(v) > 1: ax.scatter([x.mean() for x in v], [y] * len(v), s=26, color=col, alpha=.35, lw=0, zorder=2)
        ax.plot([lo, hi], [y, y], color=col, lw=5, solid_capstyle="round", alpha=.55, zorder=3); ax.scatter([m], [y], s=150, color=col, edgecolor=BG, lw=1.6, zorder=4); ax.text(m, y + .27, f"{m:.1f}", ha="center", va="bottom", color=INK, fontweight="bold", fontsize=14)
    if len(ref): ax.axvline(arr, color=VER, lw=2, ls=(0, (5, 3)), zorder=1); ax.text(arr, .78, f"mejor mezcla conocida: {arr:.1f} {u}", color=VER, ha="right" if arr > .5 * (tope or 20) else "left", va="bottom", fontsize=13)
    ax.axvline(aba, color=TXT, lw=1.6, ls=(0, (5, 3)), zorder=1); ax.text(aba, .78, f" sin evolucionar: {aba:.1f} {u}", color=TXT, ha="left", va="bottom", fontsize=13)
    ax.set_xlim(0, (tope or 1.3 * max(arr, t[t.mezcla != ""].groupby(["brazo", "mezcla"]).examen.mean().max())) * 1.0); ax.set_ylim(-len(FILA) - .85, 1.15); ax.grid(axis="x", color="#E3E3DE", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    ax.set_title(NOMBRE[r], loc="left", fontsize=17, color=INK, fontweight="bold", pad=12); ax.set_xlabel("segundos en pie (de 50)" if r == "idp" else "metros recorridos")
axs[0][0].set_yticks([-k - (.35 if k == len(FILA) else 0) for k in range(len(FILA) + 1)], [n for _, n, _ in FILA] + ["NEAT con las tasas estándar"])
s = os.environ.get("SALIDA", "results/figs_azar100/peores10_simple.png"); fig.tight_layout(w_pad=2.5); os.makedirs(os.path.dirname(os.path.abspath(s)), exist_ok=True); fig.savefig(s, dpi=140); print(s)
