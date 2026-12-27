#!/usr/bin/env python3
"""Saca de las corridas lo que necesita la segunda mitad del capítulo 4 (por qué una mezcla mala arruina la red) y lo deja, chico, en evoviz/tesis/datos.

    python3 extrae_mezcla_b.py estanca   estanca.csv: nivel y neuronas durante la corrida, por semilla (20 redes × 7500 generaciones, mullo, datos_tesis);
                                         estanca_entrega.csv: de esas mismas corridas, el examen de la red que entregan y en qué generación nació
    python3 extrae_mezcla_b.py redes     redes_medidas.csv y redes_finales.json: las redes que entregan las corridas de las 10 peores mezclas
    python3 extrae_mezcla_b.py apagar    apagar_entradas.csv: qué le queda a una red del doble péndulo que ya funciona si se le apaga una entrada
    python3 extrae_mezcla_b.py senales   senales_perdidas.csv: cuál de las tres señales del doble péndulo perdió cada red (cien mezclas y 10 peores)
    python3 extrae_mezcla_b.py tamano    tamano_sensores.csv: entradas sin conexión a un motor en cada tamaño de la prueba de causa (doble péndulo)
    python3 extrae_mezcla_b.py tope      tope_neuronas.csv: la mezcla uniforme con y sin un tope de 16 neuronas ocultas (doble péndulo, noviembre, datos_tesis)

Hace falta correrlo sólo si cambia de dónde salen. «estanca» y «tope» leen datos_tesis (fuera del repositorio). «redes», «apagar», «senales» y «tamano» leen lo
que se trajo de los clusters el 24 de diciembre, que está en neat-snn/logs/trabajo/entradas (no se versiona: por eso se guarda aquí lo medido).
"""
import collections
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd

from estilo import DATOS, LOS3, NEAT, ROBOTS, TESIS

SALE = TESIS / "datos"


# --------------------------------------------------------------------------------------------------------------------- cómo avanza una corrida

MEZCLAS = {"ref_defecto": "estandar", "ref_pesos": "pesos", "ref_uniforme": "uniforme"}


def estanca():
    """nivel: el mejor de la generación en 20 episodios que la evolución no usa (test.csv, cada 375 generaciones). neuronas: promedio de la población (gen.csv)."""
    F, E = [], []
    for r in LOS3:
        R = ROBOTS[r]
        for b, m in MEZCLAS.items():
            for d in sorted((DATOS / "corridas/mullo" / f"F1P20_{r}" / R.entorno / b).glob("s*")):
                t = pd.read_csv(d / "test.csv").drop_duplicates("gen", keep="last").set_index("gen").probe_gen_best / R.por_unidad
                n = pd.read_csv(d / "gen.csv").drop_duplicates("gen", keep="last").set_index("gen").mean_neurons
                for g in range(0, 7501, 375): F.append([r, m, int(d.name[1:]), g, f"{t[g]:.4f}" if g in t.index else "", f"{n[g]:.1f}" if g in n.index else ""])   # neuronas: una de cada dos
                E.append([r, m, int(d.name[1:]), _nacio(d / "best_genome.txt"), round(float(re.search(r"test_mean=(\S+)", (d / "generalization.txt").read_text())[1]) / R.por_unidad, 2)])
    pd.DataFrame(E, columns="robot mezcla semilla generacion examen".split()).to_csv(SALE / "estanca_entrega.csv", index=False); print(len(E), "corridas en", SALE / "estanca_entrega.csv")
    T = pd.DataFrame(F, columns="robot mezcla semilla gen nivel neuronas".split()); T.to_csv(SALE / "estanca.csv", index=False); print(len(T), "filas en", SALE / "estanca.csv")


# --------------------------------------------------------------------------------------------------------------- la red que entrega cada corrida

ENTRADAS = NEAT / "logs/trabajo/entradas"
TRAIDAS = ENTRADAS / "replica/traidas/mullo"
DE_XI = NEAT / "logs/trabajo/p10_xi"                                                     # p10_xi/<robot>/<carpeta de la prueba>: el AOS con estado de Hopper y, cuando llegue, el de Walker2d
CAMPANAS = {"idp": ("AR_P10_idp_idp", "AR_P10ap_idp_idp", "AR_P10rlqn_idp_idp", "AR_P10ref_idp_idp"),              # de Hopper no están las 80 de las líneas de referencia (33 y 34 de 40)
            "hopper": ("AR_P10_hopper_hopper", "AR_P10ap_hopper_hopper"), "walker": ("AR_P10_walker_walker", "AR_P10u_walker_walker", "AR_P10ap_walker_walker")}
BRAZO = {"fija": "mala", "uniforme": "uniforme", "ap": "ap", "rlqn": "rlqn", "estandar": "estandar", "optuna": "optuna"}


def _red(f: Path) -> tuple:
    """Un best_genome.txt: {neurona: entrada, oculta o salida} y las conexiones que trabajan (encendidas y con peso), con el peso negativo si frenan."""
    N, C = {}, []
    for t in f.read_text().split("\n"):
        a = t.split(); m = re.match(r"\s*\d+ (\d+)->(\d+) (\S+) (exc|inh) (on|off)", t)
        if m:
            if m[5] == "on" and float(m[3]) > 0: C.append((int(m[1]), int(m[2]), float(m[3]) * (1 if m[4] == "exc" else -1)))
        elif len(a) >= 6 and a[1] in ("in", "hid", "hidden", "out"): N[int(a[0])] = {"in": "entrada", "out": "salida"}.get(a[1], "oculta")
    return N, C


def _nacio(f: Path) -> int:
    """En qué generación nació esa red: las redes se numeran a medida que nacen, 20 por generación. Coincide con gen.csv, que anota cuándo apareció la mejor."""
    return int(re.match(r"genome#(\d+)", f.read_text())[1]) // 20


def _sueltas(N: dict, C: list) -> tuple:
    """Las entradas sin ninguna conexión directa a una salida, y las que no llegan a una salida por ningún camino, ni siquiera pasando por ocultas."""
    directas = {a for a, b, _ in C if N[a] == "entrada" and N[b] == "salida"}; llega = _llegan(N, [(a, b) for a, b, _ in C]); E = [i for i in N if N[i] == "entrada"]
    return [i for i in E if i not in directas], [i for i in E if i not in llega]


def _llegan(N: dict, C: list) -> set:
    """Las neuronas desde las que se llega a una salida siguiendo conexiones que trabajan."""
    hacia = collections.defaultdict(set); llega = {i for i in N if N[i] == "salida"}; faltan = list(llega)
    for a, b in C: hacia[b].add(a)
    while faltan:
        for a in hacia[faltan.pop()] - llega: llega.add(a); faltan.append(a)
    return llega


def redes():
    """redes_medidas.csv: una fila por corrida, con lo que mide la red que entrega (la mejor de toda la corrida, no la última población).
    redes_finales.json: del doble péndulo, la red más típica de cada método, entera, para dibujarla. La más típica es la que queda más cerca de la mitad
    de la lista en neuronas, conexiones, entradas sin camino y examen a la vez (suma de las distancias, en puestos): nadie la eligió a ojo."""
    F = []
    for r, campanas in CAMPANAS.items():
        for base in (*(TRAIDAS / c for c in campanas), *(d for d in sorted((DE_XI / r).glob("AR_P10rlqn_*")) if d.name not in campanas)):      # la del doble péndulo está también en TRAIDAS: una sola copia
            for f in sorted((base / ROBOTS[r].entorno).glob("*/s*/best_genome.txt")):
                N, C = _red(f); directa, camino = _sueltas(N, C); mezcla, _, brazo = f.parent.parent.name.rpartition("__")
                examen = float(re.search(r"test_mean=(\S+)", (f.parent / "generalization.txt").read_text())[1]) / ROBOTS[r].por_unidad
                F.append(dict(robot=r, metodo=BRAZO[brazo], mezcla=mezcla, semilla=int(f.parent.name[1:]), examen=round(examen, 2), neuronas=len(N), ocultas=sum(q == "oculta" for q in N.values()),
                              conexiones=len(C), entradas=sum(q == "entrada" for q in N.values()), sin_directa=len(directa), sin_camino=len(camino), generacion=_nacio(f),
                              directas=len({(a, b) for a, b, _ in C if N[a] == "entrada" and N[b] == "salida"}), de=str(f.parent.relative_to(base.parent))))
    T = pd.DataFrame(F); T.drop(columns="de").to_csv(SALE / "redes_medidas.csv", index=False); print(len(T), "redes en", SALE / "redes_medidas.csv")
    print(T.groupby(["robot", "metodo"]).agg(corridas=("examen", "size"), examen=("examen", "mean"), neuronas=("neuronas", "median"), conexiones=("conexiones", "median"), sin_camino=("sin_camino", "median")).round(1).to_string())
    J = {}
    for m, g in T[T.robot == "idp"].groupby("metodo"):
        lejos = sum((g[c].rank(pct=True) - 0.5).abs() for c in ("neuronas", "conexiones", "sin_camino", "examen")); q = g.loc[lejos.idxmin()]
        N, C = _red(TRAIDAS / q.de / "best_genome.txt"); nombre = {i: k for k, i in enumerate(N)}
        J[m] = dict(de=q.de, examen=float(q.examen), generacion=int(q.generacion), roles=list(N.values()), conexiones=[[nombre[a], nombre[b], round(w, 2)] for a, b, w in C], sin_camino=[nombre[i] for i in _sueltas(N, C)[1]])
        print(f"{m:9s} {q.de}: {q.neuronas} neuronas, {q.conexiones} conexiones, {q.sin_camino} entradas sin camino, {q.examen} s, generación {q.generacion}")
    (SALE / "redes_finales.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


# ------------------------------------------------------------------------------------------------------------- apagar una entrada a una red hecha

SENALES = ("posición del carro", "ángulo de la barra de abajo, seno", "ángulo entre las barras, seno", "ángulo de la barra de abajo, coseno", "ángulo entre las barras, coseno",
           "velocidad del carro", "velocidad de giro de la barra de abajo", "velocidad de giro de la barra de arriba", "fuerza del riel")     # src/mujoco_idp.cpp, en el orden de Gymnasium


def apagar():
    """A 16 redes del doble péndulo que funcionan se les apagó una neurona de entrada a la vez y se las volvió a examinar, sin dejarlas evolucionar (golpe.py, metodología 60.5).
    conserva: la parte del examen que queda, promedio de las 16; desde y hasta, la red que menos conserva y la que más."""
    T = pd.read_csv(ENTRADAS / "golpe/golpe.csv"); T = T[(T.robot == "péndulo") & (T.conj == "sanas") & T.version.str.fullmatch(r"s\d\d")]
    F = [[int(v[1:]), SENALES[int(v[1:]) // 2], "+-"[int(v[1:]) % 2], g.red.nunique(), *(round(x, 3) for x in (g.parte_que_conserva.mean(), g.parte_que_conserva.min(), g.parte_que_conserva.max()))] for v, g in T.groupby("version")]
    T = pd.DataFrame(F, columns="entrada senal sentido redes conserva desde hasta".split()); T.to_csv(SALE / "apagar_entradas.csv", index=False); print(T.to_string())


TRES = {"angulo": (4, 5), "abajo": (12, 13), "arriba": (14, 15)}                       # las dos entradas de cada señal, una por sentido, en el orden de SENALES


def senales():
    """Una fila por red del doble péndulo. angulo, abajo, arriba: 1 si las dos entradas de esa señal tienen conexión directa a un motor.
    Lo demás es para la regla que se escribió antes de abrir estas redes (golpe/regla3.md): utiles, ocultas que llegan a un motor; entradas, las que llegan
    por algún camino; seis, 1 si llegan las seis de las tres señales. grupo: la mezcla, o la mezcla y el método en las 10 peores."""
    F = []
    for conjunto, campanas in (("cien", ("AZ100_idp",)), ("peores", ("AR_P10_idp_idp", "AR_P10ap_idp_idp", "AR_P10ref_idp_idp"))):
        for f in sorted(f for c in campanas for f in (TRAIDAS / c / "mjidp").glob("*/s*/best_genome.txt")):
            N, C = _red(f); directa, _ = _sueltas(N, C); E = [i for i in N if N[i] == "entrada"]; examen = float(re.search(r"test_mean=(\S+)", (f.parent / "generalization.txt").read_text())[1]) / ROBOTS["idp"].por_unidad
            llega = _llegan(N, [(int(m[1]), int(m[2])) for m in re.finditer(r"(\d+)->(\d+) \S+ \w+ on\b", f.read_text())])         # la regla cuenta las encendidas, tengan peso o no
            q = {k: int(not {E[i] for i in v} & set(directa)) for k, v in TRES.items()}
            F.append(dict(conjunto=conjunto, grupo=f.parent.parent.name, semilla=int(f.parent.name[1:]), examen=round(examen, 2), **q, utiles=sum(N[i] == "oculta" for i in llega),
                          entradas=sum(i in llega for i in E), seis=int(all(E[i] in llega for v in TRES.values() for i in v))))
    T = pd.DataFrame(F); T.to_csv(SALE / "senales_perdidas.csv", index=False); print(len(T), "redes en", SALE / "senales_perdidas.csv"); print(T.groupby("conjunto")[["examen", *TRES, "seis"]].mean().round(2).to_string())


# ----------------------------------------------------------------------------------------------- las entradas que se pierden al cambiar el tamaño

def tamano():
    """Lo que midió mias/tam_idp.py en xi, sobre la red que entregó cada una de las 180 corridas de la prueba de tamaño (metodología 40.1): de cada 100
    entradas, cuántas quedaron sin conexión directa a un motor y cuántas sin ningún camino."""
    F = [dict(brazo=m[1], redes=int(m[2]), examen=float(m[3]), sin_directa=int(m[4]), sin_camino=int(m[5]), con_las_tres=int(m[6])) for m in re.finditer(
        r"^(\w+)\s+n (\d+) examen\s+(\S+)\s+directas.*?sensores sin directa\s+(\d+) %.*?sin ningún camino\s+(\d+) %\s+con las seis (\d+):", (ENTRADAS / "mias/tam_idp.txt").read_text(), re.M)]
    T = pd.DataFrame(F); T.to_csv(SALE / "tamano_sensores.csv", index=False); print(T.to_string())


def tope():
    """Con un tope de 16 neuronas ocultas la uniforme no mejora (gráfico «inflan» de la app). Aquí se mide la red que entregó cada corrida: el tope frena las neuronas, no el borrado de conexiones."""
    F = []
    for c, b, q in (("F1P20_idp", "ref_uniforme", "sin tope"), ("H20_tope_idp", "uniforme", "tope de 16")):
        for d in sorted((DATOS / "corridas/mullo" / c / "mjidp" / b).glob("s*")):
            N, C = _red(d / "best_genome.txt"); examen = float(re.search(r"test_mean=(\S+)", (d / "generalization.txt").read_text())[1]) / ROBOTS["idp"].por_unidad
            F.append(dict(corrida=q, semilla=int(d.name[1:]), examen=round(examen, 2), ocultas=sum(x == "oculta" for x in N.values()), conexiones=len(C), entradas=sum(x == "entrada" for x in N.values()), sin_directa=len(_sueltas(N, C)[0])))
    T = pd.DataFrame(F); T.to_csv(SALE / "tope_neuronas.csv", index=False); print(T.groupby("corrida").agg(["mean", "size"]).round(1).to_string())


if __name__ == "__main__":
    os.nice(10)
    for q in sys.argv[1:] or sys.exit(__doc__): {"estanca": estanca, "redes": redes, "apagar": apagar, "senales": senales, "tamano": tamano, "tope": tope}[q]()
