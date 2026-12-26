#!/usr/bin/env python3
"""Otras malas configuraciones (docs/metodologia-aos.md, sección 39): ¿el mismo AOS con estado protege también cuando lo mal puesto son los operadores o la red inicial?

  python3 analysis/malconf.py exportar                  en cada máquina: results/malconf_<máquina>.csv (biblioteca estándar). El péndulo corrió en xi (results/malconf.csv) y los otros dos robots en mullo
  python3 analysis/malconf.py leer [estado|mantiene]    regla de la sección 39, con la primera o la segunda versión del AOS con estado simple; sin decir cuál, la de data/politica/elegida.txt. Junta results/malconf*.csv
  python3 analysis/malconf.py hunde [estado|mantiene]   lectura 8: ¿hay un solo método que no se hunda en ninguna de las tres situaciones? Agrega las 10 peores mezclas (results/peores10_*.csv)
  python3 analysis/malconf.py inventado [ventaja]       la misma lectura con datos inventados
  python3 analysis/malconf.py exportar otros            en mullo: results/malotros_<máquina>.csv (sección 39.2: otros AOS sin estado, reglas publicadas y castigo al tamaño, sólo péndulo)
  python3 analysis/malconf.py otros [inventado]         regla de la sección 39.2

Corregido el 23 dic 2026, 13:50, antes de que hubiera corridas de Hopper y Walker2d (sección 53). La segunda etapa de un robot se lanza con los mismos archivos: ROBOTS=<robot> S0=1531 S1=1540.
"""
import csv, glob, os, re, socket, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CSV = f"results/malconf_{socket.gethostname().split('.')[0]}.csv"
ROB = {"idp": ("Doble péndulo", 187., "s"), "hopper": ("Hopper", 125., "m"), "walker": ("Walker2d", 125., "m")}; COMPLETA = {"idp": (20, 36), "hopper": (28, 132), "walker": (46, 408)}
CON = {"sinborrar": "Sin operadores que borren", "rala": "Red inicial rala"}; BR = {"uni": "uniforme", "neat2002": "tasas de NEAT 2002", "ap": "AOS sin estado", "fija": "mezcla fija que empuja a la red inicial", "congelar": "sin tocar la estructura", "estado": "AOS con estado simple", "mantiene": "AOS con estado simple (2.ª versión)"}
SEM = range(1371, 1381); MAS = range(1531, 1541)                                    # las 10 del diseño, que deciden todo menos la segunda etapa por robot, y las 10 de esa etapa

if sys.argv[1:2] == ["exportar"]:
    F = []; PRU = "MALOTROS" if sys.argv[2:3] == ["otros"] else "MALCONF"; CSV = CSV.replace("malconf", "malotros") if PRU == "MALOTROS" else CSV; raras = set()
    for f in sorted(glob.glob(f"runs_cluster/AR_{PRU}*/*/*/s*/generalization.txt")):
        if not os.path.getsize(f): continue                                  # el examen se escribe al final
        d = os.path.dirname(f); m = re.match(rf"runs_cluster/AR_{PRU}a?_(idp|hopper|walker)/[^/]+/(\w+?)_(\w+)/s(\d+)$", d)
        if not m: raras.add(d.split("/")[1]); continue
        x = float(re.search(r"test_mean=(\S+)", open(d + "/generalization.txt").read())[1])
        L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; a, b = L[0].index("mean_neurons"), L[0].index("mean_conns"); at = lambda g: min(L[1:], key=lambda l: abs(int(l[0]) - g)); r = m[1]
        F.append([r, m[2], m[3], m[4], f"{x / ROB[r][1]:.4f}"] + [f"{float(at(g)[k]) / COMPLETA[r][i]:.3f}" for g in (375, 1875, 3749) for i, k in enumerate((a, b))])
    with open(CSV, "w") as o: w = csv.writer(o); w.writerow("robot condicion brazo semilla examen n375 c375 n1875 c1875 n3749 c3749".split()); w.writerows(F)
    print(len(F), "corridas en", CSV, f"; carpetas que no calzan y no se leyeron: {', '.join(sorted(raras))}" if raras else ""); sys.exit()

import numpy as np
from scipy.stats import t as tstud
rng = np.random.default_rng(3)


def sano():
    """Nivel de la mejor referencia a media corrida, el mismo en todos los lectores (analysis/nivel_sano.py)."""
    from nivel_sano import SANO, DE
    return dict(SANO), DE


def junta():
    """Las corridas de todas las máquinas. Cada robot corre entero en una sola: si aparece en dos archivos, se detiene."""
    F, de = [], {}
    for f in sorted(glob.glob("results/malconf*.csv")):
        for l in csv.DictReader(open(f)):
            if de.setdefault(l["robot"], f) != f: raise SystemExit(f"{l['robot']} está en {de[l['robot']]} y en {f}: cada robot va en una sola máquina")
            F.append(l)
    print("Corridas:", ", ".join(f"{r} de {f} ({sum(l['robot'] == r for l in F)})" for r, f in de.items())); return F


def ic_t(d, ic):
    """Promedio e intervalo de la t de Student de una lista de diferencias pareadas."""
    d = np.asarray(d, float); e = tstud.ppf(.5 + ic / 200, len(d) - 1) * d.std(ddof=1) / len(d) ** .5; return d.mean(), d.mean() - e, d.mean() + e


def ic_robots(P, ic):
    """Promedio de los promedios de varios robots, con la t de Student y los grados de libertad de Satterthwaite (con 10 semillas, remuestrear daba 2.0 % de falsas alarmas en vez de 1.25)."""
    v = np.array([p.var(ddof=1) / len(p) for p in P]); m = float(np.mean([p.mean() for p in P])); e = tstud.ppf(.5 + ic / 200, v.sum() ** 2 / sum(x ** 2 / (len(p) - 1) for x, p in zip(v, P))) * v.sum() ** .5 / len(P); return m, m - e, m + e


def por_robot(Y, r, c, a, b):
    """Diferencia pareada por semilla en un robot, con la t de Student. Primera etapa, 10 semillas y 99 %. Lo que no se decide y va 0.10 o más a favor pide las 10 semillas de la segunda (no en el péndulo, que se repite en 39.2) y se lee con 95 %; lo ya decidido no se vuelve a decidir."""
    D = {s: Y[r, c, a][s] - Y[r, c, b][s] for s in sorted(set(Y[r, c, a]) & set(Y[r, c, b]))}; una = [D[s] for s in SEM if s in D]; dos = [D[s] for s in MAS if s in D]
    if len(una) != 10: return f"{len(una)} pares de 10: incompleto"
    di = lambda d, ic: "{:+.2f} [{:+.2f}, {:+.2f}]".format(*ic_t(d, ic)) + f" (IC {ic} %), arriba en {sum(x > 0 for x in d)} de {len(d)}"; m, lo, hi = ic_t(una, 99)
    if lo > 0 or hi < 0: return di(una, 99) + (" → SÍ" if lo > 0 else " → al revés: queda debajo")
    if m < .10: return di(una, 99) + " → no"
    if r == "idp": return di(una, 99) + " → sin decidir (se repite con semillas nuevas en 39.2)"
    if len(dos) != 10: return di(una, 99) + f" → sin decidir: segunda etapa, 10 semillas más ({len(dos)} listas)"
    m, lo, hi = ic_t(una + dos, 95); return di(una + dos, 95) + (" → SÍ" if lo > 0 else " → al revés: queda debajo" if hi < 0 else " → no") + " (segunda etapa)"


def frase(b, m, lo, hi):
    """Las frases escritas en la sección 39 para cada comparación."""
    if lo > 0: return {"uni": "PROTEGE", "ap": "mejor que el AOS sin estado", "neat2002": "supera a las tasas elegidas a mano", "fija": "hace falta mirar la red", "congelar": "ahí no basta con no tocar la estructura"}[b]
    abajo = "; el AOS con estado queda debajo" if hi < 0 else ""
    if b == "uni": return "no se ve que proteja" + abajo
    if b != "ap" and m < .05: return {"neat2002": "las tasas de sus autores también bastan", "fija": "basta una mezcla fija que empuje hacia la red inicial", "congelar": "ahí basta con no tocar la estructura"}[b] + abajo
    return "no se separan" + abajo


def leer(F, EST="estado"):
    from nivel_sano import sin_nivel
    S, de = sano(); Y = {}; T = {}
    for l in F: k = (l["robot"], l["condicion"], l["brazo"]); Y.setdefault(k, {})[int(l["semilla"])] = float(l["examen"]) / S[l["robot"]]; T.setdefault(k, []).append([float(l[c]) for c in ("n375", "c375", "n1875", "c1875", "n3749", "c3749")])
    print(f"Se lee con: {BR[EST]} ({EST}). Nivel sano ({de}):", {r: round(v, 1) for r, v in S.items()})
    for c, nc in CON.items():
        print(f"\n===== {nc}")
        for r, (nr, _, u) in ROB.items():
            m = lambda b: (lambda v: f"{np.mean(v) * S[r]:.1f} {u} ({np.mean(v):.2f}, n {len(v)})")([x for s, x in Y[r, c, b].items() if s in SEM]) + (f" [con las {len(Y[r, c, b])}: {np.mean(list(Y[r, c, b].values())):.2f}]" if len(Y[r, c, b]) > 10 else "")      # noqa: E731
            print(f"  {nr:14s}" + "  ".join(f"{BR[b]} {m(b)}" for b in BR if (r, c, b) in Y))
            print(f"  {'':14s}red al final, veces la completa (neuronas y conexiones): " + "  ".join(f"{b} {np.median([t[4] for t in T[r, c, b]]):.1f} y {np.median([t[5] for t in T[r, c, b]]):.1f}" for b in BR if (r, c, b) in T))
        R = [r for r in ROB if all(set(SEM) <= set(Y.get((r, c, b), {})) for b in BR if b not in ("estado", "mantiene") or b == EST)]
        falta = [f"{LUGAR[r]} completo" for r in ROB if r not in R] + sin_nivel(R) + ([] if DECIDIDA() else ["que el piloto elija la versión del AOS con estado"])
        if falta: print("  TODAVÍA NO DECIDE. Falta: " + ", ".join(falta))
        if not R: continue
        for b in ("uni", "ap", "neat2002", "fija", "congelar"):
            P = {r: np.array([Y[r, c, EST][s] - Y[r, c, b][s] for s in SEM]) for r in R}; q = ic_robots(list(P.values()), 97.5)
            print(f"  AOS con estado − {BR[b]:19s} {q[0]:+.2f} del nivel sano [{q[1]:+.2f}, {q[2]:+.2f}] (IC 97.5 %)   por robot: " + ", ".join(f"{p.mean():+.2f}" for p in P.values()) + f"   → {frase(b, *q)}" + (" (no decide)" if falta else ""))
            N = [P[r] for r in ("hopper", "walker") if r in P]
            if len(N) == 2 and b in ("uni", "ap"):                                    # el péndulo ya estaba leído cuando se escribió la regla por robot
                z = ic_robots(N, 97.5); print(f"  {'':17s}sólo Hopper y Walker2d {z[0]:+.2f} [{z[1]:+.2f}, {z[2]:+.2f}]   → " + ("vale sin nombrar robots" if q[1] > 0 and z[1] > 0 else "la frase lleva «en el péndulo doble»: en Hopper y Walker2d juntos no se ve" if q[1] > 0 else "no cambia lo de arriba") + (" (no decide)" if falta else ""))
        print("  Cada robot por separado (informativo en el péndulo, que ya estaba leído):")
        for r in R: print(f"    {ROB[r][0]:14s} supera a la uniforme: {por_robot(Y, r, c, EST, 'uni')}\n    {'':14s} supera al AOS sin estado: {por_robot(Y, r, c, EST, 'ap')}")
        for r in R: print(f"    {ROB[r][0]:14s} corridas que fracasan (bajo la mitad): " + ", ".join(f"{BR[b]} {sum(x < .5 for x in Y[r, c, b].values())} de {len(Y[r, c, b])}" for b in BR if (r, c, b) in Y))
        l = [np.mean([Y[r, c, EST][s] for s in SEM]) for r in R]; print("  ¿Llega al nivel de la configuración normal (0.85 en los tres)? " + ("todavía no decide" if falta else "sí" if min(l) >= .85 else "no") + ": " + ", ".join(f"{x:.2f}" for x in l))


LUGAR = {"idp": "el péndulo doble", "hopper": "Hopper", "walker": "Walker2d"}; SIT = {"malas": "10 peores mezclas", "sinborrar": "sin borrar", "rala": "red rala"}; METODOS = ("uni", "ap", "neat2002", "congelar")
NO_APLICA = {("malas", "neat2002"), ("malas", "congelar")}                             # esos dos reemplazan la mezcla de partida: en las 10 peores no hay nada que medir


def casillas(F, EST):
    """Lectura 8, una sola cuenta para «hunde» y para la figura: X[situación, robot, brazo] = (fracción de la referencia, piso y techo del IC 95 %), y qué falta. Sólo casillas completas: las 10 semillas del diseño, o 10 mezclas con 5 semillas o más."""
    from peores10 import carga, med
    from nivel_sano import sin_nivel
    S, _ = sano(); Y = {}; X = {}
    for l in F: Y.setdefault((l["condicion"], l["robot"], l["brazo"]), {})[int(l["semilla"])] = float(l["examen"]) / S[l["robot"]]
    for k, v in Y.items():
        if set(SEM) <= set(v): X[k] = ic_t([v[s] for s in SEM], 95)
    for r, D in carga(sorted(glob.glob("results/peores10_*.csv"))).items():
        ref = med(D["uniforme"]) if r == "walker" and len(D.get("uniforme", {})) == 10 and min(map(len, D["uniforme"].values())) >= 5 else med(D["optuna"]) if r != "walker" and len(D.get("optuna", {}).get("", {})) >= 40 else None          # la referencia, entera o ninguna (sección 53.2)
        for q, b in (("uniforme", "uni"), ("ap", "ap"), ("simple", "estado"), ("mantiene", "mantiene")):
            if ref and q in D and len(D[q]) == 10 and min(map(len, D[q].values())) >= 5: X["malas", r, b] = ic_t([np.mean(list(v.values())) / ref for v in D[q].values()], 95)
    falta = []
    for s in SIT:
        for r in ROB:
            M = [b for b in (*METODOS, EST) if (s, b) not in NO_APLICA]; no = [BR[b] for b in M if (s, r, b) not in X]
            if no: falta.append(f"{SIT[s]} en {LUGAR[r]}" + ("" if len(no) == len(M) else f" ({', '.join(no)})"))
    return X, falta + sin_nivel() + ([] if DECIDIDA() else ["que el piloto elija la versión del AOS con estado"])


def hunde(F, EST="mantiene"):
    """Lectura 8 (23 dic 2026, 11:17; precisada a las 13:50). Un método se hunde en una casilla si su promedio queda bajo la mitad de la referencia: Optuna en las 10 peores mezclas (la uniforme en Walker2d, que es lo que eligió Optuna) y el nivel sano en las otras dos."""
    X, falta = casillas(F, EST); M = [*METODOS, EST]; cae = lambda b, r=None: [(s, q) for s, q, k in X if k == b and (r is None or q == r) and X[s, q, k][0] < .5]      # noqa: E731
    print(f"\nSe lee con: {BR[EST]} ({EST}). Nivel sano ({sano()[1]})\nFracción de la referencia; * = se hunde (bajo 0.50)\n{'':38s}" + "".join(f"{s[:17] + ' · ' + ROB[r][0][:8]:>29s}" for s in SIT.values() for r in ROB))
    for b in M: print(f"  {BR[b]:36s}" + "".join(f"{'no aplica' if (s, b) in NO_APLICA else '—' if (s, r, b) not in X else f'{X[s, r, b][0]:.2f}' + ('*' if X[s, r, b][0] < .5 else ' '):>29s}" for s in SIT for r in ROB))
    borde = [f"{SIT[s]} en {LUGAR[r]} {X[s, r, EST][0]:.2f} [{X[s, r, EST][1]:.2f}, {X[s, r, EST][2]:.2f}]" for s in SIT for r in ROB if (s, r, EST) in X and X[s, r, EST][1] < .5 <= X[s, r, EST][2]]
    if borde: print("  Casillas del AOS con estado en que el corte cae dentro del intervalo de 95 %: " + ", ".join(borde))
    if falta: return print("→ Todavía no decide. Falta: " + ", ".join(falta) + ".")
    if cae(EST): return print("→ El AOS con estado simple también se hunde en: " + ", ".join(f"{SIT[s]} en {LUGAR[r]}" for s, r in cae(EST)) + ". La frase no se puede escribir.")
    a = [BR[b] for b in METODOS if not cae(b)]; donde = [LUGAR[r] for r in ROB if all(cae(b, r) for b in METODOS)]
    if a: return print("→ «El AOS con estado es el único que no se hunde en ninguna»: NO, tampoco se hunde " + ", ".join(a) + ".")
    print("→ «De los cinco métodos, el AOS con estado es el único que no se hunde en ninguna»: SÍ. Los otros cuatro se hunden, cada uno en alguna situación, " + ("en los tres robots" if len(donde) == 3 else "en " + " y en ".join(donde) if donde else "pero no todos en un mismo robot: se nombra dónde cae cada uno") + ".\n  Antes de escribirlo, leer 39.2 («otros») y la sección 52 (premio.py): si otro AOS sin estado, una regla publicada o el tamaño en el premio aguantan, el titular pasa a «lo que protege es mirar el tamaño de la red».")


def otros(F, EST="mantiene", ya=True):
    """Sección 39.2 (23 dic 2026, 11:36; precisada a las 13:50): péndulo, en fracción del nivel sano, pareado por semilla y con la t de Student."""
    S = sano()[0]["idp"]; Y = {}; G = {}
    N = {"uni": "uniforme", "ap": "AOS sin estado (AP)", "mw": "AOS sin estado (variante MW)", "pm": "AOS sin estado (PM)", "frrmab": "AOS sin estado (FRRMAB)", "individuo": "regla de Kennedy, red por red", "sharpneat": "regla de SharpNEAT", "talla10": "castigo al tamaño, suave",
         "talla100": "castigo al tamaño, fuerte", EST: "AOS con estado simple"}; print(f"AOS con estado simple: «{'aprende' if EST == 'estado' else EST}»" + ("" if ya else ". PROVISIONAL: el piloto todavía no elige la versión; van los números y ninguna frase"))
    for l in F: k = (l["condicion"], "estado" if l["brazo"] == "aprende" else l["brazo"]); Y.setdefault(k, {})[int(l["semilla"])] = float(l["examen"]) / S; G.setdefault(k, []).append((float(l["n3749"]), float(l["c3749"])))
    falta = [f"{c} {b}: {len(Y.get((c, b), {}))} de 10" for c in CON for b in N if len(Y.get((c, b), {})) != 10]
    print(f"Péndulo, fracción de {S:.1f} s; entre paréntesis, segundos y cuántas de 10 fracasan (bajo la mitad); al final, neuronas y conexiones en veces la red normal" + (f"\nINCOMPLETA, no decide: {'; '.join(falta)}" if falta else ""))
    med = {k: np.mean(list(v.values())) for k, v in Y.items()}; peor = lambda b: min(med[c, b] for c in CON)                                                                      # noqa: E731
    for b in N: print(f"  {N[b]:32s}" + "   ".join(f"{nc}: {med[c, b]:.2f} ({med[c, b] * S:4.1f} s, {sum(x < .5 for x in Y[c, b].values())}){'*' if med[c, b] < .5 else ' '} {np.median([g[0] for g in G[c, b]]):.1f} y {np.median([g[1] for g in G[c, b]]):.1f}" for c, nc in CON.items() if (c, b) in Y))
    if falta: return
    dif = lambda c, b, ic: ic_t([Y[c, EST][s] - Y[c, b][s] for s in sorted(Y[c, b])], ic); di = lambda x: "{:+.2f} [{:+.2f}, {:+.2f}]".format(*x)                                # noqa: E731
    V = {b: [dif(c, b, 98.75) for c in CON] for b in ("ap", "mw", "pm", "frrmab")}; print("1. AOS con estado menos cada AOS sin estado (IC 98.75 %; sin borrar, rala)")
    for b, v in V.items(): print(f"   {N[b]:30s}" + "   ".join(map(di, v)) + ("   se hunde en alguna" if peor(b) < .5 else "   aguanta las dos (0.50 o más)"))
    no = [N[b] for b, v in V.items() if min(x[1] for x in v) <= 0]; ok = [N[b] for b in V if b != "ap" and peor(b) >= .85]; ag = [N[b] for b in V if peor(b) >= .5]; y = ", ".join
    if ya: print("   → " + ("el problema era AP: llega a 0.85 en las dos " + y(ok) if ok else "NINGUNO DE LOS CUATRO AOS SIN ESTADO QUE PROBAMOS PROTEGE" if not no and not ag else
          "; ".join((["rinde más que los cuatro"] if not no else ["no se separa de: " + y(no)]) + (["los cuatro se hunden (bajo 0.50) en alguna de las dos configuraciones"] if not ag else ["se mantiene en 0.50 o más en las dos: " + y(ag)]))))
    if ag and ya: print("   → El titular «un método que no se hunde» no se usa: " + ("39.1 no se repitió, AP aguanta" if peor("ap") >= .5 else "otro AOS sin estado también aguanta, y se nombra"))
    tal = max(("talla10", "talla100"), key=peor); R = ["individuo", "sharpneat", tal]; print("2. Reglas publicadas y el castigo al tamaño que mejor sale en su peor configuración: AOS con estado menos cada una (IC 95 %; sin borrar, rala)")
    for b in R: print(f"   {N[b]:30s}" + "   ".join(di(dif(c, b, 95)) for c in CON) + ("   aguanta las dos" if peor(b) >= .5 else "   se hunde en alguna"))
    a = [N[b] for b in R if peor(b) >= .5]
    if ya: print("   → " + ("lo que protege es mirar el tamaño, no nuestro algoritmo en particular: también aguanta " + ", ".join(a) if a else "ninguna aguanta las dos configuraciones"))
    Z = {}                                                                             # el péndulo de 39.1 (xi), para juntar las 20 semillas: cada una pareada dentro de su máquina
    for l in csv.DictReader(open("results/malconf.csv")):
        if l["robot"] == "idp" and int(l["semilla"]) in SEM: Z.setdefault((l["condicion"], l["brazo"]), {})[int(l["semilla"])] = float(l["examen"]) / S
    j = lambda c, b: ic_t([Q[c, EST][s] - Q[c, b][s] for Q in (Z, Y) for s in sorted(Q[c, b])], 97.5); print("3. Repetición de 39.1 (IC 97.5 %; sin borrar, rala) y las 20 semillas de las dos máquinas juntas")      # noqa: E731
    for b in ("uni", "ap"): print(f"   menos {N[b]:24s}" + "   ".join(di(dif(c, b, 97.5)) for c in CON) + "   |  las 20: " + "   ".join(di(j(c, b)) for c in CON))


ELEGIDA = lambda: {"mantiene": "mantiene"}.get(next((l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"), ""), "estado")   # noqa: E731
DECIDIDA = lambda: sys.argv[1:2] == ["inventado"] or sum(1 for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#") == 2      # el piloto ya eligió: están la versión y su gemela sin estado
CUAL = lambda: sys.argv[2] if len(sys.argv) > 2 else ELEGIDA()                                                                                                 # noqa: E731
if __name__ != "__main__": pass                                              # lo usa también fig_hunde.py
elif sys.argv[1:2] == ["inventado"]:
    v = float((sys.argv + ["0.25"])[2]); S = sano()[0]; print("DATOS INVENTADOS")
    leer([dict(robot=r, condicion=c, brazo=b, semilla=s, examen=max(.3, S[r] * (.6 + (v if b == "estado" else 0) + rng.normal(0, .28))), **{k: 1 for k in ("n375", "c375", "n1875", "c1875", "n3749", "c3749")}) for r in ROB for c in CON for b in BR for s in SEM])
elif sys.argv[1:2] == ["leer"]: F = junta(); [leer(F, e) for e in ([CUAL()] if len(sys.argv) > 2 or DECIDIDA() else ["mantiene", "estado"])]
elif sys.argv[1:3] == ["otros", "inventado"]:
    P = {"uni": (.6, .07), "ap": (.2, .3), "mw": (.35, .2), "pm": (.4, .25), "frrmab": (.35, .25), "individuo": (.62, .8), "sharpneat": (.6, .1), "talla10": (.7, .5), "talla100": (.75, .6), "mantiene": (.93, .78)}; print("DATOS INVENTADOS")
    otros([dict(condicion=c, brazo=b, semilla=s, examen=36.4 * max(.01, p[i] + rng.normal(0, .25)), n3749=1, c3749=1) for b, p in P.items() for i, c in enumerate(CON) for s in range(1541, 1551)])
elif sys.argv[1:2] == ["otros"]:
    ya = sum(1 for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#") == 2; otros([l for f in sorted(glob.glob("results/malotros_*.csv")) for l in csv.DictReader(open(f))], ELEGIDA() if ya else "mantiene", ya)
elif sys.argv[1:2] == ["hunde"]: F = junta(); [hunde(F, e) for e in ([CUAL()] if len(sys.argv) > 2 or DECIDIDA() else ["mantiene", "estado"])]
else: sys.exit(__doc__)
