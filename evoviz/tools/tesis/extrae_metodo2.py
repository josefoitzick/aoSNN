#!/usr/bin/env python3
"""Saca de las corridas lo que necesita el capítulo 3 y lo deja, chico, en evoviz/tesis/datos: así las figuras no dependen de tener las corridas.
(extrae_metodo.py saca lo de «robots» y «controlador»; aquí va lo demás.)

    python3 extrae_metodo2.py hijos      hijos.csv: cuántos hijos nacen por generación con recursos amplios y limitados, con la mezcla uniforme
    python3 extrae_metodo2.py examen     examen_ejemplo.json: los 4 episodios con que se eligió a un campeón y los 100 de su examen, uno por uno
    python3 extrae_metodo2.py elegido    elegido.csv: el puntaje con que se eligió a cada campeón y su examen, corrida por corrida
    python3 extrae_metodo2.py campanas   campanas.csv: cuántas corridas tiene cada carpeta de datos_tesis

Hace falta correrlo sólo si cambia de dónde salen. Usa datos_tesis (fuera del repositorio) y, para «examen», el programa neat-snn/build/neat_snn.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from estilo import DATOS, LOS3, NEAT, ROBOTS, TESIS

SALE = TESIS / "datos"
UNIFORME = {"amplios": ("xi", "F0_casos", "caso1", 150, 1000), "limitados": ("mullo", "F1P20", "ref_uniforme", 20, 7500)}      # máquina, campaña, brazo, redes, generaciones


def hijos():
    """La columna «applied» de ops.csv suma los hijos de cada operador entre una fila y la siguiente (150 generaciones, o 20 con recursos amplios)."""
    F = []
    for rec, (maq, camp, brazo, redes, gens) in UNIFORME.items():
        for r in LOS3:
            fs = sorted((DATOS / "corridas" / maq / f"{camp}_{r}" / ROBOTS[r].entorno / brazo).glob("s*/ops.csv"))
            for f in fs:
                o = pd.read_csv(f, usecols=["gen", "op_id", "applied"]); ultima = int(o.gen.max())
                if ultima != gens: raise SystemExit(f"{f} termina en la generación {ultima} y no en la {gens}")
                F.append((rec, r, redes, gens, int(f.parent.name[1:]), o.op_id.nunique(), int(o.applied.sum())))
            print(f"  {rec:<9} {r:<7} {len(fs)} corridas")
    d = pd.DataFrame(F, columns="recursos robot redes generaciones semilla operadores hijos".split()); d.to_csv(SALE / "hijos.csv", index=False)
    print(d.assign(por_gen=d.hijos / d.generaciones).groupby(["recursos", "robot"]).por_gen.agg(["mean", "min", "max"]).round(2)); print(SALE / "hijos.csv")


# ------------------------------------------------------------------------------------------------------------------------ un examen, repetido aquí

EJEMPLO = ("idp", "mullo/F1P20_idp/mjidp/ref_uniforme/s701", 701)                    # doble péndulo, 20 redes, mezcla uniforme
M64 = (1 << 64) - 1
TIPOS = "RS FS IB CH LTS RZ TONIC_SPIKING PHASIC_SPIKING TONIC_BURSTING PHASIC_BURSTING MIXED_MODE SFA CLASS1 CLASS2 SPIKE_LATENCY SUBTHR_OSC INTEGRATOR REBOUND_SPIKE REBOUND_BURST".split()


def _mezcla_semilla(a: int, b: int, c: int) -> int:
    """mixSeed de src/population.cpp: de la semilla de la corrida, la generación y el número del episodio sale la semilla del episodio."""
    h = (a * 0x9E3779B97F4A7C15 & M64) ^ ((b + 0x7F4A7C15) * 0xBF58476D1CE4E5B9 & M64) ^ ((c + 1) * 0x94D049BB133111EB & M64)
    h ^= h >> 31; h = h * 0xBF58476D1CE4E5B9 & M64
    return h ^ h >> 29


def _para_el_programa(objetivo: int) -> int:
    """--eval-genome corre el episodio 0x5EED0000 + semilla × 1000003: la semilla que hay que darle para que salga ése."""
    return (objetivo - 0x5EED0000) * pow(1000003, -1, 1 << 64) & M64


def _red_exacta(campeon: Path, a: Path):
    """campeon.txt trae la red con 17 decimales; el programa lee el formato de best_genome.txt."""
    L = [l.split() for l in campeon.read_text().split("\n") if l.strip()]; n, c = int(L[0][-2]), int(L[0][-1])
    neu = [f"  {i} {('in', 'hid', 'out')[int(q)]} {TIPOS[int(t)]} {o} {e} {h}" for i, q, t, o, e, h in L[1:1 + n]]
    con = [f"  {i} {p}->{s} {w} {'exc' if x == '1' else 'inh'} {'on' if on == '1' else 'off'}" for i, p, s, w, x, on in L[1 + n:1 + n + c]]
    a.write_text("\n".join(["genome", "neurons", *neu, "connections", *con]) + "\n")
    return float(L[0][2])


def examen():
    r, ruta, semilla = EJEMPLO; d = DATOS / "corridas" / ruta; dice = dict(l.split("=") for l in (d / "generalization.txt").read_text().split())
    op = subprocess.run(["bash", "-c", f"source fenotipo_congelado.sh; echo $(fenotipo {r})"], cwd=NEAT, check=True, capture_output=True, text=True).stdout.split()
    with tempfile.TemporaryDirectory() as t:
        red = Path(t, "red.txt"); puntaje = _red_exacta(d / "campeon.txt", red)

        def episodio(generacion: int, e: int) -> float:
            s = subprocess.run(["./build/neat_snn", *op, "--eval-genome", str(red), "--eval-episodes", "1", "--eval-seed", str(_para_el_programa(_mezcla_semilla(semilla, generacion, e))), "--threads", "1"],
                               cwd=NEAT, check=True, capture_output=True, text=True, timeout=60).stdout
            return float(re.search(r"media (-?[\d.]+)", s).group(1))
        X = [episodio(777777, 1000 + e) for e in range(100)]
        for k, v in (("test_mean", sum(X) / 100), ("test_min", min(X)), ("test_max", max(X))):
            if abs(v - float(dice[k])) > 0.02: raise SystemExit(f"{k}: aquí da {v:.2f} y la corrida dice {dice[k]}")
        print(f"  los 100 del examen dan lo mismo que la corrida: {float(dice['test_mean']):.2f}")
        g = pd.read_csv(d / "gen.csv"); i = int((g.best_ever >= puntaje - 0.01).idxmax()); desde, hasta = int(g.gen[i - 1]) + 1, int(g.gen[i])      # entre qué generaciones apareció
        for G in range(desde, hasta + 1):
            E = [episodio(G, 0)]
            if E[0] < 4 * puntaje - 3 * max(X) - 1: continue                          # con ése, los otros tres no alcanzan para dar el promedio
            E += [episodio(G, e) for e in (1, 2, 3)]
            if abs(sum(E) / 4 - puntaje) < 0.02: break
        else: raise SystemExit(f"no se encontró en qué generación se eligió (se buscó entre {desde} y {hasta})")
    J = dict(de=f"datos_tesis/corridas/{ruta}", robot=r, generacion=G, puntaje=puntaje, eligieron=E, examen=X, promedio=float(dice["test_mean"]))
    (SALE / "examen_ejemplo.json").write_text(json.dumps(J) + "\n"); print(f"  se eligió en la generación {G}, con {[round(x / ROBOTS[r].por_unidad, 1) for x in E]}\n{SALE / 'examen_ejemplo.json'}")


def elegido():
    """train_fitness: el puntaje con que ganó (4 episodios); test_mean: su examen (100 nuevos). Con la mezcla uniforme, en las dos formas de repartir el gasto."""
    F = []
    for rec, (maq, camp, brazo, *_) in UNIFORME.items():
        for r in LOS3:
            for f in sorted((DATOS / "corridas" / maq / f"{camp}_{r}" / ROBOTS[r].entorno / brazo).glob("s*/generalization.txt")):
                x = dict(l.split("=") for l in f.read_text().split()); k = ROBOTS[r].por_unidad
                F.append((rec, r, int(f.parent.name[1:]), round(float(x["train_fitness"]) / k, 3), round(float(x["test_mean"]) / k, 3)))
    d = pd.DataFrame(F, columns="recursos robot semilla al_elegir examen".split()); d.to_csv(SALE / "elegido.csv", index=False)
    print(d.groupby(["recursos", "robot"])[["al_elegir", "examen"]].agg(["mean", "size"]).round(2)); print(SALE / "elegido.csv")


def campanas():
    I = pd.read_csv(DATOS / "indice.csv", low_memory=False); I["prefijo"] = I.carpeta.str.replace(r"_(idp|hopper|walker|ant)(_.*)?$", "", regex=True)
    d = I.groupby(["seccion", "campaña", "prefijo", "cluster", "robot", "redes", "generaciones"], dropna=False).size().rename("corridas").reset_index()
    d.to_csv(SALE / "campanas.csv", index=False); print(f"  {len(I)} corridas en {len(d)} grupos\n{SALE / 'campanas.csv'}")


if __name__ == "__main__":
    os.nice(10); HACE = dict(hijos=hijos, examen=examen, elegido=elegido, campanas=campanas)
    for q in sys.argv[1:] or HACE: HACE[q]()
