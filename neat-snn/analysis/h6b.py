#!/usr/bin/env python3
"""H6b (docs/notes/autoresearch-aos.md, 23 dic 2026): ¿podar ayuda a una red inflada y daña a una pelada, vengan de la mezcla que vengan? Hopper y Walker2d, poblaciones que dejó el filtro de las cien mezclas en la generación 3750.

  python3 analysis/h6b.py elegir <hopper|walker>     en mullo, con el filtro terminado: mira sólo tamaños (gen.csv), sortea 10 mezclas de cada tipo y escribe data/ciclo/H6b_<robot>.txt (biblioteca estándar)
  python3 analysis/h6b.py exportar                   en mullo: results/h6b.csv
  python3 analysis/h6b.py leer                       aplica la regla escrita, robot por robot, sólo si está completo
  python3 analysis/h6b.py inventado [efecto]         lo mismo con datos inventados
"""
import csv, glob, os, random, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROB = {"hopper": ("Hopper", "mjhopper_h0", 28, 132), "walker": ("Walker2d", "mjwalker_h0", 46, 408)}; SEM = (801, 802); CSV = "results/h6b.csv"
MEZ = {"uniforme": "@uniforme", "podar": "0.068571,0.068571,0.01,0.01,0.068571,0.068571,0.068571,0.068571,0.068571,0.25,0.25", "crecer": "0.068571,0.068571,0.25,0.25,0.068571,0.068571,0.068571,0.068571,0.068571,0.01,0.01"}   # las mismas de H6


def tam(d, r, g=None):
    """Neuronas y conexiones de la población, en veces la inicial, en la última generación o en la g."""
    L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; h = L[0]; l = L[-1] if g is None else next(x for x in L[1:] if int(x[0]) >= g)
    return float(l[h.index("mean_neurons")]) / ROB[r][2], float(l[h.index("mean_conns")]) / ROB[r][3], int(l[0])


def tipo(v):
    """v = [(neuronas, conexiones)] de las dos semillas. Tienen que caer las dos en el mismo tipo."""
    if all(n > 3 and c >= 1 / 3 for n, c in v): return "inflada"
    if all(c < 1 / 3 and n <= 3 for n, c in v): return "pelada"


if sys.argv[1:2] == ["elegir"]:
    r = sys.argv[2]; e = ROB[r][1]; T = {"inflada": [], "pelada": []}; f = f"data/ciclo/H6b_{r}.txt"
    if os.path.exists(f): sys.exit(f"{f} ya existe")
    for k in range(1, 101):
        m = f"m{k:03d}"; D = [f"runs_cluster/AZ100_{r}/{e}/{m}/s{s}" for s in SEM]
        if not all(os.path.exists(d + "/ckpt/gen_03750.txt") for d in D): sys.exit(f"falta la población de {m}")
        if (t := tipo([tam(d, r)[:2] for d in D])): T[t].append(m)
    print(f"{ROB[r][0]}: mezclas infladas {len(T['inflada'])}, peladas {len(T['pelada'])}"); rng = random.Random(20261223)
    E = {t: sorted(rng.sample(v, min(10, len(v)))) for t, v in T.items()}
    if min(map(len, E.values())) < 6: sys.exit("menos de 6 mezclas de un tipo: no se corre")
    with open(f, "w") as o:
        o.write(f"# H6b: ¿podar ayuda a una red inflada y daña a una pelada, vengan de la mezcla que vengan? (cuaderno, 23 dic 2026). Escrito por analysis/h6b.py mirando sólo tamaños.\n# infladas (de {len(T['inflada'])}): {' '.join(E['inflada'])}\n# peladas (de {len(T['pelada'])}): {' '.join(E['pelada'])}\n"
                f"# robots: {r}\n# semillas: 801-802\n# gens: 5625\n# te: 375\n# desde: runs_cluster/AZ100_{{robot}}/{{env}}/{{de}}/s{{s}}@3750\n# binario: build/neat_snn_R6\n")
        for t in E:
            for m in E[t]:
                for b, p in MEZ.items(): o.write(f"{t}_{m}_{b} | {{de={m}}} --selector static --probs {p}\n")
    print("escrito", f, E); sys.exit()

if sys.argv[1:2] == ["exportar"]:
    F = []
    for d in sorted(glob.glob("runs_cluster/AR_H6b_*/*/*/s*")):
        m = re.match(r"runs_cluster/AR_H6b_(\w+?)_\w+/[^/]+/(inflada|pelada)_(m\d{3})_(\w+)/s(\d+)$", d); g = d + "/generalization_post.txt"
        if not m or not (os.path.exists(g) and os.path.getsize(g)): continue
        x = float(re.search(r"test_mean=(\S+)", open(g).read())[1]) / 125; L = [l.split(",") for l in open(d + "/test.csv").read().split("\n") if l]; p = L[0].index("probe_gen_best"); c = [float(l[p]) / 125 for l in L[1:] if int(l[0]) >= 4875]
        n, k, _ = tam(d, m[1]); n0, k0, _ = tam(d, m[1], 3749); F.append([m[1], m[2], m[3], m[4], m[5], f"{x:.4f}", f"{sum(c) / len(c):.4f}", f"{n0:.3f}", f"{k0:.3f}", f"{n:.3f}", f"{k:.3f}"])
    with open(CSV, "w", newline="") as o: w = csv.writer(o); w.writerow("robot red mezcla sigue semilla examen curva neuronas0 conexiones0 neuronas conexiones".split()); w.writerows(F)
    print(len(F), "corridas en", CSV); sys.exit()

import numpy as np, pandas as pd
from scipy.stats import t as T_
if sys.argv[1:2] == ["inventado"]:
    rng = np.random.default_rng(6); f = float(sys.argv[2]) if len(sys.argv) > 2 else 2.; print("DATOS INVENTADOS, efecto", f, "m"); G = {("inflada", "podar"): f, ("pelada", "podar"): -f / 2}
    D = pd.DataFrame([(r, t, f"m{k:03d}", b, s, *[8 + q + G.get((t, b), 0) + rng.normal(0, 1.8)] * 2, 5, 1, 2, 1) for r in ROB for t in ("inflada", "pelada") for k in range(10) for q in [rng.normal(0, 2)] for b in MEZ for s in SEM], columns="robot red mezcla sigue semilla examen curva neuronas0 conexiones0 neuronas conexiones".split())
elif sys.argv[1:2] == ["leer"]: D = pd.read_csv(CSV)
else: sys.exit(__doc__)
tx = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"  # noqa: E731


def uno(d): d = np.asarray(d, float); e = T_.ppf(.975, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d)); return d.mean(), d.mean() - e, d.mean() + e


def dos(a, b):
    """Diferencia de promedios de dos grupos de mezclas distintas (Welch, 95 %)."""
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b); gl = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1)); e = T_.ppf(.975, gl) * np.sqrt(va + vb); m = a.mean() - b.mean(); return m, m - e, m + e


for r, (nom, *_) in ROB.items():
    f = f"data/ciclo/H6b_{r}.txt"; pide = {(m[1], m[2]) for m in re.finditer(r"^(inflada|pelada)_(m\d{3})_", open(f).read(), re.M)} if os.path.exists(f) else set()
    d = D[D.robot == r]; n = d.groupby(["red", "sigue"]).size() if len(d) else None
    if n is None or len(n) < 6 or n.nunique() > 2 or min(n) < 12 or (d.groupby(["red", "mezcla"]).size() != 6).any() or (sys.argv[1] == "leer" and set(zip(d.red, d.mezcla)) != pide): print(f"\n===== {nom}: incompleto, no se lee ({len(d)} corridas de {6 * len(pide)})"); continue
    for med, etq in (("examen", "examen del mejor campeón posterior al cambio (decide)"), ("curva", "curva reservada, promedio de las últimas 750 generaciones (se informa)")):
        X = d.pivot_table(index=["red", "mezcla"], columns="sigue", values=med); I, P = X.loc["inflada"], X.loc["pelada"]; print(f"\n===== {nom}, metros; {etq}; {len(I)} mezclas infladas y {len(P)} peladas")
        print(f"  red inflada ({d[d.red == 'inflada'].neuronas0.median():.1f} veces las neuronas al partir): " + ", ".join(f"{b} {I[b].mean():.1f}" for b in MEZ)); print(f"  red pelada ({d[d.red == 'pelada'].conexiones0.median():.2f} veces las conexiones al partir): " + ", ".join(f"{b} {P[b].mean():.1f}" for b in MEZ))
        v = dos(I.podar - I.crecer, P.podar - P.crecer); print(f"  1. (podar − crecer) en la inflada menos en la pelada: {tx(v)} → " + ("se repite H6: la ventaja de podar depende de cómo está la red" if v[1] > 0 else "no se repite"))
        a, b, c = uno(I.podar - I.uniforme), uno(P.podar - P.uniforme), uno(P.crecer - P.uniforme)
        print(f"  2. inflada, podar − uniforme: {tx(a)} → " + ("podar ayuda a una red inflada" if a[1] > 0 else "no se ve")); print(f"  3. pelada, podar − uniforme: {tx(b)} → " + ("podar daña a una red pelada" if b[2] < 0 else "no se ve")); print(f"  4. pelada, crecer − uniforme: {tx(c)} → " + ("agregar ayuda a una red pelada" if c[1] > 0 else "no se ve"))
        if med == "examen": print("  Frase: " + ("la mezcla que conviene depende de cómo está la red" if a[1] > 0 and (b[2] < 0 or c[1] > 0) else "sólo se puede decir lo que pasó en cada línea"))
