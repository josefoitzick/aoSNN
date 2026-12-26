#!/usr/bin/env python3
"""Cien configuraciones de NEAT al azar, ahora con el robot (docs/metodologia-aos.md, sección 55): cuánto rinde y cuántas veces fracasa una configuración sorteada, sola y con cada AOS encima.
Las configuraciones son las de la sección 54 (data/prediccion/conf_azar.csv, sorteadas el 23 dic 2026 antes de escribir esta prueba): población, especies, cruce, empates, red inicial, operadores y mezcla. Media corrida: 75 000 evaluaciones.

  python3 analysis/conf_robot.py cola <PRIO> <robot> <brazo> [<brazo> ...]     en mullo: logs/cola/<PRIO>_CONFROB_<robot>.txt (DRY=1 sólo cuenta y muestra dos)
  BIN=build/<binario> python3 analysis/conf_robot.py predecir <robot> <a la vez>     tamaño y nivel esperados de cada corrida, sin robot: data/prediccion/conf_robot_<robot>.csv
  python3 analysis/conf_robot.py exportar          en mullo: results/conf_robot.csv
  python3 analysis/conf_robot.py leer              la regla de la sección 55, robot por robot; con algo a medias no lee
  python3 analysis/conf_robot.py inventado [gana|empata|pierde] [mantiene,pendiente]     la misma lectura con datos inventados
"""
import csv, glob, math, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CONF, CSV = "data/prediccion/conf_azar.csv", "results/conf_robot.csv"; EVAL = 75000
ROB = {"idp": ("Doble péndulo", 187., "s", 9, 2, "mjidp", "neutro_9_2_e25"), "hopper": ("Hopper", 125., "m", 11, 6, "mjhopper_h0", "neutro_11_6"), "walker": ("Walker2d", 125., "m", 17, 12, "mjwalker_h0", "neutro_17_12")}
OPC = {"sola": "--selector static", "uniforme": "--selector static", "congelar": "--selector static", "completa": "--selector static", "optuna": "--selector static", "ap": "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3",
       "individuo": "--selector forma --forma-modo individuo --forma-n 1.1 --forma-c-lo 0.95 --forma-c-hi 1.05 --op-mask", "mantiene": "--selector forma --forma-modo mantiene --op-mask", "aprende": "--selector forma --op-mask"}
#        en la tabla                      en la columna corta     después de «contra»
NOM = {"sola": ("la configuración sola", "sola", "la configuración sola"), "uniforme": ("repartiendo parejo", "parejo", "repartir parejo"), "congelar": ("sin tocar la estructura", "sin tocar", "no tocar la estructura"),
       "completa": ("red completa y sin tocarla", "completa", "partir con la red completa y no tocarla"), "optuna": ("con la mezcla de Optuna", "Optuna", "la mezcla de Optuna"), "ap": ("AOS sin estado (AP)", "sin estado", "el AOS sin estado"),
       "individuo": ("regla de Kennedy (1999)", "Kennedy", "la regla de Kennedy (1999)"), "mantiene": ("AOS con estado simple", "con estado", ""), "aprende": ("AOS con estado simple", "con estado", "")}
PIDE = {"idp": ("sola", "uniforme", "congelar", "completa", "optuna", "ap", "individuo"), "hopper": ("sola", "uniforme", "completa", "ap"), "walker": ("sola", "uniforme", "completa", "ap")}          # y el AOS con estado simple, en la versión que elija el piloto
SEM = lambda c: 1600 + int(c["conf"][1:])                                    # noqa: E731    una semilla por configuración (1601-1700), la misma en todos los brazos
n1 = lambda v: f"{v:+.1f}" if abs(v) >= .05 else f"{v:+.1g}"                # noqa: E731    un límite pegado a 0 no se escribe «+0.0»


def confs(): return list(csv.DictReader(open(CONF)))


def corre(c, b, r):
    """¿Hace falta esta corrida? La mezcla de Optuna se afinó con los once operadores: sólo va en las 66 que los tienen. Donde la red ya parte completa, «red completa y sin tocarla» es la misma corrida que «sin tocar la estructura»."""
    return not (b == "optuna" and c["operadores"] == "sin borrar" or b == "completa" and c["inicio"] == "1" and "congelar" in PIDE[r])


def mezcla(c, b, r):
    """La mezcla del brazo b en la configuración c, sobre los operadores que esa configuración tiene."""
    n = 9 if c["operadores"] == "sin borrar" else 11; p = [float(x) for x in c["mezcla"].split(",")][:n]
    if b == "uniforme": p = [1.] * n
    if b in ("congelar", "completa"): p = [0. if i in (2, 3, 4, 9, 10) else x for i, x in enumerate(p)]
    if b == "optuna": p = [float(x) for x in open({"idp": "data/rates/idp_optuna20_r3.txt"}.get(r, f"data/rates/{r}_optuna20.txt")).read().replace("\n", "").split(",")][:n]
    return ",".join(f"{x / sum(p):.6f}" for x in p)


def opciones(c, b, r):
    return ["--pop", c["poblacion"], "--target-species", c["especies"], "--crossover", c["cruce"], "--tie-rule", c["empate"]] + (["--init-conn", c["inicio"], "--init-exacta"] if c["inicio"] != "1" and b != "completa" else []) + \
        (["--portfolio", "data/portafolios/sin_borrar.txt"] if c["operadores"] == "sin borrar" else []) + OPC[b].split() + ["--probs", mezcla(c, b, r)]


def cola(prio, r, B):
    e = ROB[r][5]; fen = subprocess.run(["bash", "-c", f"source fenotipo_congelado.sh && fenotipo {r}"], capture_output=True, text=True, check=True).stdout.split(); i = fen.index("--pop"); assert fen[i + 1] == "150" and e in fen; fen = fen[:i] + fen[i + 2:]
    f = f"data/prediccion/conf_robot_{r}.csv"; peso = {(l["conf"], l["brazo"]): float(l["neuronas"]) for l in csv.DictReader(open(f))} if os.path.exists(f) else {}; L = []; H = "logs/cola/hecho.csv"
    ya = set(re.findall(r"--out (\S+)", "".join(open(x).read() for x in glob.glob("logs/cola/*.txt"))))          # lo que ya está en la cola, corriendo o por partir, no se repite: dos corridas en la misma carpeta se pisan
    for c in confs():
        for b in [b for b in B if corre(c, b, r)]:
            G = EVAL // int(c["poblacion"]); te = str(G // 10); d = f"runs_cluster/AR_CONFROB_{r}/{e}/{c['conf']}__{b}/s{SEM(c)}"; n = peso.get((c["conf"], b), 1) if b != "ap" else 20 if c["operadores"] == "sin borrar" else peso.get((c["conf"], "sola"), 1); h = 6 if n > 10 else 4 if n > 3 else 2          # más hebras donde se espera una red inflada; el resultado no cambia
            if d in ya or os.path.exists(d + "/generalization.txt") and "test_mean=" in open(d + "/generalization.txt").read(): continue
            L.append(" ".join(["build/neat_snn_R13", *fen, *opciones(c, b, r), "--test-every", te, "--checkpoint-every", te, "--seed", str(SEM(c)), "--threads", str(h), "--gens", str(G), "--out", d, "--quiet"]))
    q = f"logs/cola/{prio}_CONFROB_{r}.txt"; print(f"{len(L)} corridas ({len(B)} brazos en 100 configuraciones); hebras: " + ", ".join(f"{k}: {sum(f'--threads {k} ' in l for l in L)}" for k in (2, 4, 6)))
    if os.environ.get("DRY") == "1" or not L: print("\n".join((L[:1] + L[-1:]))); return
    if os.path.exists(q) or os.path.exists(H) and f",{os.path.basename(q)}," in open(H).read(): sys.exit(f"{q} ya se usó: poner otra prioridad")          # la cola recuerda lo hecho por nombre de archivo y número de línea
    with open(q + ".tmp", "w") as o: o.write("\n".join(L) + "\n")
    os.replace(q + ".tmp", q); print("en la cola:", q)


def forma(ruta, r, zona=False):
    """Tamaños de una corrida: final, cuánto obedece en la segunda mitad (la regla de la sección 54; con zona=True la de `aprende`, que cuida una zona y no un tamaño) y los tres números de la forma de la red, contra la red inicial completa."""
    o, s = ROB[r][3:5]; N0, C0 = 2 * o + s, 2 * o * s; L = [l.split(",") for l in open(ruta + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); X = [(float(l[i]) / N0, float(l[j]) / C0) for l in L[1:]]
    cerca = lambda x, y, u: abs(x - y) <= max(.15 * y, 1 / u); Y = X[len(X) // 2:]; ln, lc = ([math.log2(max(x[k], .02)) for x in X] for k in (0, 1))  # noqa: E731
    bien = lambda n, k: n <= max(1.15 * 1.1, 1.1 + 1 / N0) and min(.85 * .8, .8 - 1 / C0) <= k <= max(1.15 * 1.5, 1.5 + 1 / C0) if zona else cerca(n, 1.1, N0) and cerca(k, 1., C0)  # noqa: E731
    return X[-1][0], X[-1][1], sum(bien(n, k) for n, k in Y) / len(Y), *(sum(max(x, 0) for x in y) / len(X) for y in (ln, lc, [-x for x in lc]))


def predecir(r, n):
    """Sin robot: el puntaje es un número al azar, se mira la forma que toma la red y la recta congelada de azar100_tamano.py la convierte en nivel. El AOS sin estado no se puede predecir así, porque aprende del puntaje."""
    t = open("analysis/azar100_tamano.py").read(); K = eval(re.search(r"^FORMA = (.*)$", t, re.M)[1])[r]; T = os.environ.get("TMPN", "/dev/shm/conf_robot_jf"); B = [b for b in OPC if b != "ap" and (b in PIDE[r] or b in ("mantiene", "aprende"))]; os.makedirs(T, exist_ok=True)
    def una(x):
        c, b = x; d = f"{T}/{c['conf']}_{b}"; shutil.rmtree(d, ignore_errors=True)
        subprocess.run([os.environ["BIN"], "--env", ROB[r][6], *opciones(c, b, r), "--gens", str(EVAL // int(c["poblacion"])), "--seed", "1", "--max-hidden", "512", "--episodes", "1", "--reseed", "--threads", "1", "--quiet", "--out", d], check=True, stdout=subprocess.DEVNULL)
        v = forma(d, r, b == "aprende"); shutil.rmtree(d); return [c["conf"], b, *(f"{x:.4f}" for x in v), f"{min(max(K[0] + K[1] * v[3] + K[2] * v[4] + K[3] * v[5], 0), 1.05):.4f}"]
    with ThreadPoolExecutor(n) as P: F = list(P.map(una, [(c, b) for c in confs() for b in B if corre(c, b, r)]))
    with open(f"data/prediccion/conf_robot_{r}.csv", "w") as o: w = csv.writer(o); w.writerow("conf brazo neuronas conexiones obedece crece mas menos nivel".split()); w.writerows(F)
    print(len(F), "predicciones")
    for b in B: v = [f for f in F if f[1] == b]; print(f"{b:10s} {len(v):3d}: nivel medio {sum(float(f[-1]) for f in v) / len(v):.2f}, bajo la mitad {sum(float(f[-1]) < .5 for f in v)}, obedecen {sum(float(f[4]) >= .8 for f in v)}")


def exportar():
    F = []
    for d in sorted(glob.glob("runs_cluster/AR_CONFROB_*/*/*__*/s*")):
        m = re.match(r"runs_cluster/AR_CONFROB_(\w+?)/[^/]+/(c\d+)__(\w+)/s(\d+)$", d); g = d + "/generalization.txt"
        if not m or m[1] not in ROB or not os.path.exists(g) or "test_mean=" not in open(g).read(): continue
        F.append([m[1], m[2], m[3], m[4], f"{float(re.search(r'test_mean=(\S+)', open(g).read())[1]) / ROB[m[1]][1]:.4f}", *(f"{x:.4f}" for x in forma(d, m[1], m[3] == "aprende"))])
    with open(CSV, "w") as o: w = csv.writer(o); w.writerow("robot conf brazo semilla examen neuronas conexiones obedece crece mas menos".split()); w.writerows(F)
    print(len(F), "corridas en", CSV)


def tabla(F, r, est):
    """Las corridas de un robot por brazo y configuración, y qué falta o sobra. En las 46 con la red completa, el brazo «completa» del péndulo es la corrida de «congelar»."""
    C = {c["conf"]: c for c in confs()}; G = [l for l in F if l["robot"] == r]; D = {}; [D.setdefault(l["brazo"], {}).__setitem__(l["conf"], l) for l in G]; B = (*PIDE[r], est); falta = []
    otras = sum(l["conf"] not in C or int(l["semilla"]) != SEM(l) or not math.isfinite(float(l["examen"])) for l in G); rep = len(G) - sum(map(len, D.values()))
    for b in B:
        q = {k for k, c in C.items() if corre(c, b, r)}; hay = len(q & set(D.get(b, {})))
        if hay != len(q): falta.append(f"{NOM[b][0]}{f' (versión {b})' if b == est else ''} {hay} de {len(q)}")
    if "congelar" in PIDE[r]: D["completa"] = {**{k: l for k, l in D.get("congelar", {}).items() if k in C and C[k]["inicio"] == "1"}, **D.get("completa", {})}
    return D, B, falta + [f"revisar {otras} corridas con otra semilla, otra configuración o sin examen"] * (otras > 0) + [f"revisar {rep} corridas repetidas"] * (rep > 0)


def leer(F, E, SANO, nuevos, ver=None):
    """F: filas de results/conf_robot.csv; E: líneas de elegida.txt; SANO: nivel sano por robot; nuevos: robots con ese nivel medido con 40 semillas."""
    if len(E) != 2 and not ver: [leer(F, E, SANO, nuevos, v) for v in [v for v in ("mantiene", "aprende") if any(l["brazo"] == v for l in F)] or ["mantiene"]]; return          # sin piloto, las dos versiones que haya y ninguna frase (53.1)
    import numpy as np; from scipy.stats import t as T_
    CF = confs(); K = [c["conf"] for c in CF]; ya = len(E) == 2; est = E[0] if ya else ver; todas = np.ones(100, bool); once = np.array([c["operadores"] == "los once" for c in CF]); comp = np.array([c["inicio"] == "1" for c in CF]); pob = np.array([int(c["poblacion"]) for c in CF])
    print(f"\nAOS con estado simple: {est}, " + ("la versión adoptada" if ya else "pero el piloto todavía no elige la versión: no se escribe ninguna frase"))
    ic = lambda v, a=95: v.mean() + np.array([-1, 1]) * T_.ppf(.5 + a / 200, len(v) - 1) * v.std(ddof=1) / len(v) ** .5  # noqa: E731    t de Student, como en las secciones 36.2, 39 y 52
    wil = lambda n, N: [100 * (n + 1.9208 + z * math.sqrt(n * (N - n) / N + .9604)) / (N + 3.8416) for z in (-1.96, 1.96)]  # noqa: E731    intervalo de Wilson para contar fracasos
    di = lambda t: t if ya else "(sin frase)"  # noqa: E731
    for r, (nr, _, u, *_) in ROB.items():
        D, B, falta = tabla(F, r, est); S = SANO[r]; eq = .1 * S; print(f"\n===== {nr}, 100 configuraciones de NEAT al azar, media corrida, una corrida por configuración"); falta += [] if r in nuevos else ["el nivel sano con 40 semillas"]
        if falta: print("no se lee. Falta: " + "; ".join(falta)); continue
        X = {b: np.array([float(D[b][k]["examen"]) if k in D[b] else np.nan for k in K]) for b in B}; tam = {b: np.array([float(D[b][k]["obedece"]) >= .8 if k in D[b] else False for k in K]) for b in B}; mal = {b: X[b] < S / 2 for b in B}
        print(f"{'':28s}{'promedio [95 %]':24s}{f'fracasan (bajo {S / 2:.1f} {u}) [95 %]':34s}{'10/50/90 % quedan bajo':26s}red del tamaño pedido")
        for b in B:
            x = X[b][~np.isnan(X[b])]; N = len(x); a, z = ic(x); f = int(mal[b].sum()); f1, f2 = wil(f, N); p = "/".join(f"{v:.1f}" for v in np.percentile(x, [10, 50, 90]))
            print(f"{NOM[b][0]:28s}{f'{x.mean():5.1f} {u} [{a:4.1f}, {z:4.1f}]':24s}{f'{f:3d} de {N} [{f1:.0f}, {f2:.0f} de cada cien]':34s}{p:26s}{tam[b].sum()} de {N}")

        def dif(a, b, nivel, m=todas):
            """Brazo a menos brazo b en las configuraciones de m: texto con el promedio y los fracasos, e intervalos."""
            d = (X[a] - X[b])[m]; f = 100. * mal[a][m] - 100. * mal[b][m]; lo, hi = ic(d, nivel); g, h = ic(f)
            return f"{d.mean():+.1f} {u}, IC {nivel} % [{n1(lo)}, {n1(hi)}]; rinde más en {(d > 0).sum()} de {m.sum()}; corridas que fracasan de cada cien: {f.mean():+.0f} [{g:+.0f}, {h:+.0f}]", lo, hi, g, h
        def frase(lo, hi, mas="rinde más", menos="rinde menos"):
            if lo > -eq and hi < eq: return f"en la práctica da lo mismo (cabe en ±{eq:.1f} {u}, 0.10 del nivel sano)" + (", aunque rinde algo más" if lo > 0 else ", aunque rinde algo menos" if hi < 0 else "")
            return mas if lo > 0 else menos if hi < 0 else f"no se puede decir: entre {n1(lo)} y {n1(hi)} {u}"
        def fracasos(b, g, h):
            n, o = mal[est].sum(), mal[b].sum(); return f"fracasan menos: {n} de cada cien en vez de {o}" if h < 0 else f"fracasan más: {n} de cada cien en vez de {o}" if g > 0 else f"en fracasos no se puede decir: entre {g:+.0f} y {h:+.0f} de cada cien"
        nor = comp & once
        for t, b, si, no in (("1. Principal A, contra la configuración sola", "sola", *(f"en las cien configuraciones sorteadas, ponerle encima el AOS con estado simple, siempre con las mismas constantes, {v} el promedio de {X['sola'].mean():.1f} a {X[est].mean():.1f} {u}" for v in ("sube", "baja"))),
                             ("2. Principal B, contra el AOS sin estado", "ap", f"en promedio rinde más el AOS con estado simple: {X[est].mean():.1f} {u} contra {X['ap'].mean():.1f} del AOS sin estado", f"en promedio rinde más el AOS sin estado: {X['ap'].mean():.1f} {u} contra {X[est].mean():.1f} del AOS con estado simple")):
            s, lo, hi, g, h = dif(est, b, 97.5); de = X[est] - X[b]
            print(f"{t}: {s}\n     de esos {de.mean():+.1f} {u}, {de[nor].sum() / 100:+.1f} vienen de las {nor.sum()} con la red completa y los once operadores y {de[~nor].sum() / 100:+.1f} de las otras {(~nor).sum()}\n     → " + di((si if lo > 0 else no if hi < 0 else f"en el promedio no se puede decir: entre {n1(lo)} y {n1(hi)} {u}") + "; " + fracasos(b, g, h)))
        for b in [b for b in ("uniforme", "congelar", "completa") if b in B]:
            s, lo, hi, *_ = dif(est, b, 98.75); print(f"3. AOS con estado simple contra {NOM[b][2]}: {s}\n     → " + di(frase(lo, hi) + ("" if r == "idp" or b != "uniforme" else "; regla 5 del cuaderno: " + ("pasa" if lo > 0 and (X[est] - X[b]).mean() >= .1 * X[b].mean() else "no pasa"))))
        if "individuo" in B:
            for m, nivel, t in ((~once, 98.75, "donde no hay operadores que borren (decide)"), (once, 95, "donde sí los hay"), (todas, 95, "en las cien")): s, lo, hi, *_ = dif(est, "individuo", nivel, m); print(f"4. AOS con estado simple contra la regla de Kennedy (1999), {t}: {s}\n     → " + di(frase(lo, hi)))
        s, lo, hi, *_ = dif("ap", "sola", 95); print(f"5. ¿Y el AOS sin estado contra la configuración sola?: {s}\n     → " + di(frase(lo, hi)))
        if "optuna" in B: s, lo, hi, *_ = dif(est, "optuna", 95, once); print(f"6. AOS con estado simple contra la mezcla de Optuna, en las {once.sum()} con los once operadores: {s}\n     → " + di(frase(lo, hi)))
        print(f"7. ¿Dónde? Exploratorio: son 12 intervalos de 95 % y, aunque nada cambie nada, en la mitad de las lecturas alguno queda fuera de 0. Promedio y, entre paréntesis, cuántas fracasan\n{'':38s}" + "".join(f"{NOM[b][1]:>14s}" for b in B) + "   con estado − sola       con estado − sin estado")
        for t, m in (("red completa, once operadores", nor), ("red completa, sin borrar", comp & ~once), ("red rala, once operadores", ~comp & once), ("red rala, sin borrar", ~comp & ~once), ("10 a 30 redes (muchas gens)", pob <= 30), ("50 a 150 redes (pocas gens)", pob >= 50)):
            v = [(X[est] - X[b])[m] for b in ("sola", "ap")]; print(f"   {t:32s}{m.sum():3d}" + "".join(f"{'—':>14s}" if np.isnan(X[b][m]).any() else f"{X[b][m].mean():9.1f} ({mal[b][m].sum():2d})" for b in B) + "".join(f"   {d.mean():+5.1f} [{ic(d)[0]:+5.1f}, {ic(d)[1]:+5.1f}] " for d in v))
        f = f"data/prediccion/conf_robot_{r}.csv"
        if os.path.exists(f):
            P = {}; [P.setdefault(l["brazo"], {}).__setitem__(l["conf"], float(l["nivel"])) for l in csv.DictReader(open(f))]; rk = lambda v: (v[:, None] > v).sum(1) + ((v[:, None] == v).sum(1) - 1) / 2  # noqa: E731    los empates se promedian
            print("8. Predicción sin robot contra lo medido (descripción):")
            for b in [b for b in B if len(set(P.get(b, {}).values())) > 1]: k = [q for q in K if q in P[b] and q in D[b]]; p = np.array([P[b][q] for q in k]); x = np.array([float(D[b][q]["examen"]) for q in k]); print(f"   {NOM[b][0]:28s}{len(k):3d}: esperado {S * p.mean():.1f} {u}, medido {x.mean():.1f}; correlación {np.corrcoef(p, x)[0, 1]:+.2f}, de rangos {np.corrcoef(rk(p), rk(x))[0, 1]:+.2f}")


def inventa(caso, g):
    """Corridas inventadas con todos los brazos, para probar la lectura y la figura."""
    niv = dict(zip(("sola", "uniforme", "congelar", "completa", "optuna", "ap", "individuo", "mantiene"), {"gana": (.5, .6, .75, .8, .95, .7, .8, .92), "empata": (.5, .6, .9, .9, .95, .9, .9, .9), "pierde": (.6, .6, .9, .9, .95, .9, .9, .75)}[caso])); F = []
    for r in ROB:
        for c in confs():
            base = g.normal(0, .15); F += [dict(robot=r, conf=c["conf"], brazo=b, semilla=SEM(c), examen=max(0, {"idp": 36, "hopper": 12, "walker": 12}[r] * (m + base + g.normal(0, .2))), obedece=g.random()) for b, m in niv.items() if (b in PIDE[r] or b == "mantiene") and corre(c, b, r)]
    return F


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["cola"] and len(a) > 3 and a[2] in ROB and all(b in OPC for b in a[3:]): cola(a[1], a[2], a[3:])
    elif a[:1] == ["predecir"]: predecir(a[1], int(a[2]))
    elif a[:1] == ["exportar"]: exportar()
    elif a[:1] == ["leer"]:
        sys.path.insert(0, "analysis"); from nivel_sano import NUEVO, SANO
        leer(list(csv.DictReader(open(CSV))), [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"], SANO, set(NUEVO))
    elif a[:1] == ["inventado"]:
        import numpy as np
        caso = (a + ["gana"])[1]; print("DATOS INVENTADOS:", caso); leer(inventa(caso, np.random.default_rng(int(os.environ.get("SEM", 1)))), (a + ["", "mantiene,pendiente"])[2].split(",") if len(a) > 2 else ["mantiene", "pendiente"], {"idp": 36., "hopper": 12., "walker": 12.}, set(ROB))
    else: sys.exit(__doc__)
