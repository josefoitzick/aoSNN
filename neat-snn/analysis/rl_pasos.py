#!/usr/bin/env python3
"""AOS con estado por refuerzo, segunda versión: Q-learning de 10 pasos (metodología, sección 58.2). En mullo, con ~/neat-venv/bin/python, dentro de neat-snn:

  python analysis/rl_pasos.py entrena qn idp        entrena solo, igual que rl_aos.py (qn = Q-learning de 10 pasos; gemelon = el mismo sin mirar la red)
  python analysis/rl_pasos.py mira qn idp           muestra la tabla y cuánto rindió cada tanda
  python analysis/rl_pasos.py adelanta qn idp       corre ya la prueba final y el taller con lo que la tabla pide hoy; al terminar de entrenar valen sólo si la tabla final pide lo mismo
  python analysis/rl_pasos.py efecto idp            qué le queda al robot h tramos después de usar cada operador un tramo (tanda 0, decisiones al azar)
  python analysis/rl_pasos.py prueba                comprueba la cuenta y compara con la primera versión en el NEAT de juguete

Mismo estado (neuronas y conexiones en veces las iniciales, 3 x 3 casillas), mismas 11 acciones y mismas corridas que rl_aos.py. Cambia la cuenta (Q-learning de n pasos, Sutton y Barto, cap. 7):
  1. una decisión se premia por lo que el robot avanza en los 10 tramos que siguen y no en uno solo (el mismo plazo de la predicción registrada, analysis/rl_brujula.py), más lo que la tabla espera desde ahí;
  2. a ese premio se le resta lo que avanzaban las corridas al azar (tanda 0) desde ese mismo nivel y en ese mismo tramo: así una política que termina mal pierde puntos aunque sus decisiones se parezcan entre sí;
  3. cada casilla parte de lo aprendido sin mirar la red (peso de 200 decisiones) y se aparta de ahí sólo si sus datos lo piden.
Cortes de conexiones: 0.5 y 0.9 veces las iniciales. Sólo aprende de la tanda 0 y de sus propias tandas.
"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, pandas as pd, rl_aos as R
CN, CC, PASOS, GAMMA, N0, PESO = [1.25, 3.0], [0.5, 0.9], 10, 0.95, 10.0, 200.0
DE = {"qn": "q", "gemelon": "gemelo"}                          # semillas y mezclas de partida: las que tenía la primera versión de cada uno
R.PRIO.update(qn="14y7w1", gemelon="14y7w2"); R.ANTES.update({("qn", "idp"): "14y7w0ad", ("qn", "hopper"): "14y7w0b1", ("gemelon", "idp"): "14y7w0ag", ("qn", "walker"): "14y7w0aa1"})      # Walker2d, primero en la cola desde el 25 dic 2026
casilla = lambda n, c: np.digitize(n, CN, right=True) * 3 + np.digitize(c, CC, right=True)
CAB = "gen frac L trend neur grow conns best_neur species silent Tb Tm celda accion prob premio".split() + [f"pi_{a}" for a in range(11)] + ["p_" + o for o in R.OPS]

def carpeta(algo, t, robot, i): d = R.carpeta(DE[algo], t, robot, i); return d if t == 0 else d.replace(f"AR_RL{DE[algo]}{t}_", f"AR_RL{algo}{t}_")
tandas_de = lambda robot: [2, 3, 4] if robot == "idp" else [1, 2, 3, 4]      # en el péndulo la tanda 1 la gastó la primera versión y no se usa
def lee(d):
    f = d + "/politica.csv"; con = open(f).read(4) == "gen,"; x = pd.read_csv(f) if con else pd.read_csv(f, header=None, names=CAB)     # sin encabezado si se cortó antes de la primera decisión
    return dict(n=x.neur.to_numpy(), c=x.conns.to_numpy(), a=x.accion.to_numpy(int), T=x.Tb.to_numpy())

def aprende(E, tandas, algo):
    """Tabla Q de 10 pasos por repetición de toda la experiencia hasta que deja de cambiar."""
    T, n, c = (np.array([e[z] for e in E], float) for z in "Tnc"); A = np.array([e["a"] for e in E], int); az = np.array(tandas) == 0; r = np.diff(T, axis=1); m = r.shape[1]; K = np.minimum(PASOS, m - np.arange(m)); Y = np.zeros_like(r)
    for k in range(m): Y[:, k] = r[:, k:k + K[k]] @ GAMMA ** np.arange(K[k]); Y[:, k] -= np.polyval(np.polyfit(T[az, k], Y[az, k], 1), T[:, k])
    fin = np.arange(m) + K; g = np.broadcast_to(np.where(K == PASOS, GAMMA ** K, 0.), Y.shape).ravel()                    # donde la corrida se acaba antes de los 10 tramos no queda nada que esperar
    def tabla(S, nc, Q0, w0):
        k = (S[:, :m] * 11 + A[:, :m]).ravel(); N = np.bincount(k, minlength=nc * 11); B = np.bincount(k, Y.ravel(), nc * 11); s2 = S[:, fin].ravel(); Q = Q0.copy()
        for _ in range(3000):
            q = ((B + np.bincount(k, g * Q[s2].max(1), nc * 11) + w0 * Q0.ravel()) / (N + w0)).reshape(nc, 11)
            if np.abs(q - Q).max() < 1e-9: break
            Q = q
        return q, N.reshape(nc, 11)
    una = tabla(np.zeros(n.shape, int), 1, np.zeros((1, 11)), N0); return una if algo.startswith("gemelo") else tabla(casilla(n, c), 9, np.tile(una[0], (9, 1)), PESO)
def escribe(f, Q, eps, robot, algo):
    acc = "\n".join("m " + " ".join("0.5" if i == a else "0.05" for i in range(11)) for a in range(11)); una = len(Q) == 1
    cor = "tabla 0" if una else f"tabla {len(CN)} {' '.join(map(str, CN))} {len(CC)} {' '.join(map(str, CC))}"
    open(f + ".tmp", "w").write(f"politica 1\nescala {R.UNI[robot]} H 4 piso 0.005 paso 1 temp 0 eps {eps} directa 0\n{'vars 1 3' if una else 'vars 2 3 5'}\nacciones 11\n{acc}\n{cor}\n" + "\n".join(" ".join(f"{v:.9f}" for v in r) for r in Q) + "\nend\n"); os.replace(f + ".tmp", f)
def carga(algo, robot, hasta):
    D = [(t, carpeta(algo, t, robot, i)) for t in [0] + [t for t in tandas_de(robot) if t <= hasta] for i in range(100 if t == 0 else R.TANDA)]; D = [(t, d) for t, d in D if R.listo(d)]; return [lee(d) for _, d in D], [t for t, _ in D], [d for _, d in D]
def muestra(Q, n, robot):
    nn, cc = ["hasta 1.25 x", "1.25 a 3 x", "más de 3 x"], ["hasta 0.5 x", "0.5 a 0.9 x", "más de 0.9 x"]
    for s in range(len(Q)):
        o = np.argsort(-Q[s]); r = "sin mirar la red" if len(Q) == 1 else f"neuronas {nn[s // 3]:13s} conexiones {cc[s % 3]:12s}"; print(f"  {r} decisiones {int(n[s].sum()):6d}  mejores: " + ", ".join(f"{R.OPS[a]} {Q[s, a] - Q[s].mean():+.2f}" for a in o[:3]) + "   peores: " + ", ".join(f"{R.OPS[a]} {Q[s, a] - Q[s].mean():+.2f}" for a in o[-2:]) + f"  ({R.U[robot]})")

def manda(p, prio): subprocess.run(["bash", "scripts_ciclo.sh", f"data/ciclo/{p}.txt"], env=dict(os.environ, RUN="cola", PRIO=prio, LC_ALL="C"), check=True)
def pruebas(algo, robot, pol, sufijo=""):
    """Las 10 peores mezclas (semillas 1 a 5 de cada una, sección 35) y el taller (las otras 15 malas, 2 semillas nuevas, media corrida; sección 58), con la política `pol` y sin decisiones al azar."""
    b, pr = f"rl{algo}{sufijo}", R.prio(algo, robot); L = [l.split("|") for l in open(f"data/ciclo/P10ap_{robot}.txt") if "__ap" in l]; assert len(L) == 10, L; p = f"P10{b}_{robot}"
    if not os.path.exists(f"data/ciclo/{p}.txt"):
        with open(f"data/ciclo/{p}.txt", "w") as g:
            g.write(f"# Las 10 peores mezclas con el AOS con estado entrenado por refuerzo ({algo}), mismas semillas que los otros brazos (metodología, secciones 56 y 58.2)\n# robots: {robot}\n# semillas: 1-5\n# gens: 7500\n# te: 75\n# reeval: 10\n# binario: build/neat_snn_R13\n")
            for x, o in L: m = x.split("__")[0]; g.write(f"{m}__{b} | {o.split()[0]} {{h=4}} --selector static --probs @{m} --policy {pol} --op-mask\n")
        manda(p, pr + "z")
    if algo.startswith("gemelo"): return
    p = f"TALLER{b[2:]}_{robot}"; Z = lambda k: set(open(f"data/rates/azar100_{robot}_peores{k}.txt").read().split()); M = sorted(Z(25) - Z(10)); assert len(M) == 15, M
    if not os.path.exists(f"data/ciclo/{p}.txt"):
        with open(f"data/ciclo/{p}.txt", "w") as g:
            g.write(f"# Taller: {algo} en otras 15 mezclas malas, para elegir entre versiones sin mirar las 10 peores (metodología, sección 58)\n# robots: {robot}\n# semillas: 1-2\n# gens: 3750\n# te: 75\n# binario: build/neat_snn_R13\n")
            for i, m in enumerate(M): g.write(f"{m}__{b} | {{s+{3000 + 2 * i}}} {{h=4}} --selector static --probs @{m} --policy {pol} --op-mask\n")
        manda(p, "14y7w0b1zz" if robot == "walker" else pr + "zz")      # el taller de Walker2d queda al final de la cola, con el de Hopper
def pide(f):
    """Operador que elige una política en cada casilla."""
    L = open(f).read().split("\n"); i = next(k for k, l in enumerate(L) if l.startswith("tabla")); return [int(np.argmax([float(v) for v in l.split()])) for l in L[i + 1:] if l and l != "end"]
def adelanta(algo, robot):
    f = f"data/politica/rl/{algo}_{robot}_adelanto.txt"; assert not os.path.exists(f), "ya hay un adelanto"; E, T, D = carga(algo, robot, 4); assert (len(E) - 100) % R.TANDA == 0, "hay una tanda a medias"
    Q, n = aprende(E, T, algo); muestra(Q, n, robot); escribe(f, Q, 0, robot, algo); print("la tabla pide:", ", ".join(R.OPS[a] for a in pide(f))); pruebas(algo, robot, f)
def final(algo, robot, Q):
    f, a = f"data/politica/rl/{algo}_{robot}.txt", f"data/politica/rl/{algo}_{robot}_adelanto.txt"; escribe(f + ".final", Q, 0, robot, algo); vale = os.path.exists(a) and pide(a) == pide(f + ".final")
    print("la tabla final pide:", ", ".join(R.OPS[o] for o in pide(f + ".final"))); print("el adelanto vale: pide lo mismo en todas las casillas" if vale else "se corre la prueba con la tabla final" + (": el adelanto pedía otra cosa y no se usa" if os.path.exists(a) else ""))
    os.replace(f + ".final", f)
    if not vale:
        while not os.path.exists(f"data/ciclo/P10ap_{robot}.txt"): time.sleep(120)      # hasta que estén elegidas las 10 peores
        pruebas(algo, robot, f, "f" if os.path.exists(a) else "")
    print("LISTA", flush=True)

def entrena(algo, robot):
    M = [l.split()[1] for l in open("data/rates/azar_rl.txt")]; h = {"idp": 4, "hopper": 6, "walker": 6}[robot]; R.espera([carpeta(algo, 0, robot, i) for i in range(100)])
    for j, t in enumerate(tandas_de(robot) + [5]):
        E, T, D = carga(algo, robot, t - 1); assert len(E) == 100 + j * R.TANDA, (len(E), t); Q, n = aprende(E, T, algo); print(time.strftime("%d %b %H:%M"), algo, robot, f"tabla con {len(E)} episodios, antes de la tanda {t}" if t < 5 else f"tabla final, con {len(E)} episodios", flush=True); muestra(Q, n, robot); R.rinde(T, D, robot); sys.stdout.flush()
        if t == 5: final(algo, robot, Q); return
        f = f"data/politica/rl/{algo}_{robot}_t{t}.txt"; p = f"RL{algo}{t}_{robot}"; k0 = R.SEM[DE[algo]] - 2000 + (t - 1) * R.TANDA
        if not os.path.exists(f"data/ciclo/{p}.txt"):             # la tabla de una tanda se escribe una sola vez, antes de lanzarla
            escribe(f, Q, R.EPS[t], robot, algo)
            with open(f"data/ciclo/{p}.txt", "w") as g:
                g.write(f"# Entrenamiento por refuerzo ({algo}), tanda {t}, decisión al azar en {int(100 * R.EPS[t])} de cada 100 (metodología, sección 58.2)\n# robots: {robot}\n# semillas: 1-1\n# gens: 3750\n# te: 75\n# binario: build/neat_snn_R13\n")
                for i in range(R.TANDA): g.write(f"e{k0 + i:04d} | {{s+{1999 + k0 + i}}} {{h={h}}} --selector static --probs {M[k0 + i - 1]} --policy {f} --op-mask\n")
        if not os.path.exists(f"logs/cola/{R.prio(algo, robot)}_{p}.txt") and not all(R.listo(carpeta(algo, t, robot, i)) for i in range(R.TANDA)):
            manda(p, R.prio(algo, robot))
        R.espera([carpeta(algo, t, robot, i) for i in range(R.TANDA)])

def efecto(robot, hs=(1, 2, 3, 5, 7, 10, 15, 20, 30)):
    E, T, D = carga("qn", robot, 0); assert len(E) == 100, f"{robot}: {len(E)} de 100 episodios"; L = np.array([e["T"] for e in E]); A = np.array([e["a"] for e in E]); K = L.shape[1]; F = []
    for h in hs:
        Z = np.stack([L[:, k + h] - L[:, k] - np.polyval(np.polyfit(L[:, k], L[:, k + h] - L[:, k], 1), L[:, k]) for k in range(K - h)], 1); a = A[:, :K - h]
        for o in range(11): x = Z[a == o]; F.append((robot, h, R.OPS[o], x.mean(), x.std(ddof=1) / len(x) ** .5, len(x)))
    F = pd.DataFrame(F, columns="robot tramos operador efecto error n".split()); f = "results/rl_efecto.csv"; O = pd.read_csv(f) if os.path.exists(f) else F[:0]; pd.concat([O[O.robot != robot], F]).round(4).to_csv(f, index=False); print(F.pivot(index="operador", columns="tramos", values="efecto").reindex(R.OPS).round(2).to_string())

def prueba(reps=8):
    vac = np.array([-7, 1.5, 1, -8, -1, 0, -8, -3, -1.]); ef = np.array([1, 0, 2, -3, 0, 1, 1, 0, 0, -3, 0.]); az = lambda n, c: np.full((len(n), 11), 1 / 11); j = dict(efectos=ef, vac=vac); sal = {}
    def pol(Q, cas, eps):
        def f(n, c): q = np.full((len(n), 11), eps / 11); q[np.arange(len(n)), Q[cas(n, c) if len(Q) > 1 else np.zeros(len(n), int)].argmax(1)] += 1 - eps; return q
        return f
    # comprobación de la cuenta: con efectos conocidos, sin azar y sin que el tamaño importe, la tabla ordena los operadores como son
    rng = np.random.default_rng(1); E, _ = R.juguete(4000, az, rng, efectos=ef, vac=vac * 0, ruido=(0, 0)); Q, _ = aprende(E, [0] * 4000, "gemelon"); d = Q[0] - Q[0].mean(); e = .45 * (ef - ef.mean()) / 50; print("cuenta sin azar: efecto de cada operador en la tabla y el puesto a mano (por tramo):", np.round(d, 3), np.round(e, 3), " correlación", np.corrcoef(d, e)[0, 1].round(4))
    for rep in range(reps):
        rng = np.random.default_rng(rep); E0, _ = R.juguete(100, az, rng, **j); b = R.base0(E0)
        for algo in ("q", "qn", "gemelon"):
            E, T = list(E0), [0] * 100
            for u in range(1, 6):
                Q = R.aprende(E, T, algo, b)[0] if algo == "q" else aprende(E, T, algo)[0]; cas = (lambda n, c: R.casilla(n, c, "q")) if algo == "q" else casilla
                if u < 5: E += R.juguete(R.TANDA, pol(Q, cas, R.EPS[u]), rng, **j)[0]; T += [u] * R.TANDA
            sal.setdefault(algo, []).append(R.juguete(400, pol(Q, cas, 0), rng, K=100, **j)[1].mean())
    for k, v in sal.items(): print(f"  {k:8s} {np.mean(v):5.2f}  ({', '.join(f'{x:.1f}' for x in v)})")

if __name__ == "__main__":
    os.chdir(R.AQUI)
    if sys.argv[1] == "prueba": prueba()
    elif sys.argv[1] == "efecto": efecto(sys.argv[2])
    elif sys.argv[1] == "adelanta": adelanta(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "entrena": entrena(sys.argv[2], sys.argv[3])
    else: E, T, D = carga(sys.argv[2], sys.argv[3], 4); Q, n = aprende(E, T, sys.argv[2]); muestra(Q, n, sys.argv[3]); R.rinde(T, D, sys.argv[3])
