#!/usr/bin/env python3
"""¿Cuántos sensores quedan sin conexión a ningún motor? (docs/metodologia-aos.md, sección 60.5).  python3 analysis/fig_sensores_perdidos.py
Redes finales desde las 10 peores mezclas de cada robot (corridas enteras, 50 por barra): mezcla mala, repartir parejo y AOS sin estado (AP). Conexión directa encendida y con peso. Lee las redes traídas de mullo
(logs/trabajo/entradas/replica/traidas/mullo). Escribe results/sensores_perdidos.csv y results/figs_azar100/sensores_perdidos.png. Con el CSV hecho y sin las redes, sólo dibuja."""
import os, sys, glob, re, csv, statistics as st; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "logs/trabajo/entradas/replica/traidas/mullo"; S = "results/sensores_perdidos.csv"
ROB = [("idp", "mjidp", "Doble péndulo", 187, "s", 2), ("hopper", "mjhopper_h0", "Hopper", 125, "m", 6), ("walker", "mjwalker_h0", "Walker2d", 125, "m", 12)]; BR = [("mala", "mezcla mala", "AR_P10_{r}_{r}", "fija"), ("parejo", "repartir parejo", "AR_P10*_{r}_{r}", "uniforme"), ("ap", "AOS sin estado", "AR_P10ap_{r}_{r}", "ap")]
if os.path.isdir(R):
    sys.path.insert(0, "logs/trabajo/entradas"); from sensores import red
    F = []
    for r, e, nom, div, u, mot in ROB:
        for b, _, camp, br in BR:
            X = []
            for d in glob.glob(f"{R}/{camp.format(r=r)}/{e}/*__{br}/s*"):
                try: ex = float(re.search(r"test_mean=(\S+)", open(d + "/generalization.txt").read())[1]) / div; N, C, _ = red(d + "/best_genome.txt")
                except (OSError, TypeError): continue
                I = [i for i in N if N[i] == 0]; D = {(p, q) for p, q in C if N[p] == 0 and N[q] == 2}; X.append((1 - len({p for p, _ in D}) / len(I), (1 - len(D) / len(I) / mot) ** mot, ex))
            F.append(dict(robot=r, metodo=b, redes=len(X), perdidos=round(100 * st.mean(x[0] for x in X), 1), cuenta=round(100 * st.mean(x[1] for x in X), 1), examen=round(st.mean(x[2] for x in X), 2)))
    with open(S, "w") as o: w = csv.DictWriter(o, F[0].keys()); w.writeheader(); w.writerows(F)
F = {(f["robot"], f["metodo"]): f for f in csv.DictReader(open(S))}
INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; COL = dict(mala="#B4BAC3", parejo="#5A6675", ap="#D9661F")
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "text.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
fig, ax = plt.subplots(1, 3, figsize=(15.5, 4.9)); fig.subplots_adjust(left=.115, right=.985, top=.66, bottom=.06, wspace=.10)
for a, (r, _, nom, _, u, mot) in zip(ax, ROB):
    for y, (b, et, *_) in enumerate(BR):
        f = F[r, b]; v = float(f["perdidos"]); a.barh(-y, max(v, .6), height=.56, color=COL[b], lw=0); a.text(v + 2.2, -y, f"{v:.0f} %", va="center", fontsize=17, color=INK, fontweight="bold"); a.text(v + (17 if v >= 9.5 else 13.5), -y, f"{float(f['examen']):.1f} {u}", va="center", fontsize=14, color=TXT)
        if r == "idp": a.text(-2.5, -y, et, ha="right", va="center", fontsize=14.5, color=INK)
    a.set_xlim(0, 100); a.set_ylim(-2.55, .55); a.axis("off"); a.plot([0, 0], [-2.45, .45], color="#C9CDD3", lw=1.2)
    a.text(0, 1.16, nom, transform=a.transAxes, fontsize=18, color=INK, fontweight="bold"); a.text(0, 1.055, f"cada sensor llega a {mot} neuronas de motor", transform=a.transAxes, fontsize=13.5, color=TXT)
fig.text(.012, .925, "Una mala mezcla le quita al péndulo dos de cada tres sensores", fontsize=22, color=INK, fontweight="bold"); fig.text(.012, .855, "Sensores que terminan sin conexión a ningún motor, y al lado cuánto rinde la red. Desde las 10 peores mezclas, 50 redes por barra.", fontsize=14.5, color=TXT)
fig.savefig("results/figs_azar100/sensores_perdidos.png", dpi=120); [print(*f.values()) for f in F.values()]
