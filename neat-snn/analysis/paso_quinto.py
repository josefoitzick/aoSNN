#!/usr/bin/env python3
"""Control del paso, sin corridas nuevas (cuaderno, «Cambios a H1, H2 y H4»): con qué paso 20 de cada 100 hijos superan a su padre en cada etapa.

  python3 analysis/paso_quinto.py [runs_cluster/SONDA_csv]

Usa los hijos de la sonda que mueven el 90 % de los pesos con desviación 0.1, 0.25, 0.5, 1, 2 y 4. «reevaluado»: el hijo supera a su padre en los mismos
8 episodios nuevos (lo que vale de verdad). «como lo ve NEAT»: 4 episodios contra el puntaje guardado del padre, que tuvo suerte. IC 95 % remuestreando
poblaciones. Regla escrita antes: si entre g75 y g1875 el paso cambia menos de 2 veces en los dos robots, el control automático se descarta sin correrlo.
"""
import glob, os, re, sys
import numpy as np, pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "runs_cluster/SONDA_csv"; rng = np.random.default_rng(20261222); ep = [f"f{i}" for i in range(8)]
PA = {"w90p_s01": 0.1, "w90p_s025": 0.25, "w90p_s05": 0.5, "w90p_s1": 1, "w90p_s2": 2, "w90p_s4": 4}; S = np.array(list(PA.values())); X = {}
for f in sorted(glob.glob(D + "/*.csv")):
    m = re.match(r"(\w+?)_s(\d+)_g(\d+)\.csv", os.path.basename(f))
    if not m: continue
    d = pd.read_csv(f); P = d[d.op < 0].groupby("padre")[ep].mean(); H = d[(d.op >= 0) & (d.aplicado == 1)]; F = H[ep].to_numpy(float); g = H.fit_guardado.to_numpy()
    a = F.mean(1) > P.loc[H.padre].to_numpy(float).mean(1); b = ((F[:, :4].mean(1) > g) * 1.0 + (F[:, 4:].mean(1) > g)) / 2
    X.setdefault((m[1], int(m[3])), []).append([[z[(H.nombre == o).to_numpy()].mean() for o in PA] for z in (a, b)])


def cruce(p, meta=0.2):
    p = np.minimum.accumulate(p)                                   # el éxito baja al crecer el paso
    if p[0] < meta: return S[0]
    if p[-1] >= meta: return S[-1]                                 # con «>» se salía de la tabla si el último valía justo la meta
    i = np.where(p >= meta)[0][-1]; t = (p[i] - meta) / max(1e-9, p[i] - p[i + 1]); return float(np.exp(np.log(S[i]) + t * (np.log(S[i + 1]) - np.log(S[i]))))


for rob in ("hopper", "walker", "idp"):
    E = {g: np.array(v) for (r, g), v in sorted(X.items(), key=lambda z: z[0][1]) if r == rob}
    if not E: continue
    print(f"\n{rob}: hijos que superan al padre, de cada 100, con paso 0.1, 0.25, 0.5, 1, 2 y 4; y paso que da 20 (tope 0.1 a 4)"); c = {}
    for g, v in E.items():
        t = []
        for k in (0, 1):
            M = v[:, k]; q = [cruce(M[rng.integers(0, len(M), len(M))].mean(0)) for _ in range(2000)]; z = cruce(M.mean(0)); c.setdefault(k, {})[g] = z
            t.append(" ".join(f"{100 * x:3.0f}" for x in M.mean(0)) + f"  paso {z:.2f} [{np.percentile(q, 2.5):.2f}, {np.percentile(q, 97.5):.2f}]")
        print(f"  g{g:<5d} n {len(v):2d}  reevaluado: {t[0]}   | como lo ve NEAT: {t[1]}")
    z = [x for g, x in c[0].items() if g >= 75]
    if len(z) > 1: print(f"  desde g75 el paso cambia ×{max(z) / min(z):.1f} (de {min(z):.2f} a {max(z):.2f}; etapas leídas: {', '.join(f'g{g}' for g in c[0] if g >= 75)})")
