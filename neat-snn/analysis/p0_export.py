#!/usr/bin/env python3
"""Exporta la grilla P0 de ESTA máquina a un CSV chico (una fila por corrida terminada) para juntar xi y mullo.

  python3 analysis/p0_export.py <maquina> [--root runs_cluster] [--out results/p0_runs_<maquina>.csv] [--prefix P0]
  --prefix P0v2 exporta la repetición con calibración v2 (carpetas P0v2_*; salida por defecto results/p0v2_runs_<maquina>.csv)
Columnas: machine,robot,encoder,decoder,gain,seed,exam,heldout,train,neurons,conns
  exam    = test_mean de generalization.txt (100 episodios nuevos al final; fitness crudo, medida primaria)
  heldout = probe_gen_best de la última fila de test.csv;  train = best_fit de la última generación (gen.csv)
Sólo biblioteca estándar.
"""
import glob, os, re, sys


def arg(flag, default):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def last_row(path):
    try:
        rows = [l for l in open(path).read().split("\n")[1:] if l.strip()]
        return rows[-1].split(",") if rows else None
    except OSError:
        return None


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    machine = sys.argv[1]
    root = arg("--root", "runs_cluster")
    prefix = arg("--prefix", "P0")
    out = arg("--out", f"results/{prefix.lower()}_runs_{machine}.csv")
    pat = re.compile(r"^" + re.escape(prefix) + r"_(idp|hopper|walker|ant)_(current|poisson|population)_(count|trace20|trace50|membrane|latency)_g(\d+)$")
    rows = []
    for d in sorted(glob.glob(f"{root}/{prefix}_*")):
        m = pat.match(os.path.basename(d))
        if not m:
            continue
        for r in glob.glob(f"{d}/*/static/s*"):
            g = f"{r}/generalization.txt"
            if not os.path.exists(f"{r}/best_genome.txt") or not os.path.exists(g):
                continue
            exam = None
            for line in open(g):
                if line.startswith("test_mean="):
                    exam = float(line[10:])
            if exam is None:
                continue
            t, gen = last_row(f"{r}/test.csv"), last_row(f"{r}/gen.csv")
            held = t[2] if t and len(t) >= 3 else ""
            train, neur, conn = (gen[2], gen[7], gen[8]) if gen and len(gen) >= 9 else ("", "", "")
            rows.append((machine, m.group(1), m.group(2), m.group(3), int(m.group(4)), int(os.path.basename(r)[1:]), exam, held, train, neur, conn))
    rows.sort(key=lambda x: x[1:6])
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        f.write("machine,robot,encoder,decoder,gain,seed,exam,heldout,train,neurons,conns\n")
        for x in rows:
            f.write(",".join(str(v) for v in x) + "\n")
    by = {}
    for x in rows:
        by[x[1]] = by.get(x[1], 0) + 1
    print(f"{out}: {len(rows)} corridas (" + ", ".join(f"{k} {v}" for k, v in sorted(by.items())) + ")")


if __name__ == "__main__":
    main()
