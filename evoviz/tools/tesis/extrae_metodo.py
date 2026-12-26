#!/usr/bin/env python3
"""Saca de las corridas lo que necesita el capítulo 3 y lo deja, chico, en evoviz/tesis/datos: así las figuras no dependen de tener las corridas.

    python3 extrae_metodo.py posturas   posturas.json: cómo se mueve el mejor campeón de cada robot, en un episodio nuevo
    python3 extrae_metodo.py senales    senales.json: un segundo de lo que pasa dentro del controlador del campeón del doble péndulo

Hace falta correrlo sólo si cambia de dónde salen. Usa datos_tesis (fuera del repositorio) y el programa neat-snn/build/neat_snn; «senales» además
compila senales.cpp con las fuentes de neat-snn (cerca de un minuto).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from estilo import AQUI, DATOS, LOS3, NEAT, REPO, ROBOTS, TESIS

TRAMO = {"idp": (200, 60), "hopper": (300, 160), "walker": (300, 160)}            # desde qué paso y cuántos: algo más de dos ciclos de la marcha


def posturas():
    """El campeón con mejor examen entre las corridas con recursos limitados, y sus posiciones paso a paso (qpos de MuJoCo)."""
    I = pd.read_csv(DATOS / "indice.csv", low_memory=False)
    I = I[(I.redes == 20) & (I.generaciones == 7500) & (I.cluster == "mullo")]     # las de xi pueden dar otros decimales en este procesador
    sale = {}
    for r in LOS3:
        c = I[I.entorno == ROBOTS[r].entorno].sort_values("examen", ascending=False).iloc[0]; desde, n = TRAMO[r]
        with tempfile.TemporaryDirectory() as d:
            orden = (f"source fenotipo_congelado.sh; ulimit -c 0; ./build/neat_snn $(fenotipo {r}) --eval-genome '{DATOS / c.ruta / 'best_genome.txt'}' "
                     f"--eval-episodes 1 --eval-seed 999 --threads 1 --trace '{d}/t.json'")
            subprocess.run(["bash", "-c", orden], cwd=NEAT, check=True, capture_output=True, timeout=300)
            t = json.loads(Path(d, "t.json").read_text())
        S = t["states"]; S = S[0] if isinstance(S[0][0], list) else S
        sale[r] = dict(de=f"datos_tesis/{c.ruta}", examen=round(float(c.examen), 1), dt=t["dt"], posturas=[[round(x, 4) for x in q] for q in S[desde:desde + n]])
        print(f"  {r:<7} {sale[r]['examen']} {ROBOTS[r].unidad}  {c.ruta}  {len(sale[r]['posturas'])} posturas")
    f = TESIS / "datos" / "posturas.json"; f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("{\n" + ",\n".join(f' "{r}": {json.dumps(v)}' for r, v in sale.items()) + "\n}\n"); print(f)


FUENTES = ("neuron network", "genome genome_io operators selector controller fast_net mujoco_idp env_mjidp population")        # del simulador y de neat-snn
SEGUNDO = (0, 20)                                                                 # desde qué decisión y cuántas: el primer segundo, cuando corrige el empujón del comienzo


def senales():
    """Un segundo del mismo episodio que se ve en posturas.json: lo que siente, la corriente, los disparos, las tasas y la red."""
    ruta = json.loads((TESIS / "datos" / "posturas.json").read_text())["idp"]["de"]
    ventana, ganancia = re.search(r"^\s+idp\)\s+env=mjidp;\s+win=(\d+);\s+ms=\d+;\s+g=(\d+)", (NEAT / "fenotipo_congelado.sh").read_text(), re.M).groups()
    snn, mj = REPO / "snn-simulator", NEAT / "external" / "mujoco"
    with tempfile.TemporaryDirectory() as d:
        cpp = [AQUI / "senales.cpp", *(snn / "src/core" / f"{x}.cpp" for x in FUENTES[0].split()), *(NEAT / "src" / f"{x}.cpp" for x in FUENTES[1].split())]
        for f in cpp:
            print(f"  compilo {f.name}", flush=True)
            subprocess.run(["g++", "-std=c++17", "-O2", "-march=native", "-fopenmp", f"-DNEAT_SOURCE_DIR=\"{NEAT}\"", f"-I{NEAT}/include", f"-I{snn}/include", f"-I{mj}/include", "-c", str(f), "-o", f"{d}/{f.stem}.o"], check=True)
        subprocess.run(["g++", "-fopenmp", *(f"{d}/{f.stem}.o" for f in cpp), f"-L{mj}/lib", "-lmujoco", f"-Wl,-rpath,{mj}/lib", "-o", f"{d}/senales"], check=True)
        s = subprocess.run([f"{d}/senales", "idp", str(DATOS.parent / ruta / "best_genome.txt"), str(NEAT / "data/obsnorm/mjidp_v2.txt"), ventana, ganancia, *map(str, SEGUNDO)], check=True, capture_output=True, text=True, timeout=300).stdout
    J = {"de": ruta, "desde": SEGUNDO[0], **json.loads(s)}; f = TESIS / "datos" / "senales.json"; f.write_text(json.dumps(J, separators=(",", ":")) + "\n")
    print(f"  puntaje {J['puntaje']:.1f} en {J['decisiones']} decisiones, {len(J['disparos'])} disparos en el segundo elegido\n{f}")


if __name__ == "__main__":
    os.nice(10); que = sys.argv[1:] or ["posturas", "senales"]
    for q in que: {"posturas": posturas, "senales": senales}[q]()
