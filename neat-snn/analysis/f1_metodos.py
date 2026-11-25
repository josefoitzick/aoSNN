#!/usr/bin/env python3
"""Fase 1, paso 2: tabla de la prueba de métodos y regla de elección (docs/metodologia-aos.md §5).

  python3 analysis/f1_metodos.py [--root runs_cluster] [--prefix F1_metodos] [--out results/f1_metodos_mullo.csv] [--boot 5000] [--ref uniform|optuna]

Lee <root>/<prefix>_<robot>/<env>/<brazo>/s<semilla>/ (corridas con best_genome.txt), escribe el CSV (una fila por corrida) y entrega:
  1. examen medio por brazo y robot (unidades de la tarea) y su razón contra `uniform`;
  2. puntaje = media en los robots de (examen medio / examen medio de `uniform`), con IC 95 % por remuestreo de semillas
     (se remuestrean el brazo y `uniform` dentro de cada robot);
  3. regla del §5: pasa el AOS de mayor puntaje; el segundo también si queda a menos de 3 % o si los IC se cruzan;
  4. lo mismo con la curva reservada final y tamaño de la red del campeón (informativo).
Sólo biblioteca estándar; remuestreo con semilla fija.
"""
import glob, os, random, statistics as st, sys

UNIT = {"idp": (187.0, "s"), "hopper": (125.0, "m"), "walker": (125.0, "m"), "ant": (20.0, "m")}
ROBOTS = ["idp", "hopper", "walker", "ant"]
REFS = ("uniform", "default", "optuna", "ref_uniforme", "ref_defecto", "ref_pesos", "ref_estructura", "ref_optuna20")   # ref_*: búsqueda bruta F1B
ORDER = ["uniform", "optuna", "default", "pm", "ap", "mw_rank_lin", "frrmab_c5", "frrmab_c1", "aucmab", "faucmab", "dyts", "recpm"]


def arg(flag, default):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


REF = arg("--ref", "uniform") if "--ref" in sys.argv else "uniform"


def last_row(path):
    try:
        rows = [l for l in open(path).read().split("\n")[1:] if l.strip()]
        return rows[-1].split(",") if rows else None
    except OSError:
        return None


def collect(root, prefix):
    rows = []
    for robot in ROBOTS:
        for r in sorted(glob.glob(f"{root}/{prefix}_{robot}/*/*/s*")):
            if not os.path.exists(f"{r}/best_genome.txt") or not os.path.exists(f"{r}/generalization.txt"):
                continue
            exam = None
            for line in open(f"{r}/generalization.txt"):
                if line.startswith("test_mean="):
                    exam = float(line[10:])
            t, g = last_row(f"{r}/test.csv"), last_row(f"{r}/gen.csv")
            if exam is None or not t or not g:
                continue
            arm = r.split("/")[-2]
            rows.append((robot, arm, int(os.path.basename(r)[1:]), int(t[0]), exam, float(t[2]), float(g[2]), int(g[7]), int(g[8])))
    return rows


def main():
    root, prefix = arg("--root", "runs_cluster"), arg("--prefix", "F1_metodos")
    out, nboot = arg("--out", f"results/{prefix.lower()}_mullo.csv"), int(arg("--boot", "5000"))
    rows = collect(root, prefix)
    if not rows:
        sys.exit("sin corridas")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        f.write("robot,arm,seed,gens,exam,heldout,train,neurons,conns\n")
        for x in sorted(rows):
            f.write(",".join(str(v) for v in x) + "\n")
    robots = [r for r in ROBOTS if any(x[0] == r for x in rows)]
    arms = [a for a in ORDER if any(x[1] == a for x in rows)] + sorted({x[1] for x in rows} - set(ORDER))
    print(f"{len(rows)} corridas -> {out}; generaciones: {sorted({x[3] for x in rows})}")
    print("n por celda: " + ", ".join(f"{r} {sorted({sum(1 for x in rows if x[0] == r and x[1] == a) for a in arms})}" for r in robots))

    def table(col, title):
        data = {(r, a): [x[col] for x in rows if x[0] == r and x[1] == a] for r in robots for a in arms}
        if any(not data[(r, REF)] for r in robots):
            sys.exit(f"falta el brazo {REF} en algún robot")

        def score(d, a):
            return st.mean(st.mean(d[(r, a)]) / st.mean(d[(r, REF)]) for r in robots)

        rng = random.Random(20261114)
        boots = {a: [] for a in arms}
        for _ in range(nboot):
            d = {k: [rng.choice(v) for _ in v] for k, v in data.items()}
            for a in arms:
                boots[a].append(score(d, a))

        def ci(v):
            v = sorted(v)
            return v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]

        sc = {a: score(data, a) for a in arms}
        print(f"\n=== {title}")
        print(f"{'brazo':<12s} puntaje  IC 95 %         " + "   ".join(f"{r + ' (' + UNIT[r][1] + ', ×ref)':<22s}" for r in robots))
        for a in sorted(arms, key=lambda a: -sc[a]):
            lo, hi = ci(boots[a])
            cells = []
            for r in robots:
                m = st.mean(data[(r, a)])
                cells.append(f"{m / UNIT[r][0]:6.1f}  ×{m / st.mean(data[(r, REF)]):4.2f}  n{len(data[(r, a)]):<3d}    ")
            print(f"{a:<12s} {sc[a]:6.3f}  [{lo:5.3f}, {hi:5.3f}]  " + "   ".join(cells))
        return sc, boots, ci

    sc, boots, ci = table(4, "EXAMEN (100 episodios nuevos; medida de la regla)")
    aos = sorted((a for a in arms if a not in REFS), key=lambda a: -sc[a])
    if len(aos) >= 2:
        w, s = aos[0], aos[1]
        (lw, hw), (ls, hs) = ci(boots[w]), ci(boots[s])
        gap = sc[w] - sc[s]
        dlo, dhi = ci([x - y for x, y in zip(boots[w], boots[s])])
        both = gap < 0.03 or hs >= lw
        print(f"\n=== REGLA §5: mayor puntaje entre los AOS = {w} ({sc[w]:.3f}, IC [{lw:.3f}, {hw:.3f}]); segundo = {s} ({sc[s]:.3f}, IC [{ls:.3f}, {hs:.3f}])")
        print(f"brecha {gap:.3f}; diferencia por réplica IC 95 % [{dlo:+.3f}, {dhi:+.3f}] -> " + (f"PASAN LOS DOS ({w} y {s}): brecha < 3 % o IC que se cruzan" if both else f"pasa sólo {w}"))
        over = [a for a in aos if ci(boots[a])[0] > 1.0]
        print("AOS cuyo IC queda entero sobre la referencia (1.0): " + (", ".join(over) if over else "ninguno"))
        tied = [a for a in aos[2:] if ci(boots[a])[1] >= lw]
        print(f"otros AOS cuyo IC se cruza con el de {w}: " + (", ".join(tied) if tied else "ninguno"))
    table(5, "CURVA RESERVADA FINAL (20 episodios al mejor de la última generación; informativo)")
    print("\n=== tamaño del campeón (neuronas / conexiones, media)")
    for a in arms:
        print(f"{a:<12s} " + "   ".join(f"{r} {st.mean(x[7] for x in rows if x[0] == r and x[1] == a):5.1f} / {st.mean(x[8] for x in rows if x[0] == r and x[1] == a):6.1f}" for r in robots))


if __name__ == "__main__":
    main()
