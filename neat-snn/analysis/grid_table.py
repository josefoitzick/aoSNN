#!/usr/bin/env python3
"""Cuadro y regla de decisión de la grilla de fenotipo (docs/metodologia-fenotipo.md).

Lee runs_cluster/<PREFIJO>_<robot>_[<enc>_]<lector>_g<gain>/<env>/static/s<seed>/ (PREFIJO P0 por defecto; G = piloto).
Por celda: media del EXAMEN (generalization.txt, 100 episodios al final de la corrida; medida primaria) y de la curva reservada
(probe_gen_best de test.csv en la última generación común), en unidades del entorno, y n de semillas.
Decisión: por robot y candidata (codificador, lector), su mejor ganancia por examen; puntaje = examen / mejor del robot;
promedio de puntajes sobre los robots con dato; además rango medio (robustez) y aviso si la mejor ganancia cae en un borde.

  python3 analysis/grid_table.py [--prefix P0] [--root runs_cluster] [--min-n 5] [robot ...]
Sólo biblioteca estándar.
"""
import glob, os, re, statistics as st, sys

UNIT = {"idp": (187.0, "s"), "hopper": (125.0, "m"), "walker": (125.0, "m"), "ant": (20.0, "m")}
ENCS = ["current", "poisson", "population"]
DECS = ["count", "trace20", "trace50", "trace", "membrane", "latency"]


def arg(flag, default):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def cell(path, div):
    held, exam = {}, []
    for r in glob.glob(f"{path}/*/static/s*"):
        t = f"{r}/test.csv"
        if os.path.exists(t):
            for line in open(t).read().split("\n")[1:]:
                c = line.split(",")
                if len(c) >= 3:
                    held.setdefault(int(c[0]), []).append(float(c[2]) / div)
        g = f"{r}/generalization.txt"
        if os.path.exists(g):
            for line in open(g):
                if line.startswith("test_mean="):
                    exam.append(float(line[10:]) / div)
    return held, exam


def main():
    prefix, root, min_n = arg("--prefix", "P0"), arg("--root", "runs_cluster"), int(arg("--min-n", "5"))
    robots = [a for a in sys.argv[1:] if a in UNIT] or list(UNIT)
    pat = re.compile(rf"^{prefix}_(idp|hopper|walker|ant)_(?:(current|poisson|population)_)?(count|trace20|trace50|trace|membrane|latency)_g(\d+)$")
    data = {}
    for d in glob.glob(f"{root}/{prefix}_*"):
        m = pat.match(os.path.basename(d))
        if m:
            data[(m.group(1), m.group(2) or "current", m.group(3), int(m.group(4)))] = d
    best = {}   # (robot, enc, dec) -> (examen, gain, n, borde)
    for robot in robots:
        div, u = UNIT[robot]
        gains = sorted({k[3] for k in data if k[0] == robot})
        if not gains:
            continue
        print(f"\n=== {robot}: examen / reservada final [{u}] (n examen)   ganancia: " + " ".join(f"{g:>15d}" for g in gains))
        for enc in ENCS:
            for dec in DECS:
                row, cells = [], []
                for g in gains:
                    p = data.get((robot, enc, dec, g))
                    held, exam = cell(p, div) if p else ({}, [])
                    last = max(held) if held else None
                    hs = f"{st.mean(held[last]):5.1f}" if held else "    -"
                    es = f"{st.mean(exam):5.1f}" if exam else "    -"
                    row.append(f"{es}/{hs}({len(exam):2d})")
                    if len(exam) >= min_n:
                        cells.append((st.mean(exam), g, len(exam)))
                if any(not r.startswith("    -/    -") for r in row):
                    print(f"{enc:10s} {dec:8s} " + " ".join(row))
                if cells:
                    e, g, n = max(cells)
                    best[(robot, enc, dec)] = (e, g, n, g in (gains[0], gains[-1]))
    if not best:
        return
    print(f"\n=== DECISIÓN (celdas con n >= {min_n}): mejor ganancia por candidata y robot; puntaje = examen / mejor del robot")
    top = {r: max(v[0] for k, v in best.items() if k[0] == r) for r in robots if any(k[0] == r for k in best)}
    cands = sorted({(k[1], k[2]) for k in best})
    ranks = {}
    for r in top:
        order = sorted(cands, key=lambda c: -best.get((r,) + c, (float("-inf"),))[0])
        for i, c in enumerate(order):
            if (r,) + c in best:
                ranks.setdefault(c, []).append(i + 1)
    rows = []
    for c in cands:
        sc, txt = [], []
        for r in top:
            b = best.get((r,) + c)
            if b:
                s = b[0] / top[r] if top[r] > 0 else 0.0
                sc.append(s)
                txt.append(f"{r} {s:4.2f} (g{b[1]}{'*' if b[3] else ''}, {b[0]:.1f}, n{b[2]})")
            else:
                txt.append(f"{r}  -")
        rows.append((st.mean(sc), len(sc), st.mean(ranks[c]), c, txt))
    print(f"{'codificador':11s} {'lector':8s} {'media':>5s} {'robots':>6s} {'rango':>5s}   detalle (* = mejor ganancia en un borde de la escalera)")
    for mean, k, rk, c, txt in sorted(rows, key=lambda x: (-x[1], -x[0])):
        print(f"{c[0]:11s} {c[1]:8s} {mean:5.2f} {k:6d} {rk:5.1f}   " + " | ".join(txt))


if __name__ == "__main__":
    main()
