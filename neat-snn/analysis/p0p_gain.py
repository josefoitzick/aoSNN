#!/usr/bin/env python3
"""Lectura del piloto de observación parcial (scripts_mullo_p0p.sh; regla en docs/metodologia-aos.md §10). Sólo biblioteca estándar.
  python3 analysis/p0p_gain.py [--root runs_cluster] [--min 8]
Por robot sin velocidades: examen de cada ganancia (en s o m, junto al tope del entorno), dispersión, curva reservada a g50/100/150,
razón contra la ganancia congelada pareada por semilla con IC 95 % por remuestreo, y el nivel de NEAT clásico con observación
completa a la misma ganancia (P0v2, mismas semillas, misma máquina) para ver cuánto cuesta ocultar las velocidades.
Regla: la ganancia -P es la congelada salvo que una vecina la supere con el IC de la razón entero sobre 1 (entonces la vecina;
si cae en el borde, se anota y no se itera)."""
import argparse, glob, os, random, re, subprocess

UNIT = {"idp_p": (187.0, "s", "de 50 s"), "hopper_p": (125.0, "m", "en 8 s"), "walker_p": (125.0, "m", "en 8 s"), "ant_p": (20.0, "m", "en 50 s")}
FULL = {"idp_p": "idp", "hopper_p": "hopper", "walker_p": "walker", "ant_p": "ant"}
ap = argparse.ArgumentParser(); ap.add_argument("--root", default="runs_cluster"); ap.add_argument("--min", type=int, default=8)
a = ap.parse_args(); random.seed(1)


def exam(d):
    try:
        for l in open(f"{d}/generalization.txt"):
            if l.startswith("test_mean="): return float(l.split("=")[1])
    except OSError: return None


def curve(d):
    out = {}
    try:
        for l in open(f"{d}/test.csv").read().split("\n")[1:]:
            p = l.split(",")
            if len(p) >= 3: out[int(p[0])] = float(p[2])
    except OSError: pass
    return out


def cell(pattern):
    res = {}
    for d in glob.glob(pattern):
        if os.path.exists(f"{d}/best_genome.txt"):
            v = exam(d)
            if v is not None: res[int(d.rsplit("/s", 1)[1])] = (v, curve(d))
    return res


def ratio_ci(xa, xb):
    n = len(xa); bs = []
    for _ in range(4000):
        i = [random.randrange(n) for _ in range(n)]
        sa = sum(xa[k] for k in i)
        if sa > 0: bs.append(sum(xb[k] for k in i) / sa)
    bs.sort(); return sum(xb) / sum(xa), bs[int(.025 * len(bs))], bs[int(.975 * len(bs))]


def frozen_gain(robot):
    fl = subprocess.run(["bash", "-c", f"source fenotipo_congelado.sh && fenotipo {robot}"], capture_output=True, text=True, check=True).stdout.split()
    return fl[fl.index("--env") + 1], int(fl[fl.index("--i-max") + 1])


for r in ["idp_p", "hopper_p", "walker_p", "ant_p"]:
    env, g0 = frozen_gain(r); div, u, cap = UNIT[r]
    gains = sorted(int(m.group(1)) for p in glob.glob(f"{a.root}/P0P_{r}_current_trace50_g*") if (m := re.search(r"_g(\d+)$", p)))
    if not gains: continue
    cells = {g: cell(f"{a.root}/P0P_{r}_current_trace50_g{g}/{env}/static/s*") for g in gains}
    print(f"\n==== {r} ({env}) · ganancia congelada {g0} · examen en {u} {cap}")
    print("  ganancia   n   examen   sd     cv    reservada g50 / g100 / g150     razón vs congelada [IC 95 %]   gana")
    ref = cells.get(g0, {}); verdict = g0
    for g in gains:
        c = cells[g]; n = len(c)
        if n == 0: print(f"  {g:6d}     0"); continue
        xs = [v / div for v, _ in c.values()]; m = sum(xs) / n; sd = (sum((x - m) ** 2 for x in xs) / max(1, n - 1)) ** .5
        cv = " ".join(f"{sum(cu.get(k, 0) for _, cu in c.values()) / n / div:5.1f}" for k in (50, 100, 150))
        line = f"  {g:6d}{'*' if g == g0 else ' '}  {n:2d}  {m:7.1f} {sd:5.1f}  {sd / m if m else 0:5.2f}    {cv}"
        s = sorted(set(ref) & set(c))
        if g != g0 and len(s) >= a.min:
            q, lo, hi = ratio_ci([ref[k][0] for k in s], [c[k][0] for k in s])
            wins = sum(c[k][0] > ref[k][0] for k in s)
            line += f"          ×{q:.2f} [{lo:.2f}, {hi:.2f}]        {wins}/{len(s)}"
            if lo > 1 and (verdict == g0 or q > 1): verdict = g
        elif g != g0: line += f"          (n pareado {len(s)} < {a.min})"
        print(line)
    full = cell(f"{a.root}/P0v2_{FULL[r]}_current_trace50_g{g0}/*/static/s*")
    s = sorted(set(full) & set(ref))
    if s:
        mf = sum(full[k][0] for k in s) / len(s) / div; mp = sum(ref[k][0] for k in s) / len(s) / div
        print(f"  observación completa a la misma ganancia (P0v2, semillas {s[0]}–{s[-1]}, n {len(s)}): {mf:.1f} {u} → sin velocidades {mp:.1f} {u} (×{mp / mf:.2f})")
    edge = verdict in (gains[0], gains[-1]) and verdict != g0
    print(f"  → ganancia -P: {verdict}" + ("  (cambia: una vecina supera a la congelada con IC entero > 1" + ("; queda en el borde, se anota y no se itera)" if edge else ")") if verdict != g0 else "  (se mantiene la congelada)"))
