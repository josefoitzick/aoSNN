#!/usr/bin/env python3
"""Arma el paquete de la pantalla «Explicar» (evoviz/historia/): qué corridas se muestran, los números y los textos de cada escena.

  python3 evoviz/tools/evoviz_historia.py [--salida evoviz/historia] [--sin-red] [--xi xi] [--mullo mullo]
  neat-snn/build/evoviz/evoviz_historia evoviz/historia        # después: simula los episodios que faltan (tray/*.bin)

Lee los exámenes y las curvas de datos_tesis (la copia local; se actualiza antes con evoviz_datos.py) y guarda lo mínimo: por cada robot que se ve, su
config.txt, su red y su examen. La red final es campeon.txt, con todos los decimales, para que los 100 episodios repetidos sean los del examen. Sólo los puntos
de control de «Así aprende» se piden por ssh (no se copian enteros a datos_tesis), y sólo los que falten; con --sin-red no se conecta.
Reglas (las mismas para todas las escenas, sin elegir a mano):
  - corrida que se muestra = la que tiene el examen más cercano a la media de su brazo (la altura de su barra), entre las semillas comunes de la escena;
    en «Así aprende», la que va más cerca de la curva media en todas las generaciones que se ven;
  - razón = media / media, pareada por semilla, IC 95 % con 4000 remuestreos (igual que neat-snn/analysis/f1_tabla_ap.py); en «Las 10 peores mezclas», mezcla por
    mezcla y con las cuentas de la pestaña Tesis (tools/tesis/banco.py), para que los dos lugares digan lo mismo;
  - veredicto con el intervalo redondeado a dos decimales: si incluye 1.00 es «empate»; en «Las 10 peores mezclas», «más» y «menos» son los de la regla escrita antes de mirar;
  - los textos con números o veredictos se arman aquí a partir de los datos, no se escriben a mano.
"""
import argparse, collections, glob, io, json, os, shutil, subprocess, sys, tarfile, time
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from evoviz_pack import light_checkpoint, read_config  # noqa: E402

GRIS, AZUL, NARANJO, VERDE = "A9B4C2", "4F9BFF", "FF8A3D", "2FDC9B"      # fija, afinada, AOS sin estado (AP), AOS con estado
ROBOTS = [
    dict(id="idp", env="mjidp", nombre="Doble péndulo", unidad="s", div=187.0, maximo=50.0, eje=50.0, medida="segundos en equilibrio (máximo 50)", verbo="aguanta"),
    dict(id="hopper", env="mjhopper_h0", nombre="Hopper", unidad="m", div=125.0, maximo=0.0, eje=18.0, medida="metros antes de caer (máximo 8 s)", verbo="avanza"),
    dict(id="walker", env="mjwalker_h0", nombre="Walker2d", unidad="m", div=125.0, maximo=0.0, eje=18.0, medida="metros antes de caer (máximo 8 s)", verbo="avanza"),
    dict(id="ant", env="mjant_h0", nombre="Ant", unidad="m", div=20.0, maximo=0.0, eje=120.0, medida="metros en 50 segundos, menos el gasto de los motores", verbo="avanza"),
]
PREGUNTAS = [
    dict(id="aprende", nombre="Así aprende"),
    dict(id="amplios", nombre="Recursos amplios"),
    dict(id="limitados", nombre="Recursos limitados"),
    dict(id="mala", nombre="Mezcla aleatoria"),
    dict(id="peores", nombre="Las 10 peores mezclas"),
]
GENS = {"idp": [0, 50, 200, 1000], "hopper": [0, 50, 100, 300, 1000], "walker": [0, 50, 100, 300, 1000], "ant": [0, 50, 100, 300, 1000]}
GASTO_Q = {"idp": 220, "hopper": 260}      # medias corridas con que se entrenó antes el Q-learning tabular (docs/metodologia-aos.md, secciones 58.2 y 58.4); las de Walker2d, de su registro

CORRIDAS = os.path.join(os.environ.get("EVOVIZ_DATOS") or os.path.join(AQUI, "..", "..", "..", "datos_tesis"), "corridas")


def leer(host, carpetas):
    """Exámenes D[(carpeta, brazo)][semilla] y curvas C[(carpeta, brazo)][semilla][gen] (campeón acumulado en 20 episodios reservados)."""
    D, C = collections.defaultdict(dict), collections.defaultdict(lambda: collections.defaultdict(dict))
    for p in carpetas:
        for f in sorted(glob.glob(os.path.join(CORRIDAS, host, p, "*", "*", "s*", "generalization.txt"))):
            d = os.path.dirname(f); brazo, semilla = d.split(os.sep)[-2], int(d.split(os.sep)[-1][1:])
            for l in open(f):
                if l.startswith("test_mean="):
                    D[(p, brazo)][semilla] = float(l.split("=")[1])
            if p.startswith("F0_casos_") and brazo == "caso1":
                for l in open(os.path.join(d, "test.csv")).read().split("\n")[1:]:
                    c = l.split(",")
                    if len(c) >= 5:
                        C[(p, brazo)][semilla][int(c[0])] = float(c[4])          # campeón hasta esa generación
    return D, C


def _razon(r, bs, n):
    r, lo, hi = (round(float(v), 2) for v in (r, np.percentile(bs, 2.5), np.percentile(bs, 97.5)))
    return dict(r=r, lo=lo, hi=hi, n=n, veredicto="más" if lo > 1.0 else "menos" if hi < 1.0 else "empate")


def razon(A, B):
    k = sorted(set(A) & set(B))
    if len(k) < 5:
        return None
    rng = np.random.default_rng(0)
    x = np.array([A[i] for i in k]); y = np.array([B[i] for i in k]); i = rng.integers(0, len(k), (4000, len(k)))
    return _razon(x.mean() / y.mean(), x[i].mean(1) / y[i].mean(1), len(k))


def por_semilla(E):
    """{(mezcla, semilla): examen} -> {semilla: media}. Sirve para comparar varias mezclas con una sola tanda de la afinada: así cada corrida de la afinada cuenta una vez y no una por mezcla."""
    D = collections.defaultdict(list)
    for k, v in E.items():
        D[k[1] if isinstance(k, tuple) else k].append(v)
    return {s: float(np.mean(v)) for s, v in D.items()}


def tipica(A):
    """Semilla con el examen más cercano a la media del brazo (empate: la menor)."""
    m = float(np.mean(list(A.values())))
    return min(sorted(A), key=lambda s: abs(A[s] - m))


def num(v, u):
    return f"{v / u:.1f}"


def frase(s):
    return s[0].upper() + s[1:]


CUANTAS = ("ninguna", "una", "dos", "tres", "cuatro", "cinco")


class Paquete:
    def __init__(self, xi, mullo, curvas):
        self.X, self.M, self.C = xi, mullo, curvas
        self.pedidos = []                       # (host, ruta relativa a runs_cluster de la corrida, [archivos])
        self.escenas = []

    def pista(self, rb, preg, k, nombre, color, host, carpeta, brazo, A, gen=-1, semilla=None):
        s = tipica(A) if semilla is None else semilla
        rel = f"{carpeta}/{rb['env']}/{brazo}/s{s}"
        archivos = ["config.txt", "generalization.txt", "campeon.txt"] if gen < 0 else ["config.txt", "generalization.txt", f"ckpt/gen_{gen:05d}.txt"]
        self.pedidos.append((host, rel, archivos))
        genoma = "campeon.txt" if gen < 0 else f"ckpt/gen_{gen:05d}.txt#campeon"      # el campeón que la corrida tenía en esa generación
        return dict(nombre=nombre, color=color, corrida=f"corridas/{host}/{rel}", genoma=genoma, gen=gen, semilla=s, examen=A[s], maquina=host, tray=f"tray/{rb['id']}_{preg}_{k}.bin")

    def agregar(self, rb, escena="", **e):        # escena: qué se eligió mostrar, si hay que decirlo («la peor de las cinco»)
        r, u, un, curva = rb["id"], rb["div"], rb["unidad"], e["pregunta"] == "aprende"
        if r == "idp":           # el puntaje del péndulo tiene dos modos (cae pronto o aguanta los 50 s): lo que se ve no es el promedio
            e["texto"].append("En la escena" + (", " + escena + ":" if escena else ",") + " un solo episodio por red, el mediano de sus 100. El gráfico muestra promedios.")
        elif curva:
            e["pie"] += " De cada red se ve, entre sus 100 episodios, el más parecido a su promedio."
        else:                    # la corrida que se ve puede quedar lejos de la media si ninguna cayó cerca (Hopper): se dice cuánto promedia
            m = [num(p["examen"], u) for p in e["pistas"]]
            e["pie"] += f" En la escena, una corrida de cada una, la más cercana a la media (promedian {', '.join(m[:-1])} y {m[-1]} {un}), en su episodio más parecido a ese promedio."
        if r != "idp" and escena:
            e["texto"].append(f"En la escena, {escena}.")
        if r in ("hopper", "walker") and not curva:
            e["pie"] += " El episodio termina cuando el robot se inclina o baja demasiado."
        if r == "ant":           # la recompensa de Ant-v5 resta 0.5·|a|² por paso; en Hopper y Walker ese descuento es despreciable
            e["pie"] += " El puntaje de Ant descuenta el gasto de los motores: " + ("al final es unos 7 m menor" if curva else "es entre 6 y 9 m menor") + " que la distancia que se ve en la pista."
        self.escenas.append(dict(robot=r, **e))


def aprende(P, rb):
    r, u = rb["id"], rb["div"]; carpeta = f"F0_casos_{r}"
    A = P.X[(carpeta, "caso1")]; cur = P.C[(carpeta, "caso1")]
    if not A:
        return
    A = {s: v for s, v in A.items() if s in cur and max(cur[s]) >= 1000}
    gens = GENS[r]; ref = {g: float(np.mean([cur[z][g] for z in A])) for g in gens if g > 0}; m = float(np.mean(list(A.values())))
    s = min(sorted(A), key=lambda z: abs(A[z] / m - 1) + sum(abs(cur[z][g] / v - 1) for g, v in ref.items()))
    pistas = [P.pista(rb, "aprende", i, f"Generación {g}", "gen:%.3f" % (i / (len(gens) - 1)), "xi", carpeta, "caso1", A, gen=g, semilla=s) for i, g in enumerate(gens)]
    xs = [g for g in sorted(cur[s]) if all(g in cur[z] for z in A) and g <= 1000]
    M = np.array([[cur[z][g] / u for g in xs] for z in sorted(A)])
    P.agregar(rb, pregunta="aprende", titulo="¿Cómo aprende a moverse?" if r != "idp" else "¿Cómo aprende a equilibrarse?",
              contexto=f"NEAT con los 11 operadores por igual (1/11) · {len(A)} corridas",
              texto=["Nadie le enseña el movimiento. En cada generación se prueban 150 redes de neuronas y las mejores dejan hijos, a los que uno de los 11 operadores les cambia algo: un peso, una conexión, una neurona.",
                     f"Se ve una misma corrida en {CUANTAS[len(gens)]} momentos, siempre con la mejor red encontrada hasta ahí." + (" Cada robot queda detenido donde termina su episodio: cuando se inclina o baja demasiado, o a los 8 s." if r in ("hopper", "walker") else "")],
              pistas=pistas,
              grafico=dict(tipo="curva", titulo=frase(rb["medida"]), x=xs, media=[round(float(v), 3) for v in M.mean(0)], lo=[round(float(v), 3) for v in np.percentile(M, 25, axis=0)],
                           hi=[round(float(v), 3) for v in np.percentile(M, 75, axis=0)], marcas=gens),
              lectura=f"En promedio sube de {num(M.mean(0)[0] * u, u)} {rb['unidad']} en la generación {xs[0]} a {num(M.mean(0)[-1] * u, u)} {rb['unidad']} en la {xs[-1]}.", comparaciones=[],
              pie=f"Las neuronas se comunican con impulsos (modelo de Izhikevich); buena parte de los hijos nace de cruzar dos redes. Curva: la mejor red de cada momento en 20 episodios nuevos, media de {len(A)} corridas; la banda es la mitad central (cluster xi). El punto de la generación 0 es sólo de la corrida que se ve (semilla {s}, la más cercana a la curva).")


def barras(rb, filas):
    u = rb["div"]
    return dict(tipo="barras", titulo=frase(rb["medida"]), series=[dict(nombre=n, color=c, media=round(float(np.mean(list(A.values()))) / u, 3), valores=[round(A[s] / u, 3) for s in sorted(A)]) for n, c, A in filas])


def amplios(P, rb):
    r = rb["id"]; f = f"F0_casos_{r}"
    a, b, c = (P.X[(f, z)] for z in ("caso1", "caso2v2", "ap_caso1"))
    com = sorted(set(a) & set(b) & set(c) & set(range(101, 111)))
    if len(com) < 5:
        return
    a, b, c = ({s: A[s] for s in com} for A in (a, b, c))
    ba, ca, cb = razon(b, a), razon(c, a), razon(c, b)
    al = [(f"C3P150_{r}", f"alea{k}__fija") for k in range(1, 6)]; azar = min((z for q in al if (z := razon({**P.M[q], **P.X[q]}, P.X[(f, "caso2v2")]))), key=lambda z: z["r"], default=None)      # la peor de las mezclas al azar, fija (repartidas entre xi y mullo)
    med = [float(np.mean(list(A.values()))) for A in (a, b, c)]; dif = round(100 * (max(med) / min(med) - 1))
    if {x["veredicto"] for x in (ba, ca, cb)} == {"empate"}:
        lect = f"No se ve que importe: hay un {dif} % entre la mejor y la peor, dentro del ruido."
    else:
        orden = [("la uniforme", med[0]), ("la afinada", med[1]), ("el AOS sin estado", med[2])]; mejor, peor = max(orden, key=lambda x: x[1])[0], min(orden, key=lambda x: x[1])[0]
        lect = f"Importa {'poco' if dif < 15 else 'bastante'}: {mejor} rinde un {dif} % más que {peor}."
        if dif < 15 and peor == "la uniforme" and azar and azar["veredicto"] == "menos" and azar["r"] < 0.8:      # estas tres se parecen, pero no cualquier mezcla sirve
            lect = f"Entre la uniforme y {mejor} importa poco: un {dif} %. Una mezcla al azar sí puede rendir mucho menos: la peor de cinco da el {100 * azar['r']:.0f} % de la afinada."
    if cb["veredicto"] == ca["veredicto"] == "empate":
        lect += " El AOS sin estado no se distingue de ninguna de las otras dos."
    elif cb["veredicto"] == "empate":
        lect += " El AOS sin estado supera a la uniforme y no se distingue de la afinada, sin afinar antes la mezcla." if ca["veredicto"] == "más" else " El AOS sin estado rinde menos que la uniforme."
    else:
        lect += f" El AOS sin estado rinde {cb['veredicto']} que la afinada."
    P.agregar(rb, pregunta="amplios", titulo="¿Importa la mezcla con recursos amplios?", contexto=f"150 redes · 1000 generaciones · {len(com)} corridas por barra",
              texto=["La mezcla es la probabilidad de usar cada operador. Se comparan tres: todos por igual (1/11), afinada antes con Optuna, y ajustada durante la corrida por un AOS sin estado (selección adaptativa de operadores que sólo mira lo que rinde cada uno)."],
              pistas=[P.pista(rb, "amplios", i, n, col, "xi", f, z, A) for i, (n, col, z, A) in enumerate((("Uniforme", GRIS, "caso1", a), ("Afinada", AZUL, "caso2v2", b), ("AOS sin estado", NARANJO, "ap_caso1", c)))],
              grafico=barras(rb, [("Uniforme (1/11)", GRIS, a), ("Afinada con Optuna", AZUL, b), ("AOS sin estado (AP)", NARANJO, c)]),
              lectura=lect, comparaciones=[dict(texto="AOS sin estado vs uniforme", **ca), dict(texto="AOS sin estado vs afinada", **cb), dict(texto="afinada vs uniforme", **ba)],
              pie=f"Cada punto es una corrida, medida en 100 episodios nuevos (cluster xi, semillas {com[0]}–{com[-1]}). La afinada es la que más rindió de 30 mezclas que probó Optuna. El AOS sin estado es AP (adaptive pursuit): no mira cómo va la búsqueda. Parte de 1/11.",
              aviso="" if len(com) == 10 else f"En curso: {len(com)} de 10 corridas")


def limitados(P, rb):
    r, u, un = rb["id"], rb["div"], rb["unidad"]; f = f"F1N_{r}"
    a, b, c = (P.X[(f, z)] for z in ("uni__fija", "opt__fija", "uni__ap"))
    if not a or not c:
        return
    com = sorted(set(a) & set(c) & (set(b) if b else set(a)))
    a, b, c = ({s: A[s] for s in com if s in A} for A in (a, b, c))
    ca, cb, ba = razon(c, a), razon(c, b) if b else None, razon(b, a) if b else None
    filas = [("Uniforme", GRIS, "uni__fija", a)] + ([("Afinada", AZUL, "opt__fija", b)] if b else []) + [("AOS sin estado", NARANJO, "uni__ap", c)]
    med = {n: num(float(np.mean(list(A.values()))), u) for n, _, _, A in filas}
    texto = ["Lo limitado es la población: 20 redes por generación en vez de 150. Con más generaciones, el total de evaluaciones es el mismo."]
    comp = []; aviso = ""
    if ca is None:
        lect = f"Todavía no se puede concluir nada: van {len(com)} de 10 corridas."; aviso = f"En curso: {len(com)} de 10 corridas"
        texto.append(f"Hasta ahora la uniforme va en {med['Uniforme']} {un} y el AOS sin estado en {med['AOS sin estado']} {un}. La mezcla afinada para 20 redes todavía se está buscando.")
    elif b:
        texto.append("La mezcla se afinó de nuevo para 20 redes.")
        comp = [dict(texto="AOS sin estado vs uniforme", **ca), dict(texto="AOS sin estado vs afinada", **cb), dict(texto="afinada vs uniforme", **ba)]
        if ba["veredicto"] == "más" and ca["veredicto"] == "más" and cb["veredicto"] == "empate":
            v = ba["r"]; veces = "casi duplica a" if 1.8 <= v < 2 else "duplica a" if 2 <= v < 2.3 else f"rinde {v:.1f} veces lo de"
            lect = f"Aquí la mezcla importa mucho: la afinada {veces} la uniforme, y el AOS sin estado llega a ese nivel sin afinarla antes."
        elif {x["veredicto"] for x in (ca, cb, ba)} == {"empate"}:
            lect = "Con estas corridas ninguna se separa con claridad de las otras."
        else:
            lect = "El AOS sin estado " + ("no se distingue de" if cb["veredicto"] == "empate" else f"rinde {cb['veredicto']} que") + " la afinada" + (" ni de" if cb["veredicto"] == ca["veredicto"] == "empate" else " y " + ("no se distingue de" if ca["veredicto"] == "empate" else f"rinde {ca['veredicto']} que")) + " la uniforme."
    else:
        texto.append("Con 20 redes, la uniforme fue la mejor de las 30 mezclas que probó Optuna: por eso hace también de afinada." if r == "walker" else "La mezcla afinada para 20 redes todavía se está buscando.")
        comp = [dict(texto="AOS sin estado vs uniforme", **ca)]
        lect = {"menos": "Aquí el AOS sin estado pierde: se aleja de una mezcla que ya era buena.", "más": "El AOS sin estado supera a la uniforme.", "empate": "El AOS sin estado no se distingue de la uniforme."}[ca["veredicto"]]
    barra = {"Uniforme": "Uniforme (1/11)" + (" = afinada" if r == "walker" and not b else ""), "Afinada": "Afinada con Optuna", "AOS sin estado": "AOS sin estado (AP)"}
    P.agregar(rb, pregunta="limitados", titulo="¿Importa la mezcla con recursos limitados?", contexto=f"20 redes · 7500 generaciones · {len(com)} corridas por barra", texto=texto,
              pistas=[P.pista(rb, "limitados", i, n, col, "xi", f, z, A) for i, (n, col, z, A) in enumerate(filas)],
              grafico=barras(rb, [(barra[n], col, A) for n, col, _, A in filas]), lectura=lect, comparaciones=comp,
              pie=f"Cada punto es una corrida, medida en 100 episodios nuevos (cluster xi, semillas {com[0]}–{com[-1]}). El AOS sin estado es AP (adaptive pursuit) y parte de 1/11. La misma mezcla da números algo distintos en otras tandas: sólo se comparan corridas de la misma tanda.", aviso=aviso)


def mala(P, rb):
    r, u = rb["id"], rb["div"]
    if r == "ant":        # Ant sólo tiene completo el camino de recursos amplios
        fija, ap, ctx = [(f"C3P150_{r}", f"alea{k}__fija") for k in range(1, 6)], [(f"C3P150_{r}", f"alea{k}__ap") for k in range(1, 6)], "150 redes · 1000 generaciones"
        ref, refn = P.X[(f"F0_casos_{r}", "caso2v2")], "afinada"
    else:
        fija, ap, ctx = [(f"C3P20_{r}", f"alea{k}__fija") for k in range(1, 6)], [(f"F1N_{r}", f"a{k}__ap") for k in range(1, 6)], "20 redes · 7500 generaciones"
        ref, refn = (P.X[(f"F1N_{r}", "opt__fija")], "afinada") if r != "walker" else (P.X[(f"F1N_{r}", "uni__fija")], "uniforme (= afinada)")
    F, A = [P.X[z] for z in fija], [P.X[z] for z in ap]
    com = sorted(set.intersection(*[set(x) for x in F + A + [ref]]))
    if len(com) < 5:
        return
    F, A, ref = [{s: x[s] for s in com} for x in F], [{s: x[s] for s in com} for x in A], {s: ref[s] for s in com}
    mf, ma, mr = [float(np.mean(list(x.values()))) for x in F], [float(np.mean(list(x.values()))) for x in A], float(np.mean(list(ref.values())))
    k = int(np.argmin(mf)); todas = lambda L: {(i, s): v for i, x in enumerate(L) for s, v in x.items()}  # noqa: E731
    junto, nivel = razon(todas(A), todas(F)), razon(por_semilla(todas(A)), ref)
    cada = [razon(a, f) for a, f in zip(A, F)]; suben = [i for i in range(5) if cada[i]["veredicto"] == "más"]; bajan = [i for i in range(5) if cada[i]["veredicto"] == "menos"]; otras = [i for i in range(5) if i not in suben + bajan]
    peores = suben and set(suben) == set(sorted(range(5), key=lambda i: mf[i])[:len(suben)]); corta = refn.split(" (")[0]
    if len(suben) == 5:
        lect = "El AOS sin estado rescata las cinco" + (f": todas terminan cerca de la {corta}." if nivel["veredicto"] == "empate" else ", pero quedan bajo la afinada.")
    elif not suben and not bajan:
        lect = "Con el AOS sin estado ninguna de las cinco mejora con claridad" + (f", y todas quedan bajo la {corta}." if nivel["veredicto"] == "menos" and max(ma) < mr else ".")
    elif suben and not bajan and peores:
        lect = f"Con el AOS sin estado {'sube la peor' if len(suben) == 1 else 'suben las ' + CUANTAS[len(suben)] + ' peores'}" + (f" y las otras {CUANTAS[len(otras)]} bajan algo" if all(cada[i]["r"] < 1 for i in otras) else "") + ". En conjunto " + (
            "no hay diferencia clara." if junto["veredicto"] == "empate" else f"rinde {junto['veredicto']} que dejar la mezcla fija.")
    elif suben == [k] and bajan == [int(np.argmax(mf))] and junto["veredicto"] == "empate":
        lect = "Con el AOS sin estado sube la peor mezcla y baja la mejor. En conjunto no hay diferencia clara."
    else:
        lect = "En conjunto " + ("no hay diferencia clara." if junto["veredicto"] == "empate" else f"el AOS sin estado rinde {junto['veredicto']} que dejar la mezcla fija.")
    otra = {i: P.M[(f"F2P20_{r}", f"fija_a{i + 1}")] for i in suben if r != "ant"}; otra = {i: float(np.mean(list(x.values()))) for i, x in otra.items() if len(x) >= 10}      # las mismas mezclas fijas, repetidas en mullo con otras diez semillas
    azar = sorted((i for i, m in otra.items() if m > 1.25 * mf[i] and m - mf[i] > 0.05 * mr), key=lambda i: otra[i] / mf[i], reverse=True)
    if azar:
        i = azar[0]; lect += f" Parte es azar: la aleatoria {i + 1} fija, repetida con otras diez semillas, dio {num(otra[i], u)} {rb['unidad']} en vez de {num(mf[i], u)}."
    comp = [dict(texto="fija, las cinco", **junto), dict(texto=f"fija, aleatoria {k + 1}", **cada[k])]
    comp += [dict(texto=f"fija, aleatoria {i + 1}", **cada[i]) for i in bajan if i != k] or [dict(texto=f"{corta}, las cinco", **nivel)]
    P.agregar(rb, pregunta="mala", titulo="¿Y si la mezcla se elige al azar?", contexto=f"{ctx} · {len(com)} corridas por punto",
              texto=["Se sortean cinco mezclas de operadores. Cada una se prueba de dos formas: fija hasta el final, y con el AOS sin estado, que puede cambiarla desde ahí.",
                     *(["En Ant esto se hizo con 150 redes; en los otros robots, con 20."] if r == "ant" else [])], escena=f"la peor de las cinco (aleatoria {k + 1})",
              pistas=[P.pista(rb, "mala", 0, "Fija", GRIS, "xi", *fija[k], F[k]), P.pista(rb, "mala", 1, "AOS sin estado", NARANJO, "xi", *ap[k], A[k])],
              grafico=dict(tipo="puntos", titulo=frase(rb["medida"]), series=[dict(nombre="fija", color=GRIS), dict(nombre="AOS sin estado (AP)", color=NARANJO)],
                           filas=[dict(nombre=f"Aleatoria {i + 1}", valores=[round(mf[i] / u, 2), round(ma[i] / u, 2)], elegida=i == k) for i in range(5)],
                           referencia=dict(nombre=refn, valor=round(mr / u, 2))),
              lectura=lect, comparan="AOS sin estado comparado con:", comparaciones=comp,
              pie=f"Cada punto es la media de {len(com)} corridas, medidas en 100 episodios nuevos (cluster xi, semillas {com[0]}–{com[-1]}). El AOS sin estado es AP (adaptive pursuit)."
                  + ("" if len(suben) == 5 else " Los intervalos no están corregidos por comparar cinco mezclas a la vez."),
              aviso="" if len(com) == 10 else f"En curso: {len(com)} de 10 corridas")


TRABAJO = os.path.join(AQUI, "..", "..", "neat-snn", "logs", "trabajo")      # las corridas de las 10 peores mezclas no están en datos_tesis: hay copias de sus redes aquí
CARPETA_P10 = {"fija": "AR_P10_{r}_{r}", "ap": "AR_P10ap_{r}_{r}", "rlqn": "AR_P10rlqn_{r}_{r}", "optuna": "AR_P10ref_{r}_{r}"}


def corrida_p10(rb, brazo, mezcla, semilla):
    """(máquina, carpeta relativa a runs_cluster, carpeta de este computador) de una corrida de las 10 peores mezclas, o None si no hay copia de su red."""
    r = rb["id"]; rel = f"{CARPETA_P10[brazo].format(r=r)}/{rb['env']}/{mezcla + '__' if mezcla else ''}{brazo}/s{semilla}"
    for host, base in (("mullo", os.path.join(TRABAJO, "entradas", "replica", "traidas", "mullo")), ("xi", os.path.join(TRABAJO, "p10_xi", r))):
        if os.path.exists(os.path.join(base, rel, "best_genome.txt")):
            return host, rel, os.path.join(base, rel)


def peores(P, rb):
    """Las 10 peores de las cien mezclas al azar (docs/metodologia-aos.md, secciones 34, 35 y 58): los mismos números que la pestaña Tesis, con sus mismas cuentas (tools/tesis/banco.py)."""
    if rb["id"] == "ant":
        return
    sys.path.insert(0, os.path.join(AQUI, "tesis")); import banco, numeros_con_estado as q10  # noqa: E401,E402
    r, u, un = rb["id"], rb["div"], rb["unidad"]; N = banco.Banco(); T = q10._brazo
    E = {b: {(str(x.mezcla), int(x.semilla)): float(x.examen) for m, g in T(N, r, b).groupby("mezcla") for x in (g if m == "" else g.head(5)).itertuples()} for b in ("fija", "uniforme", "ap", "rlqn", "optuna")}
    con = len(E["rlqn"]) >= 50; alta, corta = ("optuna", "afinada") if r != "walker" else ("uniforme", "uniforme")      # en Walker2d Optuna eligió la uniforme
    por = lambda b: {m: np.array([v for (z, _), v in sorted(E[b].items()) if z == m]) for m in {z for z, _ in E[b]}}  # noqa: E731
    def ver(x): x = tuple(round(float(v), 2) for v in x); return dict(r=x[0], lo=x[1], hi=x[2], n=50, veredicto="más" if x[1] > 1 else "menos" if x[2] < 1 else "empate")  # noqa: E704
    am = ver(banco.razon(por("ap"), por("fija"))); CON, SIN = "AOS con estado (Q-learning)", "AOS sin estado"
    v = lambda b: f"{np.mean(list(E[b].values())):.1f}"; comp = [dict(texto=f"{SIN} vs mezcla mala", **am)]  # noqa: E731
    if con:
        Q = por("rlqn")
        def regla(b, pide=97.5):      # qué deja escribir la regla (docs/metodologia-aos.md, 58 y 62.9): «más» pide 97.5 %, y 99 % contra la uniforme; «menos» e «igual», 95 %
            lo, hi = banco.razon(Q, por(b))[1:]
            return "más" if banco.razon(Q, por(b), pide)[1] > 1 else "menos" if hi < 1 else "igual" if lo >= 0.9 and hi <= 1.1 else "arriba" if lo > 1 else "no se sabe"
        qm, qa, qu = regla("fija"), regla("ap"), regla("uniforme", 99) if alta == "uniforme" else "no toca"
        comp = [dict(dict(texto=f"{CON} vs {t}", **ver(banco.razon(Q, por(b)))), veredicto=q if q in ("más", "menos") else "empate") for t, b, q in (("mezcla mala", "fija", qm), (SIN, "ap", qa))] + comp
        seguro = "pero no con la seguridad que se pidió antes de ver el resultado (97.5 %)."; bajo = " y ".join(t for t, q in (("que la uniforme", qu), ("que el que no lo mira", qa)) if q == "menos")
        lect = f"El {CON} llega a {v('rlqn')} {un} y el {SIN} a {v('ap')}, contra {v('fija')} de la mezcla mala. La {corta} da {v(alta)}." + (f" El que mira el estado rinde menos {bajo}." if bajo else "")      # si queda abajo de alguien, eso va primero
        lect += "" if qm == "más" else (" Queda" if bajo else " El que mira el estado queda") + f" arriba de la mezcla mala, {seguro}" if qm == "arriba" else f" No se demostró que {'' if bajo else 'el que mira el estado '}proteja de la mezcla mala."
        lect += {"más": " En esta primera prueba, el que mira el estado rinde más que el que no lo mira.", "arriba": f" El que mira el estado queda arriba del que no lo mira, {seguro}", "igual": " El que mira el estado y el que no lo mira dan lo mismo.", "menos": ""}.get(qa, " No se puede decir si rinde más el que mira el estado o el que no.")
        lect += {"más": " También rinde más que la uniforme.", "igual": " Da lo mismo que la uniforme.", "no toca": ""}.get(qu, " No se demostró que rinda más que la uniforme.") if qa == "más" else ""      # ninguna ventaja sobre el AOS sin estado va sola
    else:
        lect = f"El {SIN} llega a {v('ap')} {un}, contra {v('fija')} de la mezcla mala. La {corta} da {v(alta)}. Falta el AOS con estado (Q-learning): llega el 27 de diciembre."
    filas = [("Mezcla mala", GRIS, "fija"), (SIN, NARANJO, "ap")] + ([(CON, VERDE, "rlqn")] if con else []) + ([("Afinada con Optuna", AZUL, "optuna")] if alta == "optuna" else [])
    pistas = []
    for i, (n, col, b) in enumerate(filas):
        m = float(np.mean(list(E[b].values()))); m, s = min((k for k in E[b] if corrida_p10(rb, b, *k)), key=lambda k: (abs(E[b][k] - m), k)); host, rel, de = corrida_p10(rb, b, m, s); a = os.path.join(P.salida, "corridas", host, rel); os.makedirs(a, exist_ok=True)
        for f in ("best_genome.txt", "generalization.txt"):
            shutil.copyfile(os.path.join(de, f), os.path.join(a, f))
        cfg = os.path.join(de, "config.txt")
        if os.path.exists(cfg):
            shutil.copyfile(cfg, os.path.join(a, "config.txt"))
        else:                    # del Q-learning en el doble péndulo sólo hay copia de la red y del examen: su configuración es la de AP con la misma mezcla y la misma semilla, salvo quién elige
            t = open(os.path.join(corrida_p10(rb, "ap", m, s)[2], "config.txt")).read().replace("selector=ap", "selector=static").rstrip("\n")
            open(os.path.join(a, "config.txt"), "w").write(t + f"\npolicy=data/politica/rl/qn_{r}.txt\nnota=escrito por evoviz_historia.py a partir de la corrida de AP con la misma mezcla y semilla\n")
        x = [float(l.split("=")[1]) for l in open(os.path.join(a, "generalization.txt")) if l.startswith("test_mean=")][0]
        pistas.append(dict(nombre=n, color=col, corrida=f"corridas/{host}/{rel}", genoma="best_genome.txt", gen=-1, semilla=s, examen=x, maquina=host, tray=f"tray/{r}_peores_{i}.bin"))
    barra = [(n if b != "ap" else f"{SIN} (AP)", col, {i: v * u for i, v in enumerate(E[b].values())}) for n, col, b in filas] + ([("Uniforme = afinada", AZUL, {i: v * u for i, v in enumerate(E["uniforme"].values())})] if alta == "uniforme" else [])
    P.agregar(rb, pregunta="peores", titulo="¿Quién recupera las 10 peores mezclas?", contexto="20 redes · 7500 generaciones · 50 corridas por barra" + (" (40 con la afinada)" if alta == "optuna" else ""),
              texto=["Se sortearon cien mezclas de operadores y se tomaron las 10 peores de este robot. " + ("Cada una se corre de tres formas: fija hasta el final, con el AOS sin estado (AP) y con el AOS con estado (Q-learning tabular)." if con else "Cada una se corre de dos formas: fija hasta el final y con el AOS sin estado (AP)."),
                     f"El {CON} se entrenó antes con {GASTO_Q.get(r) or q10.entrenado(N, r)} medias corridas de este robot. Optuna gastó 90. El AOS sin estado no necesita ninguna." + (" En Walker2d la mezcla que eligió Optuna es la uniforme." if r == "walker" else "") if con else "En Walker2d la mezcla que eligió Optuna es la uniforme."],
              pistas=pistas, grafico=barras(rb, barra), lectura=lect, comparaciones=comp, aviso="" if con else "Falta el AOS con estado (Q-learning)",
              pie="Cada punto es una corrida, medida en 100 episodios nuevos: 10 mezclas con 5 semillas cada una. La mezcla mala es la cota de abajo y la " + ("afinada" if alta == "optuna" else "uniforme") + ", la de arriba. Son los números de la pestaña Tesis.")


def traer(pedidos, destino, hosts, sin_red):
    """Copia los archivos pedidos desde datos_tesis y, los que no estén ahí (los puntos de control), por ssh; éstos se recortan al mejor genoma."""
    por = collections.defaultdict(set)
    for h, rel, fs in pedidos:
        for a in fs:
            por[h].add(f"{rel}/{a}")
    for h, lista in por.items():
        for x in lista:
            de, a = os.path.join(CORRIDAS, h, x), os.path.join(destino, h, x)
            if os.path.exists(de) and not os.path.exists(a):
                os.makedirs(os.path.dirname(a), exist_ok=True); shutil.copyfile(de, a)
        falta = sorted(x for x in lista if not os.path.exists(os.path.join(destino, h, x)))
        print(f"{h}: {len(lista)} archivos, faltan {len(falta)}")
        if not falta:
            continue
        if sin_red:
            sys.exit("Faltan archivos que sólo están en " + h + ": volver a correr sin --sin-red\n" + "\n".join(falta))
        r = subprocess.run(["ssh", "-o", "ConnectTimeout=20", hosts[h], "tar czf - -C ~/aoSNN/neat-snn/runs_cluster -T -"], input="\n".join(falta).encode(), capture_output=True, check=True, timeout=600)
        with tarfile.open(fileobj=io.BytesIO(r.stdout), mode="r:gz") as t:
            for m in t.getmembers():
                if not m.isfile() or m.name.startswith("/") or ".." in m.name:
                    continue
                dst = os.path.join(destino, h, m.name); os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst + ".bajada", "wb") as f:
                    shutil.copyfileobj(t.extractfile(m), f)
                if "/ckpt/" in m.name:
                    light_checkpoint(dst + ".bajada", dst, 1); os.remove(dst + ".bajada")
                else:
                    os.replace(dst + ".bajada", dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xi", default="xi"); ap.add_argument("--mullo", default="mullo")
    ap.add_argument("--salida", default=os.path.join(AQUI, "..", "historia")); ap.add_argument("--sin-red", action="store_true", help="no conectarse a los clusters aunque falte un punto de control")
    a = ap.parse_args(); out = os.path.abspath(a.salida); os.makedirs(out, exist_ok=True); rs = [r["id"] for r in ROBOTS]
    X, C = leer("xi", [f"{p}_{r}" for r in rs for p in ("F0_casos", "F1N", "C3P20", "C3P150")])
    M, _ = leer("mullo", [f"{p}_{r}" for r in rs if r != "ant" for p in ("F2P20", "F1P20", "C3P150")])
    P = Paquete(X, M, C); P.salida = out
    for rb in ROBOTS:
        for f in (aprende, amplios, limitados, mala, peores):
            f(P, rb)
    traer(P.pedidos, os.path.join(out, "corridas"), {"xi": a.xi, "mullo": a.mullo}, a.sin_red)
    # la configuración de cada corrida debe ser la que dice la escena: robot, población, generaciones y quién elige la mezcla
    malas = []; env = {r["id"]: r["env"] for r in ROBOTS}
    for e in P.escenas:
        for p in e["pistas"]:
            c = read_config(os.path.join(out, p["corrida"], "config.txt")); brazo = p["corrida"].split("/")[-2]; chica = e["contexto"].startswith("20 ")
            elige = "Q-learning" if "/rl/q" in c.get("policy", "") else c.get("selector"); debe = "Q-learning" if brazo.endswith("__rlqn") else "ap" if brazo.startswith("ap_") or brazo.endswith("__ap") else "static"
            for que, hay, quiero in (("env", c.get("env"), env[e["robot"]]), ("población", c.get("pop_size"), "20" if chica else "150"), ("generaciones", c.get("generations"), "7500" if chica else "1000"),
                                     ("semilla", c.get("seed"), str(p["semilla"])), ("selector", elige, debe)):
                if hay != quiero:
                    malas.append(f"{e['robot']}/{e['pregunta']}: {p['corrida']}: {que} = {hay}, se esperaba {quiero}")
            ex = [float(l.split("=")[1]) for l in open(os.path.join(out, p["corrida"], "generalization.txt")) if l.startswith("test_mean=")]
            if not ex or abs(ex[0] - p["examen"]) > 1e-6:
                malas.append(f"{e['robot']}/{e['pregunta']}: {p['corrida']}: el examen no coincide")
    if malas:
        sys.exit("CONFIGURACIÓN INESPERADA\n" + "\n".join(malas))
    J = dict(version=1, fecha=time.strftime("%Y-%m-%d %H:%M"), preguntas=PREGUNTAS, robots=[{k: v for k, v in r.items() if k != "verbo"} for r in ROBOTS], escenas=P.escenas)
    with open(os.path.join(out, "historia.json"), "w") as f:
        json.dump(J, f, ensure_ascii=False, indent=1)
    for e in P.escenas:
        print(f"\n[{e['robot']} · {e['pregunta']}] {e['titulo']}  ({e['contexto']}) {e.get('aviso', '')}")
        for t in e["texto"]:
            print("   " + t)
        print("   >> " + e["lectura"])
        for c in e["comparaciones"]:
            print(f"      {c['texto']:26} ×{c['r']:.2f} [{c['lo']:.2f}, {c['hi']:.2f}] n{c['n']}  {c['veredicto']}")
        print("   " + e["pie"])
        print("   pistas: " + ", ".join(f"{p['nombre']} (s{p['semilla']}, {p['examen'] / next(r['div'] for r in ROBOTS if r['id'] == e['robot']):.1f})" for p in e["pistas"]))


if __name__ == "__main__":
    main()
