#!/usr/bin/env python3
"""¿Las mezclas malas son las que sacan a la red de su tamaño? (docs/notes/autoresearch-aos.md, 23 dic 2026, 00:16; escrito con el filtro corriendo y sin leer ninguna corrida)

  python3 analysis/azar100_tamano.py exportar          en cada cluster: results/azar100_tamano.csv (tamaño medio de la población al final, sobre el inicial; sólo biblioteca estándar)
  python3 analysis/azar100_tamano.py leer [tamaño.csv] [examenes.csv]     en el notebook: tabla, regla y results/figs_azar100/tamano.png
Fuera de su tamaño: más de 1.5 veces las neuronas iniciales, menos de la mitad de las conexiones o más del doble (mediana de las semillas 801 y 802).
Forma de la red (regla del cuaderno, 23 dic, 01:03): crece, mas, menos = promedio en la corrida de cuántas veces se dobló la red en neuronas, en conexiones, y cuántas veces quedó a la mitad en conexiones; FORMA son las rectas
ajustadas con 30 mezclas viejas a media corrida (examen / Optuna de la corrida entera) y congeladas antes de leer el filtro.
Aviso temprano: los umbrales del termostato (más de 5 % de neuronas nuevas, menos de 2/3 o más de 3/2 de las conexiones) en las generaciones 375 y 750; mala = examen bajo la mitad de la mejor referencia.
"""
import csv, glob, math, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOM = {"idp": ("Doble péndulo", "s"), "hopper": ("Hopper", "m"), "walker": ("Walker2d", "m")}; a = sys.argv[1:]
FORMA = {"idp": (0.86, -0.498, 0.289, -0.250), "hopper": (0.94, -0.104, -0.133, -0.080), "walker": (0.79, -0.060, -0.233, -0.076)}
if a[:1] == ["exportar"]:
    F = []
    for d in sorted(glob.glob("runs_cluster/AZ100_*/*/*/s*")):
        m = re.match(r"runs_cluster/AZ100_(\w+?)/[^/]+/([^/]+)/s(\d+)$", d)
        if not m or not os.path.exists(f"{d}/best_genome.txt"): continue
        with open(f"{d}/gen.csv") as f: L = f.read().split("\n")
        c = L[0].split(","); i, j = c.index("mean_neurons"), c.index("mean_conns"); p = L[1].split(","); u = next(x.split(",") for x in reversed(L) if x and int(x.split(",")[0]) <= 3750)
        z = {int(x.split(",", 1)[0]): x.split(",") for x in L[1:] if x}; W = [v for g, v in z.items() if g <= 3750]; ln, lc = ([math.log2(max(float(v[k]) / float(p[k]), .02)) for v in W] for k in (i, j))
        forma = [f"{sum(max(x, 0) for x in y) / len(W):.4f}" for y in (ln, lc, [-x for x in lc])]; F.append((m[1], m[2], m[3], *(f"{float(v[k]) / float(p[k]):.3f}" for v in (u, z[375], z[750]) for k in (i, j)), *forma))
    with open("results/azar100_tamano.csv", "w") as f: w = csv.writer(f); w.writerow("robot mezcla semilla neuronas conexiones n375 c375 n750 c750 crece mas menos".split()); w.writerows(F)
    print(f"{len(F)} corridas en results/azar100_tamano.csv"); sys.exit()
if a[:1] != ["leer"]: sys.exit(__doc__)
import numpy as np, pandas as pd
T = pd.read_csv(a[1] if len(a) > 1 else "results/azar100_tamano.csv").merge(pd.read_csv(a[2] if len(a) > 2 else "results/azar100_examenes.csv"), on=["robot", "mezcla", "semilla"]); rng = np.random.default_rng(0); B = 4000; G = {}
M = {l.split()[0]: [float(x) for x in l.split()[1].split(",")] for l in open("data/rates/azar100.txt") if l[0] == "m"}; rk = lambda x: pd.Series(x).rank().to_numpy()                 # noqa: E731
for r, (nom, un) in NOM.items():
    t = T[(T.robot == r) & T.mezcla.str.fullmatch(r"m\d{3}") & T.semilla.isin([801, 802])]; k = t.groupby("mezcla").semilla.nunique()
    if len(k) != 100 or k.min() < 2: print(f"\n{nom}: primera vuelta incompleta ({len(t)} de 200)"); continue
    X = t.groupby("mezcla")[["neuronas", "conexiones", "examen_m"]].median(); X["examen_m"] = t.groupby("mezcla").examen_m.mean(); fuera = ((X.neuronas > 1.5) | (X.conexiones < .5) | (X.conexiones > 2)).to_numpy(); e = X.examen_m.to_numpy()
    f = f"data/rates/azar100_{r}_peores10.txt"; P = open(f).read().split() if os.path.exists(f) else list(X.examen_m.nsmallest(10).index); n = int(fuera[[X.index.get_loc(m) for m in P]].sum())
    i = rng.integers(0, 100, (B, 100)); q = np.array([e[j][~fuera[j]].mean() / e[j][fuera[j]].mean() if 0 < fuera[j].sum() < 100 else np.nan for j in i]); lo, hi = np.nanpercentile(q, [2.5, 97.5]); raz = e[~fuera].mean() / e[fuera].mean()
    d = np.log2([M[m][3] / M[m][10] for m in X.index]); c = np.corrcoef(rk(d), rk(e))[0, 1]; cq = np.percentile([np.corrcoef(rk(d[j]), rk(e[j]))[0, 1] for j in i[:1000]], [2.5, 97.5])
    print(f"\n===== {nom}, media corrida\n  fuera de su tamaño: {fuera.sum()} de 100 mezclas (infladas {int((X.neuronas > 1.5).sum())}, con menos de la mitad de las conexiones {int((X.conexiones < .5).sum())}); examen {e[fuera].mean():.1f} {un}, las que conservan el tamaño {e[~fuera].mean():.1f} {un}: ×{raz:.2f} [{lo:.2f}, {hi:.2f}]")
    print(f"  de las 10 peores, {n} terminan fuera de su tamaño → {'CUMPLE' if n >= 8 else 'NO CUMPLE'} la predicción (8 o más){'' if os.path.exists(f) else '  [con la primera vuelta: faltan las 10 oficiales]'}")
    print(f"  sin correr nada, agregar / borrar neurona contra el examen: correlación de rangos {c:+.2f} [{cq[0]:+.2f}, {cq[1]:+.2f}]"); G[r] = (X, fuera, P)
    if "crece" in t:                                                                        # la forma congelada contra las 100 mezclas
        k = FORMA[r]; t = t.assign(dice=k[0] + k[1] * t.crece + k[2] * t.mas + k[3] * t.menos); z = t.groupby("mezcla"); y, pr, v = z.examen_m.mean().to_numpy(), z.dice.mean().to_numpy(), z.examen_m.var().to_numpy() / z.size().to_numpy()
        def parte(j): rel = 1 - v[j].mean() / y[j].var(ddof=1); return np.corrcoef(y[j], pr[j])[0, 1], rel, np.corrcoef(y[j], pr[j])[0, 1] ** 2 / max(rel, .05)
        co, rel, ex = parte(np.arange(100)); bo = np.array([parte(j) for j in i[:2000]]); lo, hi = np.percentile(bo[:, 2], [2.5, 97.5]); l1, h1 = np.percentile(bo[:, 0], [2.5, 97.5])
        print(f"  forma congelada contra el examen de las 100: correlación {co:+.2f} [{l1:+.2f}, {h1:+.2f}]; de lo que separa a las mezclas sin contar el azar ({100 * rel:.0f} %), la forma explica {100 * min(ex, 1):.0f} % [{100 * lo:.0f}, {100 * min(hi, 1):.0f}]  → {'PASA' if lo > .5 and co > 0 else 'NO PASA'} (piso sobre 50 %)")
    E = pd.read_csv(a[2] if len(a) > 2 else "results/azar100_examenes.csv"); E = E[E.robot == r]; o = E[E.mezcla == "optuna"].examen_m; mitad = (o if len(o) else E[E.mezcla == "uniforme"].examen_m).mean() / 2       # aviso temprano: regla del cuaderno, 23 dic
    t = t.assign(mala=t.examen_m < mitad); nm = t.mezcla.map({m: k for k, m in enumerate(X.index)}).to_numpy(); mala = t.mala.to_numpy(float)
    for g, veces in ((375, None), (750, 3 if r == "idp" else 2)):
        av = ((t[f"n{g}"] > 1.05) | (t[f"c{g}"] < 2 / 3) | (t[f"c{g}"] > 1.5)).to_numpy(float); S = np.zeros((100, 4)); np.add.at(S, nm, np.c_[av, av * mala, 1 - av, (1 - av) * mala]); b = S[i].sum(1); d = b[:, 1] / np.maximum(b[:, 0], 1) - b[:, 3] / np.maximum(b[:, 2], 1)
        s = S.sum(0); p1, p0 = s[1] / max(s[0], 1), s[3] / max(s[2], 1); lo, hi = np.percentile(d, [2.5, 97.5]); print(f"  aviso en la generación {g}: fuera de su tamaño {s[0]:.0f} de 200 corridas, de las que terminan mal {100 * p1:.0f} de cada 100; de las que están en su tamaño, {100 * p0:.0f}; diferencia {100 * (p1 - p0):+.0f} [{100 * lo:+.0f}, {100 * hi:+.0f}]" +
              (f"  → {'CUMPLE' if p1 >= veces * p0 and lo > 0 else 'NO CUMPLE'} (se predijo {veces} veces o más)" if veces else ""))
if not G: sys.exit()
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG, ORA, LIG = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#9FB3C8"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, len(G), figsize=(6.2 * len(G), 5.2), squeeze=False)
for x, (r, (X, fuera, P)) in zip(ax[0], G.items()):
    s = np.array([m in P for m in X.index]); x.axvspan(1 / 1.5, 1.5, color="#E4ECDF", lw=0); x.scatter(X.neuronas, X.examen_m, s=52, c=np.where(s, ORA, LIG), edgecolors=BG, linewidths=1.2, zorder=3); x.set_xscale("log"); x.set_xticks([1, 3, 10, 30], ["igual", "3 veces", "10", "30"]); x.minorticks_off()
    x.set_title(NOM[r][0], loc="left", color=INK, fontweight="bold", fontsize=17); x.set_ylim(0); x.set_xlabel("neuronas al final, sobre las del inicio"); x.set_ylabel("segundos" if r == "idp" else "metros"); x.yaxis.grid(True, color=TXT, alpha=.12); x.set_axisbelow(True)
fig.legend([plt.Line2D([], [], marker="o", ls="", ms=9, color=c) for c in (ORA, LIG)], ["las 10 peores mezclas", "las otras 90"], loc="upper center", ncol=2, frameon=False, fontsize=14); fig.tight_layout(rect=(0, 0, 1, .93)); os.makedirs("results/figs_azar100", exist_ok=True); fig.savefig("results/figs_azar100/tamano.png", dpi=130); print("\nresults/figs_azar100/tamano.png")
