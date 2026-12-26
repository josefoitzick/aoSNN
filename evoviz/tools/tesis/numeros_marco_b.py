"""Capítulos 1 y 2: los números de la neurona, de la sinapsis, del Q-learning y de la línea de tiempo, leídos del código o de los resultados.

    marco.ops                                   cuántos operadores hay
    neu.<tipo>.a, .b, .c, .d y .disparos        los seis tipos de neurona y cuántas veces dispara cada uno con la corriente de la figura; .fino, con un paso cien veces más fino que el del simulador (sólo los dos que disparan más seguido)
    neu.umbral (mV)   neu.tipos   neu.base.min y .max (corriente base)   neu.corriente y neu.ms (lo que muestra la figura)
    sinap.peso.max, .inicial y .excita (de cada 100 conexiones nuevas)   sinap.tau.min y .max (ms)   sinap.exc.queda e .inh.queda (qué parte queda a los 20 ms)
    marco.q.*                                   el Q-learning tal como está programado: .casillas .cada .parte .resto .tramos .plazo .gamma .peso .n1 .n2 .c1 .c2 .azar .tanda .media .eps1 a .eps4
    marco.q.<robot>.margen                      cuánto le saca la mejor nota a la segunda: en el doble péndulo, lo menos; en Hopper, lo más
    marco.q.hopper.primera                      situaciones en que la tabla de Hopper pedía invertir signo cuando sólo tenía las corridas al azar
    recor.<etapa>, recor.total                  corridas de cada etapa de la línea de tiempo
    marco.<robot>.ap_optuna                     AOS sin estado (AP) menos la mezcla de Optuna, desde las 10 peores mezclas. En Walker2d la de Optuna es la uniforme: sirve ap10.walker.ap_uniforme
    marco.nota.<operador>                       la nota promedio de ese operador en Hopper, de 0 a 1: lo que dibuja la franja de «familias»
"""
import math
import re

import numpy as np

from banco import bordes, numeros, promedio, remuestrea
from estilo import LOS3, OPERADORES, ORDEN_DATOS, ROBOTS, Falla
from numeros_con_estado import SECCION, archivos, corridas

# código en neuron.cpp: (nombre, nombre en inglés, cómo dispara con la corriente de la figura), en el orden de config.hpp
NEURONAS = {"REGULAR_SPIKING": ("Disparo regular", "regular spiking", "lentos y parejos"), "FAST_SPIKING": ("Disparo rápido", "fast spiking", "muy seguidos"),
            "INTRINSICALLY_BURSTING": ("Ráfaga inicial", "intrinsically bursting", "dos juntos y luego de a uno"), "CHATTERING": ("Ráfagas seguidas", "chattering", "en grupos"),
            "LOW_THRESHOLD_SPIKING": ("Umbral bajo", "low-threshold spiking", "rápidos al comienzo"), "RESONATOR": ("Resonador", "resonator", "seguidos y disparejos")}
CORRIENTE, ESPERA, DURA = 10, 20, 200                      # la figura: 20 ms sin corriente y 200 ms con 10
FINO, MUY_SEGUIDO = 100, ("FAST_SPIKING", "RESONATOR")      # con cuánto paso menos se repite la cuenta, y en qué tipos


def dispara(parametros, corriente, ms, umbral=30.0, dt=1.0):
    """El voltaje paso a paso y en qué pasos dispara, con las mismas cuentas de IzhikevichNeuron::step. ms: cuántos pasos (con dt = 1, milisegundos). corriente: función del paso."""
    a, b, c, d = parametros; v, u, V, D = c, b * c, [], []
    for t in range(ms):
        for _ in range(2): v += (0.04 * v * v + 5 * v + 140 - u + corriente(t)) * dt / 2; u += a * (b * v - u) * dt / 2
        if v >= umbral: D.append(t); V.append(umbral); v = c; u += d
        else: V.append(v)
    return V, D


def tabla_ql(N, robot):
    """La tabla que aprendió el Q-learning en ese robot: 9 situaciones × 11 operadores, en el orden de ORDEN_DATOS."""
    L = N.texto(f"data/politica/rl/qn_{robot}.txt").split("\n"); i = next(k for k, x in enumerate(L) if x.startswith("tabla "))
    return np.array([[float(v) for v in x.split()] for x in L[i + 1:i + 10]])


@numeros
def idea(N): N.pon("marco.ops", len(OPERADORES), "operadores", 0, fuente="src/operators.cpp")


@numeros
def segunda_hipotesis(N):
    for r in ("idp", "hopper"):
        A, L = corridas(N, r, "ap"), corridas(N, r, "optuna")
        N.pon(f"marco.{r}.ap_optuna", promedio(A) - promedio(L), ROBOTS[r].unidad, 1, ic=bordes(remuestrea(A) - remuestrea(L, semilla=2)), seccion=SECCION[r], fuente=archivos(N, r, "ap", "optuna"), nombre=f"AOS sin estado (AP) menos la mezcla de Optuna, {ROBOTS[r].nombre}")


def notas(N) -> np.ndarray:
    """La nota promedio de cada operador en Hopper, en el orden de ORDEN_DATOS: el lugar de sus hijos entre los de su generación, con la mezcla uniforme."""
    return N.csv("results/rango_hijo.csv").query("robot == 'hopper'").set_index("operador").media.reindex(ORDEN_DATOS).to_numpy()


@numeros
def familias(N):
    x = dict(zip(ORDEN_DATOS, notas(N)))
    if max(x, key=x.get) != "i_offset": raise Falla(f"en la franja de «familias» ya no gana corriente base: gana {max(x, key=x.get)}")
    for o in ("i_offset", "del_node"): N.pon(f"marco.nota.{o}", x[o], "", 2, nombre=f"Nota promedio de {OPERADORES[o][0]} en Hopper, con la mezcla uniforme", fuente="results/rango_hijo.csv")


@numeros
def neurona(N):
    cpp, hpp = N.texto("snn-simulator/src/core/neuron.cpp"), N.texto("snn-simulator/include/core/neuron.hpp"); conf = N.texto("include/neat/config.hpp")
    usa = re.findall(r"NeuronType::([A-Z_]+)", re.search(r"neuron_types = \{(.+?)\}", conf, re.S).group(1))
    if usa != list(NEURONAS): raise Falla(f"los tipos de neurona de config.hpp cambiaron: {usa}")
    umbral = float(re.search(r"V_THRESHOLD = ([\d.]+)", hpp).group(1)); fijo = lambda k: float(re.search(rf"\b{k}\s*=\s*(-?[\d.]+)", conf).group(1))      # noqa: E731
    meta, cfg = dict(fuente="snn-simulator/src/core/neuron.cpp"), dict(fuente="include/neat/config.hpp")
    N.pon("neu.umbral", umbral, "mV", 0, nombre="Voltaje con que dispara", fuente="snn-simulator/include/core/neuron.hpp"); N.pon("neu.tipos", len(usa), "tipos", 0, nombre="Tipos de neurona que puede usar", **cfg)
    N.pon("neu.corriente", CORRIENTE, "", 0, fuente="la figura"); N.pon("neu.ms", DURA, "ms", 0, fuente="la figura")
    N.pon("neu.base.min", fijo("i_offset_min"), "", 0, **cfg); N.pon("neu.base.max", fijo("i_offset_max"), "", 0, **cfg)
    for t in usa:
        P = {tuple(map(float, m)) for m in re.findall(rf"case NeuronType::{t}:\s*a = ([-\d.]+);\s*b = ([-\d.]+);\s*c = ([-\d.]+);\s*d = ([-\d.]+);", cpp)}
        if len(P) != 1: raise Falla(f"{t}: neuron.cpp trae {len(P)} juegos de parámetros y tiene que haber uno")
        p, k = P.pop(), t.lower()
        for n, v in zip("abcd", p): N.pon(f"neu.{k}.{n}", v, "", len(f"{v:g}".partition(".")[2]), **meta)
        N.pon(f"neu.{k}.disparos", sum(x >= ESPERA for x in dispara(p, lambda s: CORRIENTE if s >= ESPERA else 0, ESPERA + DURA, umbral)[1]), "disparos", 0, nombre=f"{NEURONAS[t][0]}: disparos en {DURA} ms", fuente="simulada como en neuron.cpp")
        if t in MUY_SEGUIDO:
            D = dispara(p, lambda s: CORRIENTE if s >= FINO * ESPERA else 0, FINO * (ESPERA + DURA), umbral, 1 / FINO)[1]
            N.pon(f"neu.{k}.fino", sum(x >= FINO * ESPERA for x in D), "disparos", 0, nombre=f"{NEURONAS[t][0]}: disparos en {DURA} ms con un paso cien veces más fino", fuente="simulada con pasos de 0.01 ms")


@numeros
def sinapsis(N):
    conf = N.texto("include/neat/config.hpp"); fijo = lambda k: float(re.search(rf"\b{k}\s*=\s*(-?[\d.]+)", conf).group(1)); cfg = dict(fuente="include/neat/config.hpp")      # noqa: E731
    tau = {k: float(v) for k, v in re.findall(r"double (tau_exc|tau_inh) = ([\d.]+)", N.texto("snn-simulator/include/core/neuron.hpp"))}
    if tau != {"tau_exc": N["ctrl.exc"].valor, "tau_inh": N["ctrl.inh"].valor}: raise Falla(f"las constantes de tiempo de la sinapsis cambiaron: {tau}")
    N.pon("sinap.peso.max", fijo("w_max"), "", 0, nombre="Peso más grande", **cfg); N.pon("sinap.peso.inicial", fijo("w_init_max"), "", 0, nombre="Peso más grande al comienzo", **cfg)
    N.pon("sinap.peso.excita", 100 * fijo("p_excitatory"), "%", 0, nombre="Conexiones que nacen excitando", **cfg)
    N.pon("sinap.tau.min", fijo("tau_min"), "ms", 0, nombre="Constante de tiempo más corta", **cfg); N.pon("sinap.tau.max", fijo("tau_max"), "ms", 0, nombre="Constante de tiempo más larga", **cfg)
    for k, n in (("exc", "que excita"), ("inh", "que frena")): N.pon(f"sinap.{k}.queda", 100 * math.exp(-20 / tau[f"tau_{k}"]), "%", 0, nombre=f"Lo que queda a los 20 ms de una {n}", fuente="snn-simulator/src/core/neuron.cpp")


@numeros
def qlearning(N):
    pasos, aos, pob = N.texto("analysis/rl_pasos.py"), N.texto("analysis/rl_aos.py"), N.texto("src/population.cpp"); de = dict(fuente="analysis/rl_pasos.py", seccion="58.2")
    n1, n2, c1, c2, tramos, gamma, peso = map(float, re.search(r"CN, CC, PASOS, GAMMA, N0, PESO = \[([\d.]+), ([\d.]+)\], \[([\d.]+), ([\d.]+)\], (\d+), ([\d.]+), [\d.]+, ([\d.]+)", pasos).groups())
    cada = int(re.search(r"# te: (\d+)", pasos).group(1)); parte, resto = map(float, re.search(r'"([\d.]+)" if i == a else "([\d.]+)" for i in range\(11\)', pasos).groups())
    eps = [float(x) for x in re.findall(r"\d: (\.\d+)", re.search(r"EPS = \{(.+?)\}", aos).group(1))]; azar, tanda = int(re.search(r"range\((\d+) if t == 0", pasos).group(1)), int(re.search(r"TANDA = (\d+)", aos).group(1))
    for k, v, u, d, que in (("casillas", 9, "casillas", 0, "Casillas de la tabla"), ("cada", cada, "generaciones", 0, "Cada cuánto decide"), ("parte", 100 * parte, "%", 0, "Hijos que recibe el operador elegido"), ("resto", 100 * resto, "%", 0, "Hijos que recibe cada uno de los otros"),
                            ("tramos", tramos, "tramos", 0, "Tramos que cuentan para el premio"), ("plazo", tramos * cada, "generaciones", 0, "Lo que duran esos tramos"), ("gamma", gamma, "", 2, "Descuento por tramo"), ("peso", peso, "decisiones", 0, "Lo que pesa la nota aprendida sin mirar la red"),
                            ("n1", n1, "", 2, ""), ("n2", n2, "", 0, ""), ("c1", c1, "", 1, ""), ("c2", c2, "", 1, ""), ("azar", azar, "medias corridas", 0, "Las que deciden al azar"), ("tanda", tanda, "medias corridas", 0, "Cada tanda que obedece a la tabla"),
                            ("media", int(re.search(r"crit_ring\.size\(\) >= (\d+)", pob).group(1)), "generaciones", 0, "Sobre cuántas se promedia el nivel del robot"), *((f"eps{i + 1}", 100 * e, "%", 0, "") for i, e in enumerate(eps))):
        N.pon(f"marco.q.{k}", v, u, d, **(dict(nombre=que) if que else {}), **de)
    for r, u, cual, d in (("idp", "s", min, 1), ("hopper", "m", max, 2)):
        Q = [sorted(q)[::-1] for q in tabla_ql(N, r)]; N.pon(f"marco.q.{r}.margen", cual(q[0] - q[1] for q in Q), u, d, nombre=f"Lo {'menos' if cual is min else 'más'} que la mejor nota le saca a la segunda", fuente=f"data/politica/rl/qn_{r}.txt")
    N.cuenta("marco.q.hopper.primera", sum(ORDEN_DATOS[q.argmax()] == "flip_polarity" for q in tabla_ql(N, "hopper_t1")), 9, nombre="Situaciones de Hopper en que pedía invertir signo con sólo las corridas al azar", fuente="data/politica/rl/qn_hopper_t1.txt")


# clave: (secciones de datos_tesis/indice.csv que junta, qué se hacía). Las de diciembre y las de octubre, que no están en ese índice, se cuentan aparte
ETAPAS = {"tareas": ("Antes de la tesis final: robots", "Antes de la tesis final: tareas clásicas"), "controlador": ("Fase 0 · El controlador",), "mezcla": ("Fase 0 · Las mezclas afinadas", "Fase 0 · ¿Importa la mezcla?"),
          "sin_estado": ("Fase 1 · Elegir el AOS sin estado",), "tabla": ("La tabla: mezcla fija y AOS sin estado",), "con_estado": ("Fase 2 · AOS con estado", "Fase 2 · ¿Conviene cambiar la mezcla?")}


@numeros
def recorrido(N):
    """recor.<etapa>: corridas de cada etapa   recor.cien   recor.peores (corridas enteras desde las 10 peores mezclas)   recor.entrena   recor.total   recor.octubre
    recor.ant: las de un cuarto robot   recor.controlador.parte y .computo: qué parte de las corridas y de las redes evaluadas del índice se fue en fijar el controlador   recor.sueltas: las que no se cuentan"""
    D = N.csv("evoviz/tesis/datos/recorrido_corridas.csv"); S = D.groupby("seccion").corridas.sum(); usadas = [s for e in ETAPAS.values() for s in e]
    if set(usadas) != set(S.index): raise Falla(f"recorrido_corridas.csv trae otras secciones: {sorted(set(S.index) ^ set(usadas))}")
    meta = dict(fuente="datos_tesis/indice.csv"); octubre = len(N.csv("results/best_ever_by_run.csv")); total = 0
    for k, e in ETAPAS.items(): n = int(sum(S[s] for s in e)) + (octubre if k == "tareas" else 0); total += n; N.pon(f"recor.{k}", n, "corridas", 0, **(meta if k != "tareas" else dict(fuente="datos_tesis/indice.csv, results/best_ever_by_run.csv")))
    N.pon("recor.ant", int(D[D.robot == "Ant"].corridas.sum()), "corridas", 0, nombre="Corridas de Ant, un robot que no entró en la tesis", **meta); C = D[D.seccion.isin(ETAPAS["controlador"])]
    N.pon("recor.controlador.computo", 100 * C.evaluaciones.sum() / D.evaluaciones.sum(), "%", 0, nombre="Parte de las redes evaluadas del índice que se fue en fijar el controlador", **meta)
    N.pon("recor.octubre", octubre, "corridas", 0, fuente="results/best_ever_by_run.csv"); cien = len(N.csv("results/azar100_examenes.csv")); peores = len(N.csv("results/peores10_*.csv"))
    sueltas = sum(len(N.csv(f"results/{f}.csv")) for f in ("piloto", "malconf", "tamano", "azar100_aos_mantiene", "rescate59", "siempre", "sana_B_idp")) + len(N.csv("results/horizonte.csv").drop_duplicates(["brazo", "semilla"]))
    N.pon("recor.sueltas", sueltas, "corridas", 0, nombre="Pruebas sueltas de diciembre que la figura no cuenta", fuente="results/piloto.csv y otras siete")
    entrena = sum(N[f"gasto.{r}.rlqn"].valor or 0 for r in LOS3); N.pon("recor.cien", cien, "corridas", 0, fuente="results/azar100_examenes.csv"); N.pon("recor.peores", peores, "corridas", 0, fuente="results/peores10_*.csv")
    N.pon("recor.entrena", entrena, "corridas", 0, seccion="58.2 y 58.4"); N.pon("recor.total", total + cien + peores + entrena, "corridas", 0, nombre="Corridas contadas en la figura", fuente="la suma de las etapas")
    N.pon("recor.controlador.parte", 100 * C.corridas.sum() / (total + cien + peores + entrena), "%", 0, nombre="Parte de todas las corridas que se fue en fijar el controlador", fuente="la suma de las etapas")
