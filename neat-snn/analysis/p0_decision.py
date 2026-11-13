#!/usr/bin/env python3
"""Cierre de la fase 0: regla de decisión preregistrada (docs/metodologia-fenotipo.md §6) sobre los CSV de p0_export.py.

  python3 analysis/p0_decision.py results/p0_runs_xi.csv results/p0_runs_mullo.csv [--boot 2000] [--min-n 5]

Junta las máquinas (si una (celda, semilla) está en las dos vale la de xi: desviaciones D1/D3) y entrega:
  1. Decisión: por candidata (codificador, lector) su mejor ganancia por robot, puntaje = examen / mejor del robot, media de los
     robots con dato, IC 95 % por remuestreo de semillas (la mejor ganancia y el mejor del robot se reeligen en cada réplica),
     rango medio y aviso de borde de la escalera.
  2. Configuración ganadora: ganancia por robot, ganancias vecinas a menos de 3 % y costo del lector único (lo que pierde cada
     robot respecto de su mejor celda).
  3. Regla E1 (codificadores) en los tres robots baratos y rebanada de confirmación en Ant.
  4. Bloques por máquina (D1, D3): mejor examen de cada lector `current` por bloque de semillas, para ver si el orden cambia.
Sólo biblioteca estándar; remuestreo con semilla fija (reproducible).
"""
import csv, random, statistics as st, sys

UNIT = {"idp": (187.0, "s"), "hopper": (125.0, "m"), "walker": (125.0, "m"), "ant": (20.0, "m")}
ROBOTS = ["idp", "hopper", "walker", "ant"]
SIMPLE = {"current": 0, "poisson": 1, "population": 2, "count": 0, "trace20": 1, "trace50": 1, "membrane": 2, "latency": 2}


def arg(flag, default):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def load(paths):
    runs, dup = {}, 0
    for p in paths:
        for r in csv.DictReader(open(p)):
            k = (r["robot"], r["encoder"], r["decoder"], int(r["gain"]), int(r["seed"]))
            if k in runs:
                dup += 1
                if runs[k][0] == "xi":      # regla fijada de antemano: vale xi
                    continue
            runs[k] = (r["machine"], float(r["exam"]) / UNIT[r["robot"]][0])
    return runs, dup


def cells_of(runs, keep=lambda machine, seed: True):
    """(robot, enc, dec) -> {gain: [exámenes]}"""
    c = {}
    for (robot, enc, dec, gain, seed), (machine, exam) in runs.items():
        if keep(machine, seed):
            c.setdefault((robot, enc, dec), {}).setdefault(gain, []).append(exam)
    return c


def best_gain(by_gain, min_n):
    ok = {g: st.mean(v) for g, v in by_gain.items() if len(v) >= min_n}
    if not ok:
        return None
    g = max(ok, key=ok.get)
    return g, ok[g], len(by_gain[g])


def scores(cells, min_n):
    """candidata -> {robot: (puntaje, examen, gain, n)}; y mejor por robot"""
    best = {k: best_gain(v, min_n) for k, v in cells.items()}
    top = {}
    for (robot, enc, dec), b in best.items():
        if b and b[1] > top.get(robot, -1e300):
            top[robot] = b[1]
    out = {}
    for (robot, enc, dec), b in best.items():
        if b and top.get(robot, 0) > 0:
            out.setdefault((enc, dec), {})[robot] = (b[1] / top[robot], b[1], b[0], b[2])
    return out, top


def mean_score(sc):
    return st.mean(v[0] for v in sc.values()) if sc else float("nan")


def main():
    paths = [a for a in sys.argv[1:] if a.endswith(".csv")]
    if not paths:
        sys.exit(__doc__)
    nboot, min_n = int(arg("--boot", "2000")), int(arg("--min-n", "5"))
    runs, dup = load(paths)
    cells = cells_of(runs)
    sc, top = scores(cells, min_n)
    n_by = {}
    for (robot, *_), (machine, _e) in runs.items():
        n_by[(robot, machine)] = n_by.get((robot, machine), 0) + 1
    print("corridas: " + ", ".join(f"{r}/{m} {n}" for (r, m), n in sorted(n_by.items())) + f"; duplicadas entre máquinas: {dup} (vale xi)")

    # ---- IC por remuestreo (selección de ganancia y mejor del robot dentro de cada réplica)
    rng = random.Random(20261113)
    boots = {c: [] for c in sc}
    for _ in range(nboot):
        rc = {k: {g: [rng.choice(v) for _ in v] for g, v in by.items()} for k, by in cells.items()}
        bs, _t = scores(rc, min_n)
        for c in boots:
            if c in bs:
                boots[c].append(mean_score(bs[c]))

    def ci(v):
        v = sorted(v)
        return (v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]) if v else (float("nan"),) * 2

    gains_all = {r: sorted({k[3] for k in runs if k[0] == r}) for r in ROBOTS}
    ranks = {}
    for robot in ROBOTS:
        order = sorted((c for c in sc if robot in sc[c]), key=lambda c: -sc[c][robot][0])
        for i, c in enumerate(order):
            ranks.setdefault(c, []).append(i + 1)
    full = [c for c in sc if len(sc[c]) == len([r for r in ROBOTS if r in top])]
    order = sorted(sc, key=lambda c: (-len(sc[c]), -mean_score(sc[c])))
    print(f"\n=== 1. DECISIÓN (celdas con n >= {min_n}; IC 95 % con {nboot} réplicas)")
    print("codificador lector    media  IC 95 %        robots rango  detalle (* = mejor ganancia en un borde)")
    for c in order:
        lo, hi = ci(boots[c])
        det = []
        for robot in ROBOTS:
            if robot in sc[c]:
                s, e, g, n = sc[c][robot]
                edge = "*" if g in (gains_all[robot][0], gains_all[robot][-1]) else ""
                det.append(f"{robot} {s:.2f} (g{g}{edge}, {e:.1f} {UNIT[robot][1]}, n{n})")
            else:
                det.append(f"{robot} -")
        print(f"{c[0]:<11s} {c[1]:<8s} {mean_score(sc[c]):5.2f}  [{lo:4.2f}, {hi:4.2f}]  {len(sc[c]):>3d}  {st.mean(ranks[c]):5.1f}  " + " | ".join(det))

    if not full:
        print("\nninguna candidata tiene los 4 robots: no hay decisión todavía"); return
    full.sort(key=lambda c: -mean_score(sc[c]))
    win = full[0]
    print(f"\n=== 2. GANADORA: codificador {win[0]}, lector {win[1]} (puntaje {mean_score(sc[win]):.3f})")
    if len(full) > 1:
        second = full[1]
        gap = mean_score(sc[win]) - mean_score(sc[second])
        lo2, hi2 = ci(boots[second]); lo1, hi1 = ci(boots[win])
        tie = gap < 0.03 or hi2 >= lo1
        print(f"segunda con los 4 robots: {second[0]} {second[1]} ({mean_score(sc[second]):.3f}); brecha {gap:.3f}; "
              + ("EMPATE según la regla (< 3 % o IC que se cruzan): corrida de confirmación o el mecanismo más simple" if tie else "sin empate (brecha >= 3 % e IC separados)"))
        if len(boots[win]) == len(boots[second]):   # información adicional: diferencia pareada por réplica
            dlo, dhi = ci([a - b for a, b in zip(boots[win], boots[second])])
            print(f"diferencia pareada ganadora − segunda: IC 95 % [{dlo:+.3f}, {dhi:+.3f}]")
    print("robot     ganancia  examen     n   pierde vs mejor del robot   ganancias a menos de 3 % de la elegida")
    for robot in ROBOTS:
        if robot not in sc[win]:
            continue
        s, e, g, n = sc[win][robot]
        by = cells[(robot,) + win]
        near = [f"g{gg} {st.mean(v):.1f}" for gg, v in sorted(by.items()) if gg != g and len(v) >= min_n and st.mean(v) >= 0.97 * e]
        edge = "  BORDE: extender la escalera" if g in (gains_all[robot][0], gains_all[robot][-1]) else ""
        print(f"{robot:<9s} {g:>7d}  {e:6.1f} {UNIT[robot][1]}  {n:>3d}   {100 * (1 - s):5.1f} %{'':20s} {', '.join(near) or '-'}{edge}")

    print("\n=== 3. REGLA E1 (codificadores): mejor celda de cada codificador por robot, como fracción del líder")
    for enc in ("poisson", "population"):
        fr = {}
        for robot in ("idp", "hopper", "walker"):
            b = max((v[robot][1] for c, v in sc.items() if c[0] == enc and robot in v), default=None)
            if b is not None:
                fr[robot] = b / top[robot]
        if len(fr) == 3:
            dominated = all(f < 1 for f in fr.values()) and any(f < 0.5 for f in fr.values())
            print(f"{enc:<11s} " + ", ".join(f"{r} {f:.2f}" for r, f in fr.items()) + ("  -> dominado (E1 se cumple)" if dominated else "  -> NO dominado: la contingencia pide correrlo en Ant"))
        else:
            print(f"{enc:<11s} faltan robots baratos")
    conf = {}
    for (robot, enc, dec, gain, seed), (machine, exam) in runs.items():
        if robot == "ant" and dec == "count" and gain in (7, 10, 14):
            conf.setdefault((enc, gain), {}).setdefault("xi" if seed <= 10 else "mullo", []).append(exam)
    if any(e != "current" for e, _g in conf):
        print("rebanada de confirmación en Ant (lector count; media del examen en m, n):")
        for (enc, gain), blocks in sorted(conf.items()):
            print(f"  {enc:<11s} g{gain:<3d} " + "  ".join(f"semillas {'1–10' if b == 'xi' else '11–20'}: {st.mean(v):5.1f} (n{len(v)})" for b, v in sorted(blocks.items(), reverse=True)))

    print("\n=== 4. BLOQUES POR MÁQUINA (codificador current): mejor examen de cada lector por bloque de semillas")
    for robot, cut in (("ant", 10), ("walker", 15)):
        blocks = {"xi": lambda m, s, cut=cut: s <= cut, "mullo": lambda m, s, cut=cut: s > cut}
        res = {}
        for name, keep in blocks.items():
            bc = cells_of({k: v for k, v in runs.items() if k[0] == robot and k[1] == "current"}, keep)
            res[name] = {k[2]: best_gain(v, min(min_n, 3)) for k, v in bc.items()}
        decs = sorted(set(res["xi"]) | set(res["mullo"]))
        line = []
        for name in ("xi", "mullo"):
            ok = {d: b for d, b in res[name].items() if b}
            order_b = sorted(ok, key=lambda d: -ok[d][1])
            line.append(f"  {robot} semillas {'<=' if name == 'xi' else '>'} {cut} ({name}): " + ", ".join(f"{d} {ok[d][1]:.1f} (g{ok[d][0]}, n{ok[d][2]})" for d in order_b) if ok else f"  {robot} ({name}): sin datos")
        print("\n".join(line))
    print("\nSiguiente: congelar la configuración (docs/metodologia-fenotipo.md) y verificación de punto fijo de la calibración (25 %).")


if __name__ == "__main__":
    main()
