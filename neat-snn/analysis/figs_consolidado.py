"""Graficos de la fase 1 solo con AP, el AOS sin estado consolidado (presentacion del 22 de diciembre). Usa results/examenes_{xi,mullo}.csv (semillas 101-110
con recursos amplios y 701-710 con limitados, en la misma tanda que sus mezclas fijas) y evoviz/numeros/graficos.json (mezcla que aprende AP, ultimo tercio).
Escribe ap_uniforme.png, ap_rescate_c1.png, ap_rescate.png y ap_mezcla.png en results/figs_22dic/. Uso (desde neat-snn/): python3 analysis/figs_consolidado.py"""
import collections, csv, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, TXT, BG, LIG, ORA = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8", "#D9661F"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 15, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
OUT = "results/figs_22dic"; ROB = {"idp": ("Doble péndulo", "segundos (máximo 50)", 187.0, 50), "hopper": ("Hopper", "metros en 8 s", 125.0, 18), "walker": ("Walker2d", "metros en 8 s", 125.0, 18)}
D = collections.defaultdict(dict)
for m in ("mullo", "xi"):                                        # si una corrida esta en las dos maquinas vale la de xi
    for r in csv.DictReader(open(f"results/examenes_{m}.csv")):
        if m == "xi" or r["carpeta"].startswith("C3P150"):       # de mullo solo hacen falta las semillas 107-110 del caso 3 con recursos amplios
            D[(r["carpeta"], r["brazo"])][int(r["semilla"])] = float(r["examen"])


def med(carpeta, brazo, sem, div):
    v = [D[(carpeta, brazo)][s] for s in sem]; assert len(v) == 10
    return float(np.mean(v)) / div


A, L = range(101, 111), range(701, 711)
def pie(fig, afin): fig.legend([plt.Rectangle((0, 0), 1, 1, color=LIG), plt.Rectangle((0, 0), 1, 1, color=ORA), plt.Line2D([], [], color=INK, lw=2.4, ls="--")], ["mezcla fija", "AOS sin estado (AP)", afin], loc="lower center", ncol=3, frameon=False, fontsize=18)  # noqa: E302,E704


def cifra(ax, x, v, s, c, top, fs):                               # al pie de la barra, para no chocar con la linea de la afinada
    d = v > top * 0.15; ax.text(x, top * 0.03 if d else v + top * 0.015, s, ha="center", va="bottom", fontsize=fs, fontweight="bold", color="white" if d and c == ORA else INK, zorder=5)


def barra(ax, x, v, c, top, w=0.36):
    ax.bar(x, v, w, color=c); cifra(ax, x, v, f"{v:.1f}", c, top, 17)


# partiendo de la uniforme
fig, axs = plt.subplots(1, 3, figsize=(15.5, 5.6))
for ax, (r, (nom, u, div, top)) in zip(axs, ROB.items()):
    G = [(med(f"F0_casos_{r}", "caso1", A, div), med(f"F0_casos_{r}", "ap_caso1", A, div), med(f"F0_casos_{r}", "caso2v2", A, div)),
         (med(f"F1N_{r}", "uni__fija", L, div), med(f"F1N_{r}", "uni__ap", L, div), med(f"F1N_{r}", "uni__fija" if r == "walker" else "opt__fija", L, div))]
    for g, (f, a, o) in enumerate(G):
        barra(ax, g - 0.2, f, LIG, top); barra(ax, g + 0.2, a, ORA, top); ax.plot([g - 0.44, g + 0.44], [o, o], color=INK, lw=2.4, ls="--", zorder=3)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["recursos amplios", "recursos limitados"], fontsize=16); ax.set_ylim(0, top); ax.set_title(nom, fontsize=20, color=INK, fontweight="bold"); ax.set_ylabel(u, fontsize=15)
    print("uniforme", r, [[round(v, 1) for v in g] for g in G])
pie(fig, "mezcla afinada"); fig.tight_layout(rect=(0, 0.09, 1, 1)); fig.savefig(f"{OUT}/ap_uniforme.png", dpi=170); plt.close(fig)

# partiendo de las cinco aleatorias, en cada camino
for cam, nombre in ((1, "ap_rescate_c1"), (2, "ap_rescate")):
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 5.6))
    for ax, (r, (nom, u, div, top)) in zip(axs, ROB.items()):
        F = [(med(f"C3P150_{r}", f"alea{k}__fija", A, div), med(f"C3P150_{r}", f"alea{k}__ap", A, div)) if cam == 1 else (med(f"C3P20_{r}", f"alea{k}__fija", L, div), med(f"F1N_{r}", f"a{k}__ap", L, div)) for k in range(1, 6)]
        for g, (f, a) in enumerate(F):
            for x, v, c in ((g - 0.21, f, LIG), (g + 0.21, a, ORA)):
                ax.bar(x, v, 0.4, color=c); cifra(ax, x, v, f"{v:.0f}", c, top, 15)
        o = med(f"F0_casos_{r}", "caso2v2", A, div) if cam == 1 else med(f"F1N_{r}", "uni__fija" if r == "walker" else "opt__fija", L, div); ax.axhline(o, color=INK, lw=2.4, ls="--", zorder=0.5)
        ax.set_xticks(range(5)); ax.set_xticklabels(range(1, 6), fontsize=16); ax.set_xlabel("mezcla aleatoria de partida", fontsize=15); ax.set_ylim(0, top); ax.set_title(nom, fontsize=20, color=INK, fontweight="bold"); ax.set_ylabel(u, fontsize=15)
        print("aleatorias", cam, r, [[round(v, 1) for v in g] for g in F], "afinada", round(o, 1))
    pie(fig, "mezcla afinada"); fig.tight_layout(rect=(0, 0.09, 1, 1)); fig.savefig(f"{OUT}/{nombre}.png", dpi=170); plt.close(fig)

# cuanto le asigna a «borrar neurona»
g = json.load(open("../evoviz/numeros/graficos.json")); g = g if isinstance(g, list) else g["graficos"]
V = {tuple(v["clave"]): v for v in next(q for q in g if q["id"] == "aprende")["vistas"]}
val = lambda j: [p["v"] for p in next(f for f in V[(j, 1)]["filas"] if f["nombre"] == "Borrar neurona")["puntos"]][:3]  # noqa: E731
fig, ax = plt.subplots(figsize=(8.6, 6.2)); ap, op = val(0), val(1); print("borrar neurona", ap, op)
for i in range(3):
    for x, v, c in ((i - 0.2, ap[i], ORA), (i + 0.2, op[i], INK)):
        ax.bar(x, v, 0.37, color=c); ax.text(x, v + 1, f"{v:.0f} %", ha="center", fontsize=18, color=INK)
ax.set_xticks(range(3)); ax.set_xticklabels([q[0] for q in ROB.values()], fontsize=18); ax.set_ylim(0, 80); ax.set_ylabel("probabilidad de «borrar neurona» (%)", fontsize=16)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (ORA, INK)], ["AOS sin estado (AP)", "mezcla afinada"], frameon=False, fontsize=17, loc="upper right")
fig.tight_layout(); fig.savefig(f"{OUT}/ap_mezcla.png", dpi=170); plt.close(fig)

# caso 1 contra caso 2 con recursos limitados, version angosta para ir al lado de la tabla de probabilidades (F1P20 en mullo, semillas 701-720).
# Walker2d: la mejor de las 30 fue la uniforme, puesta a mano; la mejor propuesta propia de Optuna (prueba 23) no se midio completa: ahi van las dos medias de la busqueda (3 corridas a media duracion)
W30 = {int(q["trial"]): float(q["value"]) / 125 for q in csv.DictReader(open("results/optuna20_walker.csv"))}
M = collections.defaultdict(dict)
for q in csv.DictReader(open("results/examenes_mullo.csv")): M[(q["carpeta"], q["brazo"])][int(q["semilla"])] = float(q["examen"])  # noqa: E701
fig, axs = plt.subplots(1, 3, figsize=(8.8, 5.6))
for ax, (r, (nom, u, div, top)) in zip(axs, ROB.items()):
    v = [float(np.mean([M[(f"F1P20_{r}", b)][s] for s in range(701, 721)])) / div for b in ("ref_uniforme", "ref_optuna20")] if r != "walker" else [W30[1], W30[23]]
    for x, (z, c) in enumerate(zip(v, (LIG, INK))):
        ax.bar(x, z, 0.7, color=c); ax.text(x, z + top * 0.015, f"{z:.1f}", ha="center", fontsize=18, color=INK)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["caso 1", "Optuna"], fontsize=16); ax.set_ylim(0, top); ax.set_title(nom + (" *" if r == "walker" else ""), fontsize=18, color=INK, fontweight="bold"); ax.set_ylabel("s de 50" if r == "idp" else "m en 8 s", fontsize=15); print("casos", r, v)
fig.tight_layout(); fig.savefig(f"{OUT}/casos_c2_angosto.png", dpi=170); plt.close(fig)
