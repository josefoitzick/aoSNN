"""Números y textos de la Biblioteca y del Estudio de evoviz a partir de las corridas copiadas (escribe evoviz/numeros/tabla.json). No se llama solo: lo usa evoviz_datos.py.
Todo lo que lleva un número o un veredicto se arma aquí con los datos; los textos fijos sólo describen qué es cada camino, fase, caso y robot."""
import csv, json, os, re, time
import numpy as np
from evoviz_historia import con_sin, por_semilla, razon, razon_sin_pares
from evoviz_tabla import ap_mullo

OPERADORES = [("perturb_w", "perturbar pesos", 0), ("reassign_w", "reasignar un peso", 0), ("add_conn", "agregar conexión", 1), ("add_node", "agregar neurona", 1), ("toggle", "activar/desactivar", 2),
              ("flip_polarity", "invertir signo", 2), ("neuron_type", "cambiar tipo", 3), ("i_offset", "corriente base", 3), ("tau", "constante tau", 3), ("del_conn", "borrar conexión", 4), ("del_node", "borrar neurona", 4)]
GRUPOS = ["pesos", "agregar", "conexiones", "neuronas", "borrar"]
ROBOTS = [
    dict(id="idp", env="mjidp", nombre="Doble péndulo", corto="Péndulo", unidad="s", div=187.0, maximo=50.0, eje=50.0, medida="segundos en equilibrio (máximo 50)", nivel="de 50",
         texto="Un carro con dos barras articuladas encima. Un motor empuja el carro y la red recibe 9 sensores. Se mide cuánto tiempo mantiene el equilibrio: máximo 50 s."),
    dict(id="hopper", env="mjhopper_h0", nombre="Hopper", corto="Hopper", unidad="m", div=125.0, maximo=0.0, eje=18.0, medida="metros antes de caer (máximo 8 s)", nivel="en 8 s como máximo",
         texto="Una pierna con tres motores y 11 sensores. Se mide cuánto avanza antes de inclinarse o caer, en 8 s como máximo."),
    dict(id="walker", env="mjwalker_h0", nombre="Walker2d", corto="Walker2d", unidad="m", div=125.0, maximo=0.0, eje=18.0, medida="metros antes de caer (máximo 8 s)", nivel="en 8 s como máximo",
         texto="Dos piernas, seis motores y 17 sensores. Se mide cuánto avanza antes de caer, en 8 s como máximo."),
    dict(id="ant", env="mjant_h0", nombre="Ant", corto="Ant", unidad="m", div=20.0, maximo=0.0, eje=120.0, medida="metros en 50 segundos, menos el gasto de los motores", nivel="en 50 s",
         texto="Cuatro patas, ocho motores y 27 sensores. Se mide cuánto avanza en 50 s, menos el gasto de los motores: por eso el número es menor que la distancia que se ve en la pista."),
]
CAMINOS = [dict(id=1, nombre="Recursos amplios", corto="Amplios", detalle="150 redes × 1000 generaciones", texto="150 redes por generación durante 1000 generaciones: 150 mil evaluaciones."),
           dict(id=2, nombre="Recursos limitados", corto="Limitados", detalle="20 redes × 7500 generaciones", texto="20 redes por generación durante 7500 generaciones: las mismas 150 mil evaluaciones, con mucha menos variedad en cada paso.")]
FASES = [dict(id=0, nombre="Mezcla fija", corto="Mezcla fija", detalle="No cambia en toda la corrida", texto="La mezcla de operadores se elige antes y no cambia en toda la corrida. Es lo habitual en NEAT y la base de comparación."),
         dict(id=1, nombre="AOS sin estado", corto="AOS sin estado", detalle="Mira lo que rinde cada operador", texto="AP (adaptive pursuit) parte de una mezcla y la cambia en cada generación según lo que rinde cada operador. No mira cómo va la búsqueda."),
         dict(id=2, nombre="AOS con estado", corto="AOS con estado", detalle="Mira además cómo va la búsqueda", texto="Un modelo entrenado antes con corridas del mismo robot (el «crítico») mira cuatro señales de la búsqueda: avance, calidad, tendencia y especies. Cada 5 % de la corrida las revisa y, si espera una mejora, mueve la mezcla.")]
CASOS = [dict(id=1, nombre="Uniforme", corto="Uniforme", detalle="Los 11 operadores por igual", texto="Los 11 operadores con la misma probabilidad (1/11): lo que se usaría sin saber nada de la tarea."),
         dict(id=2, nombre="Afinada", corto="Afinada", detalle="La que encontró Optuna", texto="La mejor de 30 mezclas que probó Optuna para ese robot. Es la referencia con que se miden las demás, y cuesta corridas previas."),
         dict(id=3, nombre="Aleatorias", corto="Aleatorias", detalle="Mezclas sorteadas al azar", texto="Mezclas sorteadas al azar: qué pasa si la partida no es buena. Son cinco; con el AOS con estado se corrieron tres de ellas (1, 3 y 5).")]
CRITICO = {(1, "idp"): 704, (1, "hopper"): 647, (1, "walker"): 640, (2, "idp"): 602, (2, "hopper"): 556, (2, "walker"): 531}      # corridas previas con que se entrenó cada crítico (docs/metodologia-aos.md, 23 y 32)
CUANTAS = ("ninguna", "una", "dos", "tres", "cuatro", "cinco")


class Corrida:
    """Lo que se usa de una corrida copiada."""
    def __init__(self, base, rel):
        d = os.path.join(base, rel); self.rel = rel
        self.examen = next(float(l.split("=")[1]) for l in open(d + "/generalization.txt") if l.startswith("test_mean="))
        n, h, c, on = map(int, re.search(r"n=(\d+) \(h=(\d+)\) c=(\d+) \(on=(\d+)\)", open(d + "/best_genome.txt").readline()).groups()); self.ocultas, self.conexiones = h, on
        self.curva = {int(r["gen"]): float(r["probe_best_ever"]) for r in csv.DictReader(open(d + "/test.csv"))}
        self.tam = {int(r["gen"]): (float(r["mean_neurons"]), float(r["mean_conns"])) for r in csv.DictReader(open(d + "/gen.csv"))}
        P = {}
        for r in csv.DictReader(open(d + "/ops.csv")):
            P.setdefault(int(r["gen"]), [0.0] * len(OPERADORES))[int(r["op_id"])] = float(r["prob"])
        self.ops = P


def serie(rs, campo, f=lambda v: v):
    """Media por generación de las corridas rs, en las generaciones que tienen todas."""
    D = [getattr(r, campo) for r in rs]; xs = sorted(set.intersection(*[set(d) for d in D]))
    return xs, np.array([[f(d[x]) for x in xs] for d in D])


def red(v, n=3):
    return [round(float(x), n) for x in v]


def cuanto(r):
    """«un 23 % más que», «2.7 veces lo de», «un 28 % menos que»."""
    return f"{r:.1f} veces lo de" if r >= 1.795 else f"un {100 * (r - 1):.0f} % más que" if r >= 1 else f"un {100 * (1 - r):.0f} % menos que"


def frase(s):
    return s[0].upper() + s[1:]


def escribir(cat, base, ruta, destino):
    """cat: {robot: catalogo(robot)}; base: carpeta de las corridas; ruta(corrida): su ruta dentro de base."""
    leidas, falta = {}, {}

    def L(c):
        if c not in leidas:
            p = ruta(c); leidas[c] = Corrida(base, p) if os.path.exists(os.path.join(base, p, "generalization.txt")) else None
        return leidas[c]

    celdas, crudo = [], {}
    for rb in ROBOTS:
        r, u, un = rb["id"], rb["div"], rb["unidad"]; T = cat[r]; igual = r == "walker"      # Walker, camino 2: la mezcla afinada de 20 redes es la uniforme
        ok = {k: all(L(c) for x in v for c in x) for k, v in T.items()}
        for cam in (1, 2):
            for fase in (0, 1, 2):
                for caso in (1, 2, 3):
                    ks = [k[3] for k in T if k[:3] == (cam, fase, caso)]; van = None
                    if not ks:
                        falta[(r, cam, fase, caso)] = True; continue
                    if not all(ok[(cam, fase, caso, k)] for k in ks):                 # incompleta: se muestra si ya están al menos 8 de cada 10 semillas en todos los brazos, y sólo con ésas
                        sem = set.intersection(*[{c[3] for c in x if L(c)} for k in ks for x in T[(cam, fase, caso, k)]]); van = (len(sem), len(T[(cam, fase, caso, ks[0])][0]))
                        if van[0] < 0.8 * van[1]:
                            falta[(r, cam, fase, caso)] = True; continue
                    for m in ([0] if caso < 3 else [0] + ks):
                        use = ks if m == 0 else [m]
                        A, F, O = ([(k, c[3], L(c)) for k in use for c in T[(cam, fase, caso, k)][j] if van is None or c[3] in sem] for j in range(3))
                        EA, EF, EO = ({(k, s): x.examen for k, s, x in Z} for Z in (A, F, O))
                        crudo[(r, cam, fase, caso, m)] = (EA, EO)
                        otra = {c[3]: L(c).examen for c in ap_mullo(r) if L(c)} if fase == 2 and cam == 2 and (caso == 1 or (igual and caso == 2)) else {}      # el mismo AOS sin estado, corrido también en mullo
                        celdas.append(celda(rb, cam, fase, caso, m, use, A, F, O, EA, EF, EO, crudo, igual and cam == 2, CRITICO.get((cam, r)), van, otra))
    sal = dict(version=1, fecha=time.strftime("%Y-%m-%d %H:%M"), operadores=[dict(id=a, nombre=b, grupo=c) for a, b, c in OPERADORES], grupos=GRUPOS,
               robots=ROBOTS, caminos=CAMINOS, fases=FASES, casos=CASOS, celdas=celdas)
    with open(destino + ".tmp", "w", encoding="utf-8") as f:
        json.dump(sal, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(destino + ".tmp", destino)
    n = len({c["corridas"][i]["dir"] for c in celdas for i in range(len(c["corridas"]))})
    print(f"tabla.json: {sum(c['mezcla'] == 0 for c in celdas)} celdas ({len(celdas)} con las mezclas por separado), {n} corridas, {os.path.getsize(destino) / 1e6:.1f} MB")
    if falta:
        print("sin datos completos: " + ", ".join(f"{a} camino {b} fase {c} caso {d}" for a, b, c, d in falta))
    return sal


def celda(rb, cam, fase, caso, m, ks, A, F, O, EA, EF, EO, crudo, igual, ncrit, van, otra):
    r, u, un = rb["id"], rb["div"], rb["unidad"]; ra = [x for _, _, x in A]
    med = np.mean([x.examen for x in ra]) / u; rng = np.random.default_rng(0); v = np.array([x.examen for x in ra]) / u; bs = v[rng.integers(0, len(v), (4000, len(v)))].mean(1)
    mezcla = {1: "la uniforme", 2: "la afinada", 3: f"la aleatoria {m}" if m else "las mezclas al azar"}[caso]
    # ------------------------------------------------ comparaciones
    vo = razon(por_semilla(EA), por_semilla(EO)) if not (fase == 0 and caso == 2) else None; vf = razon(EA, EF) if fase else None; comp = []; ve = None
    if fase == 2:
        S, OS = crudo.get((r, cam, 1, caso, m), ({}, {})); S, OS = ({k: x for k, x in Z.items() if k[0] in ks} for Z in (S, OS))
        if S:
            ve = con_sin(EA, EO, S, OS)
            if otra:
                q = razon_sin_pares(EA, otra); ve.update(mullo=q["r"], mlo=q["lo"], mhi=q["hi"])
                if q["veredicto"] != ve["veredicto"]:
                    ve["veredicto"] = "empate"
            comp.append(dict(id="sin_estado", texto="el AOS sin estado", pares=False, **ve))
    if vf:
        comp.append(dict(id="fija", texto="la misma mezcla, fija" if caso != 2 else "la mezcla afinada, fija", pares=True, **vf))
    if vo and not (fase and caso == 2) and not (igual and caso == 1):
        comp.append(dict(id="afinada", texto="la mezcla afinada", pares=True, **vo))
    uni = None
    if fase == 0 and caso == 2 and not igual:
        uni = razon(EA, crudo[(r, cam, 0, 1, 0)][0]); comp.append(dict(id="uniforme", texto="la mezcla uniforme", pares=True, **uni))
    contra = {c["id"]: c for c in comp}; nivel = vo or (vf if caso == 2 else None)      # nivel frente a la afinada de su tanda (None = es la afinada)
    if igual and caso == 1:
        nivel = vf      # la uniforme es la afinada
    # ------------------------------------------------ textos
    n = len(ra); partida = {1: "la mezcla uniforme (1/11)", 2: "la mezcla afinada con Optuna", 3: f"la mezcla aleatoria {m}" if m else f"{CUANTAS[len(ks)]} mezclas sorteadas al azar"}[caso]
    if fase == 0:
        titulo = {1: "Mezcla uniforme, fija", 2: "Mezcla afinada, fija", 3: f"Mezcla aleatoria {m}, fija" if m else "Mezclas al azar, fijas"}[caso]
        que = {1: "Los 11 operadores con la misma probabilidad (1/11) durante toda la corrida.",
               2: "La mejor de 30 mezclas que probó Optuna para este robot, usada sin cambios durante toda la corrida.",
               3: f"Una de las cinco mezclas sorteadas al azar, usada sin cambios durante toda la corrida." if m else "Cinco mezclas sorteadas al azar, cada una usada sin cambios durante toda la corrida."}[caso]
    else:
        titulo = ("AOS sin estado" if fase == 1 else "AOS con estado") + {1: ", desde la uniforme", 2: ", desde la afinada", 3: f", desde la aleatoria {m}" if m else ", desde mezclas al azar"}[caso]
        que = (f"La corrida parte de {partida} y el AOS sin estado (AP) la cambia en cada generación según lo que rinde cada operador." if fase == 1 else
               f"La corrida parte de {partida}. Cada 5 % de la corrida, el AOS con estado (un crítico entrenado antes con {ncrit} corridas de este robot) mira cómo va la búsqueda y, si espera una mejora, mueve la mezcla.")
    if igual and caso == 2:
        que = "Para 20 redes, la mejor de las 30 mezclas que probó Optuna en este robot fue la uniforme: la afinada y la uniforme son la misma, y también sus corridas." + ("" if fase == 0 else " " + que.replace("la mezcla afinada con Optuna", "ella"))
    lect = lectura(fase, caso, m, mezcla, vf, vo, ve, uni, igual, [np.mean([x.examen for k, _, x in A if k == q]) / u for q in ks], un)
    # ------------------------------------------------ series
    xs, C = serie(ra, "curva", lambda z: z / u); curva = dict(x=xs, media=red(C.mean(0)), lo=red(np.percentile(C, 25, axis=0)), hi=red(np.percentile(C, 75, axis=0)))
    xt, N = serie(ra, "tam", lambda z: z[0]); tam = dict(x=xt, media=red(N.mean(0), 1))

    def ref(Z, c="curva", f=lambda z: z / u):
        x, y = serie([q for _, _, q in Z], c, f); return dict(x=x, media=red(y.mean(0)))
    xo, _ = serie(ra, "ops", lambda z: z[0]); P = np.array([[x.ops[g] for g in xo] for x in ra]); mz = []
    for k in ks:
        i = [j for j, a in enumerate(A) if a[0] == k]; mz.append(dict(k=k, inicio=red(P[i, 0].mean(0), 4), fin=red(P[i][:, np.array(xo) >= 2 * xo[-1] / 3].mean((0, 1)), 4)))      # la mezcla final es la media del último tercio: en cada generación suelta el AOS sin estado salta de un operador a otro
    maq = sorted({x.rel.split("/")[0] for x in ra}); sem = sorted({s for _, s, _ in A})
    pie = (f"Van {van[0]} de {van[1]} corridas por mezcla: {rb['nombre']} sigue corriendo. " if van else "") + f"{n} corridas" + (f" ({len(ks)} mezclas × {len(sem)} semillas)" if len(ks) > 1 else f" (semillas {sem[0]} a {sem[-1]})") + (
        f", cluster{'s' if len(maq) > 1 else ''} {' y '.join(reversed(maq))}. Examen: 100 episodios nuevos por corrida.")
    t = lambda Z: f"{np.mean([x.examen for _, _, x in Z]) / u:.1f} {un}"  # noqa: E731
    if fase and igual and caso < 3:
        pie += f" En esta tanda la uniforme fija, que aquí es la afinada, promedió {t(F)}."
    elif fase:
        pie += " En esta tanda " + {1: f"la uniforme fija promedió {t(F)} y la afinada {t(O)}.", 2: f"la afinada fija promedió {t(F)}.", 3: f"{'la misma mezcla fija promedió' if m else 'las mismas mezclas fijas promediaron'} {t(F)} y la {'uniforme' if igual else 'afinada'} {t(O)}."}[caso]
    elif caso == 3:
        pie += f" En esta tanda la {'uniforme, que aquí es la afinada,' if igual else 'afinada'} promedió {t(O)}."
    if cam == 1 and caso == 3 and fase < 2 and r != "ant":
        pie += " Las semillas 107 a 110 corrieron en mullo y la afinada es toda de xi: en ellas la comparación con la afinada es indicativa."
    if fase == 2:
        pie += f" El AOS sin estado se corrió con otras semillas y {'en su mayor parte ' if cam == 1 and caso == 3 else ''}en otro cluster: esa comparación es indicativa."
    d = dict(camino=cam, fase=fase, caso=caso, robot=r, mezcla=m, titulo=titulo, que=que, lectura=lect, pie=pie, media=round(float(med), 3), lo=round(float(np.percentile(bs, 2.5)), 3), hi=round(float(np.percentile(bs, 97.5)), 3),
             igual=bool(igual and caso == 2), parcial=f"{van[0]} de {van[1]}" if van else None, afinada=round(float(np.mean(list(EO.values()))) / u, 3), fija=round(float(np.mean(list(EF.values()))) / u, 3), comparaciones=comp, nivel=nivel,
             corridas=[dict(dir=x.rel, semilla=s, mezcla=k, examen=round(x.examen, 3), ocultas=x.ocultas, conexiones=x.conexiones) for k, s, x in A],
             curva=curva, curva_fija=ref(F) if fase else None, curva_afinada=ref(O) if not (caso == 2 and fase == 0) else None,
             tam=tam, tam_fija=ref(F, "tam", lambda z: z[0]) if fase else None, tam_afinada=ref(O, "tam", lambda z: z[0]) if not (caso == 2 and fase == 0) else None, mezclas=mz)
    if fase:
        d["ops"] = dict(x=xo, p=[red(q, 4) for q in P.mean(0)])
    return {k: x for k, x in d.items() if x is not None}


def lectura(fase, caso, m, mezcla, vf, vo, ve, uni, igual, porm, un):
    v = lambda x: x["veredicto"] if x else None  # noqa: E731
    if fase == 0:
        if caso == 1:
            return "Es también la mezcla afinada: con 20 redes, Optuna no encontró otra mejor." if igual else "No se distingue de la mezcla afinada: afinar aquí no cambia con claridad el resultado." if v(vo) == "empate" else \
                f"Rinde {cuanto(vo['r'])} la mezcla afinada: " + ("la diferencia es clara, pero chica." if vo["r"] > 0.85 else "aquí elegir bien la mezcla importa.")
        if caso == 2:
            return "Es la misma mezcla uniforme: en este robot, afinar para 20 redes no dio nada mejor." if igual else f"Rinde {cuanto(uni['r'])} la uniforme. Es la referencia con que se miden las demás." if v(uni) != "empate" else \
                "No se distingue de la uniforme. Aun así es la referencia con que se miden las demás."
        fin = "no se distingue" if m else "no se distinguen"
        s = f"{'Esta mezcla' if m else 'En conjunto'} {fin} de la afinada." if v(vo) == "empate" else f"{'Esta mezcla rinde' if m else 'En conjunto rinden'} {cuanto(vo['r'])} la afinada."
        return s if m else f"Depende de cuál toque: la peor promedia {min(porm):.1f} {un} y la mejor {max(porm):.1f} {un}. " + s
    nombre = "El AOS sin estado" if fase == 1 else "El AOS con estado"; ref = "la afinada" if not igual else "la uniforme, que aquí es también la afinada"
    if caso == 2 or (igual and caso == 1):
        base = "la mezcla afinada" if caso == 2 and not igual else "la mezcla uniforme, que aquí es también la afinada"
        s = {"empate": f"{nombre} no se distingue de dejar fija {base}.", "menos": f"{nombre} rinde {cuanto(vf['r'])} dejar fija {base}.", "más": f"{nombre} rinde {cuanto(vf['r'])} dejar fija {base}."}[v(vf)]
        if v(vf) == "menos":
            s += " La aleja de una mezcla que ya era buena."
    else:
        fija = f"dejar {mezcla} {'fijas' if caso == 3 and not m else 'fija'}"
        s = {("más", "empate"): f"{nombre} rinde {cuanto(vf['r'])} {fija} y no se distingue de {ref}.", ("más", "menos"): f"{nombre} rinde {cuanto(vf['r'])} {fija}, pero queda bajo {ref}.",
             ("más", "más"): f"{nombre} rinde {cuanto(vf['r'])} {fija} y supera a {ref}.", ("empate", "empate"): f"{nombre} no se distingue de {fija} ni de {ref}.",
             ("empate", "menos"): f"{nombre} no se distingue de {fija} y queda bajo {ref}.", ("empate", "más"): f"{nombre} supera a {ref}, aunque no se distingue de {fija}.",
             ("menos", "empate"): f"{nombre} rinde {cuanto(vf['r'])} {fija}, pero no se distingue de {ref}.", ("menos", "menos"): f"{nombre} rinde {cuanto(vf['r'])} {fija} y queda bajo {ref}.",
             ("menos", "más"): f"{nombre} rinde {cuanto(vf['r'])} {fija}."}[(v(vf), v(vo))]
    if ve:
        if v(ve) != "empate":
            s += f" Rinde {cuanto(ve['r'])} el AOS sin estado."
        elif ve["directo"] == "empate":
            s += " No se distingue del AOS sin estado."
        elif "mullo" in ve and not (ve["mlo"] > 1 or ve["mhi"] < 1):
            s += f" Frente al AOS sin estado la diferencia no es clara: ×{ve['r']:.2f} con sus corridas de xi, pero ×{ve['mullo']:.2f} [{ve['mlo']:.2f}, {ve['mhi']:.2f}] con las de mullo."
        else:
            s += f" Frente al AOS sin estado la diferencia no es clara: ×{ve['r']:.2f} al compararlos directo, pero ×{ve['r2']:.2f} [{ve['lo2']:.2f}, {ve['hi2']:.2f}] si cada uno se mide contra la afinada de su tanda."
    return s
