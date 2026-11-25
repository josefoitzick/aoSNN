#!/usr/bin/env python3
"""Lectura del cierre de la fase 1 (scripts_f1_cierre.sh; regla en docs/metodologia-aos.md §17). Sólo biblioteca estándar.
  python3 analysis/caso3_lectura.py --camino 2          caso 3 (mezcla aleatoria): por robot y mezcla, AOS / fija pareado por semilla,
                                                         y el total de las 5 mezclas (pares mezcla-semilla); nivel contra los casos 1 y 2
  python3 analysis/caso3_lectura.py --camino 2 --conf   confirmación del AOS (semillas 711–720) contra caso 1 y caso 2, pareada
Medida: examen (100 episodios nuevos) en unidades del robot. IC 95 % por remuestreo de pares. Camino 1, confirmación: usar
analysis/f0_curvas.py --prefix F0_casos --a caso1 --b mw_ranklin_e2 (y --a caso2v2)."""
import argparse, glob, os, random

UNIT = {"idp": (187.0, "s de 50"), "hopper": (125.0, "m"), "walker": (125.0, "m")}
ENV = {"idp": "mjidp", "hopper": "mjhopper_h0", "walker": "mjwalker_h0"}
ap = argparse.ArgumentParser(); ap.add_argument("--camino", type=int, required=True); ap.add_argument("--conf", action="store_true")
ap.add_argument("--root", default="runs_cluster"); ap.add_argument("--min", type=int, default=6); ap.add_argument("--smoke", action="store_true")
a = ap.parse_args(); random.seed(1)
sm = "smoke" if a.smoke else ""
# casos 1 y 2 de cada camino (carpetas): camino 1 en xi (F0_casos), camino 2 en mullo (F1P20); caso 2 de Walker con pob 20 = 1/11
REF = {1: {r: (f"F0_casos{sm}_{r}/{ENV[r]}/caso1", f"F0_casos{sm}_{r}/{ENV[r]}/caso2v2") for r in ENV},
       2: {r: (f"F1P20{sm}_{r}/{ENV[r]}/ref_uniforme",
               f"F1P20{sm}_{r}/{ENV[r]}/" + ("ref_uniforme" if r == "walker" else "ref_optuna20")) for r in ENV}}
C3 = {1: "C3P150", 2: "C3P20"}[a.camino] + sm


def cell(path, seeds=None):
    res = {}
    for d in glob.glob(f"{a.root}/{path}/s*"):
        s = int(d.rsplit("/s", 1)[1])
        if seeds and s not in seeds: continue
        try:
            for l in open(f"{d}/generalization.txt"):
                if l.startswith("test_mean="): res[s] = float(l.split("=")[1])
        except OSError: pass
    return res


def ratio(pairs):  # pairs: lista de (den, num)
    if len(pairs) < a.min: return None
    n = len(pairs); bs = []
    for _ in range(4000):
        i = [random.randrange(n) for _ in range(n)]; sa = sum(pairs[k][0] for k in i)
        if sa > 0: bs.append(sum(pairs[k][1] for k in i) / sa)
    bs.sort(); return sum(p[1] for p in pairs) / sum(p[0] for p in pairs), bs[int(.025 * len(bs))], bs[int(.975 * len(bs))], n


def fmt(q): return "   (pocas semillas)        " if q is None else f"×{q[0]:5.2f} [{q[1]:4.2f}, {q[2]:5.2f}] n{q[3]:<3d}"
def mean(d): return sum(d.values()) / len(d) if d else float("nan")
def verdict(q): return "" if q is None else ("  AOS mejor" if q[1] > 1 else ("  AOS peor" if q[2] < 1 else "  sin diferencia"))


for r in ["idp", "hopper", "walker"]:
    div, u = UNIT[r]; c1, c2 = cell(REF[a.camino][r][0]), cell(REF[a.camino][r][1])
    print(f"\n{r}  (examen en {u}; caso 1 = {mean(c1)/div:.1f} n{len(c1)}, caso 2 = {mean(c2)/div:.1f} n{len(c2)})")
    if a.conf:
        if a.camino != 2: print("  camino 1: usar analysis/f0_curvas.py (ver arriba)"); continue
        aos = cell(f"F1P20{sm}_{r}/{ENV[r]}/mw_ranklin_e2", seeds=set(range(711, 721)))
        for name, ref in [("caso 1", c1), ("caso 2", c2)]:
            q = ratio([(ref[s], aos[s]) for s in sorted(set(ref) & set(aos))])
            print(f"  AOS {mean(aos)/div:5.1f} / {name}: {fmt(q)}{verdict(q)}")
        continue
    tot = []; all_aos = []
    for k in range(1, 6):
        f, s_ = cell(f"{C3}_{r}/{ENV[r]}/alea{k}__fija"), cell(f"{C3}_{r}/{ENV[r]}/alea{k}__aos")
        pr = [(f[s], s_[s]) for s in sorted(set(f) & set(s_))]; tot += pr; all_aos += [p[1] for p in pr]
        print(f"  alea{k}: fija {mean(f)/div:5.1f}  AOS {mean(s_)/div:5.1f}   AOS / fija {fmt(ratio(pr))}"
              f"   fija / caso 1 {mean(f)/mean(c1) if c1 and f else float('nan'):4.2f}")
    q = ratio(tot)
    print(f"  TOTAL 5 mezclas: AOS / fija {fmt(q)}{verdict(q)}")
    if all_aos and c1 and c2:
        m = sum(all_aos) / len(all_aos)
        print(f"  nivel del AOS desde mezcla aleatoria: {m/div:.1f} {u} = {m/mean(c1):.2f} del caso 1, {m/mean(c2):.2f} del caso 2")
