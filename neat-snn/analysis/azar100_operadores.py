#!/usr/bin/env python3
"""¿Qué tienen en común las mezclas malas? (cuaderno docs/notes/autoresearch-aos.md, regla del 22 dic 2026, 21:18)

  python3 analysis/azar100_operadores.py [results/azar100_examenes.csv]
  python3 analysis/azar100_operadores.py --simular        cuántas veces acierta la regla si un operador pesa de verdad

Correlación de rangos entre la parte de cada operador en las 100 mezclas sorteadas y el examen medio de las semillas 801-802, por robot.
Tres predicciones escritas antes (intervalo de 95 %); los otros 18 pares se informan con intervalo de 99.7 % y no deciden.
"""
import csv, sys
import numpy as np

OPS = "perturb_w reassign_w add_conn add_node toggle flip_polarity neuron_type i_offset tau del_conn del_node".split()
NOMBRE = {"hopper": "Hopper", "walker": "Walker2d", "idp": "Doble péndulo"}
PRED = {("walker", "perturb_w"): 1, ("hopper", "flip_polarity"): 1, ("hopper", "add_node"): -1, ("walker", "add_node"): -1}


def mezclas():
    M = {}
    for l in open("data/rates/azar100.txt"):
        if l.strip(): k, v = l.split(); M[k] = np.array([float(x) for x in v.split(",")])
    assert len(M) == 100
    return M


def rangos(x):
    o = np.argsort(np.argsort(x, axis=-1), axis=-1).astype(float); return o - o.mean(axis=-1, keepdims=True)


def rho(P, y):
    """Correlación de rangos de cada columna de P (mezclas × operadores) con y."""
    a, b = rangos(P.T), rangos(y); return (a @ b) / np.sqrt((a ** 2).sum(1) * (b ** 2).sum())


def intervalos(P, y, rng, B=4000):
    Q = np.array([rho(P[i], y[i]) for i in rng.integers(0, len(y), (B, len(y)))])
    return np.percentile(Q, [2.5, 97.5], axis=0), np.percentile(Q, [0.15, 99.85], axis=0)


def lee(robot, P, y, rng):
    r = rho(P, y); (a, b), (c, d) = intervalos(P, y, rng); print(f"\n== {NOMBRE[robot]}: correlación de rangos entre la parte de cada operador y el examen (100 mezclas)")
    for k in np.argsort(-r):
        s = PRED.get((robot, OPS[k]))
        if s: v = "SE CUMPLE" if (a[k] > 0 if s > 0 else b[k] < 0) else "SALE AL REVÉS" if (b[k] < 0 if s > 0 else a[k] > 0) else "no se confirma"; t = f"[{a[k]:+.2f}, {b[k]:+.2f}] 95 %    predicción: {'más es mejor' if s > 0 else 'más es peor'} -> {v}"
        else: t = f"[{c[k]:+.2f}, {d[k]:+.2f}] 99.7 %" + ("  *" if c[k] > 0 or d[k] < 0 else "")
        print(f"  {OPS[k]:14s} {r[k]:+.2f} {t}")


def simular():
    """Examen = nivel de la mezcla + ruido de dos semillas (desvíos de la sección 34); un operador explica la fracción f de la varianza entre mezclas."""
    P = np.array(list(mezclas().values())); rng = np.random.default_rng(7); Z = (P - P.mean(0)) / P.std(0)
    for robot, entre, dentro in (("hopper", 2.8, 3.8), ("walker", 1.8, 3.3)):
        for f in (0.0, 0.15, 0.3):
            n = 0
            for _ in range(200):
                y = entre * (np.sqrt(f) * Z[:, 0] + np.sqrt(1 - f) * rng.normal(size=100)) + rng.normal(0, dentro / np.sqrt(2), 100)
                n += intervalos(P[:, :1], y, rng, 300)[0][0][0] > 0
            print(f"{NOMBRE[robot]}: si el operador explica {100 * f:.0f} % de las diferencias entre mezclas, la predicción se cumple en {n / 2:.0f} de cada 100")


if __name__ == "__main__":
    if "--simular" in sys.argv: simular(); sys.exit(0)
    f = sys.argv[1] if len(sys.argv) > 1 else "results/azar100_examenes.csv"; M = mezclas(); X = {}
    for r in csv.DictReader(open(f)):
        if r["mezcla"] in M and int(r["semilla"]) in (801, 802): X.setdefault(r["robot"], {}).setdefault(r["mezcla"], []).append(float(r["examen_m"]))
    for robot in ("hopper", "walker", "idp"):
        d = X.get(robot, {})
        if len(d) != 100 or any(len(v) != 2 for v in d.values()): print(f"{NOMBRE[robot]}: primera vuelta incompleta ({sum(map(len, d.values()))} de 200)"); continue
        lee(robot, np.array([M[k] for k in M]), np.array([np.mean(d[k]) for k in M]), np.random.default_rng(1))
