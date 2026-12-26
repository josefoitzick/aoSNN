#!/usr/bin/env python3
"""Lectura de las 100 mezclas al azar (docs/metodologia-aos.md, sección 34, «Qué se informa de las 100»).

  python3 analysis/azar100_lectura.py --exportar     en xi: junta los exámenes a media corrida en results/azar100_examenes.csv (sólo biblioteca estándar)
  python3 analysis/azar100_lectura.py [csv]          en el notebook: fracciones corregidas con IC, predicciones y results/figs_azar100/distribucion.png
  python3 analysis/azar100_lectura.py --cotas        el gráfico para explicar: las 100 mezclas, con la afinada por Optuna, la de repartir parejo y, abajo, la red sin evolucionar; results/figs_azar100/cien_mezclas.png

Las medias crudas exageran las colas, así que las fracciones usan medias corregidas con las semillas 801-802, iguales para las 100 mezclas.
Las 4 semillas extra de las 25 peores sólo sirven para elegir las 10; no entran en las fracciones.
En el gráfico --cotas cada punto es el promedio medido, sin corregir: 6 semillas en las 25 peores y 2 en las demás.
"""
import csv, glob, os, re, sys

NOMBRE = {"hopper": "Hopper", "walker": "Walker2d", "idp": "Doble péndulo"}; PUNTOS = {"hopper": 125, "walker": 125, "idp": 187}; UN = {"hopper": "m", "walker": "m", "idp": "s"}; CSV = "results/azar100_examenes.csv"
# predicciones de la sección 34, escritas antes de lanzar (a media corrida; composición de las 10 peores)
PRED10 = {"hopper": "m016 m006 m049 m070 m025 m039 m060 m055 m024 m017", "walker": "m016 m049 m024 m004 m070 m006 m044 m087 m025 m080"}      # el péndulo no tiene predicción por composición


def exportar():
    filas = []
    for d in sorted(glob.glob("runs_cluster/AZ100_*/*/*/s*")):
        m = re.match(r"runs_cluster/AZ100_(\w+?)/[^/]+/([^/]+)/s(\d+)$", d)
        f = f"{d}/generalization_g3750.txt" if os.path.exists(f"{d}/best_genome_g3750.txt") else f"{d}/generalization.txt"
        if not m or not os.path.exists(f) or "test_mean=" not in open(f).read():
            continue
        v = dict(l.strip().split("=", 1) for l in open(f) if "=" in l)
        filas.append((m[1], m[2], int(m[3]), float(v["test_mean"]) / PUNTOS[m[1]]))
    with open(CSV, "w") as f:
        w = csv.writer(f); w.writerow("robot mezcla semilla examen_m".split()); w.writerows((r, k, s, f"{x:.4f}") for r, k, s, x in filas)
    print(f"{len(filas)} exámenes en {CSV}")


if __name__ == "__main__" and "--exportar" in sys.argv:
    exportar(); sys.exit(0)

import numpy as np, pandas as pd


def corrige(X):
    """Medias corregidas de X (mezclas × semillas): encoge hacia la media general para que su dispersión sea la de las mezclas y no la del ruido."""
    n = X.shape[1]; m = X.mean(1); dentro = X.var(1, ddof=1).mean(); entre = max(0.0, m.var(ddof=1) - dentro / n)
    B = np.sqrt(entre / (entre + dentro / n)) if entre > 0 else 0.0
    return m.mean() + B * (m - m.mean()), np.sqrt(entre), np.sqrt(dentro), B


def fracciones(c, ref):
    return np.array([(c >= 0.9 * ref).mean(), (c >= 0.8 * ref).mean(), (c < 0.7 * ref).mean()])


def lee(T, robot, rng, B=20000):
    R = T[(T.robot == robot)]; W = R[R.mezcla.str.fullmatch(r"m\d{3}")].pivot(index="mezcla", columns="semilla", values="examen_m")
    if not {801, 802} <= set(W.columns) or W[[801, 802]].isna().any().any() or len(W) != 100:
        n = int(W.reindex(columns=[801, 802]).notna().sum().sum()); print(f"\n{NOMBRE[robot]}: primera vuelta incompleta ({n} de 200)"); return None
    X = W[[801, 802]].to_numpy(); uni = R[R.mezcla == "uniforme"].examen_m.to_numpy(); opt = R[R.mezcla == "optuna"].examen_m.to_numpy()
    c, entre, dentro, b = corrige(X); f = fracciones(c, uni.mean()); q = []
    for _ in range(B):
        i = rng.integers(0, 100, 100); q.append(fracciones(corrige(X[i])[0], uni[rng.integers(0, len(uni), len(uni))].mean()))
    lo, hi = np.percentile(q, [2.5, 97.5], axis=0)
    print(f"\n===== {NOMBRE[robot]}, a media corrida (3750 generaciones), en {'segundos' if robot == 'idp' else 'metros'}")
    print(f"100 mezclas: media {X.mean():.1f}, mediana corregida {np.median(c):.1f}; desvío entre mezclas {entre:.1f}, entre semillas {dentro:.1f}; corrección B {b:.2f}")
    print(f"uniforme {uni.mean():.1f} (n {len(uni)})" + (f"; Optuna {opt.mean():.1f} (n {len(opt)})" if len(opt) else ""))
    for t, a, l, h in zip(("a menos de 10 % de la uniforme o sobre ella", "a menos de 20 %", "con más de 30 % de pérdida"), f, lo, hi):
        print(f"  {t}: {100 * a:.0f} % de las mezclas, IC 95 % [{100 * l:.0f}, {100 * h:.0f}]")
    print(f"  mezclas corregidas sobre la uniforme: {(c > uni.mean()).sum()}; sobre 1.1 veces la uniforme: {(c > 1.1 * uni.mean()).sum()}")
    ro = opt if len(opt) else uni; q = []      # «¿cualquier cosa es válida?»: cuántas llegan al 80 % de la mezcla de Optuna (en Walker2d, Optuna eligió la uniforme)
    for _ in range(B):
        i = rng.integers(0, 100, 100); q.append((corrige(X[i])[0] >= 0.8 * ro[rng.integers(0, len(ro), len(ro))].mean()).mean())
    lo, hi = np.percentile(q, [2.5, 97.5]); print(f"  llegan al 80 % de {'la de Optuna' if len(opt) else 'la uniforme, que fue lo que eligió Optuna'} (n {len(ro)}): {(c >= 0.8 * ro.mean()).sum()} de 100, IC 95 % [{100 * lo:.0f}, {100 * hi:.0f}]; bajo la mitad: {(c < 0.5 * ro.mean()).sum()}")
    el = m6 = None; p = f"data/rates/azar100_{robot}_peores10.txt"
    if os.path.exists(p):
        el = open(p).read().split(); pre = PRED10.get(robot, "").split(); m6 = W.loc[el, list(range(801, 807))].mean(axis=1)
        print(f"  las 10 elegidas: {' '.join(el)}\n    con sus 6 semillas promedian {m6.mean():.1f} {UN[robot]}" + (f" (se predijo cerca de {4.7 if robot == 'hopper' else 4.9}); {len(set(el) & set(pre))} de 10 estaban en la lista predicha" if pre else ""))
    return dict(c=pd.Series(c, W.index).sort_values(), crudo=W.mean(axis=1).sort_values(), uni=uni, opt=opt, el=el, m6=None if m6 is None else m6.mean())


SIN_EVOLUCIONAR = {"idp": 0.7, "hopper": 0.7, "walker": 0.2}      # examen de la mejor de las 20 redes iniciales, promedio de 40 semillas (801-840; 23 dic 2026, 05:54, corridas de una generación)


def cotas(D, salida):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, TXT, BG, GRIS, ACC, VER = "#14213D", "#4A5568", "#F7F6F2", "#9AA3AF", "#D9661F", "#4F7F6B"
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.labelcolor": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
    fig, axs = plt.subplots(1, len(D), figsize=(7.2 * len(D), 5.0), squeeze=False)
    for ax, (r, d) in zip(axs[0], D.items()):
        c, x = d["crudo"], np.arange(1, 101); el = set(d["el"] or []); mal = np.array([k in el for k in c.index]); u = UN[r]; aba = SIN_EVOLUCIONAR[r]
        ref = [(d["opt"].mean(), "mezcla afinada con Optuna", VER)] if len(d["opt"]) else []; ref.append((d["uni"].mean(), "repartir parejo" + ("" if ref else ", que fue lo que eligió Optuna"), INK)); arr = max(v for v, *_ in ref)
        for v, n, col in ref:                                              # la referencia más alta se rotula a la izquierda sobre su línea; la otra, a la derecha y debajo, donde no hay puntos
            ax.axhline(v, color=col, lw=2, ls=(0, (5, 3))); alta = v == arr; ax.text(1 if alta else 101, v, f"{n}: {v:.1f} {u}", va="bottom" if alta else "top", ha="left" if alta else "right", color=col, fontsize=14, zorder=6)
        ax.axhline(aba, color=TXT, lw=1.6, ls=(0, (5, 3))); ax.text(101, aba, f"red sin evolucionar: {aba:.1f} {u}", va="bottom", ha="right", color=TXT, fontsize=13)
        ax.scatter(x[~mal], c[~mal], s=40, color=GRIS, edgecolor=BG, lw=0.8, zorder=3)
        if mal.any(): ax.scatter(x[mal], c[mal], s=62, color=ACC, edgecolor=BG, lw=0.8, zorder=4); ax.annotate(f"las 10 peores: {d['m6']:.1f} {u}", (5.5, c.iloc[5]), (2, c[mal].max() + .24 * arr if c[mal].max() < .25 * arr else .45 * c[mal].min()), fontsize=14.5, color=ACC, fontweight="bold", arrowprops=dict(arrowstyle="-", color=ACC, lw=1.2, shrinkB=6))
        ax.set_ylim(0, max(arr, c.max()) * 1.13); ax.set_xlim(-1, 102); ax.set_xticks([1, 25, 50, 75, 100]); ax.grid(axis="y", color="#E3E3DE", lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
        ax.set_title(NOMBRE[r], loc="left", fontsize=17, color=INK, fontweight="bold"); ax.set_xlabel("100 mezclas de operadores al azar, de peor a mejor"); ax.set_ylabel("segundos en pie (de 50)" if r == "idp" else "metros recorridos")
    fig.tight_layout(w_pad=2.5); os.makedirs(os.path.dirname(salida), exist_ok=True); fig.savefig(salida, dpi=140); print(f"\n{salida}")


def figura(D, salida):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, TXT, BG, GRIS, ACC = "#14213D", "#4A5568", "#F7F6F2", "#9AA3AF", "#D9661F"
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13, "axes.edgecolor": "#C9CDD3", "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT,
                         "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
    fig, axs = plt.subplots(1, len(D), figsize=(6.4 * len(D), 4.8), squeeze=False)
    for ax, (r, d) in zip(axs[0], D.items()):
        c, x = d["c"], np.arange(1, 101); el = set(d["el"] or c.index[:10]); mal = np.array([k in el for k in c.index]); u = d["uni"].mean()
        ax.axhspan(0.9 * u, 1.1 * u, color=INK, alpha=0.06, lw=0)
        ax.axhline(u, color=INK, lw=1.6, ls=(0, (4, 3)))
        ax.scatter(x[~mal], c[~mal], s=34, color=GRIS, edgecolor=BG, lw=0.8, zorder=3); ax.scatter(x[mal], c[mal], s=46, color=ACC, edgecolor=BG, lw=0.8, zorder=4)
        ax.set_ylim(0, None); ax.set_xlim(-1, 102); ax.set_xticks([1, 25, 50, 75, 100]); ax.grid(axis="y", color="#E3E3DE", lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
        ax.set_title(NOMBRE[r], loc="left", fontsize=15, color=INK, fontweight="bold"); ax.set_xlabel("mezclas al azar, de peor a mejor")
        ax.text(1, 1.1 * u, f"uniforme {u:.1f} {UN[r]} (franja: ±10 %)", va="bottom", ha="left", fontsize=12, color=INK)
        ax.text(x[mal].max() + 3, c[mal].min(), "las 10 peores", va="center", ha="left", fontsize=12, color=INK)
        ax.set_ylabel("segundos de pie en el examen" if r == "idp" else "distancia en el examen (m)")
    fig.tight_layout(w_pad=2.5); os.makedirs(os.path.dirname(salida), exist_ok=True); fig.savefig(salida, dpi=170); print(f"\n{salida}")


if __name__ == "__main__":
    f = next((a for a in sys.argv[1:] if a.endswith(".csv")), CSV); T = pd.read_csv(f)
    D = {r: d for i, r in enumerate(("idp", "hopper", "walker")) if (d := lee(T, r, np.random.default_rng([20261222, i])))}; D = {r: D[r] for r in ("idp", "hopper", "walker") if r in D}
    if D and "--cotas" in sys.argv: cotas(D, os.environ.get("SALIDA", "results/figs_azar100/cien_mezclas.png"))
    elif D: figura(D, os.environ.get("SALIDA", "results/figs_azar100/distribucion.png"))
