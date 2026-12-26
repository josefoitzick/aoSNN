#!/usr/bin/env python3
"""AOS con estado que aprende a rescatar corridas dañadas a la mitad (metodología, sección 59). En mullo, con ~/neat-venv/bin/python, dentro de neat-snn:

  python analysis/rl_rescate.py entrena rq idp       entrena solo: tanda al azar (la misma para todos los algoritmos), aprende, lanza la tanda siguiente, espera, y así hasta la política final
  python analysis/rl_rescate.py mira rq idp          muestra la tabla, cuánto rindió cada tanda y si aprendió algo, sin lanzar nada
  python analysis/rl_rescate.py azar idp             lanza sólo la tanda al azar
  python analysis/rl_rescate.py comprueba [robot]    revisa partidas, semillas, tablas y archivos de política sin lanzar nada

rq = Q-learning tabular; rs = SARSA; rp = PPO. El gemelo que no mira la red (rg) no se entrena aparte: aprende de los mismos episodios que rq y reparte los hijos según el valor de cada operador.
Un episodio parte de una de las 60 poblaciones que peor estaban en la generación 3750 del filtro, sin contar las de las 10 peores mezclas, que son las de la prueba, y sigue 3750 generaciones: 50 decisiones, una cada 75.
La receta (zonas, premio, cómo se explora, cómo se vota) está en rl_receta.py; aquí sólo se lanzan y se leen corridas."""
import os, subprocess, sys, time
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, rl_receta as Z
ROB = ("idp", "hopper", "walker"); ENV = dict(idp="mjidp", hopper="mjhopper_h0", walker="mjwalker_h0"); ESC = dict(idp=187, hopper=125, walker=125); UN = dict(idp="s", hopper="m", walker="m"); SANO = dict(idp=36.4, hopper=12.6, walker=10.8)
GEN0, GEN1, TE = 3750, 7500, 75
NUM = dict(azar=0, rq=1, rs=2, rp=3); SEM0 = 4000                              # semillas: 4001 a 4100 la tanda al azar; 4201 en adelante rq, 4401 rs, 4601 rp
HEBRAS = dict(idp=4, hopper=6, walker=6)
VERSION = dict(rq=1, rs=2, rp=3)                                               # con qué número entra cada algoritmo a la prueba (sección 59)
PRIO = {("prueba", "idp"): "14y7w0ae", ("prueba", "hopper"): "14y7w0af1", ("prueba", "walker"): "14y7w0af2", ("azar", "idp"): "14y7w1e", ("azar", "walker"): "14y7w1f", ("azar", "hopper"): "14y7w1g", ("rq", "idp"): "14y7w0ac", ("rq", "walker"): "14y7w0ad1", ("rq", "hopper"): "14y7w0ad2"}
POL = "data/politica/rescate"

def modulo(algo):
    if algo in ("azar", "rq"): return Z
    return __import__({"rs": "rl_receta_sarsa", "rp": "rl_receta_ppo"}[algo])

# ---------------------------------------------------------------- de dónde parte y con qué tabla corre cada episodio (todo queda fijado por números sorteados una sola vez)
def poblaciones(robot, cuantas=60):
    """Las 60 poblaciones de nivel más bajo en la generación 3750 entre las 90 mezclas que no son las 10 peores (todas sus semillas del filtro, 801 a 806). Infladas primero, cada grupo barajado una sola vez."""
    malas = set(open(f"data/rates/azar100_{robot}_peores10.txt").read().split()); assert len(malas) == 10
    d = pd.read_csv("results/poblaciones_nivel.csv"); d = d[(d.robot == robot) & ~d.mezcla.isin(malas)]; assert len(d) == 240 and d.mezcla.nunique() == 90, len(d); d = d.sort_values(["nivel", "mezcla", "semilla"]).head(cuantas)
    d = d.iloc[np.random.default_rng([59, ROB.index(robot)]).permutation(len(d))]; inf = Z.zona(d.neur.to_numpy(), d.conn.to_numpy()) == Z.NZ - 1; return [[(m, int(s)) for m, s, q in zip(d.mezcla, d.semilla, inf) if q == z] for z in (True, False)]
def partidas(robot, t):
    """De qué población parte cada episodio de la tanda t: se recorren las 60 en orden, volviendo a empezar cuando se acaban, y dentro de la tanda van primero las infladas. Las mismas para todos los algoritmos."""
    L = poblaciones(robot); inf = set(L[0]); o = L[0] + L[1]; o = [o[i] for i in np.random.default_rng([593, ROB.index(robot)]).permutation(len(o))]; a = sum(Z.TANDAS[:t]); P = [o[(a + i) % len(o)] for i in range(Z.TANDAS[t])]; return [x for x in P if x in inf] + [x for x in P if x not in inf]
def semilla(algo, t, i): return SEM0 + 1 + i if t == 0 else SEM0 + 1 + 200 * NUM[algo] + 40 * (t - 1) + i
def prueba_de(algo, t, robot): return f"RS0_{robot}" if t == 0 else f"RS{algo[1:]}{t}_{robot}"
def carpeta(algo, t, robot, i): return f"runs_cluster/AR_{prueba_de(algo, t, robot)}_{robot}/{ENV[robot]}/r{i:03d}/s{semilla(algo, t, i)}"
def politica(algo, t, robot, i): return f"{POL}/{prueba_de(algo, t, robot)}/r{i:03d}.txt"
def azar(algo, robot, t): return np.random.default_rng([590, NUM[algo] if t else 0, ROB.index(robot), t])

# ---------------------------------------------------------------- leer lo corrido
def listo(d): return all(os.path.exists(f"{d}/{f}.txt") and os.path.getsize(f"{d}/{f}.txt") > 0 for f in ("generalization", "generalization_post"))
def espera(L):
    while not all(map(listo, L)): time.sleep(60)
def examen(d, cual="generalization_post"): return next(float(l.split("=")[1]) for l in open(f"{d}/{cual}.txt") if l.startswith("test_mean="))
def lee(d, archivo=None):
    """Un episodio: tamaño de la red, operador pedido y nivel del robot en cada decisión. Con el archivo de política con que corrió, comprueba que el programa pidió lo que ahí dice (los cortes salen del archivo, así que sirve aunque después cambie la receta)."""
    x = pd.read_csv(d + "/politica.csv"); g = x.gen.to_numpy(int); assert len(g) == (GEN1 - GEN0) // TE + 1 and (g == np.arange(GEN0, GEN1 + 1, TE)).all(), (d, len(g), g[:2], g[-2:])
    e = dict(n=x.neur.to_numpy(float), c=x.conns.to_numpy(float), a=x.accion.to_numpy(int), T=x.Tb.to_numpy(float)); assert all(np.isfinite(e[k]).all() for k in "ncT"), d
    if archivo:
        L = open(archivo).read().split("\n"); w = next(l for l in L if l.startswith("tabla ")).split()[1:]; k = int(w[0]); borde = np.min([np.abs(x / float(v) - 1) for x, V in ((e["n"], w[1:1 + k]), (e["c"], w[2 + k:])) for v in V], 0) < 1e-5      # politica.csv trae 6 cifras: justo en el corte puede redondear al otro lado
        q = Z.lee_politica(archivo, e["n"], e["c"]).argmax(1); assert ((q == e["a"]) | borde)[:-1].all(), f"{d}: el programa pidió otra cosa que la tabla"
    return e
def lee_tabla(f):
    """Operador de cada casilla de una política de entrenamiento."""
    L = open(f).read().split("\n"); i = next(k for k, l in enumerate(L) if l.startswith("tabla")); return np.array([int(np.argmax([float(v) for v in l.split()])) for l in L[i + 1:] if l and l != "end"])
def carga(algo, robot, hasta):
    D = [(t, i, carpeta(algo, t, robot, i)) for t in range(hasta + 1) for i in range(Z.TANDAS[t])]; D = [x for x in D if listo(x[2])]
    return [lee(d, politica(algo, t, robot, i)) for t, i, d in D], [t for t, _, _ in D], [d for _, _, d in D]

# ---------------------------------------------------------------- mostrar
def muestra(Q, n, robot):
    for z in range(Z.NZ if len(Q) > 1 else 1):
        s = Z.UNA[z] if len(Q) > 1 else 0; o = np.argsort(-Q[s]); m = Q[s].mean()
        print(f"  {Z.NOMBRES[z] if len(Q) > 1 else 'sin mirar la red':18s} decisiones {int(n[s].sum()):6d}  mejores: " + ", ".join(f"{Z.OPS[a]} {Q[s, a] - m:+.2f}" for a in o[:4]) + "   peores: " + ", ".join(f"{Z.OPS[a]} {Q[s, a] - m:+.2f}" for a in o[-3:]) + f"  ({UN[robot]})")
def rinde(T, D, robot):
    for t in sorted(set(T)): x = np.array([examen(d) for k, d in zip(T, D) if k == t]) / ESC[robot]; print(f"  tanda {t}: {len(x):3d} episodios, examen {x.mean():5.1f} ± {x.std(ddof=1) / len(x) ** .5:.1f} {UN[robot]}, bajo la mitad del nivel sano: {100 * np.mean(x < .5 * SANO[robot]):.0f} %")
def aprendio(E, T, D, robot, ultimas=2, B=4000):
    """¿Las dos últimas tandas terminan más arriba que las corridas al azar, a igual nivel de partida y tipo de daño? Diferencia de examen con su intervalo de 95 %, sorteando corridas de nuevo. Sólo informa, no decide si se corre la prueba: en el simulador da «sí» también con una zona falsa y «no» en 11 a 21 de cada 100 entrenamientos de Hopper cuya tabla sirve."""
    T = np.array(T); y = np.array([examen(d) for d in D]) / ESC[robot]; X = np.c_[np.ones(len(E)), [e["T"][0] for e in E], [float(Z.zona(e["n"][:1], e["c"][:1])[0] == Z.NZ - 1) for e in E]]
    a, b = np.flatnonzero(T == 0), np.flatnonzero(T > max(T) - ultimas); f = lambda a, b: (y[b] - X[b] @ np.linalg.lstsq(X[a], y[a], rcond=None)[0]).mean(); rng = np.random.default_rng(0); r = np.array([f(rng.choice(a, len(a)), rng.choice(b, len(b))) for _ in range(B)]); lo, hi = np.quantile(r, [.025, .975]); d = f(a, b)
    print(f"  ¿aprendió? tandas {', '.join(map(str, sorted(set(T[b].tolist()))))} menos la tanda al azar, a igual partida: {d:+.1f} {UN[robot]} [{lo:+.1f}, {hi:+.1f}] -> {'SÍ' if lo > 0 else 'NO'}"); return bool(lo > 0)

# ---------------------------------------------------------------- lanzar
def manda(p, prio): subprocess.run(["bash", "scripts_ciclo.sh", f"data/ciclo/{p}.txt"], env=dict(os.environ, RUN="cola", PRIO=prio, LC_ALL="C"), check=True)
def prio(algo, robot): return PRIO.get((algo, robot), "14y7w1b0")
def escribe_tanda(algo, robot, t, tablas):
    """Las políticas (una por corrida) y el archivo de la tanda. Se escribe una sola vez: relanzar no cambia nada."""
    p = prueba_de(algo, t, robot); f = f"data/ciclo/{p}.txt"; M = Z.TANDAS[t]; P = partidas(robot, t); assert len(tablas) == M == len(P)
    if os.path.exists(f): return p
    os.makedirs(f"{POL}/{p}", exist_ok=True)
    for i in range(M): Z.politica_corrida(politica(algo, t, robot, i), tablas[i], ESC[robot]); assert (lee_tabla(politica(algo, t, robot, i)) == tablas[i]).all()
    with open(f + ".tmp", "w") as g:
        g.write(f"# Entrenamiento del rescate ({'tablas al azar, las mismas para todos los algoritmos' if t == 0 else algo}), tanda {t} (metodología, sección 59). Escrito por rl_rescate.py\n# robots: {robot}\n# semillas: 1-1\n# gens: {GEN1}\n# te: {TE}\n# binario: build/neat_snn_R13\n# desde: runs_cluster/AZ100_{{robot}}/{{env}}/{{de}}/s{{s}}@{GEN0}\n")
        for i, (m, s) in enumerate(P): g.write(f"r{i:03d} | {{s+{semilla(algo, t, i) - 1}}} {{de={m}}} {{sde={s}}} {{h={HEBRAS[robot]}}} --selector static --probs @{m} --policy {politica(algo, t, robot, i)} --op-mask\n")
    os.replace(f + ".tmp", f); return p
def lanza(algo, robot, t, tablas):
    p = escribe_tanda(algo, robot, t, tablas); pr = prio("azar" if t == 0 else algo, robot); L = [carpeta(algo, t, robot, i) for i in range(Z.TANDAS[t])]
    if not os.path.exists(f"logs/cola/{pr}_{p}.txt") and not all(map(listo, L)): manda(p, pr)
def tanda0(robot): lanza("azar", robot, 0, Z.al_azar(Z.TANDAS[0], azar("azar", robot, 0)))
def entrena(algo, robot):
    Y = modulo(algo); nt = len(Z.TANDAS)
    if algo == "rq": tanda0(robot)                                             # la tanda al azar la lanza el Q-learning; los demás la esperan
    for t in range(1, nt + 1):
        espera([carpeta(algo, t - 1, robot, i) for i in range(Z.TANDAS[t - 1])]); E, T, D = carga(algo, robot, t - 1); assert len(E) == sum(Z.TANDAS[:t]), (len(E), t)
        Q, n = Y.aprende(E, T); print(time.strftime("%d %b %H:%M"), algo, robot, f"tabla con {len(E)} episodios" + (f", antes de la tanda {t}" if t < nt else ", la final"), flush=True); muestra(Q, n, robot); rinde(T, D, robot); sys.stdout.flush()
        if t < nt: lanza(algo, robot, t, Y.sortea(E, T, Z.TANDAS[t], azar(algo, robot, t)))
    final(algo, robot, E, T, D)
def gemelo(E, T):
    """El gemelo que no mira la red: los mismos episodios, y reparte los hijos según el valor de cada operador (1 x 11), no por voto. Es el rival más fuerte que sale de los mismos datos sin mirar la red: el voto lo deja casi con un solo operador."""
    Q = Z.aprende(E, T, "gemelo")[0]; w = np.exp(2 * (Q - Q.max()) / Q.std()); return w / w.sum()
def final(algo, robot, E, T, D):
    """La política terminada y, con el Q-learning, la de su gemelo. Queda anotada con su md5 antes de cualquier prueba, y la prueba corre siempre."""
    Y = modulo(algo); rng = np.random.default_rng([591, NUM[algo], ROB.index(robot)]); f = f"{POL}/{algo}_{robot}.txt"; v = Y.voto(E, T, rng); Y.politica_final(f + ".final", v, ESC[robot]); ok = aprendio(E, T, D, robot); L = [f]
    for z in range(Z.NZ): print(f"  {Z.NOMBRES[z]:12s}: " + ", ".join(f"{Z.OPS[a]} {100 * v[Z.UNA[z], a]:.0f} %" for a in np.argsort(-v[Z.UNA[z]])[:4]))
    if algo == "rq": g = gemelo(E, T); L.append(f"{POL}/rg_{robot}.txt"); Z.politica_final(L[1], g, ESC[robot]); print("  gemelo      : " + ", ".join(f"{Z.OPS[a]} {100 * g[0, a]:.0f} %" for a in np.argsort(-g[0])[:4]))
    os.replace(f + ".final", f); subprocess.run(f"(date '+%F %T'; md5sum {' '.join(L)}) | tee -a logs/rl/rescate_md5.txt", shell=True, check=True); sys.stdout.flush()
    prueba(algo, robot); print("LISTA" if ok else "LISTA, aunque en el entrenamiento no se nota que haya aprendido (sólo informa: la prueba corre igual)", flush=True)
def prueba(algo, robot):
    """La prueba de la sección 59 con la política ya anotada: 60 poblaciones de las 10 peores mezclas. Con el Q-learning corre además su gemelo, salvo que la tabla pida lo mismo en todas las zonas."""
    import glob, genera_prueba as G
    c = G.pide(f"{POL}/{algo}_{robot}.txt"); v = str(VERSION[algo]); p = G.nombre(robot, 1, VERSION[algo]); con = algo == "rq" and len(set(c)) > 1
    if algo == "rq" and not con: print(f"  la tabla pide {c[0]} en las dos zonas: es una mezcla fija elegida para ese robot, el gemelo no se corre")
    if not os.path.exists(f"data/ciclo/{p}.txt"): subprocess.run([sys.executable, "analysis/genera_prueba.py", "--version", v, "--q", f"{POL}/{algo}_{{robot}}.txt"] + (["--gemelo", f"{POL}/rg_{{robot}}.txt"] if con else ["--sin-gemelo", robot]) + ["--robots", robot, "--sale", "data/ciclo"], check=True)
    if not glob.glob(f"logs/cola/*_{p}.txt"): manda(p, prio("prueba", robot))

def comprueba(robots):
    for r in robots:
        inf, no = poblaciones(r); P = [x for t in range(len(Z.TANDAS)) for x in partidas(r, t)]; malas = set(open(f"data/rates/azar100_{r}_peores10.txt").read().split()); usos = pd.Series(P).value_counts()
        assert not any(m in malas for m, _ in P); S = [semilla(a, t, i) for a in ("rq", "rs", "rp") for t in range(1, len(Z.TANDAS)) for i in range(Z.TANDAS[t])] + [semilla("azar", 0, i) for i in range(Z.TANDAS[0])]; assert len(set(S)) == len(S) and max(S) < 5000
        falta = [x for x in set(P) if os.path.isdir("runs_cluster") and not os.path.exists(f"runs_cluster/AZ100_{r}/{ENV[r]}/{x[0]}/s{x[1]}/ckpt/gen_{GEN0:05d}.txt")]; A = Z.al_azar(Z.TANDAS[0], azar("azar", r, 0))
        print(f"{r}: {len(inf)} poblaciones infladas y {len(no)} no infladas, de {len({m for m, _ in inf + no})} mezclas; infladas por tanda {[sum(x in set(inf) for x in partidas(r, t)) for t in range(len(Z.TANDAS))]}; cada una se usa {usos.min()} a {usos.max()} veces por algoritmo; faltan {len(falta)} puntos de control; semillas {min(S)} a {max(S)}, sin repetir; operadores en la tanda al azar, por zona: {[np.bincount(A[:, u], minlength=11).tolist() for u in Z.UNA]}")

if __name__ == "__main__":
    os.chdir(AQUI); os.makedirs("logs/rl", exist_ok=True)
    if sys.argv[1] == "comprueba": comprueba(sys.argv[2:] or ROB)
    elif sys.argv[1] == "azar": tanda0(sys.argv[2])
    elif sys.argv[1] == "entrena": entrena(sys.argv[2], sys.argv[3])
    else:
        a, r = sys.argv[2:4]; E, T, D = carga(a, r, len(Z.TANDAS) - 1); Q, n = modulo(a).aprende(E, T); muestra(Q, n, r); rinde(T, D, r)
        if max(T) > 0: aprendio(E, T, D, r)
