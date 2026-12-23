#!/usr/bin/env python3
"""Por qué un rescate necesita mirar la red (docs/notes/autoresearch-aos.md, 23 dic 2026): tamaño de la red en el tiempo desde una población dañada, con mezclas fijas y con el AOS con estado.

  python3 analysis/fig_rescate.py exportar      en mullo: results/rescate_forma.csv, medianas de las semillas cada 25 generaciones (sólo tamaños; biblioteca estándar)
  python3 analysis/fig_rescate.py [csv]         en el notebook: results/figs_azar100/rescate_forma.png
"""
import csv, glob, os, re, statistics as st, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); INI = {"idp": (20, 36), "hopper": (28, 132), "walker": (46, 408)}; CSV = "results/rescate_forma.csv"
if sys.argv[1:2] == ["exportar"]:
    D = {}
    for f in sorted(glob.glob("runs_cluster/AR_H6_*_*/*/*/s*/gen.csv")):
        m = re.match(r"runs_cluster/AR_H6_(sana|inflada|pelada)_(\w+)/[^/]+/(\w+)/s(\d+)/", f); L = open(f).read().split("\n"); h = L[0].split(","); a, b = h.index("mean_neurons"), h.index("mean_conns")
        if not os.path.exists(os.path.dirname(f) + "/best_genome.txt"): continue                                    # sólo corridas terminadas
        for l in L[1:]:
            c = l.split(",")
            if len(c) > b and int(c[0]) >= 1875 and int(c[0]) % 25 == 0: D.setdefault((m[2], m[1], m[3], int(c[0])), []).append((float(c[a]), float(c[b])))
    with open(CSV, "w") as f:
        w = csv.writer(f); w.writerow("robot red brazo gen n neuronas conexiones".split())
        for (r, t, b, g), v in sorted(D.items()): w.writerow([r, t, b, g, len(v), f"{st.median(x for x, _ in v) / INI[r][0]:.3f}", f"{st.median(x for _, x in v) / INI[r][1]:.3f}"])
    print(f"{len(D)} filas en {CSV}"); sys.exit()
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
F = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else CSV))); INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9C6BC", "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
ROB = [r for r in ("idp", "hopper", "walker") if any(l["robot"] == r and l["brazo"] in ("podar", "crecer") and int(l["n"]) >= 6 for l in F)]; NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}
BR = {"podar": ("mezcla que borra", "#2A7F8E", 2.2), "crecer": ("mezcla que agrega", "#D9661F", 2.2), "uniforme": ("uniforme", "#8A8F99", 2.2), "rescate": ("AOS con estado", INK, 4)}
fig, axs = plt.subplots(2, len(ROB), figsize=(4.7 * len(ROB) + 1.2, 8.6), sharex=True, sharey="row", squeeze=False)
for i, (t, col, cual, tit) in enumerate((("inflada", "neuronas", 0, "Red inflada: neuronas"), ("pelada", "conexiones", 1, "Red pelada: conexiones"))):
    for j, r in enumerate(ROB):
        ax = axs[i, j]; lo, hi = ((.9, 1.5) if i == 0 else (2 / 3, 1.5)); ax.axhspan(lo, hi, color="#DDEBD9", lw=0, zorder=0); ax.set_yscale("log"); ax.set_xlim(1875, 3750); ax.grid(axis="y", color="#E3E1DA", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
        for b, (n, c, w) in BR.items():
            S = sorted((int(l["gen"]), float(l[col])) for l in F if l["robot"] == r and l["red"] == t and l["brazo"] == b and int(l["n"]) >= 6)
            if S: ax.plot(*zip(*S), color=c, lw=w, solid_capstyle="round", zorder=4 if b == "rescate" else 3)
        ax.yaxis.set_minor_locator(NullLocator()); ax.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20] if i == 0 else [.02, .05, .1, .25, .5, 1, 2, 5, 10])); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",") + "×")); ax.xaxis.set_major_locator(FixedLocator([1875, 2500, 3125, 3750]))
        if i == 0: ax.set_title(NOM[r], color=INK, fontsize=18, loc="left", pad=30)
        ax.text(0, 1.025, tit, transform=ax.transAxes, color=INK, fontsize=14)
        if i == 1: ax.set_xlabel("generación")
axs[0, 0].text(3720, 1.17, "en forma", ha="right", va="center", color="#4E7A47", fontsize=12.5)
L = plt.Line2D; fig.legend([L([], [], color=c, lw=w) for _, c, w in BR.values()], [n for n, _, _ in BR.values()], loc="upper center", ncol=4, frameon=False, fontsize=14.5, handlelength=1.6)
fig.supylabel("tamaño de la red (veces el inicial)", fontsize=14, color=TXT, x=.012); fig.tight_layout(rect=(.02, 0, 1, .945)); s = f"{os.environ.get('SALIDA', 'results/figs_azar100')}/rescate_forma.png"; fig.savefig(s, dpi=130); print(s, {(l["robot"], l["red"], l["brazo"]): l["n"] for l in F if l["gen"] == "2500"})
