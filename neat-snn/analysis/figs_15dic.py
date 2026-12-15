"""Graficos de la presentacion del 15 de diciembre (resultado final).

Lee la salida de los lectores (texto) y escribe PNG en results/figs_15dic/.
Uso (desde neat-snn/):
  ~/neat-venv/bin/python analysis/f2_crit_lectura.py    > /tmp/c2.txt
  ~/neat-venv/bin/python analysis/f2_crit_c1_lectura.py > /tmp/c1.txt
  ~/neat-venv/bin/python analysis/f1_tabla_ap.py        > /tmp/ap.txt
  ~/neat-venv/bin/python analysis/figs_15dic.py /tmp/c2.txt /tmp/c1.txt /tmp/ap.txt results/figs_15dic
"""
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"
LIG = "#A7AEB8"; ORA = "#D9661F"; BLU = "#2F6FB0"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 15, "axes.edgecolor": TXT,
                     "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG,
                     "savefig.facecolor": BG, "text.color": TXT})
c2f, c1f, apf, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}
UNI = {"idp": "s de 50", "hopper": "m en 8 s", "walker": "m en 8 s"}
PART = {"uni": "1/11", "opt": "Optuna", "a1": "aleat. 1", "a3": "aleat. 3", "a5": "aleat. 5"}
NUM = r"[-+]?\d+\.\d+"


def save(fig, name):
    fig.tight_layout(); fig.savefig(f"{out}/{name}.png", dpi=200); plt.close(fig)


def barras(ax, grupos, series, colores, top, ref=None, reftxt=""):
    """grupos: etiquetas; series: lista de listas (una por color)."""
    k = len(series); w = 0.8 / k
    for i, (vals, c) in enumerate(zip(series, colores)):
        xs = [g - 0.4 + w * (i + 0.5) for g in range(len(grupos))]
        ax.bar(xs, vals, w * 0.92, color=c)
        for x, v in zip(xs, vals):
            if top >= 40: ax.text(x, v + top * 0.012, f"{v:.0f}", ha="center", fontsize=10.5, color=INK)
            else: ax.text(x, v + top * 0.015, f"{v:.1f}", ha="center", va="bottom", fontsize=10, color=INK, rotation=90)
    if ref is not None:
        ax.axhline(ref, color=INK, lw=1.6, ls="--")
    ax.set_ylim(0, top); ax.set_xticks(range(len(grupos))); ax.set_xticklabels(grupos, fontsize=11.5)
    ax.tick_params(axis="y", labelsize=11)


# ---------- 1) fase 0, camino 2: caso 1 contra caso 2 ----------
fig, axs = plt.subplots(1, 3, figsize=(10.4, 4.6))
rows = [("Doble péndulo", "s de 50", 14.1, 38.3, 50, "×2.71"), ("Hopper", "m en 8 s", 12.8, 13.0, 18, "×1.02"),
        ("Walker2d", "m en 8 s", 12.5, 12.5, 18, "caso 2 = caso 1")]
for ax, (n, u, a, b, top, r) in zip(axs, rows):
    ax.bar([0, 1], [a, b], 0.62, color=[BLU, ORA])
    for x, v in zip([0, 1], [a, b]): ax.text(x, v + top * 0.02, f"{v:.1f}", ha="center", fontsize=13, color=INK)
    ax.set_ylim(0, top); ax.set_xticks([0, 1]); ax.set_xticklabels(["caso 1\n1/11", "caso 2\nOptuna"], fontsize=12)
    ax.set_title(n, fontsize=15, color=INK, fontweight="bold"); ax.set_ylabel(u, fontsize=12)
    ax.text(0.5, 0.97, r, transform=ax.transAxes, ha="center", va="top", fontsize=14, color=INK)
    ax.tick_params(axis="y", labelsize=11)
save(fig, "casos_c2")


# ---------- lectura de las tablas del critico ----------
def lee_c2(path):
    """{robot: {"caso2": x, partida: (fija, sinestado, critico)}} de la primera seccion."""
    d, rob = {}, None
    for ln in open(path, encoding="utf-8"):
        if ln.startswith("Seccion"): break
        m = re.match(r"(idp|hopper|walker): caso 1 .*? (%s) [sm] .*caso 2 (%s)" % (NUM, NUM), ln)
        if m: rob = m.group(1); d[rob] = {"caso1": float(m.group(2)), "caso2": float(m.group(3))}; continue
        m = re.match(r"\s+(uni|opt|a1|a3|a5)\s+(%s) n\d+\s+(%s) n\d+\s+(%s) n\d+" % (NUM, NUM, NUM), ln)
        if m and rob: d[rob][m.group(1)] = tuple(float(m.group(i)) for i in (2, 3, 4))
    return d


def lee_crit4(path):
    d, rob, on = {}, None, False
    for ln in open(path, encoding="utf-8"):
        if ln.startswith("Seccion 31"): on = True; continue
        if not on: continue
        if ln.strip() in NOM: rob = ln.strip(); d[rob] = {}; continue
        m = re.match(r"\s+(uni|opt|a1|a3|a5)\s+(%s) n\d+\s+(%s) n\d+" % (NUM, NUM), ln)
        if m and rob: d[rob][m.group(1)] = (float(m.group(2)), float(m.group(3)))
    return d


def lee_c1(path):
    d, rob = {}, None
    for ln in open(path, encoding="utf-8"):
        m = re.match(r"== (\w+) \(camino 1; caso 1 = (%s) [sm]; caso 2 = (%s)" % (NUM, NUM), ln)
        if m: rob = m.group(1); d[rob] = {"caso1": float(m.group(2)), "caso2": float(m.group(3))}; continue
        m = re.match(r"(uni|opt|a1|a3|a5)\s+(%s)\s+(%s)\s+(%s)" % (NUM, NUM, NUM), ln)
        if m and rob: d[rob][m.group(1)] = tuple(float(m.group(i)) for i in (2, 3, 4))
    return d


C2, C4, C1 = lee_c2(c2f), lee_crit4(c2f), lee_c1(c1f)


def fig_critico(D, name, extra=None):
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 5.0))
    for ax, rob in zip(axs, ["idp", "hopper", "walker"]):
        ps = [p for p in PART if p in D[rob]]
        ser = [[D[rob][p][i] for p in ps] for i in range(3)]
        cols = [LIG, BLU, ORA]
        if extra:
            ser.append([extra[rob][p][1] for p in ps]); cols.append(INK)
        top = 50 if rob == "idp" else 19
        barras(ax, [PART[p] for p in ps], ser, cols, top, D[rob]["caso2"], f"caso 2: {D[rob]['caso2']:.1f}")
        u = "s" if rob == "idp" else "m"
        ax.set_title(f"{NOM[rob]}  (línea: caso 2 = {D[rob]['caso2']:.1f} {u})", fontsize=15, color=INK, fontweight="bold")
        ax.set_ylabel(UNI[rob], fontsize=12); ax.set_xlabel("mezcla de partida", fontsize=12)
    noms = ["mezcla fija", "AOS sin estado", "crítico (11 variables)", "crítico (4 variables)"] if extra else ["mezcla fija", "AOS sin estado", "crítico (4 variables)"]
    cs = [LIG, BLU, ORA, INK] if extra else [LIG, BLU, ORA]
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in cs], noms, loc="lower center", ncol=len(noms), frameon=False, fontsize=13)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(f"{out}/{name}.png", dpi=200); plt.close(fig)


fig_critico(C2, "critico_c2", C4)   # fija, sin estado, critico de 11, critico de 4
fig_critico(C1, "critico_c1")       # fija, sin estado, critico de 4


# ---------- tabla con AP ----------
def lee_ap(path):
    d, cam, rob = {}, None, None
    for ln in open(path, encoding="utf-8"):
        m = re.match(r"===== CAMINO (\d)", ln)
        if m: cam = int(m.group(1)); continue
        m = re.match(r"== (\w+) \(", ln)
        if m: rob = m.group(1); d[(cam, rob)] = {}; continue
        m = re.match(r"(caso 1 \(1/11\)|caso 2 \(Optuna\)|caso 3 alea\d)\s+(\S+)\s+(\S+)\s+(\S+)\s+(.*)", ln)
        if not m or rob is None: continue
        key = m.group(1); f = lambda s: None if s == "—" else float(s)
        rs = re.findall(r"×(%s) \[(%s), (%s)\]" % (NUM, NUM, NUM), m.group(5))
        d[(cam, rob)][key] = {"fija": f(m.group(2)), "ap": f(m.group(3)), "mw": f(m.group(4)),
                              "ap_ref": tuple(map(float, rs[1])) if len(rs) > 1 else None}
    return d


AP = lee_ap(apf)
KEYS = ["caso 1 (1/11)", "caso 2 (Optuna)"] + [f"caso 3 alea{k}" for k in range(1, 6)]
LAB = ["1/11", "Optuna", "aleat. 1", "aleat. 2", "aleat. 3", "aleat. 4", "aleat. 5"]
fig, axs = plt.subplots(1, 3, figsize=(15.5, 5.6), sharey=True)
for ax, rob in zip(axs, ["idp", "hopper", "walker"]):
    for cam, c, dy in [(1, BLU, 0.17), (2, ORA, -0.17)]:
        for i, k in enumerate(KEYS):
            r = AP[(cam, rob)].get(k, {}).get("ap_ref")
            if not r: continue
            y = len(KEYS) - 1 - i + dy
            ax.plot([r[1], r[2]], [y, y], color=c, lw=3, solid_capstyle="round")
            ax.plot(r[0], y, "o", color=c, ms=9, mec=BG, mew=1.5)
    ax.axvline(1, color=INK, lw=1.4, ls="--")
    ax.set_xlim(0.4, 1.35); ax.set_yticks(range(len(KEYS))); ax.set_yticklabels(LAB[::-1], fontsize=13)
    ax.set_title(NOM[rob], fontsize=16, color=INK, fontweight="bold")
    ax.set_xlabel("AOS sin estado (AP) / mejor mezcla fija (caso 2)", fontsize=12)
axs[0].set_ylabel("mezcla de partida", fontsize=13)
h = [plt.Line2D([], [], color=c, lw=3, marker="o") for c in (BLU, ORA)]
fig.legend(h, ["recursos amplios (pob. 150)", "recursos limitados (pob. 20)"], loc="lower center", ncol=2, frameon=False, fontsize=13)
fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(f"{out}/ap_tabla.png", dpi=200); plt.close(fig)

# ---------- rescates desde mezclas aleatorias (camino 2, pendulo) ----------
fig, ax = plt.subplots(figsize=(9.6, 5.0))
d = AP[(2, "idp")]
ks = [f"caso 3 alea{k}" for k in range(1, 6)]
barras(ax, [f"aleatoria {k}" for k in range(1, 6)],
       [[d[k]["fija"] for k in ks], [d[k]["mw"] for k in ks], [d[k]["ap"] for k in ks]], [LIG, BLU, ORA], 50,
       d["caso 2 (Optuna)"]["fija"], "")
ax.text(4.45, d["caso 2 (Optuna)"]["fija"] + 5.2, f"caso 2 (Optuna): {d['caso 2 (Optuna)']['fija']:.1f} s", ha="right", fontsize=12, color=INK)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (LIG, BLU, ORA)], ["mezcla fija", "AOS con ancla (MW)", "AOS sin ancla (AP)"], frameon=False, fontsize=12, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.12))
ax.set_ylabel("examen (s de 50)")
save(fig, "rescate")

# ---------- resultado final: peor celda contra el caso 2 ----------
def peor(D, idx):
    return min(D[r][p][idx] / D[r]["caso2"] for r in D for p in PART if p in D[r])


fig, axs = plt.subplots(1, 2, figsize=(11.5, 4.9), sharey=True)
datos = [("Recursos amplios (pob. 150 × 1000 gens)", [("mezcla\nfija", 0.49, LIG), ("AOS sin\nestado", 0.92, BLU), ("crítico\n(4 var.)", 0.84, ORA)]),
         ("Recursos limitados (pob. 20 × 7500 gens)", [("mezcla\nfija", peor(C2, 0), LIG), ("AOS sin\nestado", 0.58, BLU),
                                                      ("crítico\n(11 var.)", 0.79, ORA), ("crítico\n(4 var.)", 0.90, INK)])]
for ax, (t, bs) in zip(axs, datos):
    ax.bar(range(len(bs)), [b[1] for b in bs], 0.62, color=[b[2] for b in bs])
    for x, b in enumerate(bs): ax.text(x, b[1] + 0.02, f"{b[1]:.2f}", ha="center", fontsize=14, color=INK)
    ax.axhline(1, color=INK, lw=1.4, ls="--")
    ax.set_xticks(range(len(bs))); ax.set_xticklabels([b[0] for b in bs], fontsize=12); ax.set_ylim(0, 1.15)
    ax.set_title(t, fontsize=14, color=INK, fontweight="bold")
axs[0].set_ylabel("peor celda / caso 2")
save(fig, "peor_celda")
print("ok", sorted(os.listdir(out)))
