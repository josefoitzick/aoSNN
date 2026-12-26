#!/usr/bin/env python3
"""Junta en un solo archivo las decisiones de todos los episodios de entrenamiento terminados (metodología, sección 56). En mullo: ~/neat-venv/bin/python analysis/rl_exporta.py
Salida: results/rl_decisiones.csv.gz (una fila por decisión) y results/rl_episodios.csv (una fila por episodio, con su examen en segundos o metros)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, pandas as pd, rl_aos as R, rl_ppo as P
from multiprocessing import Pool
def una(z):
    r, a, t, i, d = z; x = pd.read_csv(d + "/politica.csv"); e = R.examen(d) / R.UNI[r]
    g = pd.read_csv(d + "/gen.csv", usecols=["mean_neurons", "mean_conns"])
    y = pd.DataFrame(dict(robot=r, algo=a, tanda=t, episodio=i, k=np.arange(len(x)), neur=x.neur, conns=x.conns, L=x.L, tend=x.trend, silen=x.silent, esp=x.species, T=x.Tb, accion=x.accion, prob=x.prob))
    return y.round(5), (r, a, t, i, e, g.mean_neurons.iloc[-50:].mean() / g.mean_neurons.iloc[0], g.mean_conns.iloc[-50:].mean() / g.mean_conns.iloc[0])
if __name__ == "__main__":
    os.chdir(R.AQUI); Z = []
    for r in R.ENV:
        for a, nt in (("azar", 0), ("q", 4), ("sarsa", 4), ("gemelo", 4), ("ppo", 6)):
            for t in ([0] if a == "azar" else range(1, nt + 1)):
                for i in range(100 if t == 0 else 40):
                    d = P.carpeta(r, t, i) if a == "ppo" else R.carpeta("q" if a == "azar" else a, t, r, i)
                    if R.listo(d): Z.append((r, a, t, i, d))
    with Pool(12) as p: S = p.map(una, Z, 8)
    pd.concat([s[0] for s in S]).to_csv("results/rl_decisiones.csv.gz", index=False); E = pd.DataFrame([s[1] for s in S], columns="robot algo tanda episodio examen neuronas_fin conexiones_fin".split()); E.round(4).to_csv("results/rl_episodios.csv", index=False)
    print(E.groupby(["robot", "algo", "tanda"]).examen.agg(["count", "mean", "std"]).round(2).to_string())
