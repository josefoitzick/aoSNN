#!/usr/bin/env python3
"""Redes del tamaño que se pida (docs/metodologia-aos.md, sección 40, rediseño del 23 dic 2026, 10:30). Corridas enteras, semillas 1401-1420, siempre con la mezcla uniforme debajo.

  python3 analysis/tamano.py exportar      en mullo: results/tamano.csv, una fila por corrida (biblioteca estándar)
  python3 analysis/tamano.py leer          aplica la regla escrita, robot por robot, sólo si está completo (20 semillas en los nueve brazos)
  python3 analysis/tamano.py inventado     lo mismo con datos inventados

Corregido el 23 dic 2026, con 0 corridas (metodología, sección 53): la referencia de Walker2d son las 50 corridas de la uniforme de la sección 35, se leen sólo las semillas del diseño y la versión adoptada del AOS con estado simple
(si queda la primera, sus corridas van en data/ciclo/TAMANOa.txt), y los eventos de sinapsis por segundo salen de scripts_costo_red.sh tamano.
"""
import csv, glob, os, re, statistics as st, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROB = {"idp": ("Doble péndulo", 187., "s", 20, 36), "hopper": ("Hopper", 125., "m", 28, 132), "walker": ("Walker2d", 125., "m", 46, 408)}
PIDE = {"normal": (1.1, 1), "c050": (1, .5), "c025": (1, .25), "c012": (1, .12), "n4": (4, 1), "n4c4": (4, 4), "n2c2": (2, 2), "q050": (1, .5), "q025": (1, .25), "q012": (1, .12)}       # neuronas y conexiones pedidas, en veces la inicial
NOM = {"normal": "tamaño normal", "c050": "0.5 conexiones", "c025": "0.25 conexiones", "c012": "0.12 conexiones", "n4": "4 veces las neuronas", "n4c4": "4 veces todo", "n2c2": "2 veces todo", "q050": "0.5 sorteadas y quietas", "q025": "0.25 sorteadas y quietas", "q012": "0.12 sorteadas y quietas"}
BR = lambda r: ("normal", "c050", "c025", "c012", "n4", "n2c2" if r == "walker" else "n4c4", "q050", "q025", "q012")  # noqa: E731
RECTA = {"idp": dict(normal=.79, c050=.60, c025=.36, c012=.10, n4=0, n4c4=.44), "hopper": dict(normal=.93, c050=.86, c025=.78, c012=.70, n4=.73, n4c4=.47), "walker": dict(normal=.78, c050=.71, c025=.64, c012=.56, n4=.67, n2c2=.50)}   # escrita el 23 dic, 10:16; los c0xx, a las 13:40, al pedir 1 vez las neuronas en vez de 1.1
N = 20

if sys.argv[1:2] == ["exportar"]:
    F = []
    for d in sorted(glob.glob("runs_cluster/AR_TAMANO*_*/*/*/s*")):
        m = re.match(r"runs_cluster/AR_TAMANO(a?)_(idp|hopper|walker)/[^/]+/(\w+)/s(\d+)$", d)
        if not m or m[3] not in PIDE or not (os.path.exists(d + "/generalization_reeval.txt") and "test_mean=" in open(d + "/generalization_reeval.txt").read()): continue
        r, b = m[2], m[3]; u = ROB[r]; e = lambda f: float(re.search(r"test_mean=(\S+)", open(f"{d}/{f}").read())[1]) / u[1]  # noqa: E731
        L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); L = [l for l in L[1:] if int(l[0]) >= 750]; n, c = [float(l[i]) / u[3] for l in L], [float(l[j]) / u[4] for l in L]; pn, pc = PIDE[b]
        ok = [abs(a / pn - 1) <= .15 and abs(k / pc - 1) <= max(.15, 1 / (pc * u[4])) for a, k in zip(n, c)]
        if m[1] and b == "normal": ok = [a <= 1.1 * 1.15 and .8 * .85 <= k <= 1.5 * 1.15 for a, k in zip(n, c)]          # la primera versión cuida una zona: hasta 1.1 veces las neuronas y de 0.8 a 1.5 veces las conexiones (metodología, 53.3)
        T = [l.split(",") for l in open(d + "/test.csv").read().split("\n") if l]; p = T[0].index("probe_gen_best"); med = [float(l[p]) for l in T[1:] if 3000 <= int(l[0]) <= 3750]
        F.append(["aprende" if m[1] else "mantiene", r, b, m[4], f"{e('generalization.txt'):.3f}", f"{e('generalization_reeval.txt'):.3f}", f"{st.mean(med) / u[1]:.3f}", f"{st.mean(ok):.3f}", f"{st.median(n):.3f}", f"{st.median(c):.3f}"])
    with open("results/tamano.csv", "w", newline="") as o: w = csv.writer(o); w.writerow("version robot brazo semilla examen reexamen media_corrida obedece neuronas conexiones".split()); w.writerows(F)
    print(len(F), "corridas en results/tamano.csv"); sys.exit()

import numpy as np, pandas as pd
from scipy.stats import t as T_
VER = next((l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"), "aprende") if os.path.exists("data/politica/elegida.txt") else "mantiene"; YA = os.path.exists("data/politica/elegida.txt") and sum(1 for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#") == 2; EV = {}; VER = VER if YA else "mantiene"      # antes de que el piloto elija, la única que corre en esta sección (regla de las 11:50)
if sys.argv[1:2] == ["inventado"]:
    rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 40); print("DATOS INVENTADOS"); REF = {"idp": 36.0, "hopper": 13.3, "walker": 13.3}; q = {"q050": .8, "q025": .7, "q012": .6}
    D = pd.DataFrame([[VER, r, b, s, *[max(.02, (RECTA[r][b] if b in RECTA[r] else RECTA[r]["c" + b[1:]] * q[b]) + rng.normal(0, .22)) * REF[r]] * 3, .95, PIDE[b][0], PIDE[b][1]] for r in ROB for b in BR(r) for s in range(1401, 1401 + N)], columns="version robot brazo semilla examen reexamen media_corrida obedece neuronas conexiones".split())
elif sys.argv[1:2] == ["leer"]:
    D = pd.read_csv("results/tamano.csv"); D = D[D.semilla.between(1401, 1420) & ((D.version == VER) | D.brazo.str.startswith("q"))].drop_duplicates(["robot", "brazo", "semilla"]); P = pd.concat([pd.read_csv(f) for f in glob.glob("results/peores10_*.csv")]).fillna({"mezcla": ""}); REF = {}
    for r in ROB:
        v = P[(P.robot == r) & (P.brazo == "uniforme") & (P.mezcla != "")].sort_values("semilla").groupby("mezcla").head(5) if r == "walker" else P[(P.robot == r) & (P.mezcla == "") & (P.brazo == "optuna")]      # en Walker2d la mezcla de Optuna es la uniforme: las 5 primeras semillas de cada una de las 10 mezclas
        REF[r] = v.examen.mean() if len(v) >= (50 if r == "walker" else 40) else None
    for l in csv.DictReader(open("results/costo_red/tamano.csv")) if os.path.exists("results/costo_red/tamano.csv") else ():
        m = re.match(r"runs_cluster/AR_TAMANO(a?)_(idp|hopper|walker)/[^/]+/(\w+)/s(\d+)$", l["carpeta"])
        if m and 1401 <= int(m[4]) <= 1420 and (m[3][0] == "q" or ("aprende" if m[1] else "mantiene") == VER): EV.setdefault((m[2], m[3]), []).append(float(l["eventos_por_s"]))
else: sys.exit(__doc__)


def ic(d, k):
    """Promedio e intervalo de t de Student de las diferencias pareadas."""
    d = np.asarray(d, float); e = T_.ppf(.5 + k / 200, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d)); return d.mean(), d.mean() - e, d.mean() + e


tx = lambda v: f"{v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]"; cabe = lambda v: v[1] > -.1 and v[2] < .1; ev = lambda r, b: f"{np.median(EV[r, b]) / 1000:.1f} mil eventos de sinapsis por segundo" if len(EV.get((r, b), ())) == N else "eventos por segundo sin medir"  # noqa: E731
print(f"AOS con estado simple: «{VER}»" + ("" if YA else " (PROVISIONAL: falta el piloto de los tres robots)") + ". En esta sección va con el cruce del NEAT original en los empates (--tie-rule chica), y no con el nuestro, que es el de las demás: decirlo al lado.\n«No se sabe» no quiere decir que no importe: con 20 semillas el margen de ±0.10 casi nunca se alcanza a mostrar.")
for r, (nom, _, u, n0, c0) in ROB.items():
    d = D[D.robot == r]; n = {b: d[d.brazo == b].semilla.nunique() for b in BR(r)}
    if REF[r] is None or min(n.values()) < N: print(f"\n===== {nom}: incompleto, no se lee ({n}{'' if REF[r] else '; falta la referencia de la sección 35'})"); continue
    X = d.pivot_table(index="semilla", columns="brazo", values="examen") / REF[r]; W = {c: d.pivot_table(index="semilla", columns="brazo", values=c) for c in ("reexamen", "media_corrida", "obedece", "neuronas", "conexiones")}; g = BR(r)[5]
    print(f"\n===== {nom}: examen medio, y fracción de la mejor referencia ({REF[r]:.1f} {u}) con IC 95 %; entre paréntesis, lo que dijo la recta congelada")
    for b in BR(r):
        m, lo, hi = ic(X[b], 95); o = W["obedece"][b].median(); print(f"  {NOM[b]:25s} {m * REF[r]:5.1f} {u}   {m:.2f} [{lo:.2f}, {hi:.2f}]" + (f" ({RECTA[r][b]:.2f})" if b in RECTA[r] else "       ") + f"   red: {W['neuronas'][b].median() * n0:.0f} neuronas, {W['conexiones'][b].median() * c0:.0f} conexiones; a media corrida {W['media_corrida'][b].mean():.1f} {u}; campeón con 30 episodios {W['reexamen'][b].mean():.1f} {u}" + ("" if b[0] == "q" or o >= .8 else f"   NO OBEDECE ({100 * o:.0f} %)"))
    v = ic(X[["c012", "c025", "c050"]].mean(axis=1) - X[["q012", "q025", "q050"]].mean(axis=1), 98.3)
    cx = lambda t: ", ".join(f"{W['conexiones'][t + k].median() * c0:.0f}" for k in ("012", "025", "050"))  # noqa: E731
    print(f"  2. A igual tamaño (conexiones del AOS con estado: {cx('c')}; de la sorteada: {cx('q')}), AOS con estado menos red sorteada y quieta: {tx(v)} (IC 98.3 %) → " + ("basta con sortear la red del tamaño que se quiere y no tocarla" if cabe(v) else "el AOS con estado entrega redes del tamaño pedido que rinden más que una sorteada de ese tamaño" if v[1] > 0 else "la red sorteada y quieta rinde más" if v[2] < 0 else "no se sabe"))
    for k in ("012", "025", "050"): print(f"       con 0.{k[1:]} de las conexiones: {tx(ic(X['c' + k] - X['q' + k], 95))}")
    v = ic(X["normal"] - X[["c012", "n4"]].mean(axis=1), 98.3); print(f"  3. Tamaño normal menos los dos extremos: {tx(v)} (IC 98.3 %) → " + ("sacar a la red de su forma baja el nivel" if v[1] > 0 else "al revés de lo esperado" if v[2] < 0 else "aquí sacarla de su forma no cuesta" if cabe(v) else "no se sabe"))
    a, b = ic(X["normal"] - X[g], 95), ic(X[g] - X["n4"], 95)
    print(f"  4. Normal menos {NOM[g]}: {tx(a)}; {NOM[g]} menos 4 veces las neuronas: {tx(b)} (IC 95 %) → " + ("agrandar la red sin cambiarle la forma no cuesta" + (": lo que importa es cuántas conexiones hay por neurona" if r != "walker" and b[1] > 0 else "") if cabe(a) else "la red agrandada rinde más que la normal" if a[2] < 0 else "no se sabe" if a[1] <= 0 else "agrandarla cuesta; en este robot no se separa tamaño de forma" if r == "walker" else "importa el tamaño" if cabe(b) else "importan las dos cosas" if b[1] > 0 else "agrandarla con sus conexiones es lo que más cuesta" if b[2] < 0 else "agrandarla cuesta, y no se sabe si más o menos que sin sus conexiones"))
    ch = [k for k in ("c012", "c025", "c050") if ic(X[k] - X["normal"], 95)[1] > -.1]; print("  5. ¿Cuánto se puede achicar? " + (f"hasta {W['conexiones'][ch[0]].median() * c0:.0f} conexiones (de {c0}) se pierde menos de 0.10 del nivel: {tx(ic(X[ch[0]] - X['normal'], 95))}; {ev(r, ch[0])}, contra {ev(r, 'normal')} con la red normal" if ch else "en ninguno de los tres tamaños se puede asegurar que se pierda menos de 0.10 (no quiere decir que no se pueda achicar)"))
    s = [(k, ic(X[k] - X["normal"], 99)) for k in BR(r)[1:]]; s = [f"{NOM[k]} {tx(v)}" for k, v in s if v[1] > 0]; print("  6. ¿Hay uno mejor que el normal? " + (", ".join(s) + " → antes de decirlo, repetir ése y el normal con las semillas 1501-1520 (data/ciclo/TAMANOconf.txt): se confirma si con esas 20 solas el intervalo de 95 % queda sobre 0" if s else "ninguno lo supera con el intervalo de 99 %"))
    k = [b for b in BR(r) if b in RECTA[r]]; print(f"  Recta congelada: correlación con lo medido {np.corrcoef([RECTA[r][b] for b in k], [X[b].mean() for b in k])[0, 1]:+.2f} en {len(k)} tamaños")
