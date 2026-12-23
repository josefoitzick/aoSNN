#!/usr/bin/env python3
"""¿Población chica o corrida larga? (docs/metodologia-aos.md, sección 43). 150 redes por 7500 generaciones en el doble péndulo.

  python3 analysis/horizonte.py exportar      en mullo: results/horizonte.csv, una fila por corrida y sonda (biblioteca estándar)
  python3 analysis/horizonte.py leer          las cuatro lecturas de la sección 43 y la figura
  python3 analysis/horizonte.py inventado
"""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CSV = "results/horizonte.csv"
if sys.argv[1:2] == ["exportar"]:
    F = []
    for f in sorted(glob.glob("runs_cluster/AR_HORIZONTE_idp/mjidp/*/s*/test.csv")):
        d = os.path.dirname(f); b, s = d.split("/")[-2:]; L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); G = {int(l[0]): l for l in L[1:] if len(l) == len(L[0])}; T = [l.split(",") for l in open(f).read().split("\n") if l]; p = T[0].index("probe_gen_best")
        for l in T[1:]:
            g = min(int(l[0]), max(G)); F.append([b, s[1:], l[0], f"{float(l[p]) / 187:.3f}", f"{float(G[g][i]) / 20:.3f}", f"{float(G[g][j]) / 36:.3f}"])
    with open(CSV, "w") as o: w = csv.writer(o); w.writerow("brazo semilla generacion sonda neuronas conexiones".split()); w.writerows(F)
    print(len(F), "sondas en", CSV); sys.exit()
import numpy as np
rng = np.random.default_rng(43); NOM = {"estandar": "NEAT, tasas estándar", "est_mantiene": "NEAT con AOS con estado", "est_congelar": "sin tocar la estructura"}


def leer(F, fig=True):
    X = {}
    for l in F: X.setdefault(l["brazo"], {}).setdefault(int(l["semilla"]), {})[int(l["generacion"])] = (float(l["sonda"]), float(l["neuronas"]), float(l["conexiones"]))
    N = lambda b, g: {s: np.mean([v[0] for _, v in sorted(d.items(), key=lambda t: abs(t[0] - g))[:3]]) for s, d in X[b].items() if max(d) >= 7500}      # noqa: E731  nivel: promedio de las tres sondas más cercanas
    listo = min(len(N(b, 7500)) for b in ("estandar", "est_mantiene"))
    for b in X:
        if N(b, 7500): print(f"{NOM[b]:28s} " + "   ".join(f"g{g} {np.mean(list(N(b, g).values())):4.1f} s, ×{np.median([d[min(d, key=lambda k: abs(k - g))][1] for d in X[b].values()]):.1f} neuronas" for g in (1000, 2500, 5000, 7500)) + f"   n {len(N(b, 7500))}")
    if listo < 10: print(f"faltan corridas ({listo} de 10 pares): no se decide"); return
    ic = lambda v: np.percentile(np.asarray(v)[rng.integers(0, len(v), (20000, len(v)))].mean(1), [2.5, 97.5])                      # noqa: E731
    t = np.median([d[7500][1] for d in X["estandar"].values()]); print(f"\n1. Neuronas de NEAT estándar en la 7500: ×{t:.1f}, contra ×18.7 con 20 redes → " + ("no depende de la población" if .8 <= t / 18.7 <= 1.25 else "depende de la población"))
    e = {g: N("estandar", g) for g in (1000, 7500)}; m = {g: N("est_mantiene", g) for g in (1000, 7500)}; S = sorted(e[7500]); v = [np.log(m[7500][s] / e[7500][s]) - np.log(m[1000][s] / e[1000][s]) for s in S]; q = ic(v)
    r = {g: np.mean(list(m[g].values())) / np.mean(list(e[g].values())) for g in (1000, 7500)}
    print(f"2. Principal. Ventaja del AOS con estado: ×{r[1000]:.2f} en la 1000 y ×{r[7500]:.2f} en la 7500; crece ×{np.exp(np.mean(v)):.2f} [{np.exp(q[0]):.2f}, {np.exp(q[1]):.2f}] → " + ("lo que hay que cuidar es la corrida larga" if q[0] > 0 else "la ventaja no crece con las generaciones"))
    for k, x, n in ((3, e, "NEAT estándar"), (4, m, "NEAT con AOS con estado")):
        w = [np.log(x[7500][s] / x[1000][s]) for s in S]; q = ic(w); print(f"{k}. {n}, de la 1000 a la 7500: ×{np.exp(np.mean(w)):.2f} [{np.exp(q[0]):.2f}, {np.exp(q[1]):.2f}] → " + ("sube" if q[0] > 0 else "cae" if q[1] < 0 else "se queda"))
    if fig: dibuja(X)


def dibuja(X):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; COL = {"estandar": "#8A93A3", "est_mantiene": INK, "est_congelar": "#8FB8A8"}
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "text.color": TXT, "xtick.color": TXT, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG}); fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.6))
    for b, d in X.items():
        g = sorted(set.intersection(*[set(v) for v in d.values()]) - {0})
        for a, k in zip(ax, (0, 1)): y = [np.mean([v[h][k] for v in d.values()]) for h in g]; a.plot(g, y, color=COL[b], lw=2.4); a.text(g[-1] + 90, y[-1], NOM[b], color=COL[b], va="center", fontsize=12.5)
    for a, t in zip(ax, ("segundos en pie (de 50)", "neuronas, veces la red inicial")): a.set_title(t, loc="left", color=INK, fontsize=15); a.set_xlabel("generación (150 redes)"); a.set_ylim(0); a.set_xlim(0, 10800); a.set_xticks([0, 2500, 5000, 7500]); a.axvline(1000, color="#C3C8D0", lw=1); [a.spines[k].set_visible(False) for k in ("top", "right")]
    fig.tight_layout(); s = "results/figs_azar100/horizonte.png"; fig.savefig(s, dpi=130); print("\n" + s)


if sys.argv[1:2] == ["inventado"]:
    f = {"estandar": lambda g: 37 * (1 - np.exp(-g / 300)) - 10 * g / 7500, "est_mantiene": lambda g: 36 * (1 - np.exp(-g / 300)) + 5 * g / 7500, "est_congelar": lambda g: 36 * (1 - np.exp(-g / 300)) + 4 * g / 7500}; F = []
    for b in f:
        for s in range(1381, 1391): u = rng.normal(0, 2); F += [dict(brazo=b, semilla=s, generacion=g, sonda=max(.5, f[b](g) + u + rng.normal(0, 3)), neuronas=1 + (17.7 * g / 7500 if b == "estandar" else .1), conexiones=1) for g in range(250, 7501, 250)]
    leer(F, False)
elif sys.argv[1:2] == ["leer"]: leer(list(csv.DictReader(open(CSV))))
elif __name__ == "__main__": sys.exit(__doc__)
