#!/usr/bin/env python3
"""¿Población chica o corrida larga? (docs/metodologia-aos.md, sección 43). 150 redes por 7500 generaciones en el doble péndulo.

  python3 analysis/horizonte.py exportar      en mullo: results/horizonte.csv, una fila por corrida y sonda (biblioteca estándar)
  python3 analysis/horizonte.py leer          las cuatro lecturas de la sección 43 y la figura
  python3 analysis/horizonte.py inventado [crece|plano|recupera]

Corregido el 23 dic 2026 antes de leer ninguna corrida (sección 53): t de Student en vez de remuestrear 10 pares, «no crece» sólo si el intervalo lo permite, y la lectura 2 pide además que el AOS con estado rinda más en la 7500.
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
from scipy.stats import t as T_
rng = np.random.default_rng(43); NOM = {"estandar": "NEAT, tasas estándar", "est_mantiene": "NEAT con AOS con estado", "est_congelar": "sin tocar la estructura"}


def leer(F, fig=True):
    X = {}
    for l in F: X.setdefault(l["brazo"], {}).setdefault(int(l["semilla"]), {})[int(l["generacion"])] = (float(l["sonda"]), float(l["neuronas"]), float(l["conexiones"]))
    N = lambda b, g: {s: np.mean([v[0] for _, v in sorted(d.items(), key=lambda t: abs(t[0] - g))[:3]]) for s, d in X[b].items() if max(d) >= 7500}      # noqa: E731  nivel: promedio de las tres sondas más cercanas
    listo = min(len(N(b, 7500)) for b in ("estandar", "est_mantiene"))
    for b in X:
        if N(b, 7500): print(f"{NOM[b]:28s} " + "   ".join(f"g{g} {np.mean(list(N(b, g).values())):4.1f} s, ×{np.median([d[min(d, key=lambda k: abs(k - g))][1] for d in X[b].values()]):.1f} neuronas" for g in (1000, 2500, 5000, 7500)) + f"   n {len(N(b, 7500))}")
    if listo < 10: print(f"faltan corridas ({listo} de 10 pares): no se decide"); return
    ic = lambda v: (lambda v, h: (np.exp(v.mean()), np.exp(v.mean() - h), np.exp(v.mean() + h)))(np.asarray(v), T_.ppf(.975, len(v) - 1) * np.std(v, ddof=1) / len(v) ** .5); tx = lambda q: f"×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]"      # noqa: E731  razón con la t de Student, 95 %
    t = np.mean([d[7500][1] for d in X["estandar"].values()]); dep = not .8 <= t / 18.7 <= 1.25; print(f"\n1. Neuronas de NEAT estándar en la 7500: ×{t:.1f} de promedio, contra ×18.7 con 20 redes → " + ("depende de la población" if dep else "no depende de la población"))
    e = {g: N("estandar", g) for g in (1000, 7500)}; m = {g: N("est_mantiene", g) for g in (1000, 7500)}; S = sorted(e[7500]); r = lambda a, b, g: [np.log(a[g][s] / b[g][s]) for s in S]; fin = ic(r(m, e, 7500)); q = ic(np.subtract(r(m, e, 7500), r(m, e, 1000)))      # noqa: E731
    print(f"2. Principal. Ventaja del AOS con estado sobre NEAT estándar: {tx(ic(r(m, e, 1000)))} en la 1000 y {tx(fin)} en la 7500; cambia {tx(q)} (95 %)")
    pasa = q[1] > 1 and fin[1] > 1
    print("   → " + ("PASA: lo que hay que cuidar es la corrida larga, con cualquier población. Se lanza la sección 43.1" if pasa else
                    ("la ventaja crece, pero en la 7500 el AOS con estado no rinde claramente más que NEAT estándar: no pasa" if q[1] > 1 else "la ventaja se achica con las generaciones" if q[2] < 1 else f"la ventaja no crece con las generaciones: a lo más {100 * (q[2] - 1):.0f} %" if q[2] < 1.10 else f"no se puede decir si la ventaja crece: entre {100 * (q[1] - 1):.0f} y {100 * (q[2] - 1):.0f} %")
                    + ". La sección 43.1 no se lanza y corre el quinto brazo de Hopper"))
    if not pasa and q[1] <= 1 and q[2] < 1.10: print("   → " + ("la cuenta del tamaño vale sólo para poblaciones chicas y hay que corregirla" if dep else "con 150 redes la selección tolera redes infladas: el daño necesita las dos cosas, población chica y corrida larga"))
    for k, x, n in ((3, e, "NEAT estándar"), (4, m, "NEAT con AOS con estado")): q = ic([np.log(x[7500][s] / x[1000][s]) for s in S]); print(f"{k}. {n}, de la 1000 a la 7500: {tx(q)} → " + ("sube" if q[1] > 1 else "cae" if q[2] < 1 else "se queda" if q[1] > 1 / 1.10 and q[2] < 1.10 else "no se puede decir"))
    k = N("est_congelar", 7500) if "est_congelar" in X else {}
    if set(S) <= set(k): q = ic([np.log(m[7500][s] / k[s]) for s in S]); z = ic([np.log(k[s] / e[7500][s]) for s in S]); print(f"5. AOS con estado contra no tocar la estructura, en la 7500: {tx(q)}; no tocar la estructura contra NEAT estándar: {tx(z)} → " + ("no tocar la estructura no basta" if q[1] > 1 else "no tocar la estructura rinde más que el AOS con estado" if q[2] < 1 else "no tocar la estructura también lo evita, y se dice al lado" if z[1] > 1 else "no se puede decir si no tocar la estructura también lo evita"))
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
    k = (sys.argv + ["crece"])[2]; p0, p1 = {"crece": (0, -10), "plano": (0, 0), "recupera": (-15, 6)}[k]; F = []; print(f"DATOS INVENTADOS: {k}")
    f = {"estandar": lambda g: 37 * (1 - np.exp(-g / 300)) + p1 * g / 7500, "est_mantiene": lambda g: (36 + p0) * (1 - np.exp(-g / 300)) + (5 if k == "crece" else 0 if k == "plano" else 14) * g / 7500, "est_congelar": lambda g: 36 * (1 - np.exp(-g / 300)) + 4 * g / 7500}
    for b in f:
        for s in range(1381, 1391): u = rng.normal(0, 2); F += [dict(brazo=b, semilla=s, generacion=g, sonda=max(.5, f[b](g) + u + rng.normal(0, 3)), neuronas=1 + (17.7 * g / 7500 if b == "estandar" else .1), conexiones=1) for g in range(250, 7501, 250)]
    leer(F, False)
elif sys.argv[1:2] == ["leer"]: leer(list(csv.DictReader(open(CSV))))
elif __name__ == "__main__": sys.exit(__doc__)
