#!/usr/bin/env python3
"""Sin afinar nada: repartir parejo con el AOS con estado simple encima (docs/metodologia-aos.md, sección 42.1).

  python3 analysis/parejo.py exportar                en mullo: results/parejo.csv, una fila por corrida (biblioteca estándar)
  python3 analysis/parejo.py leer                    aplica la regla escrita, sólo con los tres robots completos; la versión del AOS con estado simple la dice data/politica/elegida.txt
  python3 analysis/parejo.py inventado               la misma lectura con datos inventados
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
    pasa = {}
    for k, b, ic, que in ((1, "estandar", 98.3, "1. principal: contra NEAT con las tasas estándar"), (2, "uniforme", 95, "2. qué pone el AOS: contra repartir parejo solo"), (3, "uni_congelar", 95, "3. contra no tocar la estructura"), (4, "uni_ap", 95, "4. contra el AOS sin estado")):
        print(f"\n{que} (razón de promedios, IC {ic:g} %)")
        for r in ROB: a, z = q(B[r, CON] / B[r, b], ic); pasa[k, r] = 1 if a > 1 else -1 if z < 1 else 0; print(f"  {ROB[r][0]:14s} ×{M[r, CON] / M[r, b]:.2f} [{a:.2f}, {z:.2f}] → " + ("más" if a > 1 else "menos" if z < 1 else "no se distinguen" + (": en este robot la mejora la pone repartir parejo, no el AOS" if k == 2 else "")))
    uno = all(pasa[1, r] == 1 for r in ROB); mira = any(pasa[3, r] == 1 for r in ROB) and not any(pasa[3, r] == -1 for r in ROB)
    print("\n5. El peor de los tres robots, en fracción de Optuna, de los cinco métodos que no piden afinar"); W = {}; no = {}
    for b in list(NOM)[:5]: W[b] = np.min([B[r, b] / B[r, "optuna"] for r in ROB], 0); f = {r: M[r, b] / M[r, "optuna"] for r in ROB}; p = min(f, key=f.get); a, z = q(W[b], 95); no[b] = a > .8; print(f"  {NOM[b]:33s} {f[p]:.2f} ({ROB[p][0]}) [{a:.2f}, {z:.2f}]" + ("   no falla en ningún robot" if no[b] else ""))
    dif = {b: q(W[CON] - W[b], 98.75) for b in list(NOM)[:4]}; print("  Diferencia del AOS con estado con cada uno (IC 98.75 %): " + "; ".join(f"{NOM[b]} [{a:+.2f}, {z:+.2f}]" for b, (a, z) in dif.items()) + " → " + ("es el que mejor protege" if all(a > 0 for a, _ in dif.values()) else "no se separa de: " + ", ".join(NOM[b] for b, (a, _) in dif.items() if a <= 0)))
    print("\n¿Titular «sin afinar nada»? " + ("SÍ" if uno and no[CON] and not no["uniforme"] else "NO: " + "; ".join(x for x, y in (("no supera a las tasas estándar en los tres robots", uno), ("falla en algún robot", no[CON]), ("a la uniforme sola le basta", not no["uniforme"])) if not y)))
    print("¿Hace falta mirar la red? " + ("sí: dejar la estructura quieta rinde menos en " + ", ".join(ROB[r][0] for r in ROB if pasa[3, r] == 1) if mira else "no se puede decir" + ("; repartir parejo sin tocar la estructura tampoco falla en ningún robot, y la frase es «repartir parejo y cuidar el tamaño de la red, de cualquier manera»" if no["uni_congelar"] else "")))


if __name__ == "__main__" and sys.argv[1:2] == ["leer"]: leer(list(csv.DictReader(open(CSV))))
elif __name__ == "__main__" and sys.argv[1:2] == ["inventado"]:
    print("DATOS INVENTADOS"); P = {"idp": (24.7, 14.1, 35, 36, 35, 36.8, 9), "hopper": (10.1, 12.6, 11.4, 11, 12.7, 13.3, 3), "walker": (8.8, 12.8, 10.6, 10, 12.9, 0, 3)}
    leer([dict(robot=r, brazo=b, semilla=s, examen=max(.3, m + rng.normal(0, v[-1])), neuronas=1, conexiones=1) for r, v in P.items() for b, m in zip(("estandar", "uniforme", "uni_ap", "uni_congelar", CON, "optuna"), v) if m for s in (range(1001, 1051) if b == "uniforme" else range(851, 891))])
elif __name__ == "__main__": sys.exit(__doc__)
