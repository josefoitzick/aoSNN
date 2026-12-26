"""Capítulo 4, ¿importa la mezcla?, primera mitad: las cien mezclas al azar, los dos recursos, las 10 peores y el tamaño de la red.

    cien.<robot>.peor .promedio .mejor .uniforme .optuna      niveles a media corrida; .entre y .dentro: cuánto cambia entre mezclas y entre semillas
    cien.<robot>.fracasan .pierden30                          de las cien, cuántas, descontado el azar; .bajo_mitad, cuántos puntos se ven bajo la mitad de Optuna (.mitad) sin descontarlo
    comun.<robot>  comun.tres                                 de las cien, cuántas llegan al 80 % de la mejor referencia; comun.<robot>.piso, ese nivel
    comun.<cómo>.<robot>  .busqueda                           una mezcla para los tres: cuánto rinde contra la mejor referencia y cuántas corridas pide antes (cualquiera, veinte, mejores, uniforme, optuna)
    comun.veinte.acierta                                      de cada cien búsquedas así, en cuántas la elegida sirve de verdad en los tres robots
    amplim.<recursos>.<robot>.<mezcla>                        niveles con recursos amplios y limitados; ….<a>_<b>, a / b con las semillas pareadas; ….azar1 a azar5, cinco mezclas sorteadas
    diezp.<robot>.<operador>  .otras                          de cada 100 hijos, cuántos le da la mezcla a ese operador: las 10 peores y las otras 90
    diezp.<robot>.doble  .resto                               nivel de las mezclas que borran conexiones más del doble que la uniforme, y de las demás; diezp.doble.mezclas, cuántas son
    diezp.efecto.<robot>.<operador>                           cuánto cambia el nivel si ese operador recibe 10 de cada 100 hijos más
    formared.<robot>.<clase>  .mezclas                        nivel de las mezclas según cómo queda la red; cuántas son
    formared.<robot>.explica  .no_azar                        de lo que separa a las mezclas y no es azar, cuánto explica la forma de la red
    formared.<robot>.por_neurona  .peores.por_neurona         conexiones por neurona al partir, y en las que ganaron neuronas de las 10 peores
    cuentat.*                                                 neuronas ocultas = (agregar − borrar) × generaciones, contra lo medido
    cuentat.cien.<robot>  .calla                              en cuántas de las cien mezclas la cuenta dice bien si la red crecerá de más; cuántas crecen sin que lo diga
"""
from math import comb

import numpy as np

from banco import bordes, control, numeros, razon
from estilo import LOS3, OPERADORES, ORDEN_DATOS, ROBOTS, num

EXAMENES, TAMANO, MEZCLAS = "results/azar100_examenes.csv", "results/azar100_tamano.csv", "data/rates/azar100.txt"
DOS = [801, 802]                                            # las semillas que corrieron las cien mezclas
SECCION = {"idp": "34.1, 34.4", "hopper": "34.1, 34.3, 34.4", "walker": "34.4"}
SORTEOS = 20_000
EN = {"idp": "el doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}


# ------------------------------------------------------------------------------------------------------------------- lo que usan las figuras

def cien_mezclas(N, robot: str):
    """El examen de las cien mezclas con sus dos semillas comunes: tabla de 100 × 2."""
    T = N.csv(EXAMENES); T = T[(T.robot == robot) & T.mezcla.str.fullmatch(r"m\d{3}")]
    return T[T.semilla.isin(DOS)].pivot(index="mezcla", columns="semilla", values="examen_m")


def referencia(N, robot: str, cual: str) -> np.ndarray:
    """Las 40 semillas de una referencia. En Walker2d, Optuna eligió la uniforme."""
    T = N.csv(EXAMENES); v = T[(T.robot == robot) & (T.mezcla == cual)].sort_values("semilla").examen_m.to_numpy(float)
    return v if len(v) or cual != "optuna" else referencia(N, robot, "uniforme")


def peores(N, robot: str) -> list: return N.texto(f"data/rates/azar100_{robot}_peores10.txt").split()


def reparto(N) -> dict:
    """{mezcla: {operador: de cada 100 hijos}} de las cien mezclas."""
    F = [l.split() for l in N.texto(MEZCLAS).split("\n") if l.startswith("m")]
    return {m: dict(zip(ORDEN_DATOS, (100 * float(v) for v in t.split(",")))) for m, t in F}


def banda_del_azar(N, robot: str, sorteos: int = 4000):
    """Entre qué valores caería cada lugar, de la peor a la mejor, si las cien mezclas fueran iguales: el promedio general más el azar de las semillas,
    medido dentro de cada mezcla. Lo que se sale de esta banda es la mezcla; lo que queda adentro puede ser sólo suerte."""
    X = cien_mezclas(N, robot).to_numpy(); e = ((X - X.mean(1, keepdims=True)) * np.sqrt(X.shape[1] / (X.shape[1] - 1))).ravel()
    q = np.sort(X.mean() + e[np.random.default_rng(1).integers(0, len(e), (sorteos, *X.shape))].mean(2), axis=1); lo, hi = np.percentile(q, [2.5, 97.5], axis=0)
    return np.maximum(lo, 0), hi


CLASES = {"conserva": "Conserva su tamaño", "pelada": "Perdió conexiones", "crecida": "Ganó neuronas", "enredada": "Ganó conexiones"}


def forma(N, robot: str):
    """Por mezcla: cuánto crecieron las neuronas y las conexiones (mediana de sus dos corridas, en veces las iniciales), el nivel y la clase.
    La regla es la de la metodología 34.1: fuera de su tamaño si pasa de 1.5 veces las neuronas, o queda bajo 0.5 o sobre 2 veces las conexiones. Si le
    pasan dos cosas manda la pérdida de conexiones: una red con un décimo de las suyas ya casi no controla nada, tenga las neuronas que tenga."""
    T = N.csv(TAMANO); g = T[(T.robot == robot) & T.semilla.isin(DOS) & T.mezcla.str.fullmatch(r"m\d{3}")].groupby("mezcla")
    X = g[["neuronas", "conexiones"]].median(); X["nivel"] = cien_mezclas(N, robot).mean(axis=1).reindex(X.index)
    X["clase"] = np.select([X.conexiones < 0.5, X.neuronas > 1.5, X.conexiones > 2], ["pelada", "crecida", "enredada"], "conserva")
    return X


# --------------------------------------------------------------------------------------------------------------------------- las cien mezclas

def corrige(X):
    """Metodología 34: el promedio de cada mezcla, acercado al general para que su dispersión sea la de las mezclas y no la del azar de las semillas.
    X: … × mezclas × semillas. Devuelve (promedios corregidos, desvío entre mezclas, desvío entre semillas)."""
    n = X.shape[-1]; m = X.mean(-1); dentro = X.var(-1, ddof=1).mean(-1); entre = np.maximum(0.0, m.var(-1, ddof=1) - dentro / n)
    centro = m.mean(-1, keepdims=True); B = np.sqrt(entre / np.maximum(entre + dentro / n, 1e-12))
    return centro + B[..., None] * (m - centro), np.sqrt(entre), np.sqrt(dentro)


def _cuantas(X, ref, cumple, sorteos: int = SORTEOS):
    """De las cien, cuántas cumplen (promedio corregido, referencia), con su intervalo: se sortean mezclas, y las semillas de la referencia."""
    rng = np.random.default_rng(34); i = rng.integers(0, len(X), (sorteos, len(X))); L = ref[rng.integers(0, len(ref), (sorteos, len(ref)))].mean(1)
    q = np.concatenate([cumple(corrige(X[i[a:a + 2000]])[0], L[a:a + 2000, None]).mean(1) for a in range(0, sorteos, 2000)])
    return int(cumple(corrige(X)[0], ref.mean()).sum()), bordes(100 * q)


@numeros
def cien(N):
    P = {}
    for r in LOS3:
        R = ROBOTS[r]; W = cien_mezclas(N, r); X = W.to_numpy(); m = X.mean(1); uni, opt = referencia(N, r, "uniforme"), referencia(N, r, "optuna"); P[r] = set(peores(N, r))
        de = dict(seccion=SECCION[r], fuente=EXAMENES); k = f"cien.{r}"
        for c, v, que in (("peor", m.min(), "la peor"), ("promedio", m.mean(), "el promedio"), ("mejor", m.max(), "la mejor")):
            N.pon(f"{k}.{c}", v, R.unidad, 1, n=2 if c != "promedio" else 200, **de, nombre=f"Cien mezclas, {R.nombre}: {que}")
        N.media(f"{k}.uniforme", uni, R.unidad, completa=40, **de, nombre=f"Mezcla uniforme a media corrida, {R.nombre}")
        N.media(f"{k}.optuna", opt, R.unidad, completa=40, **de, nombre=f"Mezcla de Optuna a media corrida, {R.nombre}" + (" (es la uniforme)" if r == "walker" else ""))
        if r != "walker":                                                                                                 # en Walker2d Optuna eligió la uniforme
            T = N.csv(EXAMENES).query("robot == @r"); U, O = (dict(zip(t.semilla, t.examen_m)) for t in (T[T.mezcla == "uniforme"], T[T.mezcla == "optuna"])); v, ic, n = razon_pareada(U, O)
            N.pon(f"{k}.uniforme_optuna", v, "×", 2, ic=ic, n=n, **de, nombre=f"Uniforme / la de Optuna a media corrida, {R.nombre}")
        _, entre, dentro = corrige(X)
        N.pon(f"{k}.entre", entre, R.unidad, 1, n=200, **de, nombre=f"Cuánto cambia entre mezclas, {R.nombre} (desvío)")
        N.pon(f"{k}.dentro", dentro, R.unidad, 1, n=200, **de, nombre=f"Cuánto cambia entre semillas de una misma mezcla, {R.nombre} (desvío)")
        for c, ref, cumple, que in (("fracasan", opt, lambda c, l: c < 0.5 * l, "que no llegan a la mitad de la de Optuna"), ("pierden30", uni, lambda c, l: c < 0.7 * l, "que pierden más de 30 % contra la uniforme")):
            cuantas, ic = _cuantas(X, ref, cumple)
            N.pon(f"{k}.{c}", cuantas, f"de\u00a0100", 0, ic=ic, n=100, **de, nombre=f"Mezclas {que}, {R.nombre}, descontado el azar")
        N.pon(f"{k}.mitad", opt.mean() / 2, R.unidad, 1, **de, nombre=f"La mitad de la mezcla de Optuna a media corrida, {R.nombre}: bajo eso una mezcla fracasa")
        N.pon(f"{k}.bajo_mitad", int((m < opt.mean() / 2).sum()), "", 0, n=100, **de, nombre=f"De las cien, cuántas se ven bajo la mitad de la de Optuna con 2 corridas, sin descontar el azar, {R.nombre}")
        N.pon(f"{k}.peores_filtro", np.mean([N.csv(EXAMENES).query("robot == @r and mezcla == @q and semilla <= 806").examen_m.mean() for q in sorted(P[r])]), R.unidad, 1, n=60, **de, nombre=f"Las 10 peores con las 6 semillas que las eligieron, {R.nombre}")
        N.pon(f"{k}.uniforme_sobre", 100 * (uni.mean() / m.mean() - 1), "%", 0, **de)
        lo, hi = banda_del_azar(N, r); o = np.sort(m); N.pon(f"{k}.fuera_banda", int(((o < lo) | (o > hi)).sum()), "de\u00a0100", 0, n=100, **de, nombre=f"De las cien, en orden, cuántas caen fuera de lo que daría el azar, {R.nombre}")
    for a, b in (("idp", "hopper"), ("idp", "walker"), ("hopper", "walker")): N.pon(f"cien.comparten.{a}_{b}", len(P[a] & P[b]), "", 0, n=10, seccion="34.2, 34.4", nombre=f"De las 10 peores, cuántas comparten {EN[a]} y {EN[b]}")
    N.pon("cien.comparten.tres", len(P["idp"] & P["hopper"] & P["walker"]), "", 0, n=10, seccion="34.4", nombre="De las 10 peores, cuántas están en los tres robots")


# --------------------------------------------------------------------------------------------------------- una mezcla que sirva en los tres robots

@numeros
def comun(N):
    """La cuenta de neat-snn/analysis/azar100_comun.py, con los mismos sorteos. Regla en el cuaderno, 22 de diciembre; lectura, 25 de diciembre, 21:22."""
    rng = np.random.default_rng(0); z0 = rng.normal(size=(3, 4000)); de = dict(seccion="34.4", fuente="results/azar100_examenes.csv, docs/notes/autoresearch-aos.md")
    refs = {r: max((referencia(N, r, "uniforme"), referencia(N, r, "optuna")), key=np.mean) for r in LOS3}
    X = np.array([cien_mezclas(N, r).to_numpy() for r in LOS3]); Z = X / np.array([refs[r].mean() for r in LOS3])[:, None, None]
    for r, x in zip(LOS3, X):
        cuantas, ic = _cuantas(x, refs[r], lambda c, l: c >= 0.8 * l)
        N.pon(f"comun.{r}", cuantas, "de\u00a0100", 0, ic=ic, n=100, seccion=SECCION[r], fuente=EXAMENES, nombre=f"Mezclas que sirven en {EN[r]} (llegan al 80 % de la mejor referencia)")
        if r == "hopper": cuantas, ic = _cuantas(x, referencia(N, r, "optuna"), lambda c, l: c >= 0.8 * l); N.pon("comun.hopper.contra_optuna", cuantas, "de\u00a0100", 0, ic=ic, n=100, seccion="34.3", fuente=EXAMENES, nombre="Mezclas que en Hopper llegan al 80 % de la de Optuna, que ahí es la referencia más baja")
        N.pon(f"comun.{r}.piso", 0.8 * refs[r].mean(), ROBOTS[r].unidad, 1, seccion=SECCION[r], fuente=EXAMENES, nombre=f"Desde qué nivel se dice que sirve, {ROBOTS[r].nombre}")

    def tres(z):
        """De cada cien, cuántas llegan de verdad a 0.8 en los tres: normal de tres variables, con la covarianza entre mezclas ya sin el azar de las semillas."""
        m = z.mean(2); l, V = np.linalg.eigh(np.cov(m) - np.diag(z.var(2, ddof=1).mean(1) / z.shape[2]))
        return 100 * ((m.mean(1)[:, None] + V @ (np.sqrt(np.maximum(l, 0))[:, None] * z0)) >= 0.8).all(0).mean()

    def cruzada(z, n=5):
        """Las 5 de mejor «peor robot» según una semilla, medidas con la otra, en los dos sentidos."""
        return np.mean([z[:, np.argsort(-z[:, :, a].min(0))[:n], 1 - a].mean(1) for a in (0, 1)], 0)

    def de_veinte(z, n=20):
        """Se toman 20 de las cien, cada una corre una vez en los tres robots, queda la de mejor «peor robot» y se mide con la otra semilla. Es el promedio de todas
        las formas de tomar 20, en los dos sentidos. Cuenta del 25 de diciembre, hecha después de leer las corridas: dice cuánto cuesta de verdad encontrar una."""
        k = z.shape[1]; p = np.array([comb(k - j, n - 1) / comb(k, n) for j in range(1, k + 1)])                          # probabilidad de que la número j sea la mejor de las 20
        return np.mean([z[:, np.argsort(-z[:, :, a].min(0), kind="stable"), 1 - a] @ p for a in (0, 1)], 0)

    def acierta(z, g, n=20):
        """La misma búsqueda, simulada: se sortean 20 mezclas de la campana de tres(), a cada corrida se le suma el azar que se mide entre semillas, y se anota
        en cuántas de cada cien búsquedas la elegida llega de verdad a 0.8 en los tres. g: 2 × 3 × (20 por búsqueda) normales."""
        m, azar = z.mean(2), z.var(2, ddof=1).mean(1); l, V = np.linalg.eigh(np.cov(m) - np.diag(azar / z.shape[2])); v = m.mean(1)[:, None] + V @ (np.sqrt(np.maximum(l, 0))[:, None] * g[0])
        p = (v + np.sqrt(azar)[:, None] * g[1]).min(0).reshape(-1, n); return 100 * (v[:, p.argmax(1) + n * np.arange(len(p))] >= 0.8).all(0).mean()
    i = rng.integers(0, 100, (3000, 100)); q, w = zip(*((tres(Z[:, k]), cruzada(Z[:, k])) for k in i)); w = np.transpose(w); aqui = dict(seccion="34.4", fuente=EXAMENES)
    N.pon("comun.tres", tres(Z), "de\u00a0100", 0, ic=bordes(q), n=100, **de, nombre="Mezclas que sirven en los tres robots a la vez")
    N.pon("comun.mejores.peor", 100 * cruzada(Z).min(), "%", 0, ic=[100 * b for b in bordes(w.min(0))], n=5, **de, nombre="Las 5 mejores mezclas comunes, en su peor robot, contra la referencia")
    for c, v, b, n, que in (("cualquiera", Z.mean((1, 2)), Z[:, i].mean((2, 3)), 100, "Una mezcla cualquiera de las cien, en promedio"), ("mejores", cruzada(Z), w, 5, "Las 5 mejores mezclas comunes de las cien"),
                            ("veinte", de_veinte(Z), np.transpose([de_veinte(Z[:, k]) for k in i]), 20, "La mejor de 20 mezclas sorteadas, probadas una vez en los tres robots")):
        for r, x, y in zip(LOS3, v, b): N.pon(f"comun.{c}.{r}", 100 * x, "%", 0, ic=[100 * t for t in bordes(y)], n=n, **aqui, nombre=f"{que}, contra la mejor referencia, {ROBOTS[r].nombre}")
    g = np.random.default_rng(20).normal(size=(2, 3, 20 * 20_000))
    N.pon("comun.veinte.acierta", acierta(Z, g), "de\u00a0100", 0, ic=bordes([acierta(Z[:, k], g[:, :, :20 * 2000]) for k in i[:1500]]), n=100, **aqui, nombre="De cada cien búsquedas de 20 mezclas, en cuántas la elegida sirve de verdad en los tres robots")
    T = N.csv(EXAMENES)
    for c, otra, r, que in (("uniforme", "optuna", "idp", "La uniforme"), ("optuna", "uniforme", "hopper", "La de Optuna")):                      # en los demás casos esa mezcla es la referencia
        A, B = (dict(zip(t.semilla, t.examen_m)) for t in (T[(T.robot == r) & (T.mezcla == m)] for m in (c, otra))); v, ic, n = razon_pareada(A, B)
        N.pon(f"comun.{c}.{r}", 100 * v, "%", 0, ic=[100 * t for t in ic], n=n, **aqui, nombre=f"{que}, contra la mejor referencia, {ROBOTS[r].nombre}")
    N.pon("comun.veinte.busqueda", 60, "medias corridas", 0, **aqui, nombre="Lo que cuesta sortear 20 mezclas y probarlas una vez en los tres robots")
    rango = [np.argsort(np.argsort(x)) for x in X.mean(2)]
    for (a, ra), (b, rb) in (((0, "idp"), (1, "hopper")), ((0, "idp"), (2, "walker")), ((1, "hopper"), (2, "walker"))):
        N.pon(f"comun.parecido.{ra}_{rb}", np.corrcoef(rango[a], rango[b])[0, 1], "", 2, n=100, **de, nombre=f"Parecido del orden de las cien entre {EN[ra]} y {EN[rb]} (correlación de rangos)")
    N.pon("comun.mejores.busqueda", 300, "medias corridas", 0, **de, nombre="Lo que cuesta sortear cien mezclas y probarlas una vez en los tres robots")
    N.pon("comun.optuna.busqueda", 3 * N.csv("results/optuna20_hopper.csv")[["v0", "v1", "v2"]].size, "medias corridas", 0, seccion="35", nombre="Lo que cuesta afinar con Optuna una mezcla para cada robot, los tres juntos")


# ----------------------------------------------------------------------------------------------------------- recursos amplios y recursos limitados

RECURSOS = {"amplios": "150 redes × 1000 generaciones", "limitados": "20 redes × 7500 generaciones"}
AZAR = [f"azar{k}" for k in range(1, 6)]                    # cinco mezclas sorteadas en noviembre, otras que las cien (metodología 17)
LUGAR = {"amplios": {"uniforme": "xi", "optuna": "xi", "estandar": "ranokau"}, "limitados": {m: "mullo" for m in ("uniforme", "optuna", "estandar")}}


def corridas_recursos(N, recursos: str, robot: str, mezcla: str, cluster: str = "") -> dict:
    """{semilla: nivel} de una mezcla fija. Con recursos limitados, la mezcla de Optuna de Walker2d es la uniforme."""
    if (recursos, robot, mezcla) == ("limitados", "walker", "optuna"): mezcla = "uniforme"
    T = N.csv("evoviz/tesis/datos/mezcla_recursos.csv"); t = T[(T.recursos == recursos) & (T.robot == robot) & (T.mezcla == mezcla)]; cluster = cluster or LUGAR[recursos].get(mezcla)
    if cluster: t = t[t.cluster == cluster]                                                                              # las sorteadas se repartieron entre dos máquinas, por semillas
    return dict(zip(t.semilla.astype(int), t.examen.astype(float)))


def razon_pareada(A: dict, B: dict, sorteos: int = 50_000):
    """Promedio de A entre promedio de B, sorteando semillas (las mismas en los dos). Es la cuenta de la metodología 14 y 15."""
    k = sorted(set(A) & set(B)); a, b = (np.array([x[s] for s in k]) for x in (A, B)); i = np.random.default_rng(1).integers(0, len(k), (sorteos, len(k)))
    return a.mean() / b.mean(), bordes(a[i].mean(1) / b[i].mean(1)), len(k)


@numeros
def recursos(N):
    nombres = {"uniforme": "Uniforme", "estandar": "Tasas estándar", "optuna": "Mezcla de Optuna"}
    for q, detalle in RECURSOS.items():
        for r in LOS3:
            R = ROBOTS[r]; D = {m: corridas_recursos(N, q, r, m) for m in ("estandar", "uniforme", "optuna")}; de = dict(seccion="12, 15" if q == "limitados" else "12, 17", fuente="evoviz/tesis/datos/mezcla_recursos.csv")
            for m, x in D.items(): N.media(f"amplim.{q}.{r}.{m}", list(x.values()), R.unidad, completa=20, **de, nombre=f"{nombres[m]}, {R.nombre}, {detalle}" + (" (es la uniforme)" if (q, r, m) == ("limitados", "walker", "optuna") else ""))
            for a, b in (("optuna", "uniforme"), ("optuna", "estandar"), ("uniforme", "estandar")):
                if (q, r, a, b) == ("limitados", "walker", "optuna", "uniforme"): continue                          # es la misma mezcla
                if set(D[a]) != set(D[b]): continue                                                                 # otras semillas y otra máquina: no se parean
                v, ic, n = razon_pareada(D[a], D[b]); N.pon(f"amplim.{q}.{r}.{a}_{b}", v, "×", 2, ic=ic, n=n, **de, nombre=f"{nombres[a]} / {nombres[b].lower()}, {R.nombre}, {detalle}")
            v = [N[f"amplim.{q}.{r}.{m}"].valor for m in D]; N.pon(f"amplim.{q}.{r}.abanico", max(v) - min(v), R.unidad, 1, **de, nombre=f"De la peor a la mejor de las tres mezclas, {R.nombre}, {detalle}")
            A, B = (corridas_recursos(N, q, r, m, "ranokau") for m in ("uniforme", "estandar"))                      # la misma comparación en una tercera máquina
            for m, x in (("uniforme", A), ("estandar", B)): N.media(f"amplim.{q}.{r}.{m}.ranokau", list(x.values()), R.unidad, **de, nombre=f"{nombres[m]}, {R.nombre}, {detalle}, en otra máquina y con otras semillas")
            S = [N.media(f"amplim.{q}.{r}.{m}", list(corridas_recursos(N, q, r, m).values()), R.unidad, completa=10, seccion="17", fuente=de["fuente"], nombre=f"Mezcla sorteada {m[-1]}, {R.nombre}, {detalle}").valor for m in AZAR]
            for c, x in (("peor", min(S)), ("mejor", max(S))): N.pon(f"amplim.{q}.{r}.azar.{c}", x, R.unidad, 1, n=10, seccion="17", fuente=de["fuente"], nombre=f"La {c} de cinco mezclas sorteadas, {R.nombre}, {detalle}")
    for r in LOS3:
        for m in ("uniforme", "estandar", "optuna"): N.pon(f"amplim.pierde.{r}.{m}", N[f"amplim.amplios.{r}.{m}"].valor - N[f"amplim.limitados.{r}.{m}"].valor, ROBOTS[r].unidad, 1, seccion="12, 15")
    HH = N.csv("results/horizonte.csv"); H = HH[HH.brazo == "estandar"]; dl = dict(seccion="43.0", fuente="results/horizonte.csv")       # 150 redes y además 7500 generaciones: sólo hay en el péndulo, con las tasas estándar
    nivel = lambda g, b="estandar": {s: [t.assign(d=(t.generacion - g).abs()).sort_values(["d", "generacion"]).sonda.head(3).mean()] for s, t in HH[HH.brazo == b].groupby("semilla")}          # noqa: E731 (las tres sondas más cercanas, como en neat-snn/analysis/horizonte.py)
    junta = lambda x: [v for w in x.values() for v in w]                                                                  # noqa: E731
    for c, g in (("corta", 1000), ("larga", 7500)):
        N.media(f"amplim.150x7500.{c}", junta(nivel(g)), "s", completa=10, **dl, nombre=f"Tasas estándar con 150 redes, doble péndulo, generación {num(g)}")
        N.media(f"amplim.150x7500.cuidada.{c}", junta(nivel(g, "est_mantiene")), "s", completa=10, **dl, nombre=f"Lo mismo, si un programa aparte mantiene el tamaño de la red, generación {num(g)}")
        v, *ic = razon(nivel(g, "est_mantiene"), nivel(g)); N.pon(f"amplim.150x7500.cuidada_estandar.{c}", v, "×", 2, ic=ic, n=10, **dl, nombre=f"Con el tamaño mantenido / tasas estándar solas, 150 redes, generación {num(g)}")
    N.pon("amplim.150x7500.neuronas", H[H.generacion == 7500].neuronas.mean(), "veces", 0, n=H.semilla.nunique(), **dl, nombre="Tasas estándar con 150 redes y 7500 generaciones: neuronas al final, en veces las iniciales")
    for r, m in (("idp", "mala7"), ("hopper", "mala6")): N.media(f"amplim.mala.{r}", list(corridas_recursos(N, "amplios", r, m).values()), ROBOTS[r].unidad, completa=10, seccion="13", fuente="evoviz/tesis/datos/mezcla_recursos.csv", nombre=f"Una mezcla elegida por mala, {ROBOTS[r].nombre}, {RECURSOS['amplios']}")


# ----------------------------------------------------------------------------------------------------- qué tienen en común las 10 peores mezclas

DE_MAS = 10                                                 # de cada 100 hijos: desde cuántas neuronas agregadas de más se dice que la mezcla «agrega neuronas de más»


def efecto(N, robot: str) -> dict:
    """La recta de neat-snn/analysis/fig_que_empuja.py: cuánto cambia el nivel si un operador recibe 10 de cada 100 hijos más y los otros bajan parejo. La tabla que
    escribe ese programa trae dos decimales, y pasada a uno el doble péndulo daba −4.5 en vez de −4.6; aquí se calcula entero."""
    M = reparto(N); k = sorted(M); X = np.array([[M[m][o] / 100 for o in ORDEN_DATOS] for m in k]); y = cien_mezclas(N, robot).mean(axis=1).reindex(k).to_numpy()
    Z = X - X.mean(0); q = np.linalg.solve(Z.T @ Z + 0.05 * np.eye(len(ORDEN_DATOS)), Z.T @ (y - y.mean())); return dict(zip(ORDEN_DATOS, 0.1 * (q - (q.sum() - q) / 10)))


@numeros
def diez(N):
    T = N.csv("results/diez_peores.csv").set_index(["robot", "operador"]); M = reparto(N); de = dict(seccion="34.1, 34.2, 34.4", fuente="results/diez_peores.csv, data/rates/azar100.txt")
    for r in LOS3:
        P = peores(N, r)
        for o in ORDEN_DATOS:
            a, b = np.mean([M[m][o] for m in P]), np.mean([M[m][o] for m in M if m not in P]); fuera = bool(T.fuera_del_azar[r, o])
            N.pon(f"diezp.{r}.{o}", a, "", 1, n=10, **de, nombre=f"Las 10 peores en {EN[r]}: de cada 100 hijos, para {OPERADORES[o][0]}" if fuera else "")
            N.pon(f"diezp.{r}.{o}.otras", b, "", 1, n=90, **de, nombre=f"Las otras 90 en {EN[r]}: de cada 100 hijos, para {OPERADORES[o][0]}" if fuera else "")
            N.pon(f"diezp.{r}.{o}.mediana", np.median([M[m][o] for m in P]), "", 1, n=10, **de); N.pon(f"diezp.{r}.{o}.fuera", float(fuera), "", 0, **de)
        borra = {m for m in M if M[m]["del_conn"] > 2 * 100 / 11}; llena = {m for m in M if M[m]["add_node"] - M[m]["del_node"] >= DE_MAS}; P = set(P); otras = set(M) - P
        N.pon(f"diezp.{r}.borran", len(borra & P), "", 0, n=10, **de, nombre=f"De las 10 peores en {EN[r]}, cuántas borran conexiones más del doble que la uniforme")
        N.pon(f"diezp.{r}.agregan", len(llena & P), "", 0, n=10, **de, nombre=f"De las 10 peores en {EN[r]}, cuántas agregan al menos {DE_MAS} neuronas más de las que borran por cada 100 hijos")
        N.pon(f"diezp.{r}.una_u_otra", len((borra | llena) & P), "", 0, n=10, **de, nombre=f"De las 10 peores en {EN[r]}, cuántas hacen al menos una de las dos cosas")
        for c, x in (("las_dos", borra & llena & P), ("ninguna", P - borra - llena)): N.pon(f"diezp.{r}.{c}", len(x), "", 0, n=10, **de)
        for c, x, que in (("borran", borra, "borran conexiones más del doble que la uniforme"), ("agregan", llena, f"agregan al menos {DE_MAS} neuronas más de las que borran por cada 100 hijos"), ("una_u_otra", borra | llena, "hacen al menos una de las dos cosas")):
            N.pon(f"diezp.{r}.otras_{c}", len(x & otras), "", 0, n=90, **de, nombre=f"De las otras 90 en {EN[r]}, cuántas {que}")
        W = cien_mezclas(N, r).mean(axis=1); si = W.index.isin(borra); dn = dict(seccion="34.4", fuente="data/rates/azar100.txt, results/azar100_examenes.csv")
        for c, x, que in (("doble", W[si], "borran conexiones más del doble que la uniforme"), ("resto", W[~si], "no")): N.media(f"diezp.{r}.{c}", x.to_numpy(), ROBOTS[r].unidad, **dn, nombre=f"Nivel de las {len(x)} mezclas de las cien que {que}, {ROBOTS[r].nombre}" if c == "doble" else f"Nivel de las otras {len(x)}, {ROBOTS[r].nombre}")
    for c, x in (("doble", si.sum()), ("resto", (~si).sum())): N.pon(f"diezp.{c}.mezclas", int(x), "", 0, n=100, **de)              # es la mezcla, así que son las mismas en los tres robots
    Q = N.csv("results/que_empuja.csv"); E = {r: efecto(N, r) for r in LOS3}
    for q in Q.itertuples(): N.pon(f"diezp.efecto.{q.robot}.{q.operador}", E[q.robot][q.operador], ROBOTS[q.robot].unidad, 1, ic=(q.bajo, q.alto), n=200, seccion="34.4", fuente="results/que_empuja.csv", nombre=f"10 de cada 100 hijos más para {OPERADORES[q.operador][0]}: cuánto cambia el nivel, {ROBOTS[q.robot].nombre}")
    N.pon("diezp.distintas", len({m for r in LOS3 for m in peores(N, r)}), "mezclas distintas", 0, **de, nombre="Las 10 peores de cada robot, juntas: cuántas mezclas distintas son")
    N.pon("diezp.uniforme", 100 / 11, "", 1, **de, nombre="Lo que la uniforme le da a cada operador, de cada 100 hijos")


# ------------------------------------------------------------------------------------------------------------- nivel según cómo quedó la red

# La recta que predice el nivel con tres números de la forma: cuánto crecieron las neuronas, cuánto crecieron y cuánto se perdieron las conexiones (en
# duplicaciones, promedio de la corrida). Se ajustó con 30 mezclas viejas y quedó fija antes de leer las cien (neat-snn/analysis/azar100_tamano.py).
RECTA = {"idp": (0.86, -0.498, 0.289, -0.250), "hopper": (0.94, -0.104, -0.133, -0.080), "walker": (0.79, -0.060, -0.233, -0.076)}


def explica(nivel, dice, azar):
    """Qué parte de lo que separa a las mezclas no es azar de las semillas, y qué parte de eso explica la recta. Todo por el último eje."""
    def centra(x): return x - x.mean(-1, keepdims=True)
    y, d = centra(nivel), centra(dice); parte = 1 - azar.mean(-1) / nivel.var(-1, ddof=1); cor = (y * d).sum(-1) / np.sqrt((y * y).sum(-1) * (d * d).sum(-1))
    return parte, np.minimum(cor ** 2 / np.maximum(parte, 0.05), 1)


@numeros
def forma_red(N):
    for r in LOS3:
        R = ROBOTS[r]; X = forma(N, r); e, fuera = X.nivel.to_numpy(), (X.clase != "conserva").to_numpy(); P = peores(N, r); de = dict(seccion=SECCION[r], fuente="results/azar100_tamano.csv, results/azar100_examenes.csv")
        for c, nombre in CLASES.items():
            v = X.nivel[X.clase == c].to_numpy(); N.pon(f"formared.{r}.{c}.mezclas", len(v), "de\u00a0100", 0, n=100, **de, nombre=f"{nombre}, {R.nombre}: cuántas mezclas")
            if len(v) >= 5: N.media(f"formared.{r}.{c}", v, R.unidad, **de, nombre=f"{nombre}, {R.nombre} ({len(v)} mezclas)")
        i = np.random.default_rng(1).integers(0, 100, (SORTEOS, 100)); f, x = fuera[i], e[i]; q = (np.where(~f, x, 0).sum(1) / (~f).sum(1)) / (np.where(f, x, 0).sum(1) / f.sum(1))
        N.pon(f"formared.{r}.fuera", e[fuera].mean(), R.unidad, 1, n=int(fuera.sum()), **de, nombre=f"Mezclas que deforman la red, {R.nombre}")
        N.pon(f"formared.{r}.cuantas", int(fuera.sum()), "de\u00a0100", 0, n=100, **de, nombre=f"Mezclas que deforman la red, {R.nombre}: cuántas")
        N.pon(f"formared.{r}.razon", e[~fuera].mean() / e[fuera].mean(), "×", 2, ic=bordes(q), n=100, **de, nombre=f"Las que conservan su tamaño / las que deforman la red, {R.nombre}")
        N.pon(f"formared.{r}.salvadas", int((e[fuera] >= e[~fuera].mean()).sum()), f"de\u00a0{int(fuera.sum())}", 0, n=int(fuera.sum()), **de, nombre=f"De las que deforman la red, cuántas llegan al promedio de las que la conservan, {R.nombre}")
        N.pon(f"formared.{r}.peores", int((X.clase[P] != "conserva").sum()), "de\u00a010", 0, n=10, **de, nombre=f"De las 10 peores en {EN[r]}, cuántas deforman la red")
        for c, que in (("pelada", "perdieron conexiones"), ("crecida", "ganaron neuronas")): N.pon(f"formared.{r}.peores.{c}", int((X.clase[P] == c).sum()), "de\u00a010", 0, n=10, **de, nombre=f"De las 10 peores en {EN[r]}, cuántas {que}")
        Y = X.loc[P][X.clase[P] == "crecida"]; n0, c0 = N[f"robot.{r}.neuronas"].valor, N[f"robot.{r}.conexiones"].valor                          # ¿neuronas de más y a la vez pocas conexiones?
        N.pon(f"formared.{r}.por_neurona", c0 / n0, "conexiones por neurona", 1, **de, nombre=f"Conexiones por neurona en la red inicial, {R.nombre}")
        N.pon(f"formared.{r}.peores.por_neurona", float((Y.conexiones * c0 / (Y.neuronas * n0)).median()), "conexiones por neurona", 1, n=len(Y), **de, nombre=f"Conexiones por neurona en las que ganaron neuronas, de las 10 peores, {R.nombre} (mediana)")
        T = N.csv(TAMANO); T = T[(T.robot == r) & T.semilla.isin(DOS) & T.mezcla.str.fullmatch(r"m\d{3}")]; k = RECTA[r]
        dice = (k[0] + k[1] * T.crece + k[2] * T.mas + k[3] * T.menos).groupby(T.mezcla).mean().reindex(X.index).to_numpy(); C = cien_mezclas(N, r).reindex(X.index).to_numpy()
        azar = C.var(1, ddof=1) / 2; i = np.random.default_rng(0).integers(0, 100, (SORTEOS, 100)); parte, ex = explica(e, dice, azar); _, q = explica(e[i], dice[i], azar[i])
        N.pon(f"formared.{r}.no_azar", 100 * parte, "%", 0, n=100, **de, nombre=f"De lo que separa a las cien mezclas, cuánto no es azar, {R.nombre}")
        N.pon(f"formared.{r}.explica", 100 * ex, "%", 0, ic=bordes(100 * q), n=100, **de, nombre=f"De lo que no es azar, cuánto explica la forma de la red, {R.nombre}")


# --------------------------------------------------------------------------------------------------------- la cuenta del tamaño de la red

REDES_CHICAS = 30                                            # desde cuántas conexiones iniciales vale la cuenta


@numeros
def cuenta(N):
    T = N.csv("results/ley_tamano.csv"); g = T[T.conexiones_iniciales >= REDES_CHICAS]; c = T[T.conexiones_iniciales < REDES_CHICAS]; de = dict(seccion="40", fuente="results/ley_tamano.csv")
    x = g.medido_entre_ley.to_numpy()
    N.pon("cuentat.corridas", g.corridas.sum(), "corridas", 0, **de, nombre="Corridas con que se comprobó la cuenta (redes de 30 conexiones iniciales o más)")
    N.pon("cuentat.grupos", len(g), "", 0, **de, nombre="Grupos de corridas iguales salvo la semilla"); N.pon("cuentat.tareas", g.tarea.nunique(), "", 0, **de, nombre="Tareas distintas")
    N.pon("cuentat.mediana", np.median(x), "", 2, n=len(x), **de, nombre="Lo medido entre lo que dice la cuenta, mediana")
    N.pon("cuentat.bajo", np.percentile(x, 10), "", 2, n=len(x), **de, nombre="Lo medido en veces la cuenta: 10 de cada 100 grupos están más abajo"); N.pon("cuentat.alto", np.percentile(x, 90), "", 2, n=len(x), **de, nombre="Lo medido en veces la cuenta: 10 de cada 100 grupos están más arriba")
    N.pon("cuentat.correlacion", np.corrcoef(np.log(g.ley), np.log(g.neuronas_ocultas))[0, 1], "", 2, n=len(x), **de, nombre="Correlación entre la cuenta y lo medido (en logaritmos)")
    N.pon("cuentat.chicas.grupos", len(c), "", 0, **de, nombre="Grupos con redes de menos de 30 conexiones iniciales"); N.pon("cuentat.chicas.corridas", c.corridas.sum(), "corridas", 0, **de)
    nuevos = c[c.episodios.str.startswith("nuevos")].medido_entre_ley; N.pon("cuentat.chicas.mediana", nuevos.median(), "", 2, n=len(nuevos), **de, nombre="Redes chicas, con episodios nuevos: lo medido entre lo que dice la cuenta, mediana")
    U = N.csv("evoviz/tesis/datos/mezcla_tamano.csv")
    for m, dice in (("uniforme", 0), ("estandar", 300)):
        for r in ROBOTS:
            u = U[(U.robot == r) & (U.mezcla == m)].neuronas_ocultas
            N.pon(f"cuentat.{m}.{r}", u.mean(), "neuronas", 0, n=len(u), seccion="14", fuente="evoviz/tesis/datos/mezcla_tamano.csv",
                  nombre=f"Neuronas ocultas que dejan 7500 generaciones con {'la uniforme' if m == 'uniforme' else 'las tasas estándar'}, {ROBOTS[r].nombre} (la cuenta dice {dice})")
    S = N.csv("results/ley_tamano_sin_tarea.csv"); S["r"] = S.neuronas_ocultas / S.ley; ds = dict(fuente="results/ley_tamano_sin_tarea.csv", seccion="40")
    for clave, t, que in (("grandes", S[(S.especies == "las de siempre") & (S.programa == "nuestro NEAT") & (S.conexiones_iniciales >= 100)], "sin tarea, redes de 100 conexiones iniciales o más"),
                          ("chicas", S[(S.especies == "las de siempre") & (S.programa == "nuestro NEAT") & (S.conexiones_iniciales <= 16)], "sin tarea, redes de 16 conexiones o menos"),
                          ("una", S[S.especies == "una sola"], "sin tarea y con una sola especie"), ("otro", S[S.programa == "neat-python"], "sin tarea, con neat-python")):
        N.pon(f"cuentat.sin_tarea.{clave}", t.r.median(), "", 2, n=len(t), **ds, nombre=f"Lo medido entre lo que dice la cuenta, {que}, mediana")
    M = reparto(N)                                                                                                       # las cien mezclas, que se leyeron después de encontrar la cuenta: ¿dice si la red terminará con más de 1.5 veces sus neuronas?
    for r in LOS3:
        X = forma(N, r); parte = U[U.robot == r].neuronas_iniciales.iloc[0]; dice = np.array([3750 * (M[m]["add_node"] - M[m]["del_node"]) / 100 > parte / 2 for m in X.index]); fue = (X.neuronas > 1.5).to_numpy()
        N.pon(f"cuentat.cien.{r}", int((dice == fue).sum()), "", 0, n=100, seccion="34.1, 40", fuente="data/rates/azar100.txt, results/azar100_tamano.csv", nombre=f"De las cien mezclas, en cuántas la cuenta dice bien si la red terminará con más de 1.5 veces sus neuronas, {ROBOTS[r].nombre}")
        N.pon(f"cuentat.cien.{r}.calla", int((fue & ~dice).sum()), "", 0, n=100, seccion="34.1, 40", fuente="data/rates/azar100.txt, results/azar100_tamano.csv", nombre=f"De ésas en que falla, cuántas crecen sin que la cuenta lo diga, {ROBOTS[r].nombre}")
    mas, menos = 0.05, 0.01                                                                                          # las tasas estándar: agregar y borrar neurona
    N.pon("cuentat.estandar.mas", mas, "", 2, seccion="14", fuente="data/rates/idp_optuna.txt"); N.pon("cuentat.estandar.menos", menos, "", 2, seccion="14", fuente="data/rates/idp_optuna.txt")
    N.pon("cuentat.estandar.corta", (mas - menos) * 30, "", 1, seccion="14", fuente="la cuenta, con las tasas estándar"); N.pon("cuentat.estandar.larga", (mas - menos) * 7500, "", 0, seccion="14", fuente="la cuenta, con las tasas estándar", nombre="Lo que dice la cuenta para NEAT con las tasas estándar en 7500 generaciones")
    N.pon("cuentat.estandar.cada", 1 / (mas - menos), "generaciones", 0, seccion="14", fuente="la cuenta, con las tasas estándar", nombre="Cada cuántas generaciones gana una neurona la red con las tasas estándar, según la cuenta")
    dt = dict(seccion="38.1", fuente="docs/metodologia-aos.md, sección 38.1 (las corridas están en mullo)")          # copiado de la metodología: en el computador sólo está la lectura, no las corridas
    N.pon("cuentat.empates.nivel", 14.9, "s", 1, n=20, **dt, nombre="La uniforme con la regla de empates del NEAT original, doble péndulo")
    N.pon("cuentat.empates.razon", 1.05, "×", 2, ic=(0.69, 1.66), n=20, **dt, nombre="La uniforme con la regla de empates original / con la nuestra, doble péndulo")
    N.pon("cuentat.empates.neuronas", 25, "neuronas", 0, n=20, **dt, nombre="La uniforme con la regla de empates original: neuronas al final, contando entradas y motores (mediana)")
    N.pon("cuentat.empates.nuestra", 406, "neuronas", 0, n=20, **dt, nombre="La uniforme con nuestra regla de empates: neuronas al final, contando entradas y motores (mediana)")


# Lo que dice docs/metodologia-aos.md: «python3 banco.py --comprobar» avisa si el banco da otra cosa
for clave, sec, v, *ic in (
        ("cien.idp.peor", "34.4", 2.0), ("cien.idp.promedio", "34.4", 18.4), ("cien.idp.mejor", "34.4", 39.3), ("cien.idp.uniforme", "34.3", 15.4), ("cien.idp.optuna", "34.3", 36.4),
        ("cien.hopper.peor", "34.4", 3.9), ("cien.hopper.promedio", "34.4", 11.8), ("cien.hopper.mejor", "34.4", 15.7), ("cien.hopper.uniforme", "34.3", 12.6, 11.3, 13.7), ("cien.hopper.optuna", "34.3", 11.5, 10.3, 12.5), ("cien.hopper.uniforme_optuna", "34.3", 1.10, 0.95, 1.27),
        ("cien.walker.peor", "34.4", 3.2), ("cien.walker.promedio", "34.4", 8.7), ("cien.walker.mejor", "34.4", 15.7), ("cien.walker.uniforme", "34.4", 10.8),
        ("cien.idp.entre", "34.4", 10.1), ("cien.idp.dentro", "34.4", 9.4), ("cien.hopper.entre", "34.4", 1.6), ("cien.hopper.dentro", "34.4", 2.8), ("cien.walker.entre", "34.4", 0.9), ("cien.walker.dentro", "34.4", 3.5),
        ("cien.idp.fracasan", "34.4", 51), ("cien.hopper.fracasan", "34.4", 0), ("cien.walker.fracasan", "34.4", 0),
        ("cien.idp.pierden30", "34.4", 35, 20, 46), ("cien.hopper.pierden30", "34.4", 7, 0, 16), ("cien.walker.pierden30", "34.4", 14, 0, 39),
        ("cien.hopper.peores_filtro", "34.2", 6.3), ("cien.walker.peores_filtro", "34.4", 5.8), ("cien.comparten.idp_hopper", "34.2", 6), ("cien.comparten.hopper_walker", "34.4", 5), ("cien.comparten.idp_walker", "34.4", 3), ("cien.comparten.tres", "34.4", 3),
        ("comun.idp", "34.3", 20, 8, 33), ("comun.hopper", "34.3", 86, 70, 100), ("comun.hopper.contra_optuna", "34.3", 91, 81, 100), ("comun.walker", "34.4", 51, 0, 100), ("comun.tres", "cuaderno", 12, 6, 18), ("comun.mejores.peor", "cuaderno", 80, 58, 94),
        ("comun.parecido.idp_hopper", "34.2", 0.41), ("comun.parecido.idp_walker", "34.4", 0.23), ("comun.parecido.hopper_walker", "34.4", 0.38),
        ("amplim.limitados.idp.optuna_uniforme", "15", 2.71, 1.99, 4.06), ("amplim.limitados.hopper.optuna_uniforme", "15", 1.02, 0.86, 1.21),
        ("amplim.150x7500.corta", "43.0", 34.8), ("amplim.150x7500.larga", "43.0", 33.1), ("amplim.150x7500.neuronas", "43.0", 19.4), ("amplim.150x7500.cuidada.corta", "43.0", 34.8), ("amplim.150x7500.cuidada.larga", "43.0", 39.8), ("amplim.150x7500.cuidada_estandar.larga", "43.0", 1.22, 1.09, 1.36), ("amplim.mala.idp", "cuaderno", 12.4), ("amplim.mala.hopper", "cuaderno", 9.9),
        ("formared.idp.conserva", "34.1", 30.6), ("formared.idp.fuera", "34.1", 12.9), ("formared.hopper.conserva", "34.1", 13.2), ("formared.hopper.fuera", "34.1", 10.9), ("formared.walker.conserva", "34.4", 9.6), ("formared.walker.fuera", "34.4", 8.0),
        ("formared.idp.cuantas", "34.1", 69), ("formared.hopper.cuantas", "34.1", 63), ("formared.walker.cuantas", "34.4", 58),
        ("formared.idp.razon", "34.1", 2.37, 1.98, 2.89), ("formared.hopper.razon", "34.1", 1.21, 1.13, 1.30), ("formared.walker.razon", "34.4", 1.19, 1.06, 1.34),
        ("formared.idp.explica", "34.1", 100, 86, 100), ("formared.hopper.explica", "34.1", 50, 23, 100), ("formared.walker.explica", "34.4", 100, 45, 100), ("formared.hopper.no_azar", "34.1", 39), ("formared.walker.no_azar", "34.4", 12),
        ("cuentat.mediana", "cuaderno", 0.99), ("cuentat.bajo", "cuaderno", 0.80), ("cuentat.alto", "cuaderno", 1.35), ("cuentat.corridas", "cuaderno", 2132), ("cuentat.tareas", "cuaderno", 14), ("cuentat.cien.idp", "cuaderno", 90)):
    control(sec, clave, v, *ic)
