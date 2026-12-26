#!/usr/bin/env python3
"""Rescate a mitad de corrida: ¿quién rescata ANTES? Lectura SECUNDARIA (docs/metodologia-aos.md, sección 59, «Lectura del camino», escrita antes de abrir ninguna corrida de la prueba).

  python3 analysis/rescate_camino.py exportar [--version 1]    en mullo, con las dos vueltas de un robot completas -> results/rescate59_camino.csv (una fila por rama con sus 50 medidas reservadas)
  python3 analysis/rescate_camino.py leer [--version 1]        en el notebook
  python3 analysis/rescate_camino.py inventado [N]             datos inventados: una lectura completa y, con N, cuántas de cada 100 veces sale la frase según cuál sea la verdad
Medida: el nivel del mejor de la población en los 20 episodios reservados (test.csv, probe_gen_best), promediado sobre las 50 medidas que siguen al cambio (generaciones 3825 a 7500)."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import genera_prueba as G, lee_rescate as L
PASO, GENS = 75, list(range(G.GEN0 + 75, G.GEN1 + 1, 75)); RIV = ("reparar", "gemelo", "parejo", "ap"); SALE = f"{G.NS}/results/rescate59_camino.csv"; HOR = (750, 1500, 2250, 3000, 3750); ANTES = SALE.replace("camino", "antes")
def curva(r, d):
    """Las 50 medidas de una rama, en segundos o metros. Falla si falta alguna."""
    T = {int(l["gen"]): float(l["probe_gen_best"]) for l in csv.DictReader(open(d + "/test.csv")) if l["gen"].isdigit() and l["probe_gen_best"]}; f = [g for g in GENS if g not in T]; assert not f, f"{d}: faltan medidas ({f[:3]}...)"; return [T[g] / L.ESC[r] for g in GENS]
def antes(r, d):
    """Lo medido antes del cambio (la mitad de corrida con la mezcla mala), para dibujar la carrera entera: {generación: nivel}."""
    return {int(l["gen"]): float(l["probe_gen_best"]) / L.ESC[r] for l in csv.DictReader(open(d + "/test.csv")) if l["gen"].isdigit() and l["probe_gen_best"] and int(l["gen"]) <= G.GEN0}
def exporta(v):
    F, H = [], []
    for r in G.ROB:
        X = [(w, j, *x) for w in (1, 2) for j in (0, v) for x in L.abre(r, w, j)]; n = sum(x[-1] is None for x in X); hay = all(os.path.isdir(L.carpetas(r, w, j)) for w in (1, 2) for j in (0, v))
        if n or not hay: print(f"{L.NOM[r]}: no se exporta, faltan {n} de {len(X)} corridas de las dos vueltas"); continue
        for w, j, m, s, b, z, c in X: F.append([r, j, w, m, s, b, z, int(c[5] > 1.25 and c[6] > .9)] + [f"{y:.3f}" for y in curva(r, f"{L.carpetas(r, w, j)}/{m}_{s}__{b}/s{z}")])
        for w, j, m, s, b, z, c in X:
            if b == "seguir": H += [[r, w, m, s, g, f"{y:.3f}"] for g, y in antes(r, f"{L.carpetas(r, w, j)}/{m}_{s}__{b}/s{z}").items()]
        print(f"{L.NOM[r]}: {len(X)} ramas")
    if F:
        with open(SALE + ".tmp", "w", newline="") as g: w = csv.writer(g); w.writerow("robot version vuelta mezcla poblacion brazo semilla inflada".split() + [f"g{x}" for x in GENS]); w.writerows(F)
        os.replace(SALE + ".tmp", SALE); print("->", SALE)
        with open(ANTES + ".tmp", "w", newline="") as g: w = csv.writer(g); w.writerow("robot vuelta mezcla poblacion gen nivel".split()); w.writerows(H)
        os.replace(ANTES + ".tmp", ANTES); print("->", ANTES)
def lee(r, D, version=1, decir=print):
    """D = ramas de un robot con las dos vueltas. Devuelve si el AOS con estado rescata antes que su gemelo y que la mezcla que repara."""
    import numpy as np
    from scipy.stats import t as TS
    u, N, nivel = L.UN[r], L.SANO[r][0], 1 - .025 / version; K = [f"g{x}" for x in GENS]; Y = D[K].to_numpy(float); D = D[[c for c in D if c not in K]].assign(camino=Y.mean(1)); h = {}
    M = np.stack([np.convolve(y, np.ones(5) / 5, "valid") for y in Y]) >= N / 2; antes = np.where(M.any(1), (M.argmax(1) + 5) * PASO, 10 ** 6)      # generaciones hasta que cinco medidas seguidas promedian la mitad del nivel sano
    decir(f"   Nivel medio de la segunda mitad y, de cada 100 ramas, cuántas ya pasaron la mitad del nivel sano ({N / 2:.1f} {u}) a las {', '.join(map(str, HOR))} generaciones:")
    for b in [b for b in L.B if b in set(D.brazo)]: k = (D.brazo == b).to_numpy(); decir(f"      {L.B[b]:34s} {D.camino[k].mean():5.1f} {u} |" + "".join(f"{100 * (antes[k] <= g).mean():5.0f}" for g in HOR))
    T = D.pivot_table(index=["mezcla", "vuelta", "poblacion"], columns="brazo", values="camino"); assert T.notna().all().all(), "faltan ramas"
    for b in [b for b in RIV if b in T]:
        x = (T["q"] - T[b]).groupby("mezcla").mean(); e = x.std(ddof=1) / len(x) ** .5 * TS.ppf(.5 + nivel / 2, len(x) - 1); h[b] = (x.mean(), x.mean() - e, x.mean() + e); decir(f"      AOS con estado menos {L.B[b]}: {x.mean():+.1f} {u} [{x.mean() - e:+.1f}, {x.mean() + e:+.1f}], arriba en {int((x > 0).sum())} de {len(x)} mezclas")
    si = [b for b in ("gemelo", "reparar") if b in h and h[b][1] > 0]; ok = len(si) == 2
    decir("   → " + ("mirar la red acelera el rescate: va por delante de su gemelo y de la mezcla que repara" if ok else "va por delante de " + ("su gemelo" if si == ["gemelo"] else "la mezcla que repara") + ", pero no de los dos" if si else "no se demuestra que mirar la red acelere el rescate") + ". Lectura secundaria: no cambia las frases de la regla."); return ok
def inventa(r, sube, rng, demora=None):
    """Ramas inventadas: cada población parte baja y sube en S hacia su techo; «demora» = generaciones que tarda cada brazo en llegar a la mitad. Ruido calibrado con las ramas H6 del péndulo: desvío cercano a 7 s en la diferencia de nivel medio entre dos brazos de una población."""
    import numpy as np, pandas as pd
    N = L.SANO[r][0]; F = []; g = np.array(GENS) - G.GEN0
    for k in range(10):
        dm = {b: rng.normal(0, .15) for b in sube}
        for w in (1, 2):
            for s in G.SEM[w]:
                inf = int(rng.random() < .45); base = rng.normal(0, .08)
                for b in sube:
                    techo = max(0, sube[b] + base + dm[b] * .4 + rng.normal(0, .22)); t0 = max(100, demora[b] + rng.normal(0, 500)); y = N * (.05 + techo / (1 + np.exp(-(g - t0) / 250)) + rng.normal(0, .06, len(g))); F.append([r, int(b in ("q", "gemelo")), w, f"m{k:03d}", s, b, 1, inf, *y])
    return pd.DataFrame(F, columns="robot version vuelta mezcla poblacion brazo semilla inflada".split() + [f"g{x}" for x in GENS])
if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""; v = int(sys.argv[sys.argv.index("--version") + 1]) if "--version" in sys.argv else 1
    if a == "exportar": exporta(v)
    elif a == "leer":
        import pandas as pd
        D = pd.read_csv(SALE); D = D[D.version.isin([0, v])]
        for r in G.ROB:
            d = D[D.robot == r]; E = {(w, m, s, b) for w in (1, 2) for j in (0, v) for m, s, b, _ in G.esperadas(r, w, j)}; hay = list(zip(d.vuelta, d.mezcla, d.poblacion, d.brazo))
            if set(hay) != E or len(hay) != len(E): print(f"== {L.NOM[r]}: no se lee ({len(E - set(hay))} de {len(E)} ramas por llegar)"); continue
            print(f"== {L.NOM[r]}"); lee(r, d, v)
    elif a == "inventado":
        import numpy as np
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 0; fijo = dict(seguir=.02, parejo=.35, ap=.3); lento = dict(seguir=9000, parejo=2200, ap=2200)
        V = {"llegan igual de alto y el que mira la red llega 750 generaciones antes": (dict(fijo, q=.65, gemelo=.65, reparar=.65), dict(lento, q=900, gemelo=1650, reparar=1650)), "todo igual": (dict(fijo, q=.65, gemelo=.65, reparar=.65), dict(lento, q=1500, gemelo=1500, reparar=1500)), "llega antes, pero sólo 300 generaciones": (dict(fijo, q=.65, gemelo=.65, reparar=.65), dict(lento, q=1200, gemelo=1500, reparar=1500))}
        for k, (s, t) in V.items():
            print("\nDATOS INVENTADOS:", k); lee("idp", inventa("idp", s, np.random.default_rng(1), t))
            if n: print(f"   de cada 100 veces sale «mirar la red acelera el rescate»: {100 * sum(lee('idp', inventa('idp', s, np.random.default_rng(10 + i), t), decir=lambda x: None) for i in range(n)) / n:.0f}")
    else: print(__doc__)
