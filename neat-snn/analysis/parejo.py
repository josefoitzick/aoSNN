#!/usr/bin/env python3
"""Sin afinar nada: repartir parejo con el AOS con estado simple encima (docs/metodologia-aos.md, sección 42.1).

  python3 analysis/parejo.py exportar                en mullo: results/parejo.csv, una fila por corrida (biblioteca estándar)
  python3 analysis/parejo.py leer                    aplica la regla escrita, sólo con los tres robots completos; la versión del AOS con estado simple la dice data/politica/elegida.txt
  python3 analysis/parejo.py inventado [caso]        la misma lectura con datos inventados: solo (defecto), todos, congelar, bajo, ruido

Corregido el 23 dic 2026, con 0 corridas (metodología, sección 53): la frase del titular depende de qué otros métodos cumplen lo mismo, «falla» y «no falla» tienen su propia prueba, y la lectura 3 usa 98.3 %.
"""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CSV = "results/parejo.csv"
ROB = {"idp": ("Doble péndulo", 187., "s", 20, 36), "hopper": ("Hopper", 125., "m", 28, 132), "walker": ("Walker2d", 125., "m", 46, 408)}

if sys.argv[1:2] == ["exportar"]:
    F = []
    for d in sorted(glob.glob("runs_cluster/AR_PAREJO_*/*/uni_*/s*") + glob.glob("runs_cluster/AR_P10ref_*/*/*/s*") + [x for r in ROB for x in glob.glob(f"runs_cluster/AR_P10_{r}_{r}/*/*__uniforme/s*")]):
        g = d + "/generalization.txt"
        if not (os.path.exists(g) and "test_mean=" in open(g).read()): continue
        p = d.split("/"); r = p[1].split("_")[-1]; b = "uniforme" if p[3].endswith("__uniforme") else p[3]
        if b not in ("uniforme", "estandar", "optuna") and not b.startswith("uni_"): continue
        L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns")
        F.append([r, b, p[4][1:], f"{float(re.search(r'test_mean=(\S+)', open(g).read())[1]) / ROB[r][1]:.3f}", f"{float(L[-1][i]) / ROB[r][3]:.2f}", f"{float(L[-1][j]) / ROB[r][4]:.2f}"])
    with open(CSV, "w", newline="") as o: w = csv.writer(o); w.writerow("robot brazo semilla examen neuronas conexiones".split()); w.writerows(F)
    print(len(F), "corridas en", CSV); sys.exit()

import numpy as np
rng = np.random.default_rng(421); N = 20000
ver = next((l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and not l.startswith("#")), "aprende"); CON = "uni_" + ver
NOM = {"estandar": "NEAT, tasas estándar", "uniforme": "repartir parejo", "uni_ap": "parejo + AOS sin estado", "uni_congelar": "parejo sin tocar la estructura", CON: "parejo + AOS con estado simple", "optuna": "mezcla afinada (Optuna)"}


def leer(F):
    D = {}; T = {}
    for l in F: D.setdefault((l["robot"], l["brazo"]), {})[int(l["semilla"])] = float(l["examen"]); T.setdefault((l["robot"], l["brazo"]), []).append((float(l["neuronas"]), float(l["conexiones"])))
    falta = [f"{ROB[r][0]} {b} {len(D.get((r, b), ()))}/{n}" for r in ROB for b, n in (("estandar", 40), ("uni_ap", 40), ("uni_congelar", 40), (CON, 40), ("uniforme", 50)) + ((("optuna", 40),) if r != "walker" else ()) if len(D.get((r, b), ())) < n]
    if falta: sys.exit("incompleto, no se lee: " + "; ".join(falta))
    B = {}                                                                           # medias remuestreadas; los brazos con las mismas semillas se remuestrean juntos
    for r in ROB:
        S = sorted(set.intersection(*(set(D[r, b]) for b in ("estandar", "uni_ap", "uni_congelar", CON)))); i = rng.integers(0, len(S), (N, len(S)))
        for b in ("estandar", "uni_ap", "uni_congelar", CON) + (("optuna",) if r != "walker" else ()): B[r, b] = np.array([D[r, b][k] for k in S])[i].mean(1)
        u = np.array(list(D[r, "uniforme"].values())); B[r, "uniforme"] = u[rng.integers(0, len(u), (N, len(u)))].mean(1)
        if r == "walker": B[r, "optuna"], D[r, "optuna"] = B[r, "uniforme"], D[r, "uniforme"]      # en Walker2d la mejor de las 30 trials de Optuna fue la uniforme
    M = {k: np.mean(list(v.values())) for k, v in D.items()}; q = lambda x, ic: np.percentile(x, [50 - ic / 2, 50 + ic / 2])  # noqa: E731
    for r, (nr, _, u, *_) in ROB.items():
        print(f"\n===== {nr}")
        for b in NOM: a, z = q(B[r, b], 95); t = np.median(T.get((r, b), T[r, "uniforme"]), 0); print(f"  {NOM[b]:33s} {M[r, b]:5.1f} {u} [{a:4.1f}, {z:4.1f}]   {M[r, b] / M[r, 'optuna']:4.2f} de Optuna   n {len(D[r, b])}   red final ×{t[0]:.1f} neuronas, ×{t[1]:.1f} conexiones")
    pasa = {}; nom = lambda L: ", ".join(ROB[r][0] for r in L)  # noqa: E731
    for k, a, b, ic, que in ((1, CON, "estandar", 98.3, "1. principal: contra NEAT con las tasas estándar"), ("1 ap", "uni_ap", "estandar", 98.3, "   lo mismo con el AOS sin estado"), ("1 congelar", "uni_congelar", "estandar", 98.3, "   lo mismo sin tocar la estructura"),
                             (2, CON, "uniforme", 95, "2. qué pone el AOS con estado: contra repartir parejo solo"), (3, CON, "uni_congelar", 98.3, "3. contra no tocar la estructura (para decir «rinde menos» basta 95 %)"), (4, CON, "uni_ap", 95, "4. contra el AOS sin estado")):
        print(f"\n{que} (razón de promedios, IC {ic:g} %)")
        for r in ROB:
            x, z = q(B[r, a] / B[r, b], ic); pasa[k, r] = 1 if x > 1 else -1 if z < 1 or k == 3 and q(B[r, a] / B[r, b], 95)[1] < 1 else 0
            print(f"  {ROB[r][0]:14s} ×{M[r, a] / M[r, b]:.2f} [{x:.2f}, {z:.2f}] → " + (("más", "no se distinguen", "menos")[1 - pasa[k, r]]) + (f": ahí no se ve que el AOS con estado agregue algo a repartir parejo (entre {100 * (x - 1):+.0f} y {100 * (z - 1):+.0f} %)" if k == 2 and pasa[2, r] == 0 and pasa[1, r] == 1 else ": con este AOS se avanza menos que repartiendo parejo" if k == 2 and pasa[2, r] == -1 else ""))
    print("\n5. El peor de los tres robots, en fracción de Optuna (en Walker2d, la uniforme), de los cinco métodos que no piden afinar"); W, no, si = {}, {}, {}
    for b in list(NOM)[:5]:
        W[b] = np.min([B[r, b] / B[r, "optuna"] for r in ROB], 0); f = {r: M[r, b] / M[r, "optuna"] for r in ROB}; p = min(f, key=f.get); a, z = q(W[b], 95); no[b] = a > .8; si[b] = z < .8
        print(f"  {NOM[b]:33s} {f[p]:.2f} ({ROB[p][0]}) [{a:.2f}, {z:.2f}]   " + ("no falla en ningún robot" if no[b] else f"falla en {ROB[p][0]}" if si[b] else "no se puede decir que no falle"))
    dif = {b: q(W[CON] - W[b], 98.75) for b in list(NOM)[:4]}; mas = [NOM[b] for b, (a, z) in dif.items() if z < 0]; ig = [NOM[b] for b, (a, z) in dif.items() if a <= 0 <= z]
    print("  Diferencia del AOS con estado con cada uno (IC 98.75 %): " + "; ".join(f"{NOM[b]} [{a:+.2f}, {z:+.2f}]" for b, (a, z) in dif.items()) + " → " + ("es el que mejor protege" if not mas and not ig else "; ".join(x for x in ("protegen más que él: " + ", ".join(mas) if mas else "", "no se separa de: " + ", ".join(ig) if ig else "") if x)))
    cumple = {b: all(pasa[k, r] == 1 for r in ROB) and no[b] for k, b in ((1, CON), ("1 ap", "uni_ap"), ("1 congelar", "uni_congelar"))}; print("\n¿Titular «sin afinar ni una tasa»? ", end="")
    if cumple[CON] and si["uniforme"]:
        if no["uni_congelar"]: t = "SÍ, con la otra frase: «sin afinar ni una tasa, repartir parejo y cuidar el tamaño de la red, de cualquier manera, no falla en ningún robot». Con el AOS con estado rinde además más que NEAT con las tasas estándar en los tres robots."
        else: t = "SÍ: «sin afinar ni una tasa, NEAT con " + ("cualquiera de los dos AOS" if cumple["uni_ap"] else "el AOS con estado") + " rinde más que NEAT con las tasas estándar en los tres robots, y no falla en ninguno»."
        print(t + "".join(f" En {ROB[r][0]}, con este AOS se avanza menos que repartiendo parejo." for r in ROB if pasa[2, r] == -1))
        for k, b in (("1 ap", "uni_ap"), ("1 congelar", "uni_congelar")):
            if no[b]: print(f"   {NOM[b]}: tampoco falla" + (", y también supera a NEAT estándar en los tres robots" if cumple[b] else ", pero no supera a NEAT estándar en " + nom([r for r in ROB if pasa[k, r] != 1])))
    else:
        print("NO: " + "; ".join(x for x in ("no supera a las tasas estándar en " + nom([r for r in ROB if pasa[1, r] != 1]) if any(pasa[1, r] != 1 for r in ROB) else "", "" if no[CON] else "falla en algún robot" if si[CON] else "no se puede decir que no falle", "" if si["uniforme"] else "a la uniforme sola le basta" if no["uniforme"] else "no se puede decir que la uniforme sola falle") if x))
    m3 = [r for r in ROB if pasa[3, r] == 1], [r for r in ROB if pasa[3, r] == -1]
    print("¿Hace falta mirar la red? " + (f"sí: dejar la estructura quieta rinde menos en {nom(m3[0])}" if m3[0] and not m3[1] else f"depende: dejar la estructura quieta rinde menos en {nom(m3[0])} y más en {nom(m3[1])}" if m3[0] else f"no: dejar la estructura quieta rinde más en {nom(m3[1])}" if m3[1] else "no se ve en ningún robot"))


if __name__ == "__main__" and sys.argv[1:2] == ["leer"]: leer(list(csv.DictReader(open(CSV))))
elif __name__ == "__main__" and sys.argv[1:2] == ["inventado"]:
    k = (sys.argv + ["solo"])[2]; print(f"DATOS INVENTADOS: {k}")                      # estandar, uniforme, uni_ap, uni_congelar, con estado, optuna, desvío
    P = {"solo": {"idp": (24.7, 14.1, 26, 27, 35, 36.8, 5), "hopper": (10.1, 12.6, 9.5, 11, 12.7, 13.3, 2), "walker": (8.8, 12.8, 10.6, 9, 12.9, 0, 2)}, "todos": {"idp": (24.7, 14.1, 35, 35, 35, 36.8, 4), "hopper": (10.1, 12.6, 12.7, 12.7, 12.7, 13.3, 1.5), "walker": (8.8, 12.8, 12.7, 12.7, 12.9, 0, 1.5)},
         "congelar": {"idp": (24.7, 14.1, 26, 35, 35, 36.8, 4), "hopper": (10.1, 12.6, 9.5, 12.7, 12.7, 13.3, 1.5), "walker": (8.8, 12.8, 10.6, 12.7, 12.9, 0, 1.5)}, "bajo": {"idp": (24.7, 14.1, 26, 27, 35, 36.8, 3), "hopper": (9, 13, 9.5, 11, 12.2, 13.3, 1), "walker": (8.8, 13.2, 10.6, 9, 12.2, 0, 1)},
         "ruido": {"idp": (30, 28, 30, 30, 31, 36.8, 14), "hopper": (12, 12.6, 12, 12, 12.7, 13.3, 5), "walker": (12, 12.8, 12, 12, 12.9, 0, 5)}}[k]
    leer([dict(robot=r, brazo=b, semilla=s, examen=max(.3, m + rng.normal(0, v[-1])), neuronas=1, conexiones=1) for r, v in P.items() for b, m in zip(("estandar", "uniforme", "uni_ap", "uni_congelar", CON, "optuna"), v) if m for s in (range(1001, 1051) if b == "uniforme" else range(851, 891))])
elif __name__ == "__main__": sys.exit(__doc__)
