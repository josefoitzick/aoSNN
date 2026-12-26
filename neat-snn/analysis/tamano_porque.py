#!/usr/bin/env python3
"""¿Por qué una mala mezcla hunde al péndulo y casi no toca a Hopper y Walker2d? Lectura de la prueba de tamaño con la regla de docs/metodologia-aos.md, sección 60 (la sección 40 se lee aparte, con analysis/tamano.py).

  python3 analysis/tamano_porque.py leer         con results/tamano.csv (sale de `analysis/tamano.py exportar`, en xi); sólo si los tres robots están completos
  python3 analysis/tamano_porque.py inventado [semilla] [aguanta|igual]    lo mismo con datos inventados

Escrito el 24 dic 2026 con 0 corridas de Hopper y Walker2d terminadas. Las predicciones están copiadas de la tabla de la sección 60 y no se tocan.
"""
import os, sys
import numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
N, B = 20, 10000
ROB = {"idp": ("Péndulo", "s"), "hopper": ("Hopper", "m"), "walker": ("Walker2d", "m")}
BR = lambda r: ("normal", "c050", "c025", "c012", "n4", "n2c2" if r == "walker" else "n4c4", "q050", "q025", "q012")  # noqa: E731
COL = ("entradas por neurona", "sólo las neuronas", "sólo las conexiones", "las dos cosas")
PRE = {"hopper": dict(normal=(12.3, 12.0, 12.0, 12.3), c050=(12.3, 12.2, 11.8, 12.4), c025=(11.4, 12.2, 10.8, 12.0), c012=(9.4, 12.2, 9.7, 11.0), n4=(8.2, 8.8, 12.0, 9.0), n4c4=(11.6, 8.8, 7.9, 8.6)),
       "walker": dict(normal=(11.1, 11.2, 10.7, 11.0), c050=(11.8, 11.2, 11.9, 11.9), c025=(11.8, 11.2, 11.6, 12.1), c012=(10.6, 11.2, 9.0, 10.1), n4=(9.5, 9.6, 10.7, 10.1), n2c2=(11.9, 11.0, 9.2, 10.1))}
rng = np.random.default_rng(60)

if sys.argv[1:2] == ["leer"]:
    D = pd.read_csv("results/tamano.csv"); D = D[D.semilla.between(1401, 1420) & ((D.version == "mantiene") | D.brazo.str.startswith("q"))].drop_duplicates(["robot", "brazo", "semilla"])
elif sys.argv[1:2] == ["inventado"]:
    g = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 1); caso = sys.argv[3] if len(sys.argv) > 3 else "aguanta"; print(f"DATOS INVENTADOS ({caso})")
    PEN = dict(normal=37.1, c050=34.3, c025=17., c012=3.2, n4=3., n4c4=24.3, q050=7.7, q025=2.1, q012=1.2); F = []
    for r in ROB:
        for b in BR(r):
            m = PEN[b] if r == "idp" else (12.3 * PEN[b if b != "n2c2" else "n4c4"] / 37.1 if caso == "igual" else PRE[r][b][3] if b in PRE[r] else 11.)
            F += [["mantiene", r, b, s, max(.05, m + g.normal(0, 8. if r == "idp" else 2.8)), 1.] for s in range(1401, 1401 + N)]
    D = pd.DataFrame(F, columns="version robot brazo semilla examen obedece".split())
else: sys.exit(__doc__)

T = {r: D[D.robot == r].pivot_table(index="semilla", columns="brazo", values="examen") for r in ROB}
FALTA = {r: {b: N - (int(T[r][b].notna().sum()) if b in T[r] else 0) for b in BR(r)} for r in ROB}; FALTA = {r: {b: k for b, k in f.items() if k} for r, f in FALTA.items()}
if any(FALTA.values()): sys.exit("No se lee: faltan corridas (la regla pide los tres robots completos). " + "; ".join(f"{ROB[r][0]}: {sum(f.values())}" for r, f in FALTA.items() if f))
J = {r: rng.integers(0, N, (B, N)) for r in ROB}                                                       # las mismas semillas en todos los brazos de un robot; cada robot por su cuenta
M = {r: {b: T[r][b].to_numpy()[J[r]].mean(1) for b in BR(r)} for r in ROB}
fr = lambda r, b: T[r][b].mean() / T[r]["normal"].mean()                                              # noqa: E731
sf = lambda r, b: M[r][b] / M[r]["normal"]                                                            # noqa: E731
iv = lambda x, k=97.5: np.percentile(x, [50 - k / 2, 50 + k / 2])                                     # noqa: E731
tx = lambda m, x, s="": f"{m:{s}.2f} [{iv(x)[0]:{s}.2f}, {iv(x)[1]:{s}.2f}]"                          # noqa: E731
ob = D.groupby(["robot", "brazo"]).obedece.median() if "obedece" in D else {}

print("Examen medio de 20 semillas y, al lado, qué parte conserva de la red normal (intervalo de 97.5 %)")
for b in ("normal", "c050", "c025", "c012", "n4", "n4c4", "n2c2", "q050", "q025", "q012"):
    print(f"  {b:7s}" + "   ".join(f"{ROB[r][0]} {T[r][b].mean():5.1f} {ROB[r][1]}  {tx(fr(r, b), sf(r, b))}" + ("" if b[0] == "q" or ob[r, b] >= .8 else " NO OBEDECE") if b in BR(r) else f"{ROB[r][0]:s} —".ljust(34) for r in ROB))

print("\n1. Principal: ¿Hopper y Walker2d aguantan quedarse con un cuarto de las conexiones, y el péndulo no?"); pasa = {}
for r in ("hopper", "walker"):
    d = sf(r, "c025") - sf("idp", "c025"); mas, piso = iv(d)[0] > 0, iv(sf(r, "c025"))[0] > .75; pasa[r] = mas and piso
    print(f"   {ROB[r][0]}: conserva {tx(fr(r, 'c025'), sf(r, 'c025'))}; más que el péndulo por {tx(fr(r, 'c025') - fr('idp', 'c025'), d, '+')} → " + ("se cumple" if pasa[r] else "aguanta más que el péndulo, pero también lo paga" if mas else "no se distingue del péndulo" if iv(d)[1] > 0 else "aguanta menos que el péndulo"))
R1 = all(pasa.values()); print("   → " + ("SE CUMPLE en los dos" if R1 else "NO SE CUMPLE" + (f" (sólo en {ROB[[r for r in pasa if pasa[r]][0]][0]})" if any(pasa.values()) else "")))

print("\n2. ¿Y quedarse con una red sorteada? (se esperaba que q050 conservara 0.80 o más)")
for r in ("hopper", "walker"):
    for b in ("q050", "q025"): print(f"   {ROB[r][0]}, {b}: conserva {tx(fr(r, b), sf(r, b))}; más que el péndulo por {tx(fr(r, b) - fr('idp', b), sf(r, b) - sf('idp', b), '+')}" + ("" if b == "q025" else " → " + ("como se esperaba" if fr(r, b) >= .8 else "menos de lo esperado")))

print("\n3. ¿Las neuronas de más dañan aunque lleven sus conexiones?"); dano = {}
for r, b in (("hopper", "n4c4"), ("walker", "n2c2")):
    lo, hi = iv(sf(r, b)); dano[r] = hi < 1; print(f"   {ROB[r][0]}, {b}: conserva {tx(fr(r, b), sf(r, b))} → " + ("dañan" if hi < 1 else "rinde más que la normal" if lo > 1 else "no se sabe"))

print("\n4. ¿Qué explicación acierta más? Error medio en metros, seis brazos por robot"); E = {}
for r in ("hopper", "walker"):
    E[r] = [np.mean([abs(PRE[r][b][i] - T[r][b].mean()) for b in PRE[r]]) for i in range(4)]; print(f"   {ROB[r][0]}: " + "; ".join(f"{c} {e:.1f}" for c, e in zip(COL, E[r])))
e = np.mean([E["hopper"], E["walker"]], axis=0); o = np.argsort(e); print("   Los dos: " + "; ".join(f"{c} {x:.1f}" for c, x in zip(COL, e)) + " → " + (f"acierta más «{COL[o[0]]}»" if e[o[1]] - e[o[0]] > .7 else "ninguna se separa de las otras por más de 0.7 m"))

print("\nQué se escribe: " + ("«una mala mezcla hunde al péndulo porque sus motores necesitan casi todos los sensores; a Hopper y Walker2d les basta con un cuarto, y por eso ahí casi cualquier mezcla sirve»" if R1 and all(dano.values()) else "pasa la 1 y no la 3: vale lo de las conexiones; lo de las neuronas de más sólo donde salió" if R1 else "la 1 no pasa: esa explicación se bota y se dice") + ".\nAl lado: vale para este controlador, este presupuesto y tres robots, y el tamaño lo cuidó un controlador que no es el método de la tesis.")
