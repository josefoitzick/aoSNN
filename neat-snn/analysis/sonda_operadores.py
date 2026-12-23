#!/usr/bin/env python3
"""Lectura de la sonda de operadores (regla en docs/notes/autoresearch-aos.md, escrita antes de leer).

  python3 analysis/sonda_operadores.py [carpeta con los CSV]     por defecto runs_cluster/SONDA_csv
Escribe results/sonda_avance.csv (avance por generación de cada operador, robot, etapa y semilla) e imprime las tres preguntas.
"""
import glob, os, re, sys, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore", category=RuntimeWarning)      # medias de etapas que todavía no se miden

D = sys.argv[1] if len(sys.argv) > 1 else "runs_cluster/SONDA_csv"
U = {"idp": (187.0, "s"), "hopper": (125.0, "m"), "walker": (125.0, "m")}
CLASICOS = ["w90p_s2", "w1_azar", "mas_conex_1", "mas_neurona_1", "toggle_1", "signo_1", "tipo_1", "corr_1_s1", "tau_1_s03", "menos_conex_1", "menos_neur_1"]
LAM, B = 10, 300
rng = np.random.default_rng(20261222)


def avance(F, elite, lam=LAM, b=B):
    """Media de [mejor de lam hijos y el mejor padre según 4 episodios] - [mejor padre], medida en los otros 4. F: hijos × episodios."""
    n, E = F.shape; h = E // 2; r = 0.0
    if n < lam:
        return np.nan
    for a, m in ((slice(0, h), slice(h, E)), (slice(h, E), slice(0, h))):
        s, v = F[:, a].mean(1), F[:, m].mean(1); se, ve = elite[a].mean(), elite[m].mean()
        idx = np.argsort(rng.random((b, n)), axis=1)[:, :lam]; j = idx[np.arange(b), s[idx].argmax(1)]
        r += np.where(s[j] > se, v[j] - ve, 0.0).mean() / 2
    return r


filas = []
for f in sorted(glob.glob(f"{D}/*.csv")):
    m = re.match(r"(\w+?)_s(\d+)_g(\d+)\.csv", os.path.basename(f))
    if not m:
        continue
    robot, seed, gen = m[1], int(m[2]), int(m[3]); u = U[robot][0]
    d = pd.read_csv(f); ep = [c for c in d.columns if re.fullmatch(r"f\d+", c)]
    P = d[d.op < 0]; elite = P.loc[P.fit_guardado.idxmax(), ep].to_numpy(float) / u
    H = d[(d.op >= 0) & (d.aplicado == 1)]; par = P.set_index("padre")[ep].mean(axis=1) / u
    dif = H[ep].mean(axis=1) / u - H.padre.map(par)
    cred = (H[ep[:len(ep) // 2]].mean(axis=1) - H.fit_guardado).rank(pct=True)      # lo que ve AP: lugar del hijo por su mejora sobre el fitness guardado del padre
    for nombre, g in H.groupby("nombre", sort=False):
        F = g[ep].to_numpy(float) / u; x = dif.loc[g.index]
        filas.append((robot, seed, gen, nombre, len(g), avance(F, elite), x.mean(), (x > 0).mean(), (x == 0).mean(), x.quantile(0.9), elite.mean(), cred.loc[g.index].mean()))
    # generación mezclada: cada hijo recibe un clásico al azar (los que no se pudieron aplicar no aportan)
    F = H[H.nombre.isin(CLASICOS)][ep].to_numpy(float) / u
    filas.append((robot, seed, gen, "UNIFORME", len(F), avance(F, elite, b=2 * B), np.nan, np.nan, np.nan, np.nan, elite.mean(), np.nan))
T = pd.DataFrame(filas, columns="robot semilla gen operador n avance cambio_medio mejora igual p90 nivel credito".split())
os.makedirs("results", exist_ok=True); T.to_csv("results/sonda_avance.csv", index=False)
print(f"{len(T)} filas; poblaciones por robot y etapa:"); print(T[T.operador == "UNIFORME"].groupby(["robot", "gen"]).semilla.nunique().unstack(0).to_string())


def boot(x, y, b=4000):
    """Razón de medias pareada por semilla con IC 95 %."""
    x, y = np.asarray(x, float), np.asarray(y, float); i = rng.integers(0, len(x), (b, len(x)))
    q = x[i].mean(1) / np.where(np.abs(y[i].mean(1)) < 1e-9, np.nan, y[i].mean(1))
    return x.mean() / y.mean() if abs(y.mean()) > 1e-9 else np.nan, np.nanpercentile(q, 2.5), np.nanpercentile(q, 97.5)


def cruzado(W, sel, med):
    """Elige el operador con las semillas pares sobre las columnas `sel` y lo mide en las impares sobre `med`, y al revés. W[op] = tabla semilla × gen."""
    r = []
    for paridad in (0, 1):
        val = {o: np.nanmean(w.loc[w.index % 2 == paridad, sel].to_numpy()) for o, w in W.items()}
        o = max(val, key=lambda k: -np.inf if np.isnan(val[k]) else val[k])
        r += [(s, o, W[o].loc[s, med].mean()) for s in W[o].index if s % 2 != paridad and W[o].loc[s, med].notna().any()]
    return pd.DataFrame(r, columns=["semilla", "op", "avance"]).set_index("semilla").sort_index()


tabla = {}
for robot in ("idp", "hopper", "walker"):
    R = T[T.robot == robot]
    if R.empty:
        continue
    un = U[robot][1]; gens = sorted(R.gen.unique()); W = {o: g.pivot(index="semilla", columns="gen", values="avance") for o, g in R.groupby("operador")}
    uni = W.pop("UNIFORME")      # un operador que no se pudo aplicar en una población medida (p. ej. borrar neurona sin ocultas) no avanza: 0
    W = {o: (lambda t: t.where(t.notna() | uni.isna(), 0.0))(w.reindex(index=uni.index, columns=uni.columns)) for o, w in W.items()}; tabla[robot] = W
    print(f"\n===== {robot}: avance por generación en {un} (media de semillas); nivel del mejor padre por etapa: " + " ".join(f"g{g}:{R[R.gen == g].nivel.mean():.1f}" for g in gens))
    M = pd.DataFrame({o: w.mean() for o, w in W.items()}).T; M["media"] = M[[g for g in gens if g >= 75]].mean(axis=1)
    M.loc["UNIFORME"] = list(uni.mean()) + [uni[[g for g in gens if g >= 75]].mean().mean()]
    print(M.sort_values("media", ascending=False).round(3).to_string())
    print("Pregunta 1, mejor operador elegido con la mitad de las semillas y medido en la otra, contra la uniforme clásica:")
    for g in gens:
        c = cruzado(W, [g], [g]); q = boot(c.avance, uni.loc[c.index, g]); print(f"  g{g:<5d} {c.avance.mean():6.3f} contra {uni[g].mean():6.3f} {un}   ×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]   ({', '.join(sorted(set(c.op)))})")
    tem, tar = [g for g in gens if 25 <= g <= 150], [g for g in gens if g >= 1125]
    if tem and tar:
        a, b_ = cruzado(W, tar, tar), cruzado(W, tem, tar); q = boot(a.avance, b_.avance)
        print(f"Pregunta 2, en etapas tardías: mejor tardío ({', '.join(sorted(set(a.op)))}) / mejor temprano ({', '.join(sorted(set(b_.op)))}) = ×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]")
        a, b_ = cruzado(W, tem, tem), cruzado(W, tar, tem); q = boot(a.avance, b_.avance)
        print(f"            en etapas tempranas: mejor temprano / mejor tardío = ×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]")
print("\nPregunta 4, ¿el crédito por lugar (lo que ve el AOS sin estado) ordena los operadores como el avance? Correlación de rangos entre operadores:")
for robot in tabla:
    R = T[(T.robot == robot) & (T.operador != "UNIFORME")]
    for t, g in (("tempranas g25-150", R[R.gen.between(25, 150)]), ("medias g375-750", R[R.gen.between(375, 750)]), ("tardías g1125+", R[R.gen >= 1125])):
        if len(g):
            m = g.groupby("operador")[["avance", "credito"]].mean(); c = m[m.index.isin(CLASICOS)]
            print(f"  {robot:7s} {t:18s} menú completo {m.rank().corr().iloc[0, 1]:+.2f}   sólo los 11 clásicos {c.rank().corr().iloc[0, 1]:+.2f}   (arriba en crédito: {', '.join(m.credito.nlargest(3).index)}; en avance: {', '.join(m.avance.nlargest(3).index)})")
for r in tabla:
    for o in tabla:
        if r != o:
            g = [x for x in next(iter(tabla[r].values())).columns if x >= 75 and x in next(iter(tabla[o].values())).columns]
            if not g: continue
            val = {k: np.nanmean(w[g].to_numpy()) for k, w in tabla[o].items() if k in tabla[r]}; k = max(val, key=lambda z: -np.inf if np.isnan(val[z]) else val[z])
            c = cruzado(tabla[r], g, g); q = boot(c.avance, tabla[r][k].loc[c.index, g].mean(axis=1))
            print(f"Pregunta 3, {r}: mejor propio / mejor de {o} ({k}) = ×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}]")
