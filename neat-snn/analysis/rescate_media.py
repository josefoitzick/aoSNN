#!/usr/bin/env python3
"""Rescate a mitad de la carrera (docs/metodologia-aos.md, sección 47): poblaciones que el filtro de las cien mezclas dejó en la generación 3750, las 25 peores mezclas, semillas 803 y 804, y siete cosas que se pueden hacer desde ahí.

  python3 analysis/rescate_media.py prueba <robot>      escribe data/ciclo/RESCATE_<robot>.txt (lo corre scripts_ciclo.sh)
  python3 analysis/rescate_media.py exportar <robot>    en el cluster: results/rescate_media_<robot>.csv
  python3 analysis/rescate_media.py leer [robot]        lectura con la regla de la sección 47; sólo si el robot está completo (--parcial cuenta corridas, sin exámenes)
  python3 analysis/rescate_media.py inventado           la misma lectura con datos inventados
"""
import csv, glob, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV = {"idp": ("mjidp", 187.0, "s", "Doble péndulo", 20, 36), "hopper": ("mjhopper_h0", 125.0, "m", "Hopper", 28, 132), "walker": ("mjwalker_h0", 125.0, "m", "Walker2d", 46, 408)}
AP = "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3 --probs @{m}"; EST = "--selector forma --forma-modo mantiene --op-mask --probs @"
REP = "--selector static --probs 0.070000,0.070000,0.250000,0.005000,0.070000,0.070000,0.070000,0.070000,0.070000,0.005000,0.250000 --op-mask"
SEM = (803, 804); FIJAS = ["uniforme", "optuna", "reparar"]


def brazos(r):
    b = {"seguir": "--selector static --probs @{m}", "uniforme": "--selector static --probs @uniforme", "optuna": "--selector static --probs @optuna", "reparar": REP, "ap": AP, "estado": EST + "{m}", "optuna_estado": EST + "optuna"}
    if r == "walker": del b["optuna"], b["optuna_estado"]; b["uniforme_estado"] = EST + "uniforme"
    return b


def prueba(r, ver="mantiene"):
    M = open(f"data/rates/azar100_{r}_peores25.txt").read().split(); f = f"data/ciclo/{'aprende/' * (ver == 'aprende')}RESCATE_{r}.txt"; assert len(M) == 25
    A = brazos(r) if ver != "aprende" else {b.replace("estado", "aprende"): c.replace(" --forma-modo mantiene", "") for b, c in brazos(r).items() if "estado" in b}      # la primera versión decide en cada sonda: te 75
    with open(f, "w") as o:
        o.write(f"# Rescate a mitad de la carrera (metodología, sección 47): las 25 peores mezclas del filtro, desde la población que dejaron en la generación 3750. Escrito por analysis/rescate_media.py.\n# robots: {r}\n# semillas: {SEM[0]}-{SEM[1]}\n# gens: 7500\n# te: {75 if ver == 'aprende' else 375}\n# binario: build/neat_snn_R6\n# desde: runs_cluster/AZ100_{{robot}}/{{env}}/{{de}}/s{{s}}@3750\n")
        for m in M:
            for b, c in A.items(): o.write(f"{m}__{b} | {{de={m}}} {c.replace('{m}', m)}\n")
    print(f, 25 * len(A), "brazos,", 50 * len(A), "corridas")


def gen(d, g):
    try: return next(l.split(",") for l in open(d + "/gen.csv") if l.startswith(f"{g},"))
    except (OSError, StopIteration): return None


def examen(d, post):
    """Examen de 100 episodios: del mejor campeón posterior al cambio (lo escribe --adopt) o, en las corridas que parten de cero, el de siempre."""
    f = f"{d}/generalization{'_post' if post else ''}.txt"
    return float(next(l.split("=")[1] for l in open(f) if l.startswith("test_mean="))) if os.path.exists(f) and os.path.exists(f"{d}/best_genome.txt") else None


def exportar(r):
    e, dv, u, nom, n0, c0 = ENV[r]; F = []
    for d in sorted(glob.glob(f"runs_cluster/AR_RESCATE_{r}_{r}/{e}/*/s*")):
        x = examen(d, True); a, z = gen(d, 3750), gen(d, 7500) or gen(d, 7499)
        if x is None or a is None or z is None: continue
        m, b = d.split("/")[-2].split("__"); F.append([r, m, d.rsplit("/s", 1)[1], b, f"{x / dv:.3f}"] + [f"{float(v) / q:.3f}" for v, q in ((a[9], n0), (a[10], c0), (z[9], n0), (z[10], c0))])
    for b, pat in (("nuevo_optuna", f"AZ100_{r}/{e}/optuna"), ("nuevo_uniforme", f"AZ100_{r}/{e}/uniforme"), ("nuevo_estado", f"AR_PILm*{r}/{e}/uni__mantiene"), ("nuevo_aprende", f"AR_PILf*{r}/{e}/uni__aprende")):
        for d in sorted(glob.glob(f"runs_cluster/{pat}/s*")):
            if (x := examen(d, False)) is not None: F.append([r, "-", d.rsplit("/s", 1)[1], b, f"{x / dv:.3f}", "", "", "", ""])
    os.makedirs("results", exist_ok=True); f = f"results/rescate_media_{r}.csv"
    with open(f, "w", newline="") as o: w = csv.writer(o); w.writerow("robot mezcla semilla brazo examen n0 c0 n1 c1".split()); w.writerows(F)
    print(f, len(F), "filas")


def sana(n, c): return n <= 1.5 and 2 / 3 <= c <= 1.5                                                      # la misma definición de H6 (cuaderno)
def forma(n, c): return "inflada" if n > 1.5 else "pelada" if c < 2 / 3 else "sobrecargada" if c > 1.5 else "en forma"


def leer(r, D=None, parcial=False):
    import numpy as np, pandas as pd
    D = pd.read_csv(f"results/rescate_media_{r}.csv") if D is None else D
    L = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]; decide = len(L) == 2
    if decide and L[0] == "aprende": D = D[~D.brazo.str.endswith("estado")].assign(brazo=lambda x: x.brazo.str.replace("aprende", "estado"))
    e, dv, u, nom, n0, c0 = ENV[r]; B = list(brazos(r)); d = D[D.mezcla != "-"]; ref = D[D.mezcla == "-"]; k = d.groupby("brazo").size().reindex(B).fillna(0).astype(int)
    print(f"\n===== {nom}: corridas por brazo (de 50): " + ", ".join(f"{b} {k[b]}" for b in B))
    if parcial or (k < 50).any(): print("incompleto: no se lee"); return
    NUEVO = {"nuevo_estado": 10, "nuevo_uniforme" if r == "walker" else "nuevo_optuna": 40}; falta = [f"{b} {(ref.brazo == b).sum()} de {q}" for b, q in NUEVO.items() if (ref.brazo == b).sum() < q]
    if falta: print("incompleto: no se lee. Faltan corridas que parten de cero: " + ", ".join(falta)); return
    print("AOS con estado simple: " + (f"{L[0]}, la versión adoptada" if decide else "mantiene; todavía sin decidir con el piloto, no se escribe ninguna frase (53.1)"))
    def dice(t): return t if decide else "(sin frase)"
    rng = np.random.default_rng(47); base, encima = ("uniforme", "uniforme_estado") if r == "walker" else ("optuna", "optuna_estado"); T = d.pivot_table(index="mezcla", columns="brazo", values="examen")[B]; n = len(T); I = rng.integers(0, n, (20000, n)); V = T.values
    d = d.assign(antes=[forma(a, b) for a, b in zip(d.n0, d.c0)], despues=[sana(a, b) for a, b in zip(d.n1, d.c1)])
    print(f"{'brazo':16s}{'examen (' + u + ')':>14s}{'IC 95 %':>16s}   en forma al final   " + "   ".join(f"desde red {t} (n)" for t in ("inflada", "pelada")))
    for j, b in enumerate(B):
        s = d[d.brazo == b]; q = np.percentile(V[I, j].mean(1), [2.5, 97.5]); print(f"{b:16s}{V[:, j].mean():14.1f}   [{q[0]:4.1f}, {q[1]:4.1f}]{100 * s.despues.mean():16.0f} de 100   " + "   ".join(f"{s[s.antes == t].examen.mean():10.1f} ({(s.antes == t).sum()})" for t in ("inflada", "pelada")))
    for b, s in ref.groupby("brazo"):
        x = s.examen.values; q = np.percentile(x[rng.integers(0, len(x), (20000, len(x)))].mean(1), [2.5, 97.5]); print(f"empezar de nuevo, media corrida, {b[6:]:9s} {x.mean():6.1f}   [{q[0]:4.1f}, {q[1]:4.1f}]   n {len(x)}")
    def dif(a, b, c): x = (T[a] - T[b]).values; q = np.percentile(x[I].mean(1), [(100 - c) / 2, 50 + c / 2]); return x.mean(), q[0], q[1], int((x > 0).sum())
    eq = {"s": 2.0, "m": 0.7}[u]; m, lo, hi, g = dif(encima, base, 97.5)
    print(f"\n1. Principal A, {encima} − {base}: {m:+.1f} {u}, IC 97.5 % [{lo:+.1f}, {hi:+.1f}], {g} de {n} mezclas → " + dice("a la mejor mezcla conocida le conviene llevar encima un AOS con estado cuando la red está dañada" if lo > 0 else "le hace mal" if hi < 0 else f"no se puede decir: entre {lo:+.1f} y {hi:+.1f}"))
    m, lo, hi, g = dif("estado", base, 97.5); print(f"2. Principal B, estado − {base}: {m:+.1f} {u}, IC 97.5 % [{lo:+.1f}, {hi:+.1f}], {g} de {n} mezclas → " + dice("rescata lo mismo" if lo > -eq and hi < eq else f"el AOS con estado rescata más que volver a {base}, sin corridas previas" if lo > 0 else "rescata menos" if hi < 0 else "no rescata menos" if lo > -eq else f"no se puede decir: entre {lo:+.1f} y {hi:+.1f}"))
    F = [b for b in FIJAS if b in B]; W = T[F].values; E = T["estado"].values
    def mejor(p, div):
        v = 0.; el = np.zeros(len(F))
        for _ in range(div):
            i = np.flatnonzero(p); rng.shuffle(i); a, b = i[: len(i) // 2], i[len(i) // 2:]
            for a, b in ((a, b), (b, a)): j = (p[a] @ W[a]).argmax(); el[j] += 1; v += (p[b] @ (E[b] - W[b, j])) / p[b].sum() / 2
        return v / div, el / el.sum()
    v, el = mejor(np.ones(n), 2000); q = np.percentile([mejor(np.bincount(rng.integers(0, n, n), minlength=n).astype(float), 10)[0] for _ in range(2000)], [2.5, 97.5])
    q[0] = min(q[0], min(dif("estado", b, 95)[1] for b in F))
    print(f"3. estado − mejor mezcla fija ({', '.join(f'{b} {100 * p:.0f} %' for b, p in zip(F, el) if p > .1)}): {v:+.1f} {u}, IC 95 % [{q[0]:+.1f}, {q[1]:+.1f}] → " + dice("hace falta mirar la red" if q[0] > 0 else "rescata menos que una mezcla fija" if q[1] < 0 else f"no se puede decir que haga falta mirar la red: entre {q[0]:+.1f} y {q[1]:+.1f}"))
    m, lo, hi, g = dif("estado", "ap", 95); print(f"4. estado − AOS sin estado: {m:+.1f} {u}, IC 95 % [{lo:+.1f}, {hi:+.1f}], {g} de {n} mezclas")
    for b in NUEVO:
        x = ref[ref.brazo == b].examen.values
        if len(x) > 4: z = E[I].mean(1) - x[rng.integers(0, len(x), (20000, len(x)))].mean(1); q = np.percentile(z, [2.5, 97.5]); print(f"5. estado − empezar de nuevo ({b[6:]}): {E.mean() - x.mean():+.1f} {u}, IC 95 % [{q[0]:+.1f}, {q[1]:+.1f}] → " + dice("conviene rescatar" if q[0] > 0 else "no conviene rescatar; conviene haberlo puesto desde el principio" if q[1] < 0 else f"no se puede decir: entre {q[0]:+.1f} y {q[1]:+.1f}"))


def inventado():
    import numpy as np, pandas as pd
    rng = np.random.default_rng(3); F = []; niv = {"seguir": (6, 2), "uniforme": (20, 3), "optuna": (12, 22), "reparar": (22, 20), "ap": (14, 5), "estado": (24, 22), "optuna_estado": (24, 25)}
    for k in range(25):
        inf = k < 18; q = rng.normal(0, 3)
        for s in SEM:
            for b, v in niv.items(): F.append(["idp", f"m{k:03d}", s, b, max(.5, v[0 if inf else 1] + q + rng.normal(0, 9)), 20 if inf else 1.2, 18 if inf else .2, 1.1 if "estado" in b else 5, 1.0 if "estado" in b else .4])
    for s in range(40): F.append(["idp", "-", s, "nuevo_optuna", 36 + rng.normal(0, 5), np.nan, np.nan, np.nan, np.nan]); F.append(["idp", "-", s, "nuevo_estado", 35 + rng.normal(0, 5), np.nan, np.nan, np.nan, np.nan]) if s < 10 else None
    print("DATOS INVENTADOS"); leer("idp", pd.DataFrame(F, columns="robot mezcla semilla brazo examen n0 c0 n1 c1".split()))


if __name__ == "__main__":
    a = sys.argv[1:] or ["leer"]
    if a[0] == "prueba": prueba(*a[1:3])
    elif a[0] == "exportar": [exportar(r) for r in a[1:] or ["idp"]]
    elif a[0] == "inventado": inventado()
    else: [leer(r, parcial="--parcial" in a) for r in ([x for x in a[1:] if x in ENV] or [r for r in ENV if os.path.exists(f"results/rescate_media_{r}.csv")])]
