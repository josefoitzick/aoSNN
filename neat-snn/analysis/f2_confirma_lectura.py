#!/usr/bin/env python3
"""Fase 2, confirmacion de las ramas (docs/metodologia-aos.md seccion 27): examen final, pareado por semilla (721-740).
  python3 analysis/f2_confirma_lectura.py [--prefix F2C] [--s0 721 --s1 740] [--csv results/f2_confirma_xi.csv]
Solo biblioteca estandar (corre en xi). Brazos por robot: p25__<m> y p50__<m> (cambio de mezcla en g1875 / g3750; control = <punto>__igual)
e ini__<m> (la mezcla m fija desde el inicio; control = p50__igual = caso 2 entero). Razon de medias pareada con IC 95 % por remuestreo."""
import argparse, glob, os, random
ap = argparse.ArgumentParser(); ap.add_argument("--prefix", default="F2C"); ap.add_argument("--s0", type=int, default=721)
ap.add_argument("--s1", type=int, default=740); ap.add_argument("--csv", default=""); a = ap.parse_args()
ROB = [("idp", "mjidp", 187.0, "s"), ("hopper", "mjhopper_h0", 125.0, "m"), ("walker", "mjwalker_h0", 125.0, "m")]
SEEDS = range(a.s0, a.s1 + 1); rnd = random.Random(0); rows = []


def exam(d):
    try:
        for l in open(d + "/generalization.txt"):
            if l.startswith("test_mean="): return float(l.split("=")[1])
    except OSError: pass
    return None


def ratio(A, B):
    k = [s for s in SEEDS if A.get(s) is not None and B.get(s) is not None]
    if len(k) < 3: return None
    x = [A[s] for s in k]; y = [B[s] for s in k]; n = len(k); bs = []
    for _ in range(4000):
        i = [rnd.randrange(n) for _ in range(n)]; bs.append(sum(x[j] for j in i) / sum(y[j] for j in i))
    bs.sort(); return sum(x) / sum(y), bs[100], bs[3899], n, sum(1 for p, q in zip(x, y) if p > q)


for r, e, u, un in ROB:
    base = f"runs_cluster/{a.prefix}_{r}/{e}"
    arms = sorted(os.path.basename(d) for d in glob.glob(base + "/*__*"))
    if not arms: continue
    D = {m: {s: exam(f"{base}/{m}/s{s}") for s in SEEDS} for m in arms}
    print(f"\n== {r}")
    for pt, ctl in (("p25", "p25__igual"), ("p50", "p50__igual"), ("ini", "p50__igual")):
        if ctl not in D: continue
        c = [v for v in D[ctl].values() if v is not None]
        print(f"  {pt}: control {ctl} = {sum(c)/max(len(c),1)/u:.1f} {un} (n {len(c)})")
        for m in arms:
            if not m.startswith(pt + "__") or m == ctl: continue
            v = [x for x in D[m].values() if x is not None]; q = ratio(D[m], D[ctl])
            if not v: continue
            t = "—" if q is None else f"×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]  pares {q[3]}, gana {q[4]}" + ("   << IC sobre 1" if q[1] > 1 else "   (IC bajo 1)" if q[2] < 1 else "")
            print(f"    {m:24} {sum(v)/len(v)/u:6.1f} {un}  {t}")
            if q: rows.append(f"{r},{m},{ctl},{sum(v)/len(v)/u:.3f},{sum(c)/len(c)/u:.3f},{q[0]:.4f},{q[1]:.4f},{q[2]:.4f},{q[3]},{q[4]}")
if a.csv:
    open(a.csv, "w").write("robot,brazo,control,media,media_control,razon,ic_lo,ic_hi,pares,gana\n" + "\n".join(rows) + "\n"); print("\nescrito", a.csv)
