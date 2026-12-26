#!/usr/bin/env python3
"""Resume las corridas que usa la discusión (capítulo 7) y las deja chicas en evoviz/tesis/datos/. Se corre una vez; tarda unos segundos.

    python3 extrae_cierre.py

  cierre_examenes.csv     el examen final de las 40 corridas por robot con la mezcla de Optuna, sin AOS (20 redes × 7500 generaciones): el promedio de
                          sus 100 episodios y también el mejor, el del medio y el peor. Sirve para saber de qué está hecha la distancia a la cota.
                          En Walker2d la mezcla de Optuna es la uniforme. Mullo, semillas 701–720; xi, 701–720 (701–710 en F1N, 711–720 en F1P20).
  cierre_situaciones.csv  una fila por corrida de la tabla «donde_sirve»: recursos, robot, partida (uniforme, optuna, azar1 a azar5), metodo (fija, ap),
                          maquina, semilla, nivel. Dos casillas se comparan con la misma máquina y la misma semilla. En Walker2d con recursos limitados la
                          comparación desde la uniforme se corrió en las dos máquinas, y van las dos.
  cierre_sorteada.csv     cuánto da de más una de las cinco mezclas sorteadas (la 5) que repartir parejo, en Hopper y Walker2d: robot, redes, maquina, semilla y
                          la diferencia, con la misma máquina y la misma semilla. Es lo que ya consigue una mezcla fija que salió buena.
  cierre_probado.csv      una fila por corrida de tres pruebas de la tabla «no_funciono»: prueba, robot, brazo, semilla, nivel.
                            operadores  seis operadores nuevos en vez de once (metodología 30), 20 redes × 7500 generaciones
                            paso        agregar un paso chico de los pesos a cuatro mezclas (metodología 9), 150 redes × 500 generaciones
                            sentido     se invierte el motor del péndulo, o Hopper y Walker2d pasan a caminar hacia atrás, a mitad de corrida, y desde ahí se
                                        sigue con otra mezcla (metodología 29); el examen es en la tarea nueva

Los niveles van en segundos o metros. Usa datos_tesis, que está fuera del repositorio.
"""
import os

import pandas as pd

from estilo import DATOS, LOS3, ROBOTS, TESIS

OPTUNA = {"idp": ("ref_optuna20", "opt__fija"), "hopper": ("ref_optuna20", "opt__fija"), "walker": ("ref_uniforme", "uni__fija")}
AZAR = [f"azar{k}" for k in range(1, 6)]


def guarda(F: list, columnas: str, archivo: str):
    t = pd.DataFrame(F, columns=columnas.split()); f = TESIS / "datos" / archivo; t.to_csv(f, index=False, float_format="%.4f")
    print(f"{f}: {len(t)} filas, {f.stat().st_size / 1024:.0f} KB")


def examenes(I):
    F = []
    for r in LOS3:
        t = I[(I.redes == 20) & (I.generaciones == 7500) & I.carpeta.isin([f"F1P20_{r}", f"F1N_{r}"]) & I.brazo.isin(OPTUNA[r])].sort_values(["cluster", "semilla"])
        for x in t.itertuples():
            q = dict(p.split("=", 1) for p in (DATOS / x.ruta / "generalization.txt").read_text().split() if "=" in p)
            assert q["test_episodes"] == "100", x.ruta
            F.append([r, x.cluster, x.semilla, *(float(q[f"test_{k}"]) / ROBOTS[r].por_unidad for k in ("mean", "max", "median", "min"))])
    guarda(F, "robot cluster semilla media mejor mediana peor", "cierre_examenes.csv")


def situaciones(I):
    F = []

    def suma(recursos, r, partida, metodo, carpeta, brazo, semillas, cluster="xi"):
        t = I[(I.carpeta == carpeta) & (I.brazo == brazo) & I.semilla.between(*semillas)]
        if cluster: t = t[t.cluster == cluster]                                                     # las de cinco mezclas al azar con recursos amplios se repartieron por semilla
        t = t.drop_duplicates("semilla").sort_values("semilla"); n = semillas[1] - semillas[0] + 1
        if len(t) != n: print(f"  ojo: {recursos} {r} {partida} {metodo}: {len(t)} corridas de {n}")
        F.extend((recursos, r, partida, metodo, x.cluster, x.semilla, x.examen) for x in t.itertuples())

    for r in LOS3:
        for partida, caso in (("uniforme", "caso1"), ("optuna", "caso2v2")):
            suma("amplios", r, partida, "fija", f"F0_casos_{r}", caso, (101, 120))
            suma("amplios", r, partida, "ap", f"F0_casos_{r}", f"ap_{caso}", (101, 110))
        for partida, p in (("uniforme", "uni"), ("optuna", "opt")):
            if r == "walker" and partida == "optuna": continue                                      # ahí la mezcla de Optuna es la uniforme
            for metodo in ("fija", "ap"): suma("limitados", r, partida, metodo, f"F1N_{r}", f"{p}__{metodo}", (701, 710))
        for k, partida in enumerate(AZAR, 1):
            for metodo in ("fija", "ap"): suma("amplios", r, partida, metodo, f"C3P150_{r}", f"alea{k}__{metodo}", (101, 110), "")
            suma("limitados", r, partida, "fija", f"C3P20_{r}", f"alea{k}__fija", (701, 710))
            suma("limitados", r, partida, "ap", f"F1N_{r}", f"a{k}__ap", (701, 710))
    for metodo, brazo in (("fija", "ref_uniforme"), ("ap", "ap_ranklin_b08")): suma("limitados", "walker", "uniforme", metodo, "F1P20_walker", brazo, (701, 710), "mullo")
    guarda(F, "recursos robot partida metodo maquina semilla nivel", "cierre_situaciones.csv")


def sorteada(I):
    F = []
    for r in ("hopper", "walker"):
        parejas = [(20, "xi", f"C3P20_{r}", "alea5__fija", f"F1N_{r}", "uni__fija"), (20, "mullo", f"F2P20_{r}", "fija_a5", f"F1P20_{r}", "ref_uniforme"),
                   (150, "xi", f"C3P150_{r}", "alea5__fija", f"F0_casos_{r}", "caso1"), (150, "mullo", f"F2P150_{r}", "fija_a5", f"F2P150_{r}", "fija_uni")]
        if r == "walker": parejas.append((20, "xi", "F2C_walker", "ini__a5", "F2C_walker", "p25__igual"))      # la partida de esas corridas era la uniforme; «igual» es seguir con ella
        for redes, maquina, c1, b1, c2, b2 in parejas:
            a, b = (I[(I.cluster == maquina) & (I.carpeta == c) & (I.brazo == z)].drop_duplicates("semilla").set_index("semilla").examen for c, z in ((c1, b1), (c2, b2)))
            F.extend((r, redes, maquina, s, a[s] - b[s]) for s in sorted(set(a.index) & set(b.index)))
    guarda(F, "robot redes maquina semilla mas", "cierre_sorteada.csv")


def probado(I):
    F = []
    for r in LOS3:
        for prueba, t in (("operadores", I[I.carpeta == f"F4_{r}"]), ("paso", I[(I.carpeta == f"S0_sens_{r}") & (I.cluster == "xi") & I.brazo.str.match("(base|fino)__")]),
                          ("sentido", I[(I.carpeta == f"F3_{r}") & I.entorno.str.contains("_inv$|_bk$")])):
            for x in t.sort_values(["brazo", "semilla"]).itertuples():
                nivel = x.examen
                if prueba == "sentido":                                                              # el campeón de toda la corrida puede ser de antes del cambio: vale el que se volvió a elegir después
                    q = dict(p.split("=", 1) for p in (DATOS / x.ruta / "generalization_reeval.txt").read_text().split() if "=" in p)
                    nivel = float(q["test_mean"]) / ROBOTS[r].por_unidad
                F.append((prueba, r, x.brazo, x.semilla, nivel))
    guarda(F, "prueba robot brazo semilla nivel", "cierre_probado.csv")


if __name__ == "__main__":
    os.nice(10)
    I = pd.read_csv(DATOS / "indice.csv", usecols="semilla examen redes generaciones cluster carpeta brazo entorno ruta".split(), low_memory=False)
    examenes(I); situaciones(I); sorteada(I); probado(I)
