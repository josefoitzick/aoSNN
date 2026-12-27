"""Capítulo 6, AOS con estado: figuras y tablas."""
from estilo import CHICA, CUERPO, FIJO, LOS3, METODOS, PENDIENTE, ROBOTS, Tabla, barras_metodos, figura, paneles_robots, tabla


@figura("peores10", alto=7.5)
def peores10(fig, T, N):
    """Las dos cotas que pidió el profesor: la mezcla mala (abajo) y Optuna (arriba), con una raya cortada de una a otra."""
    P = paneles_robots(fig, T)
    for r, ax in P.items():
        y = barras_metodos(ax, T, N, f"p10.{r}"); v = N[f"p10.{r}.mala"].valor
        ax.plot([v] * 2, [y["optuna"] + 0.51, y["rlqn"] + 0.5], color=T.tinta, lw=0.9, ls=(0, (3.5, 2.5)), zorder=7)
    ax = next(iter(P.values())); tr = ax.get_yaxis_transform()
    L = [t.get_text() for t in ax.get_yticklabels()]; Y = list(ax.get_yticks())
    for m, que in {"mala": "cota inferior", "optuna": "cota superior"}.items():
        i = min(range(len(Y)), key=lambda i: abs(Y[i] - y[m])); nombre = L[i]; L[i] = ""
        ax.annotate(nombre, (0, Y[i] - 0.17), xycoords=tr, xytext=(-5, 0), textcoords="offset points", ha="right", va="center_baseline", fontsize=CUERPO, color=T.tinta)
        ax.annotate(que, (0, Y[i] + 0.23), xycoords=tr, xytext=(-5, 0), textcoords="offset points", ha="right", va="center_baseline", fontsize=CHICA, color=T.tinta3)
    ax.set_yticks(Y, L)


@tabla("peores10")
def t_peores10(N):
    filas = [[METODOS[m].nombre, *(x for r in LOS3 for x in (N[f"p10.{r}.{m}"].con_ic, N[f"p10.{r}.{m}.fracasos"]))] for m in ("mala", "estandar", "uniforme", "optuna", "ap", "rlqn")]
    return Tabla(columnas=["Método", *(c for r in LOS3 for c in (f"{ROBOTS[r].nombre} ({ROBOTS[r].unidad})", "Fracasan"))], filas=filas, alinea="lrrrrrr", destaca=[5],
                 nota="Entre corchetes, el intervalo de 95 %. Fracasan: corridas que terminan bajo la mitad del nivel de Optuna. En Walker2d la mezcla de Optuna es la uniforme.")


@tabla("regla_p10")
def t_regla(N):
    """Las preguntas de la regla de la sección 58, una por fila. La respuesta sale del intervalo: si se mueven los datos, cambia sola."""
    def mas(r, b):
        n, d = N[f"regla.{r}.{b}"], N[f"p10d.{r}.rlqn_{b}"]
        if not n.hay: return PENDIENTE
        lo, hi = n.ic; a, z = N[f"p10.{r}.rlqn_{b}"].ic; que = "Sí" if lo > 1 else "No, rinde menos" if z < 1 else "Da lo mismo" if a >= .9 and z <= 1.1 else "Queda arriba, pero no con la seguridad que pedimos" if a > 1 else "No se puede decir"
        return f"{que}: {'+' if d.valor > 0 else ''}{d.v}{FIJO}{ROBOTS[r].unidad} ({n} {n.texto_ic})"

    def abajo(r):
        X = [N[f"p10.{r}.rlqn_{b}"] for b in ("ap", "uniforme")]
        if not all(n.hay for n in X): return PENDIENTE
        return "Sí" if any(n.ic[1] < 1 for n in X) else "No"
    return Tabla(["Desde las 10 peores mezclas, el AOS con estado…", *(ROBOTS[r].nombre for r in LOS3)], [
        ["¿rinde más que seguir con la mezcla mala?", *(mas(r, "mala") for r in LOS3)],
        ["¿rinde más que el AOS sin estado (AP)?", *(mas(r, "ap") for r in LOS3)],
        ["¿rinde más que repartir parejo?", *(mas(r, "uniforme") for r in LOS3)],
        ["¿queda claramente abajo de alguno de esos dos?", *(abajo(r) for r in LOS3)]],
        alinea="llll", nota="Entre paréntesis, cuántas veces rinde lo del otro, con su intervalo: 97.5 % en las dos primeras filas y 99 % en la tercera, como pide la regla. La última usa 95 %.")
