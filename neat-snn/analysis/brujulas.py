#!/usr/bin/env python3
"""¿Hacia dónde apunta lo que aprende un AOS sin estado? (docs/notes/autoresearch-aos.md, 23 dic 2026, 22:18; la predicción para Walker2d se escribió antes de leer su filtro)

  python3 analysis/brujulas.py
Brújula del puntaje: premio medio que AP le da a cada operador en la sonda (data/prediccion/brujula_puntaje.csv), promediado con la mezcla. Brújula del tamaño: forma medida de la red en la recta congelada de azar100_tamano.py.
Las dos contra el examen de las cien mezclas (primera vuelta, semillas 801 y 802), correlación de rangos con intervalo de 95 % por remuestreo de mezclas.
"""
import os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
FORMA = {"idp": (0.86, -0.498, 0.289, -0.250), "hopper": (0.94, -0.104, -0.133, -0.080), "walker": (0.79, -0.060, -0.233, -0.076)}; NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}
Q = pd.read_csv("data/prediccion/brujula_puntaje.csv").set_index("mezcla"); E = pd.read_csv("results/azar100_examenes.csv"); T = pd.read_csv("results/azar100_tamano.csv"); rng = np.random.default_rng(1)
rk = lambda x: pd.Series(np.asarray(x, float)).rank().to_numpy()                       # noqa: E731
rho = lambda a, b: np.corrcoef(rk(a), rk(b))[0, 1]                                     # noqa: E731
for r, nom in NOM.items():
    e = E[(E.robot == r) & E.mezcla.isin(Q.index) & E.semilla.isin([801, 802])]; t = T[(T.robot == r) & T.mezcla.isin(Q.index) & T.semilla.isin([801, 802])]
    if len(e) != 200 or len(t) != 200: print(nom, "incompleto", len(e), len(t)); continue
    y = e.groupby("mezcla").examen_m.mean().reindex(Q.index).to_numpy(); k = FORMA[r]; f = (k[0] + k[1] * t.crece + k[2] * t.mas + k[3] * t.menos).groupby(t.mezcla).mean().reindex(Q.index).to_numpy(); v = Q[r].to_numpy()
    I = rng.integers(0, 100, (6000, 100)); A, B = np.array([(rho(v[i], y[i]), rho(f[i], y[i])) for i in I]).T; q = lambda z: np.percentile(z, [2.5, 97.5])          # noqa: E731
    a, b, d = q(A), q(B), q(B - A); s = f"{nom:14s} puntaje del hijo {rho(v, y):+.2f} [{a[0]:+.2f}, {a[1]:+.2f}]   tamaño de la red {rho(f, y):+.2f} [{b[0]:+.2f}, {b[1]:+.2f}]   diferencia {rho(f, y) - rho(v, y):+.2f} [{d[0]:+.2f}, {d[1]:+.2f}]"
    if r == "walker": s += f"\n   predicción 1 (la del puntaje no orienta: tope bajo +0.35): {'SE CUMPLE' if a[1] < .35 else 'NO SE CUMPLE'}\n   predicción 2 (la del tamaño orienta más: diferencia sobre 0): {'SE CUMPLE' if d[0] > 0 else 'NO SE CUMPLE'}"
    print(s)
