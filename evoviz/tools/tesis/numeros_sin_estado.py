"""Capítulo 5, AOS sin estado. <c> es amp (150 redes × 1000 generaciones) o lim (20 × 7500); los resúmenes de evoviz/tesis/datos/ los hace extrae_sin_estado.py.

    b37.<c>.<robot>.<uniforme|estandar|optuna|ap|mw>   nivel en la búsqueda de 37 variantes      .sobre, .bajo   cuántas quedan enteras sobre o bajo la uniforme      .margen   lo que alcanza a ver
    b37.<c>.puesto_ap                                  en qué lugar de las 37 queda AP      b37.<c>.<robot>.sobre_razon, .bajo_razon, b37.lim.idp.sobre_log   el mismo conteo con otras dos cuentas      b37.ucb.*   lo que pasó con UCB
    ancla.<c>.<robot>.<ap|mw>.difieren                 de cada 100 hijos, cuántos pedirían otro operador según de qué mezcla al azar se partió      ancla.<c>.<fija|ap|mw>.peor   su peor casilla, % de Optuna      ancla.<c>.ap_mw.peor   la de AP menos la de MW
    casos.<c>.<robot>.<partida>.<fija|ap|mw>           la tabla de casos (uniforme, optuna, azar1 a azar5, cinco)      .mas   AP menos la fija
    casos.<c>.<robot>.<suben|bajan>                    en cuántas partidas AP queda entero sobre la fija, o bajo ella      .<fija|ap>_desde, _hasta   de la peor partida a la mejor      .margen   lo que alcanza a ver
    ap10.<robot>.*                                     las 10 peores mezclas: AP menos la mala, menos la uniforme; cuántas mejoran      .ap_desde, .ap_hasta   de la que peor termina a la que mejor
    apfin.<robot>.<operador>                           lo que AP pide en el último tercio desde las cinco mezclas al azar      .desde, .hasta      apfin.amp.<robot>.*   borrar neurona, con recursos amplios
    aprecibe.<robot>.<operador>                        de cada 100 hijos que sí reciben un operador con AP, cuántos reciben ése (partiendo de la uniforme, corrida entera)
    appremio.<robot>.<operador>.<pide|sube|premio|rompe>      appremio.<robot>.orienta, .avance   correlación de cada señal con el nivel de las cien mezclas
    appremio.<robot>.<operador>.puesto                 su lugar entre los once según el premio promedio      appremio.<robot>.sin_antepasados.<operador>   lo que pide la misma versión de AP sin premiar a los antepasados
    appremio.<robot>.<peor|igual|lugar_igual>          qué le pasa a un hijo cualquiera, y el lugar que le toca a uno que salió igual a su padre      appremio.del_node.tope   lo más que le da a borrar neurona una de las cien mezclas
    apcoin.<sinborrar|rala>.<ap|uniforme>.<neuronas|conexiones>, .ap_uniforme      el doble péndulo sin operadores que borren y con la red inicial casi vacía, a media corrida
    apsenal.<robot>.<azar|separa|corridas|generaciones>      cuánto cuesta distinguir al mejor operador del peor
    apmejora.<cambio>.<robot>                          cuánto rinde con un cambio, en % de lo que rinde sin él
"""
from itertools import combinations

import numpy as np

from banco import bordes, control, numeros, promedio, razon, remuestrea, resta
from estilo import LOS3, METODOS, OPERADORES, ORDEN_DATOS, ROBOTS, nombre_op

DATOS_ = "evoviz/tesis/datos/"
CORTO = {"amplios": "amp", "limitados": "lim"}
DICE = {"amp": "recursos amplios", "lim": "recursos limitados"}
AZAR = [f"azar{k}" for k in range(1, 6)]
PARTIDA = {"uniforme": "la uniforme", "optuna": "la de Optuna", **{f"azar{k}": f"la mezcla al azar {k}" for k in range(1, 6)}, "cinco": "las cinco mezclas al azar"}
AP, MW = "ap_ranklin_b08", "mw_ranklin_e2"                            # la versión de la tesis y la que se usó hasta noviembre
HASTA = "29 de diciembre"


def por_semilla(t) -> dict: return {int(s): [float(x)] for s, x in zip(t.semilla, t.nivel)}
def valores(d: dict) -> list: return [x for v in d.values() for x in v]


# --------------------------------------------------------------------------------------------------------- la búsqueda de 37 variantes

def variantes(N, recursos: str, robot: str) -> dict:
    """{variante: {semilla: [nivel]}}, con las mezclas fijas de la misma tanda (ref_…)."""
    B = N.csv(DATOS_ + "ap_busqueda37.csv"); t = B[(B.recursos == recursos) & (B.robot == robot)]
    return {v: por_semilla(q) for v, q in t.groupby("variante")}


@numeros
def busqueda(N):
    N.pon("b37.variantes", 37, "", 0, seccion="11, 14"); N.pon("b37.metodos", 9, "", 0, seccion="11, 14")
    P = {}
    for rec, c in CORTO.items():
        de = dict(seccion="11" if c == "amp" else "14")
        for r in LOS3:
            R = ROBOTS[r]; g = variantes(N, rec, r); U = g["ref_uniforme"]; V = [v for v in g if not v.startswith("ref_")]
            for clave, v in (("uniforme", "ref_uniforme"), ("estandar", "ref_defecto"), ("optuna", "ref_optuna20"), ("ap", AP), ("mw", MW)):
                if v in g: N.media(f"b37.{c}.{r}.{clave}", valores(g[v]), R.unidad, **de, nombre=f"{dict(ap='AOS sin estado (AP)', mw='AOS sin estado (MW)').get(clave) or METODOS[clave].nombre}, {R.nombre}, {DICE[c]}")
            D = {v: resta(g[v], U) for v in V}
            N.cuenta(f"b37.{c}.{r}.sobre", sum(d[1] > 0 for d in D.values()), len(V), **de, nombre=f"Variantes sobre la uniforme, {R.nombre}, {DICE[c]}")
            N.cuenta(f"b37.{c}.{r}.bajo", sum(d[2] < 0 for d in D.values()), len(V), **de, nombre=f"Variantes bajo la uniforme, {R.nombre}, {DICE[c]}")
            N.pon(f"b37.{c}.{r}.margen", np.median([(d[2] - d[1]) / 2 for d in D.values()]), R.unidad, 1, **de, nombre=f"Hacia cada lado, lo que mide el intervalo de la diferencia con la uniforme (mediana de las 37), {R.nombre}, {DICE[c]}")
            N.resta(f"b37.{c}.{r}.ap_uniforme", g[AP], U, R.unidad, **de, nombre=f"AP menos la uniforme, {R.nombre}, {DICE[c]}, semilla por semilla")
            P[c, r] = {v: np.array([[a[0], U[s][0]] for s, a in sorted(g[v].items())]) for v in V}
        # el puntaje de la sección 11: nivel de la variante / nivel de la uniforme, promedio de los tres robots; el intervalo sortea semillas dentro de cada robot
        q = lambda v: np.mean([P[c, r][v][:, 0].mean() / P[c, r][v][:, 1].mean() for r in LOS3])               # noqa: E731
        rng = np.random.default_rng(1); mejor = max(P[c, "idp"], key=q); S = []
        for r in LOS3: x = P[c, r][mejor][rng.integers(0, 10, (20_000, 10))].mean(1); S.append(x[:, 0] / x[:, 1])
        N.pon(f"b37.{c}.mejor", 100 * (q(mejor) - 1), "%", 0, ic=[100 * (b - 1) for b in bordes(np.mean(S, 0))], **de, nombre=f"La mejor de las 37 sobre la uniforme, promedio de los tres robots, {DICE[c]}")
        N.pon(f"b37.{c}.puntaje_ap", q(AP), "×", 3, **de); N.pon(f"b37.{c}.puesto_ap", 1 + sum(q(v) > q(AP) for v in P[c, "idp"]), "", 0, **de, nombre=f"Lugar de AP entre las 37 variantes, promedio de los tres robots, {DICE[c]}")
    # el mismo conteo con otras dos cuentas: la razón de promedios sorteando semillas y, sólo en el doble péndulo, el logaritmo de la razón semilla por semilla (en Walker2d dos corridas de UCB quedan bajo cero)
    I = np.random.default_rng(1).integers(0, 10, (20_000, 10))
    for (c, r), v in P.items():
        q = [bordes(z[I, 0].mean(1) / z[I, 1].mean(1)) for z in v.values()]
        for clave, n in (("sobre_razon", sum(a > 1 for a, _ in q)), ("bajo_razon", sum(b < 1 for _, b in q))): N.cuenta(f"b37.{c}.{r}.{clave}", n, 37, seccion="11" if c == "amp" else "14")
    N.cuenta("b37.lim.idp.sobre_log", sum(razon({k: [a] for k, a in enumerate(z[:, 0])}, {k: [b] for k, b in enumerate(z[:, 1])})[1] > 1 for z in P["lim", "idp"].values()), 37, seccion="14")
    ucb = [v for v in P["lim", "idp"] if v.startswith("ucb_")]; S = N.csv(DATOS_ + "ap_sin_cambio.csv"); S = S[S.variante.isin(ucb)].sin_cambio
    for r in LOS3: N.pon(f"b37.ucb.{r}", np.mean([P["lim", r][v][:, 0].mean() for v in ucb]), ROBOTS[r].unidad, 1, n=40, seccion="14", nombre=f"Las cuatro variantes de UCB, {ROBOTS[r].nombre}, recursos limitados")
    N.pon("b37.ucb.variantes", len(ucb), "", 0, seccion="14"); N.pon("b37.ucb.sin_desde", S.min(), "", 0, seccion="14"); N.pon("b37.ucb.sin_hasta", S.max(), "", 0, seccion="14", nombre="UCB: de cada 100 hijos, cuántos nacen sin ningún cambio, a lo más")


# ------------------------------------------------------------------------------------------------------ a qué mezcla llega cada uno, y qué rinde

def casos(N, recursos: str, robot: str, partida: str, metodo: str) -> dict:
    """{semilla: [nivel]} de una casilla; {} si no se corrió."""
    C = N.csv(DATOS_ + "ap_casos.csv"); return por_semilla(C[(C.recursos == recursos) & (C.robot == robot) & (C.partida == partida) & (C.metodo == metodo)])


def optuna_de(recursos: str, robot: str) -> str: return "uniforme" if (recursos, robot) == ("limitados", "walker") else "optuna"       # con 20 redes, en Walker2d el mejor trial fue la uniforme


def parte_de_optuna(N, recursos: str, robot: str, metodo: str) -> list:
    """Lo que rinde desde cada una de las cinco mezclas al azar, en % de la mezcla de Optuna con las mismas semillas."""
    o = promedio(valores(casos(N, recursos, robot, optuna_de(recursos, robot), "fija")))
    return [100 * promedio(valores(casos(N, recursos, robot, p, metodo))) / o for p in AZAR]


def otra_mezcla(z) -> float: return float(np.mean([z[a].sub(z[b]).abs().sum() / 2 for a, b in combinations(AZAR, 2)]))      # z: operadores × partidas, en %


@numeros
def ancla(N):
    P = N.csv(DATOS_ + "ap_partidas.csv")
    M = P[(P.recursos == "limitados") & (P.robot == "idp") & (P.metodo == "ap")].pivot(index="operador", columns="partida", values="parte")
    for k in AZAR: M[k] = 100 * np.array([float(x) for x in N.texto(f"data/rates/aleatoria_{k[-1]}.txt").replace(",", " ").split()]) @ (np.array(ORDEN_DATOS)[:, None] == M.index.to_numpy()[None])
    N.pon("ancla.partida.difieren", otra_mezcla(M), "", 0, seccion="17, 26", nombre="De cada 100 hijos, cuántos pedirían otro operador entre dos de las cinco mezclas al azar")
    for rec, c in CORTO.items():
        de = dict(seccion="26" if c == "lim" else "17, 26")
        for m in ("ap", "mw"):
            for r in LOS3:
                z = P[(P.recursos == rec) & (P.robot == r) & (P.metodo == m) & P.partida.isin(AZAR)].pivot(index="operador", columns="partida", values="parte")
                que = f"{m.upper()}, {ROBOTS[r].nombre}, {DICE[c]}"; n = int(5 * 10)
                N.pon(f"ancla.{c}.{r}.{m}.difieren", otra_mezcla(z), "", 0, n=n, **de, nombre=f"De cada 100 hijos, cuántos pedirían otro operador según la partida, {que}")
                N.pon(f"ancla.{c}.{r}.{m}.parecido", np.mean([z[a].corr(z[b]) for a, b in combinations(AZAR, 2)]), "", 2, n=n, **de, nombre=f"Correlación entre las mezclas finales de dos partidas, {que}")
                N.pon(f"ancla.{c}.{r}.{m}.borrar_desde", z.loc["del_node"].min(), "", 0, n=n, **de); N.pon(f"ancla.{c}.{r}.{m}.borrar_hasta", z.loc["del_node"].max(), "", 0, n=n, **de)
        for m in ("fija", "ap", "mw"):
            v = {r: parte_de_optuna(N, rec, r, m) for r in LOS3}
            for r in LOS3: N.pon(f"ancla.{c}.{r}.{m}.peor", min(v[r]), "%", 0, n=10, **de)
            N.pon(f"ancla.{c}.{m}.peor", min(map(min, v.values())), "%", 0, n=10, **de, nombre=f"{dict(fija='Mezcla fija', ap='AP', mw='MW')[m]} en su peor casilla, como parte de la de Optuna, {DICE[c]}")
        I = np.random.default_rng(1).integers(0, 10, (20_000, 10)); S = {}                                 # se sortean semillas, las mismas en las tres corridas que se comparan, y en cada sorteo se busca de nuevo la peor casilla
        for m in ("ap", "mw"): S[m] = np.min([100 * np.array(valores(casos(N, rec, r, p, m)))[I].mean(1) / np.array(valores(casos(N, rec, r, optuna_de(rec, r), "fija")))[I].mean(1) for r in LOS3 for p in AZAR], 0)
        N.pon(f"ancla.{c}.ap_mw.peor", N[f"ancla.{c}.ap.peor"].valor - N[f"ancla.{c}.mw.peor"].valor, "puntos", 0, ic=bordes(S["ap"] - S["mw"]), n=10, **de, nombre=f"La peor casilla de AP menos la peor de MW, en puntos de la de Optuna, {DICE[c]}")


@numeros
def tabla_de_casos(N):
    for rec, c in CORTO.items():
        for r in LOS3:
            u = ROBOTS[r].unidad
            for p in ("uniforme", "optuna", *AZAR, "cinco"):
                junta = lambda m: {k: valores(casos(N, rec, r, k, m)) for k in AZAR} if p == "cinco" else casos(N, rec, r, p, m)                      # noqa: E731,B023
                de = dict(seccion="17, 26", fuente="evoviz/tesis/datos/ap_casos.csv"); D = {}
                for m in ("fija", "ap", "mw"):
                    x = junta(m); D[m] = x if x and all(len(v) for v in x.values()) else {}
                    if not D[m]: continue                                                       # Walker2d con 20 redes no tiene otra partida de Optuna; MW no se corrió desde la uniforme ni desde Optuna
                    N.media(f"casos.{c}.{r}.{p}.{m}", D[m] if p == "cinco" else valores(D[m]), u, **de, nombre=f"{dict(fija='Mezcla fija', ap='AP', mw='MW')[m]} desde {PARTIDA[p]}, {ROBOTS[r].nombre}, {DICE[c]}" if p in ("uniforme", "cinco") else "")
                if D["ap"] and D["fija"]: N.resta(f"casos.{c}.{r}.{p}.mas", D["ap"], D["fija"], u, **de, nombre=f"AP menos la mezcla fija, desde {PARTIDA[p]}, {ROBOTS[r].nombre}, {DICE[c]}")
        for r in LOS3:
            k = [k for k in _mas(N, c) if k.split(".")[2] == r]; de = dict(seccion="17, 26")
            N.cuenta(f"casos.{c}.{r}.suben", sum(N[x].ic[0] > 0 for x in k), len(k), **de, nombre=f"Partidas en que AP queda entero sobre la mezcla fija, {ROBOTS[r].nombre}, {DICE[c]}"); N.cuenta(f"casos.{c}.{r}.bajan", sum(N[x].ic[1] < 0 for x in k), len(k), **de)
            for m in ("fija", "ap"): v = [N[x[:-3] + m].valor for x in k]; N.pon(f"casos.{c}.{r}.{m}_desde", min(v), ROBOTS[r].unidad, 1, **de); N.pon(f"casos.{c}.{r}.{m}_hasta", max(v), ROBOTS[r].unidad, 1, **de)
            N.pon(f"casos.{c}.{r}.margen", np.median([(N[x].ic[1] - N[x].ic[0]) / 2 for x in k]), ROBOTS[r].unidad, 1, **de, nombre=f"Hacia cada lado, lo que mide el intervalo de una casilla (mediana), {ROBOTS[r].nombre}, {DICE[c]}")
        N.cuenta(f"casos.{c}.suben", sum(N[k].ic[0] > 0 for k in _mas(N, c)), len(_mas(N, c)), seccion="17, 26", nombre=f"Casillas en que AP queda entero sobre la mezcla fija, {DICE[c]}")
        N.cuenta(f"casos.{c}.bajan", sum(N[k].ic[1] < 0 for k in _mas(N, c)), len(_mas(N, c)), seccion="17, 26", nombre=f"Casillas en que AP queda entero bajo la mezcla fija, {DICE[c]}")
    # Walker2d con 20 redes, todas las corridas de noviembre y diciembre, de las dos máquinas: AP desde seis mezclas contra repartir parejo
    W = N.csv(DATOS_ + "ap_walker.csv"); a = {p: list(q.nivel) for p, q in W[W.metodo == "ap"].groupby("partida")}; f = list(W[W.metodo == "uniforme"].nivel)
    todas = [x for v in a.values() for x in v]; d = remuestrea(todas, semilla=1) - remuestrea(f, semilla=2)                       # corridas sueltas, como docs/guion-fuentes.md
    N.pon("casos.walker.seis", np.mean(todas) - np.mean(f), "m", 1, ic=bordes(d), n=len(todas), seccion="17, 26", nombre="AP desde seis mezclas menos repartir parejo, Walker2d, recursos limitados, dos máquinas")


def _mas(N, c: str) -> list: return [k for k in N.claves(f"casos.{c}.") if k.endswith(".mas") and ".cinco." not in k]


# ------------------------------------------------------------------------------------------------------------------ las 10 peores mezclas

def diez(N, robot: str, brazo: str) -> dict:
    """{mezcla: 5 niveles}, las 5 primeras semillas de cada mezcla. Las líneas de referencia quedan bajo la clave ""."""
    T = N.csv("results/peores10_mullo.csv").fillna({"mezcla": ""}).drop_duplicates(["robot", "mezcla", "brazo", "semilla"]).sort_values("semilla")
    return {m: (g if m == "" else g.head(5)).examen.to_numpy(float) for m, g in T[(T.robot == robot) & (T.brazo == brazo)].groupby("mezcla")}


@numeros
def peores(N):
    peor = {}; Q = N.csv("results/red_final_peores10.csv"); Q["b"] = Q.brazo.str.split("__").str[-1]
    for r in LOS3:
        R = ROBOTS[r]; mala, ap, uni = (diez(N, r, b) for b in ("fija", "ap", "uniforme")); de = dict(seccion="35.2" if r == "idp" else "35.3" if r == "hopper" else "35", fuente="results/peores10_mullo.csv")
        N.resta(f"ap10.{r}.ap_mala", ap, mala, R.unidad, **de, nombre=f"AP menos la mezcla mala, {R.nombre}, mezcla por mezcla")
        N.resta(f"ap10.{r}.ap_uniforme", ap, uni, R.unidad, **de, nombre=f"AP menos la mezcla uniforme, {R.nombre}, mezcla por mezcla")
        N.cuenta(f"ap10.{r}.mejoran", sum(ap[m].mean() > mala[m].mean() for m in mala), len(mala), **de, nombre=f"Mezclas que AP mejora, {R.nombre}")
        N.cuenta(f"ap10.{r}.sobre_uniforme", sum(ap[m].mean() > uni[m].mean() for m in uni), len(uni), **de, nombre=f"Mezclas en que AP queda sobre la uniforme, {R.nombre}")
        N.pon(f"ap10.{r}.ap_desde", min(v.mean() for v in ap.values()), R.unidad, 1, **de); N.pon(f"ap10.{r}.ap_hasta", max(v.mean() for v in ap.values()), R.unidad, 1, **de)
        o = promedio(uni if r == "walker" else diez(N, r, "optuna")); peor[r] = {k: 100 * promedio(x) / o for k, x in (("ap", ap), ("uniforme", uni))}
        for m in ("ap", "uniforme"):
            q = Q[(Q.robot == r) & (Q.b == m)]; N.cuenta(f"ap10.{r}.{m}.llenas", int((q.ocultas > 32).sum()), len(q), seccion="60.7", fuente="results/red_final_peores10.csv", nombre=f"Corridas que terminan con la red llena, {METODOS[m].nombre}, {R.nombre}")
    for m in ("ap", "uniforme"): N.pon(f"ap10.{m}.peor_robot", min(v[m] for v in peor.values()), "%", 0, seccion="35.3", fuente="results/peores10_mullo.csv", nombre=f"{METODOS[m].nombre} en el peor de los tres robots, como parte de Optuna")


# ----------------------------------------------------------------------------------------------------- a qué operadores llega y qué premia

@numeros
def operadores_finales(N):
    P = N.csv(DATOS_ + "ap_partidas.csv")
    for r in LOS3:
        z = P[(P.recursos == "limitados") & (P.robot == r) & (P.metodo == "ap") & P.partida.isin(AZAR)].pivot(index="operador", columns="partida", values="parte"); m = z.mean(axis=1).sort_values(ascending=False)
        de = dict(n=50, seccion="26")
        for o in OPERADORES: N.pon(f"apfin.{r}.{o}", m[o], "%", 0, **de, nombre=f"AP al final, desde cinco mezclas al azar: pide {nombre_op(o)}, {ROBOTS[r].nombre}" if o == "del_node" else "")
        N.pon(f"apfin.{r}.desde", z.loc["del_node"].min(), "%", 0, **de); N.pon(f"apfin.{r}.hasta", z.loc["del_node"].max(), "%", 0, **de); N.pon(f"apfin.{r}.segundo", m.iloc[1], "%", 0, **de)
        N.pon(f"apfin.{r}.uniforme", P[(P.recursos == "limitados") & (P.robot == r) & (P.metodo == "ap") & (P.partida == "uniforme") & (P.operador == "del_node")].parte.iloc[0], "%", 0, n=10, seccion="26")
        a = P[(P.recursos == "amplios") & (P.robot == r) & (P.metodo == "ap") & (P.operador == "del_node") & P.partida.isin(AZAR)].parte; de = dict(n=50, seccion="17, 26")
        N.pon(f"apfin.amp.{r}.del_node", a.mean(), "%", 0, **de, nombre=f"AP al final, desde cinco mezclas al azar y con recursos amplios: pide borrar neurona, {ROBOTS[r].nombre}"); N.pon(f"apfin.amp.{r}.desde", a.min(), "%", 0, **de); N.pon(f"apfin.amp.{r}.hasta", a.max(), "%", 0, **de)
    R = N.csv(DATOS_ + "ap_recibe.csv")
    for x in R.itertuples(): N.pon(f"aprecibe.{x.robot}.{x.operador}", x.recibe, "%", 0, n=10, seccion="14", nombre=f"De los hijos que reciben un operador con AP, los que reciben {nombre_op(x.operador)}, {ROBOTS[x.robot].nombre}" if x.operador == "del_node" else "")
    v = [100 * float(N.texto(f"data/rates/aleatoria_{k}.txt").replace(",", " ").split()[ORDEN_DATOS.index("del_node")]) for k in range(1, 6)]
    N.pon("apfin.parte_desde", min(v), "%", 0, seccion="17"); N.pon("apfin.parte_hasta", max(v), "%", 0, seccion="17")


@numeros
def premio(N):
    from scipy.stats import rankdata
    Q = N.csv("results/que_empuja.csv").set_index(["robot", "operador"]); H = N.csv(DATOS_ + "ap_premio.csv").set_index(["robot", "operador"]); ops = list(ORDEN_DATOS)
    B = N.csv("data/prediccion/brujula_puntaje.csv").set_index("mezcla"); E = N.csv("results/azar100_examenes.csv"); E = E[E.semilla.isin([801, 802])]
    X = {l.split()[0]: [float(v) for v in l.split()[1].split(",")] for l in N.texto("data/rates/azar100.txt").split("\n") if l.startswith("m")}; X = np.array([X[m] for m in B.index])
    N.pon("appremio.del_node.tope", 100 * X[:, ORDEN_DATOS.index("del_node")].max(), "%", 0, n=100, seccion="34", fuente="data/rates/azar100.txt", nombre="Lo más que le da a borrar neurona una de las cien mezclas al azar")
    D = N.csv("results/rl_decisiones.csv.gz"); D = D[D.algo == "azar"]; Z = X - X.mean(0)

    def recta(y):                                                                      # la de neat-snn/analysis/fig_que_empuja.py. Se calcula de nuevo porque su tabla guarda dos decimales, y pasarla a uno daba −4.5 en vez de −4.6
        q = np.linalg.solve(Z.T @ Z + 0.05 * np.eye(len(ops)), Z.T @ (y - y.mean())); return dict(zip(ops, 0.1 * (q - (q.sum() - q) / 10)))
    rho = lambda a, b: float(np.corrcoef(rankdata(a), rankdata(b))[0, 1])                                                                  # noqa: E731

    def rhos(a, b):                                                                    # la misma correlación, fila por fila
        a, b = rankdata(a, axis=1), rankdata(b, axis=1); a -= a.mean(1, keepdims=True); b -= b.mean(1, keepdims=True); return (a * b).sum(1) / np.sqrt((a * a).sum(1) * (b * b).sum(1))
    for r in LOS3:
        u, nom = ROBOTS[r].unidad, ROBOTS[r].nombre; y = E[E.robot == r].groupby("mezcla").examen_m.mean().reindex(B.index).to_numpy(); sube = recta(y)
        for o in ops:
            q, h = Q.loc[(r, o)], H.loc[(r, o)]; dec = 2 if min(abs(q.bajo), abs(q.alto)) < 0.05 else 1                                      # si un borde se redondea a cero, con dos decimales se ve de qué lado queda
            assert abs(h.pide - q.parte_ap) < 0.051 and abs(sube[o] - q.efecto_10) < 0.0051, f"{o} en {r}: {h.pide:.2f} y {sube[o]:.3f}; results/que_empuja.csv dice {q.parte_ap} y {q.efecto_10}"
            N.pon(f"appremio.{r}.{o}.pide", h.pide, "%", 0, n=10, seccion="26, 34.4", fuente=DATOS_ + "ap_premio.csv", nombre=f"AP pide {nombre_op(o)}, {nom}, hasta la generación 3750" if o in ("del_node", "add_conn", "flip_polarity") else "")
            N.pon(f"appremio.{r}.{o}.sube", sube[o], u, dec, ic=(q.bajo, q.alto), n=200, seccion="34.4", fuente="results/que_empuja.csv", nombre=f"10 de cada 100 hijos más para {nombre_op(o)}, {nom}" if o in ("del_node", "add_conn", "flip_polarity") else "")
            N.pon(f"appremio.{r}.{o}.premio", h.premio, "", 2, fuente=DATOS_ + "ap_premio.csv", seccion="26"); N.pon(f"appremio.{r}.{o}.rompe", h.rompe, "%", 0, fuente=DATOS_ + "ap_premio.csv", seccion="26")
        for o, k in H.loc[r].premio.rank(ascending=False).items(): N.pon(f"appremio.{r}.{o}.puesto", k, "", 0, fuente=DATOS_ + "ap_premio.csv", seccion="26", nombre=f"Lugar de {nombre_op(o)} entre los once según el premio promedio, {nom}" if o in ("del_node", "add_conn", "flip_polarity") else "")
        S = N.csv(DATOS_ + "ap_pide.csv"); S = S[(S.robot == r) & (S.variante == "ap_rank_b08")].set_index("operador").pide
        for o in ("del_node", "i_offset", "add_conn"): N.pon(f"appremio.{r}.sin_antepasados.{o}", S[o], "%", 0, n=10, seccion="14, 19", fuente=DATOS_ + "ap_pide.csv", nombre=f"AP sin premiar a los antepasados pide {nombre_op(o)}, {nom}, hasta la generación 3750")
        peor = 100 - H.loc[r].igual - H.loc[r].mejora; de = dict(fuente=DATOS_ + "ap_premio.csv", seccion="26")                       # de cada 100 hijos, con los once operadores por igual
        N.pon(f"appremio.{r}.peor", peor.mean(), "", 0, **de, nombre=f"De cada 100 hijos, cuántos salen peor que su padre, {nom}"); N.pon(f"appremio.{r}.igual", H.loc[r].igual.mean(), "", 0, **de, nombre=f"De cada 100 hijos, cuántos salen igual que su padre, {nom}")
        N.pon(f"appremio.{r}.lugar_igual", (peor + H.loc[r].igual / 2).mean(), "", 0, **de, nombre=f"Lugar, de 0 a 100, que le toca a un hijo igual a su padre, {nom}")
        N.pon(f"appremio.{r}.rompe", rho(H.loc[r].premio, H.loc[r].rompe), "", 2, fuente=DATOS_ + "ap_premio.csv", seccion="26", nombre=f"Premio de cada operador contra cuántos hijos estropea, {nom} (correlación de rangos)")
        # ¿la señal ordena bien las cien mezclas? Promedio de la señal según la mezcla, contra el nivel a media corrida (analysis/brujulas.py y rl_brujula.py)
        v = B[r].to_numpy(); rng = np.random.default_rng(1); I = rng.integers(0, 100, (6000, 100))
        N.pon(f"appremio.{r}.orienta", rho(v, y), "", 2, ic=bordes(rhos(v[I], y[I])), n=200, seccion="26, 34.4", nombre=f"Premio de AP contra el nivel de las cien mezclas, {nom} (correlación de rangos)")
        d = D[D.robot == r]; T = d.pivot(index="episodio", columns="k", values="T").to_numpy(); A = d.pivot(index="episodio", columns="k", values="accion").to_numpy(int); G = np.diff(T, axis=1); G = G - G.mean(0); K, w = G.shape[1], 0.95 ** np.arange(10)
        F = np.stack([(G[:, k:k + 10] * w[:min(10, K - k)]).sum(1) for k in range(K)], 1); F -= F.mean(0); n = len(T)
        S, C = (np.array([np.bincount(A[i, :K], z, 11) for i, z in enumerate(Z)]) for Z in (F, np.ones_like(F)))                                                       # por episodio y operador: suma y cuántas veces
        J, W = rng.integers(0, n, (2000, n)), rng.integers(0, 100, (2000, 100)); q = S[J].sum(1) / C[J].sum(1)
        N.pon(f"appremio.{r}.avance", rho(X @ (S.sum(0) / C.sum(0)), y), "", 2, ic=bordes(rhos(np.take_along_axis(q @ X.T, W, 1), y[W])), n=n, seccion="58.2", nombre=f"Avance del robot en las 750 generaciones siguientes contra el nivel de las cien mezclas, {nom} (correlación de rangos)")
    c = [H.loc[a].premio.corr(H.loc[b].premio, method="spearman") for a, b in combinations(LOS3, 2)]
    N.pon("appremio.robots_desde", min(c), "", 2, fuente=DATOS_ + "ap_premio.csv", seccion="26", nombre="Parecido del premio entre dos robots, el menor (correlación de rangos)"); N.pon("appremio.robots_hasta", max(c), "", 2, fuente=DATOS_ + "ap_premio.csv", seccion="26")


# ------------------------------------------------------------------------------- la ayuda en el doble péndulo: ¿es una coincidencia?

@numeros
def coincidencia(N):
    """Dos situaciones del doble péndulo en que borrar neuronas no puede servir (sección 39.1): no hay operadores que borren, o la red parte casi sin conexiones. Medias corridas."""
    M = N.csv("results/malconf.csv"); de = dict(seccion="39.1", fuente="results/malconf.csv")
    for c, que in (("sinborrar", "sin operadores que borren"), ("rala", "red inicial casi sin conexiones")):
        q = {m: M[(M.condicion == c) & (M.brazo == b)] for m, b in (("ap", "ap"), ("uniforme", "uni"))}
        N.resta(f"apcoin.{c}.ap_uniforme", *({int(k): [x] for k, x in zip(t.semilla, t.examen)} for t in q.values()), "s", **de, nombre=f"AP menos la uniforme, doble péndulo, media corrida, {que}, semilla por semilla")
        for m, t in q.items():                                                             # el tamaño viene en veces la red inicial completa
            N.pon(f"apcoin.{c}.{m}.neuronas", N["robot.idp.neuronas"].valor * t.n3749.median(), "neuronas", 0, n=len(t), **de, nombre=f"Doble péndulo, {que}: neuronas al final, {METODOS[m].nombre}" if c == "sinborrar" else "")
            N.pon(f"apcoin.{c}.{m}.conexiones", 100 * t.c3749.median(), "%", 0, n=len(t), **de, nombre=f"Doble péndulo, {que}: conexiones al final, como parte de una red inicial completa, {METODOS[m].nombre}" if c == "rala" else "")
    C = N.csv(DATOS_ + "ap_corrida.csv"); de = dict(seccion="14, 26", fuente=DATOS_ + "ap_corrida.csv")
    for r in LOS3: q = C[C.robot == r]; N.cuenta(f"apcoin.{r}.primero", int(q.primero.sum()), len(q), **de, nombre=f"AP desde la uniforme, {ROBOTS[r].nombre}: corridas en que lo que más pide es borrar neurona")
    q = C[C.robot == "walker"]                                                             # donde pide menos borrar neurona es donde la red se llena; entre 22 y 31 de cada 100 no hay ninguna corrida
    for c, t in (("poco", q[q.pide < 25]), ("harto", q[q.pide >= 25])):
        N.cuenta(f"apcoin.walker.{c}", len(t), len(q), **de); N.pon(f"apcoin.walker.{c}.pide", t.pide.max() if c == "poco" else t.pide.min(), "de cada\u00a0100", 0, **de); N.pon(f"apcoin.walker.{c}.ocultas", t.ocultas.min() if c == "poco" else t.ocultas.max(), "neuronas ocultas", 0, **de)


# ----------------------------------------------------------------------------------------- cuánto cuesta distinguir al mejor operador del peor

@numeros
def senal(N):
    T = N.csv("results/senales.csv").set_index("robot")
    for r in LOS3:
        t, u, nom = T.loc[r], ROBOTS[r].unidad, ROBOTS[r].nombre
        N.pon(f"apsenal.{r}.azar", t.avance_desvio, u, 1, seccion="58.2", nombre=f"Lo que cambia por azar el nivel en 75 generaciones, {nom} (desvío)")
        N.pon(f"apsenal.{r}.separa", t.avance_diferencia, u, 1 if r == "idp" else 2, seccion="34.4", nombre=f"Lo que separa al mejor operador del peor en 75 generaciones, {nom}")
        N.pon(f"apsenal.{r}.corridas", t.avance_corridas, "corridas", 0, seccion="58.2", nombre=f"Corridas enteras para distinguirlos, {nom}")
        N.pon(f"apsenal.{r}.generaciones", t.ap_generaciones, "generaciones", 0, seccion="26", nombre=f"Generaciones para distinguirlos con el premio de AP, {nom}")


# --------------------------------------------------------------------------------------------------------------- qué se probó para mejorarlo

CAMBIOS = {     # clave: (qué se cambia, pares de variantes [con el cambio, sin él])
    "lento": [(f"ap_{c}_b03", f"ap_{c}_b08") for c in ("raw", "rank", "ranklin")],
    "minimo": [(f"pm_{c}_p05", f"pm_{c}_p02") for c in ("raw", "rank", "ranklin", "ext")],
    "memoria": [(f"frrmab_{c}_w300", f"frrmab_{c}_w150") for c in ("c03", "c1")],
    "salto": [(f"{m}_ext_{p}", f"{m}_raw_{p}") for m, p in (("pm", "p02"), ("pm", "p05"), ("mw", "e1"), ("mw", "e2"))],
    "antepasados": [(f"{m}_rank_{p}", f"{m}_ranklin_{p}") for m, p in (("ap", "b03"), ("ap", "b08"), ("pm", "p02"), ("pm", "p05"), ("mw", "e1"), ("mw", "e2"))]}
H5 = {"idp": (85, 67, 100), "hopper": (91, 65, 130), "walker": (96, 72, 126)}      # cuaderno, 23 dic 2026, 06:34: leído con su regla en mullo; esas corridas no están en este computador


@numeros
def mejoras(N):
    for r in LOS3:
        g = variantes(N, "limitados", r); nom = ROBOTS[r].nombre
        for k, pares in CAMBIOS.items():
            a, b = ({s: [np.mean([g[p[i]][s][0] for p in pares])] for s in g[pares[0][0]]} for i in (0, 1)); x = np.array([[a[s][0], b[s][0]] for s in sorted(a)])
            z = x[np.random.default_rng(1).integers(0, len(x), (20_000, len(x)))].mean(1)
            N.pon(f"apmejora.{k}.{r}", 100 * x[:, 0].mean() / x[:, 1].mean(), "%", 0, ic=bordes(100 * z[:, 0] / z[:, 1]), n=len(x) * len(pares), seccion="14"); N.resta(f"apmejora.{k}.{r}.mas", a, b, ROBOTS[r].unidad, seccion="14")
        v, lo, hi = H5[r]; N.pon(f"apmejora.mascara.{r}", v, "%", 0, ic=(lo, hi), n=10, fuente="docs/notes/autoresearch-aos.md, 23 dic 2026, 06:34", seccion="35", nombre=f"AP sin sortear operadores imposibles, en % de AP, {nom}")
        ap = diez(N, r, "ap")
        for k, brazo in (("tamano10", "premio10"), ("tamano100", "premio100")):
            x = diez(N, r, brazo)
            N.razon(f"apmejora.{k}.{r}", x, ap, 97.5, seccion="57.1", fuente="results/peores10_mullo.csv", nombre=f"AP con el tamaño de la red en el premio (peso {k[6:]}) / AP, {nom}, intervalo de 97.5 %" if x else "")
            N.media(f"apmejora.{k}.{r}.nivel", x, ROBOTS[r].unidad, completa=50, seccion="57.1", fuente="results/peores10_mullo.csv")
        for k in ("red", "arreglos"): N.pon(f"apmejora.{k}.{r}", None, "%", 0, seccion="62.5", llega=HASTA, nombre=f"AP con {'el premio que mira la red del hijo' if k == 'red' else 'los arreglos del programa y el premio de siempre'}, {nom}")


# ------------------------------------------------------------------------------------- lo que dice docs/metodologia-aos.md, para que la revisión compare

for clave, sec, v, *ic in (
        ("b37.amp.mejor", "14", 3.5, -3.3, 11.4), ("b37.amp.puntaje_ap", "11 (CLAUDE.md, 21 nov)", 1.034),
        ("b37.lim.idp.uniforme", "14", 14.1), ("b37.lim.idp.optuna", "15", 38.3), ("b37.lim.hopper.uniforme", "15", 12.8), ("b37.lim.hopper.optuna", "15", 13.0), ("b37.lim.walker.uniforme", "14", 12.5),
        ("casos.lim.idp.azar1.fija", "17", 3.0), ("casos.lim.idp.azar1.ap", "26 (CLAUDE.md, 14 dic)", 36.5), ("casos.lim.idp.azar1.mw", "17", 21.0), ("casos.lim.idp.azar3.mw", "17", 15.2),
        ("casos.amp.idp.azar1.fija", "26 (CLAUDE.md, 14 dic)", 25.7), ("casos.amp.idp.azar1.ap", "26 (CLAUDE.md, 14 dic)", 39.7), ("casos.amp.idp.azar4.fija", "26 (CLAUDE.md, 14 dic)", 22.1), ("casos.amp.idp.azar4.ap", "26 (CLAUDE.md, 14 dic)", 38.9),
        ("casos.amp.walker.azar3.fija", "26 (CLAUDE.md, 14 dic)", 11.1), ("casos.amp.walker.azar3.ap", "26 (CLAUDE.md, 14 dic)", 14.3), ("casos.amp.walker.azar3.mw", "26 (CLAUDE.md, 14 dic)", 10.5),
        ("ap10.idp.ap_uniforme", "guion", 20.3, 13.8, 26.8), ("ap10.hopper.ap_uniforme", "guion", -1.1, -2.3, 0.2), ("ap10.walker.ap_uniforme", "guion", -1.3, -2.9, 0.2), ("casos.walker.seis", "guion-fuentes", -2.85, -3.99, -1.68),
        ("ap10.ap.peor_robot", "35.3", 89), ("ap10.uniforme.peor_robot", "35.3", 46),
        ("ap10.idp.ap.llenas", "60.7", 5), ("ap10.idp.uniforme.llenas", "60.7", 48), ("ap10.hopper.ap.llenas", "60.7", 13), ("ap10.hopper.uniforme.llenas", "60.7", 15), ("ap10.walker.ap.llenas", "60.7", 20), ("ap10.walker.uniforme.llenas", "60.7", 3),
        ("appremio.idp.del_node.pide", "guion", 75), ("appremio.hopper.del_node.pide", "guion", 60), ("appremio.walker.del_node.pide", "guion", 29),
        ("appremio.idp.orienta", "cuaderno, 23 dic", 0.24, 0.05, 0.42), ("appremio.hopper.orienta", "cuaderno, 23 dic", -0.14, -0.35, 0.06), ("appremio.walker.orienta", "cuaderno, 23 dic", -0.25, -0.44, -0.05),
        ("appremio.idp.avance", "cuaderno, 24 dic", 0.64, 0.32, 0.77), ("appremio.hopper.avance", "cuaderno, 24 dic", 0.26, -0.12, 0.48), ("appremio.walker.avance", "cuaderno, 24 dic", 0.23, -0.04, 0.46),
        ("appremio.idp.rompe", "cuaderno, 23 dic", -0.96), ("appremio.hopper.rompe", "cuaderno, 23 dic", -0.98), ("appremio.walker.rompe", "cuaderno, 23 dic", -0.98), ("appremio.robots_desde", "cuaderno, 23 dic", 0.86), ("appremio.robots_hasta", "cuaderno, 23 dic", 0.95),
        ("apsenal.idp.corridas", "guion", 18), ("apsenal.hopper.corridas", "guion", 61), ("apsenal.walker.corridas", "guion", 25),
        ("apmejora.tamano10.idp", "57.1", 0.93, 0.83, 1.04), ("apmejora.tamano100.idp", "57.1", 0.93, 0.84, 1.04), ("apmejora.tamano10.idp.nivel", "57.1", 34.1, 32.1, 35.9), ("apmejora.tamano100.idp.nivel", "57.1", 34.3, 31.9, 36.0)):
    control(sec, clave, v, *ic)
