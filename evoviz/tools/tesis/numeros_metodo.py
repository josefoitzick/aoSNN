"""Capítulo 3, Cómo se hizo. Lo que está fijo en el montaje, con el archivo que lo fija.

    robot.<robot>.sensores, .motores, .decide (ms), .dura (s), .pasos, .altura y .inclina (cuándo termina antes), .neuronas, .conexiones (red inicial), .ganancia
"""
import math
import re

from banco import numeros
from estilo import LOS3, ROBOTS

FIJOS = {"idp": (9, 1, "mujoco_idp"), "hopper": (11, 3, "mujoco_hopper"), "walker": (17, 6, "mujoco_walker")}      # sensores y motores de Gymnasium v5; dónde se lee
TERMINA = {"idp": (1.0, 0, None), "hopper": (0.7, 1, 0.2), "walker": (0.8, 1, 1.0)}                                # la altura mínima (m), sus decimales y la inclinación máxima (rad)


@numeros
def robots(N):
    texto = N.texto("fenotipo_congelado.sh"); pasos = 1000                                                         # el tope de pasos de Gymnasium (TimeLimit)
    for r in LOS3:
        s, m, fuente = FIJOS[r]; R = ROBOTS[r]; meta = dict(fuente=f"src/{fuente}.cpp", seccion="fenotipo, 12")
        ventana, ganancia = map(int, re.search(rf"^\s+{r}\)\s+env={R.entorno};\s+win=(\d+);\s+ms=\d+;\s+g=(\d+)", texto, re.M).groups())
        N.pon(f"robot.{r}.sensores", s, "sensores", 0, nombre=f"Sensores, {R.nombre}", **meta); N.pon(f"robot.{r}.motores", m, "motores" if m > 1 else "motor", 0, nombre=f"Motores, {R.nombre}", **meta)
        N.pon(f"robot.{r}.decide", ventana, "ms", 0, nombre=f"Cada cuánto decide, {R.nombre}", fuente="fenotipo_congelado.sh", seccion="fenotipo, 12")
        alto, dec, inclina = TERMINA[r]; N.pon(f"robot.{r}.altura", alto, "m", dec, nombre=f"Altura bajo la que termina, {R.nombre}", **meta)
        if inclina: N.pon(f"robot.{r}.inclina", math.degrees(inclina), "°", 0, nombre=f"Inclinación con la que termina, {R.nombre}", **meta)
        N.pon(f"robot.{r}.dura", pasos * ventana / 1000, "s", 0, nombre=f"Duración de un episodio completo, {R.nombre}", **meta); N.pon(f"robot.{r}.pasos", pasos, "decisiones", 0, **meta)
        N.pon(f"robot.{r}.ganancia", ganancia, "", 0, nombre=f"Ganancia de entrada, {R.nombre}", fuente="fenotipo_congelado.sh", seccion="fenotipo, 12")
        N.pon(f"robot.{r}.neuronas", 2 * s + 2 * m, "neuronas", 0, nombre=f"Red inicial, {R.nombre}: neuronas", fuente="src/genome.cpp")                    # dos por sensor y dos por motor
        N.pon(f"robot.{r}.conexiones", 2 * s * 2 * m, "conexiones", 0, nombre=f"Red inicial, {R.nombre}: conexiones", fuente="src/genome.cpp")               # todas las entradas con todas las salidas


@numeros
def controlador(N):
    """Lo que es igual en los tres robots. ctrl.lector (ms), ctrl.lector.tope (la traza que vale 1), ctrl.exc y ctrl.inh (ms), ctrl.campeon.neuronas, .conexiones y .examen (la red de la figura)."""
    tau = float(re.search(r"--decode-tau (\d+)", N.texto("fenotipo_congelado.sh")).group(1)); meta = dict(fuente="fenotipo_congelado.sh", seccion="fenotipo, 12")
    N.pon("ctrl.lector", tau, "ms", 0, nombre="Constante de tiempo del lector", **meta); N.pon("ctrl.lector.tope", 0.2 * tau, "", 0, fuente="src/controller.cpp")      # 200 disparos por segundo sostenidos
    N.pon("ctrl.exc", 5, "ms", 0, nombre="Constante de la corriente que excita", fuente="snn-simulator, neuron.hpp"); N.pon("ctrl.inh", 10, "ms", 0, nombre="Constante de la corriente que frena", fuente="snn-simulator, neuron.hpp")
    J = N.json("evoviz/tesis/datos/senales.json"); N.pon("ctrl.campeon.neuronas", J["neuronas"], "neuronas", 0); N.pon("ctrl.campeon.conexiones", len(J["red"]["conexiones"]), "conexiones", 0)
    N.pon("ctrl.campeon.examen", N.json("evoviz/tesis/datos/posturas.json")["idp"]["examen"], "s", 1, nombre="La red de la figura: su examen", fuente=J["de"])
