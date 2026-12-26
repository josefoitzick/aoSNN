#!/usr/bin/env python3
"""AOS con estado con PPO (metodología, sección 56). En mullo, con ~/neat-venv/bin/python, dentro de neat-snn:

  python analysis/rl_ppo.py entrena idp      entrena solo: la tanda 0 es su primer lote; después, seis tandas de 40 con su propia política
  python analysis/rl_ppo.py mira idp         cuánto rindió cada tanda y qué operadores usa según el tamaño de la red
  python analysis/rl_ppo.py prueba           comprueba el gradiente y el aprendizaje en el NEAT de juguete de rl_aos.py

La misma decisión y el mismo premio que el Q-learning. Estado (el que calcula el binario R14): neuronas y conexiones en duplicaciones, nivel del robot en
episodios reservados y cuánto subió en las últimas 4 decisiones, fracción de neuronas calladas y especies. Política: una capa de 16 unidades y softmax sobre los 11 operadores.
"""
import json, os, subprocess, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rl_aos as R
VAR, COL = [11, 12, 1, 2, 8, 7], ["neur", "conns", "L", "trend", "silent", "species"]; H, LAM, CLIP, EPOCAS, LR, ENT, KL = 16, .95, .2, 10, .01, .001, .1; TANDAS, TANDA, SEM0 = 6, 40, 2701

class Red:
    """Una capa tanh y salida lineal, con Adam. La salida parte en cero: política pareja (la misma de la tanda 0) y valor cero."""
    def __init__(s, ni, no, rng, h=H): s.p = [rng.normal(0, 1 / np.sqrt(ni), (h, ni)), np.zeros(h), np.zeros((no, h)), np.zeros(no)]; s.m = [np.zeros_like(x) for x in s.p]; s.v = [np.zeros_like(x) for x in s.p]; s.t = 0
    def ve(s, X): s.X = X; s.h = np.tanh(X @ s.p[0].T + s.p[1]); return s.h @ s.p[2].T + s.p[3]
    def grad(s, g): d = (g @ s.p[2]) * (1 - s.h ** 2); return [d.T @ s.X, d.sum(0), g.T @ s.h, g.sum(0)]
    def paso(s, g):
        s.t += 1
        for i, x in enumerate(g): s.m[i] = .9 * s.m[i] + .1 * x; s.v[i] = .999 * s.v[i] + .001 * x * x; s.p[i] = s.p[i] - LR * (s.m[i] / (1 - .9 ** s.t)) / (np.sqrt(s.v[i] / (1 - .999 ** s.t)) + 1e-8)
def soft(z): z = np.exp(z - z.max(1, keepdims=True)); return z / z.sum(1, keepdims=True)
def ppo(pol, val, X, Xv, A, P0, r, rng):
    """X (corridas, tramos + 1, estado); A y P0 acción y probabilidad con que se tomó; r premio de cada tramo, ya sin el promedio de la tanda 0 y en desvíos."""
    M, K = r.shape; f = lambda Z: Z.reshape(-1, Z.shape[-1]); V = val.ve(f(Xv)).reshape(M, K + 1); G = np.zeros((M, K)); ac = 0
    for k in range(K - 1, -1, -1): ac = r[:, k] + R.GAMMA * V[:, k + 1] - V[:, k] + R.GAMMA * LAM * ac; G[:, k] = ac
    B = (G + V[:, :-1]).ravel(); ad = ((G - G.mean()) / (G.std() + 1e-8)).ravel(); X, Xv, A, P0 = f(X[:, :-1]), f(Xv[:, :-1]), A.ravel(), P0.ravel(); n = len(A); vivo = True
    for _ in range(EPOCAS):
        for q in np.array_split(rng.permutation(n), max(1, n // 512)):
            val.paso(val.grad(((val.ve(Xv[q])[:, 0] - B[q]) / len(q))[:, None]))
            if not vivo: continue
            p = soft(pol.ve(X[q])); pa = p[np.arange(len(q)), A[q]]; ra = pa / P0[q]; a = ad[q]; act = np.where(a > 0, ra < 1 + CLIP, ra > 1 - CLIP); oh = np.zeros_like(p); oh[np.arange(len(q)), A[q]] = 1; lp = np.log(np.maximum(p, 1e-12))
            pol.paso(pol.grad(((-(a * ra * act))[:, None] * (oh - p) + ENT * p * (lp - (p * lp).sum(1, keepdims=True))) / len(q)))
        pa = soft(pol.ve(X))[np.arange(n), A]; vivo = vivo and np.mean(np.log(P0 / np.maximum(pa, 1e-12))) < KL
    return float(np.mean(np.log(P0 / np.maximum(soft(pol.ve(X))[np.arange(n), A], 1e-12))))

def lee(d):
    x = pd.read_csv(d + "/politica.csv"); s = x[COL].to_numpy(float).copy(); s[:, :2] = np.log2(s[:, :2]); return s, x.accion.to_numpy(int), x.prob.to_numpy(float), x.Tb.to_numpy(float)
def carpeta(robot, t, i): return R.carpeta("ppo", 0, robot, i) if t == 0 else (lambda s: f"runs_cluster/AR_RLppo{t}_{robot}_{robot}/{R.ENV[robot]}/e{s - 2000:04d}/s{s}")(SEM0 + (t - 1) * TANDA + i)
class Agente:
    """Todo lo que cambia entre tandas. Se rehace desde cero con los mismos datos: el resultado no depende de si el entrenador se cortó."""
    def __init__(s, L0):
        S = np.array([x[0] for x in L0]); T = np.array([x[3] for x in L0]); s.base = np.diff(T, axis=1).mean(0); s.sd = (np.diff(T, axis=1) - s.base).std(); s.me, s.ds = np.nanmean(S.reshape(-1, S.shape[-1]), 0), np.nanstd(S.reshape(-1, S.shape[-1]), 0) + 1e-6
        s.rng = np.random.default_rng(7); s.pol, s.val = Red(S.shape[-1], 11, s.rng), Red(S.shape[-1] + 1, 1, s.rng)
    def norma(s, S): Z = (S - s.me) / s.ds; return np.where(np.isnan(Z), 0, Z)
    def aprende(s, L):
        X = s.norma(np.array([x[0] for x in L])); A, P, T = (np.array([x[i] for x in L]) for i in (1, 2, 3)); k = np.broadcast_to(np.linspace(-1, 1, X.shape[1])[None, :, None], X.shape[:2] + (1,))
        return ppo(s.pol, s.val, X, np.concatenate([X, k], 2), A[:, :-1], P[:, :-1], (np.diff(T, axis=1) - s.base) / s.sd, s.rng)
    def escribe(s, f, robot):
        acc = "\n".join("m " + " ".join("0.5" if i == a else "0.05" for i in range(11)) for a in range(11)); n = lambda v: " ".join(f"{x:.9g}" for x in np.asarray(v).ravel()); w = s.pol.p
        open(f + ".tmp", "w").write(f"politica 1\nescala {R.UNI[robot]} H 4 piso 0.005 paso 1 temp 1 eps 0 directa 0\nvars {len(VAR)} {' '.join(map(str, VAR))}\nacciones 11\n{acc}\nred {H}\n{n(s.me)}\n{n(s.ds)}\n{n(w[0])}\n{n(w[1])}\n{n(w[2])}\n{n(w[3])}\nend\n"); os.replace(f + ".tmp", f)
    def tabla(s, L):
        S = np.concatenate([x[0] for x in L]); P = soft(s.pol.ve(s.norma(S))); c = R.casilla(2 ** S[:, 0], 2 ** S[:, 1], "q"); nn, cc = ["hasta 1.25 x", "1.25 a 3 x", "más de 3 x"], ["pocas", "normales", "muchas"]
        for q in range(9):
            if (c == q).sum() > 20: p = P[c == q].mean(0); o = np.argsort(-p); print(f"  neuronas {nn[q // 3]:13s} conexiones {cc[q % 3]:9s} visitas {(c == q).sum():6d}  más: " + ", ".join(f"{R.OPS[a]} {100 * p[a]:.0f} %" for a in o[:4]) + "   menos: " + ", ".join(f"{R.OPS[a]} {100 * p[a]:.0f} %" for a in o[-3:]))

def entrena(robot, solo_mira=False):
    M = [l.split()[1] for l in open("data/rates/azar_rl.txt")]; h = {"idp": 4, "hopper": 6, "walker": 6}[robot]; D0 = [carpeta(robot, 0, i) for i in range(100)]; T, D = [0] * 100, list(D0)
    if solo_mira and not all(map(R.listo, D0)): print("falta la tanda 0"); return
    R.espera(D0); L = [lee(d) for d in D0]; ag = Agente(L)
    for t in range(1, TANDAS + 2):
        kl = ag.aprende(L); print(time.strftime("%d %b %H:%M"), "ppo", robot, f"tras la tanda {t - 1}, cambio de la política (KL) {kl:.3f}"); ag.tabla(L); R.rinde(T, D, robot); sys.stdout.flush()
        if t > TANDAS:
            if not solo_mira: R.prueba10("ppo", robot, lambda f: ag.escribe(f, robot), "build/neat_snn_R14")
            return
        f = f"data/politica/rl/ppo_{robot}_t{t}.txt"; D1 = [carpeta(robot, t, i) for i in range(TANDA)]; p = f"RLppo{t}_{robot}"
        if solo_mira and not all(map(R.listo, D1)): return
        if not os.path.exists(f"data/ciclo/{p}.txt"):
            ag.escribe(f, robot)
            with open(f"data/ciclo/{p}.txt", "w") as g:
                g.write(f"# Entrenamiento por refuerzo (PPO), tanda {t} (metodología, sección 56)\n# robots: {robot}\n# semillas: 1-1\n# gens: 3750\n# te: 75\n# binario: build/neat_snn_R14\n")
                for i in range(TANDA): s = SEM0 + (t - 1) * TANDA + i; g.write(f"e{s - 2000:04d} | {{s+{s - 1}}} {{h={h}}} --selector static --probs {M[s - 2001]} --policy {f} --op-mask\n")
            subprocess.run(["bash", "scripts_ciclo.sh", f"data/ciclo/{p}.txt"], env=dict(os.environ, RUN="cola", PRIO=R.prio("ppo", robot), LC_ALL="C"), check=True)
        R.espera(D1); L = [lee(d) for d in D1]; T += [t] * TANDA; D += D1

def prueba(reps=6):
    rng = np.random.default_rng(1); X = rng.normal(size=(40, 5)); n = Red(5, 3, rng); n.p[2] = rng.normal(size=(3, H)); C = rng.normal(size=(40, 3)); f = lambda: float((C * n.ve(X)).sum()); f(); g = n.grad(C); e = 0
    for i in range(4):
        for _ in range(6): k = tuple(rng.integers(0, d) for d in n.p[i].shape); o = n.p[i][k]; n.p[i][k] = o + 1e-5; a = f(); n.p[i][k] = o - 1e-5; b = f(); n.p[i][k] = o; e = max(e, abs((a - b) / 2e-5 - g[i][k]))
    print(f"gradiente: mayor diferencia con diferencias finitas {e:.1e}")
    vac = np.array([-7, 1.5, 1, -8, -1, 0, -8, -3, -1.]); ef = np.array([1, 0, 2, -3, 0, 1, 1, 0, 0, -3, 0.]); az = lambda n, c: np.full((len(n), 11), 1 / 11); j = dict(efectos=ef, vac=vac); sal = []
    def arma(E, P): return [(np.c_[np.log2(e["n"]), np.log2(e["c"])], e["a"], P(e), e["T"]) for e in E]
    for rep in range(reps):
        rng = np.random.default_rng(rep); E, _ = R.juguete(100, az, rng, **j); L = arma(E, lambda e: np.full(len(e["a"]), 1 / 11)); ag = Agente(L); pi = lambda n, c: soft(ag.pol.ve(ag.norma(np.c_[np.log2(n), np.log2(c)]))); niv = []
        for t in range(TANDAS + 1):
            ag.aprende(L)
            if t < TANDAS: E, fin = R.juguete(TANDA, pi, rng, **j); L = arma(E, lambda e: pi(e["n"], e["c"])[np.arange(len(e["a"])), e["a"]])
        sal.append(R.juguete(400, pi, rng, K=100, **j)[1].mean())
    print(f"PPO en el juguete, {reps} repeticiones: {np.mean(sal):.2f}  ({', '.join(f'{x:.1f}' for x in sal)})     al azar 3.7, Q-learning 8.5")

if __name__ == "__main__":
    os.chdir(R.AQUI)
    if sys.argv[1] == "prueba": prueba()
    else: entrena(sys.argv[2], sys.argv[1] == "mira")
