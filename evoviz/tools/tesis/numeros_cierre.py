"""Capítulos 7 y 8, discusión y conclusiones.

    cota.<robot>.*          lo que publicaron otros, en segundos o metros, y de qué está hecha la distancia que falta
    carga.<robot>.<metodo>  cuánto trabaja la red que entrega cada método: miles de operaciones de sinapsis por segundo (mediana)
    sirve.*                 los niveles de la tabla «donde_sirve»: recursos amplios, buena mezcla, otras malas configuraciones, el peor robot
    nofun.*                 lo que se probó y no funcionó
    dif.<robot>.<a>_<b>     a − b desde las 10 peores mezclas, en segundos o metros, mezcla por mezcla
    lim.*                   los números sueltos de los límites
"""
import numpy as np

from banco import bordes, control, numeros, promedio, remuestrea
from estilo import LOS3, LOS6, METODOS, ROBOTS
from numeros_con_estado import SECCION, archivos, corridas

EN = {"idp": "el doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}
CUADERNO, METODOLOGIA, PROBADO = "docs/notes/autoresearch-aos.md", "docs/metodologia-aos.md", "docs/notes/todo-lo-probado.md"
CAIDAS = "neat-snn/logs/trabajo/mejorar_aos/informe_completo.json"          # el informe del 25 dic que midió las caídas episodio por episodio; aquí sólo se guarda el resumen de cada examen


def _sorteadas(n: int, sorteos: int = 50_000) -> np.ndarray:
    """Muestras con repetición de n corridas."""
    return np.random.default_rng(1).integers(0, n, (sorteos, n))


# ------------------------------------------------------------------------------------------------------------------------- hasta dónde se llega

# Puntajes promedio publicados, con redes sin pulsos. Salimans et al. (2017), tabla 3: el puntaje de otro método que su estrategia alcanzó en el doble
# péndulo (por eso es «al menos»). Pagliuca et al. (2020), tabla 1: promedio de 20 repeticiones con 50 millones de pasos.
PUBLICADO = {"idp": {"salimans": 9104.07}, "hopper": {"openai": 3284.0, "cma": 1000 + 125 * 16.7, "xnes": 1000 + 125 * 17.6, "snes": 1000 + 125 * 17.4},
             "walker": {"openai": 5087.0, "cma": 1000 + 125 * 17.7, "xnes": 1000 + 125 * 18.0, "snes": 1000 + 125 * 15.9}}
ESTRATEGIA = {"salimans": "una estrategia evolutiva, al menos", "openai": "OpenAI-ES", "cma": "CMA-ES", "xnes": "xNES", "snes": "sNES"}


def _mas_rapido(media, mejor):
    """Cuánto subiría el promedio si el mejor episodio de cada red llegara tan lejos como el de la décima parte más rápida, cayéndose lo mismo. Acepta muchas muestras a la vez."""
    k = max(1, round(0.1 * mejor.shape[-1])); tope = np.sort(mejor, -1)[..., -k:].mean(-1, keepdims=True)
    return (media / mejor * (tope - mejor)).mean(-1)


def _mejor_de_dos(media):
    """Cuánto se gana en promedio al hacer dos corridas y quedarse con la mejor: la mitad de la diferencia esperada entre dos."""
    x = np.sort(media, -1); n = x.shape[-1]
    return (x * (2 * np.arange(1, n + 1) - n - 1)).sum(-1) / (n * (n - 1))


@numeros
def cota(N):
    T = N.csv("evoviz/tesis/datos/cierre_examenes.csv")
    for r in LOS3:
        R = ROBOTS[r]
        for q, puntos in PUBLICADO[r].items():                               # en Hopper y Walker2d, 1000 puntos son el premio por no caerse, que aquí no se cuenta
            N.pon(f"cota.{r}.{q}", puntos / 187 if r == "idp" else (puntos - 1000) / 125, R.unidad, 1, n=None if r == "idp" else 20,
                  fuente="Salimans et al. (2017), tabla 3" if r == "idp" else "Pagliuca et al. (2020), tabla 1", nombre=f"Publicado en {EN[r]}: {ESTRATEGIA[q]}")
        t = T[T.robot == r]; media, mejor = t.media.to_numpy(float), t.mejor.to_numpy(float); i = _sorteadas(len(t))
        de = dict(fuente="evoviz/tesis/datos/cierre_examenes.csv", seccion="15, 26")
        N.media(f"cota.{r}.nivel", media, R.unidad, **de, nombre=f"Las 40 corridas con la mezcla de Optuna que sirven para esta cuenta, {R.nombre}")
        N.media(f"cota.{r}.sin_caer", mejor - media, R.unidad, **de, nombre=f"Lo que subiría si nunca se cayera, {R.nombre}: a lo más, si los 100 episodios salieran como el mejor")
        if r != "idp":
            N.pon(f"cota.{r}.rapido", _mas_rapido(media, mejor), R.unidad, 1, ic=bordes(_mas_rapido(media[i], mejor[i])), n=len(t), **de, nombre=f"Lo que subiría si siempre fuera tan rápido como las redes más rápidas, {R.nombre}")
        N.pon(f"cota.{r}.dos", _mejor_de_dos(media), R.unidad, 1, ic=bordes(_mejor_de_dos(media[i])), n=len(t), **de, nombre=f"Lo que subiría con la mejor de dos corridas, {R.nombre}")
    for r, v, *ic in (("hopper", 2.4, 2.1, 2.9), ("walker", 2.5, 2.1, 3.0)):   # la misma cuenta con cada red a su velocidad de siempre, no a la de su mejor episodio
        N.pon(f"cota.{r}.sin_caer.prudente", v, ROBOTS[r].unidad, 1, ic=ic, fuente=CAIDAS, nombre=f"Lo que subiría si nunca se cayera, {ROBOTS[r].nombre}: cuenta prudente, a la velocidad de siempre")
    P = N.csv("evoviz/tesis/datos/cierre_sorteada.csv"); casos = [t.mas.to_numpy(float) for _, t in P.groupby(["robot", "redes"])]      # Hopper y Walker2d, con 20 y con 150 redes: cada caso pesa igual
    rng = np.random.default_rng(1); muestras = [x[rng.integers(0, len(x), (50_000, len(x)))].mean(1) for x in casos]                      # cada caso con su propio azar
    N.pon("cota.fija.mas", np.mean([x.mean() for x in casos]), "m", 1, ic=bordes(np.mean(muestras, 0)), n=len(P), seccion="17, 26, 27",
          fuente="evoviz/tesis/datos/cierre_sorteada.csv", nombre="La mejor de cinco mezclas sorteadas menos repartir parejo, promedio de Hopper y Walker2d con 20 y con 150 redes")
    for r, lo, hi in (("hopper", 0.1, 0.25), ("walker", 0.3, 0.7)):          # cuaderno, 22 dic, 20:40: elegir bien vale 1.1 a 1.2 veces en eficiencia, sobre repartir parejo
        N.pon(f"cota.{r}.operador.desde", lo, ROBOTS[r].unidad, 1, fuente=CUADERNO, nombre=f"Lo que subiría eligiendo siempre el mejor operador, {ROBOTS[r].nombre}: al menos")
        N.pon(f"cota.{r}.operador.hasta", hi, ROBOTS[r].unidad, 1 if r == "walker" else 2, fuente=CUADERNO, nombre=f"Lo que subiría eligiendo siempre el mejor operador, {ROBOTS[r].nombre}: a lo más")
    for c, v, que in (("desde", 1.1, "al menos"), ("hasta", 1.2, "a lo más")):
        N.pon(f"cota.operador.veces.{c}", v, "veces", 1, fuente=CUADERNO, nombre=f"Cuánto más eficiente sería la búsqueda eligiendo siempre el mejor operador, Hopper y Walker2d: {que}")
    N.pon("cota.pasos.nuestros", 20 * 7500 * 4 * 1000 / 1e6, "millones de pasos", 0, fuente="20 redes × 7500 generaciones × 4 episodios × 1000 decisiones", nombre="Simulación de una corrida de esta tesis, a lo más")
    N.pon("cota.pasos.publicados", 50, "millones de pasos", 0, fuente="Pagliuca et al. (2020), tabla 4", nombre="Simulación de una corrida publicada")
    N.pon("cota.pasos.salimans", 5.4, "millones de pasos", 1, fuente="Salimans et al. (2017), tabla 3", nombre="Simulación de la corrida publicada en el doble péndulo")


@numeros
def ayudas(N):
    """Dos cosas que suben el nivel y no son elegir operadores: más redes con las mismas evaluaciones, y elegir la red final con más episodios."""
    de = dict(seccion="11, 14", fuente="evoviz/tesis/datos/ap_busqueda37.csv")            # las corridas completas: a results/f1p20_mullo.csv le falta una semilla en varias casillas
    G = N.csv(de["fuente"]).groupby(["recursos", "robot", "variante"]).nivel.mean()
    for r in LOS3:
        R = ROBOTS[r]; g, c = G["amplios", r], G["limitados", r]; comunes = sorted(set(g.index) & set(c.index))
        N.resta(f"cota.{r}.redes", {a: [g[a]] for a in comunes}, {a: [c[a]] for a in comunes}, R.unidad, **de, nombre=f"150 redes en vez de 20, con las mismas evaluaciones, promedio de {len(comunes)} métodos, {R.nombre}")
        for m, a in (("uniforme", "ref_uniforme"), ("ap", "ap_ranklin_b08")):
            N.pon(f"cota.{r}.redes.{m}", g[a] - c[a], R.unidad, 1, **de, nombre=f"150 redes en vez de 20, {METODOS[m].nombre}, {R.nombre}")
        sube = [promedio(corridas(N, r, b, "reeval")) - promedio(corridas(N, r, b)) for b in ("uniforme", "optuna", "ap", "rlqn") if corridas(N, r, b)]
        for c_, v, que in (("desde", min(sube), "al menos"), ("hasta", max(sube), "a lo más")):
            N.pon(f"cota.{r}.eleccion.{c_}", v, R.unidad, 1, seccion=SECCION[r], fuente=archivos(N, r, "uniforme", "optuna", "ap", "rlqn"), nombre=f"Elegir la red final con 30 episodios en vez de 4, {R.nombre}: {que}" if r == "hopper" else "")


# ----------------------------------------------------------------------------------------------------------------------- lo que cuesta

BRAZO = {"mala": "fija", "uniforme": "uniforme", "ap": "ap", "rlqn": "rlqn"}
VIEJO = {"estandar": "ref_defecto", "optuna": "ref_optuna20"}              # las mismas mezclas y recursos, 20 corridas de noviembre


@numeros
def carga(N):
    """Operaciones de sinapsis por segundo de la red final: cada impulso de una neurona cuenta una vez por cada conexión que sale de ella."""
    P, V = N.csv("results/costo_red/peores10*.csv"), N.csv("results/costo_red/corridas_viejas.csv")      # las de xi: el AOS con estado en Hopper y, cuando llegue, en Walker2d
    P = P.join(P.carpeta.str.extract(r"AR_P10\w*?_(?P<robot>idp|hopper|walker)/[^/]+/m\d+__(?P<brazo>\w+)/s\d+$")); V = V[V.campana == "F1P20"]
    for r in LOS3:
        for m in METODOS:
            if m not in (*BRAZO, *VIEJO): continue
            nueva = m in BRAZO or r == "walker" and m == "optuna"                                   # en Walker2d la mezcla de Optuna es la uniforme
            t = P[(P.robot == r) & (P.brazo == BRAZO.get(m, "uniforme"))] if nueva else V[(V.robot == r) & (V.brazo == VIEJO[m])]
            x = t.eventos_por_s.to_numpy(float) / 1000; hay = len(x) > 0
            N.pon(f"carga.{r}.{m}", np.median(x) if hay else None, "mil por segundo", 1, ic=bordes(np.median(x[_sorteadas(len(x), 20_000)], 1)) if hay else None, n=len(x),
                  seccion=SECCION[r] if nueva else "15", fuente=f"results/costo_red/{'peores10_xi' if m == 'rlqn' and r != 'idp' else 'peores10' if nueva else 'corridas_viejas'}.csv" if hay else "",
                  nombre=f"Operaciones de sinapsis de la red final, {METODOS[m].nombre}, {ROBOTS[r].nombre} (mediana)")
        N.pon(f"carga.{r}.veces", N[f"carga.{r}.estandar"].valor / N[f"carga.{r}.ap"].valor, "veces", 1 if r == "walker" else 0, seccion=SECCION[r], fuente="results/costo_red/peores10.csv, results/costo_red/corridas_viejas.csv", nombre=f"NEAT con las tasas estándar / AOS sin estado, operaciones de sinapsis, {ROBOTS[r].nombre}")


# --------------------------------------------------------------------------------------------------------------------- dónde conviene cada cosa

@numeros
def sirve(N):
    T = N.csv("evoviz/tesis/datos/cierre_situaciones.csv")
    de = dict(fuente="evoviz/tesis/datos/cierre_situaciones.csv")

    def casilla(recursos, r, partida, metodo):
        t = T[(T.recursos == recursos) & (T.robot == r) & (T.partida == partida) & (T.metodo == metodo)]
        return {(c, s): [v] for c, s, v in zip(t.maquina, t.semilla, t.nivel)}

    for r in LOS3:
        R = ROBOTS[r]
        for m, x in (("uniforme", casilla("amplios", r, "uniforme", "fija")), ("optuna", casilla("amplios", r, "optuna", "fija")), ("ap", casilla("amplios", r, "uniforme", "ap"))):
            N.media(f"sirve.amplios.{r}.{m}", [v[0] for v in x.values()], R.unidad, **de, seccion="9, 17, 26", nombre=f"Recursos amplios, {METODOS[m].nombre if m != 'ap' else 'AOS sin estado desde la uniforme'}, {R.nombre}")
        partida = "uniforme" if r == "walker" else "optuna"                                          # la mejor mezcla que encontró Optuna
        fija, ap = casilla("limitados", r, partida, "fija"), casilla("limitados", r, partida, "ap")
        for m, x in (("fija", fija), ("ap", ap)):
            N.media(f"sirve.buena.{r}.{m}", [v[0] for v in x.values()], R.unidad, **de, seccion="17, 26", nombre=f"Recursos limitados desde la mezcla de Optuna, {'fija' if m == 'fija' else 'con el AOS sin estado encima'}, {R.nombre}")
        N.resta(f"sirve.buena.{r}.mas", ap, fija, R.unidad, **de, seccion="17, 26", nombre=f"AOS sin estado menos dejarla fija, desde la mezcla de Optuna, {R.nombre}, semilla por semilla" + (", dos máquinas" if r == "walker" else ""))
    M = N.csv("results/malconf.csv"); fracasa = N["cien.idp.optuna"].valor / 2                       # media corrida: se compara con la mezcla de Optuna a media corrida
    for c, que in (("sinborrar", "sin operadores que borren"), ("rala", "red inicial casi sin conexiones")):
        for b, m, nombre in (("ap", "ap", "AOS sin estado"), ("uni", "uniforme", "repartir parejo"), ("neat2002", "neat2002", "tasas de NEAT 2002"), ("congelar", "quieta", "no tocar la estructura"), ("fija", "medida", "mezcla fija hecha a la medida"),
                             ("mantiene", "tamano", "programa que mantiene el tamaño de la red (no es un método de la tesis)")):
            x = M[(M.condicion == c) & (M.brazo == b)].examen.to_numpy(float)
            N.media(f"sirve.{c}.{m}", x, "s", completa=10, seccion="39.1", fuente="results/malconf.csv", nombre=f"Doble péndulo, media corrida, {que}: {nombre}")
            N.cuenta(f"sirve.{c}.{m}.fracasos", int((x < fracasa).sum()), len(x), seccion="39.1", fuente="results/malconf.csv", nombre=f"{nombre[0].upper() + nombre[1:]}, {que}: corridas que fracasan" if m == "ap" else "")
    linea = {"idp": "optuna", "hopper": "optuna", "walker": "uniforme"}                              # la mezcla de Optuna de cada robot
    L = {r: np.concatenate(list(corridas(N, r, linea[r]).values())) for r in LOS3}
    for m, b in (("ap", "ap"), ("uniforme", "uniforme"), ("mala", "fija"), ("rlqn", "rlqn")):        # la cuenta de neat-snn/analysis/peores10.py: se sortean los 10 promedios por mezcla y las corridas de la línea
        X = {r: np.array([x.mean() for x in corridas(N, r, b).values()]) for r in LOS3}
        if m == "rlqn" and not (w := N["p10.walker.rlqn"]).hay: N.pon("sirve.peor.rlqn", None, "%", 0, seccion="58", nombre=f"{METODOS[m].nombre} en su peor robot, como parte de la mezcla de Optuna", llega=w.llega); continue
        q = [remuestrea(X[r], semilla=k) / remuestrea(L[r], semilla=10 + k) for k, r in enumerate(LOS3, 1)]
        N.pon(f"sirve.peor.{m}", 100 * min(X[r].mean() / L[r].mean() for r in LOS3), "%", 0, ic=bordes(100 * np.min(q, 0)), seccion="58" if m == "rlqn" else "35.3",
              fuente="results/peores10_*.csv" if m == "rlqn" else "results/peores10_mullo.csv", nombre=f"{METODOS[m].nombre} en su peor robot, como parte de la mezcla de Optuna")
    W = N.csv("evoviz/tesis/datos/ap_walker.csv"); a, u = (W[W.metodo == m].nivel.to_numpy(float) for m in ("ap", "uniforme"))      # en Walker2d la mezcla de Optuna es la uniforme
    N.pon("sirve.otras.walker", 100 * a.mean() / u.mean(), "%", 0, n=len(a), seccion="17, 26", fuente="evoviz/tesis/datos/ap_walker.csv", nombre="AOS sin estado (AP) desde la uniforme y cinco mezclas sorteadas, Walker2d, como parte de la mezcla de Optuna (sin regla previa, dos máquinas)")


def lo_mejor(N, r: str) -> dict:
    """El método que más alto llega: {redes: (método, su número)}. Con 20 redes, en la comparación de las 10 peores mezclas; con 150, en la tabla de los casos.
    Si empatan (en Walker2d la mezcla de Optuna es la uniforme), se nombra la uniforme."""
    alto = lambda claves: max(((m, N[k]) for m, k in claves.items() if N[k].hay), key=lambda q: (q[1].valor, q[0] == "uniforme"))                 # noqa: E731
    return {20: alto({m: f"p10.{r}.{m}" for m in LOS6}), 150: alto({m: f"sirve.amplios.{r}.{m}" for m in ("uniforme", "optuna", "ap")})}


@numeros
def mejores(N):
    for r in LOS3:
        for k, (m, n) in lo_mejor(N, r).items():
            N.pon(f"cota.{r}.mejor.{k}", n.valor, n.unidad, 1, ic=n.ic, n=n.n, seccion=n.seccion, fuente=n.fuente, nombre=f"Lo más alto con {k} redes, {ROBOTS[r].nombre}: {METODOS[m].nombre}")


# --------------------------------------------------------------------------------------------------------------------- lo que no funcionó

ALREVES = {"p50__baja_tau": "idp", "p25__a5": "walker"}                    # los dos cambios a mitad de corrida que quedan enteros sobre el control


@numeros
def probado(N):
    for c, v, que in (("sin", 71, "AOS sin estado"), ("con", 19, "AOS con estado")):
        N.pon(f"nofun.variantes.{c}", v, "variantes", 0, fuente=PROBADO, nombre=f"Variantes de {que} probadas antes del Q-learning")
    N.pon("nofun.corridas", 32652, "corridas", 0, fuente=PROBADO, nombre="Corridas guardadas hasta el 22 de diciembre")
    N.pon("nofun.filas", len(N.csv("results/todo_lo_probado.csv")), "pruebas", 0, fuente="results/todo_lo_probado.csv", nombre="Pruebas anotadas en el inventario")
    X = {b: corridas(N, "idp", b) for b in ("premio10", "premio100", "ql", "critico", "ap")}; H = corridas(N, "hopper", "critico")
    for c, x, u, que in (("premio.poco", X["premio10"], "s", "AP con el tamaño de la red en el premio, peso menor"), ("premio.mucho", X["premio100"], "s", "AP con el tamaño de la red en el premio, peso mayor"),
                         ("ql", X["ql"], "s", "Q-learning que aprende dentro de la corrida con el premio de AP"), ("arboles.idp", X["critico"], "s", "Una versión anterior del AOS con estado (árboles)"),
                         ("arboles.hopper", H, "m", "Una versión anterior del AOS con estado (árboles)")):
        N.media(f"nofun.{c}", x, u, completa=50, fuente="results/peores10_mullo.csv", seccion="57.1" if c[:2] in ("pr", "ql") else "35.2, 35.3", nombre=f"{que}, 10 peores mezclas, {'Hopper' if u == 'm' else 'doble péndulo'}")
    C = N.csv("results/f2_confirma_xi.csv"); q = C[C.brazo.str.match("p25__|p50__")]
    N.cuenta("nofun.cambios", int((q.ic_lo > 1).sum()), len(q), seccion="27.1", fuente="results/f2_confirma_xi.csv", nombre="Cambios de mezcla a mitad de corrida que mejoran con claridad")
    for b, r in ALREVES.items():
        for c, k in (("cambio", b), ("inicio", "ini__" + b.split("__")[1])):
            f = C[(C.robot == r) & (C.brazo == k)].iloc[0]
            N.pon(f"nofun.{c}.{r}", f.razon, "×", 2, ic=(f.ic_lo, f.ic_hi), n=f.pares, seccion="27.1", fuente="results/f2_confirma_xi.csv", nombre=f"{ROBOTS[r].nombre}: la misma mezcla {'puesta a mitad de corrida' if c == 'cambio' else 'puesta desde el inicio'} / seguir igual")
    P = N.csv("evoviz/tesis/datos/cierre_probado.csv"); once = N.csv("results/f1p20_mullo.csv"); arriba = total = 0
    for r in LOS3:                                                          # 32 mezclas por robot contra seguir igual, con el mismo azar: razón de promedios, por remuestreo de semillas
        p = P[(P.prueba == "sentido") & (P.robot == r)].pivot(index="semilla", columns="brazo", values="nivel"); i = _sorteadas(len(p), 20_000); base = p["m_igual"].to_numpy()[i].mean(1)
        for b in p.columns.difference(["m_igual", "cero"]): total += 1; arriba += bordes(p[b].to_numpy()[i].mean(1) / base)[0] > 1
        o = P[(P.prueba == "operadores") & (P.robot == r) & P.brazo.str.contains("_uni")].groupby("brazo").nivel
        N.pon(f"nofun.operadores.{r}", o.mean().max(), ROBOTS[r].unidad, 1, n=10, seccion="30.3", fuente="evoviz/tesis/datos/cierre_probado.csv", nombre=f"Seis operadores nuevos repartidos parejo, la mejor de cuatro versiones, {ROBOTS[r].nombre}")
        N.media(f"nofun.once.{r}", once[(once.robot == r) & (once.arm == "ref_uniforme")].exam / ROBOTS[r].por_unidad, ROBOTS[r].unidad, completa=20, seccion="30.3", fuente="results/f1p20_mullo.csv", nombre=f"Los once operadores de siempre repartidos parejo, {ROBOTS[r].nombre}")
        s = P[(P.prueba == "paso") & (P.robot == r)]
        if len(s):
            A, B = ({m: s[s.brazo == f"{c}__{m}"].sort_values("semilla").nivel.to_numpy() for m in ("uniforme", "defecto", "pesos", "estructura")} for c in ("fino", "base"))
            k = np.random.default_rng(1).integers(0, 10, (50_000, 4, 10)); a, b_ = (np.take_along_axis(np.array(list(x.values()))[None], k, 2).mean((1, 2)) for x in (A, B))      # las mismas semillas en los dos
            N.pon(f"nofun.paso.{r}", promedio(A) / promedio(B), "×", 2, ic=bordes(a / b_), n=len(s), seccion="9", fuente="evoviz/tesis/datos/cierre_probado.csv", nombre=f"Agregar un paso chico de los pesos / no agregarlo, cuatro mezclas, {ROBOTS[r].nombre}")
    N.cuenta("nofun.sentido", arriba, total, seccion="29.1", fuente="evoviz/tesis/datos/cierre_probado.csv", nombre="Mezclas que mejoran al invertir el motor o el sentido de la marcha")
    N.pon("nofun.estado.variables", 16, "variables", 0, fuente=CUADERNO, nombre="Variables de estado que se miraron")
    for r, n in (("idp", 602), ("hopper", 556), ("walker", 531)): N.pon(f"nofun.arboles.{r}.gasto", n, "corridas", 0, fuente=METODOLOGIA, seccion="23.1", nombre=f"Corridas previas de la versión con árboles, {ROBOTS[r].nombre}")


# ------------------------------------------------------------------------------------------------------------------- diferencias y límites

@numeros
def diferencias(N):
    """Desde las 10 peores mezclas, a − b mezcla por mezcla. Contra el AOS sin estado, el Q-learning va con 97.5 %, como pide la regla."""
    for r in LOS3:
        D = {m: corridas(N, r, b) for m, b in BRAZO.items()}; D = {m: x for m, x in D.items() if sum(map(len, x.values())) >= 50}
        for a, b in (("ap", "uniforme"), ("rlqn", "ap"), ("rlqn", "uniforme")):
            nivel = 97.5 if (a, b) == ("rlqn", "ap") else 95
            N.resta(f"dif.{r}.{a}_{b}", D.get(a), D.get(b), ROBOTS[r].unidad, nivel, seccion=SECCION[r], fuente=archivos(N, r, BRAZO[a], BRAZO[b]), llega="27 de diciembre" if a not in D else "",
                    nombre=f"{METODOS[a].nombre} menos {METODOS[b].nombre}, {ROBOTS[r].nombre}" + (", intervalo de 97.5 %" if nivel != 95 else ""))
    A, L = corridas(N, "idp", "rlqn"), corridas(N, "idp", "optuna")
    N.pon("dif.idp.rlqn_optuna", promedio(A) - promedio(L), "s", 1, ic=bordes(remuestrea(A) - remuestrea(L, semilla=2)), seccion="58.3", fuente="results/peores10_mullo.csv", nombre="AOS con estado menos la mezcla de Optuna, doble péndulo (sin regla escrita antes)")


@numeros
def limites(N):
    T = N.csv("results/piloto.csv"); x = T[(T.robot == "idp") & (T.brazo == "congelar")].groupby("partida").examen.mean()
    for c, v, que in (("desde", x.min(), "al menos"), ("hasta", x.max(), "a lo más")):
        N.pon(f"lim.quieta.{c}", v, "s", 0, n=10, fuente="results/piloto.csv", seccion="36", nombre=f"No tocar la estructura, doble péndulo, media corrida, cuatro mezclas de partida: {que}")
    N.pon("lim.maquina.hopper", 0.98, "×", 2, ic=(0.92, 1.04), fuente=METODOLOGIA, seccion="58.5", nombre="Hopper: lo mismo corrido en xi / corrido en mullo")
    N.pon("lim.maquina.walker", 0.99, "×", 2, ic=(0.92, 1.06), fuente="datos_tesis/indice.csv", nombre="Walker2d: lo mismo corrido en xi / corrido en mullo, 9 pruebas ya leídas")


# Lo que dice docs/metodologia-aos.md (y, en «guion», docs/guion-fuentes.md): «python3 banco.py --comprobar» avisa si el banco da otra cosa
for clave, sec, v, *ic in (
        ("sirve.sinborrar.ap", "39.1", 6.3), ("sirve.sinborrar.uniforme", "39.1", 24.9), ("sirve.sinborrar.neat2002", "39.1", 13.1), ("sirve.sinborrar.quieta", "39.1", 34.7), ("sirve.sinborrar.medida", "39.1", 32.4),
        ("sirve.rala.ap", "39.1", 11.6), ("sirve.rala.uniforme", "39.1", 2.1), ("sirve.rala.neat2002", "39.1", 2.6), ("sirve.rala.quieta", "39.1", 0.6), ("sirve.rala.medida", "39.1", 31.0),
        ("sirve.sinborrar.tamano", "39.1", 35.0), ("sirve.rala.tamano", "39.1", 27.9), ("sirve.sinborrar.ap.fracasos", "39.1", 9), ("sirve.rala.ap.fracasos", "39.1", 8), ("sirve.peor.ap", "35.3", 89, 79, 95), ("sirve.peor.uniforme", "35.3", 46, 34, 59), ("sirve.peor.mala", "35.3", 8),
        ("sirve.amplios.idp.uniforme", "guion", 35.8), ("sirve.amplios.idp.optuna", "guion", 39.5),
        ("nofun.premio.poco", "57.1", 34.1, 32.1, 35.9), ("nofun.premio.mucho", "57.1", 34.3, 31.9, 36.0), ("nofun.ql", "57.1", 36.9), ("nofun.cambios", "27.1", 2),
        ("nofun.cambio.idp", "27.1", 1.06, 1.01, 1.11), ("nofun.cambio.walker", "27.1", 1.09, 1.01, 1.20), ("nofun.inicio.idp", "27.1", 1.03, 0.97, 1.09), ("nofun.inicio.walker", "27.1", 1.15, 0.97, 1.38),
        ("nofun.operadores.idp", "30.3", 5.4), ("nofun.operadores.hopper", "30.3", 9.0), ("nofun.operadores.walker", "30.3", 9.5), ("nofun.sentido", "29", 0), ("nofun.arboles.hopper", "35.3", 11.8),
        ("nofun.paso.idp", "cuaderno", 0.95, 0.88, 1.02), ("nofun.paso.hopper", "cuaderno", 1.01, 0.95, 1.07),
        ("dif.idp.ap_uniforme", "guion", 20.3, 13.8, 26.8), ("dif.hopper.ap_uniforme", "guion", -1.1, -2.3, 0.2), ("dif.walker.ap_uniforme", "guion", -1.3, -2.9, 0.2), ("dif.idp.rlqn_ap", "guion", 1.8, -1.3, 4.8),
        ("dif.hopper.rlqn_ap", "guion", 1.0, -0.1, 2.1), ("dif.idp.rlqn_uniforme", "guion", 22.1, 16.9, 27.3), ("dif.hopper.rlqn_uniforme", "guion", -0.1, -1.5, 1.3), ("dif.idp.rlqn_optuna", "guion", 2.6, 0.6, 4.6),
        ("cota.hopper.eleccion.desde", "guion", 0.6), ("cota.hopper.eleccion.hasta", "guion", 1.1), ("cota.idp.redes.uniforme", "guion", 22.1), ("cota.idp.redes.ap", "guion", 1.1), ("cota.hopper.sin_caer", "guion", 3.3), ("cota.walker.sin_caer", "guion", 4.1), ("cota.hopper.rapido", "guion", 1.8), ("cota.walker.rapido", "guion", 2.8),
        ("cota.hopper.redes", "guion", 3.1), ("cota.walker.redes", "guion", 2.9), ("lim.quieta.desde", "guion", 32), ("lim.quieta.hasta", "guion", 36)):
    control(sec, clave, v, *ic)
