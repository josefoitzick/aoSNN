#!/usr/bin/env python3
"""¿Hay alguna de las 100 mezclas al azar que sirva en los tres robots a la vez? (regla en docs/notes/autoresearch-aos.md, 22 dic 2026, 23:25)
No corre nada: usa los exámenes a media corrida del filtro (results/azar100_examenes.csv, semillas 801-802; azar100_lectura.py --exportar en cada cluster).
  python3 analysis/azar100_comun.py [csv]        python3 analysis/azar100_comun.py --simular"""
import sys
import numpy as np, pandas as pd
ROB = ["idp", "hopper", "walker"]; NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}; rng = np.random.default_rng(0); TOPN, B = 5, 3000


def corrige(X):
    """Medias por mezcla encogidas para que su dispersión sea la de las mezclas y no la de las semillas (sección 34). X: mezclas × semillas."""
    m = X.mean(1); d = X.var(1, ddof=1).mean(); e = max(m.var(ddof=1) - d / X.shape[1], 0); return m.mean() + np.sqrt(e / (e + d / X.shape[1])) * (m - m.mean()), e, d


def cruzada(Z, n=TOPN):
    """Elige las n mezclas de mejor «peor robot» con una semilla y las mide con la otra, en los dos sentidos. Z: robots × mezclas × 2, en fracción de la referencia."""
    v = []
    for a in (0, 1): el = np.argsort(-Z[:, :, a].min(0))[:n]; v.append(Z[:, el, 1 - a].mean(1))
    return np.mean(v, 0)          # por robot


def cuantas(Z, z0=rng.normal(size=(3, 4000))):
    """De cada 100 mezclas, cuántas llegan de verdad a 0.8 en los tres robots: normal de tres variables con la covarianza entre mezclas ya sin el ruido de las semillas.
    Contar las medias corregidas se queda corto cuando los robots se parecen (--simular), y eso favorecería a la tesis; por eso manda este número."""
    m = Z.mean(2); S = np.cov(m) - np.diag(Z.var(2, ddof=1).mean(1) / Z.shape[2]); l, V = np.linalg.eigh(S); return 100 * ((m.mean(1)[:, None] + V @ (np.sqrt(np.maximum(l, 0))[:, None] * z0)) >= .8).all(0).mean()


def lee(X, refs):
    """X: robots × 100 × 2 en unidades; refs: por robot, lista de arreglos (uniforme, Optuna) con sus 40 semillas."""
    R = np.array([max(x.mean() for x in r if len(x)) for r in refs]); Z = X / R[:, None, None]; C = np.array([corrige(z)[0] for z in Z]); pasa = C >= .8; i = rng.integers(0, 100, (B, 100))
    n3 = pasa.all(0).sum(); q = []; w = []; est = cuantas(Z)
    for k in i:
        Zb = Z[:, k]; q.append(cuantas(Zb)); w.append(cruzada(Zb).min())
    m = Z.mean(2); com = [corrige(z)[1:] for z in Z]; rel = [e / (e + d / 2) if e > 0 else np.nan for e, d in com]; rk = [pd.Series(x).rank().to_numpy() for x in m]
    cor = {(ROB[a], ROB[b]): (np.corrcoef(rk[a], rk[b])[0, 1], np.corrcoef(m[a], m[b])[0, 1] / np.sqrt(rel[a] * rel[b])) for a, b in ((0, 1), (0, 2), (1, 2))}
    return dict(R=R, por=pasa.sum(1), directo=n3, n3=est, ic3=np.percentile(q, [2.5, 97.5]), cv=cruzada(Z), icw=np.percentile(w, [2.5, 97.5]), cor=cor, orden=np.argsort(-C.min(0)), C=C)


def informe(r, nombres=None):
    print("mezclas que llegan al 80 % de la mejor referencia: " + ", ".join(f"{NOM[x]} {n}" for x, n in zip(ROB, r["por"])) + f"; en los tres a la vez, {r['n3']:.0f} de 100 [{r['ic3'][0]:.0f}, {r['ic3'][1]:.0f}] (contando medias corregidas, {r['directo']})")
    print("relación entre robots (de rangos; descontado el ruido): " + ", ".join(f"{NOM[a]}-{NOM[b]} {x:+.2f} ({y:+.2f})" for (a, b), (x, y) in r["cor"].items()))
    print(f"las {TOPN} mejores mezclas comunes, elegidas con una semilla y medidas con la otra: " + ", ".join(f"{NOM[x]} {v:.2f}" for x, v in zip(ROB, r["cv"])) + f"; en su peor robot {r['cv'].min():.2f} [{r['icw'][0]:.2f}, {r['icw'][1]:.2f}]")
    if nombres is not None: print("orden de las comunes (corregido, las dos semillas): " + " ".join(f"{nombres[k]} ({r['C'][:, k].min():.2f})" for k in r["orden"][:10]))
    print("→ " + (f"Casi ninguna mezcla sirve en los tres robots: {r['n3']:.0f} de 100." if r["ic3"][1] <= 10 else f"Muchas mezclas sirven en los tres robots: {r['n3']:.0f} de 100." if r["ic3"][0] >= 25 else f"Algunas mezclas sirven en los tres robots: {r['n3']:.0f} de 100 [{r['ic3'][0]:.0f}, {r['ic3'][1]:.0f}]."))


if "--simular" in sys.argv:
    # niveles y dispersiones medidas en mezclas viejas; cor = parecido real entre robots
    for cor in (0.0, 0.4, 0.8):
        S = np.full((3, 3), cor) + np.eye(3) * (1 - cor); L = np.linalg.cholesky(S); N = []; V = []; H = []; Q = []
        for _ in range(60):
            t = (L @ rng.normal(size=(3, 100))); T = np.array([22 + 10 * t[0], 9.7 + 2.8 * t[1], 9.5 + 1.8 * t[2]]).clip(1); X = (T[:, :, None] + np.array([8, 3.8, 3.3])[:, None, None] * rng.normal(size=(3, 100, 2))).clip(.3)
            ref = [[37 + 8 * rng.normal(size=40)], [12.7 + 3.8 * rng.normal(size=40)], [11.6 + 3.3 * rng.normal(size=40)]]; b0, globals()["B"] = B, 200; r = lee(X, ref); globals()["B"] = b0
            v = T / np.array([37, 12.7, 11.6])[:, None]; N.append(r["n3"]); Q.append(r["directo"]); V.append((v >= .8).all(0).sum()); H.append((r["cv"].min(), np.sort(v.min(0))[-TOPN:].mean()))
        print(f"parecido real {cor}: verdaderas {np.mean(V):.1f} de 100, el programa dice {np.mean(N):.1f} (desvío {np.std(N):.1f}; contando directo, {np.mean(Q):.1f}); mejores comunes: dice {np.mean([h[0] for h in H]):.2f}, las {TOPN} mejores de verdad {np.mean([h[1] for h in H]):.2f}")
    sys.exit()
T = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "results/azar100_examenes.csv"); X = []; refs = []
for r in ROB:
    W = T[(T.robot == r) & T.mezcla.str.fullmatch(r"m\d{3}") & T.semilla.isin([801, 802])].pivot(index="mezcla", columns="semilla", values="examen_m")
    if W.shape != (100, 2) or W.isna().any().any(): sys.exit(f"{NOM[r]}: primera vuelta incompleta ({int(W.notna().sum().sum())} de 200)")
    X.append(W.to_numpy()); refs.append([T[(T.robot == r) & (T.mezcla == m)].examen_m.to_numpy() for m in ("uniforme", "optuna")])
informe(lee(np.array(X), refs), list(W.index))
