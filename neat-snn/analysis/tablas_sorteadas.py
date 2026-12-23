#!/usr/bin/env python3
"""AOS con estado que aprende su propia tabla (docs/metodologia-aos.md, sección 37). El estado es la forma de la red en 2 × 3 casillas: neuronas (en su tamaño, creció) y conexiones
(pocas, normales, muchas). En cada casilla la tabla dice cómo se reparte entre agregar y borrar lo que la mezcla le da a ese par de operadores: borrar (1 a 3), parejo (1 a 1) o agregar (3 a 1). El resto de la
mezcla no se toca, y lo que se hace depende sólo de cómo está la red en ese momento (no se acumula). Cada corrida de entrenamiento lleva una tabla sorteada, fija durante toda la corrida, y parte de una mezcla al
azar que no es ninguna de las 100 del profesor. Se aprende la respuesta que rinde mejor en cada casilla.

  python3 analysis/tablas_sorteadas.py generar            81 tablas (arreglo ortogonal: cada par y cada trío de respuestas aparece igual número de veces) y data/ciclo/TABLAS.txt
  python3 analysis/tablas_sorteadas.py exportar           en el cluster: results/tablas_<máquina>.csv y results/tablas_pasos_<máquina>.csv (sólo biblioteca estándar)
  python3 analysis/tablas_sorteadas.py leer [corridas.csv] [pasos.csv]     en el notebook: qué respuesta conviene en cada casilla, la tabla aprendida (data/politica/aprendida.csv), si hace falta mirar
                                                          el estado, qué tabla saca Q-learning con las mismas corridas y results/figs_azar100/tabla_aprendida.png
  python3 analysis/tablas_sorteadas.py ensayo             lo mismo con un mundo inventado donde se sabe cuál es la respuesta correcta
"""
import csv, glob, itertools, os, random, re, socket, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tabla_politica import politica, reparte
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEM, N0 = 20261223, 1400                                                    # semilla del sorteo; la tabla k corre con la semilla 1400 + k
CAS = ["neuronas: en su tamaño", "neuronas: creció", "conexiones: pocas", "conexiones: normales", "conexiones: muchas"]; ACC = ["borrar", "parejo", "agregar"]
# variables del estado (media de 50 generaciones): 3 = neuronas / iniciales, corte 1.05; 5 = conexiones / iniciales, cortes 2/3 y 1.5
ENV = {"idp": ("mjidp", 187), "hopper": ("mjhopper_h0", 125), "walker": ("mjwalker_h0", 125)}


def arreglo(rng):
    """81 filas × 5 columnas en {0, 1, 2}, de fuerza 3 (una por casilla; se arma con 6 y se deja fuera la tercera): columnas de GF(3)^4 tales que tres cualesquiera son independientes. Los niveles y el orden de las filas se sortean."""
    V = [v for v in itertools.product(range(3), repeat=4) if any(v) and next(x for x in v if x) == 1]; C = []
    def indep(a, b, c): return all(any((i * x + j * y + k * z) % 3 for x, y, z in zip(a, b, c)) for i, j, k in itertools.product(range(3), repeat=3) if (i, j, k) != (0, 0, 0))
    rng.shuffle(V)
    for v in V:
        if all(indep(a, b, v) for a, b in itertools.combinations(C, 2)) and v not in C: C.append(v)
        if len(C) == 6: break
    assert len(C) == 6; P = [rng.sample(range(3), 3) for _ in C]; F = [[P[j][sum(a * b for a, b in zip(x, c)) % 3] for j, c in enumerate(C)] for x in itertools.product(range(3), repeat=4)]; rng.shuffle(F)
    for a, b, c in itertools.combinations(range(6), 3): assert len({(f[a], f[b], f[c]) for f in F}) == 27
    return [f[:2] + f[3:] for f in F]


if sys.argv[1:2] == ["generar"]:
    rng = random.Random(SEM); T = arreglo(rng); os.makedirs("data/politica/sorteo", exist_ok=True); L = []
    for k, t in enumerate(T, 1):
        g = [rng.expovariate(1.0) for _ in range(11)]; p = [max(.005, x / sum(g)) for x in g]; p = [x / sum(p) for x in p]; f = f"data/politica/sorteo/t{k:03d}.txt"; open(f, "w").write(politica(t, p)); p = reparte(p, t[0], t[3])     # parte con la respuesta de la casilla inicial
        L.append(f"t{k:03d} | {{s+{N0 + k - 1}}} --selector static --probs {','.join(f'{x:.6f}' for x in p)} --policy {f} --op-mask")
    with open("data/politica/sorteo/tablas.csv", "w") as f: w = csv.writer(f); w.writerow(["tabla", "n1", "n2", "c1", "c2", "c3"]); w.writerows([f"t{k:03d}", *t] for k, t in enumerate(T, 1))
    open("data/ciclo/TABLAS.txt", "w").write("# AOS con estado que aprende su tabla: 81 tablas sorteadas, cada una desde su propia mezcla al azar (metodología, sección 37; rediseñado el 23 dic, 01:10, antes de partir)\n# robots: idp hopper walker\n# semillas: 1-1\n# gens: 3750\n# te: 75\n# ocultas: 128\n" + "\n".join(L) + "\n")
    print("81 tablas en data/politica/sorteo/ y data/ciclo/TABLAS.txt (243 medias corridas)"); sys.exit()
if sys.argv[1:2] == ["exportar"]:
    M = socket.gethostname().split(".")[0]; A, B = [], []
    for d in sorted(glob.glob("runs_cluster/AR_TABLAS*/*/t*/s*")):
        m = re.match(r"runs_cluster/AR_TABLAS\w*_(idp|hopper|walker)/[^/]+/(t\d+)/s(\d+)$", d)
        if not m or not os.path.exists(f"{d}/best_genome.txt"): continue
        x = float(re.search(r"test_mean=(\S+)", open(f"{d}/generalization.txt").read())[1]) / ENV[m[1]][1]; g = [l.split(",") for l in open(f"{d}/gen.csv").read().split()]; h = g[0].index
        A.append((m[1], m[2], m[3], f"{x:.4f}", f"{float(g[-1][h('mean_neurons')]) / float(g[1][h('mean_neurons')]):.3f}", f"{float(g[-1][h('mean_conns')]) / float(g[1][h('mean_conns')]):.3f}"))
        p = [l.split(",") for l in open(f"{d}/politica.csv").read().split()]; i = p[0].index
        B += [(m[1], m[2], l[i("gen")], l[i("L")], l[i("neur")], l[i("conns")], l[i("celda")], l[i("accion")], l[i("p_add_node")], l[i("p_del_node")], l[i("p_add_conn")], l[i("p_del_conn")]) for l in p[1:]]
    for f, c, R in ((f"results/tablas_{M}.csv", "robot tabla semilla examen neuronas conexiones", A), (f"results/tablas_pasos_{M}.csv", "robot tabla gen L neur conns celda accion add_node del_node add_conn del_conn", B)):
        with open(f, "w") as o: w = csv.writer(o); w.writerow(c.split()); w.writerows(R)
    print(f"{len(A)} corridas y {len(B)} decisiones"); sys.exit()
if sys.argv[1:2] not in (["leer"], ["ensayo"]): sys.exit(__doc__)
import numpy as np
T = {l["tabla"]: [int(l[c]) for c in ("n1", "n2", "c1", "c2", "c3")] for l in csv.DictReader(open("data/politica/sorteo/tablas.csv"))}
MEZ = {l.split(" |")[0]: [float(x) for x in re.search(r"--probs (\S+)", l)[1].split(",")] for l in open("data/ciclo/TABLAS.txt") if l[0] == "t"}
from nivel_sano import SANO as REF                          # nivel de la mejor referencia a media corrida; se reemplaza por el del filtro si ya está (results/azar100_examenes.csv)


def mundo(rng):
    """Corridas inventadas: el nivel sube si la red está en su tamaño. Neuronas: crecer daña; conexiones: quedarse sin ellas daña. La red crece lo que manda la mezcla, como en las corridas viejas. Sirve para probar la lectura, no dice nada de los robots."""
    R, P = [], []
    for r in ENV:
        for t, a in T.items():
            p = np.array(MEZ[t]); n, c, L = 0., 1., .03; h0 = {"idp": 20, "hopper": 28, "walker": 46}[r]; c0 = {"idp": 36, "hopper": 132, "walker": 408}[r]; q = []
            for k in range(51):
                x, y = 1 + n / h0, c; i = int(x > 1.05); j = int(y > 2 / 3) + int(y > 1.5); q.append((r, t, 75 * k, L, x, y, 3 * i + j, 3 * a[i] + a[2 + j], *p[[3, 10, 2, 9]]))
                p = np.array(reparte(MEZ[t], a[i], a[2 + j]))
                n = min(128, max(0, n + 75 * (p[3] - (p[10] if n > .3 else 0)) + rng.normal(0, .5))); c = max(.02, c + 75 * (p[2] - p[9]) / c0 + rng.normal(0, .02))
                b = np.exp(-max(0, np.log(1 + n / h0)) * 1.6) * min(1, c / .6) * {"idp": 1, "hopper": 1, "walker": 1}[r]; L += .06 * max(0, b - L) + rng.normal(0, .01)
            P += q; R.append((r, t, max(.02, L * rng.lognormal(0, .3)) * REF[r]))
    return R, P


if sys.argv[1] == "ensayo": R, P = mundo(np.random.default_rng(int((sys.argv + ["1"])[2])))
else:
    f = sys.argv[2] if len(sys.argv) > 2 else "results/tablas.csv"; g = sys.argv[3] if len(sys.argv) > 3 else "results/tablas_pasos.csv"; R = [(l["robot"], l["tabla"], float(l["examen"])) for l in csv.DictReader(open(f))]
    P = [(l["robot"], l["tabla"], int(l["gen"]), float(l["L"]) / ENV[l["robot"]][1] / REF[l["robot"]], float(l["neur"]), float(l["conns"]), int(l["celda"]), int(l["accion"])) for l in csv.DictReader(open(g))]
    if os.path.exists("results/azar100_examenes.csv"):
        E = list(csv.DictReader(open("results/azar100_examenes.csv")))
        for r in ENV:
            o = [float(l["examen_m"]) for l in E if l["robot"] == r and l["mezcla"] == ("uniforme" if r == "walker" else "optuna")]
            if len(o) >= 20: REF[r] = float(np.mean(o))
print("referencias: " + ", ".join(f"{r} {v:.1f}" for r, v in REF.items())); Rb = [r for r in ENV if sum(x[0] == r for x in R) == 81]
if len(R) != 243: print(f"incompleto: {len(R)} de 243 corridas; se leen los robots con las 81: {Rb}")
if not Rb: sys.exit()
Y = {(x[0], x[1]): x[2] / REF[x[0]] for x in R if x[0] in Rb}; K = sorted(Y); y = np.array([Y[k] for k in K]); ro = np.array([Rb.index(k[0]) for k in K]); nt = {t: i for i, t in enumerate(T)}; tb = np.array([nt[k[1]] for k in K])
A = np.array([T[k[1]] for k in K]); M = np.array([MEZ[k[1]] for k in K]); Z = np.c_[np.log2(M[:, 3] + M[:, 10]), np.log2(M[:, 2] + M[:, 9])]; Z = (Z - Z.mean(0)) / Z.std(0)       # Z: cuánto le da la mezcla de partida a cada par
ent = np.full((len(K), 5), 99999); pos = {k: i for i, k in enumerate(K)}                                                                                                      # primera generación en que cada corrida pasó por cada casilla
for x in P:
    if (x[0], x[1]) in pos:
        for q in (x[6] // 3, 2 + x[6] % 3): ent[pos[x[0], x[1]], q] = min(ent[pos[x[0], x[1]], q], x[2])
ent[:, [0, 3]] = 0                                                       # toda corrida parte con la red inicial: neuronas en «iguales» y conexiones en «iguales» en la generación 0 (politica.csv empieza en la 75)
ENTRA = 2250; dum = lambda j: np.c_[A[:, j] == 0, A[:, j] == 2].astype(float); ROB = np.eye(len(Rb))[ro]                                                                       # «parejo» es el nivel de base  # noqa: E731


def efecto(j, i, robot=None):
    """Borrar y agregar contra parejo en la casilla j, entre las corridas i que pasaron por ella antes de la generación 2250. La respuesta se sorteó y no influye en entrar por primera vez: la comparación es justa."""
    i = i[(ent[i, j] <= ENTRA) & (True if robot is None else ro[i] == robot)]
    if len(i) < 12: return np.zeros(3), len(i)
    X = np.c_[dum(j)[i], ROB[i], Z[i], *([dum(k)[i] for k in range(5) if k != j] if len(i) >= 60 else [])]; b, *_ = np.linalg.lstsq(X, y[i], rcond=1e-8); return np.array([b[0], 0, b[1]]), len(i)


def todas(i):
    """Lo mismo con todas las corridas, hayan pasado o no: lo que cambia en promedio el resultado si se cambia esa fila de la tabla."""
    b, *_ = np.linalg.lstsq(np.c_[ROB[i], Z[i], *[dum(k)[i] for k in range(5)]], y[i], rcond=1e-8); f = b[len(Rb) + 2:]; return np.array([[f[2 * j], 0, f[2 * j + 1]] for j in range(5)])


rng = np.random.default_rng(0); B = 1000; F_ = np.arange(len(K)); por = [np.flatnonzero(tb == t) for t in range(81)]; I = [np.concatenate([por[t] for t in rng.integers(0, 81, 81)]) for _ in range(B)]           # se remuestrean tablas
e, ns = (np.array(v) for v in zip(*[efecto(j, F_) for j in range(5)])); b = np.array([[efecto(j, i)[0] for j in range(5)] for i in I]); g = todas(F_)
print(f"\n{'fracción de la referencia, contra parejo':34s}{'pasaron':>8s}{'borrar':>22s}{'agregar':>24s}    por robot (borrar / agregar)"); AP = []
for j, c in enumerate(CAS):
    q = np.percentile(b[:, j], [5, 95], axis=0); k = int(np.argmax(e[j])); seg = "" if k == 1 else " (sobre el azar)" if q[0][k] > 0 else " (dentro del azar)"
    AP.append(k); print(f"  {c:32s}{ns[j]:4d}/{len(K)}" + "".join(f"{e[j][a]:+10.2f} [{q[0][a]:+.2f}, {q[1][a]:+.2f}]" for a in (0, 2)) + "    " + ", ".join(f"{r} {x[0]:+.2f} / {x[2]:+.2f}" for r, x in ((r, efecto(j, F_, u)[0]) for u, r in enumerate(Rb))) + f"   → {ACC[k]}{seg}")
print("\ntabla aprendida (en cada casilla, la respuesta de mejor promedio): " + "; ".join(f"{c}: {ACC[k]}" for c, k in zip(CAS, AP)))
SIEMPRE = []; gb = np.array([todas(i) for i in I])
for nom, js in (("neuronas", (0, 1)), ("conexiones", (2, 3, 4))):                                                                                                               # ¿hace falta el estado?
    d = (b[:, js[-1], 0] - b[:, js[-1], 2]) - (b[:, js[0], 0] - b[:, js[0], 2]); q = np.percentile(d, [2.5, 97.5]); z = (e[js[-1]][0] - e[js[-1]][2]) - (e[js[0]][0] - e[js[0]][2])
    fija = max(range(3), key=lambda a: sum(g[j][a] for j in js)); con = sum(g[j][AP[j]] - g[j][fija] for j in js); qc = np.percentile(sum(gb[:, j, AP[j]] - gb[:, j, fija] for j in js), [2.5, 97.5]); SIEMPRE += [fija] * len(js)
    print(f"  {nom}: borrar en vez de agregar vale {e[js[0]][0] - e[js[0]][2]:+.2f} en la primera casilla y {e[js[-1]][0] - e[js[-1]][2]:+.2f} en la última; diferencia {z:+.2f} [{q[0]:+.2f}, {q[1]:+.2f}] → " + ("la respuesta depende del estado" if q[0] > 0 or q[1] < 0 else "no se ve que dependa del estado") + f"; mejor respuesta siempre igual: {ACC[fija]} (la tabla aprendida le saca {con:+.2f} [{qc[0]:+.2f}, {qc[1]:+.2f}]" + (": no hace falta mirar el estado)" if con < .05 else ")"))


def qlearning(P, g=1.0, vueltas=400):
    """Q-learning tabular por lotes: Q(s, a) = promedio de premio + g · max Q(s', ·), hasta que se estabiliza. Premio: lo que sube el nivel hasta la decisión siguiente. 6 casillas × 9 respuestas."""
    S = {}
    for x in P: S.setdefault((x[0], x[1]), []).append(x)
    s, a, r, s2 = (np.array(v) for v in zip(*[(u[6], u[7], v[3] - u[3], v[6]) for q in S.values() for u, v in zip(q[1:], q[2:])])); n = np.zeros((6, 9)); np.add.at(n, (s, a), 1); Q = np.zeros((6, 9))
    for _ in range(vueltas if g < 1 else 50):                                # sin descuento: 50 decisiones, el largo de la corrida
        N = np.zeros((6, 9)); np.add.at(N, (s, a), r + g * np.where(n > 0, Q, -9).max(1)[s2]); Q = np.where(n > 0, N / np.maximum(n, 1), 0)
    return np.where(n > 0, Q, -9).argmax(1), n


for g in (1.0, .95):
    q, n = qlearning(P, g); por = {}
    for x in P: por.setdefault((x[0], x[1]), []).append(x)
    KQ = sorted(por); rep = np.array([qlearning([(k, 0, *x[2:]) for k, u in enumerate(rng.integers(0, len(KQ), len(KQ))) for x in por[KQ[u]]], g)[0] for _ in range(40)]); mia = np.array([3 * AP[i] + AP[2 + j] for i in range(2) for j in range(3)])
    print(f"\nQ-learning tabular con las mismas corridas (descuento {g}): " + "; ".join(f"{'ng'[i]}{'pnm'[j]} {ACC[q[3 * i + j] // 3][:3]}/{ACC[q[3 * i + j] % 3][:3]}" for i in range(2) for j in range(3)) +
          f"\n  igual a la tabla de arriba en {int((q == mia).sum())} de 6 casillas; al repetir el sorteo de corridas, cada casilla cambia de respuesta en {100 * (rep != q).mean():.0f} de cada 100 veces (al azar serían 89)")
if sys.argv[1] == "leer" and len(R) == 243: open("data/politica/aprendida.csv", "w").write("cual,n1,n2,c1,c2,c3\ncon_estado," + ",".join(map(str, AP)) + "\nsiempre_igual," + ",".join(map(str, SIEMPRE)) + "\n"); print("\ndata/politica/aprendida.csv escrita: la tabla y su gemela sin estado")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; CB = {0: ("borrar", "#2A7F8E", -.13), 2: ("agregar", "#D9661F", .13)}
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": INK, "ytick.color": TXT, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.bottom": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
fig, axs = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True, width_ratios=(2, 3)); lo, hi = 100 * np.percentile(b, 5, 0), 100 * np.percentile(b, 95, 0)
for ax, js, tit, et in ((axs[0], (0, 1), "Neuronas", ["en su\ntamaño", "creció"]), (axs[1], (2, 3, 4), "Conexiones", ["pocas", "normales", "muchas"])):
    ax.axhline(0, color=TXT, lw=1.3); ax.text(len(js) - .38, 0, "parejo", va="center", ha="left", fontsize=12); ax.set_title(tit, color=INK, fontsize=17, loc="left"); ax.set_xticks(range(len(js)), et); ax.set_xlim(-.5, len(js) - .4); ax.tick_params(axis="x", length=0); ax.grid(axis="y", color="#E3E1DA", lw=.8); ax.set_axisbelow(True)
    for i, j in enumerate(js):
        for k, (t, c, dx) in CB.items(): ax.plot([i + dx] * 2, [lo[j, k], hi[j, k]], color=c, lw=2.4, solid_capstyle="round"); ax.plot(i + dx, 100 * e[j, k], "o", ms=11 if AP[j] == k else 8, color=c, mec=INK if AP[j] == k else BG, mew=2 if AP[j] == k else 1.2, zorder=3)
axs[0].set_ylabel("cuánto cambia el resultado\n(% de la mejor referencia)"); L = plt.Line2D
fig.legend([L([], [], marker="o", ls="", ms=9, color=c) for _, c, _ in CB.values()] + [L([], [], marker="o", ls="", ms=10, color=BG, mec=INK, mew=2)], ["borrar más que agregar", "agregar más que borrar", "lo que se aprendió"], loc="upper center", ncol=3, frameon=False, fontsize=13)
fig.tight_layout(rect=(0, 0, 1, .91)); s = f"{os.environ.get('SALIDA', 'results/figs_azar100' if sys.argv[1] == 'leer' else '/tmp')}/tabla_aprendida.png"; os.makedirs(os.path.dirname(s), exist_ok=True); fig.savefig(s, dpi=130); print("\n" + s)
