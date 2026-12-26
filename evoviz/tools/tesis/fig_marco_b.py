"""Capítulos 1 y 2, Introducción y Lo que hay que saber: figuras y tablas (las que no son de AP, que está en fig_marco.py)."""
import numpy as np
from matplotlib.patches import Rectangle

from estilo import CHICA, CUERPO, ORDEN_DATOS, REPO, TAM_FORMULA, Tabla, alto_de, borde, caja, codo, con_unidad, ejes, figura, flecha, lienzo, nombre_op, parte, punto, tabla, texto, titulo_panel
from numeros_con_estado import gasto_dicho
from numeros_marco_b import CORRIENTE, DURA, ESPERA, NEURONAS, dispara, notas, tabla_ql
from robots import dibuja_robot, posturas

# ----------------------------------------------------------------------------------------------------------------- redes chicas, para mostrar una idea
# Una red en un cuadro de 1 × 1: las entradas a la izquierda (e1, e2, e3), las salidas a la derecha (s1, s2) y las ocultas donde se diga.

FIJAS = {"e1": (0, 0.92), "e2": (0, 0.5), "e3": (0, 0.08), "s1": (1, 0.75), "s2": (1, 0.25)}


def red(ax, T, x, y, ancho, alto, ocultas: dict, conexiones: list, color=None, nuevo=(), r=0.062, grueso=0.75, z=4, acento=None):
    """Dibuja una red chica. nuevo: los nombres de neuronas y las parejas (desde, hasta) que van en el color de acento."""
    P = {k: (x + ancho * a, y + alto * b) for k, (a, b) in {**FIJAS, **ocultas}.items()}; c = color or T.tinta3; a = acento or T.acento
    for q in conexiones: n = q in nuevo; ax.plot(*zip(P[q[0]], P[q[1]]), color=a if n else T.suave(c, 0.35), lw=grueso * (2.0 if n else 1), zorder=z + (0.5 if n else 0), solid_capstyle="round")
    for k, (px, py) in P.items(): n = k in nuevo; punto(ax, T, px, py, r * (1.45 if n else 1), a if n else c, z=z + 1)
    return P


def pares(s: str) -> list: return [tuple(p.split("-")) for p in s.split()]


POBLACION = (                                                                      # seis redes distintas: (ocultas, conexiones)
    ({}, pares("e1-s1 e2-s1 e2-s2 e3-s2")),
    ({"a": (0.5, 0.55)}, pares("e1-a a-s1 e2-a e3-s2 e2-s2")),
    ({"a": (0.42, 0.75), "b": (0.6, 0.28)}, pares("e1-a a-s1 e2-b b-s2 e3-b a-b")),
    ({"a": (0.5, 0.2)}, pares("e1-s1 e2-s1 e3-a a-s2 a-s1")),
    ({}, pares("e1-s1 e1-s2 e2-s1 e3-s1 e3-s2")),
    ({"a": (0.35, 0.5), "b": (0.68, 0.62)}, pares("e1-a e3-a a-b b-s1 b-s2 e2-s2")))
MEJORES = (2, 4)
HIJOS = ((-0.18, 0.24, -0.27, 0.30, 0.09), (0.27, -0.12, -0.25, 0.10, 0.32), (0.08, -0.28, 0.31, -0.14, 0.22))      # cinco hijos por momento: cuánto quedan arriba o abajo de su padre; de 0.2 para arriba, los del operador favorito
NORMAL = ({}, pares("e1-s1 e1-s2 e2-s1 e2-s2 e3-s1 e3-s2"))                          # como al comienzo: todas las entradas con todas las salidas
LLENA = ({"a": (0.25, 0.95), "b": (0.28, 0.62), "c": (0.3, 0.3), "d": (0.26, 0.02), "f": (0.55, 0.86), "g": (0.52, 0.48), "h": (0.56, 0.1), "i": (0.78, 0.55)},
         pares("e1-a a-f f-s1 e1-b b-g g-i i-s1 e2-b e2-c c-g c-h h-s2 e3-d d-h e3-c i-s2 f-i"))


def reparto(ax, T, x, y, mezcla, alto=1.0, ancho=1.18, tope=80):
    """Los hijos que recibe cada operador, en once barras finas: en color, el que más recibe, con su nombre abajo."""
    fav, d = int(np.argmax(mezcla)), ancho / 11; ax.plot([x - 0.03, x + ancho], [y, y], color=T.linea2, lw=0.8, zorder=3)
    for i, v in enumerate(mezcla): ax.add_patch(Rectangle((x + i * d, y), 0.74 * d, alto * v / tope, fc=T.op[ORDEN_DATOS[i]] if i == fav else T.tinta3, ec="none", zorder=4))
    texto(ax, T, x + ancho / 2, y - 0.11, nombre_op(ORDEN_DATOS[fav]).replace(" ", "\n", 1), "nota", va="top", linespacing=1.1)
    return T.op[ORDEN_DATOS[fav]]


@figura("idea", alto=11.35)
def idea(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); W, sep, h = 3.5, 0.55, 3.2; y = H - 0.72 - h; x = [0.18 + k * (W + sep) for k in range(4)]
    B = [caja(ax, T, a, y, W, h, t, arriba=True, color=T.acento if t == "Hijo" else None, grueso=1.4 if t == "Hijo" else 0.8) for a, t in zip(x, ("Población", "Prueba", "Padres", "Hijo"))]
    for a, b in zip(B, B[1:]): flecha(ax, T, a.der, b.izq, aire=0.04)
    codo(ax, T, [B[3].arr, (B[3].arr[0], H - 0.24), (B[0].arr[0], H - 0.24), B[0].arr])
    ax.text(8, H - 0.24, "los hijos son la población siguiente", fontsize=CHICA, color=T.tinta2, ha="center", va="center", bbox=dict(fc=T.superficie, ec="none", pad=2.5), zorder=5)
    pie = lambda b, s: texto(ax, T, b.arr[0], b.y + 0.50, s, "nota", ancho=W - 0.3)                                   # noqa: E731
    for b, elige in ((B[0], range(6)), (B[2], MEJORES)):                                                               # las mismas seis redes al comienzo y al elegir padres
        for k, (o, c) in enumerate(POBLACION):
            red(ax, T, b.x + 0.32 + (k % 3) * 1.06, b.y + 1.86 - (k // 3) * 0.87, 0.72, 0.56, o, c, color=T.tinta2 if b is B[0] else T.tinta if k in elige else T.suave(T.tinta3, 0.62))
    pie(B[0], "redes que controlan al robot, distintas entre sí"); pie(B[2], "las de mejor puntaje tienen hijos")
    b, Q, e = B[1], posturas(N, "walker"), 1.0; piso = b.y + 1.02; ax.plot([b.x + 0.3, b.x + W - 0.3], [piso, piso], color=T.linea2, lw=1.0, zorder=3)      # el robot en dos momentos de un paso
    for i, dx, f in ((5, -0.30, 0.68), (42, 0.80, 0)): dibuja_robot(ax, T, "walker", Q[i], b.arr[0] + dx - Q[i][0] * e, piso, e, color=T.suave(T.elige("#5a6675", "#b4c0ce"), f), z=5 if f else 6)
    pie(b, "cada red mueve al robot y recibe un puntaje")
    b = B[3]; o, c = POBLACION[2]; red(ax, T, b.x + 0.8, b.y + 1.14, 1.9, 1.4, {**o, "n": (0.82, 0.5)}, [*c, ("b", "n"), ("n", "s1")], color=T.tinta2, nuevo=("n", ("b", "n"), ("n", "s1")), r=0.085, grueso=1.0)
    pie(b, "sale de uno o dos padres y recibe un solo cambio")

    yq = y - 1.50; ax.add_patch(Rectangle((0.18, yq), 15.64, 1.0, fc=T.suave(T.acento, T.elige(0.90, 0.82)), ec="none", zorder=1)); flecha(ax, T, B[3].aba, (B[3].aba[0], yq + 1.0), color=T.acento, grueso=1.4, aire=0.02)
    texto(ax, T, 0.42, yq + 0.5, "¿Qué operador?", "titulo", ha="left", color=T.acento, fontsize=13)
    texto(ax, T, 4.1, yq + 0.5, f"Un operador es un tipo de cambio. Hay {N['marco.ops']:v}: agregar una neurona, borrar\nuna conexión, mover los pesos… La tesis compara tres maneras de elegirlo.", ha="left")

    w, s2, ya = 5.04, 0.26, 0.10; alto = yq - 0.72 - ya; xs = [0.18 + k * (w + s2) for k in range(3)]; ap = N.csv("evoviz/tesis/datos/idea_ap.csv")
    yl = ya + alto + 0.17; ax.plot([xs[1], xs[1], xs[2] + w, xs[2] + w], [yl - 0.1, yl, yl, yl - 0.1], color=T.linea2, lw=0.8, zorder=2)
    ax.text((xs[1] + xs[2] + w) / 2, yl + 0.05, "selección adaptativa de operadores (AOS): el reparto cambia solo", fontsize=CHICA, color=T.tinta2, ha="center", va="bottom")
    AP = [ap[ap.gen == g].set_index("operador").pide.reindex(ORDEN_DATOS).tolist() for g in sorted(ap.gen.unique())]
    fija = [N[f"op.hopper.estandar.{o}"].valor for o in ORDEN_DATOS]; pide = lambda o: [50 if k == o else 5 for k in ORDEN_DATOS]      # noqa: E731
    base, mira = ya + 1.30, ya + 2.62
    for k, (t, s, m, M) in enumerate((("Una mezcla fija", "No mira nada. Se elige antes de empezar y no cambia.", "estandar", [fija] * 3), ("Un AOS sin estado", "Mira qué hijos salieron mejores que sus padres.", "ap", AP),
                                      ("Un AOS con estado", "Mira cómo está la red: cuántas neuronas y conexiones tiene.", "rlqn", [pide("flip_polarity"), pide("del_node"), pide("flip_polarity")]))):
        a = xs[k]; ax.add_patch(Rectangle((a, ya), w, alto, fc=T.tarjeta, ec="none", zorder=1)); ax.add_patch(Rectangle((a, ya + alto - 0.09), w, 0.09, fc=T.met[m], ec="none", zorder=3))
        texto(ax, T, a + 0.2, ya + alto - 0.40, t, "fuerte", ha="left"); texto(ax, T, a + 0.2, ya + alto - 0.66, s, "nota", ha="left", va="top", ancho=w - 0.4)
        for j, (mezcla, cuando) in enumerate(zip(M, ("comienzo", "mitad", "final"))):
            cx = a + 0.32 + j * 1.61; c = reparto(ax, T, cx, base, mezcla); texto(ax, T, cx + 0.59, ya + 0.24, cuando, "tenue")
            if m == "ap":                                                                                                # los hijos, arriba o abajo del nivel de su padre (la raya)
                ax.plot([cx, cx + 1.15], [mira + 0.36] * 2, color=T.linea2, lw=0.8, ls=(0, (2.5, 2)), zorder=3)
                for i, dy in enumerate(HIJOS[j]): punto(ax, T, cx + 0.12 + 0.228 * i, mira + 0.36 + abs(dy) * (1 if dy > 0 else -1), 0.075, c if dy >= 0.2 else T.tinta3, z=5)
            elif m == "rlqn": red(ax, T, cx + 0.12, mira + 0.02, 0.92, 0.70, *(LLENA if j == 1 else NORMAL), color=T.tinta2, r=0.055)
            if m != "estandar": flecha(ax, T, (cx + 0.58, mira - 0.02), (cx + 0.58, mira - 0.30), aire=0.0)
        if m == "ap": texto(ax, T, a + 0.2, mira + 0.97, "Un punto, un hijo. La raya, su padre.", "tenue", ha="left")
        if m == "estandar": texto(ax, T, a + 0.2, mira + 0.24, f"Cada barra es uno de los {N['marco.ops']}: cuántos hijos recibe. En color, el que más recibe.", "nota", ha="left", ancho=w - 0.4)


# ----------------------------------------------------------------------------------------------------------------------------------- NEAT
# El genoma de ejemplo: cada conexión con su número de innovación, desde, hasta, peso con signo y si está encendida.

LUGAR = {1: (0, 0.86), 2: (0, 0.46), 3: (0, 0.06), 4: (1, 0.70), 5: (1, 0.22), 6: (0.5, 1.08)}                   # tres neuronas de entrada, dos de salida y la 6, que nace en medio de la conexión 1
BASE = [(1, 1, 4, 6, 1), (2, 2, 4, 3, 1), (3, 2, 5, -4, 1), (4, 3, 5, 8, 1)]
MUTADO = [(1, 1, 4, 6, 0), (2, 2, 4, 3, 1), (3, 2, 5, -4, 1), (4, 3, 5, 8, 1), (5, 1, 6, 10, 1), (6, 6, 4, 6, 1)]
OTRO = [(1, 1, 4, 2, 1), (2, 2, 4, 5, 1), (3, 2, 5, -7, 1), (4, 3, 5, 1, 1), (7, 1, 5, 9, 1)]
ESPECIES = ((({}, pares("e1-s1 e2-s1 e2-s2 e3-s2")), ({}, pares("e1-s1 e2-s2 e3-s2 e2-s1 e1-s2")), ({}, pares("e1-s1 e2-s1 e3-s2")), ({}, pares("e1-s1 e2-s2 e3-s2"))),
            (({"a": (0.5, 0.55)}, pares("e1-a e2-a a-s1 e3-s2")), ({"a": (0.5, 0.6)}, pares("e1-a e2-a a-s1 e3-s2 e2-s2")), ({"a": (0.5, 0.5)}, pares("e1-a a-s1 a-s2 e3-s2 e2-a"))),
            (({"a": (0.35, 0.72), "b": (0.64, 0.36)}, pares("e1-a e2-a a-s1 a-b b-s2 e3-b")),))


def gen(ax, T, x, y, g, color, ancho=1.0, alto=1.12, peso=True):
    """Un gen de conexión: arriba su número de innovación, después qué une y su peso. Apagado: más claro y con el borde cortado."""
    n, a, b, w, on = g; franja = 0.42; c = color if on else T.suave(color, 0.55)
    ax.add_patch(Rectangle((x, y), ancho, alto, fc=T.tarjeta, ec=c, lw=1.0, ls="-" if on else (0, (2.5, 2)), zorder=3)); ax.add_patch(Rectangle((x, y + alto - franja), ancho, franja, fc=c, ec="none", zorder=3.5))
    texto(ax, T, x + ancho / 2, y + alto - franja / 2 - 0.01, str(n), "fuerte", color=T.sobre(c), zorder=5, va="center_baseline")
    medio = (alto - franja) / 2; tinta = T.tinta if on else T.tinta3
    texto(ax, T, x + ancho / 2, y + (medio + 0.16 if peso else medio), f"{a} → {b}", "nota", color=tinta, zorder=5)
    if peso: texto(ax, T, x + ancho / 2, y + medio - 0.17, ("+" if w > 0 else "−") + str(abs(w)), "nota", color=tinta, zorder=5)


def red_genes(ax, T, x, y, ancho, alto, G, colores, r=0.15, z=4):
    """La red que describen esos genes, con el número de cada neurona. colores: {innovación: color}."""
    P = {k: (x + ancho * a, y + alto * b) for k, (a, b) in LUGAR.items() if k < 6 or any(k in g[1:3] for g in G)}
    for n, a, b, w, on in G: ax.plot(*zip(P[a], P[b]), color=colores[n] if on else T.linea2, lw=0.7 + 0.16 * abs(w) if on else 0.8, ls="-" if on else (0, (2.5, 2)), zorder=z, solid_capstyle="round")
    for k, (px, py) in P.items(): punto(ax, T, px, py, r, T.tinta2, z=z + 1); texto(ax, T, px, py - 0.005, str(k), "nota", color=T.sobre(T.tinta2), fontsize=7, zorder=z + 2, va="center_baseline")


@figura("neat", alto=13.4)
def neat(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); A, B, gris = T.acento, T.grupo["conexiones"], T.elige("#8793a1", "#7f8da0")

    def titulo(x, y, s, d, ancho): texto(ax, T, x, y, s, "titulo", ha="left"); texto(ax, T, x, y - 0.30, d, "nota", ha="left", va="top", ancho=ancho)
    # 1. la red como lista    2. un operador le hace un cambio
    y = H - 0.25; titulo(0.1, y, "Una red se guarda como una lista", "Cada conexión lleva su número de innovación,\nlo que une y su peso.", 7.4); titulo(8.0, y, "Un operador le hace un cambio", "Aquí, agregar una neurona en medio de la conexión 1.", 8.0)
    yr, yg = y - 3.05, y - 4.45; red_genes(ax, T, 0.35, yr, 2.6, 1.75, BASE, {g[0]: gris for g in BASE}); red_genes(ax, T, 8.25, yr, 2.6, 1.75, MUTADO, {g[0]: A if g[0] > 4 else gris for g in MUTADO})
    texto(ax, T, 3.55, yr + 0.95, "Las neuronas van en otra lista. Las de la izquierda reciben los sensores; las de la derecha mandan al motor.", "nota", ha="left", ancho=3.7)
    texto(ax, T, 11.45, yr + 0.95, "La conexión 1 se apaga. Nacen la neurona 6 y dos conexiones, con los números que siguen.", "nota", ha="left", ancho=3.7)
    for k, g in enumerate(BASE): gen(ax, T, 0.1 + 1.1 * k, yg, g, gris)
    for k, g in enumerate(MUTADO): gen(ax, T, 8.0 + 1.1 * k, yg, g, A if g[0] > 4 else gris)
    flecha(ax, T, (4.85, yg + 0.56), (7.75, yg + 0.56), "agregar neurona", color=A, grueso=1.4)
    # 3. el cruce
    y -= 5.15; titulo(0.1, y, "Dos padres se alinean por el número", "El mismo número es la misma conexión. Si la tienen los dos, el hijo la recibe de uno u otro, al azar. Si la tiene uno solo, pasa al hijo cuando ese padre es el que rinde más.", 15.6)
    x0, paso, alto = 3.1, 1.12, 0.92; hijo = {1: A, 2: B, 3: B, 4: A, 5: A, 6: A}
    filas = (("El que rinde más", MUTADO, {g[0]: A for g in MUTADO}), ("El otro padre", OTRO, {g[0]: B for g in OTRO}), ("El hijo", [{g[0]: g for g in (MUTADO if c == A else OTRO)}[n] for n, c in hijo.items()], hijo))
    for f, (nombre, G, col) in enumerate(filas):
        yy = y - 2.12 - f * 1.14 - (0.16 if f == 2 else 0); texto(ax, T, 0.1, yy + alto / 2, nombre, "fuerte", ha="left", color=[A, B, T.tinta][f])
        for g in G: gen(ax, T, x0 + (g[0] - 1) * paso, yy, g, col[g[0]], ancho=1.02, alto=alto, peso=False)
        red_genes(ax, T, 12.6, yy + 0.02, 2.4, 0.84, G, col, r=0.12)
    texto(ax, T, x0 + 6 * paso + 0.05, yy + alto / 2, "la 7 no pasa", "tenue", ha="left")
    # 4. las especies
    y -= 5.45; titulo(0.1, y, "Las redes parecidas forman una especie", "Para tener hijos, cada red compite con las de su especie. Así un cambio nuevo tiene unas generaciones para mejorar.", 15.6)
    x, w, h = 0.1, 1.72, 1.38; yy = y - 0.98 - h
    for E in ESPECIES:
        ancho = w * len(E) + 0.3; ax.add_patch(Rectangle((x, yy), ancho, h, fc=T.tarjeta, ec=T.linea2, lw=0.8, zorder=1))
        for k, (o, c) in enumerate(E): red(ax, T, x + 0.45 + k * w, yy + 0.26, 1.08, 0.86, o, c, color=T.tinta2, r=0.07)
        x += ancho + 0.45


# ------------------------------------------------------------------------------------------------------------------- la neurona y la sinapsis

def formula(ax, T, x, y, f, tam=TAM_FORMULA, color=None, **kw): return ax.text(x, y, f"${f}$", fontsize=tam, color=color or T.tinta, va="baseline", **{"ha": "left", **kw})


@figura("neurona", alto=11.0)
def neurona(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); y = H - 0.25; umbral = N["neu.umbral"].valor
    for x, ancho, t, f, s in ((0.1, 5.5, "El voltaje", r"\dfrac{dv}{dt} = 0.04\,v^2 + 5\,v + 140 - u + I", "Sube con la corriente I que le llega."),
                              (6.6, 3.4, "El freno", r"\dfrac{du}{dt} = a\,(b\,v - u)", "Crece con el voltaje y lo empuja hacia abajo."),
                              (10.7, 5.2, "El disparo", rf"v \geq {umbral:g}:\quad v \leftarrow c,\quad u \leftarrow u + d", "El voltaje vuelve a c y el freno sube en d.")):
        texto(ax, T, x, y, t, "fuerte", ha="left"); formula(ax, T, x, y - 1.02, f); texto(ax, T, x, y - 1.55, s, "nota", ha="left", va="top", ancho=ancho)
    y -= 2.95; ax.plot([0.1, 15.9], [y + 0.42] * 2, color=T.linea, lw=0.8)
    texto(ax, T, 0.1, y - 0.05, "La misma corriente, seis tipos de neurona", "titulo", ha="left")
    texto(ax, T, 0.1, y - 0.52, "Voltaje en milivoltios (mV). Cada punta es un disparo. Cada tipo tiene sus propios valores de a, b, c y d.", "nota", ha="left")
    w, h, sx, sy, x0 = 4.42, 1.85, 0.55, 1.45, 0.95; arriba = y - 1.90
    for i, t in enumerate(NEURONAS):
        k = f"neu.{t.lower()}"; f, c = divmod(i, 3); e = ejes(fig, x0 + c * (w + sx), arriba - h - f * (h + sy), w, h); nombre, _, como = NEURONAS[t]
        V, _ = dispara([N[f"{k}.{p}"].valor for p in "abcd"], lambda s: CORRIENTE if s >= ESPERA else 0, ESPERA + DURA, umbral)
        e.set_xlim(-ESPERA, DURA); e.set_ylim(-100, 38); e.plot(np.arange(len(V)) - ESPERA, V, color=T.acento, lw=1.0, zorder=4, solid_joinstyle="round")
        e.plot([0, DURA], [-95, -95], color=T.tinta3, lw=2.0, solid_capstyle="butt", zorder=3)
        if i == 0: e.text(0, -107, f"corriente I = {CORRIENTE}", fontsize=CHICA, color=T.tinta2, ha="left", va="top", zorder=6)
        e.set_yticks([-80, 30] if c == 0 else []); e.set_xticks([0, 100, 200], ["0", "100", "200 ms" if c == 2 else "200"] if f else ["", "", ""]); e.tick_params(length=0, labelsize=CHICA, labelcolor=T.tinta2)
        for v in (-80, 30): e.axhline(v, color=T.linea, lw=0.6, zorder=1)
        for lado in e.spines.values(): lado.set_visible(False)
        e.text(0, 1 + 0.52 / h, nombre, transform=e.transAxes, fontsize=CUERPO, fontweight="semibold", color=T.tinta); e.text(0, 1 + 0.14 / h, f"{N[f'{k}.disparos']}, {como}", transform=e.transAxes, fontsize=CHICA, color=T.tinta2)


@tabla("neurona")
def t_neurona(N):
    F = [(n, ingles, *(N[f"neu.{t.lower()}.{p}"] for p in "abcd"), f"{N[f'neu.{t.lower()}.disparos']:v}") for t, (n, ingles, _) in NEURONAS.items()]
    return Tabla(columnas=["Tipo", "Nombre en inglés", "a", "b", "c", "d", "Disparos"], filas=F, alinea="llrrrrr",
                 nota="Disparos: en {{neu.ms}}, con una corriente constante de {{neu.corriente}}. Todas las neuronas de entrada y de salida parten con disparo regular.")


@figura("sinapsis", alto=8.1)
def sinapsis(fig, T, N):
    from estilo import _mide_formula
    ax = lienzo(fig); y = alto_de(fig) - 0.25; te, ti, w = N["ctrl.exc"].valor, N["ctrl.inh"].valor, N["sinap.peso.inicial"].valor; A, B = T.acento, T.grupo["conexiones"]
    texto(ax, T, 0.1, y, "La corriente que recibe una neurona", "fuerte", ha="left"); x = 0.1
    for f, c in ((r"I(t) \;=\; I_0", T.tinta), (r"+\, \sum_{\mathrm{excitan}} w\,e^{-(t - t_k)/\tau}", A), (r"-\, \sum_{\mathrm{frenan}} w\,e^{-(t - t_k)/\tau}", B)):
        formula(ax, T, x, y - 1.05, f, color=c); x += _mide_formula(f)[0] + 0.22
    texto(ax, T, 8.75, y - 0.92, "$w$: el peso de la conexión\n$t_k$: cuándo llegó cada disparo\n$\\tau$: cuánto demora en apagarse\n$I_0$: la corriente base de la neurona", "nota", ha="left", linespacing=1.4)
    y -= 2.15; h = 3.85; bajo = 0.70; t = np.linspace(0, 40, 401)
    e = ejes(fig, 0.95, bajo, 6.3, h); titulo_panel(e, T, "Un disparo", f"corriente que deja, con peso {w:g}", sobre=0.14)
    for s, tau, c, n in ((1, te, A, "si excita"), (-1, ti, B, "si frena")):
        g = s * w * np.exp(-t / tau); e.fill_between(t, 0, g, color=c, alpha=0.14, lw=0); e.plot(t, g, color=c, lw=1.8, zorder=4)
        e.text(7.0 if s > 0 else 11.0, s * w * 0.58, f"{n}, con τ = {tau:g} ms", fontsize=CHICA, color=T.tinta2, va="center")
    d = ejes(fig, 8.75, bajo, 6.75, h); titulo_panel(d, T, "Varios disparos se suman", "corriente total", sobre=0.14); t = np.linspace(0, 80, 1601); total = np.zeros_like(t)
    for s, K, tau, c in ((1, (5, 10, 14, 55), te, A), (-1, (36, 64), ti, B)):
        for k in K: g = np.where(t >= k, s * w * np.exp(-(t - k) / tau), 0); total += g; d.fill_between(t, 0, g, color=c, alpha=0.16, lw=0); d.plot([k, k], [-14.6, -12.8], color=c, lw=1.8, zorder=4, solid_capstyle="butt")
    d.plot(t, total, color=T.tinta, lw=1.6, zorder=5); d.text(18.0, total.max() - 0.6, "tres seguidos se acumulan", fontsize=CHICA, color=T.tinta2, va="center")
    for k, s, c in ((15.6, "excitan", A), (37.6, "frena", B)): d.text(k, -13.8, s, fontsize=CHICA, color=c, va="center")
    for q, lim, X in ((e, (-11.5, 11.5), (0, 20, 40)), (d, (-15.2, 18), (0, 20, 40, 60, 80))):
        q.set_ylim(*lim); q.set_xlim(0, X[-1]); q.set_yticks([-10, 0, 10]); q.set_xticks(X, [str(v) if v != X[-1] else f"{v} ms" for v in X]); q.tick_params(length=0, labelsize=CHICA, labelcolor=T.tinta2)
        for v in (-10, 0, 10): q.axhline(v, color=T.linea2 if v == 0 else T.linea, lw=0.8 if v == 0 else 0.6, zorder=1)
        for lado in q.spines.values(): lado.set_visible(False)


# ---------------------------------------------------------------------------------------------------------------------- las dos familias de AOS

PELADA = ({}, pares("e1-s1 e3-s2"))


def fila(ax, T, x, y, notas, color, d, alto, marca=True):
    """Una fila de notas, una casilla por operador: más color, mejor nota. La mejor lleva un punto."""
    f = (notas - notas.min()) / (notas.max() - notas.min())
    for i, v in enumerate(f): ax.add_patch(Rectangle((x + i * d + 0.02, y + 0.02), d - 0.04, alto - 0.04, fc=T.suave(color, 0.92 - 0.92 * v ** 1.5), ec="none", zorder=3))
    if marca: k = int(f.argmax()); punto(ax, T, x + (k + 0.5) * d, y + alto / 2, 0.055, T.sobre(color), z=5)


@figura("familias", alto=11.5)
def familias(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); X, w, C = (2.75, 9.55), 6.35, (T.met["ap"], T.met["rlqn"])
    for x, c, t in zip(X, C, ("AOS sin estado", "AOS con estado")): ax.add_patch(Rectangle((x, H - 0.11), w, 0.09, fc=c, ec="none", zorder=2)); texto(ax, T, x, H - 0.42, t, "titulo", ha="left")

    def renglon(y, s, raya=True):
        texto(ax, T, 0.1, y, s, "fuerte", ha="left", va="top", ancho=2.4)
        if raya: ax.plot([0.1, 15.9], [y + 0.24] * 2, color=T.linea, lw=0.8, zorder=1)

    def dicen(y, a, b):
        """Una frase en cada columna; devuelve dónde sigue el renglón siguiente."""
        for x, q in zip(X, (a, b)): texto(ax, T, x, y, q, "cuerpo", ha="left", va="top", ancho=w)
        return y - 0.42 * max(parte(q, w).count("\n") + 1 for q in (a, b)) - 0.42
    # qué mira
    y = H - 1.05; renglon(y, "Qué mira", raya=False); yl = y - 0.95
    ax.plot([X[0] + 1.18, X[0] + w - 0.1], [yl, yl], color=T.linea2, lw=0.9, ls=(0, (2.5, 2)), zorder=2); texto(ax, T, X[0], yl, "el padre", "nota", ha="left")
    for k, (o, D) in enumerate((("add_conn", (0.30, 0.52, -0.22, 0.40)), ("perturb_w", (-0.40, 0.24, -0.55, -0.30)), ("del_node", (0.18, -0.28, 0.34, 0.12)))):
        for i, dy in enumerate(D): punto(ax, T, X[0] + 1.50 + 1.75 * k + 0.27 * i, yl + dy, 0.085, T.op[o], z=5)
        texto(ax, T, X[0] + 1.905 + 1.75 * k, yl - 0.74, nombre_op(o).replace(" ", "\n", 1), "nota", va="top", linespacing=1.1, color=T.op[o])
    for k, (R, t) in enumerate(((PELADA, "casi sin\nconexiones"), (NORMAL, "como al\ncomienzo"), (LLENA, "llena de\nneuronas"))):
        cx = X[1] + 0.05 + 2.27 * k; ya = k == 2
        if ya: ax.add_patch(Rectangle((cx - 0.22, yl - 0.58), 1.84, 1.34, fc=T.suave(C[1], T.elige(0.86, 0.80)), ec=C[1], lw=1.2, zorder=1))
        red(ax, T, cx, yl - 0.41, 1.4, 1.0, *R, color=T.tinta2, r=0.065); texto(ax, T, cx + 0.7, yl - 0.74, t, "nota", va="top", linespacing=1.1, color=T.tinta if ya else None)
    y = dicen(yl - 1.62, "Cómo salieron los hijos de cada operador: mejores o peores que su padre.", "Cómo está la red en ese momento: cuántas neuronas y cuántas conexiones tiene.")
    # qué recuerda
    renglon(y, "Qué recuerda"); d, alto = 0.41, 0.205; Q = tabla_ql(N, "hopper")
    fila(ax, T, X[0], y - 0.32, notas(N), C[0], d, 0.30); base = y - 0.02
    for i in range(9): fila(ax, T, X[1], base - (i + 1) * alto, Q[i], C[1] if i == 8 else T.tinta3, d, alto, marca=i == 8)
    ax.add_patch(Rectangle((X[1] - 0.03, base - 9 * alto - 0.02), 11 * d + 0.06, alto + 0.04, fc="none", ec=C[1], lw=1.2, zorder=4))
    texto(ax, T, X[1] + 11 * d + 0.18, base - 8.5 * alto, "la de ahora", "nota", ha="left", color=T.tinta); texto(ax, T, X[1] + 11 * d + 0.18, base - 4 * alto, "9 situaciones", "nota", ha="left")
    texto(ax, T, X[0], y - 0.52, "Una nota por operador.", "cuerpo", ha="left", va="top"); texto(ax, T, X[0], y - 0.96, f"Son {N['marco.ops']}. Más color, mejor nota.\nEl punto marca al elegido.", "nota", ha="left", va="top")
    y = dicen(base - 9 * alto - 0.20, "", "Una nota por operador en cada situación.")
    renglon(y, "Qué elige"); y = dicen(y, "El de mejor nota, esté como esté la red.", "El de mejor nota para una red así.\nAquí, borrar neurona.")
    renglon(y, "Cuándo aprende"); y = dicen(y, "Durante la misma corrida.", f"Antes, con otras medias corridas del robot: {gasto_dicho(N)}.")
    renglon(y, "Qué se probó"); dicen(y, "AP, el de la tesis. Además MW, PM, UCB, FRRMAB, AUC-MAB, F-AUC-MAB, DYTS y RecPM.", "Q-learning tabular, el de la tesis. Una versión anterior, con árboles. Reglas escritas a mano.")


# ----------------------------------------------------------------------------------------------------------------------------- la línea de tiempo
# (clave del banco, nombre, desde, hasta, método que le da el color, en qué terminó). Las fechas, de results/todo_lo_probado.csv.

ETAPAS_FIG = (("tareas", "Buscar las tareas", "2026-10-28", "2026-11-06", None, "Quedan robots de una librería pública. Cada generación usa episodios nuevos, porque las redes memorizaban los fijos."),
              ("controlador", "Fijar el controlador", "2026-11-07", "2026-11-13", None, "La misma entrada y la misma lectura en todos los robots. Por robot se elige sólo la ganancia."),
              ("mezcla", "¿Importa la mezcla?", "2026-11-13", "2026-11-24", None, "Con 150 redes, afinarla cambia poco. Se agrega una segunda condición: 20 redes y más generaciones."),
              ("sin_estado", "Elegir el AOS sin estado", "2026-11-13", "2026-12-01", "ap", "Queda AP, entre 37 variantes de nueve métodos."),
              ("tabla", "AP contra las mezclas fijas", "2026-11-24", "2026-12-14", "ap", "Con 20 redes llega cerca de Optuna en el doble péndulo. En Walker2d queda bajo la uniforme."),
              ("con_estado", "Primeros AOS con estado", "2026-11-27", "2026-12-14", "rlqn", "Una versión anterior, con árboles, pedía más de 500 corridas previas por robot. Cambiar la mezcla a media corrida no mostró ventaja."),
              ("cien", "Cien mezclas al azar", "2026-12-22", "2026-12-24", None, "La mezcla pesa mucho en el doble péndulo y menos en los otros dos. Se eligen las 10 peores de cada robot."),
              ("peores", "Las 10 peores mezclas y el Q-learning tabular", "2026-12-23", "2027-01-06", "rlqn", "En curso. Faltan Walker2d, un premio nuevo y repetirlo con semillas nuevas."))
LECTURA = "2026-12-25"                                 # hasta cuándo están contadas las corridas de la última etapa


def al_dia(N) -> tuple:
    """Hasta cuándo están contadas las corridas de la última etapa y qué le falta. La fecha en que se leyó Walker2d la anota extrae_con_estado.py."""
    f, falta = "evoviz/tesis/datos/q_lectura.csv", ETAPAS_FIG[-1][-1]
    return (max(LECTURA, N.csv(f).fecha.max()), falta.replace("Walker2d, ", "")) if (REPO / f).exists() else (LECTURA, falta)


@figura("recorrido", alto=12.4)
def recorrido(fig, T, N):
    from datetime import date
    ax = lienzo(fig); H = alto_de(fig); x0, x1, xt = 4.15, 9.45, 9.75; a, b = date(2026, 10, 23), date(2027, 1, 10); dia = date.fromisoformat; pos = lambda d: x0 + (x1 - x0) * (d - a).days / (b - a).days      # noqa: E731
    alto = (H - 0.68) / len(ETAPAS_FIG); hasta, falta = al_dia(N); hoy = pos(dia(hasta)); meses = "ene feb mar abr may jun jul ago sep oct nov dic".split(); corta = lambda d: f"{d.day} {meses[d.month - 1]}"      # noqa: E731
    M = [a, *(date(y, m, 1) for y, m in ((2026, 11), (2026, 12), (2027, 1))), b]
    for d, e in zip(M, M[1:]):
        if d != a: ax.plot([pos(d)] * 2, [0.05, H - 0.10], color=T.linea, lw=0.8, zorder=1)
        texto(ax, T, (pos(d) + pos(e)) / 2, H - 0.32, meses[d.month - 1], "nota")
    texto(ax, T, 0.1, H - 0.32, "Qué se hizo", "fuerte", ha="left"); texto(ax, T, xt, H - 0.32, "En qué terminó", "fuerte", ha="left")
    for i, (k, nombre, d0, d1, m, fin) in enumerate(ETAPAS_FIG):
        y = H - 0.63 - (i + 0.5) * alto; c = T.met[m] if m else T.tinta3; d0, d1 = dia(d0), dia(d1); ax.plot([0.1, 15.9], [y + alto / 2] * 2, color=T.linea, lw=0.8, zorder=1)
        n = N[f"recor.{k}"].valor + (N["recor.entrena"].valor if k == "peores" else 0); lineas = parte(nombre, 3.9, CUERPO, "semibold"); dos = "\n" in lineas
        texto(ax, T, 0.1, y + (0.18 if dos else 0.20), lineas, "fuerte", ha="left", linespacing=1.15); texto(ax, T, 0.1, y - (0.42 if dos else 0.22), con_unidad(n, "corridas", 0), "nota", ha="left")
        p, q = pos(d0), pos(d1); corte = min(q, hoy); ax.add_patch(Rectangle((p, y - 0.13), max(corte - p, 0.12), 0.26, fc=c, ec="none", zorder=3))
        if q > hoy: ax.add_patch(Rectangle((hoy, y - 0.13), q - hoy, 0.26, fc=T.suave(c, 0.75), ec=c, lw=0.8, ls=(0, (2.5, 2)), zorder=2))
        izq = i > 3; texto(ax, T, p - 0.10 if izq else q + 0.10, y - 0.01, f"{corta(d0)} – {corta(d1)}", "nota", ha="right" if izq else "left", zorder=5, path_effects=borde(T))
        texto(ax, T, xt, y, falta if k == "peores" else fin, "nota", ha="left", ancho=16 - xt - 0.1)


# ------------------------------------------------------------------------------------------------------------------------------------ las tablas

@tabla("qlearning")
def t_qlearning(N):
    q = lambda k: N[f"marco.q.{k}"]; eps = [f"{q(f'eps{i}').valor:g}" for i in range(1, 5)]                          # noqa: E731
    F = [("s", "Cómo está la red: tres tamaños de neuronas por tres de conexiones", f"{q('casillas'):v}"),
         ("a", "Operadores entre los que elige", f"{N['marco.ops']:v}"),
         ("k", "Número de la decisión. Se toma una cada", q("cada")),
         ("p", "Hijos que recibe el elegido, y cada uno de los otros diez", f"{q('parte')} y {q('resto')}"),
         ("L", "Nivel del robot: la mejor red de cada generación, promediada sobre las últimas", q("media")),
         ("G", "Tramos que cuentan para el premio", f"{q('tramos')} ({q('plazo')})"),
         ("γ", "Lo que vale cada tramo respecto del anterior", q("gamma")),
         ("b", "Lo que subían las corridas al azar desde ese mismo nivel, con una recta por tramo", q("azar")),
         ("w", "Lo que pesa la nota aprendida sin mirar la red, que en la fórmula es la Q con un 0 abajo", q("peso")),
         ("", "Decisiones al azar en cada una de las cuatro tandas (épsilon)", f"{', '.join(eps[:3])} y {eps[3]} %"),
         ("", "Entrenamiento: primero al azar, después cada tanda", f"{q('azar'):v} y {q('tanda')}")]
    return Tabla(columnas=["Símbolo", "Qué es", "Valor"], filas=F, alinea="llr", nota=f"Los mismos valores en los tres robots. En el doble péndulo se usaron las tres últimas tandas y en Hopper{' y en Walker2d' if N.hay('gasto.walker.rlqn') else ''}, las cuatro.")


# (clave de referencias.json, qué hicieron, qué encontraron, en qué se diferencia esta tesis). Todo sale de las notas de literatura ya revisadas; {…} son claves del banco.
TRABAJOS = (("loyola2026", "NEAT con redes de pulsos, en control clásico y en clasificación. Afinan los parámetros antes.", "Con neuronas de Izhikevich rinde igual o más que con neuronas más simples.", "Robots de MuJoCo. La mezcla de operadores puede cambiar durante la corrida."),
            ("thierens2005", "Presenta AP, en un problema artificial de cinco operadores.", "Elige el mejor operador más seguido que el método usual de entonces, y se corrige pronto si ese operador cambia.", "AP elige entre once operadores de NEAT, y el premio es el lugar del hijo entre sus hermanos."),
            ("kohl2009", "SNAP-NEAT: AP dentro de NEAT, para elegir entre tres formas de agregar estructura.", "AP sin cambios no alcanzó. Modificado, queda cerca de la mejor forma en cada tarea.", "Los once operadores entran en la mezcla, también los que borran y los que cambian pesos."),
            ("igel2003", "Un AOS sin estado en redes que cambian de forma, para clasificar.", "Rinde más que quedarse con la mezcla uniforme.", "Se compara además con una mezcla afinada, y se parte de mezclas malas."),
            ("fialho2010", "Varios AOS sin estado contra la uniforme y contra la mejor mezcla fija.", "En 24 funciones, tres de ellos, AP incluido, rinden parecido a la uniforme. El que él propone la supera.", "La misma comparación, con redes que cambian de tamaño durante la corrida."),
            ("francesca2011", "¿Afinar antes o ajustar durante la corrida? En un problema de asignación.", "En general gana afinar antes. Con el algoritmo más flojo, a veces gana ajustar.", "La misma pregunta, en NEAT y con tres robots."),
            ("niehaus2001", "Programación genética: tres métodos que ajustan la mezcla contra una sorteada y otra elegida por experiencia.", "En promedio le ganan a la sorteada y compiten con la elegida.", "Las mezclas sorteadas son el punto de partida, no el rival."),
            ("buzdalova2014", "Q-learning para elegir el operador. Agregan a propósito uno que hace daño.", "Con ese operador, el Q-learning tarda 8 % más y elegir al azar, 28 % más.", "Lo malo es la mezcla y no un operador. Se compara con un AOS sin estado."),
            ("handoko2014", "Aprendizaje por refuerzo con una tabla de 12 situaciones, contra tres AOS sin estado. Agregan un operador muy distinto de los demás.", "Con ese operador AP y los otros dos empeoran, y el que aprende por refuerzo aguanta.", "Los operadores son siempre los mismos once. Lo malo es la mezcla de partida."),
            ("jovanovic2026", "Q-learning con tabla en un algoritmo genético, en el problema de la mochila.", "Sus resultados varían 45 % menos entre configuraciones. Con operadores fijos se llega más alto.", "Las mezclas de partida son malas a propósito. La tabla mira el tamaño de la red."),
            ("sharma2019", "Un AOS con estado que usa una red neuronal, entrenado antes con 60 480 corridas.", "No se distingue de los AOS sin estado ya afinados.", "Una tabla de {marco.q.casillas|v} situaciones, entrenada con {gasto.idp.rlqn|v} o {gasto.hopper.rlqn|v} medias corridas por robot."),
            ("chen2019", "RENAS: aprendizaje por refuerzo que mira la red y decide cómo mutarla. Clasifica imágenes.", "Encuentra buenas redes 1.5 a 2 veces más rápido que mutando al azar.", "Es NEAT, las redes controlan robots, y la política es una tabla que se puede leer."),
            ("glickman2000", "Evolucionan los pesos de una red y la tasa de mutación cambia sola.", "La tasa baja casi a cero y la búsqueda se detiene.", "Ningún operador puede quedar en cero: cada uno guarda un mínimo de hijos."),
            ("kennedy1999", "Evolución de programas: cada programa elige el operador según su propia profundidad.", "Ayuda cuando el límite de profundidad es ajustado. Con uno amplio da lo mismo.", "Se mira la red media de la población, y qué operador pedir en cada caso se aprende."),
            ("green2004", "NEAT que, cuando las redes pasan de un tamaño, deja de agregar y sólo borra, hasta que dejan de achicarse.", "Una página web, con tres corridas en un problema: muestra la idea.", "Qué operador conviene no se escribe a mano. Se mide en tres robots."))


@tabla("relacionados")
def t_relacionados(N):
    import re
    R = N.json("evoviz/tesis/referencias.json"); pon = lambda s: re.sub(r"\{([\w.]+)(\|v)?\}", lambda m: f"{N[m[1]]:v}" if m[2] else f"{N[m[1]]}", s)      # noqa: E731
    return Tabla(columnas=["Trabajo", "Qué hicieron", "Qué encontraron", "En qué se diferencia esta tesis"], filas=[(R[k]["corta"], a, b, pon(c)) for k, a, b, c in TRABAJOS], alinea="llll")
