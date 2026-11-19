#!/usr/bin/env python3
"""Verificación de punto fijo de la calibración (docs/metodologia-fenotipo.md §4.4), paso 2.

  python3 analysis/p0_fixedpoint.py --pick mjidp:40,mjhopper_h0:28,mjwalker_h0:57,mjant_h0:14 [--top 10] [--thr 0.25] [--write]
  observación parcial: --dir data/obsnorm/fp_p --ref _v2 --out _v3   (compara con <env>_v2.txt y, con --write, deja <env>_v3.txt)

--pick env:ganancia elige la celda de cada entorno (obligatorio si hay volcados de varias ganancias del mismo entorno).

Lee los volcados de scripts_p0_fixedpoint.sh (data/obsnorm/fp/<env>_<enc>_<lector>_g<g>__<maquina>_s<semilla>_e<examen>.txt),
por entorno toma los `top` campeones de mayor examen (si una semilla está en dos máquinas vale xi), suma sus "n suma suma2"
y compara la sd de cada variable con la calibración vigente data/obsnorm/<env>.txt. Regla: si alguna sd cambia más de 25 %,
se recalibra una vez (los 4 robots) y se repite sólo la configuración elegida. Con --write deja la candidata en
data/obsnorm/<env>_v2.txt (no pisa la vigente). Sólo biblioteca estándar.
"""
import glob, math, os, re, sys


def arg(flag, default):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def read(path):
    return [tuple(float(x) for x in line.split()) for line in open(path) if line.strip()]


def stats(rows):
    out = []
    for n, s, q in rows:
        m = s / n
        out.append((m, math.sqrt(max(0.0, q / n - m * m))))
    return out


def main():
    top, thr = int(arg("--top", "10")), float(arg("--thr", "0.25"))
    fpdir, ref, out = arg("--dir", "data/obsnorm/fp"), arg("--ref", ""), arg("--out", "_v2")   # por defecto: lo de la fase 0
    pat = re.compile(r"^(?P<env>mj[a-z_0-9]+?)_(current|poisson|population)_(count|trace20|trace50|membrane|latency)_g(?P<gain>\d+)__(?P<mach>[a-z0-9]+)_s(?P<seed>\d+)_e(?P<exam>-?[0-9.]+)\.txt$")
    pick = dict((kv.split(":")[0], int(kv.split(":")[1])) for kv in arg("--pick", "").split(",") if ":" in kv)
    by_env, gains = {}, {}
    for f in glob.glob(f"{fpdir}/*.txt"):
        m = pat.match(os.path.basename(f))
        if not m:
            continue
        gains.setdefault(m["env"], set()).add(int(m["gain"]))
        if m["env"] in pick and int(m["gain"]) != pick[m["env"]]:
            continue
        by_env.setdefault(m["env"], {}).setdefault(int(m["seed"]), []).append((m["mach"] != "xi", float(m["exam"]), f))
    amb = [e for e, g in gains.items() if len(g) > 1 and e not in pick]
    if amb:
        sys.exit("hay volcados de varias ganancias; elegir con --pick: " + ", ".join(f"{e} {sorted(gains[e])}" for e in amb))
    if not by_env:
        sys.exit(f"sin volcados en {fpdir}/")
    verdict = {}
    for env, seeds in sorted(by_env.items()):
        champs = sorted((sorted(v)[0] for v in seeds.values()), key=lambda x: -x[1])[:top]    # por semilla, primero xi
        tot = None
        for _notxi, _exam, f in champs:
            rows = read(f)
            tot = rows if tot is None else [(a[0] + b[0], a[1] + b[1], a[2] + b[2]) for a, b in zip(tot, rows)]
        cur = stats(read(f"data/obsnorm/{env}{ref}.txt")); new = stats(tot)
        print(f"\n=== {env}: {len(champs)} campeones de {len(seeds)} semillas (examen {champs[-1][1]:.0f}–{champs[0][1]:.0f}); máquinas: "
              + ", ".join(sorted({os.path.basename(c[2]).split('__')[1].split('_')[0] for c in champs})))
        print(f"  var   media ref    sd ref  media nueva  sd nueva   cambio sd   corrimiento de la media (en sd ref)   [ref = {env}{ref}.txt]")
        worst = 0.0
        for i, ((m0, s0), (m1, s1)) in enumerate(zip(cur, new)):
            if s0 < 1e-9 and s1 < 1e-9:
                print(f"  v{i:<3d} {m0:9.4f} {s0:9.4f}  {m1:9.4f} {s1:9.4f}   constante"); continue
            ch = (s1 - s0) / s0 if s0 > 1e-9 else float("inf")
            worst = max(worst, abs(ch))
            print(f"  v{i:<3d} {m0:9.4f} {s0:9.4f}  {m1:9.4f} {s1:9.4f}   {100 * ch:+7.1f} %{'  <<' if abs(ch) > thr else '    '}   {(m1 - m0) / s0 if s0 > 1e-9 else 0:+.2f}")
        verdict[env] = worst
        print(f"  mayor cambio de sd: {100 * worst:.1f} %  ->  " + ("SUPERA el umbral" if worst > thr else "dentro del umbral"))
        if "--write" in sys.argv:
            with open(f"data/obsnorm/{env}{out}.txt", "w") as f:
                for n, s, q in tot:
                    f.write(f"{int(n)} {s:.17g} {q:.17g}\n")
    bad = [e for e, w in verdict.items() if w > thr]
    print("\nVEREDICTO: " + (f"recalibrar una vez (superan {100 * thr:.0f} %: {', '.join(bad)}) y repetir sólo la configuración elegida en los 4 robots"
                             if bad else f"punto fijo alcanzado: ninguna sd cambia más de {100 * thr:.0f} %; la calibración de referencia queda"))


if __name__ == "__main__":
    main()
