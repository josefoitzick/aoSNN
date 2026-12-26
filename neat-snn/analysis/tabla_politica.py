#!/usr/bin/env python3
"""Archivos --policy del AOS con estado de tabla (docs/metodologia-aos.md, sección 37) para partir de cualquier mezcla.

  python3 analysis/tabla_politica.py <nombre> <n1 n2 c1 c2 c3> <mezcla> [<mezcla> ...]
     p. ej.  python3 analysis/tabla_politica.py mano 10210 uniforme alea1 m001
Las cinco cifras son la respuesta en cada casilla (0 borrar, 1 parejo, 2 agregar): neuronas en su tamaño, neuronas crecidas, conexiones pocas, normales y muchas.
Escribe data/politica/<nombre>/<mezcla>.txt e imprime, por mezcla, las opciones del programa (parte con el reparto de la casilla inicial). Mezclas: uniforme, alea1..5, m001..m100.

  python3 analysis/tabla_politica.py rescate <mezcla> [<mezcla> ...]          tabla de rescate (cuaderno, 23 dic 2026): si la red está dañada, la mitad de los hijos la repara
     inflada (más de 1.5 veces las neuronas iniciales): borrar neuronas; pelada (menos de 2/3 de las conexiones): agregar conexiones; sobrecargada (más de 1.5): borrar conexiones;
     inflada y pelada a la vez: un cuarto y un cuarto. En forma: la mezcla con agregar y borrar parejos (1 a 3 si las neuronas pasaron de 1.05). Escribe data/politica/rescate/<mezcla>.txt

  python3 analysis/tabla_politica.py malconf          el AOS con estado que aprende solo en otras dos malas configuraciones (metodología, sección 39): NEAT sin operadores que borren y red inicial rala.
     Escribe data/ciclo/MALCONF.txt y, como registro, las tablas escritas a mano que iban antes en ese lugar (data/politica/malconf/)

  python3 analysis/tabla_politica.py rival            el rival sin estado: mezclas fijas que siempre empujan hacia la red inicial («cuidar» y «reparar»). Escribe data/ciclo/PILe_idp.txt, PILe.txt y reparar/H6_*.txt
  python3 analysis/tabla_politica.py congelar         el rival más simple: la misma mezcla sin los cinco operadores que cambian la estructura («congelar»). Escribe data/ciclo/PILg_idp.txt y PILg.txt
  python3 analysis/tabla_politica.py mantiene         segunda versión del AOS con estado simple: llevar la red al tamaño pedido. Escribe data/ciclo/PILm_idp.txt y PILm.txt
  python3 analysis/tabla_politica.py qtabular         el mismo AOS con estado, pero aprendiendo con Q-learning tabular en vez de la tabla de efectos («aprendeq»). Escribe data/ciclo/PILh_idp.txt y PILh.txt
"""
import os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PARTE = {0: .25, 1: .5, 2: .75}


def mezcla(n):
    if n == "uniforme": return [1 / 11] * 11
    if n.startswith("alea"): return [float(x) for x in open(f"data/rates/aleatoria_{n[4:]}.txt").read().replace("\n", "").split(",")]
    return next([float(x) for x in l.split()[1].split(",")] for l in open("data/rates/azar100.txt") if l.split()[:1] == [n])


def reparte(p, n, c):
    """La mezcla p con el reparto de la respuesta n en neuronas (operadores 3 y 10) y c en conexiones (2 y 9). El resto no se toca."""
    q = list(p)
    for a, b, k in ((3, 10, n), (2, 9, c)): q[a], q[b] = PARTE[k] * (p[a] + p[b]), (1 - PARTE[k]) * (p[a] + p[b])
    q = [max(.005, x) for x in q]; return [x / sum(q) for x in q]


def politica(t, p):
    """Texto del archivo --policy: 9 mezclas (respuesta de neuronas × respuesta de conexiones) y 2 × 3 casillas."""
    A = ["m " + " ".join(f"{x:.6f}" for x in reparte(p, n, c)) for n in range(3) for c in range(3)]
    Q = [" ".join("1" if k == 3 * t[i] + t[2 + j] else "0" for k in range(9)) for i in range(2) for j in range(3)]
    return "\n".join(["politica 1", "escala 1 H 4 piso 0.005 paso 1 temp 0 eps 0 directa 0", "vars 2 3 5", "acciones 9", *A, "tabla 1 1.05 2 0.66667 1.5", *Q, "end"]) + "\n"


def repara(p, n, c):
    """Mezcla de la tabla de rescate en la casilla (n, c): n = neuronas en su tamaño, crecidas o infladas; c = conexiones pocas, normales o muchas."""
    q = reparte(p, 1 if n == 0 else 0, 1); d = {}
    if n == 2 and c == 0: d = {10: .25, 2: .25}
    elif n == 2: d = {10: .5}
    elif c == 0: d = {2: .5}
    elif c == 2: d = {9: .5}
    if not d: return q
    q = [0 if i in (2, 3, 9, 10) else x for i, x in enumerate(q)]; r = (1 - sum(d.values()) - .005 * (4 - len(d))) / sum(q)
    return [d.get(i, .005) if i in (2, 3, 9, 10) else x * r for i, x in enumerate(q)]


def politica_rescate(p):
    A = ["m " + " ".join(f"{x:.6f}" for x in repara(p, n, c)) for n in range(3) for c in range(3)]
    return "\n".join(["politica 1", "escala 1 H 4 piso 0.005 paso 1 temp 0 eps 0 directa 0", "vars 2 3 5", "acciones 9", *A, "tabla 2 1.05 1.5 2 0.66667 1.5", *[" ".join("1" if k == i else "0" for k in range(9)) for i in range(9)], "end"]) + "\n"


def opciones(nombre, t, m):
    p = mezcla(m); f = f"data/politica/{nombre}/{m}.txt"; os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w").write(politica(t, p))
    return f"--selector static --probs {','.join(f'{x:.6f}' for x in reparte(p, t[0], t[3]))} --policy {f} --op-mask"


# ---- el AOS con estado simple que se usa en las secciones 35 y 36 y su gemela sin estado: se eligen una vez, en data/politica/elegida.txt
#   línea 1: «aprende» (--selector forma, binario R3), «mantiene» (su segunda versión, binario R6), «rescate», «termostato» o «tabla <5 cifras>»
#   línea 2 (sin ella la versión todavía no está decidida): «pendiente», si el piloto ya eligió la versión y falta elegir su gemela, o la gemela: «equilibrada», «reparar», «cuidar», «congelar» o «fija <cifra de neuronas><cifra de conexiones>»
def elegida():
    f = "data/politica/elegida.txt"
    if not os.path.exists(f): sys.exit(f"falta {f}: todavía no se elige el AOS con estado simple (cuaderno, piloto)")
    L = [l.split() for l in open(f) if l.strip() and l[0] != "#"]; assert len(L) in (1, 2) and L[0][0] in ("aprende", "mantiene", "rescate", "termostato", "tabla") and (len(L) == 1 or L[1][0] in ("pendiente", "equilibrada", "reparar", "cuidar", "congelar", "fija")), L; return L


def simple(m):
    """Opciones del programa para el AOS con estado simple partiendo de la mezcla m (decide en cada sonda: va con te 75). Escribe el archivo de la política de esa mezcla."""
    e = elegida()[0]
    if e[0] in ("aprende", "mantiene"): return (APRENDE if e[0] == "aprende" else MANTIENE)(m)
    if e[0] == "termostato": return f"--selector static --probs @{m} --policy data/politica/tamano.txt --op-mask"
    if e[0] == "tabla": return opciones("simple", [int(x) for x in e[1]], m)
    f = f"data/politica/rescate/{m}.txt"; os.makedirs("data/politica/rescate", exist_ok=True); open(f, "w").write(politica_rescate(mezcla(m)))
    return f"--selector static --probs {','.join(f'{x:.6f}' for x in reparte(mezcla(m), 1, 1))} --policy {f} --op-mask"


APRENDE = lambda m: f"--selector forma --probs @{m} --op-mask"                              # noqa: E731  primera versión (fijada el 23 dic 2026, 02:58)
MANTIENE = lambda m: f"--selector forma --forma-modo mantiene --probs @{m} --op-mask"     # noqa: E731  segunda versión (cuaderno, 23 dic 2026, 05:16)


def binario(): return {"aprende": "# binario: build/neat_snn_R3\n", "mantiene": "# binario: build/neat_snn_R6\n"}.get(elegida()[0][0], "")


def gemela(m):
    """La gemela sin estado: la misma mezcla corregida una sola vez, al partir."""
    L = elegida(); p = mezcla(m)
    if len(L) < 2 or L[1][0] == "pendiente": sys.exit("falta la gemela sin estado en la segunda línea de data/politica/elegida.txt: se elige al leer el piloto entero")
    e = L[1]
    if e[0] == "congelar": q = congela(p)
    elif e[0] == "fija": q = reparte(p, int(e[1][0]), int(e[1][1]))
    elif e[0] == "reparar": q = repara(mezcla("uniforme"), 2, 0)
    elif e[0] == "cuidar": q = reparte(p, 0, 2)
    else: q = list(p); n, c = p[3] + p[10], p[2] + p[9]; q[3], q[10], q[2], q[9] = n / 3, 2 * n / 3, c / 2, c / 2      # equilibrada: un tercio agrega neuronas y dos tercios borran; conexiones, mitad y mitad
    return f"--selector static --probs {','.join(f'{x:.6f}' for x in q)} --op-mask"


# ---- otras malas configuraciones (sección 39): la misma tabla de rescate, sin afinar nada
CLASICO = [("perturb_w", "pesos frac=0.90 sigma=2"), ("reassign_w", "reasignar n=1"), ("add_conn", "mas_conex n=1"), ("add_node", "mas_neurona n=1"), ("toggle", "toggle n=1"), ("flip_polarity", "signo n=1"),
           ("neuron_type", "tipo n=1"), ("i_offset", "corriente n=1 sigma=1"), ("tau", "tau n=1 sigma=0.3")]        # los nueve que quedan al sacar borrar conexión y borrar neurona
ENTRADAS = {"idp": 18, "hopper": 22, "walker": 34}                       # red rala = una entrada conectada a todas las salidas: la completa tiene ENTRADAS veces sus conexiones


def sin_borrar(n, c):
    """Casilla (n, c) sin operadores que borren: si la red creció, deja de agregar neuronas; con pocas conexiones, la mitad de los hijos agrega una; con muchas, deja de agregarlas. En forma, la uniforme."""
    q = [1 / 9] * 9
    if n: q[3] = 0
    if c == 2: q[2] = 0
    if c == 0: q[2] = 0; s = sum(q); q = [x / s / 2 for x in q]; q[2] = .5
    return [x / sum(q) for x in q]


def malconf():
    if os.path.exists("data/ciclo/MALCONF.txt"): sys.exit("data/ciclo/MALCONF.txt ya existe y se corrigió a mano (dos versiones del AOS con estado, binario R6, el AOS sin estado aparte): esto escribiría el diseño viejo encima")
    os.makedirs("data/politica/malconf", exist_ok=True); eye = [" ".join("1" if k == i else "0" for k in range(9)) for i in range(9)]
    with open("data/portafolios/sin_borrar.txt", "w") as f: f.write("# Los operadores de siempre menos los dos que borran, como el NEAT original (que tampoco trae ninguno). Formato en include/neat/operators.hpp\n" + "".join(f"{a:14s} 1  {b}\n" for a, b in CLASICO))
    open("data/politica/malconf/sinborrar.txt", "w").write("\n".join(["politica 1", "escala 1 H 4 piso 0 paso 1 temp 0 eps 0 directa 0", "vars 2 3 5", "acciones 9", *["m " + " ".join(f"{x:.6f}" for x in sin_borrar(n, c)) for n in range(3) for c in range(3)], "tabla 2 1.05 1.5 2 0.66667 1.5", *eye, "end"]) + "\n")
    for r, k in ENTRADAS.items(): open(f"data/politica/malconf/rala_{r}.txt", "w").write(politica_rescate(mezcla("uniforme")).replace("2 0.66667 1.5", f"2 {k * 2 / 3:.4f} {k * 1.5:.4f}"))
    u9, n02 = ",".join(["0.111111"] * 9), [.81, .045, .06, .04, 0, .045, 0, 0, 0]; ap = "--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3 --probs"
    P, R = "--portfolio data/portafolios/sin_borrar.txt", "--init-conn 0"
    L = [f"sinborrar_uni | --selector static --probs {u9} {P}", f"sinborrar_neat2002 | --selector static --probs {','.join(map(str, n02))} {P}", f"sinborrar_ap | {ap} {u9} {P}", f"sinborrar_estado | --selector forma --probs {u9} {P} --op-mask",
         f"sinborrar_fija | --selector static --probs {','.join(['0' if i == 3 else '0.125' for i in range(9)])} {P} --op-mask",
         f"rala_uni | --selector static --probs @uniforme {R}", f"rala_neat2002 | --selector static --probs {','.join(map(str, n02 + [0, 0]))} {R}", f"rala_ap | {ap} @uniforme {R}", f"rala_fija | --selector static --probs {','.join(f'{x:.6f}' for x in reparte(mezcla('uniforme'), 0, 2))} {R} --op-mask",
         f"rala_estado | --selector forma --probs @uniforme {R} --op-mask",     # el mismo comando en todo: nada que adaptar a la configuración ni al robot
         f"sinborrar_congelar | --selector static --probs {','.join('0' if i in (2, 3, 4) else '0.166667' for i in range(9))} {P}", f"rala_congelar | --selector static --probs {','.join(f'{x:.6f}' for x in congela(mezcla('uniforme')))} {R}"]
    open("data/ciclo/MALCONF.txt", "w").write("""# Otras malas configuraciones (metodología, sección 39; cuaderno, 23 dic 2026): ¿el mismo AOS con estado también protege cuando lo mal puesto no es la mezcla?
# sinborrar = NEAT sin operadores que borren, como el original de 2002. rala = red inicial con una sola entrada conectada (FS-NEAT, Whiteson y otros 2005).
# uni = uniforme sobre los operadores que hay; neat2002 = las tasas que eligieron a mano los autores de NEAT; ap = AOS sin estado; estado = AOS con estado que aprende solo qué le hace cada operador a la red (cuaderno, 23 dic, 02:46), con el mismo comando siempre.
# fija = el rival sin estado: sin borrar, la uniforme sin «agregar neurona»; red rala, la uniforme que agrega 3 conexiones por cada una que borra y borra 3 neuronas por cada una que agrega.
# congelar = el rival más simple (agregado el 23 dic, 03:45, 0 corridas): la uniforme sin los operadores que cambian la estructura.
# robots: idp hopper walker
# semillas: 1371-1380
# gens: 3750
# te: 75
# binario: build/neat_snn_R3
""" + "\n".join(L) + "\n")
    print(open("data/ciclo/MALCONF.txt").read())


# ---- el rival sin estado: una mezcla fija que siempre empuja hacia la red inicial (0 neuronas ocultas y casi todas las conexiones posibles) y ahí se detiene sola
def rival():
    fmt = lambda q: ",".join(f"{x:.6f}" for x in q); fija = lambda q: f"--selector static --probs {fmt(q)} --op-mask"; u = mezcla("uniforme"); REP = repara(u, 2, 0)
    T = """# Piloto, el rival sin estado (docs/notes/autoresearch-aos.md, 23 dic 2026, «La red inicial es una esquina»). Exploratorio.
# cuidar = la mezcla propia de cada partida, corregida una sola vez, al partir: agrega 3 conexiones por cada una que borra y borra 3 neuronas por cada una que agrega. Es la gemela fija de la tabla.
# reparar = la acción más fuerte de la tabla de rescate, siempre: un cuarto de los hijos agrega una conexión y otro cuarto borra una neurona. Es la gemela fija de la tabla de rescate.
# robots: {}
# semillas: 1361-1370
# gens: 3750
# te: 75
"""
    par = {"uni": "uniforme", "a1": "alea1", "a3": "alea3", "a4": "alea4"}
    for f, rob, P in (("PILe_idp", "idp", ("uni", "a1", "a3", "a4")), ("PILe", "hopper walker", ("uni", "a1", "a3"))):
        open(f"data/ciclo/{f}.txt", "w").write(T.format(rob) + "".join(f"{p}__cuidar | {fija(reparte(mezcla(par[p]), 0, 2))}\n" for p in P) + f"uni__reparar | {fija(REP)}\n")
    os.makedirs("data/ciclo/reparar", exist_ok=True)
    for t, o, n in (("inflada", "alea3", "inflada"), ("pelada", "alea1", "pelada")):
        open(f"data/ciclo/reparar/H6_{t}.txt", "w").write(f"""# H6, red {n}, el rival sin estado de la tabla de rescate (cuaderno, 23 dic 2026, «La red inicial es una esquina»). Mismas poblaciones, semillas y carpetas que data/ciclo/H6_{t}.txt.
# robots: idp hopper walker
# semillas: 841-850
# gens: 3750
# te: 75
# desde: runs_cluster/SONDA_{{robot}}/{{env}}/{o}/s{{s}}@1875
# reparar = siempre: un cuarto de los hijos agrega una conexión y otro cuarto borra una neurona.
reparar | {fija(REP)}
""")
    for f in ("PILe_idp", "PILe", "reparar/H6_inflada", "reparar/H6_pelada"): print(f"== {f}\n" + open(f"data/ciclo/{f}.txt").read())


# ---- el rival más simple: no tocar la estructura (cuaderno, 23 dic 2026, 03:45). La mezcla propia sin agregar ni borrar conexión, agregar ni borrar neurona, ni encender y apagar; el resto, en la misma proporción
ESTRUCTURA = (2, 3, 4, 9, 10)


def congela(p): q = [0 if i in ESTRUCTURA else x for i, x in enumerate(p)]; return [x / sum(q) for x in q]


def piloto(f, brazo, nota, arma, bina=""):
    par = {"uni": "uniforme", "a1": "alea1", "a3": "alea3", "a4": "alea4"}
    for x, rob, P in ((f + "_idp", "idp", ("uni", "a1", "a3", "a4")), (f, "hopper walker", ("uni", "a1", "a3"))):
        open(f"data/ciclo/{x}.txt", "w").write(f"# Piloto, {nota}. Exploratorio.\n# robots: {rob}\n# semillas: 1361-1370\n# gens: 3750\n# te: 75\n{bina}" + "".join(f"{q}__{brazo} | {arma(par[q])}\n" for q in P)); print(f"== {x}\n" + open(f"data/ciclo/{x}.txt").read())


if __name__ == "__main__":
    if sys.argv[1:] == ["congelar"]: piloto("PILg", "congelar", "el rival más simple del AOS con estado: la mezcla propia de cada partida sin los cinco operadores que cambian la estructura (cuaderno, 23 dic 2026, 03:45)", lambda m: f"--selector static --probs {','.join(f'{x:.6f}' for x in congela(mezcla(m)))}"); sys.exit()
    if sys.argv[1:] == ["qtabular"]: piloto("PILh", "aprendeq", "el AOS con estado que cuida la forma de la red, aprendiendo con Q-learning tabular de un paso (6 estados × 11 operadores; cuaderno, 23 dic 2026, 02:46 y 03:45)", lambda m: f"--selector forma --forma-modo q --probs @{m} --op-mask", "# binario: build/neat_snn_R3\n"); sys.exit()
    if sys.argv[1:] == ["mantiene"]: piloto("PILm", "mantiene", "segunda versión del AOS con estado simple: la mezcla más parecida a la de partida que lleva la red al tamaño pedido, 1.1 veces las neuronas y 1.0 veces las conexiones iniciales (cuaderno, 23 dic 2026, 05:16)", MANTIENE, "# binario: build/neat_snn_R6\n"); sys.exit()
    if sys.argv[1:] == ["malconf"]: malconf(); sys.exit()
    if sys.argv[1:] == ["rival"]: rival(); sys.exit()
    if sys.argv[1:2] == ["rescate"] and len(sys.argv) > 2:
        os.makedirs("data/politica/rescate", exist_ok=True)
        for m in sys.argv[2:]: f = f"data/politica/rescate/{m}.txt"; open(f, "w").write(politica_rescate(mezcla(m))); print(m, "|", f"--selector static --probs {','.join(f'{x:.6f}' for x in reparte(mezcla(m), 1, 1))} --policy {f} --op-mask")
        sys.exit()
    if len(sys.argv) < 4 or not re.fullmatch("[012]{5}", sys.argv[2]): sys.exit(__doc__)
    for m in sys.argv[3:]: print(m, "|", opciones(sys.argv[1], [int(x) for x in sys.argv[2]], m))
