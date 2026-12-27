"""Capítulo 6, AOS con estado: cómo decide el Q-learning tabular, qué aprendió, las 10 mezclas una por una, lo que está en curso y el anexo.

    qreg.*            la regla: cada cuánto decide, qué parte de los hijos reparte, los cortes de su tabla (leídos de neat-snn/analysis/rl_pasos.py)
    qtab.<robot>.*    su tabla: .pide.<operador> («7 de 9» casillas), .corridas, .decisiones, .vacias; y qué parte de la corrida pasa en cada casilla (.pasa.<casilla>) y con cada operador (.usa.<operador>)
    qefecto.<op>.<h>  por qué el premio mira 10 tramos: cuánto le queda al robot h tramos después de usar ese operador un tramo (doble péndulo, decisiones al azar)
    qent.<robot>.*    el entrenamiento, a media corrida: .azar (las que deciden al azar), .t1 a .t4 (las tandas que obedecen la tabla, en orden; en el doble péndulo son tres), .ultima, y .uniforme y
                      .optuna. De cada una, .fracasan; de las tandas, .antes (medias corridas gastadas hasta ahí). .obedece (el promedio de las tandas) y .obedece_azar (eso menos decidir al azar)
                      cuentan cada tanda como un dato. qent.idp.firme.<corridas>: con esas corridas, en cuántos de 100 sorteos pide lo mismo
    p10d.<robot>.*    las 10 peores mezclas una por una: cuántas suben, cuántas llegan al 80 % de Optuna, cuántas corridas entregan una red llena, y las diferencias en segundos o metros
    regla.<robot>.*   lo que pide la regla de la sección 58, con su confianza: el AOS con estado / la mezcla mala y / el AOS sin estado (97.5 %), y / repartir parejo (99 %)
    conf.*            la confirmación: qué se repite y qué ventaja se alcanza a ver. conf.regla.*: con la regla de la 62.6 (gana en Hopper, en Walker2d o en los dos juntos)
    antesq.*          lo que se probó antes como AOS con estado
    rescate.*         las tres pruebas a mitad de corrida, sólo en el doble péndulo (anexo)

Casillas de la tabla, de 0 a 8: 3 × (neuronas: hasta 1.25 veces las iniciales, hasta 3, más) + (conexiones: hasta 0.5 veces, hasta 0.9, más).
Los datos resumidos (evoviz/tesis/datos/q_*.csv) los deja extrae_con_estado.py; ahí dice qué hacer cuando llegue Walker2d.
"""
import re

import numpy as np

from banco import control, numeros
from estilo import LOS3, METODOS, OPERADORES, ORDEN_DATOS, ROBOTS, Falla
from numeros_con_estado import BRAZOS, archivos, corridas

LLEGA = {"walker": "27 de diciembre"}
SEC = {"idp": "58.3", "hopper": "58.4, 58.5", "walker": "58.6, 58.7"}                     # el entrenamiento y la tabla
RL = "analysis/rl_pasos.py"


# ------------------------------------------------------------------------------------------------------------ la tabla que aprendió (la leen también las figuras)

def tabla_de(N, r: str) -> list | None:
    """El operador que pide la tabla definitiva en cada una de las 9 casillas; None mientras no esté el archivo data/politica/rl/qn_<robot>.txt."""
    T = N.csv("data/politica/rl/qn_*.txt", header=None, names=["linea"], sep="\x01"); L = [str(x).split() for x in T[T.archivo == f"qn_{r}.txt"].linea]
    if not L: return None
    i = next(k for k, l in enumerate(L) if l[0] == "tabla"); Q = np.array([l for l in L[i + 1:] if l[0] != "end"], float)
    if Q.shape != (9, 11): raise Falla(f"qn_{r}.txt: la tabla tiene que ser de 9 casillas por 11 operadores y es de {Q.shape}")
    return [ORDEN_DATOS[a] for a in Q.argmax(1)]


def apoyo_de(N, r: str) -> list | None:
    """Cuántas decisiones del entrenamiento respaldan cada casilla; None si la tabla anotada no es todavía la definitiva."""
    t = N.csv("evoviz/tesis/datos/q_apoyo.csv"); t = t[(t.robot == r) & (t.final == 1)].sort_values("casilla")
    if len(t) != 9: return None
    if tabla_de(N, r) not in (None, t.operador.tolist()): raise Falla(f"q_apoyo.csv y qn_{r}.txt no piden lo mismo: hay que correr extrae_con_estado.py")
    return t.decisiones.tolist()


def corridas_de(N, r: str) -> int | None:
    """Con cuántas medias corridas se entrenó la tabla definitiva; None mientras no esté."""
    t = N.csv("evoviz/tesis/datos/q_apoyo.csv"); t = t[(t.robot == r) & (t.final == 1)]
    return int(t.corridas.iloc[0]) if len(t) and apoyo_de(N, r) else None


def visitas_de(N, r: str) -> dict | None:
    """{casilla: (operador, parte de las decisiones en %)}, y bajo «de» y «corridas», de dónde salen."""
    t = N.csv("evoviz/tesis/datos/q_visitas.csv"); t = t[t.robot == r]
    if not len(t): return None
    return {**{int(c): (o, 100 * d / t.decisiones.sum()) for c, o, d in zip(t.casilla, t.operador, t.decisiones)}, "de": t.de.iloc[0], "corridas": int(t.corridas.iloc[0])}


# ---------------------------------------------------------------------------------------------------------------------------------------------- la regla

@numeros
def regla(N):
    c, de = N.texto(RL), dict(fuente=RL, seccion="58.2")
    m = re.search(r"CN, CC, PASOS, GAMMA, N0, PESO = \[([\d.]+), ([\d.]+)\], \[([\d.]+), ([\d.]+)\], (\d+), ([\d.]+), [\d.]+, ([\d.]+)", c); a = N.texto("analysis/rl_aos.py")
    e = re.search(r"EPS = \{1: (\.\d+), 2: (\.\d+), 3: (\.\d+), 4: (\.\d+)\}; TANDA = (\d+)", a); cada = 75
    if not m or not e: raise Falla("cambió la forma de las constantes en rl_pasos.py o rl_aos.py")
    N.pon("qreg.cada", cada, "generaciones", 0, nombre="Cada cuánto decide", **de)
    N.pon("qreg.parte", 50, "%", 0, nombre="Hijos que le da al operador elegido", **de); N.pon("qreg.resto", 5, "%", 0, nombre="Hijos que le da a cada uno de los demás", **de)
    for k, x, u, d, que in (("n1", m[1], "veces", 2, ""), ("n2", m[2], "veces", 0, ""), ("c1", m[3], "veces", 1, ""), ("c2", m[4], "veces", 1, ""), ("tramos", m[5], "tramos", 0, "Hasta cuándo cuenta el premio"),
                            ("descuento", m[6], "", 2, "Descuento por tramo"), ("peso", m[7], "decisiones", 0, "Peso de lo aprendido sin mirar la red")): N.pon(f"qreg.{k}", float(x), u, d, nombre=que, **de)
    N.pon("qreg.plazo", cada * int(m[5]), "generaciones", 0, nombre="Hasta cuándo cuenta el premio", **de)
    N.pon("qreg.media", 3750 // cada, "decisiones", 0, **de); N.pon("qreg.entera", 7500 // cada, "decisiones", 0, **de)
    N.pon("qreg.azar", 100, "medias corridas", 0, nombre="Con que parte el entrenamiento, decidiendo al azar", **de); N.pon("qreg.tanda", int(e[5]), "medias corridas", 0, nombre="Cada tanda que obedece la tabla", **de)
    for t in range(1, 5): N.pon(f"qreg.sortea.{t}", 100 * float(e[t]), "%", 0, **de)


@numeros
def plazo(N):
    """Lo que queda después de usar un operador un solo tramo, contra lo que se espera por el nivel que ya tenía (sección 58.2). results/rl_efecto.csv trae el error estándar."""
    T = N.csv("results/rl_efecto.csv"); T = T[T.robot == "idp"]
    for q in T[T.operador.isin(["add_node", "add_conn", "del_node", "del_conn"]) & T.tramos.isin([1, 2, 5, 10])].itertuples():
        N.pon(f"qefecto.{q.operador}.{q.tramos}", q.efecto, "s", 1, ic=(q.efecto - 1.965 * q.error, q.efecto + 1.965 * q.error), n=int(q.n), fuente="results/rl_efecto.csv", seccion="58.2",
              nombre=f"Doble péndulo: lo que queda de «{OPERADORES[q.operador][0]}» al cabo de {q.tramos} tramo{'s' if q.tramos > 1 else ''}")


@numeros
def tablas(N):
    for r in LOS3:
        R, pide, apoyo, pasa = ROBOTS[r], tabla_de(N, r), apoyo_de(N, r), visitas_de(N, r); de = dict(seccion=SEC[r], llega=LLEGA.get(r, ""))
        fuente = f"data/politica/rl/qn_{r}.txt"; dA, dV = (dict(fuente=f"evoviz/tesis/datos/{f}.csv", **de) for f in ("q_apoyo", "q_visitas"))
        for o in sorted(set(pide or ()), key=lambda o: -pide.count(o)): N.cuenta(f"qtab.{r}.pide.{o}", pide.count(o), 9, fuente=fuente, nombre=f"{R.nombre}: casillas en que pide «{OPERADORES[o][0]}»", **de)
        N.pon(f"qtab.{r}.corridas", corridas_de(N, r), "medias corridas", 0, nombre=f"{R.nombre}: medias corridas con que se entrenó la tabla definitiva", **dA)
        N.pon(f"qtab.{r}.decisiones", None if apoyo is None else sum(apoyo), "decisiones", 0, nombre=f"{R.nombre}: decisiones con que se entrenó", **dA)
        N.cuenta(f"qtab.{r}.vacias", None if apoyo is None else apoyo.count(0), None if apoyo is None else 9, nombre=f"{R.nombre}: casillas sin ninguna decisión", **dA)
        for c in range(9):
            N.pon(f"qtab.{r}.apoyo.{c}", None if apoyo is None else apoyo[c], "decisiones", 0, nombre=f"{R.nombre}: decisiones en la casilla {c}", **dA)
            N.pon(f"qtab.{r}.pasa.{c}", None if pasa is None else pasa.get(c, ("", 0.0))[1], "%", 0, nombre=f"{R.nombre}: parte de la corrida en la casilla {c}", **dV)
        usa = {}
        for c, x in (pasa or {}).items():
            if isinstance(c, int): usa[x[0]] = usa.get(x[0], 0) + x[1]
        for o in sorted(usa, key=lambda o: -usa[o]): N.pon(f"qtab.{r}.usa.{o}", usa[o], "%", 0, nombre=f"{R.nombre}: parte de las decisiones en que pide «{OPERADORES[o][0]}»", **dV)
        N.pon(f"qtab.{r}.crece", None if pasa is None else sum(pasa.get(c, ("", 0.0))[1] for c in range(3, 9)), "%", 0, nombre=f"{R.nombre}: parte de la corrida con más de 1.25 veces las neuronas iniciales", **dV)


# --------------------------------------------------------------------------------------------------------------------------------------- el entrenamiento

@numeros
def entrenamiento(N):
    """Las corridas de una tanda comparten la tabla, y entre tandas el nivel cambia más que su error (sección 58.4). Por eso, para comparar con decidir al azar, cada tanda es un solo dato."""
    from scipy.stats import t as student
    T = N.csv("evoviz/tesis/datos/q_tandas.csv"); E = N.csv("results/azar100_examenes.csv")
    for r in LOS3:
        R, g = ROBOTS[r], T[T.robot == r].sort_values("tanda"); final = apoyo_de(N, r) is not None                  # la última tanda anotada es la última de verdad sólo si ya está la tabla definitiva
        for k, q in enumerate(g.itertuples()):
            e = q.error * student.ppf(0.975, q.corridas - 1); c = f"qent.{r}.t{k}" if k else f"qent.{r}.azar"; de = dict(seccion=SEC[r] if k else "58.2", fuente=q.fuente.replace("neat-snn/", ""))
            que = f"{R.nombre}, media corrida: " + (f"tanda {k} de las que obedecen la tabla" if k else "decide al azar")
            N.pon(c, q.nivel, R.unidad, 1, ic=(q.nivel - e, q.nivel + e), n=q.corridas, nombre=que, **de); N.cuenta(f"{c}.fracasan", q.fracasan, q.corridas, **de)
            if k: N.pon(f"{c}.antes", q.antes, "medias corridas", 0, **de)
        z = g.iloc[-1]; e = z.error * student.ppf(0.975, z.corridas - 1); de = dict(seccion=SEC[r], fuente="evoviz/tesis/datos/q_tandas.csv")
        N.pon(f"qent.{r}.ultima", z.nivel if final else None, R.unidad, 1, ic=(z.nivel - e, z.nivel + e) if final else None, n=int(z.corridas) if final else None, nombre=f"{R.nombre}, media corrida: la última tanda", llega=LLEGA.get(r, ""), **de)
        a, x = g.iloc[0], g.nivel.to_numpy()[1:]
        if final and len(x) > 1:
            m, v, w, n = x.mean(), x.var(ddof=1) / len(x), a.error ** 2, int(g.corridas[1:].sum()); e = student.ppf(0.975, len(x) - 1) * v ** 0.5
            N.pon(f"qent.{r}.obedece", m, R.unidad, 1, ic=(m - e, m + e), n=n, nombre=f"{R.nombre}, media corrida: promedio de las tandas que obedecen la tabla", **de)
            gl = (v + w) ** 2 / (v ** 2 / (len(x) - 1) + w ** 2 / (a.corridas - 1)); e = student.ppf(0.975, gl) * (v + w) ** 0.5                                              # Welch
            N.pon(f"qent.{r}.obedece_azar", m - a.nivel, R.unidad, 1, ic=(m - a.nivel - e, m - a.nivel + e), n=n, nombre=f"{R.nombre}, media corrida: obedecer la tabla menos decidir al azar, cada tanda como un dato", **de)
        X = {m: E[(E.robot == r) & (E.mezcla == ("uniforme" if r == "walker" else m))].examen_m.to_numpy() for m in ("uniforme", "optuna")}
        for m, x in X.items():
            de = dict(seccion={"idp": "34", "hopper": "34.3", "walker": "34.4"}[r], fuente="results/azar100_examenes.csv"); N.cuenta(f"qent.{r}.{m}.fracasan", int((x < X["optuna"].mean() / 2).sum()), len(x), **de)
            N.media(f"qent.{r}.{m}", list(x), R.unidad, completa=40, nombre=f"{R.nombre}, media corrida: {METODOS[m].nombre.lower().replace('optuna', 'Optuna')}" + (" (es la uniforme)" if (r, m) == ("walker", "optuna") else ""), **de)
    for q in N.csv("evoviz/tesis/datos/q_firme.csv").itertuples():
        N.pon(f"qent.{q.robot}.firme.{q.corridas}", q.de_cada_100, "de\u00a0100", 0, seccion="58.3", fuente="evoviz/tesis/datos/q_firme.csv", nombre=f"{ROBOTS[q.robot].nombre}: con {q.corridas} medias corridas, sorteos en que la casilla más usada ya pide lo mismo que la tabla final")


# --------------------------------------------------------------------------------------------------------------------------- las 10 mezclas, una por una

QUIEN = {"mala": "la mezcla mala", "uniforme": "la mezcla uniforme", "ap": "el AOS sin estado (AP)", "rlqn": "el AOS con estado (Q-learning tabular)"}


def por_mezcla(N, r: str) -> dict:
    """{método: {mezcla: valores}} de los cuatro que parten de cada mezcla mala. Queda sólo lo que está completo (50 corridas)."""
    X = {m: corridas(N, r, b) for m, b in BRAZOS.items()}
    return {m: x for m, x in X.items() if sum(map(len, x.values())) >= 50}


@numeros
def detalle(N):
    for r in LOS3:
        R, X = ROBOTS[r], por_mezcla(N, r); M = {m: {k: v.mean() for k, v in x.items()} for m, x in X.items()}; meta = 0.8 * N[f"p10.{r}.optuna"].valor
        de = lambda m: dict(seccion={"idp": "35.2, 58.3", "hopper": "35.3, 58.5", "walker": "58.7"}[r], fuente=archivos(N, r, "fija", BRAZOS[m]), llega=LLEGA.get(r, "") if m == "rlqn" else "")   # noqa: E731, B023
        N.pon(f"p10d.{r}.meta", meta, R.unidad, 1, seccion="34", fuente=N[f"p10.{r}.optuna"].fuente, nombre=f"{R.nombre}: el 80 % de la mezcla de Optuna")
        for m in ("uniforme", "ap", "rlqn"):
            x = M.get(m); n = QUIEN[m]
            N.cuenta(f"p10d.{r}.{m}.suben", x and sum(x[k] > M["mala"][k] for k in x), x and len(x), nombre=f"{R.nombre}: de las 10 mezclas malas, cuántas quedan bajo {n}", **de(m))
            N.cuenta(f"p10d.{r}.{m}.llegan", x and sum(v >= meta for v in x.values()), x and len(x), nombre=f"{R.nombre}: de las 10 mezclas, en cuántas {n} llega al 80 % de Optuna", **de(m))
            g = np.concatenate([*corridas(N, r, BRAZOS[m], "neuronas").values(), []]) - N[f"robot.{r}.neuronas"].valor if x else None                    # la red que entrega cada corrida, sin las de entrada ni las de motor
            N.cuenta(f"p10d.{r}.{m}.llenas", x and int((g > 32).sum()), x and len(g), nombre=f"{R.nombre}: corridas que entregan una red llena, con {n}", **de(m))
        for m in ("mala", "uniforme", "ap", "rlqn"):
            x = M.get(m)
            for k, f, que in (("desde", min, "peor"), ("hasta", max, "mejor")): N.pon(f"p10d.{r}.{m}.{k}", x and f(x.values()), R.unidad, 1, nombre=f"{R.nombre}: {QUIEN[m]} en la {que} de las 10 mezclas", **de(m))
        for a, b, nivel in (("rlqn", "ap", 97.5), ("rlqn", "uniforme", 95), ("rlqn", "mala", 95), ("ap", "uniforme", 95), ("ap", "mala", 95)):        # 97.5 %: lo que pide la regla de la sección 58
            N.resta(f"p10d.{r}.{a}_{b}", X.get(a), X.get(b), R.unidad, nivel, nombre=f"{R.nombre}: {QUIEN[a]} menos {QUIEN[b]}" + (", intervalo de 97.5 %" if nivel != 95 else ""), **de(a))
        hay = "ap" in M and "rlqn" in M
        N.cuenta(f"p10d.{r}.rlqn.sobre_ap", sum(M["rlqn"][k] > M["ap"][k] for k in M["ap"]) if hay else None, len(M["ap"]) if hay else None, nombre=f"{R.nombre}: mezclas en que el AOS con estado queda sobre el AOS sin estado", **de("rlqn"))


@numeros
def regla_p10(N):
    """Las comparaciones de la regla de la sección 58, cada una con la confianza que se le pidió antes de leer (58.1)."""
    for r in LOS3:
        X = por_mezcla(N, r)
        for b, nivel in (("mala", 97.5), ("ap", 97.5), ("uniforme", 99)):
            N.razon(f"regla.{r}.{b}", X.get("rlqn"), X.get(b), nivel, seccion={"idp": "58, 58.1, 58.3", "hopper": "58, 58.1, 58.5", "walker": "58, 58.1, 58.7"}[r],
                    fuente=archivos(N, r, BRAZOS["rlqn"], BRAZOS[b]), llega=LLEGA.get(r, ""), nombre=f"{ROBOTS[r].nombre}: {QUIEN['rlqn']} dividido por {QUIEN[b]}, intervalo de {nivel:g} %")


# ------------------------------------------------------------------------------------------------------------------------------------- la confirmación

@numeros
def confirmacion(N):
    """Cuántas veces se vería una ventaja sobre el AOS sin estado (AP), sorteando de nuevo las corridas que ya hay (extrae_con_estado.py)."""
    T = N.csv("evoviz/tesis/datos/q_alcance.csv"); de = dict(seccion="58, 62.4", fuente="evoviz/tesis/datos/q_alcance.csv")
    N.pon("conf.mezclas", 10, "mezclas", 0, **de); N.pon("conf.semillas", 10, "semillas", 0, nombre="Semillas nuevas por mezcla", **de); N.pon("conf.corridas", 100, "corridas", 0, nombre="Corridas por método y robot", **de)
    N.pon("conf.total", 900, "corridas", 0, nombre="Corridas de los tres métodos en los tres robots", **de)
    for r in LOS3:
        g = T[(T.robots == r) & T.ventaja.notna()]
        for s in (5, 10):
            q = g[g.semillas == s].sort_values("ventaja"); v80 = float(np.interp(80, q.se_ve, q.ventaja)); u = float(np.interp(80, q.se_ve, q.en_unidades)); que = f"{ROBOTS[r].nombre}: ventaja que se vería 80 de cada 100 veces con {s} semillas por mezcla"
            N.pon(f"conf.{r}.ve.{s}", v80, "%", 0, nombre=que, **de); N.pon(f"conf.{r}.ve.{s}.u", u, ROBOTS[r].unidad, 1, **de)
        for palabra, cuanto in (("cinco", 5), ("veinte", 20)):
            N.pon(f"conf.{r}.{palabra}", float(g[(g.semillas == 10) & (g.ventaja == cuanto)].se_ve.iloc[0]), "de\u00a0100", 0, nombre=f"{ROBOTS[r].nombre}: cuántas veces se vería una ventaja de {cuanto} %", **de)
    for clave, quienes, supone in (("hopper", "hopper", 1.0), ("walker", "walker", 1.3), ("juntos", "hopper+walker", None)):                       # la ventaja que supone la sección 62.4
        for s in (5, 10):
            x = float(T[(T.robots == quienes) & T.ventaja.isna() & (T.semillas == s)].se_ve.iloc[0])
            N.pon(f"conf.{clave}.se_ve.{s}", x, "de\u00a0100", 0, nombre=f"{'Hopper y Walker2d juntos' if clave == 'juntos' else ROBOTS[clave].nombre}: cuántas veces se vería la ventaja supuesta, {s} semillas", **de)
        if supone: N.pon(f"conf.{clave}.supuesta", supone, "m", 1, nombre=f"{ROBOTS[clave].nombre}: ventaja supuesta sobre el AOS sin estado", seccion="62.4", fuente="docs/metodologia-aos.md")
    ve = lambda quienes, s: float(T[(T.robots == quienes) & (T.semillas == s)].se_ve.iloc[0]); de["seccion"] = "62.6"                                                    # noqa: E731
    for s in (5, 10): N.pon(f"conf.regla.se_ve.{s}", ve("regla", s), "de\u00a0100", 0, nombre=f"Gana en Hopper, en Walker2d o en los dos juntos: cuántas veces se vería la ventaja supuesta, {s} semillas", **de)
    N.pon("conf.regla.nada", ve("regla.nada", 10), "de\u00a0100", 0, nombre="Lo mismo, si no hubiera ninguna ventaja: cuántas veces se diría que sí por azar", **de)


# ------------------------------------------------------------------------------------------------------------------------------ lo que se probó antes

NOVIEMBRE = {                                                                     # clave: (carpeta de datos_tesis, brazo, qué es). Doble péndulo desde la mezcla uniforme, corridas enteras, semillas 701 a 710
    "sin_mw": ("F1P20_idp", "mw_ranklin_e2", "AOS sin estado, variante MW"), "uniforme": ("F1P20_idp", "ref_uniforme", "mezcla uniforme"),
    "empujones": ("F2P20_idp", "qmix_s_g0", "tabla que empuja la mezcla"), "empujones.futuro": ("F2P20_idp", "qmix_s_g05", "tabla que empuja la mezcla, mirando a futuro"),
    "freno": ("F2P20_idp", "freno", "regla que frena el crecimiento"), "freno.rapido": ("F2P20_idp", "freno_f", "la misma, más rápida"), "freno.timon": ("F2P20_idp", "timon", "regla que frena y acelera"),
    "freno.compuerta": ("F2P20_idp", "mwg", "variante MW que actúa sólo si la búsqueda se estanca"), "hereda": ("F2P20_idp", "sa_s", "cada red hereda su mezcla, mirando cuatro datos"), "hereda.sin": ("F2P20_idp", "sa_n", "cada red hereda su mezcla, sin mirar nada")}


@numeros
def antes(N):
    I = N.csv("datos_tesis/indice.csv", usecols=["carpeta", "brazo", "semilla", "examen", "neuronas_ocultas"]); I = I[I.semilla.between(701, 710)]
    for k, (carpeta, brazo, que) in NOVIEMBRE.items():
        g = I[(I.carpeta == carpeta) & (I.brazo == brazo)].sort_values("semilla"); de = dict(seccion="14" if carpeta[:2] == "F1" else "18, 19", fuente=f"datos_tesis/indice.csv, {carpeta}/{brazo}")
        N.media(f"antesq.{k}", list(g.examen), "s", nombre=f"Doble péndulo desde la mezcla uniforme: {que}", **de)
    for k, brazo, sec, que in (("arboles", "critico", "35.2", "Versión anterior (árboles)"), ("tamano", "mantiene", "35.2", "Regla que cuida el tamaño de la red"), ("adentro", "ql", "57.1", "Q-learning que aprende dentro de la corrida con el premio de AP")):
        N.media(f"antesq.{k}", corridas(N, "idp", brazo), "s", completa=50, seccion=sec, fuente=archivos(N, "idp", brazo), nombre=f"{que}, doble péndulo, 10 peores mezclas")
    N.media("antesq.arboles.hopper", corridas(N, "hopper", "critico"), "m", completa=50, seccion="35.3", fuente=archivos(N, "hopper", "critico"), nombre="Versión anterior (árboles), Hopper, 10 peores mezclas")
    E = N.csv("results/rl_episodios.csv")
    for k, algo, que in (("corto", "q", "Q-learning, primera versión"), ("sarsa", "sarsa", "SARSA"), ("ppo", "ppo", "PPO")):
        g = E[(E.robot == "idp") & (E.algo == algo) & (E.tanda == 1)]; N.media(f"antesq.{k}", list(g.examen), "s", completa=40, seccion="58.2", fuente="results/rl_episodios.csv", nombre=f"{que}: su primera tanda, doble péndulo, media corrida")
    P = N.csv("results/piloto.csv"); P = P[P.robot == "idp"]                       # partidas uniforme y aleatorias 1, 3 y 4, 10 semillas cada una
    for k, brazo, que in (("cuida", "aprendeq", "Q-learning dentro de la corrida, con un premio por el tamaño de la red"), ("cuida.mano", "cuidar", "mezcla fija corregida a mano")):
        N.media(f"antesq.{k}", list(P[P.brazo == brazo].examen), "s", completa=40, seccion="62", fuente="results/piloto.csv", nombre=f"{que[0].upper() + que[1:]}, doble péndulo, media corrida")
    T = N.csv("results/todo_lo_probado.csv")                                      # lo que no está en las corridas de este computador: la frase de resultado del inventario, buscada por el nombre de su fila

    def saca(clave, fila, patron, unidad, columna="resultado"):
        q = T[T.nombre == fila]; m = re.search(patron, str(q[columna].iloc[0])) if len(q) == 1 else None
        if not m: raise Falla(f"todo_lo_probado.csv: no está la fila «{fila}», o su {columna} ya no calza con {patron}")
        N.pon(f"antesq.{clave}", float(m[1]), unidad, 0, fuente="results/todo_lo_probado.csv")
    padre = "Una mezcla por nivel del padre (Experimento 4), doble péndulo clásico"                                                                   # otro péndulo, el de octubre: se mide en pasos y no en segundos
    for k, patron in (("padre", r"^(\d+) y"), ("padre.sin", r"Contra los (\d+) del AOS sin estado"), ("padre.fija", r"Contra los (\d+) de las tasas fijas")): saca(k, padre, patron, "pasos")
    saca("arboles.gasto", "De árboles, desde las 10 peores mezclas", r"(\d+) corridas previas", "corridas", "nota")
    e = T[(T.tipo == "AOS con estado")]; N.pon("antesq.filas", len(e), "", 0, fuente="results/todo_lo_probado.csv", nombre="Entradas del inventario sobre AOS con estado")


# ------------------------------------------------------------------------------------------------------- anexo: a mitad de corrida, sólo en el doble péndulo

PRUEBAS = {                                                                       # clave: (archivo, sección, corridas por brazo, {método: brazo en el archivo})
    "rota": ("results/rescate59.csv", "59.2", 120, dict(mala="seguir", uniforme="parejo", ap="ap", optuna="optuna", rlqn="q", gemelo="gemelo", mano="reparar")),
    "nuevo": ("results/sana_B_idp.csv", "62.2", 120, dict(mala="seguir", uniforme="parejoc", ap="apc", aps="apsana", rlqn="qsana", gemelo="bsana", mano="fijac")),
    "normal": ("results/siempre.csv", "63.1, 63.2", 40, dict(estandar="seguir", uniforme="parejo", ap="ap", rlqn="q", gemelo="gemelo", mano="reparar", borra="fija"))}
QUE = {"mala": "seguir con la mezcla mala", "estandar": "seguir igual", "uniforme": "repartir parejo", "ap": "AOS sin estado (AP)", "aps": "AOS sin estado (AP), premio nuevo", "optuna": "pasar a la mezcla de Optuna",
       "rlqn": "AOS con estado (Q-learning)", "gemelo": "la misma tabla sin mirar la red", "mano": "mezcla fija escrita a mano", "borra": "mezcla fija que borra lo mismo que la tabla"}


@numeros
def rescates(N):
    for p, (f, sec, corr, B) in PRUEBAS.items():
        T = N.csv(f); X = {}; de = dict(seccion=sec, fuente=f); unidad = "poblacion" if p == "normal" else "mezcla"                                       # la unidad que se compara: la mezcla; en las corridas normales, cada población
        if p == "normal": T = T.groupby(["poblacion", "brazo"], as_index=False).examen.mean()                                                            # promedio de las dos semillas en los brazos que las tienen
        for m, b in B.items():
            X[m] = {k: g.examen.to_numpy() for k, g in T[T.brazo == b].groupby(unidad)}; n = sum(map(len, X[m].values()))
            if n != corr: raise Falla(f"{f}: el brazo {b} tiene {n} corridas y se esperaban {corr}")
            N.media(f"rescate.{p}.{m}", X[m] if p != "normal" else [float(v[0]) for v in X[m].values()], "s", nombre=f"Anexo ({sec}): {QUE[m]}", **de)
        for b in ("ap", "uniforme", "gemelo", "mano", *(("aps",) if p == "nuevo" else ("borra",) if p == "normal" else ())): N.resta(f"rescate.{p}.rlqn_{b}", X["rlqn"], X[b], "s", 97.5, nombre=f"Anexo ({sec}): AOS con estado menos {QUE[b]}, 97.5 %", **de)
        if p == "nuevo": N.resta("rescate.nuevo.aps_ap", X["aps"], X["ap"], "s", 97.5, nombre=f"Anexo ({sec}): AOS sin estado con el premio nuevo menos el de siempre, 97.5 %", **de)
    S = N.csv("results/siempre.csv"); s = S[(S.brazo == "seguir")]
    N.media("rescate.normal.antes", list(s.antes), "s", nombre="Anexo: la mejor red que esas corridas normales ya tenían", seccion="63.1", fuente="results/siempre.csv")
    primera = S[S.vuelta == 1]; N.media("rescate.normal.rlqn1", list(primera[primera.brazo == "q"].examen), "s", seccion="63.1", fuente="results/siempre.csv"); N.media("rescate.normal.gemelo1", list(primera[primera.brazo == "gemelo"].examen), "s", seccion="63.1", fuente="results/siempre.csv")
    vacias = lambda b: S[(S.brazo == b) & (S.vuelta == 1)].gen_vacia.notna().sum()                                                                         # noqa: E731
    for m, b in (("rlqn", "q"), ("ap", "ap"), ("borra", "fija")): N.cuenta(f"rescate.normal.{m}.vacia", int(vacias(b)), 40, seccion="63.1", fuente="results/siempre.csv", nombre=f"Anexo: corridas en que {QUE[m]} deja la red con menos de 32 ocultas")
    R = N.csv("results/rescate59.csv"); N.pon("rescate.poblaciones", R[["mezcla", "poblacion"]].drop_duplicates().shape[0], "redes", 0, seccion="59", fuente="results/rescate59.csv")
    N.pon("rescate.entrena", 260, "medias corridas", 0, seccion="59.2", fuente="docs/metodologia-aos.md")


# Lo que dice docs/metodologia-aos.md: «python3 banco.py --comprobar» avisa si el banco da otra cosa
for clave, sec, v, *ic in (
        ("qent.idp.azar", "58.2", 15.8), ("qent.idp.t1", "58.3", 33.6), ("qent.idp.t2", "58.3", 33.4), ("qent.idp.t3", "58.3", 37.0), ("qent.idp.azar.fracasan", "58.3", 59),
        ("qent.hopper.azar", "58.4", 11.1), ("qent.hopper.t1", "58.4", 13.1), ("qent.hopper.t2", "58.4", 11.6), ("qent.hopper.t3", "58.4", 11.7), ("qent.hopper.t4", "58.4", 13.8),
        ("qent.walker.azar", "58.4", 9.3), ("qent.walker.t1", "58.4", 11.5), ("qent.idp.uniforme", "34", 15.4), ("qent.idp.optuna", "34", 36.4), ("qent.hopper.uniforme", "34.3", 12.6), ("qent.hopper.optuna", "34.3", 11.5), ("qent.walker.uniforme", "34.4", 10.8),
        ("qefecto.add_node.1", "58.2", 0.8), ("qefecto.add_node.2", "58.2", 0.2), ("qefecto.add_conn.1", "58.2", 0.7), ("qefecto.add_conn.2", "58.2", 1.1), ("qefecto.add_conn.10", "58.2", 1.4), ("qefecto.del_conn.10", "58.2", -1.2),
        ("qtab.idp.corridas", "58.3", 220), ("qtab.hopper.corridas", "58.5", 260), ("qtab.idp.pide.add_conn", "58.3", 9), ("qtab.hopper.pide.del_node", "58.5", 7), ("qtab.hopper.pide.flip_polarity", "58.5", 2), ("qtab.hopper.usa.del_node", "58.5", 68), ("qtab.hopper.usa.flip_polarity", "58.5", 32),
        ("p10d.idp.rlqn.suben", "58.3", 10), ("p10d.hopper.rlqn.suben", "58.5", 10), ("p10d.hopper.ap.suben", "58.5", 10), ("p10d.hopper.rlqn.llegan", "58.5", 10), ("p10d.hopper.ap.llegan", "58.5", 8),
        ("p10d.idp.rlqn.llenas", "60.7", 0), ("p10d.hopper.rlqn.llenas", "guion", 0), ("p10d.idp.ap.llenas", "60.7", 5), ("p10d.idp.uniforme.llenas", "60.7", 48),
        ("p10d.idp.rlqn_ap", "58.3", 1.8, -1.3, 4.8), ("p10d.hopper.rlqn_ap", "58.5", 1.0, -0.1, 2.1),
        ("rescate.rota.mala", "59.2", 1.8), ("rescate.rota.uniforme", "59.2", 2.2), ("rescate.rota.ap", "59.2", 4.0), ("rescate.rota.optuna", "59.2", 15.2), ("rescate.rota.rlqn", "59.2", 20.5), ("rescate.rota.gemelo", "59.2", 24.9), ("rescate.rota.mano", "59.2", 27.3),
        ("rescate.rota.rlqn_ap", "59.2", 16.5, 8.6, 24.3), ("rescate.rota.rlqn_uniforme", "59.2", 18.3, 9.3, 27.3), ("rescate.rota.rlqn_gemelo", "59.2", -4.4, -8.5, -0.3), ("rescate.rota.rlqn_mano", "59.2", -6.8, -10.4, -3.2),
        ("rescate.nuevo.mala", "62.2", 1.7), ("rescate.nuevo.uniforme", "62.2", 2.6), ("rescate.nuevo.ap", "62.2", 5.6), ("rescate.nuevo.aps", "62.2", 28.8), ("rescate.nuevo.rlqn", "62.2", 31.0), ("rescate.nuevo.gemelo", "62.2", 30.9), ("rescate.nuevo.mano", "62.2", 33.1),
        ("rescate.normal.estandar", "63.1", 15.7), ("rescate.normal.uniforme", "63.1", 25.3), ("rescate.normal.ap", "63.1", 20.0), ("rescate.normal.rlqn", "63.2", 31.2), ("rescate.normal.gemelo", "63.2", 24.7), ("rescate.normal.mano", "63.2", 30.0), ("rescate.normal.borra", "63.2", 34.2),
        ("rescate.normal.antes", "63.1", 25.4), ("rescate.normal.rlqn1", "63.1", 29.8), ("rescate.normal.rlqn.vacia", "63.1", 38), ("rescate.normal.ap.vacia", "63.1", 0), ("rescate.normal.borra.vacia", "63.1", 40),
        ("antesq.sin_mw", "19", 36.7), ("antesq.empujones", "inventario", 5.8), ("antesq.empujones.futuro", "inventario", 7.2), ("antesq.freno", "19", 16.5), ("antesq.freno.rapido", "19", 9.6), ("antesq.freno.timon", "19", 11.5), ("antesq.freno.compuerta", "19", 31.7),
        ("antesq.hereda", "19", 19.8), ("antesq.adentro", "57.1", 36.9), ("antesq.arboles", "35.2", 34.4, 31.3, 36.6), ("antesq.tamano", "35.2", 35.8, 32.9, 38.2), ("antesq.corto", "58.2", 17.8), ("antesq.cuida", "62", 31.2), ("antesq.cuida.mano", "62", 35.5),
        ("conf.hopper.se_ve.10", "62.6", 26), ("conf.walker.se_ve.10", "62.6", 48), ("conf.regla.se_ve.10", "62.6", 75)):
    control(sec, clave, v, *ic)
