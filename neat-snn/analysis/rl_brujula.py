#!/usr/bin/env python3
"""¿Orienta el premio nuevo, el avance del robot? (cuaderno, 23 dic 2026, 23:05; la predicción se escribió antes de leer la tanda 0). En el notebook: python3 analysis/rl_brujula.py
Con los 100 episodios de decisiones al azar de cada robot: cuánto avanzó el robot en los 10 tramos siguientes a elegir cada operador (descuento 0.95, menos el promedio de cada tramo).
Esa lista, promediada con la mezcla, contra el examen de las cien mezclas (semillas 801 y 802), que son otras corridas. Al lado, la misma cuenta con el premio de AP."""
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
OPS = "perturb_w reassign_w add_conn add_node toggle flip_polarity neuron_type i_offset tau del_conn del_node".split(); NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}
D = pd.read_csv("results/rl_decisiones.csv.gz"); D = D[D.algo == "azar"]; E = pd.read_csv("results/azar100_examenes.csv"); E = E[E.semilla.isin([801, 802])]; Q = pd.read_csv("data/prediccion/brujula_puntaje.csv").set_index("mezcla"); rng = np.random.default_rng(0)
M = {l.split()[0]: np.array([float(v) for v in l.split()[1].split(",")]) for l in open("data/rates/azar100.txt") if l.startswith("m")}; X = np.array([M[m] for m in Q.index]); rk = lambda x: pd.Series(np.asarray(x, float)).rank().to_numpy(); rho = lambda a, b: np.corrcoef(rk(a), rk(b))[0, 1]
H, G = 10, .95; w = G ** np.arange(H)
for r, nom in NOM.items():
    d = D[D.robot == r]; n = d.episodio.nunique()
    if n < 100: print(f"{nom}: van {n} de 100 episodios; se lee con los 100"); continue
    T = d.pivot(index="episodio", columns="k", values="T").to_numpy(); A = d.pivot(index="episodio", columns="k", values="accion").to_numpy(int); R = np.diff(T, axis=1); R = R - R.mean(0); K = R.shape[1]
    F = np.array([[(R[i, k:k + H] * w[: min(H, K - k)]).sum() for k in range(K)] for i in range(n)]); F -= F.mean(0); y = E[E.robot == r].groupby("mezcla").examen_m.mean().reindex(Q.index).to_numpy()
    g = lambda I: np.array([F[I][A[I][:, :K] == a].mean() for a in range(11)]); q = g(np.arange(n)); c = rho(X @ q, y); p = rho(Q[r], y); B = []
    for _ in range(2000): I, J = rng.integers(0, n, n), rng.integers(0, 100, 100); v = X @ g(I); B.append((rho(v[J], y[J]), rho(Q[r].to_numpy()[J], y[J])))
    B = np.array(B); a, b, e = np.percentile(B[:, 0], [2.5, 97.5]), np.percentile(B[:, 1], [2.5, 97.5]), np.percentile(B[:, 0] - B[:, 1], [2.5, 97.5])
    print(f"{nom:14s} avance del robot {c:+.2f} [{a[0]:+.2f}, {a[1]:+.2f}]   premio de AP {p:+.2f} [{b[0]:+.2f}, {b[1]:+.2f}]   diferencia {c - p:+.2f} [{e[0]:+.2f}, {e[1]:+.2f}]"); o = np.argsort(-q); print("     de más a menos: " + ", ".join(f"{OPS[i]} {q[i]:+.2f}" for i in o))
