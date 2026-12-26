#!/usr/bin/env python3
"""¿Lo que importa son los sensores que se quedan sin motor? Lectura de la prueba de tamaño con la regla de docs/metodologia-aos.md, sección 60.6 (las secciones 40 y 60 se leen aparte, con tamano.py y tamano_porque.py).

  python3 analysis/tamano_hilos.py exportar      en xi: results/tamano_hilos.csv, una fila por corrida (sólo biblioteca estándar; mira la red del campeón y su examen)
  python3 analysis/tamano_hilos.py leer          aplica la regla, sólo si los tres robots están completos (20 semillas en los nueve brazos)
  python3 analysis/tamano_hilos.py inventado [semilla] [sensores|conexiones]     lo mismo con datos inventados: el examen depende de los sensores perdidos o de las conexiones que quedan

Un sensor «se perdió» si ninguna conexión suya encendida y con peso mayor que 0 llega directo a un motor. Escrito el 24 dic 2026 con 4 de las 360 corridas de Hopper y Walker2d terminadas y ninguna abierta.
"""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
N, B = 20, 10000
ROB = {"idp": ("Péndulo", 187., "s", 18, 2), "hopper": ("Hopper", 125., "m", 22, 6), "walker": ("Walker2d", 125., "m", 34, 12)}                 # nombre, puntos por unidad, unidad, entradas, motores
BR = lambda r: ("normal", "c050", "c025", "c012", "n4", "n2c2" if r == "walker" else "n4c4", "q050", "q025", "q012")  # noqa: E731
CUENTA = ("c050", "c025", "c012", "q050", "q025", "q012")
SIN = {1, 11}                                                                                          # Hopper: altura y velocidad de avance, en su sentido negativo (logs/trabajo/entradas/golpe/informe.md, 6a)

if sys.argv[1:2] == ["exportar"]:
    F = []
    for d in sorted(glob.glob("runs_cluster/AR_TAMANO_*/*/*/s*")):
        m = re.match(r"runs_cluster/AR_TAMANO_(idp|hopper|walker)/[^/]+/(\w+)/s(\d+)$", d)
        if not m or m[2] not in BR(m[1]) or not os.path.exists(d + "/generalization.txt"): continue
        e = re.search(r"test_mean=(\S+)", open(d + "/generalization.txt").read()); K, D = {}, set()
        if not e: continue
        for t in open(d + "/best_genome.txt"):
            a = t.split(); c = re.match(r"\s*\d+ (\d+)->(\d+) (\S+) (?:exc|inh) (on|off)", t)
            if c:
                if c[4] == "on" and float(c[3]) > 0: D.add((int(c[1]), int(c[2])))
            elif len(a) >= 6 and a[1] in ("in", "hid", "hidden", "out"): K[int(a[0])] = {"in": 0, "out": 2}.get(a[1], 1)
        _, u, _, ne, nm = ROB[m[1]]; I, S = sorted(i for i in K if K[i] == 0), [i for i in K if K[i] == 2]; assert (len(I), len(S)) == (ne, nm) and I == list(range(ne)), d
        x = {(p, q) for p, q in D if K[p] == 0 and K[q] == 2}; con = {p for p, _ in x}
        F.append([m[1], m[2], m[3], f"{float(e[1]) / u:.3f}", len(x), "".join("1" if i in con else "0" for i in I), sum(v == 1 for v in K.values())])
    with open("results/tamano_hilos.csv", "w", newline="") as o: w = csv.writer(o); w.writerow("robot brazo semilla examen directas conectados ocultas".split()); w.writerows(F)
    print(len(F), "corridas en results/tamano_hilos.csv"); sys.exit()

import numpy as np, pandas as pd
rng = np.random.default_rng(606)
if sys.argv[1:2] == ["leer"]: D = pd.read_csv("results/tamano_hilos.csv", dtype={"conectados": str}); D = D[D.semilla.between(1401, 1420)]
elif sys.argv[1:2] == ["inventado"]:
    g = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 1); caso = sys.argv[3] if len(sys.argv) > 3 else "sensores"; print(f"DATOS INVENTADOS (el examen depende de {caso})"); F = []
    Q = dict(normal=.63, c050=.44, c025=.25, c012=.14, n4=.13, n4c4=.40, n2c2=.40, q050=.47, q025=.24, q012=.10); NIV = dict(idp=37.1, hopper=12.3, walker=11.)
    for r, (_, _, _, ne, nm) in ROB.items():
        for b in BR(r):
            for s in range(1401, 1401 + N):
                X = g.random((ne, nm)) < Q[b]; per, f = 1 - X.any(1).mean(), X.mean()
                y = np.interp(per, [.14, .24, .52, .73], [1, .92, .46, .09]) if caso == "sensores" else np.interp(f, [.14, .25, .44, .63], [.09, .46, .92, 1])
                if r == "hopper" and caso == "sensores" and not X[list(SIN)].any(1).all(): y *= .6
                F.append([r, b, s, max(.05, NIV[r] * y + g.normal(0, 6. if r == "idp" else 2.8)), int(X.sum()), "".join("1" if v else "0" for v in X.any(1)), 0])
    D = pd.DataFrame(F, columns="robot brazo semilla examen directas conectados ocultas".split())
else: sys.exit(__doc__)

if D.duplicated(["robot", "brazo", "semilla"]).any(): sys.exit("No se lee: hay corridas repetidas")
FALTA = {r: sum(N - int(((D.robot == r) & (D.brazo == b)).sum()) for b in BR(r)) for r in ROB}
if any(FALTA.values()): sys.exit("No se lee: faltan corridas (la regla pide los tres robots completos). " + "; ".join(f"{ROB[r][0]}: {k}" for r, k in FALTA.items() if k))
D["per"] = [1 - c.count("1") / len(c) for c in D.conectados]; D["f"] = [n / ROB[r][3] / ROB[r][4] for r, n in zip(D.robot, D.directas)]; D["cuenta"] = [(1 - f) ** ROB[r][4] for r, f in zip(D.robot, D.f)]
T = lambda r, c: D[D.robot == r].pivot_table(index="semilla", columns="brazo", values=c)               # noqa: E731
EX, PER, FR, CU = ({r: T(r, c) for r in ROB} for c in ("examen", "per", "f", "cuenta"))
J = {r: rng.integers(0, N, (B, N)) for r in ROB}                                                       # las mismas semillas en todos los brazos de un robot; cada robot por su cuenta
M = {r: {b: EX[r][b].to_numpy()[J[r]].mean(1) for b in BR(r)} for r in ROB}; con = {r: {b: EX[r][b].mean() / EX[r]["normal"].mean() for b in BR(r)} for r in ROB}; sc = {r: {b: M[r][b] / M[r]["normal"] for b in BR(r)} for r in ROB}
iv = lambda x, k=97.5: np.percentile(x, [50 - k / 2, 50 + k / 2])                                      # noqa: E731

print("Por brazo: parte de las conexiones directas que queda, sensores perdidos (entre paréntesis, la cuenta) y parte del examen de la red normal que conserva")
for r, (nom, _, u, _, nm) in ROB.items():
    print(f"  {nom}, {nm} motores (red normal {EX[r]['normal'].mean():.1f} {u})")
    for b in BR(r): print(f"    {b:7s} quedan {100 * FR[r][b].mean():3.0f} %   perdidos {100 * PER[r][b].mean():3.0f} % ({100 * CU[r][b].mean():.0f})   conserva {con[r][b]:.2f} [{iv(sc[r][b])[0]:.2f}, {iv(sc[r][b])[1]:.2f}]")

e = {(r, b): 100 * abs(PER[r][b].mean() - CU[r][b].mean()) for r in ("hopper", "walker") for b in CUENTA}; m = np.mean(list(e.values()))
print(f"\n1. La cuenta (1 − f)^motores, 12 brazos de Hopper y Walker2d: error medio {m:.1f} puntos, el mayor {max(e.values()):.1f} ({max(e, key=e.get)[0]}, {max(e, key=e.get)[1]}) → " + ("SE CUMPLE (pedía 5 o menos)" if m <= 5 else "NO SE CUMPLE (pedía 5 o menos)"))

print("\n2. El orden en c012: ¿se conserva más cuanto más motores?")
for a, b in (("idp", "hopper"), ("hopper", "walker")):
    d = sc[b]["c012"] - sc[a]["c012"]; print(f"   {ROB[b][0]} menos {ROB[a][0]}: {con[b]['c012'] - con[a]['c012']:+.2f} [{iv(d)[0]:+.2f}, {iv(d)[1]:+.2f}] (IC 97.5 %) → " + ("SE CUMPLE" if iv(d)[0] > 0 else "al revés" if iv(d)[1] < 0 else "no se sabe"))

print("\n3. ¿Sensores o conexiones? Lo que conserva cada brazo, anticipado con las curvas del péndulo"); P = ("normal", "c050", "c025", "c012")
def curva(X, r, b):
    """Recta a trozos entre los cuatro brazos del péndulo; fuera de ellos, el valor del extremo."""
    k = sorted((X["idp"][p].mean(), con["idp"][p]) for p in P); return np.interp(X[r][b].mean(), [x for x, _ in k], [y for _, y in k])
E = {"sensores perdidos": [], "conexiones directas": []}
for r in ("hopper", "walker"):
    for b in P[1:]:
        s, c = curva(PER, r, b), curva(FR, r, b); E["sensores perdidos"].append(abs(s - con[r][b])); E["conexiones directas"].append(abs(c - con[r][b])); print(f"   {ROB[r][0]:9s}{b}: conserva {con[r][b]:.2f}; por sensores perdidos {s:.2f}, por conexiones {c:.2f}")
s, c = (np.mean(v) for v in E.values()); print(f"   Error medio: por sensores {s:.2f}, por conexiones {c:.2f} → " + ("SE CUMPLE: «lo que importa es cuántos sensores se pierden, no cuántas conexiones»" if c - s >= .15 else "NO SE CUMPLE (pedía que la de sensores se equivocara al menos 0.15 menos)"))

print("\n4. Hopper, redes de c012, q025 y q012: ¿rinden menos las que perdieron la altura o la velocidad de avance en su sentido negativo?")
H = D[(D.robot == "hopper") & D.brazo.isin(("c012", "q025", "q012"))].copy(); H["pierde"] = [any(c[i] == "0" for i in SIN) for c in H.conectados]; x, y = (H[H.pierde == k].examen.to_numpy() for k in (True, False))
if min(len(x), len(y)) < 5: print(f"   No se puede decir: {len(x)} redes sin alguno y {len(y)} con los dos")
else:
    # se sortean semillas (la misma en los tres brazos), como en el resto de la lectura
    W = H.pivot_table(index="semilla", columns="brazo", values="examen").to_numpy()[J["hopper"]]; K = H.pivot_table(index="semilla", columns="brazo", values="pierde").to_numpy()[J["hopper"]] > .5
    with np.errstate(invalid="ignore", divide="ignore"): q = np.where(K, W, 0).sum((1, 2)) / K.sum((1, 2)) / (np.where(~K, W, 0).sum((1, 2)) / (~K).sum((1, 2)))
    q = q[np.isfinite(q)]; z = x.mean() / y.mean(); print(f"   Sin alguno {x.mean():.1f} m ({len(x)} redes), con los dos {y.mean():.1f} m ({len(y)}); razón {z:.2f} [{iv(q, 95)[0]:.2f}, {iv(q, 95)[1]:.2f}] (IC 95 %) → " + ("SE CUMPLE" if z <= .75 and iv(q, 95)[1] < .95 else "NO SE CUMPLE (pedía 0.75 o menos, con el techo bajo 0.95)"))
    for b in ("c012", "q025", "q012"):
        h = H[H.brazo == b]; i, j = h[h.pierde].examen, h[~h.pierde].examen; print(f"      dentro de {b}: sin alguno {i.mean():.1f} m ({len(i)}), con los dos {j.mean():.1f} m ({len(j)})" if len(i) and len(j) else f"      dentro de {b}: todas {'sin alguno' if len(i) else 'con los dos'} ({len(h)})")
print("\nAl lado: el punto 4 junta tres brazos con distinta cantidad de conexiones; si dentro de cada uno la diferencia desaparece, lo que se ve es la cantidad y no esos dos sensores. El tamaño lo cuidó un controlador que no es el método de la tesis.")
