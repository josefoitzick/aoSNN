#!/usr/bin/env python3
"""Lo que los capítulos 1 y 2 necesitan de datos_tesis, resumido en dos archivos chicos de evoviz/tesis/datos/.

    python3 extrae_marco.py

  recorrido_corridas.csv    cuántas corridas hay de cada campaña y robot en datos_tesis/indice.csv, y cuántas redes evaluaron (redes × generaciones). Llega hasta el 22 de diciembre
  idea_ap.csv               lo que pidió el AOS sin estado (AP) en una corrida de Hopper, al comienzo, a la mitad y al final (gen, operador, pide)

Usa datos_tesis, que está fuera del repositorio.
"""
import pandas as pd

from estilo import DATOS, TESIS

CORRIDA = "corridas/mullo/F1P20_hopper/mjhopper_h0/ap_ranklin_b08/s701/ops.csv"      # de las diez corridas, la única con un favorito distinto en cada uno de los tres momentos
MOMENTOS = (150, 3750, 7500)                                                         # la primera anotación, la mitad y la última


def main():
    d = pd.read_csv(DATOS / "indice.csv", usecols=["seccion", "campaña", "robot", "redes", "generaciones"]); d["evaluaciones"] = d.redes * d.generaciones
    d = d.groupby(["seccion", "campaña", "robot"]).evaluaciones.agg(corridas="size", evaluaciones="sum").reset_index()
    f = TESIS / "datos" / "recorrido_corridas.csv"; d.to_csv(f, index=False); print(f, d.corridas.sum(), "corridas")
    o = pd.read_csv(DATOS / CORRIDA); o = o[o.gen.isin(MOMENTOS)].assign(pide=lambda q: (100 * q.prob).round(2)).rename(columns={"op_name": "operador"})[["gen", "operador", "pide"]]
    f = TESIS / "datos" / "idea_ap.csv"; o.to_csv(f, index=False); print(f, {g: q.set_index("operador").pide.idxmax() for g, q in o.groupby("gen")})


if __name__ == "__main__": main()
