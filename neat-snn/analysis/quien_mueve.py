#!/usr/bin/env python3
"""¿Quién mueve el tamaño de la red: la selección o los operadores? Ecuación de Price (1970), generación por generación, con lo que ya guarda cada corrida (lineage.csv).

    cambio del tamaño medio en una generación = lo que pone la selección + lo que ponen los operadores
      selección  = tamaño medio de los padres, contados una vez por hijo − tamaño medio de toda la población
      operadores = promedio, en los hijos, de tamaño del hijo − tamaño de su padre

La suma es exacta: al final de la corrida las dos partes dan justo lo que creció la red. El padre es `parent_a`, el más apto de los dos, que es quien le pasa la estructura al hijo (en un empate se la
pasan los dos; esa parte queda en «operadores»). En la parte de la selección entra también el azar de a quién le toca tener hijos.

  ~/neat-venv/bin/python analysis/quien_mueve.py exportar <salida.csv> <patrón de carpetas de semilla> ...      en el cluster (8 procesos, prioridad mínima)
  python3 analysis/quien_mueve.py leer <salida.csv> [...]                                                     resumen por robot
"""
import glob, os, re, sys
import numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROB = {"mjidp": "idp", "mjhopper_h0": "hopper", "mjwalker_h0": "walker", "mjant_h0": "ant"}; NOM = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d", "ant": "Ant"}
COL = ("robot brazo semilla gens pob n0 nG sel_n op_n c0 cG sel_c op_c ds_n ds_c iguales rho_n rho_c examen").split()


def una(d):
    try: L = pd.read_csv(d + "/lineage.csv", usecols=["gen", "id", "parent_a", "fitness", "neurons", "conns"])
    except Exception as e: return None
    L = L.drop_duplicates("id", keep="last").sort_values("id"); g = L.gen.values.astype(int); i0 = L.id.values[0]
    if not np.array_equal(L.id.values, np.arange(i0, i0 + len(L))): return None
    G = g.max(); N = np.bincount(g, minlength=G + 1).astype(float); pa = L.parent_a.values.astype(int) - i0; hijo = g > 0; F = L.fitness.values; r = {}
    if (pa[hijo] < 0).any() or not np.array_equal(g[pa[hijo]], g[hijo] - 1): return None
    m = lambda x, w=slice(None): np.bincount(g[w], weights=x[w], minlength=G + 1)
    for k, z in (("n", L.neurons.values.astype(float)), ("c", L.conns.values.astype(float))):
        M = m(z) / N; p = np.zeros(len(z)); p[hijo] = z[pa[hijo]]; P = m(p)[1:] / N[1:]; r["0" + k], r["G" + k] = M[0], M[-1]
        r["s" + k] = (P - M[:-1]).sum(); r["o" + k] = (M[1:] - P).sum()
        l = np.log2(np.maximum(z, 1)); v = m(l * l) / N - (m(l) / N) ** 2; r["d" + k] = np.sqrt(np.maximum(v, 0))[1:].mean()             # dispersión dentro de la población, en duplicaciones
        a = z - M[g]; b = F - (m(F) / N)[g]; den = np.sqrt(m(a * a) * m(b * b)); q = den > 0; r["r" + k] = float((m(a * b)[q] / den[q]).mean()) if q.any() else np.nan
        if k == "n": mx = np.full(G + 1, -1.0); np.maximum.at(mx, g, z); mn = np.full(G + 1, 1e9); np.minimum.at(mn, g, z); r["ig"] = float((mx - mn <= 2)[1:].mean())
    e = open(d + "/generalization.txt").read() if os.path.exists(d + "/generalization.txt") else ""; x = re.search(r"test_mean=(\S+)", e); p = d.split("/")
    return [ROB.get(p[-3], p[-3]), p[-2], p[-1][1:], G, int(N[-1]), r["0n"], r["Gn"], r["sn"], r["on"], r["0c"], r["Gc"], r["sc"], r["oc"], r["dn"], r["dc"], r["ig"], r["rn"], r["rc"], float(x[1]) if x else np.nan]


if __name__ == "__main__" and sys.argv[1:2] == ["exportar"]:
    from multiprocessing import Pool
    os.nice(19); D = sorted(d for p in sys.argv[3:] for d in glob.glob(p) if os.path.exists(d + "/best_genome.txt") and os.path.exists(d + "/lineage.csv"))
    with Pool(int(os.environ.get("PROC", 8))) as P: R = P.map(una, D, chunksize=2)
    malas = [d for d, r in zip(D, R) if r is None]; T = pd.DataFrame([r for r in R if r], columns=COL); T.to_csv(sys.argv[2], index=False, float_format="%.5g"); print(len(T), "corridas en", sys.argv[2], "| sin leer:", len(malas), malas[:3])
elif __name__ == "__main__" and sys.argv[1:2] == ["leer"]:
    T = pd.concat([pd.read_csv(f) for f in sys.argv[2:]])
    for r, d in T.groupby("robot", sort=False):
        print(f"\n== {NOM.get(r, r)}: {len(d)} corridas de {d.brazo.nunique()} brazos, {int(d.gens.median())} generaciones")
        for k, nom in (("n", "neuronas"), ("c", "conexiones")):
            z = d["G" if 0 else ("nG" if k == "n" else "cG")] - d["n0" if k == "n" else "c0"]; s, o = d["sel_" + k], d["op_" + k]
            print(f"  {nom:10s} cambio {z.median():+7.1f} [{z.quantile(.1):+7.1f}, {z.quantile(.9):+7.1f}]   operadores {o.median():+7.1f}   selección {s.median():+7.1f}   |selección|/|operadores| {(s.abs().sum() / o.abs().sum()):.2f}   "
                  f"correlación del cambio con: operadores {np.corrcoef(z, o)[0, 1]:+.2f}, selección {np.corrcoef(z, s)[0, 1]:+.2f}   dispersión dentro de la población ±{100 * (2 ** d['ds_' + k].median() - 1):.0f} %   tamaño con fitness {d['rho_' + k].median():+.2f}")
        print(f"  generaciones en que las redes de la población no difieren en más de 2 neuronas: {100 * d.iguales.median():.0f} de cada 100")
elif __name__ == "__main__": sys.exit(__doc__)
