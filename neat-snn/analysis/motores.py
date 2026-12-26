#!/usr/bin/env python3
"""¿El péndulo se hunde porque cada sensor cuelga de sólo dos neuronas de motor? Aplica la regla de docs/metodologia-aos.md, sección 61, escrita antes de lanzar sus 600 corridas.

  python3 analysis/motores.py exportar                en mullo (sólo biblioteca estándar, 8 procesos): results/motores.csv, una fila por corrida terminada
  python3 analysis/motores.py leer [archivo.csv]      en el notebook: comprobaciones, los cinco puntos de la regla y qué se escribe. Se niega si falta alguna de las 880 corridas
  python3 analysis/motores.py leer --parcial          sólo dice cuántas faltan; no muestra ningún resultado

Las 880 son las 600 nuevas y 280 sin cambio que ya estaban (sección 34): las cien mezclas con las semillas 801 y 802, y repartir parejo y Optuna con 801 a 840.
A = más neuronas de motor (seis: x3; doce: x6). B = ningún sensor suelto (atado).
Un sensor está «perdido» si ninguna conexión suya, encendida y con peso mayor que 0, llega directo a una neurona de motor. Escrito el 24 dic 2026 con 0 de las 600 corridas lanzadas.
"""
import collections, csv, os, re, sys
MZ = [f"m{i:03d}" for i in range(1, 101)]; GEN = [375 * k for k in range(1, 11)]; SEIS = ("4", "5", "12", "13", "14", "15"); NE, PUNTOS = 18, 187.   # las seis entradas sin reemplazo; 187 puntos = 1 segundo en pie
COPIAS = {"dos": 1, "x3": 3, "x6": 6, "atado": 1}
NOM = {"dos": "sin cambio", "x3": "A, seis neuronas", "x6": "A, doce neuronas", "atado": "B, ningún sensor suelto"}; REF = {"parejo": "repartir parejo", "optuna": "Optuna", "ap": "AOS sin estado (AP)"}
def doce(m): return 801 + (int(m[1:]) % 2 == 0)                            # con doce neuronas hay una corrida por mezcla: la 801 en las impares y la 802 en las pares, para que A y lo de hoy lleven lo mismo de cada semilla
CAMPOS = "cambio mezcla semilla examen motores directas sueltos seis ocultas conexiones redes sin_conexion".split() + [f"falta{k}" for k in GEN] + [f"nota{k}" for k in GEN]


def esperadas():
    """Las 880 corridas que usa la regla: (cambio, mezcla, semilla) → carpeta dentro de runs_cluster."""
    N, R, F = "AR_MOTORES_idp_idp/mjidp/", "AR_MOTORESref_idp_idp/mjidp/", "AZ100_idp/mjidp/"; E = {}
    for m in MZ:
        for s in (801, 802): E["dos", m, s] = f"{F}{m}/s{s}"; E["x3", m, s] = f"{N}x3_{m}/s{s}"; E["atado", m, s] = f"{N}atado_{m}/s{s}"
        E["x6", m, doce(m)] = f"{N}x6_{m}/s{doce(m)}"
    for s in range(801, 841): E["dos", "parejo", s] = f"{F}uniforme/s{s}"; E["dos", "optuna", s] = f"{F}optuna/s{s}"; E["x3", "parejo", s] = f"{R}x3_parejo/s{s}"
    for s in range(801, 821): E["x3", "optuna", s] = f"{R}x3_optuna/s{s}"; E["x3", "ap", s] = f"{R}x3_ap/s{s}"; E["dos", "ap", s] = f"{R}ap/s{s}"
    return E


def brazo(k): return f"{NOM[k[0]]}: {'las cien mezclas' if k[1] in MZ else REF[k[1]]}"


# ---------------------------------------------------------------- exportar
def redes_de(f):
    """Todas las redes de un punto de control: (si es una de las 20 de la población, neuronas, conexiones). Después de las 20 vienen las que representan a cada especie y la mejor hasta ahí."""
    L = open(f).read().split("\n"); i, pob = 0, True
    while i < len(L):
        if L[i].startswith("genome "): p = L[i].split(); a = i + 1 + int(p[-2]); b = a + int(p[-1]); yield pob, L[i + 1:a], L[a:b]; i = b
        else: pob = pob and not L[i].startswith(("species ", "best_ever")); i += 1


def final(d, K):
    """La red final, la que dio el examen: sensores y neuronas de motor, conexiones directas vivas (encendidas y con peso), sensores que las tienen y sensores con alguna encendida, neuronas ocultas y conexiones encendidas."""
    rol, cx = {}, []
    for l in open(d + "/best_genome.txt"):
        x = re.match(r"\s*\d+ (\d+)->(\d+) (\S+) (?:exc|inh) (on|off)\s*$", l); p = l.split()
        if x: cx += [(int(x[1]), int(x[2]), float(x[3]))] if x[4] == "on" else []
        elif len(p) == 6 and p[1] in ("in", "hid", "out"): rol[int(p[0])] = p[1]
    ent, sal = ([i for i in rol if rol[i] == k] for k in ("in", "out"))
    if ent != list(range(NE)) or sal != list(range(NE, NE + 2 * K)): raise ValueError(f"{d}: la red final tiene {len(ent)} entradas y {len(sal)} neuronas de motor")
    viva = {(i, j) for i, j, w in cx if i < NE and j in sal and w > 0}; return len(sal), len(viva), {i for i, _ in viva}, {i for i, j, _ in cx if i < NE and j in sal}, sum(v == "hid" for v in rol.values()), len(cx)


def punto(f, K):
    """Un punto de control: redes guardadas; cuántas tienen algún sensor sin ninguna conexión directa encendida (aquí el peso no importa), y a cuántas de las 20 de la población les falta alguna de las seis (aquí sí: con peso 0 no sirve)."""
    n = sin = pob = falta = 0
    for es, neu, con in redes_de(f):
        S = {p[0] for p in map(str.split, neu) if p[1] == "2"}; E, V = set(), set()
        for p in map(str.split, con):
            if p[2] in S and p[5] == "1" and int(p[1]) < NE:
                E.add(p[1])
                if float(p[3]) > 0: V.add(p[1])
        if len(S) != 2 * K: raise ValueError(f"{f}: una red con {len(S)} neuronas de motor")
        n += 1; sin += len(E) < NE; pob += es; falta += es and any(i not in V for i in SEIS)
    if pob != 20: raise ValueError(f"{f}: {pob} redes en la población")
    return n, sin, falta


def una(a):
    """Una corrida: su fila, None si no ha terminado, o un texto si algo no calza con lo que tenía que correr."""
    (c, m, s), d, paso = a; K = COPIAS[c]; G = range(paso, 10 * paso + 1, paso)
    try: cfg = dict(l.split("=", 1) for l in open(d + "/config.txt").read().split("\n") if "=" in l); ex = re.search(r"test_mean=(\S+)", open(d + "/generalization.txt").read())
    except OSError: return None
    if not ex: return None
    pide = dict(env="mjidp", seed=str(s), generations=str(10 * paso), pop_size="20", checkpoint_every=str(paso), selector="ap" if m == "ap" else "static", motor_copias=str(K), sensor_atado=str(int(c == "atado"))); apagado = {"motor_copias": "1", "sensor_atado": "0"}
    mal = [f"{k}={cfg.get(k)}" for k, v in pide.items() if cfg.get(k, apagado.get(k)) != v]
    if mal: return f"{d}: no es la corrida que tenía que ser ({', '.join(mal)})"
    try:
        sal, dire, con, toca, ocu, enc = final(d, K); P = [punto(f"{d}/ckpt/gen_{g:05d}.txt", K) for g in (0, *G)]; nota = {int(r["gen"]): float(r["probe_best_ever"]) / PUNTOS for r in csv.DictReader(open(d + "/test.csv"))}
        return [c, m, s, f"{float(ex[1]) / PUNTOS:.6f}", sal, dire, NE - len(con), int(all(int(i) in con for i in SEIS)), ocu, enc, 1 + sum(p[0] for p in P), int(len(toca) < NE) + sum(p[1] for p in P)] + [p[2] for p in P[1:]] + [f"{nota[g]:.6f}" for g in G]
    except (OSError, ValueError, KeyError, IndexError) as e: return f"{d}: {type(e).__name__} {e}"


def exportar(raiz="runs_cluster", salida="results/motores.csv", paso=375):
    from multiprocessing import Pool
    os.nice(5); E = esperadas(); F, mal, faltan = [], [], collections.Counter()
    with Pool(8) as P:
        for k, r in zip(E, P.imap(una, [(k, f"{raiz}/{d}", paso) for k, d in E.items()], 2)):
            if isinstance(r, list): F.append(r)
            else: faltan[brazo(k)] += 1; mal += [r] if r else []
    with open(salida, "w", newline="") as o: w = csv.writer(o); w.writerow(CAMPOS); w.writerows(F)
    print(f"{len(F)} de {len(E)} corridas en {salida}")
    if faltan: print("Faltan: " + "; ".join(f"{b}, {n}" for b, n in faltan.items()))
    if mal: print(f"OJO, {len(mal)} terminadas que no calzan (no se exportan):\n  " + "\n  ".join(mal[:20]))


# ---------------------------------------------------------------- leer
U, REDES, SORTEOS = 18.2, 10, 100000                                        # se hunde = menos de 18.2 s, la mitad de los 36.4 de Optuna; «le falta alguna» = a 10 o más de sus 20 redes en la generación 750
BRAZOS = {"dos": [("dos", 801), ("dos", 802)], "x3": [("x3", 801), ("x3", 802)], "x6": [("x6", None)], "atado": [("atado", 801), ("atado", 802)]}
REFS = [("dos", "parejo"), ("x3", "parejo"), ("dos", "optuna"), ("x3", "optuna"), ("dos", "ap"), ("x3", "ap")]


def carga(f="results/motores.csv"):
    """La tabla, cuántas corridas hay de cada brazo y lo que impide leerla (vacío si está completa)."""
    import pandas as pd
    D = pd.read_csv(f) if os.path.exists(f) else pd.DataFrame(columns=CAMPOS)
    if not set(CAMPOS) <= set(D): sys.exit(f"{f} no es la tabla que escribe «exportar»: le faltan columnas")
    E = esperadas(); n = collections.Counter(zip(D.cambio, D.mezcla, D.semilla)); H = {}
    for k in E: x = H.setdefault(brazo(k), [0, 0]); x[0] += k in n; x[1] += 1
    q = {"faltan {} de 880 corridas": sum(k not in n for k in E), "{} corridas repetidas": sum(v > 1 for v in n.values()), "{} corridas que la regla no usa": sum(k not in E for k in n), "{} filas con algún dato vacío": int(D[CAMPOS].isna().any(axis=1).sum())}
    return D, H, [t.format(v) for t, v in q.items() if v]


class Tabla:
    """Acceso corto a la tabla: cien mezclas por corrida de un brazo, o todas las semillas de una referencia."""
    def __init__(self, D): self.C = {x: dict(zip(zip(D.cambio, D.mezcla, D.semilla), D[x])) for x in CAMPOS[3:]}; self.E = list(esperadas())
    def mez(self, x, *br): import numpy as np; return np.array([[self.C[x][c, m, s or doce(m)] for b in br for c, s in BRAZOS[b]] for m in MZ])
    def ref(self, x, c, m): import numpy as np; return np.array([self.C[x][k] for k in self.E if k[:2] == (c, m)])
    def hun(self, *br, u=U): return (self.mez("examen", *br) < u).astype(int)
    def fal(self, *br, g=750): return (self.mez(f"falta{g}", *br) >= REDES).astype(int)


def cuentas(D, sorteos=SORTEOS, semilla=61):
    """Los cinco puntos de la regla. No imprime nada."""
    import numpy as np
    g = np.random.default_rng(semilla); J = g.integers(0, 100, (sorteos, 100), dtype=np.int16); T = Tabla(D); iv = lambda x, k: np.percentile(x, [50 - k / 2, 50 + k / 2])   # noqa: E731

    def dif(x, y, k):
        """De cada 100 corridas, cuántas más se hunden en x que en y, e intervalo de k % sorteando mezclas. Se cuenta con enteros: así un empate da 0 justo y no «bajo 0» por redondeo."""
        a, b = x.shape[1], y.shape[1]; d = (b * x.sum(1) - a * y.sum(1)).astype(np.int32); return (d.sum() / (a * b), *(iv(d[J].sum(1), k) / (a * b)))

    def sortea(x): return x[g.integers(0, len(x), (sorteos, len(x)))].mean(1)

    h0, hA, hB, f0, fA, fB = T.hun("dos"), T.hun("x3", "x6"), T.hun("atado"), T.fal("dos"), T.fal("x3", "x6"), T.fal("atado"); R = dict(T=T, hundidas=(h0.sum(), hA.sum(), hB.sum()), falta=(f0.sum(), fA.sum(), fB.sum()))
    R["sirve"] = [bool(x.sum() <= 50) for x in (T.fal("x3"), fB)]                                                                       # 25 de cada 100 en las 200 corridas de cada uno
    R["A"], R["B"] = dif(hA, h0, 97.5), dif(hB, h0, 97.5); R["baja"] = [bool(R[k][2] < 0) for k in "AB"]                                                # punto 1
    R["principal"] = [R["baja"][0] and bool(hA.sum() <= 77), R["baja"][1] and bool(hB.sum() <= 51)]                                     # punto 2
    R["C"] = dif(hA, hB, 95); R["mas"] = 100 * (fB.mean() - fA.mean()); R["otra"] = bool(R["C"][2] < 0 and 3 * fB.sum() - 2 * fA.sum() <= 30)                                  # punto 3: 30 de 600 = 5 de cada 100
    a6, p6, a2, p2 = (T.ref("examen", *k) for k in (("x3", "ap"), ("x3", "parejo"), ("dos", "ap"), ("dos", "parejo")))                  # punto 4: aquí no hay mezclas que sortear; se sortean semillas, cada brazo por su cuenta
    R["ventaja"] = (a2.mean() / p2.mean(), a6.mean() / p6.mean()); R["ap"] = (R["ventaja"][1] / R["ventaja"][0], *iv(sortea(a6) / sortea(p6) / (sortea(a2) / sortea(p2)), 95))
    R["sube"] = (p6.mean() / p2.mean(), *iv(sortea(p6) / sortea(p2), 95)); R["achica"] = bool(R["ap"][2] < 1); R["menos"] = R["achica"] and bool(R["sube"][1] > 1)       # si repartir parejo no sube, la ventaja se achica porque el AOS sin estado (AP) empeora
    R["umbral"] = T.ref("examen", "x3", "optuna").mean() / 2; hU = T.hun("x3", "x6", u=R["umbral"]); R["hU"] = hU.sum(); R["AU"] = dif(hU, h0, 97.5); R["cambia"] = bool(R["AU"][2] < 0) != R["baja"][0]        # punto 5
    return R


def frase(baja, principal, otra, sirve):
    """Qué se escribe, según la regla. baja, principal y sirve son (A, B). El cambio que no pasa la comprobación de los sensores no cuenta para la frase: de él sólo se dice si se hunde menos."""
    (A, B), (va, vb) = baja, sirve; NO = "Perder sensores acompaña al hundimiento; no hay prueba de que lo cause."
    if va and vb:
        if A and B: return f"Perder sensores es {'la causa principal' if all(principal) else 'parte de la causa'}{' y más neuronas de motor ayudan también por otra cosa' if otra else ''}."
        if A: return "Con más neuronas de motor se hunde menos, por algo más que conservar los sensores; que perderlos hunda no queda probado." if otra else "Con más neuronas de motor se hunde menos, y no se sabe si es por los sensores."
        if B: return "Perder sensores es parte de la causa, según B; con más neuronas de motor no se notó. (No sirve para explicar a Hopper ni a Walker2d.)"
        return NO + " (La 60.5 queda como descripción y sale del guion de la tesis.)"
    if not va and not vb: t = ["La prueba no sirvió para esta pregunta: ningún cambio evitó que se perdieran los sensores."]
    elif vb: t = ["Perder sensores es parte de la causa, según B." if B else NO, "A no cuenta: no evitó que se perdieran."]
    else: t = ["Con más neuronas de motor se hunde menos, y no se sabe si es por los sensores." if A else NO, "B no cuenta: no evitó que se perdieran."]
    if A and not va: t.append("Con más neuronas de motor se hunde menos, y no se sabe por qué.")
    if B and not vb: t.append("Con B se hunde menos, y no se sabe por qué.")
    return " ".join(t)


def leer(f, registro="results/motor_rapido/prueba_R15.log"):
    import textwrap
    import numpy as np
    D, H, P = carga(f); di = lambda *t: print(textwrap.fill(" ".join(t), 165, initial_indent="  ", subsequent_indent="    ")); sg = lambda b: "SÍ" if b else "NO"; cien = lambda x: 100 * np.mean(x); inter = lambda x: f"{x[0]:+.1f} [{x[1]:+.1f}, {x[2]:+.1f}]"   # noqa: E731
    if P: sys.exit("No se lee, la regla pide las 880 corridas: " + "; ".join(P) + ". Con --parcial dice cuántas faltan.")
    R = cuentas(D); T = R["T"]; n0, nA, nB = R["hundidas"]
    if (n0, R["falta"][0]) != (103, 89): sys.exit(f"No se lee: sin cambio se hunden {n0} de 200 y les falta alguna a {R['falta'][0]}; la regla dice 103 y 89. Hay que revisar cómo se exportó.")
    print("¿EL PÉNDULO SE HUNDE PORQUE PIERDE SENSORES? (sección 61)"); di(f"Se hunde = menos de {U} s. Le falta alguna = en la generación 750, a 10 o más de sus 20 redes les falta conexión directa, encendida y con peso, en alguna de las seis entradas sin reemplazo.")

    print("\nANTES DE LEER")
    ok = set(re.findall(r"ok +(\w+/s\d+): 3750 generaciones, iguales gen, ops, lineage, test, campeón y examen", open(registro).read())) if os.path.exists(registro) else set(); W = {c: D[(D.cambio == c) & D.mezcla.isin(MZ)][["sin_conexion", "redes"]].sum() for c in ("dos", "atado")}
    di(f"R15 apagado repite corridas del filtro: {len(ok)} idénticas, pedía 4 → {'bien' if len(ok) >= 4 else 'MAL'}"); di(f"Redes guardadas con algún sensor sin conexión directa encendida: con B {W['atado'].iloc[0]} de {W['atado'].iloc[1]}, pedía 0 → {'bien' if W['atado'].iloc[0] == 0 else 'MAL'} (sin cambio, {W['dos'].iloc[0]} de {W['dos'].iloc[1]})")
    if len(ok) < 4 or W["atado"].iloc[0]: sys.exit("No se lee: el programa no hizo lo que dice.")
    for k, c, s in (("A", "x3", R["sirve"][0]), ("B", "atado", R["sirve"][1])): di(f"{k}: les falta alguna a {cien(T.fal(c)):.1f} de cada 100 corridas (sin cambio, {cien(T.fal('dos')):.1f}), pedía 25 o menos → {'pasa' if s else 'NO PASA, no dice nada de los sensores'}")

    print("\nLAS CIEN MEZCLAS            corridas  segundos  se hunden de cada 100  (semilla 801, 802)  les falta alguna de cada 100")
    for c in BRAZOS: h = T.hun(c); print(f"  {NOM[c]:24s} {h.size:9d} {T.mez('examen', c).mean():9.1f} {cien(h):22.1f}  {'(mitad y mitad)' if c == 'x6' else '(' + ', '.join(str(x) for x in h.sum(0)) + ')':>18s} {cien(T.fal(c)):29.1f}")
    print("LA RED FINAL                conexiones directas  sensores perdidos  con las seis entradas  neuronas ocultas (mediana)")
    for c in BRAZOS: print(f"  {NOM[c]:24s} {T.mez('directas', c).mean():14.1f} de {36 * COPIAS[c]:3d} {T.mez('sueltos', c).mean():12.1f} de 18 {cien(T.mez('seis', c)):15.0f} de 100 {np.median(T.mez('ocultas', c)):27.0f}")
    print("LAS REFERENCIAS")
    for c, m in REFS: x = T.ref("examen", c, m); print(f"  {REF[m]:20s} con {'dos ' if c == 'dos' else 'seis'} neuronas de motor: {x.mean():5.1f} s, se hunden {(x < U).sum():2d} de {len(x)}")

    print("\nLOS CINCO PUNTOS"); (v2, v6), q = R["ventaja"], R["ap"]
    di(f"1. ¿Se hunde menos? De cada 100 corridas, cada mezcla contra sí misma, intervalo de 97.5 %. A, más neuronas de motor: {nA} de 300, {inter(R['A'])} → {sg(R['baja'][0])}. B, ningún sensor suelto: {nB} de 200, {inter(R['B'])} → {sg(R['baja'][1])}.")
    di(f"2. ¿Es la causa principal? A pedía 77 hundidas o menos → {sg(R['principal'][0])}. B pedía 51 o menos → {sg(R['principal'][1])}.")
    di(f"3. ¿Más neuronas ayudan también por otra cosa? A menos B, {inter(R['C'])}, intervalo de 95 %, pedía bajo 0. Y a B le falta alguna en {R['mas']:+.1f} corridas de cada 100 contra A, pedía +5 o menos → {sg(R['otra'])}.")
    di(f"4. ¿Con seis neuronas el AOS sin estado (AP) hace menos falta? Su ventaja sobre repartir parejo: ×{v2:.2f} sin cambio y ×{v6:.2f} con seis. La segunda dividida por la primera, {q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}], intervalo de 95 %, pedía bajo 1. Y repartir parejo con seis rinde ×{R['sube'][0]:.2f} [{R['sube'][1]:.2f}, {R['sube'][2]:.2f}] lo de hoy, pedía sobre 1 → {sg(R['menos'])}.")
    di(f"5. ¿Depende del umbral? Con la mitad de lo que da Optuna con seis neuronas ({R['umbral']:.1f} s) se hunden en A {R['hU']} de 300, {inter(R['AU'])} → {'SÍ, cambia la respuesta de A en el punto 1' if R['cambia'] else 'NO, A responde lo mismo'}.")

    no = "".join(k for k, s in zip("AB", R["sirve"]) if not s)
    if no: di("Los puntos 2 y 3 no se usan:", {"A": "A no evitó", "B": "B no evitó", "AB": "ningún cambio evitó"}[no], "que se perdieran los sensores.")
    print("\nQUÉ SE ESCRIBE"); di("•", frase(R["baja"], R["principal"], R["otra"], R["sirve"]))
    s = [f"{-R[k][0]:.1f} con {k}" for k, b in zip("AB", R["baja"]) if b]
    if s: di("• De cada 100 corridas dejan de hundirse", " y ".join(s) + ".")
    if not no and all(R["baja"]) and any(R["principal"]) and not all(R["principal"]): di("• El punto 2 se cumple sólo en uno de los dos cambios; «la causa principal» se escribe si se cumple en los dos.")
    if R["cambia"]: di("• Lo de A depende del umbral.")
    di("•", "Con seis neuronas de motor, el AOS sin estado (AP) hace menos falta." if R["menos"] else "No se puede decir que con seis neuronas de motor el AOS sin estado (AP) haga menos falta" + (": su ventaja baja, pero no porque repartir parejo mejore." if R["achica"] else "."))

    print("\nSIEMPRE AL LADO\n  De cada 100 corridas, en la generación" + "".join(f"{k:6d}" for k in GEN))
    for t, x in ((f"el mejor hasta ahí va bajo {U} s", lambda c, k: T.mez(f"nota{k}", c) < U), ("les falta alguna", lambda c, k: T.fal(c, g=k))): print(f"   {t}:"); [print(f"     {NOM[c]:34s}" + "".join(f"{cien(x(c, k)):6.0f}" for k in GEN)) for c in BRAZOS]
    def diez(c): a, b = (cien(x("dos")) - cien(x(c)) for x in (T.fal, T.hun)); return f"{10 * b / a:.1f}" if a >= 5 else "no se calcula"                                     # noqa: E704
    di(f"Por cada 10 a las que deja de faltarles alguna, dejan de hundirse: A con seis {diez('x3')}, A con doce {diez('x6')}, B {diez('atado')}. Si es por los sensores, unas 4.")
    pe = [MZ.index(m) for m in open("data/rates/azar100_idp_peores10.txt").read().split()[:10]]
    di(f"Se hunden de cada 100, lo que se esperaba si todo pasa por los sensores y lo que salió: A con seis 41 → {cien(T.hun('x3')):.0f}; A con doce 38 → {cien(T.hun('x6')):.0f}; B 35 a 39 → {cien(T.hun('atado')):.0f}; las 10 peores mezclas con seis, 81 → {cien(T.hun('x3')[pe]):.0f}; repartir parejo con seis, 35 → {cien(T.ref('examen', 'x3', 'parejo') < U):.0f}.")
    di("A cambia varias cosas a la vez: más conexiones por sensor, red más grande y orden promediada. B obliga a guardar 18 conexiones y cambia la mezcla que se aplica de verdad. Los dos dejan más conexiones: la prueba no separa del todo perder sensores de quedarse con muy pocas. La suerte de la semilla no entra en el intervalo: A puede salir «baja» de 3 a 8 de cada 100 veces sin hacer nada (B, 1 o 2). No es toda la diferencia entre robots, es media corrida, y es para explicar: no es el controlador de la tesis.")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); a = sys.argv[1:]
    if a[:1] == ["exportar"]: exportar(*a[1:3], *map(int, a[3:4]))           # carpeta de corridas, archivo de salida y cada cuántas generaciones se guardó: sólo para probarlo; sin ellos, lo de siempre
    elif a[:1] == ["leer"]:
        f = next((x for x in a[1:] if x.endswith(".csv")), "results/motores.csv")
        if "--parcial" in a: _, H, P = carga(f); print("\n".join(f"  {b}: {x} de {n}" for b, (x, n) in H.items())); print("Todavía no se lee: " + "; ".join(P) if P else "No falta ninguna: ya se puede leer")
        else: leer(f)
    else: sys.exit(__doc__)
