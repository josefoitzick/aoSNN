#!/usr/bin/env python3
"""Las 100 mezclas al azar con un AOS encima (docs/metodologia-aos.md, sección 36). Misma mezcla, mismas semillas (801-802) y misma media corrida que el filtro.

  python3 analysis/azar100_aos.py prueba <nombre>                 escribe data/ciclo/CIEN_<nombre>.txt para scripts_ciclo.sh (ap acepta --mascara, si H5 adopta la corrección)
  python3 analysis/azar100_aos.py exportar <nombre>               en cada cluster: results/azar100_aos_<nombre>.csv (sólo biblioteca estándar)
  python3 analysis/azar100_aos.py leer <nombre> [csv del filtro] [csv del método]            en el notebook: lecturas 1 a 3 y results/figs_azar100/cien_<nombre>.png
  python3 analysis/azar100_aos.py comparar <nombre> <otro> [csv de uno] [csv del otro] [csv del filtro]       lecturas 4 y 5: uno contra otro, mezcla por mezcla y semilla por semilla, robot por robot
Nombres: ap (AOS sin estado), simple (AOS con estado simple, mira la forma de la red; cuál es lo dice data/politica/elegida.txt), mantiene (su segunda versión, cuaderno, 23 dic 2026, 05:16) y gemela (su gemela sin estado: la mezcla corregida una vez al partir).
Corregido el 23 dic 2026, antes de correr Hopper y Walker2d (metodología, sección 53): la referencia es la mejor de las dos del filtro con sus 40 semillas, y sin ellas ese robot no se decide.
"""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOMBRE = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}; PUNTOS = {"idp": 187, "hopper": 125, "walker": 125}; UN = {"idp": "s", "hopper": "m", "walker": "m"}
QUE = {"ap": "AOS sin estado", "simple": "AOS con estado simple", "mantiene": "AOS con estado simple (segunda versión)", "gemela": "arreglo al partir (sin estado)"}
OPC = {"ap": ("--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3 --probs @{m}", 375),
       "simple": ("", 75), "mantiene": ("", 75), "gemela": ("", 375)}                                   # las arma tabla_politica.py
a = sys.argv[1:]; paso, nom = (a + ["", ""])[:2]
if paso not in ("prueba", "exportar", "leer", "comparar") or nom not in QUE: sys.exit(__doc__)


if paso == "prueba":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import tabla_politica as tp
    op, te = OPC[nom]; op += " --op-mask" if nom == "ap" and "--mascara" in a else ""; f = f"data/ciclo/CIEN_{nom}.txt"; M = [l.split() for l in open("data/rates/azar100.txt")]; assert len(M) == 100
    L = [f"# {QUE[nom]} partiendo de cada una de las 100 mezclas al azar (metodología, sección 36). Se compara con el filtro (AZ100_*), mismas semillas.",
         "# robots: idp hopper walker", "# semillas: 801-802", "# gens: 3750", f"# te: {te}"] + (["# binario: build/neat_snn_R6"] if nom == "mantiene" else [tp.binario().strip()] if nom == "simple" and tp.binario() else []) + [f"{m} | {op.format(m=m) if nom == 'ap' else tp.simple(m) if nom == 'simple' else tp.MANTIENE(m) if nom == 'mantiene' else tp.gemela(m)}" for m, p in M]
    if nom == "gemela" and tp.elegida()[1] == ["reparar"]: L = L[:2] + ["# semillas: 801-840"] + L[3:5] + [f"reparar | {tp.gemela('m001')}"]      # no depende de la mezcla: una sola mezcla fija, con las 40 semillas de las referencias
    open(f, "w").write("\n".join(L) + "\n"); print(f, sum(l[0] != "#" for l in L), "mezclas por semilla y robot"); sys.exit()
if paso == "exportar":
    F = []
    for d in sorted(glob.glob(f"runs_cluster/AR_CIEN_{nom}_*/*/*/s*")):
        m = re.match(rf"runs_cluster/AR_CIEN_{nom}_(\w+?)/[^/]+/(m\d+|reparar)/s(\d+)$", d); f = f"{d}/generalization.txt"
        if m and os.path.exists(f) and "test_mean=" in open(f).read(): F.append((m[1], m[2], m[3], f"{float(dict(l.strip().split('=', 1) for l in open(f) if '=' in l)['test_mean']) / PUNTOS[m[1]]:.4f}"))
    with open(f"results/azar100_aos_{nom}.csv", "w") as f: w = csv.writer(f); w.writerow("robot mezcla semilla examen_m".split()); w.writerows(F)
    print(f"{len(F)} exámenes en results/azar100_aos_{nom}.csv"); sys.exit()

import numpy as np, pandas as pd
rng = np.random.default_rng(0); B = 4000; I = rng.integers(0, 100, (B, 100)); q = QUE[nom]          # I: las mismas mezclas remuestreadas en los tres robots
E_ = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]          # sección 53, punto 1: se lee con la versión elegida; mientras no se elija, ninguna frase vale
ND = "" if nom not in ("simple", "mantiene") or (len(E_) == 2 and {"aprende": "simple"}.get(E_[0], E_[0]) == nom) else "   [NO DECIDE: " + ("el piloto todavía no elige la versión" if len(E_) < 2 else f"la versión elegida es «{E_[0]}»; ésta se informa al lado") + "]"


def cien(T, r):
    """Exámenes de las 100 mezclas en el robot r (mezclas × semillas 801 y 802), o cuántos hay si faltan."""
    W = T[(T.robot == r) & T.mezcla.str.fullmatch(r"m\d{3}") & T.semilla.isin([801, 802])].pivot(index="mezcla", columns="semilla", values="examen_m").sort_index()
    return W.to_numpy() if W.shape == (100, 2) and not W.isna().any().any() else int(W.notna().sum().sum())


def entre(X):
    """Desvío entre mezclas, descontado el azar de las semillas (X: ... × mezclas × semillas)."""
    return np.sqrt(np.maximum(X.mean(-1).var(-1, ddof=1) - X.var(-1, ddof=1).mean(-1) / X.shape[-1], 0))


def ic(v): return np.percentile(v, [2.5, 97.5])


def referencia(A, r):
    """La mejor de las dos referencias del filtro (uniforme y Optuna; en Walker2d son la misma mezcla) con las 40 semillas 801-840, su nombre y si está completa."""
    v = {m: A[(A.robot == r) & (A.mezcla == m) & A.semilla.between(801, 840)].examen_m.to_numpy() for m in (("uniforme",) if r == "walker" else ("uniforme", "optuna"))}; b = max(v, key=lambda m: v[m].mean() if len(v[m]) else -1); return v[b], b, all(len(x) == 40 for x in v.values())


if paso == "comparar":                                                                                 # lecturas 4 y 5 (precisión del 23 dic, 03:45): por nivel, robot por robot, en fracción de la mejor referencia
    otro = a[2]; P, S = (pd.read_csv(f) for f in (a[3] if len(a) > 3 else f"results/azar100_aos_{nom}.csv", a[4] if len(a) > 4 else f"results/azar100_aos_{otro}.csv")); A = pd.read_csv(a[5] if len(a) > 5 else "results/azar100_examenes.csv"); D = {}
    for r in NOMBRE:
        X, Y = cien(P, r), cien(S, r); G = S[(S.robot == r) & (S.mezcla == "reparar")].examen_m.to_numpy(); Y = np.full((100, 2), G.mean()) if len(G) == 40 else Y      # la gemela «reparar» no depende de la mezcla: 40 semillas suyas
        if isinstance(X, int) or isinstance(Y, int): print(f"{NOMBRE[r]}: incompleto"); continue
        v, b, ok = referencia(A, r); ref = v.mean(); dif = (X - Y) / ref; d = dif.mean(); lo, hi = ic(dif[I].mean((1, 2)) - ((G[rng.integers(0, 40, (B, 40))].mean(1) - G.mean()) / ref if len(G) == 40 else 0)); D[r] = (d, lo, hi)
        print(f"{NOMBRE[r]:14s} {q} {X.mean():.1f} {UN[r]}, {QUE[otro]} {Y.mean():.1f} {UN[r]}: diferencia {d:+.3f} de la referencia ({ref:.1f} {UN[r]}, {b}, n {len(v)}) [{lo:+.3f}, {hi:+.3f}]; queda arriba en {(X.mean(1) > Y.mean(1)).sum()} de 100 mezclas" + ("" if ok else "   REFERENCIA PROVISIONAL: no se decide"))
        if not ok: del D[r]
    if len(D) < 3: sys.exit("faltan robots o las 40 semillas de sus referencias: la regla se lee con los tres")
    gana, pierde = [NOMBRE[r] for r, (d, lo, hi) in D.items() if d >= .05 and lo > 0], [NOMBRE[r] for r, (d, lo, hi) in D.items() if hi < 0]; mucho = [NOMBRE[r] for r, (d, lo, hi) in D.items() if hi < 0 and d <= -.05]      # el mismo margen de 0.05 para los dos lados
    nada = "No se ve una ventaja de 0.05 o más: " + "; ".join(f"en {NOMBRE[r]}, entre {lo:+.2f} y {hi:+.2f}" + (" (rinde algo menos)" if hi < 0 else "" if hi < .05 else " (no se puede descartar)") for r, (d, lo, hi) in D.items()) + "."
    cabe = otro == "gemela" and all(lo > -.10 and hi < .10 for _, lo, hi in D.values())          # si además rinde más o menos en algún robot se escriben las dos cosas, y no «hace falta» (sección 53.2)
    if cabe and not gana and not mucho: nada = "No hace falta mirar la red: en los tres robots la diferencia con la mezcla corregida al partir queda dentro de ±0.10. " + nada
    tambien = " Y en los tres robots la diferencia con la mezcla corregida al partir queda dentro de ±0.10: es poco, y no se dice que haga falta mirar la red." if cabe and (gana or mucho) else ""
    if otro == "gemela": print("→ " + ((f"Hace falta mirar la red: con ella rinde más en {', '.join(gana)}, y en ningún robot menos." if not cabe else f"Mirando la red rinde más en {', '.join(gana)}, y en ningún robot menos.") if gana and not pierde else f"Mirar la red ayuda en {', '.join(gana)} y rinde menos en {', '.join(pierde)}." if gana else f"Mirar la red perjudica en {', '.join(mucho)}." if mucho else nada) + tambien + ND)
    else: print("→ " + (f"{q} supera a {QUE[otro]} en {', '.join(gana)}, y en ningún robot queda debajo." if gana and not pierde else f"{q} gana en {', '.join(gana)} y pierde en {', '.join(pierde)} contra {QUE[otro]}." if gana else f"{q} queda debajo de {QUE[otro]} en {', '.join(mucho)}." if mucho else nada) + ND)
    print("  (van en cadena: contra la mezcla propia, contra la gemela y contra el AOS sin estado; cada una confirma sólo si pasó la anterior)"); sys.exit()

A = pd.read_csv(a[2] if len(a) > 2 else "results/azar100_examenes.csv"); E = pd.read_csv(a[3] if len(a) > 3 else f"results/azar100_aos_{nom}.csv"); R = {}; mal = []
for r in NOMBRE:
    X, Y = cien(A, r), cien(E, r); un = UN[r]
    if isinstance(X, int) or isinstance(Y, int): print(f"\n{NOMBRE[r]}: incompleto (filtro {X if isinstance(X, int) else 200} y método {Y if isinstance(Y, int) else 200} de 200)"); continue
    ref = {m: A[(A.robot == r) & (A.mezcla == m)].examen_m.to_numpy() for m in ("uniforme", "optuna")}; tope, cual, ok = referencia(A, r)
    mitad = tope.mean() / 2; mb = tope[rng.integers(0, len(tope), (B, len(tope)))].mean(1)[:, None, None] / 2; u = ref["uniforme"][rng.integers(0, len(ref["uniforme"]), (B, len(ref["uniforme"])))].mean(1)
    raz = Y.mean() / X.mean(); lo, hi = ic(Y[I].mean((1, 2)) / X[I].mean((1, 2))); r1, r2 = (X < mitad).mean(), (Y < mitad).mean(); mal.append((r1, r2, (X[I] < mb).mean((1, 2)), (Y[I] < mb).mean((1, 2)), ok)); d1, d2 = ic(mal[-1][3] - mal[-1][2])
    s1, s2 = entre(X), entre(Y); k1, k2 = ic(entre(Y[I]) / np.maximum(entre(X[I]), 1e-9)); sk = f"[{100 * k1:.0f}, {100 * k2:.0f}]" if k2 < 2 else f"[{100 * min(k1, 9.99):.0f}, sin tope]"; ru = Y.mean() / ref["uniforme"].mean(); u1, u2 = ic(Y[I].mean((1, 2)) / u); c = lambda Z: "/".join(f"{v:.1f}" for v in np.percentile(Z, [10, 50, 90]))  # noqa: E731
    print(f"\n===== {NOMBRE[r]}, media corrida; {q} partiendo de las 100 mezclas")
    print(f"  promedio: fija {X.mean():.1f} {un}, con el método {Y.mean():.1f} {un}: ×{raz:.2f} [{lo:.2f}, {hi:.2f}]   percentiles 10/50/90 de las corridas: fija {c(X)}, con el método {c(Y)}")
    print(f"  corridas malas (bajo {mitad:.1f} {un}, la mitad de la mejor referencia, {cual}, n {len(tope)}): fija {100 * r1:.0f} de cada 100, con el método {100 * r2:.0f}; diferencia {100 * (r2 - r1):+.0f} [{100 * d1:+.0f}, {100 * d2:+.0f}]" + ("" if ok else "   REFERENCIA PROVISIONAL: no se decide"))
    print(f"  cuánto pesa la partida (desvío entre mezclas): fija {s1:.1f} {un}, con el método {s2:.1f} {un}; queda {100 * s2 / max(s1, 1e-9):.0f} % {sk}")
    print(f"  contra la uniforme ({ref['uniforme'].mean():.1f} {un}, n {len(ref['uniforme'])}): ×{ru:.2f} [{u1:.2f}, {u2:.2f}]; mezclas en que el método queda sobre la fija: {(Y.mean(1) > X.mean(1)).sum()} de 100")
    F = [f"Con una mezcla al azar, ponerle encima el {q} rinde {100 * (raz - 1):.0f} % más [{100 * (lo - 1):.0f}, {100 * (hi - 1):.0f}]." if lo > 1 else f"Con una mezcla al azar, el {q} rinde {100 * (1 - raz):.0f} % menos [{100 * (1 - hi):.0f}, {100 * (1 - lo):.0f}]." if hi < 1 else
         f"Con una mezcla al azar, no se puede decir si el {q} rinde más: entre {100 * (lo - 1):+.0f} y {100 * (hi - 1):+.0f} %."]
    F.append("Casi da lo mismo con qué mezcla se parta." if k2 < .5 else f"La mezcla de partida pesa menos: queda {100 * s2 / max(s1, 1e-9):.0f} % de su efecto {sk}." if k2 < 1 else f"No se puede decir si la mezcla de partida pesa menos: queda entre {100 * k1:.0f} % y {f'{100 * k2:.0f} %' if k2 < 2 else 'sin tope'} de su efecto.")
    print("  → " + " ".join(F) + ND); R[r] = (X, Y, ref)
if not R: sys.exit()
if len(R) == 3 and not all(m[4] for m in mal): print("\nCorridas malas: falta la referencia de 40 semillas de", ", ".join(NOMBRE[r] for r, m in zip(R, mal) if not m[4]) + "; no se decide")
elif len(R) == 3:                                                                                    # lectura 1 de la sección 36, la que decide: robot por robot (precisión del 23 dic, 03:45)
    f1, f2 = np.mean([m[0] for m in mal]), np.mean([m[1] for m in mal]); d1, d2 = ic(np.mean([m[3] - m[2] for m in mal], 0)); V = [ic(m[3] - m[2]) for m in mal]
    baja, sube = [NOMBRE[r] for r, v in zip(R, V) if v[1] < 0], [NOMBRE[r] for r, v in zip(R, V) if v[0] > 0]
    print(f"\n===== Corridas malas: bajan en {', '.join(baja) or 'ningún robot'}; suben en {', '.join(sube) or 'ninguno'}")
    print("→ " + (f"Protege: menos corridas malas en {len(baja)} de los tres robots y en ninguno más." if len(baja) >= 2 and not sube else f"Aumenta el riesgo en {', '.join(sube)}." if sube else f"No alcanza para decir que protege: sólo bajan en {baja[0]}." if baja else "No se ve cambio en el riesgo de una corrida mala.") + ND)
    print(f"  (informativo, no decide) promedio de los tres: de {100 * f1:.0f} a {100 * f2:.0f} de cada 100, diferencia {100 * (f2 - f1):+.0f} [{100 * d1:+.0f}, {100 * d2:+.0f}]")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK, TXT, BG, LIG, ORA, VER = "#14213D", "#4A5568", "#F7F6F2", "#A7AEB8", "#D9661F", "#2A7F8E"; col = {"ap": ORA, "simple": INK, "mantiene": INK}.get(nom, VER)
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": TXT})
fig, axs = plt.subplots(1, len(R), figsize=(4.4 * len(R), 5), squeeze=False)
for ax, (r, (X, Y, ref)) in zip(axs[0], R.items()):
    x, y = X.mean(1), Y.mean(1); top = 50 if r == "idp" else 18; ax.plot([0, top], [0, top], color=LIG, lw=1.5, ls=(0, (5, 4)), zorder=1); ax.scatter(x, y, s=34, color=col, alpha=.8, edgecolor=BG, linewidth=.8, zorder=3)
    ax.text(top * .36, top * .33, "igual que sin él", rotation=45, rotation_mode="anchor", ha="center", va="top", fontsize=11); ax.set_xlim(0, top); ax.set_ylim(0, top); ax.set_aspect("equal"); ax.grid(color="#E3E1DA", lw=.8); ax.set_axisbelow(True)
    ax.set_title(NOMBRE[r], color=INK, fontsize=16, loc="left"); ax.set_xlabel(f"mezcla al azar, fija ({UN[r]})")
axs[0][0].set_ylabel(f"la misma, con el {q}"); fig.tight_layout(); s = f"{os.environ.get('SALIDA', 'results/figs_azar100')}/cien_{nom}.png"; os.makedirs(os.path.dirname(s), exist_ok=True); fig.savefig(s, dpi=130); print("\n" + s)
