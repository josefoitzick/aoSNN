#!/usr/bin/env python3
"""¿Hay que reajustar el AOS con estado simple cuando cambia la configuración de NEAT? (docs/metodologia-aos.md, sección 54). Cien configuraciones de NEAT al azar, sin robot: el puntaje es un número al azar, y sólo se mira el tamaño de la red.

  python3 analysis/conf_azar.py sortear                 escribe data/prediccion/conf_azar.csv (semilla 20261223)
  BIN=build/<binario R12> python3 analysis/conf_azar.py correr <a la vez> [<n primeras>]      en mullo; agrega a results/conf_azar.csv lo que falte (biblioteca estándar)
  python3 analysis/conf_azar.py leer                    la regla de la sección 54

  python3 analysis/conf_azar.py robot                   en mullo: lo mismo con el robot, en las cien mezclas del filtro y con cada AOS encima
  python3 analysis/conf_azar.py figura                  results/figs_azar100/conf_azar.png: el tamaño final de la red en las cien, con la mezcla sola y con el AOS con estado simple

Tamaño pedido, siempre el mismo: 1.1 veces las neuronas y 1 vez las conexiones de la red inicial completa. Todos los métodos corren con las mismas constantes en las cien. Se mira la segunda mitad de cada corrida.
"""
import csv, glob, math, os, random, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CONF, CSV = "data/prediccion/conf_azar.csv", "results/conf_azar.csv"
RED = {"idp": (9, 2), "hopper": (11, 6), "walker": (17, 12), "ant": (27, 16)}; EVAL = 150000
AP = "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3"
MET = {"sola": "--selector static", "mantiene": "--selector forma --forma-modo mantiene --op-mask", "aprende": "--selector forma --op-mask", "individuo": "--selector forma --forma-modo individuo --forma-n 1.1 --forma-c-lo 0.95 --forma-c-hi 1.05 --op-mask",
       "sharpneat": "--selector forma --forma-modo sharpneat --forma-c-obj 2 --op-mask", "premio100m": AP + " --premio-talla 100 --op-mask"}
NOM = {"sola": "la mezcla sola", "mantiene": "AOS con estado simple (2.ª versión)", "aprende": "AOS con estado simple (1.ª versión)", "individuo": "regla de Kennedy (1999)", "sharpneat": "regla de SharpNEAT", "premio100m": "AOS sin estado, tamaño en el premio"}


def sortear():
    g = random.Random(20261223); F = []
    for i in range(1, 101):
        pop = g.choice((10, 20, 30, 50, 100, 150)); esp = g.choice([e for e in (1, 2, 5, 10) if pop / e >= 5]); sin = g.random() < .3; n = 9 if sin else 11; x = [g.expovariate(1) for _ in range(n)]; p = [.005 + (1 - .005 * n) * y / sum(x) for y in x] + [0] * (11 - n)
        F.append([f"c{i:03d}", g.choice(list(RED)), pop, esp, f"{g.uniform(0, .9):.2f}", g.choice(("suma", "chica")), g.choice((1, 1, 1, .5, .25, .1)), "sin borrar" if sin else "los once", g.choice((0, 5, 25)), ",".join(f"{y:.6f}" for y in p)])
    with open(CONF, "w") as o: w = csv.writer(o); w.writerow("conf red poblacion especies cruce empate inicio operadores empates_pct mezcla".split()); w.writerows(F)
    print(len(F), "configuraciones en", CONF)


def una(t):
    c, m, T, B = t; o, s = RED[c["red"]]; G = EVAL // int(c["poblacion"]); d = f"{T}/{c['conf']}_{m}"; shutil.rmtree(d, ignore_errors=True)
    k = [B, "--env", f"neutro_{o}_{s}" + (f"_e{c['empates_pct']}" if c["empates_pct"] != "0" else ""), "--pop", c["poblacion"], "--target-species", c["especies"], "--crossover", c["cruce"], "--tie-rule", c["empate"], "--gens", str(G), "--seed", "1", "--max-hidden", "512", "--episodes", "1", "--reseed", "--threads", "1", "--quiet", "--out", d,
         "--probs", c["mezcla"], *MET[m].split()] + (["--init-conn", c["inicio"], "--init-exacta"] if c["inicio"] != "1" else []) + (["--portfolio", "data/portafolios/sin_borrar.txt"] if c["operadores"] == "sin borrar" else [])
    if c["operadores"] == "sin borrar": i = k.index("--probs") + 1; k[i] = ",".join(k[i].split(",")[:9])
    r = subprocess.run(k, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if r.returncode: return [c["conf"], m, "FALLA: " + r.stderr.strip()[-200:].replace("\n", " ")] + [""] * 6
    N0, C0 = 2 * o + s, 2 * o * s; L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); X = [(float(l[i]), float(l[j])) for l in L[1:]]; shutil.rmtree(d); Y = X[len(X) // 2:]; N, C = 1.1 * N0, 1. * C0
    cerca = lambda x, y: abs(x - y) <= max(.15 * y, 1)  # noqa: E731
    zona = lambda n, k: n <= max(1.15 * N, N + 1) and min(.85 * .8 * C, .8 * C - 1) <= k <= max(1.15 * 1.5 * C, 1.5 * C + 1)  # noqa: E731    la primera versión no persigue un tamaño sino una zona: hasta 1.1 veces las neuronas y entre 0.8 y 1.5 veces las conexiones
    dist = lambda n, k: abs(math.log2(n / N)) + abs(math.log2(max(k, .5) / C))  # noqa: E731
    return [c["conf"], m, "ok", f"{sum(zona(n, k) if m == 'aprende' else cerca(n, N) and cerca(k, C) for n, k in Y) / len(Y):.4f}", f"{sum(dist(*z) for z in Y) / len(Y):.4f}", f"{sum(dist(*z) <= 1 for z in Y) / len(Y):.4f}", f"{X[-1][0] / N0:.3f}", f"{X[-1][1] / C0:.3f}", len(X) - 1]


def correr(n, top):
    B = os.environ["BIN"]; T = os.environ.get("TMPN", "/dev/shm/conf_azar_jf"); os.makedirs(T, exist_ok=True); H = {(l["conf"], l["metodo"]) for l in csv.DictReader(open(CSV)) if l["estado"] == "ok"} if os.path.exists(CSV) else set()
    L = [(c, m, T, B) for c in list(csv.DictReader(open(CONF)))[:top] for m in MET if (c["conf"], m) not in H]; nuevo = not os.path.exists(CSV); print(len(L), "corridas por hacer", flush=True)
    with open(CSV, "a", buffering=1) as o, ThreadPoolExecutor(n) as P:
        w = csv.writer(o)
        if nuevo: w.writerow("conf metodo estado obedece distancia cerca neuronas conexiones gens".split())
        for r in P.map(una, L): w.writerow(r)
    shutil.rmtree(T, ignore_errors=True); print("listo")


def leer():
    import numpy as np
    rng = np.random.default_rng(54); C = {c["conf"]: c for c in csv.DictReader(open(CONF))}; D = {}
    for l in csv.DictReader(open(CSV)):
        if l["estado"] == "ok": D.setdefault(l["metodo"], {})[l["conf"]] = l
    mal = [m for m in MET if len(D.get(m, {})) < 100]
    if mal: print("No se lee: incompleto. " + "; ".join(f"{NOM[m]} {len(D.get(m, {}))} de 100" for m in mal)); return
    E = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and not l.startswith("#")]; ver = E[0] if len(E) == 2 else None; K = list(C); v = lambda m, k: np.array([float(D[m][c][k]) for c in K]); i = rng.integers(0, 100, (20000, 100))  # noqa: E731
    print(f"{'':40s}obedece (en la segunda mitad de la corrida, a menos de 15 % del tamaño pedido en 80 % de las generaciones)   a menos de una duplicación   distancia, mediana (duplicaciones)\n  (la primera versión pide una zona y no un tamaño: para ella, obedecer es estar en su zona con la misma tolerancia)")
    for m in MET:
        a, b, d = v(m, "obedece") >= .8, v(m, "cerca") >= .8, v(m, "distancia"); q = np.percentile(100 * a[i].mean(1), [2.5, 97.5]); print(f"{NOM[m]:40s}{a.sum():3d} de 100 [{q[0]:.0f}, {q[1]:.0f}]{'':84s}{b.sum():3d} de 100{'':18s}{np.median(d):5.2f}")
    if not ver: print("\nEl piloto todavía no elige la versión: van las dos, y la frase de cada una vale sólo si es la que queda (regla 53, punto 1).")
    for m in ("mantiene", "aprende"):
        a = v(m, "obedece") >= .8; n = int(a.sum()); print(f"\n{NOM[m]}{' (la elegida)' if m == ver else ', si es la que queda' if not ver else ''}: " + ("NO HAY QUE REAJUSTARLO" if n >= 90 else "casi siempre sirve tal cual; hay que decir cuándo falla" if n >= 70 else "HAY QUE REAJUSTARLO según la configuración"))
        for r in ("sola", "individuo", "sharpneat", "premio100m"):
            z = v(r, "distancia") - v(m, "distancia"); q = np.percentile(np.median(z[i], 1), [.625, 99.375]); print(f"   distancia de {NOM[r]} menos la suya, mediana: {np.median(z):+.2f} [{q[0]:+.2f}, {q[1]:+.2f}] (IC 98.75 %) → " + ("queda más lejos del tamaño pedido" if q[0] > 0 else "queda más cerca" if q[1] < 0 else "no se distinguen"))
        print("   ¿Dónde falla? (exploratorio) " + "; ".join(f"{e}: " + ", ".join(f"{x} {sum(not o for o, c in zip(a, K) if C[c][k] == x)}/{sum(C[c][k] == x for c in K)}" for x in sorted({C[c][k] for c in K}, key=lambda t: (float(t) if re.fullmatch(r"[\d.]+", t) else 0, t))) for k, e in (("poblacion", "población"), ("especies", "especies"), ("empate", "empates"), ("inicio", "red inicial"), ("operadores", "operadores"), ("red", "red de"))))
        cr = np.array([float(C[c]["cruce"]) for c in K]); print(f"   cruce, promedio donde obedece {cr[a].mean():.2f}" + (f" y donde no {cr[~a].mean():.2f}; las que fallan: {' '.join(c for c, o in zip(K, a) if not o)}" if n < 100 else ""))


def figura():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    E = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and not l.startswith("#")]; ver = sys.argv[2] if len(sys.argv) > 2 else E[0] if len(E) == 2 else sys.exit("el piloto todavía no elige la versión: figura mantiene, o figura aprende"); D = {m: [(float(l["neuronas"]), max(float(l["conexiones"]), .01)) for l in csv.DictReader(open(CSV)) if l["metodo"] == m and l["estado"] == "ok"] for m in ("sola", ver)}
    INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": "#C9CDD3", "text.color": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False})
    fig, axs = plt.subplots(1, 2, figsize=(12.4, 5.2), sharex=True, sharey=True); todo = D["sola"] + D[ver]; xs, ys = [p[0] for p in todo], [p[1] for p in todo]
    for ax, m, t, col in zip(axs, ("sola", ver), ("La mezcla sola", "Con el AOS con estado simple"), ("#9AA3AF", "#1F5FA8")):
        ax.set_xscale("log", base=2); ax.set_yscale("log", base=2); ax.add_patch(plt.Rectangle((1.1 * .85, .85), 1.1 * .3, .3, fc="none", ec="#4F7F6B", lw=2, zorder=5)); ax.scatter(*zip(*D[m]), s=44, color=col, edgecolor=BG, lw=.8, zorder=3, alpha=.9)
        ax.set_title(t, loc="left", color=INK, fontsize=17, fontweight="bold"); ax.set_xlabel("neuronas al final, en veces las iniciales"); ax.grid(color="#E3E3DE", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
        for e, v in ((ax.xaxis, xs), (ax.yaxis, ys)): k = [2. ** j for j in range(math.floor(math.log2(min(v))), math.ceil(math.log2(max(v))) + 1) if j % 2 == 0]; e.set_ticks(k, [f"{x:g}" if x >= 1 else f"1/{round(1 / x)}" for x in k]); e.set_ticks([], minor=True)
    axs[0].set_ylabel("conexiones al final, en veces las iniciales"); axs[1].annotate("tamaño pedido", (1.1 * 1.15, .85), (2.2, .16), color="#4F7F6B", fontsize=14, fontweight="bold", arrowprops=dict(arrowstyle="-", color="#4F7F6B", lw=1.4)); fig.tight_layout(w_pad=2.4); fig.savefig("results/figs_azar100/conf_azar.png", dpi=140); print("results/figs_azar100/conf_azar.png")


def robot():
    """Lo mismo con el robot, en las cien mezclas (secciones 34 y 36): de 200 medias corridas, en cuántas la red está a menos de 15 % del tamaño pedido en 80 % de la segunda mitad. Se corre en mullo, sólo mira tamaños."""
    for r, e in (("idp", "mjidp"), ("hopper", "mjhopper_h0"), ("walker", "mjwalker_h0")):
        o, s = RED[r]; N, C = 1.1 * (2 * o + s), 2. * o * s; cerca = lambda x, y: abs(x - y) <= max(.15 * y, 1)  # noqa: E731
        for nom, p in (("la mezcla sola", f"runs_cluster/AZ100_{r}/{e}/m*/s80[12]"), ("con el AOS con estado simple (2.ª versión)", f"runs_cluster/AR_CIEN_mantiene_{r}*/{e}/m*/s80[12]"), ("con el AOS sin estado", f"runs_cluster/AR_CIEN_ap_{r}*/{e}/m*/s80[12]")):
            V = []
            for d in glob.glob(p):
                if not os.path.exists(d + "/generalization.txt") or "test_mean=" not in open(d + "/generalization.txt").read(): continue
                L = [l.split(",") for l in open(d + "/gen.csv").read().split("\n") if l]; i, j = L[0].index("mean_neurons"), L[0].index("mean_conns"); Y = [(float(l[i]), float(l[j])) for l in L[1:] if 1875 < int(l[0]) <= 3750]; V.append(sum(cerca(n, N) and cerca(c, C) for n, c in Y) / len(Y))
            print(f"{r:7s}{nom:44s}" + (f"{sum(v >= .8 for v in V)} de {len(V)}" if len(V) == 200 else f"incompleto: {len(V)} de 200"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["robot"]: robot(); sys.exit()
    if a[:1] == ["figura"]: figura(); sys.exit()
    if a[:1] == ["sortear"]: sortear()
    elif a[:1] == ["correr"]: correr(int(a[1]), int((a + ["100"])[2]))
    elif a[:1] == ["leer"]: leer()
    else: sys.exit(__doc__)
