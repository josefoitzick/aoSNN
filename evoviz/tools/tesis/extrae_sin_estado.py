#!/usr/bin/env python3
"""Resume las corridas de noviembre y diciembre con el AOS sin estado y lo deja chico en evoviz/tesis/datos/.

    python3 extrae_sin_estado.py

  ap_busqueda37.csv   una fila por corrida de la búsqueda de 37 variantes (F1B, 150 redes; F1P20, 20 redes): recursos, robot, variante, semilla, nivel
  ap_casos.csv        una fila por corrida de la tabla de casos: recursos, robot, partida, metodo (fija, ap, mw), semilla, nivel
  ap_partidas.csv     la mezcla del último tercio de esas corridas: recursos, robot, metodo, partida, operador, parte (de cada 100 hijos), semillas
  ap_borrar.csv       cuánto pide borrar neurona durante la corrida, con 20 redes: robot, metodo, partida, gen, parte
  ap_walker.csv       Walker2d con 20 redes, AP desde seis mezclas contra repartir parejo: metodo, partida, cluster, semilla, nivel
  ap_sin_cambio.csv   de cada 100 hijos, cuántos nacen sin ningún cambio con cada variante, con 20 redes: robot, variante, sin_cambio
  ap_recibe.csv       de cada 100 hijos que sí reciben un operador con AP, cuántos reciben cada uno, con 20 redes y partiendo de repartir parejo: robot, operador, recibe
  ap_pide.csv         lo que pide AP hasta la generación 3750 con y sin premiar a los antepasados (ap_ranklin_b08 y ap_rank_b08), partiendo de repartir parejo, con 20 redes: robot, variante, operador, pide
  ap_premio.csv       lo que le pasa al hijo con cada operador y el premio que cobra: robot, operador, premio (0 a 1), rompe (de cada 100, los que pierden más de un quinto), igual, mejora, hijos;
                      y pide, lo que pide AP hasta la generación 3750 mirando todas las generaciones: results/que_empuja.csv lo guarda con un decimal, y pasarlo a entero desde ahí falla en dos casillas
  ap_corrida.csv      AP partiendo de repartir parejo, con 20 redes, una fila por corrida: robot, semilla, pide (borrar neurona, de cada 100 hijos, toda la corrida), primero (1 si es lo que más pide), ocultas (promedio de la población final)

nivel va en segundos o metros. Usa datos_tesis, que está fuera del repositorio; results/f1p20_mullo.csv se escribió con 1305 de las 1350 corridas y aquí están todas.
"""
import os

import numpy as np
import pandas as pd

from estilo import DATOS, LOS3, NEAT, ORDEN_DATOS, TESIS

OPS = list(ORDEN_DATOS)
AZAR = [f"azar{k}" for k in range(1, 6)]
AMPLIOS, LIMITADOS = "amplios", "limitados"
AP = "ap_ranklin_b08"                                                  # la versión de la tesis


def donde(recursos: str, robot: str, metodo: str, partida: str) -> tuple | None:
    """(cluster o "", carpeta, brazo) de una casilla de la tabla. Las de una misma casilla comparten semillas y máquina."""
    k = partida[-1]
    if recursos == AMPLIOS:
        if partida in AZAR: return "", f"C3P150_{robot}", f"alea{k}__{dict(fija='fija', ap='ap', mw='aos')[metodo]}"
        caso = {"uniforme": "caso1", "optuna": "caso2v2"}[partida]
        return ("xi", f"F0_casos_{robot}", {"fija": caso, "ap": f"ap_{caso}", "mw": "mw_ranklin_e2"}[metodo]) if metodo != "mw" or partida == "uniforme" else None
    if partida in AZAR: return ("xi", f"F1N_{robot}", f"a{k}__ap") if metodo == "ap" else ("xi", f"C3P20_{robot}", f"alea{k}__{dict(fija='fija', mw='aos')[metodo]}")
    if metodo == "mw": return None
    return "xi", f"F1N_{robot}", f"{dict(uniforme='uni', optuna='opt')[partida]}__{metodo}"


def guarda(F: list, columnas: str, archivo: str):
    t = pd.DataFrame(F, columns=columnas.split()); f = TESIS / "datos" / archivo; t.to_csv(f, index=False, float_format="%.4f"); print(f"{f}: {len(t)} filas, {f.stat().st_size / 1024:.0f} KB"); return t


def corrida_a_corrida(I):
    """¿Pide AP borrar neurona en todas las corridas, o sólo en promedio? Y cuando lo pide menos, ¿la red se llena?"""
    D = []
    for r in LOS3:
        for x in I[(I.carpeta == f"F1P20_{r}") & (I.cluster == "mullo") & (I.brazo == AP)].sort_values("semilla").itertuples():
            p = 100 * pd.read_csv(DATOS / x.ruta / "ops.csv", usecols=["op_name", "prob"]).groupby("op_name").prob.mean(); n = pd.read_csv(DATOS / x.ruta / "gen.csv", usecols=["mean_neurons"]).mean_neurons
            D.append((r, x.semilla, p["del_node"], int(p.idxmax() == "del_node"), n.iloc[-1] - n.iloc[0]))                                                     # la red de partida no tiene ocultas
    guarda(D, "robot semilla pide primero ocultas", "ap_corrida.csv")


def main():
    I = pd.read_csv(DATOS / "indice.csv", usecols=["semilla", "examen", "generaciones", "cluster", "carpeta", "brazo", "ruta"], low_memory=False)
    F = []
    for recursos, c in ((AMPLIOS, "F1B"), (LIMITADOS, "F1P20")):
        for r in LOS3:
            t = I[(I.carpeta == f"{c}_{r}") & (I.cluster == "mullo")].sort_values(["brazo", "semilla"])
            F += [(recursos, r, x.brazo, x.semilla, x.examen) for x in t.itertuples()]
    guarda(F, "recursos robot variante semilla nivel", "ap_busqueda37.csv")

    C, P, B = [], [], []
    for recursos, tercio in ((AMPLIOS, 667), (LIMITADOS, 5000)):
        semillas = range(101, 111) if recursos == AMPLIOS else range(701, 711)
        for r in LOS3:
            for partida in ("uniforme", "optuna", *AZAR):
                for metodo in ("fija", "ap", "mw"):
                    d = donde(recursos, r, metodo, partida)
                    if d is None: continue
                    t = I[(I.carpeta == d[1]) & (I.brazo == d[2]) & I.semilla.isin(semillas)].drop_duplicates("semilla").sort_values("semilla")
                    if d[0]: t = t[t.cluster == d[0]]
                    if not len(t): print(f"  sin corridas: {recursos} {r} {partida} {metodo}"); continue
                    C += [(recursos, r, partida, metodo, x.semilla, x.examen) for x in t.itertuples()]
                    if metodo == "fija": continue
                    fin, curva = [], []
                    for ruta in t.ruta:
                        o = pd.read_csv(DATOS / ruta / "ops.csv", usecols=["gen", "op_name", "prob"]).pivot(index="gen", columns="op_name", values="prob")[OPS]
                        fin.append(100 * o[o.index >= tercio].mean().to_numpy()); curva.append(100 * o.del_node)
                    for o, v in zip(OPS, np.mean(fin, 0)): P.append((recursos, r, metodo, partida, o, v, len(t)))
                    if recursos == LIMITADOS and partida in AZAR:
                        q = pd.concat(curva, axis=1).mean(axis=1); B += [(r, metodo, partida, g, v) for g, v in q.items()]
    guarda(C, "recursos robot partida metodo semilla nivel", "ap_casos.csv")
    guarda(P, "recursos robot metodo partida operador parte semillas", "ap_partidas.csv")
    guarda(B, "robot metodo partida gen parte", "ap_borrar.csv")

    W = [("uniforme", "uniforme", c, b, d) for c, b, d in (("mullo", "ref_uniforme", "F1P20_walker"), ("xi", "ref_uniforme", "F1P20_walker"), ("xi", "uni__fija", "F1N_walker"))]
    W += [("ap", "uniforme", "mullo", "ap_ranklin_b08", "F1P20_walker"), ("ap", "uniforme", "xi", "uni__ap", "F1N_walker"), *(("ap", f"azar{k}", "xi", f"a{k}__ap", "F1N_walker") for k in range(1, 6))]
    guarda([(m, p, c, x.semilla, x.examen) for m, p, c, b, d in W for x in I[(I.carpeta == d) & (I.cluster == c) & (I.brazo == b)].sort_values("semilla").itertuples()], "metodo partida cluster semilla nivel", "ap_walker.csv")

    # pedir no es recibir: hijos que reciben un operador por generación, contra los de repartir parejo, donde casi todos lo reciben
    D, hijos = [], lambda ruta: (lambda o: o.applied.sum() / o.gen.max())(pd.read_csv(DATOS / ruta / "ops.csv", usecols=["gen", "applied"]))                    # noqa: E731
    for r in LOS3:
        t = I[(I.carpeta == f"F1P20_{r}") & (I.cluster == "mullo")]; h = {b: np.mean([hijos(x) for x in q.ruta]) for b, q in t.groupby("brazo") if b == "ref_uniforme" or not b.startswith("ref_")}
        D += [(r, b, 100 * (1 - v / h["ref_uniforme"])) for b, v in h.items() if b != "ref_uniforme"]
    guarda(D, "robot variante sin_cambio", "ap_sin_cambio.csv")

    # lo que de verdad reciben con AP: el operador pedido que no se puede aplicar se cambia por otro sorteado
    D = []
    for r in LOS3:
        t = I[(I.carpeta == f"F1P20_{r}") & (I.cluster == "mullo") & (I.brazo == AP)]; O = [pd.read_csv(DATOS / x / "ops.csv", usecols=["op_name", "applied"]).groupby("op_name").applied.sum()[OPS] for x in t.ruta]
        D += [(r, o, v) for o, v in zip(OPS, np.mean([100 * o / o.sum() for o in O], 0))]
    guarda(D, "robot operador recibe", "ap_recibe.csv")

    # lo que pide, con los mismos tramos y pesos de results/que_empuja.csv, que sale de la primera de estas dos variantes. Sin la generación 0, que es la mezcla de partida: aquí la corrida está guardada cada 150 generaciones
    D, tramos = [], ((1, 375), (375, 1500), (1500, 3750))
    for r in LOS3:
        for b in (AP, "ap_rank_b08"):
            t = I[(I.carpeta == f"F1P20_{r}") & (I.cluster == "mullo") & (I.brazo == b)]; O = [pd.read_csv(DATOS / x / "ops.csv", usecols=["gen", "op_name", "prob"]).pivot(index="gen", columns="op_name", values="prob")[OPS] for x in t.ruta]
            D += [(r, b, k, v) for k, v in zip(OPS, 100 * np.mean([np.average([o[(o.index >= a) & (o.index < c)].mean() for a, c in tramos], axis=0, weights=[375, 1125, 2250]) for o in O], 0))]
    guarda(D, "robot variante operador pide", "ap_pide.csv")

    corrida_a_corrida(I)

    # la sonda del 22 de diciembre: cada operador aplicado a los mismos 60 padres, padre e hijo en los mismos episodios; poblaciones de repartir parejo, de la generación 75 en adelante
    S = pd.read_csv(NEAT / "logs/trabajo/mecanismo/sonda60.csv"); S = S[(S.mezcla == "uniforme") & (S.gen >= 75)]; g = S.groupby(["robot", "op"])
    t = pd.DataFrame(dict(premio=g.cred.mean(), rompe=100 * g.rompe.mean(), igual=100 * g.igual.mean(), mejora=100 * g.mejora.mean(), hijos=g.n.sum()))
    A = pd.read_csv(NEAT / "logs/trabajo/mecanismo/mezcla_ap.csv"); A = A[(A.brazo == AP) & (A.tramo < 3)]; w = A.tramo.map({0: 375, 1: 1125, 2: 2250}); a = (100 * A.prob * w).groupby([A.robot, A.op]).sum() / w.groupby([A.robot, A.op]).sum()
    guarda([(r, o, *t.loc[(r, o)], a[r, o]) for r in LOS3 for o in OPS], "robot operador premio rompe igual mejora hijos pide", "ap_premio.csv")


if __name__ == "__main__": os.nice(10); main()
