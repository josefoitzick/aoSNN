#!/usr/bin/env python3
"""El AOS con estado simple en Ant, el robot que no se usó para diseñarlo (docs/metodologia-aos.md, sección 44).

  python3 analysis/ant_simple.py exportar <xi|mullo>     en cada cluster: results/ant_simple_<maquina>.csv, una fila por corrida terminada (biblioteca estándar)
  python3 analysis/ant_simple.py leer [aprende|mantiene]  en el notebook, con los dos csv: la regla de la sección 44; sin decir cuál, con la versión que dice data/politica/elegida.txt
  python3 analysis/ant_simple.py inventado [caso]        la misma lectura con datos inventados: rescata (defecto), nada, dana, falta

Se lee una sola vez, con las 10 semillas de todas las partidas (701-705 de xi, 706-710 de mullo). La razón de una partida es el promedio de sus 10 exámenes con un método dividido por el promedio con el otro;
se remuestrean las semillas dentro de cada partida, la misma para los dos métodos.
"""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PUNTOS, N0, C0 = 20., 70, 864
PART = {"uni": "uniforme", "opt": "Optuna", "a1": "aleatoria 1", "a2": "aleatoria 2", "a3": "aleatoria 3", "a4": "aleatoria 4", "a5": "aleatoria 5"}; ROTAS, SANAS = ("a1", "a2", "a3"), ("uni", "opt", "a4", "a5")
SEM = {"xi": range(701, 706), "mullo": range(706, 711)}

if sys.argv[1:2] == ["exportar"]:
    maq = sys.argv[2]; F = []; assert maq in SEM
    for f in sorted(glob.glob("runs_cluster/F1N_ant/*/*/s*/generalization.txt") + glob.glob("runs_cluster/C3P20_ant/*/*/s*/generalization.txt") + glob.glob("runs_cluster/AR_ANT*_ant/*/*/s*/generalization.txt")):
        d = os.path.dirname(f); m = re.search(r"/(\w+?)__(\w+)/s(\d+)$", d); t = re.search(r"test_mean=(\S+)", open(f).read())
        if not m or not t or int(m[3]) not in SEM[maq]: continue
        L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); G = {int(l[0]): l for l in L[1:]}; u = max(G); h = G.get(u // 2, G[u])
        F.append([maq, m[1].replace("alea", "a"), m[2], m[3], f"{float(t[1]) / PUNTOS:.3f}", u] + [f"{float(x[k]) / z:.3f}" for x in (h, G[u]) for k, z in ((i, N0), (j, C0))])
    s = f"results/ant_simple_{maq}.csv"
    with open(s, "w") as o: w = csv.writer(o); w.writerow("maquina partida metodo semilla examen gens neuronas_mitad conexiones_mitad neuronas conexiones".split()); w.writerows(F)
    print(len(F), "corridas en", s); sys.exit()

import numpy as np
rng = np.random.default_rng(44); B = 20000


def lee_elegida():
    L = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and not l.startswith("#")]; return (L + ["aprende"])[0], (L + ["", ""])[1]


def leer(F, ver, gem):
    D, T = {}, {}
    for l in F: k = (l["partida"], l["metodo"]); D.setdefault(k, {})[int(l["semilla"])] = float(l["examen"]); T.setdefault(k, []).append([float(l[c]) for c in ("neuronas_mitad", "conexiones_mitad", "neuronas", "conexiones")])
    S = range(701, 711); pide = [(p, m) for p in PART for m in ("fija", "ap", ver)]; falta = [f"{PART[p]} {m} {len(set(D.get((p, m), ())) & set(S))}/10" for p, m in pide if len(set(D.get((p, m), ())) & set(S)) < 10]
    E = lee_elegida(); print(f"AOS con estado simple: «{ver}»" + ("" if E[1] and ver == E[0] else ". DE AQUÍ NO SE ESCRIBE NINGUNA FRASE: " + (f"la versión elegida es «{E[0]}»; ésta se informa como secundaria" if E[1] else "el piloto todavía no la elige (falta la segunda línea de elegida.txt)")))
    if falta: print("No se lee: faltan corridas. " + "; ".join(falta)); return
    v = lambda p, m: np.array([D[p, m][s] for s in S])  # noqa: E731
    I = {p: rng.integers(0, 10, (B, 10)) for p in PART}; NOM = {"fija": "sola", "ap": "con AOS sin estado", ver: "con AOS con estado simple", gem: "gemela sin estado"}
    print(f"\n{'mezcla de partida':18s}" + "".join(f"{NOM[m]:>27s}" for m in ("fija", "ap", ver)) + "     red final: neuronas y conexiones, en veces la inicial (medianas; sola / sin estado / con estado)")
    for p in PART: print(f"{PART[p]:18s}" + "".join(f"{v(p, m).mean():25.1f} m" for m in ("fija", "ap", ver)) + "     " + " / ".join("{2:.1f} y {3:.2f}".format(*np.median(T[p, m], 0)) for m in ("fija", "ap", ver)))

    def lr(p, a, b):                                                        # logaritmo de la razón de promedios: valor y remuestreo
        x, y = v(p, a), v(p, b); X, Y = x[I[p]].mean(1), y[I[p]].mean(1); assert min(x.mean(), y.mean()) > 0; return np.log(x.mean() / y.mean()), np.log(np.maximum(X, .05) / np.maximum(Y, .05))
    prom = lambda P, a, b: tuple(np.mean([lr(p, a, b)[k] for p in P], axis=0) for k in (0, 1))  # noqa: E731
    ic = lambda z: np.percentile(z, [2.5, 97.5]); f = lambda t: "×{:.2f} [{:.2f}, {:.2f}]".format(*np.exp([t[0], *ic(t[1])]))  # noqa: E731
    print("\npor partida, con estado / sola: " + "; ".join(f"{PART[p]} {f(lr(p, ver, 'fija'))}" for p in PART))
    A = prom(("a1", "a2", "a3", "a4", "a5"), ver, "fija"); lo, hi = ic(A[1]); print(f"\n1. Principal, las cinco aleatorias, con estado / la misma mezcla sola: {f(A)} → " + ("RESCATA en un robot nuevo" if lo > 0 else "empeora" if hi < 0 else "no se ve que rescate"))
    R, N = prom(ROTAS, ver, "fija"), prom(SANAS, ver, "fija"); d = (R[0] - N[0], R[1] - N[1]); lo, hi = ic(d[1])
    print(f"2. ¿Sirve justo donde la mezcla deforma la red? aleatorias 1, 2 y 3 {f(R)}; las otras cuatro partidas {f(N)}; cociente {f(d)} → " + ("al revés" if hi < 0 else "no se puede decir" if lo <= 0 else "sí" if ic(R[1])[0] > 0 else "hay diferencia, pero no se ve ganancia en las aleatorias 1, 2 y 3" + ("; en las otras cuatro pierde" if ic(N[1])[1] < 0 else "")))
    Q = prom(("uni", "opt"), ver, "fija"); lo = np.exp(ic(Q[1])[0]); print(f"3. ¿Daña a una mezcla buena? uniforme y Optuna juntas {f(Q)} → " + ("no daña (piso ≥ 0.90)" if lo >= .9 else "daña" if np.exp(ic(Q[1])[1]) < 1 else f"no se puede asegurar que no dañe (piso {lo:.2f})"))
    E = prom(PART, ver, "ap"); lo, hi = ic(E[1]); o = v("opt", "fija").mean(); pe = {m: min(((v(p, m).mean() / o, PART[p]) for p in PART)) for m in ("fija", "ap", ver)}
    print(f"4. Con estado / sin estado, promedio de las siete partidas: {f(E)} → " + ("rinde más el AOS con estado" if lo > 0 else "rinde más el AOS sin estado" if hi < 0 else "no se distinguen") + "\n   Peor partida, en fracción de la mezcla de Optuna sola: " + "; ".join(f"{NOM[m]} {pe[m][0]:.2f} ({pe[m][1]})" for m in pe))
    if gem == "reparar":                                                     # mezcla entera: no depende de la partida; desde las tres son las mismas 10 corridas, así que se remuestrean las mismas semillas
        q = next((p for p in ("uni", *ROTAS) if len(set(D.get((p, gem), ())) & set(S)) == 10), None)
        if q: D.update({(p, gem): D[q, gem] for p in ROTAS}); I.update({p: I["a1"] for p in ROTAS})
    if gem and all(len(set(D.get((p, gem), ())) & set(S)) == 10 for p in ROTAS):
        G = prom(ROTAS, ver, gem); lo, hi = ic(G[1]); print(f"5. Con estado / su gemela sin estado, aleatorias 1, 2 y 3: {f(G)} → " + ("rinde más mirando la red" if lo > 0 else "rinde más la gemela" if hi < 0 else "no se puede decir que mirar la red agregue algo a la mezcla fija corregida: entre {:.2f} y {:.2f}".format(*np.exp([lo, hi]))))
    else: print("5. Contra la gemela sin estado: faltan sus corridas (la elige el piloto)")
    print("6. Tamaño a media corrida, neuronas y conexiones en veces la inicial, medianas (con estado): " + "; ".join("{} {:.1f} y {:.2f}".format(PART[p], *np.median(T[p, ver], 0)[:2]) for p in PART))


if sys.argv[1:2] == ["leer"]:
    F = [l for m in SEM for l in csv.DictReader(open(f"results/ant_simple_{m}.csv")) if int(l["semilla"]) in SEM[m]]; E = lee_elegida(); ver = (sys.argv + [""])[2] or E[0]; leer(F, ver, E[1] if ver == E[0] else "")
elif sys.argv[1:2] == ["inventado"]:
    k = (sys.argv + ["rescata"])[2]; print(f"DATOS INVENTADOS: {k}"); base = dict(uni=65, opt=68, a1=35, a2=55, a3=30, a4=60, a5=62); X = {"rescata": lambda p: 64, "nada": lambda p: base[p], "dana": lambda p: .75 * base[p], "falta": lambda p: 64}[k]
    leer([dict(partida=p, metodo=m, semilla=s, examen=max(-1, mu * (1 + rng.normal(0, .25))), neuronas_mitad=1, conexiones_mitad=1, neuronas=1, conexiones=1) for p in PART for m, mu in (("fija", base[p]), ("ap", (base[p] + 64) / 2), ("mantiene", X(p)), ("reparar", 60)) for s in range(701, 711) if not (k == "falta" and s == 703 and p == "a3")], "mantiene", "reparar")
elif __name__ == "__main__": sys.exit(__doc__)
