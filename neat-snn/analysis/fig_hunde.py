#!/usr/bin/env python3
"""¿Quién se hunde? Cinco métodos en tres malas situaciones y tres robots, en porcentaje del nivel sano (docs/metodologia-aos.md, sección 39, lectura 8). La cuenta es la de «malconf.py hunde» (malconf.casillas): no puede salir distinta.

  python3 analysis/fig_hunde.py [mantiene|estado]      → results/figs_azar100/quien_se_hunde.png   (sin decir cuál, la versión de data/politica/elegida.txt; las casillas que no están completas salen como «pendiente»)
"""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import malconf
EST = sys.argv[1] if len(sys.argv) > 1 else malconf.ELEGIDA(); X, falta = malconf.casillas(malconf.junta(), EST); SIN = [f for f in falta if f.startswith("nivel sano")]
MET = (("neat2002", "Tasas de NEAT 2002"), ("congelar", "No tocar la estructura"), ("uni", "Repartir parejo"), ("ap", "AOS sin estado"), (EST, "AOS con estado simple")); NOM = {"malas": "una mezcla\nmuy mala", "sinborrar": "sin operadores\nque borren", "rala": "red inicial casi\nsin conexiones"}
INK, TXT, BG, ORA, CLA, MED = "#14213D", "#4A5568", "#F7F6F2", "#C4501A", "#DDE4EC", "#EDEFF1"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13, "text.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
F, a = plt.subplots(figsize=(14.6, 6.6)); F.subplots_adjust(left=.165, right=.99, top=.70, bottom=.03); a.set_xlim(0, 9.5); a.set_ylim(-5, 0); a.axis("off")
for j, (r, (nr, *_)) in enumerate(malconf.ROB.items()):
    x0 = j * 3.25; a.text(x0 + 1.5, .86, nr, ha="center", fontsize=16, color=INK, fontweight="bold")
    for k, s in enumerate(malconf.SIT):
        a.text(x0 + k + .5, .12, NOM[s], ha="center", va="bottom", fontsize=11.5, linespacing=1.15)
        for i, (b, _) in enumerate(MET):
            no = (s, b) in malconf.NO_APLICA; hay = (s, r, b) in X and not no; v = X[s, r, b][0] if hay else None      # esos dos no parten de una mezcla sorteada: la reemplazan
            c = BG if not hay else ORA if v < .5 else CLA if v >= .85 else MED
            a.add_patch(plt.Rectangle((x0 + k + .03, -i - .95), .94, .90, facecolor=c, edgecolor="#D3D8DE" if c == BG else "none", lw=1, ls="--" if c == BG else "-"))
            a.text(x0 + k + .5, -i - .5, "no aplica" if no else "pendiente" if not hay else f"{100 * v:.0f} %", ha="center", va="center", fontsize=16 if hay else 11, color=TXT if not hay else "white" if v < .5 else INK, fontweight="bold" if hay and (v < .5 or b == EST) else "normal")
for i, (b, n) in enumerate(MET): a.text(-.12, -i - .5, n, ha="right", va="center", fontsize=14, color=INK, fontweight="bold" if b == EST else "normal")
F.text(.012, .935, "¿Quién se hunde cuando algo queda mal puesto?", fontsize=20, color=INK, fontweight="bold")
F.text(.012, .882, "Rendimiento en porcentaje del que se logra con una configuración sana. En color, los que quedan bajo la mitad.", fontsize=13.5)
F.savefig("results/figs_azar100/quien_se_hunde.png", dpi=130); print(f"results/figs_azar100/quien_se_hunde.png, con {malconf.BR[EST]} ({EST})" + (f". PROVISIONAL, falta: {', '.join(falta)}" if falta else ""))
