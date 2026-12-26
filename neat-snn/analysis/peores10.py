#!/usr/bin/env python3
"""Comparación en las 10 peores mezclas al azar (docs/metodologia-aos.md, sección 35).

Desde cada mezcla mala: seguir con ella (cota inferior), repartir parejo (la uniforme, rival principal), AOS sin estado (AP) y AOS con estado (crítico).
  python3 analysis/peores10.py prueba <hopper|walker|idp> [--mascara]     etapa 1 y líneas del gráfico: data/ciclo/P10_<robot>.txt y P10ref_<robot>.txt
  python3 analysis/peores10.py prueba <robot> --sin-ap                    lo mismo sin el AOS sin estado, para partir antes de leer H5 (que decide su versión)
  python3 analysis/peores10.py prueba <robot> --solo-ap [--mascara]       el AOS sin estado que faltaba, mismas semillas: data/ciclo/P10ap_<robot>.txt
  python3 analysis/peores10.py prueba <robot> --etapa2 [ap] [critico] [simple] [mantiene] [critico_uni]     etapa 2, sólo los que la etapa 1 no decidió, y siempre con la uniforme: data/ciclo/P10mas_<robot>.txt (y P10simmas o P10sim2mas, que llevan otro binario y otra sonda)
  python3 analysis/peores10.py prueba <robot> --barato [--etapa2]         el AOS con estado entrenado con el gasto de Optuna (azar100_barato.py entrenar): data/ciclo/P10bar_<robot>.txt
  python3 analysis/peores10.py prueba <robot> --simple                    el AOS con estado simple, primera versión («aprende», sección 36): data/ciclo/P10sim_<robot>.txt, con las semillas de cada mezcla
  python3 analysis/peores10.py prueba <robot> --simple2                   su segunda versión, «mantiene» (cuaderno, 23 dic 2026, 05:16), mismas semillas: data/ciclo/P10sim2_<robot>.txt
  python3 analysis/peores10.py prueba <robot> --simple-uniforme           lo mismo partiendo de la uniforme, con su gemela, en las semillas de las líneas: data/ciclo/P10simuni_<robot>.txt
  python3 analysis/peores10.py exportar                                   en el cluster: results/peores10_<máquina>.csv (sólo biblioteca estándar)
  python3 analysis/peores10.py leer [csv ...]                             tabla, decisión según la regla y gráfico results/figs_azar100/peores10.png
  python3 analysis/peores10.py simular                                    cuánto acierta la regla, remuestreando corridas ya hechas (sólo en el notebook)

Entre las líneas del gráfico va «estandar»: NEAT con las tasas con que partió la tesis (60 % a los pesos), la línea base de quien no afina nada.

En Hopper va además «critico_uni»: el AOS con estado partiendo de la uniforme (data/ciclo/P10uni_hopper.txt), con las semillas de la uniforme de esta misma
comparación. Ahí la unidad es la corrida, porque todas parten de la misma mezcla.

Corregido el 23 dic 2026 antes de que hubiera corridas de Hopper y Walker2d (sección 53): lo que se decide en la etapa 1 no se vuelve a decidir, faltando algo no se decide, y al final de cada robot se imprime la frase de la sección 51.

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
    """El AOS con estado simple desde las 10 peores: versión 1 («aprende») o 2 («mantiene», cuaderno, 23 dic 2026, 05:16), con las mismas semillas. Van las dos siempre, gane la que gane el piloto (sección 35, 05:24).
    Desde la uniforme (sección 36), el elegido en data/politica/elegida.txt y su gemela sin estado. Decide en cada sonda, por eso va con te 75."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import tabla_politica as tp
    if version == 2:
        M = open(f"data/rates/azar100_{r}_peores10.txt").read().split(); assert len(M) == 10; nom, sem = ("P10sim2mas", "6-15") if final else ("P10sim2", "1-5")
        with open(f"data/ciclo/{nom}_{r}.txt", "w") as f:
            f.write(f"# Segunda versión del AOS con estado simple («mantiene») desde las 10 peores mezclas, en {ENV[r][1]} (sección 35; cuaderno, 23 dic 2026, 05:16)\n# robots: {r}\n# gens: 7500\n# te: 75\n# reeval: 10\n# binario: build/neat_snn_R6\n# semillas: {sem}\n"
                    + "".join(f"{m}__mantiene | {{s+{SEM0 + 15 * k}}} {tp.MANTIENE(m)}\n" for k, m in enumerate(M)))
        print(f"data/ciclo/{nom}_{r}.txt: 10 brazos, semillas {sem}"); return
    cab = f"# robots: {r}\n# gens: 7500\n# te: 75\n# reeval: 10\n" + (tp.binario() if uniforme else "# binario: build/neat_snn_R3\n")
    if uniforme:
        nom, sem = "P10simuni", "851-890"; nota = "AOS con estado simple y su gemela sin estado, partiendo de la uniforme"
        L = [("uni_simple", tp.simple("uniforme")), ("uni_gemela", tp.gemela("uniforme"))]
    else:
        M = open(f"data/rates/azar100_{r}_peores10.txt").read().split(); assert len(M) == 10; nom, sem = ("P10simmas", "6-15") if final else ("P10sim", "1-5"); nota = "AOS con estado simple, primera versión, desde las 10 peores mezclas"
        L = [(f"{m}__simple", f"{{s+{SEM0 + 15 * k}}} {tp.APRENDE(m)}") for k, m in enumerate(M)]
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
    segunda = bool(etapa2); etapa2 = [x for x in etapa2 if x != "solo_uniforme"]                             # la etapa 2 lleva siempre 10 semillas más de la uniforme
    if "critico_uni" in etapa2: etapa2.remove("critico_uni"); mas = uni
    else: mas = []
    br = ["uniforme"] + etapa2 if segunda else ["ap"] if ap == "solo" else [b for b, _ in BR if ap == "con" or b != "ap"]
    filas = [(f"{m}__{b}", f"{{s+{SEM0 + 15 * k}}} {op[b].format(m=m)}") for k, m in enumerate(M) for b in br]
    if segunda: escribe("P10mas", f"Las 10 peores mezclas en {ENV[r][1]}, etapa 2: 10 semillas más por mezcla", "6-15", filas + mas); return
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
        if not m or not all(os.path.exists(f"{d}/{x}") for x in ("generalization.txt", "best_genome.txt")) or any("test_mean=" not in open(x).read() for x in glob.glob(f"{d}/generalization*.txt")): continue      # la que está en su examen o en su reelección todavía no cuenta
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
        a = sys.argv[3:]; e2 = [x for x in a if x in ("ap", "critico", "critico_uni", "simple", "mantiene")]; raro = [x for x in a if x not in e2 and x not in ("--mascara", "--sin-ap", "--solo-ap", "--etapa2", "--barato", "--simple", "--simple2", "--simple-uniforme")]
        if raro or (e2 and "--etapa2" not in a) or len(sys.argv) < 3 or sys.argv[2] not in ENV: raise SystemExit(f"no se entiende: {' '.join(raro or sys.argv[2:])}\n{__doc__}")
        if "--etapa2" in a and any(x.startswith("--simple") for x in a): raise SystemExit("etapa 2 del AOS con estado simple: --etapa2 simple o --etapa2 mantiene, que agregan también la uniforme")
        if "--simple2" in a: simple(sys.argv[2], False, False, 2); sys.exit(0)
        if "--simple" in a or "--simple-uniforme" in a: simple(sys.argv[2], "--simple-uniforme" in a, False); sys.exit(0)
        if "--etapa2" in a and not e2 and "--barato" not in a: raise SystemExit("etapa 2: decir qué métodos quedaron sin decidir (ap, critico, simple, mantiene, critico_uni)")
        for v, x in ((1, "simple"), (2, "mantiene")):                          # la uniforme de esas semillas va en P10mas, que se escribe igual aunque no haya otro método
            if x in e2: simple(sys.argv[2], False, True, v); e2 = [y for y in e2 if y != x] + ["solo_uniforme"]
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


def primeras(A, n=E1):
    """Las n primeras semillas de cada mezcla: las de la etapa 1."""
    return {m: dict(sorted(v.items())[:n]) for m, v in A.items()}


def etapa(A, U):
    """Regla de la sección 35 para un método (A) contra la uniforme (U), sin volver a decidir lo ya decidido (sección 53).
    Devuelve (veredicto, etapa, razón con sus intervalos, método y uniforme con las semillas que decidieron), o un texto si está incompleto."""
    if len(A) != 10 or set(A) != set(U): return f"faltan mezclas ({len(set(A) & set(U))} de 10)"
    n, u = {len(v) for v in A.values()}, {len(v) for v in U.values()}
    if min(n) < E1 or min(u) < E1: return f"corridas incompletas ({min(n)} a {max(n)} por mezcla; la uniforme, {min(u)} a {max(u)})"
    a, b = primeras(A), primeras(U); q = t_log(a, b); d = decide(q, False)
    if d != "sin decidir": return d, 1, q, a, b
    if n != {15} or min(u) < 15: return d, 1, q, a, b
    q = t_log(A, U); return decide(q, True), 2, q, A, U


def frase(met, rob, d, e, q, F, U, X, un):
    r = q[0]; a = q[2] if d == "supera" and e == 1 else q[1]; pc = lambda x: f"{100 * (x - 1):.0f} %"; z = f"IC {99 if a is q[2] else 95} %"                      # noqa: E731  el intervalo que se escribe es el que decidió
    base = f"{rob}, desde 10 de las peores mezclas de 100: con el {met} se pasa de {F:.1f} a {X:.1f} {un}; repartir parejo da {U:.1f}."
    return base + {"supera": f" Protege mejor que repartir parejo: {pc(r)} más [{pc(a[0])}, {pc(a[1])}] ({z}).", "queda debajo": f" Protege menos que repartir parejo: {pc(r)} [{pc(a[0])}, {pc(a[1])}] ({z}).",
                   "no supera": f" No protege mejor que repartir parejo: a lo más {pc(a[1])}.", "no concluye": f" No se puede decir si protege mejor que repartir parejo: entre {pc(a[0])} y {pc(a[1])}.",
                   "sin decidir": f" Falta la etapa 2: entre {pc(a[0])} y {pc(a[1])}."}[d]


def adoptada():
    """(brazo del AOS con estado simple de la tesis, ¿ya se decidió con el piloto de los tres robots?). Está decidido cuando data/politica/elegida.txt lleva también la línea de su gemela."""
    f = "data/politica/elegida.txt"; L = [l.split()[0] for l in open(f) if l.strip() and l[0] != "#"] if os.path.exists(f) else []
    return "mantiene" if L[:1] == ["mantiene"] else "simple", len(L) == 2


def brazos(D):
    """Los cuatro AOS de la sección 35 (23 dic, 05:24), que se decidan o no contra NEAT estándar con 98.75 %. Sin ninguna versión del simple en los datos, los dos de antes y 97.5 %. El nombre «AOS con estado simple» a secas lo lleva la versión adoptada, y sólo cuando el piloto ya decidió."""
    if not any("simple" in x or "mantiene" in x for x in D.values()): return BR, 97.5
    b, ya = adoptada(); N = {"simple": "AOS con estado simple, primera versión", "mantiene": "AOS con estado simple, segunda versión"}
    if ya: N[b] = "AOS con estado simple"
    return BR[:3] + [("critico", "AOS con estado (árboles)"), ("simple", N["simple"]), ("mantiene", N["mantiene"])], 98.75


def frase51(r, puerta, V, X, dos, F, U, un):
    """Lo que la sección 51 escribe de un robot (con los casos agregados en la 53). V[brazo] = veredicto contra la uniforme; dos = (piso, techo) de la razón AOS con estado simple / AOS sin estado."""
    nom = ENV[r][1]; s, ya = adoptada()
    if puerta is None: return f"{nom}: la puerta todavía no se puede mirar."
    if not puerta: return f"{nom}: «Aquí cualquier mezcla sirve.» Es un caso de contraste, y va con cuántas de las 100 llegan al 80 % de la de Optuna."
    if not ya: return f"{nom}: falta que el piloto elija la versión del AOS con estado simple (data/politica/elegida.txt); la frase se escribe con ella."
    a, b = V.get("ap"), V.get(s); cuesta = f"«Una mala mezcla cuesta {U - F:.1f} {un} frente a repartir parejo"
    if None in (a, b) or "sin decidir" in (a, b): return f"{nom}: {cuesta}.» Todavía no se puede escribir si un AOS agrega algo: AOS sin estado, {a or 'falta'}; AOS con estado simple, {b or 'falta'}."
    if a == b == "supera": t = "«Como en el péndulo: los dos AOS protegen más que repartir parejo.»" if r != "idp" else "«Los dos AOS protegen más que repartir parejo.»"
    elif b == "supera": t = "«Repartir parejo no alcanza; el AOS con estado sí.»" + (" Y rinde más que el AOS sin estado." if dos and dos[0] > 1 else " No se separa del AOS sin estado, y se dice al lado.")
    elif a == "supera": t = "«Repartir parejo no alcanza; el AOS sin estado sí.» El AOS con estado simple queda como el que perdió en este robot." if dos and dos[1] < 1 else "«Repartir parejo no alcanza; el AOS sin estado sí.» No se separa del AOS con estado simple, y se dice al lado."
    elif "no concluye" in (a, b): t = cuesta + ". No se puede decir si un AOS agrega algo a eso», con los dos intervalos."
    else: t = cuesta + ", y un AOS no agrega nada a eso.»"
    deb = [n for k, n in (("ap", "el AOS sin estado"), (s, "el AOS con estado simple")) if V.get(k) == "queda debajo"]
    if deb: t += f" Con {' y con '.join(deb)} se avanza menos que repartiendo parejo."
    if V.get("critico") == "supera" and b != "supera": t += f" Aparte: el AOS con estado de árboles sí supera a repartir parejo, y necesitó {COSTO[r]} corridas previas."
    return f"{nom}: {t}"


def leer(csvs, fig=os.environ.get("SALIDA", "results/figs_azar100/peores10.png")):
    D, R, C = carga(csvs), carga(csvs, "reeval"), carga(csvs, "curva"); rng = np.random.default_rng(1); peor = {}; BR, icn = brazos(D); T, ya = adoptada(); NE, CO = carga(csvs, "neuronas"), carga(csvs, "conexiones")
    print(f"AOS con estado simple de la tesis: {dict(simple='primera versión (aprende)', mantiene='segunda versión (mantiene)')[T]}" + ("" if ya else ", PROVISIONAL: falta el piloto de los tres robots; las dos van con su nombre"))
    for r, (_, nom, _, un) in ENV.items():
        X = D.get(r, {})
        if not {"fija", "uniforme"} <= set(X): print(f"\n{nom}: sin corridas"); continue
        orden = sorted(X["fija"], key=lambda m: np.mean(list(X["fija"][m].values()))); print(f"\n===== {nom} ({'segundos' if un == 's' else 'metros'})"); fal = [t for b, t in BR if b not in X] + [t for b, t in (("optuna", "línea de Optuna"), ("mejor", "línea de la mejor mezcla fija"), ("estandar", "línea de NEAT estándar")) if b not in X and (b, r) not in (("optuna", "walker"), ("mejor", "idp"))]
        if fal: print("  FALTA EN LOS DATOS: " + ", ".join(fal))
        print("  mezcla    " + "".join(f"{b:>15s}" for b, _ in BR))
        for m in orden: print(f"  {m:10s}" + "".join(f"{np.mean(list(v.values())):9.1f} (n{len(v):2d})" if (v := X.get(b, {}).get(m)) else f"{'—':>15s}" for b, _ in BR))
        for t, Y in (("promedio", D[r]), ("  campeón elegido con 30 episodios", R.get(r, {})), ("  promedio de toda la corrida", C.get(r, {}))):
            print(f"  {t}: " + ", ".join(f"{b} {med(Y[b]):.1f}" for b, _ in BR if b in Y))
        md = lambda Y, b: np.median([x for v in Y[r][b].values() for x in v.values()]); print("  red al final (neuronas y conexiones, medianas): " + ", ".join(f"{b} {md(NE, b):.0f} y {md(CO, b):.0f}" for b in [b for b, _ in BR] + ["optuna", "estandar"] if b in NE.get(r, {})))      # noqa: E731
        for b in ("optuna", "mejor", "estandar"):
            if b in X: y = np.array(list(X[b][""].values())); q = np.percentile(y[rng.integers(0, len(y), (5000, len(y)))].mean(1), [2.5, 97.5]); print(f"  {dict(optuna='mezcla de Optuna', mejor='mejor mezcla fija conocida', estandar='NEAT con las tasas estándar')[b]}: {y.mean():.1f} [{q[0]:.1f}, {q[1]:.1f}] (n {len(y)})")
        F, U = med(primeras(X["fija"])), med(primeras(X["uniforme"])); lista = all(len(X[b]) == 10 and min(map(len, X[b].values())) >= E1 for b in ("fija", "uniforme")); gate = F / U; puerta = gate <= .8 if lista else None        # la puerta se mira una sola vez, con la etapa 1
        print(f"  0. Puerta: mezcla mala / uniforme ×{gate:.2f} (las {E1} semillas de la etapa 1)" + ("  → INCOMPLETA, no se mira" if puerta is None else "" if puerta else "  → no se cumple (la regla pide 0.80 o menos): no hay rescate que mostrar en este robot y no se leen las comparaciones"))
        if not puerta: print("  → Sección 51. " + frase51(r, puerta, {}, X, None, F, U, un)); continue
        V, dos = {}, None
        for a, b in (("critico", "ap"), ("simple", "ap"), ("simple", "critico"), ("mantiene", "ap"), ("mantiene", "critico"), ("mantiene", "simple"), ("uniforme", "fija"), ("ap", "fija"), ("critico", "fija"), ("simple", "fija"), ("mantiene", "fija")):
            if a not in X or b not in X: continue
            com = {m: sorted(set(X[a].get(m, {})) & set(X[b].get(m, {}))) for m in orden}                                                     # las mismas semillas en los dos (sección 53): si uno tiene 15 y el otro 5, las 5 primeras
            if len({len(v) for v in com.values()}) != 1 or len(com[orden[0]]) not in (E1, 15): print(f"  {a + ' / ' + b:20s} corridas incompletas: no se lee"); continue
            q = t_log(*({m: {s: X[k][m][s] for s in com[m]} for m in com} for k in (a, b))); print(f"  {a + ' / ' + b:20s} ×{q[0]:.2f} [{q[1][0]:.2f}, {q[1][1]:.2f}]  arriba en {q[3]} de {q[4]} mezclas" + (f" ({len(com[orden[0]])} semillas)" if len(com[orden[0]]) != E1 else ""))
            if (a, b) == (T, "ap"): dos = q[1]
        for b, met in BR[2:]:
            if b not in X: continue
            z = etapa(X[b], X["uniforme"])
            if isinstance(z, str): print(f"  {met}: {z}: no se decide"); continue
            d, e, q, a5, u5 = z; V[b] = d; print(f"  {b + ' / uniforme':20s} ×{q[0]:.2f} [{q[1][0]:.2f}, {q[1][1]:.2f}], 99 % [{q[2][0]:.2f}, {q[2][1]:.2f}]  arriba en {q[3]} de {q[4]}  → {d.upper()} (etapa {e})\n    {frase(met, nom, d, e, q, med(primeras(X['fija'], 5 if e == 1 else 15)), med(u5), med(a5), un)}")
        if "critico_uni" in X: print(f"  AOS con estado partiendo de la uniforme / uniforme: {desde_uniforme(X['critico_uni'][''], X['uniforme'], rng)}")
        if "barato" in X:                                                                                    # regla del cuaderno, 22 dic 2026, 22:30
            q = t_log(X["barato"], X["critico"]) if "critico" in X else None; print(f"  AOS con estado barato (90 medias corridas previas, lo que gasta Optuna): {med(X['barato']):.1f} {un}")
            if q: print(f"  barato / AOS con estado de siempre: ×{q[0]:.2f} [{q[1][0]:.2f}, {q[1][1]:.2f}]  → " + ("LE BASTA el gasto de Optuna" if q[1][0] >= 0.9 else "NECESITA más corridas previas" if q[1][1] < 1 else "NO CONCLUYE"))
            q = t_log(X["barato"], X["uniforme"]); print(f"  barato / uniforme: ×{q[0]:.2f} [{q[1][0]:.2f}, {q[1][1]:.2f}]")
            if "optuna" in X: q = contra_linea(X["barato"], X["optuna"][""], rng); print(f"  barato / Optuna, con el mismo gasto: ×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]")
        llena = {b for b in X if len(X[b]) == 10 and min(map(len, X[b].values())) >= E1}                      # contra una línea sólo se lee un método con sus 10 mezclas
        for b in ("ap", "critico", "simple", "mantiene"):
            for l, t in (("optuna", "Optuna"), ("mejor", "la mejor mezcla fija conocida")):
                if b in llena and l in X and len(X[l][""]) >= 40: q = contra_linea(X[b], X[l][""], rng); print(f"  {dict(BR)[b]} / {t}: ×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]" + ("  → usó más corridas previas que Optuna y no la supera: es otra forma de afinar, más cara" if (b, l) == ("critico", "optuna") and q[1] <= 1 else ""))
        if r == "walker": print("  Contra Optuna: en este robot su mezcla es la uniforme, así que vale la comparación de arriba" + (" (el de árboles usó más corridas previas que Optuna y no la supera: es otra forma de afinar, más cara)" if V.get("critico") not in (None, "supera", "sin decidir") else ""))
        for b, met in BR[2:]:                                                                                # contra NEAT estándar: 98.75 % con los cuatro AOS
            if b in llena and "estandar" in X and len(X["estandar"][""]) >= 40:
                q = contra_linea(X[b], X["estandar"][""], rng, 20000, icn); z = f"{100 * abs(q[0] - 1):.0f} %"; w = f"[{100 * (q[1] - 1):.0f}, {100 * (q[2] - 1):.0f}]"
                print(f"  {met} / NEAT estándar: ×{q[0]:.2f}, {icn:.4g} % [{q[1]:.2f}, {q[2]:.2f}]  → " + (f"SUPERA: aun partiendo de 10 de las peores mezclas, rinde {z} más que NEAT con las tasas estándar {w}" if q[1] > 1 else
                      f"QUEDA DEBAJO: desde 10 de las peores mezclas rinde {z} menos que NEAT con las tasas estándar {w}" if q[2] < 1 else f"NO CONCLUYE: entre {100 * (q[1] - 1):.0f} y {100 * (q[2] - 1):.0f} %"))
        print("  → Sección 51. " + frase51(r, puerta, V, X, dos, F, U, un))
        ref = X.get("optuna", {}).get("") if r != "walker" else {(m, s): v for m, w in X["uniforme"].items() for s, v in w.items()}
        if ref and len(ref) >= (50 if r == "walker" else 40): peor[r] = {b: (np.array([np.mean(list(v.values())) for v in X[b].values()]), np.array(list(ref.values()))) for b, _ in BR if b in llena}          # nada a medias (sección 53, punto 3)
        if r in peor and len(X.get("estandar", {}).get("", ())) >= 40: peor[r]["estandar"] = np.array(list(X["estandar"][""].values())), np.array(list(ref.values()))
    if len(peor) == len(ENV):
        print("\n===== El peor de los tres robots, como fracción de la mezcla afinada con Optuna (en Walker2d Optuna eligió la uniforme)")
        for b, t in BR + [("estandar", "NEAT con las tasas estándar")]:
            if any(b not in p for p in peor.values()): continue
            z = np.array([[x[rng.integers(0, len(x), len(x))].mean() / y[rng.integers(0, len(y), len(y))].mean() for x, y in (p[b] for p in peor.values())] for _ in range(5000)]); e = {r: p[b][0].mean() / p[b][1].mean() for r, p in peor.items()}; k = min(e, key=e.get)
            q = np.percentile(z.min(1), [2.5, 97.5]); print(f"  {t:38s} {e[k]:.2f} [{q[0]:.2f}, {q[1]:.2f}] en {ENV[k][1]}   ({', '.join(f'{ENV[r][1]} {v:.2f}' for r, v in e.items())})")
    elif peor: print("\nEl peor de los tres robots todavía no se lee: faltan corridas de la línea de Optuna (40; en Walker2d, las 50 de la uniforme) en " + ", ".join(ENV[r][1] for r in ENV if r not in peor))
    print("\ncorridas previas por robot: uniforme 0; AOS sin estado 0 (el método se eligió entre 37 variantes); Optuna 45; " + ("AOS con estado simple 0 (la regla se escribió mirando corridas viejas de estos robots, y su segunda versión, mirando el piloto del péndulo); " if len(BR) > 4 else "") + BR[3][1] + " " + ", ".join(f"{COSTO[r]} ({ENV[r][1]})" for r in ENV))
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
