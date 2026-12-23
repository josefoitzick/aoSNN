#!/usr/bin/env python3
"""¿Quién se hunde? Cinco métodos en tres malas situaciones y tres robots, en porcentaje del nivel sano (docs/metodologia-aos.md, sección 39, lectura 8). Usa los mismos datos y la misma cuenta que «malconf.py hunde».

  python3 analysis/fig_hunde.py [mantiene|estado]      → results/figs_azar100/quien_se_hunde.png   (las casillas sin correr salen como «pendiente»)
"""
import glob, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import malconf
from peores10 import carga, med
EST = sys.argv[1] if len(sys.argv) > 1 else "mantiene"; S, _ = malconf.sano(); X = {}
for l in malconf.junta(): X.setdefault((l["condicion"], l["robot"], l["brazo"]), []).append(float(l["examen"]) / S[l["robot"]])
X = {k: float(np.mean(v)) for k, v in X.items()}
for r, D in carga(sorted(glob.glob("results/peores10_*.csv"))).items():
    ref = med(D["uniforme"]) if r == "walker" else med(D["optuna"]) if "optuna" in D else None
    if ref: X.update({("malas", r, b): med(D[q]) / ref for q, b in (("uniforme", "uni"), ("ap", "ap"), ("simple", "estado"), ("mantiene", "mantiene")) if q in D})
MET = (("neat2002", "Tasas de NEAT 2002"), ("congelar", "No tocar la estructura"), ("uni", "Repartir parejo"), ("ap", "AOS sin estado"), (EST, "AOS con estado simple")); SIT = (("malas", "una mezcla\nmuy mala"), ("sinborrar", "sin operadores\nque borren"), ("rala", "red inicial casi\nsin conexiones"))
INK, TXT, BG, ORA, CLA, MED = "#14213D", "#4A5568", "#F7F6F2", "#C4501A", "#DDE4EC", "#EDEFF1"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13, "text.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
F, a = plt.subplots(figsize=(14.6, 6.6)); F.subplots_adjust(left=.165, right=.99, top=.70, bottom=.03); a.set_xlim(0, 9.5); a.set_ylim(-5, 0); a.axis("off")
for j, (r, (nr, *_)) in enumerate(malconf.ROB.items()):
    x0 = j * 3.25; a.text(x0 + 1.5, .86, nr, ha="center", fontsize=16, color=INK, fontweight="bold")
    for k, (s, ns) in enumerate(SIT):
        a.text(x0 + k + .5, .12, ns, ha="center", va="bottom", fontsize=11.5, linespacing=1.15)
        for i, (b, _) in enumerate(MET):
            v = X.get((s, r, b)); no = s == "malas" and b in ("neat2002", "congelar"); hay = any(q[1] == r and q[0] == s for q in X)      # esos dos no parten de una mezcla sorteada: la reemplazan
            c = BG if no or not hay else ORA if v < .5 else CLA if v >= .85 else MED
            a.add_patch(plt.Rectangle((x0 + k + .03, -i - .95), .94, .90, facecolor=c, edgecolor="#D3D8DE" if c == BG else "none", lw=1, ls="--" if c == BG else "-"))
            a.text(x0 + k + .5, -i - .5, "no aplica" if no else "pendiente" if not hay else f"{100 * v:.0f} %", ha="center", va="center", fontsize=11 if no or not hay else 16, color=TXT if no or not hay else "white" if v < .5 else INK, fontweight="bold" if hay and not no and (v < .5 or b == EST) else "normal")
for i, (b, n) in enumerate(MET): a.text(-.12, -i - .5, n, ha="right", va="center", fontsize=14, color=INK, fontweight="bold" if b == EST else "normal")
F.text(.012, .935, "¿Quién se hunde cuando algo queda mal puesto?", fontsize=20, color=INK, fontweight="bold")
F.text(.012, .882, "Rendimiento en porcentaje del que se logra con una configuración sana. En color, los que quedan bajo la mitad.", fontsize=13.5)
F.savefig("results/figs_azar100/quien_se_hunde.png", dpi=130); print("results/figs_azar100/quien_se_hunde.png")
