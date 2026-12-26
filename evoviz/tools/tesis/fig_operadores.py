"""Apoyo, Operadores: figuras y tablas."""
from estilo import GRUPOS, LOS3, METODOS, OPERADORES, ROBOTS, Tabla, alto_de, celdas, figura, grupo_op, lienzo, nombre_op, tabla, texto

FILAS = [[o for o in OPERADORES if grupo_op(o) == g] for g in GRUPOS]                                                # los 11 operadores, grupo por grupo
BLOQUES = (("Mezclas fijas", (("NEAT\nestándar", "idp", "estandar"), ("Uniforme", "idp", "uniforme"), ("Optuna,\npéndulo", "idp", "optuna"), ("Optuna,\nHopper", "hopper", "optuna"))),
           ("AOS sin estado", (("Doble\npéndulo", "idp", "ap"), ("Hopper", "hopper", "ap"), ("Walker2d", "walker", "ap"))),
           ("AOS con estado", (("Doble\npéndulo", "idp", "rlqn"), ("Hopper", "hopper", "rlqn"), ("Walker2d", "walker", "rlqn"))))


@figura("op_reparto", alto=8.0)
def op_reparto(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); nombres, ancho, alto, entre, respiro = 3.92, 1.148, 0.545, 0.28, 0.13       # entre: separación entre bloques; respiro: entre grupos de operadores
    ys, y = [], H - 1.44
    for g in FILAS: ys.append(y); y -= alto * len(g) + respiro
    for g, y0 in zip(FILAS, ys):
        for k, o in enumerate(g): texto(ax, T, nombres - 0.18, y0 - (k + 0.5) * alto, nombre_op(o), ha="right", va="center_baseline")
    texto(ax, T, nombres - 0.18, ys[0] + 0.13, "de cada 100 hijos", "nota", ha="right", va="bottom"); x, fin = nombres, ys[-1] - alto * len(FILAS[-1])
    for titulo, columnas in BLOQUES:
        texto(ax, T, x + 0.03, H - 0.22, titulo, "fuerte", ha="left"); ax.plot([x + 0.025, x + ancho * len(columnas) - 0.025], [H - 0.50] * 2, color=T.linea2, lw=0.6)
        for rotulo, r, m in columnas:
            texto(ax, T, x + ancho / 2, ys[0] + 0.13, rotulo, "nota", va="bottom", linespacing=1.1, fontsize=7.5)
            if N[f"op.{r}.{m}.{FILAS[0][0]}"].hay:
                for g, y0 in zip(FILAS, ys): celdas(ax, T, x, y0, [[N[f"op.{r}.{m}.{o}"].valor] for o in g], T.met[m], ancho, alto, tope=80)
            else: texto(ax, T, x + ancho / 2, (ys[0] + fin) / 2, "pendiente", "tenue", rotation=90)
            x += ancho
        x += entre


@tabla("op_reparto")
def t_op_reparto(N):
    """La lectura de la figura: por método y robot, lo que más pide, lo que sigue y cuántos hijos se quedan sin cambio."""
    F, los3 = [], "Los tres"
    for m, donde in (("estandar", ("idp",)), ("uniforme", ("idp",)), ("optuna", ("idp", "hopper", "walker")), ("ap", LOS3), ("rlqn", LOS3)):
        for k, r in enumerate(donde):
            fila = [METODOS[m].nombre if k == 0 else "", los3 if len(donde) == 1 else ROBOTS[r].nombre]; v = lambda o: N[f"op.{r}.{m}.{o}"]     # noqa: E731
            pide = sorted(OPERADORES, key=lambda o: -float(v(o))) if v("tau").hay else []
            if not pide: fila += [str(v("tau")), None, None, None, None]
            elif float(v(pide[0])) - float(v(pide[-1])) < 0.5: fila += ["todos por igual", f"{v(pide[0]):v}", None, None, f"{v('ninguno'):v}"]
            elif float(v(pide[1])) - float(v(pide[-1])) < 0.5: fila += [nombre_op(pide[0]), f"{v(pide[0]):v}", "los demás, por igual", f"{v(pide[1]):v}", f"{v('ninguno'):v}"]
            else: fila += [x for o in pide[:2] for x in (nombre_op(o), f"{v(o):v}")] + [f"{v('ninguno'):v}"]
            F.append(fila)
    return Tabla(columnas=["Método", "Robot", "Lo que más pide", "", "Lo que sigue", "", "Nacen sin operador"], filas=F, alinea="lllrlrr",
                 nota="De cada 100 hijos, en promedio durante la corrida. Nacen sin operador los hijos a los que no se les pudo aplicar el que les tocaba.")
