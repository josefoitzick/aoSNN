"""Capítulo 4, ¿importa la mezcla?, primera mitad: figuras y tablas."""
import numpy as np
from matplotlib.patches import Circle

from estilo import (CHICA, CUERPO, GRUPOS, LOS3, OPERADORES, ROBOTS, TITULO, Linea, Tabla, alto_de, borde, eje_valor, ejes, figura, grupo_op, guias, lienzo, lineas, nombre_op, num, paneles, punto, tabla, titulo_panel)
from numeros_mezcla_a import AZAR, CLASES, RECURSOS, REDES_CHICAS, banda_del_azar, cien_mezclas, forma, peores, reparto


# ------------------------------------------------------------------------------------------------------------------- las cien mezclas

@figura("cien_mezclas", alto=8.4)
def f_cien_mezclas(fig, T, N):
    """Las cien mezclas de peor a mejor. La banda es lo que saldría si todas fueran iguales: lo que se sale de ella es la mezcla; lo que queda adentro puede ser suerte."""
    P = paneles(fig, T, [(ROBOTS[r].nombre, ROBOTS[r].medida) for r in LOS3], izq=0.75, der=0.25, arriba=1.25, abajo=1.1, sep=0.95); x = np.arange(1, 101)
    for r, ax in zip(LOS3, P):
        R = ROBOTS[r]; W = cien_mezclas(N, r).mean(axis=1).sort_values(kind="stable"); m = W.to_numpy(); malas = W.index.isin(peores(N, r)); alto = ax.get_position().height * alto_de(fig)
        eje_valor(ax, T, R.eje, R.marcas, eje="y"); ax.set_xlim(-1.5, 102.5); ax.set_xticks([1, 50, 100]); ax.spines["left"].set_visible(False); ax.spines["bottom"].set_color(T.linea2)
        lo, hi = banda_del_azar(N, r); ax.fill_between(x, lo, np.minimum(hi, R.eje), color=T.linea, lw=0, zorder=1.5)
        ax.plot(x[~malas], m[~malas], "o", ms=3.0, color=T.tinta3, mew=0, zorder=4)
        ax.plot(x[malas], m[malas], "o", ms=4.6, color=T.tinta, mec=T.superficie, mew=0.5, zorder=5)
        filas = [("Uniforme", "uniforme"), ("Optuna", "optuna")] if r != "walker" else [("Uniforme y Optuna", "uniforme")]
        tope = max(N[f"cien.{r}.{c}"].valor for _, c in filas)
        for nombre, c in filas:                                                                                           # la de arriba lleva su nombre encima; la otra, debajo y a la derecha
            v = N[f"cien.{r}.{c}"]; encima = v.valor == tope; ax.plot([-1.5, 102.5], [v.valor] * 2, color=T.met[c], lw=1.3, ls=(0, (4, 2.4)), zorder=3)
            ax.text(0 if encima else 101, v.valor + (0.09 if encima else -0.12) * R.eje / alto, f"{nombre}, {v}", ha="left" if encima else "right", va="bottom" if encima else "top", fontsize=CHICA, color=T.tinta, zorder=7)
    mitad = N["cien.idp.mitad"]; P[0].plot([-1.5, 102.5], [mitad.valor] * 2, color=T.rojo, lw=0.9, zorder=3)                 # sólo aquí: en los otros dos, descontada la suerte, no fracasa ninguna
    P[0].text(0, mitad.valor + 0.7, f"la mitad de\nOptuna, {mitad}", fontsize=CHICA, color=T.rojo, va="bottom", linespacing=1.2, zorder=7)
    P[0].text(16.5, 1.7, "las 10 peores", fontsize=CHICA, color=T.tinta, va="center")
    P[2].plot([72, 72], [3.65, 9.35], color=T.linea2, lw=0.6, zorder=2)
    P[2].text(101, 0.55, "si las cien mezclas\nfueran iguales, caerían\nen esta banda", fontsize=CHICA, color=T.tinta2, ha="right", va="bottom", linespacing=1.25)
    P[1].set_xlabel("las cien mezclas, de la peor a la mejor", fontsize=CHICA, color=T.tinta2, labelpad=3)


@tabla("cien_mezclas")
def t_cien_mezclas(N):
    v = lambda c: [N[f"cien.{r}.{c}"] for r in LOS3]                                                                      # noqa: E731
    filas = [["La peor de las cien", *v("peor")], ["El promedio de las cien", *v("promedio")], ["La mejor de las cien", *v("mejor")], ["Mezcla uniforme", *v("uniforme")], ["Mezcla de Optuna", *v("optuna")[:2], "es la uniforme"],
             ["Cuánto cambia entre mezclas", *v("entre")], ["Cuánto cambia entre semillas", *v("dentro")], ["No llegan a la mitad de la de Optuna", *v("fracasan")]]
    return Tabla(columnas=["A media corrida", *(ROBOTS[r].nombre for r in LOS3)], filas=filas, alinea="lrrr",
                 nota="Cada mezcla, con 2 semillas; la uniforme y la de Optuna, con 40. «Cuánto cambia» es el desvío estándar. La última fila descuenta el azar de las semillas.")


# --------------------------------------------------------------------------------------------------------- una mezcla que sirva en los tres

@figura("mezcla_comun", alto=5.6)
def f_mezcla_comun(fig, T, N):
    """Cien puntos por robot: en tinta, las mezclas que sirven."""
    ax = lienzo(fig); H = alto_de(fig); paso = 0.30; x0s = (0.30, 4.25, 8.20, 12.45)
    for x0, c in zip(x0s, (*LOS3, "tres")):
        q = N[f"comun.{c}"]; tres, nada = c == "tres", c == "walker"; y0 = H - 1.20
        ax.text(x0, H - 0.36, "En los tres a la vez" if tres else ROBOTS[c].nombre, fontsize=TITULO, fontweight="semibold", color=T.tinta, va="center_baseline")
        ax.text(x0, H - 0.79, "mezclas que llegan en todos" if tres else f"mezclas que llegan a {N[f'comun.{c}.piso']}", fontsize=CHICA, color=T.tinta2, va="center_baseline")
        for k in range(100):
            i, j = divmod(k, 10); lleno = k < q.valor
            ax.add_patch(Circle((x0 + (j + 0.5) * paso, y0 - (i + 0.5) * paso), 0.105, fc=T.superficie if nada else T.tinta if lleno else T.suave(T.tinta, 0.80), ec=T.linea2, lw=0.7 if nada else 0, zorder=3))
        ax.text(x0, y0 - 10 * paso - 0.40, "No se puede contar" if nada else f"{q:v} de cada 100", fontsize=CUERPO, fontweight="semibold", color=T.tinta, va="center_baseline")
        ax.text(x0, y0 - 10 * paso - 0.80, f"entre {num(q.ic[0], 0)} y {num(q.ic[1], 0)}", fontsize=CHICA, color=T.tinta2, va="center_baseline")
    ax.plot([11.90] * 2, [H - 0.2, H - 1.2 - 10 * paso - 0.95], color=T.linea2, lw=0.6)


@tabla("mezcla_comun")
def t_mezcla_comun(N):
    v = lambda c: [f"{N[f'comun.{c}.{r}']} {N[f'comun.{c}.{r}']:ic}" for r in LOS3]                                       # noqa: E731
    busca = lambda c: f"{N[f'comun.{c}.busqueda']:v}"                                                                     # noqa: E731
    filas = [["Una cualquiera, al azar", "0", *v("cualquiera")], ["La uniforme", "0", f"{N['comun.uniforme.idp']} {N['comun.uniforme.idp']:ic}", "la referencia", "la referencia"],
             ["La mejor de 20 al azar", busca("veinte"), *v("veinte")], ["Las 5 mejores de cien", busca("mejores"), *v("mejores")],
             ["Optuna, una para cada robot", busca("optuna"), "la referencia", f"{N['comun.optuna.hopper']} {N['comun.optuna.hopper']:ic}", "es la uniforme"]]
    return Tabla(columnas=["Cómo se elige la mezcla", "Medias corridas antes", *(ROBOTS[r].nombre for r in LOS3)], filas=filas, alinea="lrrrr",
                 nota="Cuánto rinde una mezcla fija a media corrida según cómo se elige, en % de la mejor referencia de cada robot y con su intervalo de 95 %. Las corridas de antes suman los tres robots. Las mejores se eligen con una semilla, por su peor robot, y se miden con la otra. La mejor de 20 llega al 80 % en los tres robots en {{comun.veinte.acierta}} búsquedas.")


# ------------------------------------------------------------------------------------------------------------- recursos amplios y limitados

@figura("amplios_limitados", alto=7.6)
def f_amplios_limitados(fig, T, N):
    """Las mismas ocho mezclas con los dos recursos: juntas a la izquierda, en abanico a la derecha. En gris, cinco mezclas sorteadas; con nombre, las tres que se usarían."""
    P = paneles(fig, T, [(ROBOTS[r].nombre, ROBOTS[r].medida) for r in LOS3], izq=0.75, der=2.15, arriba=1.25, abajo=1.2, sep=2.35); gris = T.suave(T.tinta3, 0.42)
    for r, ax in zip(LOS3, P):
        R = ROBOTS[r]; eje_valor(ax, T, R.eje, R.marcas, eje="y"); ax.set_xlim(-0.20, 1.15); ax.spines["left"].set_visible(False); ax.spines["bottom"].set_color(T.linea2)
        ax.set_xticks([0, 1], ["150 redes,\ncorrida corta", "20 redes,\ncorrida larga"]); ax.tick_params(axis="x", pad=6); S = []
        for m in AZAR: v = [N[f"amplim.{q}.{r}.{m}"].valor for q in ("amplios", "limitados")]; ax.plot([0, 1], v, color=gris, lw=0.9, zorder=2); ax.plot([0, 1], v, "o", ms=2.8, color=gris, mew=0, zorder=3)
        iguales = N[f"amplim.limitados.{r}.optuna"].valor == N[f"amplim.limitados.{r}.uniforme"].valor
        for m, n, dx in (("estandar", "Estándar", -0.045), ("uniforme", "Uniforme", 0.0), ("optuna", "Optuna", 0.045)):
            a, b = (N[f"amplim.{q}.{r}.{m}"] for q in ("amplios", "limitados"))
            for x, q in ((dx, a), (1 + (0 if iguales and m != "estandar" else dx), b)): ax.plot([x, x], q.ic, color=T.met[m], lw=1.1, zorder=5); ax.plot([x], [q.valor], "o", ms=5, color=T.met[m], mec=T.superficie, mew=0.8, zorder=6)
            S.append(Linea(f"{n} {b:v}", [dx, 1 + (0 if iguales and m != "estandar" else dx)], [a.valor, b.valor], T.met[m]))
        lineas(ax, T, S)
    P[0].text(-0.12, 1.2, "líneas finas,\ncinco mezclas\nal azar", fontsize=CHICA, color=T.tinta2, ha="left", va="bottom", linespacing=1.2)


@tabla("amplios_limitados")
def t_amplios_limitados(N):
    v = lambda q, m: [f"{N[f'amplim.{q}.{r}.azar.peor']:v} a {N[f'amplim.{q}.{r}.azar.mejor']}" if m == "azar" else f"{N[f'amplim.{q}.{r}.{m}']} {N[f'amplim.{q}.{r}.{m}']:ic}" for r in LOS3]     # noqa: E731
    filas = [[f"{n}, {RECURSOS[q].split(' ×')[0]}", *v(q, m)] for q in RECURSOS for m, n in (("estandar", "Tasas estándar"), ("uniforme", "Uniforme"), ("optuna", "De Optuna"), ("azar", "Al azar, la peor y la mejor de cinco"))]
    return Tabla(columnas=["Mezcla y población", *(ROBOTS[r].nombre for r in LOS3)], filas=filas, alinea="lrrr", nota="Cada celda: 20 corridas y su intervalo de 95 %; las mezclas al azar, 10 corridas cada una. Con 150 redes, 1000 generaciones; con 20 redes, 7500. En Walker2d con 20 redes la mezcla de Optuna es la uniforme.")


# --------------------------------------------------------------------------------------------------- qué tienen en común las 10 peores mezclas

@figura("diez_peores", alto=9.4)
def f_diez_peores(fig, T, N):
    M = reparto(N); grupos = [[o for o in OPERADORES if grupo_op(o) == g] for g in GRUPOS]; y, yy = {}, 0.0; u = N["diezp.uniforme"].valor
    for g in grupos:
        for o in g: yy += 1; y[o] = yy
        yy += 0.45
    ultimo = max(y.values()); P = paneles(fig, T, [(ROBOTS[r].nombre, "de cada 100 hijos") for r in LOS3], izq=4.35, der=0.35, arriba=1.25, abajo=0.75, sep=0.75)
    for r, ax in zip(LOS3, P):
        eje_valor(ax, T, 64, (0, 20, 40, 60)); ax.set_ylim(ultimo + 0.7, 0.3); ax.spines["bottom"].set_visible(False); ax.spines["left"].set_color(T.linea2); malas = peores(N, r)
        for o, h in y.items():
            v = N[f"diezp.{r}.{o}"].valor; fuera = N[f"diezp.{r}.{o}.fuera"].valor > 0; c = T.op[o] if fuera else T.suave(T.op[o], 0.68); q = np.array([M[m][o] for m in malas])
            ax.barh(h, v, height=0.66, color=c, zorder=3)
            for dentro, tinta in ((q < v, T.sobre(c) if fuera else T.tinta2), (q >= v, T.tinta2)): ax.plot(q[dentro], [h] * int(dentro.sum()), "o", ms=2.5 if fuera else 2.0, color=tinta, alpha=0.90 if fuera else 0.50, mew=0, zorder=5)
            if fuera: ax.text(max(q.max(), v) + 2.6, h, num(v, 0), fontsize=TITULO, fontweight="semibold", color=T.op[o], va="center_baseline", path_effects=borde(T), zorder=7)
        ax.plot([u] * 2, [0.42, ultimo + 0.6], color=T.met["uniforme"], lw=1.1, ls=(0, (3.5, 2.5)), zorder=6)
        ax.set_yticks(list(y.values()), [nombre_op(o) if r == "idp" else "" for o in y]); ax.tick_params(axis="y", length=0, pad=5)
    P[0].text(u + 2.2, y["add_conn"], f"la uniforme, {num(u, 0)}", fontsize=CHICA, color=T.tinta2, va="center_baseline", path_effects=borde(T), zorder=7)


@tabla("diez_peores")
def t_diez_peores(N):
    filas = [[nombre_op(o).capitalize(), *(f"{N[f'diezp.{r}.{o}']:v} / {N[f'diezp.{r}.{o}.otras']:v}" for r in LOS3)] for o in OPERADORES]
    return Tabla(columnas=["De cada 100 hijos", *(ROBOTS[r].nombre for r in LOS3)], filas=filas, alinea="lrrr", destaca=[i for i, o in enumerate(OPERADORES) if N[f"diezp.idp.{o}.fuera"].valor > 0 or N[f"diezp.walker.{o}.fuera"].valor > 0],
                 nota="En cada celda, el promedio de las 10 peores mezclas y el de las otras 90. En seminegrita, los operadores que se salen de lo que daría el azar en algún robot. La uniforme le da " + f"{N['diezp.uniforme']:v}" + " a cada uno.")


@tabla("diez_peores_lista")
def t_diez_peores_lista(N):
    """Las mezclas de la prueba principal, con todas sus partes: primero las que están entre las 10 peores de los tres robots."""
    M = reparto(N); P = {r: peores(N, r) for r in LOS3}; T = N.csv("results/peores10_mullo.csv"); T = T[T.brazo == "fija"].drop_duplicates(["robot", "mezcla", "semilla"]).sort_values("semilla")
    nivel = {k: g.examen.head(5).mean() for k, g in T.groupby(["robot", "mezcla"])}; esta = {m: [r for r in LOS3 if m in P[r]] for v in P.values() for m in v}
    orden = sorted(esta, key=lambda m: (-len(esta[m]), [LOS3.index(r) for r in esta[m]], m))
    filas = [[str(int(m[1:])), *(num(M[m][o], 0) for o in OPERADORES), *(num(nivel[r, m], 1) if r in esta[m] else None for r in LOS3)] for m in orden]
    corto = dict(zip(OPERADORES, ("Pesos", "Uno", "+C", "−C", "Apag.", "+N", "−N", "Signo", "Tipo", "Corr.", "Tau")))                                   # con los nombres enteros no cabe en la página
    return Tabla(columnas=["N.º", *corto.values(), *(ROBOTS[r].nombre for r in LOS3)], filas=filas, alinea="l" + "r" * 14, destaca=[i for i, m in enumerate(orden) if len(esta[m]) == 3],
                 nota="De cada 100 hijos, cuántos le da la mezcla a cada operador, redondeados. Pesos, perturbar pesos; Uno, reasignar un peso; +C y −C, agregar y borrar conexión; Apag., apagar o prender conexión; +N y −N, agregar y borrar neurona; Signo, invertir signo; Tipo, cambiar tipo de neurona; Corr., corriente base; Tau, constante de tiempo. "
                      "A la derecha, lo que rinde fija en los robots en que quedó entre las 10 peores, promedio de 5 corridas enteras: segundos en el doble péndulo y metros en los otros dos. En seminegrita, las que están en los tres.")


# ---------------------------------------------------------------------------------------------------------- nivel según cómo quedó la red

def dibujo_red(ax, T, x: float, y: float, clase: str, ancho: float = 1.15, alto: float = 0.92):
    """Una red chica para reconocer la clase: entradas a la izquierda, motores a la derecha. (x, y): esquina de abajo a la izquierda, en cm."""
    E = [(x, y + alto * q) for q in (0.04, 0.35, 0.65, 0.96)]; S = [(x + ancho, y + alto * q) for q in (0.27, 0.73)]
    O = [(x + ancho * a, y + alto * b) for a, b in ((0.30, 0.90), (0.42, 0.62), (0.28, 0.40), (0.45, 0.14), (0.60, 0.86), (0.58, 0.44), (0.72, 0.63), (0.70, 0.16))] if clase == "crecida" else []
    if clase == "crecida": L = [(E[3], O[0]), (E[2], O[1]), (E[1], O[2]), (E[0], O[3]), (E[2], O[0]), (E[1], O[5]), (O[0], O[4]), (O[1], O[5]), (O[2], O[3]), (O[3], O[7]), (O[4], O[6]), (O[5], O[6]), (O[5], O[7]), (O[6], S[1]), (O[7], S[0]), (O[4], S[1]), (O[1], O[4]), (E[0], O[2])]
    elif clase == "pelada": L = [(E[2], S[1])]
    else: L = [(a, b) for a in E for b in S]
    for a, b in L: ax.plot([a[0], b[0]], [a[1], b[1]], color=T.linea2, lw=0.7, zorder=2)
    for p in E: ax.add_patch(Circle(p, 0.075, fc=T.tinta3, zorder=4))
    for p in S: ax.add_patch(Circle(p, 0.075, fc=T.tinta3, zorder=4))
    for p in O: ax.add_patch(Circle(p, 0.075, fc=T.grupo["neuronas"], zorder=4))


@figura("forma_red", alto=8.2)
def f_forma_red(fig, T, N):
    filas = (("conserva", "cerca de sus neuronas y\nconexiones iniciales"), ("pelada", "quedó con menos de la\nmitad de las iniciales"), ("crecida", f"quedó con más de {num(1.5)}\nveces las iniciales"))
    abajo, arriba = 0.75, 1.3; P = paneles(fig, T, [(ROBOTS[r].nombre, ROBOTS[r].medida) for r in LOS3], izq=5.35, der=0.35, arriba=arriba, abajo=abajo, sep=0.75); H = alto_de(fig); fila = (H - arriba - abajo) / 3
    for r, ax in zip(LOS3, P):
        R = ROBOTS[r]; X = forma(N, r); malas = X.index.isin(peores(N, r)); eje_valor(ax, T, R.eje, R.marcas); ax.set_ylim(3.5, 0.5); ax.spines["bottom"].set_visible(False); ax.spines["left"].set_color(T.linea2); ax.set_yticks([])
        for k, (c, _) in enumerate(filas, 1):
            for cual, e in ((~malas, dict(ms=3.2, color=T.tinta3, alpha=0.70, mew=0)), (malas, dict(ms=4.6, color=T.tinta, mec=T.superficie, mew=0.5))):
                v = X.nivel[(X.clase == c).to_numpy() & cual].sort_values().to_numpy(); ax.plot(v, k + 0.10 + 0.085 * ((np.arange(len(v)) * 2) % 5 - 2), "o", zorder=4, **e)
            q = N[f"formared.{r}.{c}"]; ax.plot([q.valor] * 2, [k - 0.20, k + 0.36], color=T.tinta, lw=1.6, zorder=6, path_effects=borde(T, 2.0)); ax.text(q.valor, k - 0.24, f"{q}", ha="center", va="bottom", fontsize=CUERPO, fontweight="semibold", color=T.tinta, path_effects=borde(T), zorder=7)
    L = lienzo(fig); punto(L, T, 0.40, 0.42, 0.085); L.text(0.58, 0.42, "las 10 peores", fontsize=CHICA, color=T.tinta, va="center_baseline"); punto(L, T, 2.55, 0.42, 0.06, T.tinta3); L.text(2.70, 0.42, "las otras 90", fontsize=CHICA, color=T.tinta2, va="center_baseline")
    for k, (c, detalle) in enumerate(filas):
        yc = H - arriba - (k + 0.5) * fila - 0.08; dibujo_red(L, T, 0.30, yc - 0.46, c)
        L.text(1.85, yc + 0.40, CLASES[c], fontsize=CUERPO, fontweight="semibold", color=T.tinta, va="center"); L.text(1.85, yc + 0.17, detalle, fontsize=CHICA, color=T.tinta2, va="top", linespacing=1.25)


@tabla("forma_red")
def t_forma_red(N):
    c = lambda r, q: f"{N[f'formared.{r}.{q}']} ({N[f'formared.{r}.{q}.mezclas']:v})"                                     # noqa: E731
    filas = [[CLASES[q], *(c(r, q) for r in LOS3)] for q in ("conserva", "pelada", "crecida")]
    filas.append(["Conserva / no conserva", *(f"{N[f'formared.{r}.razon']} {N[f'formared.{r}.razon']:ic}" for r in LOS3)])
    filas.append(["De las 10 peores, deforman la red", *(N[f"formared.{r}.peores"] for r in LOS3)])
    return Tabla(columnas=["La red al final", *(ROBOTS[r].nombre for r in LOS3)], filas=filas, alinea="lrrr", nota="Nivel promedio a media corrida y, entre paréntesis, cuántas de las cien mezclas son. En Hopper y en Walker2d falta una mezcla, que ganó conexiones.")


# --------------------------------------------------------------------------------------------------------- la cuenta del tamaño de la red

@figura("cuenta_tamano", alto=9.4)
def f_cuenta_tamano(fig, T, N):
    L = N.csv("results/ley_tamano.csv"); y0, alto = 1.25, 7.15; ax = ejes(fig, 4.55, y0, 11.0, alto); marcas = (3, 10, 30, 100, 300); lados = (1, 700)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(3, 520); ax.set_ylim(*lados)
    ax.set_xticks(marcas, [num(m) for m in marcas]); ax.set_yticks((1, *marcas), [""] * 6); ax.set_xticks([], minor=True); ax.set_yticks([], minor=True); guias(ax, T, "x"); guias(ax, T, "y")
    ax.spines["left"].set_visible(False); ax.spines["bottom"].set_visible(False); ax.plot([3, 520], [3, 520], color=T.tinta2, lw=1.0, zorder=3)
    chicas = L.conexiones_iniciales < REDES_CHICAS; nuevos = L.episodios.str.startswith("nuevos")
    ax.plot(L.ley[chicas], L.neuronas_ocultas[chicas], "o", ms=4.2, mfc=T.superficie, mec=T.grupo["conexiones"], mew=1.0, zorder=5, clip_on=False)
    ax.plot(L.ley[~chicas], L.neuronas_ocultas[~chicas], "o", ms=4.2, color=T.grupo["neuronas"], mec=T.superficie, mew=0.4, alpha=0.85, zorder=4, clip_on=False)
    ax.set_xlabel("lo que dice la cuenta: (agregar − borrar) × generaciones", fontsize=CHICA, color=T.tinta2, labelpad=4)
    a = ejes(fig, 0.95, y0, 3.0, alto); a.set_yscale("log"); a.set_ylim(*lados); a.set_xlim(0, 1); a.set_xticks([0.28], ["0"]); a.set_yticks((1, *marcas), [num(m) for m in (1, *marcas)]); a.set_yticks([], minor=True); guias(a, T, "y")
    a.spines["left"].set_visible(False); a.spines["bottom"].set_visible(False)
    for r in ROBOTS: v = N[f"cuentat.uniforme.{r}"].valor; a.plot([0.28], [v], "D", ms=5, color=T.met["uniforme"], mec=T.superficie, mew=0.5, zorder=4); a.text(0.38, v, ROBOTS[r].nombre, fontsize=CHICA, color=T.tinta, va="center", path_effects=borde(T))
    titulo_panel(a, T, "Neuronas ocultas al final de la corrida", "", sobre=0.35)
    a.text(0.02, 1.13, "la uniforme agrega lo\nmismo que borra", fontsize=CHICA, color=T.tinta2, va="bottom", linespacing=1.25, path_effects=borde(T))
    ax.annotate("en la raya, la cuenta acierta", (160, 160), (205, 52), fontsize=CHICA, color=T.tinta2, ha="center", va="top", arrowprops=dict(arrowstyle="-", color=T.linea2, lw=0.6, shrinkA=1, shrinkB=2), path_effects=borde(T))
    ax.text(17.0, 112, "embocar una pelota", fontsize=CHICA, color=T.tinta, ha="center", va="bottom", path_effects=borde(T)); ax.plot([12.4, 16.2], [68, 107], color=T.linea2, lw=0.6, zorder=2); ax.plot([23.6, 19.0], [77, 107], color=T.linea2, lw=0.6, zorder=2)
    ax.text(133, 412, "Hopper, con una mezcla que\nborra muchas conexiones", fontsize=CHICA, color=T.tinta, ha="right", va="center", linespacing=1.2, path_effects=borde(T))
    for yy, chica, s in ((4.6, False, "redes que parten con\n30 conexiones o más"), (2.0, True, "redes más chicas")):
        ax.plot([92], [yy], "o", ms=4.6, mfc=T.superficie if chica else T.grupo["neuronas"], mec=T.grupo["conexiones"] if chica else T.superficie, mew=1.0 if chica else 0.4, zorder=6)
        ax.text(105, yy, s, fontsize=CHICA, color=T.tinta, va="center", linespacing=1.2, path_effects=borde(T))
