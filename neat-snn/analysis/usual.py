#!/usr/bin/env python3
"""NEAT tal como se usa, con y sin AOS (docs/metodologia-aos.md, sección 42): ¿mejora NEAT si se le pone un AOS, partiendo de las tasas con que se usa?

  python3 analysis/usual.py exportar                    en mullo: results/usual.csv, una fila por corrida (biblioteca estándar)
  python3 analysis/usual.py leer [aprende|mantiene]     regla de la sección 42 y figura; sin decir cuál, la versión del AOS con estado simple que dice data/politica/elegida.txt
  python3 analysis/usual.py inventado                   la misma lectura con datos inventados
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
        L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); lee = lambda n: float(re.search(r"test_mean=(\S+)", open(d + "/" + n).read())[1]) / ROB[r][1]  # noqa: E731
        F.append([r, b, m[3], f"{lee('generalization.txt'):.3f}", f"{lee('generalization_reeval.txt'):.3f}" if os.path.exists(d + "/generalization_reeval.txt") else "", f"{float(L[-1][i]) / ROB[r][3]:.2f}", f"{float(L[-1][j]) / ROB[r][4]:.2f}"])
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


def leer(F, ver, fig=True):
    D = {}; T = {}; con, n02 = f"est_{ver}", f"n02_{ver}"
    for l in F: D.setdefault((l["robot"], l["brazo"]), {})[int(l["semilla"])] = float(l["examen"]); T.setdefault((l["robot"], l["brazo"]), []).append((float(l["neuronas"]), float(l["conexiones"])))
    print(f"AOS con estado simple: «{ver}»"); pasa = {}
    for r, (nr, _, u, *_) in ROB.items():
        if (r, "estandar") not in D: continue
        ref = np.mean(list(D[r, "optuna"].values())) if (r, "optuna") in D else float("nan"); print(f"\n===== {nr}")
        for b in NOM:
            if (r, b) not in D: continue
            v = np.array(list(D[r, b].values())); q = np.percentile(v[rng.integers(0, len(v), (20000, len(v)))].mean(1), [2.5, 97.5]); t = np.median(T[r, b], 0)
            print(f"  {NOM[b]:38s} {v.mean():5.1f} {u} [{q[0]:4.1f}, {q[1]:4.1f}]  {v.mean() / ref:4.2f} de Optuna  n {len(v):2d}   red final ×{t[0]:.1f} neuronas, ×{t[1]:.1f} conexiones")
        for a, b, niv, que in ((con, "estandar", 98.3, "1. principal: con estado contra NEAT"), ("est_ap", "estandar", 98.3, "2. sin estado contra NEAT"), (con, "est_ap", 95, "3. con estado contra sin estado"), (con, "est_congelar", 95, "4. con estado contra no tocar la estructura"), (n02, "neat2002", 98.3, "5. secundaria: con estado contra NEAT de 2002")):
            if (r, a) not in D or (r, b) not in D: continue
            m, lo, hi, g, n = razon(D[r, a], D[r, b], niv)
            if n < 40: print(f"  {que}: van {n} de 40 pares; no se decide"); continue
            v = "en la práctica da lo mismo" if b == "est_congelar" and lo > .9 and hi < 1.1 else "mejora" if lo > 1 else "empeora" if hi < 1 else "no se distinguen"; pasa[r, a, b] = lo > 1
            print(f"  {que:46s} ×{m:.2f} [{lo:.2f}, {hi:.2f}] (IC {niv:g} %)  arriba en {g}/{n}  → {v}" + (": lo mismo se consigue sin tocar la estructura" if b == "est_congelar" and lo <= 1 else ""))
    RIV = [b for b in ("est_individuo", "est_sharpneat", "est_talla100") if all(len(D.get((r, b), ())) >= 40 and len(D.get((r, con), ())) >= 40 and (r, "optuna") in D for r in ROB)]
    for b in RIV:                                                                    # 8. contra las reglas publicadas, promediando los tres robots, en fracción de Optuna
        niv = 100 - 5 / len(RIV); Z = {}
        for r in ROB: S = sorted(set(D[r, con]) & set(D[r, b])); Z[r] = np.array([D[r, con][k] - D[r, b][k] for k in S]) / np.mean(list(D[r, "optuna"].values()))
        bo = {r: z[rng.integers(0, len(z), (20000, len(z)))].mean(1) for r, z in Z.items()}; m = np.mean([z.mean() for z in Z.values()]); lo, hi = np.percentile(np.mean(list(bo.values()), axis=0), [50 - niv / 2, 50 + niv / 2])
        print(f"\n  8. con estado − {NOM[b][2:]}, promedio de los tres robots en fracción de Optuna: {m:+.2f} [{lo:+.2f}, {hi:+.2f}] (IC {niv:.1f} %) → " + ("en la práctica da lo mismo" if lo > -.1 and hi < .1 else "rinde más que la regla publicada" if lo > 0 else "la regla publicada rinde más" if hi < 0 else "no se sabe") + "\n     por robot (IC 95 %): " + ", ".join(f"{ROB[r][0]} {Z[r].mean():+.2f} [{np.percentile(bo[r], 2.5):+.2f}, {np.percentile(bo[r], 97.5):+.2f}]" for r in ROB))
    E = eventos()                                                                    # 7. eventos de sinapsis por segundo (scripts_costo_red.sh usual)
    for r in ROB:
        if len(E.get((r, "estandar"), {})) < 40 or len(E.get((r, con), {})) < 40: continue
        S = sorted(set(E[r, "estandar"]) & set(E[r, con])); a, b = np.array([E[r, "estandar"][k] for k in S]), np.array([E[r, con][k] for k in S]); i = rng.integers(0, len(S), (20000, len(S))); q = np.percentile(np.median(a[i], 1) / np.median(b[i], 1), [.85, 99.15]); pasa[r, "7"] = q[0] > 1
        print(f"\n  7. {ROB[r][0]}: eventos de sinapsis por segundo, medianas: " + "; ".join(f"{NOM[x]} {np.median(list(E[r, x].values())) / 1000:.1f} mil" for x in ("estandar", "est_ap", con, "est_congelar") if (r, x) in E) + f"\n     NEAT / con estado: ×{np.median(a) / np.median(b):.1f} [{q[0]:.1f}, {q[1]:.1f}] (IC 98.3 %, {len(S)} pares) → " + ("deja redes más livianas" if q[0] > 1 else "no deja redes más livianas"))
    if all(pasa.get((r, con, "estandar")) and pasa.get((r, "7")) for r in ROB): print("\n  1 y 7 en los tres robots: «rinde más y trabaja menos»")
    P = [r for r in ROB if (r, con, "estandar") in pasa]
    if len(P) == 3: print("\n¿Titular? " + ("SÍ: NEAT con AOS con estado mejora a NEAT en los tres robots" if all(pasa[r, con, "estandar"] for r in P) else "no pasa en los tres: " + ", ".join(ROB[r][0] for r in P if pasa[r, con, "estandar"])))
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
    B = {"idp": dict(estandar=24.7, est_ap=34, con=36, est_congelar=36, neat2002=25, n02=36, optuna=36.8, est_individuo=35.5, est_sharpneat=27), "hopper": dict(estandar=10.1, est_ap=11.2, con=12.3, est_congelar=12.3, neat2002=10, n02=12.3, optuna=13.3, est_individuo=12.2, est_sharpneat=11), "walker": dict(estandar=8.8, est_ap=10.2, con=12.1, est_congelar=12.1, neat2002=9, n02=12, optuna=13.3, est_individuo=12, est_sharpneat=10.5)}
    leer([dict(robot=r, brazo={"con": "est_mantiene", "n02": "n02_mantiene"}.get(b, b), semilla=s, examen=max(.3, m * (1 + rng.normal(0, .3))), neuronas=1, conexiones=1) for r in ROB for b, m in B[r].items() for s in range(851, 891)], "mantiene", False)
elif sys.argv[1:2] == ["leer"]: leer(list(csv.DictReader(open(CSV))), (sys.argv + [""])[2] or elegida())
elif __name__ == "__main__": sys.exit(__doc__)
