#!/usr/bin/env python3
"""Lectura de la exploración «partida mala» (scripts_mullo_f1r.sh; regla en docs/metodologia-aos.md §13). Sólo biblioteca estándar.
  python3 analysis/f1r_partida.py [--root runs_cluster] [--min 6]
Por robot y mezcla mala: examen (100 episodios nuevos) de la mezcla fija y de cada AOS que parte de ella, pareado por semilla:
  recuperación = AOS / mezcla fija      nivel = brazo / ref_uniforme de F1B (misma máquina y semillas)
con IC 95 % por remuestreo. Regla: el AOS se recupera si la recuperación tiene el IC entero sobre 1 y el nivel no queda entero bajo 1;
sólo cuentan las celdas donde la mezcla fija es mala a g1000 (fija / ref_uniforme con IC entero bajo 1)."""
import argparse, glob, os, random

UNIT = {"idp": (187.0, "s de 50"), "hopper": (125.0, "m"), "walker": (125.0, "m")}
ap = argparse.ArgumentParser(); ap.add_argument("--root", default="runs_cluster"); ap.add_argument("--min", type=int, default=6)
a = ap.parse_args(); random.seed(1)


def cell(pattern):
    res = {}
    for d in glob.glob(pattern):
        if not os.path.exists(f"{d}/best_genome.txt"): continue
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


def fmt(q): return "      (pocas semillas)      " if q is None else f"×{q[0]:5.2f} [{q[1]:4.2f}, {q[2]:5.2f}] n{q[3]:<2d}"


for r in ["idp", "hopper", "walker"]:
    div, u = UNIT[r]
    ref = cell(f"{a.root}/F1B_{r}/*/ref_uniforme/s*")
    arms = sorted({os.path.basename(p) for p in glob.glob(f"{a.root}/F1R_{r}/*/*")})
    for m in sorted({x.split("__")[0] for x in arms}):
        fija = cell(f"{a.root}/F1R_{r}/*/{m}__fija/s*")
        qf = ratio(ref, fija)
        mala = qf is not None and qf[2] < 1
        print(f"\n==== {r} · {m} · 1/11 (F1B) {sum(ref.values()) / max(1, len(ref)) / div:.1f} {u} · mezcla fija "
              f"{sum(fija.values()) / max(1, len(fija)) / div:.1f} · fija / 1/11 {fmt(qf)} -> {'MALA a g1000: la celda cuenta' if mala else 'no es mala a g1000: control'}")
        print("  brazo              examen   recuperación (AOS / fija)      nivel (AOS / 1/11)            veredicto")
        for x in arms:
            if not x.startswith(m + "__") or x.endswith("__fija"): continue
            c = cell(f"{a.root}/F1R_{r}/*/{x}/s*")
            if not c: continue
            rec = ratio(fija, c); niv = ratio(ref, c)
            v = "" if rec is None or niv is None else ("SE RECUPERA" if rec[1] > 1 and niv[2] >= 1 else "mejora, bajo 1/11" if rec[1] > 1 else "empeora" if rec[2] < 1 else "sin efecto")
            print(f"  {x.split('__')[1]:16s} {sum(c.values()) / len(c) / div:7.1f}   {fmt(rec)}   {fmt(niv)}   {v}")
