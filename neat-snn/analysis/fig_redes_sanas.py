#!/usr/bin/env python3
"""¿Con qué red termina cada corrida? (docs/metodologia-aos.md, sección 60.7).  python3 analysis/fig_redes_sanas.py
Tres clases, medidas en la población final: le falta un sensor sin reemplazo; llena (los tiene y pasa de 32 neuronas ocultas); sana (los tiene y no pasa de 32).
Lee results/red_final_peores10.csv y results/red_final_campanas_viejas.csv (se hacen en mullo con logs/dos_cond_p10.py y logs/dos_cond_viejas.py F1P20 F2P20); escribe redes_sanas.png y redes_sanas_viejas.png en results/figs_azar100/."""
import csv, os, statistics as st; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG, GR = "#14213D", "#4A5568", "#F7F6F2", "#8A93A0"; COL = dict(falta="#B8352A", llena="#E3A32B", sana="#2F6DB5"); NOM = dict(falta="le falta un sensor", llena="llena de neuronas ocultas", sana="sana")
ROB = [("idp", "Doble péndulo", "s"), ("hopper", "Hopper", "m"), ("walker", "Walker2d", "m")]
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "text.color": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.edgecolor": "#C9CDD3", "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
def lee(f):
    F = []
    for l in csv.DictReader(open(f)):
        if l["robot"] == "error": continue
        t, o = float(l["tienen"]), float(l["ocultas"]); F.append(dict(l, e="falta" if t <= .5 else "llena" if o > 32 else "sana", x=float(l["examen"]), b=l["brazo"].split("__")[-1]))
    return F
def metodos():
    F = lee("results/red_final_peores10.csv"); MET = [("fija", "seguir con la mala"), ("uniforme", "repartir parejo"), ("estandar", "NEAT estándar"), ("ap", "AOS sin estado"), ("rlqn", "AOS con estado"), ("optuna", "Optuna")]
    fig, ax = plt.subplots(1, 3, figsize=(16.5, 6.6)); fig.subplots_adjust(left=.135, right=.94, top=.70, bottom=.07, wspace=.34)
    for a, (r, nom, u) in zip(ax, ROB):
        for k, (b, et) in enumerate(MET):
            L = [l for l in F if l["robot"] == r and l["b"] == b]; y = -k; n = len(L)
            if n < 40:
                a.text(1, y, "es repartir parejo" if (r, b) == ("walker", "optuna") else "corriendo o en cola", va="center", ha="left", fontsize=12.5, color=GR, style="italic"); continue
            x0 = 0
            for e in ("falta", "llena", "sana"):
                p = 100 * sum(l["e"] == e for l in L) / n
                if p > 0:
                    a.barh(y, p - .8, left=x0 + .4, height=.62, color=COL[e], lw=0)
                    if p >= 9: a.text(x0 + p / 2, y, f"{p:.0f}", ha="center", va="center", color="white" if e != "llena" else INK, fontsize=13, fontweight="bold")
                x0 += p
            a.text(103, y, f"{st.mean(l['x'] for l in L):.1f} {u}", ha="left", va="center", fontsize=14.5, color=INK, fontweight="bold")
        a.set_xlim(0, 100); a.set_ylim(-len(MET) + .5, .6); a.set_xticks([]); a.spines["bottom"].set_visible(False); a.spines["left"].set_visible(False); a.set_yticks([-k for k in range(len(MET))]); a.set_yticklabels([e for _, e in MET] if r == "idp" else [""] * len(MET), fontsize=14.5, color=INK); a.tick_params(length=0)
        a.set_title(nom, loc="left", fontsize=17, color=INK, fontweight="bold", pad=10)
    fig.text(.012, .935, "El AOS sin estado ayuda donde repartir parejo estropea la red: en el péndulo", fontsize=23, color=INK, fontweight="bold")
    fig.text(.012, .878, "Desde las 10 peores de 100 mezclas, corridas enteras: de cada 100 corridas, con qué red terminan. A la derecha de cada barra, el examen.", fontsize=14.5)
    x = .012
    for e in ("falta", "llena", "sana"): fig.patches.append(plt.Rectangle((x, .808), .013, .026, transform=fig.transFigure, color=COL[e], lw=0)); t = fig.text(x + .019, .821, {"falta": "le falta un sensor que no tiene reemplazo", "llena": "los tiene, pero está llena de neuronas ocultas (más de 32)", "sana": "sana"}[e], fontsize=14, va="center", color=INK); x += .019 + {"falta": .245, "llena": .335, "sana": 0}[e]
    fig.savefig("results/figs_azar100/redes_sanas.png", dpi=110); plt.close(fig)
def viejas():
    F = lee("results/red_final_campanas_viejas.csv"); fig, ax = plt.subplots(1, 3, figsize=(16.5, 6.2)); fig.subplots_adjust(left=.055, right=.985, top=.72, bottom=.13, wspace=.16)
    for a, (r, nom, u) in zip(ax, ROB):
        B = {}
        for l in F:
            if l["robot"] == r: B.setdefault((l["campana"], l["brazo"]), []).append(l)
        P = [(k[1], 100 * sum(l["e"] == "sana" for l in L) / len(L), st.mean(l["x"] for l in L)) for k, L in B.items() if len(L) >= 8]; rng = np.random.default_rng(1); u_ = [p for p in P if p[0].startswith("ucb")]; o = [p for p in P if not p[0].startswith("ucb")]
        jit = lambda n: rng.uniform(-1.3, 1.3, n)
        a.scatter([p[1] for p in o] + jit(len(o)), [p[2] for p in o], s=58, color=COL["sana"], alpha=.62, lw=0); a.scatter([p[1] for p in u_] + jit(len(u_)), [p[2] for p in u_], s=54, facecolor="none", edgecolor=GR, lw=1.6)
        c = np.corrcoef([p[1] for p in o], [p[2] for p in o])[0, 1]; a.set_title(nom, loc="left", fontsize=17, color=INK, fontweight="bold", pad=24); a.text(0, 1.03, f"{len(o)} variantes; correlación {c:.2f}", transform=a.transAxes, fontsize=13.5, color=TXT)
        a.set_xlim(-4, 104); a.set_ylim(0, 45 if r == "idp" else 16); a.set_xticks(range(0, 101, 25)); a.grid(color="#E3E3DE", lw=.8); a.set_axisbelow(True); a.tick_params(length=0); a.set_xlabel("de cada 100 corridas, cuántas terminan con la red sana"); a.set_ylabel(f"examen ({u})")
        if r == "idp": a.annotate("UCB: muchos hijos\nnacen sin mutar", (96, 4), xytext=(66, 11), fontsize=12.5, color=TXT, ha="center", arrowprops=dict(arrowstyle="-", color=GR, lw=1))
        print(r, len(P), "variantes; correlación con todas", round(np.corrcoef([p[1] for p in P], [p[2] for p in P])[0, 1], 2), "; sin UCB", round(c, 2))
    fig.text(.012, .935, "Se repite en las variantes que ya estaban corridas", fontsize=23, color=INK, fontweight="bold"); fig.text(.012, .878, "Cada punto es una forma de elegir operadores (AOS sin estado, con estado o mezcla fija), 10 o 20 corridas enteras de noviembre.", fontsize=14.5)
    fig.savefig("results/figs_azar100/redes_sanas_viejas.png", dpi=110); plt.close(fig)
if __name__ == "__main__": metodos(); viejas()
