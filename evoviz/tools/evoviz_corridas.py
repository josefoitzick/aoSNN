"""Nombres legibles de las campañas y de sus brazos, y la lista «Todas las corridas» de la Biblioteca de evoviz (evoviz/numeros/corridas.json).
No se llama solo: lo usa evoviz_datos.py. Para que una campaña nueva salga con nombre: agregar una regla en CAMPANAS."""
import collections, json, os, re, time
import numpy as np

# Secciones de la tesis, en el orden en que se cuenta
SECCIONES = [
    ("0.1", "Fase 0 · El controlador", "Codificador, lector y ganancia de la red de Izhikevich"),
    ("0.2", "Fase 0 · Las mezclas afinadas", "Optuna afina una mezcla fija para cada robot"),
    ("0.3", "Fase 0 · ¿Importa la mezcla?", "Cuándo cambia el resultado según la mezcla, y por qué"),
    ("1.1", "La tabla: mezcla fija y AOS sin estado", "Los tres casos, con recursos amplios y limitados"),
    ("1.2", "Fase 1 · Elegir el AOS sin estado", "Las búsquedas que terminaron en AP"),
    ("2.1", "Fase 2 · AOS con estado", "El crítico y las ideas que se probaron antes"),
    ("2.2", "Fase 2 · ¿Conviene cambiar la mezcla?", "Ramas desde la mitad de una corrida, cambios de tarea y otros operadores"),
    ("3.1", "Antes de la tesis final: robots", "Sondas de noviembre con MuJoCo"),
    ("3.2", "Antes de la tesis final: tareas clásicas", "Doble poste, carro con ruido, alunizaje"),
]
# (patrón de la carpeta, sección, nombre, qué se probó). Vale la primera que calza; sección None = no son resultados
CAMPANAS = [
    (r"smoke", None, "", ""), (r"^_respaldo", None, "", ""),
    (r"^P0v2_", "0.1", "Controlador elegido", "El controlador de toda la tesis (corriente + traza de 50 ms), con la calibración final de los sensores y tres ganancias por robot."),
    (r"^P0_", "0.1", "Grilla de controladores", "3 codificadores × 5 lectores × 10 ganancias en el doble péndulo, Hopper y Walker2d; en Ant, la corriente completa y sólo una muestra de los otros dos. Con NEAT clásico. De aquí salió el controlador de toda la tesis."),
    (r"^F1_piloto_", "0.1", "Cuántas generaciones", "Piloto a 600 generaciones para fijar el presupuesto."),
    (r"^CAL_", "0.1", "Calibración de los sensores", "Campeones con que se midió el rango que usa cada sensor."),
    (r"^_piloto_v0$", "0.1", "Piloto de la grilla", "Primera grilla (7 al 9 de noviembre). No se reporta: sirvió para calibrar los sensores."),
    (r"^F0_optuna2_", "0.2", "Optuna con recursos amplios", "150 redes: 30 mezclas × 3 semillas por robot, a 500 generaciones (la mitad que en la tabla). La que más rindió es la «mezcla afinada» de los recursos amplios."),
    (r"^F0_optuna20_", "0.2", "Optuna con recursos limitados", "20 redes: 30 mezclas × 3 semillas por robot, a 3750 generaciones (la mitad que en la tabla). La que más rindió es la «mezcla afinada» de los recursos limitados. En Ant sigue corriendo."),
    (r"^F1_optuna_", "0.2", "Primer Optuna (se rehízo)", "100 mezclas por robot a 300 generaciones. Se rehízo porque repetía las mismas semillas."),
    (r"^S0_sens_", "0.3", "Configuraciones de NEAT", "Cuatro mezclas fijas en varias configuraciones de NEAT: con operador de pesos fino, sin cruce, con poblaciones chicas."),
    (r"^H20_nodos_", "0.3", "Quitar operadores en el péndulo", "La mezcla uniforme sin cada uno de los operadores de neuronas, y sin los tres, con 20 redes."),
    (r"^H20_tope_", "0.3", "Tope al tamaño de la red", "Uniforme y por defecto con 16 neuronas ocultas como máximo, en el péndulo con 20 redes."),
    (r"^H20_ventana", "0.3", "Ventana del controlador", "¿Depende de cada cuánto decide la red? Hopper a 50 ms y péndulo a 8 ms, con 20 redes."),
    (r"^H20_bono_", "0.3", "Premio por mantenerse de pie", "Hopper y Walker2d con la recompensa por defecto, con 20 redes."),
    (r"^S0_genea_", "0.3", "Mezcla según la genealogía", "Mezcla sacada de los ancestros del campeón contra la uniforme, en el péndulo."),
    (r"^(P0P_|P0Pdiag_|S0P_)", "0.3", "Robots sin velocidades", "La red no recibe las velocidades. Se descartó porque no es la tarea de la librería."),
    (r"^F0_casos_", "1.1", "Recursos amplios: uniforme y afinada", "150 redes × 1000 generaciones. Cada mezcla, fija y como partida del AOS sin estado. En Ant hay además corridas que quedaron en 300 generaciones: van aparte."),
    (r"^C3P150_", "1.1", "Recursos amplios: aleatorias", "150 redes × 1000 generaciones. Cinco mezclas sorteadas al azar, fijas y como partida del AOS sin estado.{ant:C3P150_ant}"),
    (r"^F1N_(idp|hopper|walker|ant)$", "1.1", "Recursos limitados: AOS sin estado", "20 redes × 7500 generaciones. El AOS sin estado desde cada partida (siete; seis en Walker2d, donde la afinada es la uniforme, y por ahora en Ant), con la uniforme y la afinada fijas de la misma tanda.{ant:F1N_ant}"),
    (r"^C3P20_", "1.1", "Recursos limitados: aleatorias", "20 redes × 7500 generaciones. Las cinco mezclas al azar fijas, y con el AOS sin estado anterior (MW).{ant:C3P20_ant}"),
    (r"^F1B_", "1.2", "Búsqueda con recursos amplios", "37 configuraciones de nueve métodos de AOS sin estado, todas desde la mezcla uniforme, con 150 redes."),
    (r"^F1P20_", "1.2", "Búsqueda con recursos limitados", "Las mismas 37 configuraciones con 20 redes, y las mezclas fijas de referencia. MW (rango y linaje, η 2), la uniforme y la afinada suman además las corridas de la confirmación en xi."),
    (r"^F1R_", "1.2", "Partir de una mezcla mala", "Cinco AOS sin estado desde dos mezclas malas: ¿se recuperan?"),
    (r"^F1Npiloto", "1.2", "Pilotos de crédito pareado", "AOS sin estado que compara a cada hijo con su padre en los mismos episodios."),
    (r"^F1_metodos_", "1.2", "Primera prueba de métodos", "Ocho métodos de AOS sin estado (FRRMAB con dos ajustes) a 300 generaciones, contra la uniforme y la mezcla por defecto de NEAT."),
    (r"^F1_palancas_", "1.2", "Ajustes de cada método", "Agresividad, crédito y memoria de cuatro métodos, a 300 generaciones."),
    (r"^F1_larg", "1.2", "Corridas largas", "Primeras corridas a 1000 y 1500 generaciones (quedaron a medias)."),
    (r"^F2P20_", "2.1", "Recursos limitados", "20 redes × 7500 generaciones. El AOS con estado (crítico) desde cinco partidas, y las ideas que se probaron antes."),
    (r"^F2P150_", "2.1", "Recursos amplios", "150 redes × 1000 generaciones. El AOS con estado (crítico) desde cinco partidas, y las ideas que se probaron antes."),
    (r"^F2C_", "2.2", "Confirmación de las ramas", "Los cambios de mezcla que parecían mejores, repetidos con 20 semillas nuevas; y las mismas mezclas usadas desde el inicio."),
    (r"^F2R_", "2.2", "29 mezclas desde el 25 % y el 50 %", "Desde la misma población, al 25 % y al 50 % de la corrida, se sigue con 29 mezclas distintas."),
    (r"^F3_", "2.2", "La tarea cambia", "Caminar hacia atrás, motor invertido o menos gravedad desde la mitad de la corrida: ¿pide otra mezcla? Se examina la red elegida en la tarea nueva."),
    (r"^F4_", "2.2", "Seis operadores en vez de once", "Operadores más distintos entre sí, para que elegir importe más."),
    (r"^(mjidp|I_mjidp|K_|lever_fs|imax_w200|O_idp|M_mjidp|L_|X_mjidp|X_K)", "3.1", "Doble péndulo: primeras pruebas", "El doble péndulo de MuJoCo antes de fijar el controlador."),
    (r"^(A_ant|B_|D_|M_|N_|O_|W_|G_|H2_|imax40_|X_)", "3.1", "Ganancia, sensores y lectores", "Ganancia de entrada, normalización de los sensores y lectores, en todos los robots que se probaban entonces."),
    (r"^(top3_|hopper_probe|walker_probe|I_halfcheetah|I_ip|ip_|reacher_|P_pusher)", "3.1", "Búsqueda de robots", "Péndulo simple, Swimmer, HalfCheetah, Reacher: por qué se quedaron cuatro robots."),
    (r"^(dmc_|J_dmc)", "3.1", "Tareas de DeepMind Control", "Carro, masa puntual, brazo y pelota en la copa."),
    (r"^(dpole|H_dpole|I_dpole|lever_gruau|lever_pop)", "3.2", "Doble poste sin velocidades", "La tarea clásica de NEAT: ventana, lectores, tope de red y episodios nuevos."),
    (r"^(npcp|H_npcp)", "3.2", "Carro con ruido", "Equilibrar un poste viendo sólo la posición, con ruido (POPGym)."),
    (r"^long", "3.2", "Corridas largas", "Doble poste y repetir cartas (POPGym) a 1500 generaciones; doble poste y carro con ruido a 5000 (carpetas long10k)."),
    (r"^(lunar|pomdp|round)", "3.2", "Alunizaje y otras", "LunarLander, péndulo simple y otras tareas de POPGym."),
]
OPER = dict(perturb_w="perturbar pesos", reassign_w="reasignar un peso", add_conn="agregar conexión", add_node="agregar neurona", toggle="activar/desactivar", flip="invertir signo", flip_polarity="invertir signo",
            neuron_type="cambiar tipo", i_offset="corriente base", tau="constante tau", del_conn="borrar conexión", del_node="borrar neurona")
MEZCLA = dict(uniforme="Uniforme", defecto="Por defecto de NEAT", pesos="Cargada a pesos", estructura="Cargada a estructura", optuna20="Afinada", uni="uniforme", opt="afinada", **{f"a{k}": f"aleatoria {k}" for k in range(1, 6)})
LECTOR = dict(count="conteo", trace20="traza 20 ms", trace50="traza 50 ms", trace100="traza 100 ms", trace="traza", membrane="membrana", latency="latencia")
CODIF = dict(current="Corriente", poisson="Poisson", population="Poblacional")
METODO = dict(mw="MW", ap="AP", pm="PM", ucb="UCB", frrmab="FRRMAB", aucmab="AUC-MAB", faucmab="F-AUC-MAB", dyts="DYTS", recpm="RecPM", ppm="PPM pareado", ppme="PPM pareado, exponencial", ppmed="PPM pareado, crédito tardío")
CREDITO = dict(raw="mejora directa", rank="rango", ranklin="rango y linaje", ext="valor extremo", rankcen="rango y linaje centrado", champ="contra el campeón")
LETRA = dict(e="η", b="β", p="mínimo", c="C", w="ventana", g="γ")
CONFIG = dict(base="base", fino="operador fino", sincruce="sin cruce", fino_sincruce="operador fino y sin cruce", pob50="50 redes", pob30="30 redes", cruce05="cruce 0.5")
ROBOT = {"mjidp": "Doble péndulo", "mjhopper": "Hopper", "mjwalker": "Walker2d", "mjant": "Ant", "mjhalfcheetah": "HalfCheetah", "mjswimmer": "Swimmer", "mjip": "Péndulo simple", "mjreacher": "Reacher", "mjpusher": "Pusher", "dmc_cartpole": "Carro (DeepMind)",
         "dmc_pointmass": "Masa puntual", "dmc_reacher": "Brazo (DeepMind)", "dmc_ballincup": "Pelota en la copa", "dpole": "Doble poste", "popgym_npcp1": "Carro, ruido 0.1", "popgym_npcp2": "Carro, ruido 0.2", "popgym_rp4": "Repetir cartas",
         "popgym_vocp": "Carro sin posición", "popgym_bandit": "Bandido", "lunar_wind": "Alunizaje con viento", "lunar": "Alunizaje", "pendulum": "Péndulo (rl-tools)"}
ORDEN = ["Doble péndulo", "Hopper", "Walker2d", "Ant"]; SIN = " (sin examen)"
CAMBIO = {"_bk": "hacia atrás", "_inv": "motor invertido", "_gv17": "gravedad de la Luna", "_gv40": "gravedad de Marte", "_sl30": "subida de 3°", "_sl50": "subida de 5°", "_sl80": "subida de 8°"}


def campana(carpeta):
    """(sección, nombre, qué se probó) de una carpeta de campaña; sección None si no son resultados."""
    for pat, sec, nombre, que in CAMPANAS:
        if re.search(pat, carpeta):
            return sec, nombre, que
    return "3.1", "Sin clasificar", ""


def detalle(que, filas):
    """Completa «{ant:CARPETA}» con lo que va de Ant en esa carpeta, o lo quita si ya están las 10 semillas de cada brazo."""
    m = re.search(r"\{ant:(\w+)\}", que)
    if not m:
        return que
    n = collections.Counter(f["brazo"] for f in filas if f["carpeta"] == m[1]); a, b = (min(n.values()), max(n.values())) if n else (0, 0)
    return que.replace(m[0], "" if a >= 10 else " Ant sigue corriendo: van " + (f"{b} de 10 semillas." if a == b else f"{a} a {b} semillas de 10, según la mezcla."))


def robot(env):
    for k in sorted(ROBOT, key=len, reverse=True):
        if env.startswith(k):
            return ROBOT[k]
    return env


PASO = {"mjidp": (0.01, 5), "mjhopper": (0.002, 4), "mjwalker": (0.002, 4), "mjant": (0.01, 5), "mjhalfcheetah": (0.01, 5), "mjip": (0.02, 2), "mjswimmer": (0.01, 4)}          # paso del simulador (s) y pasos por decisión de la librería


def decision(env):
    """Segundos entre dos decisiones de la red en los robots de MuJoCo (None en las otras tareas)."""
    p = next((v for k, v in PASO.items() if env.startswith(k)), None); m = re.search(r"_fs(\d+)", env)
    return p and round(p[0] * (int(m[1]) if m else p[1]), 4)


def unidades(env):
    """(divisor, unidad) del examen. Igual que unitsFor en src/campaign.cpp. Con el premio por mantenerse de pie el puntaje no es una distancia."""
    dt = decision(env)
    if env.startswith("mjidp"):
        return round(9.35 / dt, 3), "s"                                                          # 9.35 puntos por decisión en equilibrio
    if env.startswith("mjip"):
        return 1 / dt, "s"
    if dt and (env.startswith(("mjhalfcheetah", "mjswimmer")) or "_h0" in env):
        return 1 / dt, "m"
    return 1.0, "pasos" if re.match(r"(dpole|popgym_npcp|popgym_vocp)", env) and "gruau" not in env else "puntaje"


def rasgos(f):
    """Lo que distingue a un brazo de las campañas antiguas, en palabras, sacado de su config.txt y del nombre de la tarea."""
    c, env = f["cfg"], f["env"]; cola = re.sub(r"^(mj[a-z]+|dmc_[a-z]+|popgym_[a-z]+\d?|dpole_nv|lunar|pendulum)", "", env); s = set(cola.split("_")); R = collections.OrderedDict()
    R["sensores"] = "sin velocidades" if "p" in s else "sólo velocidades" if "v" in s else "posición con ruido" if "np" in s else "con fuerzas de contacto" if "c" in s else "con velocidades"
    R["tarea"] = ", ".join(t for k, t in [("hard", "difícil"), ("easy", "fácil"), ("swingup", "levantar el poste"), ("sparse", "premio escaso"), ("catch", ""), ("gruau", "puntaje de Gruau"), ("sb", "premio por sobrevivir")] if k in s and t)
    R["tope"] = next((f"tope de {t[1:]} pasos" for t in s if re.match(r"l\d+$", t)), "")
    if env.startswith(("mjhopper", "mjwalker", "mjant")):
        R["premio"] = "sin premio por estar de pie" if "h0" in s else "con premio por estar de pie"
    dt = decision(env); R["decide"] = f"decide cada {dt * 1000:g} ms" if dt and "_fs" in env else ""
    R["inicio"] = next((f"ruido inicial {int(t[2:]) / 100:g}" for t in s if re.match(r"rn\d+$", t)), "")
    v, m = float(c.get("window_ms", 50)), float(c.get("max_spikes", 10)); R["ventana"] = f"ventana {v:g} ms"; R["ganancia"] = f"ganancia {c.get('i_max', '20')}"
    if c.get("decode", "count") == "count":
        R["escala"] = "" if 4 <= v / m <= 6 else f"salida al máximo con {m:g} disparos"
    d = c.get("decode", "count"); tau = c.get("decode_tau"); R["lector"] = "lector " + (f"traza {float(tau):g} ms" if d == "trace" and tau else LECTOR.get(d, d))
    R["normaliza"] = "sensores normalizados" if c.get("obs_norm") else "sensores sin normalizar"
    R["redes"] = f"{c.get('pop_size', '150')} redes"; R["gens"] = f"{c.get('generations', f['gens'])} generaciones"
    R["episodios"] = f"{c.get('episodes_per_eval', '1')} episodios por red" if c.get("episodes_per_eval", "1") != "1" else "1 episodio por red"
    R["nuevos"] = "episodios nuevos" if c.get("reseed") == "1" or "reseed" in f["carpeta"] else ""          # si no lo dice no se sabe: los programas de octubre no lo anotaban
    R["ocultas"] = f"hasta {c.get('max_hidden', '64')} neuronas ocultas"; R["castigo"] = "castigo al tamaño" if float(c.get("size_penalty", 0) or 0) else ""; R["fino"] = "operador de pesos fino" if float(c.get("fine_rate", 0) or 0) else ""
    return R


ROTULOS, HABITUAL = {}, {}          # campañas antiguas: (carpeta, sub, entorno, brazo) -> nombre en palabras; (campaña, robot) -> lo que no se repite en cada nombre
FALTA = {"tope": "tope de la librería", "inicio": "ruido inicial de la librería", "decide": "decide como en la librería"}          # cómo se dice que un brazo no tiene lo habitual


def preparar(filas):
    """Nombres de los brazos de las secciones 3.1 y 3.2: el método y sólo lo que se aparta de lo habitual en su campaña y robot."""
    G = collections.OrderedDict()
    for f in filas:
        if f.get("cfg"):
            G.setdefault((campana(f["carpeta"])[1], robot(f["env"])), collections.OrderedDict()).setdefault((f["carpeta"], f["sub"], f["env"], f["brazo"]), []).append(rasgos(f))
    for camp, B in G.items():
        R = {k: collections.OrderedDict((q, collections.Counter(r.get(q, "") for r in L).most_common(1)[0][0]) for q in L[0]) for k, L in B.items()}
        claves = list(collections.OrderedDict((q, 1) for r in R.values() for q in r)); uso = {q: collections.Counter(r[q] for r in R.values() if q in r).most_common(1)[0][0] for q in claves}
        varia = [q for q in claves if len({r[q] for r in R.values() if q in r}) > 1]
        uso["nuevos"] = ""; HABITUAL[camp] = [uso[q] for q in varia if uso[q]]
        rep = collections.Counter()
        for k, r in R.items():
            otros = [x for x in (r[q] or FALTA.get(q, "") for q in varia if q in r and r[q] != uso[q]) if x]
            n = _metodo_antiguo(k[3]) + (" · " + ", ".join(otros) if otros else ""); rep[n] += 1; ROTULOS[k] = n + (f" (tanda {rep[n]})" if rep[n] > 1 else "")


def _metodo_antiguo(b):
    return {"static": "NEAT clásico", "mw_rank_lin": "AOS sin estado (MW)", "static_tuned": "NEAT clásico con la mezcla media que usó MW, fija"}.get(b) or metodo(b) or b


def num(t):
    """08 -> 0.8, 046 -> 0.46, 02 -> 0.2, 2 -> 2 (así se escriben los parámetros en los nombres de los brazos)."""
    return t[0] + "." + t[1:] if len(t) > 1 and t[0] == "0" else t


def metodo(b):
    """mw_ranklin_e2 -> «MW, rango y linaje, η 2»."""
    p = b.split("_")
    if p[0] not in METODO:
        return None
    L = [METODO[p[0]]]
    for q in p[1:]:
        if q in CREDITO:
            L.append("crédito " + CREDITO[q])
        elif q[0] in LETRA and q[1:].isdigit():
            L.append(LETRA[q[0]] + " " + (num(q[1:]) if q[0] != "w" and not (q[0] == "p") else "0.0" + q[2:] if q[0] == "p" and len(q) == 3 and q[1] == "0" else q[1:]))
        else:
            L.append({"base": "referencia", "eta05": "η 0.5", "eta2": "η 2", "nolin": "sin linaje", "pmin02": "mínimo 0.02", "pmin005": "mínimo 0.005", "pmin05": "mínimo 0.05", "lin": "linaje"}.get(q, q))
    return ", ".join(L)


def desde(m):
    return {"uni": "desde la uniforme", "opt": "desde la afinada"}.get(m, f"desde la {MEZCLA.get(m, m)}")


def cambio(b, carpeta=""):
    """sube_toggle -> «más activar/desactivar». «otra» es la mezcla que no es la afinada del robot (analysis/f2_ramas_mezclas.py)."""
    t = {"igual": "sin cambiar la mezcla", "otra": "la afinada de Hopper" if "walker" in carpeta else "la uniforme", "critico": "la que recomienda el crítico", "sinestado": "la del AOS sin estado anterior (MW)", "a1": "aleatoria 1", "a3": "aleatoria 3", "a5": "aleatoria 5", "g_dinamica": "más operadores de neuronas",
         "g_estructura": "más operadores de estructura", "g_pesos": "más operadores de pesos", "g_signo": "más operadores de signo"}
    if b in t:
        return t[b]
    s, o = b.split("_", 1); return ("más " if s == "sube" else "menos ") + OPER.get(o, o)


def rotulo(carpeta, sub, env, b):
    """Nombre de un brazo para mostrar. `sub` = carpeta intermedia entre la campaña y el entorno (pruebas de Optuna, piloto)."""
    if (carpeta, sub, env, b) in ROTULOS:
        return ROTULOS[(carpeta, sub, env, b)]
    m = re.match(r"^(?:P0_|P0v2_)(?:idp|hopper|walker|ant)_(\w+?)_(count|trace20|trace50|membrane|latency)_g(\d+)$", carpeta)
    if m:
        return f"{CODIF[m[1]]} + {LECTOR[m[2]]}, ganancia {m[3]}"
    if carpeta == "_piloto_v0":
        m = re.match(r"^G_(?:idp|hopper|walker|ant)_(?:(poisson|population)_)?(\w+?)_g(\d+)$", sub); return f"{CODIF[m[1] or 'current']} + {LECTOR.get(m[2], m[2])}, ganancia {m[3]}" if m else f"{sub} · NEAT clásico"
    if re.match(r"^F[01]_optuna", carpeta):
        k = int(re.sub(r"\D", "", sub) or 0); ini = {0: "por defecto de NEAT", 1: "uniforme"} if carpeta.startswith("F0_optuna2_") else {0: "por defecto de NEAT", 1: "uniforme", 2: "cargada a pesos", 3: "cargada a estructura"} if carpeta.startswith("F0_optuna20_") else {0: "por defecto de NEAT", 1: "uniforme"}
        return f"Mezcla {k}" + (f" ({ini[k]})" if k in ini else "")
    if carpeta.startswith("F0_casos_"):
        return {"caso1": "Uniforme, fija", "caso2v2": "Afinada, fija", "caso2": "Afinada del primer Optuna, fija", "ap_caso1": "AOS sin estado, desde la uniforme", "ap_caso2v2": "AOS sin estado, desde la afinada", "mw_ranklin_e2": "AOS sin estado anterior (MW), desde la uniforme"}.get(b, b)
    m = re.match(r"^alea(\d)__(fija|ap|aos)$", b)
    if m:
        return {"fija": f"Aleatoria {m[1]}, fija", "ap": f"AOS sin estado, desde la aleatoria {m[1]}", "aos": f"AOS sin estado anterior (MW), desde la aleatoria {m[1]}"}[m[2]]
    m = re.match(r"^(uni|opt|a\d)__(fija|ap|ppmed|ppme|ppm)$", b)
    if m:
        return {"fija": f"{MEZCLA[m[1]].capitalize()}, fija", "ap": f"AOS sin estado, {desde(m[1])}"}.get(m[2]) or f"{METODO[m[2]]}, {desde(m[1])}"
    m = re.match(r"^(\w+?)__(uniforme|defecto|pesos|estructura)$", b)
    if m and m[1] in CONFIG:
        return f"{MEZCLA[m[2]]} · {CONFIG[m[1]]}"
    if b.startswith("sin_"):
        return "Uniforme sin " + {"sin_addnodo": "agregar neurona", "sin_delnodo": "borrar neurona", "sin_tipo": "cambiar tipo", "sin_nodos": "los tres de neuronas"}.get(b, b)
    m = re.match(r"^mala(\d)__(\w+)$", b)
    if m:
        return f"Mala {m[1]}, fija" if m[2] == "fija" else f"{metodo(m[2])}, desde la mala {m[1]}"
    if carpeta.startswith("F2P"):
        m = re.match(r"^(crit4|crit1|crite|crit|mw|fija)_(uni|opt|a\d)$", b)
        if m:
            n = {"crit4": "AOS con estado (4 variables)", "crit": "AOS con estado (11 variables)", "crit1": "AOS con estado (paso completo)", "crite": "AOS con estado (decide antes)", "mw": "AOS sin estado anterior (MW)"}.get(m[1])
            return f"{n}, {desde(m[2])}" if n else f"{MEZCLA[m[2]].capitalize()}, fija"
        t = dict(freno="Freno al crecimiento", freno_f="Freno al crecimiento, firme", timon="Timón: frena y acelera", mwg="MW con compuerta", sa_n="Mezcla heredada en la red", sa_s="Mezcla heredada, con estado", qmix_n_g0="Q-learning sin estado", qmix_s_g0="Q-learning con estado",
                 qmix_s_g05="Q-learning con estado, a futuro", islas_ctrl="Dos islas, sin adaptar", islas_libre="Dos islas que compiten", islas_mw="Dos islas con MW", q_propio="Fija, según corridas del mismo robot", q_ajeno="Fija, según corridas de otros robots", q_comun="Fija, la misma para todos")
        if b in t:
            return t[b]
    m = re.match(r"^(p25|p50|ini)__(\w+)$", b)
    if m:
        return {"p25": "Al 25 %: ", "p50": "Al 50 %: ", "ini": "Desde el inicio: "}[m[1]] + cambio(m[2], carpeta)
    if b == "base" and carpeta.startswith("F2"):
        return "Punto de partida: la afinada en la generación 3750 (la mitad)"
    if carpeta.startswith("F3_"):
        s = next((v for k, v in CAMBIO.items() if env.endswith(k)), ""); n = {"cont": "sigue con la mezcla afinada", "cero": "parte de cero"}.get(b) or cambio(b[2:] if b.startswith("m_") else b, carpeta); return f"{s[:1].upper()}{s[1:]}: {n}"
    if carpeta.startswith("F4_"):
        t = {"v2_uni": "Uniforme", "v2_ap": "AOS sin estado (AP)", "v2_apx": "AOS sin estado (AP), valor extremo", "v2b_pes_p00": "Cargada a pesos, poda corregida"}
        if b in t:
            return t[b]
        if b.startswith("v2_esp_"):
            return "La mitad de los hijos: " + {"neuronas": "neuronas"}.get(b[7:], b[7:])
        m = re.match(r"^v2b_(uni|ap)_p(\d\d)$", b); return ("Uniforme" if m[1] == "uni" else "AOS sin estado (AP)") + f", poda con umbral 0.{m[2]}"
    m = re.match(r"^P0P(?:diag)?_\w+?_(?:g(\d+)|nonorm)$", carpeta)
    if m:                                               # sin velocidades: el diagnóstico (P0Pdiag) usa la ganancia 28
        d = carpeta.startswith("P0Pdiag"); return "NEAT clásico, ganancia " + ("28" if d else m[1]) + ("" if not d else ", 1000 generaciones" if m[1] else ", sin normalizar los sensores")
    if b == "mw_rank_lin" and campana(carpeta)[0] == "1.2":
        return "MW, crédito rango y linaje, η 1"
    n = {"static": "NEAT clásico", "mw_rank_lin": "AOS sin estado (MW)", "static_tuned": "NEAT clásico con la mezcla media que usó MW, fija", "caso1": "Uniforme, fija", "caso2": "Afinada del primer Optuna, fija", "mw_c2": "MW, desde la afinada del primer Optuna", "genea": "Según la genealogía", "default": "Por defecto de NEAT",
         "uniform": "Uniforme", "ref_uniforme": "Uniforme, fija", "ref_defecto": "Por defecto de NEAT, fija", "ref_pesos": "Cargada a pesos, fija", "ref_estructura": "Cargada a estructura, fija", "ref_optuna20": "Afinada, fija"}.get(b) or (MEZCLA[b] if b in MEZCLA else None) or metodo(b) or b
    if carpeta.startswith("H20_ventana8"):
        return n + " · ventana 8 ms"
    return n


def escribir(filas, destino):
    """filas: dicts con carpeta (de campaña), sub, env, brazo, cluster, valor (examen), entreno, div, unidad. Escribe corridas.json."""
    G = collections.OrderedDict(); hay = {}
    for f in filas:
        k = (campana(f["carpeta"])[1], f["carpeta"], f["sub"], f["env"], f["brazo"]); hay[k] = hay.get(k, False) or f["valor"] is not None
    con = {(k[0], robot(k[3])) for k, v in hay.items() if v}; det = {c[3]: detalle(c[3], filas) for c in CAMPANAS}
    for f in filas:
        sec, nombre, que = campana(f["carpeta"]); rb = robot(f["env"])
        if not sec or (f["valor"] is None and f["carpeta"].startswith("F3_")):          # piloto de la subida: no se examinó en la tarea nueva
            continue
        if (nombre, rb) in con and not hay[(nombre, f["carpeta"], f["sub"], f["env"], f["brazo"])]:
            rb += SIN                                                                   # brazos sin examen: van aparte, no se comparan con los que sí tienen
        G.setdefault((sec, nombre, det.get(que, que)), collections.OrderedDict()).setdefault(rb, []).append(f)
    rng = np.random.default_rng(0); sal = []; orden = {n: i for i, (_, _, n, _) in enumerate(CAMPANAS)}; total = 0
    for sid, sn, sd in SECCIONES:
        cs = []
        for (sec, nombre, que), R in sorted(((k, v) for k, v in G.items() if k[0] == sid), key=lambda x: orden.get(x[0][1], 999)):
            rs = []
            for rb, fs in sorted(R.items(), key=lambda x: (SIN in x[0], ORDEN.index(x[0].replace(SIN, "")) if x[0].replace(SIN, "") in ORDEN else 9, x[0])):
                exa = any(f["valor"] is not None for f in fs); us = {f["unidad"] for f in fs}; igual = len(us) == 1; B = collections.OrderedDict()
                for f in fs:
                    v = f["valor"] if exa else f["entreno"]
                    if v is not None:
                        corta = f["carpeta"] == "F0_casos_ant" and int(f["gens"] or 0) < 1000       # Ant: parte de las semillas quedó en 300 generaciones
                        B.setdefault((f"{f['cluster']}/{f['carpeta']}" + (f"/{f['sub']}" if f["sub"] else ""), f["env"], f["brazo"], rotulo(f["carpeta"], f["sub"], f["env"], f["brazo"]) + (", a 300 generaciones" if corta else "")), []).append((v / (f["div"] if igual else 1), f["semilla"]))
                # la misma rama repartida en los dos clusters se junta en una fila (se abre la carpeta con más corridas)
                J = collections.OrderedDict()
                for (c, e, b, n), v in B.items():
                    J.setdefault((c.split("/", 1)[1], e, b, n), []).append((c, v))
                bs = []
                for (_, e, b, n), L in J.items():
                    v = np.array([x for _, w in L for x, _ in w]); c, suyas = max(L, key=lambda x: len(x[1])); d = dict(n=n, c=c, e=e, b=b, k=len(v), v=round(float(v.mean()), 3))
                    if len(suyas) < len(v):
                        d["kc"] = len(suyas)                                            # el Visor abre una carpeta: las de un solo cluster
                    if len({m for (_, e2, b2, m), _ in J.items() if (e2, b2) == (e, b)}) > 1 and "F0_casos_ant" in c:
                        d["s"] = [int(s) for _, s in suyas[:4]]
                    if len(v) >= 5:
                        m = v[rng.integers(0, len(v), (1000, len(v)))].mean(1); d["lo"], d["hi"] = round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)
                    bs.append(d)
                if bs:
                    usual = HABITUAL.get((nombre, rb.replace(SIN, ""))); bs.sort(key=lambda d: -d["v"]); un = us.pop().replace("puntaje", "") if igual else ""
                    rs.append(dict(robot=rb, unidad=un, maximo=(40.0 if rb.startswith("Péndulo simple") else 50.0) if un == "s" else 0, medida=("Examen medio de cada brazo: 100 episodios que las redes no vieron" if exa else "Mejor puntaje durante el entrenamiento (estas corridas no tienen examen)") + (". Si el nombre no dice otra cosa: " + ", ".join(usual) if usual else "") + (". «Episodios nuevos»: cambian en cada generación" if usual is not None and any("episodios nuevos" in b["n"] for b in bs) else "") + ("" if igual else ". Con y sin premio por estar de pie los puntajes no se comparan entre sí" if rb.startswith(tuple(ORDEN[1:])) else ". El puntaje de Gruau no se compara con los pasos de los demás"), brazos=bs))
            if rs:
                k = sum(b["k"] for r in rs for b in r["brazos"]); total += k; cs.append(dict(nombre=nombre, detalle=que, corridas=k, robots=rs))
        if cs:
            sal.append(dict(id=sid, nombre=sn, detalle=sd, corridas=sum(c["corridas"] for c in cs), campanas=cs))
    with open(destino + ".tmp", "w", encoding="utf-8") as f:
        json.dump(dict(fecha=time.strftime("%Y-%m-%d %H:%M"), corridas=total, secciones=sal), f, ensure_ascii=False, separators=(",", ":"))
    os.replace(destino + ".tmp", destino)
    print(f"corridas.json: {total} corridas en {sum(len(s['campanas']) for s in sal)} campañas y {sum(len(r['brazos']) for s in sal for c in s['campanas'] for r in c['robots'])} brazos, {os.path.getsize(destino) / 1e6:.2f} MB")
