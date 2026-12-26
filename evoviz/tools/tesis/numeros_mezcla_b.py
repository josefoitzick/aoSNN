"""Capítulo 4, ¿Importa la mezcla?, segunda mitad: por qué una mezcla mala arruina la red.

    tamcausa.<brazo>            la prueba de causa del doble péndulo: nivel de cada tamaño de red; .neuronas, .conexiones, .fracasos
    tamcausa.menos.<brazo>      tamaño normal menos ese brazo, semilla por semilla; tamcausa.<brazo>.sueltas, entradas que perdieron su conexión a un motor
    tamcausa.tope               la mezcla uniforme con un tope de 16 neuronas ocultas (noviembre); tamcausa.tope.sin, sin tope y con las mismas semillas
    crecen.<robot>.crece        neuronas que suma la red en la corrida (NEAT estándar); .difieren, entre la más chica y la más grande de las 20 redes;
                                .amplios_estandar, lo que suma con esas mismas tasas en 150 redes × 1000 generaciones
    tresen.con, tresen.sin      doble péndulo, media corrida: nivel con las tres señales y sin alguna; tresen.<metodo>.conservan, desde las 10 peores mezclas
    tresen.pierden.<senal>      de las redes que perdieron alguna, cuántas perdieron ésa; tresen.antes.*, la regla escrita antes de abrir estas redes
    senper.<robot>.<metodo>     entradas que quedaron sin conexión directa a un motor, de cada 100; .cuenta, lo que da (1 − f) ^ motores; .camino, sin ningún camino
                                .quedan y .parte, conexiones entre sensores y motores que siguen ahí: cuántas y qué parte (la f de la cuenta)
    estanca.<robot>.<mezcla>    nivel a mitad de la corrida (.mitad) y al final (.fin), lo que cambia (.cambio) y las neuronas (.neuronas);
                                .examen y .temprano, el examen de la red que entregan esas corridas y en cuántas nació en la primera mitad
    redfin.<metodo>             la red dibujada de cada método, con la generación en que nació; redfin.<robot>.<metodo>.sana, .llena y .falta, con qué red terminan sus corridas
"""
import numpy as np

from banco import SORTEOS, bordes, control, media_ic, numeros
from estilo import LOS3, METODOS, ROBOTS

PEORES = ("mala", "uniforme", "ap")                                                # los tres métodos que se midieron en los tres robots


# --------------------------------------------------------------------------------------------------------------- el tamaño como causa (péndulo)

TAMANOS = {"normal": "tamaño normal", "c050": "la mitad de las conexiones", "c025": "un cuarto de las conexiones", "c012": "un octavo de las conexiones",
           "n4": "cuatro veces las neuronas", "n4c4": "cuatro veces las neuronas y las conexiones",
           "q050": "la mitad de las conexiones, sorteadas y fijas", "q025": "un cuarto, sorteadas y fijas", "q012": "un octavo, sorteadas y fijas"}


@numeros
def tamano(N):
    T = N.csv("results/tamano.csv"); T = T[T.robot == "idp"]; optuna = N["p10.idp.optuna"].valor; de = dict(seccion="40.1", fuente="results/tamano.csv")
    X = {b: {s: [e] for s, e in zip(g.semilla, g.examen)} for b, g in T.groupby("brazo")}                             # {semilla: [examen]}: se compara semilla con semilla
    n0, c0 = N["robot.idp.neuronas"].valor, N["robot.idp.conexiones"].valor                                           # la red inicial: 20 y 36
    for b, nombre in TAMANOS.items():
        g = T[T.brazo == b]
        N.media(f"tamcausa.{b}", g.examen.to_numpy(), "s", completa=20, nombre=f"Doble péndulo, red con {nombre}" if b != "normal" else "Doble péndulo, red de tamaño normal", **de)
        N.pon(f"tamcausa.{b}.neuronas", g.neuronas.mean() * n0, "neuronas", 0, n=len(g), **de); N.pon(f"tamcausa.{b}.conexiones", g.conexiones.mean() * c0, "conexiones", 0, n=len(g), **de)
        N.cuenta(f"tamcausa.{b}.fracasos", int((g.examen < optuna / 2).sum()), len(g), **de); N.pon(f"tamcausa.{b}.obedece", 100 * g.obedece.median(), "%", 0, **de)
        if b != "normal": N.resta(f"tamcausa.menos.{b}", X["normal"], X[b], "s", **de)
    parte = lambda *bb: {s: [np.mean([X[b][s][0] for b in bb]) / optuna] for s in X["normal"]}                        # noqa: E731  en fracción de la mezcla de Optuna, como la regla
    N.resta("tamcausa.regla", parte("normal"), parte("c012", "n4"), nivel=98.3, dec=2, nombre="Tamaño normal menos los dos extremos, en partes del nivel de Optuna, intervalo de 98.3 %", **de)
    N.resta("tamcausa.elegir", parte("c012", "c025", "c050"), parte("q012", "q025", "q050"), nivel=98.3, dec=2, **de)
    N.resta("tamcausa.agranda", parte("normal"), parte("n4c4"), dec=2, **de); N.resta("tamcausa.forma", parte("n4c4"), parte("n4"), dec=2, **de)
    N.resta("tamcausa.quietas", X["c050"], X["q050"], "s", nombre="Mitad de las conexiones: elegirlas menos sortearlas", **de)
    E = N.csv("evoviz/tesis/datos/tamano_sensores.csv").set_index("brazo"); P = N.csv("evoviz/tesis/datos/tope_neuronas.csv")
    for b in TAMANOS: N.pon(f"tamcausa.{b}.sueltas", E.sin_directa[b], "%", 0, n=int(E.redes[b]), seccion="60.5", fuente="evoviz/tesis/datos/tamano_sensores.csv", nombre="Red de tamaño normal: entradas sin conexión directa a un motor" if b == "normal" else "")
    P = P[P.semilla.isin(P[P.corrida == "tope de 16"].semilla)]                                                       # las mismas 10 semillas en los dos lados, como en la 16.3
    for k, q in (("tope", "tope de 16"), ("tope.sin", "sin tope")):                                                   # por qué un tope de neuronas no arregla a la uniforme
        g = P[P.corrida == q]; de = dict(seccion="16.3", fuente="evoviz/tesis/datos/tope_neuronas.csv")
        N.media(f"tamcausa.{k}", g.examen.to_numpy(), "s", nombre="Doble péndulo, mezcla uniforme con un tope de 16 neuronas ocultas" if k == "tope" else "", **de); N.pon(f"tamcausa.{k}.sueltas", 100 * (g.sin_directa / g.entradas).mean(), "%", 0, n=len(g), **de)
    N.pon("tamcausa.empates.conexiones", 13, "conexiones", 0, n=20, seccion="38.1", fuente="docs/metodologia-aos.md, sección 38.1 (las corridas están en mullo)",
          nombre="La uniforme con la regla de empates original: conexiones al final (mediana)")                      # sus neuronas y su nivel están en cuentat.empates


for clave, v, *ic in (("normal", 37.1), ("c050", 34.3), ("c025", 17.0), ("c012", 3.2), ("n4", 3.0), ("n4c4", 24.3), ("q050", 7.7), ("q025", 2.1),
                      ("normal.neuronas", 22), ("normal.conexiones", 36), ("c050.neuronas", 20), ("c050.conexiones", 18), ("c025.conexiones", 9), ("c012.conexiones", 5),
                      ("n4.neuronas", 80), ("n4.conexiones", 35), ("n4c4.neuronas", 80), ("n4c4.conexiones", 143), ("c012.obedece", 65),
                      ("regla", 0.94, 0.85, 1.04), ("elegir", 0.40, 0.34, 0.46), ("agranda", 0.36, 0.20, 0.52), ("forma", 0.59, 0.45, 0.73)):
    control("40.1", f"tamcausa.{clave}", v, *ic)
control("16.3", "tamcausa.tope", 16.6); control("16.3, 16.6 / 1.23", "tamcausa.tope.sin", 13.5)


# --------------------------------------------------------------------------------------------------------------------- las 20 redes crecen juntas

@numeros
def crecen(N):
    T = N.csv("results/crecen_juntas.csv"); T = T[T.brazo == "ref_defecto"]; todas = 0
    for r in LOS3:
        g, R = T[T.robot == r], ROBOTS[r]; dif = g.maximo - g.minimo; fin, ini = g[g.gen == g.gen.max()], g[g.gen == 0]; de = dict(seccion="14", fuente="results/crecen_juntas.csv", n=g.semilla.nunique())
        N.pon(f"crecen.{r}.crece", (fin.set_index("semilla").promedio - ini.set_index("semilla").promedio).mean(), "neuronas", 0, nombre=f"NEAT estándar, {R.nombre}: lo que crece la red en la corrida", **de)
        N.pon(f"crecen.{r}.difieren", dif.median(), "neuronas" if dif.median() > 1 else "neurona", 0, nombre=f"NEAT estándar, {R.nombre}: entre la más chica y la más grande de las 20", **de)
        N.pon(f"crecen.{r}.a_lo_mas", dif.max(), "neuronas", 0, **de); N.pon(f"crecen.{r}.fin", fin.promedio.mean(), "neuronas", 0, **de)
        V = N.csv(f"results/quien_mueve/limitados_{r}.csv"); A = N.csv(f"results/quien_mueve/amplios_{r}.csv"); e = V[V.brazo == "ref_defecto"]; todas += len(V) + len(A); de = dict(seccion="14", fuente=f"results/quien_mueve/limitados_{r}.csv")
        N.pon(f"crecen.{r}.corridas", len(V), "corridas", 0, **de)
        N.pon(f"crecen.{r}.dispersion", 100 * (2 ** V.ds_n.median() - 1), "%", 0, n=len(V), **de)                     # cuánto se aparta una red del tamaño medio de su población
        N.pon(f"crecen.{r}.puntaje", V.rho_n.median(), "", 2, n=len(V), nombre=f"{R.nombre}: relación entre tamaño y puntaje dentro de la población", **de)
        N.pon(f"crecen.{r}.operadores", np.corrcoef(V.nG - V.n0, V.op_n)[0, 1], "", 2, n=len(V), **de)
        N.pon(f"crecen.{r}.ponen", e.op_n.mean(), "neuronas", 0, n=len(e), **de); N.pon(f"crecen.{r}.seleccion", e.sel_n.mean(), "neuronas", 0, n=len(e), **de)      # NEAT estándar, 20 corridas
        N.pon(f"crecen.{r}.crece20", (e.nG - e.n0).mean(), "neuronas", 0, n=len(e), **de)
        N.pon(f"crecen.{r}.puntaje_estandar", e.rho_n.median(), "", 2, n=len(e), **de)
        N.pon(f"crecen.{r}.amplios", (A.nG - A.n0).median(), "neuronas", 0, n=len(A), seccion="11", fuente=f"results/quien_mueve/amplios_{r}.csv")      # todas las mezclas juntas: no se compara con .crece
        q = A[A.brazo == "ref_defecto"]; N.pon(f"crecen.{r}.amplios_estandar", (q.nG - q.n0).mean(), "neuronas", 0, n=len(q), seccion="11", fuente=f"results/quien_mueve/amplios_{r}.csv",
                                               nombre=f"NEAT estándar, {R.nombre}: lo que crece la red con 150 redes × 1000 generaciones")
    f = N.csv("results/quien_mueve/filtro_pendulo.csv"); N.pon("crecen.corridas", todas + len(f), "corridas", 0, nombre="Corridas en que se siguió el tamaño de cada hijo y de su padre")
    m, s = (t[t.brazo.str.fullmatch(r"m\d+")].groupby("brazo")[["n0", "nG", "op_n", "sel_n"]].mean() for t in (f[f.semilla.isin((801, 802))], N.csv("results/quien_mueve/sin_robot_idp.csv")))
    i = m[(s.nG > 2 * s.n0).reindex(m.index)]; de = dict(n=len(i), seccion="34", fuente="results/quien_mueve/filtro_pendulo.csv")      # las que más que duplican la red también con el puntaje al azar
    N.pon("crecen.inflan", len(i), "mezclas", 0, **de); N.pon("crecen.inflan.ponen", i.op_n.median(), "neuronas", 0, **de); N.pon("crecen.inflan.quita", -i.sel_n.median(), "neuronas", 0, **de)
    a, b = (np.log(x.nG / x.n0).to_numpy() for x in (m, s.reindex(m.index))); k = np.random.default_rng(1).integers(0, len(a), (SORTEOS, len(a)))      # cien mezclas: tamaño final con el robot y con el puntaje sorteado
    r = lambda a, b: ((a - a.mean(-1, keepdims=True)) * (b - b.mean(-1, keepdims=True))).mean(-1) / (a.std(-1) * b.std(-1))                          # noqa: E731
    N.pon("crecen.azar", r(a, b), "", 2, ic=bordes(r(a[k], b[k])), n=len(a), seccion="34", fuente="results/quien_mueve/sin_robot_idp.csv", nombre="Doble péndulo, cien mezclas: relación entre el tamaño final con el robot y con el puntaje sorteado al azar")
    de = dict(n=len(m), seccion="34"); N.pon("crecen.azar.robot", m.nG.mean(), "neuronas", 0, fuente="results/quien_mueve/filtro_pendulo.csv", **de)      # con el robot quedan algo más grandes: van juntos, no son iguales
    N.pon("crecen.azar.sorteo", s.nG.reindex(m.index).mean(), "neuronas", 0, fuente="results/quien_mueve/sin_robot_idp.csv", **de)
    pasa, pasa0 = m.nG > 1.1 * m.n0, (s.nG > 1.1 * s.n0).reindex(m.index); N.pon("crecen.azar.pasan", pasa.sum(), "mezclas", 0, fuente="results/quien_mueve/filtro_pendulo.csv", **de)
    N.pon("crecen.azar.pasan0", pasa0.sum(), "mezclas", 0, fuente="results/quien_mueve/sin_robot_idp.csv", **de); N.pon("crecen.azar.mismas", (pasa & pasa0).sum(), "mezclas", 0, **de)


for clave, v in (("idp.difieren", 2), ("hopper.difieren", 1), ("walker.difieren", 2), ("idp.fin", 378), ("hopper.fin", 391), ("walker.fin", 407), ("idp.corridas", 892), ("hopper.corridas", 886), ("walker.corridas", 801),
                 ("idp.dispersion", 2), ("hopper.dispersion", 2), ("walker.dispersion", 1), ("idp.puntaje", 0.00), ("hopper.puntaje", -0.01), ("walker.puntaje", 0.00), ("idp.operadores", 0.89), ("hopper.operadores", 0.92),
                 ("walker.operadores", 0.96), ("azar", 0.94), ("corridas", 3469), ("inflan", 46), ("inflan.ponen", 348), ("inflan.quita", 13), ("azar.pasan", 72), ("azar.pasan0", 63), ("azar.mismas", 63), ("idp.amplios", 2), ("hopper.amplios", 5), ("walker.amplios", 8)):
    control("cuaderno, 28", f"crecen.{clave}", v)


# ------------------------------------------------------------------------------------------------------------------- las tres señales del péndulo

@numeros
def tres_senales(N):
    """Una red «conserva» una señal si sus dos entradas (una por sentido) tienen una conexión directa, encendida y con peso, a un motor. tiene = 1: conserva las tres."""
    T = N.csv("results/tres_sensores.csv"); C = T[T.conjunto == "cien"]; parejas = C[C.corrida.str.fullmatch(r"m\d+/s80[12]")]           # las cien mezclas con las mismas dos semillas
    linea = float(next(x for x in N.texto("results/sano_media_corrida.txt").split("\n") if x.startswith("idp")).split()[1]) / 2          # la mitad de lo que da Optuna a media corrida
    N.pon("tresen.linea", linea, "s", 1, seccion="34", fuente="results/sano_media_corrida.txt", nombre="Doble péndulo, media corrida: bajo este nivel una corrida fracasa")
    N.pon("tresen.optuna", 2 * linea, "s", 1, seccion="34", fuente="results/sano_media_corrida.txt")
    for nom, t, que in (("", parejas, ", las cien mezclas"), ("todas.", C, "")):
        de = dict(seccion="60.5", fuente="results/tres_sensores.csv"); con, sin = t[t.tiene == 1], t[t.tiene == 0]; mal = t.examen < linea
        N.pon(f"tresen.{nom}redes", len(t), "redes", 0, **de)
        for k, g, x in (("con", con, "conserva las tres señales"), ("sin", sin, "perdió alguna de las tres señales")):
            v = {m: list(q.examen) for m, q in g.groupby(g.corrida.str.split("/").str[0])} if not nom else list(g.examen)                # el intervalo sortea mezclas, con sus dos redes
            N.pon(f"tresen.{nom}{k}", g.examen.mean(), "s", 1, ic=_ic(v), n=len(g), nombre=f"Doble péndulo{que}: nivel si la red {x}" if que else "", **de)
            N.cuenta(f"tresen.{nom}{k}.fracasos", int((g.examen < linea).sum()), len(g), **de); N.pon(f"tresen.{nom}{k}.redes", len(g), "redes", 0, **de)
        N.pon(f"tresen.{nom}fracasan", mal.sum(), "redes", 0, **de); N.cuenta(f"tresen.{nom}fracasan.falta", int((t[mal].tiene == 0).sum()), int(mal.sum()), **de)
        N.cuenta(f"tresen.{nom}llegan.falta", int((t[~mal].tiene == 0).sum()), int((~mal).sum()), **de)
        N.pon(f"tresen.{nom}fracasan.parte", 100 * (t[mal].tiene == 0).mean(), "%", 0, **de); N.pon(f"tresen.{nom}llegan.parte", 100 * (t[~mal].tiene == 0).mean(), "%", 0, **de)
    N.cuenta("tresen.con.llenas", int(((parejas.tiene == 1) & (parejas.examen < linea) & (parejas.ocultas > 32)).sum()), int(((parejas.tiene == 1) & (parejas.examen < linea)).sum()), seccion="60.5", fuente="results/tres_sensores.csv")
    q = parejas[parejas.sin_motor.between(3, 9)]                                                                      # con las mismas entradas sueltas, de 3 a 9 de 18: ahí hay redes de las dos clases
    for k, g in (("con", q[q.tiene == 1]), ("sin", q[q.tiene == 0])):
        N.pon(f"tresen.mismas.{k}", g.examen.mean(), "s", 1, ic=_ic({m: list(x.examen) for m, x in g.groupby(g.corrida.str.split("/").str[0])}), n=len(g), seccion="60.5", fuente="results/tres_sensores.csv",
              nombre=f"Doble péndulo, cien mezclas, redes con 3 a 9 entradas sueltas: nivel si {'conserva las tres señales' if k == 'con' else 'perdió alguna'}")
    D = N.csv("evoviz/tesis/datos/senales_perdidas.csv"); de = dict(seccion="60.5", fuente="evoviz/tesis/datos/senales_perdidas.csv"); tres = ["angulo", "abajo", "arriba"]
    q = D[(D.conjunto == "cien") & D.grupo.str.fullmatch(r"m\d+") & D.semilla.isin((801, 802))]; q = q[q[tres].min(axis=1) == 0]             # las redes de la figura que perdieron alguna: cuál
    for k, que in zip(tres, ("el ángulo entre las dos barras", "el giro de la barra de abajo", "el giro de la barra de arriba")):
        N.cuenta(f"tresen.pierden.{k}", int((q[k] == 0).sum()), len(q), nombre=f"Doble péndulo, cien mezclas: de las redes que perdieron alguna señal, las que perdieron {que}", **de)
    q = D[(D.utiles <= 4) & D.entradas.between(9, 15)]; v = {k: q[q.seis == k].groupby(["conjunto", "grupo"]).examen.mean() for k in (0, 1)}      # la regla escrita antes (golpe/regla3.md): cada mezcla pesa lo mismo
    j = v[0].index.union(v[1].index); a, b = (v[k].reindex(j).to_numpy() for k in (0, 1)); i = np.random.default_rng(1).integers(0, len(j), (SORTEOS, len(j)))
    N.pon("tresen.antes.sin", a[~np.isnan(a)].mean(), "s", 1, n=int((q.seis == 0).sum()), **de); N.pon("tresen.antes.con", b[~np.isnan(b)].mean(), "s", 1, n=int((q.seis == 1).sum()), **de)
    N.pon("tresen.antes.razon", np.nanmean(a) / np.nanmean(b), "", 2, ic=bordes(np.nanmean(a[i], 1) / np.nanmean(b[i], 1)), n=len(q), nombre="Doble péndulo: nivel sin alguna de las tres señales, en partes del nivel con las tres (regla escrita antes)", **de)
    for m, c in (("mala", "mala"), ("uniforme", "parejo"), ("estandar", "estandar"), ("optuna", "optuna"), ("ap", "ap"), ("rlqn", "ql")):
        t = T[T.conjunto == c]; de = dict(seccion="60.5", fuente="results/tres_sensores.csv"); con, sin = t[t.tiene == 1].examen, t[t.tiene == 0].examen
        N.cuenta(f"tresen.{m}.conservan", int((t.tiene == 1).sum()), len(t), nombre=f"Doble péndulo, {METODOS[m].nombre}: redes que conservan las tres señales", **de)
        N.pon(f"tresen.{m}.con", con.mean() if len(con) else None, "s", 1, n=len(con), **de); N.pon(f"tresen.{m}.sin", sin.mean() if len(sin) else None, "s", 1, n=len(sin), llega="ninguna", **de)
    u, o = N["p10.idp.uniforme"].valor, N["p10.idp.optuna"].valor; N.pon("tresen.explica", 100 * (N["tresen.uniforme.con"].valor - u) / (o - u), "%", 0, seccion="60.5", nombre="Parte de lo que le falta a la uniforme que se explica por perder una señal")
    A = N.csv("evoviz/tesis/datos/apagar_entradas.csv").set_index("entrada"); tres = A.loc[[4, 5, 12, 13, 14, 15]]; otras = A.drop(tres.index); de = dict(n=int(A.redes.iloc[0]), seccion="60.5", fuente="evoviz/tesis/datos/apagar_entradas.csv")
    N.pon("tresen.apagar.redes", A.redes.iloc[0], "redes", 0, **de); N.pon("tresen.apagar.tres", 100 * tres.conserva.max(), "%", 0, nombre="Lo más que conserva una red hecha al apagarle una entrada de las tres señales", **de)
    N.pon("tresen.apagar.otras", 100 * otras.conserva.min(), "%", 0, **de); N.pon("tresen.apagar.menos", 100 * tres.conserva.min(), "%", 0, **de)


def _ic(v):
    """El intervalo de 95 % de un promedio por red. Con {mezcla: [nivel de cada red]} se sortean mezclas enteras, con todas sus redes."""
    if not isinstance(v, dict): return media_ic(v)[1]
    s, n = (np.array([f(x) for x in v.values()], float) for f in (sum, len)); i = np.random.default_rng(1).integers(0, len(s), (SORTEOS, len(s)))
    return bordes(s[i].sum(1) / n[i].sum(1))


for clave, v in (("todas.redes", 380), ("todas.fracasan", 221), ("todas.fracasan.parte", 75), ("todas.llegan.parte", 2), ("todas.sin", 4.9), ("todas.con", 26.3), ("mala.conservan", 5), ("uniforme.conservan", 28), ("estandar.conservan", 36),
                 ("ap.conservan", 48), ("rlqn.conservan", 50), ("optuna.conservan", 40), ("linea", 18.2), ("antes.sin", 5.3), ("antes.con", 19.4)):
    control("60.5", f"tresen.{clave}", v)
control("60.5", "tresen.antes.razon", 0.27, 0.20, 0.35)


# --------------------------------------------------------------------------------------------------------------------- cuántos sensores se pierden

@numeros
def sensores(N):
    S = N.csv("results/sensores_perdidos.csv").set_index(["robot", "metodo"]); M = N.csv("evoviz/tesis/datos/redes_medidas.csv")
    for r in LOS3:
        R = ROBOTS[r]; motores = 2 * int(N[f"robot.{r}.motores"].valor); N.pon(f"senper.{r}.motores", motores, "neuronas de motor", 0, seccion="60.5", fuente="src/genome.cpp", nombre=f"{R.nombre}: neuronas de motor a las que llega cada entrada")
        N.pon(f"senper.{r}.mitad", 2 ** motores, "", 0, seccion="60.5", fuente="cuenta"); N.pon(f"senper.{r}.entradas", 2 * N[f"robot.{r}.sensores"].valor, "entradas", 0, fuente="src/genome.cpp")   # 1 de cada 4, 64 y 4096
        for m, c in zip(PEORES, ("mala", "parejo", "ap")):
            q = S.loc[(r, c)]; g = M[(M.robot == r) & (M.metodo == m)]; de = dict(seccion="60.5", fuente="results/sensores_perdidos.csv", n=int(q.redes))
            N.pon(f"senper.{r}.{m}", q.perdidos, "%", 0, ic=_ic({k: list(100 * x.sin_directa / x.entradas) for k, x in g.groupby("mezcla")}), nombre=f"{R.nombre}, {METODOS[m].nombre}: entradas sin conexión directa a un motor", **de)
            N.pon(f"senper.{r}.{m}.cuenta", q.cuenta, "%", 0, **de); N.pon(f"senper.{r}.{m}.examen", q.examen, R.unidad, 1, **de)
            N.pon(f"senper.{r}.{m}.camino", 100 * (g.sin_camino / g.entradas).mean(), "%", 0, n=len(g), seccion="60.5", fuente="evoviz/tesis/datos/redes_medidas.csv")
            N.pon(f"senper.{r}.{m}.directa", 100 * (g.sin_directa / g.entradas).mean(), "%", 0, n=len(g), seccion="60.5", fuente="evoviz/tesis/datos/redes_medidas.csv")
            # de las conexiones que unen una entrada con una neurona de motor (36, 132 y 408 al partir), cuántas quedan; con ellas se rehace la cuenta, red por red
            f = g.directas / g.entradas / motores; de = dict(n=len(g), seccion="60.5", fuente="evoviz/tesis/datos/redes_medidas.csv"); N.pon(f"senper.{r}.{m}.rehecha", 100 * ((1 - f) ** motores).mean(), "%", 0, **de)
            N.pon(f"senper.{r}.{m}.quedan", g.directas.mean(), "conexiones", 0, **de); N.pon(f"senper.{r}.{m}.parte", 100 * f.mean(), "%", 0, nombre=f"{R.nombre}, {METODOS[m].nombre}: conexiones entre sensores y motores que quedan", **de)
        g = M[(M.robot == r) & (M.metodo == "rlqn")]
        if len(g): N.pon(f"senper.{r}.rlqn", 100 * (g.sin_directa / g.entradas).mean(), "%", 0, n=len(g), seccion="60.5", fuente="evoviz/tesis/datos/redes_medidas.csv", nombre=f"{R.nombre}, {METODOS['rlqn'].nombre}: entradas sin conexión directa a un motor")


for r, m, v, cuenta, ex in (("idp", "mala", 65, 64, 2.8), ("idp", "uniforme", 45, 46, 16.5), ("idp", "ap", 7, 8, 36.9), ("hopper", "mala", 42, 40, 6.0), ("hopper", "uniforme", 29, 29, 13.4), ("hopper", "ap", 1, 2, 12.3),
                            ("walker", "mala", 13, 13, 8.0), ("walker", "uniforme", 2, 1, 11.7), ("walker", "ap", 0, 0, 10.4)):
    control("60.5", f"senper.{r}.{m}", v); control("60.5", f"senper.{r}.{m}.cuenta", cuenta); control("60.5", f"senper.{r}.{m}.examen", ex); control("60.5, rehecho desde las redes", f"senper.{r}.{m}.directa", v); control("60.5, rehecho desde las redes", f"senper.{r}.{m}.rehecha", cuenta)


# ------------------------------------------------------------------------------------------------------------------- NEAT deja de mejorar al llenarse

@numeros
def estanca(N):
    """El nivel de un momento es el promedio de tres mediciones seguidas (cada 375 generaciones), para que no mande una sola."""
    T, E = N.csv("evoviz/tesis/datos/estanca.csv"), N.csv("evoviz/tesis/datos/estanca_entrega.csv"); nombre = {"estandar": "NEAT estándar", "pesos": "cargada a los pesos", "uniforme": "uniforme"}
    for r in LOS3:
        R = ROBOTS[r]
        for m, q in nombre.items():
            g = T[(T.robot == r) & (T.mezcla == m)]; de = dict(seccion="14", fuente="evoviz/tesis/datos/estanca.csv")
            en = {k: g[g.gen.isin(gg)].groupby("semilla").nivel.mean() for k, gg in (("mitad", (3375, 3750, 4125)), ("fin", (6750, 7125, 7500)))}
            for k, v in en.items(): N.media(f"estanca.{r}.{m}.{k}", v.to_numpy(), R.unidad, completa=20, nombre=f"{R.nombre}, {q}: {'a mitad de la corrida' if k == 'mitad' else 'al final'}" if m == "estandar" else "", **de)
            N.resta(f"estanca.{r}.{m}.cambio", *({s: [x] for s, x in en[k].items()} for k in ("fin", "mitad")), R.unidad, **de)
            N.pon(f"estanca.{r}.{m}.neuronas", g[g.gen == 7500].neuronas.median(), "neuronas", 0, n=g.semilla.nunique(), nombre=f"{R.nombre}, {q}: neuronas al final" if m == "estandar" else "", **de)
            e = E[(E.robot == r) & (E.mezcla == m)]; de["fuente"] = "evoviz/tesis/datos/estanca_entrega.csv"; N.media(f"estanca.{r}.{m}.examen", e.examen.to_numpy(), R.unidad, completa=20, **de)
            N.cuenta(f"estanca.{r}.{m}.temprano", int((e.generacion < 3750).sum()), len(e), **de)


for r, m, a, b, n in (("idp", "estandar", 11.9, 9.6, 375), ("idp", "uniforme", 6.9, 9.2, 406), ("idp", "pesos", 30.3, 32.5, 22), ("hopper", "estandar", 8.1, 8.3, 375), ("hopper", "uniforme", 12.7, 13.6, 31), ("hopper", "pesos", 10.2, 11.6, 32),
                      ("walker", "estandar", 6.2, 6.5, 407), ("walker", "uniforme", 9.2, 11.2, 55), ("walker", "pesos", 7.1, 8.4, 57)):
    for k, v in (("mitad", a), ("fin", b), ("neuronas", n)):
        if (r, m, k) not in (("idp", "pesos", "mitad"), ("walker", "pesos", "neuronas")): control("cuaderno, 29", f"estanca.{r}.{m}.{k}", v)      # esos dos son 30.2497 y 57.50: el cuaderno los redondeó a 30.3 y 57


# ------------------------------------------------------------------------------------------------------------------- la red que entrega cada método

@numeros
def finales(N):
    J = N.json("evoviz/tesis/datos/redes_finales.json"); M = N.csv("evoviz/tesis/datos/redes_medidas.csv")
    for m, q in J.items():
        de = dict(seccion="60.2", fuente=q["de"]); N.pon(f"redfin.{m}.neuronas", len(q["roles"]), "neuronas", 0, **de); N.pon(f"redfin.{m}.conexiones", len(q["conexiones"]), "conexiones", 0, **de)
        N.pon(f"redfin.{m}.generacion", q["generacion"], "", 0, **de); N.pon(f"redfin.{m}.sueltas", len(q["sin_camino"]), "entradas", 0, **de); N.pon(f"redfin.{m}.examen", q["examen"], "s", 1, nombre=f"La red dibujada de {METODOS[m].nombre}: su examen", **de)
    for (r, m), g in M.groupby(["robot", "metodo"]):                                                                  # lo típico de las redes que se entregan
        N.pon(f"redfin.{r}.{m}.generacion", g.generacion.median(), "", 0, n=len(g), seccion="60.2", fuente="evoviz/tesis/datos/redes_medidas.csv")
        for c in ("neuronas", "conexiones", "sin_camino"): N.pon(f"redfin.{r}.{m}.{c}", g[c].median(), {"sin_camino": "entradas"}.get(c, c), 0, n=len(g), seccion="60.2", fuente="evoviz/tesis/datos/redes_medidas.csv")
    P = N.csv("results/red_final_peores10*.csv")                                                                      # con qué red termina la población; el segundo archivo es de xi (analysis/red_final.py)
    for r in LOS3:
        g = P[P.robot == r]; brazo = {"mala": r"m\d+__fija", "uniforme": r"m\d+__uniforme", "ap": r"m\d+__ap", "rlqn": r"m\d+__rlqn", "estandar": "estandar", "optuna": "optuna"}
        for m, patron in brazo.items():
            de = dict(seccion="60.7", fuente="results/red_final_peores10_xi.csv" if m == "rlqn" and r != "idp" else "results/red_final_peores10.csv"); t = g[g.brazo.str.fullmatch(patron)]; nota = ""
            if r == "walker" and m == "optuna": t = g[g.brazo.str.fullmatch(brazo["uniforme"])]; nota = " (es la uniforme)"
            falta = t.tienen < 0.5; llena = ~falta & (t.ocultas > 32); llega = {("walker", "rlqn"): "27 de diciembre", ("walker", "estandar"): "29 de diciembre"}.get((r, m), "sin medir" if not len(t) else "")
            for k, v in (("falta", falta), ("llena", llena), ("sana", ~falta & ~llena), ("ocultas", t.ocultas > 32)):
                N.pon(f"redfin.{r}.{m}.{k}", 100 * v.mean() if len(t) else None, "%", 0, n=len(t), llega=llega, nombre=f"{ROBOTS[r].nombre}, {METODOS[m].nombre}{nota}: corridas que terminan con la red sana" if k == "sana" and len(t) else "", **de)
        sanas = g[(g.tienen >= 0.5) & (g.ocultas <= 32)]; v = {}                                                      # AP y la uniforme, sólo entre las corridas que terminan sanas: {mezcla: exámenes}
        for m in ("ap", "uniforme"): q = sanas[sanas.brazo.str.fullmatch(brazo[m])]; v[m] = {k: list(x.examen) for k, x in q.groupby(q.brazo.str[:4])}
        if not all(v.values()): continue                                                                              # en el péndulo la uniforme no deja ninguna sana
        for m, x in v.items(): N.pon(f"redfin.{r}.{m}.entre_sanas", np.mean([e for y in x.values() for e in y]), ROBOTS[r].unidad, 1, ic=_ic(x), n=sum(map(len, x.values())), **de)
    V = N.csv("results/red_final_campanas_viejas.csv"); V["clase"] = np.where(V.tienen < 0.5, "falta", np.where(V.ocultas > 32, "llena", "sana")); de = dict(seccion="60.7", fuente="results/red_final_campanas_viejas.csv")
    N.pon("redfin.viejas.corridas", len(V), "corridas", 0, **de)                                                      # las mismas tres clases en corridas de noviembre y diciembre. No es una prueba aparte: están todas entre las 5863 redes viejas de donde salió la definición (metodología 60)
    for (r, c), g in V.groupby(["robot", "clase"]):
        N.pon(f"redfin.viejas.{r}.{c}", g.examen.mean(), ROBOTS[r].unidad, 1, n=len(g), **de)
        for t, x in g.groupby("campana"): N.pon(f"redfin.viejas.{r}.{c}.{t}", x.examen.mean(), ROBOTS[r].unidad, 1, n=len(x), **de)


for r, m, sana in (("idp", "mala", 0), ("idp", "uniforme", 0), ("idp", "estandar", 0), ("idp", "ap", 90), ("idp", "rlqn", 100), ("idp", "optuna", 100), ("hopper", "mala", 0), ("hopper", "uniforme", 60), ("hopper", "estandar", 0),
                   ("hopper", "ap", 74), ("hopper", "optuna", 100), ("walker", "mala", 10), ("walker", "uniforme", 94), ("walker", "ap", 60)):
    control("60.7", f"redfin.{r}.{m}.sana", sana)
control("60.7", "redfin.viejas.corridas", 2669)
for r, clases in (("idp", ((13.3, 12.2), (26.4, 32.6), (30.7, 36.1))), ("hopper", ((7.5, 7.0), (8.6, 9.5), (11.0, 13.2))), ("walker", (None, (9.4, 10.0), (9.9, 11.8)))):
    for c, dos in zip(("falta", "llena", "sana"), clases):
        for t, v in zip(("F1P20", "F2P20"), dos or ()): control("60.7", f"redfin.viejas.{r}.{c}.{t}", v)
control("60.7", "redfin.hopper.ap.entre_sanas", 12.9); control("60.7", "redfin.hopper.uniforme.entre_sanas", 14.4)
for r, m, v in (("idp", "ap", 10), ("idp", "uniforme", 96), ("hopper", "ap", 26), ("hopper", "uniforme", 30), ("walker", "ap", 40), ("walker", "uniforme", 6)): control("guion", f"redfin.{r}.{m}.ocultas", v)
