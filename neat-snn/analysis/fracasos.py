#!/usr/bin/env python3
"""¿Cuántas corridas fracasan? (docs/metodologia-aos.md, sección 35.1). Una corrida fracasa si su examen queda bajo la mitad del promedio de Optuna en ese robot.

  python3 analysis/fracasos.py leer results/peores10_*.csv     la confirmación, con las semillas nuevas de la sección 35
  python3 analysis/fracasos.py viejas [indice.csv]             lo mismo con las corridas viejas (con ellas se eligió la medida: no confirman nada)
  python3 analysis/fracasos.py simular                         cuánto acierta la regla, sacando muestras de las corridas viejas
Promedio simple de los tres robots. IC: se remuestrean las mezclas de partida, dentro de cada una las corridas, y también las de la referencia.
En Walker2d la mejor de las 30 trials de Optuna fue la uniforme, así que ahí la referencia es la uniforme de la misma comparación.
"""
import csv, os, re, sys
import numpy as np
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RO = {"idp": "Doble péndulo", "hopper": "Hopper", "walker": "Walker2d"}
NOM = {"azar": "Mezcla al azar", "fija": "Las 10 peores mezclas", "estandar": "NEAT con las tasas estándar", "neat2002": "NEAT con las tasas de 2002", "uniforme": "Uniforme",
       "pesos": "Cargada a los pesos", "ap": "AOS sin estado", "critico": "AOS con estado", "simple": "AOS con estado simple", "mantiene": "AOS con estado simple, segunda versión", "optuna": "Optuna"}
EN = {"uniforme": "la uniforme", "estandar": "las tasas estándar de la tesis", "neat2002": "las de NEAT 2002"}
RIVALES, AOS, B = ["uniforme", "estandar", "neat2002"], ["ap", "critico", "simple", "mantiene"], 4000     # rivales: lo que usa quien no afina nada; con las corridas viejas no hay NEAT 2002


def viejas(f):
    """{brazo: {robot: {partida: [exámenes]}}} de las corridas enteras con recursos limitados."""
    C = {'Búsqueda con recursos limitados', 'Recursos limitados', 'Recursos limitados: AOS sin estado', 'Recursos limitados: aleatorias'}; inv = {v: k for k, v in RO.items()}
    P = [("azar", r"alea([1-5])__fija|fija_a([135])"), ("uniforme", r"ref_uniforme|uni__fija"), ("estandar", r"ref_defecto"), ("pesos", r"ref_pesos"), ("ap", r"ap_ranklin_b08|(uni|opt|a[1-5])__ap"),
         ("critico", r"crit4_(uni|opt|a1|a3|a5)"), ("optuna", r"ref_optuna20|opt__fija")]
    D, visto = {}, set()
    for l in csv.DictReader(open(f)):
        if l["redes"] != "20" or l["generaciones"] != "7500" or l["campaña"] not in C or l["robot"] not in inv or not l["examen"]: continue
        for b, p in P:
            m = re.fullmatch(p, l["brazo"]); k = (l["ruta"],)
            if m and k not in visto: visto.add(k); D.setdefault(b, {}).setdefault(inv[l["robot"]], {}).setdefault(next((g for g in m.groups() if g), "uni") if m.groups() else "", []).append(float(l["examen"])); break
    return D


def nuevas(fs):
    D = {}
    for f in fs:
        for l in csv.DictReader(open(f)):
            if l["examen"]: D.setdefault(l["brazo"], {}).setdefault(l["robot"], {}).setdefault(l["mezcla"] if l["brazo"] in ("fija", *AOS) else "", []).append(float(l["examen"]))
    return D


def cuenta(D, um=.5, seed=0, B=B, ref=None):
    """fr[brazo] = (fracasos por robot, n por robot, réplicas B × robots). La referencia se remuestrea junto con todo lo demás."""
    rng = np.random.default_rng(seed); R = [r for r in RO if all(r in D.get(b, {}) for b in RIVALES[:2])]; pon = lambda d: [np.asarray(v, float) for v in d.values()]  # noqa: E731
    re_ = {r: np.concatenate(pon(D["optuna"][r] if r in D.get("optuna", {}) else D["uniforme"][r])) for r in R}; med = {r: re_[r][rng.integers(0, len(re_[r]), (B, len(re_[r])))].mean(1) for r in R}; S = {}
    for b in NOM:
        if not all(r in D.get(b, {}) or b == "optuna" for r in R) or (b == "optuna" and "optuna" not in D): continue
        F, n, Q = [], [], []
        for r in R:
            G = pon(D[b][r]) if r in D[b] else pon(D["uniforme"][r]); c = um * re_[r].mean(); x = np.concatenate(G); F.append((x < c).mean()); n.append(f"{int((x < c).sum())}/{len(x)}"); q = np.zeros(B); K = len(G)
            ij = rng.integers(0, K, (B, K)); tot = np.zeros(B); mal = np.zeros(B)
            for k, g in enumerate(G):                                                     # cuántas veces salió esa partida; cada vez, sus corridas remuestreadas
                veces = (ij == k).sum(1)
                for v in range(1, veces.max(initial=0) + 1):
                    s = veces >= v; mal[s] += (g[rng.integers(0, len(g), (s.sum(), len(g)))] < um * med[r][s, None]).sum(1); tot[s] += len(g)
            Q.append(mal / np.maximum(tot, 1))
        S[b] = (np.array(F), n, np.array(Q).T)
    return R, S, {r: re_[r].mean() for r in R}


def ic(v, a=95): return np.percentile(v, [(100 - a) / 2, 50 + a / 2])


def nivel(S): return 100 - 5 / max(2, sum(a in S for a in AOS))              # intervalo que decide: 97.5 % con dos AOS, 98.3 % con tres (sección 36), 98.75 % con cuatro (sección 35, 23 dic 2026)


def regla(S):
    """{aos: protege} con el intervalo que decide entero bajo 0 contra cada uno de los rivales a la vez."""
    return {a: all(ic((S[a][2] - S[b][2]).mean(1), nivel(S))[1] < 0 for b in RIVALES if b in S) for a in AOS if a in S}


def informe(D, fig=None):
    R, S, ref = cuenta(D)
    if "simple" in S or "mantiene" in S:
        L = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]; NOM.update(critico="AOS con estado (árboles)", simple="AOS con estado simple, primera versión"); e = {"aprende": "simple"}.get(L[0], L[0])
        if len(L) == 2: NOM[e] = "AOS con estado simple"          # sección 53, punto 1: el nombre a secas, sólo para la versión elegida
        else: print("NO DECIDE para el AOS con estado simple: el piloto todavía no elige la versión; las dos van con su nombre\n")
    print("Referencia (Optuna; en Walker2d la uniforme): " + ", ".join(f"{RO[r]} {ref[r]:.1f}" for r in R))
    print(f"\n{'de cada 100 corridas, cuántas fracasan':38s}" + "".join(f"{RO[r]:>16s}" for r in R) + "     promedio")
    for b, (F, n, Q) in S.items(): q = ic(Q.mean(1)); print(f"{NOM[b]:38s}" + "".join(f"{100 * f:6.0f} ({k:>7s})" for f, k in zip(F, n)) + f"   {100 * F.mean():3.0f} [{100 * q[0]:.0f}, {100 * q[1]:.0f}]")
    if len(R) < 3: print("\nFaltan robots: la regla se lee con los tres."); return
    riv = [b for b in RIVALES if b in S]; G = regla(S)
    if len(riv) < 3: print("\nFalta NEAT con las tasas de 2002: lo de abajo es sólo contra " + " y ".join(NOM[b] for b in riv) + ".")
    if max(S[b][0].mean() for b in riv) <= .10: print("\nQuien no afina nada fracasa a lo más en 10 de cada 100: no hay de qué proteger y la medida se retira."); return
    for a in [a for a in AOS if a in S]:
        print(f"\n{NOM[a]}")
        for b in S:
            if b in (a, "azar", "fija"): continue
            d = (S[a][2] - S[b][2]); q = ic(d.mean(1), nivel(S) if b in RIVALES else 95); print(f"   menos {NOM[b]:30s} {100 * (S[a][0] - S[b][0]).mean():+4.0f} puntos [{100 * q[0]:+.0f}, {100 * q[1]:+.0f}]" + (f"  (decide, IC {nivel(S):.4g} %)" if b in RIVALES else "") + "   por robot: " + ", ".join(f"{100 * x:+.0f}" for x in S[a][0] - S[b][0]))
        m = S[a][0] - np.mean([S[b][0] for b in riv], 0); solo = [RO[r] for r, x in zip(R, m) if x < -.05]; que = ", ".join(f"{100 * S[b][0].mean():.0f} con {EN[b]}" for b in riv)
        if G[a]: print(f"   → Protege: fracasan {100 * S[a][0].mean():.0f} de cada 100 corridas, contra {que}. La diferencia sale de: {', '.join(solo)}." + ("" if S[a][0].mean() < .10 else " Aun así fracasa más de 1 de cada 10: no se usa como titular."))
        else: print(f"   → No se puede decir que proteja: fracasan {100 * S[a][0].mean():.0f} de cada 100 corridas, contra {que}.")
        if "pesos" in S: q = ic((S[a][2] - S["pesos"][2]).mean(1)); print("   → Contra una mezcla fija cargada a los pesos: " + ("fracasa menos." if q[1] < 0 else "fracasa más." if q[0] > 0 else "no se distinguen."))
    for um in (.4, .6):
        _, T, _ = cuenta(D, um); print(f"\nCon {100 * um:.0f} % en vez de la mitad: " + ", ".join(f"{NOM[b]} {100 * T[b][0].mean():.0f}" for b in T) + " → " + ", ".join(f"{NOM[a]} {'protege' if g else 'no pasa'}" for a, g in regla(T).items()))
    if fig: dibuja(S, fig)


def dibuja(S, s):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    INK, TXT, BG = "#14213D", "#4A5568", "#F7F6F2"; COL = {"ap": "#D9661F", "critico": "#6F7E9E" if "simple" in S else INK, "simple": "#8FB8A8" if "mantiene" in S else INK, "mantiene": INK, "optuna": "#9AA5BD"}
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 15, "axes.edgecolor": TXT, "text.color": TXT, "xtick.color": TXT, "ytick.color": INK, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
    L = sorted([b for b in S if b not in (*AOS, "optuna")], key=lambda b: -S[b][0].mean()) + [b for b in (*AOS, "optuna") if b in S]; fig, ax = plt.subplots(figsize=(10.5, .62 * len(L) + 1.3)); top = 0
    for i, b in enumerate(L):
        m, q = 100 * S[b][0].mean(), 100 * ic(S[b][2].mean(1)); top = max(top, q[1]); ax.barh(-i, m, .58, color=COL.get(b, "#C3C8D0")); ax.plot(q, [-i, -i], color="#4A5568", lw=1.6)
        ax.text(q[1] + 1, -i, f"{m:.0f}", va="center", fontsize=17, fontweight="bold", color=INK)
    ax.set_yticks([-i for i in range(len(L))], [NOM[b] for b in L]); ax.set_xlim(0, top * 1.12 + 2); [ax.spines[k].set_visible(False) for k in ("top", "right", "left")]; ax.tick_params(axis="y", length=0); ax.grid(axis="x", color="#E3E1DA"); ax.set_axisbelow(True)
    ax.set_xlabel("de cada 100 corridas, cuántas quedan bajo la mitad de Optuna (promedio de los tres robots)", fontsize=13); fig.tight_layout(); os.makedirs(os.path.dirname(s), exist_ok=True); fig.savefig(s, dpi=130); print("\n" + s)


def simular(D, n_aos=(50, 150), N=200):
    """Se sacan corridas nuevas de las viejas: líneas con 40 y AOS y uniforme con 50 o 150 por robot, 10 partidas de 5 o 15. NEAT 2002 no se ha corrido: se supone tan malo como la estándar, o tan bueno como «pesos»."""
    rng = np.random.default_rng(3); junta = {b: {r: np.concatenate([np.asarray(v, float) for v in d.values()]) for r, d in x.items()} for b, x in D.items()}
    for sup, n in [(s, n) for s in ("estandar", "pesos") for n in n_aos]:
        ok = {"ap": 0, "critico": 0, "uniforme por AOS": 0, "estándar por AOS": 0}
        for _ in range(N):
            E = {b: {r: ({str(k): rng.choice(x, n // 10) for k in range(10)} if b in AOS else {"": rng.choice(x, n if b == "uniforme" else 40)}) for r, x in d.items()} for b, d in junta.items() if b in AOS + RIVALES + ["optuna"]}
            if sup: E["neat2002"] = {r: {"": rng.choice(x, 40)} for r, x in junta[sup].items()}
            for a, g in regla(cuenta(E, B=600, seed=int(rng.integers(1e9)))[1]).items(): ok[a] += g
            for b, k in (("uniforme", "uniforme por AOS"), ("estandar", "estándar por AOS")):  # control: un AOS que rinde igual que ese rival no debe pasar
                H = dict(E); H["ap"] = {r: {str(j): rng.choice(x, n // 10) for j in range(10)} for r, x in junta[b].items()}; H.pop("critico"); ok[k] += regla(cuenta(H, B=600, seed=int(rng.integers(1e9)))[1])["ap"]
        print(f"NEAT 2002 como «{sup}», {n} corridas por robot y AOS: dice «protege» en " + ", ".join(f"{k} {100 * v / N:.0f} %" for k, v in ok.items()))


if __name__ == "__main__":
    a = sys.argv[1:]; ind = os.path.expanduser("~/Escritorio/aoSNN/datos_tesis/indice.csv")
    if a[:1] == ["viejas"]: informe(viejas(a[1] if len(a) > 1 else ind), "results/figs_azar100/fracasos_viejas.png")
    elif a[:1] == ["simular"]: simular(viejas(ind))
    elif a[:1] == ["leer"] and len(a) > 1:
        D = nuevas(a[1:]); n = lambda r, b: sum(map(len, D.get(b, {}).get(r, {}).values())); falta = [f"{RO[r]}, {NOM[b]}: {n(r, b)} de {k}" for r in RO for b, k in [(b, 50) for b in ("uniforme", *AOS)] + [("estandar", 40), ("neat2002", 40), ("pesos", 40)] + [("optuna", 40)] * (r != "walker") if n(r, b) < k]  # noqa: E731
        print("Incompleto, no se lee (sección 53, punto 3). Falta: " + "; ".join(falta)) if falta else informe(D, "results/figs_azar100/fracasos.png")
    else: sys.exit(__doc__)
