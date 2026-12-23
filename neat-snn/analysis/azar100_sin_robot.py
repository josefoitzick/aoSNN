#!/usr/bin/env python3
"""¿Se puede saber qué tan buena es una mezcla sin correr el robot? (docs/notes/autoresearch-aos.md, 23 dic 2026; predicción escrita con el filtro corriendo y sin leerlo)

  python3 analysis/azar100_sin_robot.py leer [examenes.csv]
Predicción (data/prediccion/azar100_sin_robot.json): la mezcla entra a un NEAT donde el puntaje es un número al azar («sombra neutral»), se mide la forma que toma la red en 3750 generaciones y la recta congelada de
azar100_tamano.py la convierte en nivel. No usa ninguna corrida del filtro. Se compara con el examen de las 100 mezclas (semillas 801 y 802) y con las 10 peores oficiales.
Regla: pasa en un robot si, de lo que separa a las mezclas sin contar el azar de las semillas, la predicción explica más de la mitad (piso del intervalo de 95 %).
«Elegir sin robot» (cuaderno, 23 dic 2026, 06:41): las 10 mezclas mejor puestas por la predicción contra las cien y contra la mejor referencia (Optuna o uniforme) a media corrida.
"""
import json, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if sys.argv[1:2] != ["leer"]: sys.exit(__doc__)
import numpy as np, pandas as pd
NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}; P = json.load(open("data/prediccion/azar100_sin_robot.json")); E = pd.read_csv(sys.argv[2] if len(sys.argv) > 2 else "results/azar100_examenes.csv"); rng = np.random.default_rng(0)
rk = lambda x: pd.Series(x).rank().to_numpy()                                       # noqa: E731
M = {l.split()[0]: [float(x) for x in l.split()[1].split(",")] for l in open("data/rates/azar100.txt") if l[0] == "m"}
for r, nom in NOM.items():
    t = E[(E.robot == r) & E.mezcla.str.fullmatch(r"m\d{3}") & E.semilla.isin([801, 802])]; z = t.groupby("mezcla").examen_m
    if z.ngroups != 100 or z.size().min() < 2: print(f"{nom}: primera vuelta incompleta ({len(t)} de 200)"); continue
    m = list(z.mean().index); y, v = z.mean().to_numpy(), z.var().to_numpy() / z.size().to_numpy()
    def parte(j, p): rel = 1 - v[j].mean() / y[j].var(ddof=1); c = np.corrcoef(y[j], p[j])[0, 1]; return c, np.corrcoef(rk(y[j]), rk(p[j]))[0, 1], rel, np.sign(c) * c * c / max(rel, .05)
    I = rng.integers(0, 100, (4000, 100)); f = f"data/rates/azar100_{r}_peores10.txt"; peor = open(f).read().split() if os.path.exists(f) else [m[i] for i in np.argsort(y)[:10]]
    print(f"\n===== {nom}: examen de las 100 mezclas contra tres predicciones hechas sin correr el robot")
    for q, p in (("NEAT sin robot + recta", np.array([P[r][k] for k in m])), ("agregar − borrar neurona", -np.array([M[k][3] - M[k][10] for k in m])), ("agregar − borrar conexión", np.array([M[k][2] - M[k][9] for k in m]))):
        o0 = np.argsort(p); p = np.maximum(p, 0) if q[:4] == "NEAT" else p                # un examen no baja de 0: la recta se corta ahí (decidido el 23 dic, 04:03, antes de leer); el orden de las peores usa el valor sin cortar
        c, s, rel, ex = parte(np.arange(100), p); B = np.array([parte(j, p) for j in I]); lo, hi = np.percentile(B, [2.5, 97.5], axis=0); o = [m[i] for i in o0]
        print(f"  {q:26s} correlación {c:+.2f} [{lo[0]:+.2f}, {hi[0]:+.2f}], de rangos {s:+.2f} [{lo[1]:+.2f}, {hi[1]:+.2f}]; de lo no azaroso ({100 * rel:.0f} %) explica {100 * min(ex, 1):.0f} % [{100 * lo[3]:.0f}, {100 * min(hi[3], 1):.0f}]; de las 10 peores{'' if os.path.exists(f) else ' (primera vuelta)'}, {len(set(peor) & set(o[:10]))} entre sus 10 y {len(set(peor) & set(o[:25]))} entre sus 25" + ("" if q[0] != "N" else "  → " + ("PASA" if lo[3] > .5 else "NO PASA")))
    k10 = np.argsort(-np.array([P[r][k] for k in m]))[:10]; ref = {b: E[(E.robot == r) & (E.mezcla == b)].examen_m for b in ("optuna", "uniforme")}; ref = {b: x for b, x in ref.items() if len(x) >= 2}; b = max(ref, key=lambda q: ref[q].mean()); R = ref[b].to_numpy()
    d = [y[k10[rng.integers(0, 10, 10)]].mean() - y[rng.integers(0, 100, 100)].mean() for _ in range(4000)]; f = [y[k10[rng.integers(0, 10, 10)]].mean() / R[rng.integers(0, len(R), len(R))].mean() for _ in range(4000)]; d, f = np.percentile(d, [2.5, 97.5]), np.percentile(f, [2.5, 97.5])
    print(f"  Elegir sin robot: las 10 mejor puestas ({' '.join(m[i] for i in k10)}) promedian {y[k10].mean():.1f}; las cien {y.mean():.1f}, diferencia {y[k10].mean() - y.mean():+.1f} [{d[0]:+.1f}, {d[1]:+.1f}] → {'sirve para elegir' if d[0] > 0 else 'no sirve'}; {y[k10].mean() / R.mean():.2f} [{f[0]:.2f}, {f[1]:.2f}] de {b} ({R.mean():.1f}, n {len(R)}) → {'llega' if y[k10].mean() / R.mean() >= .9 else 'no llega'} a 0.90")
