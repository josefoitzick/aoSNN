#!/usr/bin/env python3
"""¿Qué les falta a las corridas del péndulo que fracasan? (docs/metodologia-aos.md, sección 60.5, punto 9).  python3 analysis/fig_tres_sensores.py
Las tres señales: seno del segundo ángulo y velocidad de giro de las dos barras, cada una en sus dos sentidos (seis de las 18 entradas). «Conserva las tres» = las seis llegan directo a algún motor, por una conexión encendida y con peso.
Izquierda: las cien mezclas al azar (380 redes, media corrida). Derecha: las 10 peores, por método (corridas enteras). Lee las redes traídas de mullo; escribe results/tres_sensores.csv y results/figs_azar100/tres_sensores.png. Con el CSV hecho y sin las redes, sólo dibuja."""
import csv, glob, os, re, sys, statistics as st; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "logs/trabajo/entradas/replica/traidas/mullo"; S = "results/tres_sensores.csv"; VIT = {4, 5, 12, 13, 14, 15}
MET = [("mala", "mezcla mala", "AR_P10_idp_idp/mjidp/*__fija/s*", "#B4BAC3"), ("parejo", "repartir parejo", "AR_P10_idp_idp/mjidp/*__uniforme/s*", "#5A6675"), ("estandar", "NEAT estándar", "AR_P10ref_idp_idp/mjidp/estandar/s*", "#8E97A3"), ("ap", "AOS sin estado (AP)", "AR_P10ap_idp_idp/mjidp/*__ap/s*", "#D9661F"), ("ql", "AOS con estado (Q-learning)", "AR_P10rlqn_idp_idp/mjidp/*__rlqn/s*", "#1F5FA8"), ("optuna", "Optuna", "AR_P10ref_idp_idp/mjidp/optuna/s*", "#4F7F6B")]
if os.path.isdir(R):
    sys.path.insert(0, "logs/trabajo/entradas"); from sensores import red
    F = []
    for m, _, p, _ in [("cien", "", "AZ100_idp/mjidp/*/s*", "")] + MET:
        for d in sorted(glob.glob(f"{R}/{p}")):
            try: ex = float(re.search(r"test_mean=(\S+)", open(d + "/generalization.txt").read())[1]) / 187; N, C, _ = red(d + "/best_genome.txt")
            except (OSError, TypeError): continue
            con = {a for a, b in C if N[a] == 0 and N[b] == 2}; F.append(dict(conjunto=m, corrida="/".join(d.split("/")[-2:]), examen=round(ex, 2), tiene=int(VIT <= con), sin_motor=18 - len(con), ocultas=sum(N[i] == 1 for i in N)))
    with open(S, "w") as o: w = csv.DictWriter(o, F[0].keys()); w.writeheader(); w.writerows(F)
F = [dict(f, examen=float(f["examen"]), tiene=int(f["tiene"])) for f in csv.DictReader(open(S))]
INK, TXT, BG, SI, NO = "#14213D", "#4A5568", "#F7F6F2", "#5A6675", "#C0392B"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "text.color": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.edgecolor": "#C9CDD3", "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
fig, (a, b) = plt.subplots(1, 2, figsize=(15.5, 7.2), gridspec_kw=dict(width_ratios=(1, 1.25))); fig.subplots_adjust(left=.06, right=.975, top=.70, bottom=.12, wspace=.17); rng = np.random.default_rng(3)
for x, t, col, et in ((0, 1, SI, "conserva los tres\nsensores"), (1, 0, NO, "perdió alguno")):
    v = [f["examen"] for f in F if f["conjunto"] == "cien" and f["tiene"] == t]; a.scatter(x + rng.uniform(-.28, .28, len(v)), v, s=26, color=col, alpha=.45, lw=0); m = st.mean(v); a.plot([x - .36, x + .36], [m, m], color=INK, lw=3); a.text(x + .39, m, f"{m:.0f} s", va="center", fontsize=17, color=INK, fontweight="bold")
    a.text(x, -4.2, et.replace("\n", " "), ha="center", va="top", fontsize=15, color=INK); a.text(x, 49.6, f"{len(v)} redes\nfracasan {100 * sum(y < 18.2 for y in v) / len(v):.0f} de cada 100", ha="center", va="bottom", fontsize=13, color=TXT, linespacing=1.15)
a.axhline(18.2, color="#B4BAC3", lw=1.4, ls=(0, (5, 3)), zorder=0); a.text(1.62, 18.8, "fracasa: menos de 18 s", ha="right", va="bottom", fontsize=12, color=TXT); a.set_xlim(-.5, 1.62); a.set_ylim(0, 50); a.set_xticks([]); a.set_ylabel("segundos en pie (de 50)"); a.set_title("Cien mezclas al azar", loc="left", fontsize=17, color=INK, fontweight="bold", pad=46)
P = {m: (100 * st.mean(f["tiene"] for f in F if f["conjunto"] == m), st.mean(f["examen"] for f in F if f["conjunto"] == m), sum(f["conjunto"] == m for f in F)) for m, *_ in MET}
OFF = dict(mala=(12, -2, "left"), parejo=(12, -14, "left"), estandar=(-12, -16, "right"), ap=(-14, -2, "right"), ql=(-14, 13, "right"), optuna=(6, -27, "right"))
for m, et, _, col in MET: x, y, n = P[m]; b.scatter([x], [y], s=190, color=col, edgecolor=BG, lw=1.6, zorder=3, clip_on=False); dx, dy, ha = OFF[m]; b.annotate(f"{et}, {y:.0f} s", (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=14.5, color=INK)
b.set_xlim(0, 101.5); b.set_ylim(0, 50); b.set_xticks(range(0, 101, 25)); b.set_xticklabels([f"{x} %" for x in range(0, 101, 25)]); b.grid(color="#E3E3DE", lw=.8); b.set_axisbelow(True); b.tick_params(length=0); b.set_xlabel("redes que conservan los tres sensores"); b.set_ylabel("segundos en pie, promedio"); b.set_title("Desde las 10 peores mezclas, por método", loc="left", fontsize=17, color=INK, fontweight="bold", pad=46)
fig.text(.012, .935, "El péndulo se cae cuando la red pierde uno de tres sensores", fontsize=23, color=INK, fontweight="bold"); fig.text(.012, .875, "Los tres: el ángulo entre las dos barras y la velocidad de giro de cada una. Cada punto de la izquierda es una red.", fontsize=14.5, color=TXT)
fig.savefig("results/figs_azar100/tres_sensores.png", dpi=110); [print(m, *(round(x, 1) for x in P[m])) for m in P]
