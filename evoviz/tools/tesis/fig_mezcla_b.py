"""Capítulo 4, ¿Importa la mezcla?, segunda mitad: por qué una mezcla mala arruina la red. Figuras y tablas."""
import math

import numpy as np

from estilo import (ANCHO, CHICA, CUERPO, LOS3, LOS6, METODOS, ROBOTS, Barra, Linea, Tabla, alto_de, ancho_texto, barras, borde, ejes, eje_valor, figura, flecha, guias, lienzo, lineas, num, punto,
                    paneles_robots, tabla, texto, titulo_panel)
from robots import dibuja_robot


def _reparte(x, separa: float, tope: float):
    """A qué altura va cada punto de una fila para que no se tapen: x en cm; separa: distancia entre centros; tope: lo más que se aparta del medio.
    Si no queda un lugar libre, el punto va donde menos se encima."""
    y = np.zeros(len(x)); puestos = []
    for i in np.argsort(x):
        mejor = (-1.0, 0.0)
        for k in range(200):
            c = (k + 1) // 2 * (1 if k % 2 else -1) * separa * 0.5
            if abs(c) > tope: break
            lejos = min(((x[i] - a) ** 2 + (c - b) ** 2 for a, b in puestos), default=9.0)
            if lejos > mejor[0]: mejor = (lejos, c)
            if lejos >= separa ** 2 * 0.98: break
        y[i] = mejor[1]; puestos.append((x[i], y[i]))
    return y


def _cota(ax, T, x: float, rotulo: str, color: str, y0: float, y1: float, ha: str = "center", dx: float = 0.0):
    """Un nivel de referencia: raya cortada de y0 a y1 con su nombre arriba."""
    ax.plot([x, x], [y0, y1], color=color, lw=1.1, ls=(0, (3.5, 2.5)), zorder=2, clip_on=False)
    ax.annotate(rotulo, (x, y1), xytext=(dx, 3), textcoords="offset points", ha=ha, va="bottom", fontsize=CHICA, color=T.tinta2, annotation_clip=False, linespacing=1.15)


def _claves(fig, T, x: float, y: float, cosas, aire: float = 0.45):
    """Una línea que dice qué es cada punto: (color, nombre[, radio[, hueco]])."""
    L = lienzo(fig)
    for color, nombre, *q in cosas:
        r = q[0] if q else 0.065; punto(L, T, x + r, y, r, color, hueco=len(q) > 1); texto(L, T, x + 2 * r + 0.12, y, nombre, "nota", ha="left", va="center_baseline"); x += 2 * r + 0.12 + ancho_texto(nombre, CHICA) + aire


# --------------------------------------------------------------------------------------------------------------- el tamaño como causa (péndulo)

FILAS = (("normal", "Tamaño normal"), ("c050", "La mitad de las conexiones"), ("c025", "Un cuarto de las conexiones"), ("n4", "Cuatro veces las neuronas"), ("n4c4", "Cuatro veces las dos cosas"))


@figura("tamano_causa", alto=7.9)
def tamano_causa(fig, T, N):
    S = N.csv("results/tamano.csv"); S = S[S.robot == "idp"]; H = alto_de(fig); izq, der, abajo, arriba = 5.0, 2.55, 0.85, 0.90; ancho, alto = ANCHO - izq - der, H - abajo - arriba
    ax = ejes(fig, izq, abajo, ancho, alto); eje_valor(ax, T, 50, (0, 10, 20, 30, 40, 50)); y = np.array([0, 1.18, 2.18, 3.36, 4.36]); ax.set_ylim(y[-1] + 0.55, -0.55)
    ax.spines["bottom"].set_visible(False); ax.spines["left"].set_color(T.linea2); ax.set_yticks([]); linea = N["p10.idp.optuna"].valor / 2; tr = ax.get_yaxis_transform()
    ax.set_xlabel("segundos en pie del doble péndulo, de 50", fontsize=CHICA, color=T.tinta2, labelpad=2)
    for (b, nombre), yy in zip(FILAS, y):
        q = f"tamcausa.{b}"; x = S[S.brazo == b].examen.to_numpy(); m = N[q]
        ax.barh(yy, m.valor, height=0.62, color=T.suave(T.tinta3, 0.62), zorder=3)
        d = _reparte(x / 50 * ancho, 0.155, 0.36) * (y[-1] + 1.10) / alto
        for bien in (True, False): k = (x >= linea) == bien; ax.scatter(x[k], yy + d[k], s=10, color=T.tinta2 if bien else T.rojo, lw=0.5, edgecolors=T.superficie, zorder=5)
        ax.text(-izq / ancho + 0.004, yy - 0.16, nombre, transform=tr, fontsize=CUERPO, fontweight="semibold" if b == "normal" else "regular", color=T.tinta, va="center")
        ax.text(-izq / ancho + 0.004, yy + 0.21, f"{N[q + '.neuronas']}, {N[q + '.conexiones']}", transform=tr, fontsize=CHICA, color=T.tinta2, va="center")
        ax.text(1 + 0.25 / ancho, yy - 0.14, f"{m}", transform=tr, fontsize=CUERPO + 1.5, fontweight="semibold", color=T.tinta, va="center")
        ax.text(1 + 0.25 / ancho, yy + 0.25, f"fracasan {N[q + '.fracasos']}", transform=tr, fontsize=CHICA, color=T.tinta2, va="center")
    _cota(ax, T, N["p10.idp.optuna"].valor, f"mezcla de Optuna\n{N['p10.idp.optuna']}", T.met["optuna"], y[-1] + 0.45, -0.55)
    _cota(ax, T, N["p10.idp.mala"].valor, f"las 10 peores mezclas\n{N['p10.idp.mala']}", T.met["mala"], y[-1] + 0.45, -0.55)
    _claves(fig, T, 0.05, 0.33, ((T.tinta2, "una corrida"), (T.rojo, "una corrida que fracasa")))


@tabla("tamano_causa")
def t_tamano_causa(N):
    F = [(nombre, *(f"{N[f'tamcausa.{b}.{c}']:v}" for c in ("neuronas", "conexiones")), f"{N[f'tamcausa.{b}']:vic}", str(N[f"tamcausa.{b}.fracasos"]), None if b == "normal" else f"{N[f'tamcausa.menos.{b}']:vic}")
         for b, nombre in (*FILAS[:3], ("c012", "Un octavo de las conexiones"), *FILAS[3:], ("q050", "La mitad, sorteadas y fijas"), ("q025", "Un cuarto, sorteadas y fijas"), ("q012", "Un octavo, sorteadas y fijas"))]
    return Tabla(columnas=["Red que se pide", "Neuronas", "Conexiones", "Segundos en pie", "Fracasan", "Normal menos ésta"], filas=F, alinea="lrrrrr", destaca=[0],
                 nota="Doble péndulo, 20 corridas por fila, con las mismas semillas. Entre corchetes, el intervalo de 95 %. Sorteadas y fijas: las conexiones se sortean al partir y ningún operador las cambia.")


# --------------------------------------------------------------------------------------------------------------------- las 20 redes crecen juntas

@figura("crecen_juntas", alto=7.0)
def crecen_juntas(fig, T, N):
    S = N.csv("results/crecen_juntas.csv"); S = S[S.brazo == "ref_defecto"]; H = alto_de(fig); c = T.met["estandar"]; g = S[(S.robot == "idp") & (S.semilla == 701)]
    ax = ejes(fig, 0.95, 0.95, 8.3, H - 2.05); titulo_panel(ax, T, "Las 20 redes crecen a la vez", "neuronas por red, una corrida del doble péndulo"); eje_valor(ax, T, 7500, (0, 2500, 5000, 7500)); eje_valor(ax, T, 400, (0, 100, 200, 300, 400), eje="y")
    for lado in ("left", "bottom"): ax.spines[lado].set_visible(False)
    ax.set_xlabel("generación", fontsize=CHICA, color=T.tinta2, labelpad=2); ax.fill_between(g.gen, g.minimo, g.maximo, color=T.tinta, lw=0.9, zorder=4)
    z = ejes(fig, 5.45, 1.62, 3.35, 1.62); q = g[(g.gen >= 4500) & (g.gen <= 5000)]; z.fill_between(q.gen, q.minimo, q.maximo, color=T.suave(c, 0.35), lw=0, zorder=3)      # un tramo visto de cerca
    for v in (q.minimo, q.maximo): z.plot(q.gen, v, color=T.tinta, lw=1.0, zorder=4)
    z.set_xlim(4500, 5000); z.set_ylim(244, 274); z.set_xticks((4500, 5000), ("4500", "5000"), fontsize=CHICA, color=T.tinta2); z.set_yticks((250, 270), ("250", "270"), fontsize=CHICA, color=T.tinta2); z.set_facecolor(T.superficie)
    for t, ha in zip(z.get_xticklabels(), ("left", "right")): t.set_ha(ha)
    for e in z.spines.values(): e.set_visible(True); e.set_color(T.linea2); e.set_linewidth(0.6)
    z.text(4522, 269.5, "la más grande", fontsize=CHICA, color=T.tinta, va="center"); z.text(4978, 249.5, "la más chica", fontsize=CHICA, color=T.tinta, va="center", ha="right")
    for (x, y), (a, b) in (((4500, 244), (0, 1)), ((5000, 274), (1, 1))): ax.annotate("", (a, b), xytext=(x, y), xycoords=z.transAxes, textcoords=ax.transData, arrowprops=dict(arrowstyle="-", color=T.linea2, lw=0.6, shrinkA=0, shrinkB=0), zorder=3)
    ax.plot([4500, 5000, 5000, 4500, 4500], [244, 244, 274, 274, 244], color=T.linea2, lw=0.6, zorder=3)
    ay = ejes(fig, 10.35, 0.95, 5.35, H - 2.05); titulo_panel(ay, T, "En los tres robots", "NEAT con las tasas estándar"); ay.set_axis_off(); ay.set_xlim(0, 380); ay.set_ylim(2.95, -0.14)
    for k, r in enumerate(LOS3):
        a, b = N[f"crecen.{r}.crece"], N[f"crecen.{r}.difieren"]; ay.text(0, k + 0.12, ROBOTS[r].nombre, fontsize=CUERPO, fontweight="semibold", color=T.tinta, va="center")
        ay.barh(k + 0.40, a.valor, height=0.25, color=c); ay.barh(k + 0.69, b.valor, height=0.25, color=T.tinta)
        ay.text(8, k + 0.40, f"cada red suma {a}", fontsize=CUERPO, color=T.sobre(c), va="center_baseline"); ay.text(b.valor + 8, k + 0.69, f"y entre ellas se diferencian en {b:v}", fontsize=CUERPO, color=T.tinta, va="center_baseline")


@tabla("crecen_juntas")
def t_crecen_juntas(N):
    fila = lambda que, de, k, f="v": (que, de, *(f"{N[f'crecen.{r}.{k}']:{f}}" for r in LOS3))                                                # noqa: E731
    std, todas, crece = "NEAT estándar", "Muchas mezclas", "Neuronas que suma la red en la corrida"
    F = [fila(crece, std, "crece"), fila("Neuronas entre la red más chica y la más grande de las 20", std, "difieren"), fila("Lo más que llegaron a separarse, en neuronas", std, "a_lo_mas"),
         fila("Cuánto se aparta una red del promedio de su población", todas, "dispersion", ""), fila("Relación entre tamaño y puntaje dentro de la población", todas, "puntaje"),
         fila("Relación entre lo que crece la red y lo que ponen los operadores y el cruce", todas, "operadores"), fila(crece, "NEAT estándar, recursos amplios", "amplios_estandar")]
    n = [f"{N[f'crecen.{r}.corridas']:v}" for r in LOS3]
    return Tabla(columnas=["Qué se midió", "Corridas", *(ROBOTS[r].nombre for r in LOS3)], filas=F, alinea="llrrr",
                 nota=f"NEAT estándar: 5 corridas por robot, promedio. Muchas mezclas: {n[0]}, {n[1]} y {n[2]} corridas, medianas. Salvo la última fila, 20 redes × 7500 generaciones; recursos amplios son 150 × 1000. "
                      "Las relaciones son correlaciones: 0 es ninguna y 1, completa.")


# ------------------------------------------------------------------------------------------------------------------- las tres señales del péndulo

@figura("tres_sensores", alto=7.6)
def tres_sensores(fig, T, N):
    H = alto_de(fig); L = lienzo(fig); q = (0.0, 0.30, -0.62); x0, y0, e = 1.35, 1.10, 4.35; arco = lambda c, r, a, b, n=30: ([c[0] + r * math.sin(t) for t in np.linspace(a, b, n)], [c[1] + r * math.cos(t) for t in np.linspace(a, b, n)])   # noqa: E731
    texto(L, T, 0.05, H - 0.28, "Tres señales sin reemplazo", "titulo", ha="left"); texto(L, T, 7.75, H - 0.28, "Cuánto aguanta cada red", "titulo", ha="left"); L.plot([0.25, 2.75], [y0, y0], color=T.linea2, lw=2.2, solid_capstyle="round", zorder=1)
    C = dibuja_robot(L, T, "idp", list(q), x0, y0, e, color=T.suave(T.tinta3, 0.40)); codo = C.libres[1]; a = q[1]; b = a + q[2]      # el robot, apagado: lo que importa son las flechas
    L.plot([codo[0], codo[0] + 1.62 * math.sin(a)], [codo[1], codo[1] + 1.62 * math.cos(a)], color=T.tinta3, lw=0.9, ls=(0, (3, 2.2)), zorder=4)
    L.plot(*arco(codo, 1.22, a, b + 0.12), color=T.tinta, lw=1.8, zorder=6)                                                          # el ángulo entre las barras
    for c, r, de, a_ in ((codo, 2.40, b + 0.14, b + 0.52), ((x0, y0), 1.45, a + 0.15, a + 0.60)): L.add_patch(_giro(T, *arco(c, r, de, a_)))
    for y, t, k in ((codo[1] + 2.22, "giro de la barra\nde arriba", "arriba"), (codo[1] + 0.86, "ángulo entre\nlas dos barras", "angulo"), (y0 + 0.92, "giro de la barra\nde abajo", "abajo")):
        texto(L, T, 3.05, y + 0.20, t, "nota", ha="left", linespacing=1.15); texto(L, T, 3.05, y - 0.36, f"falta en {N[f'tresen.pierden.{k}']}", "fuerte", ha="left")
    S = N.csv("results/tres_sensores.csv"); S = S[(S.conjunto == "cien") & S.corrida.str.fullmatch(r"m\d+/s80[12]")]; izq = 7.75; ancho, alto = ANCHO - izq - 0.45, H - 2.35
    ax = ejes(fig, izq, 0.95, ancho, alto); eje_valor(ax, T, 50, (0, 10, 20, 30, 40, 50)); ax.set_ylim(alto, 0); ax.set_yticks([]); ax.spines["bottom"].set_visible(False); ax.spines["left"].set_color(T.linea2); linea = N["tresen.linea"].valor
    ax.set_xlabel("segundos en pie, de 50", fontsize=CHICA, color=T.tinta2, labelpad=2); tr = ax.get_yaxis_transform()
    for k, (t_, clave, nombre) in enumerate(((1, "tresen.con", "Conserva\nlas tres"), (0, "tresen.sin", "Perdió\nalguna"))):
        x = S[S.tiene == t_].examen.to_numpy(); medio = (0.70, 0.90)[k]; d = _reparte(x / 50 * ancho, 0.145, medio); yy = (1.36, 3.87)[k]; m = N[clave]       # el eje y va en centímetros
        ax.plot([m.valor] * 2, [yy - medio - 0.07, yy + medio + 0.07], color=T.tinta, lw=2.2, zorder=4, solid_capstyle="butt")
        for bien in (True, False): i = (x >= linea) == bien; ax.scatter(x[i], yy + d[i], s=8.5, color=T.tinta2 if bien else T.rojo, lw=0.4, edgecolors=T.superficie, zorder=5)
        ax.text(m.valor, yy - medio - 0.12, str(m), fontsize=CUERPO + 1.5, fontweight="semibold", color=T.tinta, ha="center", va="bottom", zorder=7, path_effects=borde(T))
        ax.text(-0.22 / ancho, yy - 0.10, nombre, transform=tr, fontsize=CUERPO, fontweight="semibold", color=T.tinta, ha="right", va="center", linespacing=1.15)
        ax.text(-0.22 / ancho, yy + 0.52, f"{N[clave + '.redes']}", transform=tr, fontsize=CHICA, color=T.tinta2, ha="right", va="center")
    _cota(ax, T, N["tresen.optuna"].valor, f"mezcla de Optuna\n{N['tresen.optuna']}", T.met["optuna"], alto, 0.0); _cota(ax, T, linea, f"fracasa bajo\n{N['tresen.linea']}", T.rojo, alto, 0.0)


def _giro(T, xs, ys):
    """Una flecha curva que sigue esos puntos: hacia dónde gira algo."""
    from matplotlib.patches import FancyArrowPatch
    from matplotlib.path import Path
    return FancyArrowPatch(path=Path(list(zip(xs, ys))), arrowstyle="-|>,head_length=4.2,head_width=2.3", mutation_scale=1, lw=1.8, color=T.tinta, fc=T.tinta, shrinkA=0, shrinkB=0, zorder=6, joinstyle="miter", capstyle="butt")


@tabla("tres_sensores")
def t_tres_sensores(N):
    F = [("Cien mezclas al azar, media corrida", f"{N['tresen.redes']:v}", f"{N['tresen.con.redes']:v}", str(N["tresen.con"]), str(N["tresen.sin"]))]
    F += [(METODOS[m].nombre, f"{N[f'tresen.{m}.conservan']:n}", f"{N[f'tresen.{m}.conservan']:v}", *(str(N[f"tresen.{m}.{k}"]) if N[f"tresen.{m}.{k}"].hay else None for k in ("con", "sin"))) for m in LOS6]
    return Tabla(columnas=["", "Redes", "Conservan las tres", "Nivel con las tres", "Nivel sin alguna"], filas=F, alinea="lrrrr", destaca=[0], nota="Doble péndulo. Los métodos parten de las 10 peores mezclas, corridas enteras; Optuna y las tasas estándar no dependen de ellas.")


# --------------------------------------------------------------------------------------------------------------------- cuántos sensores se pierden

@figura("sensores_perdidos", alto=8.4)
def sensores_perdidos(fig, T, N):
    H = alto_de(fig); L = lienzo(fig); izq = 3.3; P = paneles_robots(fig, T, unidad=False, izq=izq, arriba=H - 3.25, abajo=0.62)
    for y, a, b in ((6.95, "Al partir", "cada sensor llega a"), (5.42, "La cuenta", "si se borra al azar la mitad de las conexiones, queda suelto")): texto(L, T, 0.05, y, a, "fuerte", ha="left"); texto(L, T, 0.05, y - 0.22, b, "nota", ha="left", va="top", ancho=2.75, linespacing=1.15)
    texto(L, T, 0.05, 3.70, "Lo medido", "fuerte", ha="left"); texto(L, T, izq, 3.70, "sensores sin conexión directa a un motor al terminar la corrida, de cada 100", "nota", ha="left")
    for r, ax in P.items():
        for t in list(ax.texts): t.remove()
        x0 = ax.get_position().x0 * ANCHO; m = int(N[f"senper.{r}.motores"].valor); yc = 6.80; alto = {2: 0.90, 6: 1.45, 12: 1.75}[m]
        texto(L, T, x0, H - 0.28, ROBOTS[r].nombre, "titulo", ha="left")
        for y in np.linspace(yc + alto / 2, yc - alto / 2, m): L.plot([x0 + 0.13, x0 + 1.55], [yc, y], color=T.linea2, lw=0.9, zorder=2); punto(L, T, x0 + 1.55, y, 0.065, T.tinta2)
        punto(L, T, x0 + 0.13, yc, 0.12, T.tinta); texto(L, T, x0 + 1.85, yc + 0.36, str(m), "titulo", ha="left"); texto(L, T, x0 + 1.85, yc - 0.24, "neuronas\nde motor", "nota", ha="left", linespacing=1.15)
        texto(L, T, x0, 4.98, f"1 de cada {N[f'senper.{r}.mitad']:v}", "titulo", ha="left")
        barras(ax, T, [Barra(METODOS[q].nombre, N[f"senper.{r}.{q}"].valor, T.met[q], texto=f"{N[f'senper.{r}.{q}']}") for q in ("mala", "uniforme", "ap")], 100, (0, 50, 100), nombres=r == "idp")


@tabla("sensores_perdidos")
def t_sensores_perdidos(N):
    F = [(ROBOTS[r].nombre if k == 0 else "", f"{N[f'senper.{r}.motores']:v}" if k == 0 else "", METODOS[m].nombre, *(str(N[f"senper.{r}.{m}{q}"]) for q in ("", ".cuenta", ".camino", ".examen"))) for r in LOS3 for k, m in enumerate(("mala", "uniforme", "ap"))]
    return Tabla(columnas=["Robot", "Neuronas de motor", "Método", "Sin conexión directa", "Según la cuenta", "Sin ningún camino", "Nivel"], filas=F, alinea="lrlrrrr", nota="Parte de las neuronas de entrada que quedó sin conexión en la red entregada. 50 redes por fila, desde las 10 peores mezclas.")


# ------------------------------------------------------------------------------------------------------------------- NEAT deja de mejorar al llenarse

LINEAS = (("uniforme", "Uniforme"), ("pesos", "Cargada a los pesos"), ("estandar", "NEAT estándar"))


@figura("se_estanca", alto=9.6)
def se_estanca(fig, T, N):
    S = N.csv("evoviz/tesis/datos/estanca.csv"); H = alto_de(fig); izq, der, sep = 0.95, 2.75, 0.80; w = (ANCHO - izq - der - 2 * sep) / 3; c = {"uniforme": T.met["uniforme"], "pesos": T.grupo["pesos"], "estandar": T.met["estandar"]}
    for k, r in enumerate(LOS3):
        x0 = izq + k * (w + sep); A = ejes(fig, x0, 4.55, w, H - 5.70); B = ejes(fig, x0, 0.95, w, 2.60); R = ROBOTS[r]
        titulo_panel(A, T, R.nombre, R.medida); eje_valor(A, T, 7500, (0, 3750, 7500)); eje_valor(A, T, R.eje, R.marcas, eje="y"); eje_valor(B, T, 7500, (0, 3750, 7500)); eje_valor(B, T, 450, (0, 200, 400), eje="y")
        B.text(0, 1 + 0.18 / 2.60, "neuronas por red", transform=B.transAxes, fontsize=CHICA, color=T.tinta2, va="baseline")
        for ax in (A, B):
            for lado in ("left", "bottom"): ax.spines[lado].set_visible(False)
        B.set_xlabel("generación", fontsize=CHICA, color=T.tinta2, labelpad=2); A.set_xticklabels([])
        for ax, col in ((A, "nivel"), (B, "neuronas")):
            s = []
            for m, nombre in LINEAS:
                g = S[(S.robot == r) & (S.mezcla == m)].dropna(subset=[col]).groupby("gen")[col]; v = g.median()
                if col == "nivel": q = g.mean(); v = q.rolling(3, center=True).mean().dropna(); v[7500] = q.iloc[-3:].mean()                  # cada punto, tres mediciones seguidas; el último, las tres del final
                s.append(Linea(nombre, v.index.to_numpy(), v.to_numpy(), c[m], destaca=m == "estandar"))
            lineas(ax, T, s, final=k == 2 and ax is A)
            if k == 2 and ax is B:
                for q, t in ((s[2], s[2].nombre), (s[1], "las otras dos")): B.plot([7500], [q.y[-1]], "o", ms=3.4, color=q.color, clip_on=False, zorder=6); B.annotate(t, (7500, q.y[-1]), xytext=(3.4, 0), textcoords="offset points", va="center", fontsize=CHICA, fontweight="semibold" if q.destaca else "regular", color=T.tinta if q.destaca else T.tinta2)
        if r == "idp":                                                                                     # aquí el orden de las líneas es otro: se nombran en su lugar
            for ax, x, y, t in ((A, 7350, 36.2, "Cargada a los pesos"), (A, 3300, 3.3, "Uniforme"), (B, 7350, 110, "Uniforme")): ax.text(x, y, t, fontsize=CHICA, color=T.tinta2, ha="right", va="center", zorder=8, path_effects=borde(T))
        for gen, q in ((3750, "mitad"), (7500, "fin")):                                                    # NEAT estándar, con su número a mitad y al final
            v = N[f"estanca.{r}.estandar.{q}"]; A.plot([gen], [v.valor], "o", ms=4.6, color=c["estandar"], mec=T.superficie, mew=0.8, zorder=7, clip_on=False)
            A.annotate(f"{v:v}", (gen, v.valor), xytext=(0, -5) if r != "idp" else (0, 5), textcoords="offset points", ha="center" if gen == 3750 else "right", va="top" if r != "idp" else "bottom", fontsize=CUERPO, fontweight="semibold", color=T.tinta, zorder=8, path_effects=borde(T))


@tabla("se_estanca")
def t_se_estanca(N):
    F = [(ROBOTS[r].nombre if k == 0 else "", {"estandar": "NEAT con las tasas estándar", "pesos": "Cargada a los pesos", "uniforme": "Mezcla uniforme"}[m], *(str(N[f"estanca.{r}.{m}.{q}"]) for q in ("mitad", "fin")), f"{N[f'estanca.{r}.{m}.cambio']:vic}", f"{N[f'estanca.{r}.{m}.neuronas']:v}")
         for r in LOS3 for k, m in enumerate(("estandar", "pesos", "uniforme"))]
    return Tabla(columnas=["Robot", "Mezcla", "A mitad", "Al final", "Cambio", "Neuronas al final"], filas=F, alinea="llrrrr", destaca=[0, 3, 6], nota="20 corridas por fila. El nivel es el promedio de tres mediciones seguidas; el cambio lleva su intervalo de 95 %.")


# ------------------------------------------------------------------------------------------------------------------- la red que entrega cada método

def _lugares(roles, C) -> dict:
    """Dónde va cada neurona en un cuadro de 1 × 1: entradas a la izquierda, salidas a la derecha y las ocultas entre ellas, según qué tan lejos están de cada lado."""
    ent, ocu, sal = ([i for i, r in enumerate(roles) if r == q] for q in ("entrada", "oculta", "salida"))
    P = {i: (0.0, 1 - k / (len(ent) - 1)) for k, i in enumerate(ent)} | {i: (1.0, 0.72 - 0.44 * k) for k, i in enumerate(sal)}
    if not ocu: return P
    if len(ocu) <= 12:
        for k, i in enumerate(ocu): P[i] = (0.5 + 0.10 * (-1) ** k * (len(ocu) > 1), 0.5 if len(ocu) == 1 else 0.88 - 0.76 * k / (len(ocu) - 1))
        return P
    n = math.ceil(math.sqrt(len(ocu) * 1.6)); f = math.ceil(len(ocu) / n)
    for k, i in enumerate(ocu): P[i] = (0.16 + 0.68 * (k % n + 0.5 * (k // n % 2)) / n, 1 - (k // n + 0.5) / f)
    return P


@figura("redes_finales", alto=11.7)
def redes_finales(fig, T, N):
    J = N.json("evoviz/tesis/datos/redes_finales.json"); L = lienzo(fig); H = alto_de(fig); W, sep = 4.75, 0.80; alto = 3.15
    for k, m in enumerate(LOS6):
        q = J[m]; x0 = 0.05 + (k % 3) * (W + sep); y1 = H - 0.28 - (k // 3) * 5.55; y = y1 - 1.05 - alto; c = T.met[m]
        texto(L, T, x0, y1, METODOS[m].nombre.split(" (")[0], "titulo", ha="left")
        texto(L, T, x0, y1 - 0.47, f"{N[f'redfin.{m}.neuronas']}, {N[f'redfin.{m}.conexiones']}", "nota", ha="left")
        P = {i: (x0 + 0.12 + a * (W - 0.4), y + b * alto) for i, (a, b) in _lugares(q["roles"], q["conexiones"]).items()}; muchas = len(q["conexiones"]) > 150
        for a, b, w in q["conexiones"]: L.plot(*zip(P[a], P[b]), color=T.suave(c, 0.35 if muchas else 0.15), lw=0.25 if muchas else 0.5 + 0.05 * min(abs(w), 20), zorder=2)
        for i, r in enumerate(q["roles"]):
            suelta = i in q["sin_camino"]; punto(L, T, *P[i], {"entrada": 0.065, "salida": 0.12}.get(r, 0.05 if muchas else 0.085), T.rojo if suelta else T.tinta if r != "oculta" else T.tinta2, hueco=suelta, z=5)
        e = f"{N[f'redfin.{m}.examen']} en pie"; texto(L, T, x0, y - 0.50, e, "fuerte", ha="left", va="baseline"); texto(L, T, x0 + ancho_texto(e, CUERPO, "semibold") + 0.25, y - 0.50, f"promedio: {N[f'p10.idp.{m}']}", "nota", ha="left", va="baseline")
    _claves(fig, T, 0.05, 0.20, ((T.tinta, "entrada"), (T.rojo, "entrada que no llega a ningún motor", 0.065, True), (T.tinta2, "neurona oculta", 0.085), (T.tinta, "neurona de motor", 0.12)), aire=0.60)


@tabla("redes_finales")
def t_redes_finales(N):
    F = []
    for r in LOS3:
        for k, m in enumerate(LOS6):
            q = f"redfin.{r}.{m}"; es_uniforme = r == "walker" and m == "optuna"; red = f"redfin.{r}.uniforme" if es_uniforme else q; falta = N[f"{q}.sana"].llega                # la fecha en que llega, o «sin medir»
            F.append((ROBOTS[r].nombre if k == 0 else "", METODOS[m].nombre + (", es la uniforme" if es_uniforme else ""), *(f"{N[f'{red}.{c}']:v}" if f"{red}.{c}" in N else None for c in ("neuronas", "conexiones")),
                      *(f"{N[f'{q}.{c}']:v}" if N[f"{q}.{c}"].hay else "sin medir" if falta == "sin medir" else "pendiente" for c in ("falta", "llena", "sana"))))
    return Tabla(columnas=["Robot", "Método", "Neuronas", "Conexiones", "Le falta un sensor", "Llena", "Sana"], filas=F, alinea="llrrrrr",
                 nota="Neuronas y conexiones de la red que se entrega (mediana; una raya es que no se midió). Las tres últimas columnas: con qué población termina la corrida, de cada 100.")
