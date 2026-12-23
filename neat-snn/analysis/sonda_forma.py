#!/usr/bin/env python3
"""¿Por qué hace daño que la red pierda su forma? (cuaderno, 23 dic 2026, «Una red dañada desperdicia hijos»). Usa la sonda de operadores en poblaciones sanas y dañadas.

  ~/neat-venv/bin/python analysis/sonda_forma.py exportar      en mullo: results/sonda_forma.csv, una fila por población
  python3 analysis/sonda_forma.py leer                         regla escrita en el cuaderno
"""
import csv, glob, os, re, sys
import numpy as np
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CSV = "results/sonda_forma.csv"; rng = np.random.default_rng(5)
CL = "w90p_s2 w1_azar mas_conex_1 mas_neurona_1 toggle_1 signo_1 tipo_1 corr_1_s1 tau_1_s03 menos_conex_1 menos_neur_1".split()
U = {"idp": (187., 20, 36, "Doble péndulo"), "hopper": (125., 28, 132, "Hopper"), "walker": (125., 46, 408, "Walker2d")}; TIPO = {"": "uniforme", "alea1": "pelada", "alea3": "inflada"}

if sys.argv[1:2] == ["exportar"]:
    F = []
    for f in sorted(glob.glob("runs_cluster/SONDA_csv/*.csv") + glob.glob("runs_cluster/SONDA_csv_danadas/*.csv")):
        m = re.match(r"(?:(alea\d)_)?(idp|hopper|walker)_s(\d+)_g(\d+)\.csv$", os.path.basename(f))
        if not m: continue
        P, H, n, c = {}, {}, [], []; u = U[m[2]]
        for l in csv.DictReader(open(f)):
            if int(l["op"]) >= 0 and (l["aplicado"] != "1" or l["nombre"] not in CL): continue
            try: e = np.array([float(l[f"f{i}"]) for i in range(8)])
            except ValueError: continue
            if int(l["op"]) < 0: P[l["padre"]] = (e, float(l["fit_guardado"])); n.append(float(l["neuronas"])); c.append(float(l["conex"]))
            else: H.setdefault(l["nombre"], []).append((l["padre"], e))
        mejor = max(P.values(), key=lambda t: t[1])[0].mean(); Q = lambda g: np.mean([np.mean([g(e, P[p][0]) for p, e in v]) for v in H.values()])
        F.append([m[2], TIPO[m[1] or ""], m[3], m[4], f"{np.mean(n) / u[1]:.3f}", f"{np.mean(c) / u[2]:.3f}", f"{mejor / u[0]:.3f}", f"{Q(lambda e, p: (e == p).all()):.4f}", f"{Q(lambda e, p: e.mean() > p.mean()):.4f}",
                  f"{np.median([e.mean() / max(1e-9, P[p][0].mean()) for p, e in H['w90p_s2']]):.4f}", f"{np.median([e.mean() / max(1e-9, P[p][0].mean()) for k, v in H.items() if k != 'w90p_s2' for p, e in v]):.4f}"])
    with open(CSV, "w") as o: w = csv.writer(o); w.writerow("robot red semilla gen neuronas conexiones nivel iguales mejoran queda_pesos queda_resto".split()); w.writerows(F)
    print(len(F), "poblaciones en", CSV); sys.exit()
if sys.argv[1:2] != ["leer"]: sys.exit(__doc__)

F = [{k: (v if k in ("robot", "red") else float(v)) for k, v in l.items()} for l in csv.DictReader(open(CSV))]; G = (375, 1125, 1875); ic = lambda q: f"[{100 * np.percentile(q, 2.5):+.0f}, {100 * np.percentile(q, 97.5):+.0f}]"
S = sorted({l["semilla"] for l in F if l["red"] != "uniforme"}); V = {(l["robot"], l["red"], l["semilla"], l["gen"]): l for l in F}
print("De cada 100 hijos con los 11 operadores de siempre, cuántos se comportan exactamente igual que su padre y cuántos lo superan (promedio de las generaciones 375, 1125 y 1875)")
D = {}
for r, (_, _, _, nom) in U.items():
    for t in ("uniforme", "pelada", "inflada"):
        L = [l for l in F if l["robot"] == r and l["red"] == t and l["gen"] in G]
        if L: print(f"  {nom:14s} {t:9s} iguales {100 * np.mean([l['iguales'] for l in L]):3.0f}   lo superan {100 * np.mean([l['mejoran'] for l in L]):3.0f}   nivel {np.mean([l['nivel'] for l in L]):5.1f}   red {np.median([l['neuronas'] for l in L]):4.1f} y {np.median([l['conexiones'] for l in L]):4.1f}   al mover todos los pesos queda ×{np.median([l['queda_pesos'] for l in L]):.2f} del padre; con los otros diez ×{np.median([l['queda_resto'] for l in L]):.2f}   (n {len(L)})")
    for t in ("pelada", "inflada"):
        d = [np.mean([V[r, t, s, g]["iguales"] - V[r, "uniforme", s, g]["iguales"] for g in G]) for s in S if all((r, x, s, g) in V for x in (t, "uniforme") for g in G)]
        if len(d) >= 6: D[r, t] = np.array(d)
print("\n1. Hijos desperdiciados de más, red dañada menos uniforme, puntos por cada 100 (pareado por semilla, IC 95 %):")
B = {k: d[rng.integers(0, len(d), (10000, len(d)))].mean(1) for k, d in D.items()}
for (r, t), d in D.items(): print(f"   {U[r][3]:14s} {t:8s} {100 * d.mean():+.0f} {ic(B[r, t])}")
for nom, K in (("las dos", list(D)), ("pelada", [k for k in D if k[1] == "pelada"]), ("inflada", [k for k in D if k[1] == "inflada"])):
    if len(K) == (6 if nom == "las dos" else 3): q = np.mean([B[k] for k in K], 0); print(f"   {'TRES ROBOTS, ' + nom:23s} {100 * np.mean([D[k].mean() for k in K]):+.0f} {ic(q)}" + ("   → la red dañada desperdicia hijos" if np.percentile(q, 2.5) > 0 else "   → no se ve"))
print("\n2. Hijos que superan al padre, a igual nivel (recta con el nivel y una marca por tipo de daño, por robot; se remuestrean semillas):"); T = []
for r in U:
    L = [l for l in F if l["robot"] == r and l["gen"] >= 25]
    if not any(l["red"] != "uniforme" for l in L): continue
    por = {s: [l for l in L if l["semilla"] == s] for s in S}
    def recta(ss):
        X = [l for s in ss for l in por[s]]; A = np.array([[1, l["nivel"], l["red"] == "pelada", l["red"] == "inflada"] for l in X], float); return np.linalg.lstsq(A, np.array([l["mejoran"] for l in X]), rcond=None)[0][2:]
    c, q = recta(S), np.array([recta(rng.choice(S, len(S))) for _ in range(2000)]); T.append((c, q)); print(f"   {U[r][3]:14s} pelada {100 * c[0]:+.0f} {ic(q[:, 0])}   inflada {100 * c[1]:+.0f} {ic(q[:, 1])}")
if len(T) == 3:
    q = np.mean([t[1].mean(1) for t in T], 0); print(f"   TRES ROBOTS, las dos {100 * np.mean([t[0].mean() for t in T]):+.0f} {ic(q)}" + ("   → y a igual nivel le cuesta más mejorar" if np.percentile(q, 97.5) < 0 else "   → a igual nivel no se ve diferencia"))
