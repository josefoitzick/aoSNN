#!/usr/bin/env python3
"""Curva por generación de dos brazos pareados por semilla (sólo biblioteca estándar; corre en xi).
   python3 analysis/f0_curvas.py [--prefix F0_casos] [--a caso1] [--b caso2] [--robots idp,hopper,walker,ant]
Por robot: curva reservada (probe_gen_best de test.csv, 20 episodios nuevos al mejor de la generación) de cada brazo, razón b/a con
IC 95 % por remuestreo de semillas y semillas en que gana b; lo mismo para el examen final (test_mean de generalization.txt)."""
import argparse, glob, os, random
ap = argparse.ArgumentParser()
ap.add_argument("--prefix", default="F0_casos"); ap.add_argument("--a", default="caso1"); ap.add_argument("--b", default="caso2")
ap.add_argument("--robots", default="idp,hopper,walker,ant"); ap.add_argument("--root", default="runs_cluster"); ap.add_argument("--min-pairs", type=int, default=8)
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

def exam(d, name="generalization.txt"):
    try:
        for line in open(f"{d}/{name}"):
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
    gens = sorted(set().union(*[set(c) for c in ca + cb]))
    print(f"\n== {r}: {len(seeds)} pares ({a.b} / {a.a})\n   curva reservada (en cada generación, los pares en que los dos brazos ya la alcanzaron)")
    print(f"   {'gen':>5} {'pares':>5} {a.a:>9} {a.b:>9}  razón   IC 95 %          gana {a.b}")
    for g in gens:
        ok = [i for i in range(len(seeds)) if g in ca[i] and g in cb[i]]
        if len(ok) < a.min_pairs: continue
        ma, mb, q, lo, hi, w = stats([ca[i][g] for i in ok], [cb[i][g] for i in ok])
        print(f"   {g:>5} {len(ok):>5} {ma:>9.1f} {mb:>9.1f}  {q:5.2f}  [{lo:.2f}, {hi:.2f}]     {w}/{len(ok)}")
    gmax = max(gens)
    full = [i for i in range(len(seeds)) if gmax in ca[i] and gmax in cb[i]]
    if len(full) >= a.min_pairs:                             # crecimiento sobre los MISMOS pares, para ver la meseta
        marks = [g for g in (150, 300, 450, 600, 800, 1000, 1500) if g <= gmax and all(g in ca[i] and g in cb[i] for i in full)]
        for name, c in ((a.a, ca), (a.b, cb)):
            m = [sum(c[i][g] for i in full) / len(full) for g in marks]
            print(f"   {name} ({len(full)} pares completos): " + "  ".join(f"g{g} {v:.0f}" + (f" ({100 * (v / m[k - 1] - 1):+.0f} %)" if k else "") for k, (g, v) in enumerate(zip(marks, m))))
    def exam_at(d, c, tag):                                  # examen a g300 (copia guardada antes del alargue) o al final
        last = max(c) if c else 0
        if tag == "g300":
            return exam(d, "generalization_g300.txt") if os.path.exists(f"{d}/generalization_g300.txt") else (exam(d) if last == 300 else None)
        return exam(d) if last == gmax and gmax > 300 else None
    for tag in ("g300", "final"):
        ea = [exam_at(f"{base}{a.a}/{s}", ca[i], tag) for i, s in enumerate(seeds)]; eb = [exam_at(f"{base}{a.b}/{s}", cb[i], tag) for i, s in enumerate(seeds)]
        ok = [i for i in range(len(seeds)) if ea[i] is not None and eb[i] is not None]
        if len(ok) >= a.min_pairs:
            ma, mb, q, lo, hi, w = stats([ea[i] for i in ok], [eb[i] for i in ok])
            print(f"   examen {'a g300' if tag == 'g300' else f'a g{gmax}'}: {ma:.1f} -> {mb:.1f}  razón {q:.2f}  IC 95 % [{lo:.2f}, {hi:.2f}]  gana {a.b} en {w}/{len(ok)}")
