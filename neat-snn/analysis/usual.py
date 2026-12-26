#!/usr/bin/env python3
"""NEAT tal como se usa, con y sin AOS (docs/metodologia-aos.md, sección 42): ¿mejora NEAT si se le pone un AOS, partiendo de las tasas con que se usa?

  python3 analysis/usual.py exportar                    en mullo: results/usual.csv, una fila por corrida (biblioteca estándar)
  python3 analysis/usual.py leer [aprende|mantiene]     regla de la sección 42 y figura; sin decir cuál, la versión del AOS con estado simple que dice data/politica/elegida.txt
  python3 analysis/usual.py inventado [caso]            la misma lectura con datos inventados: empata (defecto), gana, pierde, nada, falta, mas (no tocar la estructura rinde 20 % más)

Corregido el 23 dic 2026, antes de leer ningún brazo nuevo (metodología, sección 53): el titular mira también qué hace no tocar la estructura, «empata» tiene definición, y si falta un brazo no hay titular.
"""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CSV = "results/usual.csv"
ROB = {"idp": ("Doble péndulo", 187., "s", 20, 36), "hopper": ("Hopper", 125., "m", 28, 132), "walker": ("Walker2d", 125., "m", 46, 408)}
NOM = {"estandar": "NEAT, tasas estándar", "est_ap": "+ AOS sin estado", "est_aprende": "+ AOS con estado simple", "est_mantiene": "+ AOS con estado simple (2.ª versión)", "est_congelar": "+ sin tocar la estructura",
       "est_individuo": "+ regla de Kennedy (1999)", "est_sharpneat": "+ regla de SharpNEAT", "est_talla100": "+ tamaño cuidado al elegir padres",
       "neat2002": "NEAT, tasas de 2002", "n02_aprende": "+ AOS con estado simple", "n02_mantiene": "+ AOS con estado simple (2.ª versión)", "optuna": "mezcla afinada (Optuna)"}

if sys.argv[1:2] == ["exportar"]:
    F = []
    for f in sorted(glob.glob("runs_cluster/AR_USUAL*/*/*/s*/best_genome.txt") + glob.glob("runs_cluster/AR_P10ref_*/*/*/s*/best_genome.txt") + glob.glob("runs_cluster/AR_P10ctl_*/*/neat2002/s*/best_genome.txt") + glob.glob("runs_cluster/AR_P10_walker_walker/*/*__uniforme/s*/best_genome.txt")):
        d = os.path.dirname(f); m = re.match(r"runs_cluster/AR_(?:USUAL[ar]?|P10ref|P10ctl|P10)_\w*?(idp|hopper|walker)/[^/]+/(\w+)/s(\d+)$", d); r, b = m[1], m[2]
        if r == "walker" and b.endswith("__uniforme"): b = "optuna"                # en Walker2d la mejor de las 30 trials de Optuna fue la uniforme
        if b not in NOM or not os.path.exists(d + "/generalization.txt") or "test_mean=" not in open(d + "/generalization.txt").read(): continue
        L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); lee = lambda n: (lambda m: f"{float(m[1]) / ROB[r][1]:.3f}" if m else "")(re.search(r"test_mean=(\S+)", open(d + "/" + n).read())) if os.path.exists(d + "/" + n) else ""  # noqa: E731
        F.append([r, b, m[3], lee("generalization.txt"), lee("generalization_reeval.txt"), f"{float(L[-1][i]) / ROB[r][3]:.2f}", f"{float(L[-1][j]) / ROB[r][4]:.2f}"])
    with open(CSV, "w") as o: w = csv.writer(o); w.writerow("robot brazo semilla examen reeval neuronas conexiones".split()); w.writerows(F)
    print(len(F), "corridas en", CSV); sys.exit()

import numpy as np
rng = np.random.default_rng(42)


def elegida(): return next((l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and not l.startswith("#")), "aprende")


def razon(A, B, nivel):
    s = sorted(set(A) & set(B)); a, b = np.array([A[k] for k in s]), np.array([B[k] for k in s]); i = rng.integers(0, len(s), (20000, len(s))); q = np.percentile(a[i].mean(1) / b[i].mean(1), [50 - nivel / 2, 50 + nivel / 2])
    return a.mean() / b.mean(), q[0], q[1], int((a > b).sum()), len(s)


def eventos():
    E = {}; f = "results/costo_red/usual.csv"
    if sys.argv[1:2] == ["inventado"]: return {(r, b): {k: rng.lognormal(np.log(m * 1000), .5) for k in range(851, 891)} for r in ROB for b, m in (("estandar", 40), ("est_ap", 6), ("est_aprende", 4), ("est_mantiene", 4), ("est_congelar", 4))}
    for l in csv.DictReader(open(f)) if os.path.exists(f) else ():
        m = re.match(r"runs_cluster/AR_(?:USUAL[ar]?|P10ref|P10ctl)_\w*?(idp|hopper|walker)/[^/]+/(\w+)/s(\d+)$", l["carpeta"])
        if m: E.setdefault((m[1], m[2]), {})[int(m[3])] = float(l["eventos_por_s"])
    return E


def frac(D, a, b, robots, ic=95):
    """a − b en fracción de Optuna, pareado por semilla, promediando los robots: promedio, intervalo, y lo mismo por robot (95 %)."""
    Z = {r: np.array([D[r, a][k] - D[r, b][k] for k in sorted(set(D[r, a]) & set(D[r, b]))]) / np.mean(list(D[r, "optuna"].values())) for r in robots}
    bo = {r: z[rng.integers(0, len(z), (20000, len(z)))].mean(1) for r, z in Z.items()}; q = np.percentile(np.mean(list(bo.values()), axis=0), [50 - ic / 2, 50 + ic / 2])
    return np.mean([z.mean() for z in Z.values()]), q[0], q[1], ", ".join(f"{ROB[r][0]} {Z[r].mean():+.2f} [{np.percentile(bo[r], 2.5):+.2f}, {np.percentile(bo[r], 97.5):+.2f}]" for r in robots)


def leer(F, ver, fig=True):
    D = {}; T = {}; con, n02 = f"est_{ver}", f"n02_{ver}"; n = lambda r, b: len(D.get((r, b), ()))  # noqa: E731
    for l in F: D.setdefault((l["robot"], l["brazo"]), {})[int(l["semilla"])] = float(l["examen"]); T.setdefault((l["robot"], l["brazo"]), []).append((float(l["neuronas"]), float(l["conexiones"])))
    E_ = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]; ND = "" if len(E_) == 2 and E_[0] == ver else "el piloto todavía no elige la versión" if len(E_) < 2 else f"la versión elegida es «{E_[0]}»"          # sección 53, punto 1
    print(f"AOS con estado simple: «{ver}»" + (f"   NO DECIDE: {ND}; ninguna frase de abajo vale todavía" if ND else "")); P = {}; nom = lambda L: ", ".join(ROB[r][0] for r in L)  # noqa: E731
    COMP = ((1, con, "estandar", 98.3, "1. principal: con estado contra NEAT"), (2, "est_ap", "estandar", 98.3, "2. sin estado contra NEAT"), (3, con, "est_ap", 95, "3. con estado contra sin estado"), (4, con, "est_congelar", 95, "4. con estado contra no tocar la estructura"),
            ("4c", "est_congelar", "estandar", 98.3, "   no tocar la estructura contra NEAT"), (5, n02, "neat2002", 98.3, "5. secundaria: con estado contra NEAT de 2002"))
    for r, (nr, _, u, *_) in ROB.items():
        if (r, "estandar") not in D: continue
        ref = np.mean(list(D[r, "optuna"].values())) if (r, "optuna") in D else float("nan"); print(f"\n===== {nr}")
        for b in NOM:
            if (r, b) not in D: continue
            v = np.array(list(D[r, b].values())); q = np.percentile(v[rng.integers(0, len(v), (20000, len(v)))].mean(1), [2.5, 97.5]); t = np.median(T[r, b], 0)
            print(f"  {NOM[b]:38s} {v.mean():5.1f} {u} [{q[0]:4.1f}, {q[1]:4.1f}]  {v.mean() / ref:4.2f} de Optuna  n {len(v):2d}   red final ×{t[0]:.1f} neuronas, ×{t[1]:.1f} conexiones")
        for k, a, b, niv, que in COMP:
            s = len(set(D.get((r, a), ())) & set(D.get((r, b), ())))
            if s < 40: print(f"  {que:46s} van {s} de 40 pares; no se decide"); continue
            m, lo, hi, g, _ = razon(D[r, a], D[r, b], niv); P[k, r] = 1 if lo > 1 else -1 if hi < 1 else 0
            print(f"  {que:46s} ×{m:.2f} [{lo:.2f}, {hi:.2f}] (IC {niv:g} %)  arriba en {g}/{s}  → " + (("no tocar la estructura rinde menos", "no se distinguen", "no tocar la estructura rinde más")[1 - P[k, r]] if k == 4 else ("mejora", "no se distinguen", "empeora")[1 - P[k, r]]))
    tres = lambda k: all((k, r) in P for r in ROB)  # noqa: E731
    opt = {r: n(r, "optuna") >= 40 for r in ROB}; ig = None
    if tres(4) and all(opt.values()):
        m, lo, hi, x = frac(D, con, "est_congelar", ROB); ig = (lo, hi); print(f"\n  4, los tres juntos. con estado − no tocar la estructura, en fracción de Optuna: {m:+.2f} [{lo:+.2f}, {hi:+.2f}] (IC 95 %)")
    RIV = ("est_individuo", "est_sharpneat")                                          # 8. contra las dos reglas publicadas, promediando los tres robots
    if all(n(r, b) >= 40 for r in ROB for b in RIV + (con,)) and all(opt.values()):
        for b in RIV: m, lo, hi, x = frac(D, con, b, ROB, 97.5); print(f"\n  8. con estado − {NOM[b][2:]}, promedio de los tres robots en fracción de Optuna: {m:+.2f} [{lo:+.2f}, {hi:+.2f}] (IC 97.5 %) → " + ("en la práctica da lo mismo" if lo > -.1 and hi < .1 else "rinde más que la regla publicada" if lo > 0 else "la regla publicada rinde más" if hi < 0 else f"no se puede decir: entre {lo:+.2f} y {hi:+.2f}") + "\n     por robot (IC 95 %): " + x)
    elif any(n(r, b) for r in ROB for b in RIV): print("\n  8. contra las reglas publicadas: no se lee hasta tener completas las dos en los tres robots")
    E = eventos()                                                                    # 7. eventos de sinapsis por segundo (scripts_costo_red.sh usual)
    for r in ROB:
        if len(E.get((r, "estandar"), {})) < 40 or len(E.get((r, con), {})) < 40: continue
        S = sorted(set(E[r, "estandar"]) & set(E[r, con])); a, b = np.array([E[r, "estandar"][k] for k in S]), np.array([E[r, con][k] for k in S]); i = rng.integers(0, len(S), (20000, len(S))); q = np.percentile(np.median(a[i], 1) / np.median(b[i], 1), [.85, 99.15]); P[7, r] = 1 if q[0] > 1 else 0
        print(f"\n  7. {ROB[r][0]}: eventos de sinapsis por segundo, medianas: " + "; ".join(f"{NOM[x]} {np.median(list(E[r, x].values())) / 1000:.1f} mil" for x in ("estandar", "est_ap", con, "est_congelar") if (r, x) in E) + f"\n     NEAT / con estado: ×{np.median(a) / np.median(b):.1f} [{q[0]:.1f}, {q[1]:.1f}] (IC 98.3 %, {len(S)} pares) → " + ("deja redes más livianas" if q[0] > 1 else "no deja redes más livianas"))
    pide = [("estandar", 40), (con, 40), ("est_congelar", 40), ("est_ap", 40), ("neat2002", 40), (n02, 40), ("optuna", 40)] + [(b, 40) for b in RIV]
    falta = [f"{ROB[r][0]} {NOM[b].lstrip('+ ')} {n(r, b)}/{k}" for r in ROB for b, k in pide if n(r, b) < k] + [f"{ROB[r][0]} eventos de sinapsis" for r in ROB if (7, r) not in P]
    print("\n¿Titular? ", end="")
    if ND: print("sin titular: " + ND)
    elif not (tres(1) and tres(4) and tres("4c") and ig) or any(n(r, b) < k for r in ROB for b, k in pide if b not in ("neat2002", n02)): print("sin titular: falta algún brazo en algún robot (abajo dice cuál; los de NEAT 2002 no lo frenan, sección 53.2)")
    else:
        si, ar, ab = [r for r in ROB if P[1, r] == 1], [r for r in ROB if P[4, r] == 1], [r for r in ROB if P[4, r] == -1]; liviana = " Y trabaja menos (lectura 7)." if tres(7) and all(P[7, r] == 1 for r in ROB) else ""
        if len(si) < 3: print("NO: el AOS con estado " + (f"mejora a NEAT sólo en {nom(si)}" if si else "no mejora a NEAT en ninguno de los tres robots") + ("; empeora en " + nom([r for r in ROB if P[1, r] == -1]) if any(P[1, r] == -1 for r in ROB) else ""))
        elif not ar and ig[1] < .1 and all(P["4c", r] == 1 for r in ROB):            # empata o rinde más, y también le gana a NEAT en los tres
            print("LA CAUSA, no el AOS: «en NEAT con las tasas estándar, una corrida larga llena la red de neuronas y rinde menos. El AOS con estado lo corrige solo, sin afinar ni una tasa; dejar la estructura quieta también lo corrige»." + liviana + (f" En {nom(ab)}, dejar la estructura quieta rinde más." if ab else "") + "\n   Con «porque» o «lo que arruina» sólo si pasa la lectura 3 de la sección 40; si no, «va junto con».")
        else:
            res, sin = [r for r in ROB if P[4, r] == 0], [r for r in ROB if P["4c", r] != 1]; y = "; ".join(x for x in (f"no tocar la estructura rinde menos en {nom(ar)}" if ar else "", f"no tocar la estructura rinde más en {nom(ab)}" if ab else "", f"en {nom(res)} no se distinguen" if res and (ar or ab) else "") if x) or f"lo mismo se consigue sin tocar la estructura (no se distinguen en ningún robot; la diferencia media, en fracción de Optuna, está entre {ig[0]:+.2f} y {ig[1]:+.2f})"
            print("SÍ: NEAT con AOS con estado mejora a NEAT en los tres robots." + liviana + "\n   Al lado: " + y + (f". Sola, no tocar la estructura no se ve que mejore a NEAT en {nom(sin)}" if sin else "") + ".")
    if falta: print("Falta: " + "; ".join(falta))
    if fig and any((r, con) in D for r in ROB): dibuja(D, con)


def dibuja(D, con):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; C = [("estandar", "NEAT", "#C3C8D0"), ("est_ap", "NEAT con AOS\nsin estado", "#D9661F"), (con, "NEAT con AOS\ncon estado", INK)]; R = [r for r in ROB if (r, con) in D and (r, "estandar") in D]
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "text.color": TXT, "xtick.color": INK, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
    fig, ax = plt.subplots(1, len(R), figsize=(4.6 * len(R) + .6, 4.7), squeeze=False)
    for x, r in zip(ax[0], R):
        B = [c for c in C if (r, c[0]) in D]; top = 0
        for i, (b, n, col) in enumerate(B):
            v = np.array(list(D[r, b].values())); q = np.percentile(v[rng.integers(0, len(v), (20000, len(v)))].mean(1), [2.5, 97.5]); x.bar(i, v.mean(), .62, color=col); x.plot([i, i], q, color=TXT, lw=1.6); x.text(i, q[1] + .015 * max(v.mean(), 1), f"{v.mean():.1f}", ha="center", va="bottom", fontsize=17, fontweight="bold", color=INK); top = max(top, q[1])
        if (r, "optuna") in D: o = np.mean(list(D[r, "optuna"].values())); x.axhline(o, color="#4F7F6B", lw=2, ls=(0, (5, 3))); x.text(len(B) - .55, o, f"mezcla afinada {o:.1f}", va="bottom", ha="right", fontsize=12, color="#4F7F6B"); top = max(top, o)
        x.set_title(f"{ROB[r][0]} ({ROB[r][2]})", color=INK, fontsize=16, loc="left"); x.set_xticks(range(len(B)), [c[1] for c in B], fontsize=12.5); x.set_ylim(0, top * 1.16); [x.spines[k].set_visible(False) for k in ("top", "right")]; x.tick_params(axis="x", length=0); x.grid(axis="y", color="#E3E1DA"); x.set_axisbelow(True)
    fig.tight_layout(); s = "results/figs_azar100/usual.png"; os.makedirs(os.path.dirname(s), exist_ok=True); fig.savefig(s, dpi=130); print("\n" + s)


if sys.argv[1:2] == ["inventado"]:
    k = (sys.argv + ["empata"])[2]; print(f"DATOS INVENTADOS: {k}"); X = {"empata": (1, 1), "gana": (1, .8), "pierde": (.85, 1), "nada": (.72, .72), "falta": (1, 1), "mas": (1, 1.2)}[k]; niv = {"idp": (24.7, 36, 34, 36.8, 27), "hopper": (10.1, 12.9, 11.2, 13.3, 11), "walker": (8.8, 12.5, 10.2, 13.3, 10.5)}; dt = float(os.environ.get("DT", ".12"))
    leer([dict(robot=r, brazo=b, semilla=s, examen=max(.3, m * (1 + rng.normal(0, dt))), neuronas=1, conexiones=1) for r, (e, a, ap, o, sh) in niv.items() for b, m in dict(estandar=e, est_ap=ap, est_mantiene=a * X[0], est_congelar=a * X[1], neat2002=e, n02_mantiene=a, optuna=o, est_individuo=a, est_sharpneat=sh).items() for s in range(851, 891) if not (k == "falta" and r == "hopper" and b == "est_congelar" and s > 880)], "mantiene", False)
elif sys.argv[1:2] == ["leer"]: leer(list(csv.DictReader(open(CSV))), (sys.argv + [""])[2] or elegida())
elif __name__ == "__main__": sys.exit(__doc__)
