#!/usr/bin/env python3
"""Rescate a mitad de corrida: ¿el que rescata es el que vuelve a conectar los sensores perdidos? Lectura del MECANISMO, secundaria (docs/metodologia-aos.md, sección 59, «Lectura del mecanismo», escrita antes de abrir la prueba).

  python3 analysis/rescate_sensores.py exportar [--version 1]     en mullo, con las dos vueltas de un robot completas -> results/rescate59_sensores.csv (una fila por rama)
  python3 analysis/rescate_sensores.py leer                        en el notebook
Cuenta sobre las 20 redes de la población, al cambiar de método (generación 3750) y al final (7500): cuántas entradas quedan sin ninguna conexión directa a un motor (encendida y con peso) y si más de la mitad de las redes tiene
las que no tienen reemplazo. Péndulo: el ángulo entre las dos barras y las dos velocidades de giro, en sus dos sentidos (4, 5 y 12 a 15). Hopper: la altura y la velocidad de avance, en su sentido negativo (1 y 11; agregado el 24 dic, con
0 corridas de la prueba en Hopper). Walker2d: ninguna."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import genera_prueba as G, lee_rescate as L
VIT = dict(idp={4, 5, 12, 13, 14, 15}, hopper={1, 11}, walker=set()); QUE = dict(idp="las tres señales", hopper="las dos señales"); SALE = f"{G.NS}/results/rescate59_sensores.csv"; CAB = "robot version vuelta mezcla poblacion brazo semilla inflada tienen_ini sueltos_ini tienen_fin sueltos_fin ocultas_fin examen".split()
def poblacion(p, r, n=20):
    """Por red: (tiene las entradas sin reemplazo de ese robot, entradas sin motor, neuronas ocultas)."""
    T = open(p).read().split("\n"); i = 0; R = []
    while i < len(T) and len(R) < n:
        if not T[i].startswith("genome "): i += 1; continue
        c = T[i].split(); nn, nc = int(c[-2]), int(c[-1]); N = {int(a[0]): int(a[1]) for a in (t.split() for t in T[i + 1:i + 1 + nn])}
        con = {int(a[1]) for a in (t.split() for t in T[i + 1 + nn:i + 1 + nn + nc]) if a[5] == "1" and float(a[3]) > 0 and N[int(a[1])] == 0 and N[int(a[2])] == 2}
        R.append((VIT[r] <= con, sum(v == 0 for v in N.values()) - len(con), sum(v == 1 for v in N.values()))); i += 1 + nn + nc
    return R
med = lambda R, k: sum(x[k] for x in R) / len(R)
def exporta(v):
    F = []
    for r in G.ROB:
        hay = all(os.path.isdir(L.carpetas(r, w, j)) for w in (1, 2) for j in (0, v)); X = [(w, j, *x) for w in (1, 2) for j in (0, v) for x in L.abre(r, w, j)] if hay else []
        if not hay or any(x[-1] is None for x in X): print(f"{L.NOM[r]}: no se exporta, faltan corridas de las dos vueltas ({sum(x[-1] is None for x in X)})"); continue
        ini = {}
        for w, j, m, s, b, z, c in X:
            if (w, m, s) not in ini: o = f"runs_cluster/{'AZ100' if w == 1 else 'AR_POB59'}_{r}{'' if w == 1 else '_' + r}/{L.ENV[r]}/{m}/s{s}/checkpoint.txt"; ini[w, m, s] = poblacion(o, r)
            a, f = ini[w, m, s], poblacion(f"{L.carpetas(r, w, j)}/{m}_{s}__{b}/s{z}/checkpoint.txt", r); F.append([r, j, w, m, s, b, z, int(c[5] > 1.25 and c[6] > .9), f"{med(a, 0):.2f}", f"{med(a, 1):.2f}", f"{med(f, 0):.2f}", f"{med(f, 1):.2f}", f"{med(f, 2):.1f}", f"{c[0]:.3f}"])
        print(f"{L.NOM[r]}: {len(X)} ramas")
    if F:
        with open(SALE + ".tmp", "w", newline="") as g: w = csv.writer(g); w.writerow(CAB); w.writerows(F)
        os.replace(SALE + ".tmp", SALE); print("->", SALE)
def lee(r, D):
    u = L.UN[r]; print(f"== {L.NOM[r]}: {len(D) // D.brazo.nunique()} poblaciones por brazo. Al cambiar de método, {D.drop_duplicates(['vuelta', 'mezcla', 'poblacion']).sueltos_ini.mean():.1f} sensores sin motor en promedio")
    if r in QUE:
        P = D[D.tienen_ini <= .5]; T = P[P.tienen_fin > .5]; N = P[P.tienen_fin <= .5]; n = len(P) // D.brazo.nunique(); print(f"   {n} poblaciones partieron sin alguna de {QUE[r]}. Todas las formas de seguir juntas: las que la recuperaron, {T.examen.mean():.1f} {u} ({len(T)}); las que no, {N.examen.mean():.1f} {u} ({len(N)})")
    for b in [b for b in L.B if b in set(D.brazo)]:
        d = D[D.brazo == b]; t = f"   {L.B[b]:34s} sensores sin motor al final {d.sueltos_fin.mean():5.1f} | ocultas (mediana) {d.ocultas_fin.median():4.0f} | examen {d.examen.mean():5.1f} {u}"
        if r in QUE: p = d[d.tienen_ini <= .5]; q = lambda x: f"{100 * (x.tienen_fin > .5).mean():3.0f}" if len(x) else " - "; t += f" | recuperan {QUE[r]} {q(p)} de cada 100 (infladas {q(p[p.inflada == 1])}, las demás {q(p[p.inflada == 0])})"
        print(t)
if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""; v = int(sys.argv[sys.argv.index("--version") + 1]) if "--version" in sys.argv else 1
    if a == "exportar": exporta(v)
    elif a == "leer":
        import pandas as pd
        D = pd.read_csv(SALE)
        for r in [r for r in G.ROB if (D.robot == r).any()]: lee(r, D[D.robot == r])
    else: print(__doc__)
