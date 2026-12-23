#!/usr/bin/env python3
"""¿Cambia durante la corrida lo que conviene? Lectura por etapa de las 100 mezclas al azar (cuaderno, regla del 22 dic 2026, 22:00).

  python3 analysis/azar100_etapas.py --exportar [idp]   en el cluster: results/azar100_curvas.csv (sólo biblioteca estándar); con nombres de robot, sólo ésos
  python3 analysis/azar100_etapas.py                 en el notebook: necesita además results/azar100_examenes.csv
  python3 analysis/azar100_etapas.py --piloto        la misma lectura con las 30 mezclas del Optuna viejo (3 semillas, media corrida)
  python3 analysis/azar100_etapas.py --simular [hopper|walker]   cuántas veces acierta la regla

Nivel de una corrida en una etapa: promedio de los dos episodios reservados de test.csv (mejor de la generación y campeón histórico, 20 episodios cada uno).
Dos ventanas: «temprana» (g375 y g750) y «media» (g1125 y g1500). «Tarde» es el examen de g3750 (100 episodios).
Todo lo que relaciona etapas se calcula entre semillas distintas de la misma mezcla: así la suerte de una corrida no cuenta como parecido.
"""
import csv, glob, os, re, sys

CURVAS, EXAM = "results/azar100_curvas.csv", "results/azar100_examenes.csv"
PUNTOS = {"hopper": 125, "walker": 125, "idp": 187}; NOMBRE = {"hopper": "Hopper", "walker": "Walker2d", "idp": "Doble péndulo"}


def curva(d, robot):
    """[(generación, nivel)] de una corrida, en metros o segundos."""
    try: L = list(csv.DictReader(open(f"{d}/test.csv")))
    except OSError: return []
    return [(int(r["gen"]), (float(r["probe_gen_best"]) + float(r["probe_best_ever"])) / 2 / PUNTOS[robot]) for r in L]


def especies(d):
    """{generación: especies en promedio en las 50 generaciones que terminan ahí}: lo mismo que mira el AOS con estado."""
    e = {}
    for r in csv.DictReader(open(f"{d}/gen.csv")): e[int(r["gen"])] = float(r["n_species"])
    return lambda g: (lambda v: sum(v) / len(v))([e[k] for k in range(max(0, g - 49), g + 1) if k in e])


if __name__ == "__main__" and "--exportar" in sys.argv:
    n = 0; solo = [a for a in sys.argv[1:] if a in PUNTOS] or list(PUNTOS)
    with open(CURVAS, "w") as f:
        w = csv.writer(f); w.writerow("robot mezcla semilla gen nivel especies".split())
        for d in sorted(glob.glob("runs_cluster/AZ100_*/*/*/s*")):
            m = re.match(r"runs_cluster/AZ100_(\w+?)/[^/]+/([^/]+)/s(\d+)$", d)
            if not m or m[1] not in solo or not os.path.exists(f"{d}/best_genome.txt"): continue
            esp = especies(d); w.writerows((m[1], m[2], m[3], g, f"{x:.4f}", f"{esp(g):.3f}") for g, x in curva(d, m[1]) if g <= 3750); n += 1
    print(f"{n} curvas en {CURVAS}"); sys.exit(0)

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from azar100_operadores import OPS, mezclas, rangos

VENTANAS = {"temprana": (375, 750), "media": (1125, 1500)}


def cruz(A, B):
    """Covarianza entre mezclas de A y B (mezclas × semillas) usando sólo semillas distintas."""
    A, B = A - A.mean(-2, keepdims=True), B - B.mean(-2, keepdims=True); M, S = A.shape[-2:]
    return ((A.sum(-1) * B.sum(-1)).sum(-1) - (A * B).sum((-1, -2))) / (S * (S - 1) * (M - 1))


def orden(E, T):
    """Correlación entre el nivel verdadero en la ventana y el verdadero al final, sin el ruido de las corridas."""
    return cruz(E, T) / np.sqrt(np.clip(cruz(E, E), 1e-3, None) * np.clip(cruz(T, T), 1e-3, None))


def ventaja(E, T):
    """Metros que llevaría, en la ventana, la mejor de 100 mezclas de esa ventana sobre la mejor de 100 del final, descontado el ruido (2.51 desvíos: el máximo
    esperado de 100). Vale 0 si el orden es el mismo o si las mezclas no difieren en la ventana. Es una cota generosa: supone que se conoce la mejor."""
    return 2.51 * (np.sqrt(np.clip(cruz(E, E), 0, None)) - cruz(E, T) / np.sqrt(np.clip(cruz(T, T), 1e-3, None)))


def arrastre(E, T):
    """Metros que quedan al final por cada metro de ventaja en la ventana, entre semillas de una misma mezcla."""
    e, t = E - E.mean(-1, keepdims=True), T - T.mean(-1, keepdims=True); return (e * t).sum((-1, -2)) / (e * e).sum((-1, -2))


def lee(E, T, uni, rng, B=3000):
    """E: {ventana: mezclas × semillas}; T: examen a media corrida; uni: exámenes de la uniforme. Devuelve el veredicto y los números."""
    M = len(T); i = rng.integers(0, M, (B, M)); U = uni.mean(); Ub = uni[rng.integers(0, len(uni), (B, len(uni)))].mean(1); R = {}
    for v, X in E.items():
        f = lambda X, T: (orden(X, T), ventaja(X, T), arrastre(X, T)); p = f(X, T); q = f(X[i], T[i]); ic = lambda x: np.percentile(x, [2.5, 97.5])
        R[v] = dict(sd=np.sqrt(max(0, cruz(X, X))), orden=(np.clip(p[0], -1, 1), *np.clip(ic(q[0]), -1, 1)), ventaja=(p[1], *ic(q[1])), arrastre=(p[2], *ic(q[2])), gana=(100 * p[1] * p[2] / U, *ic(100 * q[1] * q[2] / Ub)))
    c = {v: r["gana"][2] < 10 for v, r in R.items()}                     # cerrada: ni la cota generosa llega a 10 % de la uniforme
    return all(c.values()), c, R


def imprime(robot, E, T, uni, rng):
    ok, c, R = lee(E, T, uni, rng); un = "s" if robot == "idp" else "m"
    print(f"\n== {NOMBRE[robot]}: {len(T)} mezclas × {T.shape[1]} semillas; examen a g3750, uniforme {uni.mean():.1f} {un}, desvío verdadero entre mezclas {np.sqrt(max(0, cruz(T, T))):.2f} {un}")
    for v, r in R.items():
        o, w, a, g = r["orden"], r["ventaja"], r["arrastre"], r["gana"]
        print(f"  ventana {v} (g{VENTANAS[v][0]} y g{VENTANAS[v][1]}), desvío verdadero entre mezclas {r['sd']:.2f} {un}\n    ¿mismo orden que al final? {o[0]:+.2f} [{o[1]:+.2f}, {o[2]:+.2f}]\n    la mejor para esa ventana llevaría {w[0]:+.2f} [{w[1]:+.2f}, {w[2]:+.2f}] {un} a la mejor del final"
              f"\n    de cada {un} de ventaja quedan {a[0]:.2f} [{a[1]:.2f}, {a[2]:.2f}] al final -> cambiar de mezcla ahí daría a lo más {g[0]:+.1f} % [{g[1]:+.1f}, {g[2]:+.1f}] del nivel de la uniforme   {'CERRADA' if c[v] else 'ABIERTA'}")
    print(f"  Cambio temprano de mezcla en {NOMBRE[robot]}: {'CERRADO sin corridas' if ok else 'SIGUE ABIERTO'}"); return ok


def operadores(robot, P, E, T, rng, B=4000):
    """Relación de la parte de cada operador con el nivel en cada etapa, y si cambia entre la ventana temprana y el final."""
    a = rangos(P.T); na = np.sqrt((a ** 2).sum(1)); Y = {**{v: X.mean(1) for v, X in E.items()}, "final": T.mean(1)}; i = rng.integers(0, len(P), (B, len(P)))
    def rho(P, y): a, b = rangos(np.swapaxes(P, -1, -2)), rangos(y); return (a @ b[..., None])[..., 0] / np.sqrt((a ** 2).sum(-1) * (b ** 2).sum(-1)[..., None])
    p = {v: rho(P, y) for v, y in Y.items()}; q = {v: rho(P[i], y[i]) for v, y in Y.items()}; d, qd = p["temprana"] - p["final"], q["temprana"] - q["final"]
    print(f"\n== {NOMBRE[robot]}: relación de la parte de cada operador con el nivel (correlación de rangos), por etapa"); print(f"  {'':14s} {'temprana':>9s} {'media':>9s} {'final':>9s}   temprana − final")
    cambian = []
    for j in np.argsort(-d):
        pre = (robot, OPS[j]) == ("hopper", "perturb_w"); z = np.percentile(qd[:, j], [2.5, 97.5] if pre else [0.12, 99.88])
        t = f"95 %   predicción: sirve más al principio que al final -> {'SE CUMPLE' if z[0] > 0 else 'SALE AL REVÉS' if z[1] < 0 else 'no se confirma'}" if pre else "99.8 %" + ("  *" if z[0] > 0 or z[1] < 0 else "")
        print(f"  {OPS[j]:14s} {p['temprana'][j]:+9.2f} {p['media'][j]:+9.2f} {p['final'][j]:+9.2f}   {d[j]:+.2f} [{z[0]:+.2f}, {z[1]:+.2f}] {t}")
        if z[0] > 0 or z[1] < 0: cambian.append(OPS[j])
    return cambian


def decide(robot, cerrado, cambian):
    print(f"  DECISIÓN en {NOMBRE[robot]}: " + ("cambiar la mezcla al principio no da 10 % ni en el mejor caso; se cierra sin corridas" if cerrado else f"se puede probar un calendario con {', '.join(cambian)}" if cambian else "la cota no cierra, pero ningún operador cambia de utilidad: no hay calendario que probar; se informa la cota"))


def piloto():
    """Las 30 trials del Optuna con recursos limitados (3 semillas nuevas por trial, 3750 generaciones), con los datos guardados en el notebook."""
    D = os.path.expanduser("~/Escritorio/aoSNN/datos_tesis/"); X = {}; U = {}
    for r in csv.DictReader(open(D + "indice.csv")):
        m = re.match(r"F0_optuna20_(hopper|walker|idp)/t(\d+)$", r["carpeta"])
        if not m or r["redes"] != "20": continue
        c = dict(curva(D + r["ruta"], m[1]))
        if len(c) < 5: continue
        g = sorted(c); f = lambda a: np.interp(a, g, [c[x] for x in g]); X.setdefault(m[1], {}).setdefault(int(m[2]), []).append([np.mean([f(a) for a in v]) for v in VENTANAS.values()] + [float(r["examen_en_puntos"]) / PUNTOS[m[1]]])
    for robot, d in X.items():
        d = {k: v for k, v in d.items() if len(v) >= 3}; A = np.array([v[:3] for v in d.values()]); E = {v: A[:, :, j] for j, v in enumerate(VENTANAS)}
        imprime(robot, E, A[:, :, -1], np.array(d[1])[:, -1], np.random.default_rng(1))


def simular():
    """100 mezclas × 2 semillas con los desvíos del piloto; el orden verdadero al principio se parece mucho, a medias o nada al del final."""
    rng = np.random.default_rng(5); solo = [a for a in sys.argv if a in NOMBRE]
    for robot, U, sT, wT, par in (("hopper", 11.0, 2.8, 3.8, ((0.7, 1.4), (0.8, 2.0))), ("walker", 9.0, 1.8, 3.3, ((0.4, 1.0), (0.8, 2.0)))):
        if solo and robot not in solo: continue
        for rho in (0.9, 0.5, 0.0, -0.5):
            n = 0; dentro = 0.35                                           # correlación entre la ventaja de una semilla en la ventana y al final
            for _ in range(60):
                zT = rng.normal(size=100); T = U + sT * zT[:, None]; eT = rng.normal(size=(100, 2)); E = {}
                for v, (sE, wE) in zip(VENTANAS, par): E[v] = 3 + sE * (rho * zT + np.sqrt(1 - rho ** 2) * rng.normal(size=100))[:, None] + wE * (dentro * eT + np.sqrt(1 - dentro ** 2) * rng.normal(size=(100, 2)))
                n += lee(E, T + wT * eT, U + 3.8 * rng.normal(size=40), rng, B=400)[0]
            v = [100 * 2.51 * sE * (1 - rho) * dentro * wT / wE / U for sE, wE in par]; print(f"{NOMBRE[robot]}: parecido verdadero {rho:+.1f} (ganancia posible verdadera {v[0]:.0f} y {v[1]:.0f} %) -> la regla cierra {100 * n / 60:.0f} de cada 100 veces", flush=True)


if __name__ == "__main__":
    if "--piloto" in sys.argv: piloto(); sys.exit(0)
    if "--simular" in sys.argv: simular(); sys.exit(0)
    M = mezclas(); C, X, U = {}, {}, {}
    for r in csv.DictReader(open(CURVAS)): C.setdefault((r["robot"], r["mezcla"], int(r["semilla"])), {})[int(r["gen"])] = float(r["nivel"])
    for r in csv.DictReader(open(EXAM)):
        if r["mezcla"] == "uniforme": U.setdefault(r["robot"], []).append(float(r["examen_m"]))
        elif r["mezcla"] in M and int(r["semilla"]) in (801, 802): X[r["robot"], r["mezcla"], int(r["semilla"])] = float(r["examen_m"])
    for robot in ("hopper", "walker", "idp"):
        k = [(robot, m, s) for m in M for s in (801, 802)]
        if any(z not in X or z not in C for z in k): print(f"{NOMBRE[robot]}: primera vuelta incompleta ({sum(z in X and z in C for z in k)} de 200)"); continue
        T = np.array([[X[robot, m, s] for s in (801, 802)] for m in M]); E = {v: np.array([[np.mean([C[robot, m, s][g] for g in G]) for s in (801, 802)] for m in M]) for v, G in VENTANAS.items()}
        rng = np.random.default_rng(1); c = operadores(robot, np.array(list(M.values())), E, T, rng); decide(robot, imprime(robot, E, T, np.array(U[robot]), rng), c)
