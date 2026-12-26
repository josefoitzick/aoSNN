"""Capítulo 6: la curva de aprendizaje de cada método desde las 10 peores mezclas."""
from estilo import CHICA, LOS3, METODOS, ROBOTS, Linea, Tabla, borde, eje_robot, eje_valor, figura, lineas, paneles_robots, tabla
from numeros_curvas import GENS, alcanza, banda, curvas, linea

ORDEN = ("mala", "uniforme", "ap", "rlqn")


@figura("curvas_p10", alto=7.6)
def curvas_p10(fig, T, N):
    for k, (r, ax) in enumerate(paneles_robots(fig, T, izq=0.75, der=2.45, abajo=1.05, sep=0.75).items()):
        R = ROBOTS[r]; eje_valor(ax, T, 7500, (0, 2500, 5000, 7500)); ax.set_xlabel("generación", fontsize=CHICA, color=T.tinta2, labelpad=2)
        ax.get_xticklabels()[-1].set_ha("right")                                        # si no, el 7500 toca el 0 del panel que sigue
        for lado in ("left", "bottom"): ax.spines[lado].set_visible(False)
        S = []
        for m in ORDEN:
            D = curvas(N, r, m)
            if not D: continue
            lo, hi = banda(D) if m in ("ap", "rlqn") else (None, None); S.append(Linea(METODOS[m].corto, GENS, linea(D), T.met[m], lo, hi, destaca=m == "rlqn"))
        tope, marcas = eje_robot(R, max(float(max(s.y if s.hi is None else s.hi)) for s in S), 1.0); eje_valor(ax, T, tope, marcas, eje="y"); lineas(ax, T, S, final=k == 2)
        if N[f"curva.{r}.rlqn"].valor is None: ax.text(0.5, 0.975, "falta el AOS con estado", transform=ax.transAxes, fontsize=CHICA, color=T.tinta3, ha="center", va="top", path_effects=borde(T)); continue
        q, a = (next(s.y for s in S if s.nombre == METODOS[m].corto) for m in ("rlqn", "ap")); g, v = N[f"curva.{r}.rlqn.alcanza"].valor, a[-1]
        ax.plot([g or GENS[0], 7500], [v, v], color=T.tinta2, lw=0.9, ls=(0, (2, 2)), zorder=5)                              # si nunca llega a ese nivel, la raya va de lado a lado y no lleva punto
        if g is not None: ax.plot([g], [v], "o", ms=5, color=T.met["rlqn"], mec=T.superficie, mew=0.9, zorder=7)
        if k < 2: ax.text(3750, 0.955 * tope, "AOS con estado", fontsize=CHICA, fontweight="semibold", color=T.met["rlqn"], ha="center", va="center", zorder=8, path_effects=borde(T))


@tabla("curvas_p10")
def t_curvas_p10(N):
    F = [[ROBOTS[r].nombre if k == 0 else "", METODOS[m].nombre, N[f"curva.{r}.{m}.comienzo"].con_ic, N[f"curva.{r}.{m}"].con_ic, N[f"curva.{r}.{m}.final"].con_ic] for r in LOS3 for k, m in enumerate(ORDEN)]
    return Tabla(columnas=["Robot", "Método", "Primer cuarto", "Toda la corrida", "Al final"], filas=F, alinea="llrrr", destaca=[3, 7, 11],
                 nota="Nivel de la mejor red de la generación en 20 episodios que no se usan para elegir, en segundos o metros. 50 corridas por fila. Entre corchetes, el intervalo de 95 %.")
