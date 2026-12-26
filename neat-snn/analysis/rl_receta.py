#!/usr/bin/env python3
"""AOS con estado por refuerzo para RESCATAR corridas dañadas a la mitad: Q-learning tabular de 10 tramos, la misma receta en los tres robots.

  python3 receta_rescate.py comprueba [robot...]     compara esta cuenta con la del simulador (tab.py) y con analysis/rl_pasos.py; no lanza ninguna corrida

Se usa igual que analysis/rl_pasos.py: E = lista de episodios, cada uno con n y c (neuronas y conexiones en veces las iniciales), a (operador pedido) y T (nivel del robot), una fila por decisión, tal como los
entrega rl_pasos.lee(carpeta) (columnas neur, conns, accion y Tb de politica.csv); tandas = a qué tanda pertenece cada episodio (0 = la tanda al azar).

Qué cambia respecto de la receta vigente (analysis/rl_pasos.py):
  1. los episodios parten de poblaciones dañadas de la generación 3750 (de las otras 90 mezclas, nunca de las 10 peores) y siguen hasta la 7500;
  2. la red cae en una de 2 zonas y no en 9 casillas: inflada (más de 1.25 veces las neuronas y más de 0.9 veces las conexiones) o no inflada (todas las demás);
  3. el premio no lleva descuento: lo que el robot sube en los 10 tramos que siguen más lo que la tabla espera desde ahí, menos lo que subían las corridas al azar desde ese mismo nivel y en ese mismo tramo;
  4. el punto de partida sin mirar la red pesa 10 decisiones y no 200;
  5. se explora por corrida y no por tramo: en la tanda al azar cada corrida lleva su propia tabla sorteada (un operador por zona) y no la suelta (al_azar); en las siguientes, cada corrida lleva la tabla que sale de
     sortear de nuevo los episodios ya corridos (sortea), así prueba más donde hay más duda; no hay decisiones sueltas al azar (eps 0);
  6. el operador elegido recibe el 60 % de los hijos y los otros diez el 4 % cada uno;
  7. la política final es por voto: de 100 tablas sacadas con ese mismo sorteo, en cada zona cada operador recibe hijos según cuántas lo eligen (voto, politica_final)."""
import os, sys
import numpy as np
OPS = "perturb_w reassign_w add_conn add_node toggle flip_polarity neuron_type i_offset tau del_conn del_node".split()
CN, CC = (1.25, 3.), (.5, .9)                                                 # los cortes de siempre (3 x 3 casillas): así sirven los archivos de política y las lecturas que ya existen
ZONA = np.array([0, 0, 0, 0, 0, 1, 0, 0, 1]); NOMBRES = ["no inflada", "inflada"]                          # de las 9 casillas (neuronas x conexiones) a las zonas. Con tres zonas (pelada, normal, inflada): [0, 0, 1, 0, 0, 2, 0, 0, 2]
NZ, UNA = int(ZONA.max()) + 1, [int(np.flatnonzero(ZONA == z)[0]) for z in range(ZONA.max() + 1)]          # cuántas zonas y una casilla de cada una
PASOS, GAMMA, N1, PESO, PARTE, TABLAS = 10, 1., 10., 10., .6, 100
TANDAS = (100, 40, 40, 40, 40)                                                # 260 corridas: la primera al azar y cuatro que corrigen
casilla = lambda n, c: np.digitize(n, CN, right=True) * 3 + np.digitize(c, CC, right=True)
zona = lambda n, c: ZONA[casilla(n, c)]
una_sola = lambda algo: algo.startswith("gemelo")                             # el gemelo: todo igual, pero sin mirar la red

def cuentas(E, tandas, nS=NZ):
    """Por episodio: decisiones N, premio B y zona donde termina el plazo T (episodios x zona x operador [x zona]). Los episodios que duran distinto se corrigen cada grupo con sus propias corridas al azar."""
    X = len(E); N, B, T = np.zeros((X, nS, 11)), np.zeros((X, nS, 11)), np.zeros((X, nS, 11, nS)); az = np.asarray(tandas) == 0; largo = np.array([len(e["T"]) for e in E])
    for L in np.unique(largo):
        g = np.flatnonzero(largo == L); b, n, c = (np.array([E[i][q] for i in g], float) for q in "Tnc"); a = np.array([E[i]["a"] for i in g], int); s = zona(n, c) if nS > 1 else np.zeros(n.shape, int); r = np.diff(b, axis=1); m = L - 1; K = np.minimum(PASOS, m - np.arange(m)); z = az[g]; assert z.sum() > 2, "faltan episodios al azar de este largo"
        for k in range(m):
            y = r[:, k:k + K[k]] @ GAMMA ** np.arange(K[k]); y = y - np.polyval(np.polyfit(b[z, k], y[z], 1), b[:, k]); N[g, s[:, k], a[:, k]] += 1; B[g, s[:, k], a[:, k]] += y
            if K[k] == PASOS: T[g, s[:, k], a[:, k], s[:, k + PASOS]] += GAMMA ** PASOS                    # donde la corrida se acaba antes de los 10 tramos no queda nada que esperar
    return N, B, T
def resuelve(N, B, T):
    """La tabla exacta: Q = (B + T · mejor Q de la zona a la que llega + PESO · Q sin mirar la red) / (N + PESO). N, B: repeticiones x zonas x 11. Devuelve Q con estado y Q sin estado (repeticiones x 1 x 11)."""
    X, nS = N.shape[:2]; n1, b1, t1 = N.sum(1) + N1, B.sum(1), T.sum((1, 3)); v = (b1 / np.maximum(n1 - t1, 1e-9)).max(1, keepdims=True); una = (b1 + t1 * v) / n1
    if nS == 1: return una[:, None], una[:, None]
    d = N + PESO; r, P = (B + PESO * una[:, None]) / d, T / d[..., None]; f, j = np.arange(X)[:, None], np.arange(nS)[None]; pi = np.repeat(una.argmax(1)[:, None], nS, 1)
    for _ in range(50):                                                       # mejora la tabla hasta que ninguna zona quiere cambiar de operador
        V = np.linalg.solve(np.eye(nS) * (1 + 1e-9) - P[f, j, pi], r[f, j, pi][..., None])[..., 0]; Q = r + (P @ V[:, None, :, None])[..., 0]; nu = Q.argmax(2); nu = np.where(Q[f, j, nu] > Q[f, j, pi] + 1e-10, nu, pi)
        if (nu == pi).all(): break
        pi = nu
    return Q, una[:, None]
def aprende(E, tandas, algo="qr"):
    """Misma interfaz que rl_pasos.aprende: devuelve Q y decisiones por casilla (9 x 11, con las casillas de una misma zona repetidas; 1 x 11 si algo empieza con «gemelo»), así que sirven rl_pasos.muestra y pide."""
    N, B, T = cuentas(E, tandas, 1 if una_sola(algo) else NZ); Q, _ = resuelve(*(x.sum(0)[None] for x in (N, B, T))); n = N.sum(0); return (Q[0], n) if una_sola(algo) else (Q[0][ZONA], n[ZONA])
def remuestra(E, tandas, algo, W):
    """W: tablas x episodios, cuántas veces entra cada episodio en cada tabla. Devuelve tablas x zonas (tablas x 1 en el gemelo) con el operador preferido."""
    Q, _ = resuelve(*(np.tensordot(W, x, 1) for x in cuentas(E, tandas, 1 if una_sola(algo) else NZ))); return Q.argmax(2)
def al_azar(M, rng, algo="qr"):
    """Tanda 0: una tabla por corrida, con un operador en cada zona, que dura toda la corrida. M x 9 (M x 1 en el gemelo). Los 11 operadores salen por bloques barajados: cada uno aparece el mismo número de veces en cada zona (uno más o uno menos),
    también dentro de las corridas que parten infladas, que van primero en la tanda. Con un sorteo suelto, en Hopper «borrar neurona» salía 4 veces de 100 para la red inflada."""
    b = lambda: np.concatenate([rng.permutation(11) for _ in range(M // 11 + 1)])[:M]; return b()[:, None] if una_sola(algo) else np.stack([b() for _ in range(NZ)], 1)[:, ZONA]
def sortea(E, tandas, M, rng, algo="qr"):
    """Tandas siguientes: una tabla por corrida, aprendida con los episodios ya corridos sorteados de nuevo (cada uno entra 0, 1, 2... veces). M x 9 (M x 1 en el gemelo)."""
    t = remuestra(E, tandas, algo, rng.poisson(1., (M, len(E))).astype(float)); return t if una_sola(algo) else t[:, ZONA]
def voto(E, tandas, rng, algo="qr"):
    """Qué parte de TABLAS tablas sorteadas de nuevo elige cada operador: 9 x 11 (1 x 11 en el gemelo)."""
    v = np.eye(11)[remuestra(E, tandas, algo, rng.poisson(1., (TABLAS, len(E))).astype(float))].mean(0); return v if una_sola(algo) else v[ZONA]
ACC = np.full((11, 11), (1 - PARTE) / 10) + np.eye(11) * (PARTE - (1 - PARTE) / 10)                         # la mezcla de cada acción: el elegido recibe PARTE y los otros diez se reparten el resto
def mezclas(v): return v @ ACC                                                # del voto a la mezcla de cada casilla

def _archivo(f, acc, filas, escala):
    una = len(filas) == 1; cor = "tabla 0" if una else f"tabla 2 {CN[0]} {CN[1]} 2 {CC[0]} {CC[1]}"; r = lambda x: " ".join(f"{y:.9g}" for y in x)
    open(f + ".tmp", "w").write(f"politica 1\nescala {escala} H 4 piso 0.005 paso 1 temp 0 eps 0 directa 0\n{'vars 1 3' if una else 'vars 2 3 5'}\nacciones {len(acc)}\n" + "\n".join("m " + r(a) for a in acc) + f"\n{cor}\n" + "\n".join(r(q) for q in filas) + "\nend\n"); os.replace(f + ".tmp", f)
def politica_corrida(f, tabla, escala):
    """Archivo --policy de UNA corrida de entrenamiento (una fila de al_azar o de sortea). Las acciones 0 a 10 son los operadores, así «accion» de politica.csv se lee como siempre."""
    _archivo(f, ACC, np.eye(11)[np.asarray(tabla)], escala)
def politica_final(f, v, escala):
    """Archivo --policy de la política final: v = lo que devuelve voto(). Cada casilla pide su propia mezcla (aquí acción = casilla, no operador)."""
    _archivo(f, mezclas(v), np.eye(len(v)), escala)
def lee_politica(f, n, c):
    """Lo que hace el programa con el archivo (loadPolicy y policyScores de src/population.cpp): la mezcla que pide para cada par de neuronas y conexiones. Sólo para comprobar."""
    t = open(f).read().split(); i = t.index("vars"); nv = int(t[i + 1]); V = [int(x) for x in t[i + 2:i + 2 + nv]]; i = t.index("acciones"); na = int(t[i + 1]); A = np.array([[float(x) for x in t[i + 3 + 12 * a:i + 14 + 12 * a]] for a in range(na)]); i = t.index("tabla") + 1; cor = []
    for _ in range(nv): k = int(t[i]); cor.append([float(x) for x in t[i + 1:i + 1 + k]]); i += 1 + k
    q = np.array([float(x) for x in t[i:-1]]).reshape(-1, na); s = np.zeros(len(n), int)
    if cor[0]:
        for j, w in enumerate(V): s = s * (len(cor[j]) + 1) + (np.asarray({3: n, 5: c}[w])[:, None] > np.array(cor[j]).reshape(1, -1)).sum(1)
    return A[q[s].argmax(1)]

def comprueba(robot):
    """Con los mismos episodios simulados: ¿esta cuenta y la del simulador dan la misma tabla, el mismo gemelo, las mismas tablas sorteadas? ¿Y el mismo gemelo que rl_pasos.py si se le pone su descuento? ¿El archivo de política dice lo que debe?"""
    import tab as S, tempfile; sys.path.insert(0, os.path.abspath(S.AQT + "/../../../../../analysis")); import rl_pasos as P
    v = dict(S.BASE, exp0="tabla", exp="dudas", H=PASOS, gam=GAMMA, cuales="danadas", mapa=ZONA.tolist(), w0=PESO, N1=N1, f=PARTE, tandas=TANDAS); s = S.Sim(robot, [1, 2]); X = S.entrena(s, v, 2, 3); D, az = X["G"][0]; Z = S.sumas(X["G"], v, NZ); rng = np.random.default_rng(0); q = lambda x, y: float(np.abs(x - y).max())
    p = {k: 0. for k in ("tabla", "gemelo", "decisiones", "operadores distintos en 200 tablas sorteadas", "gemelo de rl_pasos.py", "archivo final", "archivo de una corrida")}
    for i in range(len(X["Q"])):
        E = [dict(n=D["n"][i, m], c=D["c"][i, m], T=D["b"][i, m], a=np.r_[D["a"][i, m], 0]) for m in range(len(az))]; t = [0 if z else 1 for z in az]; Q, n = aprende(E, t); g, _ = aprende(E, t, "gemelor"); W = rng.poisson(1., (200, len(E))).astype(float); N, B, T = (np.tensordot(W, z[i].astype(float), 1).reshape(200, NZ, 11, *y) for z, y in zip(Z, ((), (), (NZ,))))
        G = globals(); guarda = G["GAMMA"], G["PESO"]; G["GAMMA"], G["PESO"] = .95, 200.; h = aprende(E, t, "gemelor")[0]; G["GAMMA"], G["PESO"] = guarda; w = voto(E, t, rng); f = tempfile.mkdtemp() + "/pol.txt"; nn, cc = rng.uniform(.8, 5, 500), rng.uniform(.05, 2, 500); politica_final(f, w, 187); d1 = q(lee_politica(f, nn, cc), mezclas(w)[casilla(nn, cc)]); tb = sortea(E, t, 5, rng)[0]; politica_corrida(f, tb, 187); d2 = q(lee_politica(f, nn, cc), ACC[tb[casilla(nn, cc)]])
        for k, x in zip(p, (q(Q, X["Q"][i][ZONA]), q(g, X["U"][i]), q(n, X["n"][i][ZONA]), float((remuestra(E, t, "qr", W) != S.resuelve(N, B, T, v, NZ)[0].argmax(2)).sum()), q(h, P.aprende(E, t, "gemelon")[0]), d1, d2)): p[k] = max(p[k], x)
        if i == 0: print(robot, "| un ejemplo:", "; ".join(f"{NOMBRES[z]}: {OPS[Q[j].argmax()]} (voto: " + ", ".join(f"{OPS[k]} {100 * w[j, k]:.0f} %" for k in np.argsort(-w[j])[:3]) + ")" for z, j in enumerate(UNA)))
    print(robot, "| diferencia máxima en 4 entrenamientos:", ", ".join(f"{k} {x:.1e}" for k, x in p.items()), flush=True); assert max(p[k] for k in p) < 1e-6, "NO coincide"
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "comprueba": [comprueba(r) for r in (sys.argv[2:] or ["idp", "hopper", "walker"])]; print("COINCIDE")
    else: print(__doc__)
