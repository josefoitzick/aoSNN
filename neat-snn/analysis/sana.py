#!/usr/bin/env python3
"""¿Qué le falta al AOS: otra señal, mirar la red o la regla de empates del cruce? Escribe, exporta y lee las pruebas A, B, C y E de la sección 62.1 de docs/metodologia-aos.md. No lanza nada.

  python3 analysis/sana.py prueba A|A2|B|B2|C|E|E2|T <robot>  escribe data/ciclo/SANA<prueba>_<robot>.txt para scripts_ciclo.sh. La A va en tres archivos, para lanzarla por partes: SANAA, SANAAt («atada», con su tope de neuronas en la cabecera) y SANAAb («bsana»). La C, en dos: SANAC (semillas 1371 a 1380) y SANACb (1531 a 1540)
  python3 analysis/sana.py exportar A|A2|B|C|E|T <robot>      en xi y por SLURM, nunca en el nodo de entrada (biblioteca estándar, 8 procesos): sbatch -p batch -c 8 --mem=8G -t 2:00:00 --wrap "python3 analysis/sana.py exportar B idp" -> results/sana_<prueba>_<robot>.csv. No escribe nada si falta, sobra o se repite una corrida, si una semilla no calza o si config.txt no dice las opciones que tocan
  python3 analysis/sana.py leer A|A2|B|C|E|T [robots]         en el notebook: tabla corta, la regla pregunta por pregunta y el mecanismo. Se niega si algo no está completo
  python3 analysis/sana.py figura A|B|C|E [robots]            results/figs_azar100/sana_<prueba>.png

A, proteger: desde cero, las 10 peores mezclas x 5 semillas (A2 = la confirmación, 10 semillas nuevas por mezcla; corre con «qsana» sólo si gana el taller). T, el taller de la sección 58, donde se elige la versión: las otras 15 mezclas malas x 2 semillas, media corrida, sólo «qsana». B, rescatar: las poblaciones dañadas de la sección 59 (B2 = segunda vuelta; en Hopper y Walker2d, 58 y 60 poblaciones dañadas de otras mezclas). En esos dos robots la B se lanza sólo si en la 59 repartir parejo no rescata. C, otras malas configuraciones: sin operadores que borren, y red inicial rala. E, el NEAT de siempre: las 40 poblaciones de la 63 (E2 = la segunda semilla de cada una).
Todo corre en xi desde el 24 dic 2026; los rivales de antes, en mullo. Por eso, en el péndulo, la B (las dos vueltas) y la E (las dos semillas) llevan además «seguir» corrido en xi: la pregunta 1, lo perdido y la puerta se leen contra ese, y el de mullo («seguirm») queda al lado sólo para comprobar que la máquina no cambia nada. La A lleva en el péndulo «ap35», el AOS sin estado (AP) de la sección 35 repetido en xi, para lo mismo.
Los rivales de siempre no se corren otra vez: se leen de peores10_mullo.csv y red_final_peores10.csv (A), rescate59.csv y rescate59_sensores.csv (B), malconf.csv (C, péndulo) y siempre.csv (E). Van al lado y no deciden, porque llevan otro cruce. La B de Hopper y Walker2d y la E no se abren hasta que esté leída la prueba de sus rivales.
Cuatro palabras. Gana o pierde: el intervalo (99 % en B, C y E; 97.5 % en A) queda entero de un lado. Da lo mismo: ni gana ni pierde, y el de 95 % cabe en ±10 %. No se puede decir: lo demás.
Red sana: la de la 60.7 (no le falta un sensor sin reemplazo y tiene 32 neuronas ocultas o menos). La que premia la señal es más estricta (ningún sensor suelto y a lo más 1.25 veces las neuronas): sirve para saber en qué casilla está la población, no de prueba.
Precisiones, escritas antes de correr: (1) contra una línea de referencia de la A se suma el error de sus 40 semillas; (2) lo perdido de cada brazo se cuenta en las mismas poblaciones en que corrió; (3) con las dos vueltas, en Hopper y Walker2d cada mezcla cuenta igual, tenga una población o seis; semillas desde la 7101 en la segunda, en orden de mezcla; en Hopper quedan fuera las dos que ya se usaron con robot para probar el cruce; (4) «queda más sana y el examen no sube» pide 20 corridas sanas más de cada 100; (5) motores de fábrica: los dos de tipo RS en el promedio redondeado de la población (rescate59/porque/donde, regla 3); (6) la fuerza de la señal más débil es la de rescate59/porque/mecanismo, regla 10, en la población final; (7) en la E, «seguir» corre en xi con las dos semillas de cada población, como los demás brazos; la comprobación de máquina usa sólo la primera, que es la que corrió en mullo; (8) en la C sin operadores que borren, la mezcla fija reparte lo que le daba a borrar entre los demás, en proporción; (9) nivel al final: el mejor de cada generación en los episodios reservados, promedio de las últimas 375 generaciones (al lado, 750, como en la 59.2); (10) grupo limpio: las poblaciones del péndulo que no venían infladas, columna «inflada» de rescate59_sensores.csv (67 con las dos vueltas); (11) B y E guardan la población cada 75 generaciones (--keep-checkpoints). De ahí sale cuándo queda sana la mitad de las redes en los brazos sin sana.csv, y cuándo la señal más débil (mediana de las 20 redes) pasa de la mitad de su fuerza en una red sana; (12) en la C la pregunta 5 va semilla con semilla, al 99 % y con ±10 % de N, y se lee sólo si alguno de los dos queda sobre la mitad de N; (13) la dosis promedio de un brazo es qué parte de los hijos recibió cada operador, sumadas todas sus corridas (ops.csv; sana.csv trae la mezcla de cada fila de la tabla, pero no cuántos padres había en cada una); (14) la confirmación trae además los tres puntos de la sección 58, con la mezcla mala de las 5 semillas que ya tiene; (15) palabras: «llega» es alguna vez; «termina», en las últimas 375 generaciones; «recupera» los sensores o las señales, en más de la mitad de las 20 redes de la población final, y la clase de red (sana, llena, sin sensor) es la de esa población; (16) los cruces que empatan se cuentan en todo el tramo y, aparte, hasta que la red se vacía; (17) comprobación de máquina: la misma corrida (población, semilla y opciones) en xi menos en mullo, promedio por mezcla (B) o por población (E), 99 %; en la A, la razón entre «ap35» y el AP de mullo, 97.5 %. Si el intervalo no incluye el cero, los brazos de mullo no se comparan con los de xi, y en la A las frases 1 y 2 esperan a repetir en xi la referencia que usan."""
import collections, csv, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import genera_prueba as G, lee_rescate as L, rescate_sensores as S, siempre as V
PASO, TEMP, DESC = "0.1", "0.1", "0.2"                                      # los tres números de la tabla (62.1, punto 3): sólo se cambian aquí
BIN, RAIZ, CHICA = "build/neat_snn_R16", "runs_cluster", " --tie-rule chica"; TOPE = dict(idp=5, hopper=7, walker=11)      # ocultas que caben en 1.25 veces las neuronas iniciales
ROB, UN, NOM, EL, ESC, SANO = L.ROB, L.UN, L.NOM, L.EL, L.ESC, L.SANO
MASC = " --op-mask"                                                         # la máscara también en los brazos nuevos con AP; con "" se les quita
def tabla(estado): return f"--selector q --q-estado {estado} --premio-sana 1 --premio solo-sana --q-reparto softmax --q-temp {TEMP} --rl-alpha {PASO} --rl-gamma {DESC} --op-mask"
AP = G.AP.replace(" --probs @{m}", ""); PE = " --probs {p}"
OPC = dict(qsana=tabla("sana") + CHICA + PE, bsana=tabla("nada") + CHICA + PE, qsanav=tabla("sana") + PE, apsana=AP + MASC + " --premio-sana 1" + CHICA + PE, apc=AP + MASC + CHICA + PE, apm=AP + " --op-mask" + PE, parejoc="--selector static" + PE + " --op-mask" + CHICA,
           fijac=V.FIJA + CHICA, atada="--selector static" + PE + " --sensor-atado" + CHICA, seguir="--selector static" + PE, parejo="--selector static" + PE, ap=AP + PE, ap35=AP + PE)      # {p} = la mezcla de partida
NB = dict(qsana="AOS con estado (Q-learning), señal nueva", bsana="su gemelo, la tabla con una sola fila", apsana="AOS sin estado (AP), señal nueva", apc="AOS sin estado (AP), sin la señal", parejoc="repartir parejo, sin la señal", fijac="mezcla fija escrita a mano",
          qsanav="AOS con estado (Q-learning), nuestro cruce", apm="AOS sin estado (AP) de hoy, con máscara", atada="la mezcla mala con dos prohibiciones", ap="AOS sin estado (AP) de hoy", parejo="repartir parejo, nuestro cruce", reparar="mezcla que repara, nuestro cruce", fijar="esa mezcla fija, nuestro cruce",
          optuna="mezcla de Optuna", mejor="mejor mezcla fija conocida", neat="NEAT con sus tasas", q="AOS con estado entrenado antes", gemelo="gemelo entrenado antes", seguir="seguir con la mezcla mala", seguirm="seguir igual, el de mullo", ap35="AOS sin estado (AP) de hoy, repetido en xi")
SEIS = ("qsana", "bsana", "apsana", "apc", "parejoc", "fijac"); SOLOP = ("qsanav", "apm")      # SOLOP: en la B, sólo péndulo. A2 lleva además «bsana» si se quiere escribir que separar la tabla por estado sirve
BRAZOS = {"A": ("qsana", "apc", "apsana", "ap35", "atada", "bsana"), "A2": ("qsana", "ap", "parejo", "apc"), "B": SEIS, "C": ("qsana", "apsana", "apc", "parejoc", "fijac"), "E": ("seguir",) + SEIS, "T": ("qsana",)}      # «ap35», sólo en el péndulo; en la B del péndulo va además «seguir». A2: en el péndulo «apc» no corre, porque la frase principal es de Hopper y Walker2d
GENS = dict(A=(0, 7500, 375), A2=(0, 7500, 375), B=(3750, 7500, 75), B2=(3750, 7500, 75), C=(0, 3750, 75), T=(0, 3750, 75), E=(7500, 9375, 75), E2=(7500, 9375, 75)); EXAMEN = dict(A="entera", B="post", C="entera", E="post", T="entera")      # primera y última generación, cada cuánto se sondea; qué campeón decide
SIT = dict(sinborrar=("sin operadores que borren", ",".join(["0.111111"] * 9), " --portfolio data/portafolios/sin_borrar.txt"), rala=("red inicial rala", "@uniforme", " --init-conn 0"))
GUARDA = " --keep-checkpoints"                                             # en B y E: con "" no se guardan las poblaciones intermedias y las precisiones 11 quedan vacías
USADAS = dict(hopper={("m024", 801), ("m024", 806)})                         # ya se usaron con robot para probar la regla de empates
Corrida = collections.namedtuple("Corrida", "archivo vuelta mezcla poblacion brazo semilla carpeta indice h extra ops")
def otras(r):
    """Segunda vuelta de la B en Hopper y Walker2d: las 60 poblaciones de nivel más bajo en la generación 3750 entre las otras 90 mezclas, las que la 59 juntó para entrenar (rl_rescate.poblaciones), sin las que ya se usaron: (mezcla, semilla, muy inflada)."""
    L6 = [l for l in csv.DictReader(open("results/poblaciones_nivel.csv")) if l["robot"] == r and l["mezcla"] not in G.peores(r)]; return sorted((l["mezcla"], int(l["semilla"]), float(l["neur"]) > 3) for l in sorted(L6, key=lambda l: (float(l["nivel"]), l["mezcla"], int(l["semilla"])))[:60] if (l["mezcla"], int(l["semilla"])) not in USADAS.get(r, ()))
def origen(P, r): return dict(B="AZ100_{robot}/{env}/{de}", B2="AR_POB59_{robot}_{robot}/{env}/{de}" if r == "idp" else "AZ100_{robot}/{env}/{de}", E="SIEMPRE_pob_{robot}/{env}/estandar", E2="SIEMPRE_pob_{robot}/{env}/estandar").get(P)      # de dónde salen las poblaciones, para scripts_ciclo.sh
def nueve(o): return re.sub(r"(--probs )(\S+)", lambda m: m[1] + (lambda v: ",".join(f"{x / sum(v):.6f}" for x in v))([float(x) for x in m[2].split(",")][:9]), o)      # la misma mezcla fija sin los dos operadores que borran
def quince(r): L = lambda k: set(open(f"data/rates/azar100_{r}_peores{k}.txt").read().split()); return sorted(L(25) - L(10))      # el taller: las malas que no quedaron entre las 10 peores
def corridas(P, r):
    """Las corridas nuevas de una prueba, con las mismas mezclas, semillas y poblaciones que los brazos con que se comparan."""
    X = []; pon = lambda b, p: OPC[b].replace("{p}", "@uniforme" if b in ("parejo", "parejoc") and p[0] == "@" else p)
    if P in ("A", "A2"): X = [Corrida("SANA" + P + (dict(atada="t", bsana="b").get(b, "") if P == "A" else ""), 1, m, s, b, 1000 + 15 * k + s, f"{m}__{b}", s, 3 if r == "walker" else 2, "", pon(b, "@" + m)) for k, m in enumerate(G.peores(r)) for b in BRAZOS[P] if (P, r, b) != ("A2", "idp", "apc") and (b != "ap35" or r == "idp") for s in (range(1, 6) if P == "A" else range(6, 16))]
    if P == "T": X = [Corrida("SANAT", 1, m, s, b, 3000 + 2 * k + s, f"{m}__{b}", s, 3 if r == "walker" else 2, "", pon(b, "@" + m)) for k, m in enumerate(quince(r)) for b in BRAZOS[P] for s in (1, 2)]
    if P in ("B", "B2"):
        v = 1 + (P == "B2"); inf = G.infladas(r); br = BRAZOS["B"] + (("seguir",) + SOLOP if r == "idp" else ())
        Y = [(m, s, b, 7101 + i, 4 if q else 2) for g in (("seguir",), br) for i, (m, s, q) in enumerate(otras(r)) for b in g] if v == 2 and r != "idp" else [(m, s, b, z, 4 if (m, s) in inf or v == 2 and sum((m, x) in inf for x in G.SEM[1]) > 2 else 2) for m, s, b, z in G.esperadas(r, v, 0, br)]
        X = [Corrida("SANA" + P, v, m, s, b, z, f"{m}_{s}__{b}", 1, h, f"{{de={m}}} {{sde={s}}} ", pon(b, "@" + m) + GUARDA) for m, s, b, z, h in Y]
    if P == "C": X = [Corrida("SANAC" + "b" * (s > 1400), 1, c, s, b, s, f"{c}_{b}", s, 4 if c == "sinborrar" and b in ("apc", "parejoc") else 2, "", (nueve(OPC[b]) if c == "sinborrar" and b == "fijac" else pon(b, p)) + o) for c, (_, p, o) in SIT.items() for b in BRAZOS[P] for s in (*range(1371, 1381), *range(1531, 1541))]
    if P in ("E", "E2"): v = 1 + (P == "E2"); X = [Corrida("SANA" + P, v, "", p, b, V.semilla(v, p), f"p{p}__{b}", 1, 4 if b in ("seguir", "apc", "parejoc") else 2, f"{{sde={p}}} ", pon(b, "@uniforme" if b == "parejoc" else V.EST) + GUARDA) for p in V.POB for b in BRAZOS["E"]]
    return X
def escribe(P, r):
    if P[0] == "E" and r != "idp": sys.exit("La prueba E es sólo del péndulo (sección 63)")
    g0, g1, te = GENS[P]; X = corridas(P, r); de = origen(P, r); que = dict(A="proteger desde el inicio: las 10 peores mezclas", A2="proteger desde el inicio, confirmación con semillas nuevas", B="rescatar las poblaciones dañadas de la sección 59, primera vuelta", B2="rescatar las poblaciones dañadas de la sección 59, segunda vuelta" if r == "idp" else f"segunda vuelta: rescatar {len(otras(r))} poblaciones dañadas de otras mezclas",
        C="otras malas configuraciones: sin operadores que borren y red inicial rala", T="taller de la sección 58: las otras 15 mezclas malas, para elegir versión", E="rescatar al NEAT de siempre: las 40 poblaciones de la sección 63", E2="rescatar al NEAT de siempre: las 40 poblaciones de la sección 63, segunda semilla")[P]
    for a in dict.fromkeys(x.archivo for x in X):
        Y = [x for x in X if x.archivo == a]; f = f"data/ciclo/{a}_{r}.txt"; cab = [f"Sección 62.1, prueba {P[0]}, {que}{dict(SANAAt='; el brazo atado, con su tope de ocultas', SANAAb='; el gemelo', SANACb='; las 10 semillas que guardó la sección 39').get(a, '')}. Escrito por analysis/sana.py", f"robots: {r}", f"semillas: {min(x.indice for x in Y)}-{max(x.indice for x in Y)}", f"gens: {g1}", f"te: {te}"]
        assert len({x.indice for x in Y}) == max(x.indice for x in Y) - min(x.indice for x in Y) + 1; cab += ["reeval: 10"] * (P not in "CT") + [f"binario: {BIN}"] + [f"ocultas: {TOPE[r]}"] * (a == "SANAAt") + [f"desde: runs_cluster/{de}/s{{s}}@{g0}"] * bool(de)
        filas = dict.fromkeys(f"{x.carpeta} | " + (f"{{s+{x.semilla - x.indice}}} " if x.semilla != x.indice else "") + x.extra + (f"{{h={x.h}}} " if x.h != 2 or de else "") + x.ops for x in Y)
        with open(f + ".tmp", "w") as o: o.write("".join(f"# {c}\n" for c in cab) + "".join(l + "\n" for l in filas))
        os.replace(f + ".tmp", f); print(f"{f}: {len(Y)} corridas, {len(set(x.brazo for x in Y))} brazos" + (". Se lanza sólo si en la 59 de este robot repartir parejo no rescata" if P[0] == "B" and r != "idp" else ""))
# ---------------------------------------------------------------- exportar (en xi, biblioteca estándar)
CAMPOS = "robot vuelta mezcla poblacion brazo semilla examen entera reeval tienen_ini sueltos_ini ocultas_ini motores_ini tienen_fin sueltos_fin ocultas_fin fuerza_fin nivel_fin nivel_750 redes_senal redes_sanas clase gen_sana tiempo_sana gen_vacia gen_fuerza debil_fin cruces empatan cruces_llena empatan_llena usa".split()
CFG = {"--selector": "selector", "--q-estado": "q_estado", "--premio-sana": "premio_sana", "--premio": "premio", "--q-reparto": "q_reparto", "--q-temp": "q_temp", "--rl-alpha": "rl_alpha", "--rl-gamma": "rl_gamma", "--op-mask": "op_mask", "--tie-rule": "tie_rule", "--pmin": "aos_pmin", "--beta": "aos_beta", "--aos-window": "aos_window", "--credit": "credit", "--lineage": "lineage_depth", "--sensor-atado": "sensor_atado", "--portfolio": "portfolio", "--init-conn": "init_conn"}
SOLO = "op_mask tie_rule sensor_atado premio_sana premio q_estado q_reparto q_temp init_conn adopt_gen policy motor_copias sana_sensor sana_cuota sana_tope".split()      # claves que config.txt sólo trae si se pidieron: si una sobra, no es la corrida que toca
def clase(tienen, ocultas): return "falta" if tienen <= .5 else "llena" if ocultas > 32 else "sana"      # 60.7
def igual(a, b):
    try: return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError): return a == b
def mezcla(r, p):
    """Las tasas que le tocan: una lista escrita, la uniforme o una de las cien mezclas."""
    if p == "@uniforme": return [1 / 11] * 11
    return [float(x) for x in (next(l.split()[1] for l in open("data/rates/azar100.txt") if l.split()[:1] == [p[1:]]) if p[0] == "@" else p).split(",")]
def calza(d, P, r, x):
    """Qué dice config.txt (y ops.csv, para la mezcla de partida, si config.txt no la trae) distinto de lo que tenía que correr."""
    c = dict(l.rstrip("\n").split("=", 1) for l in open(d + "/config.txt") if "=" in l); o = dict(re.findall(r"(--[\w-]+)(?: (?!--)(\S+))?", x.ops)); g0, g1, te = GENS[P]
    w = dict(env=L.ENV[r], pop_size="20", crossover_prob="0.75", portfolio="clasico", seed=str(x.semilla), generations=str(g1), test_every=str(te), max_hidden=str(TOPE[r] if x.brazo == "atada" else 512), reeval_top="0" if P in "CT" else "10"); w.update({CFG[k]: v or "1" for k, v in o.items() if k not in ("--probs", GUARDA.strip())})
    if "premio_sana" in w: w.setdefault("premio", "siempre"); w.update(sana_sensor="directo", sana_cuota="0.25", sana_tope=str(int(L.INI[r][0]) + TOPE[r]))
    if g0: w["adopt_gen"] = str(g0)
    mal = [f"{k}={c.get(k)} y tenía que ser {v}" for k, v in w.items() if not igual(c.get(k), v)] + [f"{k}={c[k]} y no se pidió" for k in SOLO if k in c and k not in w]; m = mezcla(r, o["--probs"])
    if "probs" in c: v = [float(z) for z in c["probs"].split(",")]
    else:
        with open(d + "/ops.csv") as f: next(f); v = [float(next(f).split(",")[3]) for _ in m]      # la generación 0 lleva la mezcla de partida; AP le pone su piso
        if o["--selector"] == "ap": m = [max(z, float(o["--pmin"])) for z in m]; m = [z / sum(m) for z in m]
    if len(v) != len(m) or max(abs(a - b) for a, b in zip(v, m)) > 2e-4: mal.append("parte de otra mezcla")
    return mal
def casilla(l): a = (l["sobran"] >= .5) + 2 * (l["sueltos"] >= .5); return 0 if l["sanas"] >= .5 else a or (1 if l["sobran"] > l["sueltos"] else 2)      # de la población entera: 0 sana, 1 sobran neuronas, 2 sensor suelto, 3 las dos
SENAL = ((2, -20.567), (6, -16.9495), (7, -26.6015))      # las tres señales del péndulo que no tienen reemplazo y la mediana de su fuerza en 84 corridas sanas
def motores(p, r):
    """Por red: cuántas neuronas de motor ya no son del tipo de fábrica (RS) y, en el péndulo, la fuerza de cada una de las tres señales hacia los motores (1 = como en una red sana)."""
    T = open(p).read().split("\n"); i = 0; R = []
    while i < len(T) and len(R) < 20:
        if not T[i].startswith("genome "): i += 1; continue
        c = T[i].split(); nn, nc = int(c[-2]), int(c[-1]); u = [0.] * 18
        if r == "idp":
            for a in (t.split() for t in T[i + 1 + nn:i + 1 + nn + nc]):
                if a[5] == "1" and int(a[1]) < 18 and a[2] in ("18", "19"): u[int(a[1])] += float(a[3]) * (1 if a[2] == "18" else -1) * (1 if a[4] == "1" else -1)
        R.append((sum(a[1] == "2" and a[2] != "0" for a in (t.split() for t in T[i + 1:i + 1 + nn])), [min(1.5, max(-1., (u[2 * k] - u[2 * k + 1]) / 2 / m)) for k, m in SENAL] if r == "idp" else [0.])); i += 1 + nn + nc
    return R
def puntos(a, b, te): return [k for k in range(a + 1, b + 1) if k % te == 0 or k == b]      # en qué generaciones el programa sondea y guarda la población
def debil(p, r): R = motores(p, r); return min(sorted(x)[9] + sorted(x)[10] for x in zip(*(f for _, f in R))) / 2      # la señal más débil de la población: mediana de las 20 redes en cada una de las tres, y la menor
def estricta(p, r): return sum(s == 0 and o <= TOPE[r] for _, s, o in S.poblacion(p, r)) / 20      # qué parte de las redes está sana como lo mide la señal
def empates(d, g0, vacia):
    """De lineage.csv, después del cambio: cuántos hijos nacen de un cruce y en cuántos los dos padres tenían el mismo puntaje; lo mismo, sólo hasta la generación en que la red se vacía."""
    A, B, g, n, k, nl, kl = {}, {}, -1, 0, 0, 0, 0
    with open(d + "/lineage.csv") as f:
        next(f)
        for l in f:
            t = l.split(",", 9)
            if len(t) < 10 or int(t[0]) < g0: continue
            if int(t[0]) != g: A, B, g = B, {}, int(t[0])
            B[t[1]] = t[8]
            if t[5] == "1" and t[3] in A and t[4] in A: e = A[t[3]] == A[t[4]]; n += 1; k += e; nl += g < vacia; kl += e and g < vacia
    return n, k, nl, kl
def fila(a):
    """Una corrida terminada: su fila. Si no está, o no es la que tenía que ser, un texto que lo dice."""
    P, r, x = a; d = f"{RAIZ}/AR_{x.archivo}_{r}_{r}/{L.ENV[r]}/{x.carpeta}/s{x.semilla}"; g0, g1, te = GENS[P]; quien = f"{x.archivo}_{r} {x.carpeta} s{x.semilla}"; E = {k: L.media(f"{d}/{f}.txt") for k, f in (("post", "generalization_post"), ("entera", "generalization"), ("reeval", "generalization_reeval"))}
    if any(E[k] is None for k in ("entera",) + ("reeval",) * (P not in "CT") + ("post",) * bool(g0)): return f"{quien}: falta"
    try:
        mal = calza(d, P, r, x); N = L.INI[r][0]; g = [(int(l["gen"]), float(l["mean_neurons"]) - N) for l in csv.DictReader(open(d + "/gen.csv")) if l["gen"].isdigit() and int(l["gen"]) >= g0]
        if not g or g[-1][0] != g1 or open(d + "/checkpoint.txt").read(80).split("\n")[1].split()[0] != str(g1): mal.append(f"no llega a la generación {g1}")
        if mal: return f"{quien}: " + "; ".join(mal)
        fin = S.poblacion(d + "/checkpoint.txt", r); pi = f"{RAIZ}/{origen(P, r)}".format(robot=r, env=L.ENV[r], de=x.mezcla) + f"/s{x.poblacion}/ckpt/gen_{g0:05d}.txt" if g0 else ""; va = next((a for a, o in g if o < 32), math.inf) if g0 else 0; ini = S.poblacion(pi, r) if g0 else None; mo = motores(pi, r) if g0 else None; fu = motores(d + "/checkpoint.txt", r); cr, em, crl, eml = empates(d, g0, va); ck = sorted((int(f[4:9]), f"{d}/ckpt/{f}") for f in (os.listdir(d + "/ckpt") if GUARDA and g0 else ()) if re.fullmatch(r"gen_\d{5}\.txt", f) and int(f[4:9]) > g0)
        with open(d + "/test.csv") as f: nv = {int(l["gen"]): float(l["probe_gen_best"]) for l in csv.DictReader(f) if l["gen"].isdigit() and l["probe_gen_best"]}
        pu = puntos(max(g0, g1 - 750), g1, te); nv = [nv[k] for k in pu if k in nv]; ul = sum(k > g1 - 375 for k in pu)
        if len(nv) != len(pu): return f"{quien}: a la curva reservada le faltan {len(pu) - len(nv)} de los {len(pu)} puntos del final"
        if GUARDA and g0 and [k for k, _ in ck] != puntos(g0, g1, te): return f"{quien}: guardó {len(ck)} poblaciones y tenían que ser {len(puntos(g0, g1, te))}"
        if len(fin) != 20 or ini is not None and len(ini) != 20: return f"{quien}: la población no tiene 20 redes"
        z = [{k: float(v) for k, v in l.items() if k in ("gen", "sueltos", "sobran", "sanas")} for l in csv.DictReader(open(d + "/sana.csv")) if l["gen"].isdigit() and int(l["gen"]) >= g0] if "--premio-sana" in x.ops else []
        if "--premio-sana" in x.ops and (not z or z[-1]["gen"] != g1 - g1 % 25): return f"{quien}: sana.csv no llega a la generación {g1}"
        u, k, op = {}, 0, [("flip_polarity" if n == "flip" else n) for n in G.OPS]
        with open(d + "/ops.csv") as f:
            next(f)
            for l in f:
                t = l.split(",", 5); n = int(t[4])
                if n and int(t[0]) > g0:
                    while k + 1 < len(z) and z[k + 1]["gen"] < int(t[0]): k += 1
                    u.setdefault(casilla(z[k]) if z else "t", [0] * 11)[op.index(t[2])] += n
        gs = next((int(l["gen"]) - g0 for l in z if l["sanas"] >= .5), "inf") if z and g0 else next((k - g0 for k, p in ck if estricta(p, r) >= .5), "inf") if ck else ""; gf = next((k - g0 for k, p in ck if debil(p, r) > .5), "inf") if ck and r == "idp" else ""; df = [debil(p, r) for k, p in ck if k > g1 - 375] if r == "idp" else []
    except (OSError, KeyError, ValueError, IndexError, StopIteration) as e: return f"{quien}: no se puede leer ({type(e).__name__} {e})"
    m = lambda R, i: f"{S.med(R, i):.2f}" if R else ""; e = lambda v: f"{v / ESC[r]:.4f}" if v is not None else ""
    return [r, x.vuelta, x.mezcla, x.poblacion, x.brazo, x.semilla, e(E[EXAMEN[P[0]]]), e(E["entera"]), e(E["reeval"]), m(ini, 0), m(ini, 1), m(ini, 2), m(mo, 0), m(fin, 0), m(fin, 1), m(fin, 2), f"{sum(min(f) for _, f in fu) / 20:.2f}" if r == "idp" else "", e(sum(nv[-ul:]) / ul), e(sum(nv) / len(nv)), f"{sum(s == 0 and o <= TOPE[r] for _, s, o in fin) / 20:.2f}", f"{sum(t and o <= 32 for t, _, o in fin) / 20:.2f}", clase(S.med(fin, 0), S.med(fin, 2)),
            gs, f"{sum(l['sanas'] >= .5 for l in z) / len(z):.3f}" if z else "", (va - g0 if va < math.inf else "inf") if g0 else "", gf, f"{sum(df) / len(df):.2f}" if df else "", cr, em, *((crl, eml) if g0 else ("", "")), " ".join(f"{c}:{','.join(map(str, v))}" for c, v in sorted(u.items(), key=str))]
def leida(P, r):
    """La B de Hopper y Walker2d y la E no se abren antes que la prueba de sus rivales: la tabla entrenada tiene que estar anotada antes de mirar nada de esas poblaciones."""
    f = "results/siempre.csv" if P == "E" else "results/rescate59.csv"
    if P == "E": return os.path.exists(f)
    return P != "B" or r == "idp" or os.path.exists(f) and any(l["robot"] == r and l["brazo"] == "q" for l in csv.DictReader(open(f)))
def exporta(P, r):
    from multiprocessing import Pool
    if not leida(P, r): sys.exit(f"{NOM[r]}, prueba {P}: todavía no. Primero se lee la prueba de sus rivales ({'sección 63, results/siempre.csv' if P == 'E' else 'sección 59, results/rescate59.csv'})")
    os.nice(5); F = []; sale = f"results/sana_{P}_{r}.csv"
    for Q in (P,) + ((P + "2",) if P in "BE" else ()):
        X = corridas(Q, r); bases = {f"{RAIZ}/AR_{x.archivo}_{r}_{r}/{L.ENV[r]}" for x in X}; van = {f"{RAIZ}/AR_{x.archivo}_{r}_{r}/{L.ENV[r]}/{x.carpeta}/s{x.semilla}" for x in X}
        if Q != P and not any(map(os.path.isdir, bases)): print(f"Una sola {'vuelta' if P == 'B' else 'semilla'}: con ella no se escribe nada a favor"); break
        sobra = sorted(f"{b}/{c}/{s}" for b in bases if os.path.isdir(b) for c in os.listdir(b) for s in os.listdir(f"{b}/{c}") if f"{b}/{c}/{s}" not in van)
        with Pool(8) as p: R = p.map(fila, [(Q, r, x) for x in X], 4)
        mal = [x for x in R if isinstance(x, str)] + [f"{s}: sobra; esa rama ya tiene su corrida, o la semilla no le toca" for s in sobra]
        if mal:
            print(f"{NOM[r]}, prueba {Q}: NO SE ESCRIBE. {sum(x.endswith(': falta') for x in mal)} de {len(X)} corridas por llegar y {sum(not x.endswith(': falta') for x in mal)} que no calzan:\n  " + "\n  ".join(sorted(mal, key=lambda x: x.endswith(": falta"))[:25]))
            if Q == P: sys.exit(1)
            print(f"Va sólo la primera {'vuelta' if P == 'B' else 'semilla'}"); break
        F += R; print(f"{NOM[r]}, prueba {Q}: completa, {len(X)} corridas")
    with open(sale + ".tmp", "w", newline="") as f: w = csv.writer(f); w.writerow(CAMPOS); w.writerows(F)
    os.replace(sale + ".tmp", sale); print("->", sale)
# ---------------------------------------------------------------- leer (en el notebook)
CAMBIO = dict(fija="seguir", uniforme="parejo", uni="parejo", estandar="neat", neat2002="neat"); LINEAS = dict(idp=("optuna", "neat"), hopper=("optuna", "mejor", "neat"), walker=("mejor", "neat"))      # un solo nombre por brazo en todas las pruebas; líneas de 40 semillas de la A
def rivales(P, r, vueltas):
    """Los brazos que ya corrieron, tal como se exportaron, y las corridas que tenían que venir: {(vuelta, mezcla, poblacion, brazo): semilla}."""
    import pandas as pd
    if P[0] == "A":
        k = {m: i for i, m in enumerate(G.peores(r))}; D = pd.read_csv("results/peores10_mullo.csv"); F = pd.read_csv("results/red_final_peores10.csv"); D, F = (x[x.robot == r].copy() for x in (D, F)); D["mezcla"] = D.mezcla.fillna(""); F["mezcla"] = [b.split("__")[0] if "__" in b else "" for b in F.brazo]; F["brazo"] = [b.split("__")[-1] for b in F.brazo]
        D = D.merge(F.rename(columns=dict(tienen="tienen_fin", sueltos="sueltos_fin", ocultas="ocultas_fin")).drop(columns=["robot", "prueba", "examen"]).drop_duplicates(["mezcla", "brazo", "semilla"]), "left", ["mezcla", "brazo", "semilla"]); D["brazo"] = D.brazo.replace(CAMBIO); D["vuelta"] = 1; D["poblacion"] = [s - 1000 - 15 * k[m] if m in k else s for m, s in zip(D.mezcla, D.semilla)]; v = ("seguir", "parejo", "ap") if P == "A" else ("seguir",)
        return D[D.brazo.isin(v) & D.mezcla.isin(k) & D.poblacion.between(1, 5) | D.brazo.isin(LINEAS[r]) & (D.mezcla == "")], {(1, m, s, b): 1000 + 15 * i + s for m, i in k.items() for s in range(1, 6) for b in v} | {(1, "", s, b): s for s in range(851, 891) for b in LINEAS[r]}
    if P == "B":
        q = ["robot", "version", "vuelta", "mezcla", "poblacion", "brazo", "semilla"]; v = [x for x in vueltas if r == "idp" or x == 1]; D = pd.read_csv("results/rescate59.csv", dtype=dict(casillas=str)); D = D[(D.robot == r) & D.version.isin([0, 1]) & D.vuelta.isin(v)][q + ["examen"]]; D = D.merge(pd.read_csv("results/rescate59_sensores.csv").drop(columns=["examen"]), "left", q); W = {(w, m, s, b): z for w in v for j in (0, 1) for m, s, b, z in G.esperadas(r, w, j, G.brazos(r, j)) if b in ("seguir", "parejo", "ap") or (D.brazo == b).any()}
        return (D.assign(brazo=D.brazo.replace("seguir", "seguirm")), {(w, m, s, "seguirm" if b == "seguir" else b): z for (w, m, s, b), z in W.items()}) if r == "idp" else (D, W)      # en el péndulo la 59 corrió en mullo; en Hopper y Walker2d corre en xi
    if P == "E": D = pd.read_csv("results/siempre.csv"); D = D[~D.brazo.isin(["qsana", "bsana"])].rename(columns=dict(tres_ini="tienen_ini", tres_fin="tienen_fin")).assign(mezcla="", brazo=lambda d: d.brazo.replace(dict(fija="fijar", seguir="seguirm")), gen_vacia=lambda d: d.gen_vacia.fillna(math.inf)); return D, {(v, "", p, b): V.semilla(v, p) for v, b in {(1, "seguirm" if b == "seguir" else b) for b in V.BR} | set(zip(D.vuelta, D.brazo)) for p in V.POB}      # la segunda semilla de la 63 sólo trae cuatro brazos
    if r != "idp" or P == "T": return pd.DataFrame(columns=["vuelta", "mezcla", "poblacion", "brazo", "semilla", "examen"]), {}      # el taller no lleva rivales, y en Hopper y Walker2d la C no los tiene
    D = pd.read_csv("results/malconf.csv"); D = D[(D.robot == r) & D.brazo.isin(["uni", "ap", "neat2002"])]; D = D.assign(brazo=D.brazo.replace(CAMBIO), mezcla=D.condicion, poblacion=D.semilla, vuelta=1); return D, {(1, c, s, b): s for c in SIT for s in range(1371, 1381) for b in ("parejo", "ap", "neat")}
def carga(P, r):
    """Una tabla con los brazos nuevos y los de siempre, y lo que impide leerla (vacío si está completa)."""
    import pandas as pd
    f = f"results/sana_{P}_{r}.csv"
    if not os.path.exists(f): return None, [f"no está {f}"]
    if not leida(P, r): return None, ["primero se lee la prueba de sus rivales"]
    N = pd.read_csv(f, dtype=dict(usa=str)); N["mezcla"] = N.mezcla.fillna(""); N = N[N.robot == r]; v = sorted(set(N.vuelta)); W = {(x.vuelta, x.mezcla, x.poblacion, x.brazo): x.semilla for Q in (P,) + ((P + "2",) if 2 in v else ()) for x in corridas(Q, r)}
    try: R, E = rivales(P, r, v)
    except FileNotFoundError as e: return None, [f"no está {e.filename}"]
    D = pd.concat([N.assign(nueva=True), R.assign(nueva=False)], ignore_index=True); W |= E; n = collections.Counter(zip(D.vuelta, D.mezcla, D.poblacion, D.brazo)); q = collections.Counter(k[3] for k in W if k not in n); mal = []
    if q: mal.append(f"faltan {sum(q.values())} de {len(W)} corridas ({', '.join(f'{NB[b]} {c}' for b, c in q.items())})")
    for t, c in (("filas repetidas", sum(c > 1 for c in n.values())), ("corridas que no son de esta prueba", sum(k not in W for k in n)), ("corridas con otra semilla", sum(W.get(k, z) != z for *k, z in ((x.vuelta, x.mezcla, x.poblacion, x.brazo, x.semilla) for x in D.itertuples()) for k in [tuple(k)])), ("corridas sin examen", int(D.examen.isna().sum()))):
        if c: mal.append(f"hay {c} {t}")
    for c in CAMPOS[9:]:
        if c not in D: D[c] = float("nan")
    D["clase"] = [clase(t, o) if t == t and o == o else None for t, o in zip(D.tienen_fin, D.ocultas_fin)]; return D, mal
def ti(x, nivel, extra=0.):
    """Promedio e intervalo t. «extra» es el error de una línea de 40 corridas: se suma en cuadratura, con los grados de libertad de Welch."""
    from scipy.stats import t as TS
    n = len(x); e = x.std(ddof=1) / n ** .5; s = math.hypot(e, extra); h = TS.ppf(.5 + nivel / 2, s ** 4 / (e ** 4 / (n - 1) + extra ** 4 / 39)) * s if s else 0.; return x.mean(), x.mean() - h, x.mean() + h
def juntos(X, nivel):
    """Varios robots: promedio de sus promedios, errores en cuadratura y grados de libertad de Welch (regla 7 de la 59)."""
    from scipy.stats import t as TS
    e = [(x.mean(), x.var(ddof=1) / len(x), len(x) - 1) for x in X]; v = sum(b for _, b, _ in e); m = sum(a for a, _, _ in e) / len(e); s = v ** .5 / len(e) * TS.ppf(.5 + nivel / 2, v * v / sum(b * b / g for _, b, g in e)) if v else 0.; return m, m - s, m + s
def de(x, u): return "{:+.1f} {} [{:+.1f}, {:+.1f}]".format(*(v if v == u else round(v, 1) + 0. for v in (x[0], u, x[1], x[2])))
def pc(x): return "{:+d} % [{:+d}, {:+d}]".format(*(round(100 * (math.exp(v) - 1)) for v in x))
def pn(x): return "{:+d} [{:+d}, {:+d}] de cada 100 de N".format(*(round(100 * v) for v in x))
def y(L, u=" y "): L = list(L); return ", ".join(L[:-1]) + (u if len(L) > 1 else "") + L[-1] if L else "ninguno"
def al(t): return t.replace(" de el ", " del ").replace(" a el ", " al ")
def Ma(t): return t[:1].upper() + t[1:]
def mide(I, nivel, cabe, txt):
    """Las cuatro palabras. Devuelve c(a, b) -> (signo, texto): + gana, - pierde, = da lo mismo, ? no se puede decir."""
    def c(a, b): x, z = I(a, b, nivel), I(a, b, .95); s = "+" if x[1] > 0 else "-" if x[2] < 0 else "=" if cabe(z) else "?"; return s, txt(x) + (", por menos de 10 %" if s in "+-" and cabe(z) else "")
    return c
SIN = dict(apc="el AOS sin estado (AP)", parejoc="repartir parejo"); TAMB = dict(bsana="su gemelo (la misma tabla con una sola fila)", apsana="el AOS sin estado (AP) con la misma señal", fijac="una mezcla fija escrita a mano"); PAL = dict(zip("+-=?", ("gana", "pierde", "da lo mismo", "no se puede decir")))      # SIN: los rivales con los mismos dos arreglos y sin la señal
COMP = {"1": ("qsana", "seguir"), "apc": ("qsana", "apc"), "parejoc": ("qsana", "parejoc"), "3": ("apsana", "apc"), "4a": ("qsana", "bsana"), "4b": ("qsana", "apsana"), "5": ("qsana", "fijac"), "dos": ("qsana", "qsanav")}      # qué comparación contesta cada pregunta
PREG = {"3": "¿Le faltaba la señal al AOS sin estado?", "4a": "¿Sirve separar la tabla por el estado de la red?", "4b": "Con la misma señal, ¿quién la aprovecha mejor?", "5": "¿Hace falta una tabla que aprenda?"}
DICE = {"1": {"+": "mejora, pero no rescata", "=": "no rescata", "-": "empeora", "?": "no se demostró que rescate"}, "4a": {"+": "separar la tabla por estado sirve", "=": "con un premio que ya mira la red, separar la tabla por estado no agrega nada", "-": "separar la tabla por estado perjudica", "?": "no se puede decir"},
        "4b": {"+": "el AOS con estado rinde más que el AOS sin estado", "=": "el AOS con estado y el AOS sin estado hacen lo mismo", "-": "el AOS con estado rinde menos que el AOS sin estado", "?": "no se puede decir"},
        "5": {"+": "rinde más que una mezcla fija escrita a mano", "=": "llega solo a lo mismo que una mezcla fija escrita por quien ya sabe", "-": "una mezcla fija escrita a mano rinde más", "?": "no se puede decir"}}
def segunda(q):
    """Pregunta 2, ¿es por la señal? q: el signo contra cada rival sin la señal. Manda la comparación menos favorable (pierde, da lo mismo, no se puede decir, gana) y se nombra al rival."""
    z = next((z for z in "-=?" if z in q.values()), "+"); K = [SIN[b] for b in SIN if q[b] == z]
    return z, "y es por la señal" if z == "+" else al("pero no se demostró que sea por la señal: no se separa de " + " ni de ".join(K)) if z == "?" else f"pero, sin la señal, {y(K)} " + {"-": ("rinde más", "rinden más"), "=": ("hace lo mismo", "hacen lo mismo")}[z][len(K) > 1]
def frases(R, s):
    """La regla de las pruebas B y E, caso por caso: {pregunta: frase}. R: qué brazos rescatan; s: el signo de cada comparación de COMP."""
    F = {"1": "rescata, sin entrenarlo antes" if R["qsana"] else DICE["1"][s["1"]], "2": segunda({b: s[b] for b in SIN})[1] if R["qsana"] else "no se lee"}
    if any(R[b] for b in SIN): F["2 bis"] = "los dos arreglos del programa ya rescatan, sin señal nueva" + ("; y con la señal rinde más" if R["qsana"] and all(s[b] == "+" for b in SIN if R[b]) else "")
    F["3"] = {"+": "la señal lo mejora; sin ella ya rescataba" if R["apc"] else "le faltaba la señal: con ella rescata" if R["apsana"] else "la señal le ayuda y no le alcanza para rescatar", "=": "la señal no le cambia nada", "-": "la señal le hace mal", "?": "no se demostró que le faltara la señal"}[s["3"]]
    F.update({k: DICE[k][s[k]] if R[COMP[k][0]] or R[COMP[k][1]] else "no se lee, porque ninguno de los dos rescata" for k in ("4a", "4b", "5")})
    if R["qsana"] and s["4a"] == s["5"] == "+": F["mirar"] = "gana en la 4a y en la 5: para escribir «hace falta mirar la red» falta que le gane a una mezcla fija de la misma dosis; si no le gana, «separar la tabla por estado sirve; no se demostró que sea por mirar la red y no por el reparto»"
    if "dos" in s: ok = all(s[b] == "+" for b in (*SIN, "dos")); F["dos"] = ("las dos ayudan, la señal y la regla de empates" if any(R[b] for b in (*SIN, "qsanav")) else "hacen falta las dos cosas, la señal y la regla de empates") if ok else "no se demostró que hagan falta las dos cosas, la señal y la regla de empates"
    return F
def maquina(D, P, u):
    """¿Cambia algo la máquina? La misma corrida, con la misma población, semilla y opciones, en xi y en mullo: (da lo mismo, frase). Sin las de mullo no hay nada que comprobar."""
    X = D[D.brazo.isin(["seguir", "seguirm"])].pivot_table(index=["vuelta", "mezcla", "poblacion"], columns="brazo", values="examen").dropna()
    if "seguirm" not in X or not len(X): return True, ""
    d = X.seguir - X.seguirm; x = ti(d.groupby("mezcla" if P == "B" else "poblacion").mean(), .99); ok = bool(x[1] <= 0 <= x[2]); return ok, f"Comprobación de máquina. Seguir igual da {X.seguir.mean():.1f} {u} en xi y {X.seguirm.mean():.1f} en mullo, con las mismas {len(X)} poblaciones y semillas: {de(x, u)}; {int((d.abs() < 1e-3).sum())} corridas dan el mismo número. " + ("No se ve que la máquina cambie algo." if ok else "LAS DOS MÁQUINAS NO DAN LO MISMO: los brazos de mullo no se comparan con los de xi. Las preguntas 1 a 5 no cambian, porque usan sólo corridas de xi.")
def rescate(r, D, P="B"):
    """Las pruebas B y E en un robot: (hechos, frases). La unidad es la mezcla (B) o la población, promedio de sus dos semillas (E)."""
    T = D.pivot_table(index=["mezcla", "poblacion"], columns="brazo", values="examen"); U = "mezcla" if P == "B" else "poblacion"; u, N = UN[r], SANO[r][0]; dos = 2 in set(D[D.nueva].vuelta); s1 = D[(D.brazo == "seguir") & (D.vuelta == 1)].examen.mean(); h = dict(dos=dos, puerta=bool(s1 <= L.PUERTA * N))
    if not h["puerta"]: return h, [f"En {EL[r]} no hay nada que rescatar: siguiendo igual se llega a {s1:.1f} {u}, y se pedía {L.PUERTA * N:.1f} o menos. No se compara ningún brazo."]
    dif = lambda T, a, b: (T[a] - T[b]).dropna().groupby(U).mean(); cta = lambda T: mide(lambda a, b, n: ti(dif(T, a, b), n), .99, lambda z: max(-z[1], z[2]) < L.MARGEN * N, lambda x: de(x, u)); c = cta(T); R, rec = {}, {}
    for b in T.columns.drop([b for b in ("seguir", "seguirm") if b in T]): p = N - T.seguir[T[b].notna()].groupby(U).mean().mean(); x = ti(dif(T, b, "seguir"), .99); R[b] = bool(x[1] > 0 and x[0] >= L.MITAD * p); rec[b] = "{:d} [{:d}, {:d}]".format(*(round(100 * v / p) for v in x))
    X = {k: c(*v) for k, v in COMP.items() if v[1] in T}; misma, tm = maquina(D, P, u); h["maquina"] = misma; s, t = ({k: v[i] for k, v in X.items()} for i in (0, 1)); F = frases(R, s); h.update(R=R, s=s, dice=F); prov = lambda x, ok: x + (f" PROVISORIO: con una sola {'vuelta' if P == 'B' else 'semilla'} no se escribe nada a favor." if ok and not dos else ""); O = []
    if "2 bis" in F: O.append(prov(f"ANTES QUE NADA. {Ma(F['2 bis'])}. Recuperan, de cada 100 de lo perdido: " + "; ".join(f"{SIN[b]}, {rec[b]}" for b in SIN if R[b]) + ".", True))
    K = [TAMB[b] for b in TAMB if R[b]]; O.append(prov(f"1 y 2{' (principal)' if (P, r) == ('B', 'idp') else ''}. {'Con el NEAT de siempre, en el péndulo' if P == 'E' else 'En ' + EL[r]}, el AOS con estado {F['1']}" + (f" (también rescata{'n' if len(K) > 1 else ''} {y(K)})" if K and R["qsana"] else f"; sí rescata{'n' if len(K) > 1 else ''} {y(K)}" if K else "") + (f", {F['2']}" if R["qsana"] else "") + f". Contra seguir igual, {t['1']}; con los mismos arreglos y sin la señal, contra el AOS sin estado (AP), {t['apc']}, y contra repartir parejo, {t['parejoc']}.", R["qsana"]))
    O += [prov(f"{k}. {q} {Ma(F[k])}: {t[k]}.", F[k][:9] != "no se lee" and (s[k] == "+" or s[k] == "=" and k == "5")) for k, q in PREG.items()]
    if "mirar" in F: O.append(prov(f"{Ma(F['mirar'])}. Su dosis promedio, para esa corrida: --probs {dosis(D, 'qsana')}.", True))
    if s["5"] == "-" and reparto(D, "qsana") and reparto(D, "fijac"): O.append(f"Pierde contra la mezcla fija. Lo primero que se mira: mueven los pesos {100 * reparto(D, 'qsana')[0]:.0f} de cada 100 hijos con el AOS con estado y {100 * reparto(D, 'fijac')[0]:.0f} con la mezcla fija (se esperaban 3 a 8, y 12 o 13).")
    if "dos" in F: O.append(prov(f"Las dos cosas. {Ma(F['dos'])}. Al AOS con estado la regla de empates le pone {t['dos']}.", F["dos"][:2] != "no"))
    O.append("Al lado, sin frase propia. Recuperan, de cada 100 de lo perdido: " + "; ".join(f"{NB[b]}, {rec[b]}" for b in ORDEN if b in rec and (D.brazo[D.nueva] == b).any()) + ".")
    if tm: O.append(tm)
    if misma: O.append("Con otro programa" + (" y en mullo" if r == "idp" else "") + ", el AOS con estado " + "; ".join(f"contra {n}, {c('qsana', b)[1]}" for b, n in (("ap", "AP de hoy"), ("parejo", "repartir parejo"), ("reparar", "la mezcla que repara"), ("fijar", "la que borra tanto"), ("q", "la tabla entrenada antes"), ("gemelo", "el gemelo entrenado antes")) if b in T) + ".")
    if "apm" in T: h["apm"] = "rescata" if R["apm"] else DICE["1"][c("apm", "seguir")[0]]; O.append(f"Aparte, para la frase de la 59 «el AOS sin estado no rescata»: AP de hoy con la máscara y nada más {h['apm']}. Recupera {rec['apm']} de cada 100 de lo perdido" + (f", y contra AP de hoy, el de mullo, la máscara le pone {c('apm', 'ap')[1]}" if misma else "") + ".")
    if P == "B" and dos: k = {(m, p) for m, p in zip(D[D.nueva & (D.vuelta == 2)].mezcla, D[D.nueva & (D.vuelta == 2)].poblacion)}; e = cta(T[[i in k for i in T.index]]); g = [e("qsana", b) for b in ("seguir", *SIN)]; h["sola"] = "".join(x[0] for x in g); O.append(f"La segunda vuelta sola: contra seguir igual, {g[0][1]}; contra el AOS sin estado (AP) sin la señal, {g[1][1]}; contra repartir parejo, {g[2][1]}.")
    if P == "B": M = T.groupby("mezcla").mean(); ap = [m for m in ("m056", "m058") if r == "idp"]; O.append("Mezcla por mezcla, seguir igual y el AOS con estado: " + "; ".join(f"{m} {M.seguir[m]:.1f} y {M.qsana[m]:.1f}" for m in G.peores(r) if m not in ap) + ("; aparte, con unas 500 ocultas, " + " y ".join(f"{m} {M.seguir[m]:.1f} y {M.qsana[m]:.1f}" for m in ap) if ap else "") + ".")
    if P == "E": a = D[D.antes.notna()].groupby("poblacion").antes.first(); W = T.droplevel(0); O.append(f"El campeón que esas corridas ya tenían da {a.mean():.1f} s: lo pasan " + "; ".join(f"{n}, {int((W[b] > a).sum())} de 40" for b, n in (("qsana", "el AOS con estado"), ("bsana", "su gemelo"), ("fijac", "la mezcla fija"), ("seguir", "seguir igual"))) + ". E es secundaria y no cambia ninguna frase de la 63.")
    if r == "idp" and D[D.nueva].motores_ini.notna().all(): m = D[D.nueva].groupby(["mezcla", "poblacion"]).motores_ini.first(); O.append("Según cómo venían los motores: " + "; ".join(f"{n} ({len(X)} poblaciones), el AOS con estado {X.qsana.mean():.1f} s, su gemelo {X.bsana.mean():.1f}, la mezcla fija {X.fijac.mean():.1f}" for n, X in (("los dos de fábrica", T[(m <= .5).reindex(T.index)]), ("alguno cambiado", T[(m > .5).reindex(T.index)])) if len(X)) + ".")
    if (P, r) == ("B", "idp") and "inflada" in D:
        i = D[D.inflada.notna()].groupby(["mezcla", "poblacion"]).inflada.first(); X = T.loc[[k for k in T.index if i.get(k) == 0]]; e = cta(X); h["limpio"] = len(X); O.append(f"Grupo limpio, las {len(X)} poblaciones que no venían infladas: " + "; ".join(f"{NB[b]}, {X[b].mean():.1f} {u}" for b in ("seguir", *SEIS)) + f". Ahí, el AOS con estado contra su gemelo, {e('qsana', 'bsana')[1]}; contra la mezcla fija, {e('qsana', 'fijac')[1]}." + debiles(D, set(X.index)))
    if P == "B" and r != "idp" and R.get("parejo"): h["basta"] = True; O.insert(0, f"En {EL[r]}, en la sección 59, repartir parejo ya rescata (recupera {rec['parejo']} de cada 100): basta con olvidar la mezcla mala, y sobre la señal no queda nada que demostrar.")
    if P == "B" and r != "idp" and not dos: h["sigue"] = "-" not in s["apc"] + s["parejoc"]; O.append("La segunda vuelta " + ("corre." if h["sigue"] else "NO corre: en la primera el AOS con estado queda entero bajo un rival sin la señal."))
    h["dif"] = {b: dif(T, "qsana", b) / N for b in (*SIN, "bsana", "apsana")}; h["sube"] = [(*COMP[k], s[k]) for k in ("1", "apc", "parejoc", "3")]; return h, O
def debiles(D, K):
    """En el grupo limpio, cuándo la señal más débil pasa de la mitad de su fuerza sana. Predicho antes de correr para el AOS con estado: entre 400 y 900 generaciones."""
    d = D[[k in K for k in zip(D.mezcla, D.poblacion)]]; g = {b: d[d.brazo == b].gen_fuerza for b in ("qsana", "bsana", "fijac")}
    if not all(len(v) and v.notna().all() for v in g.values()): return ""
    m = {b: v.median() for b, v in g.items()}; n = lambda v: f"{v:.0f} generaciones" if v < 1e9 else "nunca"; s = [[int(z) for z in c[2:].split(",")] for t in d[d.brazo == "qsana"].usa.dropna() for c in t.split() if c[0] == "0"]; a = 100 * sum(v[2] for v in s) / sum(map(sum, s)) if s else float("nan")
    return f" La señal más débil pasa de la mitad de su fuerza sana en {n(m['qsana'])} con el AOS con estado, {n(m['bsana'])} con su gemelo y {n(m['fijac'])} con la mezcla fija; una vez sana la red, el AOS con estado le da {a:.0f} de cada 100 hijos a agregar conexión. Se esperaba entre 400 y 900 generaciones y 15 o 16 hijos." + (" LA EXPLICACIÓN DE LAS SEÑALES DÉBILES ESTÁ MAL: reparte como se calculó y tarda más de 1100." if m["qsana"] > 1100 and a <= 20 else "")
def tres(H, nivel, txt, cabe, claves):
    """Varios robots juntos: {b: (signo, texto)} de «qsana» contra b, con la cuenta de la regla 7 de la 59."""
    return {b: mide(lambda _, b, n: juntos([h["dif"][b] for h in H.values()], n), nivel, cabe, txt)("qsana", b) for b in claves}
def porrobot(H, k): return "por robot: " + "; ".join(f"en {EL[r]}, {PAL[h['s'][k]]}" for r, h in H.items())
def rescate_tres(H):
    """Preguntas 2, 4a y 4b de la B con los robots juntos. Cada frase nombra en qué robots vale."""
    K = tres(H, .99, pn, lambda z: max(-z[1], z[2]) < L.MARGEN, (*SIN, "bsana", "apsana")); si, no = [EL[r] for r, h in H.items() if h["R"]["qsana"]], [EL[r] for r, h in H.items() if not h["R"]["qsana"]]; z, t = segunda({b: K[b][0] for b in SIN}); s = {"2": z if si else "no se lee"}
    F = [f"1 y 2. {'Rescata en ' + y(si) + ('; en ' + y(no) + ' no se demostró' if no else '') + '. Juntos, ' + re.sub('^(y|pero),? ', '', t) if si else 'No se lee: no se demostró que rescate en ningún robot'}: contra el AOS sin estado (AP) sin la señal, {K['apc'][1]} ({porrobot(H, 'apc')}); contra repartir parejo, {K['parejoc'][1]} ({porrobot(H, 'parejoc')})."]
    for k in ("4a", "4b"): b = COMP[k][1]; lee = any(h["R"]["qsana"] or h["R"][b] for h in H.values()); s[k] = K[b][0] if lee else "no se lee"; F.append(f"{k}. {PREG[k]} {Ma(DICE[k][K[b][0]]) if lee else 'No se lee, porque ninguno de los dos rescata'}: {K[b][1]} ({porrobot(H, k)}).")
    if not all(h["dos"] for h in H.values()): F.append("PROVISORIO: hay robots con una sola vuelta, y con ella no se escribe nada a favor.")
    return s, F
def razones(r, D):
    """La cuenta de la prueba A: logaritmo de la razón entre dos brazos, promedio de las 10 mezclas; contra una línea de 40 semillas entra también el error de la línea."""
    import numpy as np
    from scipy.stats import t as TS
    Z = np.log(D[D.mezcla != ""].pivot_table(index="mezcla", columns="brazo", values="examen")); E = {b: (d.mean(), d.std(ddof=1) / len(d) ** .5 / d.mean()) for b in LINEAS[r] for d in [D[(D.mezcla == "") & (D.brazo == b)].examen]}
    def I(a, b, n=.975):
        if a in E: m, s = math.log(E[a][0] / E[b][0]), math.hypot(E[a][1], E[b][1]); k = TS.ppf(.5 + n / 2, 39 * s ** 4 / (E[a][1] ** 4 + E[b][1] ** 4)) * s; return m, m - k, m + k
        return ti(Z[a] - (math.log(E[b][0]) if b in E else Z[b]), n, E[b][1] if b in E else 0.)
    return Z, E, max(E, key=lambda b: E[b][0]), I
CABE = lambda z: z[1] > math.log(.9) and z[2] < math.log(1.1)
def proteger(r, D, P="A"):
    """La regla de la prueba A en un robot. Aquí sólo se decide «aguanta»; lo demás se decide juntando robots y va al lado. En la confirmación, además, los tres puntos de la sección 58."""
    Z, E, ref, I = razones(r, D); u, c8 = UN[r], math.log(.8); c = mide(I, .975, CABE, pc); h = dict(ref=ref, aguanta={b: bool(I(b, ref)[1] > c8) for b in ("qsana", "ap", "apc", "apsana", "parejo", "neat") if (b in Z or b in E) and b != ref}, dif={b: Z["qsana"] - Z[b] for b in Z if b != "qsana"}); x = I("qsana", ref); n = lambda b: f"{E[b][0] if b in E else D[D.brazo == b].examen.mean():.1f} {u}"; ver = lambda b: "aguanta" if h["aguanta"][b] else "no aguanta" if I(b, ref)[2] < c8 else "no se demostró"
    X = {b: c("qsana", b) for b in ("ap", "apc", "parejo", "neat", "bsana", "apsana", "atada") if b in Z or b in E}; h["s"], h["t"] = ({b: v[i] for b, v in X.items()} for i in (0, 1)); F = [f"1. {'Aguanta' if h['aguanta']['qsana'] else 'No aguanta' if x[2] < c8 else 'No se demostró que aguante'} en {EL[r]}: {n('qsana')} contra {n(ref)} de la {NB[ref] if ref != 'neat' else 'línea de ' + NB[ref]}, {pc(x)} (se pide que todo el intervalo quede sobre −20 %). Con la misma cuenta: " + "; ".join(f"{NB[b]}, {pc(I(b, ref))}, {ver(b)}" for b in h["aguanta"] if b != "qsana") + "."]
    F.append("Al lado, por robot no decide. El AOS con estado contra " + "; ".join(f"{NB[b]}, {v}" for b, v in h["t"].items()) + "."); 
    if "ap35" in Z: x = I("ap35", "ap"); h["maquina"] = bool(x[1] <= 0 <= x[2]); F.append(f"Comprobación de máquina. El AOS sin estado (AP) de la sección 35, con las mismas mezclas y semillas, da {n('ap35')} en xi y {n('ap')} en mullo: {pc(x)}. " + ("No se ve que la máquina cambie algo." if h["maquina"] else "LAS DOS MÁQUINAS NO DAN LO MISMO: las frases 1 y 2 no se escriben hasta repetir en xi la referencia que usan."))
    h["sube"] = [(a, b, c(a, b)[0]) for a, b in (("qsana", "seguir"), ("qsana", "ap"), ("apsana", "apc")) if a in Z and b in Z]
    if P == "A2": q = {b: I("qsana", b) for b in ("seguir", "ap", "parejo")}; h["58"] = dict(puerta=I("seguir", "parejo")[0] <= c8, protege=q["seguir"][1] > 0, supera=q["ap"][1] > 0, cae=[n for b, n in (("ap", "AP"), ("parejo", "repartir parejo")) if I("qsana", b, .95)[2] < 0]); F.append(f"Sección 58: contra la mezcla mala, {pc(q['seguir'])}, {'protege' if h['58']['protege'] else 'no se demostró que proteja'}" + ("" if h["58"]["puerta"] else " (puerta cerrada: ahí no hay de qué proteger)") + f"; contra AP, {pc(q['ap'])}, {'rinde más' if h['58']['supera'] else 'no se demostró que rinda más'}" + (f"; queda entero bajo {y(h['58']['cae'])}" if h["58"]["cae"] else "") + ".")
    return h, F
def proteger_tres(H, P):
    """La regla de la prueba A con los robots juntos (A2 = la confirmación, sólo con sus corridas). La frase principal es la de Hopper y Walker2d; en el péndulo sólo se pide no perder."""
    si = [r for r in H if H[r]["aguanta"]["qsana"]]; tod = [b for b in ("ap", "apc", "apsana", "parejo") if all(H[r]["aguanta"].get(b) for r in H)]; esta = lambda b, G3=H: all(b in h["dif"] for h in G3.values()); K = tres(H, .975, pc, CABE, [b for b in ("ap", "apc", "parejo", "bsana", "apsana", "atada") if esta(b)]); s = {"1": len(si)}
    F = [f"1. Aguanta en {len(si)} de los tres robots" + (f": {y(EL[r] for r in si)}" if si else "") + "." + ((f" Es el único que aguanta en los tres{', de los que corrieron en los tres' if P == 'A2' else ''}." if not tod else f" No es el único: también {y(NB[b] for b in tod)}.") if len(si) == 3 else "")]
    HW = {r: H[r] for r in ("hopper", "walker")}; J = tres(HW, .975, pc, CABE, [b for b in ("ap", "apc", "parejo") if esta(b, HW)]); nom = dict(ap="AP de hoy", apc="AP con los dos arreglos"); q = {b: J[b][0] for b in nom if b in J}; z = next((z for z in "-=?" if z in q.values()), "+"); par = J["parejo"][0]; pen = H["idp"]["s"]["ap"]; s.update({"2": z, "parejo": par, "péndulo": pen}); L2 = [nom[b] for b in q if q[b] == z]
    F.append("2 (principal). " + {"+": "En Hopper y Walker2d protege más que el AOS sin estado", "-": f"En Hopper y Walker2d protege menos que {y(L2)}", "=": f"En Hopper y Walker2d protege lo mismo que {y(L2)}", "?": f"No se demostró que en Hopper y Walker2d proteja más que el AOS sin estado: no se separa de {' ni de '.join(L2)}"}[z] + ({"=": ", y hace lo mismo que repartir parejo: ahí el AOS con estado no cuesta nada, y el AOS sin estado de hoy sí", "+": ", y más que repartir parejo", "-": ", pero menos que repartir parejo", "?": "; si rinde lo mismo que repartir parejo no se puede decir"}[par] if z == "+" else "") + ": " + "; ".join(f"contra {n}, {J[b][1]}" for b, n in (*nom.items(), ("parejo", "repartir parejo")) if b in J) + "." + (f" EN EL PÉNDULO PIERDE contra AP de hoy ({H['idp']['t']['ap']}): así no se escribe." if pen == "-" else f" En el péndulo no pierde contra AP de hoy ({H['idp']['t']['ap']})."))
    F.append("Al lado, los tres robots juntos: " + "; ".join(f"contra {n}, {K[b][1]}" for b, n in (*nom.items(), ("parejo", "repartir parejo")) if b in K) + ".")
    for k in ("4a", "4b"):
        if COMP[k][1] in K: s[k], t = K[COMP[k][1]]; F.append(f"3, pregunta {k}. {PREG[k]} {Ma(DICE[k][s[k]])}: {t}." + (" Si la prueba B dice otra cosa, se escriben las dos." if k == "4a" else ""))
    if "atada" in K: s["4"], t = K["atada"]; F.append(f"4. {dict(zip('+=-?', ('Aprender protege más que prohibir', 'Para proteger basta con prohibir', 'Prohibir protege más que aprender', 'No se puede decir si aprender protege más que prohibir')))[s['4']]}: {t}.")
    if P == "A2":
        X = {r: h["58"] for r, h in H.items()}; con = [r for r in X if X[r]["puerta"]]; mas = [r for r in HW if X[r]["supera"]]; no = [r for r in con if not X[r]["protege"]]; cae = [f"{EL[r]} ({y(X[r]['cae'])})" for r in X if X[r]["cae"]]; s["58"] = bool(con and mas and not no and not cae)
        F.append("Sección 58. " + (f"SE LOGRA: protege en {'los tres robots' if len(con) == 3 else y(EL[r] for r in con)} y en {y(EL[r] for r in mas)} rinde más que el AOS sin estado" if s["58"] else "NO se logra: " + "; ".join([f"no protege en {y(EL[r] for r in no)}"] * bool(no) + ["no supera al AOS sin estado en Hopper ni en Walker2d"] * (not mas) + [f"queda debajo en {y(cae)}"] * bool(cae) + ["no hay de qué proteger en ningún robot"] * (not con))) + ".")
    F.append("5. PROVISORIO: nada de esto se escribe a favor en la tesis sin repetirlo (sección 58). La versión se elige en el taller y la que gane se confirma una sola vez, con 10 semillas nuevas por mezcla (A2); si gana otra, esto queda como visto una vez y sin confirmar. De aquí no sale que haga falta aprender: en el péndulo, una mezcla fija que le da la mitad de los hijos a agregar conexión llega a 38.6 s desde las mismas mezclas (58.3)." if P == "A" else "5. Es la confirmación: sólo corridas nuevas."); return s, F
def malas(r, D):
    """La pregunta 5 en la prueba C, cada situación por su lado: el AOS con estado contra la mezcla fija, semilla con semilla."""
    N, h, F = SANO[r][0], dict(s={}), []
    for s, d in D[D.nueva].groupby("mezcla", sort=False):
        T = d.pivot_table(index="poblacion", columns="brazo", values="examen"); c = mide(lambda a, b, n: ti(T[a] - T[b], n), .99, lambda z: max(-z[1], z[2]) < L.MARGEN * N, lambda x: de(x, UN[r])); X = {b: c("qsana", b) for b in ("fijac", "apsana", "apc", "parejoc")}; lee = max(T.qsana.mean(), T.fijac.mean()) >= N / 2; h["s"][s] = X["fijac"][0] if lee else "no se lee"
        F.append(f"5, {SIT[s][0]}. {PREG['5']} {Ma(DICE['5'][X['fijac'][0]]) if lee else 'No se lee, porque los dos se hunden'}: {X['fijac'][1]}. Al lado, " + "; ".join(f"contra {NB[b]}, {X[b][1]}" for b in ("apsana", "apc", "parejoc")) + ".")
    return h, F
def taller(r, D):
    """La nota de la sección 58 en un robot: el promedio de los 30 exámenes como parte del nivel de referencia. La unidad del intervalo es la mezcla."""
    N = SANO[r][0]; x = ti(D.groupby("mezcla").examen.mean() / N, .95); return dict(nota=x[0]), [f"Taller de la sección 58: {x[0]:.2f} [{x[1]:.2f}, {x[2]:.2f}] del nivel de referencia ({D.examen.mean():.1f} de {N:.1f} {UN[r]}; {len(D)} corridas)."]
def reparto(D, b): v = [sum(z) for z in zip(*([int(z) for z in c.split(":")[1].split(",")] for t in (D[D.brazo == b].usa.dropna() if "usa" in D else ()) for c in t.split()))]; return [z / sum(v) for z in v] if sum(v) else []      # qué parte de los hijos recibió cada operador, sumadas todas sus corridas
def dosis(D, b): return ",".join(f"{z:.6f}" for z in reparto(D, b)) or "sin dato"      # esa mezcla, en el orden de --probs
def hundirse(robots):
    """Punto 8 de la sección 62: ¿en cuántas situaciones queda cada método bajo la mitad de la referencia? Sólo con las pruebas completas. AP y repartir parejo, con los mismos dos arreglos cuando ese brazo se corrió."""
    C = {}; de4 = dict(A="las 10 peores mezclas", B="la red ya dañada", **{c: SIT[c][0] for c in SIT}); BR = dict(qsana=("qsana",), ap=("apc", "ap"), parejo=("parejoc", "parejo"), fijac=("fijac",), neat=("neat",)); nom = dict(ap="el AOS sin estado (AP)", parejo="repartir parejo", fijac="la mezcla fija escrita a mano", neat="NEAT con sus tasas")
    for r in robots:
        for P in "ABC":
            D, mal = carga(P, r)
            if not mal:
                N = razones(r, D)[1:3] if P == "A" else None; N = N[0][N[1]][0] if N else SANO[r][0]
                for c, d in (D.groupby("mezcla") if P == "C" else [(P, D)]): C[r, c] = {k: d[d.brazo == b].examen.mean() / N for k, B in BR.items() for b in [next((b for b in B if (d.brazo == b).any()), None)] if b}
    malo = {b: [k for k, v in C.items() if b in v and v[b] < .5] for b in BR}; hay = {b: sum(b in v for v in C.values()) for b in BR}; lug = lambda K: y(f"{de4[s]} ({NOM[r]})" for r, s in K); sit = {s for _, s in C}; no = not malo["qsana"]; h = dict(casillas=len(C), no=no, unico=bool(no and malo["ap"] and malo["parejo"] and malo["fijac"]), malo=malo)
    t = f"8. {'Un solo método, el AOS con estado, no se hunde en ninguna de las ' + ('cuatro situaciones' if len(sit) == 4 else f'{len(C)} casillas corridas') if no else 'El AOS con estado se hunde en ' + lug(malo['qsana'])} (hundirse: menos de la mitad de la referencia). Casillas leídas, {len(C)}: {lug(C)}."
    return h, [t + (" Y es el único: " if h["unico"] else " No es el único: " if no else " Los demás: ") + "; ".join(f"{nom[b]}, " + (f"se hunde en {lug(malo[b])}" if malo[b] else f"en ninguna de {hay[b]}") for b in nom if hay[b]) + "." + (" Una sola mezcla fija, escrita a mano y con la máscara, tampoco se hunde." if no and hay["fijac"] and not malo["fijac"] else "")]
OPN = dict(zip(G.OPS, ("perturbar todos los pesos", "cambiar un peso", "agregar conexión", "agregar neurona", "prender o apagar conexión", "cambiar el signo", "cambiar el tipo de neurona", "cambiar la corriente de fondo", "cambiar la constante de tiempo", "borrar conexión", "borrar neurona")))
def cabecera(r, P): return f"   {'':47s} {'':12s} |  terminan, de cada 100     |" + (f" {'recuperan':^12s}| generaciones hasta" if P in "BE" else " sana, %") + f"\n   {'':47s} {'examen':12s} |  sanas  llenas  sin sensor |" + (f" {S.QUE.get(r, '-').replace('las ', ''):^12s}|   sana  <32 ocultas" if P in "BE" else " de la corrida")
def fila_tabla(D, b, r, P, nota=""):
    """Una fila: examen con su error y con qué red termina (clases de la 60.7)."""
    d = D[D.brazo == b]; k = dict(A="mezcla", B="mezcla", E="poblacion").get(P[0]); g = d.groupby(k).examen.mean() if k and d[k].nunique() > 1 and not (P[0] == "A" and (d.mezcla == "").all()) else d.examen; c = d.clase; w = lambda ok, v, n, k=0: f"{f'{v():.{k}f}' if ok else '-':>{n}s}"; o = f"   {'seguir como venía' if P == 'E' and b == 'seguir' else NB[b]:47s} {g.mean():5.1f} ± {g.std(ddof=1) / len(g) ** .5:3.1f} {UN[r]} |" + "".join(w(c.notna().all(), lambda: 100 * (c == k).mean(), n) for k, n in (("sana", 7), ("llena", 8), ("falta", 12))) + " |"
    if P in "BE": p = d[d.tienen_ini <= .5] if S.VIT[r] else d[:0]; o += w(len(p) and p.tienen_fin.notna().all(), lambda: 100 * (p.tienen_fin > .5).mean(), 8) + "     |" + "".join(w(d[k].notna().all(), d[k].median, n).replace("inf", "nunca").rjust(n)[-n:] for k, n in (("gen_sana", 7), ("gen_vacia", 9)))
    else: o += w(d.tiempo_sana.notna().all(), lambda: 100 * d.tiempo_sana.mean(), 8)
    return o + ("     " + nota if nota else "")
def hijos(D, b):
    """A qué operadores fueron los hijos según cómo estaba la población (o en total, si ese brazo no lleva la cuenta)."""
    U = {}
    for t in D[D.brazo == b].usa.dropna():
        for c in t.split(): k, v = c.split(":"); U[k] = [a + int(z) for a, z in zip(U.get(k, [0] * 11), v.split(","))]
    if not U: return "sin dato"
    n = sum(map(sum, U.values())); U.setdefault("t", [sum(v) for v in zip(*U.values())]); c = {"0": "con la red sana", "1": "si sobran neuronas", "2": "si hay sensores sueltos", "3": "si pasan las dos cosas", "t": "en promedio"}; q = lambda v: ", ".join(f"{OPN[G.OPS[i]]} {100 * v[i] / sum(v):.0f} %" for i in sorted(range(11), key=lambda i: -v[i])[:3] if v[i] >= .15 * sum(v)) or "repartidos, ninguno llega a 15 %"
    return "; ".join(f"{c[k]}{f' ({100 * sum(v) / n:.0f} %)' if k != 't' else ''}, {q(v)}" for k, v in sorted(U.items()) if sum(v) >= .02 * n)
def mueven(D, b):
    """Cuántos hijos mueven los pesos: es lo primero que se mira si el AOS con estado pierde contra la mezcla fija."""
    v = reparto(D, b); return f"; mueven los pesos {100 * v[0]:.0f} de cada 100" if v else ""
def mecanismo(d, b, r, P):
    """Un renglón por brazo nuevo: redes sanas de la 60.7, cruces empatados, ocultas que pierde por tramo de 75 generaciones, fuerza de la señal más débil y a quién le dio los hijos."""
    x = d[d.brazo == b]; o = f"{NB[b]}: {100 * x.redes_sanas.mean():.0f} de cada 100 redes sanas" + (f"; empatan {100 * x.empatan.sum() / x.cruces.sum():.0f} de cada 100 cruces" if x.cruces.sum() > 0 else "") + (f" ({100 * x.empatan_llena.sum() / x.cruces_llena.sum():.0f} hasta vaciar la red)" if P in "BE" and x.cruces_llena.sum() > 0 else ""); v = x[(x.ocultas_ini > 32) & (x.gen_vacia > 0) & (x.gen_vacia < 1e9)] if P in "BE" else x[:0]
    return o + (f"; vacía {len(v)} de {(x.ocultas_ini > 32).sum()} llenas, {((v.ocultas_ini - 32) / v.gen_vacia * 75).median():.0f} ocultas por tramo" if len(v) else "") + (f"; nivel al final, {x.nivel_fin.mean():.1f} {UN[r]}" if x.nivel_fin.notna().all() else "") + (f" ({x.nivel_750.mean():.1f} con las últimas 750)" if x.nivel_750.notna().all() else "") + (f"; señal más débil, {x.fuerza_fin.mean():.2f} de una red sana" if r == "idp" and x.fuerza_fin.notna().all() else "") + (f" ({f'llega a la mitad a las {x.gen_fuerza.median():.0f} generaciones' if x.gen_fuerza.median() < 1e9 else 'casi nunca llega a la mitad'}; no llega en {(x.gen_fuerza > 1e9).sum()} de {len(x)} corridas" + (f"; termina en {x.debil_fin.mean():.2f}" if x.debil_fin.notna().all() else "") + ")" if P in "BE" and x.gen_fuerza.notna().all() else "") + f". Hijos: {hijos(d, b)}{mueven(d, b)}"
def explica(D, pares):
    """Si el examen sube y la red no queda más sana, la explicación está mal; si la red queda más sana y el examen no sube, falta algo que la señal no ve. Las dos se dicen."""
    s = {b: 100 * (d.clase == "sana").mean() if d.clase.notna().all() else None for b, d in D.groupby("brazo")}; o = []
    for a, b, z in pares:
        if s.get(a) is None or s.get(b) is None: continue
        t = f"deja sanas {s[a]:.0f} de cada 100 corridas contra {s[b]:.0f}"
        if z == "+": o.append(f"{NB[a]} le gana a {NB[b]} y {t}" + ("" if s[a] > s[b] else ": LA RED NO QUEDA MÁS SANA, ASÍ QUE LA EXPLICACIÓN ESTÁ MAL"))
        elif s[a] >= s[b] + 20: o.append(f"{NB[a]} {t} de {NB[b]} y no le gana: LA RED QUEDA MÁS SANA Y EL EXAMEN NO SUBE, ASÍ QUE FALTA ALGO QUE LA SEÑAL NO VE")
    return o
ORDEN = "seguir seguirm parejo parejoc neat ap ap35 apm apc apsana atada reparar fijar fijac gemelo q qsanav bsana qsana mejor optuna".split(); QUE = dict(A="proteger desde el inicio, las 10 peores mezclas", A2="proteger, confirmación con semillas nuevas", B="rescatar una red ya dañada", C="otras malas configuraciones", E="rescatar al NEAT de siempre", T="el taller, para elegir versión")
def leer(P, robots):
    """Tabla, regla y mecanismo de cada robot completo; de los demás dice sólo qué falta. Devuelve los hechos."""
    H = {}
    for r in robots:
        D, mal = carga(P, r); print(f"\n== {NOM[r]}, prueba {P}: {QUE[P]}")
        if mal: print("   NO SE LEE: " + "; ".join(mal)); continue
        ref = razones(r, D)[2] if P[0] == "A" else None; partes = list(D.groupby("mezcla", sort=False)) if P == "C" else [("", D)]
        for s, d in partes:
            print(cabecera(r, P) + (f"\n  {SIT[s][0]}:" if s else ""))
            for b in [b for b in ORDEN if (d.brazo == b).any()]: print(fila_tabla(d, b, r, P, "<- cota de abajo" if b == "seguir" else "<- sólo comprueba la máquina" if b in ("seguirm", "ap35") else "<- cota de arriba" if b == ref else "* bajo la mitad" if P == "C" and d[d.brazo == b].examen.mean() < SANO[r][0] / 2 else ""))
            if P[0] != "A": print(f"   {'empezar de nuevo con la mejor mezcla conocida' if P in 'BE' else 'media corrida normal, mejor mezcla conocida':47s} {SANO[r][0]:5.1f} ± {SANO[r][1]:3.1f} {UN[r]}  <- cota de arriba" + (f"\n   {'red sin evolucionar':47s} {dict(idp=.7, hopper=.7, walker=.2)[r]:5.1f}       {UN[r]}  <- cota de abajo" if P in "CT" else ""))
        if r == "idp" and P != "T": print("   Lo nuevo corrió en xi. De mullo son: " + dict(A="la mezcla mala, repartir parejo, el AOS sin estado (AP) de hoy y las líneas de Optuna y de NEAT", A2="la mezcla mala y las líneas de Optuna y de NEAT", B="los brazos de la sección 59", C="ninguno; la sección 39 corrió en xi", E="los brazos de la sección 63")[P] + ", y el nivel de empezar de nuevo." * (P in "BCE") + "." * (P[0] == "A"))
        if not S.VIT[r]: print(f"   En {NOM[r]} ningún sensor es irreemplazable: aquí «sanas» sólo mira las neuronas.")
        if P == "B" and 2 in set(D.vuelta) and r != "idp": print("   Los rivales con nuestro cruce sólo corrieron la primera vuelta; los demás, las dos.")
        h, F = proteger(r, D, P) if P[0] == "A" else malas(r, D) if P == "C" else taller(r, D) if P == "T" else rescate(r, D, P); H[r] = h
        print("\n".join("  " + f for f in F) + "\n  Mecanismo (redes sanas = de las 20 finales, las que no perdieron un sensor sin reemplazo ni pasan de 32 ocultas; nivel al final = el mejor de cada generación en los episodios reservados, últimas 375: llegar tarde y rendir menos son cosas distintas):")
        for s, d in partes:
            for b in [b for b in ORDEN if (d.nueva & (d.brazo == b)).any()]: print(f"   {Ma(SIT[s][0]) + ', ' if s else ''}{mecanismo(d, b, r, P)}")
        print("".join(f"   {t}\n" for t in explica(D, h.get("sube", []))) + (f"   Dosis promedio del AOS con estado, en el orden de --probs: {dosis(D, 'qsana')}\n" if P in "BE" else ""), end="")
    J = {r: h for r, h in H.items() if P[0] == "A" or P == "B" and h["puerta"]}
    if P[0] == "A" and len(J) == 3 or P == "B" and len(J) > 1: s, F = proteger_tres(J, P) if P[0] == "A" else rescate_tres(J); H["juntos"] = s; print(f"\n== {'Los tres robots' if len(J) == 3 else y(NOM[r] for r in J)} juntos\n" + "\n".join("  " + f for f in F))
    elif P[0] == "A" and H: print(f"\n  Las preguntas 2 a 4 se leen con los tres robots: falta {y(EL[r] for r in ROB if r not in J)}.")
    if P == "T" and len(H) == 3: p = min(H, key=lambda r: H[r]["nota"]); H["nota"] = H[p]["nota"]; print(f"\n  Nota de esta versión: {H['nota']:.2f}, la de su peor robot ({NOM[p]}). Gana la nota más alta de todas las versiones; si dos quedan a menos de 0.03, la que aprende menos números. La que gane se confirma una sola vez (sección 58).")
    if P == "C" and H: h, F = hundirse(robots); H["8"] = h; print("\n" + "\n".join("  " + f for f in F))
    print("\n  Sólo dos frases son principales: la 2 de la B en el péndulo y la 2 de la A. Todo lo demás es secundario." if P != "T" else ""); return H
# ---------------------------------------------------------------- figura
FILAS = {k: v.split() for k, v in dict(A="qsana bsana apsana apc atada ap neat parejo", B="qsana bsana apsana apc parejoc fijac ap", C="qsana apsana apc parejoc fijac neat", E="qsana bsana apsana apc parejoc fijac ap").items()}; NF = dict(qsana="AOS con estado, señal nueva", bsana="el mismo, tabla de una sola fila", apsana="AOS sin estado, señal nueva", apc="AOS sin estado, sin la señal", atada="mezcla mala con prohibiciones", fijac="mezcla fija, escrita a mano", ap="AOS sin estado de hoy", parejo="repartir parejo", parejoc="repartir parejo", neat="NEAT con sus tasas")
TIT = dict(A=("Desde una mezcla mala: ¿quién protege la red?", "Corridas enteras desde las 10 peores de 100 mezclas. Punto chico: una mezcla. Barra: intervalo de 97.5 %.", .975), B=("La red ya venía dañada: ¿quién la rescata?", "Todos siguen desde las mismas redes dañadas, a la mitad de la corrida. Punto chico: una mezcla. Barra: intervalo de 99 %.", .99),
           C=("Otras malas configuraciones: ¿quién aguanta?", "Media corrida desde cero. Punto chico: una corrida. Barra: intervalo de 95 %.", .95), E=("El NEAT de siempre, lleno de neuronas: ¿quién lo rescata?", "Un cuarto de corrida más desde las mismas 40 poblaciones. Punto chico: una población. Barra: intervalo de 99 %.", .99))
def figura(P, robots, sale=None, titulo=None):
    """Una fila por brazo: puntos chicos, promedio con su intervalo, las dos cotas y, a la derecha, cuántas corridas terminan con la red sana. Sólo robots completos."""
    import textwrap, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.patheffects import withStroke
    INK, TXT, BG, ORA, AZU, GRI, CLA = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#2A5FA5", "#8A93A0", "#C3C8CE"; COL = dict(qsana=AZU, q=AZU, apsana=ORA, apc=ORA, ap=ORA); X = []
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "xtick.color": TXT, "ytick.color": INK, "text.color": TXT, "axes.labelcolor": TXT, "axes.edgecolor": "#C9CDD3", "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
    for r in robots:
        D, mal = carga(P, r)
        if mal: print(f"{NOM[r]}: no se dibuja; " + "; ".join(mal)); continue
        n = dict(idp="Doble péndulo").get(r, NOM[r]) + (": una sola vuelta" if P == "B" and 2 not in set(D.vuelta) else ""); alto = D[(D.mezcla == "") & (D.brazo == razones(r, D)[2])].examen.mean() if P == "A" else SANO[r][0]
        X += [(r, f"{n}: {SIT[s][0]}", d, dict(idp=.7, hopper=.7, walker=.2)[r], "sin evolucionar", alto, "una corrida normal") for s, d in D.groupby("mezcla", sort=False)] if P == "C" else [(r, n, D, D[D.brazo == "seguir"].examen.mean(), "seguir igual", alto, "mejor referencia" if P == "A" else "empezar de nuevo")]
    if not X: sys.exit("Ninguna prueba completa que dibujar")
    br = FILAS[P][::-1]; w = 5.4 * len(X) + 3.6; t, sub, niv = TIT[P]; sub = textwrap.wrap(sub, int(w * 9.6)); H = 2.35 + .25 * len(sub) + .62 * len(br); fig, ax = plt.subplots(1, len(X), figsize=(w, H), squeeze=False); fig.subplots_adjust(left=3.1 / w, right=1 - 1. / w, top=1 - (1.75 + .25 * len(sub)) / H, bottom=.75 / H, wspace=.30)
    for a, (r, nom, D, bajo, nb, alto, na) in zip(ax[0], X):
        tope, paso = dict(idp=(50, 10)).get(r, (20, 4)); a.set_xlim(0, tope); a.set_ylim(-.5, len(br) - .3); a.set_xticks(range(0, tope + 1, paso)); a.set_yticks(range(len(br)), [NF[b] for b in br] if a is ax[0][0] else [""] * len(br)); a.tick_params(length=0); a.grid(axis="x", color="#E3E3DE", lw=.8); a.set_axisbelow(True); a.set_xlabel("segundos en pie" if r == "idp" else "metros")
        a.set_title(nom, loc="left", fontsize=17, color=INK, fontweight="bold", pad=44); a.text(tope * 1.12, len(br) - .25, "terminan\nsanas, %", ha="center", va="bottom", fontsize=12, linespacing=1.05)
        for x, e, h in ((bajo, nb, "right"), (alto, na, "left")): cerca = alto - bajo < .32 * tope; a.plot([x, x], [-.5, len(br) - .4], color=TXT, lw=1.5, ls=(0, (5, 3)), zorder=1); a.text(x if cerca else max(x, tope * .09), len(br) - .25, f"{e}\n{x:.1f} {UN[r]}", ha=h if cerca else "center", va="bottom", fontsize=12, linespacing=1.05)
        for k, b in enumerate(br):
            d = D[D.brazo == b]
            if not len(d): continue
            linea = P == "A" and b == "neat"; x = d.groupby("mezcla" if P in "AB" else "poblacion").examen.mean() if P in "ABE" and not linea else d.examen; m, lo, hi = ti(x, niv); c = COL.get(b, GRI)
            if not linea: a.plot(x, [k] * len(x), "o", ms=6, color=CLA, mec=BG, mew=.8, zorder=2)
            a.plot([max(0, lo), hi], [k, k], color=c, lw=3, solid_capstyle="round", zorder=3); a.plot(m, k, "o", ms=14, color=c, mec=BG, mew=2, zorder=4); a.annotate(f"{m:.1f}", (m, k), xytext=(0, 11), textcoords="offset points", ha="center", va="bottom", fontsize=13, color=INK, fontweight="bold", zorder=5, path_effects=[withStroke(linewidth=4, foreground=BG)])
            a.text(tope * 1.12, k, f"{100 * (d.clase == 'sana').mean():.0f}" if d.clase.notna().all() else "–", ha="center", va="center", fontsize=14, color=INK)
    for e, b in zip(ax[0][0].get_yticklabels(), br): e.set_fontweight("bold" if b == "qsana" else "normal")
    fig.text(.25 / w, 1 - .42 / H, titulo or t, fontsize=21, color=INK, fontweight="bold"); fig.text(.25 / w, 1 - .62 / H, "\n".join(sub), fontsize=15, va="top"); sale = sale or f"results/figs_azar100/sana_{P}.png"; fig.savefig(sale, dpi=110); plt.close(fig); print("->", sale)
if __name__ == "__main__":
    a = sys.argv[1:]; P = a[1] if len(a) > 1 else ""; R = a[2:] or (["idp"] if P[:1] == "E" else list(ROB)); que = dict(prueba=[escribe, "A A2 B B2 C E E2 T"], exportar=[exporta, "A A2 B C E T"], leer=[leer, "A A2 B C E T"], figura=[figura, "A B C E"]).get(a[0] if a else "")
    if not que or P not in que[1].split() or not set(R) <= set(ROB): print(__doc__)
    elif a[0] in ("prueba", "exportar"):
        for r in R: que[0](P, r)
    else: que[0](P, R)
