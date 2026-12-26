#!/usr/bin/env python3
"""¿Rescata el método, o sólo la tabla que se entrenó? Las dos tablas del Q-learning, entrenadas por separado, en las 60 poblaciones de la segunda vuelta (metodología, sección 59, «Segundo entrenamiento, declarado ahora»).

  python3 analysis/lee_segundo.py exportar     en mullo: results/rescate59_segundo.csv (sólo robots con sus 240 corridas: seguir, repartir parejo y las dos tablas)
  python3 analysis/lee_segundo.py leer         en el notebook
  python3 analysis/lee_segundo.py ensayo       con datos inventados

Regla: en un robot se escribe «el método rescata» si las dos tablas cumplen el punto 2 (le ganan a seguir con la mezcla mala y recuperan al menos la mitad de lo perdido) y las dos le ganan a repartir parejo; si sólo una, «depende del entrenamiento». Misma cuenta que lee_rescate.py: diferencia dentro de cada población, promedio por mezcla, intervalo t de 97.5 %.
Al lado, sin cambiar esa regla (metodología, 59.1): ¿mirar la red ayuda, con los dos entrenamientos juntos? En cada población, promedio de las dos tablas menos promedio de sus dos gemelos; mismo intervalo.
La puerta (¿hay algo que rescatar?) no se vuelve a mirar: se decidió con la primera vuelta, y la segunda sólo corre donde estaba abierta."""
import csv, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import genera_prueba as G, lee_rescate as L
FUENTE = dict(seguir=(G.nombre("{r}", 2, 0), "seguir"), parejo=(G.nombre("{r}", 2, 0), "parejo"), q1=(G.nombre("{r}", 2, 1), "q"), q2=("RESCATE59t2bv1_{r}", "q"))
def exporta(sale="results/rescate59_segundo.csv"):
    F = []
    for r in G.ROB:
        X = [(b, m, s, z, L.corrida(r, f"runs_cluster/AR_{p.replace('{r}', r)}_{r}/{L.ENV[r]}/{m}_{s}__{a}/s{z}")) for b, (p, a) in FUENTE.items() for m, s, _, z in G.esperadas(r, 2, 1, ["q"])]; f = {b: sum(x[4] is None for x in X if x[0] == b) for b in FUENTE}
        if any(f.values()): print(f"{L.NOM[r]}: INCOMPLETO, no se escribe nada; faltan " + ", ".join(f"{b} {n}" for b, n in f.items() if n)); continue
        F += [[r, m, s, b, z, f"{c[0]:.4f}"] for b, m, s, z, c in X]; print(f"{L.NOM[r]}: completo, {len(X)} corridas")
    if F:
        with open(sale, "w", newline="") as g: w = csv.writer(g); w.writerow("robot mezcla poblacion brazo semilla examen".split()); w.writerows(F)
        print("->", sale)
    F = []
    for r in G.ROB:                                                            # los dos gemelos, si están completos
        X = [(b, m, s, z, L.corrida(r, f"runs_cluster/AR_{p.replace('{r}', r)}_{r}/{L.ENV[r]}/{m}_{s}__gemelo/s{z}")) for b, p in (("g1", G.nombre("{r}", 2, 1)), ("g2", "RESCATE59t2gv1_{r}")) for m, s, _, z in G.esperadas(r, 2, 1, ["gemelo"])]; f = sum(x[4] is None for x in X)
        print(f"{L.NOM[r]}, gemelos: " + (f"INCOMPLETO, faltan {f}" if f else "completo"))
        if not f: F += [[r, m, s, b, z, f"{c[0]:.4f}"] for b, m, s, z, c in X]
    if F:
        with open(sale.replace(".csv", "_gemelos.csv"), "w", newline="") as g: w = csv.writer(g); w.writerow("robot mezcla poblacion brazo semilla examen".split()); w.writerows(F)
def lee(D):
    for r in G.ROB:
        d = D[D.robot == r]
        if d.empty: print(f"{L.NOM[r]}: sin datos"); continue
        assert len(d) == 240 and not d.duplicated(["mezcla", "poblacion", "brazo"]).any(), f"{r}: {len(d)} filas"
        T = d.pivot_table(index=["mezcla", "poblacion"], columns="brazo", values="examen"); m, u, N = T.groupby("mezcla").mean().mean(), L.UN[r], L.SANO[r][0]; de = lambda x: f"{x[0]:+.1f} {u} [{x[1]:+.1f}, {x[2]:+.1f}]"   # noqa: E731
        print(f"\n{L.NOM[r]}: seguir {m.seguir:.1f} {u}, repartir parejo {m.parejo:.1f}, primera tabla {m.q1:.1f}, segunda tabla {m.q2:.1f}")
        ok = {}
        for b, t in (("q1", "primera"), ("q2", "segunda")):
            a, p = L.intervalo(T, b, "seguir", .975), L.intervalo(T, b, "parejo", .975); rec = a[0] / (N - m.seguir); ok[b] = a[1] > 0 and rec >= L.MITAD and p[1] > 0
            print(f"  {t} tabla: contra seguir {de(a)}, recupera {100 * rec:.0f} de cada 100 de lo perdido; contra repartir parejo {de(p)} → {'cumple' if ok[b] else 'no cumple'}")
        print(f"  segunda menos primera: {de(L.intervalo(T, 'q2', 'q1', .975))}\n  → " + ("«el método rescata»: dos entrenamientos separados, y los dos rescatan y le ganan a repartir parejo" if all(ok.values()) else "«depende del entrenamiento»: sólo una de las dos tablas cumple" if any(ok.values()) else "con ninguna de las dos se puede decir en estas 60 poblaciones"))
def lee_gemelos(D, G2):
    """¿Mirar la red ayuda, con dos entrenamientos? Promedio de las dos tablas menos promedio de sus dos gemelos, dentro de cada población."""
    import pandas as pd
    for r in sorted(set(D.robot) & set(G2.robot)):
        d = pd.concat([D[D.robot == r], G2[G2.robot == r]]); T = d.pivot_table(index=["mezcla", "poblacion"], columns="brazo", values="examen"); assert len(T) == 60 and T[["q1", "q2", "g1", "g2"]].notna().all().all(); u, N = L.UN[r], L.SANO[r][0]
        T["qq"], T["gg"] = (T.q1 + T.q2) / 2, (T.g1 + T.g2) / 2; x = L.intervalo(T, "qq", "gg", .975); m = T.groupby("mezcla").mean().mean(); f = lambda x: f"{x[0]:+.1f} {u} [{x[1]:+.1f}, {x[2]:+.1f}]"   # noqa: E731
        print(f"\n{L.NOM[r]}, ¿mirar la red ayuda? gemelos {m.g1:.1f} y {m.g2:.1f} {u}. Primer entrenamiento {f(L.intervalo(T, 'q1', 'g1', .975))}; segundo {f(L.intervalo(T, 'q2', 'g2', .975))}; los dos juntos {f(x)} → " + ("ayuda" if x[1] > 0 else "perjudica" if x[2] < 0 else "da lo mismo" if max(abs(x[1]), abs(x[2])) <= .1 * N else "no se puede decir"))
if __name__ == "__main__":
    if sys.argv[1:] == ["exportar"]: exporta()
    elif sys.argv[1:] == ["leer"]:
        import pandas as pd; D = pd.read_csv("results/rescate59_segundo.csv"); lee(D)
        if os.path.exists("results/rescate59_segundo_gemelos.csv"): lee_gemelos(D, pd.read_csv("results/rescate59_segundo_gemelos.csv"))
    elif sys.argv[1:] == ["ensayo"]:
        import numpy as np, pandas as pd
        for t, niv in (("las dos rescatan", dict(seguir=.15, parejo=.4, q1=.9, q2=.85)), ("sólo la primera", dict(seguir=.3, parejo=.6, q1=.95, q2=.6)), ("ninguna", dict(seguir=.3, parejo=.6, q1=.6, q2=.55))):
            g = np.random.default_rng(3); print(f"\n######## {t}"); lee(pd.DataFrame([[r, x, s, b, 0, max(0, L.SANO[r][0] * (v + e[k] + g.normal(0, .2)))] for r in G.ROB for e in [g.normal(0, .08, 10)] for k, x in enumerate(G.peores(r)) for s in G.SEM[2] for b, v in niv.items()], columns="robot mezcla poblacion brazo semilla examen".split()))
    else: sys.exit(__doc__)
