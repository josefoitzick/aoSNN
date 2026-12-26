#!/usr/bin/env python3
"""¿Dónde hay que mirar el tamaño de la red: en el premio del AOS sin estado o en el estado? (docs/metodologia-aos.md, sección 52). Medias corridas.

  python3 analysis/premio.py exportar       en mullo: results/premio.csv
  python3 analysis/premio.py leer           aplica la regla escrita; cada robot, sólo si está completo
  python3 analysis/premio.py inventado      lo mismo con datos inventados
Junta tres pruebas que corren en mullo con las mismas semillas: PREMIO (AP con el tamaño en el premio), RIVAL_idp (sección 49) y las otras malas configuraciones (MALOTROS en el péndulo, MALCONF en Hopper y Walker2d).
"""
import csv, glob, math, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CSV = "results/premio.csv"
ROB = {"idp": ("Doble péndulo", 187., "s", 20, 36), "hopper": ("Hopper", 125., "m", 28, 132), "walker": ("Walker2d", 125., "m", 46, 408)}
MEZ = {"uni": "uniforme", "a1": "aleatoria 1", "a3": "aleatoria 3", "a4": "aleatoria 4"}; SIT = {"mezclas": "Mezclas malas", "sinborrar": "Sin operadores que borren", "rala": "Red inicial rala"}
_L = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]; VER = os.environ.get("ELEGIDA") or (_L[0] if len(_L) == 2 else "mantiene"); EST = {"aprende": "estado", "mantiene": "mantiene"}[VER]; YA = len(_L) == 2 and VER == _L[0] or sys.argv[1:2] == ["inventado"]      # el piloto ya eligió cuando el archivo lleva sus dos líneas; antes van las dos versiones, sin frases (regla 53)

if sys.argv[1:2] == ["exportar"]:
    F = []; vistos = {}
    for pat in ("AR_PREMIO*", "AR_RIVAL_idp_idp", "AR_MALOTROS_idp", "AR_MALCONF_hopper", "AR_MALCONF_walker", "AR_MALCONFa_hopper", "AR_MALCONFa_walker"):
        for d in sorted(glob.glob(f"runs_cluster/{pat}/*/*/s*")):
            m = re.search(r"_(idp|hopper|walker)/[^/]+/(uni|a1|a3|a4|sinborrar|rala)_+(\w+)/s(\d+)$", d); f = d + "/generalization.txt"
            if not m or not os.path.exists(f) or not (x := re.search(r"test_mean=(\S+)", open(f).read())): continue
            r, si, b, s = m.groups(); b = "estado" if b == "aprende" else b; k = (r, si, b, s)
            if r != "idp" and not 1371 <= int(s) <= 1380: continue          # la segunda etapa de la sección 39 (1531-1540) usa estas mismas carpetas y no es de esta prueba
            if k in vistos: raise SystemExit(f"{k} está dos veces: {vistos[k]} y {d}")
            vistos[k] = d; L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); N0, C0 = ROB[r][3:]
            lejos = [abs(math.log2(float(l[i]) / (1.1 * N0))) + abs(math.log2(max(float(l[j]), 1) / C0)) for l in L[1:] if int(l[0]) >= 1875]
            F.append([r, si, b, s, f"{float(x[1]) / ROB[r][1]:.3f}", f"{sum(lejos) / len(lejos):.3f}", f"{float(L[-1][i]) / N0:.3f}", f"{float(L[-1][j]) / C0:.3f}"])
    with open(CSV, "w", newline="") as o: w = csv.writer(o); w.writerow("robot situacion brazo semilla examen lejos neuronas conexiones".split()); w.writerows(F)
    print(len(F), "corridas en", CSV); sys.exit()

import numpy as np, pandas as pd
from scipy import stats
from nivel_sano import SANO, DE
if sys.argv[1:2] == ["inventado"]:
    print("DATOS INVENTADOS"); rng = np.random.default_rng(52); M = {"mantiene": (35, 35, 28), "estado": (34, 36, 27), "ap": (34, 6, 12), "premio10": (33, 30, 14), "premio100m": (30, 33, 26)}; F = []
    for b, m in M.items():
        for si in list(MEZ) + ["sinborrar", "rala"]:
            for s in (range(1421, 1441) if si in MEZ else range(1541, 1551)): F.append(["idp", si, b, s, m[0 if si in MEZ else 1 if si == "sinborrar" else 2] + rng.normal(0, 6), .1, 1.1, 1.0])
            if si not in MEZ: F += [[r, si, b, s, m[1 if si == "sinborrar" else 2] / 3 + rng.normal(0, 2.5), .1, 1.1, 1.0] for r in ("hopper", "walker") for s in range(1371, 1381)]
    D = pd.DataFrame(F, columns="robot situacion brazo semilla examen lejos neuronas conexiones".split())
elif sys.argv[1:2] == ["leer"]: D = pd.read_csv(CSV)
else: sys.exit(__doc__)
D["v"] = D.examen / D.robot.map(SANO); NOM = {EST: "AOS con estado simple", "ap": "AOS sin estado (AP)", "uni": "mezcla fija"}; PRE = sorted(b for b in D.brazo.unique() if b.startswith("premio"))
NOM.update({b: "AP con el tamaño en el premio, λ " + re.sub(r"\D", "", b) + (", con máscara" if b.endswith("m") else "") for b in PRE})


def tabla(r, si, b):
    """Una fila por semilla, en fracción del nivel normal. En las mezclas malas, el promedio de las cuatro partidas."""
    x = D[(D.robot == r) & (D.brazo == b)]
    if si != "mezclas": return x[x.situacion == si].set_index("semilla").v
    p = x[x.situacion.isin(MEZ)].pivot_table(index="semilla", columns="situacion", values="v"); return p.reindex(columns=list(MEZ)).dropna().mean(axis=1)


def t_ic(z, ic): e = stats.sem(z) * stats.t.ppf(.5 + ic / 200, len(z) - 1); return z.mean(), z.mean() - e, z.mean() + e


def dif(r, si, a, b, ic): x, y = tabla(r, si, a), tabla(r, si, b); k = x.index.intersection(y.index); return t_ic((x[k] - y[k]).to_numpy(), ic) + (len(k),)


print(f"Nivel normal a media corrida: {SANO} ({DE}). AOS con estado: «{VER}»" + ("" if YA else ". PROVISIONAL: el piloto todavía no elige la versión, o ésta no es la adoptada; van los números y ninguna frase"))
ESP = {("idp", "mezclas"): 20, ("idp", "sinborrar"): 10, ("idp", "rala"): 10, **{(r, si): 10 for r in ("hopper", "walker") for si in ("sinborrar", "rala")}}; listo = {}
for r in ROB:
    S = [si for (q, si) in ESP if q == r]; falta = [f"{si} {b} {len(tabla(r, si, b))}/{ESP[r, si]}" for si in S for b in [EST, "ap", *PRE] if len(tabla(r, si, b)) < ESP[r, si]]
    listo[r] = not falta and len(PRE) == 2
    if not listo[r]: print(f"\n{ROB[r][0]}: incompleto, no se lee: " + (", ".join(falta) or f"combinaciones del premio: {PRE}")); continue
    print(f"\n===== {ROB[r][0]}: examen en {ROB[r][2]} (fracción del nivel normal); distancia al tamaño pedido en la segunda mitad, en duplicaciones; neuronas y conexiones al final, en veces la inicial")
    for si in S:
        print(f"  {SIT[si]}")
        for b in [EST, "ap", *PRE]:
            x = D[(D.robot == r) & (D.brazo == b) & (D.situacion.isin(MEZ) if si == "mezclas" else D.situacion == si)]; v = tabla(r, si, b); print(f"    {NOM[b]:58s} {v.mean() * SANO[r]:5.1f} ({v.mean():.2f})   {x.lejos.median():.2f}   {x.neuronas.median():.2f} y {x.conexiones.median():.2f}   fracasan {100 * (x.v < .5).mean():.0f} de cada 100")
if listo["idp"]:
    peor = {b: min(tabla("idp", si, b).mean() for si in SIT) for b in PRE}; P = max(peor, key=peor.get); print("\nPeor caso de cada combinación en el péndulo: " + ", ".join(f"{NOM[b]} {v:.2f}" for b, v in peor.items()) + f". Cuenta: {NOM[P]}")
    R1 = {si: (dif("idp", si, EST, P, 98.333), dif("idp", si, EST, P, 95)) for si in SIT}; print("1. AOS con estado − AP con el tamaño en el premio, péndulo (IC 98.3 %):")
    for si, (a, b) in R1.items(): print(f"   {SIT[si]:28s} {a[0]:+.2f} [{a[1]:+.2f}, {a[2]:+.2f}], {a[3]} semillas; IC 95 % [{b[1]:+.2f}, {b[2]:+.2f}]")
    sobre, bajo = [SIT[si].lower() for si, (a, _) in R1.items() if a[1] > 0], [SIT[si].lower() for si, (a, _) in R1.items() if a[2] < 0]; igual = all(b[1] > -.10 and b[2] < .10 for _, b in R1.values())
    hunde = [SIT[si].lower() for si in SIT if tabla("idp", si, P).mean() < .5]; ahi = [x for x in sobre if x in hunde]
    if YA: print("   → " + (f"rinde más el AOS sin estado con el tamaño en el premio en: {', '.join(bajo)}" + (f"; y el AOS con estado en: {', '.join(sobre)}" if sobre else "") if bajo else "da lo mismo mirar el tamaño en el premio o en el estado; lo que protege es mirarlo" if igual else (f"mirar el tamaño en el premio también protege, y mirarlo en el estado rinde más ({', '.join(sobre)})" if not hunde else f"el estado rinde más en: {', '.join(sobre)}. " + (f"Darle el tamaño en el premio no alcanza; hace falta mirarlo en el estado (se hunde en: {', '.join(ahi)})" if ahi else f"El tamaño en el premio se hunde en {', '.join(hunde)}, y ahí no se separan")) if sobre else "no se separan"))
    if YA: print("   Titular 1 de la sección 51: " + (f"el tamaño en el premio aguanta las tres situaciones ({peor[P]:.2f} en la peor) → «lo que protege es mirar el tamaño de la red»" if peor[P] >= .5 else f"el tamaño en el premio se hunde en alguna ({peor[P]:.2f}) → no lo cambia"))
    print("2. AP con el tamaño en el premio − AP como está (IC 95 %): " + "; ".join(f"{SIT[si].lower()} {m:+.2f} [{lo:+.2f}, {hi:+.2f}]" for si in SIT for m, lo, hi, _ in [dif("idp", si, P, "ap", 95)]))
    for r in ("hopper", "walker"):
        if listo[r]: print(f"4. {ROB[r][0]}, AOS con estado − el mismo rival (IC 97.5 %): " + "; ".join(f"{SIT[si].lower()} {m:+.2f} [{lo:+.2f}, {hi:+.2f}]" for si in ("sinborrar", "rala") for m, lo, hi, _ in [dif(r, si, EST, P, 97.5)]))
if not YA and "ELEGIDA" not in os.environ: print("\n########## La otra versión, mientras el piloto no elige", flush=True); os.environ["ELEGIDA"] = "aprende"; os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), "leer"])
