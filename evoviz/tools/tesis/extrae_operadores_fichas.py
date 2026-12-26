#!/usr/bin/env python3
"""Resume, una sola vez, lo que necesitan las figuras y las fichas de operadores. Deja archivos chicos en evoviz/tesis/datos/.

    python3 extrae_operadores_fichas.py

  op_tiempo.csv       la mezcla del AOS sin estado (AP) cada 150 generaciones, en cada una de sus 10 corridas por robot (ops.csv de datos_tesis)
  op_tiempo_amplios.csv   lo mismo con recursos amplios, una fila por corrida: cada cuánto cambia el operador más pedido y cuánto pide de borrar neurona
  op_hijo.csv         qué le pasa al hijo recién nacido con cada operador, por población: la sonda del 22 de diciembre
  op_golpe.csv        cuánto conserva de su examen una red sana si recibe una sola vez ese cambio, o si pierde 1 de cada 10 conexiones de sensor a motor (metodología 60.5)
  op_golpe_tamano.csv   lo mismo al apagar una conexión, con cuántas conexiones encendidas tenía cada red, y 16 redes de Hopper elegidas chicas
  op_une.csv          de cada 100 veces que se agrega una conexión, cuántas unen un sensor con un motor (metodología 60.4)
  op_motor_tipo.csv   doble péndulo: examen según cuántas de sus dos neuronas de motor cambiaron de tipo (metodología 61)
  op_sin_uno.csv      doble péndulo: la mezcla uniforme sin uno de los operadores (metodología 16.3)

Usa datos_tesis y neat-snn/logs/trabajo, que no están en el repositorio. Las cuentas son las de los programas que ya las leyeron una vez.
"""
import os
import re

import numpy as np
import pandas as pd

from estilo import DATOS, LOS3, NEAT, ORDEN_DATOS, ROBOTS, TESIS

OPS, TRABAJO, SALE = list(ORDEN_DATOS), NEAT / "logs/trabajo", TESIS / "datos"
CLAVE = {"péndulo": "idp", "Péndulo": "idp", "Hopper": "hopper", "Walker2d": "walker"}
DESDE = 75                                                                      # la sonda: antes casi ninguna red tiene neuronas ocultas y casi ninguna camina


def guarda(nombre: str, t: pd.DataFrame, dec: int = 3): t.to_csv(SALE / nombre, index=False, float_format=f"%.{dec}f"); print(f"  {nombre:<20}{len(t):>6} filas")


def tiempo():
    F = []
    for r in LOS3:
        for f in sorted((DATOS / f"corridas/mullo/F1P20_{r}/{ROBOTS[r].entorno}/ap_ranklin_b08").glob("s*/ops.csv")):
            p = 100 * pd.read_csv(f).pivot(index="gen", columns="op_name", values="prob")[OPS]
            F.append(p.reset_index().assign(robot=r, semilla=int(f.parent.name[1:])))
    guarda("op_tiempo.csv", pd.concat(F)[["robot", "semilla", "gen", *OPS]], 2)


def tiempo_amplios():
    """cambia: de cada 100 anotaciones (una cada 20 generaciones), en cuántas el operador más pedido no es el de la anotación anterior."""
    F = []
    for r in LOS3:
        for f in sorted((DATOS / f"corridas/xi/F0_casos_{r}/{ROBOTS[r].entorno}/ap_caso1").glob("s*/ops.csv")):
            p = 100 * pd.read_csv(f).pivot(index="gen", columns="op_name", values="prob")[OPS]; p = p[p.index > 0]; m = p.to_numpy().argmax(1); paso = np.unique(np.diff(p.index))
            F.append((r, int(f.parent.name[1:]), len(p), int(np.median(np.diff(p.index))), 100 * (m[1:] != m[:-1]).mean(), p.to_numpy().max(1).mean(), p.del_node.mean())); assert len(paso) <= 2, (f, paso)
    guarda("op_tiempo_amplios.csv", pd.DataFrame(F, columns="robot semilla anotaciones cada cambia parte del_node".split()), 2)


def hijo():
    """igual: el mismo puntaje en los 8 episodios; mejor: promedio mayor que el del padre; pierde: queda bajo cuatro quintos de lo del padre. premio: el que le daría AP, de 0 a 1."""
    d = pd.read_csv(TRABAJO / "mecanismo/sonda60.csv"); d = d[(d.gen >= DESDE) & (d.mezcla == "uniforme")]
    for k in ("igual", "mejora", "rompe", "cred"): d[k] = d[k] * d.n                    # cada momento pesa por los hijos que tuvo
    t = d.groupby(["robot", "op", "semilla"], as_index=False)[["n", "igual", "mejora", "rompe", "cred"]].sum()
    for k in ("igual", "mejora", "rompe"): t[k] = 100 * t[k] / t.n
    t["cred"] /= t.n; t["peor"] = 100 - t.igual - t.mejora
    t["robot"] = pd.Categorical(t.robot, LOS3); t["op"] = pd.Categorical(t.op, OPS); t = t.sort_values(["robot", "op", "semilla"])
    guarda("op_hijo.csv", t.rename(columns={"op": "operador", "n": "hijos", "mejora": "mejor", "rompe": "pierde", "cred": "premio"})[["robot", "operador", "semilla", "hijos", "igual", "mejor", "peor", "pierde", "premio"]])


def golpe():
    d = pd.read_csv(TRABAJO / "entradas/golpe/golpe.csv"); d = d[(d.conj == "sanas") & d.version.isin(["w", "x1", "n1", "c10"])]
    t = d.groupby(["robot", "version", "red"], as_index=False).parte_que_conserva.mean()                       # cuatro sorteos por red: la unidad es la red
    t["robot"] = t.robot.map(CLAVE); t["operador"] = t.version.map({"w": "perturb_w", "x1": "toggle", "n1": "add_node", "c10": "corta_10"})
    guarda("op_golpe.csv", t.rename(columns={"parte_que_conserva": "conserva"})[["robot", "operador", "red", "conserva"]], 4)


def golpe_tamano():
    """Apagar una sola conexión: ¿cuesta distinto por el robot o por cuántas tiene la red? A las 16 redes de cada robot se suman 16 de Hopper con 45 conexiones o menos."""
    C = TRABAJO / "entradas/golpe"; d = pd.read_csv(C / "golpe.csv"); d = d[(d.version == "x1") & ((d.conj == "sanas") | (d.conj == "chicas") & (d.robot == "Hopper"))]
    t = d.groupby(["robot", "conj", "red"], as_index=False).parte_que_conserva.mean(); t = t.merge(pd.concat(pd.read_csv(C / f) for f in ("seleccion.csv", "seleccion2.csv"))[["conj", "red", "conexiones"]], on=["conj", "red"], validate="1:1")
    t["robot"] = t.robot.map(CLAVE); guarda("op_golpe_tamano.csv", t.assign(chicas=(t.conj == "chicas").astype(int)).rename(columns={"parte_que_conserva": "conserva"})[["robot", "chicas", "red", "conexiones", "conserva"]], 4)


def une():
    F = []
    for l in (TRABAJO / "entradas/control/cuenta_agregar.txt").read_text(encoding="utf-8").splitlines():
        r = next((CLAVE[k] for k in CLAVE if l.startswith(k)), None)
        if r is None: continue
        for a, m, lo, hi, n in re.findall(r"(\d+(?:-\d+)?|más de \d+): ([\d.]+) \[([\d.]+), ([\d.]+)\] \((\d+)\)", l): F.append((r, a, float(m), float(lo), float(hi), int(n)))
    guarda("op_une.csv", pd.DataFrame(F, columns="robot ocultas unen bajo alto redes".split()), 1)


def motor_tipo():
    d = pd.read_csv(TRABAJO / "motores_tipo/motores.csv", dtype={"encoder": str}); d = d[d.robot == "péndulo"]
    d = d[(d.decode == "trace") & (d.decode_tau == 50) & (d.encoder.isin(["current", "nan"]) | d.encoder.isna()) & d.obs_norm.astype(str).str.contains("_v2") & (pd.to_numeric(d.i_max, errors="coerce") == 28)]
    d = d[d["pop"].isin([20, 150])].assign(cambiadas=lambda x: (2 * x.cambiados).round().astype(int))            # el controlador de la tesis, como en cuenta.py
    guarda("op_motor_tipo.csv", d.groupby(["pop", "cambiadas"], as_index=False).agg(corridas=("examen", "size"), examen=("examen", "mean")).rename(columns={"pop": "redes"}))


def sin_uno():
    F = [(o, int(f.parent.name[1:]), float(re.search(r"test_mean=([-\d.]+)", f.read_text())[1])) for o, b in (("add_node", "sin_addnodo"), ("del_node", "sin_delnodo"), ("neuron_type", "sin_tipo"))
         for f in sorted((DATOS / "corridas/mullo/H20_nodos_idp/mjidp" / b).glob("s*/generalization.txt"))]
    guarda("op_sin_uno.csv", pd.DataFrame(F, columns="sin semilla examen".split()), 2)


if __name__ == "__main__":
    os.nice(10); SALE.mkdir(parents=True, exist_ok=True)
    for f in (tiempo, tiempo_amplios, hijo, golpe, golpe_tamano, une, motor_tipo, sin_uno): f()
