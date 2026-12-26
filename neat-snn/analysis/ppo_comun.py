#!/usr/bin/env python3
"""PPO dentro de la receta común del rescate (../tabular/receta_rescate.py), para ponerlo al lado del Q-learning. Igual que él: las partidas, las zonas, la parte de los hijos que recibe el operador elegido, la resta
del premio por nivel y tramo, los tamaños de las tandas y la tanda al azar, que es la misma (receta_rescate.al_azar). Sólo cambia quién aprende.

  ag = aprende(E, tandas)              E = episodios (n, c, a, T, como los lee analysis/rl_pasos.py); tandas = 0 para los de la tanda al azar y 1, 2, 3, 4 para las que corrió este mismo PPO
  tablas(ag, M, rng)                   la tanda siguiente: el operador de cada casilla para cada una de las M corridas (M x 9, como receta_rescate.al_azar); se escribe con receta_rescate.politica_corrida
  politica_final(archivo, ag, escala)  la política terminada, escrita con receta_rescate.politica_final
  directo(E, tandas)                   lo que ganaron de punta a punta las corridas que llevaban cada operador: para revisar cualquier tabla
  python3 ppo_comun.py prueba          las comprobaciones (gradiente, ejemplo con respuesta conocida, archivos)

La política es una tabla de probabilidades, zonas x 11 operadores (softmax). Todas las constantes, también las zonas, se leen de receta_rescate.py.

QUÉ ES UNA DECISIÓN. Cada corrida sortea UN operador por zona, según la política, y no lo suelta. Se sortea una sola vez por zona, así que hay una sola decisión por zona visitada y por corrida: su probabilidad es la de la
política en esa zona (las zonas no visitadas no cuentan: su operador no se usó) y su premio es todo lo que pasa desde que la zona se visita por primera vez hasta el final de la corrida. En una cuenta tramo por tramo, los
tramos 2, 3, ... en la misma zona no son sorteos nuevos (su probabilidad, sabiendo lo que ya salió, es 1): tratarlos como decisiones aparte cuenta varias veces el mismo premio.
  ventaja = suma, desde la primera visita, de lam^(tramos desde la última vez en la zona) x (premio del tramo + valor del tramo siguiente - valor de este tramo)
Con lam = 1 los valores intermedios se cancelan y queda la suma de los premios menos el valor de la primera visita: es el gradiente exacto (se comprueba en «prueba»). Con lam menor se cuenta menos lo que pasó después de
dejar la zona, que depende más del operador de la otra zona."""
import os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (AQUI, os.path.abspath(AQUI + "/../tabular")) if p not in sys.path]
try: import rl_receta as Z                                                    # con ese nombre queda la receta cuando se copia a analysis/ (la usa rl_rescate.py)
except ImportError: import receta_rescate as Z
HP = dict(recorte=2.,        # una tanda no puede multiplicar ni dividir por más de esto la probabilidad de un operador (la razón de PPO se recorta en [1 / recorte, recorte])
          vueltas=60, paso=2.,                                                # pasos de gradiente por tanda y su tamaño
          entropia=.5,                                                        # premio por seguir sorteando parejo (la ventaja está medida en desvíos entre operadores). También puede ser una lista, un número por tanda
          critico="sostiene",# de dónde sale la ventaja. «sostiene»: de la tabla del Q-learning, evaluada con la política de ahora y sabiendo que la corrida no suelta su operador mientras siga en la zona (ver aprende_tabla);
                             # «tabla»: igual, pero como si a los 10 tramos volviera a sortear; «corrida»: el PPO de siempre, de lo que ganó cada corrida de la última tanda (ver decisiones)
          rondas=10,         # con la tabla: cuántas veces se rehace el crítico en cada tanda (las vueltas se reparten entre las rondas)
          # lo que sigue sólo cambia algo con critico="corrida"
          lam=1.,            # cuánto cuenta lo que pasa después de dejar la zona
          cuenta="corrida",  # «corrida»: una decisión por zona y corrida; «tramo»: cada tramo como si fuera un sorteo aparte, con GAE (sólo para comparar)
          memoria=False,     # True: usa también las tandas anteriores, cada una corregida por la probabilidad con que se sorteó
          nivel=False,       # True: el valor depende también del nivel del robot
          reparte=False,     # True: en la tanda siguiente cada operador recibe exactamente su parte de las corridas (la probabilidad de cada corrida no cambia)
          comun=0.,          # peso de una parte de la tabla que comparten todas las zonas (0 = cada zona por su cuenta)
          final="media")     # al terminar no se sortea: «media» = promedio de las mezclas según la probabilidad; «mejor» = la del operador más probable
CLASICO = dict(critico="corrida", recorte=2., entropia=0., lam=1., rondas=1)  # el PPO de siempre: cada tanda se usa una sola vez y la ventaja sale de lo que ganó cada corrida
def suave(u): e = np.exp(u - u.max(-1, keepdims=True)); return e / e.sum(-1, keepdims=True)
def grupos(E):
    """Los episodios, juntos los que duran lo mismo: lugares, T, n, c (episodios x tramos) y operador pedido."""
    largo = np.array([len(e["T"]) for e in E])
    for l in np.unique(largo): g = np.flatnonzero(largo == l); yield (g, *(np.array([E[i][q] for i in g], float) for q in "Tnc"), np.array([E[i]["a"] for i in g], int))
def gradiente(P, z, o, ad, p0, recorte, entropia=0., w=None):
    """Gradiente, respecto de los logits (zonas x 11), del objetivo de PPO: suma de w x min(razón x ventaja, razón recortada x ventaja), más entropia x entropía de la política."""
    nS = len(P); w = np.full(len(z), 1 / len(z)) if w is None else w; r = P[z, o] / p0; g = w * ad * r * np.where(ad > 0, r < recorte, r > 1 / recorte); G = np.bincount(z * 11 + o, g, nS * 11).reshape(nS, 11) - np.bincount(z, g, nS)[:, None] * P
    if entropia: lp = np.log(np.maximum(P, 1e-300)); G -= entropia * np.bincount(z, w, nS)[:, None] * P * (lp - (P * lp).sum(1, keepdims=True))
    return G
class Agente:
    def __init__(s, E0, algo="ppo", **hp):
        """E0: la tanda al azar, de donde sale la resta del premio de cada tramo: lo que subían esas corridas desde ese nivel y en ese tramo (una recta por tramo)."""
        s.h = dict(HP, **hp); s.una = Z.una_sola(algo); s.nS = 1 if s.una else Z.NZ; s.logit = np.zeros((s.nS, 11)); s.viejas = []; s.resta = {}; s.E, s.t = [], []; s.Q = np.zeros((s.nS, 11))      # Q: lo que gana cada operador en cada zona con la política de ahora (sólo con el crítico de tabla)
        for _, T, _, _, _ in grupos(E0): x, y = T[:, :-1], np.diff(T, axis=1); mx = x.mean(0); b = ((x - mx) * (y - y.mean(0))).sum(0) / np.maximum(((x - mx) ** 2).sum(0), 1e-9); s.resta[T.shape[1]] = (y.mean(0) - b * mx, b, mx)
    def P(s): return suave(s.logit)
    def decisiones(s, E, valor=True):
        """Una fila por corrida y zona visitada: zona, operador, ventaja y qué episodio es. El valor de una zona es lo que la política gana por tramo desde ahí (contando lo que viene después) por los tramos que quedan."""
        g_, lam = Z.GAMMA, s.h["lam"]; D = []; X = []; y = []
        for lug, T, n, c, a in grupos(E):
            m = T.shape[1] - 1; A, B, med = s.resta[m + 1]; R = np.diff(T, axis=1) - A - B * T[:, :m]; S = np.zeros((len(T), m), int) if s.una else Z.zona(n, c)[:, :m]; q = np.zeros(m); G = np.zeros_like(R); ac = 0.
            for k in range(m - 1, -1, -1): q[k] = 1 + (g_ * q[k + 1] if k < m - 1 else 0.); ac = R[:, k] + g_ * ac; G[:, k] = ac
            D.append((lug, R, S, q, a[:, :m], T[:, :m] - med)); X.append(np.concatenate([(np.eye(s.nS)[S] * q[:, None]), ((T[:, :m] - med) * q)[..., None]], 2).reshape(-1, s.nS + 1)); y.append(G.ravel())
        X, y = np.concatenate(X), np.concatenate(y); X = X if s.h["nivel"] else X[:, :-1]
        if valor: s.v = np.linalg.solve(X.T @ X + np.eye(X.shape[1]) * 1e-6 * len(X), X.T @ y)
        z_, o_, ad_, e_, mal, tot = [], [], [], [], 0, 0
        for lug, R, S, q, a, dT in D:
            N, m = R.shape; V = (s.v[S] + (s.v[-1] * dT if s.h["nivel"] else 0.)) * q; d = R + g_ * np.c_[V[:, 1:], np.zeros(N)] - V
            if s.h["cuenta"] == "tramo":
                gae = np.zeros_like(d); ac = 0.
                for k in range(m - 1, -1, -1): ac = d[:, k] + g_ * lam * ac; gae[:, k] = ac
            for z in range(s.nS):
                en = S == z; vis = np.flatnonzero(en.any(1))
                if not len(vis): continue
                f, k = np.nonzero(en[vis]); C = np.bincount(f * 11 + a[vis][f, k], minlength=len(vis) * 11).reshape(-1, 11); mal += (C.sum(1) - C.max(1)).sum(); tot += C.sum()
                if s.h["cuenta"] == "tramo": ad = np.where(en, gae, 0.)[vis].sum(1)
                else:
                    w = np.zeros((len(vis), m)); w_ = np.zeros(len(vis))
                    for k in range(m): w_ = np.where(en[vis, k], 1., w_ * lam); w[:, k] = w_      # 0 antes de la primera visita, 1 mientras la red está en la zona, lam^j si salió hace j tramos
                    k0 = en[vis].argmax(1); w = w * g_ ** (np.arange(m)[None] - k0[:, None]); ad = (w * d[vis]).sum(1)
                z_.append(np.full(len(vis), z)); o_.append(C.argmax(1)); ad_.append(ad); e_.append(lug[vis])
        assert mal <= .05 * tot, f"en {mal} de {tot} tramos la corrida no pidió el operador que tenía en esa zona: PPO necesita corridas que no sueltan su operador"
        return tuple(np.concatenate(x) for x in (z_, o_, ad_, e_))
    def aprende(s, E):
        """Una tanda corrida con la política de ahora: varias vueltas de gradiente sobre el objetivo recortado de PPO."""
        h = dict(s.h); P0 = s.P(); e = h["entropia"]; h["entropia"] = e[min(len(s.viejas), len(e) - 1)] if isinstance(e, (tuple, list)) else e; s.E = s.E + list(E); s.t += [len(s.viejas)] * len(E)
        if h["critico"] != "corrida": s.viejas.append(None); return s.aprende_tabla(P0, h)
        z, o, ad, ep = s.decisiones(E); s.viejas.append((z, o, ad, P0, ep, E)); c = np.ones(len(z)); s.n = np.bincount(z * 11 + o, minlength=s.nS * 11).reshape(s.nS, 11)
        if h["memoria"] == "valor": s.viejas = [(v[0], v[1], s.decisiones(v[5], False)[2], *v[3:]) for v in s.viejas]      # las decisiones viejas, con el valor de las zonas de la política de ahora
        if h["memoria"] == "corrida":                                         # cada corrida vieja pesa lo que hoy sería probable su tabla entera (todas las zonas que visitó), partido por lo probable que fue en promedio
            nt = np.array([len(v[5]) for v in s.viejas], float); c = []
            for v in s.viejas: q = np.ones((len(nt) + 1, len(v[5]))); [np.multiply.at(q[j], v[4], Q[v[0], v[1]]) for j, Q in enumerate([x[3] for x in s.viejas] + [P0])]; c.append((q[-1] / (nt @ q[:-1] / nt.sum()))[v[4]])
            z, o, ad = (np.concatenate([v[i] for v in s.viejas]) for i in range(3)); c = np.concatenate(c)
        elif h["memoria"]:                                                      # cada decisión vieja pesa la probabilidad de hoy partida por la probabilidad media con que se sorteó en todas las tandas
            nz = np.array([np.bincount(v[0], minlength=s.nS) for v in s.viejas]); pm = (nz[:, :, None] * np.array([v[3] for v in s.viejas])).sum(0) / np.maximum(nz.sum(0), 1)[:, None]; z, o, ad = (np.concatenate([v[i] for v in s.viejas]) for i in range(3)); c = P0[z, o] / pm[z, o]
        ad = (ad - (c * ad).sum() / c.sum()) / (((c * (ad - (c * ad).sum() / c.sum()) ** 2).sum() / c.sum()) ** .5 + 1e-9); p0 = P0[z, o]; w = c / c.sum()
        for _ in range(h["vueltas"]):
            G = gradiente(s.P(), z, o, ad, p0, h["recorte"], h["entropia"], w); s.logit = s.logit + h["paso"] * (G + h["comun"] * G.sum(0))
        return s
    def aprende_tabla(s, P0, h):
        """El crítico es la misma tabla del Q-learning (los mismos premios de 10 tramos, con todas las tandas), pero después del plazo espera lo que gana la política de ahora y no lo que ganaría la mejor tabla.
        «sostiene»: si la red sigue en la misma zona, la corrida sigue con su mismo operador. En cada ronda se rehace el crítico y se mueve la política; el recorte se mide siempre contra la política que corrió la última tanda."""
        N, B, T = (x.sum(0) for x in Z.cuentas(s.E, s.t, s.nS)); una = Z.resuelve(N[None], B[None], T[None])[1][0, 0]; d = N + Z.PESO; r, Q_ = (B + Z.PESO * una) / d, T / d[..., None]; s.n = N; wz = N.sum(1) / N.sum(); z, o = np.divmod(np.arange(s.nS * 11), 11); I = np.eye(s.nS)
        if h["critico"] == "sostiene": q = Q_[np.arange(s.nS)[:, None], np.arange(11)[None], np.arange(s.nS)[:, None]]; r = r / (1 - q); Q_ = Q_ * (1 - I[:, None]) / (1 - q)[..., None]
        for _ in range(h["rondas"]):
            P = s.P(); V = np.linalg.solve(I * (1 + 1e-9) - (P[..., None] * Q_).sum(1), (P * r).sum(1)); s.Q = r + Q_ @ V; A = s.Q - V[:, None]; A = A / ((wz[:, None] * P * A * A).sum() ** .5 + 1e-9)
            for _ in range(max(1, h["vueltas"] // h["rondas"])): s.logit = s.logit + h["paso"] * gradiente(s.P(), z, o, A.ravel(), P0.ravel(), h["recorte"], h["entropia"], wz[z] * P0.ravel())
        return s
    def reparto(s, final=None):
        """Lo que hace la política terminada: qué parte le toca a cada operador en cada casilla (9 x 11; 1 x 11 en el gemelo), como lo que devuelve receta_rescate.voto."""
        P = s.P(); v = np.eye(11)[P.argmax(1)] if (final or s.h["final"]) == "mejor" else P; return v if s.una else v[Z.ZONA]
def aprende(E, tandas, algo="ppo", **hp):
    """Rehace el agente desde cero, tanda por tanda. Como sólo depende de los episodios, la probabilidad con que se sorteó cada tanda se recupera sola y no hay que guardarla."""
    t = np.asarray(tandas); u = sorted(set(t.tolist())); assert u and u[0] == 0, "falta la tanda al azar (tanda 0)"; L = [[e for e, k in zip(E, t) if k == j] for j in u]; ag = Agente(L[0], algo, **hp); [ag.aprende(x) for x in L]; return ag
def tablas(ag, M, rng):
    P = ag.P()
    if ag.h["reparte"]: t = np.stack([rng.permutation(np.minimum(np.searchsorted(np.cumsum(p), (np.arange(M) + rng.random()) / M, side="right"), 10)) for p in P], 1)
    else: t = np.stack([rng.choice(11, M, p=p / p.sum()) for p in P], 1)
    return t if ag.una else t[:, Z.ZONA]
def politica_final(f, ag, escala): Z.politica_final(f, ag.reparto(), escala)

def directo(E, tandas):
    """Para revisar una tabla, la del Q-learning o la de PPO: lo que ganaron de punta a punta (desde que la zona se visita hasta el final) las corridas que llevaban cada operador en cada zona, frente a las demás de su misma tanda.
    No supone nada de lo que viene después, así que no se deja engañar por «inflar para después desinflar». Devuelve media, error y número de corridas (zonas x 11), en unidades del nivel. Pide corridas que no suelten su operador."""
    t = np.asarray(tandas); z, o, ad, e = Agente([x for x, k in zip(E, t) if k == 0], **CLASICO).decisiones(E); g = t[e] * Z.NZ + z; n = np.bincount(g); ad = ad - (np.bincount(g, ad) / np.maximum(n, 1))[g]; i = z * 11 + o; q = lambda x: np.bincount(i, x, Z.NZ * 11).reshape(Z.NZ, 11); n = q(np.ones(len(z))); m = q(ad) / np.maximum(n, 1); return m, np.sqrt(np.maximum(q(ad * ad) / np.maximum(n, 1) - m * m, 0) / np.maximum(n - 1, 1)), n
def juguete(tablas_, n0, rng=None, ruido=0., m=50):
    """Un robot de mentira en que se sabe la respuesta: tablas_ (corridas x zonas) y tamaño inicial de cada red. Red inflada: nivel bajo; borrar neurona la desinfla de a poco y de inmediato no se nota."""
    N = len(tablas_); f = np.arange(N); n, c = np.array(n0, float), np.ones(N); T = np.where(n > 1.25, 4.5, 5.5) + (.5 * rng.normal(size=N) if ruido else 0.); on, oc, oT, oa = [n], [c], [T], []; o_ = {q: i for i, q in enumerate(Z.OPS)}
    gn = np.zeros(11); gn[o_["add_node"]], gn[o_["del_node"]] = .06, -.08; gc = np.zeros(11); gc[o_["add_conn"]], gc[o_["del_conn"]] = .02, -.06; ef = np.zeros(11); ef[o_["add_conn"]], ef[o_["reassign_w"]], ef[o_["flip_polarity"]], ef[o_["perturb_w"]] = 6., 4., 2., -4.
    for _ in range(m):
        a = tablas_[f, Z.zona(n, c)] if tablas_.shape[1] > 1 else tablas_[:, 0]; meta = 20. / (1 + np.maximum(n - 1.25, 0)) * np.minimum(c / .9, 1) + ef[a]; T = np.maximum(T + .1 * (meta - T) + (ruido * rng.normal(size=N) if ruido else 0.), 0); n = np.maximum(n * np.exp(gn[a]), 1.); c = c * np.exp(gc[a]); on.append(n); oc.append(c); oT.append(T); oa.append(a)
    n, c, T, a = (np.array(x).T for x in (on, oc, oT, oa)); return [dict(n=n[i], c=c[i], T=T[i], a=np.r_[a[i], 0]) for i in range(N)]
def prueba():
    import itertools, tempfile; rng = np.random.default_rng(1); nS = Z.NZ
    # 1. el gradiente de la cuenta contra diferencias finitas
    u = rng.normal(0, .5, (nS, 11)); z, o, ad = rng.integers(0, nS, 500), rng.integers(0, 11, 500), rng.normal(size=500); p0 = suave(u + rng.normal(0, .5, u.shape))[z, o]; w = rng.random(500); w /= w.sum()
    def obj(u): P = suave(u); r = P[z, o] / p0; return (w * np.minimum(r * ad, np.clip(r, .5, 2.) * ad)).sum() - .03 * (w * (P * np.log(P)).sum(1)[z]).sum()
    num = lambda F, u, h=1e-6: np.array([[(F(u + h * np.eye(u.size)[i].reshape(u.shape)) - F(u - h * np.eye(u.size)[i].reshape(u.shape))) / (2 * h) for i in range(q * 11, q * 11 + 11)] for q in range(len(u))])
    G = gradiente(suave(u), z, o, ad, p0, 2., .03, w); print(f"1. gradiente del objetivo recortado (con entropía) contra diferencias finitas: mayor diferencia {np.abs(num(obj, u) - G).max():.1e}, gradientes de hasta {np.abs(G).max():.1e}")
    # 2. ¿es el gradiente de lo que se quiere subir? Todas las tablas posibles, cada una con su probabilidad: lo que gana la política se sabe exacto
    TB = np.array(list(itertools.product(range(11), repeat=nS))); ini = np.r_[np.full(len(TB), 4.), np.full(len(TB), 1.)]; E = juguete(np.tile(TB, (2, 1)), ini); ag = Agente(E); ag.logit = u; m = 50; A, B, _ = ag.resta[m + 1]; T = np.array([e["T"] for e in E]); gana = (np.diff(T, axis=1) - A - B * T[:, :m]).sum(1).reshape(2, -1).mean(0)
    J = lambda u: float((np.prod([suave(u)[q, TB[:, q]] for q in range(nS)], 0) * gana).sum()); exacto = num(J, u, 1e-5)
    def mio(**hp):
        ag.h = dict(HP, **hp); z, o, ad, e = ag.decisiones(E); P = ag.P(); pe = np.prod([P[q, TB[:, q]] for q in range(nS)], 0); return gradiente(P, z, o, ad, P[z, o], 1e9, 0., np.tile(pe, 2)[e] / 2)
    cos = lambda a, b: float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum())); assert Z.GAMMA == 1. or print("   (con descuento, la comprobación 2 no aplica)") is None
    print(f"2. gradiente de lo que gana la política, por diferencias finitas sobre las {len(TB)} tablas: hasta {np.abs(exacto).max():.3f}"); [print(f"   {k:46s} mayor diferencia {np.abs(mio(**h) - exacto).max():.1e}   parecido de la dirección {cos(mio(**h), exacto):.4f}") for k, h in (("una decisión por zona y corrida, lam 1", dict(lam=1.)), ("una decisión por zona y corrida, lam 0.9", dict(lam=.9)), ("una decisión por zona y corrida, lam 0", dict(lam=0.)), ("cada tramo como un sorteo aparte, GAE 1", dict(cuenta="tramo", lam=1.)), ("cada tramo como un sorteo aparte, GAE 0.95", dict(cuenta="tramo", lam=.95)))]
    ag.logit = np.zeros((nS, 11)); parejo = num(J, ag.logit, 1e-5)
    for k in ("tabla", "sostiene"):                                           # con el crítico de tabla: ¿empuja hacia el mismo lado, en la política pareja (así todas las tablas pesan lo mismo)?
        h = dict(HP, critico=k, rondas=1, vueltas=1, entropia=0., recorte=1e9, paso=1.); ag.h = h; ag.logit = np.zeros((nS, 11)); ag.viejas = []; ag.E, ag.t = [], []; ag.aprende(E); print(f"   crítico «{k}», en la política pareja               parecido de la dirección por zona " + ", ".join(f"{cos(ag.logit[q], parejo[q]):.4f} ({Z.NOMBRES[q]})" for q in range(nS)))
    # 3. aprender en el robot de mentira, con azar, con las mismas tandas que se usarán
    fin = T[:, -1].reshape(2, -1).mean(0); mejor = TB[gana.argmax()]; print("3. la mejor tabla del robot de mentira es: " + "; ".join(f"{Z.NOMBRES[q]} {Z.OPS[mejor[q]]}" for q in range(nS)) + f" (gana {gana.max():.1f}; el promedio de las tablas {gana.mean():.1f})")
    for k, h in (("como se entrega", {}), ("PPO de siempre, una decisión por zona y corrida", CLASICO), ("PPO de siempre, cada tramo como un sorteo aparte, GAE 0.95", dict(CLASICO, cuenta="tramo", lam=.95)), ("el Q-learning de la receta", None)):
        ok, val, pide = [], [], np.zeros((nS, 11))
        for rep in range(40):
            r = np.random.default_rng(100 + rep); par = lambda M: r.choice([4., 1.], M); q = Z.al_azar(Z.TANDAS[0], r)[:, Z.UNA]; E1, t = juguete(q, par(len(q)), r, 1.), [0] * len(q); ag = Agente(E1, **h) if h is not None else None; ag and ag.aprende(E1)
            for j, M in enumerate(Z.TANDAS[1:], 1): x = juguete((tablas(ag, M, r) if ag else Z.sortea(E1, t, M, r))[:, Z.UNA], par(M), r, 1.); E1 = E1 + x; t += [j] * M; ag and ag.aprende(x)
            P = ag.P() if ag else Z.voto(E1, t, r)[Z.UNA]; pide[np.arange(nS), P.argmax(1)] += 100 / 40; ok.append((P.argmax(1) == mejor)); val.append((np.prod([P[q, TB[:, q]] for q in range(nS)], 0) * gana).sum())
        print(f"   {k}: la encuentra en " + ", ".join(f"{100 * np.mean(ok, 0)[q]:.0f} % ({Z.NOMBRES[q]})" for q in range(nS)) + f" de 40 entrenamientos; la política terminada, si sorteara, ganaría {np.mean(val):.1f}; pide " + "; ".join(", ".join(f"{Z.OPS[o]} {pide[q, o]:.0f}" for o in np.argsort(-pide[q])[:3] if pide[q, o]) for q in range(nS)))
        if h is not None: ultimo = E1, t, h, ag
    E1, t, h, ag = ultimo
    # 4. rehacer desde cero da lo mismo, las tablas salen con la probabilidad que dice la política y el archivo dice lo que debe
    d = np.abs(aprende(E1, t, **h).logit - ag.logit).max(); ag = aprende(E1, t); X = tablas(ag, 200000, rng)[:, Z.UNA]; e = max(np.abs(np.bincount(X[:, q], minlength=11) / len(X) - ag.P()[q]).max() for q in range(nS)); f = tempfile.mkdtemp() + "/pol.txt"; politica_final(f, ag, 187); n, c = rng.uniform(.8, 5, 2000), rng.uniform(.05, 2, 2000); da = np.abs(Z.lee_politica(f, n, c) - Z.mezclas(ag.reparto())[Z.casilla(n, c)]).max()
    ge = aprende(juguete(rng.integers(0, 11, (100, 1)), rng.choice([4., 1.], 100), rng, 1.), [0] * 100, "gemelo"); politica_final(f, ge, 187); db = np.abs(Z.lee_politica(f, n, c) - Z.mezclas(ge.reparto())[0]).max()
    print(f"4. rehecho desde cero, los logits cambian {d:.1e}; frecuencia de cada operador en 200000 tablas contra la política: {e:.4f}; archivo escrito y leído: con estado {da:.1e}, gemelo {db:.1e}")
if __name__ == "__main__":
    if sys.argv[1:] == ["prueba"]: prueba()
    else: print(__doc__)
