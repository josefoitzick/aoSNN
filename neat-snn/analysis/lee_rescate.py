# Lectura de la prueba de rescate a mitad de corrida (metodología, sección 59; regla escrita antes de tener ninguna corrida).
#   en mullo:        cd ~/aoSNN/neat-snn && python3 <esta carpeta>/lee_rescate.py puerta          (sólo «seguir con la mezcla mala»: ¿hay algo que rescatar en ese robot?)
#                                           python3 <esta carpeta>/lee_rescate.py exportar        -> results/rescate59.csv (sólo robots COMPLETOS, con los rivales y el AOS con estado; de los demás cuenta lo que falta)
#   en el notebook:  python3 lee_rescate.py leer [archivo.csv] [--version 1] [--algoritmo SARSA]      (2 o 3: otra versión del AOS con estado contra los mismos rivales, con un intervalo más exigente)
#   sin datos:       python3 lee_rescate.py ensayo          (situaciones inventadas; comprueba que sale la frase que corresponde)
#                    python3 lee_rescate.py acierta [N] [vueltas] [cuál]   (cuántas veces de cada 100 sale cada frase según cuál sea la verdad)
import csv, glob, os, sys
import genera_prueba as G
ROB = G.ROB; ENV = dict(idp="mjidp", hopper="mjhopper_h0", walker="mjwalker_h0"); ESC = dict(idp=187., hopper=125., walker=125.); UN = dict(idp="s", hopper="m", walker="m"); INI = dict(idp=(20., 36.), hopper=(28., 132.), walker=(46., 408.))
NOM = dict(idp="péndulo", hopper="Hopper", walker="Walker2d"); EL = dict(idp="el péndulo", hopper="Hopper", walker="Walker2d")
SANO = dict(idp=(36.4, .8), hopper=(12.6, .6), walker=(10.8, .4))      # empezar de nuevo: media corrida desde cero con la mejor mezcla conocida, 40 semillas (801-840), promedio y error; results/azar100_examenes.csv
NUEVO = dict(idp=(15.4, 2.0), hopper=(12.6, .6), walker=(10.8, .4))    # lo mismo repartiendo parejo, para quien no tiene una mezcla afinada
PUERTA, MITAD, MARGEN = .80, .50, .10; CAMPOS = "robot version vuelta mezcla poblacion brazo semilla examen entera reeval curva_ini curva_fin neuronas_ini conexiones_ini neuronas_fin conexiones_fin casillas".split()
B = dict(seguir="seguir con la mezcla mala", parejo="repartir parejo", optuna="pasar a la mezcla de Optuna", reparar="mezcla fija que repara", ap="AOS sin estado", q="AOS con estado (Q-learning)", gemelo="gemelo que no mira la red", promedio="su mezcla promedio, puesta fija", sarsa="AOS con estado (SARSA)", ppo="AOS con estado (PPO)")
# ---------------------------------------------------------------- exportar (biblioteca estándar)
def media(f):
    try: return next(float(l.split("=")[1]) for l in open(f) if l.startswith("test_mean="))
    except (OSError, StopIteration, ValueError): return None
def corrida(r, d):
    """Una rama terminada: examen del campeón posterior al cambio, los otros dos exámenes, curva y tamaño antes y al final, y qué pidió la política. None si le falta algo."""
    E = [media(f"{d}/{f}.txt") for f in ("generalization_post", "generalization", "generalization_reeval")]
    if None in E or not os.path.exists(d + "/gen.csv"): return None
    g = [l for l in csv.DictReader(open(d + "/gen.csv")) if l["gen"].isdigit()]; u = int(g[-1]["gen"]) if g else 0
    if u != G.GEN1: return None
    t = [(int(l["gen"]), float(l["probe_gen_best"])) for l in csv.DictReader(open(d + "/test.csv")) if l["gen"].isdigit() and l["probe_gen_best"] not in ("", None)]; e = ESC[r]; cur = lambda a: (lambda x: sum(x) / len(x) / e if x else float("nan"))([v for k, v in t if a - 225 < k <= a])
    tam = lambda a, c, n0: (lambda x: sum(x) / len(x) / n0)([float(l[c]) for l in g if a - 50 < int(l["gen"]) <= a]); n0, c0 = INI[r]; k = {}
    if os.path.exists(d + "/politica.csv"):
        f = next((l.split("=", 1)[1].strip() for l in open(d + "/config.txt") if l.split("=")[0].strip() in ("policy", "policy_file")), "") if os.path.exists(d + "/config.txt") else ""; assert f and os.path.exists(f), f"{d}: no encuentro la política con que corrió ({f or 'config.txt no la nombra'})"; A = G.acciones(f)      # la acción se anota como el operador que más hijos recibe
        for l in csv.DictReader(open(d + "/politica.csv")):
            if l.get("accion") not in (None, "") and int(l["gen"]) < G.GEN1: q = f"{l['celda']}:{A[int(l['accion'])]}"; k[q] = k.get(q, 0) + 1
    return [x / e for x in E] + [cur(G.GEN0), cur(G.GEN1), tam(G.GEN0, "mean_neurons", n0), tam(G.GEN0, "mean_conns", c0), tam(G.GEN1, "mean_neurons", n0), tam(G.GEN1, "mean_conns", c0), " ".join(f"{q}:{v}" for q, v in sorted(k.items()))]
def carpetas(r, v, j): return f"runs_cluster/AR_{G.nombre(r, v, j)}_{r}/{ENV[r]}"
def filas(r, v, j, X): return [[r, j, v, m, s, b, z] + [f"{x:.4f}" if isinstance(x, float) else x for x in c] for m, s, b, z, c in X]
def abre(r, v, j, br=None): return [(m, s, b, z, corrida(r, f"{carpetas(r, v, j)}/{m}_{s}__{b}/s{z}")) for m, s, b, z in G.esperadas(r, v, j, br)]
def puerta(decir=print):
    """Sólo mira «seguir con la mezcla mala» de la primera vuelta, y sólo cuando están las 60. No abre ningún otro brazo. Devuelve, por robot, si hay algo que rescatar (None = todavía no se sabe)."""
    H = {}
    for r in ROB:
        X = abre(r, 1, 0, ["seguir"]); f = sum(x[4] is None for x in X); H[r] = None
        if f: decir(f"{NOM[r]}: faltan {f} de {len(X)} corridas de «seguir»; todavía no se sabe."); continue
        S = sum(x[4][0] for x in X) / len(X); N = SANO[r][0]; H[r] = S <= PUERTA * N; decir(f"{NOM[r]}: siguiendo con la mezcla mala se llega a {S:.1f} {UN[r]}, {100 * S / N:.0f} de cada 100 de una media corrida sana ({N:.1f}): " + ("hay algo que rescatar, se sigue." if H[r] else "NO hay nada que rescatar. Se escribe eso y se retiran de la cola las corridas de este robot que no hayan partido."))
    return H
def exporta(sale="results/rescate59.csv"):
    F = []; H = puerta(lambda x: None)
    for v in (1, 2):
        for r in ROB:
            C = {}
            if H[r] is False:
                if v == 1: F += filas(r, 1, 0, abre(r, 1, 0, ["seguir"])); print(f"{NOM[r]}: no hay nada que rescatar; sólo se escriben las 60 corridas de «seguir».")
                continue
            for j in (0, 1, 2, 3, 11, 12, 13):
                base = carpetas(r, v, j)
                if not glob.glob(base + "/*__*"): continue
                t = f"{NOM[r]}, vuelta {v}, " + (f"mezcla promedio de la versión {j - 10}, puesta fija" if j > 10 else f"versión {j} del AOS con estado" if j else "rivales"); X = abre(r, v, j); f = [x[2] for x in X if x[4] is None]
                if f: print(f"{t}: INCOMPLETO, faltan {len(f)} de {len(X)}: " + ", ".join(f"{b} {f.count(b)}" for b in dict.fromkeys(f)) + ". No se escribe ningún resultado de estas corridas."); continue
                C[j] = filas(r, v, j, X); print(f"{t}: completo, {len(X)} corridas")
            if 0 in C and any(0 < j < 10 for j in C): F += [x for j in C if j < 10 or j - 10 in C for x in C[j]]
            elif C: print(f"   {NOM[r]}, vuelta {v}: no se escribe nada hasta que estén los rivales y el AOS con estado.")
    if F:
        with open(sale + ".tmp", "w", newline="") as g: w = csv.writer(g); w.writerow(CAMPOS); w.writerows(F)
        os.replace(sale + ".tmp", sale); print("->", sale)
# ---------------------------------------------------------------- lectura
def f1(x): return f"{x:.1f}".replace("-0.0", "0.0")
def intervalo(T, a, b, nivel):
    """Diferencia a − b: se promedian las poblaciones (y las vueltas) dentro de cada mezcla, y las 10 mezclas llevan un intervalo t con 9 grados de libertad."""
    from scipy.stats import t as TS
    x = (T[a] - T[b]).groupby("mezcla").mean(); s = x.std(ddof=1) / len(x) ** .5 * TS.ppf(.5 + nivel / 2, len(x) - 1); return x.mean(), x.mean() - s, x.mean() + s
def veredicto(r, D, versiones=1):
    """D = corridas de UN robot, completo. Devuelve los hechos (diccionario) y las frases, en orden. No escribe nada."""
    import numpy as np
    from scipy.stats import t as TS
    niv = 1 - .025 / versiones; T = D.pivot_table(index=["mezcla", "poblacion"], columns="brazo", values="examen"); M = T.groupby("mezcla").mean(); m = M.mean(); u, S, mg = UN[r], SANO[r][0], MARGEN * SANO[r][0]; h, F = dict(nivel=m.to_dict()), []
    I = lambda a, b: intervalo(T, a, b, niv); de = lambda x: f"{x[0]:+.1f} {u} [{x[1]:+.1f}, {x[2]:+.1f}]"; ran = lambda x: f"entre {x[1]:+.1f} y {x[2]:+.1f} {u}"; lab = NOM[r]
    s1 = D[(D.brazo == "seguir") & (D.vuelta == D.vuelta.min())].examen.mean(); h["puerta"] = bool(s1 <= PUERTA * S)      # se decide una sola vez, con la primera vuelta
    if not h["puerta"]:
        F.append(f"En {EL[r]} no hay nada que rescatar: siguiendo con la mezcla mala se llega a {s1:.1f} {u}, {100 * s1 / S:.0f} de cada 100 de una media corrida sana ({S:.1f}; se pedía 80 o menos). No se compara ningún brazo."); return h, F
    perdido = S - m.seguir; R = {}
    for b in [x for x in T.columns if x != "seguir"]: x = I(b, "seguir"); R[b] = dict(i=x, si=bool(x[1] > 0 and x[0] >= MITAD * perdido), rec=x[0] / perdido)
    h["rescata"] = {b: v["si"] for b, v in R.items()}; h["recupera"] = {b: v["rec"] for b, v in R.items()}
    q, p, d = R["q"], R["ap"], I("q", "ap"); h["q-ap"] = d; rec = lambda v: f"recupera {100 * v['rec']:.0f} de cada 100 de lo perdido"
    if q["si"] and not p["si"] and d[1] > 0: h["principal"] = "sólo el AOS con estado"; F.append(f"En {EL[r]} el AOS con estado rescata y el AOS sin estado no: uno {rec(q)} y el otro {100 * p['rec']:.0f}; diferencia {de(d)}.")
    elif q["si"] and p["si"]: h["principal"] = "los dos"; F.append(f"En {EL[r]} rescatan los dos AOS, " + ("y el AOS con estado más" if d[1] > 0 else "y el AOS sin estado más" if d[2] < 0 else "y rinden lo mismo" if max(-d[1], d[2]) < mg else "y no se puede decir cuál más") + f": diferencia {de(d)}.")
    elif q["si"]: h["principal"] = "no se separan"; F.append(f"En {EL[r]} el AOS con estado rescata ({rec(q)}), pero no se puede decir que el AOS sin estado no lo haga: la diferencia va {ran(d)}.")
    elif p["si"]: h["principal"] = "sólo el AOS sin estado"; F.append(f"En {EL[r]} rescata el AOS sin estado y el AOS con estado no" + ("" if d[2] < 0 else ", aunque los dos no se separan") + f": diferencia {de(d)}.")
    else:
        x = q["i"]; h["principal"] = "ninguno"; F.append(f"En {EL[r]} no rescata ninguno de los dos AOS. El AOS con estado " + (f"mejora la mezcla mala en {de(x)}, pero {rec(q)}, menos de la mitad." if x[1] > 0 else f"empeora la mezcla mala: {de(x)}." if x[2] < 0 else f"no se separa de seguir con la mezcla mala: {ran(x)}."))
    e = I("q", "parejo"); h["q-parejo"] = e; h["parejo"] = "gana" if e[1] > 0 else "pierde" if e[2] < 0 else "igual" if max(-e[1], e[2]) < mg else "no se sabe"
    F.append({"gana": f"Le gana a repartir parejo, que no aprende nada: {de(e)}.", "pierde": f"Repartir parejo, que no aprende nada, rescata más que el AOS con estado: {de(e)}.", "igual": f"Repartir parejo hace lo mismo que el AOS con estado: la diferencia es menor que {mg:.1f} {u} ({ran(e)}).", "no se sabe": f"No se puede decir si repartir parejo hace lo mismo que el AOS con estado: la diferencia va {ran(e)}."}[h["parejo"]])
    g = I("q", "gemelo") if "gemelo" in T else (0., 0., 0.); h["q-gemelo"] = g; op = set(); tot = 0; K = {}
    for c in D[D.brazo == "q"].casillas.fillna(""):
        for x in str(c).split():
            a, o, n = x.split(":"); K.setdefault(a, {}); K[a][o] = K[a].get(o, 0) + int(n); tot += int(n)
    if len(K) > 1: op = {max(v, key=v.get) for v in K.values() if sum(v.values()) >= .05 * tot}      # con tabla: lo que pide cada casilla visitada (5 de cada 100 decisiones o más)
    else: op = {o for v in K.values() for o, n in v.items() if n >= .05 * tot}                        # sin casillas (una red): los operadores que pidió
    h["operadores"] = len(op); h["mirar"] = "tabla igual" if len(op) < 2 or "gemelo" not in T else "sí" if g[1] > 0 else "perjudica" if g[2] < 0 else "no" if max(-g[1], g[2]) < mg else "no se sabe"
    h["reparto"] = ""
    if h["mirar"] == "sí":       # el gemelo puede pedir casi un solo operador: su propia mezcla promedio, puesta fija, separa «mira la red» de «reparte mejor»
        w = I("q", "promedio") if "promedio" in T else None; h["q-promedio"] = w; h["reparto"] = "falta" if w is None else "gana" if w[1] > 0 else "pierde" if w[2] < 0 else "igual" if max(-w[1], w[2]) < mg else "no se sabe"
        if h["reparto"] in ("igual", "pierde"): h["mirar"] = "reparto"
        F.append({"falta": f"Mirar la red le sirve: le gana a su gemelo, que se entrenó igual pero no la mira: {de(g)}. Queda sin separar si es por mirarla durante la corrida o por el reparto que así aprendió (eso lo diría su propia mezcla promedio, puesta fija: brazo optativo, genera_prueba.py --promedio).",
                  "gana": f"Mirar la red le sirve: le gana a su gemelo, que se entrenó igual pero no la mira ({de(g)}), y también a su propia mezcla promedio puesta fija, que usa los mismos operadores en la misma proporción ({de(w or g)}).",
                  "no se sabe": f"Mirar la red le sirve frente a su gemelo, que se entrenó igual pero no la mira ({de(g)}); no se puede decir si es por mirarla o sólo por el reparto que aprendió: la diferencia con su propia mezcla promedio, puesta fija, va {ran(w or g)}.",
                  "igual": f"Le gana a su gemelo ({de(g)}), pero no por mirar la red: su propia mezcla promedio, puesta fija, hace lo mismo ({ran(w or g)}). Lo que aprendió es un buen reparto.",
                  "pierde": f"Le gana a su gemelo ({de(g)}), pero no por mirar la red: su propia mezcla promedio, puesta fija, rinde más ({de(w or g)}). Lo que aprendió es un buen reparto."}[h["reparto"]])
    else: F.append({"tabla igual": "No es que mirar la red le sirva: la tabla pidió el mismo operador en todas las casillas por las que pasó, así que equivale a una mezcla fija elegida para este robot.", "perjudica": f"Mirar la red perjudicó: su gemelo, que no la mira, rinde más: {de(g)}.", "no": f"Mirar la red no le sirve: su gemelo, que no la mira, hace lo mismo ({ran(g)}).", "no se sabe": f"No se puede decir si mirar la red le sirve: la diferencia con su gemelo va {ran(g)}."}[h["mirar"]])
    z = I("q", "reparar"); h["q-reparar"] = z; h["fija"] = "gana" if z[1] > 0 else "pierde" if z[2] < 0 else "igual" if max(-z[1], z[2]) < mg else "no se sabe"
    basta = ": para rescatar basta con esa mezcla, que escribió a mano quien ya sabía qué le pasa a la red" if R["reparar"]["si"] else ""
    F.append("Contra una mezcla fija que agrega conexiones y borra neuronas siempre, sin mirar ni aprender nada: " + {"gana": f"le gana, {de(z)}.", "pierde": f"pierde, {de(z)}{basta}.", "igual": f"hace lo mismo ({ran(z)}){basta}{'; el AOS con estado llega a lo mismo aprendiendo solo' if basta and q['si'] else ''}.", "no se sabe": f"no se puede decir, {ran(z)}."}[h["fija"]])
    if "optuna" in T: o = I("q", "optuna"); h["q-optuna"] = o; F.append("Contra pasar a la mezcla de Optuna, que se afinó con 90 medias corridas y el AOS con estado con más: " + (f"le gana, {de(o)}." if o[1] > 0 else f"pierde, {de(o)}: a quien puede afinar le conviene eso." if o[2] < 0 else f"hace lo mismo ({ran(o)}), con más corridas previas." if max(-o[1], o[2]) < mg else f"no se puede decir, {ran(o)}."))
    U = T["q"].unstack("poblacion"); ns = U.shape[1]; res = U.sub(U.mean(axis=1), axis=0).sub(U.mean() - U.values.mean(), axis=1); vm, vs, ve = U.mean(axis=1).var(ddof=1) / 10, U.mean().var(ddof=1) / ns, (res.values ** 2).sum() / (9 * (ns - 1)) / (10 * ns)
    w, eq = TS.ppf(.5 + niv / 2, min(9, ns - 1)), max(vm, vs, vm + vs - ve) ** .5      # el nivel de un brazo depende de las 10 mezclas y de las semillas de partida, que son las mismas para todas: el error cuenta las dos cosas
    def nuevo(b, ref): x = m[b] - ref[0]; e = w * (eq ** 2 + ref[1] ** 2) ** .5; return x, x - e, x + e
    n = nuevo("q", SANO[r]); h["nuevo"] = "vale más" if n[1] > 0 else "vale menos" if n[2] < 0 else "no se sabe"; F.append(f"Empezar de nuevo con la mejor mezcla conocida cuesta las mismas generaciones y da {S:.1f} {u}: rescatar con el AOS con estado " + {"vale más": f"vale más, {de(n)}.", "vale menos": f"vale menos, {de(n)}.", "no se sabe": f"da {ran(n)} respecto de eso, y no se puede decir cuál conviene."}[h["nuevo"]])
    for b in [b for b in ("ap", "parejo", "gemelo", "reparar") if b in T]: x = T["q"] - T[b]; h[f"cuenta {b}"] = (int((x.groupby("mezcla").mean() > 0).sum()), int((x.groupby("poblacion").mean() > 0).sum()), ns)
    F.insert(0, "Cuenta simple, en cuántas de las 10 mezclas y en cuántas de las " + str(ns) + " semillas de partida queda arriba el AOS con estado: " + "; ".join(f"contra {t} {h['cuenta ' + b][0]} y {h['cuenta ' + b][1]}" for b, t in (("ap", "el AOS sin estado"), ("parejo", "repartir parejo"), ("gemelo", "su gemelo"), ("reparar", "la mezcla que repara")) if b in T) + ".")
    if NUEVO[r][0] < S: y = nuevo("q", NUEVO[r]); F.append(f"Para quien no tiene una mezcla afinada, empezar de nuevo repartiendo parejo da {NUEVO[r][0]:.1f} {u}: diferencia {de(y)}.")
    par = lambda b: (lambda x: (x.mean(), x.std(ddof=1) / len(x) ** .5, len(x)))((T["q"] - T[b]).groupby("mezcla").mean())
    h["dif"] = {b: par(b) for b in ("ap", "parejo", "reparar")}; h["dif"]["gemelo"] = (0., 0., 10) if h["mirar"] == "tabla igual" else par("gemelo")      # para la lectura de los robots juntos; con un solo operador, mirar la red vale cero por construcción
    h["logrado"] = bool(q["si"] and d[1] > 0 and h["parejo"] == "gana"); h["negativo"] = bool(d[2] < 0 or e[2] < 0); return h, F
def cierre(H, versiones=1):
    """Frase de los tres robots; sólo con los tres completos."""
    c = [r for r in ROB if H[r]["puerta"]]; L = [r for r in c if H[r]["logrado"]]; K = [r for r in L if H[r]["mirar"] == "sí" and H[r]["fija"] == "gana"]; J = [r for r in L if H[r]["mirar"] == "sí" and r not in K]; W = [r for r in K + J if H[r]["reparto"] != "gana"]; y = lambda x: ", ".join(NOM[r] for r in x[:-1]) + (" y " if len(x) > 1 else "") + NOM[x[-1]] if x else "ninguno"
    if not c: return "En ninguno de los tres robots había algo que rescatar."
    o = f"Había algo que rescatar en {len(c)} de 3 robots ({y(c)}). "; N = [r for r in L if not H[r]["rescata"]["ap"]]
    if L: o += f"El AOS con estado rescata, y más que el AOS sin estado y que repartir parejo, en {len(L)} ({y(L)})" + (f"; en {'ninguno de ellos' if not N else y(N)} el AOS sin estado no rescata" if N else "; ahí el AOS sin estado también rescata, pero menos") + "." + (f" Hace falta mirar la red (le gana a su gemelo y a la mezcla fija que repara) en {y(K)}." if K else "") + (f" En {y(J)} mirar la red le sirve (le gana a su gemelo), pero no se demuestra que haga falta: no le gana a la mezcla fija que repara, escrita a mano." if J else "") + (f" En {y(W)} queda sin separar si es por mirarla durante la corrida o por el reparto que así aprendió." if W else "") + ("" if K or J else " En ninguno se demuestra que mirar la red le sirva.")
    else: o += "En ninguno el AOS con estado rescata más que el AOS sin estado y que repartir parejo. No se afirma que un AOS con estado rescate una corrida dañada."
    peor = [r for r in c if H[r]["parejo"] == "pierde" or H[r]["q-ap"][2] < 0]
    if peor: o += f" Pierde contra repartir parejo o contra el AOS sin estado en {y(peor)}."
    return o + (f" Es la versión número {versiones} que se prueba sobre estas poblaciones; los intervalos ya lo descuentan (nivel {100 * (1 - .025 / versiones):.1f} %) y la tabla de todas las versiones va al lado." if versiones > 1 else "")
def junta(H, versiones=1):
    """Los robots juntos (regla 7, escrita antes de leer ninguna corrida): la diferencia media de cada robot y su error, como parte de lo que da empezar de nuevo, promediadas entre los robots que pasaron la puerta; intervalo t con los grados de libertad de Welch."""
    from scipy.stats import t as TS
    c = [r for r in ROB if H[r]["puerta"]]; k = len(c); J = {}
    if k < 2: return J, ["Había algo que rescatar en menos de dos robots: no hay lectura conjunta."]
    for b in ("ap", "parejo", "gemelo", "reparar"):
        d = [[x / SANO[r][0] * 100 for x in H[r]["dif"][b][:2]] + [H[r]["dif"][b][2] - 1] for r in c]; v = sum(e * e for _, e, _ in d); m = sum(x for x, _, _ in d) / k; s = v ** .5 / k * TS.ppf(1 - .0125 / versiones, v * v / sum(e ** 4 / g for _, e, g in d)) if v else 0.; J[b] = (m, m - s, m + s)
    t = lambda b: f"{J[b][0]:+.0f} [{J[b][1]:+.0f}, {J[b][2]:+.0f}]"; igual = lambda b: max(-J[b][1], J[b][2]) < 100 * MARGEN; J["logrado"] = J["ap"][1] > 0 and J["parejo"][1] > 0; J["mirar"] = "no mira" if J["gemelo"] == (0., 0., 0.) else "sí" if J["gemelo"][1] > 0 else "perjudica" if J["gemelo"][2] < 0 else "no" if igual("gemelo") else "no se sabe"
    F = [f"Juntando {'los tres robots' if k == 3 else NOM[c[0]] + ' y ' + NOM[c[1]]} (100 = una media corrida sana desde cero), el AOS con estado menos cada rival: el AOS sin estado {t('ap')}, repartir parejo {t('parejo')}, su gemelo {t('gemelo')}, la mezcla fija que repara {t('reparar')}."]
    F.append("Juntando los robots, el AOS con estado rescata más que el AOS sin estado y que repartir parejo." if J["logrado"] else "Juntando los robots no se demuestra que el AOS con estado rescate más que el AOS sin estado y que repartir parejo a la vez.")
    F.append({"no mira": "La tabla pidió un solo operador en cada robot: ahí no hay nada que decir de mirar la red.", "sí": "Juntando los robots, mirar la red le sirve: le gana a su gemelo.", "perjudica": "Juntando los robots, mirar la red lo perjudica: su gemelo rinde más.", "no": "Juntando los robots, mirar la red no le sirve: su gemelo hace lo mismo.", "no se sabe": "Ni juntando los robots se puede decir si mirar la red le sirve."}[J["mirar"]]); return J, F + ["Esto no dice en cuál robot: eso lo dice la lectura de cada uno."]
def tablas(r, D):
    o = []; P = D.groupby(["brazo", "mezcla"])[["examen", "entera", "reeval", "curva_fin", "neuronas_fin", "conexiones_fin"]].mean(); u = UN[r]; o.append(f"   {'brazo':32s} examen ({u}) ± error | toda la corrida | reelegido | curva final | neuronas y conexiones finales (veces las iniciales)")
    for b in [x for x in B if x in set(D.brazo)]: q = P.loc[b]; o.append(f"   {B[b]:32s} {q.examen.mean():6.1f} ± {q.examen.std(ddof=1) / len(q) ** .5:.1f} | {q.entera.mean():5.1f} | {q.reeval.mean():5.1f} | {q.curva_fin.mean():5.1f} | {q.neuronas_fin.median():5.1f} y {q.conexiones_fin.median():5.2f}")
    k = D.conexiones_ini.le(.5).map({True: "pelada", False: ""}).where(lambda x: x != "", D.neuronas_ini.gt(3).map({True: "inflada", False: "otra"})); o.append("   Según cómo venía la red (sólo descripción): " + "; ".join(f"{c}s ({len(d[d.brazo == 'seguir'])}): " + ", ".join(f"{b} {d[d.brazo == b].examen.mean():.1f}" for b in B if b in set(d.brazo)) for c, d in D.assign(k=k).groupby("k"))); return o
def informe(D, version=1, decir=print):
    """Lee los robots completos; de los demás sólo cuenta cuántas faltan. Devuelve los hechos por robot."""
    H = {}; D = D[D.version.isin([0, version, 10 + version])]
    if version > 1: decir(f"VERSIÓN {version} del AOS con estado: intervalos de {100 * (1 - .025 / version):.2f} %, porque es la número {version} que se prueba en estas poblaciones.")
    for r in ROB:
        d = D[D.robot == r]; vs = sorted(set(d.vuelta)); falta = tot = 0; np_ = int(d[d.version > 10].examen.notna().sum())
        if 0 < np_ < 60 * len(vs): decir(f"== {NOM[r]}: su mezcla promedio puesta fija tiene {np_} de {60 * len(vs)} corridas; no se usa hasta que esté completa."); d = d[d.version < 10]
        for v in vs or [1]:
            E = {(m, s, b) for j in (0, version) for m, s, b, _ in G.esperadas(r, v, j)}; ok = {(x.mezcla, int(x.poblacion), x.brazo) for x in d[(d.vuelta == v) & d.examen.notna()].itertuples()}; falta += len(E - ok); tot += len(E)
        rep = int(d.duplicated(["vuelta", "mezcla", "poblacion", "brazo"]).sum()); W = {(v, m, int(s), b): int(z) for v in vs for j in (0, version, 10 + version) for m, s, b, z in G.esperadas(r, v, j)}; otra = sum(W.get((x.vuelta, x.mezcla, int(x.poblacion), x.brazo)) != int(x.semilla) for x in d.itertuples())
        if rep or otra: decir(f"== {NOM[r]}: NO SE LEE. " + " ".join([f"Hay {rep} filas repetidas."] * bool(rep) + [f"Hay {otra} corridas con una semilla distinta de la que les toca: ya no están emparejadas con las demás."] * bool(otra))); continue
        g = d[(d.brazo == "seguir") & (d.vuelta == 1) & d.examen.notna()].examen; nada = len(g) == 60 and g.mean() > PUERTA * SANO[r][0]      # sin nada que rescatar no hacen falta los demás brazos
        if falta and not nada: decir(f"== {NOM[r]}: INCOMPLETO, faltan {falta} de {tot} corridas. No se lee nada."); continue
        h, F = veredicto(r, d, version); H[r] = h; decir(f"== {NOM[r]} ({len(d)} corridas, {'dos vueltas juntas' if len(vs) == 2 else 'una vuelta'}; intervalos de {100 * (1 - .025 / version):.4g} %)"); [decir(x) for x in tablas(r, d)]; [decir("   " + x) for x in F]
        h["definitivo"] = not h["puerta"] or h["negativo"] or len(vs) == 2
        if not h["definitivo"]: decir("   PROVISORIO: es la primera vuelta sola. Falta la segunda (60 poblaciones nuevas de las mismas mezclas); nada de lo que sale a favor se escribe en la tesis hasta leer las dos juntas.")
        elif h["puerta"] and h["negativo"] and len(vs) == 1: decir("   DEFINITIVO: el AOS con estado queda entero por debajo " + " y ".join(["del AOS sin estado"] * int(h["q-ap"][2] < 0) + ["de repartir parejo"] * int(h["parejo"] == "pierde")) + "; en este robot no se corre la segunda vuelta.")
    if len(H) < 3: decir(f"\nLos tres robots: falta {', '.join(NOM[r] for r in ROB if r not in H)}; no se escribe ninguna frase general."); return H
    pro = [NOM[r] for r in ROB if not H[r]["definitivo"]]; decir("\nLos tres robots: " + cierre(H, version) + (f" (Provisorio: falta la segunda vuelta en {', '.join(pro)}.)" if pro else "")); J, F = junta(H, version); [decir("   " + x) for x in F]; H = dict(H, juntos=J); return H
# ---------------------------------------------------------------- datos inventados
MALA = dict(idp=5., hopper=8., walker=8.); ENTRE = dict(idp=.15, hopper=.05, walker=.05)      # cuánto cambia el promedio de un brazo de una mezcla a otra (fracción): en el péndulo se midió en la sección 35 (7.2 s en una ventaja de 20); en los otros dos no se distingue de cero (ruido.py)
def inventa(nivel, rng, casillas="0:2:900 3:3:200 6:10:900 8:10:1000", quita=0, vueltas=1, azar=1., quita_promedio=0):
    """60 poblaciones por brazo y vuelta (el ensayo usa 0.4 del azar real, para que la verdad de cada situación se note y se compruebe la frase; la cuenta de aciertos usa todo), con el promedio que se pida y el azar de las ramas reales (potencia.py): lo que las ramas de una población tienen en común, más un azar propio de cada rama cuyas diferencias tienen el desvío medido. nivel[r][brazo] = promedio verdadero, o (infladas, peladas), o [primera vuelta, segunda]."""
    import pandas as pd, numpy as np, potencia as W
    F = []
    for r in ROB:
        C = W.composicion(r); br = [b for b in G.brazos(r, 0) + G.brazos(r, 1) + G.brazos(r, 11) if b in nivel[r]]; var = {b: rng.normal(0, ENTRE[r] * azar, 10) for b in br}
        for v in range(1, vueltas + 1):
            for k, m in enumerate(G.peores(r)):
                for j, s in enumerate(G.SEM[v]):
                    c = "pelada" if C[k, j] else "inflada"; Z = W.R[r, c, "post"]; n, w = Z.shape; comun = Z[rng.integers(n)].mean()
                    for b in br:
                        i, p, o = rng.integers(n), *rng.choice(w, 2, replace=False); x = nivel[r][b]; x = x[v - 1] if isinstance(x, list) else x[C[k, j]] if isinstance(x, tuple) else x; x = max(.3, x * (1 + var[b][k]) + azar * (comun + (Z[i, p] - Z[i, o]) / 2 ** .5))
                        F.append([r, dict(q=1, gemelo=1, promedio=11).get(b, 0), v, m, s, b, G.semilla(k, s, v), x, x * 1.03, x * 1.04, 1., x * .6, 6. if c == "inflada" else 1.05, .2 if c == "pelada" else 2., 2., 1., (casillas[r] if isinstance(casillas, dict) else casillas) if b == "q" else ""])
    D = pd.DataFrame(F, columns=CAMPOS)
    if quita_promedio: D = D.drop(D[(D.robot == "hopper") & (D.brazo == "promedio")].index[:quita_promedio])
    return D.drop(D[D.robot == "walker"].sample(quita, random_state=1).index) if quita else D
def niveles(q, ap, parejo, gemelo, optuna=None, seguir=None, reparar=None, promedio=None):
    f = lambda x, r: x[r] if isinstance(x, dict) else x[ROB.index(r)]; return {r: dict(seguir=f(seguir or MALA, r), parejo=f(parejo, r), optuna=f(optuna or (30, 12, 0), r), ap=f(ap, r), q=f(q, r), gemelo=f(gemelo, r), reparar=f(reparar or gemelo, r), **(dict(promedio=f(promedio, r)) if promedio else {})) for r in ROB}
SIT = {"1. gana en los tres": (dict(nivel=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5))), lambda H: all(H[r]["logrado"] and H[r]["mirar"] == "sí" for r in ROB)),
       "2. gana sólo en el péndulo": (dict(nivel=niveles((34, 11.5, 10.5), (12, 11.5, 10.5), (13, 11.5, 10.5), (20, 11.5, 10.5))), lambda H: H["idp"]["logrado"] and not H["hopper"]["logrado"] and not H["walker"]["logrado"]),
       "3. empata con repartir parejo": (dict(nivel=niveles((22, 11.5, 11), (11, 8.5, 8.5), (22, 11.5, 11), (22, 11.5, 11))), lambda H: not any(H[r]["logrado"] for r in ROB) and all(H[r]["parejo"] in ("igual", "no se sabe") for r in ROB)),
       "4. pierde": (dict(nivel=niveles((8, 8.2, 8.2), (28, 12.5, 12.5), (24, 12, 12), (15, 9, 9))), lambda H: all(H[r]["principal"] == "sólo el AOS sin estado" and H[r]["parejo"] == "pierde" for r in ROB)),
       "5. faltan 7 corridas de Walker2d": (dict(nivel=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5)), quita=7), lambda H: set(H) == {"idp", "hopper"}),
       "6. en Walker2d no hay nada que rescatar": (dict(nivel=niveles((34, 14, 14), (12, 9, 11), (13, 10, 12), (20, 10.5, 12), seguir=(5, 8, 10.3))), lambda H: not H["walker"]["puerta"] and "rescata" not in H["walker"] and H["idp"]["logrado"]),
       "7. gana, pero no por mirar la red": (dict(nivel=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (34, 14, 14))), lambda H: all(H[r]["logrado"] and H[r]["mirar"] != "sí" for r in ROB)),
       "8. gana, pero la tabla pide lo mismo en todas las casillas": (dict(nivel=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5)), casillas="0:2:900 3:2:200 6:2:900 8:2:1000"), lambda H: all(H[r]["mirar"] == "tabla igual" for r in ROB)),
       "9. nadie rescata": (dict(nivel=niveles((9, 8.8, 8.6), (7, 8.5, 8.4), (8, 8.6, 8.5), (8, 8.6, 8.5))), lambda H: all(H[r]["principal"] == "ninguno" for r in ROB)),
       "10. gana en los tres, están las dos vueltas y también le gana a su mezcla promedio puesta fija": (dict(nivel=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5), promedio=(27, 12, 12)), vueltas=2), lambda H: all(H[r]["logrado"] and H[r]["definitivo"] and H[r]["mirar"] == "sí" and H[r]["reparto"] == "gana" for r in ROB)),
       "11. gana, pero una mezcla fija que repara hace lo mismo": (dict(nivel=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5), reparar=(34, 14, 14))), lambda H: all(H[r]["logrado"] and H[r]["mirar"] == "sí" and H[r]["fija"] != "gana" for r in ROB)),
       "12. la tabla pide lo mismo y por eso no se corrió el gemelo": (dict(nivel={r: {b: v for b, v in n.items() if b != "gemelo"} for r, n in niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5)).items()}, casillas="0:2:900 3:2:200 6:2:900 8:2:1000", sin_gemelo=True), lambda H: all(H[r]["logrado"] and H[r]["mirar"] == "tabla igual" for r in ROB)),
       "13. segunda versión, que gana donde la primera perdió": (dict(nivel=niveles((8, 8.2, 8.2), (12, 9, 9.), (13, 10, 10), (15, 9, 9)), otra=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5))), lambda H: all(H[r]["logrado"] and H[r]["definitivo"] is False for r in ROB)),
       "16. le gana a su gemelo, pero su mezcla promedio puesta fija hace lo mismo": (dict(nivel=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5), promedio=(34, 14, 14)), vueltas=2), lambda H: all(H[r]["logrado"] and H[r]["mirar"] == "reparto" for r in ROB)),
       "17. le gana a su gemelo y de la mezcla promedio faltan 5 corridas en Hopper": (dict(nivel=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5), promedio=(27, 12, 12)), quita_promedio=5), lambda H: H["hopper"]["reparto"] == "falta" and H["idp"]["reparto"] == "gana" and H["walker"]["reparto"] == "gana"),
       "15. mirar la red ayuda poco en cada robot: por separado no se ve en todos, juntándolos sí (azar completo)": (dict(nivel=niveles((33, 13.2, 13.2), (9, 9.5, 9.5), (10, 9.5, 9.5), (28, 11.7, 11.7), reparar=(32, 12.6, 12.4)), vueltas=2, azar=1.), lambda H: H["juntos"]["mirar"] == "sí" and H["juntos"]["logrado"] and not all(H[r]["mirar"] == "sí" for r in ROB)),
       "18. todos los brazos rinden lo mismo (azar completo)": (dict(nivel=niveles((12, 9.5, 9.5), (12, 9.5, 9.5), (12, 9.5, 9.5), (12, 9.5, 9.5), reparar=(12, 9.5, 9.5)), vueltas=2, azar=1.), lambda H: not H["juntos"]["logrado"] and H["juntos"]["mirar"] in ("no", "no se sabe") and not any(H[r]["logrado"] for r in ROB)),
       "19. la tabla pide lo mismo en Hopper: ahí mirar la red cuenta como cero": (dict(nivel=niveles((34, 14, 14), (12, 9, 9.), (13, 10, 10), (20, 10.5, 10.5)), casillas=dict(idp="0:2:900 8:10:1000", hopper="0:2:900 8:2:1000", walker="0:2:900 8:10:1000")), lambda H: H["hopper"]["mirar"] == "tabla igual" and H["hopper"]["dif"]["gemelo"][:2] == (0., 0.) and H["juntos"]["mirar"] == "sí"),
       "20. en Walker2d no hay nada que rescatar: se juntan los otros dos": (dict(nivel=niveles((34, 14, 14), (12, 9, 11), (13, 10, 12), (20, 10.5, 12), seguir=(5, 8, 10.3))), lambda H: abs(H["juntos"]["parejo"][0] - 50 * (H["idp"]["dif"]["parejo"][0] / 36.4 + H["hopper"]["dif"]["parejo"][0] / 12.6)) < 1e-9 and H["juntos"]["logrado"]),
       "14. rescatan los dos AOS": (dict(nivel=niveles((33, 12.5, 12.5), (32, 12.4, 12.4), (12, 9, 9), (20, 10, 10))), lambda H: all(H[r]["principal"] == "los dos" for r in ROB))}
def ensayo():
    import numpy as np, pandas as pd
    mal = 0
    for k, (o, f) in SIT.items():
        o = dict(o); otra, sin, azar, version = o.pop("otra", None), o.pop("sin_gemelo", False), o.pop("azar", .4), 1; D = inventa(rng=np.random.default_rng(3), azar=azar, **o); viejo = G.lista
        if otra: x = inventa(otra, np.random.default_rng(4), azar=.4); D = pd.concat([D, x[x.brazo.isin(["q", "gemelo"])].assign(version=2)]); version = 2
        if sin: G.lista = lambda r, vuelta=1, version=0: [b for b in G.brazos(r, version) if b != "gemelo"]
        print("\n" + "=" * 20, k); H = informe(D, version); G.lista = viejo; ok = f(H); mal += not ok; print("   ->", "COMO SE ESPERABA" if ok else "¡DISTINTO DE LO ESPERADO!")
    print(f"\n{len(SIT) - mal} de {len(SIT)} situaciones salen como se esperaba"); return mal
def acierta(N=300, vueltas=1, cual=0):
    """Cuántas veces de cada 100 sale cada resultado, según cuál sea la verdad."""
    import numpy as np
    V = {"nadie cambia nada (todos como la mezcla mala)": niveles(*[MALA] * 4, optuna=MALA), "todos rescatan igual (como empezar de nuevo)": niveles(*[(30, 12, 11.5)] * 4, optuna=(30, 12, 11.5)), "lo aprendido hoy en el simulador": niveles((26, 11.3, 11.8), (9, 9.5, 10), (11.8, 11.2, 11.7), (24, 11.2, 11.7), reparar=(35.8, 12.4, 11.2)),
         "la receta nueva del rescate según el simulador (carpeta tabular)": niveles((34.2, 11.9, 11.8), (9, 9.5, 10), (10.2, 10.5, 10.7), (27.5, 10.2, 11.2), seguir=(3.5, 7.8, 8.4), reparar=(35.8, 12.4, 11.2)),
         "a medio camino del techo": niveles((31, 12.4, 13), (9, 9.5, 10), (11.8, 11.2, 11.7), (25, 11.3, 12), reparar=(35.8, 12.4, 11.2)), "techo del simulador (la mejor tabla contra el mejor operador único)": niveles((37.9, 13.5, 14.2), (9, 9.5, 10), (11.8, 11.2, 11.7), (27.8, 11.4, 12.3), reparar=(35.8, 12.4, 11.2)),
         "la receta nueva del rescate, con su mezcla promedio puesta fija": niveles((34.2, 11.9, 11.8), (9, 9.5, 10), (10.2, 10.5, 10.7), (27.5, 10.2, 11.2), seguir=(3.5, 7.8, 8.4), reparar=(35.8, 12.4, 11.2), promedio=(31.9, 11.3, 11.1)), "lo mismo, si mirar la red no agregara nada sobre su reparto": niveles((34.2, 11.9, 11.8), (9, 9.5, 10), (10.2, 10.5, 10.7), (27.5, 10.2, 11.2), seguir=(3.5, 7.8, 8.4), reparar=(35.8, 12.4, 11.2), promedio=(34.2, 11.9, 11.8))}
    # la tabla y su gemelo se entrenan una sola vez: desvío entre entrenamientos, sacado del «peor 10 %» de tabular/informe.md (tabla 1): (media − peor 10 %) / 1.28
    LUCK = "la receta nueva del rescate, contando la suerte de entrenar una sola vez"; V[LUCK] = V["la receta nueva del rescate según el simulador (carpeta tabular)"]; DOS = "lo mismo, con otra tabla y otro gemelo, entrenados aparte, en la segunda vuelta"; V[DOS] = V[LUCK]; suerte = dict(q=dict(idp=3.0, hopper=1.0, walker=.7), gemelo=dict(idp=4.4, hopper=.55, walker=.8))
    for k, n in list(V.items())[cual - 1 if cual else 0:cual or None]:
        A = dict(logrado=0, mirar=0, abajo=0, reparar=0); C = {r: dict(logrado=0, sólo=0, mal=0, fija=0, ambas=0, dos=0, mirar=0, gana=0, igual=0, puerta=0, rep=0, solorep=0) for r in ROB}
        for i in range(N):
            g = np.random.default_rng(5000 + i); nn = {r: {b: ([x + suerte[b][r] * z for z in g.normal(0, 1, 2)] if k == DOS else x + suerte[b][r] * g.normal()) if b in suerte else x for b, x in n[r].items()} for r in ROB} if k in (LUCK, DOS) else n
            D = inventa(nn, np.random.default_rng(1000 + i), vueltas=vueltas); H = {r: veredicto(r, D[D.robot == r])[0] for r in ROB}; J = junta(H)[0]
            if J: A["logrado"] += J["logrado"]; A["mirar"] += J["mirar"] == "sí"; A["abajo"] += J["mirar"] == "perjudica"; A["reparar"] += J["reparar"][1] > 0
            for r in ROB: h = H[r]; c = C[r]; c["puerta"] += h["puerta"]; c["logrado"] += h.get("logrado", False); c["sólo"] += h.get("principal") == "sólo el AOS con estado"; c["mal"] += h.get("negativo", False); c["dos"] += h.get("principal") == "los dos"; c["mirar"] += h.get("mirar") in ("sí", "reparto"); c["fija"] += h.get("fija") == "gana"; c["ambas"] += h.get("mirar") == "sí" and h.get("fija") == "gana" and h.get("logrado", False); c["gana"] += h.get("parejo") == "gana"; c["igual"] += h.get("parejo") == "igual"; c["rep"] += h.get("reparto") == "gana"; c["solorep"] += h.get("mirar") == "reparto"
        print(f"{k}\n" + "\n".join(f"   {NOM[r]:9s} con estado {n[r]['q']}, sin estado {n[r]['ap']}, parejo {n[r]['parejo']}, gemelo {n[r]['gemelo']}, la que repara {n[r]['reparar']} {UN[r]}: hay algo que rescatar {100 * C[r]['puerta'] / N:.0f} | rescata más que el sin estado y que parejo {100 * C[r]['logrado'] / N:.0f} | rescata y el sin estado no {100 * C[r]['sólo'] / N:.0f} | le gana al gemelo {100 * C[r]['mirar'] / N:.0f} |" + (f" además le gana a su mezcla promedio puesta fija ({n[r]['promedio']}) {100 * C[r]['rep'] / N:.0f}, y ésta hace lo mismo o más {100 * C[r]['solorep'] / N:.0f} |" if 'promedio' in n[r] else '') + f" le gana a la mezcla que repara {100 * C[r]['fija'] / N:.0f} | todo eso a la vez («hace falta mirar la red») {100 * C[r]['ambas'] / N:.0f} | parejo hace lo mismo {100 * C[r]['igual'] / N:.0f} | queda entero por debajo {100 * C[r]['mal'] / N:.0f}" for r in ROB) + f"\n   LOS ROBOTS JUNTOS: rescata más que el sin estado y que parejo {100 * A['logrado'] / N:.0f} | mirar la red le sirve {100 * A['mirar'] / N:.0f} (le perjudica {100 * A['abajo'] / N:.0f}) | le gana a la que repara {100 * A['reparar'] / N:.0f}", flush=True)
if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""; v = int(sys.argv[sys.argv.index("--version") + 1]) if "--version" in sys.argv else 1
    if "--algoritmo" in sys.argv: B["q"] = f"AOS con estado ({sys.argv[sys.argv.index('--algoritmo') + 1]})"
    if a == "exportar": exporta()
    elif a == "puerta": puerta()
    elif a == "leer": import pandas as pd; f = next((x for x in sys.argv[2:] if x.endswith(".csv")), f"{G.NS}/results/rescate59.csv"); informe(pd.read_csv(f, dtype=dict(casillas=str)), v)
    elif a == "ensayo": sys.exit(ensayo())
    elif a == "acierta": acierta(*[int(x) for x in sys.argv[2:5]])
    else: print(open(__file__).read().split("import csv")[0])
