#!/usr/bin/env python3
"""Saca de las corridas lo que necesita la primera mitad del capítulo 4 (¿importa la mezcla?) y lo deja, chico, en evoviz/tesis/datos.

    python3 extrae_mezcla_a.py recursos   mezcla_recursos.csv: nivel de las mezclas fijas, corrida por corrida, con recursos amplios y limitados
    python3 extrae_mezcla_a.py tamano     mezcla_tamano.csv: con cuántas neuronas ocultas y conexiones terminan la uniforme y las tasas estándar

Hace falta correrlo sólo si cambia de dónde salen: lee datos_tesis, que está fuera del repositorio.
"""
import os
import sys

import pandas as pd

from estilo import DATOS, LOS3, NEAT, ROBOTS, TESIS

SALE = TESIS / "datos"
NOMBRE = {ROBOTS[r].nombre: r for r in ROBOTS}

# Las corridas de cada barra. En una misma fila, las semillas y la máquina son las mismas para las mezclas que se comparan entre sí.
AMPLIOS = (("uniforme", "F0_casos", "caso1", 101, 120), ("optuna", "F0_casos", "caso2v2", 101, 120))                                    # xi, 150 redes × 1000 generaciones
LIMITADOS = (("uniforme", "F1P20", "ref_uniforme", 701, 720), ("estandar", "F1P20", "ref_defecto", 701, 720), ("optuna", "F1P20", "ref_optuna20", 701, 720))     # mullo, 20 × 7500


def recursos():
    I = pd.read_csv(DATOS / "indice.csv", low_memory=False); F = []
    for recursos_, cuales, cluster in (("amplios", AMPLIOS, "xi"), ("limitados", LIMITADOS, "mullo")):
        for r in LOS3:
            for m, campana, brazo, desde, hasta in cuales:
                t = I[(I.carpeta == f"{campana}_{r}") & (I.entorno == ROBOTS[r].entorno) & (I.brazo == brazo) & I.semilla.between(desde, hasta) & (I.cluster == cluster)].sort_values("semilla")
                if t.empty: print("sin corridas:", recursos_, r, m); continue                          # en Walker2d la mezcla de Optuna con recursos limitados es la uniforme
                F += [[r, recursos_, m, int(q.semilla), f"{q.examen:.3f}", int(q.neuronas_ocultas), int(q.conexiones), int(q.redes), int(q.generaciones), cluster] for q in t.itertuples()]
    for recursos_, carpeta in (("amplios", "C3P150"), ("limitados", "C3P20")):                         # metodología 17: cinco mezclas sorteadas, las mismas en los dos recursos y en los tres robots
        for r in LOS3:
            for q in I[(I.carpeta == f"{carpeta}_{r}") & I.brazo.str.fullmatch(r"alea\d__fija")].sort_values(["brazo", "semilla"]).itertuples():
                F.append([r, recursos_, f"azar{q.brazo[4]}", int(q.semilla), f"{q.examen:.3f}", int(q.neuronas_ocultas), int(q.conexiones), int(q.redes), int(q.generaciones), q.cluster])
    for r in LOS3:                                                                                     # metodología 13: dos mezclas elegidas por malas entre los trials de un Optuna anterior, sólo con 150 redes
        for q in I[(I.carpeta == f"F1R_{r}") & I.brazo.isin(["mala6__fija", "mala7__fija"])].sort_values(["brazo", "semilla"]).itertuples():
            F.append([r, "amplios", q.brazo[:5], int(q.semilla), f"{q.examen:.3f}", int(q.neuronas_ocultas), int(q.conexiones), int(q.redes), int(q.generaciones), q.cluster])
    T = pd.read_csv(NEAT / "results/escalera_examenes.csv", comment="#")                               # ranokau: las tasas estándar con 150 redes, y las dos mezclas con 20 para comparar máquinas
    for q in T[T.robot.isin(LOS3) & T.redes.isin([150, 20]) & T.mezcla.isin(["defecto", "uniforme"])].itertuples():
        F.append([q.robot, "amplios" if q.redes == 150 else "limitados", {"defecto": "estandar"}.get(q.mezcla, q.mezcla), int(q.semilla), f"{q.valor:.3f}", "", "", int(q.redes), int(q.generaciones), "ranokau"])
    T = pd.DataFrame(F, columns="robot recursos mezcla semilla examen neuronas_ocultas conexiones redes generaciones cluster".split())
    T.to_csv(SALE / "mezcla_recursos.csv", index=False)
    print(T.assign(examen=T.examen.astype(float)).groupby(["recursos", "robot", "mezcla", "cluster"]).examen.agg(["size", "mean"]).round(2).to_string())


def tamano():
    """Promedio de la población en la última generación, 20 redes × 7500 generaciones. Las ocultas son todas menos las de entrada y de salida, que son las de la red inicial."""
    F = []
    for r in ROBOTS:
        for m, brazo in (("uniforme", "ref_uniforme"), ("estandar", "ref_defecto")):
            for d in sorted((DATOS / "corridas/mullo" / f"F1P20_{r}" / ROBOTS[r].entorno / brazo).glob("s*")):
                g = pd.read_csv(d / "gen.csv").drop_duplicates("gen", keep="last"); a, z = g.iloc[0], g.iloc[-1]
                F.append([r, m, int(d.name[1:]), int(z.gen), int(a.mean_neurons), f"{z.mean_neurons - a.mean_neurons:.2f}", int(a.mean_conns), f"{z.mean_conns:.1f}"])
    T = pd.DataFrame(F, columns="robot mezcla semilla generacion neuronas_iniciales neuronas_ocultas conexiones_iniciales conexiones".split())
    T.to_csv(SALE / "mezcla_tamano.csv", index=False)
    print(T.assign(o=T.neuronas_ocultas.astype(float), g=T.generacion).groupby(["mezcla", "robot"]).agg(corridas=("o", "size"), generacion=("g", "min"), media=("o", "mean"), mediana=("o", "median"), menor=("o", "min"), mayor=("o", "max")).round(1).to_string())


if __name__ == "__main__":
    os.nice(10)
    for q in sys.argv[1:] or sys.exit(__doc__): {"recursos": recursos, "tamano": tamano}[q]()
