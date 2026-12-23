#!/usr/bin/env python3
"""Otras malas configuraciones (docs/metodologia-aos.md, sección 39): ¿el mismo AOS con estado protege también cuando lo mal puesto son los operadores o la red inicial?

  python3 analysis/malconf.py exportar                  en cada máquina: results/malconf_<máquina>.csv (biblioteca estándar). El péndulo corrió en xi (results/malconf.csv) y los otros dos robots en mullo
  python3 analysis/malconf.py leer [estado|mantiene]    regla de la sección 39, con la primera o la segunda versión del AOS con estado simple; sin decir cuál, la de data/politica/elegida.txt. Junta results/malconf*.csv
  python3 analysis/malconf.py hunde [estado|mantiene]   lectura 8: ¿hay un solo método que no se hunda en ninguna de las tres situaciones? Agrega las 10 peores mezclas (results/peores10_*.csv)
  python3 analysis/malconf.py inventado [ventaja]       la misma lectura con datos inventados
  python3 analysis/malconf.py exportar otros            en mullo: results/malotros_<máquina>.csv (sección 39.2: otros AOS sin estado, reglas publicadas y castigo al tamaño, sólo péndulo)
  python3 analysis/malconf.py otros [inventado]         regla de la sección 39.2
"""
import csv, glob, os, re, socket, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CSV = f"results/malconf_{socket.gethostname().split('.')[0]}.csv"
ROB = {"idp": ("Doble péndulo", 187., "s"), "hopper": ("Hopper", 125., "m"), "walker": ("Walker2d", 125., "m")}; COMPLETA = {"idp": (20, 36), "hopper": (28, 132), "walker": (46, 408)}
CON = {"sinborrar": "Sin operadores que borren", "rala": "Red inicial rala"}; BR = {"uni": "uniforme", "neat2002": "tasas de NEAT 2002", "ap": "AOS sin estado", "fija": "mezcla fija que empuja a la red inicial", "congelar": "sin tocar la estructura", "estado": "AOS con estado simple", "mantiene": "AOS con estado simple (2.ª versión)"}

if sys.argv[1:2] == ["exportar"]:
    F = []; PRU = "MALOTROS" if sys.argv[2:3] == ["otros"] else "MALCONF"; CSV = CSV.replace("malconf", "malotros") if PRU == "MALOTROS" else CSV
    for f in sorted(glob.glob(f"runs_cluster/AR_{PRU}*/*/*/s*/generalization.txt")):
        if not os.path.getsize(f): continue                                  # el examen se escribe al final
        d = os.path.dirname(f); m = re.match(rf"runs_cluster/AR_{PRU}a?_(\w+)/[^/]+/(\w+?)_(\w+)/s(\d+)$", d); x = float(re.search(r"test_mean=(\S+)", open(d + "/generalization.txt").read())[1])
        L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; a, b = L[0].index("mean_neurons"), L[0].index("mean_conns"); at = lambda g: min(L[1:], key=lambda l: abs(int(l[0]) - g)); r = m[1]
        F.append([r, m[2], m[3], m[4], f"{x / ROB[r][1]:.4f}"] + [f"{float(at(g)[k]) / COMPLETA[r][i]:.3f}" for g in (375, 1875, 3749) for i, k in enumerate((a, b))])
    with open(CSV, "w") as o: w = csv.writer(o); w.writerow("robot condicion brazo semilla examen n375 c375 n1875 c1875 n3749 c3749".split()); w.writerows(F)
    print(len(F), "corridas en", CSV); sys.exit()

import numpy as np
rng = np.random.default_rng(3)


def sano():
    """Nivel de la mejor referencia a media corrida, el mismo en todos los lectores (analysis/nivel_sano.py)."""
    from nivel_sano import SANO, DE
    return dict(SANO), DE


def junta():
    """Las corridas de todas las máquinas. Cada robot corre entero en una sola: si aparece en dos archivos, se detiene."""
    F, de = [], {}
    for f in sorted(glob.glob("results/malconf*.csv")):
        for l in csv.DictReader(open(f)):
            if de.setdefault(l["robot"], f) != f: raise SystemExit(f"{l['robot']} está en {de[l['robot']]} y en {f}: cada robot va en una sola máquina")
            F.append(l)
    print("Corridas:", ", ".join(f"{r} de {f} ({sum(l['robot'] == r for l in F)})" for r, f in de.items())); return F


T = {(9, 95): 2.262, (9, 99): 3.250, (19, 95): 2.093, (19, 99): 2.861}


def por_robot(Y, r, c, a, b):
    """Diferencia pareada por semilla en un robot (cambios del 23 dic, 11:17): t de Student, 99 % con 10 semillas y 95 % con 20."""
    s = sorted(set(Y[r, c, a]) & set(Y[r, c, b])); d = np.array([Y[r, c, a][k] - Y[r, c, b][k] for k in s]); n = len(d)
    if n not in (10, 20): return f"{n} pares: incompleto"
    ic = 99 if n == 10 else 95; e = T[n - 1, ic] * d.std(ddof=1) / np.sqrt(n); lo, hi = d.mean() - e, d.mean() + e
    v = "SÍ" if lo > 0 else "al revés" if hi < 0 else "sin decidir: agregar 10 semillas (1531–1540)" if n == 10 and d.mean() >= .10 else "no"
    return f"{d.mean():+.2f} [{lo:+.2f}, {hi:+.2f}] (IC {ic} %), arriba en {(d > 0).sum()} de {n} → {v}"


def leer(F, EST="estado"):
    S, de = sano(); Y = {}; T = {}
    for l in F: k = (l["robot"], l["condicion"], l["brazo"]); Y.setdefault(k, {})[int(l["semilla"])] = float(l["examen"]) / S[l["robot"]]; T.setdefault(k, []).append([float(l[c]) for c in ("n375", "c375", "n1875", "c1875", "n3749", "c3749")])
    print(f"Nivel sano ({de}):", {r: round(v, 1) for r, v in S.items()})
    for c, nc in CON.items():
        print(f"\n===== {nc}")
        for r, (nr, _, u) in ROB.items():
            print(f"  {nr:14s}" + "  ".join(f"{BR[b]} {np.mean(list(Y[r, c, b].values())) * S[r]:.1f} {u} ({np.mean(list(Y[r, c, b].values())):.2f}, n {len(Y[r, c, b])})" for b in BR if (r, c, b) in Y))
            print(f"  {'':14s}red al final, veces la completa (neuronas y conexiones): " + "  ".join(f"{b} {np.median([t[4] for t in T[r, c, b]]):.1f} y {np.median([t[5] for t in T[r, c, b]]):.1f}" for b in BR if (r, c, b) in T))
        R = [r for r in ROB if all(len(Y.get((r, c, b), {})) >= 10 for b in BR if b not in ("estado", "mantiene") or b == EST)]
        if len(R) < 3: print(f"  faltan robots (completos: {R}): lo que sigue es sólo de esos y no decide")
        if not R: continue
        for b in ("uni", "ap", "neat2002", "fija", "congelar"):
            P = [np.array([Y[r, c, EST][s] - Y[r, c, b][s] for s in sorted(set(Y[r, c, b]) & set(Y[r, c, EST]))]) for r in R]; q = np.percentile(np.mean([p[rng.integers(0, len(p), (20000, len(p)))].mean(1) for p in P], 0), [1.25, 98.75]); m = np.mean([p.mean() for p in P])
            v = ("PROTEGE" if q[0] > 0 else "no se ve que proteja") if b == "uni" else ("mejor que el AOS sin estado" if q[0] > 0 else "no se separan") if b == "ap" else ("supera a las tasas elegidas a mano" if q[0] > 0 else "las tasas de sus autores también bastan" if m < .05 else "no se separan") if b == "neat2002" else ("hace falta mirar la red" if q[0] > 0 else ("basta con no tocar la estructura" if b == "congelar" else "basta una mezcla fija que empuje hacia la red inicial") if m < .05 else "no se separan")
            print(f"  AOS con estado − {BR[b]:19s} {m:+.2f} del nivel sano [{q[0]:+.2f}, {q[1]:+.2f}] (IC 97.5 %)   por robot: " + ", ".join(f"{p.mean():+.2f}" for p in P) + f"   → {v}")
        print("  Cada robot por separado (informativo en el péndulo, que ya estaba leído):")
        for r in R: print(f"    {ROB[r][0]:14s} supera a la uniforme: {por_robot(Y, r, c, EST, 'uni')}\n    {'':14s} supera al AOS sin estado: {por_robot(Y, r, c, EST, 'ap')}")
        for r in R: print(f"    {ROB[r][0]:14s} corridas que fracasan (bajo la mitad) de {len(Y[r, c, EST])}: " + ", ".join(f"{BR[b]} {sum(x < .5 for x in Y[r, c, b].values())}" for b in BR if (r, c, b) in Y))
        l = [np.mean(list(Y[r, c, EST].values())) for r in R]; print(f"  ¿Llega al nivel de la configuración normal (0.85 en los tres)? {'sí' if min(l) >= .85 else 'no'}: " + ", ".join(f"{x:.2f}" for x in l))


def hunde(F, EST="mantiene"):
    """Lectura 8 (23 dic 2026, 11:17). Un método se hunde en una casilla si su promedio queda bajo la mitad de la referencia: Optuna en las 10 peores mezclas (la uniforme en Walker2d, que es lo que eligió Optuna) y el nivel sano en las otras dos."""
    from peores10 import carga, med
    S, _ = sano(); X = {}
    for l in F: X.setdefault(("sin borrar" if l["condicion"] == "sinborrar" else "red rala", l["robot"], l["brazo"]), []).append(float(l["examen"]) / S[l["robot"]])
    X = {k: float(np.mean(v)) for k, v in X.items()}; P = carga(sorted(glob.glob("results/peores10_*.csv")))
    for r, D in P.items():
        ref = med(D["uniforme"]) if r == "walker" else med(D["optuna"]) if "optuna" in D else None
        if ref: X.update({("10 peores mezclas", r, b): med(D[q]) / ref for q, b in (("uniforme", "uni"), ("ap", "ap"), ("simple", "estado"), ("mantiene", "mantiene"), ("neat2002", "neat2002")) if q in D})
    SIT = ["10 peores mezclas", "sin borrar", "red rala"]; M = ["uni", "ap", "neat2002", "congelar", EST]; print(f"\nFracción de la referencia; * = se hunde (bajo 0.50)\n{'':42s}" + "".join(f"{s + ' · ' + ROB[r][0]:>34s}" for s in SIT for r in ROB))
    cae = {}
    for b in M:
        v = [X.get((s, r, b)) for s in SIT for r in ROB]; cae[b] = any(x is not None and x < .5 for x in v); print(f"  {BR[b]:40s}" + "".join(f"{'—' if x is None else f'{x:.2f}' + ('*' if x < .5 else ' '):>34s}" for x in v))
    falta = [f"{s} en {ROB[r][0]}" for s in SIT for r in ROB if (s, r, EST) not in X]
    if cae[EST]: print("→ El AOS con estado simple también se hunde en alguna: la frase no se puede escribir.")
    elif falta: print("→ Falta: " + ", ".join(falta) + ". Todavía no decide.")
    else: a = [BR[b] for b in M if b != EST and not cae[b]]; print("→ «El AOS con estado es el único que no se hunde en ninguna»: " + ("SÍ." if not a else "NO: tampoco se hunde " + ", ".join(a) + "."))


def otros(F):
    """Sección 39.2 (23 dic 2026, 11:36): péndulo, en fracción del nivel sano, pareado por semilla y con la t de Student."""
    S = sano()[0]["idp"]; Y = {}; G = {}; t = {97.5: 2.685, 98.75: 3.111, 95: 2.262}                                             # 9 grados de libertad
    N = {"uni": "uniforme", "ap": "AOS sin estado (AP)", "mw": "AOS sin estado (variante MW)", "pm": "AOS sin estado (PM)", "frrmab": "AOS sin estado (FRRMAB)", "individuo": "regla de Kennedy, red por red", "sharpneat": "regla de SharpNEAT", "talla10": "castigo al tamaño, suave",
         "talla100": "castigo al tamaño, fuerte", "mantiene": "AOS con estado simple"}
    for l in F: k = (l["condicion"], l["brazo"]); Y.setdefault(k, {})[int(l["semilla"])] = float(l["examen"]) / S; G.setdefault(k, []).append((float(l["n3749"]), float(l["c3749"])))
    falta = [f"{c} {b}: {len(Y.get((c, b), {}))} de 10" for c in CON for b in N if len(Y.get((c, b), {})) != 10]
    print(f"Péndulo, fracción de {S:.1f} s; entre paréntesis, segundos y cuántas de 10 fracasan (bajo la mitad); al final, neuronas y conexiones en veces la red normal" + (f"\nINCOMPLETA, no decide: {'; '.join(falta)}" if falta else ""))
    med = {k: np.mean(list(v.values())) for k, v in Y.items()}
    for b in N: print(f"  {N[b]:32s}" + "   ".join(f"{nc}: {med[c, b]:.2f} ({med[c, b] * S:4.1f} s, {sum(x < .5 for x in Y[c, b].values())}){'*' if med[c, b] < .5 else ' '} {np.median([g[0] for g in G[c, b]]):.1f} y {np.median([g[1] for g in G[c, b]]):.1f}" for c, nc in CON.items() if (c, b) in Y))
    if falta: return
    def dif(c, b, ic): d = np.array([Y[c, "mantiene"][s] - Y[c, b][s] for s in sorted(Y[c, b])]); e = t[ic] * d.std(ddof=1) / len(d) ** .5; return d.mean(), d.mean() - e, d.mean() + e
    V = {b: [dif(c, b, 98.75) for c in CON] for b in ("ap", "mw", "pm", "frrmab")}; print("1. AOS con estado menos cada AOS sin estado (IC 98.75 %; sin borrar, rala)")
    for b, v in V.items(): print(f"   {N[b]:30s}" + "   ".join(f"{m:+.2f} [{lo:+.2f}, {hi:+.2f}]" for m, lo, hi in v))
    no = [N[b] for b, v in V.items() if min(x[1] for x in v) <= 0]; ok = [N[b] for b in V if min(med[c, b] for c in CON) >= .85]
    print("   → " + ("el problema era AP: llega a 0.85 en las dos " + ", ".join(ok) if ok else "NINGUNO DE LOS CUATRO AOS SIN ESTADO QUE PROBAMOS PROTEGE" if not no else "no se separa de: " + ", ".join(no)))
    tal = max(("talla10", "talla100"), key=lambda b: sum(med[c, b] for c in CON)); R = ["individuo", "sharpneat", tal]; print("2. Reglas publicadas y el mejor castigo al tamaño: AOS con estado menos cada una (IC 95 %; sin borrar, rala)")
    for b in R: print(f"   {N[b]:30s}" + "   ".join("{:+.2f} [{:+.2f}, {:+.2f}]".format(*dif(c, b, 95)) for c in CON) + ("   aguanta las dos" if min(med[c, b] for c in CON) >= .5 else "   se hunde en alguna"))
    a = [N[b] for b in R if min(med[c, b] for c in CON) >= .5]; print("   → " + ("lo que protege es mirar el tamaño, no nuestro algoritmo en particular: también aguanta " + ", ".join(a) if a else "ninguna aguanta las dos configuraciones"))
    print("3. Repetición de 39.1 (IC 97.5 %; sin borrar, rala)")
    for b in ("uni", "ap"): print(f"   menos {N[b]:24s}" + "   ".join("{:+.2f} [{:+.2f}, {:+.2f}]".format(*dif(c, b, 97.5)) for c in CON))


CUAL = lambda: sys.argv[2] if len(sys.argv) > 2 else {"mantiene": "mantiene"}.get(next((l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"), ""), "estado")   # noqa: E731
if __name__ != "__main__": pass                                              # lo usa también fig_hunde.py
elif sys.argv[1:2] == ["inventado"]:
    v = float((sys.argv + ["0.25"])[2]); S = sano()[0]
    leer([dict(robot=r, condicion=c, brazo=b, semilla=s, examen=max(.3, S[r] * (.6 + (v if b == "estado" else 0) + rng.normal(0, .28))), **{k: 1 for k in ("n375", "c375", "n1875", "c1875", "n3749", "c3749")}) for r in ROB for c in CON for b in BR for s in range(1371, 1381)])
elif sys.argv[1:2] == ["leer"]: leer(junta(), CUAL())
elif sys.argv[1:3] == ["otros", "inventado"]:
    P = {"uni": (.6, .07), "ap": (.2, .3), "mw": (.35, .2), "pm": (.4, .25), "frrmab": (.35, .25), "individuo": (.62, .8), "sharpneat": (.6, .1), "talla10": (.7, .5), "talla100": (.75, .6), "mantiene": (.93, .78)}; print("DATOS INVENTADOS")
    otros([dict(condicion=c, brazo=b, semilla=s, examen=36.4 * max(.01, p[i] + rng.normal(0, .25)), n3749=1, c3749=1) for b, p in P.items() for i, c in enumerate(CON) for s in range(1541, 1551)])
elif sys.argv[1:2] == ["otros"]: otros([l for f in sorted(glob.glob("results/malotros_*.csv")) for l in csv.DictReader(open(f))])
elif sys.argv[1:2] == ["hunde"]: hunde(junta(), CUAL() if len(sys.argv) > 2 else "mantiene")
else: sys.exit(__doc__)
