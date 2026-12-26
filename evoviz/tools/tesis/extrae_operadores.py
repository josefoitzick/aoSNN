#!/usr/bin/env python3
"""Mide en las corridas cuánto pide cada método cada operador y lo deja en evoviz/tesis/datos/op_reparto.csv.

    python3 extrae_operadores.py

Columnas: robot, metodo, operador, pide, recibe, primero, corridas, fuente. Todo por cada 100 hijos.
  pide      cuántos hijos le asigna la mezcla, en promedio durante la corrida (ops.csv la anota cada 150 generaciones)
  recibe    cuántos lo reciben de verdad: si el operador pedido no se puede aplicar, el hijo nace sin cambio. El operador «ninguno» cuenta a esos hijos
  primero   en cuántas de cada 100 generaciones es el más pedido

De cada robot el Q-learning entra cuando están su tabla definitiva (data/politica/rl/qn_<robot>.txt) y, si pide cosas distintas según la red, el archivo de
decisiones de CASILLAS (columnas casilla, operador y decisiones). Usa datos_tesis, que está fuera del repositorio.
"""
import os

import numpy as np
import pandas as pd

from estilo import DATOS, LOS3, NEAT, ORDEN_DATOS, ROBOTS, TESIS

OPS = list(ORDEN_DATOS)
FIJAS = {"uniforme": "ref_uniforme", "estandar": "ref_defecto", "optuna": "ref_optuna20"}       # carpeta de cada una en F1P20_<robot>
AP = "ap_ranklin_b08"
CASILLAS = {"hopper": "logs/trabajo/lectura_hopper/salida/casillas.csv",                       # qué operador eligió el Q-learning en cada decisión de sus corridas
            "walker": "logs/trabajo/espera_25dic/lectores/walker_rlqn/salida/casillas.csv"}


def corridas(r: str, brazo: str) -> list: return sorted((DATOS / f"corridas/mullo/F1P20_{r}/{ROBOTS[r].entorno}/{brazo}").glob("s*/ops.csv"))


def mide(fs: list) -> dict:
    """Promedio entre corridas de lo que pide la mezcla, de cuántos hijos recibieron cada operador por generación y de cuántas veces fue el más pedido."""
    P, A, M = [], [], []
    for f in fs:
        d = pd.read_csv(f); t = {k: d.pivot(index="gen", columns="op_name", values=k)[OPS] for k in ("prob", "applied")}; p = t["prob"].iloc[1:]              # la generación 0 todavía no eligió nada
        P.append(100 * p.mean()); A.append(t["applied"].sum() / t["applied"].index.max()); M.append(100 * p.idxmax(axis=1).value_counts(normalize=True).reindex(OPS, fill_value=0))
    return dict(pide=np.mean(P, 0), hijos=np.mean(A, 0), primero=np.mean(M, 0), n=len(fs))


def q_learning(r: str) -> tuple | None:
    """(lo que pide, veces que es el más pedido, corridas, de dónde sale). Su política da a cada decisión la mitad de los hijos al operador elegido y 5 de cada 100 a los demás."""
    politica = NEAT / f"data/politica/rl/qn_{r}.txt"
    if not politica.exists(): return None
    L = [l.split() for l in politica.read_text().splitlines()]; i = next(k for k, l in enumerate(L) if l[0] == "tabla"); tabla = np.array([l for l in L[i + 1:-1]], float)
    mezclas = 100 * np.array([l[1:] for l in L if l[0] == "m"], float); elige = tabla.argmax(1)
    if len(set(elige)) == 1: veces, n, de = np.eye(11)[elige[0]], 0, f"neat-snn/data/politica/rl/qn_{r}.txt"                                                  # pide lo mismo en todas las casillas: no hace falta contar
    elif r in CASILLAS:
        c = pd.read_csv(NEAT / CASILLAS[r]); assert (elige[c.casilla] == c.operador).all(), "las decisiones no son las de esa tabla"
        veces = c.groupby("operador").decisiones.sum().reindex(range(11), fill_value=0).to_numpy() / c.decisiones.sum(); n, de = c.groupby(["mezcla", "semilla"]).ngroups, f"neat-snn/{CASILLAS[r]}"
    else: return None
    return veces @ mezclas, 100 * veces, n, de


def main():
    F = []
    for r in LOS3:
        base = None
        for m, brazo in (*FIJAS.items(), ("ap", AP)):
            fs = corridas(r, brazo)
            if not fs: print(f"  {r} {m}: no hay corridas en F1P20_{r}/{brazo}"); continue
            q = mide(fs); de = f"datos_tesis/corridas/mullo/F1P20_{r}/{ROBOTS[r].entorno}/{brazo}/s*/ops.csv"
            if m == "uniforme": base = q["hijos"].sum()                                        # los hijos de cada generación: con la uniforme casi todos reciben el operador
            recibe = 100 * q["hijos"] / max(base, q["hijos"].sum())
            for k, o in enumerate(OPS): F.append((r, m, o, q["pide"][k], recibe[k], q["primero"][k] if m == "ap" else None, q["n"], de))
            F.append((r, m, "ninguno", None, 100 - recibe.sum(), None, q["n"], de))
            print(f"  {r:<7}{m:<9} n {q['n']:>2}  hijos con operador por generación {q['hijos'].sum():5.2f}  sin operador {100 - recibe.sum():4.1f} %  lo más pedido {OPS[int(np.argmax(q['pide']))]} {q['pide'].max():.1f} %")
        q = q_learning(r)
        if q is None: print(f"  {r} rlqn: pendiente"); continue
        for k, o in enumerate(OPS): F.append((r, "rlqn", o, q[0][k], None, q[1][k], q[2] or None, q[3]))
        print(f"  {r:<7}rlqn      " + ", ".join(f"{OPS[k]} {q[0][k]:.1f} %" for k in np.argsort(-q[0])[:2]))
    t = pd.DataFrame(F, columns="robot metodo operador pide recibe primero corridas fuente".split()); t["corridas"] = t.corridas.astype("Int64")
    f = TESIS / "datos" / "op_reparto.csv"; f.parent.mkdir(parents=True, exist_ok=True); t.to_csv(f, index=False, float_format="%.3f"); print(f)


if __name__ == "__main__": os.nice(10); main()
