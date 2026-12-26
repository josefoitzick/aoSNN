"""Apoyo, Operadores: los números del tiempo, del efecto, del hijo y de las fichas (evoviz/tesis/datos/op_*.csv, que arma extrae_operadores_fichas.py).

    opc.<parametro>                       lo que dice el programa de cada operador: rangos y tamaño del cambio (neat-snn/include/neat/config.hpp)
    opt.<robot>.<operador>                AOS sin estado: de cada 100 momentos de la corrida, en cuántos es el que más pide
    opt.<robot>.distintos | parte         cuántos operadores distintos llegan a serlo en una corrida; cuánto pide para ese
    opt.<robot>.cambia                    de cada 100 anotaciones (una cada 150 generaciones), en cuántas el operador más pedido no es el de la anterior
    opt.<robot>.principio | final         lo que pide de borrar neurona en las primeras y en las últimas 1500 generaciones
    opt.amplios.<robot>.cambia | del_node   con recursos amplios: de cada 100 anotaciones, en cuántas cambia el operador más pedido; lo que pide de borrar neurona
    opef.<robot>.<operador>               cuánto cambia el nivel del robot por cada 10 de cada 100 hijos más, en las cien mezclas; con .ap, lo que pide el AOS sin estado en esa misma media corrida
    opra.<robot>.<operador>               correlación de rangos entre lo que cada mezcla le da al operador y el nivel: la medida que se fijó antes de leer las cien mezclas
    oph.<robot>.<operador>.<que>          de cada 100 hijos recién nacidos: igual, mejor, peor, pierde (más de un quinto de lo del padre), algo (peor, pero menos); hijos, cuántos se midieron
    oph.parecido.<pierde|premio>.<menos|mas>   ¿ordenan igual a los operadores los tres robots? (el premio contra los hijos que estropea está en appremio.<robot>.rompe)
    opf.recibe.<robot>.<operador>         AOS sin estado: de cada 100 hijos, cuántos nacen con ese cambio
    opf.golpe.<robot>.<operador>          lo que conserva de su examen una red ya entrenada si recibe una sola vez ese cambio
    opf.golpe.<robot>.conexiones          cuántas conexiones encendidas tienen esas redes (mediana); opf.golpe.hopper.<chicas|grandes>, Hopper al apagar una conexión, según el tamaño de la red
    opf.diez.<robot>.<operador>[.otras]   lo que le dan las 10 peores mezclas y las otras 90
    opf.cargan | agregan.<robot>[.otras]  de las 10 peores mezclas (y de las otras 90), cuántas piden borrar conexión, o agregar neurona, más del doble que la uniforme
    opf.une | motor                       cuántas conexiones nuevas unen un sensor con un motor; el doble péndulo con sus motores cambiados de tipo
    opf.sin.<operador>[.razon]            doble péndulo: la mezcla uniforme sin ese operador, y su razón con la uniforme
    opf.solo.<robot>.<operador>.<sube|baja>[.cuarto|.mitad][.razon]   esa sola tasa al triple o a un tercio, desde el comienzo o desde la generación 1875 o 3750
    opf.borran.<ap|uni>[.fracasan]        doble péndulo sin operadores que borren
"""
import re

import numpy as np
from scipy.stats import rankdata

from banco import bordes, control, numeros
from estilo import LOS3, OPERADORES, ORDEN_DATOS, ROBOTS, nombre_op

OPS = list(OPERADORES)
nombre = lambda o: nombre_op(o)[0].upper() + nombre_op(o)[1:]                                                  # noqa: E731


@numeros
def programa(N):
    """Los parámetros del programa. Ninguna corrida de la tesis los cambia, salvo el máximo de neuronas ocultas."""
    s = N.texto("include/neat/config.hpp"); v = lambda k: float(re.search(rf"\b{k}\s*=\s*(-?[\d.]+)", s)[1])       # noqa: E731
    f = dict(fuente="neat-snn/include/neat/config.hpp")
    for k, u, d in (("w_max", "", 0), ("w_sigma", "", 0), ("w_init_max", "", 0), ("add_node_in_weight", "", 0), ("i_offset_min", "", 0), ("i_offset_max", "", 0), ("i_offset_sigma", "", 0),
                    ("tau_min", "ms", 0), ("tau_max", "ms", 0), ("tau_log_sigma", "", 1), ("max_operator_tries", "", 0)): N.pon(f"opc.{k}", v(k), u, d, **f)
    for k in ("perturb_fraction", "p_excitatory", "crossover_prob"): N.pon(f"opc.{k}", 100 * v(k), "%", 0, **f)
    c = N.texto("datos_tesis/corridas/mullo/F1P20_idp/mjidp/ap_ranklin_b08/s701/config.txt"); N.pon("opc.max_hidden", float(re.search(r"max_hidden[ =]+(\d+)", c)[1]), "", 0, fuente="config.txt de las corridas")


@numeros
def tiempo(N):
    T = N.csv("evoviz/tesis/datos/op_tiempo.csv"); T = T[T.gen > 0]; f = dict(seccion="14, 26", fuente="evoviz/tesis/datos/op_tiempo.csv")
    for r in LOS3:
        t = T[T.robot == r]; M = t[OPS].to_numpy(); lider = M.argmax(1); n = t.semilla.nunique()
        for k, o in enumerate(OPS): N.pon(f"opt.{r}.{o}", 100 * (lider == k).mean(), "%", 0, n=n, **f)
        por = [100 * (lider[(t.semilla == s).to_numpy()] == OPS.index("del_node")).mean() for s in t.semilla.unique()]
        N.pon(f"opt.{r}.menos", min(por), "%", 0, n=n, **f); N.pon(f"opt.{r}.mas", max(por), "%", 0, n=n, **f)
        N.pon(f"opt.{r}.parte", M.max(1).mean(), "%", 0, n=n, **f)
        N.pon(f"opt.{r}.distintos", np.mean([len(set(lider[(t.semilla == s).to_numpy()])) for s in t.semilla.unique()]), "", 1, n=n, nombre=f"AOS sin estado, {ROBOTS[r].nombre}: operadores distintos que mandan alguna vez en una corrida", **f)
        N.pon(f"opt.{r}.cambia", np.mean([100 * (m[1:] != m[:-1]).mean() for m in (lider[(t.semilla == s).to_numpy()] for s in t.semilla.unique())]), "%", 0, n=n, nombre=f"AOS sin estado, {ROBOTS[r].nombre}: anotaciones en que cambia el operador más pedido (una cada 150 generaciones)", **f)
        for k, q in (("principio", t.gen <= 1500), ("final", t.gen > 6000)): N.pon(f"opt.{r}.{k}", t[q].del_node.mean(), "%", 0, n=n, nombre=f"AOS sin estado, {ROBOTS[r].nombre}: pide borrar neurona, {'primeras' if k == 'principio' else 'últimas'} 1500 generaciones", **f)
        N.pon(f"opt.{r}.pronto", int((lider[(t.gen == 150).to_numpy()] == OPS.index("del_node")).sum()), "", 0, n=n, **f)


@numeros
def tiempo_amplios(N):
    T = N.csv("evoviz/tesis/datos/op_tiempo_amplios.csv"); f = dict(seccion="26", fuente="evoviz/tesis/datos/op_tiempo_amplios.csv")
    for r, t in T.groupby("robot"):
        N.media(f"opt.amplios.{r}.cambia", t.cambia.tolist(), "%", 0, nombre=f"AOS sin estado, {ROBOTS[r].nombre}, recursos amplios: anotaciones en que cambia el operador más pedido (una cada 20 generaciones)", **f)
        N.media(f"opt.amplios.{r}.del_node", t.del_node.tolist(), "%", 0, nombre=f"AOS sin estado, {ROBOTS[r].nombre}, recursos amplios: pide borrar neurona", **f)


@numeros
def efecto(N):
    """La misma cuenta de neat-snn/analysis/fig_que_empuja.py: una recta del nivel contra las once tasas en las cien mezclas (un poco de cresta), y lo que cambia si un
    operador recibe 10 de cada 100 hijos más y los otros diez los ceden por igual. El valor se vuelve a calcular, porque la tabla lo guarda con dos decimales; el
    intervalo sale de ella (4000 sorteos de mezclas)."""
    T = N.csv("results/que_empuja.csv").set_index(["robot", "operador"]); E = N.csv("results/azar100_examenes.csv"); E = E[E.semilla.isin([801, 802])]
    M = dict(l.split() for l in N.texto("data/rates/azar100.txt").splitlines() if l.startswith("m")); mezclas = sorted(M); X = np.array([[float(v) for v in M[m].split(",")] for m in mezclas]); Z = X - X.mean(0)
    for r in LOS3:
        y = E[E.robot == r].groupby("mezcla").examen_m.mean().reindex(mezclas).to_numpy(); q = np.linalg.solve(Z.T @ Z + 0.05 * np.eye(11), Z.T @ (y - y.mean())); q = 0.1 * (q - (q.sum() - q) / 10)
        for o, v in zip(ORDEN_DATOS, q):
            t = T.loc[(r, o)]; assert abs(v - t.efecto_10) < 0.0051, f"el efecto de {o} en {r} da {v:.3f} y la tabla dice {t.efecto_10}"
            dec = 2 if min(abs(t.bajo), abs(t.alto)) < 0.05 else 1                                          # si un borde se redondea a cero, con dos decimales se ve de qué lado queda
            N.pon(f"opef.{r}.{o}", v, ROBOTS[r].unidad, dec, ic=(t.bajo, t.alto), n=200, seccion="34.4", fuente="results/que_empuja.csv", nombre=f"{nombre(o)}, {ROBOTS[r].nombre}: cambio del nivel con 10 de cada 100 hijos más" if t.bajo > 0 or t.alto < 0 else "")
            N.pon(f"opef.{r}.{o}.ap", t.parte_ap, "%", 0, n=10, seccion="26, 34.4", fuente="results/que_empuja.csv")
    N.pon("opef.firmes", int(((T.bajo > 0) | (T.alto < 0)).sum()), "", 0); N.pon("opef.todos", len(T), "", 0)


@numeros
def rangos(N):
    """La medida que se fijó antes de leer las cien mezclas (cuaderno, 22 dic, 21:18; neat-snn/analysis/azar100_operadores.py): correlación de rangos entre la parte de cada
    operador y el nivel. Había tres predicciones: más perturbar pesos, mejor, en Walker2d; más invertir signo, mejor, en Hopper; más agregar neurona, peor, en los dos."""
    E = N.csv("results/azar100_examenes.csv"); E = E[E.semilla.isin([801, 802])]; M = dict(l.split() for l in N.texto("data/rates/azar100.txt").splitlines() if l.startswith("m")); mezclas = sorted(M)
    X = np.array([[float(v) for v in M[m].split(",")] for m in mezclas]); I = np.random.default_rng(1).integers(0, 100, (4000, 100)); lugares = lambda a: rankdata(a, axis=0) - 50.5   # noqa: E731
    rho = lambda a, b: (a * b).sum(0) / np.sqrt((a * a).sum(0) * (b * b).sum(0))                                 # noqa: E731
    for r in LOS3:
        y = E[E.robot == r].groupby("mezcla").examen_m.mean().reindex(mezclas).to_numpy(); L = lugares(y[I].T)
        for k, o in enumerate(ORDEN_DATOS): N.pon(f"opra.{r}.{o}", rho(lugares(X[:, k]), lugares(y)), "", 2, ic=bordes(rho(lugares(X[I, k].T), L)), n=200, seccion="34.1, 34.4", nombre=f"{nombre(o)}, {ROBOTS[r].nombre}: cuánto lo pide cada mezcla contra el nivel (correlación de rangos)" if (r, o) in PREDICHO else "")


PREDICHO = {("walker", "perturb_w"), ("hopper", "flip_polarity"), ("hopper", "add_node"), ("walker", "add_node")}


@numeros
def hijo(N):
    T = N.csv("evoviz/tesis/datos/op_hijo.csv"); f = dict(fuente="evoviz/tesis/datos/op_hijo.csv", seccion="")
    T["algo"] = T.peor - T.pierde
    for r in LOS3:
        for o in OPS:
            t = T[(T.robot == r) & (T.operador == o)]
            for q in ("igual", "mejor", "peor", "pierde", "algo"): N.media(f"oph.{r}.{o}.{q}", t[q].tolist(), "%", 0, **f)
            N.pon(f"oph.{r}.{o}.hijos", t.hijos.sum(), "hijos", 0, **f)
    for q, que in (("pierde", "cuántos hijos estropea cada operador"), ("premio", "el premio de cada operador")):                    # ¿ordenan igual a los operadores los tres robots?
        C = T.groupby(["operador", "robot"])[q].mean().unstack().rank().corr().to_numpy()[np.triu_indices(3, 1)]
        N.pon(f"oph.parecido.{q}.menos", C.min(), "", 2, n=11, nombre=f"{que}: correlación de rangos entre los dos robots que menos se parecen", **f); N.pon(f"oph.parecido.{q}.mas", C.max(), "", 2, n=11, **f)
    N.pon("oph.hijos", T.groupby(["robot", "operador"]).hijos.sum().median(), "hijos", 0, **f); N.pon("oph.padres", 60, "", 0, **f)


# --------------------------------------------------------------------------------------------------------- lo que aparece en una sola ficha

@numeros
def recibe(N):
    """Pedir no es recibir: si el operador no se puede aplicar, se sortea otro, y el hijo puede quedar sin ninguno."""
    T = N.csv("evoviz/tesis/datos/op_reparto.csv"); T = T[T.metodo == "ap"].set_index(["robot", "operador"])
    for r in LOS3:
        for o in OPS: N.pon(f"opf.recibe.{r}.{o}", T.recibe[r, o], "%", 0, n=10, seccion="14, 26")


GOLPE = {"perturb_w": "mover sus pesos una vez", "toggle": "apagar una conexión", "add_node": "agregarle una neurona", "corta_10": "quitar 1 de cada 10 conexiones de sensor a motor"}


@numeros
def golpe(N):
    T = N.csv("evoviz/tesis/datos/op_golpe.csv")
    for (r, o), t in T.groupby(["robot", "operador"]): N.media(f"opf.golpe.{r}.{o}", (100 * t.conserva).tolist(), "%", 0, seccion="60.5", nombre=f"{ROBOTS[r].nombre}: lo que conserva una red ya entrenada tras {GOLPE[o]}")


@numeros
def golpe_tamano(N):
    """Apagar una conexión cuesta más en una red chica, también en Hopper. La regla estaba escrita antes de medir (neat-snn/logs/trabajo/entradas/golpe/regla2.md)."""
    T = N.csv("evoviz/tesis/datos/op_golpe_tamano.csv"); f = dict(seccion="60.5", fuente="evoviz/tesis/datos/op_golpe_tamano.csv"); H = T[T.robot == "hopper"]
    for r in LOS3: t = T[(T.robot == r) & (T.chicas == 0)]; N.pon(f"opf.golpe.{r}.conexiones", t.conexiones.median(), "", 0, n=len(t), nombre=f"{ROBOTS[r].nombre}: conexiones encendidas de esas redes (mediana)", **f)
    for k, t in (("chicas", H[H.chicas == 1]), ("grandes", H[(H.chicas == 0) & (H.conexiones >= 100)])):
        N.media(f"opf.golpe.hopper.{k}", (100 * t.conserva).tolist(), "%", 0, nombre=f"Hopper: lo que conserva una red {k[:-1]} tras apagar una conexión", **f); N.pon(f"opf.golpe.hopper.{k}.desde", t.conexiones.min(), "", 0, **f); N.pon(f"opf.golpe.hopper.{k}.hasta", t.conexiones.max(), "", 0, **f)


@numeros
def diez(N):
    T = N.csv("results/diez_peores.csv").set_index(["robot", "operador"])
    for r in LOS3:
        for o in OPS:
            t = T.loc[(r, o)]; que = f"{ROBOTS[r].nombre}: de cada 100 hijos, para {nombre_op(o)}" if t.fuera_del_azar else ""
            N.pon(f"opf.diez.{r}.{o}", t.peores, "%", 0, n=10, seccion="34.1, 34.2, 34.4", nombre=que and f"{que}, las 10 peores mezclas"); N.pon(f"opf.diez.{r}.{o}.otras", t.otras, "%", 0, n=90, seccion="34.1, 34.2, 34.4", nombre=que and f"{que}, las otras 90")


@numeros
def cargan(N):
    """De las 10 peores mezclas de cada robot, cuántas piden borrar conexión más del doble que la uniforme, y cuántas agregar neurona."""
    M = {l.split()[0]: dict(zip(ORDEN_DATOS, (float(v) for v in l.split()[1].split(",")))) for l in N.texto("data/rates/azar100.txt").splitlines() if l.startswith("m")}
    for r in LOS3:
        D = N.texto(f"data/rates/azar100_{r}_peores10.txt").split(); assert len(D) == 10 and set(D) <= set(M)
        for q, o in (("cargan", "del_conn"), ("agregan", "add_node")):
            N.pon(f"opf.{q}.{r}", sum(M[m][o] > 2 / 11 for m in D), "", 0, n=10, seccion="34.1, 34.2, 34.4", nombre=f"{ROBOTS[r].nombre}: cuántas de las 10 peores mezclas piden {nombre_op(o)} más del doble que la uniforme")
            N.pon(f"opf.{q}.{r}.otras", sum(M[m][o] > 2 / 11 for m in M if m not in D), "", 0, n=90, seccion="34.1, 34.2, 34.4")


@numeros
def une(N):
    """De cada 100 conexiones que se agregaran, cuántas unirían un sensor con un motor, según cuántas neuronas ocultas tiene la red. Es la mediana entre redes finales de
    corridas ya hechas a las que les falta alguna de esas uniones; bajo y alto (de la décima a la nonagésima parte de las redes) quedan en el archivo: no son un intervalo del promedio."""
    T = N.csv("evoviz/tesis/datos/op_une.csv").set_index(["robot", "ocultas"])
    for r in LOS3:
        for k, o, que in (("sin", "0", "sin neuronas ocultas"), ("pocas", "11-32", "con 11 a 32 ocultas"), ("muchas", "más de 100", "con más de 100 ocultas")):
            t = T.loc[(r, o)]; N.pon(f"opf.une.{r}.{k}", t.unen, "%", 0, n=int(t.redes), seccion="60.4", nombre=f"{ROBOTS[r].nombre}: conexiones nuevas que unirían un sensor con un motor, en redes {que} (mediana entre redes)")


@numeros
def motor_tipo(N):
    for t in N.csv("evoviz/tesis/datos/op_motor_tipo.csv").itertuples(): N.pon(f"opf.motor.{t.redes}.{t.cambiadas}", t.examen, "s", 1, n=int(t.corridas), seccion="61", nombre=f"Doble péndulo, {t.redes} redes: {('ninguna neurona', 'una neurona', 'las dos neuronas')[t.cambiadas]} de motor {'cambiaron' if t.cambiadas == 2 else 'cambió'} de tipo")


def pareja(N, clave, A, B, unidad, que, seccion, con_nombre=True):
    """El promedio de un brazo y su razón con el control: promedio entre promedio, sorteando semillas en parejas, como en la metodología."""
    k = sorted(set(A) & set(B)); a, b = np.array([A[i] for i in k]), np.array([B[i] for i in k]); q = que if con_nombre else ""
    N.media(clave, a.tolist(), unidad, seccion=seccion, nombre=q)
    i = np.random.default_rng(0).integers(0, len(k), (20000, len(k))); return N.pon(f"{clave}.razon", a.mean() / b.mean(), "×", 2, ic=bordes(a[i].mean(1) / b[i].mean(1)), n=len(k), seccion=seccion, nombre=q and f"{q} / la misma mezcla sin tocar")


@numeros
def sin_uno(N):
    """La mezcla uniforme del doble péndulo sin uno de los operadores: los otros diez se reparten sus hijos."""
    M, S = N.csv("results/examenes_mullo.csv"), N.csv("evoviz/tesis/datos/op_sin_uno.csv"); por = ROBOTS["idp"].por_unidad
    U = {t.semilla: t.examen / por for t in M[(M.carpeta == "F1P20_idp") & (M.brazo == "ref_uniforme")].itertuples()}
    for o, t in S.groupby("sin"): pareja(N, f"opf.sin.{o}", dict(zip(t.semilla, t.examen / por)), U, "s", f"Doble péndulo: la mezcla uniforme sin {nombre_op(o)}", "16.3")
    N.media("opf.sin.ninguno", [U[k] for k in sorted(S.semilla.unique())], "s", seccion="16.3", nombre="Doble péndulo: la mezcla uniforme, las mismas semillas")


@numeros
def uno_solo(N):
    """Una sola tasa al triple o a un tercio, desde el comienzo o desde un punto de la corrida, con la mezcla de Optuna de cada robot (en Walker2d, la uniforme) de base."""
    X = N.csv("results/examenes_xi.csv"); X = X[X.carpeta.str.startswith("F2C_")]; firmes = []
    for r in LOS3:
        t = X[X.carpeta == f"F2C_{r}"]; por = ROBOTS[r].por_unidad; D = {b: dict(zip(g.semilla, g.examen / por)) for b, g in t.groupby("brazo")}; base = D["p50__igual"]
        N.media(f"opf.solo.{r}.base", list(base.values()), ROBOTS[r].unidad, seccion="27.1", nombre=f"{ROBOTS[r].nombre}: la mezcla de base, sin tocar")
        for b, v in D.items():
            m = re.match(r"(ini|p25|p50)__(sube|baja)_(\w+)$", b)
            if not m: continue
            o = {"flip": "flip_polarity"}.get(m[3], m[3]); cola, cuando = {"ini": ("", "desde el comienzo"), "p25": (".cuarto", "desde la generación 1875"), "p50": (".mitad", "desde la generación 3750")}[m[1]]
            q = pareja(N, f"opf.solo.{r}.{o}.{m[2]}{cola}", v, base, ROBOTS[r].unidad, f"{ROBOTS[r].nombre}: {nombre_op(o)} {'al triple' if m[2] == 'sube' else 'a un tercio'} {cuando}", "27.1")
            if not cola: firmes.append(q.ic[0] > 1 or q.ic[1] < 1)
    N.pon("opf.solo.todas", len(firmes), "", 0, seccion="27.1"); N.pon("opf.solo.firmes", sum(firmes), "", 0, seccion="27.1")


@numeros
def sin_borrar(N):
    """El AOS sin estado en el doble péndulo cuando no hay operadores que borren (media corrida)."""
    T = N.csv("results/malconf.csv"); mitad = float(N.texto("results/sano_media_corrida.txt").split("idp")[1].split()[0]) / 2
    for b, m in (("ap", "el AOS sin estado (AP)"), ("uni", "la mezcla uniforme")):
        x = T[(T.condicion == "sinborrar") & (T.brazo == b)].examen; N.media(f"opf.borran.{b}", x.tolist(), "s", completa=10, seccion="39.1", nombre=f"Doble péndulo sin operadores que borren: {m}")
        N.cuenta(f"opf.borran.{b}.fracasan", int((x < mitad).sum()), len(x), seccion="39.1")


for _r, _v in zip(LOS3, (((38, 29, 48), (56, 44, 68), (65, 54, 75)), ((51, 39, 63), (82, 72, 92), (87, 79, 95)), ((44, 38, 49), (93, 85, 99), (95, 88, 100)))):
    for _o, _x in zip(("perturb_w", "toggle", "add_node"), _v): control("60.5", f"opf.golpe.{_r}.{_o}", *_x)
for _r, _x in zip(LOS3, (19, 25, 26)): control("60.5", f"opf.golpe.{_r}.corta_10", _x)
for _k, _x in {"opef.idp.add_conn": 6.8, "opef.idp.del_conn": -5.8, "opef.idp.add_node": -4.6, "opef.hopper.add_node": -0.6, "opef.walker.add_node": -1.3}.items(): control("cuaderno, qué empuja", _k, _x)
for _n, _v in ((20, (29.6, 22.6, 14.0)), (150, (32.8, 24.6, 16.5))):
    for _c, _x in enumerate(_v): control("61", f"opf.motor.{_n}.{_c}", _x)
for _k, _x in {"idp.del_conn": (-0.55,), "idp.add_conn": (0.49,), "idp.add_node": (-0.32,), "hopper.del_conn": (-0.31,), "hopper.add_node": (-0.22, -0.39, -0.03), "walker.add_node": (-0.33, -0.49, -0.15)}.items(): control("34.1, 34.4", f"opra.{_k}", *_x)
control("golpe, regla 2", "opf.golpe.hopper.chicas", 70, 58, 81); control("golpe, regla 2", "opf.golpe.hopper.grandes", 90, 83, 97)
for _r, _x in zip(LOS3, (33, 137, 290)): control("golpe, regla 2", f"opf.golpe.{_r}.conexiones", _x)
for _r, _o, _x in (("idp", "add_conn", 3), ("walker", "flip_polarity", 6), ("idp", "del_node", 75), ("hopper", "del_node", 60), ("walker", "del_node", 29)): control("guion", f"opef.{_r}.{_o}.ap", _x)
control("16.3", "opf.sin.del_node", 25.0); control("16.3", "opf.sin.del_node.razon", 1.85, 1.11, 3.67)
control("16.3", "opf.sin.add_node", 34.1); control("16.3", "opf.sin.add_node.razon", 2.52, 1.61, 4.94); control("16.3", "opf.sin.neuron_type.razon", 1.53, 0.89, 2.99)
for _k, _x in {"walker.perturb_w.baja": (0.74, 0.59, 0.90), "walker.flip_polarity.sube": (1.09,), "hopper.del_node.sube": (1.19, 1.03, 1.43), "hopper.i_offset.baja": (1.18, 1.02, 1.42), "hopper.add_conn.baja": (1.15, 0.97, 1.39),
               "idp.tau.baja": (1.03, 0.97, 1.09), "idp.tau.baja.mitad": (1.06, 1.01, 1.11), "walker.flip_polarity.sube.cuarto": (0.99,), "idp.del_node.baja": (1.00,), "idp.toggle.sube": (1.03,)}.items(): control("27.1", f"opf.solo.{_k}.razon", *_x)
control("39.1", "opf.borran.ap", 6.3); control("39.1", "opf.borran.uni", 24.9)
