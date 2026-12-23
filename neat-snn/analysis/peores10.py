#!/usr/bin/env python3
"""Comparación en las 10 peores mezclas al azar (docs/metodologia-aos.md, sección 35).

Desde cada mezcla mala: seguir con ella (cota inferior), repartir parejo (la uniforme, rival principal), AOS sin estado (AP) y AOS con estado (crítico).
  python3 analysis/peores10.py prueba <hopper|walker|idp> [--mascara]     etapa 1 y líneas del gráfico: data/ciclo/P10_<robot>.txt y P10ref_<robot>.txt
  python3 analysis/peores10.py prueba <robot> --sin-ap                    lo mismo sin el AOS sin estado, para partir antes de leer H5 (que decide su versión)
  python3 analysis/peores10.py prueba <robot> --solo-ap [--mascara]       el AOS sin estado que faltaba, mismas semillas: data/ciclo/P10ap_<robot>.txt
  python3 analysis/peores10.py prueba <robot> --etapa2 [ap] [critico] [critico_uni]     etapa 2, sólo los que la etapa 1 no decidió: data/ciclo/P10mas_<robot>.txt
  python3 analysis/peores10.py prueba <robot> --barato [--etapa2]         el AOS con estado entrenado con el gasto de Optuna (azar100_barato.py entrenar): data/ciclo/P10bar_<robot>.txt
  python3 analysis/peores10.py prueba <robot> --simple [--etapa2]         el AOS con estado simple (sección 36; cuál es lo dice data/politica/elegida.txt): data/ciclo/P10sim_<robot>.txt, con las semillas de cada mezcla
  python3 analysis/peores10.py prueba <robot> --simple2 [--etapa2]        su segunda versión, «mantiene» (cuaderno, 23 dic 2026, 05:16), mismas semillas: data/ciclo/P10sim2_<robot>.txt
  python3 analysis/peores10.py prueba <robot> --simple-uniforme           lo mismo partiendo de la uniforme, con su gemela, en las semillas de las líneas: data/ciclo/P10simuni_<robot>.txt
  python3 analysis/peores10.py exportar                                   en el cluster: results/peores10_<máquina>.csv (sólo biblioteca estándar)
  python3 analysis/peores10.py leer [csv ...]                             tabla, decisión según la regla y gráfico results/figs_azar100/peores10.png
  python3 analysis/peores10.py simular                                    cuánto acierta la regla, remuestreando corridas ya hechas (sólo en el notebook)

Entre las líneas del gráfico va «estandar»: NEAT con las tasas con que partió la tesis (60 % a los pesos), la línea base de quien no afina nada.

En Hopper va además «critico_uni»: el AOS con estado partiendo de la uniforme (data/ciclo/P10uni_hopper.txt), con las semillas de la uniforme de esta misma
comparación. Ahí la unidad es la corrida, porque todas parten de la misma mezcla.

La unidad es la mezcla (10 por robot), con semillas propias: se promedian las semillas de cada mezcla y se prueba el promedio de los 10
logaritmos de la razón (t de Student). Así el intervalo incluye el azar de las corridas, el de la uniforme y el de haber elegido esas mezclas.
"""
import csv, glob, math, os, re, socket, sys

ENV = {"idp": ("mjidp", "Doble péndulo", 187, "s"), "hopper": ("mjhopper_h0", "Hopper", 125, "m"), "walker": ("mjwalker_h0", "Walker2d", 125, "m")}
AP = "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3"
BR = [("fija", "seguir con la mezcla mala"), ("uniforme", "uniforme"), ("ap", "AOS sin estado"), ("critico", "AOS con estado")]
COSTO = {"idp": 602, "hopper": 556, "walker": 531}                     # corridas previas con que se entrenó el AOS con estado; Optuna usó 45
T95 = {5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}; T99 = {5: 4.032, 6: 3.707, 7: 3.499, 8: 3.355, 9: 3.250}
EST = "0.50,0.10,0.12,0.05,0.03,0.04,0.05,0.05,0.03,0.02,0.01"           # tasas estándar de la tesis (ref_defecto de scripts_mullo_f1p20.sh)
E1, SEM0 = 5, 1000                                                      # mezcla k (0 = la peor del filtro): semillas 1001+15k a 1015+15k; etapa 1, las 5 primeras


def simple(r, uniforme, final, version=1):
    """Brazos de la sección 36: el AOS con estado simple elegido en data/politica/elegida.txt y, desde la uniforme, también su gemela sin estado. Decide en cada sonda, por eso va con te 75.
    version 2: «mantiene» (cuaderno, 23 dic 2026, 05:16), sólo desde las 10 peores, con las mismas semillas."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import tabla_politica as tp
    if version == 2:
        M = open(f"data/rates/azar100_{r}_peores10.txt").read().split(); assert len(M) == 10; nom, sem = ("P10sim2mas", "6-15") if final else ("P10sim2", "1-5")
        with open(f"data/ciclo/{nom}_{r}.txt", "w") as f:
            f.write(f"# Segunda versión del AOS con estado simple («mantiene») desde las 10 peores mezclas, en {ENV[r][1]} (sección 35; cuaderno, 23 dic 2026, 05:16)\n# robots: {r}\n# gens: 7500\n# te: 75\n# reeval: 10\n# binario: build/neat_snn_R6\n# semillas: {sem}\n"
                    + "".join(f"{m}__mantiene | {{s+{SEM0 + 15 * k}}} {tp.MANTIENE(m)}\n" for k, m in enumerate(M)))
        print(f"data/ciclo/{nom}_{r}.txt: 10 brazos, semillas {sem}"); return
    cab = f"# robots: {r}\n# gens: 7500\n# te: 75\n# reeval: 10\n" + tp.binario()
    if uniforme:
        nom, sem = "P10simuni", "851-890"; nota = "AOS con estado simple y su gemela sin estado, partiendo de la uniforme"
        L = [("uni_simple", tp.simple("uniforme")), ("uni_gemela", tp.gemela("uniforme"))]
    else:
        M = open(f"data/rates/azar100_{r}_peores10.txt").read().split(); assert len(M) == 10; nom, sem = ("P10simmas", "6-15") if final else ("P10sim", "1-5"); nota = "AOS con estado simple desde las 10 peores mezclas"
        L = [(f"{m}__simple", f"{{s+{SEM0 + 15 * k}}} {tp.simple(m)}") for k, m in enumerate(M)]
    with open(f"data/ciclo/{nom}_{r}.txt", "w") as f: f.write(f"# {nota}, en {ENV[r][1]} (sección 36)\n{cab}# semillas: {sem}\n" + "".join(f"{a} | {b}\n" for a, b in L))
    print(f"data/ciclo/{nom}_{r}.txt: {len(L)} brazos, semillas {sem}")


def prueba(r, etapa2, mascara, barato=False, final=False, ap="con"):
    M = open(f"data/rates/azar100_{r}_peores10.txt").read().split(); assert len(M) == 10
    op = {"fija": "--selector static --probs @{m}", "uniforme": "--selector static --probs @uniforme", "ap": AP + " --probs @{m}" + (" --op-mask" if mascara else ""),
          "critico": f"--selector static --probs @{{m}} --critic data/critic/{r}_c2_s4.txt"}
    cab = f"# robots: {r}\n# gens: 7500\n# te: 375\n# reeval: 10\n"

    def escribe(nom, nota, sem, filas):
        with open(f"data/ciclo/{nom}_{r}.txt", "w") as f: f.write(f"# {nota} (sección 35)\n{cab}# semillas: {sem}\n" + "".join(f"{a} | {b}\n" for a, b in filas))
        print(f"data/ciclo/{nom}_{r}.txt: {len(filas)} brazos, semillas {sem}")

    if barato:                                                             # mismas semillas y máquina que los otros brazos de cada mezcla
        f = f"data/critic/{r}_b90.txt"
        if not os.path.exists(f): raise SystemExit(f"falta {f}: ~/neat-venv/bin/python analysis/azar100_barato.py entrenar {r}")
        escribe("P10barmas" if final else "P10bar", f"AOS con estado entrenado con el gasto de Optuna, desde las 10 peores mezclas en {ENV[r][1]}", "6-15" if final else "1-5", [(f"{m}__barato", f"{{s+{SEM0 + 15 * k}}} --selector static --probs @{m} --critic {f}") for k, m in enumerate(M)]); return
    uni = [("critico_uni", f"{{s+{SEM0 + 15 * k}}} {op['critico'].format(m='uniforme')}") for k in range(10)]      # mismas semillas que la uniforme de la comparación
    if etapa2 and "critico_uni" in etapa2: etapa2.remove("critico_uni"); mas = uni
    else: mas = []
    br = ["uniforme"] + etapa2 if etapa2 or mas else ["ap"] if ap == "solo" else [b for b, _ in BR if ap == "con" or b != "ap"]
    filas = [(f"{m}__{b}", f"{{s+{SEM0 + 15 * k}}} {op[b].format(m=m)}") for k, m in enumerate(M) for b in br]
    if etapa2 or mas: escribe("P10mas", f"Las 10 peores mezclas en {ENV[r][1]}, etapa 2: 10 semillas más por mezcla", "6-15", filas + mas); return
    if ap == "solo": escribe("P10ap", f"Las 10 peores mezclas en {ENV[r][1]}, etapa 1: el AOS sin estado, con las mismas semillas que los otros brazos", "1-5", filas); return
    escribe("P10", f"Las 10 peores mezclas en {ENV[r][1]}, etapa 1: 5 semillas propias por mezcla" + (" (el AOS sin estado va aparte, en P10ap)" if ap == "sin" else ""), "1-5", filas)
    if r == "hopper": escribe("P10uni", "AOS con estado partiendo de la uniforme, en Hopper, etapa 1: las semillas de la uniforme de la comparación", "1-5", uni)
    if r == "hopper": lin = [("mejor", next(",".join(l.replace(",", " ").split()[1:12]) for l in open("data/rates/ramas_hopper.txt") if l.startswith("sube_del_node"))), ("optuna", "@optuna")]
    elif r == "walker": lin = [("mejor", open("data/rates/aleatoria_5.txt").read().replace(" ", "").strip())]       # en Walker2d lo mejor que dio Optuna fue la uniforme
    else: lin = [("optuna", "@optuna")]                                                                              # en el péndulo la mejor mezcla fija conocida es la de Optuna
    escribe("P10ref", f"Líneas del gráfico en {ENV[r][1]}, vueltas a medir", "851-890", [(a, f"--selector static --probs {b}") for a, b in lin + [("estandar", EST)]])


def exportar():
    F = []
    for d in sorted(glob.glob("runs_cluster/AR_P10*/*/*/s*")):
        m = re.match(r"runs_cluster/AR_P10\w*_(hopper|walker|idp)/[^/]+/([^/]+)/s(\d+)$", d)      # AR_<prueba>_<robot>, y la prueba ya termina en el robot
        if not m or not all(os.path.exists(f"{d}/{x}") for x in ("generalization.txt", "best_genome.txt")): continue
        k = ENV[m[1]][2]; mez, b = m[2].split("__") if "__" in m[2] else ("", m[2]); lee = lambda f: float(re.search(r"test_mean=(\S+)", open(f"{d}/{f}").read())[1]) / k  # noqa: E731
        t = [l.split(",") for l in open(f"{d}/test.csv").read().split()]; c = t[0].index("probe_gen_best"); g = [l.split(",") for l in open(f"{d}/gen.csv").read().split()]
        if int(t[-1][0]) != 7500: raise SystemExit(f"{d}: terminó en g{t[-1][0]}, no en g7500")
        t375 = [x for x in t[1:] if int(x[0]) % 375 == 0]      # las mismas generaciones en todos los brazos (el de árboles se mide más seguido; corregido el 23 dic 2026)
        F.append((m[1], mez, b, int(m[3]), lee("generalization.txt"), lee("generalization_reeval.txt") if os.path.exists(f"{d}/generalization_reeval.txt") else "",
                  sum(float(x[c]) for x in t375) / len(t375) / k, g[-1][g[0].index("best_neurons")], g[-1][g[0].index("best_conns")]))
    s = f"results/peores10_{socket.gethostname().split('.')[0]}.csv"
    with open(s, "w") as f:
        w = csv.writer(f); w.writerow("robot mezcla brazo semilla examen reeval curva neuronas conexiones".split()); w.writerows([[f"{x:.4f}" if isinstance(x, float) else x for x in l] for l in F])
    print(f"{len(F)} corridas en {s}")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] in ("prueba", "exportar"):
    if sys.argv[1] == "exportar": exportar()
    else:
        a = sys.argv[3:]; e2 = [x for x in a if x in ("ap", "critico", "critico_uni")]
        if "--simple2" in a: simple(sys.argv[2], False, "--etapa2" in a, 2); sys.exit(0)
        if "--simple" in a or "--simple-uniforme" in a: simple(sys.argv[2], "--simple-uniforme" in a, "--etapa2" in a); sys.exit(0)
        if "--etapa2" in a and not e2 and "--barato" not in a: raise SystemExit("etapa 2: decir qué métodos quedaron sin decidir (ap, critico, critico_uni)")
        prueba(sys.argv[2], e2 if "--etapa2" in a else [], "--mascara" in a, "--barato" in a, "--etapa2" in a, "sin" if "--sin-ap" in a else "solo" if "--solo-ap" in a else "con")
    sys.exit(0)

import numpy as np


def carga(csvs, medida="examen"):
    """D[robot][brazo][mezcla] = {semilla: valor}; las líneas del gráfico van con mezcla ''."""
    D = {}
    for f in csvs:
        for l in csv.DictReader(open(f)):
            if l[medida] == "": continue
            v = D.setdefault(l["robot"], {}).setdefault(l["brazo"], {}).setdefault(l["mezcla"], {}); s = int(l["semilla"])
            if s in v and abs(v[s] - float(l[medida])) > 1e-6: raise SystemExit(f"{f}: corrida repetida con otro valor: {l}")
            v[s] = float(l[medida])
    return D


med = lambda X: float(np.mean([np.mean(list(v.values())) for v in X.values()]))                                                        # noqa: E731  promedio de los promedios por mezcla


def t_log(A, B):
    """Razón A / B con la mezcla como unidad: (razón, IC 95 %, IC 99 %, mezclas en que A va arriba, mezclas)."""
    M = sorted(set(A) & set(B)); d = np.array([math.log(np.mean(list(A[m].values())) / np.mean(list(B[m].values()))) for m in M]); n = len(d)
    if n < 6: return None
    s = d.std(ddof=1) / math.sqrt(n); g = min(n - 1, 9); e = lambda k: (math.exp(d.mean() - k * s), math.exp(d.mean() + k * s))               # noqa: E731
    return math.exp(d.mean()), e(T95[g]), e(T99[g]), int((d > 0).sum()), n


def contra_linea(A, ref, rng, B=5000, ic=95):
    """Promedio de las 10 mezclas contra una línea de otras semillas: remuestrea mezclas, semillas dentro de cada una y corridas de la línea."""
    X = [np.array(list(v.values())) for v in A.values()]; y = np.array(list(ref.values()))
    q = [np.mean([X[i][rng.integers(0, len(X[i]), len(X[i]))].mean() for i in rng.integers(0, len(X), len(X))]) / y[rng.integers(0, len(y), len(y))].mean() for _ in range(B)]
    return np.mean([x.mean() for x in X]) / y.mean(), *np.percentile(q, [50 - ic / 2, 50 + ic / 2])


def decide(q, final):
    """Regla de la sección 35 para un método contra la uniforme."""
    r, a, b, _, _ = q
    if b[0] > 1 or (final and a[0] > 1): return "supera"
    if a[1] < 1: return "queda debajo"
    if a[1] < 1.10: return "no supera"
    return "no concluye" if final else "sin decidir"


def desde_uniforme(A, U, rng, B=20000):
    """AOS con estado partiendo de la uniforme contra la uniforme, mismas semillas; la unidad es la corrida. Regla de la sección 35, «Quinto brazo»."""
    s = sorted(set(A) & {k for v in U.values() for k in v}); a = np.array([A[k] for k in s]); w = {k: x for v in U.values() for k, x in v.items()}; u = np.array([w[k] for k in s]); n = len(s)
    if n not in (50, 150): return f"corridas incompletas ({n} pares): no se decide"
    q = a[rng.integers(0, n, (B, n))].mean(1) / u[rng.integers(0, n, (B, n))].mean(1); r = a.mean() / u.mean(); l, h = np.percentile(q, [2.5, 97.5]); L, H = np.percentile(q, [0.625, 99.375])
    if n == 50: v = "SE CIERRA en la etapa 1 (la regla pide 1.03 o más)" if r < 1.03 else "PASA A LA ETAPA 2"
    else: v = "SUPERA a la uniforme en 10 % o más; falta repetirlo con su mezcla promedio fija al lado" if r >= 1.10 and L > 1 else f"CERRADO: rinde a lo más {100 * (h - 1):.0f} % más" if h < 1.10 else "NO CONCLUYE"
    return f"{a.mean():.1f} contra {u.mean():.1f}, ×{r:.2f} [{l:.2f}, {h:.2f}], 98.75 % [{L:.2f}, {H:.2f}], {n} semillas  → {v}"


def frase(met, rob, d, q, F, U, X, un):
    r, a = q[0], q[1]; pc = lambda x: f"{100 * (x - 1):.0f} %"                                                                         # noqa: E731
    base = f"{rob}, desde las 10 peores de 100 mezclas: con el {met} se pasa de {F:.1f} a {X:.1f} {un}; repartir parejo da {U:.1f}."
    return base + {"supera": f" Protege mejor que repartir parejo: {pc(r)} más [{pc(a[0])}, {pc(a[1])}].", "queda debajo": f" Protege menos que repartir parejo: {pc(r)} [{pc(a[0])}, {pc(a[1])}].",
                   "no supera": f" No protege mejor que repartir parejo: a lo más {pc(a[1])}.", "no concluye": f" No se puede decir si protege mejor que repartir parejo: entre {pc(a[0])} y {pc(a[1])}.",
                   "sin decidir": f" Falta la etapa 2: entre {pc(a[0])} y {pc(a[1])}."}[d]


def brazos(D):
    """Los brazos que hay. Con el AOS con estado simple (sección 36) los AOS son tres: cambia el nombre del de árboles y el intervalo que decide contra NEAT estándar pasa de 97.5 a 98.3 %. Con su segunda versión son cuatro: 98.75 %."""
    if not any("simple" in x for x in D.values()): return BR, 97.5
    if any("mantiene" in x for x in D.values()): return BR[:3] + [("critico", "AOS con estado (árboles)"), ("simple", "AOS con estado simple, primera versión"), ("mantiene", "AOS con estado simple")], 98.75
    return BR[:3] + [("critico", "AOS con estado (árboles)"), ("simple", "AOS con estado simple")], 100 - 5 / 3


def leer(csvs, fig=os.environ.get("SALIDA", "results/figs_azar100/peores10.png")):
    D, R, C = carga(csvs), carga(csvs, "reeval"), carga(csvs, "curva"); rng = np.random.default_rng(1); peor = {}; BR, icn = brazos(D)
    for r, (_, nom, _, un) in ENV.items():
        X = D.get(r, {})
        if not {"fija", "uniforme"} <= set(X): print(f"\n{nom}: sin corridas"); continue
        orden = sorted(X["fija"], key=lambda m: np.mean(list(X["fija"][m].values()))); print(f"\n===== {nom} ({'segundos' if un == 's' else 'metros'})")
        print("  mezcla    " + "".join(f"{b:>15s}" for b, _ in BR))
        for m in orden: print(f"  {m:10s}" + "".join(f"{np.mean(list(v.values())):9.1f} (n{len(v):2d})" if (v := X.get(b, {}).get(m)) else f"{'—':>15s}" for b, _ in BR))
        for t, Y in (("promedio", D[r]), ("  campeón elegido con 30 episodios", R.get(r, {})), ("  promedio de toda la corrida", C.get(r, {}))):
            print(f"  {t}: " + ", ".join(f"{b} {med(Y[b]):.1f}" for b, _ in BR if b in Y))
        for b in ("optuna", "mejor", "estandar"):
            if b in X: y = np.array(list(X[b][""].values())); q = np.percentile(y[rng.integers(0, len(y), (5000, len(y)))].mean(1), [2.5, 97.5]); print(f"  {dict(optuna='mezcla de Optuna', mejor='mejor mezcla fija conocida', estandar='NEAT con las tasas estándar')[b]}: {y.mean():.1f} [{q[0]:.1f}, {q[1]:.1f}] (n {len(y)})")
        F, U = med(X["fija"]), med(X["uniforme"]); gate = F / U; print(f"  puerta: mezcla mala / uniforme ×{gate:.2f}" + ("" if gate <= 0.8 else "  → no hay rescate que mostrar en este robot (la regla pide 0.80 o menos)"))
        for a, b in (("critico", "ap"), ("simple", "ap"), ("simple", "critico"), ("mantiene", "ap"), ("mantiene", "critico"), ("mantiene", "simple"), ("uniforme", "fija"), ("ap", "fija"), ("critico", "fija"), ("simple", "fija"), ("mantiene", "fija")):
            q = t_log(X[a], X[b]) if a in X and b in X else None
            if q: print(f"  {a + ' / ' + b:20s} ×{q[0]:.2f} [{q[1][0]:.2f}, {q[1][1]:.2f}]  arriba en {q[3]} de {q[4]} mezclas")
        for b, met in BR[2:]:
            if b not in X: continue
            ns = {len(v) for v in X[b].values()}; ns_u = {len(X["uniforme"][m]) for m in X[b]}
            if ns not in ({E1}, {15}) or min(ns_u) < max(ns): print(f"  {met}: corridas incompletas ({sorted(ns)} por mezcla): no se decide"); continue
            fin = ns == {15}; ref = X["uniforme"] if fin else {m: dict(sorted(v.items())[:E1]) for m, v in X["uniforme"].items()}; q = t_log(X[b], ref); d = decide(q, fin)
            print(f"  {b + ' / uniforme':20s} ×{q[0]:.2f} [{q[1][0]:.2f}, {q[1][1]:.2f}], 99 % [{q[2][0]:.2f}, {q[2][1]:.2f}]  arriba en {q[3]} de {q[4]}  → {d.upper()} (etapa {2 if fin else 1})\n    {frase(met, nom, d, q, F, U, med(X[b]), un)}")
        if "critico_uni" in X: print(f"  AOS con estado partiendo de la uniforme / uniforme: {desde_uniforme(X['critico_uni'][''], X['uniforme'], rng)}")
        if "barato" in X:                                                                                    # regla del cuaderno, 22 dic 2026, 22:30
            q = t_log(X["barato"], X["critico"]) if "critico" in X else None; print(f"  AOS con estado barato (90 medias corridas previas, lo que gasta Optuna): {med(X['barato']):.1f} {un}")
            if q: print(f"  barato / AOS con estado de siempre: ×{q[0]:.2f} [{q[1][0]:.2f}, {q[1][1]:.2f}]  → " + ("LE BASTA el gasto de Optuna" if q[1][0] >= 0.9 else "NECESITA más corridas previas" if q[1][1] < 1 else "NO CONCLUYE"))
            q = t_log(X["barato"], X["uniforme"]); print(f"  barato / uniforme: ×{q[0]:.2f} [{q[1][0]:.2f}, {q[1][1]:.2f}]")
            if "optuna" in X: q = contra_linea(X["barato"], X["optuna"][""], rng); print(f"  barato / Optuna, con el mismo gasto: ×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]")
        for b in ("ap", "critico", "simple", "mantiene"):
            for l, t in (("optuna", "Optuna"), ("mejor", "la mejor mezcla fija conocida")):
                if b in X and l in X: q = contra_linea(X[b], X[l][""], rng); print(f"  {dict(BR)[b]} / {t}: ×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]" + ("  → usó más corridas previas que Optuna y no la supera: es otra forma de afinar, más cara" if (b, l) == ("critico", "optuna") and q[1] <= 1 else ""))
        for b, met in BR[2:]:                                                                                # contra NEAT estándar: intervalo de 97.5 % con dos métodos, 98.3 % con tres
            if b in X and "estandar" in X:
                q = contra_linea(X[b], X["estandar"][""], rng, 20000, icn); z = f"{100 * abs(q[0] - 1):.0f} %"; w = f"[{100 * (q[1] - 1):.0f}, {100 * (q[2] - 1):.0f}]"
                print(f"  {met} / NEAT estándar: ×{q[0]:.2f}, {icn:.1f} % [{q[1]:.2f}, {q[2]:.2f}]  → " + (f"SUPERA: aun partiendo de las 10 peores mezclas, rinde {z} más que NEAT con las tasas estándar {w}" if q[1] > 1 else
                      f"QUEDA DEBAJO: desde las 10 peores mezclas rinde {z} menos que NEAT con las tasas estándar {w}" if q[2] < 1 else f"NO CONCLUYE: entre {100 * (q[1] - 1):.0f} y {100 * (q[2] - 1):.0f} %"))
        ref = X.get("optuna", {}).get("") if r != "walker" else {(m, s): v for m, w in X["uniforme"].items() for s, v in w.items()}
        if ref: peor[r] = {b: (np.array([np.mean(list(v.values())) for v in X[b].values()]), np.array(list(ref.values()))) for b, _ in BR if b in X}
        if ref and "estandar" in X: peor[r]["estandar"] = np.array(list(X["estandar"][""].values())), np.array(list(ref.values()))
    if len(peor) == len(ENV):
        print("\n===== El peor de los tres robots, como fracción de la mezcla afinada con Optuna (en Walker2d Optuna eligió la uniforme)")
        for b, t in BR + [("estandar", "NEAT con las tasas estándar")]:
            if any(b not in p for p in peor.values()): continue
            z = np.array([[x[rng.integers(0, len(x), len(x))].mean() / y[rng.integers(0, len(y), len(y))].mean() for x, y in (p[b] for p in peor.values())] for _ in range(5000)]); e = {r: p[b][0].mean() / p[b][1].mean() for r, p in peor.items()}; k = min(e, key=e.get)
            q = np.percentile(z.min(1), [2.5, 97.5]); print(f"  {t:28s} {e[k]:.2f} [{q[0]:.2f}, {q[1]:.2f}] en {ENV[k][1]}   ({', '.join(f'{ENV[r][1]} {v:.2f}' for r, v in e.items())})")
    print("\ncorridas previas por robot: uniforme 0; AOS sin estado 0 (el método se eligió entre 37 variantes); Optuna 45; " + ("AOS con estado simple 0 (la regla se escribió mirando corridas viejas de estos robots); " if len(BR) > 4 else "") + BR[3][1] + " " + ", ".join(f"{COSTO[r]} ({ENV[r][1]})" for r in ENV))
    grafico(D, fig)


def grafico(D, fig, aviso=""):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    INK, TXT, BG, LIG, ORA, VER = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8", "#D9661F", "#2A7F8E"; C = {"fija": LIG, "ap": ORA, "critico": INK}; N, _ = brazos(D); V = [b for b, _ in N if b != "uniforme"]
    if len(V) > 3: C.update(critico="#6F7E9E", simple=INK)
    if len(V) > 4: C.update(simple="#8FB8A8", mantiene=INK)
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
    R = [r for r in ENV if {"fija", "uniforme"} <= set(D.get(r, {}))]
    if not R: return
    f, axs = plt.subplots(1, len(R), figsize=(6.4 * len(R), 5.6), squeeze=False); rng = np.random.default_rng(1); bt = lambda v: np.percentile(v[rng.integers(0, len(v), (4000, len(v)))].mean(1), [2.5, 97.5])   # noqa: E731
    for ax, r in zip(axs[0], R):
        X = D[r]; orden = sorted(X["fija"], key=lambda m: np.mean(list(X["fija"][m].values()))); un = ENV[r][3]; u = med(X["uniforme"]); sup = "mejor" if "mejor" in X else "optuna"; t = []
        if sup in X:
            y = np.array(list(X[sup][""].values())); ax.axhline(y.mean(), color=INK, lw=1.6, zorder=1); ax.axhspan(*bt(y), color=INK, alpha=0.08, lw=0); t.append(f"cota superior {y.mean():.1f} {un}")
        ax.axhline(u, color=TXT, lw=1.3, ls=(0, (2, 3)), zorder=1); t.append(f"uniforme {u:.1f} {un}")
        if "estandar" in X: z = np.mean(list(X["estandar"][""].values())); ax.axhline(z, color=VER, lw=1.4, ls=(0, (6, 3)), zorder=1); t.append(f"NEAT estándar {z:.1f} {un}")
        for i, m in enumerate(orden + [None]):
            x = i + (1.3 if m is None else 0)
            for k, b in enumerate(V):
                if b not in X or (m is not None and m not in X[b]): continue
                v = np.array([np.mean(list(z.values())) for z in X[b].values()] if m is None else list(X[b][m].values())); p = x + (k - (len(V) - 1) / 2) * ((0.24, 0.95) if len(V) < 4 else (0.19, 0.72) if len(V) < 5 else (0.16, 0.58))[m is None]; q = bt(v)
                ax.plot([p, p], q, color=C[b], lw=1.6 if m else 2.6, zorder=2, alpha=0.75 if m else 1); ax.plot(p, v.mean(), "o", ms=6.5 if m else 11, color=C[b], mec=BG, mew=1.2, zorder=3)
                if m is None: ax.annotate(f"{v.mean():.1f}", (p, q[0]), xytext=(0, -15), textcoords="offset points", ha="center", fontsize=11.5, color=INK, bbox=dict(fc=BG, ec="none", pad=1.2))
        n = len(orden); tope, paso = {"idp": (50, 10), "hopper": (20, 5), "walker": (20, 5)}[r]
        ax.axvline(n - 0.1, color=TXT, alpha=0.25, lw=1); ax.set_xticks(list(range(n)) + [n + 1.3]); ax.set_xticklabels([str(i + 1) for i in range(n)] + ["promedio\nde las 10"], fontsize=11.5); ax.set_ylim(0, tope); ax.set_yticks(range(0, tope + 1, paso))
        ax.set_xlabel("las 10 peores mezclas al azar, de peor a mejor", fontsize=12); ax.set_xlim(-0.6, n + 2.8); ax.tick_params(length=0); ax.yaxis.grid(True, color=TXT, alpha=0.12, lw=0.8); ax.set_axisbelow(True)
        ax.set_ylabel("segundos de pie (tope 50)" if un == "s" else "distancia en 8 s (m)", fontsize=12.5); ax.set_title(ENV[r][1], fontsize=16, color=INK, fontweight="bold", loc="left", pad=25); ax.text(0, 1.02, "   ·   ".join(t), transform=ax.transAxes, ha="left", va="bottom", fontsize=11.5)
    L = plt.Line2D; h = [L([], [], marker="o", ls="", ms=9, color=C[b]) for b in V] + [L([], [], color=INK, lw=1.6), L([], [], color=TXT, lw=1.3, ls=(0, (2, 3)))] + ([L([], [], color=VER, lw=1.4, ls=(0, (6, 3)))] if any("estandar" in D[r] for r in R) else [])
    f.legend(h, ["mezcla mala fija (cota inferior)", *[t for b, t in N[2:]], "mejor mezcla fija conocida (cota superior)", "uniforme", "NEAT con las tasas estándar"][:len(h)], loc="upper center", ncol=3 if len(R) == 1 else len(h), frameon=False, fontsize=11.5, bbox_to_anchor=(0.5, 1.0), columnspacing=1.5, handlelength=1.4)
    if aviso: f.text(0.5, 0.5, aviso, ha="center", va="center", fontsize=40, color="#C0392B", alpha=0.25, rotation=18)
    f.tight_layout(rect=(0, 0, 1, 0.93), w_pad=2.5); os.makedirs(os.path.dirname(os.path.abspath(fig)), exist_ok=True); f.savefig(fig, dpi=160); print(fig)


def reales(idx=os.path.expanduser("~/Escritorio/aoSNN/datos_tesis/indice.csv")):
    """Corridas enteras ya hechas, por robot y brazo, para remuestrear: la forma de su distribución, no sus niveles."""
    T = [l for l in csv.DictReader(open(idx)) if l["generaciones"] == "7500" and l["examen"]]; P = {}
    for r in ENV:
        g = lambda *k: [np.array([float(l["examen"]) for l in T if (l["carpeta"], l["brazo"]) in c]) for c in k]                      # noqa: E731
        P[r] = {"fija": g(*[{(f"F2P20_{r}", f"fija_a{m}"), (f"C3P20_{r}", f"alea{m}__fija")} for m in (1, 3)]), "uniforme": g({(f"F1P20_{r}", "ref_uniforme"), (f"F1N_{r}", "uni__fija")}),
                "ap": g(*[{(f"F1N_{r}", f"a{m}__ap")} for m in (1, 2, 3, 4, 5)]), "critico": g(*[{(f"F2P20_{r}", f"{v}_a{m}") for v in ("crit", "crit4")} for m in (1, 3, 5)])}
    return P


def inventa(P, r, rng, razon, het, n):
    """Una comparación inventada en el robot r: cada corrida sale de las reales de ese brazo, llevada al nivel pedido. razon = nivel verdadero contra la uniforme; het = desvío del efecto entre mezclas."""
    u = P[r]["uniforme"][0].mean(); X = {}
    for b in razon:
        X[b] = {}
        for k in range(10):
            p = P[r][b][rng.integers(0, len(P[r][b]))]; mu = u * razon[b] * (math.exp(rng.normal(0, het) - het * het / 2) if b != "uniforme" else 1); X[b][f"m{k:03d}"] = dict(enumerate(np.maximum(0.2, rng.choice(p, n) / p.mean() * mu)))
    return X


def simular(N=2000):
    P = reales(); rng = np.random.default_rng(3); print("corridas reales por robot y brazo:", {r: {b: [len(x) for x in v] for b, v in p.items()} for r, p in P.items()})
    for r in ENV:
        print(f"\n{ENV[r][1]}: qué dice la regla según la ventaja verdadera sobre la uniforme (en % de {N} ensayos; het 0.10 entre mezclas)")
        for v in (0.8, 0.9, 1.0, 1.05, 1.1, 1.2, 1.3):
            for b in ("ap", "critico"):
                c = {}; seg = 0
                for _ in range(N):
                    X = inventa(P, r, rng, {"uniforme": 1.0, b: v}, 0.10, 15); Y = {k: {m: {s: w[s] for s in range(E1)} for m, w in z.items()} for k, z in X.items()}; d = decide(t_log(Y[b], Y["uniforme"]), False)
                    if d == "sin decidir": seg += 1; d = decide(t_log(X[b], X["uniforme"]), True)
                    c[d] = c.get(d, 0) + 1
                print(f"  {b:8s} ×{v:.2f}: " + ", ".join(f"{k} {100 * c.get(k, 0) / N:.0f}" for k in ("supera", "no supera", "queda debajo", "no concluye")) + f"; pasa a la etapa 2 en {100 * seg / N:.0f}")
    niv = {"idp": dict(fija=.5, uniforme=1, ap=2.3, critico=2.4), "hopper": dict(fija=.6, uniforme=1, ap=.97, critico=1.06), "walker": dict(fija=.6, uniforme=1, ap=.77, critico=.98)}; f = os.environ.get("ENSAYO", "/tmp/peores10_ensayo"); F = []
    for r in ENV:
        X = inventa(P, r, rng, niv[r], 0.10, E1); F += [(r, m, b, s + 1, x, x, x, 20, 50) for b, w in X.items() for m, z in w.items() for s, x in z.items()]; u = P[r]["uniforme"][0].mean()
        F += [(r, "", b, 851 + s, x, x, x, 20, 50) for b, k in ({"hopper": [("mejor", 1.12), ("optuna", 1.05), ("estandar", 0.8)], "walker": [("mejor", 1.05), ("estandar", 0.7)], "idp": [("optuna", 2.5), ("estandar", 1.7)]}[r]) for s, x in enumerate(rng.choice(P[r]["critico"][0], 40) / P[r]["critico"][0].mean() * u * k)]
    with open(f + ".csv", "w") as g: w = csv.writer(g); w.writerow("robot mezcla brazo semilla examen reeval curva neuronas conexiones".split()); w.writerows(F)
    print("\nENSAYO CON DATOS INVENTADOS"); leer([f + ".csv"], f + ".png")


if __name__ == "__main__":
    if sys.argv[1:2] == ["simular"]: simular(int(os.environ.get("N", 2000)))
    elif sys.argv[1:2] == ["leer"]: leer(sys.argv[2:] or sorted(glob.glob("results/peores10_*.csv")))
    else: print(__doc__)
