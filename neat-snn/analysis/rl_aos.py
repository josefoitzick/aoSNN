#!/usr/bin/env python3
"""AOS con estado con aprendizaje por refuerzo tabular (metodología, sección 56). En mullo, con ~/neat-venv/bin/python, dentro de neat-snn:

  python analysis/rl_aos.py entrena q idp          entrena solo: espera la tanda 0, aprende, lanza la tanda siguiente, espera, y así (q | sarsa | gemelo)
  python analysis/rl_aos.py mira q idp             muestra la tabla y cuánto rindió cada tanda, sin lanzar nada
  python analysis/rl_aos.py prueba                 comprueba el aprendizaje en un NEAT de juguete donde se sabe qué conviene

Estado = neuronas y conexiones de la red en veces las iniciales (3 x 3 casillas). Acción = operador que recibe la mitad de los hijos las 75 generaciones siguientes.
Premio = lo que sube el mejor de la generación (media de 50) en ese tramo, menos lo que subieron en promedio las corridas de la tanda 0 en el mismo tramo.
"""
import os, subprocess, sys, time
import numpy as np, pandas as pd
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPS = "perturb_w reassign_w add_conn add_node toggle flip_polarity neuron_type i_offset tau del_conn del_node".split()
ENV = {"idp": "mjidp", "hopper": "mjhopper_h0", "walker": "mjwalker_h0"}; UNI = {"idp": 187, "hopper": 125, "walker": 125}; U = {"idp": "s", "hopper": "m", "walker": "m"}
CN, CC, GAMMA, N0 = [1.25, 3.0], [0.4, 1.5], 0.95, 10.0
EPS = {1: .3, 2: .2, 3: .1, 4: .1}; TANDA = 40; SEM = {"q": 2101, "sarsa": 2301, "gemelo": 2501}; PRIO = {"q": "14y7w1", "gemelo": "14y7w2", "ppo": "14y7w3", "sarsa": "14y7w4"}
ANTES = {("q", "idp"): "14y7w0ad", ("sarsa", "idp"): "14y7w0ae", ("ppo", "idp"): "14y7w0af", ("gemelo", "idp"): "14y7w0ag", ("q", "hopper"): "14y7w0b1"}   # el péndulo, que es barato, primero con todos; después Hopper y Walker2d (24 dic, 00:25)
prio = lambda algo, robot: ANTES.get((algo, robot), PRIO[algo])
casilla = lambda n, c, algo: np.zeros(len(n), int) if algo == "gemelo" else np.digitize(n, CN, right=True) * 3 + np.digitize(c, CC, right=True)

def carpeta(algo, t, robot, i):
    p = f"RL0_{robot}" if t == 0 else f"RL{algo}{t}_{robot}"; e, s = (i + 1, 2001 + i) if t == 0 else (SEM[algo] - 2000 + (t - 1) * TANDA + i, SEM[algo] + (t - 1) * TANDA + i)
    return f"runs_cluster/AR_{p}_{robot}/{ENV[robot]}/e{e:04d}/s{s}"
def lee(d):
    x = pd.read_csv(d + "/politica.csv"); return dict(n=x.neur.to_numpy(), c=x.conns.to_numpy(), a=x.accion.to_numpy(int), T=x.Tb.to_numpy())

def aprende(E, tandas, algo, base):
    """Tabla Q por repetición de toda la experiencia hasta que deja de cambiar. SARSA usa la acción que de verdad siguió y olvida la mitad de lo anterior en cada tanda."""
    nc = 1 if algo == "gemelo" else 9; S, A, R, S2, A2, W = [], [], [], [], [], []; ult = max(tandas)
    for e, t in zip(E, tandas):
        s = casilla(e["n"], e["c"], algo); S.append(s[:-1]); A.append(e["a"][:-1]); R.append(np.diff(e["T"]) - base[: len(s) - 1]); S2.append(s[1:]); A2.append(e["a"][1:]); W.append(np.full(len(s) - 1, .5 ** (ult - t) if algo == "sarsa" else 1.))
    S, A, R, S2, A2, W = map(np.concatenate, (S, A, R, S2, A2, W)); k = S * 11 + A; n = np.bincount(k, W, nc * 11); Q = np.zeros((nc, 11))
    for _ in range(3000):
        fut = Q[S2, A2] if algo == "sarsa" else Q[S2].max(1); q = (np.bincount(k, W * (R + GAMMA * fut), nc * 11) / (n + N0)).reshape(nc, 11)
        if np.abs(q - Q).max() < 1e-9: break
        Q = q
    return Q, n.reshape(nc, 11)
def escribe(f, Q, eps, robot, algo):
    acc = "\n".join("m " + " ".join("0.5" if i == a else "0.05" for i in range(11)) for a in range(11)); cab = "vars 1 3" if algo == "gemelo" else "vars 2 3 5"
    cor = "tabla 0" if algo == "gemelo" else f"tabla {len(CN)} {' '.join(map(str, CN))} {len(CC)} {' '.join(map(str, CC))}"
    open(f + ".tmp", "w").write(f"politica 1\nescala {UNI[robot]} H 4 piso 0.005 paso 1 temp 0 eps {eps} directa 0\n{cab}\nacciones 11\n{acc}\n{cor}\n" + "\n".join(" ".join(f"{v:.9f}" for v in r) for r in Q) + "\nend\n"); os.replace(f + ".tmp", f)

def base0(E0): return np.mean([np.diff(e["T"]) for e in E0], axis=0)
def listo(d): return os.path.exists(d + "/generalization.txt") and os.path.getsize(d + "/generalization.txt") > 0
def espera(L):
    while not all(map(listo, L)): time.sleep(60)
def examen(d): return float(dict(l.split("=", 1) for l in open(d + "/generalization.txt").read().split("\n") if "=" in l)["test_mean"])
def carga(algo, robot, hasta):
    D = [(t, carpeta(algo, t, robot, i)) for t in range(hasta + 1) for i in range(100 if t == 0 else TANDA)]; D = [(t, d) for t, d in D if listo(d)]; return [lee(d) for _, d in D], [t for t, _ in D], [d for _, d in D]
def muestra(Q, n, algo):
    nn, cc = ["hasta 1.25 x", "1.25 a 3 x", "más de 3 x"], ["pocas", "normales", "muchas"]
    for s in range(len(Q)):
        o = np.argsort(-Q[s]); r = "" if algo == "gemelo" else f"neuronas {nn[s // 3]:13s} conexiones {cc[s % 3]:9s}"; print(f"  {r} visitas {int(n[s].sum()):6d}  mejores: " + ", ".join(f"{OPS[a]} {Q[s, a]:+.2f}" for a in o[:3]) + "   peores: " + ", ".join(f"{OPS[a]} {Q[s, a]:+.2f}" for a in o[-2:]))
def rinde(T, D, robot):
    for t in sorted(set(T)): x = np.array([examen(d) for k, d in zip(T, D) if k == t]) / UNI[robot]; print(f"  tanda {t}: {len(x):3d} episodios, examen {x.mean():5.1f} ± {x.std(ddof=1) / len(x) ** .5:.1f} {U[robot]}, bajo la mitad del nivel sano: {100 * np.mean(x < .5 * SANO[robot]):.0f} %")
SANO = {"idp": 36.4, "hopper": 12.6, "walker": 10.8}

def prueba10(algo, robot, guarda, binario="build/neat_snn_R13"):
    """Con la política ya entrenada, encola las 10 peores mezclas del robot con las mismas semillas de la sección 35. Espera a que esas 10 estén elegidas."""
    f0, p, f = f"data/ciclo/P10ap_{robot}.txt", f"P10rl{algo}_{robot}", f"data/politica/rl/{algo}_{robot}.txt"
    while not os.path.exists(f0): time.sleep(120)
    L = [l.split("|") for l in open(f0) if "__ap" in l]; assert len(L) == 10, L
    if not os.path.exists(f"data/ciclo/{p}.txt"):
        guarda(f + ".final")                                   # el nombre definitivo aparece al final: es la señal de que este entrenamiento terminó
        with open(f"data/ciclo/{p}.txt", "w") as g:
            g.write(f"# Las 10 peores mezclas con el AOS con estado entrenado por refuerzo ({algo}), mismas semillas que los otros brazos (metodología, sección 56)\n# robots: {robot}\n# semillas: 1-5\n# gens: 7500\n# te: 75\n# reeval: 10\n# binario: {binario}\n")
            for b, o in L: m = b.split("__")[0]; g.write(f"{m}__rl{algo} | {o.split()[0]} {{h=4}} --selector static --probs @{m} --policy {f} --op-mask\n")
        os.replace(f + ".final", f); subprocess.run(["bash", "scripts_ciclo.sh", f"data/ciclo/{p}.txt"], env=dict(os.environ, RUN="cola", PRIO=prio(algo, robot) + "z", LC_ALL="C"), check=True)
    if algo != "gemelo": taller(algo, robot, f, binario)
    print("LISTA", flush=True)
def taller(algo, robot, f, binario):
    """Las 15 mezclas malas que no quedaron entre las 10 peores, 2 semillas nuevas cada una (las mismas para toda versión) y media corrida: ahí se elige entre versiones (metodología, sección 58)."""
    p = f"TALLER{algo}_{robot}"; L = lambda k: set(open(f"data/rates/azar100_{robot}_peores{k}.txt").read().split()); M = sorted(L(25) - L(10)); assert len(M) == 15, M
    if os.path.exists(f"data/ciclo/{p}.txt"): return
    with open(f"data/ciclo/{p}.txt", "w") as g:
        g.write(f"# Taller: {algo} en otras 15 mezclas malas, para elegir entre versiones sin mirar las 10 peores (metodología, sección 58)\n# robots: {robot}\n# semillas: 1-2\n# gens: 3750\n# te: 75\n# binario: {binario}\n")
        for i, m in enumerate(M): g.write(f"{m}__rl{algo} | {{s+{3000 + 2 * i}}} {{h=4}} --selector static --probs @{m} --policy {f} --op-mask\n")
    subprocess.run(["bash", "scripts_ciclo.sh", f"data/ciclo/{p}.txt"], env=dict(os.environ, RUN="cola", PRIO=prio(algo, robot) + "zz", LC_ALL="C"), check=True)

def entrena(algo, robot):
    M = [l.split()[1] for l in open("data/rates/azar_rl.txt")]; h = {"idp": 4, "hopper": 6, "walker": 6}[robot]; L0 = [carpeta(algo, 0, robot, i) for i in range(100)]; espera(L0)
    for t in range(1, 6):
        E, T, D = carga(algo, robot, t - 1); assert len(E) == 100 + (t - 1) * TANDA, (len(E), t); Q, n = aprende(E, T, algo, base0(E[:100])); print(time.strftime("%d %b %H:%M"), algo, robot, "tabla tras la tanda", t - 1, flush=True); muestra(Q, n, algo); rinde(T, D, robot); sys.stdout.flush()
        if t == 5: prueba10(algo, robot, lambda f: escribe(f, Q, 0, robot, algo)); return
        f = f"data/politica/rl/{algo}_{robot}_t{t}.txt"; escribe(f, Q, EPS[t], robot, algo); p = f"RL{algo}{t}_{robot}"; k0 = SEM[algo] - 2000 + (t - 1) * TANDA
        if not os.path.exists(f"data/ciclo/{p}.txt"):
            with open(f"data/ciclo/{p}.txt", "w") as g:
                g.write(f"# Entrenamiento por refuerzo ({algo}), tanda {t}, decisión al azar en {int(100 * EPS[t])} de cada 100 (metodología, sección 56)\n# robots: {robot}\n# semillas: 1-1\n# gens: 3750\n# te: 75\n# binario: build/neat_snn_R13\n")
                for i in range(TANDA): g.write(f"e{k0 + i:04d} | {{s+{1999 + k0 + i}}} {{h={h}}} --selector static --probs {M[k0 + i - 1]} --policy {f} --op-mask\n")
            subprocess.run(["bash", "scripts_ciclo.sh", f"data/ciclo/{p}.txt"], env=dict(os.environ, RUN="cola", PRIO=prio(algo, robot), LC_ALL="C"), check=True)
        espera([carpeta(algo, t, robot, i) for i in range(TANDA)])

# ---------------------------------------------------------------- comprobación en un NEAT de juguete
def juguete(M, politica, rng, K=50, efectos=None, vac=None, ruido=(.35, .5), n0=28., c0=132.):
    """M corridas a la vez de una red con el tamaño inicial de Hopper: los operadores la agrandan o la achican, y el robot avanza menos si está pelada o inflada."""
    N, C, lev, p = np.full(M, n0), np.full(M, c0), np.full(M, 2.), np.full((M, 11), 1 / 11); o = {k: [] for k in "ncaT"}
    for k in range(K + 1):
        if k: lev = lev + max(.02, .45 * np.exp(-k / 12)) + vac[casilla(N / n0, C / c0, "q")] / 50 + p @ efectos / 50 + rng.normal(0, ruido[1], M)
        nn, cc = [], []
        for b in range(3):                                     # tres bloques de 25 generaciones; el estado es la media de los dos últimos
            x = rng.multinomial(25, p); borra = np.minimum(x[:, 10], N + x[:, 3] - n0); N = N + x[:, 3] - borra; C = np.maximum(3, C + x[:, 2] + 2 * x[:, 3] - x[:, 9] - 1.2 * borra * C / N)
            if b: nn.append(N); cc.append(C)
        if k == 0: continue
        n, c = np.mean(nn, 0) / n0, np.mean(cc, 0) / c0; q = politica(n, c); a = (rng.random(M)[:, None] > np.cumsum(q, 1)).sum(1).clip(0, 10); p = np.full((M, 11), .05); p[np.arange(M), a] = .5
        for z, v in zip("ncaT", (n, c, a, lev + rng.normal(0, ruido[0], M))): o[z].append(v)
    o = {z: np.array(o[z]).T for z in "ncaT"}; return [{z: o[z][i].copy() for z in "ncaT"} for i in range(M)], lev     # cada episodio con su propia copia: antes guardaba la tabla entera de todos y agotaba la memoria
def prueba(reps=8):
    vac = np.array([-7, 1.5, 1, -8, -1, 0, -8, -3, -1.]); ef = np.array([1, 0, 2, -3, 0, 1, 1, 0, 0, -3, 0.]); az = lambda n, c: np.full((len(n), 11), 1 / 11); sal = {}; j = dict(efectos=ef, vac=vac)
    def pol(Q, algo, eps):
        def f(n, c): q = np.full((len(n), 11), eps / 11); q[np.arange(len(n)), Q[casilla(n, c, algo)].argmax(1)] += 1 - eps; return q
        return f
    for rep in range(reps):
        rng = np.random.default_rng(rep); E0, _ = juguete(100, az, rng, **j); b = base0(E0)
        for algo in ("q", "sarsa", "gemelo"):
            E, T = list(E0), [0] * 100
            for t in range(1, 5): Q, _ = aprende(E, T, algo, b); E += juguete(TANDA, pol(Q, algo, EPS[t]), rng, **j)[0]; T += [t] * TANDA
            Q, n = aprende(E, T, algo, b); sal.setdefault(algo, []).append(juguete(400, pol(Q, algo, 0), rng, K=100, **j)[1].mean())
            if rep == 0 and algo == "q": print("tabla del Q-learning en el juguete (primera repetición)"); muestra(Q, n, "q")
        sal.setdefault("al azar", []).append(juguete(400, az, rng, K=100, **j)[1].mean())
    print(f"nivel final en el juguete, {reps} repeticiones del entrenamiento completo:"); [print(f"  {k:8s} {np.mean(v):5.2f}  ({', '.join(f'{x:.1f}' for x in v)})") for k, v in sal.items()]

if __name__ == "__main__":
    os.chdir(AQUI)
    if sys.argv[1] == "prueba": prueba()
    elif sys.argv[1] == "entrena": entrena(sys.argv[2], sys.argv[3])
    else: E, T, D = carga(sys.argv[2], sys.argv[3], 4); Q, n = aprende(E, T, sys.argv[2], base0([e for e, t in zip(E, T) if t == 0])); muestra(Q, n, sys.argv[2]); rinde(T, D, sys.argv[3])
