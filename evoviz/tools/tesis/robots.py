"""Los tres robots dibujados de lado, con las medidas de sus modelos de MuJoCo (neat-snn/data/mujoco/*.xml) y posturas de campeones de verdad.

    from robots import dibuja_robot, posturas
    ax = lienzo(fig)
    dibuja_robot(ax, T, "hopper", posturas(N, "hopper")[10], x=5, y=1, escala=2.2)      # (x, y): dónde queda en el papel el punto (0, 0) del robot, en cm
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from matplotlib.lines import Line2D

from estilo import Tema, mezcla, punto

PT = 72 / 2.54                                                                     # puntos por centímetro


@dataclass
class Cuerpo:
    """Las piezas de un robot en una postura, en metros: cápsulas (desde, hasta, radio, ¿pierna de atrás?) y dónde están sus motores y sus bisagras libres."""
    piezas: list; motores: dict; libres: list; punta: tuple


def posturas(N, robot: str) -> list:
    """Las posturas guardadas de un campeón, una por decisión. Leerlas por el banco deja anotado que la figura depende de ese archivo."""
    return N.json("evoviz/tesis/datos/posturas.json")[robot]["posturas"]


def _baja(p, fi, largo): return p[0] - largo * math.sin(fi), p[1] - largo * math.cos(fi)      # fi: cuánto se inclina hacia adelante la parte de arriba


def _pierna(cadera, fi, q, pie, lejos) -> tuple:
    """Muslo de 0.45 m, pierna de 0.5 y pie: (piezas, motores). pie: (hacia atrás del tobillo, hacia adelante)."""
    f1 = fi - q[0]; rodilla = _baja(cadera, f1, 0.45); f2 = f1 - q[1]; tobillo = _baja(rodilla, f2, 0.5); f3 = f2 - q[2]
    u = lambda d: (tobillo[0] + d * math.cos(f3), tobillo[1] - d * math.sin(f3))                                              # noqa: E731
    return [(cadera, rodilla, 0.05, lejos), (rodilla, tobillo, 0.04, lejos), (u(-pie[0]), u(pie[1]), 0.06, lejos)], [cadera, rodilla, tobillo]


def cuerpo(robot: str, q: list) -> Cuerpo:
    """La postura q (las posiciones de MuJoCo) como piezas en el plano. Alturas desde el piso; en el doble péndulo, desde el riel."""
    if robot == "idp":
        x, a, b = q[:3]; codo = (x + 0.6 * math.sin(a), 0.6 * math.cos(a)); punta = (codo[0] + 0.6 * math.sin(a + b), codo[1] + 0.6 * math.cos(a + b))
        return Cuerpo([((x - 0.1, 0), (x + 0.1, 0), 0.1, False), ((x, 0), codo, 0.045, False), (codo, punta, 0.045, False)], {"carro": (x, 0)}, [(x, 0), codo], punta)
    x, z, fi = q[:3]; cadera, cabeza = _baja((x, z), fi, 0.2), _baja((x, z), fi, -0.2)
    torso = (cadera, cabeza, 0.05, False)
    if robot == "hopper":
        P, m = _pierna(cadera, fi, q[3:6], (0.13, 0.26), False)
        return Cuerpo([*P, torso], dict(zip(("cadera", "rodilla", "tobillo"), m)), [], (x, z))
    A, _ = _pierna(cadera, fi, q[6:9], (0.0, 0.2), True); P, m = _pierna(cadera, fi, q[3:6], (0.0, 0.2), False)
    return Cuerpo([*A, torso, *P], dict(zip(("cadera", "rodilla", "tobillo"), m)) | {"tobillo de atrás": A[2][0], "rodilla de atrás": A[1][0]}, [], (x, z))


def dibuja_robot(ax, T: Tema, robot: str, q: list, x: float, y: float, escala: float, color: str | None = None, motores: bool = False, z: float = 5, libres: bool = True) -> Cuerpo:
    """Dibuja una postura sobre un lienzo en centímetros. escala: cm por metro. motores: un anillo en cada articulación que se mueve sola. Devuelve el cuerpo en cm."""
    C = cuerpo(robot, q); cm = lambda p: (x + escala * p[0], y + escala * p[1])                                                 # noqa: E731
    c = color or T.elige("#5a6675", "#b4c0ce"); atras = mezcla(c, T.superficie, 0.42)
    for a, b, r, lejos in C.piezas:
        (x0, y0), (x1, y1) = cm(a), cm(b)
        for ancho, col in ((2 * r * escala * PT + 1.3, T.superficie), (2 * r * escala * PT, atras if lejos else c)):           # un borde del color del fondo separa las piezas
            ax.add_line(Line2D([x0, x1], [y0, y1], lw=ancho, color=col, solid_capstyle="round", zorder=z)); z += 0.01
    if libres:
        for p in C.libres: punto(ax, T, *cm(p), 0.05, T.superficie, z=z + 0.1)
    if motores:
        for p in C.motores.values(): punto(ax, T, *cm(p), 0.085, T.acento, hueco=True, z=z + 0.1)
    return Cuerpo([(cm(a), cm(b), r * escala, l) for a, b, r, l in C.piezas], {k: cm(p) for k, p in C.motores.items()}, [cm(p) for p in C.libres], cm(C.punta))
