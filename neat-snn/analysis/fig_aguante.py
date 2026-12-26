#!/usr/bin/env python3
"""¿Cuántos sensores conectados necesita cada robot, y dónde lo deja cada método? (docs/metodologia-aos.md, sección 60). Mirada a corridas viejas, sin regla previa.  python3 analysis/fig_aguante.py
Curva: examen medio de las redes finales con 4 neuronas ocultas útiles o menos (20 redes, 7500 generaciones), según la parte de los sensores que le llega directo a cada motor (conexión encendida y con peso). Cada brazo pesa lo mismo dentro de cada tramo, hasta 5 corridas; franja: intervalo de 95 % sorteando brazos. Sin las corridas del AOS sin estado UCB, que dejan a la mayoría de los hijos sin operador.
Puntos: dónde termina cada método partiendo de la mezcla pareja (mediana de la parte conectada, examen medio). Lee logs/trabajo/entradas/sensores_viejas.csv (sensores.py). Escribe results/figs_azar100/aguante.png y results/aguante.csv.
Corregida el 24 dic 2026, 15:12: antes contaba todo lo que entra al motor, no sólo sensores."""
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG, ORA, VER, CUR = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#5A6675", "#A9B0BA"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
ROB = dict(mjidp=("Doble péndulo", "segundos en pie", 18, 40, 10), mjhopper_h0=("Hopper", "metros", 22, 16, 4), mjwalker_h0=("Walker2d", "metros", 34, 16, 4)); rng = np.random.default_rng(0)
d = pd.read_csv("logs/trabajo/entradas/sensores_viejas.csv"); d = d[d.env.isin(ROB) & (d.gens == 7500) & ~d.brazo.str.contains("ucb", case=False)].copy(); d["parte"] *= 100; d["camp"] = d.campana; d["grupo"] = d.camp + "|" + d.brazo
B = np.arange(0, 101, 10); F = []; fig, ax = plt.subplots(1, 3, figsize=(16.5, 6.0)); fig.subplots_adjust(left=.045, right=.985, top=.76, bottom=.14, wspace=.14)
for a, (e, (nom, uni, nin, tope, paso)) in zip(ax, ROB.items()):
    x = d[(d.env == e) & (d.ocultas_utiles <= 4)].copy(); x["t"] = np.minimum((x.parte.clip(upper=99.9) // 10).astype(int), 9); C = []
    for t, y in x.groupby("t"):
        g = y.groupby("grupo").examen.agg(["mean", "size"])
        if len(y) < 15 or len(g) < 8: continue
        w = np.minimum(g["size"], 5).to_numpy(float); m = g["mean"].to_numpy(); I = rng.integers(0, len(g), (4000, len(g))); b = (m[I] * w[I]).sum(1) / w[I].sum(1); C.append((10 * t + 5, (m * w).sum() / w.sum(), *np.quantile(b, [.025, .975]), len(y), len(g)))
    C = np.array(C); F += [(e, *c) for c in C]
    a.fill_between(C[:, 0], C[:, 2], C[:, 3], color=CUR, alpha=.22, lw=0); a.plot(C[:, 0], C[:, 1], color=CUR, lw=2, solid_capstyle="round"); a.plot(C[:, 0], C[:, 1], "o", ms=6, color=CUR, mec=BG, mew=1.5)
    for br, col, et in ((["ref_uniforme", "uni__fija"], VER, "repartir parejo"), (["ap_ranklin_b08", "uni__ap"], ORA, "AOS sin estado")):
        y = d[(d.env == e) & d.brazo.isin(br) & d.camp.str.startswith(("Búsqueda", "Recursos"))]; px, py = y.parte.median(), y.examen.mean(); a.plot(px, py, "o", ms=15, color=col, mec=BG, mew=2, zorder=5)
        a.annotate(f"{et}\n{py:.1f} {'s' if e == 'mjidp' else 'm'}", (px, py), xytext=(16, -30) if (e, col) == ("mjidp", VER) else (0, 16 if (e == "mjidp") or col == VER else -48), textcoords="offset points", ha="left" if (e, col) == ("mjidp", VER) else "center", fontsize=13, color=INK, fontweight="bold", linespacing=1.15); F.append((e + " " + et, px, py, np.nan, np.nan, len(y), 0))
    a.set_xlim(0, 104); a.set_ylim(0, tope * 1.12); a.set_yticks(range(0, tope + 1, paso)); a.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100 %"]); a.grid(axis="y", color="#E3E3DE", lw=.8); a.set_axisbelow(True); a.tick_params(length=0)
    a.set_title(nom, loc="left", fontsize=17, color=INK, fontweight="bold", pad=22); a.text(0, 1.02, uni, transform=a.transAxes, fontsize=12.5, color=TXT); a.set_xlabel("sensores conectados a cada motor")
fig.text(.045, .93, "Con pocos sensores conectados el péndulo se cae; Hopper y Walker2d siguen caminando", fontsize=21, color=INK, fontweight="bold"); fig.text(.045, .875, "Repartir parejo deja a cada motor con un quinto a un tercio de los sensores. El AOS sin estado conserva entre la mitad y cuatro quintos.", fontsize=15, color=TXT)
pd.DataFrame(F, columns="robot parte examen bajo alto corridas brazos".split()).round(2).to_csv("results/aguante.csv", index=False); fig.savefig("results/figs_azar100/aguante.png", dpi=120); print(pd.DataFrame(F).round(1).to_string())
