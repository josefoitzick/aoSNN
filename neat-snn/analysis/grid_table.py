#!/usr/bin/env python3
"""Cuadro de la grilla codificador x lector x ganancia (runs_cluster/G_<robot>[_<enc>]_<lector>_g<gain>/<env>/static/s<seed>/).
Por celda: media de la curva reservada (probe_gen_best, columna 3 de test.csv) en la generación de referencia (robots g100,
péndulo g300) y del examen (generalization.txt), en unidades del entorno; n = semillas con dato.

  python3 analysis/grid_table.py [runs_cluster] [robot ...]        # sin robots: los cuatro
Sólo biblioteca estándar (xi no tiene pandas utilizable).
"""
import glob, os, re, statistics as st, sys

UNIT = {"idp": (187.0, "s", 300), "hopper": (125.0, "m", 100), "walker": (125.0, "m", 100), "ant": (20.0, "m", 100)}
ENCS = ["current", "poisson", "population"]
DECS = ["count", "trace", "membrane", "latency"]
PAT = re.compile(r"^G_(idp|hopper|walker|ant)_(?:(poisson|population)_)?(count|trace|membrane|latency)_g(\d+)$")


def cell(path, div, gref):
    held, exam = [], []
    for r in glob.glob(f"{path}/*/static/s*"):
        t = f"{r}/test.csv"
        if os.path.exists(t):
            for line in open(t).read().split("\n")[1:]:
                c = line.split(",")
                if len(c) >= 3 and c[0] == str(gref):
                    held.append(float(c[2]) / div)
        g = f"{r}/generalization.txt"
        if os.path.exists(g):
            for line in open(g):
                if line.startswith("test_mean="):
                    exam.append(float(line[10:]) / div)
    return held, exam


def main():
    root = sys.argv[1] if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else "runs_cluster"
    robots = [a for a in sys.argv[1:] if a in UNIT] or list(UNIT)
    data = {}
    for d in glob.glob(f"{root}/G_*"):
        m = PAT.match(os.path.basename(d))
        if not m:
            continue
        robot, enc, dec, gain = m.group(1), m.group(2) or "current", m.group(3), int(m.group(4))
        data[(robot, enc, dec, gain)] = d
    for robot in robots:
        div, u, gref = UNIT[robot]
        gains = sorted({k[3] for k in data if k[0] == robot})
        if not gains:
            continue
        print(f"\n=== {robot}: reservada g{gref} [{u}] / examen [{u}] (n reservada)   ganancias: " + "  ".join(f"{g:>13d}" for g in gains))
        for enc in ENCS:
            for dec in DECS:
                row = []
                for g in gains:
                    p = data.get((robot, enc, dec, g))
                    h, e = cell(p, div, gref) if p else ([], [])
                    hs = f"{st.mean(h):5.1f}" if h else "    -"
                    es = f"{st.mean(e):5.1f}" if e else "    -"
                    row.append(f"{hs}/{es}({len(h):2d})")
                if any("-" not in r.split("(")[0] or r.split("(")[1] != " 0)" for r in row):
                    print(f"{enc:10s} {dec:8s} " + "  ".join(row))


if __name__ == "__main__":
    main()
