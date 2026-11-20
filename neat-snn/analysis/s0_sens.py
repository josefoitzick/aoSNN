#!/usr/bin/env python3
"""Lectura de la prueba de sensibilidad a la mezcla (scripts_xi_s0_sens.sh). Sólo biblioteca estándar; corre en xi.
  python3 analysis/s0_sens.py [--root runs_cluster] [--prefix S0_sens | S0P_sens] [--min 5]
Por robot y configuración: examen medio de cada mezcla fija (en s o m, con el máximo del entorno), razón contra la mezcla uniforme
(1/n) pareada por semilla con IC 95 % por remuestreo, y la razón entre la mejor y la peor mezcla. Regla (docs/metodologia-aos.md §9):
se elige la configuración donde la MEJOR mezcla supera a la uniforme con el IC entero sobre 1 en los dos robots y con la mayor razón
media; descalificada si su mejor mezcla queda más de 10 % bajo la mejor mezcla de la configuración base (no se acepta empeorar NEAT)."""
import argparse, glob, os, random
UNIT = {"mjidp": (187.0, "s", "de 50 s"), "mjhopper_h0": (125.0, "m", "en 8 s"), "mjwalker_h0": (125.0, "m", "en 8 s"), "mjant_h0": (20.0, "m", "en 50 s")}
UNIT.update({"mjidp_p": UNIT["mjidp"], "mjhopper_p_h0": UNIT["mjhopper_h0"], "mjwalker_p_h0": UNIT["mjwalker_h0"], "mjant_p_h0": UNIT["mjant_h0"]})
ap = argparse.ArgumentParser(); ap.add_argument("--root", default="runs_cluster"); ap.add_argument("--prefix", default="S0_sens"); ap.add_argument("--min", type=int, default=5)
a = ap.parse_args(); random.seed(1)

def exam(d):
    try:
        for l in open(f"{d}/generalization.txt"):
            if l.startswith("test_mean="): return float(l.split("=")[1])
    except OSError: return None

def ratio_ci(xa, xb):
    n = len(xa); bs = []
    for _ in range(3000):
        i = [random.randrange(n) for _ in range(n)]
        sa = sum(xa[k] for k in i)
        if sa > 0: bs.append(sum(xb[k] for k in i) / sa)
    bs.sort(); return sum(xb) / sum(xa), bs[int(.025 * len(bs))], bs[int(.975 * len(bs))]

summary = {}
for base in sorted(glob.glob(f"{a.root}/{a.prefix}_*/*/")):
    env = os.path.basename(base.rstrip("/")); div, u, cap = UNIT.get(env, (1.0, "", ""))
    cells = {}
    for d in glob.glob(f"{base}*__*/s*"):
        cfg, mix = os.path.basename(os.path.dirname(d)).split("__")
        v = exam(d) if os.path.exists(f"{d}/best_genome.txt") else None
        if v is not None: cells.setdefault(cfg, {}).setdefault(mix, {})[os.path.basename(d)] = v / div
    print(f"\n==== {env} (examen medio, {u} {cap}; razón contra uniforme, pareada por semilla)")
    for cfg in ["base", "fino", "sincruce", "fino_sincruce", "pob50", "cruce05", "pob150", "pob30", "pob20"]:
        if cfg not in cells or "uniforme" not in cells[cfg]: continue
        U = cells[cfg]["uniforme"]; line = []; best = None
        for mix in ["uniforme", "defecto", "pesos", "estructura"]:
            M = cells[cfg].get(mix, {}); s = sorted(set(U) & set(M))
            if len(s) < a.min: line.append(f"{mix} n{len(s)}"); continue
            m = sum(M[k] for k in s) / len(s)
            if mix == "uniforme": line.append(f"uniforme {m:.1f}"); continue
            q, lo, hi = ratio_ci([U[k] for k in s], [M[k] for k in s])
            line.append(f"{mix} {m:.1f} (×{q:.2f} [{lo:.2f}, {hi:.2f}])")
            if best is None or q > best[1]: best = (mix, q, lo, hi, m)
        means = [sum(v.values()) / len(v) for v in cells[cfg].values() if len(v) >= a.min]
        spread = max(means) / min(means) if means and min(means) > 0 else float("nan")
        n = min(len(v) for v in cells[cfg].values())
        print(f"  {cfg:14s} n≥{n:2d}  " + " · ".join(line) + f"   | mejor/peor ×{spread:.2f}")
        if best: summary.setdefault(cfg, {})[env] = best
print("\n==== regla: mejor mezcla / uniforme por configuración (IC entero > 1 en ambos robots = la mezcla importa)")
for cfg, d in summary.items():
    print(f"  {cfg:14s} " + "  ".join(f"{env}: {b[0]} ×{b[1]:.2f} [{b[2]:.2f}, {b[3]:.2f}] ({b[4]:.1f})" for env, b in d.items()))
