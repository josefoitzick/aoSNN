#!/usr/bin/env python3
"""¿Cuánto de lo que separa a las cien mezclas lo explica la forma de la red, si la recta se ajusta con esas mismas mezclas? (docs/metodologia-aos.md, sección 34.1)

  python3 analysis/azar100_forma_cv.py        en el notebook, después de traer results/azar100_tamano.csv y azar100_examenes.csv

La recta congelada (azar100_tamano.py) venía de 30 mezclas viejas. Aquí la recta (nivel = a + b·crece + c·mas + d·menos, los mismos tres números de la forma) se ajusta con 90 mezclas y predice las 10 que no vio, diez veces;
se repite con 20 repartos distintos. «Explica» = 1 − (error de lo predicho − azar de las semillas) / (variación entre mezclas − azar de las semillas). Al lado, lo mismo agregando la parte de cada uno de los 11 operadores.
Es exploratorio en los tres robots: se hizo después de ver que la recta congelada no llegaba a su mínimo en Hopper (23 dic 2026, 12:31), y ningún titular depende de esto (sección 51).
"""
import os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
T = pd.read_csv("results/azar100_tamano.csv").merge(pd.read_csv("results/azar100_examenes.csv"), on=["robot", "mezcla", "semilla"]); T = T[T.mezcla.str.fullmatch(r"m\d{3}") & T.semilla.isin([801, 802])]
M = {l.split()[0]: [float(x) for x in l.split()[1].split(",")] for l in open("data/rates/azar100.txt") if l[0] == "m"}; NOM = {"idp": ("Doble péndulo", "s"), "hopper": ("Hopper", "m"), "walker": ("Walker2d", "m")}


def fuera(X, y, quien, pliegue, l=0.0):
    """Predicción de cada mezcla con la recta ajustada sin las de su pliegue; las repetidas de un remuestreo van siempre juntas."""
    p = np.zeros(len(y))
    for k in range(10):
        te = pliegue[quien] == k; tr = ~te
        if not te.any(): continue
        m, s = X[tr].mean(0), X[tr].std(0) + 1e-9; Z = (X[tr] - m) / s; b = np.linalg.solve(Z.T @ Z + (l + 1e-6) * np.eye(Z.shape[1]), Z.T @ (y[tr] - y[tr].mean())); p[te] = (X[te] - m) / s @ b + y[tr].mean()
    return p


def explica(X, y, v, quien, rng, rep, l=0.0):
    a = v.mean(); tot = y.var(ddof=1); q = []
    for _ in range(rep): pl = rng.permutation(np.arange(100) % 10); q.append(((y - fuera(X, y, quien, pl, l)) ** 2).mean())
    return 1 - (np.mean(q) - a) / max(tot - a, .05 * tot)


rng = np.random.default_rng(20261223)
for r, (nom, un) in NOM.items():
    t = T[T.robot == r]
    if len(t) != 200: print(f"\n{nom}: primera vuelta incompleta ({len(t)} de 200)"); continue
    z = t.groupby("mezcla"); y = z.examen_m.mean().to_numpy(); v = z.examen_m.var().to_numpy() / 2; F = z[["crece", "mas", "menos"]].mean().to_numpy(); P = np.array([M[m] for m in z.examen_m.mean().index]); FP = np.c_[F, P]; yo = np.arange(100)
    e1, e2, e3 = (explica(X, y, v, yo, rng, 20, l) for X, l in ((F, 0), (FP, 30), (P, 30))); bo = []
    for _ in range(1000):
        j = rng.integers(0, 100, 100); bo.append([explica(X[j], y[j], v[j], j, rng, 1, l) for X, l in ((F, 0), (FP, 30), (P, 30))])
    bo = np.array(bo); lo, hi = np.percentile(bo, [2.5, 97.5], axis=0); d = np.percentile(bo[:, 1] - bo[:, 0], [2.5, 97.5]); b = np.linalg.lstsq(np.c_[np.ones(100), F], y, rcond=None)[0]; c = lambda x: 100 * min(max(x, 0), 1)      # noqa: E731
    print(f"\n===== {nom}: de lo que separa a las cien mezclas sin contar el azar de las semillas ({100 * (1 - v.mean() / y.var(ddof=1)):.0f} % de la variación), explican, en mezclas que la recta no vio")
    for t_, e, l, h in zip(("la forma de la red (tres números)", "la forma y la parte de cada operador", "sólo la parte de cada operador"), (e1, e2, e3), lo, hi): print(f"  {t_:40s} {c(e):3.0f} % [{c(l):.0f}, {c(h):.0f}]")
    print(f"  agregar los operadores a la forma cambia {100 * (e2 - e1):+.0f} puntos [{100 * d[0]:+.0f}, {100 * d[1]:+.0f}]")
    print(f"  recta: {b[0]:.1f} {un} {b[1]:+.1f} por cada vez que se dobla en neuronas {b[2]:+.1f} por cada vez que se dobla en conexiones {b[3]:+.1f} por cada vez que se queda en la mitad (promedios de toda la corrida)")
