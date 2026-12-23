#!/usr/bin/env python3
"""Lectura de una prueba del ciclo de investigación (docs/notes/autoresearch-aos.md) lanzada con scripts_ciclo.sh. Corre donde están los datos.

  python3 analysis/ciclo_lectura.py data/ciclo/<prueba>.txt [--curva]

El archivo de la prueba dice qué se compara, escrito antes de lanzar:
  # contra: nombre=SONDA_{robot}/{env}/uniforme      corridas ya hechas que entran como un brazo más (carpeta bajo runs_cluster/)
  # pares: ap_r0/uni_r0 uni_r0/control               razones de exámenes que se informan, pareadas por semilla, IC 95 % remuestreando semillas
Examen de 100 episodios nuevos en metros (Hopper, Walker2d) o segundos (péndulo). «op/gen» = hijos con operador por generación (18.6 si no se
pierde ninguno). En las ramas (# desde) se usa el examen del mejor campeón
posterior al cambio de mezcla. «reeval» = examen del campeón elegido con 30 episodios nuevos (# reeval en la prueba): medida secundaria, con menos suerte. --curva agrega la curva reservada con las semillas que ya llegaron a cada generación en todos los brazos: es para vigilar, no decide.
"""
import glob, os, re, sys
import numpy as np

ENV = {"idp": ("mjidp", 187.0, "s", "Doble péndulo"), "hopper": ("mjhopper_h0", 125.0, "m", "Hopper"), "walker": ("mjwalker_h0", 125.0, "m", "Walker2d")}
P = next(a for a in sys.argv[1:] if not a.startswith("--")); NOM = os.path.basename(P)[:-4]; L = open(P).read().splitlines(); rng = np.random.default_rng(1)
cab = lambda k: " ".join(re.sub(rf"^# *{k}: *", "", l) for l in L if re.match(rf"^# *{k}:", l)).split()  # noqa: E731
contra = dict(x.split("=", 1) for x in cab("contra")); pares = [x.split("/") for x in cab("pares")]; brazos = [l.split("|")[0].strip() for l in L if "|" in l and not l.startswith("#")]


def corrida(d):
    r = {}
    z = "_post" if os.path.exists(f"{d}/generalization_post.txt") else ""      # ramas: el mejor campeón posterior al cambio de mezcla
    if os.path.exists(f"{d}/best_genome.txt") and os.path.exists(f"{d}/generalization{z}.txt"):
        r["x"] = float(re.search(r"test_mean=(\S+)", open(f"{d}/generalization{z}.txt").read())[1])
        m = re.search(r"h=(\d+)\) c=\d+ \(on=(\d+)\)", open(f"{d}/best_genome{z}.txt").readline()); r["h"], r["c"] = int(m[1]), int(m[2])
        if os.path.exists(f"{d}/generalization_reeval.txt") and (m := re.search(r"test_mean=(\S+)", open(f"{d}/generalization_reeval.txt").read())): r["x2"] = float(m[1])
    try:
        r["curva"] = {int(t[0]): float(t[2]) for t in (l.split(",") for l in open(f"{d}/test.csv").read().splitlines()[1:]) if len(t) >= 3}
    except OSError:
        pass
    return r


def operadores(d):
    """Hijos con operador por generación y mezcla media en el último tercio."""
    n = 0.0; p = {}; F = [l.split(",") for l in open(f"{d}/ops.csv").read().splitlines()[1:]]; F = [f for f in F if len(f) >= 6]; g = int(F[-1][0])
    for f in F:
        n += float(f[4])
        if int(f[0]) >= g * 2 / 3: p.setdefault(f[2], []).append(float(f[3]))
    return n / max(1, g), {k: np.mean(v) for k, v in p.items()}


def razon(a, b, B=5000):
    s = sorted(set(a) & set(b))
    if len(s) < 4: return None
    x, y = np.array([a[k] for k in s]), np.array([b[k] for k in s]); i = rng.integers(0, len(s), (B, len(s))); q = np.percentile(x[i].mean(1) / y[i].mean(1), [2.5, 97.5])
    return x.mean() / y.mean(), q[0], q[1], len(s), int((x > y).sum())


for r in cab("robots"):
    e, div, u, nom = ENV[r]; C = {}
    for b in brazos + list(contra):
        ruta = f"runs_cluster/{contra[b].format(robot=r, env=e)}" if b in contra else f"runs_cluster/AR_{NOM}_{r}/{e}/{b}"
        C[b] = {int(d.rsplit("/s", 1)[1]): (corrida(d), d) for d in glob.glob(f"{ruta}/s*")}
    X = {b: {s: v["x"] / div for s, (v, _) in c.items() if "x" in v} for b, c in C.items()}
    X2 = {b: {s: v["x2"] / div for s, (v, _) in c.items() if "x2" in v} for b, c in C.items()}
    print(f"\n===== {nom} ({u})\n{'brazo':14s} {'n':>3s} {'media':>6s} {'mediana':>7s} {'desvío':>6s} {'reeval':>6s} {'ocultas':>7s} {'conex':>6s} {'op/gen':>6s}  mezcla del último tercio (lo que pasa de 12 %)")
    for b, c in C.items():
        x = np.array(list(X[b].values())); f = [v for v, _ in c.values() if "x" in v]; o = [operadores(d) for v, d in c.values() if "x" in v and os.path.exists(f"{d}/ops.csv")]
        if not len(x): print(f"{b:14s}   0"); continue
        m = {k: np.mean([q[1].get(k, 0) for q in o]) for k in o[0][1]} if o else {}
        print(f"{b:14s} {len(x):3d} {x.mean():6.1f} {np.median(x):7.1f} {x.std(ddof=1) if len(x) > 1 else 0:6.1f} {f'{np.mean(list(X2[b].values())):6.1f}' if X2[b] else '     —'} {np.median([v['h'] for v in f]):7.0f} {np.median([v['c'] for v in f]):6.0f} "
              f"{np.mean([q[0] for q in o]) if o else 0:6.1f}  " + ", ".join(f"{k} {100 * v:.0f}" for k, v in sorted(m.items(), key=lambda t: -t[1]) if v > 0.12))
    for a, b in pares:
        q = razon(X[a], X[b]); q2 = razon(X2[a], X2[b]) if X2[a] and X2[b] else None; print(f"  {a + ' / ' + b:28s} " + ("faltan corridas" if q is None else f"×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]  {q[4]}/{q[3]} semillas" + ("  <- IC no incluye 1" if q[1] > 1 or q[2] < 1 else "") + (f"   (reevaluado ×{q2[0]:.2f} [{q2[1]:.2f}, {q2[2]:.2f}])" if q2 else "")))
    if "--curva" in sys.argv:
        G = sorted({g for c in C.values() for v, _ in c.values() for g in v.get("curva", {})})
        for g in G:
            S = set.intersection(*[{s for s, (v, _) in c.items() if g in v.get("curva", {})} for c in C.values()])
            if len(S) >= 3: print(f"  curva g{g:<5d} n {len(S):2d}  " + "  ".join(f"{b} {np.mean([C[b][s][0]['curva'][g] for s in S]) / div:.1f}" for b in C))
