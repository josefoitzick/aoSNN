"""Capítulo 6, AOS con estado: las figuras y las tablas del Q-learning tabular. Las de peores10 están en fig_con_estado.py."""
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle

from estilo import (CHICA, LOS3, METODOS, ORDEN_DATOS, ROBOTS, Tabla, alto_de, ancho_texto, borde, caja, codo, ejes, eje_robot, eje_valor, figura, flecha, grupo_op, lienzo, nombre_op, num, punto, tabla, texto, titulo_panel)
from numeros_con_estado_q import LLEGA, apoyo_de, por_mezcla, tabla_de, visitas_de

# ----------------------------------------------------------------------------------------------- la rejilla de 3 × 3 casillas que comparten q_tabla y q_operadores

IZQ, ANCHO, ALTO, SEP = 2.62, 1.39, 1.22, 0.40                                    # cm: el margen con los nombres de las filas, una casilla y lo que separa dos robots
FILAS = ("como al comenzar", "hasta el triple", "más del triple")                 # neuronas: hasta 1.25 veces las iniciales, hasta 3, más
COLUMNAS = ("hasta la\nmitad", "algo\nmenos", "casi todas\no más")                # conexiones: hasta 0.5 veces las iniciales, hasta 0.9, más
CUANTOS = ("", "Un solo operador, siempre", "Dos operadores, según la red", "Tres operadores, según la red", *(f"{n} operadores" for n in ("Cuatro", "Cinco", "Seis", "Siete", "Ocho", "Nueve")))


def rejilla(ax, T, arriba: float, debajo) -> dict:
    """Los tres robots, cada uno con sus 9 casillas: filas, neuronas; columnas, conexiones. debajo(robot): lo que se lee bajo su nombre. Devuelve {robot: (x, y)}, la esquina de arriba a la izquierda."""
    y = arriba - 2.02; sale = {}
    texto(ax, T, IZQ - 0.16, y + 0.12, "Neuronas", "fuerte", ha="right", va="bottom")
    for k, s in enumerate(FILAS): texto(ax, T, IZQ - 0.16, y - (k + 0.5) * ALTO, s, "nota", ha="right", va="center_baseline")
    for k, r in enumerate(LOS3):
        x = IZQ + k * (3 * ANCHO + SEP); sale[r] = (x, y)
        texto(ax, T, x + 0.03, arriba - 0.22, ROBOTS[r].nombre, "titulo", ha="left"); texto(ax, T, x + 0.03, arriba - 0.66, debajo(r), "nota", ha="left")
        texto(ax, T, x + 1.5 * ANCHO, arriba - 1.14, "Conexiones", "fuerte")
        for j, s in enumerate(COLUMNAS): texto(ax, T, x + (j + 0.5) * ANCHO, y + 0.12, s, "nota", va="bottom", linespacing=1.1)
    return sale


def casilla(ax, x, y, filas=1, columnas=1, **kw):
    """El rectángulo de una casilla (o de varias), con (x, y) en su esquina de arriba a la izquierda."""
    ax.add_patch(Rectangle((x + 0.03, y - filas * ALTO + 0.03), columnas * ANCHO - 0.06, filas * ALTO - 0.06, **{"fc": "none", "zorder": 2, **kw}))


def en_casilla(o: str) -> str:
    """El nombre del operador en dos líneas que caben en una casilla."""
    return {"toggle": "apagar o\nprender", "neuron_type": "tipo de\nneurona"}.get(o) or nombre_op(o).replace(" ", "\n", 1)


def tonos(T, usa: dict) -> dict:
    """El color de cada operador que se pide, el mismo en los tres robots. Si hay dos del mismo grupo, el que se pide menos va más suave: si no, sus círculos no se distinguen."""
    C, van = {}, {}
    for o in sorted((o for o in usa if o), key=lambda o: -usa[o]): k = van.get(grupo_op(o), 0); van[grupo_op(o)] = k + 1; C[o] = T.suave(T.op[o], (0.0, 0.40, 0.66)[k]) if k else T.op[o]
    return C


def cortada(T): return dict(ec=T.linea2, lw=0.7, ls=(0, (2.6, 2.2)))


def pendiente(ax, T, r, x, y):
    casilla(ax, x, y, 3, 3, **cortada(T)); texto(ax, T, x + 1.5 * ANCHO, y - 1.5 * ALTO, f"pendiente:\n{LLEGA[r]}", "tenue")


@figura("q_tabla", alto=7.5)
def q_tabla(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig)
    for r, (x0, y0) in rejilla(ax, T, H - 0.04, lambda r: "se está entrenando" if tabla_de(N, r) is None else f"hecha con {N[f'qtab.{r}.corridas']}" if N[f"qtab.{r}.corridas"].hay else "").items():
        pide, apoyo = tabla_de(N, r), apoyo_de(N, r)
        if pide is None: pendiente(ax, T, r, x0, y0); continue
        for c in range(9):
            x, y = x0 + c % 3 * ANCHO, y0 - c // 3 * ALTO; n = apoyo[c] if apoyo else None
            if n == 0: casilla(ax, x, y, **cortada(T)); texto(ax, T, x + ANCHO / 2, y - ALTO / 2, "nunca\npasó", "tenue", linespacing=1.15); continue       # lo que pide ahí lo aprendió sin mirar la red
            relleno = T.suave(T.op[pide[c]], 0.70 * (1 - min(1, (n or 2000) / 2000) ** 0.6)); tinta = T.sobre(relleno)
            casilla(ax, x, y, fc=relleno)
            s = en_casilla(pide[c]); texto(ax, T, x + ANCHO / 2, y - 0.44, s, "fuerte", color=tinta, fontsize=8.5 if ancho_texto(max(s.split("\n"), key=len), 8.5, "semibold") < ANCHO - 0.10 else 7.9, linespacing=1.12)
            if n is not None: texto(ax, T, x + ANCHO / 2, y - ALTO + 0.24, num(n), "nota", color=tinta)
        texto(ax, T, x0 + 1.5 * ANCHO, y0 - 3 * ALTO - 0.30, CUANTOS[len({o for c, o in enumerate(pide) if not apoyo or apoyo[c]})], "fuerte")
    texto(ax, T, 0.02, 0.40, "Neuronas y conexiones, comparadas con las que tiene la red al comenzar la corrida. El número dice cuántas veces pasó el entrenamiento por esa casilla; más tenue, menos veces.", "nota", ha="left", ancho=15.8)


# --------------------------------------------------------------------------------------------------------------------------------------------- el entrenamiento

@figura("q_entrenamiento", alto=6.9)
def q_entrenamiento(fig, T, N):
    """Las medias corridas del entrenamiento en el orden en que se gastaron: cada tanda es una raya sobre las suyas, a la altura de su promedio."""
    ancho, izq, entre, alto, total = 3.55, 0.62, 1.72, 4.35, 260                   # a la derecha de cada panel van los nombres de las dos referencias
    for k, r in enumerate(LOS3):
        R, ax = ROBOTS[r], ejes(fig, izq + k * (ancho + entre), 1.30, ancho, alto); listo = N[f"qent.{r}.ultima"].hay
        eje, marcas = eje_robot(R, max(N.numeros[c].ic[1] for q in ("azar", "t1", "t2", "t3", "t4") if (c := f"qent.{r}.{q}") in N), 0.93); u, cm = ancho / (total + 8), alto / eje      # el número va encima del intervalo
        titulo_panel(ax, T, R.nombre, R.medida); ax.set_xlim(-4, total + 4); eje_valor(ax, T, eje, marcas, eje="y"); ax.spines[["left", "bottom"]].set_visible(False)
        ax.set_xticks([0, 100, 180, total]); ax.tick_params(axis="x", length=0, labelsize=CHICA, pad=4, labelcolor=T.tinta2)
        ref = {m: N[f"qent.{r}.{m}"] for m in ("optuna", "uniforme")}; igual = abs(ref["optuna"].valor - ref["uniforme"].valor) < 1e-9
        y = {m: v.valor * cm for m, v in ref.items()}                              # en cm, para que los dos nombres no se encimen
        if not igual and abs(y["optuna"] - y["uniforme"]) < 0.40: medio = sum(y.values()) / 2; arriba = max(y, key=y.get); y = {m: medio + (0.20 if m == arriba else -0.20) for m in y}
        for m, v in ref.items():
            if igual and m == "optuna": continue
            ax.axhline(v.valor, color=T.met[m], lw=1.0, ls=(0, (3.5, 2.5)), zorder=2)
            ax.text(total + 4 + 0.10 / u, y[m] / cm, "Uniforme\ny Optuna" if igual else METODOS[m].corto, fontsize=CHICA, color=T.tinta2, va="center", linespacing=1.1)
        P = [(0, 100, N[f"qent.{r}.azar"], T.tinta3)]; t = [f"qent.{r}.t{n}" for n in range(1, 5) if f"qent.{r}.t{n}" in N]; primera = N[f"{t[0]}.antes"].valor
        if primera > 100: P.append((100, primera, N["antesq.corto"], T.suave(T.tinta3, 0.45))); ax.text((100 + primera) / 2, 9.4, "versión\nanterior", fontsize=CHICA, color=T.tinta3, ha="center", va="center", linespacing=1.1, zorder=7, path_effects=borde(T))
        P += [(N[f"{q}.antes"].valor, N[f"{q}.antes"].valor + 40, N[q], T.met["rlqn"]) for q in t]
        for a, b, v, color in P: ax.plot([a + 3, b - 3], [v.valor] * 2, color=color, lw=3.2, solid_capstyle="butt", zorder=5); ax.plot([(a + b) / 2] * 2, v.ic, color=color, lw=1.0, zorder=4)
        for a, b, v, color in (P[q] for q in sorted({0, len(P) - len(t), len(P) - 1})):                                       # la primera, la primera que obedece y la última
            choca = any(v.ic[1] < q.valor < v.ic[1] + 0.50 / cm for q in ref.values())                                        # arriba del intervalo; abajo, si ahí pasa una referencia
            ax.text((a + b) / 2, v.ic[0] - 0.08 / cm if choca else v.ic[1] + 0.10 / cm, num(v.valor, 1), fontsize=9, fontweight="semibold" if color == T.met["rlqn"] else "regular", color=T.tinta, ha="center", va="top" if choca else "bottom", path_effects=borde(T), zorder=7)
        for x, que in ((50, "al azar"), ((primera + total) / 2, "obedece la tabla")): ax.text(x, 0.17 / cm, que, fontsize=CHICA, color=T.tinta2, ha="center", va="center", zorder=7, path_effects=borde(T))
        if not listo:
            a = P[-1][1]; ax.add_patch(Rectangle((a + 4, 0.55 / cm), total - a - 6, eje - 1.0 / cm, **{"fc": "none", "zorder": 3, **cortada(T)})); ax.text((a + total) / 2, 1.55 / cm, f"faltan\ntandas:\n{LLEGA[r].replace(' de ', ' de' + chr(10))}", fontsize=CHICA, color=T.tinta3, ha="center", va="center", linespacing=1.2, zorder=6, path_effects=borde(T))
    ax = lienzo(fig); texto(ax, T, 8.0, 0.42, "Medias corridas del entrenamiento, en el orden en que se gastaron", "nota")


@tabla("q_entrenamiento")
def t_entrenamiento(N):
    filas, orden = [], ("primera", "segunda", "tercera", "cuarta")
    for r in LOS3:
        for k in range(5):
            c = f"qent.{r}.{f't{k}' if k else 'azar'}"
            if c not in N: continue
            filas.append(["" if k else ROBOTS[r].nombre, f"obedece la {orden[k - 1]} tabla" if k else "decide al azar", f"{N[f'{c}.antes']:v}" if k else "0", N[c].con_ic, str(N[f"{c}.fracasan"])])
        for m in ("uniforme", "optuna"):
            if (r, m) != ("walker", "optuna"): c = f"qent.{r}.{m}"; filas.append(["", "mezcla uniforme" + (" (también la de Optuna)" if r == "walker" else "") if m == "uniforme" else "mezcla de Optuna", None, N[c].con_ic, str(N[f"{c}.fracasan"])])
    return Tabla(["Robot", "Cómo decide", "Gastadas antes", "Nivel a media corrida", "Fracasan"], filas, "llrrr",
                 nota="Segundos en pie en el doble péndulo y metros en los otros dos, con su intervalo de 95 %. Gastadas antes: medias corridas de entrenamiento hasta ahí; en el doble péndulo incluyen 40 de una versión anterior. "
                      "Fracasan: corridas que no llegan a la mitad de lo que da Optuna a media corrida. El entrenamiento parte de mezclas al azar que no están entre las cien.")


# --------------------------------------------------------------------------------------------------------------------------- las 10 mezclas, una por una

@figura("peores10_detalle", alto=11.1)
def peores10_detalle(fig, T, N):
    izq, ancho, entre, base, alto = 3.55, 3.55, 0.72, 4.28, 5.30; plano = lienzo(fig); H = alto_de(fig)
    for k, r in enumerate(LOS3):
        R, X, x0 = ROBOTS[r], por_mezcla(N, r), izq + k * (ancho + entre); ax = ejes(fig, x0, base, ancho, alto); titulo_panel(ax, T, R.nombre, R.medida, sobre=0.62)
        M = {m: {q: v.mean() for q, v in x.items()} for m, x in X.items()}; orden = sorted(M["mala"], key=M["mala"].get)
        eje_valor(ax, T, *eje_robot(R, max(v for m in ("mala", "ap", "rlqn") if m in M for v in M[m].values()), 1.0)); ax.set_ylim(10.6, 0.4); ax.set_yticks([]); ax.spines[["left", "bottom"]].set_visible(False)
        o = N[f"p10.{r}.optuna"].valor; ax.plot([o, o], [0.4, 10.6], color=T.met["optuna"], lw=1.0, ls=(0, (3.5, 2.5)), zorder=2)
        ax.text(o, 0.4 - 0.10 * 10.2 / alto, "Optuna" if r != "walker" else "Optuna (uniforme)", fontsize=CHICA, color=T.tinta2, ha="center", va="bottom")
        for i, q in enumerate(orden, 1):
            fin = max(M[m][q] for m in ("ap", "rlqn") if m in M); ax.plot([M["mala"][q], fin], [i, i], color=T.linea2, lw=1.0, zorder=3)
            for m, dy, ms in (("mala", 0, 5.6), ("ap", 0.17, 5.6), ("rlqn", -0.17, 6.4)):
                if m in M: ax.plot([M[m][q]], [i + dy], "o", ms=ms, color=T.met[m], mec=T.superficie, mew=0.7, zorder=4 + (m == "rlqn"), clip_on=False)
        for j, m in enumerate(("mala", "uniforme", "ap", "rlqn")):                  # abajo, un cuadrito por corrida
            y = 2.62 - j * 0.66; f = N[f"p10.{r}.{m}.fracasos"]
            if k == 0: punto(plano, T, 0.16, y, 0.085, T.met[m]); texto(plano, T, 0.36, y, METODOS[m].nombre.replace(" (Q-learning tabular)", ""), "cuerpo", ha="left", va="center_baseline", fontweight="semibold" if m == "rlqn" else "regular")
            if not f.hay: texto(plano, T, x0, y, "pendiente", "tenue", ha="left", va="center_baseline"); continue
            lado = 0.102; mal = int(f.valor)
            for q in range(50): plano.add_patch(Rectangle((x0 + q // 2 * lado, y + (0.5 - q % 2 - 0.5) * lado + 0.01), lado - 0.022, lado - 0.022, fc=T.rojo if q < mal else T.suave(T.tinta3, 0.62), zorder=3))
            texto(plano, T, x0 + 25 * lado + 0.10, y, str(mal), "fuerte" if mal else "cuerpo", ha="left", va="center_baseline")
    texto(plano, T, 0.02, base + alto + 0.10, "Las 10 peores mezclas", "fuerte", ha="left", va="bottom")
    texto(plano, T, 0.02, base + alto - 0.24, "una por fila; la peor, arriba", "nota", ha="left")
    y = base + alto - 1.50
    for m, s in (("mala", "Mezcla mala"), ("ap", "AOS sin estado (AP)"), ("rlqn", "AOS con estado")): punto(plano, T, 0.16, y, 0.10, T.met[m]); texto(plano, T, 0.36, y, s, "cuerpo", ha="left", va="center_baseline", fontweight="semibold" if m == "rlqn" else "regular"); y -= 0.52
    texto(plano, T, 0.36, y + 0.13, "(Q-learning tabular)", "nota", ha="left", va="center_baseline")
    texto(plano, T, 0.02, 3.22, "Corridas que fracasan, de 50", "fuerte", ha="left")


# ------------------------------------------------------------------------------------------------------------------------------- qué pide durante la corrida

@figura("q_operadores", alto=8.2)
def q_operadores(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); V = {r: visitas_de(N, r) for r in LOS3}
    debajo = lambda r: "" if V[r] is None else f"{V[r]['corridas']} corridas enteras" if V[r]["de"] == "prueba" else f"{V[r]['corridas']} medias corridas"      # noqa: E731
    usa = {r: {} for r in LOS3}                                                     # en cada robot, qué parte de la corrida pide cada operador
    for r in (r for r in LOS3 if V[r]):
        for o, p in (V[r].get(c, ("", 0.0)) for c in range(9)): usa[r][o] = usa[r].get(o, 0) + p
    tono = tonos(T, {o: sum(u.get(o, 0) for u in usa.values()) for u in usa.values() for o in u})
    sube = 0.33 if any(sum(1 for o, p in u.items() if o and p) > 3 for u in usa.values()) else 0; tope = 4 if sube else 3      # abajo caben tres nombres; si alguno pide más, la barra sube y caben cuatro
    for r, (x0, y0) in rejilla(ax, T, H - 0.04, debajo).items():
        if V[r] is None: pendiente(ax, T, r, x0, y0); continue
        ancho = 3 * ANCHO - 0.06
        for c in range(9):
            x, y = x0 + c % 3 * ANCHO, y0 - c // 3 * ALTO; o, p = V[r].get(c, ("", 0.0)); casilla(ax, x, y, fc=T.tarjeta); cx, cy = x + ANCHO / 2, y - ALTO / 2
            if p < 0.5:
                if p: texto(ax, T, cx, cy, f"menos de\n{num(1)} %", "tenue", linespacing=1.15)
                continue
            rr, s = 0.55 * (p / 100) ** 0.5, f"{num(p, 0)} %"                       # el área del círculo es la parte de la corrida
            if rr > 0.40: punto(ax, T, cx, cy, rr, tono[o], z=3); texto(ax, T, cx, cy, s, "fuerte", color=T.sobre(tono[o]), va="center_baseline", zorder=5); continue
            for tam, sep, libre in ((8.5, 0.07, 0.12), (8, 0.05, 0.11)):             # el número va al lado; si no cabe, algo más chico
                w = 2 * rr + sep + ancho_texto(s, tam, "semibold")
                if w <= ANCHO - libre: punto(ax, T, cx - w / 2 + rr, cy, rr, tono[o], z=3); texto(ax, T, cx - w / 2 + 2 * rr + sep, cy, s, "fuerte", ha="left", va="center_baseline", fontsize=tam, zorder=5); break
            else: punto(ax, T, cx, cy, rr, tono[o], z=3); texto(ax, T, cx, cy, s, "fuerte", color=T.sobre(tono[o]), va="center_baseline", fontsize=7.5, zorder=5)      # y si tampoco, adentro
        x, y, partes = x0 + 0.03, y0 - 3 * ALTO - 0.98 + sube, []                           # abajo, lo que pidió en toda la corrida
        for o, p in sorted(((o, p) for o, p in usa[r].items() if o and p), key=lambda q: -q[1]): partes.append([o, p, x, ancho * p / 100]); x += ancho * p / 100
        if len(partes) > tope: resto = partes[tope - 1:]; partes[tope - 1:] = [[f"otros {len(resto)}", sum(q[1] for q in resto), resto[0][2], sum(q[3] for q in resto)]]
        donde = []                                                                  # el nombre va centrado bajo su tramo; el del último, pegado a la derecha si el tramo es más chico
        for o, p, x, w in partes: largo = ancho_texto(nombre_op(o) if o in T.op else o, CHICA); a = min(x + w / 2 - largo / 2, x0 + ancho - 0.01 - largo); donde.append((a, a + largo))
        caben = all(b[0] - a[1] > 0.10 for a, b in zip(donde, donde[1:])) and all(w > 0.9 for *_, w in partes)
        for k, ((o, p, x, w), (a, _)) in enumerate(zip(partes, donde)):
            color, nombre = (tono[o], nombre_op(o)) if o in tono else (T.tinta3, o); ax.add_patch(Rectangle((x, y), w - (0.04 if p < 99 else 0), 0.40, fc=color, zorder=3))
            if caben: texto(ax, T, x + w / 2, y + 0.20, f"{num(p, 0)} %", "fuerte", color=T.sobre(color), va="center_baseline", zorder=5); texto(ax, T, a, y - 0.23, nombre, "nota", ha="left"); continue
            dice = f"{nombre}, {num(p, 0) if p >= 0.5 else 'menos de 1'} %"; dice = dice.replace(" conexión", "") if ancho_texto(dice, CHICA) > ancho - 0.30 else dice       # «apagar o prender conexión» no cabe entero
            punto(ax, T, x0 + 0.13, y - 0.24 - 0.33 * k, 0.085, color); texto(ax, T, x0 + 0.30, y - 0.24 - 0.33 * k, dice, "nota", ha="left", va="center_baseline")   # si no caben, uno por línea
    texto(ax, T, IZQ - 0.16, y0 - 3 * ALTO - 0.78 + sube, "En total pide", "fuerte", ha="right", va="center")
    texto(ax, T, 0.02, 0.20, "Cada círculo dice qué parte de la corrida pasa la red en esa casilla; su color, el operador que pide ahí. Vacías: la red no pasó por ellas.", "nota", ha="left")


# ------------------------------------------------------------------------------------------------------------------------------------------ cómo decide

def red(ax, T, x, y, ancho, alto, ocultas, uniones, entradas=4, motores=2, r=0.085, nueva=(), fuera=(), mal=(), z=4):
    """Una red chica: entradas a la izquierda (e0, e1…), motores a la derecha (m0, m1…) y ocultas donde se diga ({"a": (0.5, 0.9)}, de 0 a 1 en cada eje). (x, y): la esquina de abajo a la izquierda.
    uniones: «e0-m0 e1-a a-m1». nueva: (unión, color), la que acaba de aparecer. fuera: uniones que se van. mal: neuronas que se dibujan huecas."""
    P = {f"e{k}": (x, y + alto * (1 - k / (entradas - 1))) for k in range(entradas)}
    P.update({f"m{k}": (x + ancho, y + alto * (0.5 + (0.5 - k) * 0.56 if motores == 2 else 0.5)) for k in range(motores)}); P.update({k: (x + ancho * a, y + alto * b) for k, (a, b) in ocultas.items()})
    par = lambda s: [tuple(u.split("-")) for u in s.split()] if isinstance(s, str) else list(s)                                                            # noqa: E731
    for a, b in par(uniones): ax.plot(*zip(P[a], P[b]), color=T.elige("#aab4bf", "#475874"), lw=0.9, zorder=z, solid_capstyle="round")
    for a, b in par(fuera): ax.plot(*zip(P[a], P[b]), color=T.linea2, lw=0.9, ls=(0, (2.2, 2.2)), zorder=z)
    if nueva: ax.plot(*zip(*(P[k] for k in par(nueva[0])[0])), color=nueva[1], lw=2.2, zorder=z + 1, solid_capstyle="round")
    for k, (px, py) in P.items(): punto(ax, T, px, py, r + 0.012 * (k in mal), T.tinta if k in mal else T.tinta3, hueco=k in mal, z=z + 2)
    return P


EJEMPLO = ("e0-m0 e0-m1 e1-m0 e2-m1 e3-m1 e1-a a-m0 e2-b b-m1", {"a": (0.46, 0.98), "b": (0.54, 0.10)})                                                    # la red del paso 1


@figura("q_esquema", alto=9.2)
def q_esquema(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); q = lambda k: N[f"qreg.{k}"]                                                                                       # noqa: E731
    W, A, x = 4.52, 3.50, (0.03, 5.62, 11.21); y = H - A - 0.70; o = "del_node"; color = T.op[o]                                                           # el ejemplo es la tabla de Hopper: más neuronas y algo menos de conexiones, borrar neurona
    C = [caja(ax, T, xx, y, W, A, t, s, arriba=True) for xx, t, s in zip(x, ("1. Mira la red", "2. Busca su casilla", "3. Reparte los hijos"),
         ("Cuántas neuronas y conexiones tiene, comparadas con las del comienzo.", "La tabla dice qué operador pedir cuando la red está así.", f"{q('parte'):v} de cada 100 nacen con ese operador y {q('resto'):v} con cada uno de los otros diez."))]
    red(ax, T, x[0] + 0.40, y + 0.42, 1.45, 1.25, EJEMPLO[1], EJEMPLO[0]); texto(ax, T, x[0] + 2.22, y + 1.04, "más neuronas,\nalgo menos de\nconexiones", "cuerpo", ha="left", linespacing=1.35)
    lado, gx, gy = 0.48, x[1] + 0.42, y + 1.78
    for c in range(9): ax.add_patch(Rectangle((gx + c % 3 * lado + 0.02, gy - (c // 3 + 1) * lado + 0.02), lado - 0.04, lado - 0.04, fc=color if c == 4 else T.suave(T.tinta3, 0.72), zorder=2.6))
    flecha(ax, T, (gx + 1.5 * lado, gy - 1.5 * lado), (gx + 3 * lado + 0.42, gy - 1.5 * lado), color=color, aire=0, grueso=1.2); texto(ax, T, gx + 3 * lado + 0.50, gy - 1.5 * lado, nombre_op(o).replace(" ", "\n"), "fuerte", ha="left", linespacing=1.15)
    bx, by, bw, bh = x[2] + 0.22, y + 0.90, W - 0.44, 0.50; ax.add_patch(Rectangle((bx, by), bw * q("parte").valor / 100 - 0.03, bh, fc=color, zorder=4)); texto(ax, T, bx + bw / 4, by + bh / 2, f"{q('parte')}", "fuerte", color=T.sobre(color), va="center_baseline", zorder=6)
    for k, otro in enumerate(b for b in ORDEN_DATOS if b != o): ax.add_patch(Rectangle((bx + bw * (0.5 + 0.05 * k), by), bw * 0.05 - 0.03, bh, fc=T.suave(T.op[otro], 0.35), zorder=4))
    texto(ax, T, bx + bw / 4, by - 0.24, nombre_op(o), "nota"); texto(ax, T, bx + 0.75 * bw, by - 0.24, "los otros diez", "nota")
    for a, b in zip(C, C[1:]): flecha(ax, T, a.der, b.izq)
    s, yy = f"{q('cada')} después, otra vez", H - 0.36; w = ancho_texto(s, 9, "semibold") / 2 + 0.16                                                         # la vuelta, con su rótulo en un corte de la línea
    ax.plot([C[2].arr[0], C[2].arr[0], 7.88 + w], [C[2].arr[1], yy, yy], color=T.tinta2, lw=1.0, zorder=3); codo(ax, T, [(7.88 - w, yy), (C[0].arr[0], yy), C[0].arr]); texto(ax, T, 7.88, yy, s, "fuerte", va="center_baseline")
    # abajo, lo que pasa sólo mientras se entrena
    yb, Ab = 0.26, 2.86; ax.add_patch(FancyBboxPatch((x[1] - 0.24, 0.03), W * 2 + (x[2] - x[1] - W) + 0.47, Ab + 0.86, boxstyle="round,pad=0,rounding_size=0.12", fc="none", ec=T.linea2, lw=0.8, ls=(0, (3.2, 2.4)), zorder=1))
    D = [caja(ax, T, xx, yb, W, Ab, t, s, arriba=True) for xx, t, s in ((x[2], "4. Espera y mide", f"Cuánto subió el robot en las {q('plazo')} siguientes."), (x[1], "5. Corrige la casilla", "Si subió más que las corridas que deciden al azar, ese operador vale más ahí."))]
    texto(ax, T, (x[1] + x[2] + W) / 2, yb + Ab + 0.30, "Sólo mientras se entrena", "fuerte")
    e = ejes(fig, x[2] + 0.30, yb + 0.22, 2.55, 1.10); t = np.linspace(0, 1, 60); e.plot(t, 0.10 + 0.74 * t ** 0.8, color=T.met["rlqn"], lw=2, zorder=4); e.plot(t, 0.10 + 0.24 * t ** 0.8, color=T.tinta3, lw=1.2, ls=(0, (3, 2)), zorder=3)
    e.set_xlim(0, 1); e.set_ylim(0, 1); e.set_xticks([]); e.set_yticks([]); e.spines[["left", "bottom"]].set_color(T.linea2)
    for f, s, c in ((0.84, "el robot", "fuerte"), (0.34, "al azar", "nota")): texto(ax, T, x[2] + 0.30 + 2.62, yb + 0.22 + 1.10 * f, s, c, ha="left", va="center_baseline", fontsize=8)
    for k, (s, largo, c) in enumerate(((nombre_op(o), 1.15, color), ("los demás", 0.95, T.suave(T.tinta3, 0.45)))):
        yy = yb + 0.82 - 0.46 * k; texto(ax, T, x[1] + 2.10, yy, s, "nota", ha="right", va="center_baseline"); ax.add_patch(Rectangle((x[1] + 2.20, yy - 0.13), largo, 0.26, fc=c, zorder=4))
    ax.add_patch(Rectangle((x[1] + 2.20 + 1.15 + 0.03, yb + 0.69), 0.55, 0.26, fc=T.suave(color, 0.55), zorder=4)); texto(ax, T, x[1] + 2.20 + 1.15 + 0.30, yb + 0.82, "+", "fuerte", va="center_baseline", zorder=6)
    flecha(ax, T, C[2].aba, D[0].arr); flecha(ax, T, D[0].izq, D[1].der); flecha(ax, T, D[1].arr, C[1].aba)
    texto(ax, T, 0.25, yb + Ab - 0.32, "En la prueba", "fuerte", ha="left"); texto(ax, T, 0.25, yb + Ab - 0.62, "la tabla ya está hecha y no cambia: sólo se repiten los pasos 1, 2 y 3.", "nota", ha="left", va="top", ancho=4.3)


# --------------------------------------------------------------------------------------------------------------------------------------- el premio nuevo

OCULTAS = {"a": (0.36, 1.0), "b": (0.50, 0.50), "c": (0.62, 0.0)}; BASE = "e0-m0 e0-a a-m0 e1-m0 e1-b b-m1 e2-m1 e0-c c-m1"                              # 9 neuronas; hasta 7 está bien (1.25 veces las 6 iniciales): sobran 2, y e3 no llega a ningún motor
SIN_B = "e0-m0 e0-a a-m0 e1-m0 e2-m1 e0-c c-m1"; HIJOS = (                                                                                                 # (operador, dibujo, neuronas huecas, lo que se tacha, qué hace)
    ("add_conn", dict(uniones=BASE, nueva="e3-m1"), "ab", None, "conecta el sensor\nque estaba suelto"), ("del_node", dict(uniones=SIN_B, fuera="e1-b b-m1"), ("a", "e3"), "b", "saca una de las\nneuronas de más"),
    ("del_conn", dict(uniones=BASE.replace(" e2-m1", ""), fuera="e2-m1"), ("a", "b", "e2", "e3"), ("e2", "m1"), "deja suelto\notro sensor"), ("perturb_w", dict(uniones=BASE), ("a", "b", "e3"), None, "no cambia qué\nse conecta con qué"))


@figura("q_premio_nuevo", alto=7.1)
def q_premio_nuevo(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); w, h, y, x0, madre = 1.72, 1.72, 3.20, 1.10, ("a", "b", "e3")
    texto(ax, T, 0.02, H - 0.26, "Antes del operador", "titulo", ha="left"); texto(ax, T, 4.78, H - 0.26, "Cuatro hijos posibles, uno por operador", "titulo", ha="left")
    P = red(ax, T, x0, y, w, h, OCULTAS, BASE, mal=madre)
    texto(ax, T, x0 - 0.18, P["e3"][1], "sensor\nsuelto", "nota", ha="right", linespacing=1.1); texto(ax, T, x0 + 0.62, y + h + 0.40, "neuronas de más", "nota", ha="left", va="bottom")
    for k, dx in (("a", 0.95), ("b", 1.30)): ax.plot([P[k][0], x0 + dx], [P[k][1] + 0.12, y + h + 0.36], color=T.linea2, lw=0.6, zorder=3)
    flecha(ax, T, (3.35, y + h / 2), (4.35, y + h / 2)); texto(ax, T, x0 - 0.98, 1.84, f"daño {len(madre)}", "titulo", ha="left"); texto(ax, T, x0 - 0.98, 1.32, "premio: lo que baja el daño", "nota", ha="left", va="center_baseline")
    for k, (o, dibujo, mal, tacha, que) in enumerate(HIJOS):
        x, c, d = 4.86 + k * 2.86, T.op[o], dict(dibujo)
        if "nueva" in d: d["nueva"] = (d["nueva"], c)
        P = red(ax, T, x, y, w, h, OCULTAS, mal=mal, **d)
        if tacha: q = P[tacha] if isinstance(tacha, str) else (np.array(P[tacha[0]]) + P[tacha[1]]) / 2; punto(ax, T, *q, 0.12, T.superficie, z=8); ax.plot(*q, "x", ms=5.5, mew=1.7, color=c, zorder=9)
        punto(ax, T, x + 0.01, H - 0.94, 0.09, c); texto(ax, T, x + 0.18, H - 0.78, nombre_op(o).replace(" ", "\n", 1), "fuerte", ha="left", va="top", linespacing=1.12); texto(ax, T, x - 0.08, 2.84, que, "nota", ha="left", va="top", linespacing=1.15)
        v = len(madre) - len(mal); texto(ax, T, x - 0.08, 1.84, f"daño {len(mal)}", "cuerpo", ha="left"); texto(ax, T, x - 0.08, 1.32, f"premio {'+' if v > 0 else ''}{num(v)}", "titulo", ha="left", va="center_baseline", fontsize=11.5)
    texto(ax, T, 0.02, 0.36, f"Cada círculo hueco es un punto de daño: un sensor sin conexión directa a ningún motor, o una neurona que pasa de {num(1.25, 2)} veces las iniciales. No mira al robot, sólo la red del hijo.", "nota", ha="left", ancho=15.8)


@tabla("q_premio_nuevo")
def t_premio_nuevo(N):
    return Tabla(["Pregunta", "Si sale", "Qué se escribe"], [
        ["¿Aguanta el AOS con estado en los tres robots?", "su intervalo queda entero sobre el 80 % de la mejor referencia", "«Aguanta en k de los tres robots», y cuáles; al lado, la misma cuenta para AP y para la uniforme"],
        ["", "aguanta en uno o en ninguno, y en Hopper y Walker2d juntos queda bajo AP", "«No se logró»; la pregunta que sigue se informa sin conclusión"],
        ["¿Protege más que el AOS sin estado en Hopper y Walker2d, los dos juntos?", "le gana al AP de la tesis y al AP con los mismos arreglos", "«Protege más», sólo después de repetirlo; en la misma frase va la uniforme"],
        ["", "no les gana a los dos", "lo que diga la peor de las dos cuentas, con su intervalo: «rinde menos», «da lo mismo» o «no se puede decir»"],
        ["¿Mejora el AOS sin estado (AP) con el premio nuevo en esos dos robots?", "no llega a 1.05 veces el AP de la tesis, o queda bajo él en alguno de los tres", "«No mejora», y de cuánto podría ser la ventaja a lo más"],
        ["", "llega, y gana al repetirlo con semillas nuevas", "«Mejora si su premio mira también lo que el operador le hace a la red»; «es por el premio», sólo si también le gana al AP con los mismos arreglos"],
        ["", "llega, y al repetirlo no gana", "«Se vio una vez y no se repitió»"],
        ["", "llega, y no alcanza el tiempo para repetirlo", "«Se vio una vez; falta repetirlo»"]], "lll", nota="Reglas escritas antes de leer las corridas. Aguantar pide que el intervalo de 97.5 % quede entero sobre ese 80 %.")


# ------------------------------------------------------------------------------------------------------------------------------------- la confirmación

@figura("confirmacion", alto=6.3)
def confirmacion(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); paso, x, y = 0.262, 0.14, H - 1.72; n = int(N["conf.mezclas"].valor); s = int(N["conf.semillas"].valor)
    texto(ax, T, 0.02, H - 0.26, "Qué se repite", "titulo", ha="left"); texto(ax, T, 0.02, H - 0.70, "cada fila, una de las 10 peores mezclas", "nota", ha="left")
    for i in range(n):
        for j in range(5 + s): punto(ax, T, x + paso * j + (0.16 if j >= 5 else 0), y - paso * i, 0.082, T.suave(T.tinta3, 0.55) if j < 5 else T.tinta2, z=4)
    xn = x + paso * 5 + 0.16; texto(ax, T, x - 0.08, y + 0.20, "ya leídas", "nota", ha="left", va="bottom"); texto(ax, T, xn - 0.08, y + 0.20, f"{s} semillas nuevas", "fuerte", ha="left", va="bottom")
    texto(ax, T, 0.02, y - paso * n - 0.10, f"{N['conf.corridas']} nuevas por\nmétodo y robot", "cuerpo", ha="left", va="top", linespacing=1.3)
    A = N.csv("evoviz/tesis/datos/q_alcance.csv"); A = A[A.ventaja.notna()]; w, sep = 2.70, 0.52; x0 = 6.35
    texto(ax, T, x0, H - 0.26, "Qué ventaja se alcanza a ver", "titulo", ha="left"); texto(ax, T, x0, H - 0.70, "si la ventaja existe, en cuántas de cada 100 repeticiones se vería", "nota", ha="left")
    for k, r in enumerate(LOS3):
        e = ejes(fig, x0 + k * (w + sep), 1.28, w, H - 1.28 - 1.62); e.set_xlim(0, 40); eje_valor(e, T, 100, (0, 20, 40, 60, 80, 100), eje="y"); e.spines[["left", "bottom"]].set_visible(False)
        e.set_xticks([0, 10, 20, 30, 40], ["0", "10", "20", "30", "40"]); e.tick_params(axis="x", labelsize=CHICA, length=0, labelcolor=T.tinta2)
        if k: e.set_yticklabels([])
        e.text(0.5, 103, ROBOTS[r].nombre, fontsize=9, fontweight="semibold", color=T.tinta, va="bottom")
        for q, c, lw in ((5, T.suave(T.tinta3, 0.25), 1.2), (s, T.tinta, 2.0)):
            g = A[(A.robots == r) & (A.semillas == q)].sort_values("ventaja"); e.plot(g.ventaja, g.se_ve, color=c, lw=lw, zorder=4 if q == s else 3)
        v = N[f"conf.{r}.ve.{s}"].valor; e.plot([0, v], [80, 80], color=T.tinta2, lw=0.9, ls=(0, (3, 2)), zorder=2); e.plot([v, v], [0, 80], color=T.tinta2, lw=0.9, ls=(0, (3, 2)), zorder=2)
        e.plot([v], [80], "o", ms=6, color=T.tinta, mec=T.superficie, mew=0.8, zorder=6); e.text(v + 1.3, 5, f"{N[f'conf.{r}.ve.{s}']}", fontsize=9, fontweight="semibold", color=T.tinta, va="bottom", path_effects=borde(T), zorder=7)
        if k == 0:
            for yy, q, c, lw in ((52, s, T.tinta, 2.0), (40, 5, T.suave(T.tinta3, 0.25), 1.2)): e.plot([19.5, 23.5], [yy, yy], color=c, lw=lw, zorder=5); e.text(24.6, yy, f"{q} semillas", fontsize=CHICA, color=T.tinta if q == s else T.tinta2, fontweight="semibold" if q == s else "regular", va="center_baseline", path_effects=borde(T), zorder=7)
    texto(ax, T, x0 + (3 * w + 2 * sep) / 2, 0.40, "ventaja verdadera sobre el AOS sin estado (AP), en %", "nota")


@tabla("confirmacion")
def t_confirmacion(N):
    F = [[ROBOTS[r].nombre, *(f"{N[f'conf.{r}.ve.{s}']} ({N[f'conf.{r}.ve.{s}.u']})" for s in (5, 10)), str(N[f"conf.{r}.veinte"])] for r in LOS3]
    return Tabla(["Robot", "5 semillas por mezcla", "10 semillas por mezcla", "Una ventaja de 20 % se vería"], F, "lrrr", nota="Las dos columnas del medio: la ventaja sobre el AOS sin estado (AP) que se vería en 80 de cada 100 repeticiones, con el intervalo de 97.5 % que pide la regla.")


# ------------------------------------------------------------------------------------------------------------------------------ lo que se probó antes

@tabla("antes_q")
def t_antes(N):
    a = lambda k: N[f"antesq.{k}"]                                                                                                                         # noqa: E731
    F = [["30 oct", "Una mezcla aparte según qué tan bueno es el padre", f"{a('padre'):v} pasos; el AOS sin estado, {a('padre.sin'):v}", "No superó al AOS sin estado"],
         ["27 nov", "Una tabla que empuja la mezcla de a poco", f"{a('empujones')} y {a('empujones.futuro')}; el AOS sin estado, {a('sin_mw')}", "La red se llenó de neuronas"],
         ["28 nov", "Reglas que frenan el crecimiento de la red", f"{a('freno.rapido')}, {a('freno.timon')} y {a('freno')}; el AOS sin estado, {a('sin_mw')}", "Casi nunca se activaron"],
         ["28 nov", "Una compuerta: el AOS sin estado sólo actúa si la búsqueda se estancó", f"{a('freno.compuerta')}; el AOS sin estado, {a('sin_mw')}", "No superó al AOS sin estado"],
         ["28 nov", "Cada red hereda su mezcla y mira cuatro datos", f"{a('hereda')}; sin mirar nada, {a('hereda.sin')}", "Mirar no hizo diferencia"],
         ["30 nov a 14 dic", "Una versión anterior, de árboles, entrenada antes", f"{a('arboles')}; Optuna, {N['p10.idp.optuna']}", f"Era otro afinado, más caro: {a('arboles.gasto')}"],
         ["23 dic", "Reglas que cuidan el tamaño de la red", f"{a('tamano')}; AP, {N['p10.idp.ap']}", "Cuidan el tamaño, no aprenden qué operador conviene"],
         ["23 dic", "Q-learning dentro de la misma corrida, con un premio por el tamaño de la red", f"{a('cuida')}; una mezcla fija corregida a mano, {a('cuida.mano')}", "Rindió menos que esa mezcla fija"],
         ["24 dic", "Q-learning dentro de la misma corrida, con el premio de AP", f"{a('adentro')}; AP, {N['p10.idp.ap']}", "No se distingue de AP"],
         ["24 dic", "Q-learning entrenado antes, con premio inmediato", f"{a('corto')}; decidiendo al azar, {N['qent.idp.azar']}", "Premiaba lo que sube en el momento y después se pierde"],
         ["24 dic", "SARSA y PPO, entrenados antes", f"{a('sarsa')} y {a('ppo')}; decidiendo al azar, {N['qent.idp.azar']}", "Quedaron en la primera tanda: las máquinas pasaron al Q-learning"]]
    return Tabla(["Cuándo", "Qué se probó", "Cuánto dio", "Por qué se dejó"], F, "llll",
                 nota="Todo en el doble péndulo; la primera fila, en una versión clásica de él que se mide en pasos. En octubre y noviembre el AOS sin estado era MW, otra variante. De la tabla que empujaba la mezcla quedaron 9 y 7 corridas de 10, "
                      "porque se detuvo. Donde se compara con AP o con Optuna son corridas enteras desde las 10 peores mezclas. El premio por el tamaño se probó desde otras cuatro mezclas, a media corrida. Las dos últimas filas son entrenamiento, a media corrida.")


# ------------------------------------------------------------------------------------------------------- anexo: a mitad de corrida, sólo en el doble péndulo

FILAS_ANEXO = (("mala", "Seguir igual"), ("uniforme", "Repartir parejo"), ("ap", "AOS sin estado (AP)"), ("aps", "AOS sin estado, premio nuevo"),
               ("rlqn", "AOS con estado (Q-learning)"), ("gemelo", "La misma tabla, sin mirar la red"), ("mano", "Mezcla fija escrita a mano"), ("borra", "Mezcla fija que borra lo mismo"))      # pasar a la mezcla de Optuna va sólo en la tabla
PANELES_ANEXO = (("rota", "1. Red dañada", "tabla entrenada antes"), ("nuevo", "2. Red dañada", "premio que mira la red"), ("normal", "3. Red llena", "tabla entrenada antes"))


@figura("rescate_anexo", alto=7.4)
def rescate_anexo(fig, T, N):
    izq, ancho, sep, base = 4.72, 3.32, 0.55, 1.18; alto = alto_de(fig) - base - 1.55; y, yy = [], 0.0
    for m, _ in FILAS_ANEXO: yy += 1.45 if m in ("ap", "gemelo") else 1.0; y.append(yy)
    tope = N["qent.idp.optuna"]; plano = lienzo(fig)
    for k, (p, titulo, que) in enumerate(PANELES_ANEXO):
        ax = ejes(fig, izq + k * (ancho + sep), base, ancho, alto); titulo_panel(ax, T, titulo, que, sobre=0.62); eje_valor(ax, T, 50, (0, 10, 20, 30, 40, 50)); ax.set_ylim(max(y) + 0.65, 0.35); ax.set_yticks([]); ax.spines["bottom"].set_visible(False); ax.spines["left"].set_color(T.linea2)
        ax.plot([tope.valor] * 2, [0.35, max(y) + 0.65], color=T.met["optuna"], lw=1.0, ls=(0, (3.5, 2.5)), zorder=7); ax.text(tope.valor - 2, 0.35 - 0.10 * (max(y) + 0.3) / alto, "empezar de nuevo", fontsize=CHICA, color=T.tinta2, ha="center", va="bottom")
        for (m, nombre), yy in zip(FILAS_ANEXO, y):
            b = "estandar" if (p, m) == ("normal", "mala") else m; c = f"rescate.{p}.{b}"
            if k == 0: texto(plano, T, izq - 0.18, base + alto * (1 - (yy - 0.35) / (max(y) + 0.3)), nombre, "fuerte" if m == "rlqn" else "cuerpo", ha="right", va="center_baseline")
            if c not in N: continue
            v = N[c]; color = T.met.get({"aps": "ap"}.get(b, b)) or T.suave(T.tinta3, 0.45); ax.barh(yy, v.valor, height=0.62, color=color, zorder=3)
            ax.plot([v.ic[0], v.valor], [yy, yy], color=T.sobre(color), lw=1.0, zorder=5, solid_capstyle="butt"); ax.plot([v.valor, v.ic[1]], [yy, yy], color=T.tinta, lw=1.0, zorder=5, solid_capstyle="butt")
            s = num(v.valor, 1); x = v.ic[1] + 1.2; largo = ancho_texto(s, 9, "semibold") / ancho * 50
            if x - 1.2 < tope.valor < x + largo: x = tope.valor + 1.2
            ax.text(x, yy, s, fontsize=9, fontweight="semibold" if m == "rlqn" else "regular", color=T.tinta, va="center_baseline", zorder=8, path_effects=borde(T))
    texto(plano, T, izq + (3 * ancho + 2 * sep) / 2, 0.32, "segundos en pie, de 50", "nota")


@tabla("rescate_anexo")
def t_rescate(N):
    F = []
    for m, nombre in (*FILAS_ANEXO[:2], ("optuna", "Pasar a la mezcla de Optuna"), *FILAS_ANEXO[2:]):
        q = lambda p: (lambda c: N[c].con_ic if c in N else None)(f"rescate.{p}.{'estandar' if (p, m) == ('normal', 'mala') else m}")                                       # noqa: E731, B023
        F.append([nombre, *(q(p) for p, _, _ in PANELES_ANEXO)])
    return Tabla(["Cómo sigue la corrida", "1. Red dañada, tabla entrenada antes", "2. Red dañada, premio nuevo", "3. Red llena, tabla entrenada antes"], F, "lrrr", destaca=[5],
                 nota="Doble péndulo, segundos en pie de 50, con su intervalo de 95 %. Una raya: no se corrió. En la 3, el promedio de dos semillas, salvo en seguir igual, repartir parejo y AP, que tienen una.")


# ------------------------------------------------------------------------------------------------------------------------------- las 10 mezclas, en tabla

@tabla("peores10_detalle")
def t_detalle(N):
    F = []
    for r in LOS3:
        for m in ("mala", "uniforme", "ap", "rlqn"):
            q = lambda k: N[f"p10d.{r}.{m}.{k}"]; hay = N[f"p10.{r}.{m}"].hay                                                                               # noqa: E731, B023
            F.append([ROBOTS[r].nombre if m == "mala" else "", METODOS[m].nombre, f"{q('desde'):v} a {q('hasta')}" if hay else "pendiente", None if m == "mala" else str(q("suben")), None if m == "mala" else str(q("llegan")), str(N[f"p10.{r}.{m}.fracasos"])])
    return Tabla(["Robot", "Método", "De la peor a la mejor mezcla", "Suben", "Llegan al 80 % de Optuna", "Corridas que fracasan"], F, "llrrrr", nota="Suben: mezclas que terminan sobre su propio nivel con la mezcla mala. Cada mezcla es el promedio de 5 corridas enteras.")
