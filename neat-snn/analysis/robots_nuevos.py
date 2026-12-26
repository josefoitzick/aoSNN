#!/usr/bin/env python3
"""¿Se puede anticipar, sin correr nada, a qué robots les cuesta caro elegir mal los operadores? Programa de docs/metodologia-aos.md, sección 64.

  python3 analysis/robots_nuevos.py escribe carro ip punto brazo reacher pusher    en mullo, con la calibración terminada: data/ciclo/ROBOTS_<robot>.txt, 160 corridas cada uno
  python3 analysis/robots_nuevos.py escribe --qsana "<opciones>" carro ip ...      data/ciclo/ROBOTSq_<robot>.txt: el AOS con estado (Q-learning), 40 corridas por robot
  python3 analysis/robots_nuevos.py escribe --conocidos                            data/ciclo/ROBOTSsana.txt: la red que no cambia, en el doble péndulo, Hopper y Walker2d
  python3 analysis/robots_nuevos.py exportar                                       en mullo (sólo biblioteca estándar): results/robots_nuevos.csv; sólo entran los robots completos
  python3 analysis/robots_nuevos.py leer [archivo.csv] [--parcial]                 en el notebook: aplica la regla y dice la frase; --parcial sólo dice qué falta, sin resultados
  python3 analysis/robots_nuevos.py figura [archivo.csv] [salida.png]              lo que se pierde con una mezcla cualquiera, y con esa mezcla y el AOS sin estado (AP) o el AOS con estado (Q-learning)
  python3 analysis/robots_nuevos.py ensayo [carpeta]                               datos inventados: cada frase, los falsos sí y cuándo se niega; con carpeta deja ahí una figura

Escala: 0 = robot sin evolucionar; 100 = la red que no cambia (la misma mezcla sin los cinco operadores que cambian la red; en los archivos, brazo «sana»).
Los archivos data/ciclo son para scripts_ciclo.sh. Escrito el 24 dic 2026, con 0 corridas de la calibración y 0 de la prueba.
"""
import collections, csv, functools, glob, hashlib, math, os, re, sys

# ---------------------------------------------------------------- lo que queda fijo antes de correr
OPS = "perturb_w reassign_w add_conn add_node toggle flip neuron_type i_offset tau del_conn del_node".split()
RED = ("add_conn", "add_node", "toggle", "del_conn", "del_node")                 # los cinco operadores que cambian la red
AP = "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3"
UNI, EST = [1 / 11] * 11, [0.50, 0.10, 0.12, 0.05, 0.03, 0.04, 0.05, 0.05, 0.03, 0.02, 0.01]
MZ, REFS = [f"m{k:03d}" for k in range(1, 41)], ("parejo", "estandar")
BASE, GENS, TE = 9100, 3750, 75                  # semilla = 9100 + número de la mezcla (9101 a 9140); las dos referencias, 9141 a 9160
CARO, LIMITE, MINIMO, DESVIOS = 30, (20, 40), 4, 2
# cuesta caro: se pierden 30 puntos o más; «al límite», de 20 a 40; hacen falta 4 robots que decidan; la red que no cambia tiene que quedar a 2 desvíos del piso

# tarda: generación en que a NEAT sin robot se le suelta el 10 % de los sensores. quieto: puntaje del robot que no se mueve, 200 episodios. tamano: el de la cuenta sin robot. apuesta: puntos que
# creemos que pierde. Origen, en logs/trabajo/robots/: critica_cuenta/mi_cuando.txt, recetas/quieto.csv, sin_robot/prediccion.csv, diseno/seccion64_borrador.md
Robot = collections.namedtuple("Robot", "nombre entorno entradas motores tarda quieto tamano apuesta")
ROB = {r: Robot(*v) for r, v in dict(
    carro=("Carro con barra", "dmc_cartpole_swingup", 10, 2, 16, 0.01, "5_2", 20),
    ip=("InvertedPendulum", "mjip", 8, 2, 14, 24.75, "4_2", 5),
    punto=("Punto", "dmc_pointmass_easy", 8, 4, 112, 1.96, "4_4", 15),
    brazo=("Brazo", "dmc_reacher_easy", 12, 4, 183, 25.0, "6_4", 35),
    reacher=("Reacher", "mjreacher", 20, 4, 328, -12.08, "10_4", 30),
    pusher=("Pusher", "mjpusher", 38, 14, 3229, -54.36, "19_14", 20),
    swimmer=("Swimmer", "mjswimmer", 16, 4, 247, -0.13, "8_4", 15),
    cheetah=("HalfCheetah", "mjhalfcheetah", 34, 12, 2487, -0.25, "17_12", 20),
    idp=("Doble péndulo", "mjidp", 18, 2, 35, 86.30, "9_2", None),
    hopper=("Hopper", "mjhopper_h0", 22, 6, 669, -3.83, "11_6", None),
    walker=("Walker2d", "mjwalker_h0", 34, 12, 2487, -20.08, "17_12", None)).items()}
DECIDEN, SUPLENTE, CONTRASTE = ("carro", "ip", "punto", "brazo", "reacher"), "swimmer", "pusher"
CONOCIDOS = ("idp", "hopper", "walker"); NUEVOS = (*DECIDEN, CONTRASTE, "swimmer", "cheetah")
OTRA_VARA = dict(idp=60, hopper=11, walker=23)   # contra su mejor referencia y no contra la red que no cambia (diseno/conocidos.txt): sólo para la figura, mientras falte correrla ahí
MD5_SIN_ROBOT = "9b1b597fdd48a826e5980a68331c29cb"
CAMPOS = "robot brazo mezcla semilla nivel examen sueltos ocultas piso mitad".split()
NOM = dict(ap="el AOS sin estado (AP)", q="el AOS con estado (Q-learning)", parejo="repartir parejo", estandar="las tasas estándar de NEAT")


def desde(gens): return 7 * gens // 10           # el nivel final se promedia desde aquí (generación 2625) hasta el final (3750)


def opc(a, k, d=None):
    """El valor de la opción k; la saca de la lista."""
    if k not in a: return d
    i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v


@functools.lru_cache
def tasas():
    """{mezcla: sus 11 tasas}, las 40 primeras del sorteo de las cien."""
    T = {n: [float(x) for x in p.split(",")] for n, p in [l.split() for l in open("data/rates/azar100.txt") if l.strip()][:len(MZ)]}
    if list(T) != MZ or any(len(p) != 11 or abs(sum(p) - 1) > 2e-5 for p in T.values()): sys.exit("data/rates/azar100.txt no empieza con las 40 mezclas de la regla")
    return T


def sin_cambiar(p):
    """La misma mezcla sin los cinco operadores que cambian la red; los otros seis conservan su proporción."""
    m = sum(x for x, k in zip(p, OPS) if k not in RED); return [0 if k in RED else x / m for x, k in zip(p, OPS)]


def esperadas(r, q=False, base=BASE):
    """{(brazo, mezcla, semilla): carpeta dentro de runs_cluster}. q: las 40 del AOS con estado (Q-learning)."""
    e = ROB[r].entorno
    if r in CONOCIDOS:
        D = (("sana", "AR_ROBOTSsana", "__sana"), ("fija", "AZ100", ""), ("ap", "AR_CIEN_ap", "")); return {(b, m, 801): f"{d}_{r}/{e}/{m}{x}/s801" for m in MZ for b, d, x in D}
    if q: return {("q", m, base + k): f"AR_ROBOTSq_{r}_{r}/{e}/{m}__q/s{base + k}" for k, m in enumerate(MZ, 1)}
    E = {(b, m, base + k): f"AR_ROBOTS_{r}_{r}/{e}/{m}__{b}/s{base + k}" for k, m in enumerate(MZ, 1) for b in ("sana", "fija", "ap")}
    return {**E, **{(b, b, base + k): f"AR_ROBOTS_{r}_{r}/{e}/{b}/s{base + k}" for k in range(41, 61) for b in REFS}}


# ---------------------------------------------------------------- escribe
def impide(r):
    """Por qué no se puede correr este robot (vacío si está listo). Mira sólo la calibración."""
    f = f"data/suite/regla_{r}.txt"; P = [f"data/suite/ganancia_{r}.txt", f"data/obsnorm/{ROB[r].entorno}_v2.txt", f"data/suite/cero_{r}.txt", f]
    P = [x for x in P if not (os.path.exists(x) and os.path.getsize(x))]
    if P: return "falta " + ", ".join(P)
    t = open(f).read().strip(); return "" if t.startswith(f"{r}: SIRVE |") and "medida: nivel al final" in t else "la calibración lo deja fuera: " + t


def escribe(a):
    des, con, bina = opc(a, "--carpeta", "data/ciclo"), opc(a, "--qsana"), opc(a, "--binario"); T = tasas(); bina = bina or f"build/neat_snn_R{16 if con else 13}"

    def num(p): return ",".join(f"{x:.6f}" for x in p)

    def guarda(nom, que, robots, sem, te, ree, L):
        cab = [f"# {que} (metodología, sección 64; lo escribe analysis/robots_nuevos.py)", f"# robots: {robots}", f"# semillas: {sem}-{sem}", f"# gens: {GENS}", f"# te: {te}", *ree, f"# binario: {bina}"]
        f = f"{des}/{nom}.txt"; t = "\n".join(cab + L) + "\n"
        if os.path.exists(f) and open(f).read() != t: sys.exit(f"{f} ya existe y es distinto: no se toca")
        os.makedirs(des, exist_ok=True); open(f, "w").write(t); print(f"{f}: {len(L)} corridas por robot")

    if "--conocidos" in a:
        return guarda("ROBOTSsana", "La red que no cambia en los tres robots conocidos: las 40 primeras mezclas sin los cinco operadores que cambian la red", "idp hopper walker", 801, 375, [],
                      [f"{m}__sana | --selector static --probs {num(sin_cambiar(p))}" for m, p in T.items()])
    if not a or set(a) - set(NUEVOS): sys.exit("robots que se pueden pedir: " + " ".join(NUEVOS))
    for r in a:
        x = impide(r) if des == "data/ciclo" else ""                             # en otra carpeta es un ensayo: no pide la calibración
        if x: print(f"{r}: NO se escribe, {x}"); continue
        if con:
            L = [f"{m}__q | {{s+{k}}} {con} --probs @{m}" for k, m in enumerate(MZ, 1)]
            guarda(f"ROBOTSq_{r}", f"{ROB[r].nombre}: el AOS con estado (Q-learning) partiendo de las 40 primeras mezclas al azar", r, BASE, TE, ["# reeval: 10"], L); continue
        L = [f"{m}__{b} | {{s+{k}}} {o}" for k, (m, p) in enumerate(T.items(), 1)
             for b, o in (("sana", f"--selector static --probs {num(sin_cambiar(p))}"), ("fija", f"--selector static --probs @{m}"), ("ap", f"{AP} --probs @{m}"))]
        L += [f"{b} | {{s+{k}}} --selector static --probs {o}" for k in range(41, 61) for b, o in (("parejo", "@uniforme"), ("estandar", num(EST)))]
        guarda(f"ROBOTS_{r}", f"{ROB[r].nombre}: red que no cambia, mezcla cualquiera y AOS sin estado (AP) con las 40 primeras mezclas al azar; al lado, repartir parejo y tasas estándar", r, BASE, TE,
               ["# reeval: 10"], L)


# ---------------------------------------------------------------- exportar
def redes(f, n=20):
    """[(sensores sueltos, neuronas ocultas, entradas, neuronas de motor)] de las n redes de la población de un punto de control.
    Suelto: ninguna conexión suya, encendida y con peso, llega directo a una neurona de motor."""
    T = open(f).read().split("\n"); i, R = 0, []
    while i < len(T) and len(R) < n:
        if not T[i].startswith("genome "): i += 1; continue
        nn, nc = map(int, T[i].split()[-2:]); a = i + 1 + nn; tipo = dict(l.split(None, 2)[:2] for l in T[i + 1:a]); i = a + nc; cuenta = collections.Counter(tipo.values())
        viva = {c[1] for c in map(str.split, T[a:i]) if c[5] == "1" and float(c[3]) > 0 and tipo[c[2]] == "2"}
        R.append((sum(v == "0" and k not in viva for k, v in tipo.items()), cuenta["1"], cuenta["0"], cuenta["2"]))
    return R


def partida(b, m):
    """Las tasas con que tiene que partir cada brazo. El AOS sin estado (AP) no deja a ningún operador bajo 0.02."""
    q = dict(parejo=UNI, estandar=EST).get(b) or tasas()[m]
    if b == "sana": q = sin_cambiar(q)
    if b == "ap": q = [max(v, .02) for v in q]
    return [v / sum(q) for v in q]


def una(x):
    """Una corrida: (nivel, examen, parte de sensores sueltos, neuronas ocultas, puntaje medio en la generación 0, curva); None si no ha terminado; un texto si no es la que tenía que ser."""
    (r, b, m, s), d, te, gens, gan = x; R = ROB[r]; nuevo = r in NUEVOS; ini = desde(gens)
    try: ex = re.search(r"^test_mean=(\S+)", open(d + ("/generalization_reeval.txt" if nuevo else "/generalization.txt")).read(), re.M)
    except OSError: return None
    if not ex: return None
    try:
        c = dict(l.split("=", 1) for l in open(d + "/config.txt").read().split("\n") if "=" in l)
        pide = dict(env=R.entorno, seed=str(s), generations=str(gens), pop_size="20", selector={"ap": "ap", "q": "q"}.get(b, "static"), test_every=str(te), episodes_per_eval="4", crossover_prob="0.75",
                    obs_norm=f"data/obsnorm/{R.entorno}_v2.txt")
        if nuevo: pide.update(reeval_top="10", i_max=gan)
        mal = [f"{k}={c.get(k)} y no {v}" for k, v in pide.items() if c.get(k) != v]
        if mal: return f"{d}: no es la corrida que tenía que ser ({'; '.join(mal)})"
        p0, est = [], 0                                                          # las tasas de verdad están en ops.csv; la línea «operators» de config.txt trae siempre las de por defecto
        for l in open(d + "/ops.csv"):
            g, k, _, p, n = l.split(",", 5)[:5]
            if g == "gen": continue
            if g == "0": p0.append(float(p))
            if OPS[int(k)] in RED: est += int(n)
        if b != "q" and (len(p0) != 11 or max(abs(u - v) for u, v in zip(p0, partida(b, m))) > 1e-5): return f"{d}: partió con otras tasas: {p0}"
        if b == "sana" and est: return f"{d}: la red que no cambia recibió {est} hijos de operadores que cambian la red"
        with open(d + "/checkpoint.txt") as o: g = o.read(200).split("\n")[1].split()[0]
        if g != str(gens): return f"{d}: el último punto de control es de la generación {g}"
        P = [float(f["probe_gen_best"]) for f in csv.DictReader(open(d + "/test.csv")) if int(f["gen"]) >= ini]
        G = [(float(f["best_fit"]), float(f["mean_fit"])) for f in csv.DictReader(open(d + "/gen.csv"))]
        if (len(P), len(G)) != ((gens - ini) // te + 1, gens + 1): return f"{d}: {len(P)} medidas del nivel final y {len(G)} generaciones"
        Z = redes(d + "/checkpoint.txt")
        if len(Z) != 20 or {z[2:] for z in Z} != {(R.entradas, R.motores)}: return f"{d}: la población final no son 20 redes de {R.entradas} entradas y {R.motores} neuronas de motor"
        if b == "sana" and any(z[1] for z in Z): return f"{d}: la red que no cambia terminó con neuronas ocultas"
        return sum(P) / len(P), float(ex[1]), sum(z[0] for z in Z) / 20 / R.entradas, sum(z[1] for z in Z) / 20, G[0][1], [y for y, _ in G] if b == "sana" else None
    except (OSError, ValueError, KeyError, IndexError) as e: return f"{d}: {type(e).__name__} {e}"


def exportar(a):
    from multiprocessing import Pool
    raiz, sal, dat = opc(a, "--raiz", "runs_cluster"), opc(a, "--salida", "results/robots_nuevos.csv"), opc(a, "--datos", "data")
    te, gens, base = (int(opc(a, *o)) for o in (("--te", TE), ("--gens", GENS), ("--base", BASE)))          # sólo para ensayos

    def lee(f): return open(f).read().strip() if os.path.exists(f) else ""

    lista = [r for r in NUEVOS if os.path.exists(f"{dat}/ciclo/ROBOTS_{r}.txt")]; F = []; os.nice(10)
    if not lista: sys.exit(f"no hay ningún {dat}/ciclo/ROBOTS_<robot>.txt: falta «escribe»")
    with Pool(8) as P:
        for r in (*lista, *CONOCIDOS):
            nuevo = r in NUEVOS; t, g = (te, gens) if nuevo else (375, GENS); gan = lee(f"{dat}/suite/ganancia_{r}.txt"); bien = []
            for q in (False, True)[:1 + (nuevo and os.path.exists(f"{dat}/ciclo/ROBOTSq_{r}.txt"))]:
                E = esperadas(r, q, base); R = dict(zip(E, P.imap(una, [((r, *k), f"{raiz}/{d}", t, g, gan) for k, d in E.items()], 4)))
                falta = collections.Counter(k[0] for k, v in R.items() if v is None); mal = [v for v in R.values() if isinstance(v, str)]; ok = not falta and not mal; bien.append(R if ok else None)
                print(f"{r}{', AOS con estado (Q-learning)' if q else ''}: {len(E) - sum(falta.values()) - len(mal)} de {len(E)}, "
                      + ("completo" if ok else "NO entra todavía" + "".join(f"; faltan {n} de {b}" for b, n in falta.items())))
                if mal: print(f"  OJO, {len(mal)} terminadas que no calzan con lo que había que correr:\n    " + "\n    ".join(mal[:10]))
            if not bien[0]: continue
            cero = [v[4] for v in bien[0].values()]; piso = max(ROB[r].quieto, sum(cero) / len(cero))      # el piso: lo más alto entre el robot quieto y las redes de la generación 0
            C = [v[5] for v in bien[0].values() if v[5]]; m = [sum(y) / len(C) for y in zip(*C)]; fin = m[desde(g):]
            mitad = next(i for i, y in enumerate(m) if y >= (piso + sum(fin) / len(fin)) / 2)               # la red que no cambia, promedio de sus 40 corridas, pasa la mitad de lo que llega a subir
            F += [(r, *k, *(f"{y:.6f}" for y in v[:4]), f"{piso:.6f}", mitad) for B in bien if B for k, v in B.items()]
    with open(sal, "w", newline="") as o:
        o.write("".join(f"# {c}\n" for c in ("lista: " + " ".join(lista), *map(lee, sorted(glob.glob(dat + "/suite/regla_*.txt"))))))
        w = csv.writer(o); w.writerow(CAMPOS); w.writerows(F)
    print(f"{len(F)} corridas en {sal}")


# ---------------------------------------------------------------- leer: lo que se puede mirar antes de la regla
def carga(f):
    """({robot: {brazo: {campo: valores}, "piso", "mitad"}}, robots que se lanzaron, lo que dijo la calibración, lo que no calza). No dice ningún resultado."""
    import numpy as np
    if not os.path.exists(f): sys.exit(f"falta {f}")
    L = open(f).read().split("\n"); cab = [l[1:].strip() for l in L if l.startswith("#")]; lista = next((l[6:].split() for l in cab if l.startswith("lista:")), None)
    D = csv.DictReader(l for l in L if l and l[0] != "#"); V, mal, T, usa = {}, [], {}, set()
    if lista is None or D.fieldnames != CAMPOS: sys.exit(f"{f} no es la tabla que escribe «exportar»")
    for x in D:
        k = (x["robot"], x["brazo"], x["mezcla"], int(x["semilla"])); v = {c: float(x[c] or "nan") for c in CAMPOS[4:]}
        if k in V: mal.append(f"corrida repetida: {k}")
        if not all(map(math.isfinite, v.values())): mal.append(f"dato vacío: {k}")
        V[k] = v
    for r in dict.fromkeys(k[0] for k in V):
        if r not in ROB: continue
        base = min(k[3] for k in V if k[0] == r) - 1                             # 9100, salvo en un ensayo
        for q in (False, True)[:1 + (r in NUEVOS)]:
            E = [(r, *k) for k in esperadas(r, q, base)]; n = sum(k in V for k in E); usa |= set(E)
            if 0 < n < len(E) or (q and n and r not in T): mal.append(f"{r}: {n} de {len(E)} corridas{' del AOS con estado (Q-learning)' if q else ''}")
            elif n:
                T.setdefault(r, {}).update({b: {c: np.array([V[k][c] for k in E if k[1] == b]) for c in CAMPOS[4:8]} for b in dict.fromkeys(k[1] for k in E)})
                if not q: T[r].update(piso=V[E[0]]["piso"], mitad=V[E[0]]["mitad"])
    if not all("q" in T[r] for r in (*DECIDEN, CONTRASTE) if r in T):            # el AOS con estado (Q-learning) no se muestra hasta que esté completo en toda la primera tanda
        for t in T.values(): t.pop("q", None)
    if set(V) - usa: mal.append(f"{len(set(V) - usa)} corridas que la regla no usa")
    return T, lista, [l for l in cab if not l.startswith("lista:")], mal


def entra(t):
    """¿La red que no cambia queda al menos dos desvíos entre corridas sobre el piso? No mira ninguna mezcla."""
    x = t["sana"]["nivel"]; return bool(x.mean() - t["piso"] >= DESVIOS * x.std(ddof=1))


def deciden(T, lista):
    """(robots que deciden, los que no entran, por qué no se aplica la regla). Tampoco mira ninguna mezcla."""
    P = [r for r in (*DECIDEN, CONTRASTE) if r in lista]; falta = [r for r in P if r not in T]
    if falta: return [], [], "falta terminar " + y_(falta)
    fuera = [r for r in P if not entra(T[r])]; S = [r for r in P if r not in fuera and r != CONTRASTE]
    if len(S) < MINIMO:                                                          # Swimmer decide sólo si de los cinco quedan menos de cuatro
        if SUPLENTE not in T: return [], fuera, f"de los cinco robots que deciden entran {len(S)} y hacen falta {MINIMO}: antes hay que correr {ROB[SUPLENTE].nombre}"
        (S if entra(T[SUPLENTE]) else fuera).append(SUPLENTE)
    return S, fuera, "" if len(S) >= MINIMO else f"Entran sólo {len(S)} robots de 2 o 4 neuronas de motor y hacen falta {MINIMO}: no se escribe ninguna frase, sólo se describe."


# ---------------------------------------------------------------- leer: la regla
def dif(s, x, y):
    """x − y en la escala 0 a 1, y cuánto pesa en ella cada mezcla (y cada semilla de la referencia, si y son otras corridas).
    s es la red que no cambia, con promedio 1: ese promedio también es una medida y su error se cuenta."""
    v = x.mean() - y.mean(); a = x - x.mean() - v * (s - 1); y = y - y.mean(); return (v, a - y, None) if len(y) == len(x) else (v, a, y)


def junta(L):
    """La misma diferencia, promediada entre robots. Primero se promedia lo que pesa cada mezcla: son las mismas 40 en todos, y una mezcla mala en varios robots no puede contar como si fueran varias."""
    n = len(L); return sum(d[0] for d in L) / n, sum(d[1] for d in L) / n, None if L[0][2] is None else sum(d[2] for d in L) / n


@functools.lru_cache(None)
def cuantil(gl, nivel):
    from scipy.stats import t
    return float(t.ppf(.5 + nivel / 200, gl))


def inter(d, nivel):
    """(valor, abajo, arriba) en puntos de 0 a 100, con el intervalo de «nivel» %."""
    P = [(x.var(ddof=1) / len(x), len(x) - 1) for x in d[1:] if x is not None]; e2 = sum(p for p, _ in P)
    e = cuantil(round(e2 ** 2 / sum(p ** 2 / g for p, g in P), 1), nivel) * e2 ** .5 if e2 > 0 else 0; return 100 * d[0], 100 * (d[0] - e), 100 * (d[0] + e)


@functools.lru_cache
def sin_robot():
    """{tamaño: parte de la corrida que la red de cada una de las 40 mezclas pasa sana en NEAT sin robot}. Es de antes de correr; se comprueba que no haya cambiado."""
    import numpy as np
    f = next((x for x in ("data/prediccion/robots_sin_robot.csv", "logs/trabajo/robots/sin_robot/prediccion_por_mezcla.csv") if os.path.exists(x)), None); W = collections.defaultdict(dict)
    if not f or hashlib.md5(open(f, "rb").read()).hexdigest() != MD5_SIN_ROBOT: sys.exit(f"falta la cuenta sin robot de antes de correr, o cambió (data/prediccion/robots_sin_robot.csv, md5 {MD5_SIN_ROBOT})")
    for x in csv.DictReader(open(f)): W[x["tamano"]][x["mezcla"]] = float(x["corrida_sana"])
    return {t: np.array([v[m] for m in MZ]) for t, v in W.items() if set(MZ) <= set(v)}


def rho(x, y):
    """Correlación de rangos en la última dimensión (0 si algo no varía)."""
    import numpy as np
    from scipy.stats import rankdata
    x, y = (rankdata(z, axis=-1) for z in (x, y)); x, y = (z - z.mean(-1, keepdims=True) for z in (x, y))
    d = np.sqrt((x * x).sum(-1) * (y * y).sum(-1)); return np.divide((x * y).sum(-1), d, out=np.zeros(d.shape), where=d > 0)


def cuentas(T, S, W=None, sorteos=4000):
    """Todo lo que pide la regla, en puntos de 0 a 100. S = robots que deciden. W = cuenta sin robot. No imprime nada."""
    import numpy as np
    N, x, R = {}, {}, dict(S=S)
    for r, t in T.items():
        if not entra(t): continue
        A = {b: v for b, v in t.items() if isinstance(v, dict)}; f = t["fija"]
        n, e = ({b: (v[c] - t["piso"]) / (t["sana"][c].mean() - t["piso"]) for b, v in A.items()} for c in ("nivel", "examen")); N[r] = n; p = inter(dif(n["sana"], n["sana"], n["fija"]), 99)
        x[r] = dict(pierde=p, caro=p[0] >= CARO and p[1] > 0, limite=LIMITE[0] <= p[0] < LIMITE[1], gana=p[2] < 0, mitad=t["mitad"], tarda=t["mitad"] > ROB[r].tarda,
                    con={b: 100 * (1 - v.mean()) for b, v in n.items()}, bajo={b: 100 * (v < .5).mean() for b, v in n.items()}, evita={b: inter(dif(n["sana"], n[b], n["fija"]), 95) for b in ("ap", "q") if b in n},
                    examen=inter(dif(e["sana"], e["sana"], e["fija"]), 99), sueltos=100 * f["sueltos"].mean(), llenas=100 * (f["ocultas"] > 32).mean())

    def prom(a, b, nivel): return inter(junta([dif(N[r]["sana"], N[r][a], N[r][b]) for r in S]), nivel)

    R.update(rob=x, K=[r for r in S if x[r]["caro"]], tardan=[r for r in S if x[r]["tarda"]], media=prom("sana", "fija", 95))
    hay = [b for b in ("ap", "q") if all(b in N[r] for r in S)]; R["aos"] = {b: {c: prom(b, c, 97.5) for c in ("fija", *REFS)} for b in hay}                  # 97.5 %: es la misma pregunta dos veces
    if len(hay) == 2: R["q_ap"] = prom("q", "ap", 95)
    if W:                                                                        # ¿qué mezclas?: los robots de la primera tanda; se sortean las mismas mezclas en todos
        Q = [r for r in (*S, CONTRASTE) if r in N]; X, Y = np.array([W[ROB[r].tamano] for r in Q]), np.array([N[r]["fija"] for r in Q]); j = np.random.default_rng(64).integers(0, len(MZ), (sorteos, len(MZ)))
        R["mezclas"] = (float(rho(X, Y).mean()), *map(float, np.percentile(rho(X[:, j], Y[:, j]).mean(0), [2.5, 97.5]))); R["orden"] = {r: float(rho(W[ROB[r].tamano], N[r]["fija"])) for r in N}
    return R


def y_(L):
    """«A, B y C»."""
    L = [ROB[r].nombre for r in L]; return ", ".join(L[:-1]) + ((" e " if L[-1][0] == "I" else " y ") if L[:-1] else "") + L[-1]


def pts(x): return "{} [{}, {}]".format(*(f"{round(v)}" for v in x))


def frase_robots(R):
    """¿A quién le pasa? Cuenta a cuántos robots de 2 o 4 neuronas de motor les cuesta caro."""
    S, K, X, tar, con = R["S"], R["K"], R["media"][0], R["tardan"], R["rob"].get(CONTRASTE); n, k = len(S), len(K); no = [r for r in S if r not in K]
    pu = f" A Pusher, que tiene 14, también (pierde {round(con['pierde'][0])})" if con and con["caro"] else ""
    if k >= 3:
        t = f"Lo del doble péndulo no es una casualidad: a {k} de {n} robots nuevos con 2 o 4 neuronas de motor ({y_(K)}) también les cuesta caro elegir mal los operadores. Los {n} pierden en promedio {round(X)} de cada 100 puntos."
        if pu: return t + pu + ": contar neuronas de motor no dice a quién le pasa."
        return t + (f" A Pusher, que tiene 14, no (pierde {round(con['pierde'][0])}). Contar neuronas de motor lo anticipó en {k + 1} de {n + 1} robots." if con else "")
    if k:
        t = f"Elegir mal los operadores {'le cuesta' if k == 1 else 'les cuesta'} caro a {k} de {n} robots nuevos con 2 o 4 neuronas de motor ({y_(K)}); a los otros ({y_(no)}), no.{pu + '.' if pu else ''} Contar neuronas de motor no basta para anticiparlo."
        return t + (f" {'Le pasa justo al que tarda' if k == 1 else 'Les pasa justo a los que tardan'} en aprenderse: es una pista nueva, no una prueba." if set(K) == set(tar) else "")
    t = f"En {n} robots nuevos con 2 o 4 neuronas de motor, elegir mal los operadores cuesta poco: {max(round(X), 0)} de cada 100 puntos en promedio.{pu + '.' if pu else ''}"
    return t + (" Lo del doble péndulo es la excepción." if len(tar) >= 3 else f" No alcanza para decir que el doble péndulo sea la excepción: {n - len(tar)} de {n} se aprenden antes de que se les suelten los sensores.")


def frase_aos(R, b):
    """¿Ayuda ahí el AOS sin estado (AP), o el AOS con estado (Q-learning)? En el promedio de todos los robots que deciden, sin elegir ninguno."""
    a, M, n = R["aos"][b], R["media"], len(R["S"]); e = a["fija"]; riv = [NOM[c] for c in REFS if a[c][1] <= 0]; t = f"En esos {n} robots, {NOM[b]} "
    if e[2] < 0: return t + f"rinde menos que la mezcla con que partió: {pts(e)} puntos."
    if e[1] <= 0: return f"En esos {n} robots no se ve que {NOM[b]} evite el daño: {pts(e)} puntos."
    if M[1] <= 0: return t + f"rinde {pts(e)} puntos más que la mezcla con que partió, pero en promedio no había daño que evitar."
    t += f"evita parte del daño: {pts(e)} de los {round(M[0])} puntos que se pierden en promedio, sin tener que saber de antemano que conviene no tocar la red. "
    return t + ("También rinde más que repartir parejo y que las tasas estándar de NEAT: ahí vale la pena." if not riv else f"Pero no se ve que supere a {' ni a '.join(riv)}: frente a eso no se puede decir que valga la pena.")


def frases(R):
    """Todo lo que se escribe. Son las mismas frases de la sección 64."""
    F = [frase_robots(R)]; ay = [r for r in R["rob"] if R["rob"][r]["gana"] and r in NUEVOS]
    if ay: F.append(f"En {y_(ay)}, cambiar la red ayuda: una mezcla cualquiera rinde más que la red que no cambia.")
    F += [frase_aos(R, b) for b in R["aos"]]
    if "q_ap" in R:
        v = R["q_ap"]; que = "rinde más que el" if v[1] > 0 else "rinde menos que el" if v[2] < 0 else "hace lo mismo que el" if v[1] > -10 and v[2] < 10 else "no se distingue del"
        F.append(f"El AOS con estado (Q-learning) {que} AOS sin estado (AP): {pts(v)} puntos.")
    if "mezclas" in R:
        v = R["mezclas"]; que = "Sin correr el robot se puede anticipar en parte qué mezclas son malas" if v[1] > 0 else "La cuenta sin robot no sirvió para anticipar qué mezclas son malas"
        F.append(f"{que}: correlación de rangos {v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}].")
    return F


def con61(R):
    """Lo que se escribe al juntarla con la sección 61: (si ahí perder sensores es parte de la causa, si no queda probado)."""
    k = len(R["K"]); aguantan = "en el doble péndulo perder sensores es parte de la causa; otros robots con pocas neuronas de motor aguantan"
    if k >= 3: return "con pocas neuronas de motor es fácil perder sensores, y eso hunde a la red", "les pasa a varios robots con pocas neuronas de motor; no sabemos si es por los sensores"
    if k: return aguantan, "les pasa a algunos robots con pocas neuronas de motor y a otros no; no sabemos por qué"
    return aguantan, "el doble péndulo es la excepción, y la causa no está probada" if len(R["tardan"]) >= 3 else "sólo se ha visto en el doble péndulo, y la causa no está probada"


def tabla(cab, F):
    """Imprime una tabla alineada; «|» separa los dos renglones de un encabezado."""
    C = list(zip(*[(c.split("|") + [""])[:2] for c in cab])); an = [max(len(f[i]) for f in (*C, *F)) for i in range(len(cab))]; print()
    for f in (*C, *F): print("  " + "   ".join(x.rjust(a) if i else x.ljust(a) for i, (x, a) in enumerate(zip(f, an))).rstrip())
    print()


def leer(f, parcial=False):
    import textwrap
    T, lista, cal, mal = carga(f); S, fuera, no = deciden(T, lista)

    def di(*t): print(textwrap.fill(" ".join(t), 165, initial_indent="  ", subsequent_indent="    "))

    def sn(b): return "sí" if b else "no"

    if parcial or mal or not S:
        print(f"Lanzados: {y_(lista)}. Completos: {y_([r for r in ROB if r in T]) if T else 'ninguno'}."); why = "; ".join(mal) or no
        if parcial and not why: print("No falta nada de la primera tanda: ya se puede leer."); return
        sys.exit(f"Todavía no se lee: {why}")
    R = cuentas(T, S, sin_robot()); x = R["rob"]; orden = sorted(x, key=lambda r: (ROB[r].motores, -x[r]["pierde"][0])); pri = [r for r in (*S, CONTRASTE) if r in x]; Z = [(r, x[r], ROB[r]) for r in orden]
    print("¿A QUÉ ROBOTS LES CUESTA CARO ELEGIR MAL LOS OPERADORES? (sección 64)")
    di("0 = robot sin evolucionar; 100 = la red que no cambia: la misma mezcla sin los cinco operadores que cambian la red. Se mide el nivel de la población al final de media corrida, con 40 mezclas al azar.",
       "Cuesta caro: se pierden 30 puntos o más, con el intervalo de 99 % entero sobre 0.")
    print("\n¿QUIÉN ENTRA?")
    for l in cal: di("Calibración.", l)
    di(f"Deciden la frase: {y_(S)}." + (f" No entran, porque la red que no cambia no se separa del robot sin evolucionar: {y_(fuera)}." if fuera else ""))
    tabla(["", "neuronas|de motor", "se pierde con una|mezcla cualquiera", "¿cuesta|caro?", "según contar|motores", "según la|apuesta", "evita el AOS|sin estado (AP)", "evita el AOS con|estado (Q-learning)", ""],
          [[b.nombre, str(b.motores), pts(q["pierde"]), sn(q["caro"]) + (", al límite" if q["limite"] else ""), sn(b.motores <= 4) if r in NUEVOS else "", str(b.apuesta or ""),
            *(pts(q["evita"][c]) if c in q["evita"] else "-" for c in ("ap", "q")), "" if r in pri else "(no cambia la frase)"] for r, q, b in Z])
    print("QUÉ SE ESCRIBE")
    for t in [no] if no else [*frases(R), "Junto con la sección 61. Si ahí perder sensores es parte de la causa: «{}». Si no queda probado: «{}».".format(*con61(R))]: di("•", t)
    print("\nSIEMPRE AL LADO"); corte = [sum(x[r]["pierde"][0] >= c and x[r]["pierde"][1] > 0 for r in S) for c in LIMITE]
    di(f"Los {len(S)} que deciden pierden en promedio {pts(R['media'])} puntos (intervalo de 95 %). Con el corte en 20 les cuesta caro a {corte[0]}; en 40, a {corte[1]}.")
    di("Quien ya sabe que no conviene tocar la red no necesita el AOS sin estado (AP) ni el AOS con estado (Q-learning): la red que no cambia es el 100 de la escala.")
    for b, a in R["aos"].items(): di(f"{NOM[b][3:]} contra repartir parejo {pts(a['parejo'])}; contra las tasas estándar {pts(a['estandar'])} (intervalos de 97.5 %).")
    di(f"¿Qué anticipa mejor? Contar neuronas de motor acierta en {sum(x[r]['caro'] == (ROB[r].motores <= 4) for r in pri)} de {len(pri)}; mirar si tarda en aprenderse, en",
       f"{sum(x[r]['caro'] == x[r]['tarda'] for r in pri)}, pero para eso hay que correr la red que no cambia.")
    di("Tener pocas neuronas de motor, ser un robot chico y equilibrar algo van juntos: esto dice si contar sirve para anticipar, no que las neuronas de motor sean la causa. La red que no cambia recibe además más",
       "cambios de pesos y de neurona: cerca de 1.7 veces los de la mezcla completa. Todo es con 20 redes por población y media corrida.")
    tabla(["se pierde con", "una mezcla|cualquiera", "AOS sin|estado (AP)", "AOS con estado|(Q-learning)", "repartir|parejo", "las tasas|estándar", "una mezcla cualquiera,|según el examen", "corridas bajo la mitad, de 100: red|que no cambia, mezcla cualquiera, AP"],
          [[b.nombre, *(f"{q['con'][c]:.0f}" if c in q["con"] else "-" for c in ("fija", "ap", "q", "parejo", "estandar")), pts(q["examen"]), ", ".join(f"{q['bajo'][c]:.0f}" for c in ("sana", "fija", "ap"))] for r, q, b in Z])
    tabla(["¿por qué?", "sensores sueltos|al final, de 100", "corridas con más de|32 ocultas, de 100", "la red que no cambia pasa|la mitad en la generación", "sin robot, 10 % de sueltos|en la generación", "¿tarda?", "orden de|las mezclas"],
          [[b.nombre, f"{q['sueltos']:.0f}", f"{q['llenas']:.0f}", f"{q['mitad']:.0f}", str(b.tarda), sn(q["tarda"]), f"{R['orden'][r]:+.2f}"] for r, q, b in Z])


# ---------------------------------------------------------------- figura
def figura(f, sal, nota=""):
    """Una fila por robot, agrupadas por neuronas de motor: lo que se pierde con una mezcla cualquiera, y con esa mezcla y el AOS sin estado (AP) o el AOS con estado (Q-learning)."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    INK, TXT, BG, LIN, UNE, GRI = "#14213D", "#4A5568", "#F7F6F2", "#DDDFDB", "#C3C8CE", "#8A93A0"; COL = dict(ap="#D9661F", q="#2A5FA5"); X0 = .024
    T, lista, _, mal = carga(f); S, _, no = deciden(T, lista)
    if mal or not S: sys.exit(f"No se dibuja: {'; '.join(mal) or no}")
    x = cuentas(T, S)["rob"]; P = {r: q["con"] for r, q in x.items()}; vieja = [r for r in CONOCIDOS if r not in P]; P.update({r: dict(fija=OTRA_VARA[r]) for r in vieja})
    hay = [b for b in ("ap", "q") if any(b in P[r] for r in x)]; V = [v for p in P.values() for b, v in p.items() if b in ("fija", *hay)]; a0, a1 = min(0, *V) - 5, max(100, *V) + 5; G = sorted({ROB[r].motores for r in P})
    plt.rcParams.update({"font.family": "Liberation Sans", "text.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
    alto = .43 * (.95 * len(P) + .95 * len(G)) + 2.85; fig, ax = plt.subplots(figsize=(11.4, alto)); izq, der = .235, .97; fig.subplots_adjust(left=izq, right=der, top=1 - 1.72 / alto, bottom=1.08 / alto)
    lado = ax.get_yaxis_transform(); x0 = (X0 - izq) / (der - izq); y = 0
    for m in G:
        ax.plot([x0, 1], [.5 - y] * 2, color=LIN, lw=1, clip_on=False, zorder=1, transform=lado); ax.text(x0, -y, f"{m} neuronas de motor", fontsize=12.5, va="center", transform=lado); y += .95
        for r in sorted((r for r in P if ROB[r].motores == m), key=lambda r: -P[r]["fija"]):
            p = P[r]; M = p["fija"]; o = [p[b] for b in hay if b in p]; caro = r in x and x[r]["caro"]; derecha = not o or M >= max(o)
            ax.text(-.018, -y, ROB[r].nombre + (" *" if r in CONOCIDOS else ""), ha="right", va="center", fontsize=14, color=INK, fontweight="bold" if caro else "normal", transform=lado)
            if o: ax.plot([min(M, *o), max(M, *o)], [-y] * 2, color=UNE, lw=3, solid_capstyle="round", zorder=2)
            ax.plot(M, -y, "o", ms=13, color=BG if r in vieja else GRI, mec=GRI if r in vieja else BG, mew=2, zorder=4)
            ax.annotate(f"{M:.0f}", (M, -y), xytext=(11 if derecha else -11, 0), textcoords="offset points", ha="left" if derecha else "right", va="center", fontsize=12.5, color=INK, zorder=3,
                        bbox=dict(boxstyle="square,pad=.12", fc=BG, ec="none"))
            for b in hay:
                if b in p: ax.plot(p[b], -y, "o", ms=13, color=COL[b], mec=BG, mew=2, zorder=5)
            y += .95
    fin = .45 - y; ax.plot([CARO] * 2, [fin, .5], color=INK, lw=1.4, ls=(0, (4, 3)), zorder=1); ax.text(CARO, .62, f"desde aquí cuesta caro: {CARO}", ha="center", va="bottom", fontsize=12, color=INK)
    for v in range(0, 101, 20): ax.plot([v, v], [fin, .5], color=LIN, lw=.9, zorder=0)
    ax.set_xlim(a0, a1); ax.set_ylim(fin, .5); ax.set_yticks([]); ax.set_xticks(range(0, 101, 20), ["0\nno se pierde nada", "20", "40", "60", "80", "100\nse pierde todo"]); ax.tick_params(length=0, labelsize=12.5, labelcolor=TXT, pad=5)
    for s in ax.spines.values(): s.set_visible(False)
    fig.text(X0, 1 - .34 / alto, "¿A qué robots les cuesta caro elegir mal los operadores?", fontsize=20, color=INK, fontweight="bold", va="center")
    fig.text(X0, 1 - .70 / alto, nota or "Cuánto del nivel se pierde al partir de una mezcla de operadores al azar. Promedio de 40 mezclas; media corrida, 20 redes.", fontsize=13, va="center", color=INK if nota else TXT, fontweight="bold" if nota else "normal")
    h = X0 + .008; yl = 1 - 1.08 / alto; ren = fig.canvas.get_renderer()
    for c, t in ((GRI, "una mezcla cualquiera"), *((COL[b], f"la misma, con {NOM[b]}") for b in hay)):
        fig.lines.append(plt.Line2D([h], [yl], marker="o", ms=12, color=c, mec=BG, mew=1.5, transform=fig.transFigure)); z = fig.text(h + .014, yl, t, fontsize=13, va="center"); h = z.get_window_extent(ren).x1 / fig.bbox.width + .034
    pie = ["En negrita, a los que les cuesta caro."] if any(q["caro"] for q in x.values()) else []; pie += ["* Ya medidos antes." + (" Marca vacía: contra su mejor mezcla conocida, porque ahí falta correr la red que no cambia." if vieja else "")]
    fig.text(X0, .24 / alto, " ".join(pie), fontsize=11.5, va="center"); os.makedirs(os.path.dirname(sal) or ".", exist_ok=True); fig.savefig(sal, dpi=130); plt.close(fig); print(f"-> {sal}")


# ---------------------------------------------------------------- ensayo, con datos inventados
def inventa(g, fija, ap=10, parejo=30, estandar=30, q=None, tardan=(), calza=.95, des=.27, robots=(*DECIDEN, CONTRASTE), W=None):
    """Una tabla como la que devuelve carga(). Cada parámetro son los puntos que se pierden de verdad: un número para todos los robots o {robot: número}. Una corrida queda abajo, cerca del piso, o arriba.
    Las mezclas malas son en parte las mismas en todos los robots; «calza», cuánto se parecen a las que anuncia la cuenta sin robot. Con 0.95 el doble péndulo inventado da lo que el de verdad se le acerca."""
    import statistics
    import numpy as np
    inv, comun, T, W = statistics.NormalDist().inv_cdf, g.standard_normal(40), {}, W or sin_robot()
    for r in robots:
        w = np.argsort(np.argsort(W[ROB[r].tamano] + 1e-9 * g.standard_normal(40))); w = (w - w.mean()) / w.std(); buena = calza * w + (1 - calza ** 2) ** .5 * comun; piso = ROB[r].quieto

        def brazo(p, n=40):
            p = (p.get(r, 0) if isinstance(p, dict) else p) / 100; b = min(max(p / .93, 0), .97); u = g.standard_normal(n); l = .75 * buena + .66 * u if n == 40 else u
            x = np.where(l < inv(b), .07 + .08 * g.standard_normal(n), (1 - p - .07 * b) / (1 - b) + .2 * g.standard_normal(n)) if b > 0 else 1 - p + des * g.standard_normal(n)
            return dict(nivel=piso + 100 * x, examen=piso + 100 * (x + .05 * g.standard_normal(n)), sueltos=np.clip(p + .1 * g.standard_normal(n), 0, 1), ocultas=g.integers(0, 80, n).astype(float))

        T[r] = dict(sana=brazo(0), fija=brazo(fija), ap=brazo(ap), parejo=brazo(parejo, 20), estandar=brazo(estandar, 20), piso=piso, mitad=round(ROB[r].tarda * (3 if r in tardan else .3)))
        T[r]["sana"].update(sueltos=np.zeros(40), ocultas=np.zeros(40))
        if q is not None: T[r]["q"] = brazo(q)
    return T


def a_csv(T, f, lista):
    """La tabla inventada, escrita como la escribe «exportar»."""
    with open(f, "w", newline="") as o:
        o.write(f"# lista: {' '.join(lista)}\n"); w = csv.writer(o); w.writerow(CAMPOS)
        for r, t in T.items():
            i = collections.Counter()
            for b, m, s in (*esperadas(r), *(esperadas(r, True) if "q" in t else ())): w.writerow([r, b, m, s, *(f"{t[b][c][i[b]]:.6f}" for c in CAMPOS[4:8]), t["piso"], t["mitad"]]); i[b] += 1


def finge(raiz, r, k, d, te, gens, gan="28", **mal):
    """Carpeta inventada de una corrida, con el formato de neat_snn. mal: lo que se cambia a propósito para ver si «exportar» se da cuenta."""
    b, m, s = k; R = ROB[r]; D = f"{raiz}/{d}"; os.makedirs(D, exist_ok=True); p = mal.get("tasas") or partida(b, m); cambia = mal.get("cambia", b != "sana"); y = R.quieto

    def sale(n, t):
        with open(f"{D}/{n}", "w") as o: o.write(t)

    c = dict(env=R.entorno, selector={"ap": "ap", "q": "q"}.get(b, "static"), pop_size=20, generations=gens, seed=mal.get("seed", s), episodes_per_eval=4, test_every=te, reeval_top=10, i_max=gan,
             obs_norm=f"data/obsnorm/{R.entorno}_v2.txt", crossover_prob=0.75); sale("config.txt", "".join(f"{x}={v}\n" for x, v in c.items()))
    sale("gen.csv", "gen,evals,best_fit,mean_fit\n" + "".join(f"{g},0,{y + min(g, 20)},{y + (g > 0)}\n" for g in range(gens + 1)))
    sale("test.csv", "gen,best_fit,probe_gen_best,best_ever_fit,probe_best_ever\n" + "".join(f"{g},0,{y + s % 100 + g % 2},0,0\n" for g in range(te, gens + 1, te)))
    sale("ops.csv", "gen,op_id,op_name,prob,applied,improved\n" + "".join(f"{g},{i},{o},{p[i]:.6f},{int(g > 0 and (cambia or o not in RED))},0\n" for g in range(gens + 1) for i, o in enumerate(OPS)))
    n, E, M = R.entradas + R.motores, range(R.entradas), range(R.entradas, R.entradas + R.motores); nodos = [f"{i} 0 x" for i in E] + [f"{i} 2 x" for i in M] + ([f"{n} 1 x"] if b != "sana" else [])
    con = [f"0 {i} {o} {0 if i == 0 else 1.5} 1 {int(i != 1)}" for i in E for o in M]                     # la entrada 0 sin peso y la 1 apagada: dos sensores sueltos
    red = "\n".join([f"genome 0 {len(nodos)} {len(con)}", *nodos, *con]); sale("checkpoint.txt", f"neat_ckpt 1\n{mal.get('ultimo', gens)} 0\nrng 1\n" + "\n".join([red] * 21) + "\n")
    sale("generalization_reeval.txt", f"train_fitness=1\ntest_mean={y + s % 100}\n")


def ensayo(a):
    import contextlib, io, shutil, tempfile
    import numpy as np
    W = sin_robot(); malas = []; seis = (*DECIDEN, CONTRASTE); g = np.random.default_rng(2026); print("ENSAYO DE LA SECCIÓN 64, con datos inventados")

    def prueba(que, ok, x=""): malas.extend([] if ok else [que]); print(f"  {'bien' if ok else 'MAL '}  {que}{': ' + x if x else ''}")

    def corre(T, lista=seis): S, _, no = deciden(T, lista); return " ".join([*frases(R := cuentas(T, S, W, 400)), *con61(R)]) if S and not no else no

    def quien(*r, si=60, no=5, p=5): return {**{x: no for x in DECIDEN}, **{x: si for x in r}, CONTRASTE: p}

    def mudo(f, *x):
        """(¿terminó?, lo que imprimió)."""
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            try: f(*x); return True, s.getvalue()
            except SystemExit as e: return False, s.getvalue() + str(e)

    print("\n1. Cada frase, con datos en que la respuesta es clara")
    TRES, DOS = ("punto", "brazo", "reacher"), ("brazo", "reacher")
    for que, T, dice, calla in (
            ("les cuesta caro a los cinco y a Pusher no", dict(fija=quien(*DECIDEN), parejo=50, estandar=45), ["no es una casualidad: a 5 de 5", "lo anticipó en 6 de 6", "(AP) evita parte del daño", "ahí vale la pena", "se puede anticipar en parte qué mezclas", "eso hunde a la red"], ["Q-learning", "excepción"]),
            ("a los cinco y también a Pusher", dict(fija=quien(*DECIDEN, p=60)), ["a 5 de 5", "A Pusher, que tiene 14, también", "no dice a quién le pasa"], ["lo anticipó"]),
            ("a tres, los que tardan", dict(fija=quien(*TRES), tardan=TRES), ["a 3 de 5", "(Punto, Brazo y Reacher)"], ["justo"]),
            ("a dos, los que tardan", dict(fija=quien(*DOS), tardan=DOS), ["les cuesta caro a 2 de 5", "(Brazo y Reacher)", "(Carro con barra, InvertedPendulum y Punto), no", "no basta para anticiparlo", "justo a los que tardan", "a otros no; no sabemos por qué"], ["casualidad", "excepción"]),
            ("a dos, y tardan otros", dict(fija=quien("brazo", "ip"), tardan=("carro",)), ["(InvertedPendulum y Brazo)", "no basta"], ["justo"]),
            ("a uno, el que tarda, y a Pusher", dict(fija=quien("ip", p=60), tardan=("ip",)), ["le cuesta caro a 1 de 5", "Le pasa justo al que tarda", "A Pusher, que tiene 14, también (pierde"], []),
            ("a ninguno, y tres tardan", dict(fija=2, tardan=TRES), ["cuesta poco", "Lo del doble péndulo es la excepción", "el doble péndulo es la excepción, y"], ["No alcanza"]),
            ("a ninguno, y tardan dos", dict(fija=2, tardan=DOS), ["cuesta poco", "No alcanza para decir", "3 de 5 se aprenden antes", "sólo se ha visto en el doble péndulo"], ["es la excepción"]),
            ("con la mezcla cualquiera se gana", dict(fija=quien(no=-60, p=-60)), ["cambiar la red ayuda", "cuesta poco: 0 de"], ["evita parte"]),
            ("el AOS sin estado (AP) no evita nada", dict(fija=40, ap=40), ["no se ve que el AOS sin estado (AP) evite el daño"], ["vale la pena"]),
            ("el AOS sin estado (AP) daña", dict(fija=20, ap=60), ["(AP) rinde menos que la mezcla con que partió"], ["vale la pena"]),
            ("repartir parejo lo iguala", dict(fija=60, ap=20, parejo=15, estandar=60), ["evita parte del daño", "no se ve que supere a repartir parejo:"], ["ahí vale la pena"]),
            ("las dos referencias lo igualan", dict(fija=60, ap=20, parejo=15, estandar=15), ["a repartir parejo ni a las tasas estándar de NEAT"], ["ahí vale la pena"]),
            ("el AOS con estado hace lo mismo que el AOS sin estado", dict(fija=60, ap=0, q=0, des=.1), ["(Q-learning) evita parte del daño", "(Q-learning) hace lo mismo que el AOS sin estado (AP)"], []),
            ("el AOS con estado rinde más", dict(fija=60, ap=50, q=5), ["(Q-learning) rinde más que el AOS sin estado (AP)"], []),
            ("el AOS con estado rinde menos", dict(fija=60, ap=5, q=50), ["(Q-learning) rinde menos que el AOS sin estado (AP)"], []),
            ("las mezclas malas son otras", dict(fija=60, calza=-.6), ["no sirvió para anticipar qué mezclas"], ["se puede anticipar en parte"])):
        t = corre(inventa(g, W=W, **T)); f = [f"falta «{x}»" for x in dice if x not in t] + [f"sobra «{x}»" for x in calla if x in t]; prueba(que, not f, "; ".join(f))
    TT = [corre(inventa(g, fija=f, ap=x, q=x, W=W)) for f in (0, 60) for x in (5, 60)]; prueba("ninguna frase dice «AOS» sin decir cuál", not any(re.search(r"\bAOS\b(?! sin estado| con estado)", t) for t in TT))

    print("\n2. Cuándo se niega a leer")
    with tempfile.TemporaryDirectory() as tmp:
        f = tmp + "/t.csv"

        def lee(T, lista=seis, cambia=None, parcial=False):
            """Lo que dice «leer» con esa tabla."""
            a_csv(T, f, lista); L = open(f).read().split("\n"); open(f, "w").write("\n".join(cambia(L) if cambia else L)); return mudo(leer, f, parcial)

        def ruido(*r): return {x: {**v, "sana": {**v["sana"], "nivel": v["piso"] + 40 * np.random.default_rng(1).standard_normal(40)}} if x in r else v for x, v in T.items()}

        T = inventa(g, 60, q=10, W=W); ok, todo = lee(T); prueba("tabla completa: lee, con las tablas y las frases", ok and all(x in todo for x in ("QUÉ SE ESCRIBE", "a 5 de 5", "SIEMPRE AL LADO", "Junto con la sección 61", "¿por qué?")))
        dos = ("ip", "carro"); sin = {r: v for r, v in T.items() if r != "brazo"}; menos = {r: v for r, v in T.items() if r not in dos}
        for que, x, dice in (("falta una corrida", (T, seis, lambda L: L[:9] + L[10:]), "159 de 160"), ("una corrida repetida", (T, seis, lambda L: L[:9] + L[8:]), "corrida repetida"),
                             ("un dato vacío", (T, seis, lambda L: [*L[:9], re.sub(r"(,\d{4}),[^,]+,", r"\1,,", L[9], count=1), *L[10:]]), "dato vacío"), ("un robot lanzado que no ha terminado", (sin, seis), "falta terminar Brazo"),
                             ("la red que no cambia no se separa del piso en dos robots", (ruido(*dos), seis), "antes hay que correr Swimmer"), ("dos robots no pasaron la calibración", (menos, [*menos]), "antes hay que correr Swimmer")):
            ok, t = lee(*x); prueba(que, not ok and dice in t and "pierde" not in t, "" if dice in t else t[-160:])
        ok, t = lee({r: v if r == "ip" else {b: x for b, x in v.items() if b != "q"} for r, v in T.items()}); prueba("el AOS con estado (Q-learning) completo en un solo robot: todavía no se muestra", ok and "Q-learning) evita" not in t and "contra repartir parejo" in t and "AOS con estado (Q-learning) contra" not in t)
        ok, t = lee(sin, seis, None, True); prueba("con --parcial no muestra resultados", not ok and "falta terminar Brazo" in t and "pierde" not in t)
        S7 = {**menos, **inventa(g, 60, W=W, robots=("swimmer",))}; ok, t = lee(S7, [*S7]); prueba("si faltan dos, Swimmer entra a decidir", ok and "a 4 de 4" in t and "Brazo, Reacher y Swimmer." in t)
        S5 = {r: v for r, v in S7.items() if r != "punto"}; ok, t = lee(S5, [*S5]); prueba("si ni con Swimmer hay cuatro, describe y no escribe frases", ok and "no se escribe ninguna frase" in t and "casualidad" not in t)
        con = {r: {b: v for b, v in x.items() if b not in REFS} for r, x in inventa(g, 60, W=W, robots=CONOCIDOS).items()}; T8 = {**T, **inventa(g, 60, W=W, robots=("swimmer", "cheetah")), **con}; ok, t = lee(T8, NUEVOS)
        fr = [x.split("QUÉ SE ESCRIBE")[1].split("SIEMPRE")[0] if "QUÉ SE ESCRIBE" in x else "" for x in (t, todo)]; prueba("la segunda tanda agrega filas y no cambia las frases", ok and fr[0] == fr[1] and "Walker2d" in t)

        print("\n3. Escribir y exportar, con carpetas inventadas"); ci, su = tmp + "/data/ciclo", tmp + "/data/suite"; os.makedirs(su); E = esperadas("punto", base=99100); k = ("sana", "m003", 99103)
        open(su + "/ganancia_punto.txt", "w").write("28\n"); open(su + "/regla_punto.txt", "w").write("punto: SIRVE | medida: nivel al final\n")
        for x in (["punto"], ["--qsana", "--selector q", "punto"], ["--conocidos"]): mudo(escribe, ["--carpeta", ci, *x])
        L = [l.split(" | ") for l in open(ci + "/ROBOTS_punto.txt") if l[0] != "#"]; pide = {(x[0], int(re.search(r"\{s\+(\d+)\}", x[1])[1])) for x in L}
        prueba("«escribe» pide las mismas 160 corridas que espera «exportar»", len(L) == 160 and pide == {(d.split("/")[-2], x[2] - 99100) for x, d in E.items()})
        L = [l.split(" | ")[0] for l in open(ci + "/ROBOTSsana.txt") if l[0] != "#"]; prueba("y en los conocidos, las 40 de la red que no cambia", {f"{m}/s801" for m in L} == {"/".join(d.split("/")[-2:]) for x, d in esperadas("idp").items() if x[0] == "sana"})
        prueba("«escribe» se niega si falta la calibración", all("falta" in impide(r) for r in NUEVOS if not os.path.exists(f"data/suite/ganancia_{r}.txt")))
        for x, d in E.items(): finge(tmp + "/runs", "punto", x, d, 1, 50)

        def exporta(): return mudo(exportar, ["--raiz", tmp + "/runs", "--salida", f, "--datos", tmp + "/data", "--te", "1", "--gens", "50", "--base", "99100"])[1]

        t = exporta(); T, lista, cal, mal = carga(f); p = T.get("punto")
        prueba("160 carpetas buenas: entran todas, con los valores que tienen", bool(p) and not mal and lista == ["punto"] and cal == ["punto: SIRVE | medida: nivel al final"] and "punto, AOS con estado (Q-learning): 0 de 40" in t and "idp: 0 de 120" in t
               and abs(p["fija"]["nivel"][4] - (ROB["punto"].quieto + 5 + 8 / 16)) < 1e-5 and (p["fija"]["sueltos"][0], p["fija"]["ocultas"][0], p["sana"]["ocultas"][0], p["mitad"]) == (.25, 1, 0, 10))
        for que, m, dice in (("otra semilla", dict(seed=7), "seed=7"), ("otras tasas", dict(tasas=UNI), "otras tasas"), ("la red que no cambia cambió", dict(cambia=True), "operadores que cambian la red"), ("no llegó al final", dict(ultimo=49), "generación 49"), ("otra ganancia", dict(gan="40"), "i_max=40")):
            finge(tmp + "/runs", "punto", k, E[k], 1, 50, **m); t = exporta(); prueba("se da cuenta: " + que, dice in t and "159 de 160" in t and not carga(f)[0])
        shutil.rmtree(f"{tmp}/runs/{E[k]}"); t = exporta(); prueba("una corrida sin terminar deja fuera a todo el robot", "faltan 1 de sana" in t and not carga(f)[0])

        print("\n4. Con qué frecuencia dice cada cosa, de cada 100 pruebas inventadas"); apu = {r: ROB[r].apuesta for r in seis}; vmed = sum(apu[r] for r in DECIDEN) / 5

        def cien(c, n=600, w=(), **p): return 100 * np.mean([c(cuentas(T, [r for r in DECIDEN if r in T], *w)) for T in (inventa(g, W=W, **p) for _ in range(n))], axis=0)

        u = {p: float(cien(lambda R: len(R["K"]) / 5, 160, fija=p)) for p in (0, 10, 17, 23, 30, 35, 40, 50)}
        prueba("un robot cuenta como «cuesta caro» según lo que pierde de verdad", u[10] <= 2 and u[17] <= 8 and u[40] >= 80 and u[50] >= 97, "; ".join(f"si pierde {k}, {v:.0f}" for k, v in u.items()))
        v = float(cien(lambda R: np.mean([R["rob"][r]["pierde"][1] <= 40 <= R["rob"][r]["pierde"][2] for r in DECIDEN]), 300, fija=40)); prueba("  el intervalo de 99 % de un robot contiene al verdadero", v >= 97.5, f"{v:.1f}")

        def tres(R): k = len(R["K"]); return [k == 0, 1 <= k <= 2, k >= 3, R["aos"]["ap"]["fija"][1] > 0, R["media"][1] <= vmed <= R["media"][2]]

        for que, p, ok in (("si pierden lo que se anuncia contando (60, 60, 40, 40, 40)", dict(carro=60, ip=60, punto=40, brazo=40, reacher=40, pusher=10), lambda v: v[2] > 95), ("con lo que apostamos (20, 5, 15, 35, 30)", apu, lambda v: v[4] >= 91),
                           ("si todos pierden 10", 10, lambda v: v[2] == 0), ("si todos pierden 17, como Hopper y Walker2d", 17, lambda v: v[2] <= 2)):
            v = cien(tres, fija=p, ap=16); prueba(que, ok(v), f"les cuesta caro a ninguno {v[0]:.0f}, a uno o dos {v[1]:.0f}, a tres o más {v[2]:.0f}; «el AOS sin estado (AP) evita parte del daño», si con él se pierden 16, {v[3]:.0f}")
            if p is apu: print(f"        (el intervalo de 95 % del promedio contiene al verdadero {v[4]:.0f} veces: es ancho a propósito, porque también cuenta que las mezclas podrían haber sido otras)")
        v = float(cien(lambda R: R["aos"]["ap"]["fija"][1] > 0, fija=30, ap=30)); prueba("falso sí: «evita parte del daño» cuando no evita nada", v <= 3, f"{v:.1f} (se espera 1.2)")
        v = float(cien(lambda R: min(R["aos"]["ap"][c][1] for c in REFS) > 0, fija=60, ap=30, parejo=30, estandar=60)); prueba("falso sí: «ahí vale la pena» cuando repartir parejo rinde lo mismo", v <= 3, f"{v:.1f} (se espera 1.2)")
        for que, c, ok in (("falso sí: «se puede anticipar qué mezclas» cuando la cuenta sin robot no sabe nada", 0, lambda v: v <= 6), ("lo mismo cuando sabe tanto como en el doble péndulo", .95, lambda v: v >= 80)):
            v = float(cien(lambda R: R["mezclas"][1] > 0, 300, (W, 300), fija=apu, calza=c)); prueba(que, ok(v), f"{v:.0f}")
        if a:
            T = inventa(np.random.default_rng(12), dict(carro=48, ip=12, punto=22, brazo=58, reacher=37, pusher=9), ap=dict(carro=21, ip=9, punto=16, brazo=24, reacher=14, pusher=13), q=dict(carro=15, ip=6, punto=12, brazo=17, reacher=19, pusher=11), W=W)
            a_csv(T, f, seis); figura(f, a[0] + "/figura_ensayo.png", "DATOS INVENTADOS: así se verá la figura cuando la prueba termine.")
    print(f"\n{'TODO BIEN' if not malas else f'{len(malas)} COSAS MAL: ' + '; '.join(malas)}"); return len(malas) > 0


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); a = sys.argv[1:]; que = a.pop(0) if a else ""; tab = next((x for x in a if x.endswith(".csv")), "results/robots_nuevos.csv")
    if que == "escribe": escribe(a)
    elif que == "exportar": exportar(a)
    elif que == "leer": leer(tab, "--parcial" in a)
    elif que == "figura": figura(tab, next((x for x in a if x.endswith(".png")), "results/figs_azar100/robots_nuevos.png"))
    elif que == "ensayo": sys.exit(ensayo(a))
    else: sys.exit(__doc__)
