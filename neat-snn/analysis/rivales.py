#!/usr/bin/env python3
"""Otras formas de cuidar el tamaño de la red, desde mezclas malas (docs/metodologia-aos.md, secciones 45 y 49; data/ciclo/RIVAL_idp.txt). Media corrida del péndulo, semillas 1421-1440.

  python3 analysis/rivales.py exportar      en mullo: results/rivales.csv
  python3 analysis/rivales.py leer          aplica la regla escrita, sólo si está completo
  python3 analysis/rivales.py inventado     lo mismo con datos inventados
En los tres robots, desde las tasas estándar, los rivales publicados se leen en analysis/usual.py (sección 42, lectura 8).
"""
import csv, glob, math, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CSV = "results/rivales.csv"; N0, C0, SEG, NS = 20, 36, 187., 20
PAR = {"uni": "uniforme", "a1": "aleatoria 1", "a3": "aleatoria 3", "a4": "aleatoria 4"}; _L = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]
EST = os.environ.get("EST") or (_L[0] if len(_L) == 2 else "mantiene"); YA = len(_L) == 2 and EST == _L[0] or sys.argv[1:2] == ["inventado"]      # el piloto ya eligió cuando el archivo lleva sus dos líneas; antes van las dos versiones, sin frases (regla 53)
NOM = {EST: "AOS con estado simple", **({} if EST == "mantiene" else {"mantiene": "su segunda versión, pareja de «mano»"}), "individuo": "regla de Kennedy y Giraud-Carrier", "mano": "el nuestro, tabla a mano", "talla100": "al elegir padres, λ 100", "talla10": "al elegir padres, λ 10", "sharpneat": "regla de SharpNEAT"}
# comparación: brazos (si hay dos, contra el que quede más alto), partidas, intervalo, y qué se dice si gana, si pierde y si da lo mismo
COMP = [(("individuo",), list(PAR), 97.5, "rinde más que la regla de Kennedy", "la regla de Kennedy rinde más: es el método simple que hay que usar", "basta la regla de Kennedy"),
        (("talla100", "talla10"), list(PAR), 97.5, "cuidar el tamaño al elegir padres cuesta nivel", "es mejor cuidarlo al elegir padres", "da lo mismo dónde se cuide"),
        (("mano",), list(PAR), 95, "aprender qué hace cada operador agrega nivel", "aprenderlo cuesta nivel", "aprender no agrega nivel: ahorra escribir la tabla"),
        (("sharpneat",), ["uni", "a3"], 95, "rinde más que la regla de SharpNEAT, desde la uniforme y la aleatoria 3", "la regla de SharpNEAT rinde más, desde la uniforme y la aleatoria 3", "da lo mismo que la regla de SharpNEAT, desde la uniforme y la aleatoria 3")]
CASILLAS = [(p, b) for b in NOM for p in PAR if b != "sharpneat" or p in ("uni", "a3")]

if sys.argv[1:2] == ["exportar"]:
    F = []
    for d in sorted(glob.glob("runs_cluster/AR_RIVAL_idp_idp/mjidp/*__*/s*")):
        m = re.search(r"/(\w+?)__(\w+)/s(\d+)$", d); f = d + "/generalization.txt"
        if not m or not os.path.exists(f) or not (x := re.search(r"test_mean=(\S+)", open(f).read())): continue
        L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; a, b = L[0].index("mean_neurons"), L[0].index("mean_conns"); L = [l for l in L[1:] if int(l[0]) >= 750]
        t = [abs(math.log2(float(l[a]) / (1.1 * N0))) < .2 and abs(math.log2(max(float(l[b]), .1) / C0)) < .2 for l in L]
        poda = ""                                                          # sharpneat: de cada cien generaciones, en cuántas estuvo podando (ahí agregar conexión queda en 0)
        if m[2] == "sharpneat":
            O = [l.split(",") for l in open(d + "/ops.csv").read().split("\n") if ",add_conn," in l]; poda = f"{sum(float(o[3]) == 0 for o in O) / len(O):.3f}"
        F.append([m[1], m[2], m[3], f"{float(x[1]) / SEG:.3f}", f"{float(L[-1][a]) / N0:.3f}", f"{float(L[-1][b]) / C0:.3f}", f"{sum(t) / len(t):.3f}", poda])
    with open(CSV, "w", newline="") as o: w = csv.writer(o); w.writerow("partida brazo semilla examen neuronas conexiones dentro poda".split()); w.writerows(F)
    print(len(F), "corridas en", CSV); sys.exit()

import numpy as np, pandas as pd
from scipy import stats
from nivel_sano import SANO, DE
sano = SANO["idp"]
if sys.argv[1:2] == ["inventado"]:
    print("DATOS INVENTADOS"); rng = np.random.default_rng(45); M = {"mantiene": 35, EST: 35, "individuo": 34.6, "mano": 35, "talla100": 30, "talla10": 27, "sharpneat": 18}
    D = pd.DataFrame([[p, b, s, M[b] + rng.normal(0, 7), 1.1, 1.0, .7 if b in ("talla10", "sharpneat") else .97] for p, b in CASILLAS for s in range(1421, 1421 + NS)], columns="partida brazo semilla examen neuronas conexiones dentro".split())
elif sys.argv[1:2] == ["leer"]: D = pd.read_csv(CSV)
else: sys.exit(__doc__)
n = D.groupby(["partida", "brazo"]).semilla.nunique(); falta = [f"{p}__{b} {n.get((p, b), 0)}/{NS}" for p, b in CASILLAS if n.get((p, b), 0) < NS]
if falta: sys.exit("incompleto, no se lee: " + ", ".join(falta))


def t_ic(z, ic): e = stats.sem(z) * stats.t.ppf(.5 + ic / 200, len(z) - 1); return z.mean(), z.mean() - e, z.mean() + e


def frase(lo, hi, gana, pierde, igual, m=.10): return f"en la práctica, {igual}" if lo > -m and hi < m else gana if lo > 0 else pierde if hi < 0 else "no se sabe"


print(f"AOS con estado simple: «{EST}»" + ("" if YA else ". PROVISIONAL: el piloto todavía no elige la versión, o ésta no es la adoptada; van los números y ninguna frase"))
print(f"Péndulo doble, media corrida, {NS} semillas. Examen en segundos [IC 95 %]; red al final en veces la inicial; de cada 100 generaciones desde la 750, cuántas dentro del tamaño pedido. Nivel sano {sano} ({DE.split(',')[0]})")
for p, b in CASILLAS:
    x = D[(D.partida == p) & (D.brazo == b)]; m, lo, hi = t_ic(x.examen.values, 95); print(f"  {NOM[b]:34s} desde {PAR[p]:12s} {m:5.1f} [{lo:4.1f}, {hi:4.1f}]   {x.neuronas.median():5.2f} / {x.conexiones.median():.2f}   {100 * x.dentro.median():3.0f}")
T = {b: D[D.brazo == b].pivot_table(index="semilla", columns="partida", values="examen") / sano for b in NOM}; nivel = {b: T[b].values.mean() for b in NOM}
print("  En fracción del nivel sano: " + ", ".join(f"{NOM[b]} {v:.2f}" for b, v in nivel.items() if b != "sharpneat"))
for k, (bs, P, ic, gana, pierde, igual) in enumerate(COMP, 1):
    r = max(bs, key=nivel.get); E = "mantiene" if r == "mano" else EST; z = (T[E][P] - T[r][P]).mean(axis=1).values; m, lo, hi = t_ic(z, ic); w = D[D.brazo == r].groupby("partida").dentro.median().reindex(P)
    print(f"{k}. {NOM[E]} − {NOM[r]}: {m:+.2f} [{lo:+.2f}, {hi:+.2f}] (IC {ic} %) → {frase(lo, hi, gana, pierde, igual) if YA else 'sin frase'}. " + ("Ese rival cuida el tamaño" if (w >= .8).all() else "Ese rival no cuida el tamaño desde " + ", ".join(PAR[p] for p in w.index[w < .8])))
    if r == "sharpneat" and "poda" in D: print("      la regla llegó a podar en " + ", ".join(f"{int((D[(D.brazo == r) & (D.partida == p)].poda > 0).sum())} de {NS} semillas desde la {PAR[p]}" for p in P))
    for t, q in ((("aleatorias 1 y 3", ["a1", "a3"]), ("uniforme y aleatoria 4", ["uni", "a4"])) if len(P) == 4 else [(PAR[p], [p]) for p in P]): m, lo, hi = t_ic((T[E][q] - T[r][q]).mean(axis=1).values, 95); print(f"      desde {t}: {m:+.2f} [{lo:+.2f}, {hi:+.2f}]")
if not YA and "EST" not in os.environ: print("\n########## La otra versión, mientras el piloto no elige", flush=True); os.environ["EST"] = "aprende"; os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), "leer"])
