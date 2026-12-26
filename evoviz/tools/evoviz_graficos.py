#!/usr/bin/env python3
"""Los gráficos de la pestaña «Gráficos» de evoviz: los que hacen falta para entender la tesis, en el orden en que se cuenta (escribe evoviz/numeros/graficos.json).

  python3 evoviz/tools/evoviz_graficos.py              # rehace todos (evoviz_datos.py ya lo llama al terminar)
  python3 evoviz/tools/evoviz_graficos.py --solo casos # imprime el texto de los gráficos cuyo nombre contiene eso, sin escribir nada

Cada gráfico responde una pregunta. Los números salen de las corridas copiadas en datos_tesis, de evoviz/numeros/tabla.json y de neat-snn/results; las respuestas se
arman aquí con esos números: ningún resultado está escrito a mano, salvo la escalera de poblaciones, cuyas corridas quedaron en otro cluster (results/escalera_poblacion.csv).
Para agregar un gráfico: una función que devuelva el diccionario de `grafico(...)` y su nombre en GRAFICOS. El formato lo lee evoviz/src/graficos.cpp."""
import argparse, collections, csv, json, os, re, sys, time
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from evoviz_corridas import CODIF, LECTOR, cambio, metodo  # noqa: E402
from evoviz_datos import CORRIDAS, DATOS, NUMEROS, REPO  # noqa: E402
from evoviz_historia import con_sin, razon, razon_sin_pares  # noqa: E402
from evoviz_tabla import ap_mullo, catalogo  # noqa: E402
from evoviz_tabla_numeros import CRITICO, GRUPOS, OPERADORES  # noqa: E402
RES = os.path.join(REPO, "neat-snn", "results"); TASAS = os.path.join(REPO, "neat-snn", "data", "rates")

SECCIONES = [("f0", "Fase 0 · Mezcla fija", "El controlador y cuánto importa la mezcla"), ("f1", "Fase 1 · AOS sin estado", "AP: mira lo que rinde cada operador"),
             ("f2", "Fase 2 · AOS con estado", "El crítico: mira además cómo va la búsqueda"), ("fin", "Cierre", "Los tres métodos juntos")]
ROB = collections.OrderedDict(idp=("Doble péndulo", "mjidp", 187.0, "s"), hopper=("Hopper", "mjhopper_h0", 125.0, "m"), walker=("Walker2d", "mjwalker_h0", 125.0, "m"), ant=("Ant", "mjant_h0", 20.0, "m"))
TRES = ("idp", "hopper", "walker"); EN = dict(idp="el doble péndulo", hopper="Hopper", walker="Walker2d", ant="Ant")
CAM = {1: ("Recursos amplios", "150 redes × 1000 generaciones"), 2: ("Recursos limitados", "20 redes × 7500 generaciones")}
FIJA, SIN, CON, AFIN, GRIS, BLANCO = "#A9B4C2", "#FF8A3D", "#2FDC9B", "#4F9BFF", "#7f8da0", "#EDF3FA"
MEJOR, PEOR = "#1e9db0", "#d55181"      # mejora y empeora: distintos del naranja y el verde, que son el AOS sin estado y con estado
FONDO = "#0b0f16"
ROBCOL = dict(idp=("#9085e9", 0), hopper=("#c98500", 1), walker=("#1e9db0", 2), ant=("#d55181", 3))        # color y forma de cada robot cuando es una serie
CIRC, CUAD, ROMBO, TRIA, ARO, LINEA, GUION, BARRA = range(8)


# ------------------------------------------------------------------------------------------------ datos

def cargar():
    """{(cluster, carpeta, brazo): {semilla: examen en puntos}} de todas las corridas, desde el índice."""
    D = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(DATOS, "indice.csv"), encoding="utf-8")):
        if r["examen_en_puntos"]:
            D[(r["cluster"], r["carpeta"], r["brazo"])][int(r["semilla"])] = float(r["examen_en_puntos"])
    return D


D = {}; T = {}; _memo = {}


def E(cluster, carpeta, brazo, semillas=None):
    d = D.get((cluster, carpeta, brazo), {}); return {s: v for s, v in d.items() if semillas is None or s in semillas}


def celda(cam, fase, caso, robot, mezcla=0):
    return T.get((cam, fase, caso, robot, mezcla))


def examenes(c):
    """{(mezcla, semilla): examen en la unidad del robot} de una casilla de la tabla."""
    return {(r["mezcla"], r["semilla"]): r["examen"] for r in c["corridas"]}


def leer(rel, archivo, f):
    k = (rel, archivo, f.__name__)
    if k not in _memo:
        _memo[k] = f(list(csv.DictReader(open(os.path.join(CORRIDAS, rel, archivo)))))
    return _memo[k]


def neuronas(filas):
    return {int(r["gen"]): float(r["mean_neurons"]) for r in filas}


def mezcla_final(filas):
    """Probabilidad media de cada operador en el último tercio de la corrida."""
    u = max(int(r["gen"]) for r in filas); s = collections.defaultdict(list)
    for r in filas:
        if int(r["gen"]) >= 2 * u / 3:
            s[int(r["op_id"])].append(float(r["prob"]))
    return [float(np.mean(s[i])) for i in range(len(OPERADORES))]


def favorito(filas):
    """(probabilidad media del operador que más carga en cada generación, parte de los cambios hechos que le toca a cada operador), en el último tercio."""
    u = max(int(r["gen"]) for r in filas); P = collections.defaultdict(list); A = [0.0] * len(OPERADORES)
    for r in filas:
        if int(r["gen"]) >= 2 * u / 3:
            P[int(r["gen"])].append(float(r["prob"])); A[int(r["op_id"])] += float(r["applied"])
    return float(np.mean([max(v) for v in P.values()])), [a / max(1.0, sum(A)) for a in A]


def tanda(cam, fase, caso, r, k=0, cual=2):
    """{semilla: examen en puntos} de la tanda de una casilla: 0 = sus corridas, 1 = la misma mezcla fija, 2 = la afinada."""
    O = {}
    for h, carpeta, b, s in catalogo(r)[(cam, fase, caso, k)][cual]:
        if s in D.get((h, carpeta, b), {}):
            O[s] = D[(h, carpeta, b)][s]
    return O


def mezcla(cluster, carpeta, brazo, robot):
    """Mezcla final media de un brazo (sus semillas)."""
    ss = sorted(E(cluster, carpeta, brazo)); return np.mean([leer(f"{cluster}/{carpeta}/{ROB[robot][1]}/{brazo}/s{s}", "ops.csv", mezcla_final) for s in ss], axis=0) if ss else None


# ------------------------------------------------------------------------------------------------ piezas

def por(r):
    return f"×{r:.1f}" if r >= 10 else f"×{r:.2f}"


def ic(q):
    return f"[{q['lo']:.2f}, {q['hi']:.2f}]"


def lleno(b):
    return not (b is None or b is False or (isinstance(b, (str, list, dict)) and not b))


def redondo(v, n=3):
    return None if v is None or not np.isfinite(v) else round(float(v), n)


def punto(v, color, forma=CIRC, detalle="", lo=None, hi=None, tam=1.0, alfa=1.0):
    d = dict(v=redondo(v, 4), color=color, forma=forma, detalle=detalle)
    if lo is not None:
        d.update(lo=redondo(lo, 4), hi=redondo(hi, 4))
    if tam != 1.0:
        d["tam"] = tam
    if alfa != 1.0:
        d["alfa"] = alfa
    return d


def titulo(nombre, nota=""):
    return dict(nombre=nombre, nota=nota, titulo=True)


def fila(nombre, puntos=(), nota="", valor="", detalle="", ver=None, **k):
    d = dict(nombre=nombre, nota=nota, valor=valor, detalle=detalle, puntos=list(puntos), **k)
    if ver:
        d["ver"] = ver
    return {a: b for a, b in d.items() if lleno(b)}


def eje(lo, hi, marcas, nombre="", unidad="", ref=None, ref_nombre="", log=False, ref_color=""):
    d = dict(lo=lo, hi=hi, marcas=marcas, nombre=nombre, unidad=unidad, log=log, ref=ref, ref_nombre=ref_nombre, ref_color=ref_color)
    return {a: b for a, b in d.items() if lleno(b)}


def eje_razon(vs, nombre="resultado / mezcla afinada", ref_nombre="mezcla afinada", **k):
    """Eje logarítmico de razones que contiene a vs y al 1."""
    lo, hi = min(min(vs), 0.8) * 0.94, max(max(vs), 1.25) * 1.06; q = hi / lo
    M = [0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.4, 1.6] if q < 2.6 else [0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1, 1.25, 1.5, 2] if q < 6 else [0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 1, 1.5, 2, 3, 5, 8]
    return eje(round(lo, 4), round(hi, 4), [m for m in M if lo <= m <= hi], nombre, "", 1, ref_nombre, True, **k)


def apagado(c, q=0.42):
    """El mismo color, mezclado con el fondo: para lo que no se distingue de la referencia."""
    a, b = ([int(z[i:i + 2], 16) for i in (1, 3, 5)] for z in (c, FONDO)); return "#" + "".join(f"{round(q * x + (1 - q) * y):02x}" for x, y in zip(a, b))


def clave(nombre, color, forma=CIRC):
    return dict(nombre=nombre, color=color, forma=forma)


def vista(clave=(), tipo="filas", respuesta="", **k):
    return dict(clave=list(clave), tipo=tipo, respuesta=respuesta, **k)


def grafico(id, seccion, corto, pregunta, leer, fuente, vistas, selectores=(), respuesta="", esencial=False):
    return dict(id=id, seccion=seccion, corto=corto, pregunta=pregunta, respuesta=respuesta, leer=leer, fuente=fuente, esencial=esencial,
                selectores=[dict(nombre=a, opciones=list(b)) for a, b in selectores], vistas=vistas)


def casilla(cam, fase, caso, robot, mezcla=0):
    return dict(camino=cam, fase=fase, caso=caso, robot=robot, mezcla=mezcla)


def corridas(cluster, carpeta, robot, brazos, texto):
    return dict(carpeta=f"{cluster}/{carpeta}", env=ROB[robot][1], brazos=list(brazos), texto=texto)


def lista(v):
    v = list(v); return v[0] if len(v) == 1 else ", ".join(v[:-1]) + " y " + v[-1]


def frase(s):
    return s[0].upper() + s[1:]


def unidad(robot, v, corto=False):
    n, _, _, u = ROB[robot]; return f"{v:.1f} {u}" + ("" if corto or robot != "idp" else " de 50")


CUANTAS = ("ninguna", "una", "dos", "tres", "cuatro", "cinco")
PARTIDA = {1: "la uniforme", 2: "la afinada", **{(3, k): f"la aleatoria {k}" for k in range(1, 6)}}


def partidas(cam, fase, robot):
    """[(caso, mezcla, casilla)] de las partidas que tienen datos."""
    L = [(1, 0), (2, 0)] + [(3, k) for k in range(1, 6)]; R = []
    for c, k in L:
        z = celda(cam, fase, c, robot, k)
        if z and not z.get("igual"):
            R.append((c, k, z))
    return R


# ------------------------------------------------------------------------------------------------ fase 0

GANANCIA = dict(idp=28, hopper=40, walker=57, ant=14)      # la del controlador congelado (neat-snn/fenotipo_congelado.sh)


def controlador():
    runs = {}
    for m in ("xi", "mullo"):                                      # si una corrida está en las dos máquinas vale la de xi (regla escrita antes)
        for r in csv.DictReader(open(f"{RES}/p0_runs_{m}.csv")):
            runs.setdefault((r["robot"], r["encoder"], r["decoder"], int(r["gain"]), int(r["seed"])), float(r["exam"]) / ROB[r["robot"]][2])
    cel = collections.defaultdict(lambda: collections.defaultdict(list))
    for (rb, e, d, g, s), v in sorted(runs.items()):
        cel[(rb, e, d)][g].append(v)
    rng = np.random.default_rng(0); B = 2000; ex, bs, gan = {}, {}, {}
    for k, por_g in cel.items():
        G = {g: np.array(v) for g, v in por_g.items() if len(v) >= 5}
        if not G:
            continue
        g = max(G, key=lambda q: G[q].mean()); ex[k] = G[g].mean(); gan[k] = (g, len(G[g])); bs[k] = np.max([v[rng.integers(0, len(v), (B, len(v)))].mean(1) for v in G.values()], axis=0)      # en cada réplica se vuelve a elegir la ganancia
    top = {r: max(v for k, v in ex.items() if k[0] == r) for r in ROB}; topb = {r: np.max([v for k, v in bs.items() if k[0] == r], axis=0) for r in ROB}
    comb = sorted({k[1:] for k in ex}); pt = {}; ci = {}
    for c in comb:
        rs = [r for r in ROB if (r,) + c in ex]; pt[c] = float(np.mean([ex[(r,) + c] / top[r] for r in rs])); b = np.mean([bs[(r,) + c] / topb[r] for r in rs], axis=0); ci[c] = np.percentile(b, [2.5, 97.5])
    nom = lambda c: f"{CODIF[c[0]]} + {LECTOR[c[1]]}"; orden = sorted(comb, key=lambda c: -pt[c]); gana = max((c for c in comb if all((r,) + c in ex for r in ROB)), key=lambda c: pt[c]); W = []  # noqa: E731
    deta = lambda c: nom(c) + "\n" + "\n".join(f"{ROB[r][0]}: {unidad(r, ex[(r,) + c], True)} (ganancia {gan[(r,) + c][0]})" for r in ROB if (r,) + c in ex)  # noqa: E731
    F = [fila(nom(c), [punto(pt[c], BLANCO if c == gana else GRIS, CIRC, "", *ci[c])], "" if all((r,) + c in ex for r in ROB) else "sin Ant", f"{pt[c]:.2f}", deta(c), resaltada=c == gana) for c in orden]
    seg = next(c for c in orden if c != gana and all((r,) + c in ex for r in ROB))
    W.append(vista([0], respuesta=f"{nom(gana)}: con una sola receta llega, en promedio, al {100 * pt[gana]:.0f} % de lo mejor de cada robot. La siguiente queda en {100 * pt[seg]:.0f} %.", x=eje(0, 1.05, [0, 0.25, 0.5, 0.75, 1], "resultado / el mejor controlador de cada robot (media de los robots)"), filas=F))
    for i, r in enumerate(ROB):
        L = sorted((c for c in comb if (r,) + c in ex), key=lambda c: -ex[(r,) + c]); mejor = L[0]; u = ROB[r][3]; hi = 50 if r == "idp" else 16 if r != "ant" else 60; cis = {c: np.percentile(bs[(r,) + c], [2.5, 97.5]) for c in L}
        F = [fila(nom(c), [punto(max(0, ex[(r,) + c]), BLANCO if c == gana else GRIS, CIRC, "", max(0, cis[c][0]), max(0, cis[c][1]))], f"ganancia {gan[(r,) + c][0]}", f"{ex[(r,) + c]:.1f} {u}", f"{nom(c)}: {ex[(r,) + c]:.1f} {u}, IC 95 % [{cis[c][0]:.1f}, {cis[c][1]:.1f}], {gan[(r,) + c][1]} corridas" + ("\n(negativo: gasta en los motores más de lo que avanza)" if ex[(r,) + c] < 0 else ""), resaltada=c == gana) for c in L]
        cx = f"P0v2_{r}_current_trace50_g{GANANCIA[r]}"; fin = float(np.mean(list(E("mullo", cx, "static").values()))) / ROB[r][2]
        t = (f"En {EN[r]} la receta elegida es también la mejor: {unidad(r, ex[(r,) + gana])}." if mejor == gana else f"En {EN[r]} rinde más {nom(mejor).lower()} ({unidad(r, ex[(r,) + mejor], True)}); la receta elegida da {unidad(r, ex[(r,) + gana], True)}: es el costo de usar la misma en todos.") + f" Con la calibración final, la de toda la tesis, da {unidad(r, fin, True)}."
        W.append(vista([i + 1], respuesta=t, leer="cada fila es un codificador y un lector con su mejor ganancia (la fuerza con que entran los sensores); el punto es el examen y la raya, el intervalo de 95 %. NEAT clásico, 150 generaciones.", x=eje(0, hi, list(range(0, hi + 1, 10 if hi > 20 else 4)), "examen con su mejor ganancia", u), filas=F, ver=dict(carpeta="mullo/" + cx, env=ROB[r][1], brazos=["static"], texto=f"Ver a {'l' if r == 'idp' else ''}{EN[r][3:] if r == 'idp' else EN[r]} con el controlador elegido".replace("a l", "al "))))
    return grafico("controlador", "f0", "El controlador", "¿Con qué controlador se comparan todos los métodos?",
                   "cada fila es una forma de meter los sensores en la red (codificador) y de sacar la orden de los motores (lector), con su mejor ganancia. 1 = tan bueno como el mejor de cada robot; la raya es el intervalo de 95 %. «Sin Ant»: en Ant, Poisson y poblacional sólo se probaron con el conteo, porque quedaban bajo la corriente en los otros tres. Después se recalibraron los sensores y se volvió a elegir la ganancia: ése es el controlador de toda la tesis.",
                   f"grilla P0, {len(runs)} corridas de NEAT clásico en xi y mullo; examen de 100 episodios", W, [("Robot", ["Los cuatro"] + [ROB[r][0] for r in ROB])])


def optuna():
    W = []; N = {1: "optuna2", 2: "optuna20"}; lugar = {(1, r): "xi" for r in ROB}; lugar.update({(2, "idp"): "xi", (2, "hopper"): "mullo", (2, "walker"): "mullo"})
    for cam in (1, 2):
        F = []; frases = []; gano = {}
        for r in ROB:
            p = f"{RES}/{N[cam]}_{r}.csv"
            if not os.path.exists(p):
                continue
            L = [(int(q["trial"]), float(q["value"]), [float(q[o]) for o in ("perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node")]) for q in csv.DictReader(open(p))]
            if len(L) < 30:
                continue
            b = max(L, key=lambda q: q[1]); uni = next(q for q in L if q[0] == 1); u = ROB[r]
            def det(q, que):
                g = [100 * sum(q[2][i] for i, (_, _, k) in enumerate(OPERADORES) if k == j) for j in range(5)]; return f"{que}: {q[1] / u[2]:.1f} {u[3]} (media de 3 corridas)\n" + " · ".join(f"{n} {v:.0f} %" for n, v in zip(GRUPOS, g))  # noqa: E306
            P = [punto(q[1] / b[1], GRIS, CIRC, det(q, "Mezcla por defecto de NEAT" if q[0] == 0 else f"Mezcla {q[0]}"), tam=0.7, alfa=0.85) for q in L if q[0] not in (1, b[0])]
            P.append(punto(uni[1] / b[1], BLANCO, ARO, det(uni, "Mezcla uniforme")))
            if b[0] != 1:
                P.append(punto(1, AFIN, ROMBO, det(b, f"La mezcla afinada (la {b[0]} de 30)")))
            F.append(fila(u[0], P, valor=f"{100 * uni[1] / b[1]:.0f} %", detalle=f"{u[0]}: de {min(q[1] for q in L) / u[2]:.1f} a {b[1] / u[2]:.1f} {u[3]}.\nLa uniforme quedó en el lugar {1 + sum(q[1] > uni[1] for q in L)} de 30.\nClic: ver los robots con la mezcla afinada.", ver=corridas(lugar[(cam, r)], f"F0_{N[cam]}_{r}/t{b[0]:04d}", r, ["static"], f"Optuna, {CAM[cam][0].lower()}: la mezcla afinada de {u[0]}")))
            frases.append((r, 1 + sum(q[1] > uni[1] for q in L), b[1] / min(q[1] for q in L))); gano[r] = b[2]
        par = [(a, b) for a in gano for b in gano if a < b and np.allclose(gano[a], gano[b])]; prim = [EN[r] for r, k, _ in frases if k == 1]; peor = max(frases, key=lambda q: q[1])
        t = f"De 30 mezclas por robot, la mejor rinde entre {min(q[2] for q in frases):.1f} y {max(q[2] for q in frases):.1f} veces la peor. " + (f"En {lista(prim)} ganó la uniforme; en {EN[peor[0]]} hay {peor[1] - 1} mejores." if prim else f"La uniforme queda entre el lugar {min(q[1] for q in frases)} y el {peor[1]}.") + "".join(f" {frase(lista(('a ' + EN[r]).replace('a el ', 'al ') for r in sorted(q, key=list(ROB).index)))} les tocó la misma mezcla." for q in par)
        W.append(vista([cam - 1], respuesta=t, x=eje(0, 1.04, [0, 0.25, 0.5, 0.75, 1], "resultado / la mejor de las 30 mezclas", "", 1), filas=F, leyenda=[clave("una de las 30 mezclas", GRIS), clave("la uniforme (1/11)", BLANCO, ARO), clave("la que más rindió: queda como mezcla afinada", AFIN, ROMBO)]))
    return grafico("optuna", "f0", "De dónde sale la mezcla afinada", "¿De dónde sale la mezcla afinada?",
                   "Optuna es un programa que prueba mezclas y se queda con la que más rinde. Cada punto es una mezcla, la media de tres corridas a media duración; el número de la derecha es cuánto alcanza la uniforme. La elegida se volvió a medir con 20 semillas nuevas y corridas completas: ése es el valor de la tabla. En Ant, la búsqueda con recursos limitados sigue corriendo.",
                   "neat-snn/results/optuna2_*.csv y optuna20_*.csv: 90 corridas por robot a media duración (500 de 1000 y 3750 de 7500 generaciones)", W, [("Recursos", [CAM[1][0], CAM[2][0]])])


def puntos_nivel(cam, fase, r, color):
    """Un punto por mezcla de partida: el resultado sobre la mezcla afinada de su tanda. En color pleno, los que se separan de ella; apagados, los que no se distinguen."""
    u = ROB[r]; P = []; V = []; orden = sorted(partidas(cam, fase, r), key=lambda q: -q[0])          # las aleatorias al fondo
    for c, k, z in orden:
        if fase == 0 and c == 2:
            continue
        misma = fase == 0 and cam == 2 and r == "walker" and c == 1; q = dict(r=1.0, lo=1.0, hi=1.0, veredicto="empate") if misma else z["nivel"]
        n = PARTIDA[c] if c < 3 else PARTIDA[(3, k)]; que = {0: f"{frase(n)}, fija", 1: f"AOS sin estado desde {n}", 2: f"AOS con estado desde {n}"}[fase]; claro = q["veredicto"] != "empate"
        P.append((claro, punto(q["r"], color if claro else apagado(color), {1: ARO, 2: ROMBO, 3: CIRC}[c], f"{que}\n{u[0]}, {CAM[cam][0].lower()}: {z['media']:.1f} {u[3]}" + (f" ({z['parcial']} corridas)" if z.get("parcial") else "") + "\n" +
                                 ("Es la misma mezcla afinada." if misma else f"{por(q['r'])} de la afinada de su misma tanda ({z['afinada']:.1f} {u[3]}) {ic(q)}\n" + {"menos": "Queda claramente por debajo.", "más": "Queda claramente por encima.", "empate": "No se distingue de ella."}[q["veredicto"]]))))
        V.append((q["r"], n, q["veredicto"], z.get("parcial")))
    return [p for _, p in sorted(P, key=lambda p: p[0])], V


def niveles(id, seccion, fase, corto, pregunta, color, leer, fuente, texto):
    F = []; todo = []; peor = {}; bajo = {}
    for cam in (1, 2):
        F.append(titulo(*CAM[cam]))
        for r in ROB:
            P, V = puntos_nivel(cam, fase, r, color)
            if not P:
                continue
            m = min(V); todo += [v[0] for v in V]; peor[(cam, r)] = m; b = sum(v[2] == "menos" for v in V); bajo[(cam, r)] = (b, len(V)); par = next((v[3] for v in V if v[3]), None); falta = r == "ant" and len(V) < 3; que = "mezclas" if fase == 0 else "partidas"
            F.append(fila(ROB[r][0], P, "aleatorias: corriendo" if falta else f"aleatorias: {par} corridas" if par else "", f"peor {por(m[0])}", f"{ROB[r][0]}, {CAM[cam][0].lower()}: de {por(m[0])} ({'' if fase == 0 else 'desde '}{m[1]}) a {por(max(V)[0])} ({'' if fase == 0 else 'desde '}{max(V)[1]}).\n{frase(CUANTAS[b]) if b < 6 else b} de {len(V)} {que} queda{'' if b < 2 else 'n'} claramente bajo la afinada.\nClic: abrir estas corridas en el Estudio.", ver=casilla(cam, fase, 0, r)))
    L = ([clave("la uniforme (1/11)", color, ARO), clave("una aleatoria", color, CIRC)] if fase == 0 else [clave("desde la uniforme (1/11)", color, ARO), clave("desde la afinada", color, ROMBO), clave("desde una aleatoria", color, CIRC)]) + [clave("apagado: no se distingue de la afinada", apagado(color)), clave("mezcla afinada, fija", AFIN, GUION)]
    return grafico(id, seccion, corto, pregunta, leer, fuente, [vista(x=eje_razon(todo), filas=F, leyenda=L)], respuesta=texto(peor, bajo), esencial=True)


def cualquiera():
    def t(p, b):
        L = [p[(2, r)][0] for r in TRES]; m = min((p[(1, r)][0], r) for r in TRES); sep = [r for r in TRES if b[(1, r)][0] == 0]
        return (f"Con recursos amplios depende del robot: en {EN[m[1]]} la peor mezcla da el {100 * m[0]:.0f} % de la afinada" + (f" y en {lista(EN[r] for r in sep)} ninguna se separa de ella" if sep else "") + f". Con recursos limitados no basta cualquiera: la peor da entre el {100 * min(L):.0f} y el {100 * max(L):.0f} %.")
    return niveles("cualquiera", "f0", 0, "¿Basta cualquier mezcla fija?", "¿Basta cualquier mezcla fija?", FIJA,
                   "cada punto es una mezcla fija: la uniforme o una de cinco sorteadas al azar, comparada con la afinada que se corrió en su misma tanda (la línea azul). Cuanto más a la izquierda, peor. Pasa el cursor por un punto para ver cuál es.", "la tabla de la tesis, fase 0; 10 corridas por punto (20 en la uniforme)", t)


def poblacion():
    S = []; V = collections.defaultdict(dict)
    for r in csv.DictReader(l for l in open(f"{RES}/escalera_poblacion.csv", encoding="utf-8") if not l.startswith("#")):
        V[r["robot"]][int(r["redes"])] = float(r["mejor_sobre_peor"])
    for r in TRES:
        xs = sorted(V[r], reverse=True); S.append(dict(nombre=ROB[r][0], color=ROBCOL[r][0], x=xs, y=[V[r][x] for x in xs]))
    a = lambda r, n: f"{V[r][n]:.2f}"  # noqa: E731
    return grafico("poblacion", "f0", "¿Cuándo empieza a importar?", "¿Cuándo empieza a importar la mezcla?",
                   "la altura es el resultado de la mejor de cuatro mezclas fijas dividido por el de la peor (uniforme, por defecto de NEAT, cargada a pesos y cargada a estructura): 1 = da lo mismo cuál usar. Todas gastan las mismas 150 mil evaluaciones. De aquí salió la idea de medir dos caminos: 150 y 20 redes.",
                   "neat-snn/results/escalera_poblacion.csv (docs/metodologia-aos.md, sección 12): 717 de 720 corridas, 20 semillas por punto, en el cluster ranokau; esas corridas no están en este computador",
                   [vista(tipo="lineas", x=eje(165, 18, [150, 100, 50, 30, 20], "redes por generación", "", log=True), y=eje(0.9, 2.1, [1, 1.25, 1.5, 1.75, 2], "mejor mezcla / peor mezcla"), series=S)],
                   respuesta=f"Con pocas redes, y con claridad sólo en el doble péndulo: con 150 redes la mejor de cuatro mezclas razonables rinde {a('idp', 150)} veces la peor, y con 20, {V['idp'][20]:.1f} veces. En Hopper sube de {a('hopper', 150)} a {a('hopper', 20)}; en Walker2d no se ve un cambio claro ({a('walker', 150)} y {a('walker', 20)}).")


def inflan():
    M = [("ref_uniforme", "Uniforme", FIJA), ("ref_pesos", "Cargada a pesos", "#9085e9"), ("ref_defecto", "Por defecto", "#c98500"), ("ref_estructura", "Cargada a estructura", "#d55181"), ("ref_optuna20", "Afinada", AFIN)]; W = []
    tope = float(np.mean(list(E("mullo", "H20_tope_idp", "uniforme").values()))) / ROB["idp"][2]
    for i, r in enumerate(TRES):
        S = []; R = {}; u = ROB[r]
        for b, n, c in M:
            ex = E("mullo", f"F1P20_{r}", b, range(701, 721))
            if not ex:
                continue
            N = [leer(f"mullo/F1P20_{r}/{u[1]}/{b}/s{s}", "gen.csv", neuronas) for s in sorted(ex)]; xs = sorted(set.intersection(*[set(q) for q in N])); y = [float(np.mean([q[x] for q in N])) for x in xs]
            R[b] = (n, y[-1], np.mean(list(ex.values())) / u[2]); S.append(dict(nombre=f"{n} · {R[b][2]:.1f} {u[3]}", color=c, x=xs, y=[round(v, 1) for v in y], grosor=1.0))
        a, p, d, e = (R[k] for k in ("ref_uniforme", "ref_pesos", "ref_defecto", "ref_estructura")); q = lambda z: unidad(r, z[2], True)  # noqa: E731
        if r == "idp":
            t = f"En {EN[r]}, con la uniforme las redes crecen hasta {a[1]:.0f} neuronas y el resultado cae a {unidad(r, a[2])}; cargada a pesos quedan en {p[1]:.0f} y llega a {q(p)}. Ponerle un tope a la red no basta: con un máximo de 16 neuronas ocultas, la uniforme sigue en {tope:.1f} s."
        else:
            t = f"En {EN[r]} la uniforme no las infla ({a[1]:.0f} neuronas) y es {'la que más rinde' if a[2] >= max(z[2] for z in R.values()) - 1e-9 else 'de las que más rinden'} ({q(a)}). Sí crecen con la mezcla por defecto ({d[1]:.0f}; {q(d)}) y con la cargada a estructura ({e[1]:.0f}; {q(e)}). Cargada a pesos no crecen, y tampoco alcanza ({q(p)})."
        top = max(max(s["y"]) for s in S); paso = 100 if top > 250 else 50
        W.append(vista([i], "lineas", t, x=eje(0, 7500, [0, 1500, 3000, 4500, 6000, 7500], "generación"), y=eje(0, float(np.ceil(top / paso) * paso), list(range(0, int(np.ceil(top / paso) * paso) + 1, paso)), "neuronas por red"), series=S,
                       ver=corridas("mullo", f"F1P20_{r}", r, ["ref_uniforme", "ref_pesos"], f"{u[0]} con 20 redes: uniforme y cargada a pesos")))
    return grafico("inflan", "f0", "Las redes se inflan", "¿Qué les pasa a las redes con cada mezcla?",
                   "cada línea es el tamaño medio de las 20 redes a lo largo de la corrida, con una mezcla fija (media de 20 semillas; se cuentan también las neuronas de entrada y de salida). Al final de la línea, el resultado de esa mezcla en el examen.", "F1P20 en mullo, semillas 701 a 720; el tope de 16 neuronas, H20 en mullo, 10 semillas", W, [("Robot", [ROB[r][0] for r in TRES])])


def culpable():
    sm = range(701, 711); u = ROB["idp"]; base = E("mullo", "F1P20_idp", "ref_uniforme", sm); afin = np.mean(list(E("mullo", "F1P20_idp", "ref_optuna20", sm).values())) / u[2]; F = []; R = {}
    L = [("mullo", "F1P20_idp", "ref_uniforme", "La mezcla uniforme"), ("mullo", "H20_nodos_idp", "sin_tipo", "Uniforme sin «cambiar tipo»"), ("mullo", "H20_nodos_idp", "sin_delnodo", "Uniforme sin «borrar neurona»"), ("mullo", "H20_nodos_idp", "sin_addnodo", "Uniforme sin «agregar neurona»"),
         ("mullo", "H20_nodos_idp", "sin_nodos", "Uniforme sin los tres")]
    for c, f, b, n in L:
        ex = E(c, f, b, sm); v = np.mean(list(ex.values())) / u[2]; q = razon(ex, base) if b != "ref_uniforme" else None; R[b] = (v, q); clave_ = b == "sin_addnodo"
        F.append(fila(n, [], valor=f"{v:.1f} s", detalle=f"{n}: {v:.1f} s de 50 ({len(ex)} corridas)" + (f"\n{por(q['r'])} de la uniforme {ic(q)}" if q else "") + "\nClic: ver los robots.", barra=round(float(v), 2), color=BLANCO if clave_ else GRIS, ver=corridas(c, f, "idp", [b], f"Doble péndulo con 20 redes: {n.lower()}")))
    v, q = R["sin_addnodo"]; tab = np.mean(list(E("mullo", "F1P20_idp", "ref_uniforme", range(701, 721)).values())) / u[2]
    otra = [float(x) for x in open(f"{TASAS}/q_propio_idp.txt").read().split(",")][3]; ox = np.mean(list(E("mullo", "F2P20_idp", "q_propio").values())) / u[2]
    return grafico("culpable", "f0", "Qué operador hunde al péndulo", "¿Qué operador hunde al doble péndulo?",
                   f"la mezcla uniforme (9 % a cada operador), quitándole operadores de neuronas; la línea azul es la mezcla afinada. No es sólo ese operador, sino la combinación: otra mezcla, sacada del modelo del AOS con estado, lo usa casi lo mismo ({100 * otra:.0f} %) y llega a {ox:.1f} s.",
                   f"H20, F1P20 y F2P20 en mullo, 20 redes, semillas 701 a 710 (con las 20 semillas de la tabla la uniforme da {tab:.1f} s)",
                   [vista(x=eje(0, 50, [0, 10, 20, 30, 40, 50], "examen: segundos en equilibrio (máximo 50)", "s", round(float(afin), 2), "mezcla afinada"), filas=F)],
                   respuesta=f"Con 20 redes, «agregar neurona»: sin él, la uniforme pasa de {R['ref_uniforme'][0]:.1f} a {v:.1f} s de 50 ({por(q['r'])} {ic(q)}).")


# ------------------------------------------------------------------------------------------------ fase 1

def nube():
    def punt(carp, sem):
        B = sorted({b for (c, f, b) in D if c == "mullo" and f == carp + "_idp"}); rng = np.random.default_rng(0); O = {}
        for b in B:
            r_, bs = [], []
            for r in TRES:
                x, y = (np.array(list(E("mullo", f"{carp}_{r}", z, sem).values())) for z in (b, "ref_uniforme"))
                if len(x) < 8:
                    break
                r_.append(x.mean() / y.mean()); bs.append(x[rng.integers(0, len(x), (4000, len(x)))].mean(1) / y[rng.integers(0, len(y), (4000, len(y)))].mean(1))
            else:
                m = np.mean(bs, axis=0); O[b] = (float(np.mean(r_)), *np.percentile(m, [2.5, 97.5]), r_)
        return O
    A, L = punt("F1B", range(501, 511)), punt("F1P20", range(701, 711)); P = []; aos = [b for b in A if b in L and not b.startswith("ref_")]
    for b in sorted(aos + ["ref_defecto"], key=lambda b: b in ("ap_ranklin_b08", "mw_ranklin_e2")):
        f = b == "ref_defecto"; es = {"ap_ranklin_b08": "AP, el elegido", "mw_ranklin_e2": "MW, el anterior", "ref_defecto": "mezcla por defecto, fija"}.get(b, "")
        P.append(dict(x=round(A[b][0], 3), y=round(L[b][0], 3), color=BLANCO if f else SIN if b in ("ap_ranklin_b08", "mw_ranklin_e2") else GRIS, forma=CUAD if f else CIRC, resaltado=bool(es), nombre=es or metodo(b),
                      detalle=(es + "\n" if es else "") + ("" if f else metodo(b) + "\n") + f"Recursos amplios: {por(A[b][0])} [{A[b][1]:.2f}, {A[b][2]:.2f}]\nRecursos limitados: {por(L[b][0])} [{L[b][1]:.2f}, {L[b][2]:.2f}]\n" + " · ".join(f"{ROB[r][0]} {por(q)}" for r, q in zip(TRES, L[b][3])) + " (limitados)"))
    na, nl = (sum(Z[b][1] > 1 for b in aos) for Z in (A, L)); ma = max(A[b][0] for b in aos); G = [np.median([L[b][3][i] for b in aos if L[b][1] > 1]) for i in range(3)]
    lo, hi = min(p["x"] for p in P), max(p["x"] for p in P); yl, yh = min(p["y"] for p in P), max(p["y"] for p in P)
    return grafico("metodos", "f1", "37 AOS sin estado", "¿Qué AOS sin estado sirve?",
                   "cada punto es una configuración de AOS sin estado (nueve métodos, con distintos créditos y agresividad), partiendo de la mezcla uniforme. Las líneas son la mezcla uniforme fija: a la derecha y arriba, mejor que ella. El cuadrado blanco es la mezcla por defecto de NEAT, fija. El puntaje es la media de los tres robots.",
                   f"F1B (150 redes) y F1P20 (20 redes) en mullo, 10 semillas por robot, {len(aos)} configuraciones", [vista(tipo="nube", x=eje(round(lo - 0.04, 2), max(1.12, round(hi + 0.06, 2)), [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1], "resultado con recursos amplios / uniforme", "", 1, ref_color=FIJA),
                   y=eje(round(yl - 0.06, 2), max(1.78, round(yh + 0.12, 2)), [0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75], "resultado con recursos limitados / uniforme", "", 1, ref_color=FIJA), puntos=P)],
                   respuesta=f"Con recursos amplios {'ninguna configuración supera' if not na else f'sólo {na} superan'} con claridad a la mezcla uniforme (la mejor, {por(ma)}). Con recursos limitados la superan con claridad {nl} de {len(aos)}, y por el doble péndulo: ahí rinden {G[0]:.1f} veces la uniforme; en Hopper y Walker2d, {G[1]:.2f} y {G[2]:.2f}.")


DESDE = [("uni", "la uniforme"), ("a1", "la aleatoria 1"), ("a2", "la aleatoria 2"), ("a3", "la aleatoria 3"), ("a4", "la aleatoria 4"), ("a5", "la aleatoria 5")]


def inicio(p):
    return [1 / 11] * 11 if p == "uni" else [float(v) for v in open(f"{TASAS}/aleatoria_{p[1]}.txt").read().split(",")]


def finales(met, r):
    """{partida: mezcla final media} con 20 redes."""
    return {p: mezcla("xi", f"F1N_{r}", f"{p}__ap", r) if met == "ap" else mezcla("mullo", f"F1P20_{r}", "mw_ranklin_e2", r) if p == "uni" else mezcla("xi", f"C3P20_{r}", f"alea{p[1]}__aos", r) for p, _ in DESDE}


def entre(M):
    """Correlación media entre pares de mezclas."""
    C = np.corrcoef(np.array(M)); i = np.triu_indices(len(M), 1); return float(C[i].mean())


def ancla():
    W = []
    for i, (met, n) in enumerate((("ap", "AP"), ("mw", "MW"))):
        for j, r in enumerate(TRES):
            M = finales(met, r)
            if any(v is None for v in M.values()):
                return None
            c = entre(list(M.values())); ci = float(np.mean([np.corrcoef(M[p], inicio(p))[0, 1] for p, _ in DESDE if p != "uni"])); F = []; g = -1
            for o, (_, on, gr) in enumerate(OPERADORES):
                v = [100 * M[p][o] for p, _ in DESDE]
                F.append(fila(frase(on), [punto(100 * M[p][o], SIN, ARO if p == "uni" else CIRC, f"{n} desde {d}\n«{on}»: parte en {100 * inicio(p)[o]:.0f} % y termina en {100 * M[p][o]:.0f} %") for p, d in DESDE], valor=(f"{min(v):.0f}–" if f"{min(v):.0f}" != f"{max(v):.0f}" else "") + f"{max(v):.0f} %", detalle=f"«{on}»: entre {min(v):.0f} % y {max(v):.0f} % según de dónde parta."))
            t = (f"AP olvida la partida: parta de donde parta, termina cargando lo mismo (correlación entre partidas {c:.2f}). Por eso reemplazó a MW." if met == "ap" else
                 f"MW no olvida la partida: cada partida termina en una mezcla distinta (correlación entre ellas {c:.2f}) y parecida a la inicial ({ci:.2f}).")
            W.append(vista([i, j], respuesta=t, x=eje(0, 60, [0, 10, 20, 30, 40, 50, 60], "probabilidad del operador al final de la corrida", "%"), filas=F, leyenda=[clave("desde la uniforme", SIN, ARO), clave("desde cada aleatoria", SIN, CIRC)]))
    m = max(p["v"] for w in W for f in w["filas"] for p in f["puntos"])
    for w in W:
        h = 60 if m <= 60 else 80 if m <= 80 else 100; w["x"].update(hi=h, marcas=list(range(0, h + 1, 10 if h == 60 else 20)))
    return grafico("ancla", "f1", "¿Por qué AP y no MW?", "¿Por qué el AOS sin estado es AP y no MW?",
                   "una fila por operador; cada punto es la mezcla final partiendo de una mezcla distinta. Puntos juntos: el método llega a lo mismo sin importar la partida. Puntos separados: se queda cerca de donde partió. MW recalcula siempre desde la mezcla inicial; AP no.",
                   "20 redes, semillas 701 a 710; mezcla media del último tercio de la corrida", W, [("Método", ["AP (el elegido)", "MW (el anterior)"]), ("Robot", [ROB[r][0] for r in TRES])])


def nivel_ap():
    def t(p, b):
        m = min((v[0], ROB[r][0] if r != "idp" else "el doble péndulo", v[1]) for (c, r), v in p.items() if c == 1); q = {r: p[(2, r)][0] for r in TRES}; n1 = sum(v[1] for (c, _), v in b.items() if c == 1); d1 = sum(v[0] for (c, _), v in b.items() if c == 1)
        return (f"Con recursos amplios casi siempre: en {n1 - d1} de {n1} partidas no se distingue de ella, y la peor da {por(m[0])} ({m[1]} desde {m[2]}). Con recursos limitados llega en el doble péndulo (peor {por(q['idp'])}), "
                f"pero baja hasta {por(q['hopper'])} en Hopper y {por(q['walker'])} en Walker2d.")
    return niveles("sin_estado", "f1", 1, "¿Llega a la mezcla afinada?", "¿El AOS sin estado llega a la mezcla afinada, sin afinar?", SIN,
                   "cada punto es el AOS sin estado (AP) partiendo de una mezcla distinta; la línea azul es la mezcla afinada con Optuna, fija y de su misma tanda. Compáralo con «¿Basta cualquier mezcla fija?»: son las mismas partidas, con la mezcla fija.",
                   "la tabla de la tesis, fase 1; 10 corridas por punto", t)


def rescate():
    W = []
    for cam in (1, 2):
        F = []; mej = []; V = []
        for r in ROB:
            H = []; pz = ""
            for c, k in [(1, 0)] + [(3, k) for k in range(1, 6)]:
                a, f = celda(cam, 1, c, r, k), celda(cam, 0, c, r, k); pz = (a or {}).get("parcial") or pz
                if not a or not f:
                    continue
                u = ROB[r]; q = next(z for z in a["comparaciones"] if z["id"] == "fija"); x0, x1 = a["fija"] / a["afinada"], a["media"] / a["afinada"]; V += [x0, x1]; n = "Uniforme" if c == 1 else f"Aleatoria {k}"
                H.append(fila(n, [punto(x0, FIJA, CIRC, f"{n}, fija: {a['fija']:.1f} {u[3]}"), punto(x1, SIN, CIRC, f"AOS sin estado desde ella: {a['media']:.1f} {u[3]}")], valor=f"{a['fija']:.1f} → {a['media']:.1f} {u[3]}", une=True, ver=casilla(cam, 1, c, r, k),
                              detalle=f"{u[0]}, {n.lower()}\nFija {a['fija']:.1f} → AOS sin estado {a['media']:.1f} {u[3]}\n{por(q['r'])} {ic(q)}\nClic: abrir en el Estudio.")); mej.append((q["r"], q["veredicto"], r, n))
            if H:
                F += [titulo(ROB[r][0], "aleatorias: corriendo" if r == "ant" and len(H) < 3 else "aleatorias: " + pz + " corridas" if pz else "")] + H
        s, b = (sum(m[1] == v for m in mej) for v in ("más", "menos")); g = max(mej); malas = [f"{EN[m[2]]} desde la {m[3].lower()}" for m in mej if m[1] == "menos"]
        t = f"De {len(mej)} partidas mejora con claridad {s}, empeora {f'{b} ({lista(malas)})' if 0 < b < 3 else b or 'ninguna'} y en las demás no se distingue. La mayor diferencia: {EN[g[2]]} desde la {g[3].lower()}, " + (f"donde rinde {g[0]:.0f} veces lo de la mezcla fija." if g[0] >= 1.95 else f"donde rinde un {100 * (g[0] - 1):.0f} % más que la mezcla fija.")
        W.append(vista([cam - 1], respuesta=t, x=eje_razon(V), filas=F, leyenda=[clave("la mezcla, fija", FIJA), clave("AOS sin estado partiendo de ella", SIN), clave("mezcla afinada, fija", AFIN, GUION)]))
    return grafico("rescate", "f1", "¿Rescata una mala partida?", "¿El AOS sin estado rescata una mala mezcla?",
                   "cada flecha va de lo que rinde una mezcla fija a lo que rinde el AOS sin estado partiendo de ella. Flecha a la derecha: la mejora. La línea azul es la mezcla afinada.", "la tabla de la tesis, fases 0 y 1; 10 semillas pareadas por fila", W, [("Recursos", [CAM[1][0], CAM[2][0]])])


def aprende():
    W = []
    for cam in (1, 2):
        ap = {}; hecho = {}; fav = {}
        for r in ROB:
            Z = [z for z in [celda(cam, 1, 1, r)] + [celda(cam, 1, 3, r, k) for k in range(1, 6)] if z]
            if not Z:
                continue
            ap[r] = np.mean([np.mean([leer(q["dir"], "ops.csv", mezcla_final) for q in z["corridas"]], axis=0) for z in Z], axis=0)
            Q = [leer(q["dir"], "ops.csv", favorito) for z in Z for q in z["corridas"]]; fav[r] = float(np.mean([q[0] for q in Q])); hecho[r] = np.mean([q[1] for q in Q], axis=0)
        op = {r: np.array([float(v) for v in open(f"{TASAS}/{r}_optuna{'2' if cam == 1 else '20'}.txt").read().split(",")]) for r in ap if os.path.exists(f"{TASAS}/{r}_optuna{'2' if cam == 1 else '20'}.txt")}
        parec = [float(np.corrcoef(ap[r], op[r])[0, 1]) for r in ap if op[r].std() > 1e-6]          # la uniforme no tiene con qué correlacionar
        alto = {r: int(np.argmax(ap[r])) for r in ap}; carga = [r for r in ap if ap[r][alto[r]] >= 0.25]; nom = lambda o: f"«{OPERADORES[o][1]}»"  # noqa: E731
        if len(carga) == len(ap) and len({alto[r] for r in ap}) == 1:
            t0 = f"No: en los {CUANTAS[len(ap)]} robots carga el mismo operador, {nom(alto['idp'])} ({lista(f'{100 * ap[r][alto[r]]:.0f} % en {EN[r]}' for r in ap)}). La mezcla afinada de cada robot carga otros."
        else:
            otros = [r for r in ap if r not in carga]
            t0 = f"No: en {lista(EN[r] for r in carga)} carga {nom(alto[carga[0]])} ({100 * ap[carga[0]][alto[carga[0]]]:.0f} %). En los demás pone cerca del {100 * np.mean([fav[r] for r in otros]):.0f} % en un solo operador, pero el favorito casi nunca es el mismo de una anotación a la siguiente (se anota cada 20 generaciones) y en promedio ninguno pasa del {100 * max(max(ap[r]) for r in otros):.0f} %. Se parece poco a la afinada de cada robot (correlación de {min(parec):.2f} a {max(parec):.2f}).".replace("-", "−")
        grupos = []
        for r in op:
            g = next((q for q in grupos if np.allclose(op[q[0]], op[r])), None)
            if g:
                g.append(r)
            else:
                grupos.append([r])
        t1 = "Optuna carga otros operadores: " + "; ".join((f"en {lista(EN[r] for r in g)}, todos por igual" if op[g[0]].std() < 1e-6 else f"en {lista(EN[r] for r in g)}, {nom(np.argsort(-op[g[0]])[0])} y {nom(np.argsort(-op[g[0]])[1])}") for g in grupos) + "."
        for j, (M, que, t) in enumerate(((ap, "AOS sin estado", t0), (op, "Optuna", t1))):
            F = [fila(frase(on), [punto(100 * M[r][o], ROBCOL[r][0], ROBCOL[r][1], f"{ROB[r][0]}, {que}\n«{on}»: {100 * M[r][o]:.0f} %" + (f" de probabilidad; {100 * hecho[r][o]:.0f} % de los cambios hechos" if j == 0 else "")) for r in M], detalle=f"«{on}»\n" + "\n".join(f"{ROB[r][0]}: {100 * M[r][o]:.0f} %" + (f" de probabilidad; {100 * hecho[r][o]:.0f} % de los cambios hechos" if j == 0 else "") for r in M)) for o, (_, on, g) in enumerate(OPERADORES)]
            W.append(vista([j, cam - 1], respuesta=t, x=eje(0, 50, [], "probabilidad del operador", "%"), filas=F, leyenda=[clave(ROB[r][0], *ROBCOL[r]) for r in M])); W[-1]["_top"] = max(100 * max(M[r]) for r in M)
    h = next(q for q in (50, 60, 70, 80, 100) if max(w["_top"] for w in W) <= q)
    for w in W:
        w.pop("_top"); w["x"].update(hi=h, marcas=list(range(0, h + 1, 10)))
    return grafico("aprende", "f1", "¿Qué aprende?", "¿El AOS sin estado aprende lo que pide cada robot?",
                   "una fila por operador y un punto por robot. Cambia entre las dos mezclas: si el AOS sin estado llegara a la afinada, los puntos quedarían en el mismo lugar. Es la probabilidad que asigna, no lo que alcanza a hacer: una red sin neuronas ocultas no tiene qué borrar. Su señal es qué tan bien quedan los hijos recién creados, y borrar una neurona los daña poco.",
                   "AOS sin estado: último tercio de las corridas de la tabla, desde la uniforme y las aleatorias. Optuna: neat-snn/data/rates", W, [("Mezcla", ["La que aprende el AOS sin estado", "La afinada con Optuna"]), ("Recursos", [CAM[1][0], CAM[2][0]])], esencial=True)


# ------------------------------------------------------------------------------------------------ fase 2

IDEAS = [("mw_champ_e1", "Premiar sólo si supera al campeón", "respuesta suave", 0), ("mw_champ_e2", "Premiar sólo si supera al campeón", "respuesta fuerte", 0), ("mw_rankcen_e2", "Corregir el premio a nietos y bisnietos", "crédito", 0), ("mwg", "Adaptar sólo cuando se estanca", "compuerta", 1),
         ("sa_n", "Cada red hereda su mezcla", "", 0), ("sa_s", "Cada red hereda su mezcla", "con estado", 1), ("freno", "Frenar si la red crece sin mejorar", "regla", 1), ("freno_f", "Frenar si la red crece sin mejorar", "más firme", 1), ("timon", "Frenar y acelerar", "regla", 1),
         ("islas_libre", "Dos poblaciones que se copian la mezcla", "", 0), ("islas_mw", "Dos poblaciones que deciden cuánto adaptar", "", 0), ("qmix_n_g0", "Q-learning", "sin estado", 0), ("qmix_s_g0", "Q-learning", "con estado", 1), ("qmix_s_g05", "Q-learning", "con estado y a futuro", 1)]


def enlinea():
    def lado(ex, sem, r):
        ref = E("mullo", f"F1P20_{r}", "ref_uniforme" if r == "walker" else "ref_optuna20", sem); return razon(ex, ref)
    F = []; sm = range(701, 711); peor = {}
    filas = [("mw", "AOS sin estado de entonces (MW)", "el que había que superar", {r: lado(E("mullo", f"F1P20_{r}", "mw_ranklin_e2", sm), sm, r) for r in TRES}, None),
             ("ap", "AOS sin estado de la tesis (AP)", "mismas semillas", {r: lado(E("mullo", f"F1P20_{r}", "ap_ranklin_b08", sm), sm, r) for r in TRES}, None)]
    for b, n, nota, _ in IDEAS:
        filas.append((b, n, nota, {r: lado(E("mullo", f"F2P20_{r}", b, sm), sm, r) for r in TRES}, b))
    filas.append(("crit", "AOS con estado entrenado antes (crítico)", "otras semillas", {r: celda(2, 2, 1, r)["nivel"] for r in TRES}, None))
    for b, n, nota, Q, brazo in filas:
        V = {r: q for r, q in Q.items() if q}; corta = len(V) < 3
        if not V:
            continue
        m = min((q["r"], r) for r, q in V.items()); peor[b] = m[0] if not corta else None
        F.append((m[0], fila(n, [punto(q["r"], *ROBCOL[r], f"{n}{', ' + nota if nota else ''}\n{ROB[r][0]}: {por(q['r'])} de la afinada {ic(q)}") for r, q in V.items()], nota + (" · detenida" if corta or b.startswith("qmix") else ""), por(m[0]), f"{n}\nPeor robot: {ROB[m[1]][0]}, {por(m[0])}" + ("\nSe detuvo antes de terminar: quedaba lejos." if corta or b.startswith("qmix") else ""), resaltada=b in ("mw", "ap", "crit"),
                              ver=corridas("mullo", f"F2P20_{m[1]}", m[1], [brazo], f"{ROB[m[1]][0]} con 20 redes: {n.lower()}") if brazo else casilla(2, 2, 1, m[1]) if b == "crit" else corridas("mullo", f"F1P20_{m[1]}", m[1], ["mw_ranklin_e2" if b == "mw" else "ap_ranklin_b08"], f"{ROB[m[1]][0]} con 20 redes: AOS sin estado {'anterior (MW)' if b == 'mw' else '(AP)'}"))))
    F.sort(key=lambda q: -q[0]); ref = ("mw", "ap", "crit"); sube = [b for b, v in peor.items() if v is not None and b not in ref and v > min(peor["mw"], peor["ap"])]; mejor = max(v for b, v in peor.items() if v is not None and b not in ref)
    return grafico("enlinea", "f2", "Ideas que aprenden en la corrida", "¿Se puede aprender a usar el estado durante la misma corrida?",
                   "cada fila es una idea; cada punto, un robot; el número es el peor de los tres. Todas parten de la uniforme con 20 redes y las mismas 10 semillas, salvo el crítico. No todas usan estado: también se probaron otras formas de premiar a los operadores. Las tres de Q-learning se detuvieron antes de terminar (5 a 9 semillas, sin Walker2d) porque quedaban lejos.",
                   "F1P20 y F2P20 en mullo, semillas 701 a 710 (el crítico, 711 a 720)", [vista(x=eje_razon([p["v"] for _, f in F for p in f["puntos"]]), filas=[f for _, f in F], leyenda=[clave(ROB[r][0], *ROBCOL[r]) for r in TRES] + [clave("mezcla afinada, fija", AFIN, GUION)])],
                   respuesta=f"No lo logramos: de {len(IDEAS)} variantes, {'ninguna superó' if not sube else f'{len(sube)} superaron'} en su peor robot a un AOS sin estado, ni al de entonces (MW, {por(peor['mw'])}) ni al de la tesis (AP, {por(peor['ap'])}); la mejor llegó a {por(mejor)}. El crítico, entrenado antes con cientos de corridas, llega a {por(peor['crit'])}.")


def nivel_con():
    def t(p, b):
        x, y = (min((v[0], r, v[1]) for (c, r), v in p.items() if c == cam) for cam in (1, 2)); n2 = [v for (c, _), v in b.items() if c == 2]; d2, m2 = sum(v[0] for v in n2), sum(v[1] for v in n2)
        return (f"Casi siempre, en los tres robots donde se corrió: con recursos limitados {'ninguna' if not d2 else d2} de las {m2} partidas queda claramente por debajo (la peor da {por(y[0])}). "
                f"Con recursos amplios su peor caso es {por(x[0])} ({EN[x[1]]} desde {x[2]}).")
    return niveles("con_estado", "f2", 2, "¿Llega a la mezcla afinada?", "¿El AOS con estado llega a la mezcla afinada?", CON,
                   "cada punto es el AOS con estado (el crítico) partiendo de la uniforme, la afinada o las aleatorias 1, 3 y 5; la línea azul es la mezcla afinada, fija y de su misma tanda. Se probó con semillas nuevas, pero entre las corridas con que se entrenó hay algunas con la mezcla afinada (recursos limitados) y con estas aleatorias (recursos amplios).",
                   "la tabla de la tesis, fase 2; 10 corridas por punto, mullo", t)


def agrega():
    OP = [("Todas", None), ("La uniforme", 1), ("La afinada", 2), ("Aleatorias", 3)]; W = []
    for i, (n, caso) in enumerate(OP):
        F = []; V = []; claros = []; resto = []
        for cam in (1, 2):
            F.append(titulo(*CAM[cam]))
            for r in TRES:
                A, OA, B, OB = {}, {}, {}, {}; u = ROB[r]
                for c, k in [(1, 0), (2, 0), (3, 1), (3, 3), (3, 5)]:
                    if (caso and c != caso) or (r == "walker" and cam == 2 and c == 2):
                        continue
                    for f, Z, O in ((2, A, OA), (1, B, OB)):
                        Z.update({((c, k), s): v for s, v in tanda(cam, f, c, r, k, 0).items()}); O.update({((c, k), s): v for s, v in tanda(cam, f, c, r, k, 2).items()})
                if not A:
                    F.append(fila(u[0], [], "la afinada es la uniforme", "—")); continue
                q = con_sin(A, OA, B, OB); a, b = (float(np.mean(list(Z.values()))) / u[2] for Z in (A, B)); extra = ""
                if caso == 1 and cam == 2:          # desde la uniforme el AOS sin estado también se corrió en mullo: la diferencia tiene que verse contra las dos tandas
                    z = razon_sin_pares(A, {s: D[(h, cp, br)][s] for h, cp, br, s in ap_mullo(r)}); extra = f"\nContra el AOS sin estado corrido en mullo: {por(z['r'])} {ic(z)}"
                    if z["veredicto"] != q["veredicto"]:
                        q["veredicto"] = "empate"
                V += [q["lo"], q["hi"]]; (claros if q["veredicto"] != "empate" else resto).append((cam, r, q))
                F.append(fila(u[0], [punto(q["r"], CON if q["veredicto"] == "más" else SIN if q["veredicto"] == "menos" else GRIS, CIRC, "", q["lo"], q["hi"])], {"más": "mejor con estado", "menos": "mejor sin estado", "empate": "no se distinguen"}[q["veredicto"]], por(q["r"]),
                              f"{u[0]}, {CAM[cam][0].lower()}\nAOS con estado {a:.1f} {u[3]} · AOS sin estado {b:.1f} {u[3]}\n{por(q['r'])} {ic(q)}\nCada uno contra la afinada de su tanda: {por(q['r2'])} [{q['lo2']:.2f}, {q['hi2']:.2f}]{extra}\nClic: abrir en el Estudio.", ver=casilla(cam, 2, caso or 0, r)))
        s = lista(f"en {ROB[r][0] if r != 'idp' else 'el doble péndulo'} con {CAM[cam][0].lower()} ({'el AOS con estado' if q['r'] > 1 else 'el AOS sin estado'} rinde {por(q['r'] if q['r'] > 1 else 1 / q['r'])})" for cam, r, q in claros) if claros else ""; x, y = (por(f(q["r"] for _, _, q in resto)) for f in (min, max))
        t = f"{'Sólo es clara' if len(claros) == 1 else 'Es clara'} {s}. Las demás diferencias van de {x} a {y} y no son claras." if claros else f"En ningún robot es clara la diferencia: van de {x} a {y}."
        W.append(vista([i], respuesta=t, x=eje_razon(V, "AOS con estado / AOS sin estado", "iguales", ref_color=BLANCO), filas=F, leyenda=[clave("mejor el AOS con estado", CON), clave("mejor el AOS sin estado", SIN), clave("no se distinguen", GRIS)]))
    return grafico("agrega", "f2", "¿Con estado rinde más?", "¿El AOS con estado rinde más que el AOS sin estado?",
                   "cada punto es el resultado del AOS con estado dividido por el del AOS sin estado, partiendo de las mismas mezclas. Se corrieron con otras semillas y casi todo en otro cluster: por eso la diferencia va en color sólo si también se ve al medir cada uno contra la afinada de su tanda. No prueba que ayude mirar el estado: el AOS con estado además se entrenó antes con cientos de corridas.",
                   "la tabla de la tesis, fases 1 y 2; partidas que tienen los dos (uniforme, afinada y aleatorias 1, 3 y 5)", W, [("Partiendo de", [n for n, _ in OP])], esencial=True)


def ramas():
    L = list(csv.DictReader(open(f"{RES}/f2_confirma_xi.csv"))); W = []; NOM = lambda b, r: frase(cambio(b, r)).replace("Más ", "Más «").replace("Menos ", "Menos «") + ("»" if b.split("_")[0] in ("sube", "baja") else "")  # noqa: E731
    for j, (pre, cuando) in enumerate(((("p25", "p50"), "en el camino"), (("ini",), "desde el inicio"))):
        F = []; V = []; n = s = b_ = 0; par = []; mej = []
        for q in L:          # los cambios que ayudaron a mitad de camino y la misma mezcla desde el inicio
            i = next((z for z in L if z["robot"] == q["robot"] and z["brazo"] == "ini__" + q["brazo"].split("__")[1]), None)
            if q["brazo"][0] == "p" and float(q["ic_lo"]) > 1 and i:
                par.append(f"{unidad(q['robot'], float(q['media']), True)} y {unidad(q['robot'], float(i['media']), True)} en {EN[q['robot']]}")
        for r in TRES:
            F.append(titulo(ROB[r][0]))
            for q in L:
                p, b = q["brazo"].split("__")
                if q["robot"] != r or p not in pre:
                    continue
                v, lo, hi = float(q["razon"]), float(q["ic_lo"]), float(q["ic_hi"]); n += 1; s += lo > 1; b_ += hi < 1; u = ROB[r]; fuera = v < 0.55; V += [] if fuera else [v, max(lo, 0.55), hi]; mej += [(v, ROB[r][0])] if lo > 1 else []; col = MEJOR if lo > 1 else PEOR if hi < 1 else GRIS
                F.append(fila(NOM(b, r), [] if fuera else [punto(v, col, CIRC, "", max(lo, 0.55), hi)], {"p25": "al 25 % de la corrida", "p50": "al 50 % de la corrida", "ini": ""}[p] + ("fuera de la escala" if fuera else ""), por(v), f"{NOM(b, r)}\n{float(q['media']):.1f} {u[3]} contra {float(q['media_control']):.1f} de la mezcla afinada sin cambios\n{por(v)} [{lo:.2f}, {hi:.2f}], 20 semillas",
                              ver=corridas("xi", f"F2C_{r}", r, [q["brazo"], q["control"]], f"{ROB[r][0]}: {cambio(b, r)} {dict(p25='al 25 % de la corrida', p50='al 50 % de la corrida').get(p, cuando)}")))
        t = (f"Casi nunca: de los {n} cambios más prometedores, repetidos con 20 semillas nuevas, sólo {s} mejoran con claridad, un {100 * max(float(q['razon']) - 1 for q in L if q['brazo'][0] == 'p' and float(q['ic_lo']) > 1):.0f} % a lo más. Cambiar de mezcla en el camino deja muy poco que ganar." if j == 0 else
             f"No hay señal de que convenga cambiar en el camino: los {len(par)} cambios que ayudaron rinden casi lo mismo si esa mezcla se usa desde el inicio ({'; '.join(par)})." + (f" En {lista(sorted({q[1] for q in mej}))}, {CUANTAS[len(mej)]} mezclas fijas superan a la afinada ({lista(por(q[0]) for q in mej)}): ahí Optuna quedó corto." if len({q[1] for q in mej}) == 1 else ""))
        W.append(vista([j], respuesta=t, x=eje_razon(V, "resultado / seguir con la mezcla afinada", "sin cambiar"), filas=F, leyenda=[clave("mejora con claridad", MEJOR), clave("empeora con claridad", PEOR), clave("no se distingue", GRIS)]))
    return grafico("ramas", "f2", "¿Conviene cambiar la mezcla?", "¿Conviene cambiar la mezcla durante la corrida?",
                   "se copia la población al 25 % o al 50 % de una corrida con la mezcla afinada y se sigue con otra: «más» es el triple de probabilidad de ese operador y «menos», un tercio. Un cambio ayudó sólo si toda su raya (intervalo de 95 %) queda a la derecha; va en color. De 28 cambios por robot y momento, aquí están los que prometían. Importa porque un AOS, con o sin estado, sólo puede superar a una buena mezcla fija si conviene cambiarla en el camino.",
                   "ramas confirmadas en xi con 20 semillas nuevas, 20 redes (neat-snn/results/f2_confirma_xi.csv)", W, [("Cuándo se usa la otra mezcla", ["En el camino", "Desde el inicio"])], esencial=True)


# ------------------------------------------------------------------------------------------------ cierre

METODOS = [(0, "Mezcla fija", FIJA), (1, "AOS sin estado", SIN), (2, "AOS con estado", CON)]


def veredicto():
    F = []; N = {}; C = {}
    for cam in (1, 2):
        F.append(titulo(*CAM[cam]))
        for f, n, col in METODOS:
            L = [(c, k, z["nivel"]["veredicto"], r, z) for r in TRES for c, k, z in partidas(cam, f, r) if not (f == 0 and (c == 2 or (cam == 2 and r == "walker" and c == 1)))]
            v = collections.Counter(q[2] for q in L); t = len(L); N[(cam, f)] = (v["menos"], v["empate"], v["más"], t); com = [q for q in L if q[0] < 3 or q[1] in (1, 3, 5)]; C[(cam, f)] = (sum(q[2] == "menos" for q in com), len(com))
            que = lambda q: f"{ROB[q[3]][0]}{' desde' if f else ','} {PARTIDA[q[0]] if q[0] < 3 else PARTIDA[(3, q[1])]} ({por(q[4]['nivel']['r'])})"  # noqa: E731
            baja = [que(q) for q in L if q[2] == "menos"]; cuales = "\n" + "\n".join("· " + "; ".join(baja[i:i + 2]) for i in range(0, len(baja), 2)) if baja else ""
            F.append(fila(n, [], f"{t} {'partidas' if f else 'mezclas'}", f"{v['menos']} por debajo", f"{n}, {CAM[cam][0].lower()}: {t} {'partidas' if f else 'mezclas'} en tres robots.\n{v['más']} por encima de la afinada, {v['empate']} no se distinguen, {v['menos']} por debajo{':' if baja else '.'}{cuales}\nClic: abrir estas corridas en el Estudio.",
                          partes=[dict(v=round(v[a] / t, 4), color=b, texto=str(v[a]) if v[a] else "") for a, b in (("menos", PEOR), ("empate", GRIS), ("más", MEJOR))], ver=casilla(cam, f, 0, "")))
    s = [sum(N[(cam, f)][i] for cam in (1, 2) for f in (1, 2)) for i in range(4)]; x = lambda f: N[(2, f)]; d = lambda cam, f: f"{C[(cam, f)][0]} de {C[(cam, f)][1]}"  # noqa: E731
    return grafico("veredicto", "fin", "¿Algún AOS supera a la afinada?", "¿Algún AOS supera a la mezcla afinada?",
                   f"cada barra reparte las partidas de un método en tres robots (sin Ant, que sigue corriendo). Una partida queda por debajo o por encima sólo si todo su intervalo de 95 % cae a ese lado; con 10 corridas, una diferencia de 10 o 15 % puede pasar inadvertida. Los métodos no tienen las mismas partidas: con sólo las comunes, y en el mismo orden, quedan por debajo {d(1, 0)}, {d(1, 1)} y {d(1, 2)} (recursos amplios) y {d(2, 0)}, {d(2, 1)} y {d(2, 2)} (limitados).",
                   "la tabla de la tesis; cada partida contra la mezcla afinada de su misma tanda", [vista(x=eje(0, 1, [0, 0.25, 0.5, 0.75, 1], "parte de las partidas"), filas=F, leyenda=[clave("queda claramente por debajo", PEOR, BARRA), clave("no se distingue de la afinada", GRIS, BARRA), clave("la supera con claridad", MEJOR, BARRA)])],
                   respuesta=(f"No: de las {s[3]} partidas con AOS (con o sin estado), {'ninguna supera' if not s[2] else f'{s[2]} superan'} con claridad a la mezcla afinada. Lo que aporta es no hundirse: con recursos limitados quedan por debajo {x(0)[0]} de {x(0)[3]} mezclas fijas, {x(1)[0]} de {x(1)[3]} partidas del AOS sin estado "
                              f"y {x(2)[0] or 'ninguna'} de {x(2)[3]} del AOS con estado."), esencial=True)


def peor_caso():
    F = []; P = {}; todo = []
    for cam in (1, 2):
        F.append(titulo(*CAM[cam]))
        for f, n, col in METODOS:
            V = []
            for r in TRES:
                for c, k in [(1, 0), (2, 0), (3, 1), (3, 3), (3, 5)]:
                    z = celda(cam, f or 2, c, r, k)          # la mezcla fija, de la misma tanda que el AOS con estado
                    if not z or z.get("igual") or (f == 0 and c == 2):
                        continue
                    q = z["nivel"] if f else razon(tanda(cam, 2, c, r, k, 1), tanda(cam, 2, c, r, k, 2)); V.append((q["r"], r, PARTIDA[c] if c < 3 else PARTIDA[(3, k)], z["media"] if f else z["fija"], q, (z["media"] if f else z["fija"]) / z["afinada"]))
            V.sort(key=lambda v: (-v[0], -v[5])); m = V[-1]; P[(cam, f)] = m; todo += [v[0] for v in V] + [m[4]["lo"]]; u = ROB[m[1]]; de = " desde" if f else ","
            F.append(fila(n, [punto(v[0], apagado(col, 0.6), CIRC, f"{n}{de} {v[2]}\n{ROB[v[1]][0]}: {v[3]:.1f} {ROB[v[1]][3]}, {por(v[0])} de la afinada {ic(v[4])}", tam=0.8) for v in V[:-1]] + [punto(m[0], col, ROMBO, f"El peor caso: {u[0]}{de} {m[2]}\n{m[3]:.1f} {u[3]}, {por(m[0])} de la afinada {ic(m[4])}", m[4]["lo"], m[4]["hi"])], f"peor: {u[0]}, {m[2].replace('la ', '')}", por(m[0]),
                          f"{n}, {CAM[cam][0].lower()}: {len(V)} casos (tres robots, cada uno desde varias mezclas).\nEl peor: {u[0]}{de} {m[2]}, {por(m[0])} {ic(m[4])}.\nClic: abrir esa casilla.", ver=casilla(cam, f, 1 if m[2] == "la uniforme" else 2 if m[2] == "la afinada" else 3, m[1], int(m[2][-1]) if m[2][-1].isdigit() else 0)))
    pc = lambda c, f: f"{100 * P[(c, f)][0]:.0f} %"  # noqa: E731
    a24 = min(celda(1, 1, 3, r, k)["nivel"]["r"] for r in TRES for k in (2, 4))
    return grafico("peor_caso", "fin", "El peor caso de cada método", "Si no sé de qué mezcla partir, ¿qué método me protege?",
                   f"cada punto es un robot partiendo de una mezcla (uniforme, afinada o aleatorias 1, 3 y 5, las que tienen los tres métodos); el rombo es el peor caso y su raya, el intervalo de 95 %. Más a la derecha, más seguro. La línea azul es la mezcla afinada. Con las aleatorias 2 y 4, que el AOS con estado no tiene, el AOS sin estado baja al {100 * a24:.0f} % con recursos amplios.", "la tabla de la tesis; cada caso se compara con la mezcla afinada de su propia tanda (la mezcla fija, la que se corrió junto al AOS con estado); 10 corridas por punto",
                   [vista(x=eje_razon(todo), filas=F, leyenda=[clave("un robot desde una mezcla", apagado(BLANCO, 0.6)), clave("el peor caso", BLANCO, ROMBO), clave("mezcla afinada, fija", AFIN, GUION)])],
                   respuesta=f"Con recursos limitados, el AOS con estado: su peor caso llega al {pc(2, 2)} de la mezcla afinada; el del AOS sin estado, al {pc(2, 1)}, y el de una mezcla fija mal elegida, al {pc(2, 0)}. Pero antes pide más de 500 corridas de ese robot. Con recursos amplios, los dos AOS protegen parecido ({pc(1, 1)} sin estado, {pc(1, 2)} con estado).", esencial=True)


def costo():
    W = []; F = []
    for cam in (1, 2):
        C = [CRITICO[(cam, r)] for r in TRES]; F += [titulo(*CAM[cam]), fila("Mezcla afinada (Optuna)", [], valor="45", barra=45, color=AFIN, detalle="30 mezclas × 3 semillas en cada robot: 90 corridas a media duración, como 45 completas."), fila("AOS sin estado (AP)", [], valor="0", barra=0, color=SIN, detalle="Aprende durante la misma corrida: no necesita corridas previas."),
                                                     fila("AOS con estado (crítico)", [], valor=f"{min(C)} a {max(C)}", barra=round(float(np.mean(C))), color=CON, detalle="Corridas con que se entrenó el modelo de cada robot:\n" + "\n".join(f"{ROB[r][0]}: {CRITICO[(cam, r)]}" for r in TRES) + "\nEran corridas ya hechas para otras pruebas.")]
    a = [CRITICO[(c, r)] for c in (1, 2) for r in TRES]
    W.append(vista([0], respuesta=f"El AOS sin estado no pide corridas por robot. Afinar con Optuna cuesta como 45 corridas completas por robot (90 a media duración) y el AOS con estado se entrenó con {min(a)} a {max(a)}: hoy es el más caro.", x=eje(0, 800, [0, 200, 400, 600, 800], "corridas previas por robot"), filas=F))
    S = []; r = None; K = collections.OrderedDict()
    for l in open(f"{RES}/f2_critico_costo.txt", encoding="utf-8"):
        m = re.match(r"^(\w+): (\d+) corridas para entrenar", l)
        if m:
            r = m[1]; K[r] = []; continue
        m = re.match(r"^\s+(\d+) corridas: R2 (-?[\d.]+) \[(-?[\d.]+), (-?[\d.]+)\]", l)
        if m and r:
            K[r].append((int(m[1]), float(m[2])))
    for r in TRES:
        L = [q for q in K[r] if q[0] >= 50]; S.append(dict(nombre=ROB[r][0], color=ROBCOL[r][0], x=[q[0] for q in L], y=[max(0.0, q[1]) for q in L]))
    v = {r: dict(K[r]) for r in TRES}; fin = {r: K[r][-1][1] for r in TRES}
    W.append(vista([1], "lineas", f"Con 200 corridas el modelo ya predice en el doble péndulo el {100 * v['idp'][200] / fin['idp']:.0f} % de lo que predice con todas, y en Hopper el {100 * v['hopper'][200] / fin['hopper']:.0f} %; en Walker2d hacen falta unas 400 (con 100 o menos no predice nada). Falta probarlo corriendo el AOS con estado con esos modelos.", x=eje(45, 650, [50, 100, 200, 400, 600], "corridas para entrenar el modelo", "", log=True), y=eje(0, 0.6, [0, 0.2, 0.4, 0.6], "R²"), series=S))
    return grafico("costo", "fin", "Cuánto cuesta cada método", "¿Cuántas corridas previas necesita cada método?",
                   "corridas que hay que hacer en cada robot antes de poder usar el método. Elegir AP entre 37 configuraciones costó 1110 corridas en cada camino, una sola vez para todos los robots. En «¿Bastan menos?», la altura es qué parte del progreso predice el modelo en corridas que no vio (R²; 0 = nada); se midió con el modelo de 11 variables, y el de la tesis usa 4.", "neat-snn/results/optuna*.csv y f2_critico_costo.txt (recursos limitados); docs/metodologia-aos.md, secciones 23, 24 y 32",
                   W, [("Qué mirar", ["Corridas previas", "¿Bastan menos para el crítico?"])], esencial=True)


GRAFICOS = [controlador, optuna, cualquiera, poblacion, inflan, culpable, nube, ancla, nivel_ap, rescate, aprende, enlinea, nivel_con, agrega, ramas, veredicto, peor_caso, costo]


def main(solo=None):
    global D
    D = cargar(); t = json.load(open(os.path.join(NUMEROS, "tabla.json"), encoding="utf-8"))
    T.update({(c["camino"], c["fase"], c["caso"], c["robot"], c["mezcla"]): c for c in t["celdas"]}); G = []
    for f in GRAFICOS:
        if solo and solo not in f.__name__:
            continue
        g = f()
        if g is None:
            print(f"  {f.__name__}: faltan datos, queda fuera"); continue
        G.append(g)
        if solo is not None:
            print(f"\n[{g['id']}] {g['pregunta']}" + (f"\n   {g['respuesta']}" if g["respuesta"] else ""))
            for v in g["vistas"]:
                o = [s["opciones"][k] for s, k in zip(g["selectores"], v["clave"])]
                if v["respuesta"]:
                    print(f"   · {' / '.join(o)}: {v['respuesta']}")
                for q in v.get("filas", []):
                    print(f"        {'## ' if q.get('titulo') else ''}{q['nombre']} | {q.get('nota', '')} | {q.get('valor', '')} | " + " ".join(f"{p['v']}" for p in q.get("puntos", [])[:8]) + (f" barra {q['barra']}" if "barra" in q else ""))
                for q in v.get("series", []):
                    print(f"        {q['nombre']}: {q['y'][0]} … {q['y'][-1]}")
    if solo is not None:
        return
    p = os.path.join(NUMEROS, "graficos.json")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(dict(version=1, fecha=time.strftime("%Y-%m-%d %H:%M"), secciones=[dict(id=a, nombre=b, detalle=c) for a, b, c in SECCIONES], graficos=G), f, ensure_ascii=False, separators=(",", ":"))
    os.replace(p + ".tmp", p); print(f"graficos.json: {len(G)} gráficos, {sum(len(g['vistas']) for g in G)} vistas, {os.path.getsize(p) / 1e3:.0f} kB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--solo", help="imprime el texto de los gráficos cuyo nombre contiene esto (vacío = todos)"); main(ap.parse_args().solo)
