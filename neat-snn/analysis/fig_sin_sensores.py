#!/usr/bin/env python3
"""¿Qué pierde cada robot si se le quitan los sensores de velocidad? (docs/metodologia-aos.md, secciones 10 y 60.3). Mismo controlador, NEAT con las tasas estándar, 150 redes x 150 generaciones, ganancia congelada, corridas de mullo del 13 y el 18 de noviembre de 2026.
  python3 analysis/fig_sin_sensores.py        lee ~/Escritorio/aoSNN/datos_tesis/indice.csv; escribe results/figs_azar100/sin_sensores.png y results/sin_sensores.csv
Barra: promedio de los exámenes; raya: intervalo de 95 % sorteando semillas; puntos: cada corrida (semillas 1 a 10 sin velocidades, 1 a 20 con todos los sensores). En el Ant, metros = puntaje / 20."""
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG, CON, SIN = "#14213D", "#4A5568", "#F7F6F2", "#8E97A3", "#1F5FA8"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
ROB = (("idp", "Doble péndulo", "segundos en pie", "s", "mjidp", "mjidp_p", 28, 9, 5, 50, 10), ("hopper", "Hopper", "metros", "m", "mjhopper_h0", "mjhopper_p_h0", 40, 11, 5, 18, 5), ("walker", "Walker2d", "metros", "m", "mjwalker_h0", "mjwalker_p_h0", 57, 17, 8, 18, 5), ("ant", "Ant", "metros", "m", "mjant_h0", "mjant_p_h0", 14, 27, 13, 75, 20))
d = pd.read_csv(os.path.expanduser("~/Escritorio/aoSNN/datos_tesis/indice.csv"), low_memory=False); d["examen"] = pd.to_numeric(d.examen, errors="coerce"); d = d[d["campaña"].isin(["Controlador elegido", "Robots sin velocidades"]) & ~d.carpeta.astype(str).str.contains("diag")].copy(); d["g"] = d.carpeta.astype(str).str.extract(r"_g(\d+)")[0].astype(float)
rng = np.random.default_rng(0); F = []; fig, ax = plt.subplots(1, 4, figsize=(16.5, 6.2)); fig.subplots_adjust(left=.035, right=.99, top=.74, bottom=.15, wspace=.2)
for a, (r, nom, uni, u, e0, e1, g, n0, n1, tope, paso) in zip(ax, ROB):
    M = []
    for x, (e, col, et) in enumerate(((e0, CON, f"todos\n({n0} sensores)"), (e1, SIN, f"sin velocidades\n({n1} sensores)"))):
        v = d[(d.entorno == e) & (d.g == g)].examen.dropna().to_numpy(); b = v[rng.integers(0, len(v), (10000, len(v)))].mean(1); lo, hi = np.quantile(b, [.025, .975]); M.append((v, b)); F.append((r, "todos" if x == 0 else "sin velocidades", len(v), v.mean(), lo, hi))
        a.bar(x, v.mean(), width=.62, color=col, zorder=2); a.plot(x + rng.uniform(-.2, .2, len(v)), v, "o", ms=5, color=INK, alpha=.28, mec="none", zorder=3); a.plot([x, x], [lo, hi], color=INK, lw=2, zorder=4); a.text(x, max(hi, v.max()) + tope * .025, f"{v.mean():.1f} {u}", ha="center", fontsize=16, color=INK, fontweight="bold")
    q = M[1][1] / M[0][1]; F.append((r, "razón", 0, M[1][0].mean() / M[0][0].mean(), *np.quantile(q, [.025, .975])))
    a.set_xlim(-.55, 1.55); a.set_ylim(0, tope); a.set_yticks(range(0, tope + 1, paso)); a.set_xticks([0, 1], [f"todos\n({n0} sensores)", f"sin velocidades\n({n1} sensores)"]); a.grid(axis="y", color="#E3E3DE", lw=.8, zorder=0); a.tick_params(length=0); a.set_title(nom, loc="left", fontsize=17, color=INK, fontweight="bold", pad=24); a.text(0, 1.025, uni, transform=a.transAxes, fontsize=12.5, color=TXT)
fig.text(.035, .925, "Sin sensores de velocidad el péndulo se cae, Hopper pierde una parte y los otros dos, nada", fontsize=21, color=INK, fontweight="bold"); fig.text(.035, .868, "Mismo controlador y NEAT con las tasas estándar: con todos los sensores y sin los de velocidad", fontsize=15, color=TXT)
t = pd.DataFrame(F, columns="robot sensores corridas examen bajo alto".split()).round(3); t.to_csv("results/sin_sensores.csv", index=False); fig.savefig("results/figs_azar100/sin_sensores.png", dpi=120); print(t.to_string())
