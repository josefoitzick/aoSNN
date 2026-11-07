#!/usr/bin/env python3
"""Resumen rápido de sondas: curva reservada (columna probe_gen_best de test.csv) por generación y examen (generalization.txt),
en unidades del entorno. Sirve con corridas sin terminar (la curva se escribe cada --test-every gens).

  python analysis/probe_summary.py runs_cluster/O_hopper_p_on_g40 runs_cluster/O_walker_p_on_g60 ...

Unidades: Hopper/Walker2d metros = fitness/125 (8 s); Ant/HalfCheetah metros = fitness/20; doble péndulo segundos = fitness/187.
"""
import glob, os, statistics as st, sys

UNITS = [("mjhopper", 125, "m"), ("mjwalker", 125, "m"), ("mjant", 20, "m"), ("mjhalfcheetah", 20, "m"), ("mjidp", 187, "s")]


def unit(env):
    for p, d, u in UNITS:
        if env.startswith(p):
            return d, u
    return 1, ""


def summ(xs, d, u):
    if not xs:
        return "-"
    m = st.mean(xs)
    cv = st.pstdev(xs) / m if m else 0
    return f"{m / d:6.2f} {u} (n {len(xs):2d}, cv {cv:.2f}, máx {max(xs) / d:6.1f})"


def main():
    for camp in sys.argv[1:]:
        for envdir in sorted(glob.glob(f"{camp}/*")):
            env = os.path.basename(envdir)
            d, u = unit(env)
            for conddir in sorted(glob.glob(f"{envdir}/*")):
                runs = glob.glob(f"{conddir}/s*")
                cur, ex, gens, done = {}, [], [], 0
                for r in runs:
                    if os.path.exists(f"{r}/test.csv"):
                        for line in open(f"{r}/test.csv").read().split("\n")[1:]:
                            if line:
                                p = line.split(",")
                                cur.setdefault(int(p[0]), []).append(float(p[2]))
                    if os.path.exists(f"{r}/gen.csv"):
                        lines = open(f"{r}/gen.csv").read().strip().split("\n")
                        if len(lines) > 1:
                            gens.append(int(lines[-1].split(",")[0]))
                    g = f"{r}/generalization.txt"
                    if os.path.exists(g):
                        done += 1
                        for l in open(g):
                            if l.startswith("test_mean="):
                                ex.append(float(l.split("=")[1]))
                rng = f"{min(gens)}–{max(gens)}" if gens else "-"
                print(f"{camp} / {env} / {os.path.basename(conddir)}: {done}/{len(runs)} terminadas, gens {rng}")
                for g in sorted(cur):
                    print(f"  reservada g{g}: {summ(cur[g], d, u)}")
                print(f"  examen:        {summ(ex, d, u)}")


if __name__ == "__main__":
    main()
