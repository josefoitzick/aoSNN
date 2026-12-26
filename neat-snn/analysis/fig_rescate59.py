#!/usr/bin/env python3
"""Prueba de rescate a mitad de corrida (docs/metodologia-aos.md, sección 59): examen de cada forma de seguir desde la misma población dañada.
  python3 analysis/fig_rescate59.py ["título" ["segunda línea"]]      lee results/rescate59.csv (lee_rescate.py exportar) y dibuja sólo los robots completos -> results/figs_azar100/rescate59.png
  python3 analysis/fig_rescate59.py inventado carpeta                 lo mismo con datos inventados, con un aviso sobre la figura
Punto chico = una de las 10 mezclas (promedio de sus 6 poblaciones, o 12 con las dos vueltas); punto grande = promedio de las 10; barra = intervalo t de 97.5 % de las 10 mezclas, el mismo de la regla.
Línea de la izquierda: seguir con la mezcla mala. Línea de la derecha: empezar de nuevo con la mejor mezcla conocida (media corrida desde cero)."""
import os, sys; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np, pandas as pd, lee_rescate as L
from scipy.stats import t as TS
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patheffects import withStroke
INK, TXT, BG, ORA, AZU, GRI, CLA = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#2A5FA5", "#8A93A0", "#C3C8CE"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "xtick.color": TXT, "ytick.color": INK, "text.color": TXT, "axes.labelcolor": TXT, "axes.edgecolor": "#C9CDD3", "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
BR = [("q", "AOS con estado (Q-learning)", AZU), ("sarsa", "AOS con estado (SARSA)", AZU), ("ppo", "AOS con estado (PPO)", AZU), ("gemelo", "el mismo, sin mirar la red", GRI), ("reparar", "mezcla fija escrita a mano", GRI), ("optuna", "mezcla de Optuna", GRI), ("ap", "AOS sin estado", ORA), ("parejo", "repartir parejo", GRI), ("seguir", "seguir con la mezcla mala", GRI)]
TOPE = dict(idp=(45, 10), hopper=(17, 4), walker=(17, 4)); inv = len(sys.argv) > 2 and sys.argv[1] == "inventado"
def inventa():
    rng = np.random.default_rng(5); V = dict(q=(31, 12.3, 11.6), gemelo=(24, 11.4, 11.6), reparar=(29, 11.5, 11.2), optuna=(22, 0, 0), ap=(11, 10.2, 10.3), parejo=(12, 10.4, 10.8), seguir=(2, 5.5, 5.9))
    return pd.DataFrame([(r, b, f"m{m}", j, max(.5, v[k] * (1 + .18 * rng.normal()) + rng.normal() * (4 if k == 0 else 1.6)), 1) for k, r in enumerate(L.ROB) for b, v in V.items() if v[k] for m in range(10) for j in range(6)], columns="robot brazo mezcla poblacion examen version".split())
D = inventa() if inv else pd.read_csv("results/rescate59.csv")
if not inv: D["brazo"] = D.brazo.where(~((D.brazo == "q") & (D.version > 1)), D.version.map({2: "sarsa", 3: "ppo"}))
R = [r for r in L.ROB if (D[(D.robot == r) & (D.brazo == "seguir")].examen.notna().sum() >= 60) and (D[(D.robot == r) & (D.brazo == "q")].examen.notna().sum() >= 60)]; assert R, "ningún robot completo"
fig, ax = plt.subplots(1, len(R), figsize=(5.2 * len(R) + 3.4, 6.4), squeeze=False); izq = 2.95 / (5.2 * len(R) + 3.4); fig.subplots_adjust(left=izq, right=.985, top=.76, bottom=.12, wspace=.10); F = []; br = [b for b in BR if b[0] in set(D[D.robot.isin(R)].brazo)]
for a, r in zip(ax[0], R):
    M = D[D.robot == r].groupby(["brazo", "mezcla"]).examen.mean().unstack("brazo"); N = L.SANO[r][0]; tope, paso = TOPE[r]; u = L.UN[r]; s = M.seguir.mean()
    for x, et, ha in ((s, "seguir\nigual", "left"), (N, "empezar\nde nuevo", "center")): a.plot([x, x], [-.5, len(br) - .36], color=INK, lw=1.2, ls=(0, (4, 3)), zorder=1); a.text(x, len(br) - .32, et, ha="center", va="bottom", fontsize=12, color=TXT, linespacing=1.05)
    for k, (b, nom, col) in enumerate(reversed(br)):
        if b not in M: a.text(tope * .5, k, "no se corre", ha="center", va="center", fontsize=12, color=GRI); continue
        x = M[b].dropna(); m = x.mean(); e = x.std(ddof=1) / len(x) ** .5 * TS.ppf(.9875, len(x) - 1); a.plot(x, [k] * len(x), "o", ms=6, color=CLA, mec=BG, mew=.8, zorder=2); a.plot([max(0, m - e), m + e], [k, k], color=col, lw=3, solid_capstyle="round", zorder=3); a.plot(m, k, "o", ms=14, color=col, mec=BG, mew=2, zorder=4)
        a.annotate(f"{m:.1f} {u}", (m, k), xytext=(0, 11), textcoords="offset points", ha="center", va="bottom", fontsize=13, color=INK, fontweight="bold", zorder=5, path_effects=[withStroke(linewidth=4, foreground=BG)]); F.append((r, nom, m, m - e, m + e, len(x)))
    a.set_xlim(0, tope); a.set_ylim(-.5, len(br) + .3); a.set_xticks(range(0, tope + 1, paso)); a.set_yticks(range(len(br)), [n for _, n, _ in reversed(br)] if a is ax[0][0] else [""] * len(br)); a.tick_params(length=0); a.grid(axis="x", color="#E3E3DE", lw=.8); a.set_axisbelow(True); a.set_title(dict(idp="Doble péndulo", hopper="Hopper", walker="Walker2d")[r], loc="left", fontsize=17, color=INK, fontweight="bold", pad=10); a.set_xlabel("segundos en pie" if r == "idp" else "metros")
for t, (b, n, c) in zip(ax[0][0].get_yticklabels(), reversed(br)): t.set_color(c if c != GRI else TXT); t.set_fontweight("bold" if c != GRI else "normal")
T = sys.argv[1:] if not inv else ["DATOS INVENTADOS: así se verá la prueba de rescate", "Todas las corridas parten de la misma red dañada, a la mitad de la corrida"]
fig.text(.02, .935, T[0] if T else "La red ya venía dañada: ¿quién la rescata?", fontsize=21, color=INK, fontweight="bold"); fig.text(.02, .88, T[1] if len(T) > 1 else "Cada método sigue desde las mismas 60 redes dañadas, a la mitad de la corrida. Punto chico: una de las 10 peores mezclas", fontsize=15, color=TXT)
sale = os.path.join(sys.argv[2], "rescate59_inventado.png") if inv else "results/figs_azar100/rescate59.png"; fig.savefig(sale, dpi=110); print(pd.DataFrame(F, columns="robot brazo examen bajo alto mezclas".split()).round(1).to_string(index=False)); print("->", sale)
