# Escribe los archivos de la prueba de rescate (metodología, sección 59) en el formato de scripts_ciclo.sh. NO lanza nada.
#   python3 genera_prueba.py [--vuelta 2] [--robots idp hopper walker] [--sale carpeta]        los RIVALES (RESCATE59_<robot>.txt): no dependen de ninguna política, así que se pueden lanzar mientras el AOS con estado se entrena
#   python3 genera_prueba.py --version 1 --q 'data/politica/rescate/<con estado>_{robot}.txt' --gemelo 'data/politica/rescate/<sin mirar la red>_{robot}.txt' [--vuelta 2] [--sin-gemelo hopper]        el AOS con estado y su gemelo (RESCATE59v1_<robot>.txt)
#   python3 genera_prueba.py --version 1 --promedio [--vuelta 2]        (en mullo, con las 60 ramas del AOS con estado de la primera vuelta terminadas) su propia mezcla promedio, puesta fija (RESCATE59p1_<robot>.txt): sólo si la tabla le ganó a su gemelo
#   --vuelta 2: sesenta poblaciones nuevas (con los rivales escribe además POB59_<robot>.txt, que las crea).  --version 2 o 3: otra versión del AOS con estado contra los mismos rivales.  --sin-gemelo: robots donde la tabla pide lo mismo en todas las casillas
# Una línea por brazo y población: m092_801__parejo sigue a la población de la mezcla m092 con semilla 801, con una semilla nueva que es la misma para todos los brazos de esa población.
import argparse, csv, os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); NS = os.environ.get("NS") or (AQUI.split("/logs/trabajo/")[0] if "/logs/trabajo/" in AQUI else os.path.dirname(AQUI))
ROB = ("idp", "hopper", "walker"); GEN0, GEN1 = 3750, 7500; NOMBRE = "RESCATE59"
SEM = {1: range(801, 807), 2: range(807, 813)}      # primera vuelta: las seis poblaciones que guardó el filtro; segunda: seis poblaciones NUEVAS de las mismas mezclas (POB59_<robot>.txt las hace: media corrida con la mezcla mala)
ENV = dict(idp="mjidp", hopper="mjhopper_h0", walker="mjwalker_h0")
OPS = "perturb_w reassign_w add_conn add_node toggle flip neuron_type i_offset tau del_conn del_node".split()
AP = "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3 --probs @{m}"
# mezcla fija que repara (sección 47, escrita el 23 de diciembre): agrega conexiones y borra neuronas, siempre lo mismo, sin mirar nada ni aprender nada. No es un método propuesto: es el rival sin estado más difícil
REPARAR = "--selector static --probs 0.070000,0.070000,0.250000,0.005000,0.070000,0.070000,0.070000,0.070000,0.070000,0.005000,0.250000 --op-mask"
FIJOS = {"seguir": "--selector static --probs @{m}", "parejo": "--selector static --probs @uniforme", "optuna": "--selector static --probs @optuna", "reparar": REPARAR, "ap": AP}
def peores(r): return [x for x in open(f"{NS}/data/rates/azar100_{r}_peores10.txt").read().split() if re.fullmatch(r"m\d{3}", x)][:10]
def semilla(k, s, vuelta=1): return 7000 + 100 * (vuelta - 1) + 10 * k + (s - SEM[vuelta][0] + 1)      # mezcla k (0 a 9), población s: 7001 a 7096 la primera vuelta, 7101 a 7196 la segunda
def brazos(r, version=0):
    """Versión 0 = los rivales, que no dependen de ninguna política. La mezcla de Optuna sólo en el péndulo: en Walker2d ES repartir parejo y en Hopper no le gana (media corrida: 11.5 ± 0.6 contra 12.6 ± 0.6 m). Versiones 1 a 3 = el AOS con estado y su gemelo. Versiones 11 a 13 = la mezcla promedio que pidió la tabla de la versión 1 a 3, puesta fija."""
    return ["promedio"] if version > 10 else ["q", "gemelo"] if version else ["seguir", "parejo"] + (["optuna"] if r == "idp" else []) + ["reparar", "ap"]
def nombre(r, vuelta=1, version=0): return f"{NOMBRE}{'b' if vuelta == 2 else ''}{f'p{version - 10}' if version > 10 else f'v{version}' if version else ''}_{r}"
def lista(r, vuelta=1, version=0):
    """Los brazos que de verdad se encolaron: los del archivo de data/ciclo si existe (puede faltar el gemelo); si no, los de siempre."""
    f = f"{NS}/data/ciclo/{nombre(r, vuelta, version)}.txt"; return list(dict.fromkeys(l.split("|")[0].strip().split("__")[1] for l in open(f) if "__" in l and not l.startswith("#"))) if os.path.exists(f) else brazos(r, version)
def esperadas(r, vuelta=1, version=0, br=None):
    """(mezcla, población, brazo, semilla) de todas las corridas: la misma lista la usa el lector para no leer nada a medias. «seguir» va primero: es barato y con él solo se sabe si en ese robot hay algo que rescatar."""
    B = br or lista(r, vuelta, version); P = [(m, s, semilla(k, s, vuelta)) for s in SEM[vuelta] for k, m in enumerate(peores(r))]
    return [(m, s, b, z) for g in (["seguir"], [b for b in B if b != "seguir"]) for m, s, z in P for b in g if b in B]
def acciones(f):
    """Operador principal de cada acción de un archivo de política. En la política por voto las acciones son zonas y cada una reparte a los hijos a su manera; en las demás, la acción k es el operador k."""
    t = open(f).read().split()
    if t[t.index("directa") + 1] == "1": return list(range(11))
    p = t.index("acciones"); n = int(t[p + 1]); p += 2; A = []
    for _ in range(n):
        k = t[p]; p += 1
        if k == "k": A.append(-1)
        else: v = [float(x) for x in t[p:p + 11]]; p += 11; A.append(max(range(11), key=v.__getitem__))
    return A
def pide(f):
    """Qué operador pide más cada casilla de un archivo de política con tabla (una red, como la de PPO, no tiene casillas: devuelve None)."""
    t = open(f).read().split()
    if "tabla" not in t: return None
    A = acciones(f); i = t.index("tabla") + 1
    for _ in range(int(t[t.index("vars") + 1])): i += 1 + int(t[i])
    q = [float(x) for x in t[i:t.index("end")]]; n = len(A); assert q and len(q) % n == 0, f"{f}: la tabla no calza con sus {n} acciones"
    return [OPS[A[max(range(n), key=q[k:k + n].__getitem__)]] for k in range(0, len(q), n)]
def explora(f): x = re.search(r"\beps ([0-9.eE+-]+)", open(f).read()); return float(x.group(1)) if x else 0.      # probabilidad de decidir al azar escrita en la política: en la prueba tiene que ser 0
def mezcla_promedio(r, version, base=NS):
    """La mezcla que de verdad aplicó la tabla, promediada sobre los 50 tramos de sus 60 ramas de la primera vuelta (columnas p_* de politica.csv): los mismos operadores en la misma proporción, sin mirar la red. No abre ningún examen. None si falta alguna rama."""
    V = []
    for m, s, b, z in esperadas(r, 1, version, ["q"]):
        f = f"{base}/runs_cluster/AR_{nombre(r, 1, version)}_{r}/{ENV[r]}/{m}_{s}__q/s{z}/politica.csv"; L = [l for l in csv.DictReader(open(f)) if GEN0 <= int(l["gen"]) < GEN1] if os.path.exists(f) else []
        if len(L) != (GEN1 - GEN0) // 75: return None
        V.append([sum(float(l["p_" + o]) for l in L) / len(L) for o in OPS])
    return [sum(v[i] for v in V) / len(V) for i in range(11)]
def infladas(r):
    f = f"{NS}/results/poblaciones_3750.csv"; return {(l["mezcla"], int(l["semilla"])) for l in csv.DictReader(open(f)) if l["robot"] == r and float(l["neur"]) > 3} if os.path.exists(f) else set()
if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--q"); p.add_argument("--gemelo"); p.add_argument("--vuelta", type=int, default=1, choices=(1, 2)); p.add_argument("--version", type=int, default=0, choices=(0, 1, 2, 3)); p.add_argument("--sin-gemelo", nargs="*", default=[]); p.add_argument("--robots", nargs="*", default=list(ROB)); p.add_argument("--sale", default=AQUI); p.add_argument("--sin-comprobar", action="store_true"); p.add_argument("--promedio", action="store_true"); a = p.parse_args(); mal = 0
    if a.promedio and (not a.version or a.q or a.gemelo): sys.exit("--promedio va con --version 1, 2 o 3 y sin --q ni --gemelo")
    if a.version and not a.promedio and not (a.q and (a.gemelo or len(a.sin_gemelo) == len(a.robots))): sys.exit("con --version 1, 2 o 3 hacen falta --q y --gemelo")
    ver = a.version + 10 * a.promedio
    for r in a.robots:
        if a.promedio:
            pm = mezcla_promedio(r, a.version)
            if pm is None: print(f"   {r}: ERROR, falta alguna de las 60 ramas del AOS con estado de la primera vuelta; no se escribe nada."); mal = 1; continue
            print(f"{r}: mezcla promedio de la versión {a.version}: " + ", ".join(f"{OPS[i]} {100 * pm[i]:.0f} %" for i in sorted(range(11), key=lambda i: -pm[i])))
        br = [b for b in brazos(r, ver) if not (b == "gemelo" and r in a.sin_gemelo)]; pol = {b: f.replace("{robot}", r) for b, f in (("q", a.q), ("gemelo", a.gemelo)) if b in br and f}; red = False
        malo = 0
        for b, f in pol.items():
            if a.sin_comprobar: continue
            if not os.path.exists(f"{NS}/{f}"): print(f"   ERROR: falta la política {f}"); malo = 1; continue
            try: c = pide(f"{NS}/{f}")
            except (AssertionError, ValueError, IndexError) as x: print(f"   ERROR: {f} está mal escrito ({x or type(x).__name__})"); malo = 1; continue
            if explora(f"{NS}/{f}") > 0: print(f"   ERROR: {f} todavía decide al azar (eps {explora(f'{NS}/{f}')}): para la prueba va la política final, con eps 0."); malo = 1
            if c is None: print(f"{r} {b}: es una red, sin casillas"); red = True; continue
            d = sorted(set(c)); print(f"{r} {b}: {len(c)} casilla(s), pide {', '.join(d)}")
            if b == "q" and len(d) < 2 and "gemelo" in br: print(f"   ERROR: la tabla pide el mismo operador en todas las casillas, así que no mira la red: repetir con --sin-gemelo {r} (sección 59)."); malo = 1
            if b == "gemelo" and len(c) != 1: print("   ERROR: el gemelo no puede tener más de una casilla."); malo = 1
        if malo: mal = 1; print(f"   {r}: no se escribe ningún archivo hasta corregir eso."); continue
        def opciones(b, m): return f"--selector static --probs {','.join(f'{x:.6f}' for x in pm)} --op-mask" if b == "promedio" else FIJOS[b].replace("{m}", m) if b in FIJOS else f"--selector static --probs @{m} --policy {pol[b]} --op-mask"
        inf = infladas(r); f = f"{a.sale}/{nombre(r, a.vuelta, ver)}.txt"; E = esperadas(r, a.vuelta, ver, br); h4 = {(m, s) for m, s, *_ in E if (m, s) in inf or a.vuelta == 2 and sum((m, x) in inf for x in SEM[1]) > 2}
        with open(f, "w") as g:
            g.write(f"# Rescate a mitad de corrida de las poblaciones de las 10 peores mezclas (metodología, sección 59), {'segunda' if a.vuelta == 2 else 'primera'} vuelta, {f'la mezcla promedio que pidió la tabla de la versión {a.version}, puesta fija' if a.promedio else f'versión {a.version} del AOS con estado y su gemelo' if a.version else 'los rivales, que no dependen de ninguna política'}. Escrito por genera_prueba.py\n# robots: {r}\n# semillas: 1-1\n# gens: {GEN1}\n# te: 75\n# reeval: 10\n# binario: build/neat_snn_{'R14' if red else 'R13'}\n# desde: runs_cluster/{'AR_POB59_{robot}_{robot}' if a.vuelta == 2 else 'AZ100_{robot}'}/{{env}}/{{de}}/s{{s}}@{GEN0}\n")
            for m, s, b, z in E: g.write(f"{m}_{s}__{b} | {{s+{z - 1}}} {{de={m}}} {{sde={s}}} {{h={4 if (m, s) in h4 else 2}}} {opciones(b, m)}\n")
        print(f"{f}: {len(E)} corridas, {len(br)} brazos x 60 poblaciones ({len(h4) * len(br)} corridas con 4 hebras, las de redes infladas)")
        if a.vuelta == 2 and a.version == 0:
            f = f"{a.sale}/POB59_{r}.txt"
            with open(f, "w") as g:
                g.write(f"# Seis poblaciones nuevas de cada una de las 10 peores mezclas, para la segunda vuelta del rescate (metodología, sección 59): media corrida desde cero con la mezcla mala, guardando la población de la generación {GEN0}\n# robots: {r}\n# semillas: {SEM[2][0]}-{SEM[2][-1]}\n# gens: {GEN0}\n# te: 375\n# binario: build/neat_snn_R13\n")
                for m in peores(r): g.write(f"{m} | --selector static --probs @{m} --keep-checkpoints\n")
            print(f"{f}: 60 poblaciones nuevas; va antes que la segunda vuelta")
    sys.exit(mal)
