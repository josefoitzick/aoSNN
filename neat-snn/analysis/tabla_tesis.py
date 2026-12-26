#!/usr/bin/env python3
"""La tabla de la tesis (camino × partida × robot) con el AOS con estado simple y con AP, en las semillas y la máquina del AOS con estado de árboles (docs/metodologia-aos.md, sección 48).

  python3 analysis/tabla_tesis.py exportar      en mullo: results/tabla_tesis.csv (AR_TABLAap_* y AR_TABLAes_*)
  python3 analysis/tabla_tesis.py leer          aplica la regla escrita, sólo con todo completo
  python3 analysis/tabla_tesis.py inventado     lo mismo con datos inventados: AP = la variante MW y simple = árboles más ruido
"""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROB = {"idp": ("péndulo", 187.0, "s"), "hopper": ("Hopper", 125.0, "m"), "walker": ("Walker2d", 125.0, "m")}
PART = {"uni": "uniforme", "opt": "Optuna", "a1": "aleatoria 1", "a3": "aleatoria 3", "a5": "aleatoria 5"}; CAM = {"lim": ("recursos limitados", range(711, 721)), "amp": ("recursos amplios", range(521, 531))}

if sys.argv[1:2] == ["exportar"]:
    F = []
    for d in sorted(glob.glob("runs_cluster/AR_TABLA??_*/*/*/s*")):
        if not os.path.exists(d + "/generalization.txt"): continue
        p = d.split("/"); _, _, cam, r = p[1].split("_"); br, part = p[3].split("_"); ex = re.search(r"test_mean=(\S+)", open(d + "/generalization.txt").read())[1]
        L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; a, b = L[0].index("mean_neurons"), L[0].index("mean_conns"); z = re.search(r"^forma_modo=(\w+)", open(d + "/config.txt").read(), re.M); F.append([cam, r, br, part, p[4][1:], ex, L[1][a], L[-1][a], L[1][b], L[-1][b], {"efectos": "aprende"}.get(z[1], z[1]) if z else ""])
    with open("results/tabla_tesis.csv", "w", newline="") as o: w = csv.writer(o); w.writerow("camino robot brazo partida semilla examen n0 neuronas c0 conexiones version".split()); w.writerows(F)
    print(len(F), "corridas en results/tabla_tesis.csv"); sys.exit()

import numpy as np
if sys.argv[1:2] not in (["leer"], ["inventado"]): sys.exit(__doc__)
rng = np.random.default_rng(48); V = {}
for f in csv.DictReader(open("results/examenes_mullo.csv")): V.setdefault((f["carpeta"], f["brazo"]), {})[int(f["semilla"])] = float(f["examen"])
if sys.argv[1] == "leer":
    if not os.path.exists("results/tabla_tesis.csv"): sys.exit("falta results/tabla_tesis.csv (exportar en mullo)")
    for f in csv.DictReader(open("results/tabla_tesis.csv")): V.setdefault((f["camino"], f["robot"], f["brazo"], f["partida"]), {})[int(f["semilla"])] = float(f["examen"])
    E = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]; H = sorted({f["version"] for f in csv.DictReader(open("results/tabla_tesis.csv")) if f["brazo"] == "estado"})
    if len(H) > 1: sys.exit(f"no se lee: en los brazos «estado» hay corridas de dos versiones, {H}")
    if H: print(f"AOS con estado simple de estas corridas: {H}. Elegida: {E[0]}" + ("" if len(E) == 2 else ", todavía sin decidir con el piloto") + ("" if len(E) == 2 and H == E[:1] else ". DE AQUÍ NO SE ESCRIBE NINGUNA FRASE: " + ("no es la versión elegida, se informa como secundario" if len(E) == 2 else "falta que el piloto elija")))


def vieja(cam, r, k, p):   # corridas que ya existían: la mezcla fija y el de árboles
    if cam == "amp": return V.get((f"F2P150_{r}", f"{k}_{p}"))
    if k == "fija" and p in ("uni", "opt"): return V.get((f"F1P20_{r}", {"uni": "ref_uniforme", "opt": "ref_optuna20"}[p]))
    return V.get((f"F2P20_{r}", f"{k}_{p}"))


T = {}; falta = []                                                   # T[camino][robot, partida] = matriz de semillas × (fija, AP, árboles, simple)
for cam, (nom, S) in CAM.items():
    T[cam] = {}
    for r in ROB:
        for p in PART:
            if cam == "lim" and r == "walker" and p == "opt": continue
            C = [vieja(cam, r, "fija", p), V.get((cam, r, "ap", p)), vieja(cam, r, "crit4", p), V.get((cam, r, "estado", p))]
            if sys.argv[1] == "inventado": C[1] = V[("F2P150_" if cam == "amp" else "F2P20_") + r, f"mw_{p}"]; C[3] = {s: x * (1 + .05 * rng.normal()) for s, x in C[2].items()}
            for n, c in zip(("fija", "AP", "árboles", "simple"), C):
                if c is None or any(s not in c for s in S): falta.append(f"{cam} {r} {p} {n}: {0 if c is None else sum(s in c for s in S)}/{len(S)}")
            if not falta: T[cam][r, p] = np.array([[c[s] for c in C] for s in S])
if falta: sys.exit("incompleto, no se lee:\n  " + "\n  ".join(falta))
if sys.argv[1] == "inventado": print("DATOS INVENTADOS en AP y en el simple")
N = 5000; FI, AP, AR, SI = range(4)
B = {cam: {k: m[rng.integers(0, len(m), (N, len(m)))].mean(1) for k, m in T[cam].items()} for cam in T}   # medias remuestreadas: N × 4, con las mismas semillas en los cuatro brazos
ic = lambda x, q=95: np.percentile(x, [50 - q / 2, 50 + q / 2])


def junta(cam, celdas, a, b, q):   # promedio de los logaritmos de las razones de esas celdas
    m = np.exp(np.mean([np.log(T[cam][k][:, a].mean() / T[cam][k][:, b].mean()) for k in celdas])); lo, hi = np.exp(ic(np.mean([np.log(B[cam][k][:, a] / B[cam][k][:, b]) for k in celdas], axis=0), q)); return m, lo, hi


for cam, (nom, S) in CAM.items():
    print(f"\n===== {nom}: examen medio de {len(S)} semillas =====\n{'':22}{'fija':>8}{'AP':>8}{'árboles':>9}{'simple':>8}     simple / fija           AP / fija")
    for (r, p), m in T[cam].items():
        u, un = ROB[r][1:]; f = lambda a: (lambda x, z: f"×{x:.2f} [{z[0]:.2f}, {z[1]:.2f}]" + (" ayuda" if z[0] > 1 else " daña" if z[1] < 1 else ""))(m[:, a].mean() / m[:, FI].mean(), ic(B[cam][r, p][:, a] / B[cam][r, p][:, FI]))
        print(f"{ROB[r][0]:9}{PART[p]:13}" + "".join(f"{x / u:8.1f}" + (" " if i == 2 else "") for i, x in enumerate(m.mean(0))) + f" {un}   {f(SI):24}{f(AP)}")
    K = list(T[cam]); m, lo, hi = junta(cam, K, SI, AR, 97.5)
    print(f"1. simple / árboles, las {len(K)} celdas: ×{m:.2f} [{lo:.2f}, {hi:.2f}] (IC 97.5 %) → " + ("lo supera" if lo > 1 else "puede ocupar su lugar" if lo > .90 else ("no puede ocupar su lugar" if hi <= .90 else f"no se puede decir si puede ocupar su lugar: entre {lo:.2f} y {hi:.2f}") + "; el de árboles se queda en la tabla y el simple va al lado"))
    for r in ROB: m, lo, hi = junta(cam, [k for k in K if k[0] == r], SI, AP, 95); print(f"2. simple / AOS sin estado (AP), {ROB[r][0]:8}: ×{m:.2f} [{lo:.2f}, {hi:.2f}] → " + ("rinde más" if lo > 1 else "rinde menos" if hi < 1 else "no se distinguen"))
    ref = lambda r: (r, "opt") if (r, "opt") in T[cam] else (r, "uni")                                                                      # Optuna del mismo camino; en Walker2d con recursos limitados es la uniforme
    print("4. peor celda como fracción de la mezcla de Optuna de su camino (se vuelve a buscar en cada remuestreo):")
    for n, a in (("mezcla fija", FI), ("AOS sin estado (AP)", AP), ("AOS con estado (árboles)", AR), ("AOS con estado simple", SI)):
        x = {k: T[cam][k][:, a].mean() / T[cam][ref(k[0])][:, FI].mean() for k in K}; w = min(x, key=x.get); lo, hi = ic(np.min([B[cam][k][:, a] / B[cam][ref(k[0])][:, FI] for k in K], axis=0)); print(f"     {n:26}{x[w]:.2f} [{lo:.2f}, {hi:.2f}]   ({ROB[w[0]][0]}, {PART[w[1]]})")
