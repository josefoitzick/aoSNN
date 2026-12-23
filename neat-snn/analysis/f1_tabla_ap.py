#!/usr/bin/env python3
"""Fase 1 cerrada con AP (ap_ranklin_b08): tabla camino x caso x robot. Examen final, pareado por semilla, razon de medias con IC 95 %.
  ~/neat-venv/bin/python analysis/f1_tabla_ap.py [--csv results/examenes_xi.csv]
Datos: results/examenes_xi.csv (volcado de xi: carpeta,env,brazo,semilla,examen) + mullo, de results/examenes_mullo.csv o de sus corridas (caso 3 del camino 1,
semillas 107-110, runs_cluster/C3P150_*; camino 2 de Ant, semillas 706-710, F1N_ant y C3P20_ant). Si una corrida esta en las dos, vale xi.
Ant, camino 2: no leer AP / caso 2 hasta que opt__fija tenga las 10 semillas. Camino 2 = F1N (AP y fijas uni/opt) + C3P20 (fijas y MW desde las aleatorias), semillas 701-710.
Camino 1 = F0_casos (ap_caso1, ap_caso2v2, caso1, caso2v2, mw_ranklin_e2; 101-110) + C3P150 (alea<k>__ap/__fija/__aos; 101-110)."""
import argparse, csv, glob, os, collections, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--csv", default="results/examenes_xi.csv"); a = ap.parse_args()
ROB = [("idp", 187.0, "s"), ("hopper", 125.0, "m"), ("walker", 125.0, "m"), ("ant", 20.0, "m")]; rng = np.random.default_rng(0)
D = collections.defaultdict(dict)
for r in csv.DictReader(open(a.csv)): D[(r["carpeta"], r["brazo"])][int(r["semilla"])] = float(r["examen"])
if os.path.exists("results/examenes_mullo.csv"):      # las mismas carpetas de mullo, para leer la tabla desde el notebook
    for r in csv.DictReader(open("results/examenes_mullo.csv")):
        if r["carpeta"].startswith("C3P150_") or r["carpeta"] in ("F1N_ant", "C3P20_ant"): D[(r["carpeta"], r["brazo"])].setdefault(int(r["semilla"]), float(r["examen"]))
for f in [x for c in ("C3P150_*", "F1N_ant", "C3P20_ant") for x in glob.glob(f"runs_cluster/{c}/*/*/s*/generalization.txt")]:      # Ant: semillas 706-710 en mullo
    p = f.split("/"); s = int(p[4][1:])
    for l in open(f):
        if l.startswith("test_mean=") and s not in D[(p[1], p[3])]: D[(p[1], p[3])][s] = float(l.split("=")[1])


def ratio(A, B):   # A, B: dict clave -> examen
    k = sorted(set(A) & set(B))
    if len(k) < 3: return None
    x = np.array([A[i] for i in k]); y = np.array([B[i] for i in k]); i = rng.integers(0, len(k), (4000, len(k)))
    bs = x[i].mean(1) / y[i].mean(1); return x.mean() / y.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), len(k)


def fmt(q): return f"{'—':24}" if q is None else f"{f'×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}] n{q[3]}':24}"
def m(A, u): return f"{np.mean(list(A.values()))/u:5.1f}" if A else "  —  "
def pool(pfx, r, arm): return {(k, s): v for k in range(1, 6) for s, v in D[(f"{pfx}_{r}", f"alea{k}__{arm}")].items()}


for cam, tit in ((1, "CAMINO 1 (pob 150 x 1000 gens)"), (2, "CAMINO 2 (pob 20 x 7500 gens)")):
    print(f"\n===== {tit}")
    for r, u, un in ROB:
        if not any(k[0].endswith("_" + r) and "ap" in k[1] for k in D): continue   # Ant: solo cuando haya corridas de AP
        if cam == 1:
            S = range(101, 111); cut = lambda A: {s: v for s, v in A.items() if s in S}
            c1 = cut(D[(f"F0_casos_{r}", "caso1")]); c2 = cut(D[(f"F0_casos_{r}", "caso2v2")])
            rows = [("caso 1 (1/11)", c1, cut(D[(f"F0_casos_{r}", "ap_caso1")]), cut(D[(f"F0_casos_{r}", "mw_ranklin_e2")])),
                    ("caso 2 (Optuna)", c2, cut(D[(f"F0_casos_{r}", "ap_caso2v2")]), {})]
            rows += [(f"caso 3 alea{k}", D[(f"C3P150_{r}", f"alea{k}__fija")], D[(f"C3P150_{r}", f"alea{k}__ap")], D[(f"C3P150_{r}", f"alea{k}__aos")]) for k in range(1, 6)]
            P = ("C3P150", r)
        else:
            c1 = D[(f"F1N_{r}", "uni__fija")]; c2 = D[(f"F1N_{r}", "opt__fija")]
            rows = [("caso 1 (1/11)", c1, D[(f"F1N_{r}", "uni__ap")], {}), ("caso 2 (Optuna)", c2, D[(f"F1N_{r}", "opt__ap")], {})]
            rows += [(f"caso 3 alea{k}", D[(f"C3P20_{r}", f"alea{k}__fija")], D[(f"F1N_{r}", f"a{k}__ap")], D[(f"C3P20_{r}", f"alea{k}__aos")]) for k in range(1, 6)]
            P = ("C3P20", r)
        ref = c2 if c2 else c1; rn = "caso 2" if c2 else "caso 1 (caso 2 = caso 1)"
        print(f"\n== {r} ({un}); referencia de nivel = {rn}")
        print(f"{'partida':17}{'fija':>6}{'AP':>6}{'MW':>6}   {'AP / fija':24}{'AP / referencia':24}{'MW / referencia':24}")
        for n, F, A, M in rows:
            print(f"{n:17}{m(F, u):>6}{m(A, u):>6}{m(M, u):>6}   {fmt(ratio(A, F)) if A else fmt(None)}{fmt(ratio(A, ref)) if A else fmt(None)}{fmt(ratio(M, ref)) if M else fmt(None)}")
        Ff = pool(*P, "fija"); Aa = pool(*P, "ap") if cam == 1 else {(k, s): v for k in range(1, 6) for s, v in D[(f"F1N_{r}", f"a{k}__ap")].items()}; Mm = pool(*P, "aos")
        print(f"{'caso 3 junto':17}{m(Ff, u):>6}{m(Aa, u):>6}{m(Mm, u):>6}   {fmt(ratio(Aa, Ff))}{'':24}MW / fija {fmt(ratio(Mm, Ff))}")
