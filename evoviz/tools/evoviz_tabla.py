"""Qué corridas forman la tabla de la tesis (camino x fase x caso x robot), y con cuáles se compara cada casilla. No se llama solo: lo usa evoviz_datos.py.

Reglas (las mismas de neat-snn/analysis/f1_tabla_ap.py y de la pantalla Explicar): razón = media / media, pareada por semilla, IC 95 % con 4000 remuestreos;
veredicto con el intervalo redondeado a dos decimales (si incluye 1.00 es «empate»); cada brazo se compara con la mezcla afinada y con la mezcla fija de su
propia tanda (las mismas semillas y el mismo cluster). «Con estado vs sin estado» no tiene pares: se calcula de dos formas y la
diferencia se da por clara sólo si las dos coinciden (evoviz_historia.con_sin). Si una casilla junta varias mezclas, para compararla con la afinada se promedian primero las mezclas de
cada semilla: así cada corrida de la afinada cuenta una vez."""
ROBOTS = [("idp", "mjidp"), ("hopper", "mjhopper_h0"), ("walker", "mjwalker_h0"), ("ant", "mjant_h0")]
ENV = dict(ROBOTS)
MEZCLAS, MEZCLAS_ESTADO = (1, 2, 3, 4, 5), (1, 3, 5)


def tramo(maquina, carpeta, brazo, a, b):
    """Corridas de un brazo: lista de (máquina, carpeta, brazo, semilla)."""
    return [(maquina, carpeta, brazo, s) for s in range(a, b + 1)]


def catalogo(r):
    """{(camino, fase, caso, mezcla): (corridas, corridas de la misma mezcla fija en su tanda, corridas de la afinada en su tanda)}.
    fase 0 = mezcla fija, 1 = AOS sin estado (AP), 2 = AOS con estado (crítico de 4 variables). caso 1 = uniforme, 2 = afinada, 3 = aleatoria (mezcla 1 a 5)."""
    T = {}
    f0, c150, f150 = f"F0_casos_{r}", f"C3P150_{r}", f"F2P150_{r}"
    # Camino 1: 150 redes x 1000 generaciones. Fijas y AP en xi (101-120 / 101-110); aleatorias repartidas (xi 101-106, mullo 107-110; Ant entero en xi)
    ale1 = lambda k, x: tramo("xi", c150, f"alea{k}__{x}", 101, 110) if r == "ant" else tramo("xi", c150, f"alea{k}__{x}", 101, 106) + tramo("mullo", c150, f"alea{k}__{x}", 107, 110)  # noqa: E731
    uni, opt = tramo("xi", f0, "caso1", 101, 120), tramo("xi", f0, "caso2v2", 101, 120)
    T[(1, 0, 1, 0)] = (uni, uni, opt); T[(1, 0, 2, 0)] = (opt, opt, opt)
    T[(1, 1, 1, 0)] = (tramo("xi", f0, "ap_caso1", 101, 110), uni[:10], opt[:10]); T[(1, 1, 2, 0)] = (tramo("xi", f0, "ap_caso2v2", 101, 110), opt[:10], opt[:10])
    for k in MEZCLAS:
        T[(1, 0, 3, k)] = (ale1(k, "fija"), ale1(k, "fija"), opt[:10]); T[(1, 1, 3, k)] = (ale1(k, "ap"), ale1(k, "fija"), opt[:10])
    if r != "ant":        # el AOS con estado se corrió en mullo con otras semillas, junto a sus propias fijas
        m = lambda b: tramo("mullo", f150, b, 521, 530)  # noqa: E731
        T[(1, 2, 1, 0)] = (m("crit4_uni"), m("fija_uni"), m("fija_opt")); T[(1, 2, 2, 0)] = (m("crit4_opt"), m("fija_opt"), m("fija_opt"))
        for k in MEZCLAS_ESTADO:
            T[(1, 2, 3, k)] = (m(f"crit4_a{k}"), m(f"fija_a{k}"), m("fija_opt"))
    # Camino 2: 20 redes x 7500 generaciones. Fijas en mullo (701-720), AP en xi con sus fijas (701-710), con estado en mullo (711-720)
    n, c20, p20, f20 = f"F1N_{r}", f"C3P20_{r}", f"F1P20_{r}", f"F2P20_{r}"
    if r == "ant":        # Ant: xi 701-705 y mullo 706-710, todos los brazos en las mismas carpetas
        q = lambda c, b: tramo("xi", c, b, 701, 705) + tramo("mullo", c, b, 706, 710)  # noqa: E731
        u20 = x_uni = q(n, "uni__fija"); o20 = x_opt = q(n, "opt__fija")
    else:
        q = lambda c, b: tramo("xi", c, b, 701, 710)  # noqa: E731
        u20, x_uni = tramo("mullo", p20, "ref_uniforme", 701, 720), q(n, "uni__fija")
        o20, x_opt = (tramo("mullo", p20, "ref_optuna20", 701, 720), q(n, "opt__fija")) if r != "walker" else (u20, x_uni)      # Walker: la afinada de 20 redes es la uniforme
    T[(2, 0, 1, 0)] = (u20, u20, o20); T[(2, 0, 2, 0)] = (o20, o20, o20)
    T[(2, 1, 1, 0)] = (q(n, "uni__ap"), x_uni, x_opt); T[(2, 1, 2, 0)] = (q(n, "opt__ap") if r != "walker" else q(n, "uni__ap"), x_opt, x_opt)
    for k in MEZCLAS:
        T[(2, 0, 3, k)] = (q(c20, f"alea{k}__fija"), q(c20, f"alea{k}__fija"), x_opt); T[(2, 1, 3, k)] = (q(n, f"a{k}__ap"), q(c20, f"alea{k}__fija"), x_opt)
    if r != "ant":
        m = lambda b, c=f20: tramo("mullo", c, b, 711, 720)  # noqa: E731
        T[(2, 2, 1, 0)] = (m("crit4_uni"), u20[10:], o20[10:]); T[(2, 2, 2, 0)] = (m("crit4_opt" if r != "walker" else "crit4_uni"), o20[10:], o20[10:])
        for k in MEZCLAS_ESTADO:
            T[(2, 2, 3, k)] = (m(f"crit4_a{k}"), m(f"fija_a{k}"), o20[10:])
    return T


def ap_mullo(r):
    """El mismo AOS sin estado (AP) desde la uniforme con recursos limitados, corrido además en mullo durante la búsqueda: sirve para revisar la comparación con el AOS con estado."""
    return tramo("mullo", f"F1P20_{r}", "ap_ranklin_b08", 701, 710) if r != "ant" else []


def ruta(c):
    h, carpeta, brazo, s = c
    return f"{h}/{carpeta}/{ENV[carpeta.rsplit('_', 1)[1]]}/{brazo}/s{s}"
