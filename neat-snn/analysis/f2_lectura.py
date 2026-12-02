#!/usr/bin/env python3
"""Lectura de la fase 2 (AOS con estado, scripts_f2.sh; regla en docs/metodologia-aos.md §18). Sólo biblioteca estándar.
  python3 analysis/f2_lectura.py [--prefix F2P20] [--min 6]
  camino 1: python3 analysis/f2_lectura.py --prefix F2P150 --ref F1B --c2 ref_uniforme   (el caso 2 del camino 1 no está en mullo)
Por robot y brazo (examen de 100 episodios nuevos, pareado por semilla con las corridas de F1P20 en la misma máquina):
  AOS con estado / caso 1 (ref_uniforme), / caso 2 (ref_optuna20; en Walker = 1/11), / AOS sin estado (mw_ranklin_e2),
con IC 95 % por remuestreo, el peor robot de cada brazo contra el caso 2 y la mezcla media por grupo en el último tercio."""
import argparse, glob, os, random

ENV = {"idp": ("mjidp", 187.0, "s"), "hopper": ("mjhopper_h0", 125.0, "m"), "walker": ("mjwalker_h0", 125.0, "m")}
GROUP = {0: "par", 1: "par", 2: "crec", 3: "crec", 4: "par", 5: "par", 6: "par", 7: "par", 8: "par", 9: "poda", 10: "poda"}
ap = argparse.ArgumentParser(); ap.add_argument("--prefix", default="F2P20"); ap.add_argument("--ref", default="F1P20")
ap.add_argument("--min", type=int, default=6); ap.add_argument("--c2", default="ref_optuna20"); ap.add_argument("--root", default="runs_cluster")
a = ap.parse_args(); random.seed(1)


def cell(path):
    res = {}
    for d in glob.glob(f"{a.root}/{path}/s*"):
        try:
            for l in open(f"{d}/generalization.txt"):
                if l.startswith("test_mean="): res[int(d.rsplit("/s", 1)[1])] = float(l.split("=")[1])
        except OSError: pass
    return res


def ratio(den, num):
    s = sorted(set(den) & set(num))
    if len(s) < a.min: return None
    xa = [den[k] for k in s]; xb = [num[k] for k in s]; n = len(s); bs = []
    for _ in range(4000):
        i = [random.randrange(n) for _ in range(n)]; sa = sum(xa[k] for k in i)
        if sa > 0: bs.append(sum(xb[k] for k in i) / sa)
    bs.sort(); return sum(xb) / sum(xa), bs[int(.025 * len(bs))], bs[int(.975 * len(bs))], n


def fmt(q): return "      —             " if q is None else f"×{q[0]:4.2f} [{q[1]:4.2f}, {q[2]:4.2f}]"


def mix(path):
    tot = {"par": 0.0, "crec": 0.0, "poda": 0.0}; k = 0
    for f in glob.glob(f"{a.root}/{path}/s*/ops.csv"):
        rows = [l.split(",") for l in open(f).read().split("\n")[1:] if l]
        if not rows: continue
        gmax = int(rows[-1][0])
        for r in rows:
            if int(r[0]) >= gmax * 2 / 3: tot[GROUP.get(int(r[1]), "par")] += float(r[3])
        k += sum(1 for r in rows if int(r[0]) >= gmax * 2 / 3) / 11
    return {g: 100 * v / k for g, v in tot.items()} if k else None


arms = sorted({os.path.basename(p) for p in glob.glob(f"{a.root}/{a.prefix}_*/*/*")})
worst = {}
for r, (env, div, u) in ENV.items():
    c1 = cell(f"{a.ref}_{r}/{env}/ref_uniforme"); c2 = cell(f"{a.ref}_{r}/{env}/" + ("ref_uniforme" if r == "walker" else a.c2))
    mw = cell(f"{a.ref}_{r}/{env}/mw_ranklin_e2")
    print(f"\n{r}  (examen en {u}; caso 1 {sum(c1.values())/max(1,len(c1))/div:.1f}, caso 2 {sum(c2.values())/max(1,len(c2))/div:.1f}, "
          f"AOS sin estado {sum(mw.values())/max(1,len(mw))/div:.1f})")
    print(f"  {'brazo':12s} {'n':>3s} {'examen':>7s}   {'/ caso 1':20s} {'/ caso 2':20s} {'/ sin estado':20s} mezcla final % (par/crec/poda)")
    for arm in arms + ["mw_ranklin_e2"]:
        x = mw if arm == "mw_ranklin_e2" else cell(f"{a.prefix}_{r}/{env}/{arm}")
        if not x: continue
        q2 = ratio(c2, x)
        if q2: worst.setdefault(arm, []).append((q2[0], r))
        m = mix(f"{a.ref if arm == 'mw_ranklin_e2' else a.prefix}_{r}/{env}/{arm}")
        ms = "" if not m else f"{m['par']:.0f} / {m['crec']:.0f} / {m['poda']:.0f}"
        print(f"  {arm:12s} {len(x):3d} {sum(x.values())/len(x)/div:7.1f}   {fmt(ratio(c1, x)):20s} {fmt(q2):20s} "
              f"{'' if arm == 'mw_ranklin_e2' else fmt(ratio(mw, x)):20s} {ms}")
print("\nPEOR ROBOT (AOS / caso 2), sólo brazos con los 3 robots:")
for arm, v in sorted(worst.items(), key=lambda kv: -min(kv[1])[0]):
    if len(v) == 3: print(f"  {arm:12s} {min(v)[0]:.2f} ({min(v)[1]})   " + "  ".join(f"{rr} {q:.2f}" for q, rr in v))
