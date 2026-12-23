#!/usr/bin/env python3
"""Qué mostró cada campaña: la frase «Qué mostró» de la Biblioteca de evoviz («Todas las corridas»). La escribe en evoviz/numeros/corridas.json.

  python3 evoviz/tools/evoviz_resultados.py          # rehace las frases con las corridas que ya están en el computador (evoviz_datos.py ya lo llama al terminar)
  python3 evoviz/tools/evoviz_resultados.py --ver    # sólo las imprime, sin escribir nada

Los números de cada frase se calculan aquí con las corridas. Las palabras («empata», «rinde menos») están escritas a mano y cada una lleva su comprobación: si con datos nuevos
deja de ser cierta, el programa imprime «REVISAR» y la frase hay que corregirla. Para una campaña nueva: agregarla en su sección, con el mismo nombre que tiene en evoviz_corridas.py."""
import argparse, collections, csv, json, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from evoviz_datos import DATOS, NUMEROS, REPO, leer_todas  # noqa: E402
from evoviz_historia import razon  # noqa: E402

NOMBRE = dict(idp="el doble péndulo", hopper="Hopper", walker="Walker2d", ant="Ant"); TRES = ("idp", "hopper", "walker"); CUATRO = TRES + ("ant",)
MAL = []          # afirmaciones que dejaron de ser ciertas


class Corridas:
    def __init__(s, F):
        s.G = collections.defaultdict(list)
        for f in F:
            s.G[f["carpeta"]].append(f)

    def filas(s, carpeta, brazo=None, env=None, sub=None):
        return [f for f in s.G.get(carpeta, []) if (brazo is None or f["brazo"] == brazo) and (env is None or f["env"] == env) and (sub is None or f["sub"] == sub)]

    def __call__(s, carpeta, brazo, env=None, sub=None, sem=None):
        """{(cluster, semilla): resultado en unidades}: el examen, o el mejor puntaje del entrenamiento si esas corridas no tienen examen."""
        L = [f for f in s.filas(carpeta, brazo, env, sub) if sem is None or int(f["semilla"]) in sem]; exa = any(f["valor"] is not None for f in L); v = "valor" if exa else "entreno"
        return {(f["cluster"], f["semilla"]): f[v] / f["div"] for f in L if f[v] is not None}

    def curva(s, carpeta, brazo, gen):
        """Como la anterior, pero con la mejor red de la generación `gen` en los episodios de prueba (test.csv)."""
        d = {}
        for f in s.filas(carpeta, brazo):
            p = os.path.join(DATOS, f["ruta"], "test.csv")
            if os.path.exists(p):
                c = {int(r["gen"]): float(r["probe_gen_best"]) for r in csv.DictReader(open(p)) if r.get("probe_gen_best")}
                if gen in c:
                    d[(f["cluster"], f["semilla"])] = c[gen] / f["div"]
        return d


def me(d):
    return float(np.mean(list(d.values()))) if d else float("nan")


def x(q, ic=True):
    return f"×{q['r']:.2f}" + (f" [{q['lo']:.2f}, {q['hi']:.2f}]" if ic else "")


def ver(cond, que):
    if not cond:
        MAL.append(que)


def lista(v):
    v = list(v); return v[0] if len(v) == 1 else ", ".join(v[:-1]) + " y " + v[-1]


def media_robots(C, pre, brazo, ref):
    """Razón contra la referencia, promedio de los tres robots; el intervalo remuestrea las semillas de cada robot."""
    rng = np.random.default_rng(0); r, bs = [], []
    for rb in TRES:
        A, U = C(pre + rb, brazo), C(pre + rb, ref); k = sorted(set(A) & set(U))
        if len(k) < 5:
            return None
        a, u = np.array([A[i] for i in k]), np.array([U[i] for i in k]); i = rng.integers(0, len(k), (4000, len(k))); r.append(a.mean() / u.mean()); bs.append(a[i].mean(1) / u[i].mean(1))
    b = np.mean(bs, axis=0); return dict(r=float(np.mean(r)), lo=float(np.percentile(b, 2.5)), hi=float(np.percentile(b, 97.5)), por=r)


def brazos(C, pre):
    return sorted({f["brazo"] for r in TRES for f in C.filas(pre + r)})


# ------------------------------------------------------------------------------------------------ fase 0

def fase0(C, T, R):
    S = {}; gan = dict(idp=28, hopper=40, walker=57, ant=14); otras = dict(idp=(40, 57), hopper=(20, 28), walker=(28, 40), ant=(10, 20)); el = lambda r, g: C(f"P0v2_{r}_current_trace50_g{g}", "static")  # noqa: E731
    for r in CUATRO:
        for g in otras[r]:
            q = razon(el(r, g), el(r, gan[r])); ver(q["veredicto"] == "empate" and q["r"] <= 1, f"Controlador elegido: {r}, ganancia {g}")
    S["Controlador elegido"] = "En cada robot las tres ganancias rinden parecido, sin una diferencia clara. Se usa la de mayor examen: " + lista(f"{gan[r]} en {NOMBRE[r]} ({me(el(r, gan[r])):.1f} {'s' if r == 'idp' else 'm'})" for r in CUATRO) + "."
    S["Grilla de controladores"] = R["controlador"][0]
    a, b, c = (me(C.curva("F1_piloto_idp", "static", g)) for g in (150, 300, 600)); d, e, f = (me(C.curva("F1_piloto_hopper", "static", g)) for g in (150, 300, 600)); sube = []
    for r in CUATRO:
        fin = C.curva("F0_casos_" + r, "caso1", 1000); med = C.curva("F0_casos_" + r, "caso1", 300); k = set(fin) & set(med); sube.append(100 * (me({i: fin[i] for i in k}) / me({i: med[i] for i in k}) - 1))
    ver(abs(c / b - 1) < 0.1 and abs(f / e - 1) < 0.1 and b / a > 1.05 and e / d > 1.05 and min(sube) > 5, "Cuántas generaciones")
    S["Cuántas generaciones"] = f"Con la mezcla por defecto de NEAT la curva casi no sube después de la generación 300: {b:.0f} s ahí y {c:.0f} s en la 600; en Hopper, {e:.1f} y {f:.1f} m. Pero con la uniforme sigue subiendo entre {min(sube):.0f} y {max(sube):.0f} % de la 300 a la 1000. Por eso toda la tesis usa 1000."
    p = max(me(C("_piloto_v0", "static", sub=s)) for s in {f["sub"] for f in C.filas("_piloto_v0", env="mjwalker_h0")}); ch, cw = me(C("CAL_hopper", "static")), me(C("CAL_walker", "static")); ver(p < 6 and cw < 3, "Piloto de la grilla: Walker2d")
    S["Calibración de los sensores"] = f"No compara métodos: con estas redes se midió cuánto varía cada sensor, para que todos entren con una fuerza parecida. Como avanzaban poco ({ch:.1f} m en Hopper y {cw:.1f} m en Walker2d), la medida se repitió después con redes mejores."
    S["Piloto de la grilla"] = f"Walker2d no pasó de {p:.1f} m. Los sensores se habían calibrado con redes que casi no avanzaban: se recalibraron los cuatro robots con las mejores de este piloto y se corrió la grilla final."
    # mezclas afinadas
    S["Optuna con recursos amplios"], S["Optuna con recursos limitados"] = R["optuna"][:2]
    v = {}
    for r in CUATRO:
        L = {int(q["trial"]): float(q["value"]) for q in csv.DictReader(open(os.path.join(REPO, "neat-snn", "results", f"optuna_{r}.csv")))}; v[r] = (max(L, key=L.get), max(L.values()) / L[1])
    ver(v["idp"][0] == 0 and v["ant"][0] == 0 and v["hopper"][0] > 1 and v["walker"][0] > 1, "Primer Optuna: quién ganó"); q = {r: razon(C.curva("F0_casos_" + r, "caso2", 300), C.curva("F0_casos_" + r, "caso1", 300)) for r in ("hopper", "walker")}
    ver(all(z["veredicto"] == "empate" for z in q.values()), "Primer Optuna: la repetición")
    S["Primer Optuna (se rehízo)"] = f"En el doble péndulo y Ant ganó la mezcla por defecto de NEAT. En Hopper y Walker2d la mejor prometía ×{v['hopper'][1]:.2f} y ×{v['walker'][1]:.2f} sobre la uniforme; con 40 semillas nuevas quedó en {x(q['hopper'], False)} y {x(q['walker'], False)}. Elegir la mejor de cien con pocas semillas engaña."
    # ¿importa la mezcla?
    s = lambda r, c, z: C(f"S0_sens_{r}", f"{c}__{z}")  # noqa: E731
    if not s("idp", "base", "uniforme"):
        s = lambda r, c, z: next((w for w in (C(k, f"{c}__{z}") for k in C.G if k.startswith("S0_sens") and r in k) if w), {})  # noqa: E731
    base = {z: me(s("idp", "base", z)) for z in ("uniforme", "defecto", "pesos", "estructura")}; conf = ("base", "fino", "sincruce", "fino_sincruce", "pob50", "cruce05")
    for c in conf:
        L = {z: s("hopper", c, z) for z in ("uniforme", "defecto", "pesos", "estructura")}; L = {z: w for z, w in L.items() if w}; m = max(L, key=lambda z: me(L[z])); ver(m == "uniforme" or razon(L[m], L["uniforme"])["veredicto"] == "empate", f"Configuraciones de NEAT: Hopper, {c}")
    q = razon(s("idp", "sincruce", "defecto"), s("idp", "sincruce", "uniforme")); ver(q["veredicto"] == "más", "Configuraciones de NEAT: sin cruce")
    S["Configuraciones de NEAT"] = f"En el doble péndulo la mezcla pesa mucho sólo si se quita el cruce: la uniforme cae a {me(s('idp', 'sincruce', 'uniforme')):.1f} s y la por defecto queda en {me(s('idp', 'sincruce', 'defecto')):.1f}. Con el cruce normal las cuatro van de {min(base.values()):.1f} a {max(base.values()):.1f} s. En Hopper la mejor nunca se separa de la uniforme."
    sem = set(range(701, 711)); U = C("F1P20_idp", "ref_uniforme", sem=sem); D = C("F1P20_idp", "ref_defecto", sem=sem); q = razon(C("H20_nodos_idp", "sin_addnodo"), U); n3 = C("H20_nodos_idp", "sin_nodos"); ver(q["veredicto"] == "más", "Quitar operadores")
    S["Quitar operadores en el péndulo"] = f"El que más daña es «agregar neurona»: sin él la uniforme pasa de {me(U):.1f} a {me(C('H20_nodos_idp', 'sin_addnodo')):.1f} s de 50 ({x(q)}). Sin los tres operadores de neuronas llega a {me(n3):.1f} s."
    a, b = razon(C("H20_tope_idp", "uniforme"), U), razon(C("H20_tope_idp", "defecto"), D); ver(a["veredicto"] == b["veredicto"] == "empate", "Tope al tamaño de la red")
    S["Tope al tamaño de la red"] = f"El tope no arregla a la uniforme: {me(C('H20_tope_idp', 'uniforme')):.1f} s contra {me(U):.1f} sin tope. A la por defecto la deja en {me(C('H20_tope_idp', 'defecto')):.1f} s contra {me(D):.1f}. Ninguna diferencia es clara: que la red se infle es un síntoma, no la causa."
    P, V = C("H20_ventana_hopper", "pesos"), C("H20_ventana_hopper", "uniforme"); u8, p8 = C("F1P20_hopper", "ref_uniforme", sem=sem), C("F1P20_hopper", "ref_pesos", sem=sem); pe = max(me(C("H20_ventana8_idp", z)) for z in ("pesos", "uniforme")); ver(razon(P, V)["veredicto"] == "empate" and pe < 2, "Ventana del controlador")
    S["Ventana del controlador"] = f"En Hopper a 50 ms la cargada a pesos da {me(P):.1f} m y la uniforme {me(V):.1f}, sin diferencia clara (a 8 ms, {me(p8):.1f} y {me(u8):.1f}). Con 8 ms el doble péndulo no aprende (no llega a {np.ceil(pe):.0f} s de 50), así que ahí no se puede comparar."
    L = {r: {z: C("H20_bono_" + r, z) for z in ("uniforme", "defecto", "pesos", "estructura")} for r in ("hopper", "walker")}; q = {r: razon(L[r]["defecto"], L[r]["uniforme"]) for r in L}; ver(all(max(L[r], key=lambda z: me(L[r][z])) == "uniforme" and q[r]["veredicto"] == "menos" for r in L), "Premio por mantenerse de pie")
    S["Premio por mantenerse de pie"] = f"Con ese premio la uniforme sigue siendo la más alta de las cuatro en los dos robots. La por defecto de NEAT rinde claramente menos: {x(q['hopper'], False)} en Hopper y {x(q['walker'], False)} en Walker2d."
    A, B = C("S0_genea_idp", "genea"), C("S0_genea_idp", "uniforme"); q = razon(A, B); ver(q["veredicto"] == "empate", "Mezcla según la genealogía")
    S["Mezcla según la genealogía"] = f"Empatan: {me(A):.1f} s la de la genealogía y {me(B):.1f} s la uniforme, de 50 ({x(q)}). La primera casi no perturba pesos y llega igual de lejos."
    pp = {r: me(C(f"P0P_{r}_p_current_trace50_g{gan[r]}", "static")) for r in CUATRO}; pc = {r: me(el(r, gan[r])) for r in CUATRO}; ver(pp["idp"] < 2 and pp["walker"] > 0.9 * pc["walker"] and pp["ant"] > 0.9 * pc["ant"], "Robots sin velocidades: niveles")
    for r in TRES:
        L = {z: C(f"S0P_sens_{r}_p", "base__" + z) for z in ("uniforme", "defecto", "pesos", "estructura")}; m = max(L, key=lambda z: me(L[z])); ver(m == "uniforme" or razon(L[m], L["uniforme"])["veredicto"] == "empate" or r == "idp", f"Robots sin velocidades: mezclas en {r}")
    S["Robots sin velocidades"] = f"El doble péndulo no aprende ({pp['idp']:.1f} s de 50; con velocidades, {pc['idp']:.1f}). Los demás sí caminan: Hopper {pp['hopper']:.1f} m (con ellas {pc['hopper']:.1f}), Walker2d {pp['walker']:.1f} ({pc['walker']:.1f}) y Ant {pp['ant']:.1f} ({pc['ant']:.1f}). La mezcla no pesó más: en Hopper y Walker2d la mejor de cuatro empata con la uniforme."
    return S


# ------------------------------------------------------------------------------------------------ la tabla y la fase 1

def tabla(C, T, R):
    S = {}; cel = collections.defaultdict(dict)
    for c in T["celdas"]:
        if not c.get("igual") and c.get("nivel"):
            cel[(c["camino"], c["fase"], c["caso"])][(c["robot"], c["mezcla"])] = c["nivel"]

    def cuenta(cam, fase, casos, mezclas=None):
        L = {(ca, r, k): q for ca in casos for (r, k), q in cel[(cam, fase, ca)].items() if (k > 0) == (ca == 3) and not (fase == 0 and ca == 2)}; return L, [k for k, q in L.items() if q["veredicto"] == "menos"], min(L, key=lambda k: L[k]["r"])

    def cual(k):
        return NOMBRE[k[1]] + {1: " desde la uniforme", 2: " desde la afinada"}.get(k[0], f" desde la aleatoria {k[2]}")
    F0, f0m, f0p = cuenta(1, 0, (1,)); A0, a0m, a0p = cuenta(1, 1, (1, 2)); ver(not a0m and [k[1] for k in f0m] == ["idp"], "Recursos amplios: uniforme y afinada")
    S["Recursos amplios: uniforme y afinada"] = f"La uniforme fija da entre el {100 * F0[f0p]['r']:.0f} y el {100 * max(q['r'] for q in F0.values()):.0f} % de la afinada, y sólo en el doble péndulo la diferencia es clara. El AOS sin estado, desde cualquiera de las dos, da entre el {100 * A0[a0p]['r']:.0f} y el {100 * max(q['r'] for q in A0.values()):.0f} %: en ningún robot se separa de ella."
    F0, f0m, f0p = cuenta(1, 0, (3,)); A0, a0m, a0p = cuenta(1, 1, (3,))
    S["Recursos amplios: aleatorias"] = f"Fijas, {len(f0m)} de {len(F0)} quedan claramente bajo la afinada; la peor da el {100 * F0[f0p]['r']:.0f} % ({cual(f0p).replace('desde', 'con')}). Con el AOS sin estado quedan {len(a0m)} de {len(A0)}, y la peor da el {100 * A0[a0p]['r']:.0f} % ({cual(a0p)})."
    A0, a0m, a0p = cuenta(2, 1, (1, 2, 3)); por = {r: (min(q["r"] for k, q in A0.items() if k[1] == r), sum(k[1] == r for k in a0m), sum(k[1] == r for k in A0)) for r in TRES if any(k[1] == r for k in A0)}; ver(por["idp"][1] == 0 and por["walker"][1] >= 4, "Recursos limitados: AOS sin estado")
    S["Recursos limitados: AOS sin estado"] = f"En el doble péndulo llega al nivel de la afinada desde las {por['idp'][2]} partidas (la peor, {100 * por['idp'][0]:.0f} %). En Hopper queda claramente bajo ella en {por['hopper'][1]} de {por['hopper'][2]} (la peor, {100 * por['hopper'][0]:.0f} %) y en Walker2d en {por['walker'][1]} de {por['walker'][2]} (la peor, {100 * por['walker'][0]:.0f} %)."
    F0, f0m, f0p = cuenta(2, 0, (3,)); q = {}
    for r in TRES:
        A, B = ({(k,) + s: v for k in range(1, 6) for s, v in C("C3P20_" + r, f"alea{k}__{z}").items()} for z in ("aos", "fija")); q[r] = razon(A, B)
    ver(q["idp"]["veredicto"] == "más" and q["hopper"]["veredicto"] == "empate" and q["walker"]["veredicto"] == "menos", "Recursos limitados: aleatorias, con MW")
    S["Recursos limitados: aleatorias"] = f"Fijas, {len(f0m)} de {len(F0)} quedan claramente bajo la afinada; la peor da el {100 * F0[f0p]['r']:.0f} % ({cual(f0p).replace('desde', 'con')}). Con el AOS sin estado anterior (MW) el doble péndulo rinde {q['idp']['r']:.1f} veces lo que esas mezclas fijas, Hopper no cambia con claridad ({x(q['hopper'], False)}) y Walker2d baja ({x(q['walker'], False)})."
    return S


def fase1(C, T, R):
    S = {}
    am, li = R["metodos"][0].split(" Con recursos limitados "); am = am.replace("Con recursos amplios ", ""); ver(am.startswith("ninguna"), "Búsqueda con recursos amplios")
    L = {b: media_robots(C, "F1B_", b, "ref_uniforme") for b in brazos(C, "F1B_")}; u = [L[b]["r"] for b in L if b.startswith("ucb")]; ver(all(L[b]["hi"] < 1 for b in L if b.startswith("ucb")), "Búsqueda con recursos amplios: UCB")
    S["Búsqueda con recursos amplios"] = am[0].upper() + am[1:] + f" en la media de los tres robots. UCB es claramente peor (×{min(u):.2f} a ×{max(u):.2f}). La que se eligió, AP con crédito de rango y linaje, da ×{L['ap_ranklin_b08']['r']:.2f}.".replace(" en la media de los tres robots.", "", 1)
    pe, ap = (media_robots(C, "F1P20_", b, "ref_uniforme") for b in ("ref_pesos", "ap_ranklin_b08")); ver(pe["lo"] > 1 and ap["lo"] > 1, "Búsqueda con recursos limitados")
    S["Búsqueda con recursos limitados"] = "Superan con claridad a la uniforme " + li.split("con claridad ", 1)[1] + f" En la media de los tres, la que se eligió (AP) da ×{ap['r']:.2f} y una mezcla fija cargada a pesos, ×{pe['r']:.2f}: casi lo mismo."
    U = {r: C("F1B_" + r, "ref_uniforme") for r in TRES}; f = {(r, k): C("F1R_" + r, f"mala{k}__fija") for r in TRES for k in (6, 7)}; malas = [k for k in f if razon(f[k], U[k[0]])["veredicto"] == "menos"]; ver(set(malas) == {("idp", 7), ("hopper", 6)}, "Partir de una mezcla mala: cuáles siguen malas")
    a = lambda r, k, b: C("F1R_" + r, f"mala{k}__{b}")  # noqa: E731
    for r, k in (("idp", 7), ("hopper", 6)):
        for b in ("ap_ranklin_b08", "pm_ext_p02", "pm_ranklin_p02"):
            ver(razon(a(r, k, b), f[(r, k)])["veredicto"] == "más" and razon(a(r, k, b), U[r])["veredicto"] == "empate", f"Partir de una mezcla mala: {b} en {r}")
    S["Partir de una mezcla mala"] = f"A las 1000 generaciones sólo dos de las seis combinaciones seguían claramente bajo la uniforme: el doble péndulo ({me(f[('idp', 7)]):.1f} s) y Hopper ({me(f[('hopper', 6)]):.1f} m). En las dos, AP vuelve al nivel de la uniforme ({me(a('idp', 7, 'ap_ranklin_b08')):.1f} s y {me(a('hopper', 6, 'ap_ranklin_b08')):.1f} m) y PM también. MW con linaje se queda a medias en el doble péndulo ({me(a('idp', 7, 'mw_ranklin_e1')):.1f} s)."
    M = {}; J = {}
    for r in TRES:
        L = []
        for fl in C.filas("F1Npiloto2_" + r):
            if fl["brazo"].endswith("__ppme"):
                P = collections.defaultdict(list); O = list(csv.DictReader(open(os.path.join(DATOS, fl["ruta"], "ops.csv")))); ug = max(int(o["gen"]) for o in O)
                for o in O:
                    if int(o["gen"]) >= 2 * ug / 3:
                        P[int(o["op_id"])].append(float(o["prob"]))
                L.append([np.mean(P[i]) for i in range(11)])
        M[r] = np.mean(L, axis=0); J[r] = tuple(cerca(C, [("F1Npiloto2_" + r, "uni__ppme")] + [("F1Npiloto2_" + r, f"a{k}__ppme") for k in (1, 3, 5)], 2500) if z else cerca(C, [("F1N_" + r, "uni__fija")] + [("C3P20_" + r, f"alea{k}__fija") for k in (1, 3, 5)], 2500) for z in (1, 0))
    co = [np.corrcoef(M[p], M[q])[0, 1] for p, q in (("idp", "hopper"), ("idp", "walker"), ("hopper", "walker"))]; ver(min(co) > 0.8 and J["idp"][0] > J["idp"][1] and J["hopper"][0] < J["hopper"][1] and J["walker"][0] < J["walker"][1], "Pilotos de crédito pareado")
    S["Pilotos de crédito pareado"] = f"La versión que olvida su partida termina casi con la misma mezcla en los tres robots (correlación de {min(co):.2f} a {max(co):.2f}): no aprende lo que pide cada uno. Hacia la generación 2500 mejoraba al doble péndulo ({J['idp'][0]:.0f} s contra {J['idp'][1]:.0f} de las mismas mezclas fijas), pero no a Hopper ({J['hopper'][0]:.1f} contra {J['hopper'][1]:.1f} m) ni a Walker2d ({J['walker'][0]:.1f} contra {J['walker'][1]:.1f}). Con sólo 3 semillas por partida."
    L = {b: media_robots(C, "F1_metodos_", b, "uniform") for b in brazos(C, "F1_metodos_") if b != "uniform"}; peor = [b for b, q in L.items() if q["hi"] < 1]; ver(all(q["lo"] <= 1 for q in L.values()) and set(peor) == {"dyts", "aucmab", "faucmab"}, "Primera prueba de métodos")
    S["Primera prueba de métodos"] = f"En la media de los tres robots ninguno supera con claridad a la uniforme (el mejor, RecPM, ×{L['recpm']['r']:.2f}). DYTS, AUC-MAB y F-AUC-MAB rinden menos (×{min(L[b]['r'] for b in peor):.2f} a ×{max(L[b]['r'] for b in peor):.2f}). A 300 generaciones y con 10 semillas."
    L = {b: media_robots(C, "F1_palancas_", b, "uniform") for b in brazos(C, "F1_palancas_") if b != "uniform"}; peor = [b for b, q in L.items() if q["hi"] < 1]; m = max(L, key=lambda b: L[b]["r"]); ver(all(q["lo"] <= 1 for q in L.values()) and set(peor) == {"frrmab_c03", "mw_nolin"}, "Ajustes de cada método")
    S["Ajustes de cada método"] = f"Ninguno de los {len(L)} ajustes supera con claridad a la uniforme (el mejor, ×{L[m]['r']:.2f}). Dos rinden menos: FRRMAB con C 0.3 (×{L['frrmab_c03']['r']:.2f}) y MW sin linaje (×{L['mw_nolin']['r']:.2f})."
    f, c1, c2, mw = (C("F1_largo_idp", b) for b in ("frrmab_w150", "caso1", "caso2", "mw_c2")); q1, q2, q3 = razon(f, c1), razon(f, c2), razon(mw, c2); ver(q1["veredicto"] == "más" and q2["veredicto"] == q3["veredicto"] == "empate", "Corridas largas (fase 1)")
    S["Corridas largas"] = f"A 1000 generaciones FRRMAB, partiendo de la uniforme, le gana ({me(f):.1f} contra {me(c1):.1f} s; {x(q1)}) y empata con la afinada de entonces ({me(c2):.1f}). Quedaron a medias: se detuvieron para cerrar antes la fase 0."
    return S


def cerca(C, brs, gen):
    """Media de varios brazos en la generación de prueba más cercana a `gen`."""
    v = []
    for carpeta, b in brs:
        w = []
        for f in C.filas(carpeta, b):
            p = os.path.join(DATOS, f["ruta"], "test.csv")
            if os.path.exists(p):
                c = {int(r["gen"]): float(r["probe_gen_best"]) / f["div"] for r in csv.DictReader(open(p)) if r.get("probe_gen_best")}; k = min(c, key=lambda g: abs(g - gen)) if c else None
                if k is not None and abs(k - gen) <= 130:
                    w.append(c[k])
        if w:
            v.append(np.mean(w))
    return float(np.mean(v))


# ------------------------------------------------------------------------------------------------ fase 2

def nivel_con(T, cam):
    return {(c["robot"], c["caso"], c["mezcla"]): c["nivel"] for c in T["celdas"] if c["camino"] == cam and c["fase"] == 2 and c.get("nivel") and not c.get("igual") and (c["mezcla"] > 0) == (c["caso"] == 3)}


def fase2(C, T, R):
    S = {}; N = nivel_con(T, 2); p = min(q["r"] for q in N.values()); ver(all(q["veredicto"] == "empate" for q in N.values()), "AOS con estado, recursos limitados")
    S["Recursos limitados"] = f"El AOS con estado (crítico de 4 variables) llega al nivel de la mezcla afinada desde las {len(N)} partidas: la peor da el {100 * p:.0f} %. Las ideas que aprendían a usar el estado durante la misma corrida no lo lograron: ninguna superó en su peor robot a un AOS sin estado."
    N = nivel_con(T, 1); p = min(N, key=lambda k: N[k]["r"]); m = [k for k in N if N[k]["veredicto"] == "menos"]
    S["Recursos amplios"] = f"El AOS con estado (crítico) queda al nivel de la afinada en {len(N) - len(m)} de {len(N)} partidas; la peor da el {100 * N[p]['r']:.0f} % ({NOMBRE[p[0]]} desde la aleatoria {p[2]}). Aquí no rinde más que el AOS sin estado, que no necesita corridas previas."
    ver(p[1] == 3, "AOS con estado, recursos amplios: la peor partida")
    return S


def fase2b(C, T, R):
    S = {}; L = []
    for r in TRES:
        for b in sorted({f["brazo"] for f in C.filas("F2C_" + r)}):
            p = b.split("__")[0]
            if p in ("p25", "p50") and not b.endswith("__igual"):
                L.append((r, b, razon(C("F2C_" + r, b), C("F2C_" + r, p + "__igual"))))
    g = [z for z in L if z[2]["veredicto"] == "más"]; ver(0 < len(g) <= 3 and all(razon(C("F2C_" + r, "ini__" + b.split("__")[1]), C("F2C_" + r, b))["veredicto"] == "empate" for r, b, _ in g), "Confirmación de las ramas")
    S["Confirmación de las ramas"] = f"De los {len(L)} cambios más prometedores, repetidos con 20 semillas nuevas, sólo {len(g)} mejoran con claridad, un {100 * (max(q['r'] for _, _, q in g) - 1):.0f} % a lo más. Y esos rinden casi lo mismo si la mezcla se usa desde el inicio: no hay señal de que convenga cambiarla en el camino."
    n = collections.Counter(); mx = 0
    for r in TRES:
        for p in ("p25", "p50"):
            ref = C("F2R_" + r, p + "__igual")
            for b in sorted({f["brazo"] for f in C.filas("F2R_" + r)}):
                if b.startswith(p + "__") and b != p + "__igual":
                    q = razon(C("F2R_" + r, b), ref)
                    if q:
                        n[q["veredicto"]] += 1; mx = max(mx, q["r"] if q["veredicto"] == "más" else 0)
    ver(n["empate"] > 0.7 * sum(n.values()) and n["menos"] > n["más"], "29 mezclas")
    S["29 mezclas desde el 25 % y el 50 %"] = f"De {sum(n.values())} cambios con 5 corridas o más, {n['empate']} no se distinguen de seguir igual, {n['menos']} empeoran y {n['más']} mejoran, un {100 * (mx - 1):.0f} % a lo más. Con tantas comparaciones algunos salen por azar: los más prometedores se repitieron con semillas nuevas (campaña «Confirmación de las ramas»)."
    peor = 0; k = 0; igual = []
    for r in TRES:
        for e in sorted({f["env"] for f in C.filas("F3_" + r)}):
            ref = C("F3_" + r, "m_igual", env=e)
            if len(ref) < 5:
                continue
            for b in sorted({f["brazo"] for f in C.filas("F3_" + r, env=e)} - {"m_igual", "cero"}):
                q = razon(C("F3_" + r, b, env=e), ref)
                if q:
                    k += 1; peor += q["veredicto"] == "menos"; ver(q["veredicto"] != "más", f"La tarea cambia: {e} {b}")
            igual.append(razon(C("F3_" + r, "cero", env=e), ref))
    ver(all(q["veredicto"] == "empate" for q in igual if q), "La tarea cambia: partir de cero")
    S["La tarea cambia"] = f"En ninguno de los seis cambios hay una mezcla que supere con claridad a seguir con la que se traía: de {k} comparaciones, {peor} rinden claramente menos y ninguna más. Partir de cero en la tarea nueva también empata. La parte de menos gravedad se detuvo con 5 o 6 semillas."
    sem = set(range(701, 711)); B = {r: {b: me(C("F4_" + r, b)) for b in sorted({f["brazo"] for f in C.filas("F4_" + r)})} for r in TRES}; fijas = {r: max(v for b, v in B[r].items() if "ap" not in b.split("_")[1]) for r in TRES}; af = {r: me(C("F1P20_" + r, "ref_uniforme" if r == "walker" else "ref_optuna20", sem=sem)) for r in TRES}; g = 0
    for r in TRES:
        for a, u in (("v2_ap", "v2_uni"), ("v2_apx", "v2_uni"), ("v2b_ap_p00", "v2b_uni_p00"), ("v2b_ap_p01", "v2b_uni_p01"), ("v2b_ap_p05", "v2b_uni_p05")):
            g += razon(C("F4_" + r, a), C("F4_" + r, u))["veredicto"] == "más"
    ver(all(fijas[r] < af[r] for r in TRES) and g <= 1, "Seis operadores")
    S["Seis operadores en vez de once"] = f"Rinden menos que los once: la mejor mezcla fija da {fijas['idp']:.1f} s, {fijas['hopper']:.1f} m y {fijas['walker']:.1f} m en el doble péndulo, Hopper y Walker2d; la afinada con once operadores, {af['idp']:.1f}, {af['hopper']:.1f} y {af['walker']:.1f}. El AOS sin estado (AP) superó con claridad a su uniforme en {g} de 15 comparaciones."
    return S


# ------------------------------------------------------------------------------------------------ antes de la tesis final

def antes(C, T, R):
    S = {}; g20, g120 = C("L_base_w200", "static"), C("imax_w200", "static", sub="imax120"); a6, n6, a8, n8 = (C(f"K_imax{g}_w200", b) for g in (60, 80) for b in ("mw_rank_lin", "static")); q6, q8 = razon(a6, n6), razon(a8, n8); ver(q6["veredicto"] == "más" and q8["veredicto"] == "empate", "Doble péndulo: primeras pruebas")
    S["Doble péndulo: primeras pruebas"] = f"Lo que más cambió el resultado fue la ganancia, la fuerza con que entran los sensores: NEAT clásico pasa de {me(g20):.1f} s con ganancia 20 a {me(g120):.1f} con 120, de 50. Con 60, el AOS sin estado de entonces (MW) le gana ({me(a6):.1f} contra {me(n6):.1f} s, {x(q6)}); con 80 empata ({me(a8):.1f} y {me(n8):.1f})."
    on, off = C("O_hopper_p_on_g120", "static"), C("H2_hopper_g120", "static"); pi, pn = C("W_idp_on_g60_w100", "static"), C("W_idp_g60_w100", "static"); wa, wn = C("N_walker_p_h0_g60", "mw_rank_lin"), C("N_walker_p_h0_g60", "static"); q = razon(wa, wn); ver(me(on) > 2.5 * me(off) and me(pi) > 3 * me(pn) and q["veredicto"] == "menos", "Ganancia, sensores y lectores")
    S["Ganancia, sensores y lectores"] = f"Lo que más ayudó fue normalizar los sensores: con la misma ganancia, Hopper pasa de {me(off):.1f} a {me(on):.1f} m y el doble péndulo de {me(pn):.1f} a {me(pi):.1f} s. En Walker2d el AOS sin estado de entonces (MW) rindió menos que NEAT clásico ({me(wa):.1f} contra {me(wn):.1f} m). De aquí salieron las reglas del controlador."
    sw = min(me(C("top3_swimmer", "static", env=e)) for e in ("mjswimmer", "mjswimmer_p")); ch, cn = C("I_halfcheetah", "mw_rank_lin"), C("I_halfcheetah", "static"); re_ = C("reacher_w50", "static", env="mjreacher"); pa, pb = C("I_ip_mjip_p_fs8", "mw_rank_lin"), C("I_ip_mjip_p_fs8", "static"); qc, qp = razon(ch, cn), razon(pa, pb); ver(qc["veredicto"] == "empate" and qp["veredicto"] == "más" and sw > 13, "Búsqueda de robots")
    S["Búsqueda de robots"] = f"Swimmer lo resuelve cualquiera (todas las corridas llegan cerca de {sw:.0f} m) y Reacher no progresa. En HalfCheetah el AOS sin estado de entonces (MW) empata con NEAT clásico ({me(ch):.0f} y {me(cn):.0f} m). En el péndulo simple gana, pero poco ({me(pa):.1f} contra {me(pb):.1f} s, {x(qp)})."
    ra, rb = C("J_dmc_reacher_hard_p", "mw_rank_lin"), C("J_dmc_reacher_hard_p", "static"); q = razon(ra, rb); cs = next(iter({f["env"] for f in C.filas("dmc_cartpole") if "sparse" in f["env"]})); fa = C("dmc_pointmass_easy", "static", env="dmc_pointmass_easy_p"); di = C("dmc_pointmass", "static", env="dmc_pointmass_hard"); ver(q["veredicto"] == "empate" and me(fa) > 850 and me(di) < 120, "Tareas de DeepMind Control")
    S["Tareas de DeepMind Control"] = f"En el brazo el AOS sin estado de entonces (MW) empata con NEAT clásico ({me(ra):.0f} y {me(rb):.0f} puntos de 1000). Las otras sirvieron de sonda: la masa puntual fácil se resuelve ({me(fa):.0f}) y la difícil no ({me(di):.0f}); levantar el poste con premio escaso tampoco ({me(C('dmc_cartpole', 'static', env=cs)):.0f}). Ninguna quedó en la tesis."
    # tareas clásicas
    h, hn, i, ino = C("H_dpole_reseed", "mw_rank_lin"), C("H_dpole_reseed", "static"), C("I_dpole_reseed5k", "mw_rank_lin"), C("I_dpole_reseed5k", "static"); q, w = razon(h, hn), razon(i, ino); ver(q["veredicto"] == "más" and w["veredicto"] == "empate", "Doble poste sin velocidades")
    S["Doble poste sin velocidades"] = f"Con episodios nuevos en cada generación el AOS sin estado de entonces (MW) gana en una tanda ({me(h):.0f} contra {me(hn):.0f} pasos, {x(q)}) y en la otra, más larga, la diferencia no es clara ({me(i):.0f} contra {me(ino):.0f}, {x(w)}). Pocas semillas despegan y deciden la media: por eso se buscaron otras tareas."
    a, b = C("H_npcp_reseed", "mw_rank_lin"), C("H_npcp_reseed", "static"); lo = [f for f in C.filas("npcp_long") if f["env"].startswith("popgym_npcp1_l1000")]; t = {z: {(f["cluster"], f["semilla"]): f["entreno"] / f["div"] for f in lo if f["brazo"] == z} for z in ("mw_rank_lin", "static")}; q, w = razon(t["mw_rank_lin"], t["static"]), razon(a, b); ver(q["veredicto"] == "más" and w["veredicto"] == "empate", "Carro con ruido")
    S["Carro con ruido"] = f"La ventaja del AOS sin estado de entonces (MW) era memoria: entrenando siempre con los mismos episodios gana ({me(t['mw_rank_lin']):.0f} contra {me(t['static']):.0f} pasos, {x(q)}), pero con episodios nuevos y examen aparte empata ({me(a):.0f} y {me(b):.0f}). Desde entonces todo se mide con episodios que la red no vio."
    l = lambda c, e, b: {(f["cluster"], f["semilla"]): f["entreno"] / f["div"] for f in C.filas(c, b) if f["env"].startswith(e)}  # noqa: E731,E741
    q, w = razon(l("long", "dpole", "mw_rank_lin"), l("long", "dpole", "static")), razon(l("long10k_dpole", "dpole", "mw_rank_lin"), l("long10k_dpole", "dpole", "static")); ca, cb = me(l("long", "popgym_rp4", "mw_rank_lin")), me(l("long", "popgym_rp4", "static")); ver(q["veredicto"] == w["veredicto"] == "más", "Corridas largas (tareas clásicas)")
    S["Corridas largas#3.2"] = f"En el doble poste el AOS sin estado de entonces (MW) gana en los episodios del entrenamiento: {me(l('long', 'dpole', 'mw_rank_lin')):.0f} contra {me(l('long', 'dpole', 'static')):.0f} pasos ({x(q, False)}), y {x(w, False)} a 5000 generaciones. Pero eran siempre los mismos episodios: en estados nuevos no había ventaja. En repetir cartas los dos terminan casi igual ({ca:.2f} y {cb:.2f}; el máximo es 1).".replace("-", "−")
    la, lb = C("lunar", "mw_rank_lin"), C("lunar", "static"); v = {t: (l("round5", f"popgym_vocp_l{t}", "mw_rank_lin"), l("round5", f"popgym_vocp_l{t}", "static")) for t in (2000, 5000)}; q = razon(la, lb); w = {t: razon(*v[t]) for t in v}; ver(q["veredicto"] == "empate" and all(z["r"] < 0.9 for z in w.values()), "Alunizaje y otras")
    S["Alunizaje y otras"] = f"En el alunizaje los dos empatan ({me(la):.0f} y {me(lb):.0f} puntos; desde 200 se da por resuelto) y con viento también. En el carro sin posición el AOS sin estado de entonces (MW) rindió menos: {me(v[2000][0]):.0f} contra {me(v[2000][1]):.0f} pasos y, con el tope en 5000, {me(v[5000][0]):.0f} contra {me(v[5000][1]):.0f}."
    return S


def frases(F, T, graf):
    C = Corridas(F); R = {g["id"]: [v["respuesta"] for v in g["vistas"] if v.get("respuesta")] or [g.get("respuesta", "")] for g in graf["graficos"]}; S = {}; MAL.clear()
    for f in (fase0, tabla, fase1, fase2, fase2b, antes):
        S.update(f(C, T, R))
    return S


def main(F=None, solo_ver=False):
    p = os.path.join(NUMEROS, "corridas.json"); J = json.load(open(p, encoding="utf-8")); T = json.load(open(os.path.join(NUMEROS, "tabla.json"), encoding="utf-8")); G = json.load(open(os.path.join(NUMEROS, "graficos.json"), encoding="utf-8")); S = frases(F or leer_todas(), T, G); falta = []
    for s in J["secciones"]:
        for c in s["campanas"]:
            t = S.get(f"{c['nombre']}#{s['id']}") or S.get(c["nombre"], ""); c["resultado"] = t
            if not t:
                falta.append(f"{s['id']} {c['nombre']}")
            if solo_ver:
                print(f"\n[{s['id']}] {c['nombre']} ({len(t)} letras)\n  {t}")
    if not solo_ver:
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(J, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(p + ".tmp", p)
    n = sum(len(s["campanas"]) for s in J["secciones"]); print(f"\nFrases de resultado: {n - len(falta)} de {n} campañas" + (f" (sin frase: {', '.join(falta)})" if falta else ""))
    for m in MAL:
        print("REVISAR (la frase ya no calza con los datos):", m)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--ver", action="store_true", help="imprime las frases sin escribir nada"); main(solo_ver=ap.parse_args().ver)
