#!/usr/bin/env python3
"""Rescate a mitad de corrida, según cómo venía la red: lectura SECUNDARIA (docs/metodologia-aos.md, sección 59, «Lectura por tipo de daño», escrita antes de abrir ninguna corrida de la prueba).

  python3 analysis/rescate_dano.py leer [--version 1]      con results/rescate59.csv (sale de lee_rescate.py exportar); sólo robots completos y con las dos vueltas
  python3 analysis/rescate_dano.py inventado [N]            datos inventados: una lectura y, con N, cuántas de cada 100 veces sale la frase según cuál sea la verdad
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, genera_prueba as G, lee_rescate as L
from scipy.stats import t as TS
RIV = ("reparar", "gemelo", "parejo", "ap")
def grupos(D): return (D.neuronas_ini > 1.25) & (D.conexiones_ini > .9)                              # la misma zona «inflada» que usa la política
def lee(r, D, version=1, decir=print):
    """D = corridas de un robot, completo y con las dos vueltas. Devuelve si en las infladas le gana al gemelo y a la que repara."""
    u, nivel = L.UN[r], 1 - .025 / version; D = D.assign(inf=grupos(D)); h = {}
    z = D.groupby(["mezcla", "poblacion"]).inf.nunique(); assert (z == 1).all(), "una población no puede estar inflada en un brazo y no en otro"
    for inf, nom in ((True, "infladas"), (False, "no infladas")):
        d = D[D.inf == inf]; T = d.pivot_table(index=["mezcla", "poblacion"], columns="brazo", values="examen"); k = T.groupby("mezcla").size(); m = k[k >= 2].index; T = T[T.index.get_level_values(0).isin(m)]
        if len(m) < 3: decir(f"   Redes {nom}: sólo {len(m)} mezclas con dos poblaciones o más; no se lee."); continue
        decir(f"   Redes {nom} ({len(T)} poblaciones de {len(m)} mezclas): " + ", ".join(f"{L.B[b]} {T[b].groupby('mezcla').mean().mean():.1f}" for b in L.B if b in T) + f" {u}")
        for b in RIV:
            if b not in T: continue
            x = (T["q"] - T[b]).groupby("mezcla").mean(); e = x.std(ddof=1) / len(x) ** .5 * TS.ppf(.5 + nivel / 2, len(x) - 1); h[nom, b] = (x.mean(), x.mean() - e, x.mean() + e)
            decir(f"      AOS con estado menos {L.B[b]}: {x.mean():+.1f} {u} [{x.mean() - e:+.1f}, {x.mean() + e:+.1f}], arriba en {int((x > 0).sum())} de {len(x)} mezclas")
    si = [b for b in ("gemelo", "reparar") if h.get(("infladas", b), (0, 0))[1] > 0]; ok = len(si) == 2
    decir("   → " + ("en las redes infladas, mirar la red hace falta" if ok else "en las redes infladas, mirar la red le sirve (le gana al gemelo), pero no se separa de la mezcla que repara" if si == ["gemelo"] else "en las redes infladas no se demuestra que mirar la red haga falta") + ". Lectura secundaria: no cambia las frases de la regla."); return ok
if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""; v = int(sys.argv[sys.argv.index("--version") + 1]) if "--version" in sys.argv else 1
    if a == "leer":
        D = pd.read_csv(f"{G.NS}/results/rescate59.csv", dtype=dict(casillas=str)); D = D[D.version.isin([0, v])]
        for r in G.ROB:
            d = D[D.robot == r]; E = [(w, m, s, b) for w in (1, 2) for j in (0, v) for m, s, b, _ in G.esperadas(r, w, j)]; hay = {(int(x.vuelta), x.mezcla, int(x.poblacion), x.brazo) for x in d[d.examen.notna()].itertuples()}; f = sum(e not in hay for e in E)
            if f or d.duplicated(["vuelta", "mezcla", "poblacion", "brazo"]).any(): print(f"== {L.NOM[r]}: no se lee ({f} de {len(E)} corridas por llegar, de las dos vueltas)"); continue
            print(f"== {L.NOM[r]}"); lee(r, d, v)
    elif a == "inventado":
        N = int(sys.argv[2]) if len(sys.argv) > 2 else 0; base = dict(seguir=(5, 8, 8.), ap=(9, 9.5, 10), parejo=(11, 10.5, 11))
        V = {"mirar la red sólo importa en las infladas": dict(q=((31., 23.), (13., 12.), (12.5, 12.)), gemelo=((22., 22.), (10.5, 12.), (11., 12.)), reparar=((23., 22.), (11., 12.), (11., 12.))),
             "no importa en ninguna": {b: ((23., 22.), (11., 12.), (11., 12.)) for b in ("q", "gemelo", "reparar")}}
        for k, n in V.items():
            niv = L.niveles(n["q"], base["ap"], base["parejo"], n["gemelo"], seguir=base["seguir"], reparar=n["reparar"]); print("\nDATOS INVENTADOS:", k)
            for r in G.ROB: D = L.inventa(niv, np.random.default_rng(7), vueltas=2); print(f"== {L.NOM[r]}"); lee(r, D[D.robot == r])
            if N:
                c = {r: 0 for r in G.ROB}
                for i in range(N):
                    D = L.inventa(niv, np.random.default_rng(100 + i), vueltas=2)
                    for r in G.ROB: c[r] += lee(r, D[D.robot == r], decir=lambda x: None)
                print("   de cada 100 veces sale «hace falta»: " + ", ".join(f"{L.NOM[r]} {100 * c[r] / N:.0f}" for r in G.ROB))
    else: print(__doc__)
