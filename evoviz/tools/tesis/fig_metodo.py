"""Capítulo 3, Cómo se hizo: figuras y tablas."""
import numpy as np

from estilo import CHICA, LOS3, ROBOTS, Tabla, alto_de, borde, caja, codo, con_unidad, ejes, figura, flecha, guias, lienzo, num, punto, tabla, texto
from robots import dibuja_robot, posturas

TAREA = {"idp": "sostener en pie dos barras", "hopper": "avanzar con una pierna", "walker": "avanzar con dos piernas"}
INSTANTES = {"hopper": (50, 94), "walker": (5, 42)}                                # dos momentos de un mismo paso, en decisiones de 8 ms: en el aire y al empujar


def _termina(N, r) -> tuple:
    a = N[f"robot.{r}.altura"]
    return (f"termina si la punta baja de {a}",) if r == "idp" else (f"termina si el torso baja de {a}", f"o se inclina más de {N[f'robot.{r}.inclina']}")


@figura("robots", alto=7.3)
def robots(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); W, sep = 4.95, 0.45; e, piso = 2.0, 2.25                                     # e: cm por metro, igual para los tres
    for k, r in enumerate(LOS3):
        x0 = 0.15 + k * (W + sep); Q = posturas(N, r); z = N[f"robot.{r}.altura"]; y = piso + z.valor * e
        texto(ax, T, x0, H - 0.30, ROBOTS[r].nombre, "titulo", ha="left"); texto(ax, T, x0, H - 0.76, TAREA[r], "nota", ha="left")
        ax.plot([x0, x0 + W], [y, y], color=T.rojo, lw=0.8, ls=(0, (3.2, 2.4)), zorder=1); texto(ax, T, x0, y + 0.18, str(z), "nota", ha="left", color=T.rojo)
        if r == "idp":
            cx = x0 + W / 2; ax.plot([cx - e, cx + e], [piso, piso], color=T.linea2, lw=2.2, solid_capstyle="round", zorder=1)
            C = dibuja_robot(ax, T, r, [0, 0.10, -0.06], cx, piso, e)
            for s in (1, -1): flecha(ax, T, (cx + 0.22 * s, piso), (cx + 1.15 * s, piso), color=T.acento, aire=0.02)
            texto(ax, T, cx + 0.42, piso + 0.36, "empuja el carro", "nota", ha="left")
        else:
            ax.plot([x0, x0 + W], [piso, piso], color=T.linea2, lw=1.0, zorder=1)
            aire, empuja = (Q[i] for i in INSTANTES[r]); desde = empuja[0] - (3.35 if r == "hopper" else 3.75) / e
            dibuja_robot(ax, T, r, aire, x0 - desde * e, piso, e, color=T.suave(T.elige("#5a6675", "#b4c0ce"), 0.70), z=3)
            C = dibuja_robot(ax, T, r, empuja, x0 - desde * e, piso, e, motores=True, z=4)
            if r == "hopper":
                for n, dx, dy in (("cadera", 0.24, 0), ("rodilla", 0.24, -0.16), ("tobillo", 0.34, 0)):             # la rodilla, un poco más abajo: a esa altura pasa la línea roja
                    texto(ax, T, C.motores[n][0] + dx, C.motores[n][1] + dy, n, "nota", ha="left", zorder=9, path_effects=borde(T, 0.8))
        punto(ax, T, *C.punta, 0.105, T.superficie, z=8); punto(ax, T, *C.punta, 0.075, T.rojo, z=8.1)               # lo que no puede bajar de la línea roja
        for j, s in enumerate((f"{N[f'robot.{r}.sensores']}, {N[f'robot.{r}.motores']}", f"decide cada {N[f'robot.{r}.decide']}, hasta {N[f'robot.{r}.dura']}", *_termina(N, r))):
            texto(ax, T, x0, 1.60 - 0.42 * j, s, "fuerte" if j == 0 else "nota", ha="left")


@tabla("robots")
def t_robots(N):
    n = lambda r, k: N[f"robot.{r}.{k}"]                                                                             # noqa: E731
    F = [("Nombre en Gymnasium", "InvertedDoublePendulum-v5", "Hopper-v5", "Walker2d-v5"),
         ("Qué tiene que hacer", *(TAREA[r].capitalize() for r in LOS3)),
         ("Qué siente", f"{n('idp', 'sensores')}: posición del carro, seno y coseno de los dos ángulos, tres velocidades y la fuerza del riel",
          f"{n('hopper', 'sensores')}: altura e inclinación del torso, tres ángulos y seis velocidades", f"{n('walker', 'sensores')}: altura e inclinación del torso, seis ángulos y nueve velocidades"),
         ("Qué mueve", f"{n('idp', 'motores')}: empuja el carro por el riel", f"{n('hopper', 'motores')}: cadera, rodilla y tobillo", f"{n('walker', 'motores')}: cadera, rodilla y tobillo de cada pierna"),
         ("Cada cuánto decide", *(str(n(r, "decide")) for r in LOS3)),
         ("Episodio completo", *(f"{n(r, 'pasos')}, {n(r, 'dura')}" for r in LOS3)),
         ("Cuándo termina antes", f"Si la punta baja de {n('idp', 'altura')}; derecha llega a {con_unidad(1.2, 'm')}", *(f"Si el torso baja de {n(r, 'altura')} o se inclina más de {n(r, 'inclina')}" for r in LOS3[1:])),
         ("Qué se premia", "La punta en alto y las barras quietas", *["Avanzar, menos un costo chico por el esfuerzo"] * 2),
         ("En qué se mide", f"Segundos en pie, de {n('idp', 'dura'):v}", "Metros", "Metros"),
         ("Red inicial", *(f"{n(r, 'neuronas')} y {n(r, 'conexiones')}" for r in LOS3))]
    return Tabla(columnas=["", *(ROBOTS[r].nombre for r in LOS3)], filas=F, alinea="llll", nota="Los tres son de Gymnasium 1.4.0, en la versión 5 de cada tarea, simulados con MuJoCo 3.17.0. A Hopper y a Walker2d se les quitó el premio por seguir en pie.")


# ------------------------------------------------------------------------------------------------------------------ de un sensor a un motor

SENSOR = 1                                                                         # la inclinación de la barra de abajo (su seno); sus dos neuronas de entrada son la 2 y la 3


def _red(ax, T, J, x, y, ancho, alto, mas, menos):
    """La red del campeón: entradas a la izquierda, la neurona oculta abajo y las dos salidas a la derecha. En color, lo que sale del sensor elegido."""
    neu = J["red"]["neuronas"]; ent, sal, ocu = ([i for i, r in neu if r == q] for q in ("entrada", "salida", "oculta")); P = {}
    for L, xx, a, b in ((ent, x, 0.0, 1.0), (ocu, x + 0.52 * ancho, 0.93, 0.93), (sal, x + ancho, 0.33, 0.67)):
        for k, i in enumerate(L): P[i] = (xx, y + alto * (1 - (a + (b - a) * (k / (len(L) - 1) if len(L) > 1 else 0))))
    color = {2 * SENSOR: mas, 2 * SENSOR + 1: menos, sal[0]: mas, sal[1]: menos}
    for a, b, w in sorted(J["red"]["conexiones"], key=lambda c: c[0] in ent and c[0] in color):
        c = color.get(a) if a in ent else None
        ax.plot(*zip(P[a], P[b]), color=c or T.elige("#c3cad3", "#33415a"), lw=0.2 + 0.06 * abs(w), zorder=4 if c else 3, solid_capstyle="round")
    for i, (px, py) in P.items(): punto(ax, T, px, py, 0.062 if i in ent else 0.095, color.get(i, T.tinta3), z=6)


@figura("controlador", alto=11.95)
def controlador(fig, T, N):
    J = N.json("evoviz/tesis/datos/senales.json"); ax = lienzo(fig); H = alto_de(fig); mas, menos = T.acento, T.grupo["conexiones"]                     # azul: la parte positiva; ocre: la negativa
    Z, I, R = (np.array(J[k]) for k in ("z", "corriente", "tasa")); D = np.array(J["disparos"]); n, v = len(Z), J["ventana"]; fin = n * v; t = np.arange(n + 1) * v
    etapas = (("Sensor", 1.45, f"Cada {N['robot.idp.decide']} llega un valor en una escala común: 0 es lo habitual y 1, dos desvíos.", "inclinación de la barra de abajo"),
              ("Dos neuronas por sensor", 1.75, "Una recibe la parte positiva y la otra la negativa, como una corriente que dura hasta la próxima lectura.", "corriente que recibe cada una, y sus disparos"),
              ("Red de neuronas de pulsos", 2.95, "Es lo que NEAT evoluciona: qué neuronas hay y cómo se conectan. Ésta es la de un campeón.", f"disparos de las {J['neuronas']} neuronas"),
              ("Dos neuronas por motor", 1.75, f"Un lector suma sus disparos y los olvida de a poco, con una constante de {N['ctrl.lector']}. Es la tasa de cada una.", "tasa de cada una"),
              ("Orden al motor", 1.45, "La tasa de una menos la de la otra.\nVa de −1 a 1.", "empuje al carro"))
    y, C, P = H - 0.08, [], []
    for titulo, h, s, senal in etapas:
        C.append(caja(ax, T, 0.95, y - h, 5.8, h, titulo, "" if titulo.startswith("Red") else s, arriba=True)); p = ejes(fig, 8.0, y - h, 7.65, h); P.append(p); y -= h + 0.42
        p.set_xlim(0, fin); p.set_xticks(range(0, fin + 1, 250), [num(m) if titulo == "Orden al motor" else "" for m in range(0, fin + 1, 250)]); guias(p, T)
        for lado in ("left", "bottom"): p.spines[lado].set_visible(False)
        p.text(0, 1, senal, transform=p.transAxes, fontsize=CHICA, color=T.tinta2, va="top", ha="left", zorder=8, path_effects=borde(T))
    for a, b in zip(C, C[1:]): flecha(ax, T, a.aba, b.arr, aire=0.03)
    codo(ax, T, [C[-1].izq, (0.52, C[-1].izq[1]), (0.52, C[0].izq[1]), C[0].izq]); texto(ax, T, 0.24, (C[0].izq[1] + C[-1].izq[1]) / 2, "el robot se mueve y se vuelve a medir", "nota", rotation=90)
    q = C[2]; texto(ax, T, q.x + 0.22, q.y + q.alto - 0.62, etapas[2][2], "nota", ha="left", va="top", ancho=2.5); _red(ax, T, J, q.x + 3.1, q.y + 0.2, 2.4, q.alto - 0.82, mas, menos)

    def marcas(p, donde, nombres): p.set_yticks(donde, nombres, fontsize=CHICA); p.tick_params(axis="y", length=0, pad=4, labelcolor=T.tinta2)

    def con_signo(p, s, tope):
        for signo, c in ((1, mas), (-1, menos)): p.fill_between(t, 0, _sigue(np.clip(s * signo, 0, None) * signo), step="post", color=T.suave(c, 0.72), lw=0, zorder=2)
        p.axhline(0, color=T.linea2, lw=0.6, zorder=3); p.step(t, _sigue(s), where="post", color=T.tinta, lw=1.0, zorder=4)
        p.set_ylim(-1.35 * tope, 2.35 * tope); marcas(p, [-tope, 0, tope], [num(-tope), "0", num(tope)])
    con_signo(P[0], np.clip(Z[:, SENSOR], -1, 1), 1); con_signo(P[4], R[:, 0] - R[:, 1], 0.5); P[4].set_xlabel("milisegundos desde que parte el episodio", fontsize=CHICA, color=T.tinta2, labelpad=2)

    for k, c in ((0, mas), (1, menos)):
        i, b = 2 * SENSOR + k, 1.15 * (1 - k)                                                                         # la corriente como relleno y cada disparo como una raya
        P[1].fill_between(t, b, b + 0.92 * _sigue(I[:, i]) / I.max(), step="post", color=T.suave(c, 0.72), lw=0, zorder=2); P[1].axhline(b, color=T.linea2, lw=0.6, zorder=3)
        P[1].vlines(D[D[:, 1] == i, 0], b, b + 0.70, color=c, lw=0.5, zorder=4)
        w, a, tasa = np.bincount(D[D[:, 1] == 18 + k, 0], minlength=fin), 0.0, []                                     # la cuenta del lector, milisegundo a milisegundo
        for x in w: a = a * np.exp(-1 / N["ctrl.lector"].valor) + x; tasa.append(min(1, a / N["ctrl.lector.tope"].valor))
        P[3].plot(tasa, color=c, lw=1.2, zorder=4 - k)
    P[1].set_ylim(-0.08, 2.85); marcas(P[1], [1.5, 0.35], ["+", "−"])
    P[3].set_ylim(-0.03, 1.28); marcas(P[3], [0, 0.5, 1], ["0", num(0.5), "1"]); P[3].axhline(0, color=T.linea2, lw=0.6, zorder=2)
    color = {2 * SENSOR: mas, 2 * SENSOR + 1: menos, 18: mas, 19: menos}; total = J["neuronas"]; entradas = J["entradas"]
    for k in range(total):
        fila = total - k + (0.8 if k < entradas else 0); P[2].vlines(D[D[:, 1] == k, 0], fila - 0.36, fila + 0.36, color=color.get(k, T.tinta3), lw=0.6, zorder=4)
    P[2].set_ylim(0.2, total + 4.2); marcas(P[2], [total - entradas / 2 + 1.3, 2], ["entrada", "salida"])


def _sigue(s):
    """Un valor por lectura, sostenido hasta la siguiente."""
    return np.append(s, s[-1])
