#!/usr/bin/env python3
"""El estilo único de las figuras de la tesis: papel (lo que va al informe) y pantalla (lo que muestra la app).

Aquí vive todo lo que tiene que ser igual en todas partes: los nombres de robots, métodos y operadores, sus colores, la letra y el formato de
los números. Contrato: evoviz/docs/tesis.md, puntos 5, 7 y 8.

    python3 estilo.py --comprobar     contraste y separación de los colores, también para daltonismo
    python3 estilo.py --muestra       hoja con los colores y las letras en papel y en pantalla (queda en la carpeta que se le dé)

Una figura:

    from estilo import figura, paneles_robots, barras_metodos
    @figura("peores10", alto=7.8)                      # 16 cm de ancho siempre; el alto, en centímetros
    def peores10(fig, T, N):                           # fig: Figure vacía; T: el tema (T.tinta, T.met["rlqn"], T.op["add_conn"], T.grupo["pesos"])
        for r, ax in paneles_robots(fig, T).items():   # N: el banco de números; N["p10.idp.rlqn"].valor
            barras_metodos(ax, T, N, f"p10.{r}")

construye.py la llama dos veces, una por tema. Todo se mide en centímetros y en puntos: lo que se ve en la figura es lo que sale en el papel.
"""
from __future__ import annotations

import io
import json
import math
import os
import re
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as efectos
import numpy as np
from matplotlib import font_manager
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.text import Text

# ------------------------------------------------------------------------------------------------------------------------------- carpetas

AQUI = Path(__file__).resolve().parent
EVOVIZ = AQUI.parents[1]
REPO = EVOVIZ.parent
NEAT = REPO / "neat-snn"                                                       # los CSV de resultados: neat-snn/results/
DATOS = REPO.parent / "datos_tesis"                                            # las corridas, fuera del repositorio
TESIS = Path(os.environ.get("EVOVIZ_TESIS") or EVOVIZ / "tesis").resolve()     # contenidos y lo que lee la app
INFORME = Path(os.environ.get("EVOVIZ_INFORME") or REPO.parent / "informe_tesis").resolve()   # lo que se lleva al informe


class Falla(Exception):
    """Algo que quien escribe puede arreglar: el mensaje dice qué archivo y qué línea."""


def ver_ruta(p: Path, linea: int | None = None) -> str:
    """La ruta como conviene mostrarla: desde donde se está parado si queda cerca, completa si no. Con la línea, se abre con un clic desde el editor."""
    r = os.path.relpath(p)
    return (str(p) if r.startswith("..") else r) + (f":{linea}" if linea else "")


_JSON = {"Expecting ',' delimiter": "falta una coma, o sobra una comilla", "Expecting ':' delimiter": "faltan los dos puntos después de un nombre", "Expecting value": "falta un valor, o sobra una coma",
         "Expecting property name": "falta un nombre entre comillas, o sobra una coma", "Illegal trailing comma": "sobra una coma antes de cerrar", "Unterminated string": "una comilla no se cierra",
         "Invalid control character": "hay un salto de línea dentro de un texto", "Extra data": "sobra texto al final", "Invalid \\": "una barra \\ se escribe \\\\"}


def error_json(e: json.JSONDecodeError) -> str:
    """Por qué no se entiende un .json, en castellano."""
    return next((v for k, v in _JSON.items() if e.msg.startswith(k)), e.msg)


def _termina(q: str):
    """Sin esto no se puede seguir: se dice qué falta y se termina, sin el informe de errores de Python."""
    print(f"NO SE CAMBIÓ NADA. {q}"); sys.exit(2)


# ---------------------------------------------------------------------------------------------------------------- formato de los números

def _ajustes() -> dict:
    a = {"decimal": "."}
    for f in (EVOVIZ / "tesis" / "ajustes.json", TESIS / "ajustes.json"):
        if f.exists():
            try: a.update(json.loads(f.read_text(encoding="utf-8")))
            except json.JSONDecodeError as e: _termina(f"{ver_ruta(f, e.lineno)}: {error_json(e)}")
    if a["decimal"] not in (".", ","): _termina(f"{ver_ruta(TESIS / 'ajustes.json', 1)}: «decimal» tiene que ser \".\" o \",\"")
    return a


AJUSTES = _ajustes()
FIJO = "\u00a0"            # espacio que no se corta: el número y su unidad van siempre en la misma línea
PENDIENTE = "pendiente"


def num(x, dec: int | None = None) -> str:
    """El único lugar donde un número se vuelve texto. num(38.641, 1) → «38.6» (o «38,6» si ajustes.json dice que el decimal es la coma)."""
    if x is None or (isinstance(x, float) and math.isnan(x)): return PENDIENTE
    if isinstance(x, str): return x
    if dec is None: dec = 0 if float(x).is_integer() else 1
    s = f"{abs(float(x)):.{dec}f}"
    entero, _, resto = s.partition(".")
    if len(entero) > 4: entero = f"{int(entero):,}".replace(",", FIJO)
    menos = "−" if float(x) < 0 and float(s) != 0 else ""
    return menos + entero + (AJUSTES["decimal"] + resto if resto else "")


def con_unidad(x, unidad: str = "", dec: int | None = None) -> str:
    """num() con su unidad: «38.6 s», «20 %», «×1.05», «57°»."""
    if x is None or isinstance(x, str): return num(x)
    if unidad == "×": return "×" + num(x, dec)
    return num(x, dec) + (unidad if unidad == "°" else FIJO + unidad if unidad else "")


def intervalo(lo, hi, dec: int | None = 1) -> str:
    """«[37.3, 39.8]»; con coma decimal, «[37,3; 39,8]». El espacio de adentro es fijo: un intervalo nunca queda partido en dos líneas."""
    return f"[{num(lo, dec)}{';' if AJUSTES['decimal'] == ',' else ','}{FIJO}{num(hi, dec)}]"


# ---------------------------------------------------------------------------------------------------------------------- nombres y colores

@dataclass(frozen=True)
class Robot:
    clave: str; nombre: str; unidad: str; medida: str; maximo: float | None; eje: float; marcas: tuple; entorno: str; por_unidad: float


ROBOTS = {r.clave: r for r in (          # siempre en este orden
    Robot("idp", "Doble péndulo", "s", "segundos en pie, de 50", 50, 50, (0, 10, 20, 30, 40, 50), "mjidp", 187),
    Robot("hopper", "Hopper", "m", "metros", None, 16, (0, 4, 8, 12, 16), "mjhopper_h0", 125),
    Robot("walker", "Walker2d", "m", "metros", None, 16, (0, 4, 8, 12, 16), "mjwalker_h0", 125),
    Robot("ant", "Ant", "m", "metros", None, 80, (0, 20, 40, 60, 80), "mjant_h0", 20))}
LOS3 = ("idp", "hopper", "walker")


@dataclass(frozen=True)
class Metodo:
    clave: str; nombre: str; corto: str; papel: str; pantalla: str; mira: str = ""


METODOS = {m.clave: m for m in (         # siempre en este orden
    Metodo("mala", "Mezcla mala", "Mezcla mala", "#b4bdc7", "#55616f"),
    Metodo("estandar", "NEAT con las tasas estándar", "NEAT estándar", "#8793a1", "#7f8da0"),
    Metodo("uniforme", "Mezcla uniforme", "Uniforme", "#55606e", "#b7c2cf"),
    Metodo("optuna", "Mezcla de Optuna", "Optuna", "#2368c4", "#4f9bff"),
    Metodo("ap", "AOS sin estado (AP)", "AOS sin estado", "#d4610f", "#ff8a3d"),
    Metodo("rlqn", "AOS con estado (Q-learning tabular)", "AOS con estado", "#12845a", "#2fdc9b"),
    # No es un método de la tesis: el modelo de árboles de noviembre y diciembre. Verde apagado, para que no se confunda con el Q-learning.
    Metodo("arboles", "Versión anterior (árboles)", "Versión anterior", "#6f8f80", "#6fa38d"))}
LOS6 = ("mala", "estandar", "uniforme", "optuna", "ap", "rlqn")

GRUPOS = {                               # grupo de operadores: (papel, pantalla). Los pares se distinguen con cualquier daltonismo: --comprobar
    "pesos": ("#6a5cd6", "#a99df6"), "conexiones": ("#9c5a10", "#f2b93b"), "neuronas": ("#0f8ea6", "#219cb9"),
    "signo": ("#d1477a", "#e0578a"), "dinámica": ("#7a9524", "#6f9130")}
OPERADORES = {                           # código: (nombre, grupo), en el orden del contrato
    "perturb_w": ("perturbar pesos", "pesos"), "reassign_w": ("reasignar un peso", "pesos"),
    "add_conn": ("agregar conexión", "conexiones"), "del_conn": ("borrar conexión", "conexiones"), "toggle": ("apagar o prender conexión", "conexiones"),
    "add_node": ("agregar neurona", "neuronas"), "del_node": ("borrar neurona", "neuronas"),
    "flip_polarity": ("invertir signo", "signo"),
    "neuron_type": ("cambiar tipo de neurona", "dinámica"), "i_offset": ("corriente base", "dinámica"), "tau": ("constante de tiempo", "dinámica")}
ORDEN_DATOS = ("perturb_w reassign_w add_conn add_node toggle flip_polarity neuron_type i_offset tau del_conn del_node").split()   # el orden de data/rates y ops.csv

nombre_op = lambda c: OPERADORES[c][0]                                     # noqa: E731
grupo_op = lambda c: OPERADORES[c][1]                                      # noqa: E731


def _rgb(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255
def _hex(c): return "#" + "".join(f"{int(round(255 * min(1, max(0, x)))):02x}" for x in c)
def mezcla(a: str, b: str, f: float) -> str:
    """El color a con una parte f de b."""
    return _hex(_rgb(a) * (1 - f) + _rgb(b) * f)


class Tema:
    """Los colores de una de las dos variantes. T.papel dice cuál es; T.elige(papel, pantalla) devuelve uno u otro."""

    def __init__(self, nombre: str):
        self.nombre, self.papel = nombre, nombre == "papel"
        e = self.elige
        self.superficie = e("#ffffff", "#0b0f16")          # lo que queda detrás (en pantalla el PNG es transparente y va sobre este fondo)
        self.tinta, self.tinta2, self.tinta3 = e("#111822", "#f0f5fa"), e("#46515f", "#a9b7c9"), e("#67727f", "#7f90a8")
        self.linea, self.linea2 = e("#dfe4ea", "#1f2b3b"), e("#a4aeba", "#3b4d68")     # guías y ejes
        self.tarjeta = e("#f4f6f9", "#111824")             # relleno de una caja
        self.acento, self.verde, self.rojo = e("#2368c4", "#4f9bff"), e("#12845a", "#2fdc9b"), e("#b3261e", "#e0526a")
        self.met = {k: e(m.papel, m.pantalla) for k, m in METODOS.items()}
        self.grupo = {k: e(*c) for k, c in GRUPOS.items()}
        self.op = {k: self.grupo[g] for k, (_, g) in OPERADORES.items()}
        self.robot = dict(zip(ROBOTS, (self.grupo[g] for g in ("pesos", "conexiones", "neuronas", "signo"))))   # cuando el robot es una serie

    def elige(self, papel, pantalla): return papel if self.papel else pantalla
    def suave(self, color: str, f: float) -> str: return mezcla(color, self.superficie, f)       # f = 1: se funde con el fondo
    def sobre(self, relleno: str) -> str:
        """Blanco o casi negro: lo que se lea mejor escrito encima de ese relleno."""
        return max(("#ffffff", "#0b0f16"), key=lambda c: contraste(c, relleno))


PAPEL, PANTALLA = Tema("papel"), Tema("pantalla")

# ------------------------------------------------------------------------------------------------------------------------- letra y medidas

FUENTES = EVOVIZ / "assets" / "fonts"
CM = 1 / 2.54
PPP = 300                                # puntos por pulgada del PNG
ANCHO_PX = 1890                          # 16 cm
ANCHO = 16.0
CUERPO, TITULO, CHICA = 9.0, 10.5, 8.0   # tamaños de letra, en puntos
MINIMA = 7.0                             # nada más chico que esto: no se lee impreso


def _letras():
    for f in sorted(FUENTES.glob("Barlow-*.ttf")) + sorted(FUENTES.glob("Inter-*.ttf")): font_manager.fontManager.addfont(str(f))
    if not any(f.name == "Barlow" for f in font_manager.fontManager.ttflist): _termina(f"No están las letras Barlow en {FUENTES}")


_letras()
RC = {
    "font.family": ["Barlow", "Inter"],  # Inter pone los signos que Barlow no trae (letras griegas, flechas), igual que en la app
    "font.size": CUERPO, "font.weight": "regular", "axes.titlesize": TITULO, "axes.titleweight": "semibold", "axes.titlelocation": "left",
    "axes.labelsize": CHICA, "xtick.labelsize": CHICA, "ytick.labelsize": CUERPO, "legend.fontsize": CHICA, "legend.frameon": False,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "axes.axisbelow": True, "axes.unicode_minus": True,
    "xtick.major.size": 0, "ytick.major.size": 0, "xtick.minor.size": 0, "ytick.minor.size": 0, "xtick.major.pad": 3, "ytick.major.pad": 4,
    "lines.linewidth": 1.4, "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round", "patch.linewidth": 0,
    "mathtext.fontset": "stixsans", "mathtext.default": "it", "pdf.fonttype": 42, "svg.fonttype": "path", "svg.hashsalt": "tesis",
    "savefig.pad_inches": 0, "figure.constrained_layout.use": False, "figure.autolayout": False}


def rc(T: Tema) -> dict:
    return {**RC, "text.color": T.tinta, "axes.labelcolor": T.tinta2, "axes.edgecolor": T.linea2, "xtick.color": T.tinta2, "ytick.color": T.tinta,
            "xtick.labelcolor": T.tinta2, "ytick.labelcolor": T.tinta, "grid.color": T.linea, "grid.linewidth": 0.6, "figure.facecolor": (0, 0, 0, 0),
            "axes.facecolor": (0, 0, 0, 0), "savefig.facecolor": (0, 0, 0, 0)}


@lru_cache(None)
def ancho_texto(s: str, tam: float = CUERPO, peso: str = "regular") -> float:
    """Cuánto mide un texto de una línea, en centímetros. Sirve para acomodar rótulos sin adivinar."""
    if not s: return 0.0
    from matplotlib.textpath import text_to_path
    return text_to_path.get_text_width_height_descent(s.replace(FIJO, " "), font_manager.FontProperties(family=RC["font.family"], weight=peso, size=tam), False)[0] / 72 * 2.54


def parte(s: str, ancho: float, tam: float = CUERPO, peso: str = "regular") -> str:
    """Corta un texto en líneas que quepan en ese ancho (cm)."""
    lineas = []
    for parrafo in s.split("\n"):
        actual = ""
        for palabra in parrafo.split(" "):
            prueba = f"{actual} {palabra}".strip()
            if actual and ancho_texto(prueba, tam, peso) > ancho: lineas.append(actual); actual = palabra
            else: actual = prueba
        lineas.append(actual)
    return "\n".join(lineas)


# ------------------------------------------------------------------------------------------------------- registro de figuras y de tablas

@dataclass
class Registro:
    id: str; funcion: object; alto: float; foto: bool; archivo: Path; linea: int
    @property
    def donde(self) -> str: return ver_ruta(self.archivo, self.linea)


FIGURAS: dict[str, Registro] = {}
TABLAS: dict[str, Registro] = {}


def _anota(donde: dict, que: str, id: str, f, sitio, alto=0.0, foto=False):
    r = Registro(id, f, alto, foto, Path(sitio.f_code.co_filename), sitio.f_lineno)
    if id in donde and donde[id].donde != r.donde: raise Falla(f"ya hay una {que} «{id}» en {donde[id].donde}")
    donde[id] = r
    return f


def figura(id: str, alto: float | None = None, foto: bool = False):
    """Decorador: esta función dibuja la figura «id». alto en centímetros; foto=True si lleva fotografías (el PNG no se pasa a 256 colores)."""
    def deco(f):
        a = alto if alto is not None else getattr(f, "alto", None)
        if a is None: raise Falla(f"figura «{id}»: falta el alto en centímetros, @figura(\"{id}\", alto=8)")
        if not 2 <= a <= 22: raise Falla(f"figura «{id}»: alto={a} cm; tiene que estar entre 2 y 22 (una página)")
        return _anota(FIGURAS, "figura", id, f, sys._getframe(1), a, foto)
    return deco


def tabla(id: str):
    """Decorador: esta función recibe el banco y devuelve la Tabla «id»."""
    return lambda f: _anota(TABLAS, "tabla", id, f, sys._getframe(1))


@dataclass
class Tabla:
    """Una tabla. En las celdas van textos o Numeros del banco (N["p10.idp.ap"]); None queda como una raya.
    alinea: una letra por columna, l (izquierda), r (derecha) o c (centro). destaca: filas en seminegrita (0 es la primera)."""
    columnas: list
    filas: list
    alinea: str = ""
    nota: str = ""
    destaca: list = field(default_factory=list)

    def __post_init__(self):
        self.columnas = [str(c) for c in self.columnas]
        self.filas = [["–" if c is None else num(c) if isinstance(c, (int, float)) and not isinstance(c, bool) else str(c) for c in f] for f in self.filas]
        n = len(self.columnas)
        for i, f in enumerate(self.filas):
            if len(f) != n: raise Falla(f"tabla con {n} columnas y una fila de {len(f)}: {f[0] if f else 'vacía'} (fila {i + 1})")
        self.alinea = self.alinea or "l" + "r" * (n - 1)
        if len(self.alinea) != n or set(self.alinea) - set("lrc"): raise Falla(f"alinea=\"{self.alinea}\" no calza con {n} columnas (una letra por columna: l, r o c)")


# --------------------------------------------------------------------------------------------------------- acomodar una figura en centímetros

def ejes(fig, x: float, y: float, ancho: float, alto: float):
    """Ejes en una posición exacta, en centímetros desde la esquina de abajo a la izquierda."""
    W, H = (v * 2.54 for v in fig.get_size_inches())
    return fig.add_axes((x / W, y / H, ancho / W, alto / H))


def alto_de(fig) -> float: return fig.get_size_inches()[1] * 2.54


def lienzo(fig):
    """Un plano en blanco de 16 cm × alto, con 1 unidad = 1 cm: para diagramas. (0, 0) es la esquina de abajo a la izquierda."""
    H = alto_de(fig)
    ax = ejes(fig, 0, 0, ANCHO, H)
    ax.set_xlim(0, ANCHO); ax.set_ylim(0, H); ax.set_axis_off()
    return ax


def titulo_panel(ax, T: Tema, titulo: str, unidad: str = "", sobre: float = 0.18, x: float = 0.0):
    """El nombre del panel en seminegrita y, debajo, qué se mide. sobre: separación con el panel, en cm."""
    alto = ax.get_position().height * alto_de(ax.figure)
    y = 1 + sobre / alto
    if unidad: ax.text(x, y, unidad, transform=ax.transAxes, fontsize=CHICA, color=T.tinta2, va="baseline")
    ax.text(x, y + (0.40 / alto if unidad else 0), titulo, transform=ax.transAxes, fontsize=TITULO, fontweight="semibold", color=T.tinta, va="baseline")


def paneles(fig, T: Tema, titulos, izq: float = 0.6, der: float = 0.5, arriba: float = 1.15, abajo: float = 0.75, sep: float = 0.8, anchos=None):
    """Una fila de paneles con su título. titulos: [("Hopper", "metros"), ...]. Medidas en cm; anchos: proporción entre paneles."""
    n, H = len(titulos), alto_de(fig)
    a = np.array(anchos or [1] * n, float)
    a = a / a.sum() * (ANCHO - izq - der - sep * (n - 1))
    xs = izq + np.concatenate([[0], np.cumsum(a + sep)[:-1]])
    salida = []
    for x, w, t in zip(xs, a, titulos):
        ax = ejes(fig, x, abajo, w, H - arriba - abajo)
        titulo_panel(ax, T, *((t,) if isinstance(t, str) else t))
        salida.append(ax)
    return salida


def paneles_robots(fig, T: Tema, robots=LOS3, izq: float = 4.35, der: float = 0.6, unidad: bool = True, **medidas) -> dict:
    """Un panel por robot, en el orden de siempre, con su nombre y su unidad. Devuelve {clave del robot: ejes}."""
    return dict(zip(robots, paneles(fig, T, [(ROBOTS[r].nombre, ROBOTS[r].medida if unidad else "") for r in robots], izq=izq, der=der, **medidas)))


def borde(T: Tema, grueso: float = 2.4) -> list:
    """path_effects=borde(T): un borde del color del fondo, para que una guía o una raya no cruce el texto."""
    return [efectos.withStroke(linewidth=grueso, foreground=T.superficie)]


def guias(ax, T: Tema, eje: str = "x"):
    """Guías finas del eje que mide. La del borde sale igual de gruesa que las demás."""
    a = ax.xaxis if eje == "x" else ax.yaxis
    a.grid(True, color=T.linea, lw=0.6); a.set_tick_params(labelcolor=T.tinta2, labelsize=CHICA, length=0, which="both")
    for g in a.get_gridlines(): g.set_clip_on(False)


def eje_valor(ax, T: Tema, maximo: float, marcas=None, minimo: float = 0.0, eje: str = "x"):
    """El eje que mide: parte en cero, con guías finas y sin marcas."""
    (ax.set_xlim if eje == "x" else ax.set_ylim)(minimo, maximo)
    if marcas is not None: (ax.xaxis if eje == "x" else ax.yaxis).set_ticks(list(marcas), [num(m) for m in marcas])
    guias(ax, T, eje)


def eje_que_alcance(tope: float, marcas: tuple, alto: float, lleno: float = 0.955) -> tuple:
    """El mismo eje, o uno más largo con el mismo paso si «alto» pasa de esa parte de él (el resto es para escribir el número). Devuelve (tope, marcas)."""
    while alto > lleno * tope: paso = marcas[1] - marcas[0]; tope += paso; marcas = (*marcas, marcas[-1] + paso)
    return tope, marcas


def eje_robot(R: Robot, alto: float, lleno: float = 0.955) -> tuple:
    """El eje de siempre de ese robot, más largo sólo si hace falta. El del doble péndulo no cambia: su tarea tiene un máximo."""
    return (R.eje, R.marcas) if R.maximo else eje_que_alcance(R.eje, R.marcas, alto, lleno)


# ------------------------------------------------------------------------------------------------------------ barras horizontales con intervalo

@dataclass
class Barra:
    nombre: str; valor: float | None; color: str; ic: tuple | None = None; destaca: bool = False; texto: str | None = None; falta: str = PENDIENTE


def lo_mas_alto(filas: list) -> float:
    """Hasta dónde llega la barra más larga, con su intervalo."""
    return max((b.ic[1] if b.ic else b.valor for b in filas if b.valor is not None), default=0)


def barras(ax, T: Tema, filas: list, maximo: float, marcas=None, dec: int = 1, y=None, grueso: float = 0.62, nombres: bool = True, cota: int | None = None):
    """Barras horizontales, una por fila de arriba abajo: el nombre a la izquierda, el intervalo como raya fina y el valor al lado.
    Una fila sin valor muestra «pendiente». y: la altura de cada fila, si no van parejas. cota: el número de la fila cuyo nivel baja como raya
    cortada hasta la última, para comparar las de abajo con ella."""
    y = np.arange(len(filas), dtype=float) if y is None else np.asarray(y, float)
    eje_valor(ax, T, maximo, marcas)
    ax.set_ylim(y.max() + 0.62, y.min() - 0.62)
    ax.spines["bottom"].set_visible(False); ax.spines["left"].set_color(T.linea2)
    pie = maximo * 0.024; nivel = filas[cota].valor if cota is not None else None; ancho = ax.get_position().width * ANCHO
    for i, (b, yy) in enumerate(zip(filas, y)):
        peso = "semibold" if b.destaca else "regular"
        if b.valor is None: ax.text(pie, yy, b.falta, va="center_baseline", fontsize=CHICA, color=T.tinta3, path_effects=borde(T), zorder=6); continue
        ax.barh(yy, b.valor, height=grueso, color=b.color, zorder=3); fin = b.valor
        if b.ic:                                                                             # la raya cambia de color al salir de la barra: se lee sobre cualquiera
            ax.plot([b.ic[0], min(b.valor, b.ic[1])], [yy, yy], color=T.sobre(b.color), lw=1.0, zorder=5, solid_capstyle="butt")
            ax.plot([b.valor, b.ic[1]], [yy, yy], color=T.tinta, lw=1.0, zorder=5, solid_capstyle="butt"); fin = max(fin, b.ic[1])
        s = b.texto if b.texto is not None else num(b.valor, dec); x = fin + pie
        if nivel is not None and i > cota and x - pie < nivel < x + ancho_texto(s, CUERPO, peso) / ancho * maximo: x = nivel + pie     # que no pise la raya de la cota
        ax.text(x, yy, s, va="center_baseline", fontsize=CUERPO, fontweight=peso, color=T.tinta, zorder=6, path_effects=borde(T))
    if nivel is not None: ax.plot([nivel] * 2, [y[cota] + grueso / 2, y.max() + 0.5], color=filas[cota].color, lw=1.0, ls=(0, (3.5, 2.5)), zorder=7)
    ax.set_yticks(y, [b.nombre for b in filas] if nombres else [""] * len(filas))
    ax.tick_params(axis="y", length=0, pad=5)
    for t, b in zip(ax.get_yticklabels(), filas): t.set_fontweight("semibold" if b.destaca else "regular"); t.set_linespacing(1.1)


def barras_metodos(ax, T: Tema, N, prefijo: str, metodos=LOS6, destaca=("rlqn",), nombres: bool | None = None, separa=("ap",), cota: str | None = "optuna", **kw):
    """Las barras de siempre: un método por fila, leídas del banco (N["<prefijo>.<método>"]), con el eje del robot.
    separa: métodos antes de los cuales se deja un respiro (las mezclas fijas arriba, los AOS abajo). cota: el método que hace de cota superior.
    El eje es el de siempre de ese robot y se alarga sólo si alguna barra no entra."""
    robot = next((ROBOTS[p] for p in prefijo.split(".") if p in ROBOTS), None)
    y, yy = [], 0.0
    for m in metodos:
        yy += 1.35 if m in separa and y else 1.0
        y.append(yy)
    filas = [Barra(METODOS[m].nombre.replace(" (Q-learning", "\n(Q-learning"), N[f"{prefijo}.{m}"].valor, T.met[m], N[f"{prefijo}.{m}"].ic, m in destaca) for m in metodos]
    primero = ax is ax.figure.axes[0]; tope, marcas = eje_robot(robot, lo_mas_alto(filas)) if robot else (None, None); maximo, marcas = kw.pop("maximo", tope), kw.pop("marcas", marcas)
    barras(ax, T, filas, maximo, marcas, y=y, nombres=primero if nombres is None else nombres, cota=metodos.index(cota) if cota in metodos else None, **kw)
    return dict(zip(metodos, y))


# ------------------------------------------------------------------------------------------------------------- líneas con el nombre al final

@dataclass
class Linea:
    nombre: str; x: object; y: object; color: str; lo: object = None; hi: object = None; destaca: bool = False; guiones: bool = False


def lineas(ax, T: Tema, series: list, final: bool = True, sep: float = 0.40, dx: float = 0.12):
    """Líneas con su banda y su nombre escrito al final, sin leyenda. Si dos nombres quedarían encimados se separan y una raya los une a su línea.
    Fijar antes los límites del eje y dejar lugar a la derecha para los nombres. sep y dx, en cm."""
    for s in series:
        if s.lo is not None: ax.fill_between(s.x, s.lo, s.hi, color=s.color, alpha=0.14, lw=0, zorder=2)
        ax.plot(s.x, s.y, color=s.color, lw=2.0 if s.destaca else 1.4, ls=(0, (4, 2.4)) if s.guiones else "-", zorder=4 if s.destaca else 3)
    if not final: return
    alto = ax.get_position().height * alto_de(ax.figure); ancho = ax.get_position().width * ANCHO
    puntos = [ax.transAxes.inverted().transform(ax.transData.transform((np.asarray(s.x, float)[-1], np.asarray(s.y, float)[-1]))) for s in series]
    orden = sorted(range(len(series)), key=lambda i: puntos[i][1])
    pos = {i: puntos[i][1] * alto for i in orden}
    for _ in range(200):                                                         # separar los que chocan, moviendo a los dos por igual
        movio = False
        for a, b in zip(orden, orden[1:]):
            d = sep - (pos[b] - pos[a])
            if d > 1e-3: pos[a] -= d / 2; pos[b] += d / 2; movio = True
        if not movio: break
    for i, s in enumerate(series):
        x0, y0 = puntos[i]; y1 = pos[i] / alto; corrido = abs(y1 - y0) * alto > 0.06; x1 = x0 + (dx + (0.30 if corrido else 0)) / ancho
        ax.plot([x0], [y0], "o", ms=3.4, color=s.color, transform=ax.transAxes, clip_on=False, zorder=6)
        if corrido: ax.plot([x0 + 0.07 / ancho, x1 - 0.04 / ancho], [y0, y1], color=T.linea2, lw=0.6, transform=ax.transAxes, clip_on=False, zorder=2)
        ax.text(x1, y1, s.nombre, transform=ax.transAxes, va="center", fontsize=CHICA, fontweight="semibold" if s.destaca else "regular", color=T.tinta if s.destaca else T.tinta2)


# ------------------------------------------------------------------------------------------------------------------ tabla de calor con números

def celdas(ax, T: Tema, x: float, y: float, valores, color: str, ancho: float, alto: float, tope: float = 100.0, dec: int = 0, textos=None, tam: float = CUERPO, hueco: float = 0.05):
    """Una matriz de celdas sobre un lienzo (cm): más color, más valor, y el número escrito adentro. (x, y) es la esquina de arriba a la izquierda.
    valores: filas × columnas, None deja la celda vacía. tope: el valor que lleva el color entero."""
    for i, fila in enumerate(valores):
        for j, v in enumerate(fila):
            cx, cy = x + j * ancho, y - (i + 1) * alto
            if v is None: continue
            f = min(1.0, max(0.0, v / tope)) ** 0.75                              # la raíz abre la parte baja, donde están casi todos
            relleno = mezcla(T.suave(color, T.elige(0.93, 0.90)), color, f)
            ax.add_patch(Rectangle((cx + hueco / 2, cy + hueco / 2), ancho - hueco, alto - hueco, color=relleno, zorder=2))
            s = textos[i][j] if textos else num(v, dec)
            ax.text(cx + ancho / 2, cy + alto / 2, s, ha="center", va="center_baseline", fontsize=tam, color=T.tinta if f < 0.35 else T.sobre(relleno),
                    fontweight="semibold" if f > 0.5 else "regular", zorder=3)


# ------------------------------------------------------------------------------------------------------------------------- cajas y flechas

def texto(ax, T: Tema, x: float, y: float, s: str, clase: str = "cuerpo", ha: str = "center", va: str = "center", color: str | None = None, ancho: float | None = None, **kw):
    """Texto sobre un lienzo. clase: titulo, cuerpo, nota. ancho (cm): lo corta en líneas."""
    tam, peso, c = {"titulo": (TITULO, "semibold", T.tinta), "fuerte": (CUERPO, "semibold", T.tinta), "cuerpo": (CUERPO, "regular", T.tinta),
                    "nota": (CHICA, "regular", T.tinta2), "tenue": (CHICA, "regular", T.tinta3)}[clase]
    tam, peso = kw.pop("fontsize", tam), kw.pop("fontweight", peso)
    return ax.text(x, y, parte(s, ancho, tam, peso) if ancho else s, fontsize=tam, fontweight=peso, color=color or c, ha=ha, va=va, linespacing=kw.pop("linespacing", 1.25), **kw)


@dataclass
class Caja:
    """Dónde quedó una caja: sus bordes sirven para enganchar flechas."""
    x: float; y: float; ancho: float; alto: float
    @property
    def der(self): return self.x + self.ancho, self.y + self.alto / 2
    @property
    def izq(self): return self.x, self.y + self.alto / 2
    @property
    def arr(self): return self.x + self.ancho / 2, self.y + self.alto
    @property
    def aba(self): return self.x + self.ancho / 2, self.y
    @property
    def centro(self): return self.x + self.ancho / 2, self.y + self.alto / 2


def caja(ax, T: Tema, x: float, y: float, ancho: float, alto: float, titulo: str = "", cuerpo: str = "", color: str | None = None, relleno: str | None = None,
         arriba: bool = False, grueso: float = 0.8, redondo: float = 0.12) -> Caja:
    """Una caja con título y texto. (x, y): esquina de abajo a la izquierda, en cm. color: el del borde, si hay que distinguirla.
    El texto queda centrado; con arriba=True se pega al borde de arriba y alineado a la izquierda, para dibujar algo adentro."""
    ax.add_patch(FancyBboxPatch((x, y), ancho, alto, boxstyle=f"round,pad=0,rounding_size={redondo}", fc=relleno or T.tarjeta, ec=color or T.linea2, lw=grueso, zorder=2))
    m = 0.22
    if arriba:
        yy = y + alto - 0.20
        if titulo: ax.text(x + m, yy, titulo, fontsize=CUERPO, fontweight="semibold", color=T.tinta, ha="left", va="top", zorder=4); yy -= 0.42
        if cuerpo: ax.text(x + m, yy, parte(cuerpo, ancho - 2 * m, CHICA), fontsize=CHICA, color=T.tinta2, ha="left", va="top", linespacing=1.25, zorder=4)
        return Caja(x, y, ancho, alto)
    lt = parte(titulo, ancho - 2 * m, CUERPO, "semibold").split("\n") if titulo else []
    lc = parte(cuerpo, ancho - 2 * m, CHICA).split("\n") if cuerpo else []
    ht, hc, medio = 0.42 * len(lt), 0.37 * len(lc), 0.08 if lt and lc else 0.0
    yy = y + alto / 2 + (ht + hc + medio) / 2
    if lt: ax.text(x + ancho / 2, yy - ht / 2, "\n".join(lt), fontsize=CUERPO, fontweight="semibold", color=T.tinta, ha="center", va="center", linespacing=1.2, zorder=4)
    if lc: ax.text(x + ancho / 2, yy - ht - medio - hc / 2, "\n".join(lc), fontsize=CHICA, color=T.tinta2, ha="center", va="center", linespacing=1.25, zorder=4)
    return Caja(x, y, ancho, alto)


def flecha(ax, T: Tema, desde, hasta, rotulo: str = "", color: str | None = None, curva: float = 0.0, grueso: float = 1.0, lado: float = 0.16, guiones: bool = False, aire: float = 0.08):
    """Flecha entre dos puntos (cm), con un rótulo opcional al lado. curva: cuánto se arquea; lado: distancia del rótulo; aire: lo que no toca las cajas."""
    c = color or T.tinta2
    k = aire * 72 / 2.54
    ax.add_patch(FancyArrowPatch(desde, hasta, connectionstyle=f"arc3,rad={curva}", arrowstyle="-|>,head_length=4.2,head_width=2.1", lw=grueso, color=c, shrinkA=k, shrinkB=k,
                                 mutation_scale=1, ls=(0, (3.2, 2.2)) if guiones else "-", joinstyle="miter", capstyle="butt", zorder=3))
    if rotulo:
        (x0, y0), (x1, y1) = desde, hasta
        horizontal = abs(x1 - x0) >= abs(y1 - y0)
        ax.text((x0 + x1) / 2 + (0 if horizontal else lado), (y0 + y1) / 2 + (lado if horizontal else 0), rotulo, fontsize=CHICA, color=T.tinta2,
                ha="center" if horizontal else "left", va="bottom" if horizontal else "center", linespacing=1.2, zorder=4)


def codo(ax, T: Tema, puntos: list, color: str | None = None, grueso: float = 1.0, guiones: bool = False):
    """Una flecha con ángulos rectos que pasa por esos puntos (cm); la punta va en el último."""
    c = color or T.tinta2
    xs, ys = zip(*puntos)
    ax.plot(xs[:-1], ys[:-1], color=c, lw=grueso, ls=(0, (3.2, 2.2)) if guiones else "-", zorder=3, solid_capstyle="projecting", solid_joinstyle="miter")
    ax.add_patch(FancyArrowPatch(puntos[-2], puntos[-1], arrowstyle="-|>,head_length=4.2,head_width=2.1", lw=grueso, color=c, shrinkA=0, shrinkB=0.08 * 72 / 2.54,
                                 mutation_scale=1, ls=(0, (3.2, 2.2)) if guiones else "-", joinstyle="miter", capstyle="butt", zorder=3))


def punto(ax, T: Tema, x: float, y: float, r: float = 0.09, color: str | None = None, hueco: bool = False, z: float = 5):
    """Un círculo de radio r (cm); hueco: sólo el borde."""
    c = color or T.tinta
    ax.add_patch(Circle((x, y), r, fc=T.superficie if hueco else c, ec=c, lw=1.0 if hueco else 0, zorder=z))


# --------------------------------------------------------------------------------------------------------------------------------- fórmulas
# Un bloque ## LaTeX se dibuja en dos columnas: a la izquierda qué hace cada paso, a la derecha su fórmula.

TAM_FORMULA = 12.0
IZQ, DER, COL = 0.35, 7.1, 6.1        # dónde empieza cada columna y cuánto mide la de texto, en cm


def _mide_formula(f: str, tam: float = TAM_FORMULA) -> tuple:
    """(ancho, desde, hasta) de una fórmula, en cm desde su línea de base."""
    from matplotlib.textpath import TextPath
    with matplotlib.rc_context(RC): e = TextPath((0, 0), f"${f}$", size=tam).get_extents()
    return e.x1 * 2.54 / 72, e.y0 * 2.54 / 72, e.y1 * 2.54 / 72


def _pasos(pasos: list) -> list:
    """Dónde va cada cosa: [(alto de la fila, título, líneas de texto, [(fórmula, línea de base)])]."""
    sale = []
    for texto_, formulas in pasos:
        m = re.match(r"(\d+\. [^.:]+)[.:]\s+(.+)", texto_ or "", re.S); titulo, cuerpo = m.groups() if m else ("", texto_ or "")
        lineas_ = parte(cuerpo, COL, CUERPO).split("\n") if cuerpo else []
        izq = (0.47 if titulo else 0) + 0.42 * len(lineas_)
        y, F = 0.0, []
        for f in formulas:
            _, lo, hi = _mide_formula(f); y += hi; F.append((f, y)); y += -lo + 0.30
        sale.append((max(izq, y - 0.30 if F else 0), izq, titulo, lineas_, F, y - 0.30 if F else 0))
    return sale


def alto_formulas(pasos: list) -> float:
    """El alto de la figura para un bloque ## LaTeX: [(explicación, [fórmula, …]), …]."""
    return round(sum(p[0] + 0.52 for p in _pasos(pasos)) + 0.06, 2)


def dibuja_formulas(fig, T: Tema, pasos: list):
    ax = lienzo(fig); y = alto_de(fig) - 0.03
    for i, (h, izq, titulo, lineas_, F, alto_f) in enumerate(_pasos(pasos)):
        ax.plot([IZQ, ANCHO - IZQ], [y, y], color=T.linea2 if i == 0 else T.linea, lw=0.6)
        c = y - 0.26 - h / 2; yy = c + izq / 2
        if titulo: ax.text(IZQ, yy - 0.21, titulo, fontsize=CUERPO, fontweight="semibold", color=T.tinta, va="center_baseline"); yy -= 0.47
        for l in lineas_: ax.text(IZQ, yy - 0.21, l, fontsize=CUERPO, color=T.tinta2, va="center_baseline"); yy -= 0.42
        for f, base in F: ax.text(DER, c + alto_f / 2 - base, f"${f}$", fontsize=TAM_FORMULA, color=T.tinta, va="baseline")
        y -= h + 0.52
    ax.plot([IZQ, ANCHO - IZQ], [y, y], color=T.linea2, lw=0.6)


def formula_valida(f: str) -> str:
    """'' si matplotlib puede dibujar la fórmula; si no, qué no entendió."""
    from matplotlib.mathtext import MathTextParser
    try:
        with matplotlib.rc_context(RC): MathTextParser("path").parse(f"${f}$", 72, font_manager.FontProperties(size=10))
        return ""
    except ValueError as e: return " ".join(str(e).split("\n")[-1:]).strip() or str(e)


# --------------------------------------------------------------------------------------------- los gráficos de la app, dibujados para el informe

_GRAF = None
_CON = {"#a9b4c2": "uniforme", "#ff8a3d": "ap", "#2fdc9b": "arboles", "#4f9bff": "optuna"}   # en esos gráficos, el verde es el modelo de árboles
_ROB = {"#9085e9": "pesos", "#c98500": "conexiones", "#1e9db0": "neuronas", "#d55181": "signo", "#7f9c2e": "dinámica"}


_TESIS = {                                # cómo se dice en la tesis lo que en la app se llama de otra manera
    "mejor el AOS con estado": "mejor la versión anterior", "AOS con estado entrenado antes (crítico)": "versión anterior (árboles)", "AOS con estado": "versión anterior (árboles)",
    "mezcla afinada": "mezcla de Optuna", "la afinada": "la de Optuna", "Afinada": "De Optuna", "mezcla por defecto, fija": "NEAT estándar", "Por defecto": "NEAT estándar",
    "Activar/desactivar": "Apagar o prender conexión", "activar/desactivar": "apagar o prender conexión", "Constante tau": "Constante de tiempo", "constante tau": "constante de tiempo",
    "Cambiar tipo": "Cambiar tipo de neurona", "cambiar tipo": "cambiar tipo de neurona"}


def _color_app(T: Tema, h: str) -> str:
    """El color de un gráfico de la app pasado a esta variante. Los apagados (mezclados con el fondo de la app) se apagan igual."""
    h = h.lower()
    if h == "#edf3fa": return T.tinta
    if h == "#7f8da0": return T.elige("#8793a1", h)
    if h in _CON: return T.met[_CON[h]]
    if h in _ROB: return T.grupo[_ROB[h]]
    mejor = min(((float(np.abs(_rgb(mezcla(b, "#0b0f16", f)) - _rgb(h)).sum()), b, f) for b in (*_CON, *_ROB, "#7f8da0") for f in np.arange(0.1, 0.85, 0.05)), key=lambda q: q[0])
    if mejor[0] < 0.08: return T.suave(_color_app(T, mejor[1]), mejor[2] * T.elige(0.85, 1.0))
    if not T.papel: return h
    c = _rgb(h)
    while contraste(_hex(c), "#ffffff") < 3: c = c * 0.93
    return _hex(c)


_FORMAS = {0: "o", 1: "s", 2: "D", 3: "^", 4: "o"}


def figura_de_grafico(id: str, clave=(), cambia: dict | None = None, alto: float | None = None, valores: bool = True):
    """Devuelve la función que dibuja en papel y en pantalla un gráfico de evoviz/numeros/graficos.json (filas, líneas o nube). clave: la vista,
    con el número de cada selector, por ejemplo (0, 1). cambia: textos que hay que decir de otra manera, {"mezcla afinada": "mezcla de Optuna"}.

        figura("busqueda37")(figura_de_grafico("metodos"))              # el alto se calcula solo

    En esos gráficos «AOS con estado» es el modelo de árboles, que en la tesis es una versión anterior: el texto y el color se cambian aquí."""
    global _GRAF
    ruta = EVOVIZ / "numeros" / "graficos.json"
    if _GRAF is None: _GRAF = {g["id"]: g for g in json.loads(ruta.read_text(encoding="utf-8"))["graficos"]}
    if id not in _GRAF: raise Falla(f"figura_de_grafico: no hay un gráfico «{id}». Están: {', '.join(_GRAF)}")
    clave = list(clave)
    vistas = {tuple(v["clave"]): v for v in _GRAF[id]["vistas"]}
    if tuple(clave) not in vistas: raise Falla(f"figura_de_grafico: «{id}» no tiene la vista {tuple(clave)}. Están: {', '.join(map(str, vistas))}")
    v = vistas[tuple(clave)]
    reglas = {**(cambia or {}), **{k: x for k, x in _TESIS.items() if k not in (cambia or {})}}

    def t(s: str) -> str:
        mayuscula = s[:1].isupper()
        for a, b in reglas.items(): s = s.replace(a, b)
        return s[:1].upper() + s[1:] if mayuscula else s

    filas = v.get("filas", [])
    ley = v.get("leyenda", [])
    alto_fila = 0.62 if any(f.get("nota") and not f.get("titulo") for f in filas) else 0.52
    if alto is None: alto = (sum(0.72 if f.get("titulo") else alto_fila for f in filas) + 1.25 + 0.45 * _filas_leyenda(ley, t)) if v["tipo"] == "filas" else 8.0

    def dibuja(fig, T, N=None):
        if N is not None: N.archivo(str(ruta))
        with matplotlib.rc_context(rc(T)): {"filas": _dib_filas, "lineas": _dib_lineas, "nube": _dib_nube}[v["tipo"]](fig, T, v, t, alto_fila, valores)
    dibuja.alto = round(alto, 2)
    return dibuja


def _filas_leyenda(ley, t) -> int:
    n, x = (1 if ley else 0), 0.0
    for q in ley:
        w = 0.62 + ancho_texto(t(q["nombre"]), CHICA) + 0.45
        if x and x + w > ANCHO - 0.4: n += 1; x = 0.0
        x += w
    return n


def _dib_leyenda(fig, T, ley, t, y: float):
    ax = lienzo(fig); x = 0.2
    for q in ley:
        s = t(q["nombre"]); w = 0.62 + ancho_texto(s, CHICA) + 0.45; c = _color_app(T, q["color"]); f = q.get("forma", 0)
        if x > 0.2 and x - 0.2 + w > ANCHO - 0.4: x = 0.2; y -= 0.45
        if f == 5: ax.plot([x, x + 0.42], [y, y], color=c, lw=1.8)
        elif f == 6: ax.plot([x, x + 0.46], [y, y], color=c, lw=1.4, ls=(0, (3, 2)))
        elif f == 7: ax.add_patch(Rectangle((x, y - 0.11), 0.42, 0.22, color=c))
        elif f == 8: ax.plot([x + 0.2, x + 0.2], [y - 0.16, y + 0.16], color=c, lw=2)
        else: ax.plot([x + 0.22], [y], _FORMAS.get(f, "o"), ms=5.2, color=c, mfc=T.superficie if f == 4 else c, mew=1.3 if f == 4 else 0)
        ax.text(x + 0.58, y, s, fontsize=CHICA, color=T.tinta2, va="center_baseline"); x += w


def _eje_app(ax, T, e, eje="x"):
    """Los límites, las marcas y el nombre de un eje de graficos.json."""
    a = ax.xaxis if eje == "x" else ax.yaxis
    if e.get("log"): (ax.set_xscale if eje == "x" else ax.set_yscale)("log")
    (ax.set_xlim if eje == "x" else ax.set_ylim)(e["lo"], e["hi"])
    m = e.get("marcas", []); u = e.get("unidad", ""); g = lambda q: num(q, len(f"{q:g}".partition(".")[2]))      # noqa: E731
    a.set_ticks(m, [g(q) + (FIJO + u if u and i == len(m) - 1 and eje == "x" else "") for i, q in enumerate(m)]); a.set_ticks([], minor=True)
    guias(ax, T, eje)
    if e.get("ref") is not None:
        c = _color_app(T, e.get("ref_color", "#4F9BFF"))
        (ax.axvline if eje == "x" else ax.axhline)(e["ref"], color=c, lw=1.1, ls=(0, (4, 2.6)), zorder=2)


def _dib_filas(fig, T, v, t, alto_fila, valores):
    filas, H, ley = v["filas"], alto_de(fig), v.get("leyenda", [])
    nl = _filas_leyenda(ley, t)
    if ley: _dib_leyenda(fig, T, ley, t, H - 0.25)
    val = max([ancho_texto(t(f.get("valor", "")), CUERPO) for f in filas] + [0]) if valores else 0
    izq = min(6.2, max([ancho_texto(t(f["nombre"]), CUERPO) for f in filas if not f.get("titulo")] + [ancho_texto(t(f.get("nota", "")), CHICA) for f in filas if not f.get("titulo")]) + 0.45)
    ax = ejes(fig, izq, 0.95, ANCHO - izq - (val + 0.35 if val else 0.4), H - 0.95 - 0.45 * nl - 0.12)
    altos = [0.72 if f.get("titulo") else alto_fila for f in filas]
    fin = np.cumsum(altos); y = fin - np.array(altos) / 2
    ax.set_ylim(fin[-1], 0); _eje_app(ax, T, v["x"]); ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.spines["bottom"].set_visible(False)
    ax.set_xlabel(t(v["x"].get("nombre", "")), fontsize=CHICA, color=T.tinta2, labelpad=3)
    W = ax.get_position().width * ANCHO; lado = lambda x: x / W                                              # noqa: E731
    for f, yy, h in zip(filas, y, altos):
        tr = ax.get_yaxis_transform()
        if f.get("titulo"):
            ax.axhspan(yy - h / 2 - 0.04, yy + h / 2, xmin=-0.01, xmax=1.01, color=T.superficie, zorder=2.5, clip_on=False)
            ax.text(lado(-izq + 0.05), yy + 0.12, t(f["nombre"]), transform=tr, fontsize=CUERPO, fontweight="semibold", color=T.tinta, va="center", zorder=5)
            if f.get("nota"): ax.text(lado(-izq + 0.20 + ancho_texto(t(f["nombre"]), CUERPO, "semibold")), yy + 0.12, t(f["nota"]), transform=tr, fontsize=CHICA, color=T.tinta3, va="center", zorder=5)
            continue
        dos = bool(f.get("nota"))
        ax.text(lado(-izq + 0.05), yy - (0.13 if dos else 0), t(f["nombre"]), transform=tr, fontsize=CUERPO, fontweight="semibold" if f.get("resaltada") else "regular", color=T.tinta, va="center")
        if dos: ax.text(lado(-izq + 0.05), yy + 0.17, t(f["nota"]), transform=tr, fontsize=MINIMA + 0.3, color=T.tinta3, va="center")
        if valores and f.get("valor") and f.get("barra") is None: ax.text(1 + lado(val + 0.30), yy, t(f["valor"]), transform=tr, fontsize=CUERPO, color=T.tinta, ha="right", va="center")
        if f.get("barra") is not None:
            ax.barh(yy, f["barra"], height=h * 0.55, color=_color_app(T, f.get("color", "#4F9BFF")), zorder=3)
            if f.get("valor"):
                pie = (v["x"]["hi"] - v["x"]["lo"]) * 0.015; x, ref = f["barra"] + pie, v["x"].get("ref")
                if ref is not None and x - pie < ref < x + ancho_texto(t(f["valor"]), CUERPO) / W * (v["x"]["hi"] - v["x"]["lo"]): x = ref + pie      # que no pise la raya de referencia
                ax.text(x, yy, t(f["valor"]), fontsize=CUERPO, color=T.tinta, va="center", zorder=6)
        x0 = 0.0
        for q in f.get("partes", []):
            if q["v"] <= 0: continue
            c = _color_app(T, q["color"]); ax.barh(yy, q["v"] - 0.004, left=x0, height=h * 0.58, color=c, zorder=3)
            if q.get("texto") and q["v"] * W > ancho_texto(q["texto"], CUERPO) + 0.2: ax.text(x0 + q["v"] / 2, yy, q["texto"], fontsize=CUERPO, fontweight="medium", color=T.sobre(c), ha="center", va="center_baseline", zorder=5)
            x0 += q["v"]
        P = f.get("puntos", []); ci = sum(p.get("lo") is not None for p in P) > 1; paso = min(0.16, (h - 0.12) / max(1, len(P))) if ci and len(P) > 1 else 0.0
        en_cm = lambda x: ax.transAxes.inverted().transform(ax.transData.transform((x, yy)))[0] * W               # noqa: E731
        if f.get("une") and len(P) > 1 and abs(en_cm(P[-1]["v"]) - en_cm(P[0]["v"])) > 0.45: ax.annotate("", (P[-1]["v"], yy), (P[0]["v"], yy), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color=T.linea2, lw=1.0, shrinkA=2, shrinkB=3), zorder=3)
        for k, p in enumerate(P):
            if p.get("v") is None: continue
            c = _color_app(T, p["color"]); chico = p.get("tam", 1) < 0.8; yk = yy + (k - (len(P) - 1) / 2) * paso + (((k * 7) % 5 - 2) * h * 0.075 if chico and not ci else 0)
            if p.get("lo") is not None: ax.plot([p["lo"], p["hi"]], [yk, yk], color=c, lw=1.0, zorder=3)
            aro = p.get("forma") == 4
            ax.plot([p["v"]], [yk], _FORMAS.get(p.get("forma", 0), "o"), ms=3.0 if chico else 5.0, color=c, mfc=T.superficie if aro else c, mec=c if aro else T.superficie, mew=1.3 if aro else 0.5 if chico else 0.8,
                    alpha=p.get("alfa", 1), zorder=4 + (not chico), clip_on=False)
        if f.get("marca") is not None: ax.plot([f["marca"]] * 2, [yy - h * 0.36, yy + h * 0.36], color=T.met["optuna"], lw=1.8, zorder=5)


def _dib_lineas(fig, T, v, t, *_):
    H, S = alto_de(fig), v["series"]
    der = max(ancho_texto(t(s["nombre"]), CHICA) for s in S) + 0.75
    ax = ejes(fig, 1.35, 0.95, ANCHO - 1.35 - der, H - 1.55)
    _eje_app(ax, T, v["x"]); _eje_app(ax, T, v["y"], "y"); ax.spines["left"].set_visible(False); ax.spines["bottom"].set_color(T.linea2)
    ax.set_xlabel(t(v["x"].get("nombre", "")), fontsize=CHICA, color=T.tinta2, labelpad=3)
    ax.text(0, 1 + 0.22 / (H - 1.55), t(v["y"].get("nombre", "")), transform=ax.transAxes, fontsize=CHICA, color=T.tinta2)
    lineas(ax, T, [Linea(t(s["nombre"]), s["x"], s["y"], _color_app(T, s["color"]), s.get("lo") or None, s.get("hi") or None, guiones=bool(s.get("guiones"))) for s in S])


def _dib_nube(fig, T, v, t, *_):
    H, ley = alto_de(fig), v.get("leyenda", [])
    if ley: _dib_leyenda(fig, T, ley, t, H - 0.25)
    s = 0.45 * _filas_leyenda(ley, t); ax = ejes(fig, 1.35, 0.95, ANCHO - 1.35 - 0.5, H - 1.55 - s)
    _eje_app(ax, T, v["x"]); _eje_app(ax, T, v["y"], "y"); ax.spines["left"].set_visible(False); ax.spines["bottom"].set_visible(False)
    ax.set_xlabel(t(v["x"].get("nombre", "")), fontsize=CHICA, color=T.tinta2, labelpad=3)
    ax.text(0, 1 + 0.22 / (H - 1.55 - s), t(v["y"].get("nombre", "")), transform=ax.transAxes, fontsize=CHICA, color=T.tinta2)
    en_cm = lambda p: ax.transAxes.inverted().transform(ax.transData.transform((p["x"], p["y"]))) * [ax.get_position().width * ANCHO, H - 1.55 - s]     # noqa: E731
    C = [en_cm(p) for p in v["puntos"]]
    for p, (x, y) in sorted(zip(v["puntos"], C), key=lambda q: bool(q[0].get("resaltado"))):
        c = _color_app(T, p["color"]); r = p.get("resaltado")
        ax.plot([p["x"]], [p["y"]], _FORMAS.get(p.get("forma", 0), "o"), ms=8 if r else 4.6, color=c, mec=T.superficie, mew=0.8, zorder=5 if r else 4, clip_on=False)
        if not r: continue
        w = 0.25 + ancho_texto(t(p["nombre"]), CHICA, "semibold")                                                 # el nombre va al lado donde tape menos puntos
        tapa = [sum(abs(b - y) < 0.22 and 0.05 < d * (a - x) < w for a, b in C) + 9 * (x + d * w < 0 or x + d * w > ax.get_position().width * ANCHO + 0.45) for d in (1, -1)]
        d = 1 if tapa[0] <= tapa[1] else -1
        ax.annotate(t(p["nombre"]), (p["x"], p["y"]), (7 * d, 0), textcoords="offset points", fontsize=CHICA, fontweight="semibold", color=T.tinta, va="center", ha="left" if d > 0 else "right", zorder=6,
                    path_effects=borde(T))


# ----------------------------------------------------------------------------------------------------------------------- dibujar y guardar

def nueva(alto: float) -> Figure:
    """Una figura vacía de 1890 píxeles de ancho a 300 por pulgada (16 cm)."""
    return Figure(figsize=(ANCHO_PX / PPP, round(alto * CM * PPP) / PPP), dpi=PPP)


def dibuja(reg: Registro, T: Tema, N) -> Figure:
    with matplotlib.rc_context(rc(T)):
        fig = nueva(reg.alto)
        reg.funcion(fig, T, N)
        FigureCanvasAgg(fig).draw()
    return fig


def pixeles(fig: Figure, T: Tema) -> np.ndarray:
    """La imagen, de alto × ancho × 4. En papel, sobre blanco; en pantalla, transparente."""
    with matplotlib.rc_context(rc(T)):
        lienzo_ = FigureCanvasAgg(fig); lienzo_.draw(); a = np.asarray(lienzo_.buffer_rgba()).copy()
    if T.papel:
        alfa = a[..., 3:4].astype(np.uint32); a[..., :3] = (a[..., :3] * alfa + 255 * (255 - alfa) + 127) // 255; a[..., 3] = 255
    else: a[a[..., 3] == 0] = 0
    return a


def _reduce(a: np.ndarray, maximo: int = 256):
    """(índices, paleta): a lo más 256 colores. Los más usados quedan exactos (son los de la paleta de la tesis) y los demás van al más parecido."""
    plano = a.reshape(-1, 4).copy().view(np.uint32).ravel()
    cols, inv, cuantos = np.unique(plano, return_inverse=True, return_counts=True)
    c = cols.view(np.uint8).reshape(-1, 4).astype(float)
    if len(cols) <= maximo: return inv.reshape(a.shape[:2]).astype(np.uint8), c.astype(np.uint8)
    p = np.concatenate([c[:, :3] * c[:, 3:] / 255, c[:, 3:]], 1)                 # con la transparencia ya aplicada, que es lo que se ve
    orden = np.argsort(-cuantos, kind="stable"); fijos = orden[:128]; resto = orden[128:]
    cen = p[fijos]; w = np.sqrt(cuantos.astype(float)); d = np.full(len(resto), np.inf)
    for k in range(0, len(cen), 64): d = np.minimum(d, ((p[resto][:, None] - cen[k:k + 64][None]) ** 2).sum(-1).min(1))
    for _ in range(maximo - 128):                                                # los que faltan: cada vez, el peor representado
        i = int(np.argmax(d * w[resto])); cen = np.vstack([cen, p[resto[i]]]); d = np.minimum(d, ((p[resto] - p[resto[i]]) ** 2).sum(-1))
    m = np.concatenate([((p[k:k + 4096][:, None] - cen[None]) ** 2).sum(-1).argmin(1) for k in range(0, len(p), 4096)])
    alfa = np.clip(cen[:, 3:], 1e-9, 255); pal = np.concatenate([np.where(cen[:, 3:] > 0, cen[:, :3] * 255 / alfa, 0), cen[:, 3:]], 1)
    return m[inv].reshape(a.shape[:2]).astype(np.uint8), np.clip(np.round(pal), 0, 255).astype(np.uint8)


def png(a: np.ndarray, foto: bool = False) -> bytes:
    """Los bytes del PNG, sin fecha adentro: la misma figura da siempre el mismo archivo."""
    from PIL import Image
    opaca = bool((a[..., 3] == 255).all())
    if foto: im = Image.fromarray(a[..., :3] if opaca else a)
    else:
        idx, pal = _reduce(a); im = Image.fromarray(idx)
        if opaca: im.putpalette(pal[:, :3].tobytes(), "RGB")
        else: im.putpalette(pal.tobytes(), "RGBA")
    b = io.BytesIO(); im.save(b, "PNG", optimize=False, compress_level=9, dpi=(PPP, PPP))
    return b.getvalue()


def miniatura(a: np.ndarray, ancho: int = 600) -> np.ndarray:
    """La misma imagen a 600 píxeles de ancho."""
    from PIL import Image
    f = a.astype(np.float32); f[..., :3] *= f[..., 3:] / 255                      # reducir con la transparencia aplicada, para que no salgan halos
    alto = max(1, round(a.shape[0] * ancho / a.shape[1]))
    r = np.stack([np.asarray(Image.fromarray(f[..., k]).resize((ancho, alto), Image.Resampling.LANCZOS)) for k in range(4)], -1)
    al = np.clip(r[..., 3:], 0, 255); r = np.where(al > 0.5, np.concatenate([r[..., :3] * 255 / np.maximum(al, 1e-6), al], -1), 0)
    return np.clip(np.round(r), 0, 255).astype(np.uint8)


def vectorial(fig: Figure, T: Tema, formato: str) -> bytes:
    """PDF o SVG con las letras adentro, sin fecha."""
    b = io.BytesIO(); meta = {"CreationDate": None, "Creator": "evoviz", "Producer": "matplotlib"} if formato == "pdf" else {"Date": None, "Creator": "evoviz"}
    with matplotlib.rc_context(rc(T)): fig.savefig(b, format=formato, metadata=meta, dpi=PPP, facecolor="none", transparent=True)
    return b.getvalue()


def defectos(fig: Figure) -> list[str]:
    """Textos cortados por el borde, encimados o demasiado chicos: lo que hay que arreglar antes de darla por buena."""
    r = FigureCanvasAgg(fig).get_renderer(); W, H = fig.bbox.width, fig.bbox.height; textos, malos = [], []

    def anota(t: Text):
        if t is not None and t.get_visible() and t.get_text().strip() and (t.get_alpha() is None or t.get_alpha() > 0): textos.append((t, t.get_window_extent(r)))
    for ax in fig.axes:
        if not ax.get_visible(): continue
        for t in ax.texts: anota(t)
        if ax.axison:
            for eje in (ax.xaxis, ax.yaxis):
                anota(eje.label)
                for m in eje._update_ticks(): anota(m.label1); anota(m.label2)
        for t in (ax.title, ax._left_title, ax._right_title): anota(t)
        if ax.get_legend(): [anota(t) for t in ax.get_legend().get_texts()]
    for t in fig.texts: anota(t)
    corto = lambda t: "«" + t.get_text().replace("\n", " ")[:40] + "»"                                      # noqa: E731
    for t, b in textos:
        if b.x0 < -1 or b.y0 < -1 or b.x1 > W + 1 or b.y1 > H + 1: malos.append(f"texto cortado por el borde: {corto(t)}")
        if t.get_fontsize() < MINIMA - 0.01: malos.append(f"letra de {t.get_fontsize():.1f} puntos, menos de {MINIMA:g}: {corto(t)}")
    m = 0.02 * PPP / 2.54 * 2                                                                                # se tolera medio milímetro: las cajas traen aire
    for i, (a, p) in enumerate(textos):
        for b, q in textos[i + 1:]:
            if min(p.x1, q.x1) - max(p.x0, q.x0) > m and min(p.y1, q.y1) - max(p.y0, q.y0) > 3 * m: malos.append(f"textos encimados: {corto(a)} y {corto(b)}")
    return malos


# ---------------------------------------------------------------------------------------------------------- contraste y separación de colores
# Distancia en OKLab × 100 y daltonismo simulado con las matrices de Machado, Oliveira y Fernandes (2009), severidad completa.

_LMS = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
_LAB = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])
_DALT = {"protanopia": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]),
         "deuteranopia": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]])}


def _lineal(h): c = _rgb(h); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def _oklab(l): return _LAB @ np.cbrt(_LMS @ l)


def contraste(a: str, b: str) -> float:
    """Razón de contraste entre dos colores (1 a 21). Para leer texto chico hace falta 4.5; para una barra o un punto, 3."""
    x, y = sorted((float(np.dot([0.2126, 0.7152, 0.0722], _lineal(c))) for c in (a, b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def distancia(a: str, b: str, daltonismo: str | None = None) -> float:
    la, lb = _lineal(a), _lineal(b)
    if daltonismo: la, lb = (np.clip(_DALT[daltonismo] @ q, 0, 1) for q in (la, lb))
    return float(100 * np.linalg.norm(_oklab(la) - _oklab(lb)))


def comprobar() -> bool:
    """Los cinco grupos de operadores se tienen que distinguir de a pares: 15 o más con visión normal, 8 o más con daltonismo, y contraste 3 con el fondo."""
    bien = True
    for T in (PAPEL, PANTALLA):
        print(f"\n{T.nombre.upper()}, fondo {T.superficie}")
        print("  grupos de operadores: contraste con el fondo (piso 3)")
        for g, c in T.grupo.items():
            k = contraste(c, T.superficie); bien &= k >= 3; print(f"    {c}  {g:<11} {k:4.1f}{'' if k >= 3 else '   FALTA'}")
        print("  separación entre grupos, de a pares (pisos: 15 normal, 8 con daltonismo)")
        G = list(T.grupo.items()); peor = None
        for i, (g, c) in enumerate(G):
            for h, d in G[i + 1:]:
                n, k = distancia(c, d), min(distancia(c, d, x) for x in _DALT); ok = n >= 15 and k >= 8; bien &= ok
                print(f"    {g:<11} {h:<11} {n:5.1f} {k:5.1f}{'' if ok else '   FALTA'}"); peor = min(peor or (99, ""), (k, f"{g} y {h}"))
        print(f"    el par más parecido con daltonismo: {peor[1]}, {peor[0]:.1f}")
        print("  métodos (colores del contrato, siempre con el nombre al lado)")
        for k in LOS6: print(f"    {T.met[k]}  {METODOS[k].nombre:<36} contraste {contraste(T.met[k], T.superficie):4.1f}")
        a, b = (min(distancia(T.met[x], T.met[y], q) for q in (None, *_DALT)) for x, y in (("ap", "rlqn"), ("optuna", "rlqn")))
        print(f"    AOS sin estado y AOS con estado, en el peor caso: {a:.1f}; Optuna y AOS con estado: {b:.1f}")
        for n, c in (("texto", T.tinta), ("texto secundario", T.tinta2), ("notas", T.tinta3)):
            k = contraste(c, T.superficie); bien &= k >= 4.5; print(f"  {n:<17} {c}  contraste {k:4.1f} (piso 4.5){'' if k >= 4.5 else '   FALTA'}")
    print("\nCOLORES: " + ("LISTO" if bien else "HAY QUE AJUSTAR LOS MARCADOS"))
    return bien


def muestra(carpeta: Path):
    """Una hoja con los colores y las letras de cada tema."""
    def hoja(fig, T, N=None):
        ax = lienzo(fig); H = alto_de(fig); y = H - 0.5
        texto(ax, T, 0.4, y, "Métodos", "titulo", ha="left")
        for k in METODOS:
            y -= 0.52; ax.add_patch(Rectangle((0.4, y - 0.15), 0.9, 0.3, color=T.met[k])); texto(ax, T, 1.5, y, METODOS[k].nombre, ha="left")
        y = H - 0.5; texto(ax, T, 8.6, y, "Operadores", "titulo", ha="left")
        for k, (n, g) in OPERADORES.items():
            y -= 0.52; punto(ax, T, 8.8, y, 0.11, T.op[k]); texto(ax, T, 9.15, y, n, ha="left"); texto(ax, T, 15.6, y, g, "nota", ha="right")
        for i, (c, s) in enumerate((("titulo", "Título de panel, 10.5"), ("cuerpo", "Texto, 9 puntos: 38.6 s, τ = 50 ms, β → 1"), ("nota", "Nota, 8 puntos"), ("tenue", "Lo pendiente, 8 puntos"))):
            texto(ax, T, 0.4, 1.9 - 0.45 * i, s, c, ha="left")
    carpeta.mkdir(parents=True, exist_ok=True)
    for T in (PAPEL, PANTALLA):
        a = pixeles(dibuja(Registro("muestra", hoja, 7.4, False, AQUI / "estilo.py", 0), T, None), T); (carpeta / f"muestra_{T.nombre}.png").write_bytes(png(a)); print(carpeta / f"muestra_{T.nombre}.png")


if __name__ == "__main__":
    if "--comprobar" in sys.argv: sys.exit(0 if comprobar() else 1)
    if "--muestra" in sys.argv: muestra(Path(sys.argv[sys.argv.index("--muestra") + 1]) if len(sys.argv) > sys.argv.index("--muestra") + 1 else Path("."))
    else: print(__doc__)
