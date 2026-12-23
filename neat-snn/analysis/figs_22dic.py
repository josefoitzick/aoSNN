"""Graficos de la presentacion del 22 de diciembre (version completa, tres robots). Sale de figs_15dic.py: sin Ant, letra mas grande,
«mezcla afinada» en vez de «mejor mezcla fija». Las tres figuras del critico (critico_c1, critico_c2 y peor_celda) salen de
figs_critico_ap.py, que usa AP como AOS sin estado. En los rotulos el AOS siempre dice si es sin estado o con estado.

Lee la salida del lector (texto) y escribe PNG en results/figs_22dic/.
Uso (desde neat-snn/):
  python3 analysis/f1_tabla_ap.py > /tmp/ap.txt
  python3 analysis/figs_22dic.py /tmp/ap.txt results/figs_22dic
"""
import csv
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
apf, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}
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
            if top >= 40: ax.text(x, v + top * 0.012, f"{v:.0f}", ha="center", fontsize=10.5, color=INK, bbox=dict(facecolor=BG, edgecolor="none", pad=0.8))
            else: ax.text(x, v + top * 0.015, f"{v:.1f}", ha="center", va="bottom", fontsize=10, color=INK, rotation=90, bbox=dict(facecolor=BG, edgecolor="none", pad=0.8))
    if ref is not None:
        ax.axhline(ref, color=INK, lw=1.6, ls="--", zorder=0.5)
    ax.set_ylim(0, top); ax.set_xticks(range(len(grupos))); ax.set_xticklabels(grupos, fontsize=10.5)
    ax.tick_params(axis="y", labelsize=11)


# ---------- 1) fase 0, camino 2: caso 1 contra caso 2 ----------
fig, axs = plt.subplots(1, 3, figsize=(10.4, 4.6))
rows = [("Doble péndulo", "s de 50", 14.1, 38.3, 50, "×2.71"), ("Hopper", "m en 8 s", 12.8, 13.0, 18, "×1.02"),
        ("Walker2d", "m en 8 s", 12.5, 12.5, 18, "afinada = 1/11")]
for ax, (n, u, a, b, top, r) in zip(axs, rows):
    ax.bar([0, 1], [a, b], 0.62, color=[BLU, ORA])
    for x, v in zip([0, 1], [a, b]): ax.text(x, v + top * 0.02, f"{v:.1f}", ha="center", fontsize=13, color=INK)
    ax.set_ylim(0, top); ax.set_xticks([0, 1]); ax.set_xticklabels(["caso 1\n1/11", "caso 2\nOptuna"], fontsize=12)
    ax.set_title(n, fontsize=15, color=INK, fontweight="bold"); ax.set_ylabel(u, fontsize=12)
    ax.text(0.5, 0.97, r, transform=ax.transAxes, ha="center", va="top", fontsize=14, color=INK)
    ax.tick_params(axis="y", labelsize=11)
save(fig, "casos_c2")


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
fig, axs = plt.subplots(1, 3, figsize=(12.6, 4.9), sharey=True)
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
    ax.set_xlabel("AOS sin estado (AP) / mezcla afinada", fontsize=13)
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
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (LIG, BLU, ORA)], ["mezcla fija", "AOS sin estado MW (con ancla)", "AOS sin estado AP (sin ancla)"], frameon=False, fontsize=12, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.12))
ax.set_ylabel("examen (s de 50)")
save(fig, "rescate")

# ---------- fase 0, camino 1: caso 1 contra caso 2, 20 semillas (results/examenes_xi.csv, F0_casos_*) ----------
fig, axs = plt.subplots(1, 3, figsize=(10.4, 4.6))
for ax, (n, u, a, b, top, r) in zip(axs, [("Doble péndulo", "s de 50", 35.8, 39.5, 50, "×1.10"), ("Hopper", "m en 8 s", 14.6, 15.1, 18, "×1.03"),
                                          ("Walker2d", "m en 8 s", 12.6, 13.6, 18, "×1.08")]):
    ax.bar([0, 1], [a, b], 0.62, color=[BLU, ORA])
    for x, v in zip([0, 1], [a, b]): ax.text(x, v + top * 0.02, f"{v:.1f}", ha="center", fontsize=13, color=INK)
    ax.set_ylim(0, top); ax.set_xticks([0, 1]); ax.set_xticklabels(["caso 1\n1/11", "caso 2\nOptuna"], fontsize=12)
    ax.set_title(n, fontsize=15, color=INK, fontweight="bold"); ax.set_ylabel(u, fontsize=12)
    ax.text(0.5, 0.97, r, transform=ax.transAxes, ha="center", va="top", fontsize=14, color=INK); ax.tick_params(axis="y", labelsize=11)
save(fig, "casos_c1")
# ---------- mezcla final del primer AOS sin estado (MW) contra la afinada (camino 2, pendulo) ----------
# results/mezcla_final_mw_idp.csv: probabilidad media por operador en las generaciones 5000-7500 de F1P20_idp/mjidp/mw_ranklin_e2 (mullo, semillas 701-710)
OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip_polarity", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
LOP = ["perturbar pesos", "reasignar peso", "agregar conexión", "agregar neurona", "activar/desactivar", "invertir signo", "cambiar tipo", "corriente base", "constante tau", "borrar conexión", "borrar neurona"]
P = {o: [] for o in OPS}
for r in csv.DictReader(open("results/mezcla_final_mw_idp.csv")): P[r["operador"]].append(100 * float(r["prob_media"]))
opt = [100 * float(v) for v in open("data/rates/idp_optuna20_r3.txt").read().split(",")]
fig, ax = plt.subplots(figsize=(7.4, 5.6)); y = range(len(OPS))
ax.barh([i - 0.2 for i in y], [sum(P[o]) / len(P[o]) for o in OPS], 0.38, color=BLU); ax.barh([i + 0.2 for i in y], opt, 0.38, color=ORA)
ax.axvline(100 / 11, color=TXT, lw=1.4, ls="--"); ax.text(100 / 11 + 0.5, -0.78, "1/11", fontsize=13, va="center")
ax.set_yticks(y); ax.set_yticklabels(LOP, fontsize=14); ax.set_xlim(0, 45); ax.set_ylim(len(OPS) - 0.4, -1.1); ax.set_xlabel("probabilidad (%), generaciones 5000–7500", fontsize=14)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (BLU, ORA)], ["AOS sin estado (MW)", "mezcla afinada (Optuna)"], frameon=False, fontsize=13, loc="upper right", bbox_to_anchor=(1.0, 0.93))
save(fig, "mix_final")
print("ok", sorted(os.listdir(out)))
