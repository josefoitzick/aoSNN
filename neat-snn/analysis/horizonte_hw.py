#!/usr/bin/env python3
"""Población normal y corrida larga en Hopper y Walker2d (docs/metodologia-aos.md, sección 43.1). 150 redes por 7500 generaciones.

  python3 analysis/horizonte_hw.py exportar     en mullo: results/horizonte_hw.csv, una fila por corrida y sonda (biblioteca estándar)
  python3 analysis/horizonte_hw.py leer         las seis lecturas, por robot
  python3 analysis/horizonte_hw.py inventado    lo mismo con datos inventados (no escribe nada)

Las frases «también lo evita» salen sólo si pasó la lectura principal de ese robot y si el intervalo lo permite (corregido el 23 dic 2026, sección 53, con 0 corridas).
"""
import csv, glob, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CSV = "results/horizonte_hw.csv"
ENV = {"hopper": "mjhopper_h0", "walker": "mjwalker_h0"}; N0 = {"hopper": 28, "walker": 46}; C0 = {"hopper": 132, "walker": 408}; ROB = {"hopper": "Hopper", "walker": "Walker2d"}
BR = {"estandar": "NEAT, tasas estándar", "est_simple": "NEAT con AOS con estado simple", "est_congelar": "NEAT sin tocar la estructura", "uniforme": "repartir parejo"}
if sys.argv[1:2] == ["exportar"]:
    F = []
    for r, e in ENV.items():
        for f in sorted(glob.glob(f"runs_cluster/AR_HORIZONTEhw_{r}/{e}/*/s*/test.csv")):
            d = os.path.dirname(f); b, s = d.split("/")[-2:]
            if not (os.path.exists(d + "/generalization.txt") and os.path.getsize(d + "/generalization.txt")): continue          # sólo corridas terminadas
            L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); G = {int(l[0]): l for l in L[1:] if len(l) == len(L[0])}
            T = [l.split(",") for l in open(f).read().split("\n") if l]; p = T[0].index("probe_gen_best")
            for l in T[1:]: g = min(int(l[0]), max(G)); F.append([r, b, s[1:], l[0], f"{float(l[p]) / 125:.3f}", f"{float(G[g][i]) / N0[r]:.3f}", f"{float(G[g][j]) / C0[r]:.3f}"])
    with open(CSV, "w") as o: w = csv.writer(o); w.writerow("robot brazo semilla generacion sonda neuronas conexiones".split()); w.writerows(F)
    print(len(F), "sondas en", CSV); sys.exit()
import numpy as np
from scipy.stats import t as T_


def version():
    """La versión del AOS con estado simple con que se escribió data/ciclo/HORIZONTEhw.txt y la de data/politica/elegida.txt: tienen que ser la misma."""
    f, e = "data/ciclo/HORIZONTEhw.txt", "data/politica/elegida.txt"
    if not (os.path.exists(f) and os.path.exists(e)): return "no se encuentra el archivo de tareas o elegida.txt"
    a = "mantiene" if any(l.startswith("est_simple") and "--forma-modo mantiene" in l for l in open(f)) else "aprende"; L = [l.split()[0] for l in open(e) if l.strip() and l[0] != "#"]
    return f"AOS con estado simple = {a}" + (" (la adoptada)" if len(L) == 2 and L[0] == a else f". OJO: elegida.txt dice {L[0]}" + ("" if len(L) == 2 else ", todavía sin decidir con el piloto"))


def leer(F):
    pasa, tope = {}, {}
    for r in ENV:
        X = {}
        for l in F:
            if l["robot"] == r: X.setdefault(l["brazo"], {}).setdefault(int(l["semilla"]), {})[int(l["generacion"])] = (float(l["sonda"]), float(l["neuronas"]), float(l["conexiones"]))
        N = lambda b, g: {s: np.mean([v[0] for _, v in sorted(d.items(), key=lambda t: abs(t[0] - g))[:3]]) for s, d in X.get(b, {}).items() if max(d) >= 7490}      # noqa: E731  nivel: promedio de las tres sondas más cercanas
        n = {b: len(N(b, 7500)) for b in BR}; print(f"\n== {ROB[r]}: corridas terminadas " + ", ".join(f"{BR[b]} {n[b]}" for b in BR))
        if min(n.values()) < 10: print("   faltan corridas: no se lee"); continue
        S = sorted(N("estandar", 7500)); lv = {(b, g): np.log([max(N(b, g)[s], 1e-3) for s in S]) for b in BR for g in (1000, 7500)}
        for b in BR: print(f"   {BR[b]:32s}" + "   ".join(f"g{g}: {np.mean(list(N(b, g).values())):4.1f} m, {np.median([d[min(d, key=lambda k: abs(k - g))][1] for d in X[b].values()]):4.1f} veces las neuronas, {np.median([d[min(d, key=lambda k: abs(k - g))][2] for d in X[b].values()]):4.1f} las conexiones" for g in (1000, 7500)))
        def ic(v, k): v = np.asarray(v); h = T_.ppf(.5 + k / 200, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v)); return np.exp(v.mean()), np.exp(v.mean() - h), np.exp(v.mean() + h)
        tx = lambda q: f"×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]"                                                                    # noqa: E731
        A = lv[("est_simple", 7500)] - lv[("estandar", 7500)]; q = ic(A, 97.5); pasa[r], tope[r] = q[1] > 1, q[2]
        print(f"   1. Principal, AOS con estado simple / NEAT estándar en la 7500: {tx(q)} (97.5 %) → " + ("con la población normal y una corrida larga, el AOS con estado simple mejora a NEAT en este robot" if q[1] > 1 else "rinde menos que NEAT estándar" if q[2] < 1 else "no pasa"))
        q = ic(A - (lv[("est_simple", 1000)] - lv[("estandar", 1000)]), 95); print(f"   2. Esa ventaja en la 7500 contra la de la 1000: {tx(q)} (95 %) → " + ("aparece con las generaciones" if q[1] > 1 else "se achica con las generaciones" if q[2] < 1 else "no se ve que cambie"))
        for k, b, n in ((3, "uniforme", "repartir parejo"), (4, "est_congelar", "no tocar la estructura")):
            q = ic(lv[("est_simple", 7500)] - lv[(b, 7500)], 95); z = ic(lv[(b, 7500)] - lv[("estandar", 7500)], 95)
            print(f"   {k}. Contra {n}: {tx(q)} (95 %); {n} contra NEAT estándar: {tx(z)} → " + ((f"{n} no basta" if pasa[r] else f"rinde más que {n}") if q[1] > 1 else f"rinde menos que {n}" if q[2] < 1 else "no se separan" if not pasa[r] else
                  f"{n} también lo evita, y se dice al lado del resultado principal" if z[1] > 1 or (q[1] > 1 / 1.10 and q[2] < 1.10) else f"no se puede decir si {n} también lo evita: entre {100 * (q[1] - 1):.0f} y {100 * (q[2] - 1):.0f} %"))
        q = ic(lv[("est_simple", 7500)] - lv[("est_simple", 1000)], 95); print(f"   5. El AOS con estado simple, de la 1000 a la 7500: {tx(q)} (95 %) → " + ("seguir evolucionando mejora al robot si se cuida el tamaño de la red" if q[1] > 1 else "seguir evolucionando lo empeora" if q[2] < 1 else "seguir evolucionando no lo mejora"))
        q = ic(lv[("estandar", 7500)] - lv[("estandar", 1000)], 95); print(f"      y NEAT estándar: {tx(q)}")
    if len(pasa) == 2 and not any(pasa.values()): print("\nNo pasa en ninguno: " + "; ".join(f"{ROB[r]}, " + ("la corrida larga no estropea a NEAT aunque la red crezca" if tope[r] < 1.10 else "no se pudo ver") for r in ENV))


if sys.argv[1:2] == ["inventado"]:
    rng = np.random.default_rng(431)
    for nom, k in (("pasa", 1.0), ("plano", 0.0)):
        print(f"\n######## inventado: {nom}"); F = []
        for r, b0 in (("hopper", 13.), ("walker", 13.)):
            for b, f in (("estandar", -.35 * k), ("est_simple", .15), ("est_congelar", .05), ("uniforme", .1)):
                for s in range(1381, 1391):
                    u = rng.normal(0, .1)
                    F += [dict(robot=r, brazo=b, semilla=s, generacion=g, sonda=max(.2, b0 * (1 - np.exp(-g / 400)) * np.exp(f * g / 7500 + u + rng.normal(0, .1))), neuronas=1 + (10 * g / 7500 if b == "estandar" else .1), conexiones=1) for g in range(250, 7501, 250)]
        leer(F)
elif sys.argv[1:2] == ["leer"]: print(version()); leer(list(csv.DictReader(open(CSV))))
elif __name__ == "__main__": sys.exit(__doc__)
