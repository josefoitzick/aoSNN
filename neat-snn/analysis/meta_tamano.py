#!/usr/bin/env python3
"""¿De dónde salía la ventaja del AOS sin estado en octubre y noviembre? Todas las comparaciones viejas entre NEAT con las tasas estándar («static») y la variante MW del AOS sin estado
(mw_rank_lin), con población 150 y las mismas semillas: ventaja contra tamaño de la red. Exploratorio: no hay corridas nuevas y la separación por tipo de episodios se hizo después de ver la tabla.

  python3 analysis/meta_tamano.py        lee ~/Escritorio/aoSNN/datos_tesis (sólo en el notebook); escribe results/meta_tamano.csv y results/figs_azar100/meta_tamano.png
Ventaja = de cada 100 pares (una corrida con AOS y una sin), en cuántos gana la del AOS; medida: el mejor de cada generación, promedio del último 10 % de la corrida.
Tamaño = conexiones de la red media en ese mismo tramo, con AOS / sin AOS (media geométrica de las semillas).
"""
import collections, csv, math, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import spearmanr
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); B = os.path.expanduser("~/Escritorio/aoSNN/datos_tesis")
FIJOS = {"npcp_long", "long", "dpole_h128", "dpole_latency", "long10k_dpole", "mjidp", "mjidp_h512", "round4", "round5"}      # campañas con los mismos episodios durante toda la corrida; las demás los renuevan en cada generación
NOM = {"mjidp": "doble péndulo", "mjidp_p": "doble péndulo sin velocidades", "mjidp_p_fs2": "ídem, decidiendo cada 20 ms", "dpole_nv": "doble poste sin velocidades", "lunar": "alunizaje", "lunar_wind": "alunizaje con viento", "mjip_p_fs7": "péndulo simple (140 ms)",
       "mjip_p_fs8": "péndulo simple (160 ms)", "popgym_npcp1_l1000": "carro con ruido", "popgym_npcp1_l2000": "carro con ruido (tope 2000)", "popgym_npcp2_l1000": "carro con más ruido", "mjwalker_p_h0": "Walker2d sin velocidades", "mjhalfcheetah_p": "HalfCheetah sin velocidades",
       "dmc_reacher_hard_p": "Reacher (DeepMind)", "popgym_vocp_l2000": "carro, sólo velocidad", "popgym_vocp_l5000": "carro, sólo velocidad (5000)", "pendulum_sb": "péndulo (rl-tools)", "popgym_rp4": "recordar cartas"}


def lee(p):
    L = [l.rstrip("\n").split(",") for l in open(f"{B}/{p}/gen.csv")]; h = L[0]; L = [l for l in L[1:] if l[0].isdigit()]; k = max(20, len(L) // 10)
    f = lambda n: float(np.mean([float(l[h.index(n)]) for l in L[-k:]])); return f("best_fit"), f("mean_neurons"), f("mean_conns"), int(L[-1][0])      # noqa: E731


def main():
    K = collections.defaultdict(lambda: collections.defaultdict(dict))
    for l in csv.DictReader(open(B + "/indice.csv")):
        if l["brazo"] in ("static", "mw_rank_lin"): K[l["carpeta"], l["entorno"]][l["brazo"]][int(l["semilla"])] = l["ruta"]
    F = []
    with ProcessPoolExecutor(6) as ex:
        for (c, e), v in sorted(K.items()):
            S = sorted(set(v["static"]) & set(v["mw_rank_lin"]))
            if len(S) < 15: continue
            a, b = [np.array(list(ex.map(lee, [v[z][s] for s in S]))) for z in ("mw_rank_lin", "static")]; w = 100 * np.mean((a[:, None, 0] > b[None, :, 0]) + .5 * (a[:, None, 0] == b[None, :, 0])); g = lambda j: math.exp(np.mean(np.log(a[:, j] / b[:, j])))      # noqa: E731
            F.append(dict(campaña=c, tarea=e, episodios="fijos" if c in FIJOS else "nuevos", semillas=len(S), generaciones=int(b[0, 3]), ventaja=round(w, 1), neuronas=round(g(1), 3), conexiones=round(g(2), 3)))
    with open("results/meta_tamano.csv", "w") as o: w = csv.DictWriter(o, F[0].keys()); w.writeheader(); w.writerows(F)
    T = {}
    for k in ("nuevos", "fijos"):
        G = [f for f in F if f["episodios"] == k]; s = spearmanr([f["conexiones"] for f in G], [f["ventaja"] for f in G]); E = collections.defaultdict(list)
        for f in G: E[f["tarea"]].append(f)
        T[k] = [(e, np.mean([f["ventaja"] for f in v]), math.exp(np.mean([math.log(f["conexiones"]) for f in v])), len(v)) for e, v in E.items()]; t = spearmanr([x[2] for x in T[k]], [x[1] for x in T[k]])
        print(f"episodios {k}: {len(G)} comparaciones, correlación de rangos entre conexiones y ventaja {s[0]:+.2f} (p {s[1]:.3f}); por tarea ({len(E)}) {t[0]:+.2f} (p {t[1]:.3f})")
        for x in sorted(T[k], key=lambda x: x[2]): print(f"   {NOM.get(x[0], x[0]):34s} conexiones ×{x[2]:.2f}   gana el AOS sin estado en {x[1]:.0f} de 100 ({x[3]} comparaciones)")
    dibuja(T)


def dibuja(T):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "text.color": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
    P = {"mjidp_p": (1, 0), "mjidp": (1, 0), "mjidp_p_fs2": (1, 0), "mjip_p_fs8": (1, 0), "popgym_npcp1_l1000": (1, 0), "dpole_nv": (-1, 5), "mjip_p_fs7": (1, 5), "dmc_reacher_hard_p": (-1, 0), "lunar": (-1, -5), "lunar_wind": (-1, 0)}      # lado de cada nombre y cuánto se corre
    PF = {"dpole_nv": (-1, -8), "popgym_npcp2_l1000": (-1, 4), "popgym_npcp1_l1000": (-1, 0), "popgym_npcp1_l2000": None, "popgym_vocp_l2000": None, "popgym_vocp_l5000": (-1, 0)}; NF = {"popgym_npcp1_l1000": "carro con ruido (2)", "popgym_vocp_l5000": "carro, sólo velocidad (2)"}
    f, axs = plt.subplots(1, 2, figsize=(13.6, 5.6), sharey=True); X = [.1, .25, .5, 1, 2]
    for ax, k, t in zip(axs, ("nuevos", "fijos"), ("Episodios nuevos en cada generación", "Los mismos episodios en toda la corrida")):
        ax.axhline(50, color=TXT, lw=1.2, ls=(0, (2, 3))); ax.axvline(1, color=TXT, lw=1.2, ls=(0, (2, 3)))
        for e, v, c, n in T[k]:
            ax.plot(c, v, "o", ms=10, color=INK, mec=BG, mew=1.2, zorder=3); q = (P if k == "nuevos" else PF).get(e, (-1, 0))
            if q: ax.annotate(NF.get(e, NOM.get(e, e)) if k == "fijos" else NOM.get(e, e), (c, v), xytext=(9 * q[0], q[1]), textcoords="offset points", ha="left" if q[0] > 0 else "right", va="center", fontsize=10.5, color=INK, bbox=dict(fc=BG, ec="none", pad=.6), zorder=2)
        ax.set_xscale("log"); ax.set_xticks(X, [f"{x:g}".replace(".", ",") for x in X]); ax.minorticks_off(); ax.set_xlim(.085, 2.3); ax.set_ylim(22, 88); ax.set_xlabel("conexiones de la red con AOS sin estado / sin AOS", fontsize=12.5); ax.set_title(t, fontsize=15, color=INK, fontweight="bold", loc="left"); ax.tick_params(length=0); ax.yaxis.grid(True, color=TXT, alpha=.12); ax.set_axisbelow(True)
    axs[0].set_ylabel("de cada 100 pares, en cuántos gana el AOS sin estado", fontsize=12.5); f.tight_layout(w_pad=2.5); s = "results/figs_azar100/meta_tamano.png"; f.savefig(s, dpi=140); print(s)


if __name__ == "__main__": main()
