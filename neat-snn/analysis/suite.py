#!/usr/bin/env python3
"""La suite MuJoCo de Gymnasium sin los humanoides: NEAT, NEAT con AOS sin estado, con AOS con estado, y sin tocar la estructura (docs/metodologia-aos.md, sección 50).

  python3 analysis/suite.py exportar       en mullo: results/suite.csv (AR_SUITE, AR_SUITEant y, para el cuadro de las nueve, los brazos de la sección 42)
  python3 analysis/suite.py leer           aplica la regla escrita, sólo con las seis tareas completas
  python3 analysis/suite.py inventado [rival]      lo mismo con datos inventados

Corregido el 23 dic 2026, con 0 corridas (metodología, sección 53): las dos lecturas principales salen con las dos medidas (campeón reelegido, que decide, y campeón de siempre), un rival publicado se lee si está en los datos, y el tamaño trae también las conexiones.
"""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NUEVAS = {"ip": ("InvertedPendulum", 40), "swimmer": ("Swimmer", 40), "cheetah": ("HalfCheetah", 40), "reacher": ("Reacher", 40), "pusher": ("Pusher", 40), "ant": ("Ant", 20)}
DISENO = {"idp": ("InvertedDoublePendulum", 40), "hopper": ("Hopper", 40), "walker": ("Walker2d", 40)}; _L = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]; EST = os.environ.get("EST") or "est_" + (_L[0] if len(_L) == 2 else "mantiene"); YA = len(_L) == 2 and EST == "est_" + _L[0] or sys.argv[1:2] == ["inventado"]; UNI = EST.replace("est_", "uni_"); BR = ("estandar", "est_ap", EST, "est_congelar", "uniforme", UNI)
NOM = {"estandar": "NEAT", "est_ap": "con AOS sin estado", EST: "con AOS con estado", "est_congelar": "sin tocar la estructura", "uniforme": "repartir parejo", UNI: "parejo con AOS con estado", "est_individuo": "con la regla de Kennedy (1999)", "est_sharpneat": "con la regla de SharpNEAT"}

if sys.argv[1:2] == ["exportar"]:
    F = []
    for d in sorted(glob.glob("runs_cluster/AR_SUITE_*/*/*/s*") + glob.glob("runs_cluster/AR_SUITEant_*/*/*/s*") + glob.glob("runs_cluster/AR_USUAL*/*/est_*/s*") + glob.glob("runs_cluster/AR_P10ref_*/*/estandar/s*")):
        if not (os.path.exists(d + "/generalization_reeval.txt") and "\ntest_mean=" in open(d + "/generalization_reeval.txt").read()): continue   # se crea vacío al empezar la reelección
        p = d.split("/"); r = p[1].split("_")[-1]; e = lambda f: re.search(r"test_mean=(\S+)", open(f"{d}/{f}").read())[1]; L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; a, b = L[0].index("mean_neurons"), L[0].index("mean_conns")
        F.append([r, p[3], p[4][1:], e("generalization.txt"), e("generalization_reeval.txt"), L[1][a], L[-1][a], L[1][b], L[-1][b]])
    with open("results/suite.csv", "w", newline="") as o: w = csv.writer(o); w.writerow("tarea brazo semilla examen reexamen n0 neuronas c0 conexiones".split()); w.writerows(F)
    print(len(F), "corridas en results/suite.csv"); sys.exit()

import numpy as np, pandas as pd
rng = np.random.default_rng(50)
if sys.argv[1:2] == ["inventado"]:
    print("DATOS INVENTADOS"); M = {"ip": (900, 980, 120), "swimmer": (330, 345, 20), "cheetah": (2500, 3300, 700), "reacher": (-7, -6.9, .5), "pusher": (-37, -36.8, 1.5), "ant": (1000, 1250, 250)}
    D = pd.DataFrame([[t, b, s, min(1000 if t == "ip" else 1e9, {"estandar": M[t][0], "est_ap": (M[t][0] + M[t][1]) / 2, EST: M[t][1], "est_congelar": M[t][1], "uniforme": (M[t][0] + M[t][1]) / 2, UNI: M[t][1], "est_sharpneat": M[t][1]}[b] + rng.normal(0, M[t][2])), 20, 380 if b == "estandar" else 22, 40, 900 if b == "estandar" else 40] for t, (_, n) in NUEVAS.items() for b in BR + ("est_sharpneat",) * ("rival" in sys.argv) for s in range(851, 851 + n)], columns="tarea brazo semilla examen n0 neuronas c0 conexiones".split()); D["reexamen"] = D.examen
elif sys.argv[1:2] == ["leer"]: D = pd.read_csv("results/suite.csv")
else: sys.exit(__doc__)
MED = os.environ.get("MED", "reexamen")      # la que decide: el campeón reelegido con 30 episodios nuevos; con MED=examen todo el detalle sale con el campeón histórico
VV = {m: {t: D[D.tarea == t].pivot_table(index="semilla", columns="brazo", values=m) for t in list(NUEVAS) + list(DISENO)} for m in ("reexamen", "examen")}; V = VV[MED]
RIV = [b for b in ("est_individuo", "est_sharpneat") if any(b in V[t] for t in NUEVAS)]
falta = [f"{NUEVAS[t][0]} {b} {V[t][b].notna().sum() if b in V[t] else 0}/{NUEVAS[t][1]}" for t in NUEVAS for b in BR + tuple(RIV) if b not in V[t] or V[t][b].notna().sum() < NUEVAS[t][1]]
if falta: sys.exit("incompleto, no se lee: " + "; ".join(falta))


def gana(x, y): return ((x[:, None] > y[None]) + .5 * (x[:, None] == y[None])).mean()       # probabilidad de que una corrida de x le gane a una de y; el empate vale medio
def prob(a, b, T, ic=95, N=5000, V=V):
    P = []; Z = []
    for t in T:
        v = V[t][[a, b]].dropna().values; P.append(gana(v[:, 0], v[:, 1])); i = rng.integers(0, len(v), (N, len(v))); Z.append([gana(v[k, 0], v[k, 1]) for k in i])
    m = np.mean(Z, axis=0); return P, np.mean(P), *np.percentile(m, [50 - ic / 2, 50 + ic / 2])


if not YA: sys.exit(f"no se lee: la prueba se corre y se lee con la versión del AOS con estado simple que quede adoptada, y aquí se pidió «{EST[4:]}» (data/politica/elegida.txt)")
print(f"AOS con estado simple: «{EST[4:]}», la versión adoptada")
print("Examen medio de cada tarea, con la recompensa de la librería (Ant sin el bono por seguir en pie); red examinada: " + ("el campeón reelegido con 30 episodios nuevos" if MED == "reexamen" else "el campeón histórico"))
for t, (nom, n) in NUEVAS.items():
    x = V[t]; print(f"  {nom:17s} " + "   ".join(f"{NOM[b]} {x[b].mean():8.1f}" for b in BR + tuple(RIV)) + "\n" + " " * 20 + "neuronas y conexiones al final " + " / ".join(f"{D[(D.tarea == t) & (D.brazo == b)].neuronas.median():.0f} y {D[(D.tarea == t) & (D.brazo == b)].conexiones.median():.0f}" for b in BR + tuple(RIV)))
for k, a, b, ic in (("1", EST, "estandar", 97.5), ("1 bis (sección 42.1)", UNI, "estandar", 97.5), ("1 bis, qué pone el AOS", UNI, "uniforme", 95), ("2", EST, "est_ap", 95), ("3", EST, "est_congelar", 95)) + tuple(x for b in RIV for x in ((f"rival, {NOM[b][4:]}", EST, b, 95), (f"rival, {NOM[b][4:]}", b, "estandar", 95))):      # las dos principales, con 97.5 %
    P, m, lo, hi = prob(a, b, NUEVAS, ic); print(f"\n{k}. {NOM[a]} contra {NOM[b]}: probabilidad de ganarle, promedio de las seis tareas {m:.2f} [{lo:.2f}, {hi:.2f}] (IC {ic:g} %) → " + ("mejor" if lo > .5 else "peor" if hi < .5 else "no se distinguen"))
    if k in ("1", "1 bis (sección 42.1)"): o = "examen" if MED == "reexamen" else "reexamen"; _, m2, l2, h2 = prob(a, b, NUEVAS, ic, V=VV[o]); print(f"     con {'el campeón de siempre' if o == 'examen' else 'el campeón reelegido, la medida que decide'}: {m2:.2f} [{l2:.2f}, {h2:.2f}] → " + ("mejor" if l2 > .5 else "peor" if h2 < .5 else "no se distinguen") + ("" if (l2 > .5) == (lo > .5) and (h2 < .5) == (hi < .5) else "   OJO: las dos medidas no dicen lo mismo; se informa así"))
    for t, p in zip(NUEVAS, P):
        z = (V[t][a] - V[t][b]).dropna().values; q = np.percentile(z[rng.integers(0, len(z), (20000, len(z)))].mean(1), [.4, 99.6]); print(f"     {NUEVAS[t][0]:17s} {p:.2f}   diferencia {z.mean():+8.1f} [{q[0]:+.1f}, {q[1]:+.1f}] (IC 99.2 %) → " + ("gana" if q[0] > 0 else "pierde" if q[1] < 0 else "no se distinguen"))
f = "results/costo_red/suite.csv"                                                          # 4. eventos de sinapsis por segundo (scripts_costo_red.sh suite)
if sys.argv[1] == "leer" and os.path.exists(f):
    E = {}
    for l in csv.DictReader(open(f)):
        p = l["carpeta"].split("/"); E.setdefault((p[1].split("_")[-1], p[3]), {})[int(p[4][1:])] = float(l["eventos_por_s"])
    print("\n4. Eventos de sinapsis por segundo, medianas (miles) y cuántas veces menos con el AOS con estado que en NEAT (IC 99.2 %, son seis tareas)")
    for t, (nom, n) in NUEVAS.items():
        S = sorted(set(E.get((t, "estandar"), {})) & set(E.get((t, EST), {})))
        if len(S) < n: print(f"  {nom:17s} faltan mediciones ({len(S)}/{n})"); continue
        a, b = np.array([E[t, "estandar"][k] for k in S]), np.array([E[t, EST][k] for k in S]); i = rng.integers(0, len(S), (20000, len(S))); q = np.percentile(np.median(a[i], 1) / np.median(b[i], 1), [.4, 99.6])
        print(f"  {nom:17s} " + "   ".join(f"{NOM[x]} {np.median(list(E[t, x].values())) / 1000:.1f}" for x in BR if (t, x) in E) + f"   ×{np.median(a) / np.median(b):.1f} [{q[0]:.1f}, {q[1]:.1f}] → " + ("redes más livianas" if q[0] > 1 else "redes más pesadas" if q[1] < 1 else "no se distinguen"))
T9 = [t for t in DISENO if all(b in V[t] and V[t][b].notna().sum() >= DISENO[t][1] for b in ("estandar", EST))]
if len(T9) == 3: P, m, lo, hi = prob(EST, "estandar", list(NUEVAS) + T9); print(f"\nLas nueve tareas (descriptivo: tres se usaron para diseñar el método): {m:.2f} [{lo:.2f}, {hi:.2f}]")
