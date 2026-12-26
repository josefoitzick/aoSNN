"""Capítulo «Las preguntas de la comisión». Claves «def»: lo que piden las respuestas y no está en otro capítulo.

    def.<robot>.<a>_<b>                 a − b desde las 10 peores mezclas, mezcla por mezcla, en s o m (rlqn_ap, con el 97.5 % que pide su regla)
    def.<metodo>.peor                   qué parte de lo de Optuna da en su peor robot
    def.<robot>.cien.<min|media|max>    las cien mezclas al azar, media corrida       def.<robot>.filtro     las 10 peores cuando se eligieron
    def.<robot>.<amplios|limitados>.<uniforme|optuna>      los dos repartos de referencia con 150 y con 20 redes; def.idp.amplios.azar.min, la peor de cinco al azar
    def.idp.azar.<ap|mw>.<min|max>      desde cinco mezclas al azar                   def.mal.*              otras malas configuraciones
    def.idp.senal.*                     redes sin una de las tres señales             def.<robot>.<metodo>.sanas
    def.oct.*, def.nov.*                lo que pasó con las mejoras de octubre y noviembre
    def.elegida.<antes|despues>.*       la variante que quedó primera entre 37, antes y después de repetirla
    def.idp.ql                          Q-learning que aprende dentro de la corrida   def.tanda.*            la única tanda de SARSA y de PPO
    def.versiones.*, def.pub.*, def.h5.*, def.operador.*, def.ap.suelta      anotado a mano desde docs/: lo dice su fuente
    def.<robot>.supuesta.parte          la ventaja que se supone en la 62.4, en % de lo que da AP
"""
from banco import control, numeros
from estilo import LOS3, ROBOTS
from numeros_con_estado import SECCION, archivos, corridas

BRAZO = {"mala": "fija"}
DICE = {"ap": "AOS sin estado (AP)", "rlqn": "AOS con estado (Q-learning tabular)", "uniforme": "repartir parejo", "mala": "seguir con la mezcla mala"}


@numeros
def diferencias(N):
    """En segundos y metros. Cada mezcla aporta el promedio de sus 5 corridas; el intervalo es el de la t con 10 mezclas."""
    for r in LOS3:
        R = ROBOTS[r]; de = lambda *m: {BRAZO.get(k, k): corridas(N, r, BRAZO.get(k, k)) for k in m}                             # noqa: E731
        for a, b, nivel in (("ap", "uniforme", 95), ("ap", "mala", 95), ("rlqn", "ap", 97.5), ("rlqn", "uniforme", 95)):
            A, B = de(a, b).values()
            N.resta(f"def.{r}.{a}_{b}", A, B, R.unidad, nivel, seccion=SECCION[r], fuente=archivos(N, r, BRAZO.get(a, a), BRAZO.get(b, b)),
                    nombre=f"{DICE[a]} menos {DICE[b]}, {R.nombre}{', intervalo de 97.5 %' if nivel != 95 else ''}", llega="27 de diciembre" if r == "walker" and a == "rlqn" else "")
    for m in ("ap", "uniforme"):
        x = min((float(N[f"p10.{r}.{m}"]) / float(N[f"p10.{r}.optuna"]), r) for r in LOS3)
        N.pon(f"def.{m}.peor", 100 * x[0], "%", 0, seccion="35.3", fuente="results/peores10_mullo.csv", nombre=f"{DICE[m].capitalize() if m == 'uniforme' else DICE[m]}: qué parte de lo de Optuna da en su peor robot ({ROBOTS[x[1]].nombre})")


@numeros
def las_cien(N):
    """Las cien mezclas con sus dos primeras semillas, y las 10 peores con las seis que sirvieron para elegirlas. Media corrida."""
    T = N.csv("results/azar100_examenes.csv")
    for r in LOS3:
        R = ROBOTS[r]; t = T[(T.robot == r) & T.mezcla.str.fullmatch(r"m\d+")]
        x = t[t.semilla.isin((801, 802))].groupby("mezcla").examen_m.mean()
        for k, v, d in (("min", x.min(), "la peor"), ("media", x.mean(), "el promedio"), ("max", x.max(), "la mejor")):
            N.pon(f"def.{r}.cien.{k}", v if len(x) == 100 else None, R.unidad, 1, n=2 * len(x), seccion="34.1, 34.4", fuente="results/azar100_examenes.csv", nombre=f"Cien mezclas al azar, media corrida, {R.nombre}: {d}")
        peores = N.texto(f"data/rates/azar100_{r}_peores10.txt").split()
        y = t[t.mezcla.isin(peores) & t.semilla.between(801, 806)]
        N.pon(f"def.{r}.filtro", y.groupby("mezcla").examen_m.mean().mean() if len(y) == 60 else None, R.unidad, 1, n=len(y), seccion="34, 35", fuente=f"results/azar100_examenes.csv, data/rates/azar100_{r}_peores10.txt", nombre=f"Las 10 peores mezclas al elegirlas, media corrida, {R.nombre}")


@numeros
def redes_150_20(N):
    """El reparto parejo y la mezcla de Optuna con los dos tamaños de población: 20 semillas cada uno."""
    xi, mullo = N.csv("results/examenes_xi.csv"), N.csv("results/examenes_mullo.csv")
    for r in LOS3:
        R = ROBOTS[r]
        for que, T, carpeta, brazos, a, b in (("amplios", xi, f"F0_casos_{r}", ("caso1", "caso2v2"), 101, 120), ("limitados", mullo, f"F1P20_{r}", ("ref_uniforme", "ref_optuna20"), 701, 720)):
            for m, brazo in zip(("uniforme", "optuna"), brazos):
                x = T[(T.carpeta == carpeta) & (T.brazo == brazo) & T.semilla.between(a, b)].examen.to_numpy() / R.por_unidad
                if r == "walker" and que == "limitados" and m == "optuna": continue                                                 # ahí Optuna eligió la uniforme
                N.media(f"def.{r}.{que}.{m}", x, R.unidad, completa=20, seccion="9, 14, 15", fuente=f"results/examenes_{'xi' if que == 'amplios' else 'mullo'}.csv, {carpeta}, {brazo}",
                        nombre=f"{'Repartir parejo' if m == 'uniforme' else 'Mezcla de Optuna'} con {'150 redes' if que == 'amplios' else '20 redes'}, {R.nombre}")
    import pandas as pd
    t = pd.concat([T[T.carpeta == "C3P150_idp"] for T in (xi, mullo)]); x = [t[t.brazo == f"alea{k}__fija"].examen.mean() / ROBOTS["idp"].por_unidad for k in range(1, 6)]
    N.pon("def.idp.amplios.azar.min", min(x), "s", 1, n=10, seccion="17", fuente="results/examenes_xi.csv y results/examenes_mullo.csv, C3P150_idp", nombre="La peor de cinco mezclas al azar con 150 redes, Doble péndulo")
    for m, sufijo, carpeta in (("mw", "alea{}__aos", "C3P20_idp"), ("ap", "a{}__ap", "F1N_idp")):                                   # doble péndulo, 20 redes, 10 semillas por partida, todo en xi
        t = xi[xi.carpeta == carpeta]; x = [t[t.brazo == sufijo.format(k)].examen.mean() / ROBOTS["idp"].por_unidad for k in range(1, 6)]
        for k, v in (("min", min(x)), ("max", max(x))):
            N.pon(f"def.idp.azar.{m}.{k}", v, "s", 1, n=50, seccion="26", fuente=f"results/examenes_xi.csv, {carpeta}", nombre=f"{'MW' if m == 'mw' else 'AP'} desde cinco mezclas al azar, Doble péndulo: la partida que {'peor' if k == 'min' else 'mejor'} termina")


@numeros
def elegida(N):
    """La variante de MW que quedó primera entre 37, en Walker2d: en la búsqueda y al repetirla con otras 10 semillas, siempre al lado de repartir parejo en la misma máquina."""
    for cuando, archivo, dice in (("antes", "mullo", "en la búsqueda"), ("despues", "xi", "al repetirla con otras semillas")):
        T = N.csv(f"results/examenes_{archivo}.csv"); T = T[T.carpeta == "F1P20_walker"]
        for m, brazo, completa in (("mw", "mw_ranklin_e2", 10), ("uniforme", "ref_uniforme", 20 if cuando == "antes" else 10)):
            N.media(f"def.elegida.{cuando}.{m}", T[T.brazo == brazo].examen.to_numpy() / ROBOTS["walker"].por_unidad, "m", completa=completa, seccion="14, 17",
                    fuente=f"results/examenes_{archivo}.csv, F1P20_walker, {brazo}", nombre=f"Walker2d, {'MW, la primera de 37 variantes' if m == 'mw' else 'repartir parejo'}, {dice}")


@numeros
def otros_que_aprenden(N):
    """El Q-learning tabular que aprende dentro de la misma corrida, con el premio de AP: doble péndulo, desde las 10 peores mezclas. Y la única tanda que corrió de SARSA y de PPO, que es de entrenamiento."""
    E = N.csv("results/rl_episodios.csv")
    for k, algo, dice in (("sarsa", "sarsa", "SARSA"), ("ppo", "ppo", "PPO"), ("corto", "q", "Q-learning, primera versión")):
        x = E[(E.robot == "idp") & (E.algo == algo)]
        N.media(f"def.tanda.{k}", x.examen.to_numpy() if set(x.tanda) == {1} else [], "s", completa=40, seccion="56", fuente="results/rl_episodios.csv", nombre=f"{dice}: su primera tanda de entrenamiento, Doble péndulo, media corrida")
    N.media("def.idp.ql", corridas(N, "idp", "ql"), "s", completa=50, seccion="57.1", fuente=archivos(N, "idp", "ql"), nombre="Q-learning tabular que aprende dentro de la corrida con el premio de AP, Doble péndulo")


@numeros
def otras_malas(N):
    """Sin operadores que borren y con la red inicial casi sin conexiones: doble péndulo, media corrida, 10 semillas."""
    T = N.csv("results/malconf.csv"); mitad = float(N.texto("results/sano_media_corrida.txt").split("idp")[1].split()[0]) / 2
    for c, dice in (("sinborrar", "sin operadores que borren"), ("rala", "con la red inicial casi sin conexiones")):
        x = T[(T.robot == "idp") & (T.condicion == c) & (T.brazo == "ap")].examen.to_numpy()
        N.media(f"def.mal.{c}.ap", x, "s", completa=10, seccion="39.1", fuente="results/malconf.csv", nombre=f"AOS sin estado (AP), Doble péndulo, {dice}")
        N.cuenta(f"def.mal.{c}.ap.fracasos", int((x < mitad).sum()), len(x), seccion="39.1", fuente="results/malconf.csv")


@numeros
def redes(N):
    """Qué les falta a las redes que fracasan en el doble péndulo, y cuántas corridas terminan con la red sana: con sus señales y sin pasar de 32 neuronas ocultas."""
    T = N.csv("results/tres_sensores.csv"); t = T[T.conjunto == "cien"]; mitad = float(N.texto("results/sano_media_corrida.txt").split("idp")[1].split()[0]) / 2
    cae = t.examen < mitad
    for k, x, d in (("cae", t[cae], "fracasan"), ("sigue", t[~cae], "no fracasan")):
        N.pon(f"def.idp.senal.{k}", 100 * (x.tiene == 0).mean(), "%", 0, n=len(x), seccion="60.5", fuente="results/tres_sensores.csv", nombre=f"Redes del doble péndulo que {d} y a las que les falta una de las tres señales")
    F = N.csv("results/red_final_peores10.csv"); m = F.brazo.str.split("__").str[-1]; sana = (F.tienen > 0.5) & (F.ocultas <= 32)
    for r in LOS3:
        for k in ("uniforme", "ap"):
            x = sana[(F.robot == r) & (m == k)]
            de = dict(seccion="60.7", fuente="results/red_final_peores10.csv", nombre=f"{DICE[k].capitalize() if k == 'uniforme' else DICE[k]}, {ROBOTS[r].nombre}: corridas que terminan con la red sana")
            N.pon(f"def.{r}.{k}.sanas", 100 * x.mean() if len(x) == 50 else None, "%", 0, n=len(x), **de); N.cuenta(f"def.{r}.{k}.sanas.de", int(x.sum()), len(x), **de)


@numeros
def antes(N):
    """Las campañas de octubre y noviembre, con la variante MW del AOS sin estado, recalculadas con el índice de corridas."""
    T = N.csv("datos_tesis/indice.csv", low_memory=False)
    def par(k, carpeta, unidad, dec, dice, pares=False):
        t = T[T.carpeta == carpeta].pivot_table(index="semilla", columns="brazo", values="examen")[["static", "mw_rank_lin"]]
        if pares: t = t.dropna()
        for b, c, d in (("fija", "static", "mezcla fija"), ("mw", "mw_rank_lin", "MW")):
            x = t[c].dropna().to_numpy(); N.media(f"def.{k}.{b}", x, unidad, dec, fuente=f"datos_tesis/indice.csv, {carpeta}", nombre=f"{dice}: {d}")
    par("oct.mullo", "H_dpole_reseed", "pasos", 0, "Doble péndulo clásico, repetido con episodios nuevos, en mullo")
    par("oct.xi", "I_dpole_reseed5k", "pasos", 0, "Doble péndulo clásico, repetido con episodios nuevos, en xi")
    par("nov.mullo", "mjidp_p_w100_5k", "s", 1, "Doble péndulo de MuJoCo con el primer controlador, en mullo")
    par("nov.xi", "X_mjidp_p_w100_5k", "s", 1, "Doble péndulo de MuJoCo con el primer controlador, en xi")
    par("nov.mejor600", "K_imax60_w200", "s", 1, "Doble péndulo de MuJoCo con un controlador mejor, a las 600 generaciones", pares=True)
    par("nov.mejor", "X_K_imax60_w200_1500", "s", 1, "Doble péndulo de MuJoCo con un controlador mejor, a las 1500 generaciones, las mismas semillas en los dos", pares=True)
    for b, v, d in (("fija", 65, "mezcla fija"), ("mw", 67, "MW")):
        N.pon(f"def.oct.memoria.{b}", v, "pasos", 0, n=40, fuente="docs/notes/campaign-c-long-runs.md", nombre=f"Las redes de octubre, examinadas en episodios que no vieron: {d}")


@numeros
def a_mano(N):
    """Lo que está escrito en las notas y no sale de un CSV. La fuente dice dónde."""
    for t, v, mas in (("sin", 71, 7), ("con", 19, 6)):
        N.pon(f"def.versiones.{t}", v, "", 0, fuente="docs/notes/todo-lo-probado.md", nombre=f"Versiones de AOS {t} estado probadas hasta el 23 de diciembre")
        N.pon(f"def.versiones.{t}.despues", mas, "", 0, fuente="docs/notes/todo-lo-probado.md", nombre=f"Versiones de AOS {t} estado probadas después del 23 de diciembre")
    N.pon("def.idp.bastaban", 100, "medias corridas", 0, fuente="docs/guion-fuentes.md", nombre="Con cuántas corridas previas la tabla del doble péndulo ya decía lo mismo, más o menos")
    for r, v, lo, hi in (("idp", 0.85, 0.67, 1.00), ("hopper", 0.91, 0.65, 1.30), ("walker", 0.96, 0.72, 1.26)):
        N.pon(f"def.h5.{r}", v, "×", 2, ic=(lo, hi), n=10, fuente="docs/notes/autoresearch-aos.md", nombre=f"AP sin hijos que nacen sin cambio / AP de siempre, {ROBOTS[r].nombre}")
    N.pon("def.ap.suelta", 57, "%", 0, seccion="35.2", fuente="docs/metodologia-aos.md", nombre="Qué parte de una mezcla mala ya cambió AP después de la primera generación")
    for k, v in (("desde", 0.1), ("hasta", 0.7)):
        N.pon(f"def.operador.{k}", v, "m", 1, fuente="docs/guion-fuentes.md", nombre=f"Lo que sumaría elegir siempre el mejor operador en Hopper y Walker2d: {k}")
    pub = "docs/guion-fuentes.md"                                                                                                   # Salimans y otros (2017), tabla 3; Pagliuca, Milano y Nolfi (2020), tabla 1
    for k, v, u, d in (("idp", 9104.07 / 187, "s", "Doble péndulo, Salimans y otros (2017)"), ("hopper.min", 16.7, "m", "Hopper, la más baja de Pagliuca y otros (2020)"), ("hopper.max", (3284 - 1000) / 125, "m", "Hopper, la más alta"),
                       ("walker.min", 15.9, "m", "Walker2d, la más baja"), ("walker.max", 18.0, "m", "Walker2d, la más alta sin contar OpenAI-ES"), ("walker.es", (5087 - 1000) / 125, "m", "Walker2d, OpenAI-ES")):
        N.pon(f"def.pub.{k}", v, u, 1, fuente=pub, nombre=f"Publicado con estrategias evolutivas: {d}")


@numeros
def ventaja_supuesta(N):
    """La ventaja del AOS con estado que supone la 62.4, en metros, pasada a % de lo que da AP: así se busca en la figura «confirmacion»."""
    for r, m in (("hopper", 1.0), ("walker", 1.3)):
        N.pon(f"def.{r}.supuesta.parte", 100 * m / float(N[f"p10.{r}.ap"]), "%", 0, seccion="62.4", fuente="docs/metodologia-aos.md, results/peores10_mullo.csv", nombre=f"{ROBOTS[r].nombre}: {m} m más que AP, en % de lo que da AP")


for clave, sec, v, *ic in (
        ("def.idp.ap_uniforme", "guion", 20.3, 13.8, 26.8), ("def.hopper.ap_uniforme", "guion", -1.1, -2.3, 0.2), ("def.walker.ap_uniforme", "guion", -1.3, -2.9, 0.2),
        ("def.idp.rlqn_ap", "guion", 1.8, -1.3, 4.8), ("def.hopper.rlqn_ap", "guion", 1.0, -0.1, 2.1), ("def.idp.rlqn_uniforme", "guion", 22.1, 16.9, 27.3), ("def.hopper.rlqn_uniforme", "guion", -0.1, -1.5, 1.3),
        ("def.ap.peor", "35.3", 89), ("def.uniforme.peor", "35.3", 46), ("def.idp.filtro", "34", 2.6), ("def.hopper.filtro", "34.2", 6.3),
        ("def.idp.cien.min", "34.1", 2.0), ("def.idp.cien.media", "34.1", 18.4), ("def.idp.cien.max", "34.1", 39.3), ("def.hopper.cien.min", "34.1", 3.9), ("def.hopper.cien.media", "34.1", 11.8), ("def.hopper.cien.max", "34.1", 15.7),
        ("def.walker.cien.min", "34.4", 3.2), ("def.walker.cien.media", "34.4", 8.7), ("def.walker.cien.max", "34.4", 15.7),
        ("def.idp.amplios.uniforme", "guion", 35.8), ("def.idp.amplios.optuna", "guion", 39.5), ("def.idp.limitados.uniforme", "15", 14.1), ("def.idp.limitados.optuna", "15", 38.3),
        ("def.mal.sinborrar.ap", "39.1", 6.3), ("def.mal.rala.ap", "39.1", 11.6), ("def.mal.sinborrar.ap.fracasos", "39.1", 9), ("def.mal.rala.ap.fracasos", "39.1", 8),
        ("def.idp.senal.cae", "60.5", 75), ("def.idp.senal.sigue", "60.5", 2), ("def.idp.uniforme.sanas", "60.7", 0), ("def.hopper.uniforme.sanas", "60.7", 60), ("def.walker.uniforme.sanas", "60.7", 94),
        ("def.idp.ap.sanas", "60.7", 90), ("def.hopper.ap.sanas", "60.7", 74), ("def.walker.ap.sanas", "60.7", 60),
        ("def.idp.ql", "57.1", 36.9), ("def.pub.idp", "guion", 48.7), ("def.pub.hopper.max", "guion", 18.3), ("def.pub.walker.es", "guion", 32.7)):
    control(sec, clave, v, *ic)
