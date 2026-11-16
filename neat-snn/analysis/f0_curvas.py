#!/usr/bin/env python3
"""Curva por generación de dos brazos pareados por semilla (sólo biblioteca estándar; corre en xi).
   python3 analysis/f0_curvas.py [--prefix F0_casos] [--a caso1] [--b caso2] [--robots idp,hopper,walker,ant]
Por robot: curva reservada (probe_gen_best de test.csv, 20 episodios nuevos al mejor de la generación) de cada brazo, razón b/a con
IC 95 % por remuestreo de semillas y semillas en que gana b; lo mismo para el examen final (test_mean de generalization.txt)."""
import argparse, glob, os, random
ap = argparse.ArgumentParser()
ap.add_argument("--prefix", default="F0_casos"); ap.add_argument("--a", default="caso1"); ap.add_argument("--b", default="caso2")
ap.add_argument("--robots", default="idp,hopper,walker,ant"); ap.add_argument("--root", default="runs_cluster")
a = ap.parse_args()
random.seed(1)

def curve(d):
    out = {}
    try:
        for line in open(f"{d}/test.csv").read().split("\n")[1:]:
            p = line.split(",")
            if len(p) >= 3: out[int(p[0])] = float(p[2])
    except OSError: pass
    return out

def exam(d):
    try:
        for line in open(f"{d}/generalization.txt"):
            if line.startswith("test_mean="): return float(line.split("=")[1])
    except OSError: pass
    return None

def stats(xa, xb):          # listas pareadas -> media a, media b, razón, IC de la razón de medias, semillas en que gana b
    n = len(xa); ma = sum(xa) / n; mb = sum(xb) / n
    bs = []
    for _ in range(4000):
        idx = [random.randrange(n) for _ in range(n)]
        sa = sum(xa[i] for i in idx); sb = sum(xb[i] for i in idx)
        if sa > 0: bs.append(sb / sa)
    bs.sort()
    return ma, mb, mb / ma, bs[int(0.025 * len(bs))], bs[int(0.975 * len(bs))], sum(y > x for x, y in zip(xa, xb))

for r in a.robots.split(","):
    base = glob.glob(f"{a.root}/{a.prefix}_{r}/*/")
    if not base: continue
    base = base[0]
    seeds = sorted(s for s in os.listdir(f"{base}{a.a}") if os.path.exists(f"{base}{a.a}/{s}/best_genome.txt")
                   and os.path.exists(f"{base}{a.b}/{s}/best_genome.txt")) if os.path.isdir(f"{base}{a.a}") and os.path.isdir(f"{base}{a.b}") else []
    if len(seeds) < 5: print(f"\n== {r}: {len(seeds)} pares completos, se omite"); continue
    ca = [curve(f"{base}{a.a}/{s}") for s in seeds]; cb = [curve(f"{base}{a.b}/{s}") for s in seeds]
    gens = sorted(set.intersection(*[set(c) for c in ca + cb]))
    print(f"\n== {r}: {len(seeds)} pares ({a.b} / {a.a})\n   curva reservada")
    print(f"   {'gen':>5} {a.a:>9} {a.b:>9}  razón   IC 95 %          gana {a.b}")
    for g in gens:
        ma, mb, q, lo, hi, w = stats([c[g] for c in ca], [c[g] for c in cb])
        print(f"   {g:>5} {ma:>9.1f} {mb:>9.1f}  {q:5.2f}  [{lo:.2f}, {hi:.2f}]     {w}/{len(seeds)}")
    if len(gens) >= 2:
        g0, g1 = gens[len(gens) // 2 - 1], gens[-1]
        for name, c in ((a.a, ca), (a.b, cb)):
            m0 = sum(x[g0] for x in c) / len(c); m1 = sum(x[g1] for x in c) / len(c)
            print(f"   {name}: de g{g0} a g{g1} sube {100 * (m1 / m0 - 1):+.0f} %")
    ea = [exam(f"{base}{a.a}/{s}") for s in seeds]; eb = [exam(f"{base}{a.b}/{s}") for s in seeds]
    ok = [i for i in range(len(seeds)) if ea[i] is not None and eb[i] is not None]
    if ok:
        ma, mb, q, lo, hi, w = stats([ea[i] for i in ok], [eb[i] for i in ok])
        print(f"   examen final: {ma:.1f} -> {mb:.1f}  razón {q:.2f}  IC 95 % [{lo:.2f}, {hi:.2f}]  gana {a.b} en {w}/{len(ok)}")
