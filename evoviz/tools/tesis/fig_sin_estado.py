"""Capítulo 5, AOS sin estado: figuras y tablas."""
import numpy as np
from matplotlib.patches import Circle, Rectangle

from estilo import (ANCHO, CHICA, CUERPO, GRUPOS, LOS3, OPERADORES, ORDEN_DATOS, ROBOTS, Barra, Tabla, alto_de, barras, borde, celdas, ejes, eje_valor, figura, grupo_op, lienzo, nombre_op, num, paneles,
                    paneles_robots, punto, tabla, texto, titulo_panel)
from banco import resta
from numeros_sin_estado import AP, AZAR, CORTO, diez, parte_de_optuna, variantes

CORTADA = (0, (3.5, 2.5))
FILAS_OP = [[o for o in OPERADORES if grupo_op(o) == g] for g in GRUPOS]                                              # los 11 operadores, grupo por grupo
OPS = [o for g in FILAS_OP for o in g]
OPTUNA_DE = {("amp", r): (lambda N, r=r: N[f"casos.amp.{r}.optuna.fija"].valor) for r in LOS3} | {("lim", r): (lambda N, r=r: N[f"b37.lim.{r}.optuna"].valor if r != "walker" else None) for r in LOS3}   # con 20 redes, en Walker2d es la uniforme
RECURSOS = {"amplios": ("Recursos amplios", "150 redes,\n1000 generaciones"), "limitados": ("Recursos limitados", "20 redes,\n7500 generaciones")}


def _enjambre(x, separa: float, primero: float = 0.0):
    """A qué altura va cada punto para que ninguno tape a otro. x en cm; separa: distancia entre centros. Prueba varios órdenes y se queda con la nube más baja.
    primero: si no es 0, el primer punto es más grande, va al medio y los demás se corren a esa distancia de él."""
    x = np.asarray(x, float); base = [int(i) for i in np.argsort(x, kind="stable") if not (primero and i == 0)]; medio, rng, mejor = np.median(x), np.random.default_rng(0), (np.inf, None)
    for orden in [base, base[::-1], sorted(base, key=lambda i: abs(x[i] - medio)), *(rng.permutation(base) for _ in range(80))]:
        y = np.zeros(len(x)); puestos = [(x[0], 0.0, primero)] if primero else []
        for i in orden:
            tapa = [(b, (max(separa, d) ** 2 - (x[i] - a) ** 2) ** 0.5) for a, b, d in puestos if abs(x[i] - a) < max(separa, d)]                                  # alturas prohibidas: b más o menos h
            y[i] = min((c for c in [0.0, *(b + s * h for b, h in tapa for s in (1, -1))] if all(abs(c - b) >= h - 1e-9 for b, h in tapa)), key=abs); puestos.append((x[i], y[i], 0.0))
        if (alto := np.abs(y).max()) < mejor[0] - 1e-9: mejor = (alto, y)
    return mejor[1]


def _medida(ax) -> tuple:
    p = ax.get_position(); return p.width * ANCHO, p.height * alto_de(ax.figure)


def _nivel(ax, T, x: float, y0: float, y1: float, color: str, rotulo: str = "", ha: str = "center", dx: float = 0.0, cortada: bool = True, dy: float = 2.5, z: float = 2.5):
    """Un nivel de referencia: una raya de y0 a y1 con su nombre en la punta y1."""
    ax.plot([x, x], [y0, y1], color=color, lw=1.2, ls=CORTADA if cortada else "-", zorder=z, clip_on=False, solid_capstyle="butt")
    if rotulo: ax.annotate(rotulo, (x, y1), xytext=(dx, dy), textcoords="offset points", ha=ha, va="bottom", fontsize=CHICA, color=T.tinta2, annotation_clip=False, linespacing=1.1)


def _sin_marco(ax, y=True):
    ax.spines["bottom"].set_visible(False); ax.spines["left"].set_visible(False)
    if y: ax.set_yticks([])


# --------------------------------------------------------------------------------------------------------- 37 variantes contra repartir parejo

@figura("busqueda37", alto=8.8)
def busqueda37(fig, T, N):
    P = paneles_robots(fig, T, izq=3.65, der=0.75, arriba=1.10, abajo=0.62, sep=0.75); mas, igual, L, H = T.met["ap"], T.suave(T.met["ap"], 0.62), lienzo(fig), alto_de(fig)
    hueco = lambda ax, x, y, s: ax.scatter(x, y, s=s, color=T.superficie, lw=0.9, edgecolors=T.suave(mas, 0.25), zorder=4, clip_on=False)                                 # noqa: E731
    for r, ax in P.items():
        R = ROBOTS[r]; ancho, alto = _medida(ax); eje_valor(ax, T, R.eje, R.marcas); ax.set_ylim(0, alto); _sin_marco(ax)
        for (rec, c), piso, largo in zip(CORTO.items(), (3.18, 0.0), (2.72, 1.98)):                       # donde empieza cada fila y lo que mide su raya, en cm: con recursos amplios la nube es más alta
            y0, y1 = piso + 0.52, piso + 0.52 + largo; medio = (y0 + y1) / 2; g = variantes(N, rec, r); V = {v: np.mean([a[0] for a in s.values()]) for v, s in g.items() if not v.startswith("ref_")}
            orden = sorted(V, key=lambda v: (v != AP, V[v])); x = np.array([V[v] for v in orden]); y = _enjambre(x / R.eje * ancho, 0.165, primero=0.21); D = np.array([resta(g[v], g["ref_uniforme"]) for v in orden]); arriba, abajo = D[:, 1] > 0, D[:, 2] < 0
            for z, color in ((arriba, mas), (~arriba & ~abajo, igual)): z = z & (np.arange(len(x)) > 0); ax.scatter(x[z], medio + y[z], s=18, color=color, lw=0.4, edgecolors=T.superficie, zorder=4)
            z = abajo & (np.arange(len(x)) > 0); hueco(ax, x[z], medio + y[z], 13); ax.scatter(x[0], medio, s=44, color=mas if arriba[0] else T.superficie if abajo[0] else igual, lw=1.3, edgecolors=T.tinta, zorder=6)
            u, o = N[f"b37.{c}.{r}.uniforme"].valor, OPTUNA_DE[c, r](N); juntas = o is None or abs(o - u) / R.eje * ancho < 0.2
            _nivel(ax, T, u, y0, y1, T.met["uniforme"], "uniforme y Optuna" if juntas else "uniforme", ha="center" if juntas else "right", dx=0 if juntas else 1.5, cortada=False, z=5)                # encima de los puntos: es lo que hay que superar
            if o: _nivel(ax, T, o, y0, y1, T.met["optuna"], "" if juntas else "Optuna", ha="left", dx=-1.5, z=5)
            for n, dice, ha, d in ((N[f"b37.{c}.{r}.bajo"], "menos", "right", -0.10), (N[f"b37.{c}.{r}.sobre"], "más", "left", 0.10)):                                                     # a cada lado de la raya, cuántas quedan de ese lado
                ax.text(u + d / ancho * R.eje, piso + 0.16, f"{int(n.valor)} {dice}", ha=ha, fontsize=CHICA, fontweight="semibold" if dice == "más" else "regular", color=T.tinta if dice == "más" else T.tinta2, zorder=7, path_effects=borde(T))
            if r == "idp": yy = medio + ax.get_position().y0 * H + (0.40 if c == "lim" else 0); texto(L, T, 0.30, yy + 0.42, RECURSOS[rec][0], "fuerte", ha="left"); texto(L, T, 0.30, yy - 0.18, RECURSOS[rec][1], "nota", ha="left", linespacing=1.15)
    for y, s in ((0.32, "rinde menos"), (0.69, "no se distingue"), (1.06, "rinde más"), (1.43, "AP, el de la tesis")): texto(L, T, 0.64, y, s, "nota", ha="left", va="center_baseline")
    hueco(L, [0.42], [0.32], 13); punto(L, T, 0.42, 0.69, 0.085, igual); punto(L, T, 0.42, 1.06, 0.085, mas); L.scatter(0.42, 1.43, s=44, color=T.superficie, lw=1.3, edgecolors=T.tinta)


METODO = (("ap", "AP"), ("mw", "MW"), ("frrmab", "FRRMAB"), ("pm", "PM"), ("recpm", "RecPM"), ("dyts", "DYTS"), ("aucmab", "AUC-MAB"), ("faucmab", "F-AUC-MAB"), ("ucb", "UCB"))


@tabla("busqueda37")
def t_busqueda37(N):
    G = [(c, r, {v: np.mean([a[0] for a in s.values()]) for v, s in variantes(N, rec, r).items()}) for rec, c in CORTO.items() for r in LOS3]; de = lambda m: [v for v in G[0][2] if v.split("_")[0] == m]                # noqa: E731
    filas = [["Mezcla uniforme", "", *(num(g["ref_uniforme"], 1) for *_, g in G)], ["Tasas estándar", "", *(num(g["ref_defecto"], 1) for *_, g in G)], ["Mezcla de Optuna", "", *("uniforme" if (c, r) == ("lim", "walker") else num(OPTUNA_DE[c, r](N), 1) for c, r, _ in G)],
             ["AP, la versión de la tesis", "1", *(num(g[AP], 1) for *_, g in G)]]
    filas += [[nombre + (", sus variantes" if m == "ap" else ""), str(len(de(m))), *(num(np.mean([g[v] for v in de(m)]), 1) for *_, g in G)] for m, nombre in METODO]
    return Tabla(["", "Variantes", "Amplios: péndulo (s)", "Hopper (m)", "Walker2d (m)", "Limitados: péndulo (s)", "Hopper (m)", "Walker2d (m)"], filas, "lrrrrrrr", destaca=[3],
                 nota="Cada variante, con 10 semillas; la fila de un método es el promedio de sus variantes. Con recursos limitados las mezclas fijas llevan 20 semillas. La de Optuna con recursos amplios viene de otras semillas y otra máquina.")


# ------------------------------------------------------------------------------------------------------------------------- por qué quedó AP

@figura("por_que_ap", alto=7.0)
def por_que_ap(fig, T, N):
    B = N.csv("evoviz/tesis/datos/ap_borrar.csv"); H = alto_de(fig); B = B[B.robot == "idp"]; alto = H - 2.15
    for k, (m, titulo, nota) in enumerate((("ap", "AP", "olvida de dónde partió"), ("mw", "MW", "depende de dónde partió"))):
        ax = ejes(fig, 1.25 + k * 4.85, 1.0, 3.95, alto); titulo_panel(ax, T, titulo, nota); eje_valor(ax, T, 7500, (0, 2500, 5000, 7500)); eje_valor(ax, T, 88, (0, 20, 40, 60, 80), eje="y"); _sin_marco(ax, False)
        if k: ax.set_yticklabels([])
        else: ax.text(-0.98 / 3.95, 0.5, "pide borrar neurona, de cada 100 hijos", transform=ax.transAxes, rotation=90, ha="center", va="center", fontsize=CHICA, color=T.tinta2); ax.text(3900, 21, "cada línea parte de\notra mezcla al azar", ha="center", va="center", fontsize=CHICA, color=T.tinta2, linespacing=1.15, path_effects=borde(T))
        for p in AZAR: q = B[(B.metodo == m) & (B.partida == p)].sort_values("gen"); ax.plot(q.gen, q.parte, color=T.met["ap"] if m == "ap" else T.tinta3, lw=1.3, zorder=4, clip_on=False)
        ax.set_xlabel("generación, en el doble péndulo", fontsize=CHICA, color=T.tinta2, labelpad=2)
    ancho = 3.15; ax = ejes(fig, 12.35, 1.0, ancho, alto); titulo_panel(ax, T, "Lo que rinden", "% de la mezcla de Optuna", x=-1.55 / ancho); eje_valor(ax, T, 118, (0, 50, 100)); ax.set_ylim(2.55, -0.65); _sin_marco(ax)
    for y, (m, nombre, c) in enumerate((("fija", "Mezcla fija", T.met["mala"]), ("mw", "MW", T.tinta3), ("ap", "AP", T.met["ap"]))):
        x = np.array([v for r in LOS3 for v in parte_de_optuna(N, "limitados", r, m)]); d = _enjambre(x / 118 * ancho, 0.18) / (alto / 3.2); ax.scatter(x, y + d, s=22, color=c, lw=0.4, edgecolors=T.superficie, zorder=4)
        ax.text(5 if m == "fija" else x.min(), y - 0.21, f"el peor, {N[f'ancla.lim.{m}.peor']}", ha="left" if m == "fija" else "center", va="bottom", fontsize=CHICA, fontweight="semibold", color=T.tinta, zorder=6, path_effects=borde(T))
        ax.text(-1.55 / ancho, y, nombre, transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=CUERPO, color=T.tinta)
    _nivel(ax, T, 100, 2.55, -0.65, T.met["optuna"]); ax.text(-1.55 / ancho, -0.565 / alto, "cada punto, una mezcla en un robot", transform=ax.transAxes, ha="left", va="center", fontsize=CHICA, color=T.tinta2)
    ax.text(97, -0.47, "Optuna", ha="right", va="center", fontsize=CHICA, color=T.tinta2, zorder=6, path_effects=borde(T))


@tabla("por_que_ap")
def t_por_que_ap(N):
    filas = [[rec.capitalize() if k == 0 else "", ROBOTS[r].nombre, *(f"{N[f'ancla.{c}.{r}.{m}.difieren']:v}" for m in ("mw", "ap")), *(str(N[f"ancla.{c}.{r}.{m}.peor"]) for m in ("fija", "mw", "ap"))] for rec, c in (("limitados", "lim"), ("amplios", "amp")) for k, r in enumerate(LOS3)]
    return Tabla(["Recursos", "Robot", "Dependen de la partida: MW", "AP", "Peor partida: mezcla fija", "MW", "AP"], filas, "llrrrrr",
                 nota=f"Dependen de la partida: de cada 100 hijos, cuántos pedirían otro operador al final si la corrida hubiera partido de otra de las cinco mezclas. Entre las cinco mezclas de partida son {N['ancla.partida.difieren']:v}. Peor partida: lo que rinde desde la peor de las cinco, como parte de la mezcla de Optuna.")


# ------------------------------------------------------------------------------------------------- la tabla de casos: AP contra la mezcla fija

@tabla("tabla_casos")
def t_tabla_casos(N):
    filas = []
    for c, dice in (("lim", "Limitados"), ("amp", "Amplios")):
        for p, nombre in (("uniforme", "La uniforme"), ("optuna", "La de Optuna"), *((a, f"Al azar {a[-1]}") for a in AZAR), ("cinco", "Las cinco al azar")):
            fila = [dice if p == "uniforme" else "", nombre]
            for r in LOS3:
                fija, ap = (f"casos.{c}.{r}.{p}.{m}" for m in ("fija", "ap"))
                if ap not in N: fila += [None, None]; continue
                lo, hi = N[f"casos.{c}.{r}.{p}.mas"].ic; fila += [f"{N[fija]:v}", f"{N[ap]:v}" + ("*" if lo > 0 or hi < 0 else "")]
            filas.append(fila)
    return Tabla(["Recursos", "La corrida parte de", "Péndulo (s): fija", "AP", "Hopper (m): fija", "AP", "Walker2d (m): fija", "AP"], filas, "llrrrrrr",
                 nota="Cada casilla, 10 corridas con las mismas semillas para la mezcla fija y para AP. El asterisco marca que la diferencia, semilla por semilla, no incluye el cero (95 %). Limitados: 20 redes × 7500 generaciones. Amplios: 150 × 1000. Con 20 redes, en Walker2d la mezcla de Optuna es la uniforme.")


# ----------------------------------------------------------------------------------------------------------------- las 10 peores, una por una

@figura("ap_peores10", alto=8.8)
def ap_peores10(fig, T, N):
    P = paneles_robots(fig, T, izq=0.85, der=0.6, arriba=1.10, abajo=0.62, sep=0.75)
    for r, ax in P.items():
        R = ROBOTS[r]; mala, ap = ({m: v.mean() for m, v in diez(N, r, b).items()} for b in ("fija", "ap")); orden = sorted(mala, key=mala.get)
        eje_valor(ax, T, R.eje, R.marcas); ax.set_ylim(12.75, -2.25); _sin_marco(ax); u = N[f"p10.{r}.uniforme"].valor; o = N[f"p10.{r}.optuna"].valor if r != "walker" else None
        for y, x0, x1, g in [(k, mala[m], ap[m], 1.0) for k, m in enumerate(orden)] + [(11, N[f"p10.{r}.mala"].valor, N[f"p10.{r}.ap"].valor, 1.7)]:
            ax.plot([x0, x1], [y, y], color=T.linea2, lw=1.2 * g, zorder=3); ax.scatter(x1, y, s=36 * g, color=T.met["ap"], lw=0.5, edgecolors=T.superficie, zorder=4); ax.scatter(x0, y, s=20 * g, color=T.met["mala"], lw=0.6, edgecolors=T.superficie, zorder=5)
        for x in (N[f"p10.{r}.mala"], N[f"p10.{r}.ap"]): ax.text(x.valor, 12.02, f"{x:v}", ha="center", va="center", fontsize=CUERPO, fontweight="semibold", color=T.tinta, zorder=8, path_effects=borde(T))                              # debajo de cada punto grande: a los lados están las rayas
        juntas = r != "idp"; _nivel(ax, T, u, 11.45, -1.45, T.met["uniforme"], "uniforme y Optuna" if juntas else "uniforme", cortada=False)
        if o: _nivel(ax, T, o, 11.45, -1.45, T.met["optuna"], "" if juntas else "Optuna")
        if r == "idp":
            ax.text(0, -0.86, "mezcla\nmala", fontsize=CHICA, color=T.tinta2, ha="left", va="center", linespacing=1.0, zorder=6, path_effects=borde(T)); ax.text(ap[orden[0]], -0.62, "AP", fontsize=CHICA, color=T.tinta2, ha="center", va="center", zorder=6, path_effects=borde(T))
            x0 = -0.35 / _medida(ax)[0]; ax.text(x0, 4.5, "10 mezclas, una por fila", transform=ax.get_yaxis_transform(), rotation=90, ha="center", va="center", fontsize=CHICA, color=T.tinta2); ax.text(19.9, 12.02, "promedio", fontsize=CHICA, color=T.tinta2, ha="center", va="center", zorder=6, path_effects=borde(T))


@tabla("ap_peores10")
def t_ap_peores10(N):
    v = lambda c, f=str: [f(N[c.format(r=r)]) for r in LOS3]; ic = lambda x: x.con_ic                                                             # noqa: E731
    return Tabla(["Desde las 10 peores mezclas", *(f"{ROBOTS[r].nombre} ({ROBOTS[r].unidad})" for r in LOS3)], [
        ["Mezcla mala, la cota de abajo", *v("p10.{r}.mala", ic)], ["AOS sin estado (AP)", *v("p10.{r}.ap", ic)], ["Mezcla uniforme", *v("p10.{r}.uniforme", ic)], ["Mezcla de Optuna, la cota de arriba", *v("p10.{r}.optuna", ic)[:2], "es la uniforme"],
        ["AP menos la mezcla mala", *v("ap10.{r}.ap_mala", ic)], ["AP menos la uniforme", *v("ap10.{r}.ap_uniforme", ic)],
        ["Mezclas que AP mejora", *v("ap10.{r}.mejoran")], ["Mezclas en que supera a la uniforme", *v("ap10.{r}.sobre_uniforme")],
        ["Fracasan con la mezcla mala", *v("p10.{r}.mala.fracasos")], ["Fracasan con AP", *v("p10.{r}.ap.fracasos")], ["Fracasan con la uniforme", *v("p10.{r}.uniforme.fracasos")]], "lrrr", destaca=[1],
        nota="Promedios de 50 corridas (40 con Optuna). Entre corchetes, el intervalo de 95 %. Las diferencias se calculan mezcla por mezcla, con 10 mezclas. Fracasa la corrida que termina bajo la mitad de la mezcla de Optuna.")


# --------------------------------------------------------------------------------------------------------------------- a qué mezcla llega

@figura("ap_operadores", alto=7.9)
def ap_operadores(fig, T, N):
    P = N.csv("evoviz/tesis/datos/ap_partidas.csv"); P = P[(P.recursos == "limitados") & (P.metodo == "ap")]; ax = lienzo(fig); H = alto_de(fig); nombres, ancho, alto, entre, respiro = 3.92, 0.558, 0.545, 0.28, 0.13
    ys, y = [], H - 1.10
    for g in FILAS_OP: ys.append(y); y -= alto * len(g) + respiro
    for g, y0 in zip(FILAS_OP, ys):
        for k, o in enumerate(g): texto(ax, T, nombres - 0.18, y0 - (k + 0.5) * alto, nombre_op(o), ha="right", va="center_baseline")
    texto(ax, T, nombres - 0.18, ys[0] + 0.13, "de cada 100 hijos", "nota", ha="right", va="bottom"); bloque = 5 * ancho
    for x, s, n in ((nombres, "Parte de", 1), (nombres + bloque + entre, "Termina pidiendo", 3)): texto(ax, T, x + 0.03, H - 0.22, s, "fuerte", ha="left"); ax.plot([x + 0.025, x + n * bloque + (n - 1) * entre - 0.025], [H - 0.50] * 2, color=T.linea2, lw=0.6)
    parte = {p: dict(zip(ORDEN_DATOS, (100 * float(v) for v in N.texto(f"data/rates/aleatoria_{p[-1]}.txt").replace(",", " ").split()))) for p in AZAR}
    for k, r in enumerate((None, *LOS3)):
        x = nombres + k * (bloque + entre); z = parte if r is None else {p: q.set_index("operador").parte.to_dict() for p, q in P[P.robot == r].groupby("partida")}
        texto(ax, T, x + 0.03, ys[0] + 0.13, "cinco mezclas al azar" if r is None else ROBOTS[r].nombre, "nota", ha="left", va="bottom")
        for g, y0 in zip(FILAS_OP, ys): celdas(ax, T, x, y0, [[z[p][o] for p in AZAR] for o in g], T.tinta3 if r is None else T.met["ap"], ancho, alto, tope=60, tam=8)


@tabla("ap_operadores")
def t_ap_operadores(N):
    parte = [dict(zip(ORDEN_DATOS, (100 * float(v) for v in N.texto(f"data/rates/aleatoria_{p[-1]}.txt").replace(",", " ").split()))) for p in AZAR]; mayus = lambda s: s[0].upper() + s[1:]                             # noqa: E731
    return Tabla(["Operador", "Las cinco mezclas parten con", *(f"AP termina, {ROBOTS[r].nombre}" for r in LOS3)],
                 [[mayus(nombre_op(o)), f"{num(min(z[o] for z in parte), 0)} a {num(max(z[o] for z in parte), 0)}", *(f"{N[f'apfin.{r}.{o}']:v}" for r in LOS3)] for g in FILAS_OP for o in g], "lrrrr", destaca=[OPS.index("del_node")],
                 nota="De cada 100 hijos, cuántos se piden con cada operador. A la derecha, el promedio del último tercio de la corrida desde las cinco mezclas (50 corridas por robot).")


# ------------------------------------------------------------------------------------------------------------- lo que premia y lo que sirve

@figura("ap_premio", alto=8.8)
def ap_premio(fig, T, N):
    H = alto_de(fig); L = lienzo(fig); nombres, barra, por, cero = 2.95, 6.60, 0.036, 12.25; mide = {"idp": (0.28, 5), "hopper": (1.20, 1), "walker": (1.20, 1)}; claro = T.suave(T.tinta3, 0.45)       # cm por hijo, y cm por segundo o por metro
    for x, s, n in ((barra, "Lo que pide AP", "de cada 100 hijos"), (10.50, "Lo que sube al robot", "si recibe 10 de cada 100 hijos más")): texto(L, T, x, H - 0.30, s, "fuerte", ha="left"); texto(L, T, x, H - 0.68, n, "nota", ha="left")
    y = H - 1.55
    for r in LOS3:
        cm, paso = mide[r]; u = ROBOTS[r].unidad; S, Q = ({o: N[f"appremio.{r}.{o}.{q}"] for o in OPERADORES} for q in ("sube", "pide")); mejor = max(S, key=lambda o: S[o].valor); van = list(dict.fromkeys(("del_node", mejor))); otros = [o for o in S if o not in van]
        abajo = y - 0.78 * len(van); texto(L, T, 0.30, y, ROBOTS[r].nombre, "titulo", ha="left")
        for m in (-paso, 0, paso): x = cero + m * cm; L.plot([x, x], [abajo - 0.24, y + 0.30], color=T.tinta3 if m == 0 else T.linea, lw=0.9 if m == 0 else 0.6, zorder=1); texto(L, T, x, abajo - 0.44, "0" if m == 0 else f"{'+' if m > 0 else '−'}{paso}\u00a0{u}", "nota")
        for k, o in enumerate(van):
            yy = y - 0.78 * k; que = "lo que más pide, y sí sube" if len(van) == 1 else "lo que más pide" if k == 0 else "lo que más lo sube"
            texto(L, T, nombres, yy + 0.16, nombre_op(o), ha="left"); texto(L, T, nombres, yy - 0.20, que, "nota", ha="left")
            L.add_patch(Rectangle((barra, yy - 0.17), Q[o].valor * por, 0.34, color=T.met["ap"], lw=0, zorder=3)); texto(L, T, barra + Q[o].valor * por + 0.12, yy, f"{Q[o]:v}", "fuerte", ha="left", va="center_baseline")
            a, b, c = (cero + v * cm for v in (*S[o].ic, S[o].valor)); L.plot([a, b], [yy, yy], color=T.tinta, lw=1.4, zorder=4, solid_capstyle="butt"); punto(L, T, c, yy, 0.115, T.tinta, z=6); texto(L, T, b + 0.14, yy, f"{num(S[o].valor, 1)}\u00a0{u}", "fuerte", ha="left", va="center_baseline", zorder=6, path_effects=borde(T))
        x = np.array([cero + S[o].valor * cm for o in otros]); texto(L, T, nombres, abajo, f"los otros {['nueve', 'diez'][len(otros) - 9]}", "nota", ha="left"); v = [Q[o].valor for o in otros]
        texto(L, T, barra, abajo, f"{num(min(v), 0)} a {num(max(v), 0)} cada uno", "nota", ha="left"); L.scatter(x, abajo + _enjambre(x, 0.13), s=13, color=claro, lw=0.4, edgecolors=T.superficie, zorder=4)
        y = abajo - 1.30


@tabla("ap_premio")
def t_ap_premio(N):
    mayus = lambda s: s[0].upper() + s[1:]                                                                                                       # noqa: E731
    return Tabla(["Operador", *(c for r in LOS3 for c in (f"{ROBOTS[r].nombre}: lo pide", f"Sube ({ROBOTS[r].unidad})"))],
                 [[mayus(nombre_op(o)), *(c for r in LOS3 for c in (f"{N[f'appremio.{r}.{o}.pide']:v}", N[f"appremio.{r}.{o}.sube"].con_ic))] for o in OPS], "lrrrrrr", destaca=[OPS.index("del_node")],
                 nota="Lo pide: de cada 100 hijos, cuántos pide AP con ese operador, partiendo de la mezcla uniforme (10 corridas por robot, hasta la generación 3750). Sube: cuánto cambia el nivel del robot, en las cien mezclas, si ese operador recibe 10 de cada 100 hijos más, con su intervalo de 95 %.")


# ------------------------------------------------------------------------------- ¿es una coincidencia que ayude en el doble péndulo?

@figura("ap_coincidencia", alto=8.6)
def ap_coincidencia(fig, T, N):
    Q = N.csv("results/red_final_peores10.csv"); H = alto_de(fig); L = lienzo(fig); L.set_zorder(5); pos, tope = np.log1p, np.log1p(640); rng = np.random.default_rng(3)
    for r, ax in paneles_robots(fig, T, izq=0.85, der=0.30, arriba=1.10, abajo=2.72, sep=0.95).items():
        alto = 50 if r == "idp" else 20; eje_valor(ax, T, alto, np.linspace(0, alto, 6 if r == "idp" else 5), eje="y"); ax.set_xlim(-0.38, tope); ax.set_xticks(pos([0, 3, 10, 32, 100, 500]), ["0", "3", "10", "32", "100", "500"]); ax.tick_params(axis="x", labelsize=CHICA, labelcolor=T.tinta2); ax.spines["left"].set_visible(False)
        ax.axvspan(pos(32), tope, color=T.suave(T.linea2, 0.72), lw=0, zorder=0); ax.text(tope - 0.12, 0.98 * alto, "red llena", ha="right", va="top", fontsize=CHICA, color=T.tinta2, zorder=6)
        ax.set_xlabel("neuronas ocultas al final", fontsize=CHICA, color=T.tinta2, labelpad=2)
        x0, w = (v * ANCHO for v in (ax.get_position().x0, ax.get_position().width)); derecha = (x0 + w - 1.38, x0 + w)
        for x, s in zip(derecha, ("terminan llenas", "rinden")): texto(L, T, x, 1.52, s, "nota", ha="right")
        for k, (m, nombre) in enumerate((("uniforme", "uniforme"), ("ap", "AP"))):
            q = Q[(Q.robot == r) & Q.brazo.str.endswith("__" + m)]; ax.scatter(pos(q.ocultas) + rng.uniform(-0.14, 0.14, len(q)), q.examen, s=15, color=T.met[m], lw=0.4, edgecolors=T.superficie, zorder=3 + k, clip_on=False)
            y = 1.02 - 0.52 * k; punto(L, T, x0 + 0.09, y, 0.09, T.met[m]); texto(L, T, x0 + 0.30, y, nombre, ha="left", va="center_baseline")
            for x, n in zip(derecha, (N[f"ap10.{r}.{m}.llenas"], N[f"p10.{r}.{m}"])): texto(L, T, x, y, f"{n}", "fuerte", ha="right", va="center_baseline")


@tabla("ap_coincidencia")
def t_ap_coincidencia(N):
    v = lambda c, f=str: [f(N[c.format(r=r)]) for r in LOS3]; ic = lambda x: x.con_ic; solo = lambda c: [N[c].con_ic, "no se corrió", "no se corrió"]                    # noqa: E731
    return Tabla(["", *(f"{ROBOTS[r].nombre} ({ROBOTS[r].unidad})" for r in LOS3)], [
        ["AP pide borrar neurona, de cada 100 hijos", *v("appremio.{r}.del_node.pide", lambda x: f"{x:v}")],
        ["Corridas en que es lo que más pide en total", *v("apcoin.{r}.primero")],
        ["Terminan con la red llena, uniforme", *v("ap10.{r}.uniforme.llenas")], ["Terminan con la red llena, AP", *v("ap10.{r}.ap.llenas")],
        ["Lo que rinde la uniforme", *v("p10.{r}.uniforme", ic)], ["Lo que rinde AP", *v("p10.{r}.ap", ic)], ["AP menos la uniforme", *v("ap10.{r}.ap_uniforme", ic)],
        ["Sin operadores que borren: uniforme", *solo("sirve.sinborrar.uniforme")], ["Sin operadores que borren: AP", *solo("sirve.sinborrar.ap")],
        ["Red inicial casi sin conexiones: uniforme", *solo("sirve.rala.uniforme")], ["Red inicial casi sin conexiones: AP", *solo("sirve.rala.ap")]], "lrrr", destaca=[5, 8, 10],
        nota="Las dos primeras filas son 10 corridas desde la mezcla uniforme. Las cinco siguientes, 50 corridas enteras por robot; AP parte de las 10 peores mezclas. Llena: más de 32 neuronas ocultas. Las cuatro últimas son medias corridas desde la mezcla uniforme, 10 por casilla. Entre corchetes, el intervalo de 95 %.")


# ------------------------------------------------------------------------------------------------------------- cuántas corridas harían falta

@figura("ap_senal", alto=6.4)
def ap_senal(fig, T, N):
    H = alto_de(fig); P = paneles_robots(fig, T, izq=4.45, der=0.75, arriba=0.72, abajo=H - 2.62, sep=0.60, unidad=False); L = lienzo(fig); lado, paso = 0.255, 0.33; y0 = H - 4.05; gris = T.suave(T.tinta3, 0.50)
    for r, ax in P.items():
        a, d, n = (N[f"apsenal.{r}.{k}"] for k in ("azar", "separa", "corridas"))
        barras(ax, T, [Barra("Lo que cambia por azar\nen 75 generaciones", a.valor, gris, texto=str(a)), Barra("Lo que separa al mejor\noperador del peor", d.valor, T.tinta, texto=str(d))], 4.6 if r == "idp" else 1.25, (), nombres=r == "idp")
        x0 = ax.get_position().x0 * ANCHO; texto(L, T, x0, y0 + 0.62, f"{n}", "titulo", ha="left", va="center_baseline")
        for i in range(int(n.valor)): L.add_patch(Rectangle((x0 + (i % 10) * paso, y0 - (i // 10) * paso), lado, lado, color=T.met["ap"] if i == 0 else gris, lw=0))
    texto(L, T, 4.27, y0 + 0.62, "Para distinguirlos, al menos", ha="right", va="center_baseline"); texto(L, T, 4.27, y0 + 0.13, "AP tiene una", ha="right", va="center_baseline")


@tabla("ap_senal")
def t_ap_senal(N):
    v = lambda c: [str(N[f"apsenal.{r}.{c}"]) for r in LOS3]                                                                                      # noqa: E731
    return Tabla(["", *(ROBOTS[r].nombre for r in LOS3)], [
        ["Lo que cambia por azar en 75 generaciones", *v("azar")], ["Lo que separa al mejor operador del peor", *v("separa")], ["Para distinguirlos por lo que sube el robot, al menos", *v("corridas")], ["Para distinguirlos por el premio de AP", *v("generaciones")]], "lrrr",
        nota="Lo que sube el robot se lee en tramos de 75 generaciones, en que un operador recibe la mitad de los hijos. El premio de AP separa rápido al mejor del peor, pero ordena los operadores por otra cosa: cuánto cambia el lugar del hijo.")


# ------------------------------------------------------------------------------------------------------------------- qué se probó para mejorarlo

PROBADO = (("lento", "Aprender más lento", "en AP"), ("minimo", "Dejar más a los que van perdiendo", "en PM"), ("memoria", "Recordar más premios", "en FRRMAB"), ("salto", "Premiar el mejor salto", "en PM y MW"), ("antepasados", "No premiar a los antepasados", "en AP, PM y MW"),
           ("mascara", "No sortear lo que no se puede usar", "en AP"), ("tamano10", "Contar el tamaño de la red", "en AP"), ("red", "Mirar qué le pasó a la red del hijo", "en AP"))


@figura("ap_mejorar", alto=8.6)
def ap_mejorar(fig, T, N):
    n = len(PROBADO)
    for r, ax in zip(LOS3, paneles(fig, T, [(ROBOTS[r].nombre, " ") for r in LOS3], izq=5.45, der=0.5, arriba=1.25, abajo=1.0, sep=0.55)):
        eje_valor(ax, T, 165, (50, 100, 150), minimo=50); ax.set_ylim(n - 0.45, -0.55); _sin_marco(ax); _nivel(ax, T, 100, n - 0.5, -0.55, T.tinta2, cortada=False)
        for x, s, ha in ((97, "peor", "right"), (103, "mejor", "left")): ax.text(x, -0.66, s, ha=ha, va="bottom", fontsize=CHICA, color=T.tinta2)
        for y, (k, nombre, donde) in enumerate(PROBADO):
            x = N[f"apmejora.{k}.{r}"]; f = 100 if k == "tamano10" else 1
            if x.hay: ax.plot([f * v for v in x.ic], [y, y], color=T.met["ap"], lw=1.4, zorder=4, solid_capstyle="butt"); ax.scatter(f * x.valor, y, s=34, color=T.met["ap"], lw=0.6, edgecolors=T.superficie, zorder=5)
            else: ax.text(103, y, "pendiente" if k == "red" else "no se corrió", fontsize=CHICA, color=T.tinta3, va="center", zorder=6, path_effects=borde(T))
            if r == "idp":
                for dy, s, tam, c in ((-0.17, nombre, CUERPO, T.tinta), (0.25, donde, CHICA, T.tinta2)): ax.text(-0.06, y + dy, s, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=tam, color=c)
        if r == "hopper": ax.set_xlabel("con el cambio, en % de lo que rinde sin él", fontsize=CHICA, color=T.tinta2, labelpad=3)


@tabla("ap_mejorar")
def t_ap_mejorar(N):
    con = {"lento": ("Aprender más lento: β de 0.3 y no de 0.8", "AP, 3 pares", 30), "minimo": ("Mínimo por operador de 5 % y no de 2 %", "PM, 4 pares", 40), "memoria": ("Recordar 300 premios y no 150", "FRRMAB, 2 pares", 20), "salto": ("Premiar el mejor salto y no el promedio", "PM y MW, 4 pares", 40),
           "antepasados": ("No premiar a los operadores de los antepasados", "AP, PM y MW, 6 pares", 60),
           "mascara": ("No sortear operadores que no se pueden aplicar", "AP, desde la uniforme", 10), "tamano10": ("Contar el tamaño de la red en el premio, peso 10", "AP, 10 peores mezclas", 50), "tamano100": ("Lo mismo, con peso 100", "AP, 10 peores mezclas", 50), "red": ("Mirar qué le pasó a la red del hijo", "AP, 10 peores mezclas", 50)}
    celda = lambda x, k: "pendiente" if k == "red" else "no se corrió" if not x.hay else f"{num(100 * x.valor, 0)} [{num(100 * x.ic[0], 0)}, {num(100 * x.ic[1], 0)}]" if k.startswith("tamano") else f"{x:vic}"              # noqa: E731
    return Tabla(["Qué se cambió", "Dónde se probó", "Corridas", *(ROBOTS[r].nombre for r in LOS3)], [[que, donde, str(n), *(celda(N[f"apmejora.{k}.{r}"], k) for r in LOS3)] for k, (que, donde, n) in con.items()], "llrrrr",
                 nota="Lo que rinde con el cambio, en % de lo que rinde sin él. Entre corchetes, el intervalo de 95 % (97.5 % en las dos filas del tamaño). Corridas: por robot, a cada lado de la comparación. Todo con recursos limitados.")
