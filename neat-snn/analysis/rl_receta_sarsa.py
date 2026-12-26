#!/usr/bin/env python3
"""SARSA de 10 tramos con la receta común del rescate: AOS con estado por refuerzo que se corre al lado del Q-learning de ../tabular/receta_rescate.py.

  python3 sarsa_comun.py comprueba [robot...]     compara esta cuenta con una hecha decisión por decisión y mira si la solución exacta está bien condicionada; no lanza ninguna corrida

Todo es de receta_rescate.py (partidas, zonas, 60 % de los hijos, una tabla por corrida, premio a 10 tramos y su resta, tandas, voto, archivos) y se lee de ese módulo en cada llamada: si allá cambia una constante (también las zonas), aquí también.
Cambia una sola cosa, la que hace que sea SARSA: lo que se espera después del plazo es el valor del operador que esa corrida DE VERDAD usó ahí, y no el del mejor operador de esa zona. Vale igual para el punto de partida
sin mirar la red. La tanda al azar (tanda 0) es la misma que usa el Q-learning; las tandas 1 a 4 son propias.

  E = lista de episodios {n, c, a, T}, una fila por decisión (rl_pasos.lee); tandas = a qué tanda pertenece cada uno (0 = al azar)
  al_azar(M, rng)                  tanda 0: la misma función del Q-learning
  sortea(E, tandas, M, rng)        tandas 1 a 4: una tabla por corrida
  voto(E, tandas, rng)             al terminar; después politica_final(archivo, voto, escala)
  algo = "qr" (con estado) o "gemelor" (sin mirar la red), igual que en receta_rescate.py"""
import os, sys
import numpy as np
try: import rl_receta as R                                                     # así se llama la receta común dentro de analysis/ (este archivo ahí es rl_receta_sarsa.py)
except ImportError: sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../tabular")); import receta_rescate as R
al_azar, casilla, zona, una_sola, mezclas, politica_corrida, politica_final, lee_politica, OPS, NOMBRES = R.al_azar, R.casilla, R.zona, R.una_sola, R.mezclas, R.politica_corrida, R.politica_final, R.lee_politica, R.OPS, R.NOMBRES      # lo que no cambia
OLVIDO = 1.                                                                   # cuánto pesa una tanda por cada tanda que vino después: 1 = todas igual (lo elegido); 0.5 = la mitad
PLAZO = None                                                                  # plazo del premio sólo para SARSA: None = el de la receta común (R.PASOS); 35 = el que mejor le va a SARSA en el simulador, pero ahí ya cambian dos cosas frente al Q-learning
plazo = lambda: PLAZO or R.PASOS

def donde(e, nS):
    """Zona y operador de cada fila, como un solo número (zona x 11 + operador). La última fila no tiene tramos después, pero sí dice con qué operador iba a seguir la corrida; si la corrida lleva una tabla fija se toma de ella."""
    s = np.asarray(R.zona(e["n"], e["c"]), int) if nS > 1 else np.zeros(len(e["T"]), int); a = np.array(e["a"], int); z = R.zona(e["n"], e["c"]); u = a[:-1][z[:-1] == z[-1]]
    if len(u) and all(len(np.unique(a[:-1][z[:-1] == q])) == 1 for q in np.unique(z[:-1])): a[-1] = u[-1]
    return s * 11 + a
def cuentas(E, tandas, nS=None):
    """N y B, los de la receta común. T dice a qué zona llega cada decisión al final del plazo Y QUÉ OPERADOR se usó ahí: episodios x (zona, operador) x (zona, operador)."""
    nS = nS or R.NZ; h, g = plazo(), R.PASOS; R.PASOS = h
    try: N, B, _ = R.cuentas(E, tandas, nS)
    finally: R.PASOS = g
    X, L = len(E), nS * 11; T = np.zeros((X, L, L)); t = np.asarray(tandas); w = OLVIDO ** (t.max() - t)
    for i, e in enumerate(E): x = donde(e, nS); np.add.at(T[i], (x[:-h], x[h:]), R.GAMMA ** h)
    return N * w[:, None, None], B * w[:, None, None], T * w[:, None, None]
def resuelve(N, B, T):
    """La tabla exacta, un sistema lineal: Q = (B + T · Q del operador que se usó + PESO · Q sin mirar la red) / (N + PESO). Devuelve Q con estado y Q sin estado (repeticiones x 1 x 11), como receta_rescate.resuelve."""
    X, nS = N.shape[:2]; L = nS * 11; t1 = T.reshape(X, nS, 11, nS, 11).sum((1, 3)); una = np.linalg.solve(np.eye(11) * (N.sum(1) + R.N1)[:, None] - t1, B.sum(1)[..., None])[..., 0]
    if nS == 1: return una[:, None], una[:, None]
    Q = np.linalg.solve(np.eye(L) * (N.reshape(X, L) + R.PESO)[:, None] - T, (B + R.PESO * una[:, None]).reshape(X, L, 1)); return Q.reshape(X, nS, 11), una[:, None]
def aprende(E, tandas, algo="qr"):
    """Igual que receta_rescate.aprende: Q y decisiones por casilla (9 x 11; 1 x 11 si algo empieza con «gemelo»)."""
    N, B, T = cuentas(E, tandas, 1 if una_sola(algo) else None); Q, _ = resuelve(*(x.sum(0)[None] for x in (N, B, T))); n = N.sum(0); return (Q[0], n) if una_sola(algo) else (Q[0][R.ZONA], n[R.ZONA])
def remuestra(E, tandas, algo, W):
    """W: tablas x episodios, cuántas veces entra cada episodio en cada tabla. Devuelve tablas x zonas (tablas x 1 en el gemelo) con el operador preferido."""
    Q, _ = resuelve(*(np.tensordot(W, x, 1) for x in cuentas(E, tandas, 1 if una_sola(algo) else None))); return Q.argmax(2)
def sortea(E, tandas, M, rng, algo="qr"):
    """Tandas siguientes: una tabla por corrida, aprendida con los episodios ya corridos sorteados de nuevo. M x 9 (M x 1 en el gemelo)."""
    t = remuestra(E, tandas, algo, rng.poisson(1., (M, len(E))).astype(float)); return t if una_sola(algo) else t[:, R.ZONA]
def voto(E, tandas, rng, algo="qr"):
    """Qué parte de TABLAS tablas sorteadas de nuevo elige cada operador: 9 x 11 (1 x 11 en el gemelo)."""
    v = np.eye(11)[remuestra(E, tandas, algo, rng.poisson(1., (R.TABLAS, len(E))).astype(float))].mean(0); return v if una_sola(algo) else v[R.ZONA]

def a_mano(E, tandas, algo="qr", vueltas=20000, corte=1e-10):
    """La misma tabla sin usar nada de lo de arriba ni de receta_rescate.cuentas: recorre las decisiones una por una, junta el promedio de premio + valor de lo que se usó al final del plazo, y repite hasta que la tabla deja de cambiar."""
    az = [e for e, t in zip(E, tandas) if t == 0]; D = []; ult = max(tandas); H = plazo()
    for e, t in zip(E, tandas):
        m = len(e["T"]) - 1; s = [0 if una_sola(algo) else int(R.zona(np.array([x]), np.array([y]))[0]) for x, y in zip(e["n"], e["c"])]
        for k in range(m):
            h = min(H, m - k); g = lambda f: sum(R.GAMMA ** i * (f["T"][k + i + 1] - f["T"][k + i]) for i in range(h)); p = a_mano.rec.setdefault((id(az[0]), len(az), k), None) or np.polyfit([f["T"][k] for f in az if len(f["T"]) == m + 1], [g(f) for f in az if len(f["T"]) == m + 1], 1); a_mano.rec[(id(az[0]), len(az), k)] = tuple(p)
            D.append((s[k], int(e["a"][k]), OLVIDO ** (ult - t), g(e) - p[0] * e["T"][k] - p[1], (s[k + h], int(e["a"][k + h])) if h == H else None))
    def repite(nS, Q0, w0):
        Q = Q0.copy()
        for v in range(vueltas):
            A, B = w0 * Q0, np.full(Q0.shape, float(w0))
            for s, a, w, y, f in D: s = s if nS > 1 else 0; A[s, a] += w * (y + (R.GAMMA ** H * Q[f[0] if nS > 1 else 0, f[1]] if f else 0.)); B[s, a] += w
            q = A / B; d = np.abs(q - Q).max(); Q = q
            if d < corte: break
        return Q, v + 1
    q1, v1 = repite(1, np.zeros((1, 11)), R.N1)
    if una_sola(algo): return q1, v1
    q, v = repite(R.NZ, np.repeat(q1, R.NZ, 0), R.PESO); return q[R.ZONA], v
a_mano.rec = {}
def comprueba(robot):
    """¿La solución exacta es la de la cuenta decisión por decisión? ¿Está bien condicionada, también en las tablas sorteadas de nuevo? ¿El archivo de política dice lo que debe?"""
    global OLVIDO, PLAZO
    import compara as S, tempfile; s = S.Sim(robot, [1, 2]); rng = np.random.default_rng(5); q = lambda x, y: float(np.abs(x - y).max()); peor = {}; vu = 0; cond = 0.; margen = 1e9; val = 0.
    def junta(k, x): peor[k] = max(peor.get(k, 0.), x)
    for rep in range(3):
        a_mano.rec.clear(); E, t = S.tanda(s, al_azar(R.TANDAS[0], rng), np.full(R.TANDAS[0], rep % 2), [rep, 0]), [0] * R.TANDAS[0]
        for u, M in enumerate(R.TANDAS[1:], 1):
            E, t = E + S.tanda(s, sortea(E, t, M, rng), np.full(M, rep % 2), [rep, u]), t + [u] * M
            if u not in (1, 4): continue
            for OLVIDO, PLAZO in ((1., None), (.5, None), (1., 35)):
                a_mano.rec.clear()
                for algo in ("qr", "gemelor"):
                    Q, n = aprende(E, t, algo); z, v = a_mano(E, t, algo); junta("tabla con estado" if algo == "qr" else "tabla sin mirar la red", q(Q, z)); vu = max(vu, v); val = max(val, float(np.abs(Q).max())); W = np.vstack([np.ones((1, len(E))), rng.poisson(1., (200, len(E)))]); N, B, T = (np.tensordot(W, x, 1) for x in cuentas(E, t, 1 if algo != "qr" else None)); L = N.shape[1] * 11; A = np.eye(L) * (N.reshape(-1, L) + (R.PESO if algo == "qr" else R.N1))[:, None] - T; cond = max(cond, float(np.linalg.cond(A, np.inf).max())); margen = min(margen, float((A.sum(2)).min()))
                    junta("operador distinto en las tablas", float((remuestra(E, t, algo, W)[0] != (Q[R.UNA] if algo == "qr" else Q).argmax(1)).sum()))
            OLVIDO, PLAZO = 1., None
        E0 = [dict(e, a=np.r_[e["a"][:-1], 0]) for e in E]; junta("si la última fila viene sin operador", q(aprende(E0, t)[0], aprende(E, t)[0])); w = voto(E, t, rng); f = tempfile.mkdtemp() + "/pol.txt"; nn, cc = rng.uniform(.8, 5, 500), rng.uniform(.05, 2, 500); politica_final(f, w, 187); junta("archivo final", q(lee_politica(f, nn, cc), mezclas(w)[casilla(nn, cc)])); tb = sortea(E, t, 5, rng)[0]; politica_corrida(f, tb, 187); junta("archivo de una corrida", q(lee_politica(f, nn, cc), R.ACC[tb[casilla(nn, cc)]]))
    print(f"{robot} | mayor diferencia en 3 entrenamientos (tras la tanda 1 y la 4, con OLVIDO 1 y 0.5 y con PLAZO 35; valores de hasta {val:.0f}):", ", ".join(f"{k} {x:.1e}" for k, x in peor.items()), f"| la cuenta a mano necesitó hasta {vu} vueltas | número de condición del sistema, el peor de 7200 tablas sorteadas: {cond:.0f}; margen mínimo de una fila (diagonal menos el resto): {margen:.0f}", flush=True); assert max(peor.values()) < 1e-6, "NO coincide"
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "comprueba": [comprueba(r) for r in (sys.argv[2:] or ["idp", "hopper", "walker"])]; print("COINCIDE")
    else: print(__doc__)
