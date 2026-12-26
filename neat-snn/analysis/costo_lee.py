#!/usr/bin/env python3
"""Cuánto trabaja la red que entrega cada método (operaciones de sinapsis por segundo). Descriptivo, sin regla previa (docs/metodologia-aos.md, sección 63.1, «Lo que cuesta correr cada red»).
  python3 analysis/costo_lee.py      lee results/costo_red/{peores10,rescate59,siempre}.csv (los hace scripts_costo_red.sh en mullo, 5 episodios por red)
La unidad es una red. Se informa la mediana, porque unas pocas redes enormes mandan en el promedio, y cuántas veces lo del AOS con estado: media de los logaritmos dentro de cada población (o mezcla y semilla), con su intervalo t de 95 %."""
import os, re; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from scipy.stats import t as TS
NOM = dict(q="AOS con estado (Q-learning)", rlrq="AOS con estado (la misma tabla)", rlqn="AOS con estado (Q-learning de 10 pasos)", ap="AOS sin estado (AP)", gemelo="gemelo, sin mirar la red", parejo="repartir parejo",
           uniforme="repartir parejo", seguir="seguir igual", fija="mezcla fija que borra lo mismo", reparar="mezcla fija escrita a mano", optuna="pasar a Optuna", antes="la red que ya tenía", mala="seguir con la mezcla mala")
COL = "eventos_por_s"


def tabla(D, ref, orden, tit):
    P = D.pivot_table(index="par", columns="brazo", values=COL)
    print(f"\n{tit}\n  {'':42s} {'redes':>5s} {'neuronas':>8s} {'conexiones':>10s} {'sinapsis/s':>10s}   veces lo de «{NOM[ref]}» [95 %]")
    for b in orden:
        d = D[D.brazo == b]
        if not len(d): continue
        s = "—"
        if b != ref:
            x = np.log(P[b] / P[ref]).replace([np.inf, -np.inf], np.nan).dropna(); e = x.std(ddof=1) / len(x) ** .5 * TS.ppf(.975, len(x) - 1); s = f"×{np.exp(x.mean()):.1f} [{np.exp(x.mean() - e):.1f}, {np.exp(x.mean() + e):.1f}]  (n {len(x)})"
        print(f"  {NOM.get(b, b):42s} {len(d):5d} {d.neuronas.median():8.0f} {d.conexiones_activas.median():10.0f} {d[COL].median():10.0f}   {s}")


S = pd.read_csv("results/costo_red/siempre.csv"); S["brazo"] = S.carpeta.map(lambda c: "antes" if "estandar" in c else re.search(r"p\d+__(\w+)_s\d+", c)[1])
S["par"] = S.carpeta.map(lambda c: re.search(r"/s(\d+)", c)[1] if "estandar" in c else re.search(r"/p(\d+)__", c)[1])
tabla(S, "q", ["q", "fija", "reparar", "gemelo", "antes", "parejo", "ap", "seguir"], "Corridas normales de NEAT que se llenaron, péndulo (sección 63)")
R = pd.read_csv("results/costo_red/rescate59.csv"); X = R.carpeta.str.extract(r"rescate59/(.+)__(\w+?)_s(\d+)$"); R["par"], R["brazo"] = X[0] + "_" + X[2], X[1]
tabla(R, "q", ["q", "reparar", "gemelo", "optuna", "ap", "parejo", "seguir"], "Red dañada a mitad de corrida, péndulo (sección 59)")
T = pd.read_csv("results/costo_red/peores10.csv"); X = T.carpeta.str.extract(r"AR_P10\w*?_(idp|hopper|walker)/[^/]+/(m\d+)__(\w+)/s(\d+)$"); T["robot"], T["brazo"], T["par"] = X[0], X[2].replace("fija", "mala"), X[1] + "_" + X[3]
for r, n in (("idp", "péndulo"), ("hopper", "Hopper"), ("walker", "Walker2d")):
    d = T[T.robot == r]; tabla(d, "rlrq" if (d.brazo == "rlrq").any() else "ap", ["rlrq", "rlqn", "ap", "uniforme", "mala"], f"Desde el inicio, 10 peores mezclas, {n} (sección 35)")
