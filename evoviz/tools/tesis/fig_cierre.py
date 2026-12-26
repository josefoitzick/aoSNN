"""Capítulos 7 y 8, discusión y conclusiones: figuras y tablas. Los números, en numeros_cierre.py."""
from estilo import ANCHO, CHICA, CUERPO, LOS3, LOS6, METODOS, ROBOTS, TITULO, Barra, Tabla, alto_de, barras, borde, eje_que_alcance, eje_robot, ejes, figura, lo_mas_alto, num, tabla, titulo_panel
from numeros_con_estado import gasto_rango
from numeros_cierre import EN, ESTRATEGIA, PUBLICADO, lo_mejor

# cómo se nombra al método debajo de la barra de lo mejor
MEZCLA = {"mala": "mezcla mala", "estandar": "NEAT estándar", "uniforme": "mezcla uniforme", "optuna": "mezcla de Optuna", "ap": "AOS sin estado", "rlqn": "AOS con estado"}


def _tres(izq: float, der: float, sep: float) -> tuple:
    """Dónde empieza cada uno de los tres paneles y cuánto mide."""
    w = (ANCHO - izq - der - 2 * sep) / 3
    return [izq + k * (w + sep) for k in range(3)], w


# ------------------------------------------------------------------------------------------------------------------- hasta dónde se llega

@figura("cota", alto=11.2)
def cota(fig, T, N):
    X, w = _tres(4.3, 0.55, 0.8); pt = 1 / (w * 72 / 2.54); H = alto_de(fig)                              # pt: un punto, como parte del ancho del panel
    y1, alto1, y2, alto2 = 5.8, 4.15, 0.8, 3.3
    for r, x in zip(LOS3, X):
        R = ROBOTS[r]; primero = r == "idp"; mala = N[f"p10.{r}.mala"]; M = lo_mejor(N, r)
        # arriba: de dónde se parte, lo mejor de la tesis y lo publicado
        ax = ejes(fig, x, y1, w, alto1); titulo_panel(ax, T, R.nombre, R.medida)
        maximo, marcas = (50, (0, 10, 20, 30, 40, 50)) if primero else (35, (0, 10, 20, 30))
        nota = dict(va="center_baseline", fontsize=CUERPO, color=T.tinta, path_effects=borde(T), zorder=6); chica = {**nota, "fontsize": CHICA, "color": T.tinta2}
        barras(ax, T, [Barra("", mala.valor, T.met["mala"], mala.ic), *(Barra("", n.valor, T.met[m], n.ic, texto="") for m, n in M.values())], maximo, marcas, y=(Y := [0.34, 1.02, 2.06]), grueso=0.44)
        for y, (m, n) in zip(Y[1:], M.values()):
            ax.text(maximo * 0.024, y, n.v, va="center_baseline", fontsize=CUERPO, fontweight="semibold", color=T.sobre(T.met[m]), zorder=6); ax.text(maximo * 0.012, y + 0.44, MEZCLA[m], **chica)
        ax.set_ylim(alto1, 0); ax.set_yticks([*Y, 3.12], ["Mezcla mala", "Lo mejor con 20 redes", "Lo mejor con 150 redes", "Otros métodos"] if primero else [""] * 4)
        if primero:
            for t in ax.get_yticklabels()[1:3]: t.set_fontweight("semibold")
            ax.text(-5 * pt, 3.5, "publicados, redes sin pulsos", transform=ax.get_yaxis_transform(), ha="right", **{**chica, "path_effects": None})
            ax.plot([50, 50], [0, alto1], color=T.tinta2, lw=1.0, zorder=4, clip_on=False); ax.text(48.8, 0.34, "tope: 50 s", ha="right", **chica)
        v = {q: N[f"cota.{r}.{q}"].valor for q in PUBLICADO[r]}; solo = {"idp": "salimans", "walker": "openai"}.get(r)         # un punto es un método; los que se pisarían van unidos, del más bajo al más alto
        if solo: ax.plot([v[solo]], [3.12], "o", ms=4.4, mfc=T.tinta, mew=0, zorder=6, clip_on=False)
        if juntos := [z for q, z in v.items() if q != solo]:
            a, b = min(juntos), max(juntos); ax.plot([a, b], [3.12, 3.12], color=T.tinta, lw=4.4, solid_capstyle="round", zorder=6); ax.text((a + b) / 2, 3.54, f"{num(a, 1)} a {num(b, 1)}", ha="center", **nota)
        if primero: ax.text(48.8, 3.54, f"al menos {num(v[solo], 1)}", ha="right", **nota)
        if r == "walker": ax.text(v[solo], 3.54, num(v[solo], 1), ha="center", **nota); ax.text(v[solo], 3.9, ESTRATEGIA[solo], ha="center", **chica)
        # abajo: cuánto sumaría arreglar cada cosa
        ax = ejes(fig, x, y2, w, alto2); gris = T.suave(T.tinta3, 0.25)
        F = [Barra("si nunca se cayera,\na lo más", *_mas(N[f"cota.{r}.sin_caer"], gris)),
             Barra("si fuera siempre rápido", None, gris, falta="no aplica") if primero else Barra("", *_mas(N[f"cota.{r}.rapido"], gris)),
             Barra("con la mejor\nde dos corridas", *_mas(N[f"cota.{r}.dos"], gris))]
        if primero: F.append(Barra("si usara siempre\nel mejor operador", None, T.tinta, destaca=True, falta="no se calculó"))
        else:
            lo, hi = N[f"cota.{r}.operador.desde"], N[f"cota.{r}.operador.hasta"]
            F.append(Barra("", hi.valor, T.tinta, destaca=True, texto=f"+{lo.v} a {hi.v}"))
        barras(ax, T, F, 20 if primero else 6, (0, 5, 10, 15, 20) if primero else (0, 2, 4, 6), grueso=0.56, nombres=primero)
        ax.text(0, 1 + 0.2 / alto2, "segundos más" if primero else "metros más", transform=ax.transAxes, fontsize=CHICA, color=T.tinta2, va="baseline")
    for y, a, b in ((y1 + alto1 + 0.18, "Hasta dónde", "se llega"), (y2 + alto2 + 0.2, "Cuánto más", "se llegaría")):
        for z, q in ((y + 0.4, a), (y, b)): fig.text(0.1 / ANCHO, z / H, q, fontsize=TITULO, fontweight="semibold", color=T.tinta, va="baseline")
    fig.text(1 - 0.05 / ANCHO, 0.06 / H, "Cada cuenta va por separado: no se suman.", ha="right", fontsize=CHICA, color=T.tinta2, va="baseline")


def _mas(n, color) -> tuple:
    """Lo que se le pasa a una Barra que muestra un aumento: valor, color, intervalo, sin destacar, «+3.3»."""
    return n.valor, color, n.ic, False, f"+{n.v}"


@tabla("cota")
def cota_t(N):
    ic = lambda q, mas="": [None if r == "idp" and q in ("rapido", "sin_caer.prudente") else mas + N[f"cota.{r}.{q}"].con_ic for r in LOS3]          # noqa: E731
    pub = lambda q: [("al menos " if q == "salimans" else "") + N[f"cota.{r}.{q}"].v if q in PUBLICADO[r] else None for r in LOS3]                  # noqa: E731
    M = {r: lo_mejor(N, r) for r in LOS3}

    def quien(k):
        q = {MEZCLA[M[r][k][0]] for r in LOS3}
        return f"{q.pop()} en los tres robots" if len(q) == 1 else ", ".join(f"{MEZCLA[M[r][k][0]]} en {EN[r]}" for r in LOS3)
    return Tabla(["", *(f"{ROBOTS[r].nombre} ({ROBOTS[r].unidad})" for r in LOS3)], [
        ["Mezcla mala", *(N[f"p10.{r}.mala"].con_ic for r in LOS3)],
        *([f"Lo mejor con {k} redes", *(M[r][k][1].con_ic for r in LOS3)] for k in (20, 150)),
        ["Publicado: estrategia de Salimans y otros", *pub("salimans")], *([f"Publicado: {ESTRATEGIA[q]}", *pub(q)] for q in ("openai", "cma", "xnes", "snes")),
        ["Aumento si nunca se cayera: como en su mejor episodio", *ic("sin_caer", "+")], ["Aumento si nunca se cayera: a su velocidad de siempre", *ic("sin_caer.prudente", "+")],
        ["Aumento si fuera siempre rápido", *ic("rapido", "+")], ["Aumento con la mejor de dos corridas", *ic("dos", "+")],
        ["Aumento si usara siempre el mejor operador", None, *(f"+{N[f'cota.{r}.operador.desde'].v} a {N[f'cota.{r}.operador.hasta'].v}" for r in LOS3[1:])]],
        destaca=[1, 2], nota=f"Lo mejor con 20 redes: {quien(20)}. Con 150: {quien(150)}; ahí se comparan repartir parejo, la mezcla de Optuna y el AOS sin estado (AP).")


# --------------------------------------------------------------------------------------------------------------------------- cuánto cuesta

@figura("costo", alto=9.3)
def costo(fig, T, N):
    izq, w0, sep, der = 2.95, 2.25, 0.62, 0.62; w = (ANCHO - izq - w0 - 3 * sep - der) / 3
    X = [izq + w0 + sep + k * (w + sep) for k in range(3)]; y0, alto = 4.85, 3.4
    # arriba, a la izquierda: lo que se gasta antes de empezar
    ax = ejes(fig, izq, y0, w0, alto); titulo_panel(ax, T, "Gasto previo", "medias corridas")
    previo = {"optuna": N["gasto.optuna"]}; previo["rlqn"], rango = gasto_rango(N)
    barras(ax, T, [Barra(METODOS[m].corto, previo[m].valor if m in previo else 0, T.met[m], destaca=m == "rlqn",
                         texto=rango if m == "rlqn" else None) for m in LOS6], 520, (0, 200, 400), dec=0)
    # arriba: a qué nivel llega
    for r, x in zip(LOS3, X):
        R = ROBOTS[r]; ax = ejes(fig, x, y0, w, alto); titulo_panel(ax, T, R.nombre, R.medida); F = []
        for m in LOS6:
            n = N[f"p10.{r}.{m}"]; F.append(Barra("", n.valor, T.met[m], n.ic, m == "rlqn"))
        eje = eje_robot(R, lo_mas_alto(F)); barras(ax, T, F, *eje, nombres=False, cota=LOS6.index("optuna"))
        if r == "walker": ax.text(eje[0] * 0.024, LOS6.index("optuna"), "= uniforme", va="center_baseline", fontsize=CHICA, color=T.sobre(T.met["optuna"]), zorder=6)      # la misma mezcla: si no se dice, parecen dos resultados
    # abajo: cuánto trabaja la red que entrega
    M = LOS6[1:]; alto = 2.95; tope = {"idp": (20, (0, 10, 20)), "hopper": (70, (0, 30, 60)), "walker": (120, (0, 50, 100))}
    for r, x in zip(LOS3, X):
        ax = ejes(fig, x, 0.62, w, alto); F = []
        for m in M:
            n = N[f"carga.{r}.{m}"]; F.append(Barra(METODOS[m].corto, n.valor, T.met[m], n.ic, m == "rlqn", falta="sin medir" if r == "hopper" else "pendiente"))
        barras(ax, T, F, *eje_que_alcance(*tope[r], lo_mas_alto(F)), nombres=r == "idp")
    poner = lambda y, s, **k: fig.text(0.22 / ANCHO, y / 9.3, s, va="baseline", linespacing=1.25, **k)                                                      # noqa: E731
    poner(2.85, "Trabajo de la\nred que entrega", fontsize=TITULO, fontweight="semibold", color=T.tinta)
    poner(1.5, "miles de operaciones\nde sinapsis por\nsegundo; menos es\nmás liviano", fontsize=CHICA, color=T.tinta2)


@tabla("costo")
def costo_t(N):
    antes = {"optuna": N["gasto.optuna"].v, "rlqn": gasto_rango(N)[1]}
    trabajo = lambda r, m: "sin medir" if r == "hopper" and not N[f"carga.{r}.{m}"].hay else N[f"carga.{r}.{m}"].v                                    # noqa: E731
    return Tabla(["Método", "Gasto previo", "Doble péndulo (s)", "Hopper (m)", "Walker2d (m)", "Trabajo, péndulo", "Trabajo, Hopper", "Trabajo, Walker2d"],
                 [[METODOS[m].corto, antes.get(m, "0"), *(N[f"p10.{r}.{m}"].v for r in LOS3), *(trabajo(r, m) for r in LOS3)] for m in LOS6], destaca=[5],
                 nota="Gasto previo: medias corridas por robot. Trabajo: miles de operaciones de sinapsis por segundo de robot, mediana de las redes finales. En Walker2d, la mezcla que encontró Optuna es la uniforme.")


# ------------------------------------------------------------------------------------------------------------------------ qué conviene usar

@tabla("donde_sirve")
def donde_sirve(N):
    v = lambda k: N[k].v                                                                                                                         # noqa: E731
    tres = lambda k: f"{v(k.format('idp'))} s, {v(k.format('hopper'))} m y {v(k.format('walker'))} m"                                            # noqa: E731
    dos = lambda k: f"{v(k.format('hopper'))} y {v(k.format('walker'))} m"                                                                       # noqa: E731
    hay = N.hay("p10.walker.rlqn")                                                                                                      # mientras falte Walker2d, el AOS con estado se cita sólo en Hopper
    cambia = lambda r, u: f"{'+' if N[f'sirve.buena.{r}.mas'].valor > 0 else ''}{v(f'sirve.buena.{r}.mas')} {u}"                                 # noqa: E731
    return Tabla(["Situación", "Qué conviene", "Con qué evidencia"], [
        ["Muchas redes por generación (150)", "Repartir parejo; si ya se afinó, la mezcla de Optuna",
         f"Repartir parejo: {tres('sirve.amplios.{}.uniforme')}. Optuna: {tres('sirve.amplios.{}.optuna')}. AOS sin estado: {tres('sirve.amplios.{}.ap')}"],
        ["20 redes y una mezcla ya afinada", "Dejarla fija",
         f"Poner encima el AOS sin estado cambia {cambia('idp', 's')}, {cambia('hopper', 'm')} y {cambia('walker', 'm')}. Sólo es clara la baja de Walker2d, donde la mezcla de Optuna es repartir parejo"],
        ["20 redes y una mala mezcla, en el doble péndulo", "Un AOS sin estado, que no pide corridas previas, o un AOS con estado, que sí",
         f"Mezcla mala {v('p10.idp.mala')} s; repartir parejo {v('p10.idp.uniforme')}; AOS sin estado {v('p10.idp.ap')}; AOS con estado {v('p10.idp.rlqn')}"],
        ["20 redes y una mala mezcla, en Hopper o Walker2d", "Dejar esa mezcla y repartir parejo",
         f"Mezcla mala {dos('p10.{}.mala')}; repartir parejo {dos('p10.{}.uniforme')}; AOS sin estado {dos('p10.{}.ap')}; AOS con estado {dos('p10.{}.rlqn') if hay else v('p10.hopper.rlqn') + ' m en Hopper'}"],
        ["20 redes y no se sabe si ahí la mezcla importa", "Un AOS sin estado (AP)",
         f"Desde las 10 peores mezclas, en su peor robot llega al {v('sirve.peor.ap')} % de lo que da Optuna; repartir parejo, al {v('sirve.peor.uniforme')} %" + (f"; el AOS con estado, que pide corridas previas, al {v('sirve.peor.rlqn')} %" if hay else "")],
        ["Doble péndulo sin operadores que borren", "No tocar la estructura de la red",
         f"{v('sirve.sinborrar.quieta')} s; repartir parejo {v('sirve.sinborrar.uniforme')}; AOS sin estado {v('sirve.sinborrar.ap')}, y fracasan {N['sirve.sinborrar.ap.fracasos']} corridas"],
        ["Doble péndulo con la red inicial casi sin conexiones", "Una mezcla fija que agregue conexiones y borre neuronas",
         f"{v('sirve.rala.medida')} s; repartir parejo {v('sirve.rala.uniforme')}; AOS sin estado {v('sirve.rala.ap')}, y fracasan {N['sirve.rala.ap.fracasos']} corridas"]],
        alinea="lll", nota="Las dos últimas filas son de media corrida. Fracasar es no llegar a la mitad de lo que da la mezcla de Optuna.")


@tabla("no_funciono")
def no_funciono(N):
    v = lambda k: N[k].v                                                                                                                         # noqa: E731

    def sobre(c):
        hay = [r for r in LOS3 if N[f"b37.{c}.{r}.sobre"].valor]; no = [r for r in LOS3 if r not in hay]
        return "ninguna en ningún robot" if not hay else " y ".join([*(f"{v(f'b37.{c}.{r}.sobre')} en {EN[r]}" for r in hay), *(["ninguna en " + " ni en ".join(EN[r] for r in no)] if no else [])])
    return Tabla(["Pregunta", "Qué se probó", "Qué salió"], [
        ["¿Hay un AOS sin estado que gane en los tres robots?", "37 variantes de nueve métodos conocidos, con 150 y con 20 redes",
         f"Superan con claridad a repartir parejo: con 150 redes, {sobre('amp')}; con 20, {sobre('lim')}"],
        ["¿Y con otro premio?", "Comparar al hijo con su padre en los mismos episodios, premiar más tarde, cambiar cómo se premia a los abuelos, premiar sólo lo que supera al mejor, y contar el tamaño de la red",
         f"Ninguno rinde más con claridad. Con el tamaño en el premio, {v('nofun.premio.poco')} y {v('nofun.premio.mucho')} s en el doble péndulo; con el premio de siempre, {v('p10.idp.ap')}"],
        ["¿Y mirando el estado durante la corrida?", "Nueve formas de octubre y noviembre, y Q-learning que aprende dentro de la corrida",
         f"Ninguna le gana con claridad al AOS sin estado. El Q-learning dentro de la corrida da {v('nofun.ql')} s en el doble péndulo; el AOS sin estado (AP), {v('p10.idp.ap')}"],
        ["¿Y aprendiéndolo antes, con árboles?", "Una versión anterior del AOS con estado",
         f"Desde las 10 peores mezclas, {v('nofun.arboles.idp')} s y {v('nofun.arboles.hopper')} m; el AOS sin estado, {v('p10.idp.ap')} s y {v('p10.hopper.ap')} m. Y pide más de 500 corridas previas por robot"],
        ["¿Conviene cambiar la mezcla a mitad de corrida?", "Los 19 cambios que más prometían, con 20 semillas",
         f"Mejoran {v('nofun.cambios')} ({N['nofun.cambio.idp']} y {N['nofun.cambio.walker']}). La misma mezcla desde el inicio rinde parecido ({N['nofun.inicio.idp']} y {N['nofun.inicio.walker']})"],
        ["¿Y si cambia la tarea a mitad de corrida?", "Invertir el motor o caminar hacia atrás, y 32 mezclas nuevas en cada robot",
         f"Mejoran con claridad {N['nofun.sentido']}" if N["nofun.sentido"].valor else f"Ninguna de las {N['nofun.sentido'].n} mejora con claridad"],
        ["¿Hacen falta otros operadores?", "Seis operadores más distintos entre sí, en vez de los once",
         f"{v('nofun.operadores.idp')} s, {v('nofun.operadores.hopper')} y {v('nofun.operadores.walker')} m; los once, repartidos parejo, {v('nofun.once.idp')} s, {v('nofun.once.hopper')} y {v('nofun.once.walker')} m"],
        ["¿Falta un paso más chico de los pesos?", "Agregar un operador que mueve uno o dos pesos, con 150 redes",
         f"{N['nofun.paso.idp']} en el doble péndulo y {N['nofun.paso.hopper']} en Hopper: nada claro"],
        ["¿Hay otra señal de la red que sirva de estado?", f"{v('nofun.estado.variables')} variables, con corridas ya hechas",
         "Ninguna cambia de forma confiable qué operador conviene"]],
        alinea="lll", nota="«×1.06» quiere decir 6 % más que aquello con que se compara.")


# ----------------------------------------------------------------------------------------------------------------- los objetivos, uno por uno

@tabla("objetivos")
def objetivos(N):
    """Los objetivos específicos de introduccion/pregunta.md. Lo que falta sale del banco: cuando llegue Walker2d, cambia solo."""
    v = lambda k: N[k].v                                                                                                                         # noqa: E731
    w = N["p10.walker.rlqn"]; falta = f"Walker2d, el {w.llega or 'pendiente'}"
    otros = [N[f"cien.{r}.fracasan"] for r in LOS3[1:]]; otros = "ninguna" if not any(n.valor for n in otros) else f"{otros[0].v} y {otros[1].v}"
    con = f"{v('p10.idp.rlqn')} s y {v('p10.hopper.rlqn')} m" + (f"; en Walker2d, {w.v} m" if w.hay else "")
    return Tabla(["Objetivo específico", "Qué se hizo", "Capítulo", "Cómo va"], [
        ["Fijar un mismo controlador para los tres robots", f"{N['grilla.corridas']} con las tasas estándar, para elegir cómo entran los sensores y cómo se lee la orden de cada motor", "Cómo se hizo", "Cumplido"],
        ["Medir cuánto cambia el resultado con cien mezclas sorteadas, y encontrar las 10 peores", f"En el doble péndulo fracasan {N['cien.idp.fracasan']}; en Hopper y en Walker2d, {otros}", "¿Importa la mezcla?", "Cumplido"],
        ["Elegir un AOS sin estado publicado y armar un AOS con estado que mire el tamaño de la red", f"AP, elegido entre {v('b37.variantes')} variantes, y un Q-learning con una tabla de {N['marco.q.casillas']} para cada robot", "AOS sin estado y AOS con estado", "Cumplido" if w.hay else f"Falta la tabla de {falta}"],
        ["Comparar los dos desde esas 10 mezclas, contra la mezcla mala y tres mezclas fijas", f"AOS sin estado: {v('p10.idp.ap')} s, {v('p10.hopper.ap')} y {v('p10.walker.ap')} m. AOS con estado: {con}", "AOS con estado", ("Falta" if w.hay else f"Faltan {falta}, y") + " la repetición con semillas nuevas, cerca del 3 de enero"],
        ["Explicar las diferencias mirando las redes", f"Las malas mezclas deforman la red. En el doble péndulo el tamaño es una causa: {N['tamcausa.normal']} con el tamaño normal y {N['tamcausa.n4']} con cuatro veces las neuronas", "¿Importa la mezcla?", "En parte: la causa se probó sólo en el doble péndulo"]],
        alinea="llll")
