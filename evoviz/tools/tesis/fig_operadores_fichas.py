"""Apoyo, Operadores: el mapa de los once, su uso en el tiempo, su efecto en el nivel, lo que le hacen al hijo y una ficha por operador.

La red de los dibujos es un ejemplo (tres sensores, una neurona oculta, dos motores). Los trazos de la dinámica se calculan con las ecuaciones de la
neurona del controlador (snn-simulator/src/core/neuron.cpp).
"""
from functools import lru_cache

import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Circle, Polygon, Rectangle

from estilo import CHICA, CUERPO, FIJO, GRUPOS, LOS3, METODOS, OPERADORES, ROBOTS, Tabla, alto_de, ancho_texto, ejes, figura, grupo_op, guias, lienzo, nombre_op, num, paneles_robots, tabla, texto

mayuscula = lambda s: s[0].upper() + s[1:]                                                                     # noqa: E731

# ----------------------------------------------------------------------------------------------------------------------- la red de los dibujos

SITIO = {"s1": (0, 0.92), "s2": (0, 0.50), "s3": (0, 0.08), "h": (0.50, 0.30), "m1": (1, 0.72), "m2": (1, 0.22), "nueva": (0.50, 1.04)}
RADIO = {"s": 0.075, "h": 0.10, "m": 0.10, "n": 0.10}
BASE = {("s1", "m1"): 0.85, ("s2", "m1"): 0.70, ("s2", "h"): 0.85, ("h", "m2"): 0.95, ("s3", "m2"): 0.70}
APAGADA, FALTA = (0, (2.6, 2.0)), (0, (0.9, 1.8))


def ejemplo(op: str, despues: bool) -> tuple[dict, dict]:
    """La red antes o después de un operador: {neurona: estado} y {conexión: (peso, signo, estado)}. Estados: base; cambia, en color; apagada, en color y
    cortada; falta, ya no está."""
    n, c = dict.fromkeys(("s1", "s2", "s3", "h", "m1", "m2"), "base"), {k: (w, 1, "base") for k, w in BASE.items()}
    a = ("s1", "m1")
    if op == "perturb_w": c = {k: (w, 1, "cambia") for k, w in zip(c, (0.35, 1.75, 1.45, 0.45, 1.55) if despues else BASE.values())}
    elif op == "reassign_w": c[a] = (2.0 if despues else 0.55, 1, "cambia")
    elif op == "add_conn" and despues: c["s1", "m2"] = (1.1, 1, "cambia")
    elif op == "del_conn": c["s2", "m1"] = (1.0, 1, "falta" if despues else "cambia")
    elif op == "toggle": c[a] = (1.1, 1, "apagada" if despues else "cambia")
    elif op == "flip_polarity": c[a] = (1.1, -1 if despues else 1, "cambia")
    elif op == "add_node":
        c[a] = (1.1, 1, "apagada" if despues else "cambia")
        if despues: n["nueva"] = "cambia"; c["s1", "nueva"] = (1.3, 1, "cambia"); c["nueva", "m1"] = (1.1, 1, "cambia")
    elif op == "del_node":
        q = "falta" if despues else "cambia"; n["h"] = q; c["s2", "h"], c["h", "m2"] = (1.0, 1, q), (1.0, 1, q)
    return n, c


def une(ax, p, q, rp, rq, peso, color, signo=1, guiones=None, k=1.0, z=3):
    """Una conexión: el grosor es el peso; termina en punta si excita y en barra si frena."""
    p, q = np.array(p, float), np.array(q, float); u = (q - p) / np.hypot(*(q - p)); t = np.array([-u[1], u[0]]); lw = (0.35 + 1.05 * peso) * k
    a, b = p + u * (rp + 0.02 * k), q - u * (rq + (0.035 if signo > 0 else 0.075) * k); largo, medio = (0.115 + 0.012 * peso) * k, (0.052 + 0.014 * peso) * k
    if signo > 0 and not guiones: ax.add_patch(Polygon([b, b - u * largo + t * medio, b - u * largo - t * medio], color=color, lw=0, zorder=z + 0.1)); b = b - u * largo * 0.8
    elif signo < 0: ax.plot(*zip(b + t * 0.125 * k, b - t * 0.125 * k), color=color, lw=1.9 * k, solid_capstyle="butt", zorder=z + 0.1)
    ax.plot(*zip(a, b), color=color, lw=lw, ls=guiones or "-", solid_capstyle="butt", dash_capstyle="butt", zorder=z)


def quieto(T) -> str: return T.elige("#b4bdc8", "#4b5d7a")                                                     # lo que el operador no toca


def red(ax, T, x, y, ancho, alto, op, despues, k=1.0) -> dict:
    """La red de ejemplo en esa caja (cm). k agranda neuronas y conexiones. Devuelve dónde quedó cada neurona."""
    n, c = ejemplo(op, despues); vivo = T.op[op]; tenue = T.suave(vivo, 0.35); P = {i: (x + ancho * SITIO[i][0], y + alto * SITIO[i][1]) for i in n}
    for (i, j), (w, signo, q) in c.items():
        une(ax, P[i], P[j], RADIO[i[0]] * k, RADIO[j[0]] * k, w if q != "falta" else 0.35, {"base": quieto(T), "falta": tenue}.get(q, vivo), signo, {"apagada": APAGADA, "falta": FALTA}.get(q), k, 3 + (q != "base"))
    for i, q in n.items():
        r = RADIO[i[0]] * k
        if q == "falta": ax.add_patch(Circle(P[i], r, fc=T.superficie, ec=tenue, lw=0.8 * k, ls=(0, (1.2, 1.4)), zorder=6))
        else: ax.add_patch(Circle(P[i], r, fc=vivo if q == "cambia" else T.tinta3, lw=0, zorder=6))
    return P


# ------------------------------------------------------------------------------------------------------------------------- la neurona que dispara

TIPOS = {"RS": (0.02, 0.2, -65, 8), "CH": (0.02, 0.2, -50, 2)}                    # disparo parejo y a ráfagas: (a, b, c, d)
MS = {"neuron_type": 250, "i_offset": 250, "tau": 75}                             # cuánto tiempo muestra cada trazo
ENTRA, BASES, TAUS = 3.0, (0.0, 1.5), (5, 9)                                      # cambios que el operador hace de una vez: la corriente que ya le llega y la base, antes y después; la constante, en ms


@lru_cache(None)
def potencial(tipo: str, entra: float, ms: int) -> np.ndarray:
    """El potencial de una neurona con una corriente constante, milisegundo a milisegundo: la misma cuenta de neuron.cpp."""
    a, b, c, d = TIPOS[tipo]; v, u, V = c, b * c, []
    for _ in range(ms):
        for _ in range(2): v += (0.04 * v * v + 5 * v + 140 - u + entra) / 2; u += a * (b * v - u) / 2
        V.append(min(v, 30.0))
        if v >= 30: v = c; u += d
    return np.array(V)


def corriente(tau: float, llegan=(8, 26, 44), ms: int = MS["tau"]) -> np.ndarray:
    """La corriente que dejan esos pulsos al llegar, si se apaga con esa constante de tiempo."""
    t = np.arange(ms * 4) / 4; return sum(np.where(t >= p, np.exp(-(t - p) / tau), 0) for p in llegan)


def traza(ax, T, x, y, ancho, alto, op, despues, k=1.0) -> tuple:
    """La neurona y lo que hace en el tiempo, antes o después del cambio. Devuelve dónde empieza el trazo y cuánto mide un milisegundo."""
    color, r = T.op[op] if despues else T.tinta3, 0.13 * k
    ax.add_patch(Circle((x + r, y + alto / 2), r, fc=color, lw=0, zorder=6)); x0, w = x + 2 * r + 0.12 * k, ancho - 2 * r - 0.12 * k
    if op == "tau": s = corriente(TAUS[despues]) / 1.6
    elif op == "i_offset": s = (potencial("RS", ENTRA + BASES[despues], MS[op]) + 80) / 110
    else: s = (potencial("CH" if despues else "RS", 10.0, MS[op]) + 80) / 110
    xs = x0 + w * np.linspace(0, 1, len(s)); ys = y + alto * np.clip(s, 0, 1.1)
    if op == "tau": ax.fill_between(xs, y, ys, color=T.suave(color, 0.70), lw=0, zorder=3)
    ax.plot(xs, ys, color=color, lw=0.9 * k, solid_joinstyle="round", zorder=4)
    return x0, w / MS[op]


# ----------------------------------------------------------------------------------------------------------------------------------- op_mapa

QUE_HACE = {
    "perturb_w": "Suma un número al azar a casi todos los pesos.", "reassign_w": "Sortea de nuevo el peso de una sola conexión.",
    "add_conn": "Une dos neuronas que no estaban unidas.", "del_conn": "Quita una conexión.", "toggle": "Apaga una conexión sin borrarla, o prende una apagada.",
    "add_node": "Parte una conexión en dos con una neurona en medio. La vieja se apaga.", "del_node": "Quita una neurona oculta con todas sus conexiones.",
    "flip_polarity": "Una conexión que excitaba pasa a frenar, o al revés.",
    "neuron_type": "Cambia el patrón con que dispara una neurona.", "i_offset": "Cambia la corriente fija que recibe una neurona.", "tau": "Cambia cuánto dura el efecto de cada pulso que recibe una neurona."}
FILAS_MAPA = (("", "perturb_w", "reassign_w"), ("add_conn", "del_conn", "toggle"), ("add_node", "del_node", "flip_polarity"), ("neuron_type", "i_offset", "tau"))
CELDAS = {o: (f, c) for f, fila in enumerate(FILAS_MAPA) for c, o in enumerate(fila) if o}
IDA_Y_VUELTA = ("toggle", "flip_polarity")                                         # el mismo operador hace el cambio contrario


def pasa_a(ax, T, desde, hasta, op, k=1.0):
    """La flecha entre el antes y el después; con dos puntas si el operador hace también el cambio contrario."""
    ax.annotate("", hasta, desde, arrowprops=dict(arrowstyle=("<|-|>" if op in IDA_Y_VUELTA else "-|>") + ",head_length=0.34,head_width=0.17", color=T.tinta2, lw=1.0 * k, shrinkA=0, shrinkB=0))


def como_se_lee(ax, T, x, y, w):
    """La celda que explica los dibujos."""
    linea = T.elige("#8d98a6", "#6a7c99")
    ax.plot([x, x + w], [y - 0.20] * 2, color=T.linea2, lw=0.6); texto(ax, T, x, y, "Cómo se lee", "nota", ha="left", va="center_baseline")
    texto(ax, T, x, y - 0.42, "Antes y después. En color, lo que cambia.", "nota", ha="left", va="top")
    P = {k: (x + 0.55 + 3.6 * a, y - 1.80 + 0.88 * b) for k, (a, b) in SITIO.items() if k != "nueva"}
    for (i, j), p in BASE.items(): une(ax, P[i], P[j], RADIO[i[0]], RADIO[j[0]], p, quieto(T))
    for i, p in P.items(): ax.add_patch(Circle(p, RADIO[i[0]], fc=T.tinta3, lw=0, zorder=6))
    for i, s in (("s1", "sensores"), ("h", "neurona oculta"), ("m1", "motores")): texto(ax, T, P[i][0], y - 2.05, s, "nota", va="center_baseline", fontsize=7.5)
    for i, (s, (peso, signo, guiones)) in enumerate({"excita": (0.8, 1, None), "frena": (0.8, -1, None), "con más peso": (2.0, 1, None), "apagada": (0.8, 1, APAGADA)}.items()):
        a, b = x + 0.02 + (i % 2) * 2.85, y - 2.45 - (i // 2) * 0.37
        une(ax, (a, b), (a + 0.72, b), 0, 0, peso, linea, signo, guiones); texto(ax, T, a + 0.86, b, s, "nota", ha="left", va="center_baseline")


@figura("op_mapa", alto=13.55)
def op_mapa(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); w, sep, h, arriba = 5.0, 0.45, 3.45, 0.22; ancho, alto, entre, k = 1.86, 1.34, 1.02, 1.08
    X = lambda c: 0.05 + c * (w + sep)                                                                       # noqa: E731
    Y = lambda f: H - arriba - f * h                                                                         # noqa: E731
    como_se_lee(ax, T, X(0), Y(0), w)
    for g in GRUPOS:
        ops = [o for o in OPERADORES if grupo_op(o) == g]; f, c0 = CELDAS[ops[0]]; c1 = CELDAS[ops[-1]][1]
        ax.plot([X(c0), X(c1) + w], [Y(f) - 0.20] * 2, color=T.grupo[g], lw=1.6, solid_capstyle="butt"); texto(ax, T, X(c0), Y(f), g.capitalize(), "nota", ha="left", va="center_baseline")
    for o, (f, c) in CELDAS.items():
        x, y = X(c), Y(f); x0, y0 = x + 0.09, y - 3.00; m = x0 + ancho + entre / 2 + 0.03
        texto(ax, T, x, y - 0.54, mayuscula(nombre_op(o)), "fuerte", ha="left", va="center_baseline"); texto(ax, T, x, y - 0.77, QUE_HACE[o], "nota", ha="left", va="top", ancho=w)
        for i in (0, 1):
            if grupo_op(o) == "dinámica": traza(ax, T, x0 + i * (ancho + entre) - 0.05, y0 + 0.10 * alto, ancho + 0.15, 0.78 * alto, o, bool(i), k)
            else: red(ax, T, x0 + i * (ancho + entre), y0, ancho, alto, o, bool(i), k)
        pasa_a(ax, T, (m - 0.28, y0 + alto / 2), (m + 0.28, y0 + alto / 2), o, k)


@tabla("op_mapa")
def t_op_mapa(N):
    v = lambda k: f"{N['opc.' + k]:v}"                                                                         # noqa: E731
    cuanto = {
        "perturb_w": (f"A cada conexión, con {v('perturb_fraction')} % de probabilidad, le suma un número al azar de desvío {v('w_sigma')}. El peso queda entre 0 y {v('w_max')}", "Si no hay conexiones"),
        "reassign_w": (f"Una conexión recibe un peso nuevo, entre 0 y {v('w_max')}", "Si no hay conexiones"),
        "add_conn": (f"Peso entre 0 y {v('w_init_max')}. Excita con {v('p_excitatory')} % de probabilidad; si no, frena", "Si ya están todas unidas"),
        "del_conn": ("Una al azar, prendida o apagada", "Si queda una sola"),
        "toggle": ("Una al azar. Guarda su peso y su signo", "Si no hay conexiones"),
        "add_node": (f"La conexión que entra lleva peso {v('add_node_in_weight')}; la que sale, el peso y el signo de la vieja", f"Si no hay conexiones prendidas o ya hay {v('max_hidden')} ocultas"),
        "del_node": ("Una oculta al azar, con todas sus conexiones", "Si no hay ocultas"),
        "flip_polarity": ("Una conexión al azar. Conserva su peso", "Si no hay conexiones"),
        "neuron_type": ("Una neurona oculta o de motor pasa a otro de los seis tipos", None),
        "i_offset": (f"Suma un número al azar de desvío {v('i_offset_sigma')}. Queda entre {v('i_offset_min')} y {v('i_offset_max')}", None),
        "tau": (f"Se multiplica por un factor al azar, casi siempre entre 0.5 y 2. Queda entre {v('tau_min')} y {v('tau_max')} ms", None)}
    return Tabla(columnas=["Grupo", "Operador", "De cuánto es el cambio", "Cuándo no se puede", "Tasa estándar"], alinea="llllr",
                 filas=[[grupo_op(o).capitalize() if o == next(p for p in OPERADORES if grupo_op(p) == grupo_op(o)) else "", mayuscula(nombre_op(o)), *cuanto[o], f"{N['op.idp.estandar.' + o]:v}"] for o in OPERADORES],
                 nota="Tasa estándar: de cada 100 hijos, cuántos pide la mezcla fija con que se usa NEAT en esta tesis sin afinarlo. En la mezcla uniforme, a cada operador le tocan 9.")


# --------------------------------------------------------------------------------------------------------------------------------- op_tiempo

def tono(T, op: str) -> str:
    """El color del grupo, más suave para el segundo y el tercero del grupo: en una figura con los once se distinguen dentro del grupo."""
    g = [o for o in OPERADORES if grupo_op(o) == grupo_op(op)]
    if grupo_op(op) == "neuronas": g = ["del_node", "add_node"]
    return T.suave(T.op[op], (0.0, 0.40, 0.66)[g.index(op)])


def encabezado(ax, T, x0, x1, y, s, derecha=""):
    """Un título de sección con su raya, como en el reparto de operadores."""
    texto(ax, T, x0, y, s, "fuerte", ha="left", va="center_baseline"); ax.plot([x0, x1], [y - 0.26] * 2, color=T.linea2, lw=0.6, solid_capstyle="butt")
    if derecha: texto(ax, T, x1, y, derecha, "nota", ha="right", va="center_baseline")


@figura("op_tiempo", alto=9.7)
def op_tiempo(fig, T, N):
    d = N.csv("evoviz/tesis/datos/op_tiempo.csv"); d = d[d.gen > 0]; ops = list(OPERADORES); color = [tono(T, o) for o in ops]; b = ops.index("del_node")
    H, abajo, tiras, medio, arriba = alto_de(fig), 0.48, 2.10, 0.66, 1.12; alto = H - abajo - tiras - medio - arriba; fin0, ini, fin, sep = 4.25, 4.65, 15.95, 0.45; ancho = (fin - ini - 2 * sep) / 3; y1 = abajo + tiras + medio
    L = lienzo(fig); encabezado(L, T, 0.05, fin0, H - 0.22, "Mezcla fija"); encabezado(L, T, ini, fin, H - 0.22, "AOS sin estado", "de cada 100 hijos, cuántos pide con cada operador")
    texto(L, T, 0.05, H - 0.86, "Uniforme, en cualquier generación", "nota", ha="left", va="center_baseline")
    # la mezcla fija: once bandas iguales con el nombre de cada operador adentro; hace de leyenda
    ax = ejes(fig, 0.05, y1, fin0 - 0.05, alto); ax.set_xlim(0, 1); ax.set_ylim(11, 0); ax.set_axis_off()
    for k, o in enumerate(ops):
        ax.axhspan(k + 0.03, k + 0.97, color=color[k], lw=0); c = T.sobre(color[k]); ax.text(0.025, k + 0.5, nombre_op(o), fontsize=CHICA, color=c, va="center_baseline")
        ax.text(0.975, k + 0.5, num(N["op.idp.uniforme." + o].valor, 0), fontsize=CHICA, color=c, ha="right", va="center_baseline")
    texto(L, T, 0.05, abajo + tiras - 0.05, "Cada fila es una corrida. El color es el del operador que más pide en ese momento: se lleva cerca de 80 de cada 100 hijos.", "nota", ha="left", va="top", ancho=4.1, linespacing=1.3)
    texto(L, T, fin0, abajo - 0.27, "generación", "nota", ha="right", va="center_baseline")
    for k3, r in enumerate(LOS3):
        x = ini + k3 * (ancho + sep); q = d[d.robot == r]; texto(L, T, x, H - 0.86, ROBOTS[r].nombre, "cuerpo", ha="left", va="center_baseline")
        # el promedio de las corridas en tramos de 750 generaciones; en la generación 0 parte de la uniforme
        Y = q.groupby((q.gen - 1) // 750)[ops].mean().to_numpy().T; Y = np.c_[np.full(11, 100 / 11), Y[:, 0], Y, Y[:, -1]]; t = np.r_[0, 150, np.arange(10) * 750 + 375, 7500]
        ax = ejes(fig, x, y1, ancho, alto); ax.stackplot(t, Y, colors=color, lw=0.5, edgecolor=T.superficie); ax.set_xlim(0, 7500); ax.set_ylim(100, 0); ax.set_axis_off()
        borde0, borde1 = Y[:b].sum(0)[3:-2], Y[:b + 1].sum(0)[3:-2]
        ax.text(3750, (borde0.max() + borde1.min()) / 2, f"borrar neurona  {N[f'op.{r}.ap.del_node']:v}", fontsize=CUERPO, fontweight="semibold", color=T.sobre(color[b]), ha="center", va="center_baseline")
        M = np.array(sorted((g[ops].to_numpy().argmax(1) for _, g in q.groupby("semilla")), key=lambda m: -(m == b).mean())); ax = ejes(fig, x, abajo, ancho, tiras)
        ax.imshow(M, cmap=ListedColormap(color), vmin=-0.5, vmax=10.5, aspect="auto", extent=(0, 7500, 10, 0), interpolation="nearest")
        for j in range(1, 10): ax.axhline(j, color=T.superficie, lw=1.0)
        ax.set_ylim(10, 0); ax.set_xlim(0, 7500); ax.set_axis_off(); texto(L, T, x, abajo + tiras + 0.24, "lo que más pide, por corrida", "nota", ha="left", va="center_baseline")
        for v, h, u in ((0, "left", 0), (3750, "center", 0.5), (7500, "right", 1)): texto(L, T, x + u * ancho, abajo - 0.27, num(v, 0), "nota", ha=h, va="center_baseline")


@tabla("op_tiempo")
def t_op_tiempo(N):
    v = lambda r, k: f"{N[f'opt.{r}.{k}']:v}"                                                                  # noqa: E731
    return Tabla(columnas=["Robot", "Borrar neurona es lo más pedido", "Según la corrida", "Cambia el más pedido", "Operadores que llegan a serlo", "Pide borrar neurona al principio", "Al final"], alinea="lrrrrrr",
                 filas=[[ROBOTS[r].nombre, v(r, "del_node"), f"{v(r, 'menos')} a {v(r, 'mas')}", v(r, "cambia"), v(r, "distintos"), v(r, "principio"), v(r, "final")] for r in LOS3],
                 nota="La mezcla se anota 50 veces por corrida, cada 150 generaciones. Las tres primeras columnas de números, de cada 100 anotaciones; cambia cuando el más pedido no es el de la anotación anterior. Operadores: cuántos distintos, en promedio por corrida. Al principio y al final: de cada 100 hijos de las primeras y de las últimas 1500 generaciones.")


# --------------------------------------------------------------------------------------------------------------------------------- op_efecto

ESCALA = {"idp": (9, (-8, -4, 0, 4, 8)), "hopper": (2, (-2, -1, 0, 1, 2)), "walker": (2, (-2, -1, 0, 1, 2))}           # el eje del efecto en cada robot


def mas(x, dec=1) -> str:
    """El número con su signo, también si sube."""
    s = num(x, dec); return s if s.startswith("−") or not float(s.replace(",", ".")) else "+" + s


def firme(v) -> bool: return v.ic[0] > 0 or v.ic[1] < 0                                                         # el intervalo deja fuera el cero


def efecto(ax, T, N, r, o, y, ms=5.6):
    """El efecto de un operador en un robot: punto lleno si su intervalo deja fuera el cero."""
    v = N[f"opef.{r}.{o}"]; c = T.op[o]
    ax.plot(v.ic, [y, y], color=c, lw=1.4, solid_capstyle="butt", zorder=4); ax.plot([v.valor], [y], "o", ms=ms, mfc=c if firme(v) else T.superficie, mec=c, mew=1.3, zorder=5)


@figura("op_efecto", alto=8.7)
def op_efecto(fig, T, N):
    orden = sorted(OPERADORES, key=lambda o: -sum(N[f"opef.{r}.{o}"].valor / ESCALA[r][0] for r in LOS3)); H, izq, arriba, abajo = alto_de(fig), 4.35, 1.45, 0.95
    L = lienzo(fig); P = paneles_robots(fig, T, izq=izq, der=0.30, sep=0.72, arriba=arriba, abajo=abajo, unidad=False); alto = (H - arriba - abajo) / 11.2; sitio = lambda y: H - arriba - (y + 0.6) * alto   # noqa: E731
    k = orden.index("add_node"); L.add_patch(Rectangle((0.05, sitio(k) - 0.5 * alto), 15.90, alto, fc=T.elige("#eef1f5", "#182234"), lw=0, zorder=0))
    for y, o in enumerate(orden): texto(L, T, izq - 0.25, sitio(y), nombre_op(o), "fuerte" if o == "add_node" else "cuerpo", ha="right", va="center_baseline")
    for r, ax in P.items():
        tope, marcas = ESCALA[r]; ax.set_xlim(-tope, tope); ax.set_ylim(10.6, -0.6); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
        guias(ax, T); ax.set_xticks(marcas, [mas(m, 0) for m in marcas]); ax.axvline(0, color=T.tinta2, lw=0.9, zorder=3)
        for y, o in enumerate(orden): efecto(ax, T, N, r, o, y)
        for x, h, s in ((0, "left", "baja"), (0.5, "center", "segundos" if r == "idp" else "metros"), (1, "right", "sube")): ax.text(x, -0.72 / (H - arriba - abajo), s, transform=ax.transAxes, fontsize=CHICA, color=T.tinta2, ha=h, va="center_baseline")
    texto(L, T, 0.05, H - 0.24, "Cuánto cambia el nivel si un operador recibe 10 de cada 100 hijos más", "nota", ha="left", va="center_baseline"); x = 15.70
    for lleno, s in ((False, "lo incluye"), (True, "el intervalo deja fuera el cero")):
        x -= ancho_texto(s, CHICA); texto(L, T, x, H - 0.24, s, "nota", ha="left", va="center_baseline"); L.plot([x - 0.20], [H - 0.24], "o", ms=5.6, mfc=T.tinta2 if lleno else T.superficie, mec=T.tinta2, mew=1.3); x -= 0.75


@tabla("op_efecto")
def t_op_efecto(N):
    celda = lambda v: f"{mas(v.valor, v.dec)} {v.texto_ic}" + (" *" if firme(v) else "")                       # noqa: E731
    return Tabla(columnas=["Operador", *(f"{ROBOTS[r].nombre} ({ROBOTS[r].unidad})" for r in LOS3)], filas=[[mayuscula(nombre_op(o)), *(celda(N[f"opef.{r}.{o}"]) for r in LOS3)] for o in OPERADORES],
                 nota="Entre corchetes, el intervalo de 95 %. Con asterisco, los que dejan fuera el cero.")


# ----------------------------------------------------------------------------------------------------------------------------------- op_hijo

PARTES = {"pierde": "pierde más de un quinto", "algo": "un poco peor", "igual": "igual que su padre", "mejor": "mejor"}


def tintes(T) -> dict: return {"pierde": T.elige("#46515f", "#8c9bb0"), "algo": T.elige("#aab4c0", "#46566f"), "igual": T.elige("#e6eaef", "#1d2838"), "mejor": T.verde}


@figura("op_hijo", alto=8.9)
def op_hijo(fig, T, N):
    orden = sorted(OPERADORES, key=lambda o: sum(N[f"oph.{r}.{o}.pierde"].valor for r in LOS3)); H, izq, tinte = alto_de(fig), 4.35, tintes(T)
    L = lienzo(fig); P = paneles_robots(fig, T, izq=izq, der=0.05, sep=0.45, arriba=1.45, abajo=0.05, unidad=False); x = izq
    texto(L, T, izq - 0.20, H - 0.24, "de cada 100 hijos", "nota", ha="right", va="center_baseline")
    for q, s in PARTES.items(): L.add_patch(Rectangle((x, H - 0.36), 0.24, 0.24, fc=tinte[q], lw=0)); texto(L, T, x + 0.34, H - 0.24, s, "nota", ha="left", va="center_baseline"); x += 0.34 + ancho_texto(s, CHICA) + 0.50
    for r, ax in P.items():
        ax.set_xlim(0, 100); ax.set_ylim(10.5, -0.5); [s.set_visible(False) for s in ax.spines.values()]; ax.set_xticks([])
        for y, o in enumerate(orden):
            x = 0.0
            for q in PARTES:
                v = N[f"oph.{r}.{o}.{q}"].valor; ax.barh(y, max(0, v - 0.7), left=x + 0.35, height=0.66, color=tinte[q], zorder=3)
                if q in ("pierde", "mejor") and v >= 10.5: ax.text(x + v / 2, y, num(v, 0), fontsize=CHICA, color=T.sobre(tinte[q]), ha="center", va="center_baseline", zorder=5)   # sólo las dos puntas llevan número (el resto está en la tabla); bajo 11 no cabe
                x += v
        ax.set_yticks(range(11), [nombre_op(o) for o in orden] if r == "idp" else [""] * 11); ax.tick_params(axis="y", length=0, pad=6)


@tabla("op_hijo")
def t_op_hijo(N):
    v = lambda r, o: " · ".join(f"{N[f'oph.{r}.{o}.{q}']:v}" for q in ("igual", "mejor", "peor", "pierde"))      # noqa: E731
    return Tabla(columnas=["Operador", *(ROBOTS[r].nombre for r in LOS3)], filas=[[mayuscula(nombre_op(o)), *(v(r, o) for r in LOS3)] for o in OPERADORES],
                 nota="De cada 100 hijos: iguales a su padre · mejores · peores · y de esos peores, los que pierden más de un quinto.")


# ---------------------------------------------------------------------------------------------------------------- una ficha por operador

DICE = {                                                                           # qué se ve en el dibujo de antes y en el de después
    "perturb_w": ("", "casi todos los pesos se corren"), "reassign_w": ("", "esa conexión, con otro peso"), "add_conn": ("", "hay una conexión más"),
    "del_conn": ("", "esa conexión ya no está"), "toggle": ("", "sigue ahí, pero apagada"), "add_node": ("", "una neurona en medio"),
    "del_node": ("", "se fue con sus conexiones"), "flip_polarity": ("", "la misma, pero ahora frena"),
    "neuron_type": ("dispara parejo", "dispara a ráfagas"), "i_offset": tuple(f"corriente base {num(b, 1 if b else 0)}" for b in BASES), "tau": tuple(f"constante de {t} ms" for t in TAUS)}
PIDEN = ("estandar", "uniforme", "optuna", "ap", "rlqn")


def antes_y_despues(ax, T, op, x, w, y):
    """A la izquierda de la ficha: la red antes y, debajo, después."""
    din, ancho, alto, k = grupo_op(op) == "dinámica", 3.5, 1.72, 1.5
    for i, (titulo, dice) in enumerate(zip(("Antes", "Después"), DICE[op])):
        yy = y - i * 3.42; texto(ax, T, x, yy, titulo, "fuerte", ha="left", va="center_baseline")
        if dice: texto(ax, T, x + ancho_texto(titulo, CUERPO, "semibold") + 0.16, yy, dice, "nota", ha="left", va="center_baseline")
        if din: x0, ms = traza(ax, T, x + 0.1, yy - 2.10, w - 0.5, 1.45, op, bool(i), k)
        else: P = red(ax, T, x + 0.55, yy - 2.34, ancho, alto, op, bool(i), k)
    if din:
        t = 50 if op != "tau" else 20; yb = y - 3.42 - 2.42; ax.plot([x0, x0 + t * ms], [yb, yb], color=T.tinta2, lw=1.2, solid_capstyle="butt"); texto(ax, T, x0 + t * ms + 0.12, yb, f"{t}{FIJO}ms", "nota", ha="left", va="center_baseline")
    else:
        for i, s in (("s1", "sensores"), ("h", "oculta"), ("m1", "motores")): texto(ax, T, P[i][0], y - 3.42 - 2.72, s, "nota", va="center_baseline", fontsize=7.5, color=T.tinta3)
        if op == "add_node": texto(ax, T, P["s1"][0] + 0.27 * ancho, P["s1"][1] - 0.215 * alto, "apagada", "nota", va="center_baseline", fontsize=7.5)
    xm = x + 0.55 + ancho / 2; pasa_a(ax, T, (xm, y - 2.52), (xm, y - 3.02), op, 1.1)


def ficha(op):
    def dibuja(fig, T, N):
        L = lienzo(fig); H = alto_de(fig); antes_y_despues(L, T, op, 0.05, 5.0, H - 0.22)
        x0, fin, rot, sep = 5.75, 15.95, 2.42, 0.42; ancho = (fin - x0 - rot - 2 * sep) / 3; X = [x0 + rot + k * (ancho + sep) for k in range(3)]; tope, paso = 80, 0.47
        y = H - 0.22; encabezado(L, T, x0, fin, y, "Cuánto lo pide cada método", "de cada 100 hijos")
        for r, x in zip(LOS3, X): texto(L, T, x, y - 0.58, ROBOTS[r].nombre, "nota", ha="left", va="center_baseline")
        for i, m in enumerate(PIDEN):
            yy = y - 1.04 - i * paso; texto(L, T, x0 + rot - 0.16, yy, METODOS[m].corto, "nota", ha="right", va="center_baseline")
            for r, x in zip(LOS3, X):
                v = N[f"op.{r}.{m}.{op}"]
                if not v.hay: texto(L, T, x + 0.10, yy, "pendiente", "tenue", ha="left", va="center_baseline"); continue
                largo = v.valor / tope * (ancho - 0.42); L.add_patch(Rectangle((x, yy - 0.15), largo, 0.30, fc=T.met[m], lw=0, zorder=3)); texto(L, T, x + largo + 0.09, yy, "<1" if f"{v:v}" == "0" and v.valor > 0 else f"{v:v}", "nota", ha="left", va="center_baseline", color=T.tinta)
        for x in X: L.plot([x, x], [y - 1.04 + 0.23, y - 1.04 - 4 * paso - 0.23], color=T.linea2, lw=0.6, zorder=4)
        y2 = y - 3.98; encabezado(L, T, x0, fin, y2, "Cuánto cambia el nivel del robot", "con 10 de cada 100 hijos más")
        for r, x in zip(LOS3, X):
            v = N[f"opef.{r}.{op}"]; escala = ESCALA[r][0]; ax = ejes(fig, x, y2 - 2.32, ancho, 0.80); ax.set_xlim(-escala, escala); ax.set_ylim(-1, 1); ax.set_axis_off()
            texto(L, T, x, y2 - 0.60, f"{mas(v.valor, v.dec)}{FIJO}{v.unidad}", "fuerte" if firme(v) else "cuerpo", ha="left", va="center_baseline"); texto(L, T, x, y2 - 0.98, v.texto_ic, "nota", ha="left", va="center_baseline")
            ax.plot([-escala, escala], [0, 0], color=T.linea, lw=0.8, zorder=1); ax.plot([0, 0], [-0.9, 0.9], color=T.tinta2, lw=0.9, zorder=2)
            for o in OPERADORES:
                if o != op: ax.plot([N[f"opef.{r}.{o}"].valor] * 2, [-0.34, 0.34], color=quieto(T), lw=1.1, zorder=3, solid_capstyle="butt")
            efecto(ax, T, N, r, op, 0, 6.2)
        texto(L, T, x0 + rot - 0.16, y2 - 1.92, "los otros diez,\nen gris", "nota", ha="right", va="center")
        for x in X: texto(L, T, x, y2 - 2.50, "baja", "nota", ha="left", va="center_baseline"); texto(L, T, x + ancho, y2 - 2.50, "sube", "nota", ha="right", va="center_baseline")
    return dibuja


for _o in OPERADORES: figura(f"op_{_o}", alto=6.95)(ficha(_o))
