"""Capítulo 3, Cómo se hizo: la elección del controlador, los recursos, las mezclas, Optuna, el examen y las campañas. (Robots y controlador están en numeros_metodo.py.)

    grilla.<robot>.<entrada>.<lectura>, .ganancia     el examen del par con su mejor ganancia, y cuál fue
    grilla.puntaje.<entrada>.<lectura>                el promedio, entre robots, de la parte que alcanza de lo mejor de cada uno
    grilla.diferencia, .corridas, .cuesta             cuánto le saca al segundo; cuántas corridas; qué pierde el péndulo por usar el mismo par que los demás
    gana1.<robot>.<ganancia>, gana2.<robot>.<ganancia>  el par elegido con cada ganancia: en la grilla, y en la repetición con la escala de sensores definitiva
    trial.<recursos>.<robot>.mejor, .numero, .uniforme, .estandar, .media, .superan; con recursos limitados, .guia, .azar y .guiados
    trial.repetida.<recursos>.<robot>.optuna, .uniforme, .razon
    rec.*                                             redes, generaciones y evaluaciones con recursos amplios y limitados; hijos por generación y por operador
    tasa.<mezcla>.<operador>                          los porcentajes de cada mezcla fija
    examen.*                                          cómo se mide una red
    neat.*, metq.*                                    lo que fija NEAT y lo que fija el AOS con estado, leídos de su código
    camp.*                                            cuántas corridas llevó cada campaña
"""
import re

import numpy as np

from banco import bordes, control, numeros, remuestrea
from estilo import DATOS, LOS3, ORDEN_DATOS, ROBOTS

LOS4 = (*LOS3, "ant")
ENTRADAS = {"current": "Corriente", "poisson": "Pulsos al azar", "population": "Cinco neuronas"}                       # en el orden de su puntaje
LECTURAS = {"trace50": "Contar disparos y olvidarlos en 50 ms", "count": "Contar los disparos desde la última orden", "trace20": "Contar disparos y olvidarlos en 20 ms",
            "membrane": "Mirar el voltaje", "latency": "Mirar cuánto tarda el primer disparo"}
ELEGIDO = ("current", "trace50"); GANANCIAS = (5, 7, 10, 14, 20, 28, 40, 57, 80, 113)


# --------------------------------------------------------------------------------------------------------------------- la grilla del controlador

def lee_grilla(N):
    """Las corridas de la grilla, con su examen en segundos o metros. Las cuatro que se corrieron en los dos servidores valen las de xi, como fijó la regla."""
    d = N.csv("results/p0_runs_*.csv").sort_values("machine", ascending=False, kind="stable").drop_duplicates(["robot", "encoder", "decoder", "gain", "seed"])
    return d.assign(examen=d.exam / d.robot.map({r: ROBOTS[r].por_unidad for r in LOS4}))


@numeros
def grilla(N):
    d = lee_grilla(N); meta = dict(seccion="fenotipo, 6 y 12", fuente="results/p0_runs_xi.csv, results/p0_runs_mullo.csv")
    G = {k: g.examen.to_numpy() for k, g in d.groupby(["robot", "encoder", "decoder", "gain"])}; pares = [(e, l) for e in ENTRADAS for l in LECTURAS]
    rng, B = np.random.default_rng(1), 5000                                        # cada remuestreo vuelve a elegir la mejor ganancia y el mejor par de cada robot
    P, PB = {}, {}
    for r in LOS4:
        m, mb, mejor = {}, {}, {}
        for e, l in pares:
            gs = [g for g in GANANCIAS if (r, e, l, g) in G]
            if not gs: continue
            medias = [G[r, e, l, g].mean() for g in gs]; k = int(np.argmax(medias)); m[e, l], mejor[e, l] = medias[k], gs[k]
            mb[e, l] = np.max([G[r, e, l, g][rng.integers(0, len(G[r, e, l, g]), (B, len(G[r, e, l, g])))].mean(1) for g in gs], axis=0)
        alto, altob = max(m.values()), np.max(list(mb.values()), axis=0)
        for p in m:
            x = G[(r, *p, mejor[p])]; clave = f"grilla.{r}.{p[0]}.{p[1]}"
            N.pon(clave, m[p], ROBOTS[r].unidad, 1, ic=bordes(remuestrea(list(x))), n=len(x), **meta); N.pon(f"{clave}.ganancia", mejor[p], "", 0, **meta)
            P.setdefault(p, []).append(m[p] / alto); PB.setdefault(p, []).append(mb[p] / altob)
    for p in P: N.pon(f"grilla.puntaje.{p[0]}.{p[1]}", np.mean(P[p]), "", 2, ic=bordes(np.mean(PB[p], axis=0)), n=len(P[p]), **meta)
    orden = sorted((p for p in P if len(P[p]) == 4), key=lambda p: -np.mean(P[p])); a, b = orden[:2]                    # sólo compiten los pares que se corrieron en los cuatro robots
    assert a == ELEGIDO, a
    N.pon("grilla.diferencia", np.mean(P[a]) - np.mean(P[b]), "", 2, ic=bordes(np.mean(PB[a], axis=0) - np.mean(PB[b], axis=0)), nombre="Cuánto le saca el par elegido al segundo, en puntaje", **meta)
    N.pon("grilla.corridas", len(d), "corridas", 0, nombre="Corridas para elegir el controlador", **meta); N.pon("grilla.pares", len(pares), "pares", 0)
    N.pon("grilla.cuesta", 100 * (1 - P[a][0]), "%", 0, nombre="Lo que pierde el doble péndulo por usar el mismo par que los demás", **meta)
    N.pon("grilla.otros", max(np.mean(P[p]) for p in P if p != a), "", 2)           # el mejor puntaje de los demás, contando los que no se corrieron en Ant


@numeros
def ganancias(N):
    """El par elegido con cada ganancia. gana1: en la grilla; gana2: repetido con la escala de sensores definitiva, con tres ganancias vecinas."""
    d = lee_grilla(N); d = d[(d.encoder == ELEGIDO[0]) & (d.decoder == ELEGIDO[1])]
    v = N.csv("results/p0v2_runs_mullo.csv"); v = v.assign(examen=v.exam / v.robot.map({r: ROBOTS[r].por_unidad for r in LOS4})); N.pon("gana2.corridas", len(v), "corridas", 0)
    for r in LOS4:
        for g in GANANCIAS: N.media(f"gana1.{r}.{g}", list(d[(d.robot == r) & (d.gain == g)].examen), ROBOTS[r].unidad, completa=20, seccion="fenotipo, 12", fuente="results/p0_runs_xi.csv, results/p0_runs_mullo.csv")
        for g in sorted(v[v.robot == r].gain.unique()):
            N.media(f"gana2.{r}.{g}", list(v[(v.robot == r) & (v.gain == g)].examen), ROBOTS[r].unidad, completa=20, seccion="fenotipo, 12", fuente="results/p0v2_runs_mullo.csv")


control("fenotipo 12", "grilla.puntaje.current.trace50", 0.966, 0.93, 1.00)
control("fenotipo 12", "grilla.puntaje.current.count", 0.637)
control("fenotipo 12", "grilla.diferencia", 0.329, 0.28, 0.38)
for _r, _g, _x in (("idp", 28, 27.9), ("hopper", 40, 10.9), ("walker", 57, 9.5), ("ant", 14, 47.1)): control("fenotipo 12", f"gana2.{_r}.{_g}", _x)


# --------------------------------------------------------------------------------------------------------------------------------- los recursos

RECURSOS = {"amplios": (150, 1000), "limitados": (20, 7500)}


@numeros
def recursos(N):
    """rec.<recursos>.redes, .generaciones, .hijos, .por_operador, .total, .ventana; rec.evaluaciones. Los hijos se contaron en las corridas con la mezcla uniforme."""
    d = N.csv("evoviz/tesis/datos/hijos.csv"); meta = dict(fuente="ops.csv de las corridas con la mezcla uniforme", seccion="15")
    for q, (redes, gens) in RECURSOS.items():
        x = d[d.recursos == q]; assert set(x.redes) == {redes} and set(x.generaciones) == {gens}
        por = x.hijos / x.generaciones
        N.pon(f"rec.{q}.redes", redes, "redes", 0); N.pon(f"rec.{q}.generaciones", gens, "generaciones", 0)
        N.pon(f"rec.{q}.hijos", por.mean(), "hijos", 0, n=len(x), nombre=f"Hijos por generación, recursos {q}", **meta)
        N.pon(f"rec.{q}.por_operador", por.mean() / 11, "hijos", 0 if redes == 150 else 1, n=len(x), nombre=f"Hijos por operador y generación con la mezcla uniforme, recursos {q}", **meta)
        N.pon(f"rec.{q}.total", x.hijos.mean(), "hijos", 0, n=len(x), nombre=f"Hijos en toda la corrida, recursos {q}", **meta)
        N.pon(f"rec.{q}.ventana", 300 / (por.mean() / 11), "generaciones", 0, nombre=f"Lo que tarda un operador en juntar 300 hijos, recursos {q}", **meta)
    N.pon("rec.evaluaciones", 150 * 1000, "evaluaciones", 0, nombre="Evaluaciones de una corrida")


# ------------------------------------------------------------------------------------------------------------------------------ mezclas y Optuna

ESTANDAR = (0.50, 0.10, 0.12, 0.05, 0.03, 0.04, 0.05, 0.05, 0.03, 0.02, 0.01)       # las del programa: makeOperatorPortfolio en src/operators.cpp, y el trial 0 de cada Optuna
ARCHIVO = {"limitados": "optuna20", "amplios": "optuna2"}
COLUMNAS = ["flip" if o == "flip_polarity" else o for o in ORDEN_DATOS]             # como se llaman en esos archivos


def lee_trials(N, q: str, r: str):
    """Los 30 trials en el orden en que se corrieron, con su resultado en segundos o metros. El primero son las tasas estándar y el segundo la mezcla uniforme."""
    d = N.csv(f"results/{ARCHIVO[q]}_{r}.csv").sort_values("trial"); assert len(d) == 30 and list(d.trial) == list(range(30))
    T = d[COLUMNAS].to_numpy(); assert np.allclose(T[0], ESTANDAR, atol=2e-3) and np.allclose(T[1], 1 / 11, atol=2e-3), (q, r)
    return d.assign(numero=d.trial + 1, x=d.value / ROBOTS[r].por_unidad)


@numeros
def trials(N):
    for q in ARCHIVO:
        for r in LOS3:
            d = lee_trials(N, q, r); k = f"trial.{q}.{r}"; i = d.x.idxmax(); u = ROBOTS[r].unidad; meta = dict(seccion="8 y 15", n=3)
            N.pon(f"{k}.mejor", d.x[i], u, 1, nombre=f"El mejor trial de Optuna, {ROBOTS[r].nombre}, recursos {q}", **meta); N.pon(f"{k}.numero", d.numero[i], "", 0)
            N.pon(f"{k}.estandar", d.x.iloc[0], u, 1, **meta); N.pon(f"{k}.uniforme", d.x.iloc[1], u, 1, **meta)
            N.pon(f"{k}.peor", d.x.min(), u, 1, **meta); N.pon(f"{k}.media", d.x.mean(), u, 1); N.cuenta(f"{k}.superan", int((d.x > d.x.iloc[1] + 1e-9).sum()), 28)
    N.pon("trial.corridas", 90, "corridas", 0, nombre="Lo que gasta Optuna en cada robot"); N.pon("trial.cuantos", 30, "trials", 0)


@numeros
def guiados(N):
    """trial.limitados.<robot>.guia, .azar y .guiados: desde qué trial Optuna usa los resultados anteriores, y el promedio de antes y de después. Las sorteadas salen de la misma semilla: son iguales en los tres robots."""
    for q in ARCHIVO:
        M = {r: lee_trials(N, q, r) for r in LOS3}; igual = lambda a, b: np.isclose(M[a][COLUMNAS], M[b][COLUMNAS], atol=1e-6).all(1)                    # noqa: E731
        for r in LOS3:
            az = np.any([igual(r, o) for o in LOS3 if o != r], axis=0); n = int(az.sum()); assert az[:n].all(), (q, r)               # primero todas las sorteadas y después las guiadas
            if q == "amplios": assert n == 30, r; continue                         # ninguna llegó a usar un resultado: fueron 30 mezclas al azar, las mismas en los tres
            x = M[r].x.to_numpy(); k = f"trial.{q}.{r}"; N.pon(f"{k}.guia", n + 1, "", 0, nombre=f"Primer trial que Optuna propuso con lo que ya había visto, {ROBOTS[r].nombre}")
            N.pon(f"{k}.azar", x[4:n].mean(), ROBOTS[r].unidad, 1, n=n - 4); N.pon(f"{k}.guiados", x[n:].mean(), ROBOTS[r].unidad, 1, n=30 - n)              # los cuatro primeros estaban fijados


@numeros
def repetidas(N):
    """La mezcla que eligió Optuna, corrida otra vez con semillas nuevas: media corrida con recursos limitados (40 semillas) y corrida entera con amplios (20)."""
    d = N.csv("results/azar100_examenes.csv")
    for r in LOS3:
        x = d[(d.robot == r) & d.mezcla.isin(["optuna", "uniforme"])]; u = ROBOTS[r].unidad
        for m in ("optuna", "uniforme"):
            v = x[x.mezcla == m].examen_m
            if len(v): N.media(f"trial.repetida.limitados.{r}.{m}", list(v), u, completa=40, seccion="34", nombre=f"Mezcla {'de Optuna' if m == 'optuna' else 'uniforme'} repetida con 40 semillas, media corrida, {ROBOTS[r].nombre}")
    e = N.csv("results/examenes_xi.csv"); e = e[e.semilla.between(101, 120)]; rng = np.random.default_rng(1)
    for r in LOS3:                                                                  # corridas enteras, 1000 generaciones; las dos mezclas con las mismas 20 semillas
        x = e[(e.carpeta == f"F0_casos_{r}") & e.brazo.isin(["caso1", "caso2v2"])].pivot(index="semilla", columns="brazo", values="examen") / ROBOTS[r].por_unidad; assert len(x) == 20 and x.notna().all().all()
        a, b = x.caso2v2.to_numpy(), x.caso1.to_numpy(); i = rng.integers(0, 20, (20_000, 20)); meta = dict(seccion="8", fuente="results/examenes_xi.csv")
        N.media(f"trial.repetida.amplios.{r}.optuna", list(a), ROBOTS[r].unidad, **meta); N.media(f"trial.repetida.amplios.{r}.uniforme", list(b), ROBOTS[r].unidad, **meta)
        N.pon(f"trial.repetida.amplios.{r}.razon", a.mean() / b.mean(), "×", 2, ic=bordes(a[i].mean(1) / b[i].mean(1)), n=20, nombre=f"Mezcla de Optuna sobre la uniforme, recursos amplios, {ROBOTS[r].nombre}", **meta)


for _r, _x in (("idp", 41.4), ("hopper", 14.9), ("walker", 12.8)): control("15", f"trial.limitados.{_r}.mejor", _x)


MEZCLAS = {"idp_limitados": "idp_optuna20", "hopper_limitados": "hopper_optuna20", "walker_limitados": "walker_optuna20",
           "idp_amplios": "idp_optuna2", "hopper_amplios": "hopper_optuna2", "walker_amplios": "walker_optuna2"}


@numeros
def tasas(N):
    """tasa.<estandar|uniforme|idp_limitados|…>.<operador>, en porcentaje."""
    M = {"estandar": ESTANDAR, "uniforme": [1 / 11] * 11} | {k: [float(x) for x in re.split(r"[,\s]+", N.texto(f"data/rates/{f}.txt").strip())] for k, f in MEZCLAS.items()}
    for m, v in M.items():
        assert len(v) == 11 and abs(sum(v) - 1) < 2e-3, m
        for o, x in zip(ORDEN_DATOS, v): N.pon(f"tasa.{m}.{o}", 100 * x / sum(v), "%", 0 if x >= 0.0095 else 1, fuente=f"data/rates/{MEZCLAS[m]}.txt" if m in MEZCLAS else "src/operators.cpp")


# ------------------------------------------------------------------------------------------------------------------------------------- el examen

@numeros
def examen(N):
    """examen.ejemplo.*: un campeón del doble péndulo, con los episodios con que se eligió y los de su examen. examen.<recursos>.<robot>.elegir y .examen: cuánto infla medir con los mismos episodios."""
    J = N.json("evoviz/tesis/datos/examen_ejemplo.json"); u = ROBOTS["idp"].por_unidad; X = np.array(J["examen"]) / u; E = np.array(J["eligieron"]) / u; meta = dict(fuente=J["de"])
    N.pon("examen.ejemplo.elegir", E.mean(), "s", 1, n=4, nombre="El campeón del ejemplo: los 4 episodios con que se eligió", **meta); N.pon("examen.ejemplo.examen", X.mean(), "s", 1, n=100, nombre="El campeón del ejemplo: su examen", **meta)
    N.cuenta("examen.ejemplo.completos", int((X > 49.9).sum()), 100); N.cuenta("examen.ejemplo.pronto", int((X < 5).sum()), 100); N.pon("examen.ejemplo.generacion", J["generacion"], "", 0)
    d = N.csv("evoviz/tesis/datos/elegido.csv")
    for (q, r), x in d.groupby(["recursos", "robot"]):
        N.media(f"examen.{q}.{r}.elegir", list(x.al_elegir), ROBOTS[r].unidad, fuente="generalization.txt, train_fitness"); N.media(f"examen.{q}.{r}.examen", list(x.examen), ROBOTS[r].unidad, fuente="generalization.txt, test_mean")


# --------------------------------------------------------------------------------------------------------------- lo que fijan NEAT y cada método

PARAMETROS = {                                                                      # neat.<clave>: el nombre en config.hpp, por cuánto se multiplica, unidad, decimales y nombre
    "cruce": ("crossover_prob", 100, "%", 0, "Hijos a los que se les buscan dos padres"), "padres": ("survival_fraction", 100, "%", 0, "Parte de cada especie que puede tener hijos"),
    "elite": ("elitism_min_size", 1, "redes", 0, "Desde qué tamaño una especie conserva a su mejor red"), "estanca": ("stagnation_gens", 1, "generaciones", 0, "Sin mejorar, hasta que se elimina una especie"),
    "entre": ("interspecies_prob", 100, "%", 0, "Cruces entre especies distintas"), "c.excedentes": ("compat_excess", 1, "", 0, ""), "c.disjuntos": ("compat_disjoint", 1, "", 0, ""),
    "c.pesos": ("compat_weight", 1, "", 1, ""), "c.tipos": ("compat_neuron", 1, "", 1, ""), "umbral": ("compat_threshold", 1, "", 0, "Distancia desde la que dos redes son de especies distintas"),
    "umbral.paso": ("compat_adjust_step", 1, "", 1, ""), "peso.max": ("w_max", 1, "", 0, "Peso máximo"), "peso.inicial": ("w_init_max", 1, "", 0, "Peso máximo de una conexión nueva"),
    "peso.cambio": ("w_sigma", 1, "", 0, "Desvío del cambio de un peso"), "peso.parte": ("perturb_fraction", 100, "%", 0, "Conexiones que cambia «perturbar pesos»"), "excita": ("p_excitatory", 100, "%", 0, "Conexiones nuevas que excitan"),
    "base.min": ("i_offset_min", 1, "", 0, ""), "base.max": ("i_offset_max", 1, "", 0, ""), "base.cambio": ("i_offset_sigma", 1, "", 0, "Desvío del cambio de la corriente base"),
    "tau.min": ("tau_min", 1, "ms", 0, ""), "tau.max": ("tau_max", 1, "ms", 0, ""), "tau.cambio": ("tau_log_sigma", 1, "", 1, "Desvío del logaritmo del factor que cambia la constante de tiempo"),
    "intentos": ("max_operator_tries", 1, "intentos", 0, "Operadores que se sortean antes de dejar al hijo sin cambio"), "especies.amplios": ("target_species", 1, "especies", 0, "Especies que se buscan, recursos amplios")}


@numeros
def neat(N):
    s, f = N.texto("include/neat/config.hpp"), N.texto("fenotipo_congelado.sh"); lee = lambda patron, donde: float(re.search(patron, donde).group(1))      # noqa: E731
    for k, (campo, por, u, dec, nombre) in PARAMETROS.items(): N.pon(f"neat.{k}", por * lee(rf"\b{campo}\s*=\s*(-?[\d.]+)", s), u, dec, nombre=nombre, fuente="include/neat/config.hpp")
    N.pon("neat.apagada", 100 * lee(r"keep_disabled\(([\d.]+)\)", N.texto("src/genome.cpp")), "%", 0, nombre="Cruces en que sigue apagada una conexión que un padre tenía apagada", fuente="src/genome.cpp")
    N.pon("neat.especies.limitados", lee(r'limitados\) POB="--target-species (\d+)', N.texto("scripts_ciclo.sh")), "especies", 0, nombre="Especies que se buscan, recursos limitados", fuente="scripts_ciclo.sh")
    for k, opcion, u in (("ocultas", "max-hidden", "neuronas"), ("episodios", "episodes", "episodios"), ("examen", "test-episodes", "episodios")): N.pon(f"neat.{k}", lee(rf"--{opcion} (\d+)", f), u, 0, fuente="fenotipo_congelado.sh")
    if DATOS.exists():                                                             # lo que anotó una corrida de cada clase tiene que decir lo mismo
        for c, redes in (("mullo/F1P20_idp/mjidp/ref_uniforme/s701", 20), ("xi/F0_casos_idp/mjidp/caso1/s101", 150)):
            d = dict(l.split("=", 1) for l in N.texto(f"datos_tesis/corridas/{c}/config.txt").split("\n") if "=" in l)
            assert (int(d["pop_size"]), 100 * float(d["crossover_prob"]), int(d["max_hidden"]), int(d["episodes_per_eval"]), int(d["test_episodes"])) == (redes, *(N[f"neat.{k}"].valor for k in ("cruce", "ocultas", "episodios", "examen"))), c


@numeros
def aprendizaje(N):
    """metq.*: cómo decide el Q-learning tabular, leído del programa que lo entrena."""
    a, b = N.texto("analysis/rl_pasos.py"), N.texto("analysis/rl_aos.py"); n = lambda patron, donde=a: [float(x) for x in re.search(patron, donde).groups()]              # noqa: E731
    n1, n2, c1, c2, tramos, gamma = n(r"\[([\d.]+), ([\d.]+)\], \[([\d.]+), ([\d.]+)\], (\d+), ([\d.]+), [\d.]+, [\d.]+\n"); parte, resto = n(r'"([\d.]+)" if i == a else "([\d.]+)"'); cada, = n(r"# te: (\d+)")
    for k, v, u, dec in (("n1", n1, "", 2), ("n2", n2, "", 0), ("c1", c1, "", 1), ("c2", c2, "", 1), ("tramos", tramos, "tramos", 0), ("descuento", gamma, "", 2), ("parte", 100 * parte, "%", 0), ("resto", 100 * resto, "%", 0),
                         ("cada", cada, "generaciones", 0), ("tanda", n(r"TANDA = (\d+)", b)[0], "medias corridas", 0)): N.pon(f"metq.{k}", v, u, dec, fuente="analysis/rl_pasos.py", seccion="58.2")


# --------------------------------------------------------------------------------------------------------------------------------- las campañas

CAMPANAS = {                                                                        # camp.<clave>: los nombres que se juntan en campanas.csv, o el archivo de diciembre que trae una fila por corrida
    "control": ("Grilla de controladores", "Controlador elegido"), "config": ("Configuraciones de NEAT",), "optuna": ("Optuna con recursos amplios", "Optuna con recursos limitados"), "afinada": ("Recursos amplios: uniforme y afinada",),
    "sorteadas": ("Recursos amplios: aleatorias", "Recursos limitados: aleatorias", "Recursos limitados: AOS sin estado"), "busqueda": ("Búsqueda con recursos amplios", "Búsqueda con recursos limitados"),
    "arboles": ("Recursos amplios", "Recursos limitados"), "ramas": ("29 mezclas desde el 25 % y el 50 %", "Confirmación de las ramas"), "tarea": ("La tarea cambia",), "seis": ("Seis operadores en vez de once",),
    "poblacion": "results/escalera_examenes.csv", "cien": "results/azar100_examenes.csv", "peores": "results/peores10_*.csv", "tamano": "results/tamano.csv", "malconf": "results/malconf.csv"}


@numeros
def campanas(N):
    d = N.csv("evoviz/tesis/datos/campanas.csv")
    for k, de in CAMPANAS.items():
        if isinstance(de, tuple):
            x = d[d["campaña"].isin(de)]; assert set(x["campaña"]) == set(de), (k, de); n = x.corridas.sum()
        else: n = len(N.csv(de, comment="#")) if k == "poblacion" else len(N.csv(de))
        N.pon(f"camp.{k}", int(n), "corridas", 0, fuente="datos_tesis/indice.csv" if isinstance(de, tuple) else de)
    N.pon("camp.octubre", int(d[d.seccion.str.startswith("Antes")].corridas.sum()), "corridas", 0, fuente="datos_tesis/indice.csv"); N.pon("camp.indice", int(d.corridas.sum()), "corridas", 0, nombre="Corridas guardadas en datos_tesis", fuente="datos_tesis/indice.csv")
    N.pon("camp.fuera", int(N["camp.indice"].valor - N["camp.octubre"].valor - sum(N[f"camp.{k}"].valor for k, de in CAMPANAS.items() if isinstance(de, tuple))), "corridas", 0, nombre="Corridas guardadas en datos_tesis que no entran en la tabla de campañas", fuente="datos_tesis/indice.csv")
    entrena = [N[f"gasto.{r}.rlqn"].valor for r in LOS3]                              # Walker2d entra cuando está su tabla definitiva
    N.pon("camp.entrena", sum(x or 0 for x in entrena), "medias corridas", 0, nombre="Entrenamiento del AOS con estado, " + ("los tres robots" if all(entrena) else "doble péndulo y Hopper"), fuente="docs/metodologia-aos.md", seccion="58.2")
    suma = sum(N[f"camp.{k}"].valor for k in (*CAMPANAS, "octubre", "entrena")); N.pon("camp.tabla", int(suma), "corridas", 0, nombre="Corridas de las campañas grandes, contando cada media corrida como una")
    N.pon("camp.tabla.cuantas", len(CAMPANAS) + 2, "campañas", 0); N.pon("camp.control.parte", 100 * N["camp.control"].valor / suma, "%", 0, nombre="Parte de las corridas que se fue en elegir el controlador")
