#!/usr/bin/env python3
"""¿A cuántas pruebas de afinado equivale un AOS? (cuaderno docs/notes/autoresearch-aos.md, 23 dic 2026, 00:40). No pide corridas nuevas.

  python3 analysis/azar100_afinar.py [csv del filtro]        curva de afinar probando mezclas al azar, con las líneas de Optuna, la uniforme y los AOS que ya estén
                                                             (results/azar100_aos_<ap|tamano>.csv), y results/figs_azar100/afinar.png
  python3 analysis/azar100_afinar.py ensayo                  lo mismo con datos inventados

Afinar probando: se sortean k mezclas, cada una con una media corrida; se elige la de mejor examen y se mide en OTRA semilla. Así lo que se informa no trae el premio de haber sido la mejor.
Se hace eligiendo con la semilla 801 y midiendo con la 802, y al revés, y se promedia. El valor esperado es exacto (no se simulan sorteos); el IC remuestrea las mezclas.
"""
import os, sys
from math import comb
import numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}; UN = {"idp": "s", "hopper": "m", "walker": "m"}; TOPE = {"idp": 50, "hopper": 16, "walker": 16}
QUE = {"ap": ("AOS sin estado", "#D9661F"), "tamano": ("AOS con estado simple", "#14213D"), "mantiene": ("AOS con estado simple", "#14213D"), "aprende": ("AOS con estado simple, primera versión", "#3E6C8F")}; KM = 50; K = np.arange(1, KM + 1); B = 2000; OPT = 90                                    # Optuna: 30 trials × 3 semillas, medias corridas
P = np.array([[comb(i, k - 1) / comb(100, k) if i >= k - 1 else 0 for i in range(100)] for k in K])                                                                    # P[k][i]: que la mejor de k sin repetir sea la de lugar i (0 = la peor)


def curva(X):
    """Nivel esperado, en la otra semilla, de la mejor de k mezclas. X: ... × 100 × 2."""
    a, b = X[..., 0], X[..., 1]; y = lambda e, m: np.take_along_axis(m, np.argsort(e, -1, kind="stable"), -1) @ P.T                                                    # noqa: E731
    return (y(a, b) + y(b, a)) / 2


def equivale(c, v):
    """Primera k en que la curva llega a v (entre dos k, en escala log). Si no llega con 50, 51 («más de 50»); si ya parte arriba, 1."""
    c = np.maximum.accumulate(c, -1); i = (c < np.asarray(v)[..., None]).sum(-1); s = []
    for q, j, w in zip(np.atleast_2d(c), np.atleast_1d(i), np.atleast_1d(v)): s.append(1. if j == 0 else KM + 1. if j == KM else float(np.exp(np.log(j) + (np.log(j + 1) - np.log(j)) * (w - q[j - 1]) / max(q[j] - q[j - 1], 1e-12))))
    return np.array(s)


def cien(T, r):
    W = T[(T.robot == r) & T.mezcla.str.fullmatch(r"m\d{3}") & T.semilla.isin([801, 802])].pivot(index="mezcla", columns="semilla", values="examen_m").sort_index()
    return W.to_numpy() if W.shape == (100, 2) and not W.isna().any().any() else None


rng = np.random.default_rng(0); I = rng.integers(0, 100, (B, 100)); fmt = lambda k: f"más de {KM}" if k > KM else f"{k:.0f}" if k >= 10 else f"{k:.1f}"                  # noqa: E731
if sys.argv[1:2] == ["ensayo"]:                                                                                                                                         # mezclas con desvío entre ellas y entre semillas parecidos a los medidos
    F = []; M = {}
    for r, m, d, s, u, o in (("idp", 22, 9, 8, 15, 36), ("hopper", 9.3, 2.8, 3.8, 11.5, 12.5), ("walker", 8.5, 1.8, 3.3, 10.5, None)):
        v = rng.normal(m, d, 100); F += [(r, f"m{i:03d}", z, max(.5, v[i] + rng.normal(0, s))) for i in range(100) for z in (801, 802)] + [(r, "uniforme", 801 + i, max(.5, u + rng.normal(0, s))) for i in range(40)]
        if o: F += [(r, "optuna", 801 + i, max(.5, o + rng.normal(0, s))) for i in range(40)]
        for n, g in (("ap", .35), ("tamano", .8)): M.setdefault(n, []).extend((r, f"m{i:03d}", z, max(.5, v[i] + g * max(0, m + d - v[i]) + rng.normal(0, s))) for i in range(100) for z in (801, 802))
    c = "robot mezcla semilla examen_m".split(); A = pd.DataFrame(F, columns=c); S = {n: pd.DataFrame(x, columns=c) for n, x in M.items()}
else:
    A = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "results/azar100_examenes.csv"); S = {n: pd.read_csv(f) for n in QUE if os.path.exists(f := f"results/azar100_aos_{n}.csv")}
R = {}
for r in NOM:
    X = cien(A, r)
    if X is None: print(f"\n{NOM[r]}: filtro incompleto"); continue
    c = curva(X); b = curva(X[I]); ref = {m: A[(A.robot == r) & (A.mezcla == m)].examen_m.to_numpy() for m in ("uniforme", "optuna")}; q = np.percentile(b, [2.5, 97.5], 0); aos = {}
    print(f"\n===== {NOM[r]}, media corrida: nivel esperado al quedarse con la mejor de k mezclas al azar\n  " + ",  ".join(f"k = {k}: {c[k - 1]:.1f} [{q[0][k - 1]:.1f}, {q[1][k - 1]:.1f}]" for k in (1, 2, 5, 10, 20, KM)))
    for m, t in (("uniforme", "La uniforme"), ("optuna", "La mezcla de Optuna")):
        v = ref[m]
        if not len(v): continue
        bv = v[rng.integers(0, len(v), (B, len(v)))].mean(1); e, z = equivale(c[None], [v.mean()])[0], np.percentile(equivale(b, bv), [2.5, 97.5]); print(f"  {t} ({v.mean():.1f} {UN[r]}) equivale a la mejor de {fmt(e)} mezclas al azar [{fmt(z[0])}, {fmt(z[1])}]")
    for n, T in S.items():
        Y = cien(T, r)
        if Y is None: print(f"  {QUE[n][0]}: incompleto"); continue
        e, be = equivale(c[None], [Y.mean()])[0], equivale(b, Y[I].mean((1, 2))); z = np.percentile(be, [2.5, 97.5]); aos[n] = (Y.mean(), e, z, be)
        print(f"  {QUE[n][0]} desde una mezcla al azar ({Y.mean():.1f} {UN[r]}, sin afinar nada) equivale a la mejor de {fmt(e)} mezclas al azar [{fmt(z[0])}, {fmt(z[1])}]")
    R[r] = (c, q, ref, aos)
if not R: sys.exit()
for n in S:
    if all(n in R[r][3] for r in R) and len(R) == 3:
        L = [R[r][3][n] for r in R]; lo = min(z[0] for _, _, z, _ in L); g = float(np.exp(np.mean([np.log(e) for _, e, _, _ in L]))); zg = np.percentile(np.exp(np.mean([np.log(be) for *_, be in L], 0)), [2.5, 97.5])
        print(f"\n{QUE[n][0]}, los tres robots: equivale a probar {fmt(g)} mezclas por robot [{fmt(zg[0])}, {fmt(zg[1])}] (promedio geométrico)")
        print("  → " + (f"Ahorra afinado en los tres robots: rinde como haber probado {' / '.join(fmt(e) for _, e, _, _ in L)} mezclas (péndulo / Hopper / Walker2d)." if lo > 2 else
                        "Ahorra afinado en " + (", ".join(NOM[r] for r in R if R[r][3][n][2][0] > 2) or "ningún robot") + "; en los demás no se distingue de probar dos mezclas y quedarse con la mejor."))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG, LIG = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
fig, axs = plt.subplots(1, len(R), figsize=(5 * len(R), 5), squeeze=False)
for ax, (r, (c, q, ref, aos)) in zip(axs[0], R.items()):
    ax.fill_between(K, q[0], q[1], color=LIG, alpha=.35, lw=0); ax.plot(K, c, color="#6F7E9E", lw=2.5); ax.text(1.12, q[0][0] - TOPE[r] * .03, "probar mezclas al azar\ny quedarse con la mejor", va="top", fontsize=12, color=TXT)
    o = ref["optuna"] if len(ref["optuna"]) else ref["uniforme"]; ax.plot([OPT], [o.mean()], "o", ms=10, color="#6F7E9E", mec=BG, mew=1.5, zorder=4); alto = max([v for v, *_ in aos.values()] + [0])
    ax.text(OPT, max(o.mean() + TOPE[r] * .035, alto + TOPE[r] * .09 if abs(alto - o.mean()) < TOPE[r] * .12 else 0), "Optuna", ha="center", va="bottom", fontsize=12)
    for n, (v, e, z, _) in aos.items():
        arr = v >= alto; ax.axhline(v, color=QUE[n][1], lw=2.2, zorder=3); ax.text(64, v + TOPE[r] * (.012 if arr else -.014), QUE[n][0], ha="right", va="bottom" if arr else "top", color=QUE[n][1], fontsize=12.5, fontweight="bold")
        if 1 < e <= KM: ax.plot([e, e], [0, v], color=QUE[n][1], lw=1.2, ls=(0, (4, 3))); ax.text(e * 1.06, TOPE[r] * (.03 if n == "ap" else .10), fmt(e), color=QUE[n][1], fontsize=14, fontweight="bold")
    ax.set_xscale("log"); ax.set_xticks([1, 3, 10, 30, 100], ["1", "3", "10", "30", "100"]); ax.minorticks_off(); ax.set_xlim(1, 125); ax.set_ylim(0, TOPE[r]); ax.grid(axis="y", color="#E3E1DA", lw=.8); ax.set_axisbelow(True)
    ax.set_title(NOM[r], color=INK, fontsize=16, loc="left"); ax.set_xlabel("medias corridas gastadas en afinar"); ax.set_ylabel({"s": "segundos en equilibrio", "m": "metros recorridos"}[UN[r]])
fig.tight_layout(); s = f"{os.environ.get('SALIDA', 'results/figs_azar100')}/afinar.png"; os.makedirs(os.path.dirname(s), exist_ok=True); fig.savefig(s, dpi=130); print("\n" + s)
