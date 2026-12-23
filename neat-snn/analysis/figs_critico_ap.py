"""Graficos del critico (AOS con estado) para la presentacion del 22 de diciembre, con AP como AOS sin estado.

El critico se corrio junto a MW, el primer AOS elegido; AP lo reemplazo despues (docs/metodologia-aos.md, secciones 23 y 26). Aqui el AOS sin
estado es AP, el definitivo, aunque corrio con otras semillas: 701-710 en xi (camino 2) y 101-110 en xi y mullo (camino 1), contra 711-720 y
521-530 en mullo del critico y de la mezcla fija. Por eso «critico / AP» se remuestrea sin pares y cada uno se compara con la mezcla afinada de su tanda.

Lee results/examenes_{xi,mullo}.csv y escribe critico_c1.png, critico_c2.png y peor_celda.png en results/figs_22dic/. Uso (desde neat-snn/):
  python3 analysis/figs_critico_ap.py
"""
import collections
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, TXT, BG, LIG, ORA, MED = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8", "#D9661F", "#71809F"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 15, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
OUT = "results/figs_22dic"
ROB = {"idp": ("Doble péndulo", "s", "s de 50", 187.0), "hopper": ("Hopper", "m", "m en 8 s", 125.0), "walker": ("Walker2d", "m", "m en 8 s", 125.0)}
PART = {"uni": "1/11", "opt": "Optuna", "a1": "aleat. 1", "a3": "aleat. 3", "a5": "aleat. 5"}
S2M, S2X, S1M, S1X = range(711, 721), range(701, 711), range(521, 531), range(101, 111)

D = collections.defaultdict(dict)
for m in ("xi", "mullo"):
    for r in csv.DictReader(open(f"results/examenes_{m}.csv")):
        D[(m, r["carpeta"], r["brazo"])][int(r["semilla"])] = float(r["examen"])


def toma(carpeta, brazo, seeds, maq=("xi", "mullo")):
    """Examenes de las semillas pedidas; si una corrida esta en las dos maquinas vale la primera de `maq`."""
    d = {s: D[(m, carpeta, brazo)][s] for m in reversed(maq) for s in seeds if s in D[(m, carpeta, brazo)]}
    return d if len(d) == len(seeds) else {}


def brazos(cam, r):
    """{partida: (fija, AP, critico de 4 variables)}, afinada de la tanda del critico, afinada de la tanda de AP."""
    T = {}
    if cam == 2:
        rm = toma(f"F1P20_{r}", "ref_uniforme" if r == "walker" else "ref_optuna20", S2M, ("mullo",)); rx = toma(f"F1N_{r}", "uni__fija" if r == "walker" else "opt__fija", S2X, ("xi",))
        for p in PART:
            f = toma(f"F1P20_{r}", {"uni": "ref_uniforme", "opt": "ref_optuna20"}[p], S2M, ("mullo",)) if p in ("uni", "opt") else toma(f"F2P20_{r}", f"fija_{p}", S2M, ("mullo",))
            T[p] = (f, toma(f"F1N_{r}", f"{p}__ap", S2X, ("xi",)), toma(f"F2P20_{r}", f"crit4_{p}", S2M, ("mullo",)))
    else:
        rm = toma(f"F2P150_{r}", "fija_opt", S1M, ("mullo",)); rx = toma(f"F0_casos_{r}", "caso2v2", S1X)
        for p in PART:
            a = toma(f"F0_casos_{r}", {"uni": "ap_caso1", "opt": "ap_caso2v2"}[p], S1X) if p in ("uni", "opt") else toma(f"C3P150_{r}", f"alea{p[1]}__ap", S1X)
            T[p] = (toma(f"F2P150_{r}", f"fija_{p}", S1M, ("mullo",)), a, toma(f"F2P150_{r}", f"crit4_{p}", S1M, ("mullo",)))
    return {p: t for p, t in T.items() if all(t)}, rm, rx


def med(d):
    return float(np.mean(list(d.values())))


def sin_pares(a, b, B=4000):
    x, y = (np.array([z[k] for k in sorted(z)]) for z in (a, b)); rng = np.random.default_rng(0)
    p, q = (z[rng.integers(0, len(z), (B, len(z)))].mean(1) for z in (x, y))
    return x.mean() / y.mean(), *np.percentile(p / q, [2.5, 97.5])


def figura(cam, nombre):
    fig, axs = plt.subplots(1, 3, figsize=(12.6, 4.5)); piso = {"fija": [], "ap": [], "critico": []}
    for ax, (r, (nom, u, uni, div)) in zip(axs, ROB.items()):
        T, rm, rx = brazos(cam, r); top = 50 if r == "idp" else 19; w = 0.8 / 3
        for i, c in enumerate((LIG, ORA, INK)):
            for g, t in enumerate(T.values()):
                x, v = g - 0.4 + w * (i + 0.5), med(t[i]) / div; ax.bar(x, v, w * 0.92, color=c)
                ax.text(x, v + top * (0.012 if top >= 40 else 0.015), f"{v:.0f}" if top >= 40 else f"{v:.1f}", ha="center", va="bottom", fontsize=10.5 if top >= 40 else 10,
                        rotation=0 if top >= 40 else 90, color=INK, bbox=dict(facecolor=BG, edgecolor="none", pad=0.8))
        ax.axhline(med(rm) / div, color=INK, lw=1.6, ls="--", zorder=0.5); ax.set_ylim(0, top)
        ax.set_xticks(range(len(T))); ax.set_xticklabels([PART[p] for p in T], fontsize=10.5); ax.tick_params(axis="y", labelsize=11)
        ax.set_title(f"{nom} (afinada: {med(rm) / div:.1f} {u})", fontsize=14, color=INK, fontweight="bold"); ax.set_ylabel(uni, fontsize=12); ax.set_xlabel("mezcla de partida", fontsize=12)
        for p, t in T.items():
            for k, z, ref in (("fija", t[0], rm), ("ap", t[1], rx), ("critico", t[2], rm)):
                piso[k].append((med(z) / med(ref), r, p))
            q = sin_pares(t[2], t[1]); print(f"camino {cam} {r:6} {p:3}  fija {med(t[0]) / div:5.1f}  AP {med(t[1]) / div:5.1f}  critico {med(t[2]) / div:5.1f}   critico / AP x{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]")
        junta = lambda i: {(p, s): v for p, t in T.items() for s, v in t[i].items()}  # noqa: E731
        q = sin_pares(junta(2), junta(1)); print(f"camino {cam} {r:6} todas: critico / AP x{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]   afinada {med(rm) / div:.1f} (critico) y {med(rx) / div:.1f} (AP)")
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (LIG, ORA, INK)], ["mezcla fija", "AOS sin estado (AP)", "AOS con estado (crítico, 4 variables)"], loc="lower center", ncol=3, frameon=False, fontsize=13)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(f"{OUT}/{nombre}.png", dpi=200); plt.close(fig)
    print(f"camino {cam} peor celda / afinada:", {k: tuple([round(min(v)[0], 2)] + list(min(v)[1:])) for k, v in piso.items()}, "\n")
    return {k: min(v)[0] for k, v in piso.items()}


p1, p2 = figura(1, "critico_c1"), figura(2, "critico_c2")
once = min(med(toma(f"F2P20_{r}", f"crit_{p}", S2M, ("mullo",))) / med(brazos(2, r)[1]) for r in ROB for p in PART if toma(f"F2P20_{r}", f"crit_{p}", S2M, ("mullo",)))      # critico de 11 variables
fig, axs = plt.subplots(1, 2, figsize=(11.5, 4.9), sharey=True)
for ax, (t, bs) in zip(axs, [("Recursos amplios (pob. 150 × 1000 gens)", [("mezcla\nfija", p1["fija"], LIG), ("AOS sin\nestado (AP)", p1["ap"], ORA), ("AOS con\nestado (crítico)", p1["critico"], INK)]),
                             ("Recursos limitados (pob. 20 × 7500 gens)", [("mezcla\nfija", p2["fija"], LIG), ("AOS sin\nestado (AP)", p2["ap"], ORA), ("AOS con\nestado (crítico)", p2["critico"], INK)])]):
    ax.bar(range(len(bs)), [b[1] for b in bs], 0.62, color=[b[2] for b in bs])
    for x, b in enumerate(bs):
        ax.text(x, b[1] + 0.02, f"{b[1]:.2f}", ha="center", fontsize=14, color=INK)
    ax.axhline(1, color=INK, lw=1.4, ls="--"); ax.set_xticks(range(len(bs))); ax.set_xticklabels([b[0] for b in bs], fontsize=12); ax.set_ylim(0, 1.15)
    ax.set_title(t, fontsize=14, color=INK, fontweight="bold")
axs[0].set_ylabel("peor caso / mezcla afinada"); fig.tight_layout(); fig.savefig(f"{OUT}/peor_celda.png", dpi=200); plt.close(fig)
print("critico de 11 variables, peor celda del camino 2:", round(once, 2))
