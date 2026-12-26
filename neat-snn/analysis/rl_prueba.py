#!/usr/bin/env python3
"""Las 10 peores mezclas con los AOS con estado de aprendizaje por refuerzo: qué dicen las reglas de las secciones 56 a 58 de la metodología.

  python3 analysis/rl_prueba.py [csv ...]              lee results/peores10_*.csv (antes, en mullo: python3 analysis/peores10.py exportar)
  python3 analysis/rl_prueba.py confirma rlq [csv ...] la confirmación de la sección 58: ese brazo, AP y repartir parejo en las semillas 6 a 15 de cada mezcla; la mezcla mala, con sus 5
  python3 analysis/rl_prueba.py ensayo                 lo mismo con datos inventados, para comprobar el programa

La segunda versión del Q-learning (sección 58.2, brazo rlqn; rlqnf si la tabla final pidió otra cosa que el adelanto) toma el lugar de la primera. Si su tabla final pide lo mismo en todas las casillas (data/politica/rl/qn_<robot>.txt), su gemelo es la misma política: no se corre y se dice que ahí no hizo falta mirar la red.
Los brazos de la sección 57 (ql, premio10 y premio100) se leen en un robot sólo cuando están todos.

Razones entre brazos con las mismas semillas: promedio de los 10 logaritmos, con la mezcla como unidad (t de Student), igual que en la sección 35. Cada punto se lee sólo si sus brazos tienen las 50 corridas."""
import glob, math, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import numpy as np
from scipy.stats import t as TS
from peores10 import ENV, carga, med
NOM = dict(fija="seguir con la mezcla mala", uniforme="repartir parejo", ap="AOS sin estado (AP)", rlq="AOS con estado: Q-learning", rlsarsa="AOS con estado: SARSA", rlppo="AOS con estado: PPO", rlgemelo="gemelo sin estado, con el premio del robot", ql="Q-learning dentro de la corrida", premio10="AP con el tamaño en el premio, peso 10", premio100="AP con el tamaño en el premio, peso 100", reparar="mezcla fija que repara, escrita a mano", rlrq="la tabla del rescate (Q-learning), desde el inicio", rlrs="la del rescate (SARSA), desde el inicio", rlrp="la del rescate (PPO), desde el inicio")
E1, PUERTA = 5, .80
OTROS = {"critico", "simple", "mantiene", "critico_uni", "optuna", "mejor", "estandar", "uni_simple", "uni_gemela", "barato"}     # brazos de otras secciones, que aquí no se leen
T57 = ("ap", "ql", "premio10", "premio100")                        # sección 57: se leen juntos, cuando el robot los tiene todos
def segunda(D):
    """Pone la segunda versión del Q-learning en el lugar de la primera; devuelve los robots en que su tabla pide lo mismo en todas las casillas."""
    I = set()
    for r, X in D.items():
        b = next((b for b in ("rlqnf", "rlqn") if b in X), None); f = f"data/politica/rl/qn_{r}.txt"
        if b: X["rlq"] = X[b]
        for x in ("rlqn", "rlqnf"): X.pop(x, None)
        if b and os.path.exists(f):
            L = open(f).read().split("\n"); i = next(k for k, l in enumerate(L) if l.startswith("tabla")); a = {int(np.argmax([float(v) for v in l.split()])) for l in L[i + 1:] if l and l != "end"}
            if len(a) == 1: I.add(r)
    return I
logs = lambda X: {m: math.log(np.mean([v for _, v in sorted(w.items())[:E1]])) for m, w in X.items()}
entero = lambda X, b: b in X and len(X[b]) == 10 and min(map(len, X[b].values())) >= E1

def ic(d, nivel=95):
    d = np.asarray(d, float); s = d.std(ddof=1) / len(d) ** .5; k = TS.ppf(.5 + nivel / 200, len(d) - 1); return d.mean(), d.mean() - k * s, d.mean() + k * s
def razon(X, a, b, nivel=95):
    """(razón, piso, techo, mezclas en que a va arriba) de a / b; nada si a algún brazo le faltan corridas o no son las mismas semillas."""
    if not (entero(X, a) and entero(X, b)): return None
    for m in X[a]:
        if sorted(X[a][m])[:E1] != sorted(X[b][m])[:E1]: raise SystemExit(f"{a} y {b} no tienen las mismas semillas en {m}")
    A, B = logs(X[a]), logs(X[b]); d = [A[m] - B[m] for m in sorted(A)]; q = ic(d, nivel); return tuple(math.exp(x) for x in q) + (int(np.sum(np.array(d) > 0)),)
def di(q, n=95): return "falta" if q is None else f"×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]" + (f" ({n} %)" if n != 95 else "") + f", arriba en {q[3]} de 10"
juicio = lambda q: "falta" if q is None else "SÍ" if q[1] > 1 else "QUEDA DEBAJO" if q[2] < 1 else "no se distinguen"

def veredicto(S, titulo):
    """Qué es lograrlo (sección 58): protege en los tres (97.5 %), supera a AP en Hopper o Walker2d (97.5 %) y en ninguno queda entero bajo AP ni bajo repartir parejo (95 %)."""
    R = list(ENV); prot = [r for r in R if S[r]["Z"][1][1] > 1]; con = [r for r in R if S[r]["puerta"]]; cae = [f"{ENV[r][1]} ({t})" for r in R for i, t in ((2, "AP"), (3, "repartir parejo")) if S[r]["P"][i][2] < 1]; ap = [ENV[r][1] for r in ("hopper", "walker") if S[r]["Z"][2][1] > 1]; par = [ENV[r][1] for r in R if S[r]["Z"][3][1] > 1]; no = [ENV[r][1] for r in con if r not in prot]
    print(f"  {titulo}: " + (f"SE LOGRA: protege en {'los tres robots' if len(con) == 3 else ', '.join(ENV[r][1] for r in con)} y en {' y '.join(ap)} rinde más que el AOS sin estado" if ap and not cae and not no and con else "NO se logra: " + "; ".join(([f"no protege en {', '.join(no)}"] if no else []) + ([] if ap else ["no supera al AOS sin estado en Hopper ni en Walker2d; a lo más, " + ", ".join(f"{ENV[r][1]} ×{S[r]['Z'][2][2]:.2f}" for r in ("hopper", "walker"))]) + ([f"queda debajo en {', '.join(cae)}"] if cae else []))))
    print("  supera a repartir parejo (99 %) en: " + (", ".join(par) or "ninguno") + "".join(f"; {ENV[r][1]}: puerta cerrada, no hay de qué proteger" for r in R if not S[r]["puerta"]))
def confirma(D, b):
    """La confirmación (sección 58): las semillas 6 a 15 de cada mezcla para el brazo elegido, AP y repartir parejo; la mezcla mala, con las 5 que ya tiene."""
    S = {}; print(f"Confirmación de {b}, con semillas que nadie había visto (sección 58)")
    for r, (_, nom, _, un) in ENV.items():
        X = D.get(r, {}); C = {}
        for a in (b, "ap", "uniforme", "fija"): C[a] = {m: [v for s, v in sorted(w.items()) if a == "fija" or (s - 1001) % 15 >= 5] for m, w in X.get(a, {}).items()}
        falta = [a for a in C if len(C[a]) < 10 or min(map(len, C[a].values())) < (5 if a == "fija" else 10)]
        if falta: print(f"  {nom}: faltan corridas de {', '.join(falta)}, no se lee"); continue
        L = {a: np.array([math.log(np.mean(C[a][m])) for m in sorted(C[b])]) for a in C}; z = lambda a, c, n=95: tuple(math.exp(x) for x in ic(L[a] - L[c], n)) + (int((L[a] > L[c]).sum()),)
        S[r] = dict(puerta=z("fija", "uniforme")[0] <= PUERTA, P={k: z(b, a) for k, a in ((1, "fija"), (2, "ap"), (3, "uniforme"))}, Z={k: z(b, a, n) for k, a, n in ((1, "fija", 97.5), (2, "ap", 97.5), (3, "uniforme", 99))})
        print(f"  {nom}: " + ", ".join(f"{NOM.get(a, a)} {np.mean([np.mean(v) for v in C[a].values()]):.1f} {un}" for a in C)); [print(f"     contra {t}: {di(S[r]['Z'][k], n)} → {juicio(S[r]['Z'][k])}") for k, t, n in ((1, "la mezcla mala", 97.5), (2, "AP", 97.5), (3, "repartir parejo", 99))]
    if len(S) == 3: veredicto(S, "58, confirmación")
    else: print("  58, confirmación: faltan robots")
    return S

def lee(D, NE={}, CO={}):
    S = {}; IGUAL = segunda(D); segunda(NE); segunda(CO)
    for r, (_, nom, _, un) in ENV.items():
        X = D.get(r, {}); print(f"\n===== {nom}")
        for b in sorted(set(X) - set(NOM) - OTROS): print(f"  AVISO: hay un brazo que este programa no conoce, «{b}»; no se lee")
        if not entero(X, "fija"): print("  todavía sin la mezcla mala completa"); continue
        rng = np.random.default_rng(1); todo57 = all(entero(X, b) for b in T57)
        for b, t in NOM.items():
            if b not in X: continue
            if b in T57[1:] and not todo57: print(f"  {t:46s} se lee cuando el robot tenga todos los brazos de la sección 57 (van {sum(map(len, X[b].values()))} de 50)"); continue
            if not entero(X, b): print(f"  {t:46s} incompleto ({sum(map(len, X[b].values()))} de 50): no se lee"); continue
            v = [np.array([x for _, x in sorted(w.items())[:E1]]) for w in X[b].values()]; q = np.percentile([np.mean([v[i][rng.integers(0, E1, E1)].mean() for i in rng.integers(0, 10, 10)]) for _ in range(3000)], [2.5, 97.5])
            red = lambda Y: np.median([x for w in Y[r][b].values() for x in w.values()]) if b in Y.get(r, {}) else float("nan"); print(f"  {t:46s} {np.mean([x.mean() for x in v]):5.1f} {un} [{q[0]:.1f}, {q[1]:.1f}]   red al final: {red(NE):.0f} neuronas y {red(CO):.0f} conexiones")
        for b in ("optuna", "mejor", "estandar"):
            if b in X: y = np.array(list(X[b][""].values())); print(f"  {dict(optuna='mezcla de Optuna', mejor='mejor mezcla fija conocida', estandar='NEAT con las tasas estándar')[b]:46s} {y.mean():5.1f} {un} (n {len(y)})")
        print("  — Sección 56, el Q-learning (el AOS con estado de la tesis)")
        g = razon(X, "fija", "uniforme"); S[r] = dict(puerta=None if g is None else g[0] <= PUERTA); print("    puerta (mezcla mala a lo más 0.80 de repartir parejo): " + ("falta" if g is None else f"×{g[0]:.2f} → {'abierta' if g[0] <= PUERTA else 'CERRADA: en este robot no hay de qué proteger, el punto 1 no se lee'}"))
        P = {k: razon(X, "rlq", b) for k, b in ((1, "fija"), (2, "ap"), (3, "uniforme"), (4, "rlgemelo"))}; Z = {k: razon(X, "rlq", b, n) for k, b, n in ((1, "fija", 97.5), (2, "ap", 97.5), (3, "uniforme", 99))}; S[r].update(P=P, Z=Z)
        if r in IGUAL: print("    4. ¿es por mirar la red?                     NO HIZO FALTA: la tabla final pide lo mismo en todas las casillas, así que es una mezcla fija elegida para este robot")
        for k, t in ((1, "¿protege? contra la mezcla mala"), (2, "¿más que el AOS sin estado?"), (3, "¿más que repartir parejo?"), (4, "¿es por mirar el estado? contra su gemelo")):
            if k == 4 and r in IGUAL: continue
            print(f"    {k}. {t:44s} {di(P[k])}  → {juicio(P[k])}" + (f"   (con {'97.5' if k < 3 else '99'} %, sección 58.1: {juicio(Z[k])})" if Z.get(k) else ""))
        for b in ("rlsarsa", "rlppo", "rlrq", "rlrs", "rlrp", "reparar", "ql", "rlgemelo", "ap"):
            if entero(X, b) and (b != "ql" or todo57): print(f"    al lado, {NOM[b]:42s} mezcla mala {di(razon(X, b, 'fija'))}; AP {di(razon(X, b, 'ap')) if b != 'ap' else '—'}; parejo {di(razon(X, b, 'uniforme'))}")
        print("  — Sección 57, ¿la señal o el estado?")
        if r in IGUAL and "rlgemelo" not in X: X = {**X, "rlgemelo": X["rlq"]}; print("    el gemelo es la misma política que el Q-learning (sección 58.2)")
        if todo57 and all(entero(X, b) for b in ("ap", "ql", "rlgemelo", "rlq")):
            L = {b: logs(X[b]) for b in ("ap", "ql", "rlgemelo", "rlq")}; M = sorted(L["ap"]); a, q, g, z = (np.array([L[b][m] for m in M]) for b in ("ap", "ql", "rlgemelo", "rlq"))
            S[r]["senal"], S[r]["estado"], S[r]["juntas"] = ic(((g - a) + (z - q)) / 2), ic(((q - a) + (z - g)) / 2), ic((z - g) - (q - a))
            for k, t in (("senal", "1. la señal, promedio del cuadro"), ("estado", "2. el estado, promedio del cuadro"), ("juntas", "3. las dos juntas, sobre la suma")): e = [math.exp(x) for x in S[r][k]]; print(f"    {t:40s} ×{e[0]:.2f} [{e[1]:.2f}, {e[2]:.2f}]   (se informa, no decide: sección 58.1)")
        else: print("    promedios del cuadro: faltan brazos (" + ", ".join(b for b in ("ap", "ql", "rlgemelo", "rlq") if not entero(X, b)) + "), no se leen")
        S[r]["gem"] = {b: razon(X, "rlgemelo", b) for b in ("ap", "uniforme")}; print(f"    lo que decide, la señal: gemelo contra AP {di(S[r]['gem']['ap'])} → {juicio(S[r]['gem']['ap'])}; contra repartir parejo {di(S[r]['gem']['uniforme'])} → {juicio(S[r]['gem']['uniforme'])}"); print(f"    lo que decide, el estado: Q-learning contra su gemelo {di(P[4])} → {juicio(P[4])}")
        S[r]["premio"] = {w: {b: razon(X, f"premio{w}", b, 97.5) if todo57 else None for b in ("fija", "ap", "uniforme")} for w in (10, 100)}
        for w, q in S[r]["premio"].items(): print(f"    4. tamaño en el premio de AP, peso {w:3d}: mezcla mala {di(q['fija'], 97.5)}; AP {di(q['ap'], 97.5)}; parejo {di(q['uniforme'], 97.5)}")
    print("\n===== Los tres robots juntos"); R = list(ENV); P = {r: S.get(r, {}).get("P", {}) for r in R}; f = lambda *k: all(P[r].get(i) is not None for r in R for i in k)
    if f(1, 2, 3): veredicto(S, "56 y 58, primera versión")
    else: print("  Punto 5 de la 56: faltan robots")
    H = ("hopper", "walker"); G = {r: S.get(r, {}).get("gem", {}) for r in H}; n = lambda L: " y ".join(ENV[r][1] for r in L)
    if all(G[r].get(b) is not None for r in H for b in ("ap", "uniforme")):
        a, u = ([r for r in H if G[r][b][1] > 1] for b in ("ap", "uniforme")); t = "«Al AOS le faltaba una señal del robot»: SE DICE" if len(a) == len(u) == 2 else "«al AOS le faltaba una señal del robot» NO se dice"
        solo = [r for r in a if r not in u]; print("  57, la señal: " + t + (f"; en {n(solo)} el premio de AP perjudica, y repartir parejo, sin mirar nada, hace lo mismo que el gemelo" if solo else "") + ("" if a else "; a lo más, " + ", ".join(f"{ENV[r][1]} ×{G[r]['ap'][2]:.2f} sobre AP" for r in H)))
    else: print("  57, la señal: faltan corridas del gemelo en Hopper o Walker2d")
    if all(P[r].get(4) is not None for r in H): e = [r for r in H if P[r][4][1] > 1]; print("  57, el estado: " + ("«al AOS le faltaba mirar el estado»: SE DICE" if len(e) == 2 else f"mirar el estado sirve en {n(e)}" if e else "basta con una mezcla fija elegida para ese robot; a lo más, el estado aporta " + ", ".join(f"{ENV[r][1]} ×{P[r][4][2]:.2f}" for r in H)))
    else: print("  57, el estado: faltan corridas en Hopper o Walker2d")
    if all(S.get(r, {}).get("premio", {}).get(w, {}).get(b) is not None for r in R for w in (10, 100) for b in ("fija", "uniforme")):
        ok = [w for w in (10, 100) if all(S[r]["premio"][w]["fija"][1] > 1 and S[r]["premio"][w]["uniforme"][2] >= 1 for r in R)]; print("  57, punto 4: " + (f"«Basta con agregarle el tamaño al premio para que el AOS sin estado proteja de las peores mezclas» (peso {', '.join(map(str, ok))})" if ok else "agregarle el tamaño al premio NO basta"))
    else: print("  57, punto 4: faltan corridas")
    return S

def ensayo():
    """Datos inventados con efectos conocidos: la señal vale ×1.3 y el estado ×1.0 en Hopper y Walker2d; en el péndulo nada; premio10 rescata y premio100 no."""
    rng = np.random.default_rng(0); D = {}
    for r, niv in (("idp", 15.), ("hopper", 12.), ("walker", 11.)):
        ef = dict(fija=.5, uniforme=1., ap=1.2 if r == "idp" else .85); s = 1. if r == "idp" else 1.3; ef.update(ql=ef["ap"], rlgemelo=ef["ap"] * s, rlq=ef["ap"] * s, rlsarsa=ef["ap"] * s, rlppo=ef["ap"] * s, premio10=1., premio100=.5); X = D.setdefault(r, {})
        for k in range(10):
            u = rng.normal(0, .1)
            for b, e in ef.items(): X.setdefault(b, {})[f"m{k:03d}"] = {1001 + 15 * k + i: niv * e * math.exp(u + rng.normal(0, .15)) for i in range(15 if b in ("rlq", "ap", "uniforme") else 5)}
    lee(D); print("\n--- la confirmación, con las semillas 6 a 15 (los mismos efectos)"); confirma(D, "rlq"); print("\n--- un brazo desconocido y la puerta cerrada en Walker2d"); D["walker"]["rlq2"] = D["walker"]["rlq"]; ant = D["walker"]["fija"]; D["walker"]["fija"] = {m: {q: 1.9 * v for q, v in w.items()} for m, w in ant.items()}; lee(D); del D["walker"]["rlq2"]; D["walker"]["fija"] = ant
    print("\n--- ahora con un brazo a medias: no se debe leer"); D["hopper"]["rlq"]["m003"].popitem(); D["walker"]["rlgemelo"].pop("m001"); lee(D)

if __name__ == "__main__":
    if sys.argv[1:2] == ["ensayo"]: ensayo()
    elif sys.argv[1:2] == ["confirma"]: confirma(carga(sys.argv[3:] or sorted(glob.glob("results/peores10_*.csv"))), sys.argv[2])
    else: c = sys.argv[1:] or sorted(glob.glob("results/peores10_*.csv")); lee(carga(c), carga(c, "neuronas"), carga(c, "conexiones"))
