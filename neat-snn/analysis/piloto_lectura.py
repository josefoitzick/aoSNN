#!/usr/bin/env python3
"""Piloto del AOS con estado simple (docs/notes/autoresearch-aos.md, 23 dic 2026, 00:14 a 03:45), media corrida, desde la uniforme y desde mezclas malas. El de la tesis es «aprende» (el AOS con estado que aprende solo qué le hace cada operador a la red). Sus rivales sin estado: cuidar y reparar (mezclas fijas que
empujan hacia la red inicial) y congelar (la mezcla propia sin los operadores que cambian la estructura). Q-learning tabular va como variante. Los escritos a mano (equilibrada, termostato, tabla, rescate) corrieron sólo en el péndulo y se informan aparte.

  python3 analysis/piloto_lectura.py exportar      en mullo: results/piloto.csv (biblioteca estándar)
  python3 analysis/piloto_lectura.py viejas        en el notebook: results/piloto_viejas.csv, nivel en g3750 de las mismas partidas con la mezcla fija (corridas viejas de datos_tesis)
  python3 analysis/piloto_lectura.py leer          aplica las reglas escritas
  python3 analysis/piloto_lectura.py adopcion      sólo qué versión se adopta, apenas estén completas las dos en los tres robots (sección 53, 15:55); la gemela se elige con «leer»
"""
import csv, glob, os, re, statistics as st, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROB = {"idp": ("Doble péndulo", 187., "s", 20, 36), "hopper": ("Hopper", 125., "m", 28, 132), "walker": ("Walker2d", 125., "m", 46, 408)}
PAR = {"uni": "uniforme", "a1": "aleatoria 1", "a3": "aleatoria 3", "a4": "aleatoria 4"}
BR = {"aprende": "AOS con estado (aprende)", "mantiene": "AOS con estado (mantiene)", "aprendeq": "lo mismo, Q-learning", "congelar": "fija sin estructura", "cuidar": "fija cuidar", "reparar": "fija reparar", "equilibrada": "fija equilibrada", "tamano": "termostato", "tabla": "tabla", "rescate": "tabla de rescate"}
FIJOS, PIDE = ("cuidar", "reparar", "congelar"), ("aprende", "mantiene", "cuidar", "reparar", "congelar")   # PIDE: sin estos brazos completos no se lee un robot
nivel = lambda d, g: next((float(l.split(",")[4]) for l in reversed(open(d + "/test.csv").read().split("\n")) if l and l[0].isdigit() and int(l.split(",")[0]) <= g), None)   # nivel del mejor campeón hasta esa generación, en 20 episodios reservados

if sys.argv[1:2] == ["exportar"]:
    F = []
    for f in sorted(glob.glob("runs_cluster/AR_PIL?*_*/*/*__*/s*/best_genome.txt")):
        d = os.path.dirname(f); m = re.match(r"runs_cluster/AR_PIL[a-z]+(?:_idp)?_(idp|hopper|walker)/[^/]+/(\w+?)__(\w+)/s(\d+)$", d)
        e = d + "/generalization.txt"; t = re.search(r"test_mean=(\S+)", open(e).read()) if os.path.exists(e) else None          # la que está en su examen todavía no cuenta
        if not m or not t: continue
        r = m[1]; x = float(t[1]); L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; a, b = L[0].index("mean_neurons"), L[0].index("mean_conns")
        n, c = [st.mean(float(l[k]) for l in L[-200:]) / ROB[r][3 + i] for i, k in enumerate((a, b))]; F.append([r, m[2], m[3], m[4], f"{x / ROB[r][1]:.3f}", f"{nivel(d, 3750) / ROB[r][1]:.3f}", f"{n:.3f}", f"{c:.3f}"])
    with open("results/piloto.csv", "w") as o: w = csv.writer(o); w.writerow("robot partida brazo semilla examen nivel neuronas conexiones".split()); w.writerows(F)
    print(len(F), "corridas en results/piloto.csv"); sys.exit()

if sys.argv[1:2] == ["viejas"]:
    B = os.path.expanduser("~/Escritorio/aoSNN/datos_tesis"); F = []; E = {"idp": "mjidp", "hopper": "mjhopper_h0", "walker": "mjwalker_h0"}; Q = {v: k for k, v in E.items()}
    for l in csv.DictReader(open(B + "/indice.csv")):
        if l["redes"] != "20" or l["generaciones"] != "7500" or l["entorno"] not in Q: continue
        p = {"alea1__fija": "a1", "alea3__fija": "a3", "alea4__fija": "a4", "fija_a1": "a1", "fija_a3": "a3", "fija_a4": "a4", "ref_uniforme": "uni"}.get(l["brazo"])
        if not p or not os.path.exists(f"{B}/{l['ruta']}/test.csv"): continue
        r = Q[l["entorno"]]; v = nivel(f"{B}/{l['ruta']}", 3750); F.append([r, p, l["carpeta"], l["semilla"], f"{v / ROB[r][1]:.3f}"])
    with open("results/piloto_viejas.csv", "w") as o: w = csv.writer(o); w.writerow("robot partida carpeta semilla nivel".split()); w.writerows(F)
    for r in ROB: print(r, {p: (round(st.mean(float(f[4]) for f in F if f[0] == r and f[1] == p), 1), sum(f[0] == r and f[1] == p for f in F)) for p in PAR if any(f[0] == r and f[1] == p for f in F)})
    sys.exit()
if sys.argv[1:2] not in (["leer"], ["adopcion"]): sys.exit(__doc__)
SOLO = sys.argv[1] == "adopcion"
if SOLO: PIDE = ("aprende", "mantiene"); BR = {b: BR[b] for b in PIDE}
import numpy as np
rng = np.random.default_rng(1); F = list(csv.DictReader(open("results/piloto.csv"))); V = list(csv.DictReader(open("results/piloto_viejas.csv"))); from nivel_sano import SANO, sin_nivel
# «reparar» es una mezcla entera: no depende de la partida, así que en todas se leen sus corridas desde la uniforme
X = lambda r, p, b, c="examen": {int(l["semilla"]): float(l[c]) for l in F if (l["robot"], l["partida"], l["brazo"]) == (r, "uni" if b == "reparar" else p, b)}; W = lambda r, p: [float(l["nivel"]) for l in V if (l["robot"], l["partida"]) == (r, p)]
ic = lambda v: np.percentile(np.array(v)[rng.integers(0, len(v), (4000, len(v)))].mean(1), [2.5, 97.5])
completos = []
for r, (nr, _, u, n0, c0) in ROB.items():
    P = [p for p in PAR if any(X(r, p, b) for b in BR if b != "reparar")]
    if not P: continue
    print(f"\n===== {nr} ({u}). Examen [IC 95 %], n; nivel de la población en g3750 y, entre paréntesis, contra la mezcla fija de siempre; red al final en veces la inicial (neuronas y conexiones)")
    for p in P:
        w = W(r, p); print(f"  desde {PAR[p]:12s} mezcla fija (corridas viejas, nivel en g3750): {np.mean(w):5.1f} (n {len(w)})")
        for b in BR:
            x = X(r, p, b)
            if len(x) < 2: continue
            q, y = ic(list(x.values())), list(X(r, p, b, "nivel").values()); print(f"      {BR[b]:18s} {np.mean(list(x.values())):5.1f} [{q[0]:4.1f}, {q[1]:4.1f}] n {len(x):2d}   nivel {np.mean(y):5.1f} (×{np.mean(y) / np.mean(w):.2f})   red {np.median(list(X(r, p, b, 'neuronas').values())):.1f} y {np.median(list(X(r, p, b, 'conexiones').values())):.1f}   fracasan {100 * np.mean(np.array(list(x.values())) < SANO[r] / 2):.0f} de 100")
    if all(len(X(r, p, b)) >= 10 for p in P for b in PIDE): completos.append((r, P))
print(f"\nCompletos (10 semillas en {', '.join(PIDE)}):", [r for r, _ in completos])
corto = [f"{ROB[r][0]}, {BR[b]}: {n} de {k}" for r in ROB for b in PIDE for P in [["uni"] if b == "reparar" else [p for p in PAR if p != "a4" or r == "idp"]] for n, k in [(sum(min(len(X(r, p, b)), 10) for p in P), 10 * len(P))] if n < k]
if corto: print("Falta: " + "; ".join(corto))
if not completos: sys.exit()
falta = sin_nivel([r for r, _ in completos])
if falta: print("OJO, provisional:", "; ".join(falta) + ". Los cortes (0.90, 0.80, 0.05) no deciden hasta tenerlo.")
hay = lambda r, P, b: all(len(X(r, p, b)) >= 10 for p in P)
T = {b: {r: np.mean([np.mean(list(X(r, p, b).values())) for p in P]) / SANO[r] for r, P in completos if hay(r, P, b)} for b in BR}
print("Fracción del nivel sano, promedio de las partidas:")
for b in BR:
    if T[b]: print(f"  {BR[b]:26s} " + "  ".join(f"{ROB[r][0]} {v:.2f}" for r, v in T[b].items()) + (f"   peor robot {min(T[b].values()):.2f}" if len(T[b]) == 3 else ""))
print("Pareado por semilla (AOS con estado menos el otro, promedio de las partidas, en fracción del nivel sano):")
for r, P in completos:
    for b in BR:
        if b == "aprende" or r not in T[b]: continue
        d = np.array([[X(r, p, "aprende")[s] - X(r, p, b)[s] for p in P] for s in sorted(X(r, P[0], "aprende"))]).mean(1) / SANO[r]; q = ic(d); print(f"  {ROB[r][0]:13s} − {BR[b]:26s} {d.mean():+.2f} [{q[0]:+.2f}, {q[1]:+.2f}]")
# reglas del cuaderno: «sigue» (00:14) y qué decide el piloto (03:45)
print("\nRegla «sigue» (00:14), nivel contra la mezcla fija de siempre: desde las malas +20 % o más en al menos dos robots; desde la uniforme, no perder más de 10 % en Hopper y Walker2d y subir 50 % o más en el péndulo")
for b in [b for b in ("aprende", "mantiene", "aprendeq") if b in BR]:
    m = {r: (np.mean([np.mean(list(X(r, p, b, "nivel").values())) / np.mean(W(r, p)) for p in P if p != "uni"]), np.mean(list(X(r, "uni", b, "nivel").values())) / np.mean(W(r, "uni"))) for r, P in completos if r in T[b]}
    ok = sum(v[0] >= 1.2 for v in m.values()) >= 2 and all(v[1] >= (1.5 if r == "idp" else .9) for r, v in m.items())
    if m: print(f"  {BR[b]:26s} " + "; ".join(f"{ROB[r][0]}: malas ×{v[0]:.2f}, uniforme ×{v[1]:.2f}" for r, v in m.items()) + ("" if len(m) < 3 else "  → SIGUE" if ok else "  → no pasa"))
print("\nRegla de adopción (05:16, precisada en la sección 53): «mantiene» pasa a ser el AOS con estado simple si su peor robot queda 0.05 o más por encima del peor robot de «aprende» y en ningún robot queda más de 0.05 por debajo de ella")
ELEGIDO = "aprende"
if T["mantiene"] and T["aprende"]:
    dif = {r: T["mantiene"][r] - T["aprende"][r] for r in T["mantiene"] if r in T["aprende"]}; print("  «mantiene» menos «aprende»: " + ", ".join(f"{ROB[r][0]} {v:+.3f}" for r, v in dif.items()))
    if len(dif) == 3 and not falta:
        w, v = (min(T[b], key=T[b].get) for b in ("mantiene", "aprende")); g = T["mantiene"][w] - T["aprende"][v]; ok = g >= .05 and min(dif.values()) >= -.05; ELEGIDO = "mantiene" if ok else "aprende"
        print(f"  peor robot de «mantiene»: {ROB[w][0]} ({T['mantiene'][w]:.3f}); el de «aprende»: {ROB[v][0]} ({T['aprende'][v]:.3f}); {g:+.3f} → " + ("SE ADOPTA «mantiene»" if ok else "sigue «aprende», y «mantiene» se informa como variante"))
        print(f"  (Con la otra lectura de la frase, mirar sólo {ROB[w][0]}, la diferencia es {dif[w]:+.3f}: " + ("daría lo mismo" if (dif[w] >= .05 and min(dif.values()) >= -.05) == ok else "daría lo contrario") + ".)")
if SOLO: sys.exit("" if len(completos) < 3 or falta else f"\nEscribir en data/politica/elegida.txt, aquí y en mullo: «{ELEGIDO}» en la primera línea y «pendiente» en la segunda (la gemela se elige con «leer», cuando terminen congelar, cuidar y reparar).")
if len(completos) < 3 or falta: print("\n" + ("Faltan robots" if len(completos) < 3 else "Falta " + "; ".join(falta)) + ": no se decide nada."); sys.exit()
peor = {b: min(T[b].values()) for b in PIDE}; f = max(FIJOS, key=peor.get)
print(f"\nGemela sin estado para la sección 36 (la de mejor peor robot): {BR[f]} ({peor[f]:.2f}); {BR[ELEGIDO]} {min(T[ELEGIDO].values()):.2f}. Si hace falta mirar la red se decide allá, no aquí: con 10 semillas el intervalo es de ±0.05 en el péndulo y ±0.10 en Hopper y Walker2d.")
if peor["congelar"] >= .9: print("  Sin tocar la estructura llega a 0.90 en el peor robot: la tesis no puede decir que hay que mirar la red sin ganarle en la sección 36.")
for r, v in T["congelar"].items():
    if v < .8: print(f"  {ROB[r][0]}: sin tocar la estructura queda en {v:.2f}: ahí la red necesita crecer.")
