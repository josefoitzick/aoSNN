"""Capítulo 3, Cómo se hizo: la elección del controlador, los recursos, las mezclas, Optuna y el examen. (Robots y controlador están en fig_metodo.py.)"""
import numpy as np
from matplotlib.patches import Rectangle

from estilo import ANCHO, CHICA, CUERPO, LOS3, METODOS, ORDEN_DATOS, ROBOTS, TITULO, Barra, Tabla, alto_de, ancho_texto, barras, borde, caja, celdas, codo, ejes, figura, flecha, guias, lienzo, mezcla, nombre_op, num, punto, tabla, texto
from numeros_con_estado import gasto_dicho
from numeros_metodo2 import ELEGIDO, ENTRADAS, GANANCIAS, LECTURAS, LOS4, RECURSOS, lee_trials

# ----------------------------------------------------------------------------------------------------------------- la grilla del controlador

FILAS = {"trace50": "Contar disparos, olvido de 50 ms", "count": "Contar desde la última orden", "trace20": "Contar disparos, olvido de 20 ms", "membrane": "Voltaje de la neurona",
         "latency": "Demora del primer disparo"}
COLUMNAS = {"current": "corriente\ndirecta", "poisson": "pulsos\nal azar", "population": "cinco\nneuronas"}
FINAL = {"idp": 28, "hopper": 40, "walker": 57, "ant": 14}


def _celda(ax, T, x, y, w, h, f, s, fuerte=False):
    """Una celda que se oscurece sólo cuando está cerca de lo mejor: f va de 0 a 1."""
    c = mezcla(T.suave(T.acento, T.elige(0.93, 0.88)), T.acento, min(1, max(0, f)) ** 1.9)
    ax.add_patch(Rectangle((x + 0.025, y + 0.025), w - 0.05, h - 0.05, color=c, zorder=2)); texto(ax, T, x + w / 2, y + h / 2, s, "fuerte" if fuerte else "cuerpo", va="center_baseline", color=T.sobre(c), zorder=4)


@figura("controlador_grilla", alto=10.4)
def controlador_grilla(fig, T, N):
    ax = lienzo(fig); H = alto_de(fig); x0, w, h, sep = 4.95, 1.15, 0.58, 0.24; W = 3 * w; y0 = H - 2.02
    texto(ax, T, 0.08, H - 0.30, "Qué entrada y qué lectura", "titulo", ha="left")
    for i, s in enumerate(("cada par, con su mejor ganancia", "arriba, cómo entra un sensor a la red", "al lado, cómo sale la orden al motor")): texto(ax, T, 0.08, H - 0.76 - 0.37 * i, s, "nota", ha="left")
    for i, (l, s) in enumerate(FILAS.items()): texto(ax, T, x0 - 0.18, y0 - (i + 0.5) * h, s, "fuerte" if l == ELEGIDO[1] else "cuerpo", ha="right", va="center_baseline")
    for k, r in enumerate(LOS3):
        x = x0 + k * (W + sep); R = ROBOTS[r]; alto = max(N[f"grilla.{r}.{e}.{l}"].valor for e in ENTRADAS for l in FILAS)
        texto(ax, T, x, H - 0.30, R.nombre, "titulo", ha="left"); texto(ax, T, x, H - 0.76, R.medida, "nota", ha="left")
        for j, e in enumerate(ENTRADAS):
            texto(ax, T, x + (j + 0.5) * w, y0 + 0.35, COLUMNAS[e], "nota", linespacing=1.05, **(dict(color=T.tinta, fontweight="semibold") if e == ELEGIDO[0] else {}))
            for i, l in enumerate(FILAS): v = N[f"grilla.{r}.{e}.{l}"]; _celda(ax, T, x + j * w, y0 - (i + 1) * h, w, h, v.valor / alto, f"{v:v}", (e, l) == ELEGIDO)
        ax.add_patch(Rectangle((x, y0 - h), w, h, fill=False, ec=T.tinta, lw=1.6, zorder=6))
    # abajo: el par elegido, con cada ganancia
    y1 = 0.92; alto = y0 - 5 * h - 1.0 - y1; y = y1 + alto
    texto(ax, T, 0.08, y + 0.22, "Qué ganancia", "titulo", ha="left")
    for i, s in enumerate(("cuánta corriente le entra a la red por", "cada sensor, con el par elegido")): texto(ax, T, 0.08, y - 0.24 - 0.37 * i, s, "nota", ha="left")
    for i, (s, c, lleno) in enumerate((("la primera búsqueda", T.tinta3, None), ("repetida con la escala\nde sensores definitiva", T.acento, False), ("la elegida", T.acento, True))):
        yy = y - (1.30, 1.83, 2.36)[i]
        if lleno is None: ax.plot([0.12, 0.62], [yy, yy], color=c, lw=1.1, zorder=3); punto(ax, T, 0.37, yy, 0.05, c)
        else: ax.plot([0.37, 0.37], [yy - 0.19, yy + 0.19], color=c, lw=1.0, zorder=3); punto(ax, T, 0.37, yy, 0.10 if lleno else 0.07, c, hueco=not lleno)
        texto(ax, T, 0.82, yy, s, "nota", ha="left", va="center", linespacing=1.15)
    for k, r in enumerate(LOS3):
        p = ejes(fig, x0 + k * (W + sep) + 0.20, y1, W - 0.30, alto); p.set_xscale("log"); p.set_xlim(4.3, 131)
        tope, marcas = (36, (0, 10, 20, 30)) if r == "idp" else (14.4, (0, 4, 8, 12))
        p.set_ylim(0, tope); p.set_yticks(marcas, [num(m) for m in marcas]); guias(p, T, "y"); p.minorticks_off(); p.set_xticks([5, 10, 20, 40, 80], ["5", "10", "20", "40", "80"]); p.tick_params(axis="x", labelsize=CHICA, labelcolor=T.tinta2)
        if k == 0: p.set_xlabel("ganancia", fontsize=CHICA, color=T.tinta2, labelpad=2, loc="left")
        p.spines["left"].set_visible(False); p.plot(GANANCIAS, [N[f"gana1.{r}.{g}"].valor for g in GANANCIAS], "-o", color=T.tinta3, lw=1.1, ms=3, zorder=3)
        for g in (g for g in GANANCIAS if f"gana2.{r}.{g}" in N):
            q = N[f"gana2.{r}.{g}"]; es = g == FINAL[r]; p.plot([g, g], q.ic, color=T.acento, lw=1.0, zorder=4)
            p.plot([g], [q.valor], "o", ms=6 if es else 4, color=T.acento, mfc=T.acento if es else T.superficie, mew=1.1, zorder=5)
            if es: p.text(g, q.ic[1] + tope * 0.025, str(g), ha="center", va="bottom", fontsize=CUERPO, fontweight="semibold", color=T.tinta, path_effects=borde(T), zorder=6)


@tabla("controlador_grilla")
def t_controlador_grilla(N):
    todos = [(e, l) for e in ENTRADAS for l in LECTURAS]; orden = sorted(todos, key=lambda p: -N[f"grilla.puntaje.{p[0]}.{p[1]}"].valor)
    v = lambda r, e, l: f"{N[f'grilla.{r}.{e}.{l}']:v}" if f"grilla.{r}.{e}.{l}" in N else None                                                              # noqa: E731
    filas = [[ENTRADAS[e], LECTURAS[l], *(v(r, e, l) for r in LOS4), f"{N[f'grilla.puntaje.{e}.{l}']:v}"] for e, l in orden]
    return Tabla(["Entrada", "Lectura", "Doble péndulo (s)", "Hopper (m)", "Walker2d (m)", "Ant (m)", "Puntaje"], filas, "llrrrrr", destaca=[orden.index(ELEGIDO)],
                 nota="Cada par, con la mejor de sus diez ganancias. El puntaje es el promedio, entre los robots, de la parte que el par alcanza de lo mejor de cada robot. En Ant se corrieron los cinco pares con corriente y sólo dos de los demás, con tres ganancias y 10 corridas en cada una. Donde falta Ant, el promedio es de los otros tres robots.")


@tabla("controlador_parametros")
def t_controlador_parametros(N):
    v = lambda c, f=1: [num(f * N[f"robot.{r}.{c}"].valor, 0) for r in LOS3]                                      # noqa: E731
    igual = lambda s: [s] * 3                                                                                       # noqa: E731
    return Tabla(["Parámetro", *(ROBOTS[r].nombre for r in LOS3), "Cómo se fijó"], [
        ["Sensores", *v("sensores"), "Los que entrega la librería"], ["Motores", *v("motores"), "Los del robot"], ["Cada cuánto decide (ms)", *v("decide"), "Lo fija la librería"],
        ["Neuronas de entrada", *v("sensores", 2), "Dos por sensor"], ["Neuronas de salida", *v("motores", 2), "Dos por motor"], ["Conexiones al empezar", *v("conexiones"), "Cada entrada con cada salida"],
        ["Ganancia de entrada", *v("ganancia"), "Se buscó en cada robot"], ["Olvido del lector (ms)", *igual(f"{N['ctrl.lector']:v}"), "Elegido entre 15 combinaciones"],
        ["Disparos por segundo que dan la orden máxima", *igual("200"), "Fijo"], ["Caída de una corriente que excita, al empezar (ms)", *igual(f"{N['ctrl.exc']:v}"), "Del simulador; un operador la cambia"],
        ["Caída de una corriente que frena, al empezar (ms)", *igual(f"{N['ctrl.inh']:v}"), "Del simulador; un operador la cambia"], ["Paso de la simulación (ms)", *igual("1"), "Fijo"], ["Neuronas ocultas, máximo", *igual(f"{N['neat.ocultas']:v}"), "Fijo"]], "lrrrl")


# --------------------------------------------------------------------------------------------------------------------------------- Optuna

def _clave(ax, T, x, y, cosas):
    """Una fila de signos con su nombre, separados según lo que mide cada uno. cosas: (dibujo, texto), con dibujo(x, y) de medio centímetro."""
    for dibujo, s in cosas: dibujo(x, y); t = texto(ax, T, x + 0.50, y, s, "nota", ha="left", va="center_baseline"); x += 0.50 + ancho_texto(s, CHICA) + 0.42                          # noqa: F841
    return x


def _con_nota(ax, T, x, y, titulo, nota, clase="fuerte"):
    """Un nombre en seminegrita y, en la misma línea, su explicación."""
    texto(ax, T, x, y, titulo, clase, ha="left", va="baseline"); texto(ax, T, x + ancho_texto(titulo, TITULO if clase == "titulo" else CUERPO, "semibold") + 0.20, y, nota, "nota", ha="left", va="baseline")


def _tramo(ax, T, x1, x2, y, s, color, ha="center"):
    """Bajo el eje, de dónde salió un grupo de puntos: una raya y su nombre."""
    ax.plot([x1, x2], [y, y], color=color, lw=2.2, solid_capstyle="butt", zorder=3); texto(ax, T, (x1 + x2) / 2 if ha == "center" else x2 + 0.05, y - 0.26, s, "nota", ha=ha)


@figura("optuna", alto=9.35)
def optuna(fig, T, N):
    """Con recursos limitados. Arriba, la búsqueda: el primer trial son las tasas estándar y el segundo, la uniforme. Abajo, la elegida y la uniforme corridas otra vez. Lo de recursos amplios va en la tabla."""
    ax = lienzo(fig); H = alto_de(fig); x0, sep, der, h = 1.62, 0.84, 0.34, 3.25; W = (ANCHO - x0 - der - 2 * sep) / 3; azul, gris, oscuro = T.met["optuna"], T.met["estandar"], T.met["uniforme"]; y = H - 2.52 - h
    _con_nota(ax, T, 0.0, H - 0.36, "La búsqueda", "30 mezclas en cada robot, cada una en 3 medias corridas de 20 redes", "titulo")
    circulo = lambda c, r: lambda x, y: punto(ax, T, x + 0.25, y, r, c)                                         # noqa: E731
    _clave(ax, T, 0.0, H - 0.90, [(circulo(T.tinta3, 0.055), "una mezcla (un trial)"), (circulo(gris, 0.095), "tasas estándar"), (circulo(oscuro, 0.095), "uniforme"), (circulo(azul, 0.110), "la elegida"),
                                  (lambda x, y: ax.plot([x + 0.02, x + 0.34], [y, y], color=azul, lw=1.6), "la mejor hasta ahí")])
    for k, r in enumerate(LOS3):
        x1 = x0 + k * (W + sep); R = ROBOTS[r]; texto(ax, T, x1, H - 1.62, R.nombre, "titulo", ha="left"); texto(ax, T, x1, H - 2.04, R.medida, "nota", ha="left")
        p = ejes(fig, x1, y, W, h); d = lee_trials(N, "limitados", r); x, v = d.numero.to_numpy(), d.x.to_numpy(); alto = R.eje; i = int(v.argmax())
        p.set_xlim(0, 31.9); p.set_ylim(0, alto); p.set_yticks(R.marcas, [num(m) for m in R.marcas]); guias(p, T, "y"); p.spines["left"].set_visible(False)
        p.set_xticks([1, 10, 20, 30], ["1", "10", "20", "30"]); p.tick_params(axis="x", labelsize=CHICA, labelcolor=T.tinta2, pad=4.6)
        X = lambda u: x1 + u * W / 31.9; g = int(N[f"trial.limitados.{r}.guia"].valor)                            # noqa: E731
        texto(ax, T, X(0) - 0.06, y - 0.285, "trial", "nota", ha="right"); _tramo(ax, T, X(0.6), X(g - 0.6), y - 0.60, "al azar", T.tinta3); _tramo(ax, T, X(g - 0.4), X(30.4), y - 0.60, "Optuna", azul)     # de dónde salió cada una
        p.plot([2, 30.5], [v[1]] * 2, color=oscuro, lw=0.8, ls=(0, (3.5, 2.5)), zorder=2); p.step([*x, 30.5], [*np.maximum.accumulate(v), v.max()], where="post", color=azul, lw=1.6, zorder=3)
        p.plot(x[2:], v[2:], "o", ms=3, color=T.tinta3, mew=0, zorder=4); p.plot([1], [v[0]], "o", ms=5.2, color=gris, mew=0, zorder=5); p.plot([x[i]], [v[i]], "o", ms=7.2 if i == 1 else 6, color=azul, mew=0, zorder=5)
        p.plot([2], [v[1]], "o", ms=5.2 if i != 1 else 4.4, color=oscuro, mew=0, zorder=6)
        p.text(x[i] + (2.2 if i == 1 else 0), v[i] + alto * 0.045, num(v[i], 1) + (", la uniforme" if i == 1 else ""), ha="left" if i == 1 else "center", va="bottom", fontsize=CUERPO, color=T.tinta, path_effects=borde(T), zorder=7)
    y -= 1.62; _con_nota(ax, T, 0.0, y, "La elegida contra la uniforme", "las dos, repetidas en 40 medias corridas nuevas", "titulo")
    for k, r in enumerate(LOS3):
        Z = {m: N[f"trial.repetida.limitados.{r}.{m}"] for m in ("uniforme", "optuna") if f"trial.repetida.limitados.{r}.{m}" in N}; assert "optuna" in Z or int(N[f"trial.limitados.{r}.numero"].valor) == 2, r
        barras(ejes(fig, x0 + k * (W + sep), 0.42, W, y - 0.30 - 0.42), T, [Barra(METODOS[m].corto, Z[m].valor, T.met[m], Z[m].ic) if m in Z else Barra(METODOS[m].corto, None, T.met[m], falta="eligió la uniforme") for m in ("uniforme", "optuna")],
               ROBOTS[r].eje, ROBOTS[r].marcas, nombres=k == 0)


# ------------------------------------------------------------------------------------------------------------------------------- los recursos

@figura("recursos", alto=8.15)
def recursos(fig, T, N):
    """Arriba, las dos formas de gastar lo mismo, dibujadas a la misma escala; abajo, los hijos que le tocan a cada operador en una generación."""
    ax = lienzo(fig); H = alto_de(fig); e, v = 12.3 / 7500, 3.2 / 150; base = H - 4.55; x = {"amplios": 0.95, "limitados": 3.60}; color = T.suave(T.acento, 0.18)      # e y v: cm por generación y por red
    texto(ax, T, 0.0, H - 0.30, "Una corrida: el mismo gasto, con otra forma", "titulo", ha="left")
    for q, (redes, gens) in RECURSOS.items():
        ancho, alto = gens * e, redes * v; ax.add_patch(Rectangle((x[q], base), ancho, alto, color=color, zorder=2))
        texto(ax, T, x[q] + ancho / 2, base - 0.24, f"{gens} generaciones", "nota"); texto(ax, T, x[q] - 0.14, base + alto / 2, f"{redes}\nredes", "nota", ha="right", linespacing=1.05)
        texto(ax, T, x[q], base + alto + 0.28, f"Recursos {q}", "fuerte", ha="left")
    xm = x["limitados"] + 6.1; texto(ax, T, xm, base + 2.55, f"150 × 1000  =  20 × 7500  =  {N['rec.evaluaciones']:v} evaluaciones", "titulo", fontweight="regular"); texto(ax, T, xm, base + 2.08, "una evaluación es probar una red en cuatro episodios", "nota")
    y = base - 1.12; s = "Una generación: los hijos que le tocan a cada uno de los 11 operadores"; texto(ax, T, 0.0, y, s, "titulo", ha="left"); texto(ax, T, ancho_texto(s, 10.5, "semibold") + 0.2, y - 0.02, "si se reparten parejo", "nota", ha="left")
    paso, x0 = 0.185, 3.60; W = (ANCHO - 0.1 - x0) / 11
    for q, n, yy in (("amplios", [13] * 11, y - 0.92), ("limitados", [2] * 8 + [1] * 3, y - 1.92)):
        assert abs(sum(n) - N[f"rec.{q}.hijos"].valor) < 0.7, q
        texto(ax, T, 0.0, yy + 0.17, f"{RECURSOS[q][0]} redes", "fuerte", ha="left"); texto(ax, T, 0.0, yy - 0.22, f"{N[f'rec.{q}.hijos']}, {N[f'rec.{q}.por_operador']:v} por operador", "nota", ha="left")
        for i, c in enumerate(n):
            for j in range(c): punto(ax, T, x0 + i * W + 0.10 + paso * (j % 5), yy + paso * (1 - j // 5), 0.070, T.acento)


@tabla("recursos")
def t_recursos(N):
    v = lambda c: [f"{N[f'rec.{q}.{c}']:v}" for q in RECURSOS]                                                      # noqa: E731
    return Tabla(["", "Recursos amplios", "Recursos limitados"], [
        ["Redes en cada generación", *v("redes")], ["Generaciones", *v("generaciones")], ["Evaluaciones", *[f"{N['rec.evaluaciones']:v}"] * 2], ["Especies que se buscan", *(f"{N[f'neat.especies.{q}']:v}" for q in RECURSOS)],
        ["Hijos en cada generación", *v("hijos")], ["Hijos por operador en cada generación, repartidos parejo", *v("por_operador")], ["Generaciones que tarda un operador en juntar 300 hijos", *v("ventana")]],
        nota="Los hijos se contaron en las corridas con la mezcla uniforme. El AOS sin estado (AP) recuerda 300 premios de cada operador. Los junta antes que 300 hijos, porque un hijo bueno también premia a los operadores de sus antepasados.")


@tabla("optuna")
def t_optuna(N):
    filas = []
    for q in ("limitados", "amplios"):
        for r in LOS3:
            k = f"trial.{q}.{r}"; z = lambda m: N[f"trial.repetida.{q}.{r}.{m}"].con_ic if f"trial.repetida.{q}.{r}.{m}" in N else None                    # noqa: E731
            u = N[f"{k}.numero"].valor == 2; filas.append([q.capitalize(), f"{ROBOTS[r].nombre} ({ROBOTS[r].unidad})", f"{N[f'{k}.estandar']:v}", f"{N[f'{k}.uniforme']:v}", f"{N[f'{k}.mejor']:v}", f"{N[f'{k}.numero']:v}", "la uniforme" if u else z("optuna"), z("uniforme")])
    return Tabla(["Recursos", "Robot", "Tasas estándar", "Uniforme", "Mejor trial", "Cuál fue", "La mejor, repetida", "La uniforme, repetida"], filas, "llrrrrrr",
                 nota="Repetidas con semillas nuevas: con recursos limitados, 40 medias corridas; con amplios, 20 corridas enteras. Entre corchetes, el intervalo de 95 %.")


# ------------------------------------------------------------------------------------------------------------------------------- las mezclas

@tabla("mezclas")
def t_mezclas(N):
    assert all(abs(N[f"tasa.idp_amplios.{o}"].valor - N[f"tasa.hopper_amplios.{o}"].valor) < 0.05 and abs(N[f"tasa.walker_limitados.{o}"].valor - 100 / 11) < 0.05 for o in ORDEN_DATOS)
    M = {"Tasas estándar": "estandar", "Uniforme": "uniforme", "Péndulo, 20 redes": "idp_limitados", "Hopper, 20 redes": "hopper_limitados", "Walker2d, 20 redes": "walker_limitados", "Péndulo y Hopper, 150 redes": "idp_amplios", "Walker2d, 150 redes": "walker_amplios"}
    return Tabla(["Operador", *M], [[nombre_op(o)[0].upper() + nombre_op(o)[1:], *(f"{N[f'tasa.{m}.{o}']:v}" for m in M.values())] for o in ORDEN_DATOS],
                 nota="De cada 100 hijos, cuántos pide cada mezcla con cada operador. Las cinco de la derecha son las que eligió Optuna, con 20 o con 150 redes. Por el redondeo, una columna puede no sumar 100.")


# ------------------------------------------------------------------------------------------------------------------- lo que fijan NEAT y cada método

@tabla("corrida")
def t_corrida(N):
    """El algoritmo de una corrida, en el orden en que lo hace el programa (src/population.cpp: run, reproduce, makeChild, applyOperator, evaluate, assignCredit, speciate)."""
    n = lambda k: N[f"neat.{k}"]; q = lambda k: N[f"metq.{k}"]                                                      # noqa: E731
    return Tabla(["Cuándo", "Paso", "Qué se hace"], [
        ["Al empezar", "Primera población", f"{N['rec.amplios.redes']:v} o {N['rec.limitados.redes']} sin neuronas ocultas, con cada entrada unida a cada salida y pesos al azar. Se prueban y se agrupan en especies."],
        ["En cada generación", "1. Hijos por especie", f"Se reparten según el puntaje promedio de cada especie. La que lleva más de {n('estanca')} sin mejorar no tiene hijos, salvo que tenga a la mejor red. En las de {n('elite')} o más, la mejor pasa sin cambios."],
        ["", "2. Padres y cruce", f"Se toma un padre al azar entre el {n('padres')} mejor de la especie. A {n('cruce'):v} de cada 100 hijos se les busca otro, y se cruzan."],
        ["", "3. Operador", f"Se sortea uno con la mezcla de ese momento y se le aplica al hijo. Si no se puede aplicar se sortea otro, hasta {n('intentos')}. El AOS con estado (Q-learning tabular) sortea sólo entre los que se pueden."],
        ["", "4. Prueba", f"Todas las redes controlan al robot en los mismos {n('episodios')}, que son nuevos en cada generación. El promedio es su puntaje. Si una supera el mejor de la corrida, se guarda."],
        ["", "5. Premio, sólo con el AOS sin estado (AP)", "Cada operador cobra por los hijos que acaba de crear, y la mezcla se mueve hacia el de mejor nota."],
        ["", "6. Especies", "Cada red entra a la primera especie que se le parece. Se compara con una red de esa especie, sacada al azar. Si no se parece a ninguna, forma otra."],
        [f"Cada {q('cada')}", "Tabla, sólo con el AOS con estado (Q-learning tabular)", "Se mide el tamaño promedio de las redes y se busca su fila en la tabla. La mezcla que sale vale hasta la próxima vez."],
        ["Cada 375 generaciones, o 50 con recursos amplios", "Curva", "La mejor red de la generación se prueba en 20 episodios aparte. No cambia nada de la corrida."],
        ["Al terminar", "Examen", f"La red que se guardó controla al robot en {n('examen')} nuevos. Ese promedio es el nivel de la corrida."]], "lll")


@tabla("neat_parametros")
def t_neat_parametros(N):
    n = lambda k: N[f"neat.{k}"]; f = n("tau.cambio").valor                                                         # noqa: E731
    return Tabla(["", "Parámetro", "Valor", "Qué significa"], [
        ["Población", "Redes en cada generación", f"{N['rec.amplios.redes']:v} o {N['rec.limitados.redes']:v}", "Según los recursos"],
        ["", "Especies que se buscan", f"{n('especies.amplios'):v} o {n('especies.limitados'):v}", "Grupos de redes parecidas, que compiten entre sí por los hijos"],
        ["", "Hijos de cada especie", "Según su puntaje", "El promedio de sus redes, contado desde la peor red de la generación"],
        ["", "Pueden tener hijos", f"{n('padres')} de cada especie", "Las de mejor puntaje, y al menos una. Entre ellas se elige al azar"], ["", "Pasa sin cambios", "La mejor red", f"En las especies de {n('elite')} o más"],
        ["", "Una especie se elimina", f"Tras {n('estanca')}", "Sin mejorar. Se salva la que tiene a la mejor red de todas"],
        ["Un hijo", "Se le buscan dos padres", f"{n('cruce')}", "Los demás parten como copia de uno, y también si sale dos veces el mismo"], ["", "Con padres de especies distintas", f"{n('entre')}", "De esos cruces"],
        ["", "Conexión apagada en un padre", f"{n('apagada')}", "De las veces sigue apagada en el hijo"],
        ["", "Cambio que recibe", "Uno", f"Con uno de los 11 operadores. Si no se puede aplicar se sortea otro, hasta {n('intentos')}"],
        ["Distancia entre redes", "Conexiones que sólo tiene una", f"× {n('c.disjuntos'):v}", "Divididas por las conexiones de la red más grande, si tiene 20 o más"],
        ["", "Diferencia de pesos", f"× {n('c.pesos'):v}", f"Promedio en las conexiones que comparten. Una diferencia de {n('peso.max').valor / 4:.0f} cuenta como 1"],
        ["", "Neuronas de otro tipo", f"× {n('c.tipos'):v}", "Como parte de las neuronas que comparten"],
        ["", "Límite entre especies", f"{n('umbral'):v} al empezar", f"Se corre {n('umbral.paso'):v} por generación, hacia el número de especies que se busca"],
        ["Red inicial", "Conexiones", "Todas", "Cada neurona de entrada con cada neurona de salida. Sin neuronas ocultas"], ["", "Pesos", f"Entre 0 y {n('peso.inicial'):v}", f"Al azar. {n('excita')} excitan y el resto frena"],
        ["Tamaño de un cambio", "Perturbar pesos", f"Desvío de {n('peso.cambio'):v}", f"Le suma un número al azar a {n('peso.parte')} de los pesos. Ninguno pasa de {n('peso.max'):v}"],
        ["", "Reasignar un peso", f"Entre 0 y {n('peso.max'):v}", "Un peso nuevo, al azar, para una conexión"], ["", "Corriente base", f"Desvío de {n('base.cambio'):v}", f"En una neurona. Queda entre {n('base.min'):v} y {n('base.max'):v}"],
        ["", "Constante de tiempo", f"× {num(np.exp(-f), 2)} a {num(np.exp(f), 2)}", f"En una neurona, y dos de cada tres veces en ese rango. Queda entre {n('tau.min'):v} y {n('tau.max')}"],
        ["Tope", "Neuronas ocultas", f"{n('ocultas'):v}", "Al llegar ahí ya no se agregan"]], "llll")


@tabla("metodos_parametros")
def t_metodos_parametros(N):
    q = lambda k: N[f"metq.{k}"]                                                                                    # noqa: E731
    fijas, nada = "Nada: pide siempre lo mismo", "Ninguna"
    return Tabla(["Método", "Qué cambia durante la corrida", "Parámetros", "Corridas previas por robot"], [
        ["Mezcla mala", fijas, "Una de las 10 peores entre cien sorteadas", nada], ["NEAT con las tasas estándar", fijas, f"{N['tasa.estandar.perturb_w']} perturbar pesos, {N['tasa.estandar.add_conn']} agregar conexión, {N['tasa.estandar.reassign_w']} reasignar un peso y el resto a los otros ocho", nada],
        ["Mezcla uniforme", fijas, "1 de cada 11 hijos a cada operador", nada], ["Mezcla de Optuna", fijas, "Una mezcla por robot: la mejor de 30 trials de 3 corridas", f"{N['gasto.optuna']}"],
        ["AOS sin estado (AP)", "La mezcla, en cada generación, según el premio que ganan los hijos de cada operador", f"Entre {N['ap.pmin']} y {N['ap.pmax']} por operador; β = {N['ap.beta']}; recuerda {N['ap.ventana']} por operador; cobran {N['ap.linaje']}, con γ = {N['ap.gamma']}", nada],
        ["AOS con estado (Q-learning tabular)", f"El operador preferido, cada {q('cada')}, según cuántas neuronas y conexiones tiene la red", f"Tabla de 9 casillas; {q('parte')} al preferido y {q('resto')} a cada uno de los otros diez; premio a {q('tramos')}, con descuento de {q('descuento')}",
         f"{gasto_dicho(N)}, medias corridas"]], "llll", nota="Todos con 20 redes y 7500 generaciones. El AOS sin estado se eligió una sola vez entre 37 variantes, con otras corridas." + ("" if N.hay("p10.walker.rlqn") else " El AOS con estado en Walker2d está pendiente."))


# --------------------------------------------------------------------------------------------------------------------------------- el examen

@figura("medida", alto=8.5)
def medida(fig, T, N):
    """Arriba, los tres pasos; abajo, un campeón de verdad: los 4 episodios con que se eligió y los 100 de su examen."""
    J = N.json("evoviz/tesis/datos/examen_ejemplo.json"); u = ROBOTS["idp"].por_unidad; E, X = np.array(J["eligieron"]) / u, np.array(J["examen"]) / u
    ax = lienzo(fig); H = alto_de(fig); w, h, sep = 4.75, 1.95, 0.80; y = H - 0.12 - h; C = []
    for i, (a, b) in enumerate((("En cada generación", "Cada red se prueba en 4 episodios, los mismos para todas. Su puntaje es el promedio."), ("Al terminar la corrida", "De todas las redes de la corrida se guarda la que sacó el mejor puntaje."),
                                ("El examen", "La misma red, en 100 episodios nuevos. Ese promedio es el nivel de la corrida."))):
        C.append(caja(ax, T, 0.05 + i * (w + sep), y, w, h, a, b, color=T.acento if i == 2 else None))
    for a, b in zip(C, C[1:]): flecha(ax, T, a.der, b.izq)
    y0 = 0.98; x0, largo = 5.1, 10.3; X0 = lambda s: x0 + largo * s / 50                                            # noqa: E731
    texto(ax, T, 0.05, y - 0.72, "Una red del doble péndulo", "titulo", ha="left"); texto(ax, T, 0.05 + ancho_texto("Una red del doble péndulo", 10.5, "semibold") + 0.2, y - 0.74, "cada punto es un episodio", "nota", ha="left")
    paso = 0.165; ancho = 5 / 3                                                     # segundos por columna de puntos
    def nube(v, base, color):                                                       # los que llegan al final van en su propia columna: así los puntos de ahí son los que dice el letrero
        k = np.where(v > 49.9, 30, np.minimum((v / ancho).astype(int), 29)); lleno = {}
        for j in sorted(range(len(v)), key=lambda j: (k[j], v[j])):
            n = lleno.get(k[j], 0); lleno[k[j]] = n + 1; x = X0((k[j] + 0.5) * ancho) if k[j] < 30 else X0(50) + 0.17; punto(ax, T, x + paso * (n % 2 - 0.5), base + 0.09 + paso * (n // 2), 0.068, color)
    for v, base, a, k, color, sube in ((E, y - 1.95, "Los 4 con que se eligió", "elegir", T.tinta3, 0.22), (X, y0, "Los 100 de su examen", "examen", T.acento, 1.18)):
        n = N[f"examen.ejemplo.{k}"]; ax.plot([X0(0), X0(50) + 0.36], [base, base], color=T.linea2, lw=0.8, zorder=1); nube(v, base, color)
        texto(ax, T, 0.05, base + sube + 0.40, a, "fuerte", ha="left"); texto(ax, T, 0.05, base + sube, f"promedio: {n}", "nota", ha="left")
    m = X0(X.mean()); ax.plot([m, m], [y0, y0 + 1.30], color=T.tinta, lw=1.2, zorder=4); texto(ax, T, m, y0 + 1.72, f"{N['examen.ejemplo.examen']}\nel nivel que se informa", "nota", color=T.tinta, linespacing=1.15)
    texto(ax, T, X0(2.1), y0 + 1.72, f"{N['examen.ejemplo.pronto'].valor:.0f} se caen\nantes de 5 s", "nota", ha="left", linespacing=1.15); texto(ax, T, X0(47.6), y0 + 2.30, f"{N['examen.ejemplo.completos'].valor:.0f} aguantan\nlos 50 s", "nota", ha="right", linespacing=1.15)
    for s in range(0, 51, 10): texto(ax, T, X0(s), y0 - 0.24, str(s), "nota")
    texto(ax, T, X0(0) - 0.08, y0 - 0.66, "segundos en pie, de 50", "nota", ha="left")


@tabla("medida")
def t_medida(N):
    filas = []
    for r, que in (("idp", "Un segundo en pie"), ("hopper", "Un metro"), ("walker", "Un metro")):
        R = ROBOTS[r]; k = f"examen.limitados.{r}"; filas.append([R.nombre, que, f"{R.por_unidad}", f"{N[f'robot.{r}.dura']}", f"{N[f'{k}.elegir']}", f"{N[f'{k}.examen']}"])
    return Tabla(["Robot", "Unidad", "Puntos que vale", "Episodio completo", "Puntaje con que se eligió", "Examen"], filas, "llrrrr", nota="Las dos últimas columnas son el promedio de las 20 corridas con la mezcla uniforme y recursos limitados.")


# ---------------------------------------------------------------------------------------------------------------------- semillas y campañas

@tabla("estadistica")
def t_estadistica(N):
    return Tabla(["Para qué", "Semillas", "Corridas por caso"], [
        ["Elegir el controlador", "1 a 20", "20"], ["Elegir la mezcla de Optuna", "10 000 a 10 292", "3 por trial"], ["Elegir el AOS sin estado, recursos amplios", "501 a 510", "10"], ["Elegir el AOS sin estado, recursos limitados", "701 a 710", "10"],
        ["Medir las cien mezclas", "801 y 802", "2 por mezcla"], ["Elegir las 10 peores entre las 25 peores", "803 a 806", "4 más por mezcla"], ["Entrenar el AOS con estado", "2001 a 2260", "1 por semilla"], ["Elegir entre versiones del AOS con estado", "3001 a 3030", "2 por mezcla"],
        ["Comparar los métodos en las 10 peores", "1001 a 1140, 5 por mezcla", "50 por método"], ["Las líneas de referencia de esa comparación", "851 a 890", "40"], ["Confirmar esa comparación, pendiente", "1006 a 1150, otras 10 por mezcla", "100 por método"]], "lll")


@tabla("campanas")
def t_campanas(N):
    c = lambda k: f"{N[f'camp.{k}']:v}"                                                                             # noqa: E731
    return Tabla(["Campaña", "Qué pregunta contestó", "Corridas", "Dónde están los datos"], [
        ["Tareas y robots, octubre y noviembre", "¿En qué tareas se nota elegir bien el operador?", c("octubre"), "datos_tesis, «Antes de la tesis final»"],
        ["Elegir el controlador", "¿Qué entrada, qué lectura y qué ganancia?", c("control"), "datos_tesis, P0 y P0v2"], ["Configuraciones de NEAT", "¿Con qué ajustes de NEAT pesa la mezcla?", c("config"), "datos_tesis, S0_sens"],
        ["Tamaño de la población", "¿Con cuántas redes empieza a pesar la mezcla?", c("poblacion"), "results, escalera_examenes.csv"], ["Optuna", "¿Cuál es la mejor mezcla fija de cada robot?", c("optuna"), "datos_tesis, F0_optuna2 y F0_optuna20"],
        ["Mezcla afinada, recursos amplios", "¿Le gana a la uniforme con 150 redes?", c("afinada"), "datos_tesis, F0_casos"], ["37 variantes de AOS sin estado", "¿Qué método, y con qué ajustes?", c("busqueda"), "datos_tesis, F1B y F1P20"],
        ["Cinco mezclas sorteadas", "¿El AOS sin estado depende de dónde parte?", c("sorteadas"), "datos_tesis, C3P150, C3P20 y F1N"], ["Versión anterior del AOS con estado", "¿Sirve mirar cómo va la búsqueda?", c("arboles"), "datos_tesis, F2P150 y F2P20"],
        ["Cambiar de mezcla a mitad de corrida", "¿Conviene una mezcla distinta en cada etapa?", c("ramas"), "datos_tesis, F2R y F2C"], ["Cambiar la tarea a mitad de corrida", "¿Una tarea nueva pide otros operadores?", c("tarea"), "datos_tesis, F3"],
        ["Seis operadores en vez de once", "¿Importa más elegir si los operadores se parecen menos?", c("seis"), "datos_tesis, F4"], ["Cien mezclas al azar", "¿Cuánto daño hace una mezcla mala?", c("cien"), "results, azar100_examenes.csv"],
        ["Las 10 peores mezclas", "¿Qué método llega al nivel de Optuna desde ahí?", c("peores"), "results, peores10_*.csv"], ["Entrenar el AOS con estado", "¿Qué operador pide la tabla en cada casilla?", c("entrena"), "data/politica/rl y results, rl_episodios.csv"],
        ["Tamaño de la red a pedido", "¿El tamaño de la red es la causa?", c("tamano"), "results, tamano.csv"], ["Otras malas configuraciones", "¿Y si no se puede borrar, o la red parte casi vacía?", c("malconf"), "results, malconf.csv"]], "llrl",
        nota="Cinco campañas incluyen corridas de Ant: la del controlador, la de Optuna, la de la mezcla afinada, la de las 37 variantes y la de las cinco mezclas sorteadas. Son medias corridas las de Optuna, las cien mezclas, el entrenamiento, el tamaño a pedido y las otras malas configuraciones. datos_tesis está al lado del repositorio; results, dentro de neat-snn.")
