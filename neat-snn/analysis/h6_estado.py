#!/usr/bin/env python3
"""H6 (docs/notes/autoresearch-aos.md): ¿cambia la mezcla que conviene según cómo está dañada la red? Si no cambia, el estado no puede aportar en un rescate.

  python3 analysis/h6_estado.py              lee runs_cluster/AR_H6_{sana,inflada,pelada}_<robot>/
  python3 analysis/h6_estado.py --simular    cuánto tiene que valer el estado para que esta prueba lo vea (datos inventados)
  python3 analysis/h6_estado.py --rescate    ¿rescata más un AOS con estado (tabla que mira la forma de la red) que cualquier mezcla fija? (cuaderno, 23 dic 2026)
  python3 analysis/h6_estado.py --rescate --inventado [ventaja]     lo mismo con datos inventados

Contraste (principal, decidido antes de lanzar) = (podar − crecer) en la red inflada menos (podar − crecer) en la red pelada. Si es mayor que 0, la mezcla que
conviene depende del daño. Con 10 semillas sólo decide el IC 99 %; con 20, el IC 95 %.
Valor del estado (cuánto se gana) = (mejor mezcla de cada tipo de red) − (mejor mezcla única para los tres tipos), en metros o segundos por tipo de red. Se elige con
la mitad de las semillas y se mide en la otra mitad, promediando muchas divisiones: así la suerte de elegir no infla el valor (sin efecto da ≤ 0).
IC 95 %: se remuestrean semillas dentro de cada tipo; una semilla repetida nunca queda en las dos mitades.
"""
import glob, os, re, sys
import numpy as np

ENV = {"hopper": ("mjhopper_h0", 125.0, "m", "Hopper"), "walker": ("mjwalker_h0", 125.0, "m", "Walker2d"), "idp": ("mjidp", 187.0, "s", "Doble péndulo")}
TIPOS, MEZ = {"sana": "uniforme", "inflada": "alea3", "pelada": "alea1"}, ["uniforme", "podar", "crecer", "ajustar"]


def valor(Y, rng, div=200, W=None):
    """Y[tipo] = matriz mezcla × semilla; W[tipo] = peso de cada semilla (bootstrap). Devuelve el valor del estado y cuántas veces se eligió cada mezcla."""
    v = 0.0; elige = np.zeros((len(Y), Y[0].shape[0])); comun = np.zeros(Y[0].shape[0])
    for _ in range(div):
        A, B = [], []
        for t, y in enumerate(Y):
            w = np.ones(y.shape[1]) if W is None else W[t]; idx = np.flatnonzero(w); rng.shuffle(idx); k = len(idx) // 2; a, b = idx[:k], idx[k:]
            A.append(y[:, a] @ w[a] / w[a].sum()); B.append(y[:, b] @ w[b] / w[b].sum())
        A, B = np.array(A), np.array(B); c = A.mean(0).argmax(); m = A.argmax(1); comun[c] += 1
        for t in range(len(Y)): v += (B[t, m[t]] - B[t, c]) / len(Y); elige[t, m[t]] += 1
    return v / div, elige / div, comun / div


def ic(Y, rng, B=1000, div=20):
    q = []
    for _ in range(B):
        W = [np.bincount(rng.integers(0, y.shape[1], y.shape[1]), minlength=y.shape[1]).astype(float) for y in Y]
        q.append(valor(Y, rng, div, W)[0])
    return np.percentile(q, [2.5, 97.5])


def contraste(Y, rng, B=10000):
    """(podar − crecer) en la inflada − (podar − crecer) en la pelada: media, IC 95 % e IC 99 % remuestreando poblaciones dentro de cada tipo."""
    a, b = Y[1][1] - Y[1][2], Y[2][1] - Y[2][2]; q = a[rng.integers(0, len(a), (B, len(a)))].mean(1) - b[rng.integers(0, len(b), (B, len(b)))].mean(1)
    return a.mean() - b.mean(), np.percentile(q, [2.5, 97.5]), np.percentile(q, [0.5, 99.5])


def simular():
    rng = np.random.default_rng(1); N = 300
    print("desvío entre semillas 3 m, desvío entre ramas de una misma población 2.5 m; «efecto» = ventaja de podar en la inflada y de crecer en la pelada")
    for n in (10, 20):
        for ef in (0.0, 0.5, 1.0, 1.5, 2.0, 3.0):
            r = []; v = []
            for k in range(N):
                Y = []
                for t in range(3):
                    y = 9 + rng.normal(0, 3, n)[None, :] + rng.normal(0, 2.5, (4, n))
                    if t: y[t] += ef                                  # tipo 1 (inflada): podar; tipo 2 (pelada): crecer
                    Y.append(y)
                m, q95, q99 = contraste(Y, rng, 1500); r.append((m, *(q99 if n == 10 else q95), q95[1]))
                if k < 40: v.append(valor(Y, rng, 40)[0])
            r = np.array(r); print(f"n {n:2d}  efecto {ef:.1f} m: contraste {r[:, 0].mean():5.2f} m, lo ve en {100 * (r[:, 1] > 0).mean():3.0f} % de los casos; valor del estado por red {np.mean(v):5.2f} m; tope del IC 95 % del contraste {r[:, 3].mean():4.1f} m", flush=True)


def examen(d):
    f = f"{d}/generalization_post.txt"
    return float(re.search(r"test_mean=(\S+)", open(f).read())[1]) if os.path.exists(f) and os.path.exists(f"{d}/best_genome.txt") else None


INI = {"hopper": (28, 132), "walker": (46, 408), "idp": (20, 36)}
from nivel_sano import SANO, sin_nivel                                       # nivel de la mejor referencia a media corrida; es sólo la escala para juntar los robots


def forma(d, r):
    """¿Termina con la red en forma? Hasta 1.5 veces las neuronas iniciales y entre 2/3 y 1.5 veces las conexiones (la definición del rescate en el cuaderno)."""
    L = open(f"{d}/gen.csv").read().split("\n"); h = L[0].split(","); u = [l for l in L if l][-1].split(","); n, c = float(u[h.index("mean_neurons")]) / INI[r][0], float(u[h.index("mean_conns")]) / INI[r][1]
    return n <= 1.5 and 2 / 3 <= c <= 1.5


def rescate(ventaja=None):
    """Tres brazos con estado (rescate = tabla escrita a mano; aprende y mantiene = --selector forma, versiones 1 y 2), cada uno contra la mejor mezcla fija con IC 98.3 % (cuaderno, 23 dic 2026, 02:46 y 07:05). Principal: brazo − mejor mezcla fija para las dos redes dañadas, en fracción del nivel sano, promediando dos daños y los robots completos. La mejor fija se elige con la mitad de las semillas y se mide en la otra."""
    rng = np.random.default_rng(2); FIJ = MEZ + ["reparar"]; EST = ["rescate", "aprende", "mantiene"]; TODO = FIJ + ["ap", "igual"] + EST; Y = {}; F = {}
    for r, (e, dv, u, nom) in ENV.items():
        for t in ("sana", "inflada", "pelada"):
            for b in TODO + ["optuna"]:
                if ventaja is None: D = {int(d.rsplit("/s", 1)[1]): (x / dv, forma(d, r)) for d in glob.glob(f"runs_cluster/AR_H6_{t}_{r}/{e}/{b}/s*") if (x := examen(d)) is not None}
                else: D = {s: (max(.1, {"idp": 34, "hopper": 10, "walker": 9}[r] * ((1 if t == "sana" else .7) + (ventaja if b in EST else 0) + rng.normal(0, .3))), rng.random() < .5) for s in range(841, 851)} if (b != "optuna" or r == "idp") and not (t == "sana" and b == "igual") else {}
                Y[r, t, b] = {s: v[0] for s, v in D.items()}; F[r, t, b] = [v[1] for v in D.values()]
    PIDE = [(r, t, b) for r in ENV for t in ("inflada", "pelada") for b in TODO + ["optuna"] * (r == "idp")] + [(r, "sana", b) for r in ENV for b in ("uniforme", "rescate")]
    falta = [f"{ENV[r][3]} {t} {b} {len(Y[r, t, b])} de 10" for r, t, b in PIDE if len(Y[r, t, b]) < 10] + (sin_nivel() if ventaja is None else [])
    if falta: print("incompleto, no se lee (se mira una sola vez, con los tres robots). Falta: " + "; ".join(falta)); return
    L = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]; ya = len(L) == 2; print("versión adoptada del AOS con estado simple: " + (L[0] if ya else "todavía sin decidir con el piloto; de aprende y mantiene no se escribe ninguna frase (53.1)"))
    listos = []
    for r, (e, dv, u, nom) in ENV.items():
        print(f"\n===== {nom} ({u}; nivel sano {SANO[r]:.1f}). Examen del mejor campeón posterior al cambio, y de cada 100 corridas, cuántas terminan con la red en forma"); ok = True
        for t in ("inflada", "pelada", "sana"):
            print(f"  {t:8s}" + "  ".join(f"{b} {np.mean(list(Y[r, t, b].values())):.1f} ({100 * np.mean(F[r, t, b]):.0f}, n {len(Y[r, t, b])})" for b in TODO + ["optuna"] if len(Y[r, t, b]) > 1))
            ok &= t == "sana" or all(len(Y[r, t, b]) >= 10 for b in FIJ + EST)
        if ok: listos.append(r)
    print("\nrobots completos:", listos)
    for b in FIJ + EST: x = [100 * np.mean(F[r, t, b]) for r in listos for t in ("inflada", "pelada")]; print(f"2. En forma al final, {b}: {np.mean(x):.0f} de cada 100 (de {min(x):.0f} a {max(x):.0f} según robot y red)")
    G = {b: np.mean([100 * np.mean(F[r, t, b]) for r in listos for t in ("inflada", "pelada")]) for b in MEZ + ["rescate"]}; print("   80 o más con rescate y 30 o menos con uniforme, podar, crecer y ajustar: " + ("se cumple" if G["rescate"] >= 80 and max(G[b] for b in MEZ) <= 30 else "no se cumple") + " (reparar se informa aparte: está hecha para terminar en forma)")
    if not listos: return
    def fijas(r): return FIJ + ["optuna"] * (r == "idp")
    def tabla(R, e): return [np.array([[Y[r, t, b][s] / SANO[r] for s in sorted(set.intersection(*[set(Y[r, t, x]) for x in fijas(r) + [e]]))] for b in fijas(r) + [e]]) for r in R for t in ("inflada", "pelada")]
    for r in listos:
        s = sorted(set(Y[r, "sana", "rescate"]) & set(Y[r, "sana", "uniforme"])); x, y = (np.array([Y[r, "sana", b][k] for k in s]) for b in ("rescate", "uniforme")); i = rng.integers(0, len(s), (10000, len(s))); q = np.percentile(x[i].mean(1) / y[i].mean(1), [2.5, 97.5])
        print(f"4. No dañar, {ENV[r][3]}: rescate / uniforme en la red sana ×{x.mean() / y.mean():.2f} [{q[0]:.2f}, {q[1]:.2f}] → " + ("no baja de 0.90" if q[0] >= .9 else "baja de 0.90" if q[1] < .9 else f"no se puede decir: entre {q[0]:.2f} y {q[1]:.2f}"))
    def dif(C, W, div):
        v = 0.; el = np.zeros(len(FIJ) + 1)
        for _ in range(div):
            A, B = [], []
            for y, w in zip(C, W):
                i = np.flatnonzero(w); rng.shuffle(i); k = len(i) // 2; a, b = i[:k], i[k:]; A.append(y[:, a] @ w[a] / w[a].sum()); B.append(y[:, b] @ w[b] / w[b].sum())
            for j in range(0, len(A), 2): c = (A[j] + A[j + 1])[:-1].argmax(); el[c] += 2 / len(A); v += (B[j][-1] + B[j + 1][-1] - B[j][c] - B[j + 1][c]) / len(A)
        return v / div, el / div
    for nom, R, e in [(n, R, e) for n, R in [("LOS ROBOTS COMPLETOS JUNTOS", listos)] + [(ENV[r][3], [r]) for r in listos] for e in EST]:
        C = tabla(R, e); uno = [np.ones(y.shape[1]) for y in C]; v, el = dif(C, uno, 1000)
        q = np.percentile([dif(C, [np.bincount(rng.integers(0, y.shape[1], y.shape[1]), minlength=y.shape[1]).astype(float) for y in C], 20)[0] for _ in range(1000)], [0.8333, 99.1667])
        c = [int((C[j].mean(1) + C[j + 1].mean(1))[:-1].argmax()) for j in range(0, len(C), 2)]; q[0] = min(q[0], np.percentile(np.mean([d[rng.integers(0, len(d), (10000, len(d)))].mean(1) for d in (y[-1] - y[c[j // 2]] for j, y in enumerate(C))], 0), .8333))
        print(f"{nom}: {e} − mejor mezcla fija = {v:+.2f} del nivel sano [{q[0]:+.2f}, {q[1]:+.2f}] (IC 98.3 %)" + ("   (informativo)" if nom != "LOS ROBOTS COMPLETOS JUNTOS" else "   (sin frase, 53.1)" if e not in ("rescate", L[0] if ya else "") else "   → mirar la red rescata más que las mezclas fijas que se probaron" if q[0] > 0 else "   → rescata menos que la mejor mezcla fija" if q[1] < 0 else f"   → no se puede decir: entre {q[0]:+.2f} y {q[1]:+.2f}") + "; mejor fija: " + ", ".join(f"{b} {100 * p:.0f} %" for b, p in zip(FIJ + ["optuna"], el) if p > .15))
        for b in ["igual", "ap"] + ["optuna"] * (R == ["idp"]) + FIJ + ["rescate"] * (e != "rescate") + ["aprende"] * (e == "mantiene"):              # informativas, pareadas por población
            P = [np.array([(Y[r, t, e][s] - Y[r, t, b][s]) / SANO[r] for s in sorted(set(Y[r, t, b]) & set(Y[r, t, e]))]) for r in R for t in ("inflada", "pelada")]
            if min(map(len, P)) < 6: continue
            q = np.percentile(np.mean([p[rng.integers(0, len(p), (4000, len(p)))].mean(1) for p in P], 0), [2.5, 97.5]); print(f"    contra {b:9s} {np.mean([p.mean() for p in P]):+.2f} [{q[0]:+.2f}, {q[1]:+.2f}]")


def main():
    if "--rescate" in sys.argv: return rescate(float((sys.argv + ["0.15"])[sys.argv.index("--inventado") + 1]) if "--inventado" in sys.argv else None)
    rng = np.random.default_rng(1)
    for r, (e, dv, u, nom) in ENV.items():
        D = {(t, b): {int(d.rsplit("/s", 1)[1]): x / dv for d in glob.glob(f"runs_cluster/AR_H6_{t}_{r}/{e}/{b}/s*") if (x := examen(d)) is not None} for t in TIPOS for b in MEZ + ["ap"]}
        print(f"\n===== {nom} ({u}); examen del mejor campeón posterior al cambio")
        for t, m in TIPOS.items():                                    # control: ¿las poblaciones de partida son lo que dicen ser?
            q = [next((l.split(",") for l in open(f) if l.startswith("1875,")), None) for f in glob.glob(f"runs_cluster/SONDA_{r}/{e}/{m}/s*/gen.csv")]; q = [z for z in q if z]
            if q: print(f"  red {t:8s} al partir (g1875, {len(q)} poblaciones): {np.median([float(z[9]) for z in q]):6.0f} neuronas, {np.median([float(z[10]) for z in q]):6.0f} conexiones (medianas)")
        print(f"  {'red':9s}" + "".join(f"{b:>22s}" for b in MEZ + ["ap"]))
        for t in TIPOS:
            f = f"  {t:9s}"
            for b in MEZ + ["ap"]:
                x = np.array(list(D[t, b].values()))
                if len(x) < 2: f += f"{'n ' + str(len(x)):>22s}"; continue
                q = np.percentile(x[rng.integers(0, len(x), (4000, len(x)))].mean(1), [2.5, 97.5]); f += f"{x.mean():7.1f} [{q[0]:4.1f}, {q[1]:4.1f}]"
            print(f)
        S = {t: sorted(set.intersection(*[set(D[t, b]) for b in MEZ])) for t in TIPOS}; n = min(map(len, S.values()))
        P = {t: sorted(set(D[t, "podar"]) & set(D[t, "crecer"])) for t in ("inflada", "pelada")}     # el contraste sólo usa podar y crecer: en el péndulo tienen 20 semillas y las otras dos mezclas, 10
        if min(map(len, P.values())) < 10: print(f"  faltan corridas para el contraste (podar y crecer completas: { {t: len(x) for t, x in P.items()} } de 10)"); continue
        m, q95, q99 = contraste([None] + [np.array([[0.0] * len(P[t]), [D[t, "podar"][s] for s in P[t]], [D[t, "crecer"][s] for s in P[t]]]) for t in ("inflada", "pelada")], rng)
        print(f"  CONTRASTE: {m:+.2f} {u}  IC 95 % [{q95[0]:+.2f}, {q95[1]:+.2f}]  IC 99 % [{q99[0]:+.2f}, {q99[1]:+.2f}]  ({' y '.join(str(len(x)) for x in P.values())} semillas: decide el de {95 if min(map(len, P.values())) >= 20 else 99} %)")
        if n < 10: print(f"  faltan corridas para el valor del estado (semillas completas por tipo: { {t: len(s) for t, s in S.items()} })"); continue
        Y = [np.array([[D[t, b][s] for s in S[t]] for b in MEZ]) for t in TIPOS]
        v, el, co = valor(Y, rng, 1000); lo, hi = ic(Y, rng)
        print(f"  VALOR DEL ESTADO: {v:+.2f} {u} por red [{lo:+.2f}, {hi:+.2f}] (semillas por tipo {[len(s) for s in S.values()]})")
        print("  mezcla elegida: " + "; ".join(f"{t}: " + ", ".join(f"{b} {100 * p:.0f} %" for b, p in zip(MEZ, el[i]) if p > 0.15) for i, t in enumerate(TIPOS)) + "; común: " + ", ".join(f"{b} {100 * p:.0f} %" for b, p in zip(MEZ, co) if p > 0.15))
        for t, a, b in [("inflada", "podar", "uniforme"), ("pelada", "crecer", "uniforme"), ("inflada", "ap", "uniforme"), ("pelada", "ap", "uniforme"), ("sana", "ap", "uniforme")]:
            s = sorted(set(D[t, a]) & set(D[t, b]))
            if len(s) < 10: print(f"  red {t}: {a} / {b}, faltan corridas ({len(s)} de 10)"); continue
            x, y = np.array([D[t, a][k] for k in s]), np.array([D[t, b][k] for k in s]); i = rng.integers(0, len(s), (5000, len(s))); q = np.percentile(x[i].mean(1) / y[i].mean(1), [2.5, 97.5])
            print(f"  red {t}: {a} / {b} ×{x.mean() / y.mean():.2f} [{q[0]:.2f}, {q[1]:.2f}]  {int((x > y).sum())}/{len(s)} semillas")


if __name__ == "__main__":
    simular() if "--simular" in sys.argv else main()
