#!/usr/bin/env python3
"""¿Puede el AOS con estado aprender con lo mismo que gasta Optuna? (cuaderno, regla del 22 dic 2026, 22:30)

Optuna gastó 90 medias corridas por robot (30 trials de 3 semillas). Aquí el mismo crítico de 4 variables se entrena sólo con medias corridas de mezclas al azar, una semilla por mezcla.
Se corre en mullo con ~/neat-venv/bin/python (necesita sklearn):
  azar100_barato.py medir [robot ...]      validación cruzada por mezcla: ¿ordena mezclas que no vio?; curva con 20, 40 y 80 medias corridas; comparación con otras formas de aprender
  azar100_barato.py medir --piloto         lo mismo con las 30 mezclas del Optuna viejo
  azar100_barato.py entrenar <robot>       con las 90 mezclas que no son las 10 peores (semilla 801) escribe data/critic/<robot>_b90.txt, que lee el programa con --critic
Entradas: results/azar100_curvas.csv, results/azar100_examenes.csv, data/rates/azar100.txt y data/rates/azar100_<robot>_peores10.txt.
"""
import csv, os, pickle, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
NOMBRE = {"hopper": "Hopper", "walker": "Walker2d", "idp": "Doble péndulo"}; PUNTOS = {"hopper": 125., "walker": 125., "idp": 187.}
H, K, UNI = 4, 10, np.full(11, 1 / 11)                                     # H: 4 sondas (un quinto de corrida); K: 10 sondas, g375 a g3750; la corrida entera tiene 20
rho = lambda a, b: np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1]


def carga(robot):
    """Mezclas (n × 11), nivel y especies (n × semillas × 10 sondas) y examen (n × semillas), sin la uniforme; al final los exámenes de la uniforme."""
    m = {l.split()[0]: np.array([float(z) for z in l.split()[1].split(",")]) for l in open("data/rates/azar100.txt") if l.startswith("m")}; N = sorted(m); S = [801, 802]
    L = np.full((len(N), 2, K), np.nan); E = L.copy(); X = np.full((len(N), 2), np.nan); uni = []
    for r in csv.DictReader(open("results/azar100_curvas.csv")):
        if r["robot"] == robot and r["mezcla"] in m and int(r["semilla"]) in S:
            k = int(r["gen"]) // 375 - 1
            if 0 <= k < K: i = N.index(r["mezcla"]), S.index(int(r["semilla"])), k; L[i] = float(r["nivel"]); E[i] = float(r["especies"])
    for r in csv.DictReader(open("results/azar100_examenes.csv")):
        if r["robot"] != robot: continue
        if r["mezcla"] == "uniforme": uni.append(float(r["examen_m"]))
        elif r["mezcla"] in m and int(r["semilla"]) in S: X[N.index(r["mezcla"]), S.index(int(r["semilla"]))] = float(r["examen_m"])
    M = np.array([m[n] for n in N]); return N, M / M.sum(1, keepdims=True), L, E, X, np.array(uni)


def piloto(robot):
    import pandas as pd
    d = pd.read_pickle("results/f2_estado_c2.pkl"); d = d[(d.camp.str.startswith("F0_optuna20")) & (d.env == robot) & (d.G == 3750)]; d["lvl"] = 0.5 * (d.probe_gen + d.probe_best) / PUNTOS[robot]
    N = sorted(d.arm.unique()); g = {(a, i): x.sort_values("k") for a, y in d.groupby("arm") for i, (_, x) in enumerate(y.groupby("seed"))}; J = 1 + max(i for _, i in g)
    f = lambda c: np.array([[g[a, i][c].to_numpy()[:K] for i in range(J)] for a in N], float); M = np.array([[g[a, 0]["p_" + o].iloc[1] for o in OPS] for a in N])      # noqa: E731
    return N, M / M.sum(1, keepdims=True), f("lvl"), f("species"), np.array([[g[a, i].exam.iloc[0] / PUNTOS[robot] for i in range(J)] for a in N]), np.array([np.nan])


def filas(M, L, E, sel, esc):
    """Transiciones de las corridas elegidas (pares mezcla, semilla): estado (avance, nivel, tendencia, especies) + mezcla → cuánto sube el nivel en las 4 sondas siguientes."""
    X, y = [], []
    for i, s in sel:
        l = L[i, s] / esc
        for k in range(K - H): X.append([(k + 1) * 375 / 7500, l[k], l[k] - l[k - H] if k >= H else np.nan, E[i, s, k], *M[i]]); y.append(l[k + H] - l[k])
    return np.array(X), np.array(y)


def arboles(X, y):
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    return HGB(max_iter=300, learning_rate=0.06, max_leaf_nodes=24, min_samples_leaf=40, l2_regularization=1.0, early_stopping=False, random_state=0).fit(X, y)


class Lineal:
    """Lo mismo sin árboles: regresión con penalización sobre el estado y el logaritmo de las tasas."""
    def f(s, X): Z = X.copy(); Z[:, 2] = np.nan_to_num(Z[:, 2]); Z[:, 4:] = np.log(Z[:, 4:]); return Z
    def __init__(s, X, y):
        from sklearn.linear_model import RidgeCV
        Z = s.f(X); s.m, s.d = Z.mean(0), Z.std(0) + 1e-9; s.r = RidgeCV(np.logspace(-1, 4, 16)).fit((Z - s.m) / s.d, y)
    def predict(s, X): return s.r.predict((s.f(X) - s.m) / s.d)


class Tabla:
    """Q-learning tabular en su versión más simple: 3 niveles × 2 etapas como estado y 8 mezclas tipo como acción; cada casilla se acerca al promedio de su estado si tiene pocos datos."""
    def __init__(s, X, y):
        from sklearn.cluster import KMeans
        s.c = KMeans(8, n_init=5, random_state=0).fit(np.log(X[:, 4:])); s.q = np.quantile(X[:, 1], [1 / 3, 2 / 3]); e, a = s.est(X), s.c.predict(np.log(X[:, 4:])); s.Q = np.zeros((6, 8))
        for i in range(6):
            b = y[e == i].mean() if (e == i).any() else y.mean()
            for j in range(8): v = y[(e == i) & (a == j)]; s.Q[i, j] = (v.sum() + 10 * b) / (len(v) + 10)
    def est(s, X): return np.digitize(X[:, 1], s.q) + 3 * (X[:, 0] > 0.15)
    def predict(s, X): return s.Q[s.est(X), s.c.predict(np.log(X[:, 4:]))]


def rueda(m, L0, esp, M):
    """Nivel que alcanza cada mezcla fija según el modelo, del 5 al 45 % de la corrida (dos pasos de 4 sondas)."""
    n = len(M); l = np.full(n, L0); t = np.full(n, np.nan)
    for k in (0, 4): y = m.predict(np.column_stack([np.full(n, (k + 1) * 375 / 7500), l, t, np.full(n, esp), M])); l = l + y; t = y
    return l


def prevision(modo, M, L, E, X, sel, P):
    """Entrena con las corridas elegidas y prevé el nivel de las mezclas P, como diferencia con la uniforme."""
    P = np.vstack([P, UNI]); i, s = np.array(sel).T
    if modo == "directo":                                                     # sin estado ni curva: del logaritmo de las tasas al examen
        from sklearn.linear_model import RidgeCV
        Z = np.log(M[i]); a, b = Z.mean(0), Z.std(0) + 1e-9; v = RidgeCV(np.logspace(-1, 4, 16)).fit((Z - a) / b, X[i, s]).predict((np.log(P) - a) / b)
    else:
        esc = np.quantile(L[i, s, -1], 0.9); A, y = filas(M, L, E, sel, esc); m = {"arboles": arboles, "lineal": Lineal, "tabla": Tabla}[modo](A, y); v = rueda(m, L[i, s, 0].mean() / esc, np.median(E[i, s]), P) * esc
    return v[:-1] - v[-1]


def medir(robot, D, rng, rep=8, viejo=None):
    N, M, L, E, X, uni = D; n, J = X.shape
    if np.isnan(L).any() or np.isnan(X).any(): print(f"\n{NOMBRE[robot]}: faltan corridas ({int((~np.isnan(X)).sum())} de {X.size})"); return
    y = X.mean(1); F = 5; T = n - n // F; tam = [t for t in (20, 40, 80) if t < T] + [T]; R = {}
    print(f"\n== {NOMBRE[robot]}: {n} mezclas, {J} semillas. Correlación de rangos entre lo previsto para mezclas que no vio y su examen (validación cruzada, {rep} repartos)")
    for modo in ("arboles", "lineal", "tabla", "directo"):
        for t in tam if modo == "arboles" else [T]:
            Q = np.zeros((rep, n))
            for r in range(rep):
                o = rng.permutation(n)
                for f in range(F):
                    te = o[f::F]; tr = rng.choice(np.setdiff1d(o, te), t, replace=False); Q[r, te] = prevision(modo, M, L, E, X, [(i, rng.integers(J)) for i in tr], M[te])
            R[modo, t] = Q
    b = rng.integers(0, n, (1000, n)); u = np.nanmean(uni) if np.isfinite(uni).any() else y.mean()
    for (modo, t), Q in R.items():
        c = np.mean([rho(q, y) for q in Q]); z = np.array([np.mean([rho(q[i], y[i]) for q in Q]) for i in b]); lo, hi = np.percentile(z, [2.5, 97.5]); top = np.mean([y[np.argsort(-q)[:n // 10]].mean() for q in Q])
        s = f"  {dict(arboles='AOS con estado (árboles)', lineal='lo mismo, lineal', tabla='tabla Q', directo='sólo la mezcla, sin estado')[modo]:28s} {t:3d} medias corridas: {c:+.2f} [{lo:+.2f}, {hi:+.2f}]; el décimo de mezclas que prefiere rinde {top:.1f} (promedio de todas {y.mean():.1f}, uniforme {u:.1f})"
        print(s + ("  → " + ("APRENDE con el gasto de Optuna" if c >= 0.3 and lo > 0 else "NO APRENDE con ese gasto" if hi < 0.3 else "no concluye") if (modo, t) == ("arboles", T) else ""))
    if viejo is not None: print(f"  AOS con estado de siempre (más de 500 corridas enteras): {rho(viejo, y):+.2f}")
    c = np.corrcoef(X.T)[0, 1] if J == 2 else np.mean([np.corrcoef(X[:, i], X[:, j])[0, 1] for i in range(J) for j in range(i)]); print(f"  lo más que deja ver el ruido de {J} semillas: {np.sqrt(max(0, J * c / (1 + (J - 1) * c))):.2f}")


def exporta(robot, m, esc, M, sal, ncand=4000, top=40):
    """El formato que lee el programa (el mismo de analysis/f2_critico_entrenar.py), con el estado de 11 variables: las que no se usan quedan en 0."""
    IDX = {0: 0, 1: 1, 2: 2, 3: 7, **{4 + j: 11 + j for j in range(11)}}; rng = np.random.default_rng(20261130); lo, hi = np.maximum(0.01, np.quantile(M, 0.02, 0)), np.quantile(M, 0.98, 0); C = []
    while len(C) < ncand: c = rng.dirichlet(np.ones(11) * rng.choice([0.5, 1, 2, 4]), 4000); C += list(c[((c >= lo) & (c <= hi)).all(1)])
    with open(sal, "w") as f:
        f.write(f"critico 1\nscale {float(esc * PUNTOS[robot])!r}\nH {H}\nkmax {K - H - 1}\ntop {top}\ntrees {len(m._predictors)} {float(np.ravel(m._baseline_prediction)[0])!r}\n")
        for p in m._predictors:
            nd = p[0].nodes; f.write(f"{len(nd)}\n")
            for n in nd: f.write(f"{int(n['is_leaf'])} {IDX[int(n['feature_idx'])] if not n['is_leaf'] else 0} {float(n['num_threshold'])!r} {int(n['missing_go_to_left'])} {int(n['left'])} {int(n['right'])} {float(n['value'])!r}\n")
        f.write(f"cands {ncand} 11\n" + "".join(" ".join(repr(float(x)) for x in c) + "\n" for c in C[:ncand]))


def entrenar(robot, D, sal, fuera=()):
    N, M, L, E, X, _ = D; sel = [(i, 0) for i, n in enumerate(N) if n not in fuera]; i, s = np.array(sel).T; esc = np.quantile(L[i, s, -1], 0.9); A, y = filas(M, L, E, sel, esc); m = arboles(A, y); exporta(robot, m, esc, M[i], sal)
    pickle.dump(dict(model=m, scale=float(esc * PUNTOS[robot])), open(sal.replace(".txt", ".pkl"), "wb")); v = rueda(m, L[i, s, 0].mean() / esc, np.median(E[i, s]), np.vstack([M[i], UNI])) * esc
    print(f"{NOMBRE[robot]}: {len(sel)} medias corridas ({len(sel) / 2:.0f} corridas enteras), {len(y)} transiciones; escala {esc:.1f}; prevé {v[-1]:.1f} para la uniforme y {np.sort(v[:-1])[-9:].mean():.1f} para las 9 mejores -> {sal}")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; P = "--piloto" in sys.argv; os.environ.setdefault("OMP_NUM_THREADS", "4")
    if a[:1] == ["medir"]:
        for robot in a[1:] or ["hopper", "walker"]:
            v = None if P else {r["mezcla"]: float(r["critico_media_corrida"]) for r in csv.DictReader(open("logs/diseno_aos_estado_22dic/prediccion_azar100/prediccion.csv")) if r["robot"] == robot}; D = piloto(robot) if P else carga(robot)
            medir(robot, D, np.random.default_rng(1), viejo=None if v is None else np.array([v[n] for n in D[0]]))
    elif a[:1] == ["entrenar"] and len(a) == 2:
        if P: entrenar(a[1], piloto(a[1]), f"/tmp/critico_piloto_{a[1]}.txt")
        else: x = open(f"data/rates/azar100_{a[1]}_peores10.txt").read().split(); assert len(x) == 10; entrenar(a[1], carga(a[1]), f"data/critic/{a[1]}_b90.txt", x)
    else: print(__doc__)
