#!/usr/bin/env python3
"""¿Quién arregla al NEAT de siempre?, en los tres robots. Las 40 corridas de cada robot con las tasas estándar, que terminaron llenas de neuronas, siguen de varias formas desde la generación 7500, cada una desde las mismas 20 redes y con la misma semilla: un cuarto de corrida más en el péndulo y media en Hopper y Walker2d.
La regla es la de logs/trabajo/siempre3/diseno/seccion_borrador.md (sección 65). El molde, la sección 63 (analysis/siempre.py).

  python3 analysis/siempre3.py prepara <robot>      donde estén las 40 corridas terminadas (mullo o xi): runs_cluster/SIEMPRE_pob_<robot>/ con enlaces a ellas. Se niega si falta alguna. No copia ni toca nada de ellas
  python3 analysis/siempre3.py escribe <robot>      los archivos de data/ciclo que son de esta prueba, con la segunda semilla aparte. No lanza nada
  python3 analysis/siempre3.py exportar <robot> [archivos]   donde corrieron las ramas (en xi, con srun) -> results/siempre3_<robot>.csv, una fila por rama. No escribe nada si falta una rama o si alguna no es la que tenía que ser. Si la segunda semilla ya partió, la pide entera
                                                    Con archivos («exportar idp SIEMPRE SIEMPREf») saca sólo las ramas de ésos: es para cuando una parte corrió en mullo y otra en xi. «leer» junta los pedazos y se niega si no están todos
  python3 analysis/siempre3.py costo <robot> [archivos]      en la misma máquina, después de exportar -> results/costo_red/siempre3_<robot>.csv: cuánto trabaja la mejor red de cada rama. Usa 8 hebras unos minutos y no evoluciona nada
  python3 analysis/siempre3.py leer [robots]        en el notebook: tabla, frases de la regla y mecanismo. Se niega si un robot no está completo. Con una sola semilla dice si corre la segunda, y no escribe nada a favor
  python3 analysis/siempre3.py ensayo               datos inventados: ¿sale cada frase cuando debe?, y ¿cada cuánto sale una frase a favor con todo igual?
  python3 analysis/siempre3.py figura [robots]      results/figs_azar100/siempre3.png, un panel por robot. «figura inventado <carpeta>» la hace con datos inventados

Los brazos, las semillas, el largo, de qué archivo sale cada rama y los números de la regla se cambian sólo en las tablas de aquí abajo."""
import collections, csv, glob, hashlib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import genera_prueba as G, lee_rescate as L, rescate_sensores as S, siempre as V
os.chdir(G.NS); ROB, ENV, ESC, UN, NOM, EL, INI, SANO = L.ROB, L.ENV, L.ESC, L.UN, L.NOM, L.EL, L.INI, L.SANO
POB = range(851, 891); G0, TE, REEVAL = 7500, 75, 10
# ================================================================ TABLAS: lo que el diseño puede cambiar
SEM = dict(idp=8000, hopper=8100, walker=8200)                               # la población 851 lleva la semilla SEM + 1, y la 890, SEM + 40; la misma en todos los brazos
LARGO = dict(idp=1875, hopper=3750, walker=3750)                             # generaciones que sigue cada rama: un cuarto de corrida en el péndulo, como la 63, y media en los otros dos
EST = V.EST; ARR = " --op-mask --tie-rule chica"                             # las tasas estándar, y los dos arreglos del programa: la máscara y la regla de empates del NEAT original
def tabla(estado): return f"--selector q --q-estado {estado} --premio-sana 1 --premio solo-sana --q-reparto softmax --q-temp 0.1 --rl-alpha 0.1 --rl-gamma 0.2{ARR} --probs {EST}"
AP = G.AP.replace("@{m}", EST)
BR = dict(                                                                   # brazo: (hebras, opciones, cómo se llama en el texto). {r} es el robot
    qsana=(2, tabla("sana"), "AOS con estado (Q-learning)"),
    bsana=(2, tabla("nada"), "su gemelo, que no separa por estado"),
    apsana=(2, AP + " --premio-sana 1" + ARR, "AOS sin estado (AP) con la señal nueva"),
    ap=(4, AP, "AOS sin estado (AP)"),
    apc=(4, AP + ARR, "AOS sin estado (AP) con los dos arreglos"),
    parejo=(4, G.FIJOS["parejo"], "repartir parejo"),
    parejoc=(4, G.FIJOS["parejo"] + ARR, "repartir parejo con los dos arreglos"),
    reparar=(2, G.REPARAR, "mezcla fija escrita a mano"),
    reparac=(2, G.REPARAR + " --tie-rule chica", "mezcla fija escrita a mano con los dos arreglos"),
    fija=(2, V.FIJA, "mezcla fija escrita a mano que borra más"),
    fijac=(2, V.FIJA + " --tie-rule chica", "mezcla fija escrita a mano que borra más con los dos arreglos"),
    seguir=(4, f"--selector static --probs {EST}", "seguir como venía"),
    q=(2, f"--selector static --probs {EST} --policy data/politica/rescate/rq_{{r}}.txt --op-mask", "tabla entrenada antes"),
    gemelo=(2, f"--selector static --probs {EST} --policy data/politica/rescate/rg_{{r}}.txt --op-mask", "gemelo de la tabla entrenada"))
R13, R16 = "build/neat_snn_R13", "build/neat_snn_R16"
MD5 = {R13: dict(mullo="867ba1da66d091393f172022822d56ca", xi="489321d716e9567ee67c93eca88c5251"), R16: dict(mullo="b25c326d3f65bc40326c01a6c1697583", xi="b83f9edd22d5340fe76ed6319066411d")}      # el mismo código, compilado en cada máquina
POL = dict(idp={b: m for b, (_, m) in V.POL.items()}, hopper={}, walker={})  # md5 de las tablas entrenadas. Al anotar las de un robot, sus dos brazos entran solos, en su propio archivo
FIJA = "fijac"                                                               # qué mezcla escrita a mano corre con los dos arreglos: "fijac" (borra lo mismo que la tabla) o "reparac" (la de la 59)
NUEVOS = f"seguir ap parejo reparar qsana bsana apc parejoc {FIJA}"
E_ENTERA = os.path.exists("data/ciclo/SANAE2_idp.txt")                       # ¿la prueba E de la 62.1 ya lleva los seis brazos y dos semillas? Ese archivo aparece al instalar su versión corregida. Entonces SIEMPRE3c no corre, y todo eso sale de SANAE y SANAE2
E_SEIS = "qsana bsana apsana apc parejoc fijac"
# De qué archivo de data/ciclo sale cada brazo y con qué binario; al final, si no es la semilla de SEM, con cuál (o cuáles) parte. Este programa sólo escribe los que empiezan con SIEMPRE3
SALE = dict(idp=[("SIEMPRE", R13, "seguir ap parejo reparar gemelo q")] + ([("SANAE", R16, E_SEIS), ("SANAE2", R16, E_SEIS, (8040,))] + [("SIEMPRE3c", R16, FIJA)] * (FIJA not in E_SEIS.split()) if E_ENTERA else [("SANAE", R16, "qsana bsana"), ("SIEMPRE3c", R16, f"apc parejoc {FIJA}")]) + [("SIEMPREf", R13, "fija")] * (FIJA == "fijac"), hopper=[("SIEMPRE3", R16, NUEVOS)], walker=[("SIEMPRE3", R16, NUEVOS)])
SEGUNDA = {r: ("SIEMPRE3b", R16, NUEVOS.replace("reparar ", ""), (z,)) for r, z in (("hopper", 8140), ("walker", 8240))}      # la segunda semilla: corre sólo si la primera lo pide, y sin «reparar», que no decide
for _r in ("hopper", "walker"): SALE[_r] += [("SIEMPRE3q", R16, "q gemelo")] * bool(POL[_r])
# La regla de lectura: qué brazo hace cada papel, y con qué números
DECIDE, RIVAL, GEMELO, SIN = "qsana", ("ap", "parejo"), "bsana", ("apc", "parejoc")      # el que decide; a quiénes les tiene que ganar, además de seguir igual; su gemelo; y los que llevan los mismos dos arreglos y no la señal
TALCUAL = dict(apc="ap", parejoc="parejo", reparac="reparar", fijac="fija")  # cada uno, sin los dos arreglos
GANA, CABE, MITAD, MARGEN, POCO = .99, .95, L.MITAD, L.MARGEN, .90           # intervalo para «gana» o «pierde»; intervalo para «da lo mismo»; arreglar es recuperar la mitad; lo mismo es ±10 % de empezar de nuevo; hay poco que arreglar si seguir igual ya da más de 0.90 de eso
# Qué se espera, escrito antes de correr nada: examen, y entre qué y qué cae 8 de cada 10 veces (sin rango, ya leído en la 63)
ESPERA = dict(hopper=dict(seguir=(10.6, 9.6, 11.6), ap=(11.0, 9.8, 12.2), apc=(11.0, 9.8, 12.2), parejo=(11.4, 10.2, 12.6), parejoc=(11.4, 10.2, 12.6), reparar=(12.1, 10.9, 13.3), fijac=(12.5, 11.3, 13.6), qsana=(12.6, 11.4, 13.7), bsana=(12.6, 11.4, 13.7)),
              walker=dict(seguir=(8.9, 8.0, 9.9), ap=(9.4, 8.2, 10.6), apc=(9.4, 8.2, 10.6), parejo=(10.0, 8.8, 11.2), parejoc=(10.0, 8.8, 11.2), reparar=(10.7, 9.5, 11.9), fijac=(10.9, 9.7, 12.1), qsana=(11.3, 10.1, 12.5), bsana=(11.3, 10.1, 12.5)),
              idp=dict(seguir=(15.7,), ap=(20.0,), parejo=(25.3,), reparar=(31.6,), q=(29.8,), gemelo=(24.0,), fija=(32.8,), apc=(20.5, 16, 25), parejoc=(25.5, 21, 30), fijac=(32, 29, 35), qsana=(29, 26, 32), bsana=(29, 26, 32)))
VACIAN = {r: dict(qsana=(38, 250, 700), fijac=(38, 600, 900), reparar=(38, 1350, 1900), **dict.fromkeys("seguir ap apc parejo parejoc".split(), (3,))) for r in ("hopper", "walker")}      # y de la red: en cuántas de 40 baja de 32 ocultas, o más, y a qué generación (mediana); si es un solo número, en cuántas a lo más
NUEVO = L.NUEVO; CON = dict(idp="la mezcla de Optuna", hopper="el reparto parejo", walker="el reparto parejo")      # empezar de nuevo: SANO, media corrida desde cero (3750 generaciones) con la mejor mezcla conocida, que es CON; NUEVO, lo mismo repartiendo parejo. Promedio y error de 40 semillas
A1875 = dict(idp={"la mezcla de Optuna": (31.65, 1.32), "el reparto parejo": (8.38, 1.70)}, hopper={"el reparto parejo": (11.21, .61)}, walker={"el reparto parejo": (8.13, .43)})      # las mismas 40 corridas a las 1875 generaciones, el mismo gasto que la rama: curva reservada (mejor red de la generación, 20 episodios aparte), comparable con curva_fin
# ================================================================
Rama = collections.namedtuple("Rama", "robot archivo binario brazo poblacion semilla carpeta origen g0 g1 te reeval ops")
def archivos(r, dos=False): return SALE[r] + [v for k, v in SEGUNDA.items() if dos and k == r]
def ramas(r, dos=False):
    """Las ramas de un robot, una por población, brazo y semilla, en el orden en que corren: la población va por fuera, así los brazos avanzan parejo. dos: también la segunda semilla."""
    X = [Rama(r, f"{a}_{r}", bi, b, p, z + p - 850, f"runs_cluster/AR_{a}_{r}_{r}/{ENV[r]}/p{p}__{b}/s{z + p - 850}", f"runs_cluster/AR_P10ref_{r}_{r}/{ENV[r]}/estandar/s{p}", G0, G0 + LARGO[r], TE, REEVAL, BR[b][1].replace("{r}", r))
         for a, bi, br, *s in archivos(r, dos) for z in (s[0] if s else (SEM[r],)) for p in POB for b in br.split()]
    b = [(x.brazo, x.semilla) for x in X if x.poblacion == POB[0]]; assert len(b) == len(set(b)), f"{r}: un brazo sale de dos archivos ({b})"; return X
md5 = lambda f: hashlib.md5(open(f, "rb").read()).hexdigest()
def conf(d): return dict(l.rstrip("\n").split("=", 1) for l in open(d + "/config.txt") if "=" in l)
def generacion(f): return open(f).read(80).split("\n")[1].split()[0]         # en qué generación quedó un punto de control
def pobl(r, p): return f"runs_cluster/SIEMPRE_pob_{r}/{ENV[r]}/estandar/s{p}"      # la carpeta que deja prepara
ORIGEN = ("config.txt", "generalization.txt", "best_genome.txt")             # lo que exportar y costo piden de la corrida de origen, además de las 20 redes y de gen.csv
def de(x, f):
    """Un archivo de la corrida de donde parte una rama: en su carpeta o, si esa corrida no está en esta máquina, en la copia que dejó prepara."""
    a, b = f"{x.origen}/{f}", f"{pobl(x.robot, x.poblacion)}/{f}"; return b if os.path.exists(b) and not os.path.exists(a) else a
def tasas(d):
    """Las 11 tasas con que partió una corrida. La línea «operators» de config.txt trae siempre las de fábrica; las de verdad están en ops.csv."""
    with open(d + "/ops.csv") as f: next(f); return [float(next(f).split(",")[3]) for _ in range(11)]
cerca = lambda a, b, e=2e-4: len(a) == len(b) and max(abs(x - y) for x, y in zip(a, b)) <= e
num = lambda t: [float(x) for x in t.split(",")]
# ---------------------------------------------------------------- prepara (donde estén las corridas, o su copia)
def prepara(r):
    o, d = f"runs_cluster/AR_P10ref_{r}_{r}/{ENV[r]}/estandar", os.path.dirname(pobl(r, 0)); mal = []
    if all(os.path.exists(f"{d}/s{p}/ckpt/gen_{G0:05d}.txt") for p in POB) and not all(os.path.exists(f"{o}/s{p}/checkpoint.txt") for p in POB):
        no = [f for f in ("gen.csv", *ORIGEN) if not all(os.path.exists(de(x, f)) for x in ramas(r) if x.brazo == "seguir")]; print(f"{NOM[r]}: las {len(POB)} poblaciones ya están en {d}, copiadas de la otra máquina." + f" Se pueden lanzar las ramas, pero para exportarlas falta {lista(no)} de cada corrida: hay que copiarlo también, a {o} o a esa carpeta." * bool(no)); return
    for p in POB:
        a = f"{o}/s{p}"
        try:
            c = conf(a); w = dict(env=ENV[r], selector="static", seed=str(p), pop_size="20", generations=str(G0), crossover_prob="0.75", portfolio="clasico"); g = generacion(a + "/checkpoint.txt"); x = [f"{k}={c.get(k)}" for k, v in w.items() if c.get(k) != v]
            if not all(L.media(f"{a}/{f}.txt") is not None for f in ("generalization", "generalization_reeval")) or g != str(G0): mal.append(f"s{p}: va en la generación {g} de {G0}, sin terminar")
            elif x or not cerca(tasas(a), num(EST)): mal.append(f"s{p}: no es una corrida con las tasas estándar ({', '.join(x) or 'otras tasas'})")
        except (OSError, IndexError, StopIteration, ValueError): mal.append(f"s{p}: no ha partido")
    if mal: sys.exit(f"{NOM[r]}: NO SE PREPARA. {len(mal)} de {len(POB)} corridas no sirven todavía:\n  " + "\n  ".join(mal[:6]) + ("\n  ..." if len(mal) > 6 else ""))
    for p in POB:
        os.makedirs(f"{d}/s{p}/ckpt", exist_ok=True)
        for x, y in [(f, f) for f in ("gen.csv", "ops.csv", "lineage.csv", "test.csv") + ORIGEN] + [("checkpoint.txt", f"ckpt/gen_{G0:05d}.txt")]:
            if not os.path.lexists(f"{d}/s{p}/{y}"): os.symlink(os.path.abspath(f"{o}/s{p}/{x}"), f"{d}/s{p}/{y}")
    print(f"{NOM[r]}: {len(POB)} poblaciones en {d}")
# ---------------------------------------------------------------- escribe
def escribe(r):
    for a, bi, br, *_ in archivos(r, True):
        if not a.startswith("SIEMPRE3"): continue
        f = f"data/ciclo/{a}_{r}.txt"; X = [x for x in ramas(r, True) if x.archivo == f"{a}_{r}"]; filas = [f"p{x.poblacion}__{x.brazo} | {{s+{x.semilla - 1}}} {{sde={x.poblacion}}} {{h={BR[x.brazo][0]}}} {x.ops}" for x in X]
        for h in glob.glob(f"data/ciclo/*_{r}.txt"):                          # la misma rama no se corre dos veces
            if h != f: rep = {l.split(" |")[0] + l.split("|")[1].split("}")[0] for l in open(h) if "|" in l and not l.startswith("#")} & {l.split(" |")[0] + l.split("|")[1].split("}")[0] for l in filas}; assert not rep, f"{len(rep)} ramas de {f} ya están en {h} (la primera, {min(rep)}): cambiar SALE"
        with open(f + ".tmp", "w") as g:
            g.write(f"# Arreglar al NEAT de siempre en {EL[r]}{dict(c=', los controles que faltaban. NO corre si la prueba E de la 62.1 (SANAE) ya lleva estos tres brazos', q=', las tablas entrenadas antes', b=', segunda semilla: corre sólo si al leer la primera el programa lo pide').get(a[8:], '')}. Escrito por analysis/siempre3.py\n# robots: {r}\n# semillas: 1-1\n# gens: {G0 + LARGO[r]}\n# te: {TE}\n# reeval: {REEVAL}\n# binario: {bi}\n# desde: runs_cluster/SIEMPRE_pob_{{robot}}/{{env}}/estandar/s{{s}}@{G0}\n" + "\n".join(filas) + "\n")
        os.replace(f + ".tmp", f); print(f"-> {f}: {len(X)} ramas, {len(br.split())} brazos, semillas {X[0].semilla} a {X[-1].semilla}")
    if not any(a.startswith("SIEMPRE3") for a, *_ in archivos(r, True)): print("Péndulo: no hay nada que escribir. Los controles van en la prueba E de la 62.1 (SANAE y SANAE2)." + " Sobra data/ciclo/SIEMPRE3c_idp.txt: no hay que lanzarlo." * os.path.exists("data/ciclo/SIEMPRE3c_idp.txt"))
# ---------------------------------------------------------------- exportar (donde corrieron las ramas; biblioteca estándar)
CFG = {"--selector": "selector", "--pmin": "aos_pmin", "--beta": "aos_beta", "--aos-window": "aos_window", "--credit": "credit", "--lineage": "lineage_depth", "--rl-alpha": "rl_alpha", "--rl-gamma": "rl_gamma", "--q-estado": "q_estado", "--q-reparto": "q_reparto", "--q-temp": "q_temp",
       "--premio-sana": "premio_sana", "--premio": "premio", "--op-mask": "op_mask", "--tie-rule": "tie_rule", "--policy": "policy"}
FAB = dict(p.split("=") for p in """portfolio=clasico prune_frac=0.05 fine_rate=0 fine_sigma=0.5 split_inputs=1 encoder=current pop_n=5 neuron_types=6 aos_prior=static credit=raw credit_nox=0 lineage_depth=0 lineage_gamma=0.5 aos_window=300 aos_pmin=0.05 aos_beta=0.3 aos_ucb_c=1 aos_eta=1 rl_period=0 rl_alpha=0.2 rl_gamma=0.5 rl_eps=0.1
    rl_delta=0.405 rl_state=full brake_period=0 brake_grow=0.1 brake_delta=0.693 brake_release=5 sa_state=none sa_rate=0 sa_sigma=0.5 lineage_mode=raw islands=1 island_mode=none island_window=0 island_t=2 island_sigma=0.4 island_h=0.25 island_step=0.125 critic=none critic_alpha=0.5 critic_margin=0.01 critic_early=0 critic_early_alpha=1 aos_extreme=0 aos_decay=1
    aos_ts_cap=100 aos_recpm_gamma=0.46 crossover_prob=0.75 size_penalty=0""".split())      # lo que el programa escribe siempre y vale esto si no se pide otra cosa: por si la corrida de origen es de una versión que todavía no lo escribía
CAMPOS = "robot poblacion brazo semilla archivo examen antes entera reeval curva_fin curva_375 curva_cuarto ocultas_ini ocultas_fin conexiones_ini conexiones_fin gen_vacia sueltos_ini sueltos_fin tienen_ini tienen_fin sanas_ini sanas_fin motores_ini motores_fin sin_operador cruces_iguales".split() + ["h_" + o for o in G.OPS] + ["usa", "maquina"]
def ordenes(X):
    """{carpeta: binarios} según las líneas con que se mandaron esas ramas: las de la cola, esté donde esté el archivo hoy, o las de SLURM."""
    van, O = {x.carpeta for x in X}, {}
    for f in glob.glob("logs/cola/*.txt") + glob.glob("logs/cola/retirad*/*.txt") + glob.glob("logs/tasks_AR_*.txt"):
        for l in open(f):
            m = re.search(r"(?:^|&& )(\S+) --env .* --out (\S+) ", l)
            if m and m[2] in van: O.setdefault(m[2], set()).add(m[1])
    return O
def binario(X):
    """¿Corrió cada rama con el binario que toca? Lo dicen la línea de la cola y la procedencia (nombre y md5), y el programa de hoy tiene que ser ese mismo. Devuelve lo que no calza, cuántas líneas vio y en qué máquina corrió cada archivo."""
    O = ordenes(X); A, M = {}, {}; mal = [f"{x.archivo} p{x.poblacion}__{x.brazo} s{x.semilla}: la cola la mandó con {' y '.join(sorted(O[x.carpeta]))}" for x in X if O.get(x.carpeta, {x.binario}) != {x.binario}]
    for x in X: A.setdefault((x.archivo, x.binario, x.robot), []).append(x)
    for (a, bi, r), Y in A.items():
        P = [dict(re.findall(r'(\w+)=("[^"]*"|\S+)', l)) for l in open("runs_cluster/AR_PROVENANCE.txt") if f" prueba={a} " in l]; P = [(c["binario"], c["md5"]) for c in P if r in c["robots"].strip('"').split()]; vale = {(bi, m): n for n, m in MD5[bi].items()}; otros = sorted(set(P) - set(vale)); M[a] = " y ".join(sorted({vale[p] for p in P if p in vale}))
        if not M[a]: mal.append(f"{a}: runs_cluster/AR_PROVENANCE.txt no dice que se haya mandado con {bi} (md5 {' o '.join(MD5[bi].values())})" + (f"; dice {otros}" if otros else ""))
        elif otros and any(x.carpeta not in O for x in Y): mal.append(f"{a}: también se mandó con {otros}, y no se ve con cuál corrió cada rama")
        if not os.path.exists(bi) or md5(bi) not in MD5[bi].values(): mal.append(f"{bi} no está, o ya no es el mismo archivo")
    return mal, len(O), M
def debe(x):
    """Lo que tiene que decir config.txt: lo mismo que la corrida de origen (robot, neuronas, lector, población, cruce), salvo lo que esta rama pide cambiar. Lo que sobra o falta también cuenta: varias claves sólo aparecen si se pidieron."""
    c = {**FAB, **conf(os.path.dirname(de(x, "config.txt")))}; o = dict(re.findall(r"(--[\w-]+)(?: (?!--)(\S+))?", x.ops)); c.update(generations=x.g1, seed=x.semilla, test_every=x.te, checkpoint_every=x.te, reeval_top=x.reeval, adopt_gen=x.g0); c.pop("probs", 0); c.update({CFG[k]: v or "1" for k, v in o.items() if k != "--probs"})
    if "premio_sana" in c: c.setdefault("premio", "siempre"); c.update(sana_sensor="directo", sana_cuota="0.25", sana_tope=int(INI[x.robot][0] * 1.25))
    if "policy" in c: c["policy_eps"] = 0
    return c, [1 / 11] * 11 if o["--probs"] == "@uniforme" else num(o["--probs"])
def igual(a, b):
    try: return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError): return a == b
def calza(x):
    c = conf(x.carpeta); w, t = debe(x); mal = [f"{k}={c.get(k, 'nada')} y tenía que ser {w.get(k, 'nada')}" for k in sorted(set(c) | set(w)) if k not in ("operators", "threads", "probs") and not igual(c.get(k), w.get(k))]
    if "probs" not in c or not cerca(num(c["probs"]), t): mal.append(f"parte de otra mezcla ({c.get('probs')})")
    if "policy" in w and md5(w["policy"]) != POL[x.robot].get(x.brazo): mal.append(f"{w['policy']} no es la tabla anotada")
    return mal[:3] + [f"y {len(mal) - 3} cosas más"] * (len(mal) > 3)
def punto(x): a = de(x, f"ckpt/gen_{x.g0:05d}.txt"); return a if os.path.exists(a) else x.origen + "/checkpoint.txt"      # las 20 redes de donde parte
def motores(p, n=20):
    """Parte de las neuronas de motor cuyo tipo ya no es el de fábrica (RS, el 0), en promedio sobre las redes de la población."""
    T = open(p).read().split("\n"); i = 0; R = []
    while i < len(T) and len(R) < n:
        if not T[i].startswith("genome "): i += 1; continue
        nn, nc = map(int, T[i].split()[-2:]); m = [a[2] != "0" for a in (t.split() for t in T[i + 1:i + 1 + nn]) if a[1] == "2"]; R.append(sum(m) / len(m)); i += 1 + nn + nc
    return sum(R) / len(R)
def linaje(x):
    """Desde el cambio: qué parte de los hijos nació sin ningún operador, y qué parte de los cruces fue entre padres con el mismo puntaje."""
    ant, act, esp, g, y = {}, {}, {}, None, [0, 0, 0, 0]      # hijos, sin operador, cruces, iguales
    with open(x.carpeta + "/lineage.csv") as f:
        next(f)
        for l in f:
            t = l.split(",", 9); k = int(t[0])
            if k < x.g0: continue
            if k != g:
                ant, act, g, esp = act, {}, k, {}
                for s, v in ant.values(): n, m = esp.get(s, (0, v)); esp[s] = (n + 1, max(m, v))
                elite = {s for s, (n, _) in esp.items() if n >= 5}      # cada especie de 5 redes o más deja una copia de la mejor
            act[t[1]] = (t[2], float(t[8]))
            if k == x.g0: continue
            pa, pb = ant.get(t[3]), ant.get(t[4])
            if t[6] == "-1" and t[5] == "0" and pa and pa[0] in elite and pa[1] == esp[pa[0]][1]: elite.discard(pa[0]); continue
            y[0] += 1; y[1] += t[6] == "-1"
            if t[5] == "1" and pa and pb: y[2] += 1; y[3] += pa[1] == pb[1]
    return y[1] / y[0], y[3] / max(1, y[2])
def fila(x):
    """Una rama terminada: su fila. Si falta o no es la que tenía que ser, un texto que lo dice."""
    d, r = x.carpeta, x.robot; quien = f"{x.archivo} p{x.poblacion}__{x.brazo} s{x.semilla}"; E = [L.media(f"{d}/{f}.txt") for f in ("generalization_post", "generalization", "generalization_reeval")[:3 if x.reeval else 2]]
    if None in E or not all(os.path.exists(f"{d}/{f}") for f in ("checkpoint.txt", "gen.csv", "ops.csv", "lineage.csv", "test.csv")): return f"{quien}: falta"
    try:
        mal = calza(x); N, C = INI[r]; g = [l for l in csv.DictReader(open(d + "/gen.csv")) if l["gen"].isdigit() and int(l["gen"]) >= x.g0]; o = next(l for l in csv.DictReader(open(de(x, "gen.csv"))) if l["gen"] == str(x.g0))
        if int(g[-1]["gen"]) != x.g1 or generacion(d + "/checkpoint.txt") != str(x.g1): mal.append(f"no llega a la generación {x.g1}")
        if g[0] != o: mal.append(f"no parte de {x.origen} en la generación {x.g0}")
        if mal: return f"{quien}: " + "; ".join(mal)
        a, f = S.poblacion(punto(x), r), S.poblacion(d + "/checkpoint.txt", r); u = dict.fromkeys(["flip_polarity" if n == "flip" else n for n in G.OPS], 0)
        if len(a) != 20 or len(f) != 20: return f"{quien}: la población no tiene 20 redes"
        chica = {int(l["gen"]) + 1 for l in g if float(l["mean_neurons"]) - N < 32}; U = [dict(u), dict(u)]      # los hijos de una generación salen de las redes de la anterior: U[0], con la población llena; U[1], ya bajo 32 ocultas
        with open(d + "/ops.csv") as q:
            next(q)
            for l in q:
                t = l.split(",", 5)
                if int(t[0]) > x.g0: u[t[2]] += int(t[4]); U[int(t[0]) in chica][t[2]] += int(t[4])
        c = [(int(l["gen"]), float(l["probe_gen_best"]) / ESC[r]) for l in csv.DictReader(open(d + "/test.csv")) if l["gen"].isdigit() and int(l["gen"]) > x.g0]; nivel = lambda k: "%.4f" % (sum(y) / len(y)) if (y := [v for n, v in c if k - 375 < n <= k]) and x.g1 >= k else ""; m, sin = S.med, linaje(x); h = sum(u.values()); e = [f"{v / ESC[r]:.4f}" for v in E]; vit = lambda R: f"{m(R, 0):.2f}" if S.VIT[r] else ""; sana = lambda R: f"{sum(v and o <= 32 for v, _, o in R) / len(R):.2f}"      # 60.7, red por red: no le falta una entrada sin reemplazo y no pasa de 32 ocultas
    except (OSError, KeyError, ValueError, IndexError, StopIteration, AssertionError) as z: return f"{quien}: no se puede leer ({type(z).__name__} {z})"
    return [r, x.poblacion, x.brazo, x.semilla, x.archivo, e[0], f"{L.media(de(x, 'generalization.txt')) / ESC[r]:.4f}" if os.path.exists(de(x, "generalization.txt")) else "", e[1], e[2] if x.reeval else "", f"{c[-1][1]:.4f}" if c and c[-1][0] == x.g1 else "", nivel(x.g1), nivel(x.g0 + 1875), f"{m(a, 2):.1f}", f"{m(f, 2):.1f}", g[0]["mean_conns"], g[-1]["mean_conns"],
            next((int(l["gen"]) - x.g0 for l in g if float(l["mean_neurons"]) - N < 32), ""), f"{m(a, 1):.2f}", f"{m(f, 1):.2f}", vit(a), vit(f), sana(a), sana(f), f"{motores(punto(x)):.3f}", f"{motores(d + '/checkpoint.txt'):.3f}", f"{sin[0]:.4f}", f"{sin[1]:.4f}"] + [f"{v / h:.4f}" for v in u.values()] + [" ".join(f"{k}:{','.join(map(str, v.values()))}" for k, v in zip(("llena", "vaciada"), U) if sum(v.values()))]
def todas(r, cuales=()):
    """Las ramas que tiene que haber: las de todos los archivos del robot o, si se dice cuáles, sólo las de ésos. Si la segunda semilla ya partió, también las suyas. De paso, de qué robot y archivos es el pedazo, para el nombre del resultado."""
    hay = [a for a, *_ in archivos(r, True)]; no = [a for a in cuales if a not in hay]; dos = SEGUNDA.get(r, "-")[0] in cuales or any(os.path.isdir(x.carpeta) for x in set(ramas(r, True)) - set(ramas(r)))
    if no: sys.exit(f"{NOM[r]}: {lista(no)} no es de esta prueba. Sus archivos son {lista(hay)}.")
    return [x for x in ramas(r, dos) if not cuales or x.archivo[:-len(r) - 1] in cuales], "_".join([r, *cuales])
def exporta(r, X=None, sale=None, cuales=()):
    from multiprocessing import Pool
    os.nice(5); real = X is None; X, n = (X, r) if X else todas(r, cuales); sale = sale or f"results/siempre3_{n}.csv"; no = [f for f in ("gen.csv", *ORIGEN[:2]) if real and not all(os.path.exists(de(x, f)) for x in X)]
    if no: sys.exit(f"{NOM[r]}: NO SE ESCRIBE ningún resultado. De las corridas de donde parten las ramas no está {lista(no)} en esta máquina, ni en {os.path.dirname(X[0].origen)} ni en {os.path.dirname(pobl(r, 0))}. Hay que copiarlo de la otra.")
    with Pool(8) as p: R = p.map(fila, X, 4)
    no = [isinstance(f, str) and f.endswith(": falta") for f in R]; falta = collections.Counter((x.archivo, x.brazo) for x, n in zip(X, no) if n); mal, vistas, maq = binario([x for x, n in zip(X, no) if not n]); mal = [f for f, n in zip(R, no) if isinstance(f, str) and not n] + mal
    if falta: print(f"{NOM[r]}: faltan {sum(falta.values())} de {len(X)} ramas (" + "; ".join(f"{a}: " + ", ".join(f"{b} {n}" for (c, b), n in falta.items() if c == a) for a in dict.fromkeys(a for a, _ in falta)) + ").")
    fuera = [a for a in dict.fromkeys(x.archivo for x in X) if not any(os.path.isdir(x.carpeta) for x in X if x.archivo == a)]; aqui = [a for a in dict.fromkeys(x.archivo for x in X) if a not in fuera]
    if fuera and aqui: print(f"De {lista(fuera)} no hay nada en esta máquina. Si corrieron en la otra, exportar aquí «{r} {' '.join(a[:-len(r) - 1] for a in aqui)}» y allá «{r} {' '.join(a[:-len(r) - 1] for a in fuera)}»; leer junta los pedazos.")
    if mal: print(f"{NOM[r]}: {len(mal)} cosas no calzan:\n  " + "\n  ".join(mal[:8]) + ("\n  ..." if len(mal) > 8 else ""))
    if falta or mal: sys.exit(f"{NOM[r]}: NO SE ESCRIBE ningún resultado.")
    with open(sale + ".tmp", "w", newline="") as f: w = csv.writer(f); w.writerow(CAMPOS); w.writerows(f + [maq.get(x.archivo, "")] for x, f in zip(X, R))
    os.replace(sale + ".tmp", sale); print(f"{NOM[r]}: {'completa' if not cuales else 'completo lo de ' + lista(list(cuales))}, {len(R)} ramas, {vistas} con su línea de la cola a la vista -> {sale}")
# ---------------------------------------------------------------- costo (donde corrieron las ramas, ya terminadas): no evoluciona nada, repite cada red en 5 episodios nuevos
def costo(r, X=None, sale=None, hebras="8", cuales=()):
    """Cuánto trabaja la mejor red que dejó cada rama, y la que cada corrida ya tenía: operaciones de sinapsis por segundo. Es la medida de la 63.1, con el mismo programa (build/costo_red, el de scripts_costo_red.sh). La red de una rama es la posterior al cambio, así que se mide desde carpetas con enlaces: las corridas no se tocan."""
    import subprocess
    X, n = (X, r) if X else todas(r, cuales); sale = sale or f"results/costo_red/siempre3_{n}.csv"; A = {f"runs_cluster/_costo/siempre3_{r}/p{x.poblacion}__{x.brazo}_s{x.semilla}": x for x in X}; antes = sorted({os.path.dirname(de(x, "best_genome.txt")) for x in X}); no = [d for d in [f"{x.carpeta}/best_genome_post.txt" for x in X] + [f"{o}/{f}" for o in antes for f in ("best_genome.txt", "config.txt")] if not os.path.exists(d)]
    if not os.path.exists("build/costo_red"): sys.exit("Falta build/costo_red. Lo compila scripts_costo_red.sh la primera vez que se usa (en xi, con SRC=$HOME/aoSNN_r16src/neat-snn).")
    if no: sys.exit(f"{NOM[r]}: NO SE MIDE. Faltan {len(no)} redes de {len(X) + len(antes)} (la primera, {no[0]}).")
    for e, x in A.items():
        os.makedirs(e, exist_ok=True)
        for y, z in (("config.txt", "config.txt"), ("best_genome.txt", "best_genome_post.txt")):
            if not os.path.lexists(f"{e}/{y}"): os.symlink(os.path.abspath(f"{x.carpeta}/{z}"), f"{e}/{y}")
    with open(sale + ".lista", "w") as f: f.write("\n".join([*A, *antes]) + "\n")
    subprocess.run(["nice", "build/costo_red", sale + ".lista", sale + ".tmp", "5", hebras], check=True); n = sum(1 for _ in open(sale + ".tmp")) - 1; os.remove(sale + ".lista")
    if n != len(A) + len(antes): sys.exit(f"{NOM[r]}: sólo se pudieron medir {n} de {len(A) + len(antes)} redes. No se escribe nada.")
    os.replace(sale + ".tmp", sale); print(f"{NOM[r]}: {n} redes -> {sale}")
# ---------------------------------------------------------------- leer (notebook)
Juicio = collections.namedtuple("Juicio", "w m e gl cabe t"); PEOR = ("pierde", "da lo mismo", "no se puede decir", "gana")      # de la palabra menos favorable a la más favorable
def tq(p, gl, _c={}):
    k = p, round(gl, 4)
    if k not in _c: from scipy.stats import t; _c[k] = float(t.ppf(.5 + p / 2, gl))
    return _c[k]
def mas(v, d=1): t = f"{v:+.{d}f}"; return "+" + t[1:] if float(t) == 0 else t
def juzga(m, e, gl, N, u, d=1):
    """Las cuatro palabras para una diferencia: promedio, error y grados de libertad. N es lo que da empezar de nuevo; u, la unidad."""
    a, b = tq(GANA, gl) * e, tq(CABE, gl) * e; cabe = abs(m) + b <= MARGEN * N; w = "gana" if m - a > 0 else "pierde" if m + a < 0 else "da lo mismo" if cabe else "no se puede decir"; u = " " * bool(u) + u; f = d + (w in ("gana", "pierde") and 0 in (round(m - a, d), round(m + a, d)))      # un borde que se redondearía a cero, con un decimal más
    return Juicio(w, m, e, gl, cabe, f"{mas(m, d)}{u} [{mas(m - a, f)}, {mas(m + a, f)}]" + (", por menos de 10 %" if cabe and w in ("gana", "pierde") else f"; al 95 %, [{mas(m - b, d)}, {mas(m + b, d)}], cabe en ±{MARGEN * N:.{d}f}" if w == "da lo mismo" else ""))
class Pares(dict):
    """Las comparaciones dentro de cada población; cada una se calcula cuando se pide."""
    def __init__(s, T, N, u): s.z = T, N, u
    def __missing__(s, k): T, N, u = s.z; s[k] = juzga(*par(T[k[0]] - T[k[1]]), N, u); return s[k]
def par(x): n = len(x); return x.mean(), x.std(ddof=1) / n ** .5, n - 1      # diferencia dentro de cada población
def aparte(x, ref): m, e, g = par(x); s = e * e + ref[1] ** 2; return m - ref[0], s ** .5, s * s / (e ** 4 / g + ref[1] ** 4 / 39)      # contra 40 corridas que no son las mismas (Welch)
def lista(v): v = list(v); return ", ".join(v[:-1]) + " y " * (len(v) > 1) + v[-1] if v else "ninguno"
def el(b): n = BR[b][2].replace(" con los dos arreglos", "").replace(", que no separa por estado", ""); return dict(AOS="el ", mezcla="la ", tabla="la ", gemelo="el ").get(n.split()[0], "") + n      # nombre corto para las frases. Quién lleva los dos arreglos se dice una vez, en el título
def limpia(f): f = f.replace(" de el ", " del ").replace(" a el ", " al "); return f[0].upper() + f[1:]      # de paso, la mayúscula
def contra(v): return "; ".join(f"contra {el(b)}, {x.t}" for b, x in v.items())
def menos(v):
    """De varias comparaciones a la vez manda la menos favorable: su palabra, y qué se dice de los que la tienen. v = {rival: juicio}."""
    w = next(w for w in PEOR if any(x.w == w for x in v.values())); X = [b for b in v if v[b].w == w]; n, s = lista([el(b) for b in X]), len(X) > 1
    return w, {"gana": "", "da lo mismo": f"{n} {'hacen' if s else 'hace'} lo mismo", "pierde": f"{n} {'rinden' if s else 'rinde'} más", "no se puede decir": f"no se separa de {n}"}[w]
def senal(v):
    """¿Es por la señal? v = {rival con los mismos arreglos y sin la señal: juicio}."""
    w, n = menos(v); return w, {"gana": "y es por la señal", "no se puede decir": f"pero no se demostró que sea por la señal: {n}"}.get(w, f"pero, sin la señal, {n}")
MIRA = {"gana": "separar la tabla por estado sirve", "da lo mismo": "con un premio que ya mira la red, separar la tabla por estado no agrega nada", "pierde": "separar la tabla por estado perjudica", "no se puede decir": "si separar la tabla por estado sirve, no se puede decir"}
MANO = {"gana": "rinde más que una mezcla fija escrita a mano", "da lo mismo": "llega solo a lo mismo que una mezcla fija escrita por quien ya sabe", "pierde": "una mezcla fija escrita a mano rinde más", "no se puede decir": "si rinde más o menos que una mezcla fija escrita a mano, no se puede decir"}
VALIO = {"gana": "valió la pena seguir", "da lo mismo": "seguir no agrega nada", "pierde": "más valía quedarse con la red que ya había", "no se puede decir": "si valió la pena seguir, no se puede decir"}
UNA = "con una sola semilla no se escribe a favor"
def veredicto(r, T, antes, dos=True):
    """La regla, para un robot. T = {brazo: sus 40 exámenes, en el orden de POB, ya promediadas las semillas}; antes = la mejor red que cada corrida ya tenía; dos: si el que decide ya tiene sus dos semillas.
    Devuelve los hechos y las frases: primero las que contestan la pregunta principal (h["corte"] de ellas) y después las secundarias. No escribe nada."""
    (N, eN), u, R, yo = SANO[r], UN[r], EL[r], el(DECIDE); S, eS, _ = par(T["seguir"]); J = Pares(T, N, u); F = []; m = {b: float(x.mean()) for b, x in T.items()}
    mitad = {b: bool(m[b] - S >= MITAD * (N - S)) for b in T}; media = {b: mitad[b] and J[b, "seguir"].w == "gana" for b in T if b != "seguir"}      # llega a la mitad del camino entre seguir igual y empezar de nuevo; y además le gana a seguir igual
    K = {b: J[DECIDE, b] for b in ("seguir",) + RIVAL}; poco = bool(S > POCO * N); h = dict(J=J, dos=dos, poco=poco, mitad=mitad, media=media, sigue=not dos and all(m[DECIDE] > m[b] for b in K), arregla=False, antes=juzga(*par(T[DECIDE] - antes), N, u), nuevo=juzga(*aparte(T[DECIDE], SANO[r]), N, u))
    F.append(f"Cuánto había que arreglar: en {R}, seguir igual da {S:.1f} ± {eS:.1f} {u} y empezar de nuevo, {N:.1f} ± {eN:.1f}. Seguir igual ya da {100 * S / N:.0f} de cada 100.")
    if not dos: F.append(f"Con la primera semilla, el promedio de {yo} ({m[DECIDE]:.1f}) {'' if h['sigue'] else 'no '}queda sobre los tres: " + ", ".join(f"{el(b)} ({m[b]:.1f})" for b in K) + ". " + ((f"Corre la segunda, data/ciclo/{SEGUNDA[r][0]}_{r}.txt" if r in SEGUNDA else "Falta la segunda, la de la prueba E de la 62.1") + ". Todavía no se escribe nada a favor." if h["sigue"] else ("No corre la segunda. " if r in SEGUNDA else "") + "Se escribe lo que salió, y nada a favor."))
    if h["sigue"]: h.update(corte=len(F), corta="falta la segunda semilla"); return h, [limpia(f) for f in F]
    solos = [b for b in SIN if media[b]]; mas_que = dos and all(J[DECIDE, b].w == "gana" for b in solos)
    if solos: h["arreglos"] = "más" if mas_que else "sí"; F.append(f"En {R}, los dos arreglos del programa ya recuperan la mitad, sin señal nueva (" + "; ".join(f"{el(b)} contra seguir como venía, {J[b, 'seguir'].t}" for b in solos) + ")" + "; y con la señal rinde más" * mas_que + ".")
    q = K["seguir"]; w, n = menos({b: K[b] for b in RIVAL}); a, e = ("mejora", "mejore") if poco else ("arregla", "arregle"); pero = "recupera menos de la mitad"
    h["1"] = k = q.w if q.w != "gana" else {"pierde": "otro rinde más", "da lo mismo": "otro hace lo mismo", "no se puede decir": "no se separa de otro"}.get(w) or ("arregla" if mitad[DECIDE] else "mejora"); h["arregla"] = k == "arregla" and not poco
    otro = f"mejora a seguir igual, pero {'no se demostró que haga falta: ' * (k == 'no se separa de otro')}{n}"
    h["corta"] = {"arregla": f"lo {a}, sin entrenarlo antes", "mejora": f"lo mejora, pero {pero if poco else 'no lo arregla'}", "da lo mismo": f"no lo {a}", "pierde": "lo empeora", "no se puede decir": f"no se demostró que lo {e}"}.get(k, otro)
    f = {"arregla": f"{yo} {a} al NEAT de siempre, sin entrenarlo antes", "mejora": f"{yo} mejora al NEAT de siempre, pero {'' if poco else 'no lo arregla: '}{pero}", "da lo mismo": f"{yo} no {a} al NEAT de siempre", "pierde": f"{yo} empeora al NEAT de siempre", "no se puede decir": f"no se demostró que {yo} {e} al NEAT de siempre"}.get(k, f"{yo} {otro}")
    sube = m[DECIDE] - S; otros = list(dict.fromkeys(el(b) for b in RIVAL + ("reparar", "apsana", GEMELO, FIJA) if media.get(b)))
    F.append(f"En {R}" + (f" hay poco que arreglar: seguir igual ya da {100 * S / N:.0f} de cada 100 de empezar de nuevo. {f[0].upper() + f[1:]}" if poco else f", {f}") + f" ({contra(K)}" + ("" if q.w != "gana" or N <= S else "; recupera todo lo perdido" if sube >= N - S else f"; recupera {100 * sube / (N - S):.0f} de cada 100 de lo perdido") + ")" + (f"; {'también ' * media[DECIDE]}recupera{'n' * (len(otros) > 1)} la mitad {lista(otros)}" if otros else "") + "."); h["corte"] = len(F)
    def dice(k, w, t, pregunta, d): h[k] = w; F.append((f"{pregunta} {UNA[0].upper() + UNA[1:]}" if w == "gana" and not dos else t) + f" ({d}).")
    if h["1"] == "arregla": v = {b: J[DECIDE, b] for b in SIN}; w, t = senal(v); dice("2", w, t, "¿Es por la señal?", contra(v))
    if mitad[DECIDE] or mitad[GEMELO]: x = J[DECIDE, GEMELO]; dice("4a", x.w, MIRA[x.w], "¿Sirve separar la tabla por estado?", contra({GEMELO: x}))
    if mitad[DECIDE] or mitad[FIJA]: x = J[DECIDE, FIJA]; dice("5", x.w, MANO[x.w], "¿Rinde más que una mezcla fija escrita a mano?", x.t)
    if dos and h.get("4a") == h.get("5") == "gana": h["falta mirar"] = True; F.append("para escribir que hace falta mirar la red queda una prueba: ganarle a una mezcla fija con la dosis promedio que usó (está más abajo). Todavía no se escribe.")
    x = h["antes"]; dice("seguir", x.w, VALIO[x.w], "¿Valió la pena seguir?", f"contra la mejor red que cada corrida ya tenía, {x.t}; la supera en {int((T[DECIDE] > antes).sum())} de {len(antes)}")
    x, g = h["nuevo"], LARGO[r] / 3750; gasta = "la mitad" if g == .5 else f"{100 * g:.0f} de cada 100"; y = f"{m[DECIDE]:.1f} y {N:.1f} {u}"
    dice("empezar", x.w, ({"gana": "con el mismo gasto, conviene arreglar", "da lo mismo": "con el mismo gasto, arreglar y empezar de nuevo dan lo mismo", "pierde": "con el mismo gasto, conviene empezar de nuevo", "no se puede decir": f"con el mismo gasto, arreglar y empezar de nuevo no se distinguen: {y}"} if g == 1 else
        {"gana": f"conviene arreglar: rinde más que empezar de nuevo y gasta {gasta}", "da lo mismo": f"conviene arreglar: da lo mismo que empezar de nuevo y gasta {gasta}", "pierde": f"empezar de nuevo rinde más, aunque arreglar gasta {gasta}", "no se puede decir": f"arreglar y empezar de nuevo no se distinguen: {y}; arreglar gasta {gasta}"})[x.w], "¿Conviene arreglar o empezar de nuevo?", f"contra media corrida desde cero con {CON[r]}, {x.t}")
    if NUEVO[r][0] < N: x = juzga(*aparte(T[DECIDE], NUEVO[r]), N, u); dice("empezar parejo", x.w, f"para quien no tiene una mezcla afinada, empezar de nuevo repartiendo parejo da {NUEVO[r][0]:.1f} {u}: ahí " + {"gana": "conviene arreglar", "da lo mismo": "da lo mismo", "pierde": "conviene empezar de nuevo", "no se puede decir": "no se puede decir"}[x.w], f"¿Y si no se tiene una mezcla afinada? Empezar de nuevo repartiendo parejo da {NUEVO[r][0]:.1f} {u}.", x.t)
    return h, [limpia(f) for f in F]
def juntos(H):
    """Una sola cuenta con los robots de H (regla 7 de la 59): la diferencia de cada uno y su error, en partes de cien de lo que da empezar de nuevo, promediadas; grados de libertad de Welch. Contra cada rival y contra empezar de nuevo. Devuelve las palabras, la tabla y las frases."""
    c = [r for r in H if not H[r]["sigue"]]; k = len(c)
    if k < 2: return {}, [], ["Todavía no hay lectura conjunta: falta una segunda semilla."]
    def j(f): d = [(100 * x.m / SANO[r][0], 100 * x.e / SANO[r][0], x.gl) for r in c for x in [f(H[r])]]; v = sum(e * e for _, e, _ in d); return juzga(sum(m for m, _, _ in d) / k, v ** .5 / k, v * v / sum(e ** 4 / g for _, e, g in d) if v else 39, 100, "", 0)
    P = {b: j(lambda h: h["J"][DECIDE, b]) for b in ("seguir",) + RIVAL + SIN + (GEMELO, FIJA)}; P["nuevo"] = j(lambda h: h["nuevo"]); una = [EL[r] for r in c if not H[r]["dos"]]; h, F = {}, []
    ini = f"Juntando {lista([EL[r] for r in c])}, "; hay = lambda k, *B: any(H[r][k][b] for r in c for b in B); W = [f"{'empezar de nuevo' if b == 'nuevo' else el(b) + (', con los dos arreglos' if b in SIN + (FIJA,) else ''):66s} {x.w:18s} {x.t}" for b, x in P.items()]
    def dice(k, w, t, pregunta, d): h[k] = w; F.append(ini + (f"{pregunta} Con una sola semilla en {lista(una)} no se escribe a favor" if una and w == "gana" else t) + f" ({d}).")
    if any(H[r]["1"] == "arregla" for r in c): v = {b: P[b] for b in SIN}; w, t = senal(v); dice("2", w, re.sub("^(y|pero,?) ", "", t), "¿es por la señal?", contra(v))
    if hay("mitad", DECIDE, GEMELO): dice("4a", P[GEMELO].w, MIRA[P[GEMELO].w], "¿sirve separar la tabla por estado?", contra({GEMELO: P[GEMELO]}))
    if hay("mitad", DECIDE, FIJA): dice("5", P[FIJA].w, MANO[P[FIJA].w], "¿rinde más que una mezcla fija escrita a mano?", P[FIJA].t)
    F.append("Esto no dice en cuál robot." + (" El péndulo siguió un cuarto de corrida y los otros, media." if "idp" in c and len({LARGO[r] for r in c}) > 1 else "")); h["todos"] = P; return h, W, [limpia(f) for f in F]
def tres(H):
    """Qué se escribe de los tres robots a la vez: en cuáles arregla."""
    falta = [EL[r] for r in ROB if r not in H or H[r]["sigue"]]
    if falta: return f"Los tres robots: todavía no se escribe; falta {lista(falta)}."
    si = [r for r in ROB if H[r]["arregla"]]; no = [r for r in ROB if r not in si]; f = f"{el(DECIDE)}, sin entrenarlo antes y con los mismos números, arregla al NEAT de siempre "; su = lambda r: f"en {EL[r]}{', donde había poco que arreglar,' * H[r]['poco']} {H[r]['corta']}"
    def porque(r): h = H[r]; return "" if h.get("vacia") is None or h["vacia"] and h["J"][DECIDE, "seguir"].w == "gana" else " (ahí la red llena no es lo que frena al robot)" if h["vacia"] else " (ahí la tabla no logró vaciarla)"
    if not si: f = "No se demostró en ninguno de los tres que arregle al NEAT de siempre" + "".join(f"; {su(r)}" for r in ROB if H[r]["1"] == "arregla") + ". Queda lo de la 63.1: en el péndulo, con una tabla entrenada antes"
    elif len(si) == 3: f += "en los tres robots"
    elif si == ["idp"]: f += "sólo en el péndulo; " + "; ".join(su(r) + porque(r) for r in no)
    elif "idp" in si or len(si) == 1: f += f"en {' y en '.join(EL[r] for r in si)}; " + "; ".join(su(r) for r in no)
    else: f += f"en {' y en '.join(EL[r] for r in si)}; {su('idp')}, y con la tabla entrenada antes sí (63.1)"
    return limpia(f) + "."
def clase(tienen, ocultas): return "falta" if tienen <= .5 else "llena" if ocultas > 32 else "sana"      # 60.7, de la población entera
def mecanismo(h, a, b):
    """a, b = qué poblaciones terminan sanas con el que decide y siguiendo igual. ¿Queda más sana la red? Prueba de signos exacta, 1 %."""
    from math import comb
    x, y = int((a & ~b).sum()), int((b & ~a).sum()); n = x + y; p = min(1., 2 * sum(comb(n, i) for i in range(max(x, y), n + 1)) / 2 ** n) if n else 1.; mas = x > y and p < .01; sube = h["J"][DECIDE, "seguir"].w == "gana"; c = f"terminan sanas {int(a.sum())} de {len(a)} poblaciones, contra {int(b.sum())} siguiendo igual"; h["mecanismo"] = (sube, mas)
    return {(True, True): f"El mecanismo calza: el examen sube y la red queda más sana ({c}).", (True, False): f"EL EXAMEN SUBE Y LA RED NO QUEDA MÁS SANA ({c}): la explicación está mal.", (False, True): f"La red queda más sana ({c}) y el examen no sube: falta algo que la señal no ve.", (False, False): f"Ni sube el examen ni la red queda más sana ({c})."}[sube, mas]
def pedazos(r, d=""): return sorted(glob.glob(f"{RES}{d}/siempre3_{r}.csv") + glob.glob(f"{RES}{d}/siempre3_{r}_*.csv"))      # el resultado de un robot: entero, o por partes si corrió en dos máquinas
def carga(r):
    """La tabla de un robot, los 40 exámenes de cada brazo (la unidad es la población: si un brazo lleva dos semillas, su promedio), la mejor red que ya tenían y si el que decide ya tiene sus dos semillas."""
    import pandas as pd
    f = pedazos(r); D = pd.concat([pd.read_csv(x) for x in f], ignore_index=True) if f else sys.exit(f"{NOM[r]}: no hay ningún {RES}/siempre3_{r}*.csv"); f = lista(f); seg = {x.semilla for x in ramas(r, True)} - {x.semilla for x in ramas(r)}; X = ramas(r, bool(seg & set(D.semilla))); debe = {(x.poblacion, x.brazo, x.semilla) for x in X}; hay = list(zip(D.poblacion, D.brazo, D.semilla)); falta, sobra = debe - set(hay), set(hay) - debe; no = [c for c in "examen antes reeval curva_fin curva_375 curva_cuarto ocultas_fin sueltos_fin sin_operador".split() if D[c].isna().any()]
    if falta or sobra or len(hay) != len(set(hay)) or no: sys.exit(f"{NOM[r]}: NO SE LEE. Lo exportado no está completo o no es de esta prueba. En {f}: ramas que faltan, {len(falta)}; que sobran, {len(sobra)}; repetidas, {len(hay) - len(set(hay))}; columnas con huecos, {lista(no) if no else 'ninguna'}.")
    P = D.pivot_table(index="poblacion", columns="brazo", values="examen").loc[list(POB)]; return D, {b: P[b].to_numpy() for b in P}, D.groupby("poblacion").antes.first().loc[list(POB)].to_numpy(), sum(x.brazo == DECIDE and x.poblacion == POB[0] for x in X) > 1
def trabajo(r, D, nom):
    """Lo que cuesta correr cada red, si ya se midió: mediana de cada brazo, y cuántas veces lo del que decide pide seguir igual (media de los logaritmos dentro de cada población, intervalo t de 95 %)."""
    import numpy as np, pandas as pd
    f = pedazos(r, "/costo_red"); falta = f"Falta medir lo que cuesta correr cada red (operaciones de sinapsis por segundo). Donde corrieron las ramas, python3 analysis/siempre3.py costo {r}; después, copiar results/costo_red/siempre3_{r}.csv."
    if not f: return falta
    C = pd.concat([pd.read_csv(x) for x in f], ignore_index=True); k = C.carpeta.str.extract(r"/p(?P<p>\d+)__(?P<b>\w+)_s(?P<s>\d+)$"); C["p"], C["b"], C["s"] = k.p.fillna(C.carpeta.str.extract(r"/s(\d+)$")[0]).astype(int), k.b.fillna("antes"), k.s.fillna(0).astype(int); C = C[~((C.b == "antes") & C.duplicated(["p", "b"]))]; v = C.eventos_por_s      # la red que cada corrida ya tenía viene en todos los pedazos
    if sorted(zip(C.p, C.b, C.s)) != sorted([*zip(D.poblacion, D.brazo, D.semilla), *((p, "antes", 0) for p in POB)]): return f"{lista(f)} no trae las mismas redes que esta prueba. " + falta
    P = np.log(v.clip(lower=1)).groupby([C.p, C.b]).mean().unstack(); m, e, g = par((P["seguir"] - P[DECIDE]).to_numpy()); e *= tq(.95, g); M = v.groupby(C.b).median(); n = lambda x: f"{x:,.0f}".replace(",", " ")
    return limpia("lo que cuesta correr la mejor red de cada uno, en operaciones de sinapsis por segundo (mediana): " + "; ".join(f"{nom(b)}, {n(M[b])}" for b in FILAS if b in M) + f"; la que cada corrida ya tenía, {n(M['antes'])}. Seguir como venía pide {np.exp(m):.1f} veces lo de {el(DECIDE)} [{np.exp(m - e):.1f}, {np.exp(m + e):.1f}].")
SIEMPRE = ["«Sin entrenarlo antes» no quiere decir a ciegas: la señal se diseñó mirando corridas de estos tres robots.",
    "El premio ya trae la meta, que es vaciar. Lo que la tabla aprende es qué operador lleva a ella. Por eso va al lado una mezcla fija escrita por quien ya sabe, y por eso se mide con el examen del robot, que no entra en el premio.",
    "Se escribe «se acomoda a cómo está la red», no «se acomoda a cada robot»: la tabla que aprende es casi la misma en los tres. Es Q-learning tabular con descuento 0.2, que se porta casi como un bandido contextual.",
    "La regla de empates cambia el cruce que usa la tesis. Aquí es una prueba; si la tesis la adopta lo decide el autor.", "No hay todavía ninguna corrida entera con esta señal, desde el comienzo, en Hopper ni en Walker2d."]
RES = "results"; FILAS = "qsana bsana apsana fijac reparac parejoc apc reparar fija parejo ap seguir q gemelo".split()
def lee(robots):
    H = {}; nom = lambda b: el(b) + " con los arreglos" * (b in SIN + (FIJA,))
    for r in robots:
        D, T, antes, dos = carga(r); h, F = veredicto(r, T, antes, dos); H[r] = h; u = UN[r]; D["fin"] = [clase(1 if t != t else t, o) for t, o in zip(D.tienen_fin, D.ocultas_fin)]; por = lambda x: x.groupby([D.poblacion, D.brazo]).mean().unstack().loc[list(POB)] >= .5; sa, ll = por(D.fin == "sana"), por(D.fin == "llena"); h["vacia"] = bool(por(D.ocultas_fin <= 32)[DECIDE].mean() >= .5)
        s = D[D.brazo == "seguir"].drop_duplicates("poblacion"); print(f"\n{NOM[r].upper()}. {len(POB)} corridas de NEAT con las tasas estándar, {LARGO[r]} generaciones más, {'dos semillas' if dos else 'una semilla'}. Al partir: {s.ocultas_ini.median():.0f} ocultas (mediana; {s.ocultas_ini.min():.0f} a {s.ocultas_ini.max():.0f}), {s.sueltos_ini.mean():.1f} sensores sueltos" + (f", {(s.tienen_ini > .5).sum()} con {S.QUE[r]}" if S.VIT[r] else "") + f", {100 * s.motores_ini.mean():.0f} de cada 100 motores con otro tipo que el de fábrica. La mejor red que ya tenían: {antes.mean():.1f} {u}.")
        print(f"  {'cómo sigue':62s} {'examen, ' + u:12s} supera a la   terminan  siguen  ocultas    bajan de 32       sensores  motores    hijos, de cada 100         cruces     guardando la\n  {'':62s} {'± error':12s} que ya tenía  sanas     llenas  (mediana)  ramas (a las)     sueltos   cambiados  borran n.  agregan c.  sin  iguales, %  red vieja")
        for b in [b for b in FILAS if b in T]:
            d = D[D.brazo == b]; v = d.gen_vacia.dropna(); m, e, _ = par(T[b]); print(f"  {BR[b][2]:62s} {f'{m:.1f} ± {e:.1f}':12s} {int((T[b] > antes).sum()):7d}       {int(sa[b].sum()):5d}   {int(ll[b].sum()):6d}   {d.ocultas_fin.median():8.0f}    {f'{len(v)} de {len(d)}' + (f' ({v.median():.0f})' if len(v) else ''):16s} {d.sueltos_fin.mean():7.1f}   {d.motores_fin.mean():7.2f}    {100 * d.h_del_node.mean():6.0f}   {100 * d.h_add_conn.mean():8.0f}   {100 * d.sin_operador.mean():6.0f}  {100 * d.cruces_iguales.mean():7.0f}   {d.reeval.mean():11.1f}")
        print("  Principal (contra seguir igual, el AOS sin estado y repartir parejo, tal como corren hasta ahora):\n" + "\n".join("  - " + f for f in F[:h["corte"]])); J = h["J"]; q = T[DECIDE]
        if F[h["corte"]:]: print("  Secundario (contra brazos que llevan los mismos dos arreglos del programa, la máscara y la regla de empates del NEAT original):\n" + "\n".join("  - " + f for f in F[h["corte"]:]))
        if not h["sigue"]: print("  - " + mecanismo(h, sa[DECIDE], sa["seguir"]))
        print("  Al lado, sin decidir nada:"); ma = D.groupby("maquina").brazo.unique()
        if len(ma) > 1: print("  - OJO, corrieron en dos máquinas: " + "; ".join(f"en {m}, {lista([nom(b) for b in FILAS if b in set(v)])}" for m, v in ma.items()) + ". El programa es el mismo, pero cambian los últimos decimales y cada corrida toma otro camino. No favorece a ninguno.")
        if not h["sigue"]: print(f"  - {limpia(el(DECIDE))} {contra({'reparar': J[DECIDE, 'reparar']})}, tal como corrió en la 59."); print("  - Lo que ponen los dos arreglos: " + "; ".join(f"{el(b)}, {J[a, b].t}" for a, b in TALCUAL.items() if a in T and b in T) + ".")
        E = {b: v for b, v in ESPERA[r].items() if len(v) == 3 and b in T}; bien = [b for b, (_, a, z) in E.items() if a <= T[b].mean() <= z]; print(f"  - Predicciones escritas antes: {len(bien)} de {len(E)} brazos caen donde se esperaba" + "".join(f"; {nom(b)} dio {T[b].mean():.1f} y se esperaba {c:.1f} ({a:.1f} a {z:.1f})" for b, (c, a, z) in E.items() if b not in bien) + ".")
        X, no = 0, []
        for b, v in VACIAN.get(r, {}).items():
            if b not in T: continue
            d = D[D.brazo == b]; g = d.gen_vacia.dropna(); k = 40 * len(g) / len(d); X += 1
            if not (k <= v[0] if len(v) == 1 else k >= v[0] and v[1] <= g.median() <= v[2]): no.append(f"{nom(b)} la vació en {len(g)} de {len(d)} ramas" + (f", a las {g.median():.0f} generaciones" if len(g) else "") + f", y se esperaba en {v[0]} de 40 {'a lo más' if len(v) == 1 else f'o más, entre las {v[1]} y las {v[2]}'}")
        if X: print(f"  - Y de la red: {X - len(no)} de {X} brazos la vaciaron, o no, como se esperaba" + "".join("; " + x for x in no) + ".")
        k = {b: int((D[D.brazo == b].ocultas_fin > .9 * 512).sum()) for b in FILAS if b in T}; print("  - El programa no deja pasar de 512 ocultas. Ramas que terminan cerca (sobre 460): " + ("; ".join(f"{nom(b)}, {v} de {(D.brazo == b).sum()}" for b, v in k.items() if v) or "ninguna") + ".")
        nivel = lambda c: "; ".join(f"{nom(b)}, {D[D.brazo == b][c].mean():.1f}" for b in FILAS if b in T); print("  - Las últimas 375 generaciones, en los episodios reservados (llegar tarde y rendir menos son cosas distintas): " + nivel("curva_375") + ".")
        if LARGO[r] > 1875: print("  - Lo mismo al cuarto de corrida (generaciones 9000 a 9375), que es hasta donde siguió el péndulo: " + nivel("curva_cuarto") + ".")
        print("  - " + trabajo(r, D, nom))
        c = D[D.brazo == DECIDE].groupby("poblacion").curva_fin.mean().loc[list(POB)].to_numpy()
        if LARGO[r] == 1875: print(f"  - Con el mismo gasto ({LARGO[r]} generaciones desde cero), en la curva reservada: {el(DECIDE)} llega a {c.mean():.1f} {u}; " + "; ".join(f"empezar de nuevo con {k}, {x[0]:.1f} ({juzga(*aparte(c, x), SANO[r][0], u).t})" for k, x in A1875[r].items()) + ".")
        mo = D[D.brazo == DECIDE].groupby("poblacion").motores_ini.first().loc[list(POB)].to_numpy(); k, n = mo > 0, ("todos de fábrica", "alguno cambiado de tipo")
        if not 2 < k.sum() < len(POB) - 2: k, n = mo > sorted(mo)[len(mo) // 2 - 1], ("la mitad con menos motores cambiados de tipo", "la mitad con más")
        if 2 < k.sum() < len(POB) - 2: print("  - Según cómo venían los motores, que la señal no ve: " + "; ".join(f"{a} ({int(b.sum())}), {q[b].mean():.1f} {u} contra {T['seguir'][b].mean():.1f} siguiendo igual" for a, b in zip(n, (~k, k))) + ".")
        if "q" in T and not h["sigue"]: print(f"  - {limpia(el(DECIDE))} contra la tabla entrenada antes: {J[DECIDE, 'q'].t}. Esa tabla corrió con el cruce de siempre" + (" y con otro binario" if r == "idp" else "") + ".")
        if "apsana" in T and not h["sigue"]: print(f"  - La señal nueva en el AOS sin estado (AP), contra el mismo sin la señal: {J['apsana', 'apc'].t}. {limpia(el(DECIDE))} contra él: {J[DECIDE, 'apsana'].t}.")
        print("  - La mezcla que de verdad recibieron los hijos, en promedio y en el orden de --probs (una mezcla fija con la misma dosis): " + "; ".join(f"{el(b)}, " + ",".join(f"{v:.3f}" for v in D.loc[D.brazo == b, ["h_" + o for o in G.OPS]].mean()) for b in (DECIDE, GEMELO)) + ".")
        for b in (DECIDE, GEMELO):
            for e in ("llena", "vaciada"):
                x = [[int(k) for k in p.split(":")[1].split(",")] for t in D[D.brazo == b].usa.fillna("") for p in t.split() if p.startswith(e + ":")]
                if x: v = [sum(k) for k in zip(*x)]; o = sorted(zip(v, G.OPS), reverse=True)[:4]; print(f"  - Qué hace {el(b)} con la red {e} ({len(x)} ramas): " + ", ".join(f"{NOP[k]} {100 * a / sum(v):.0f}" for a, k in o) + " de cada 100 hijos.")
    print("\n" + tres(H))
    if len(H) > 1:
        hay = [r for r in H if not H[r]["sigue"]]
        for R in [hay] + [["hopper", "walker"]] * (len(hay) == 3): _, W, F = juntos({r: H[r] for r in R}); print("\n" + F[0]) if len(R) < 2 else print(f"\n{' + '.join(NOM[r] for r in R)} (secundario; 100 = lo que da empezar de nuevo). El AOS con estado (Q-learning) contra:\n" + "".join(f"  {w}\n" for w in W) + "\n".join("  - " + f for f in F))
        print("\nEn una mirada:"); K = [("¿arregla?", "corta"), ("¿es por la señal?", "2"), ("¿sirve separar la tabla por estado?", "4a"), ("¿rinde más que lo escrito a mano?", "5"), ("¿valió la pena seguir?", "seguir"), ("¿arreglar gana a empezar de nuevo?", "empezar")]
        def ve(h, k): w = h.get(k, "falta la segunda semilla" if h["sigue"] else "no se pregunta"); return "con una sola semilla, nada a favor" if w == "gana" and not h["dos"] else w
        for n, k in K: print(f"  {n:36s} " + "; ".join(f"{NOM[r]}: {ve(H[r], k)}" for r in H))
    print("\nLo que se dice siempre al lado:\n" + "\n".join("  - " + f for f in SIEMPRE))
NOP = dict(perturb_w="mover pesos", reassign_w="sortear pesos", add_conn="agregar conexión", add_node="agregar neurona", toggle="apagar o encender conexiones", flip="cambiar el signo", neuron_type="cambiar el tipo", i_offset="mover la corriente base", tau="mover el tiempo de la sinapsis", del_conn="borrar conexión", del_node="borrar neurona")
# ---------------------------------------------------------------- ensayo (datos inventados)
BASE = {**dict(seguir=.55, ap=.60, parejo=.62, reparar=.92, qsana=.95, bsana=.95, apc=.60, parejoc=.62), FIJA: .95}      # niveles exagerados, en veces lo que da empezar de nuevo: sólo para que cada frase salga
def inventa(r, m, sd, antes, rng):
    """40 poblaciones inventadas, con promedios y desvíos exactos: {brazo: exámenes} en esos niveles (en veces SANO), con ese desvío por brazo y un efecto de la población igual en todos."""
    import numpy as np
    N, n, b = SANO[r][0], len(POB), list(m); E = rng.normal(size=(n, len(b) + 1)); E = np.linalg.qr(E - E.mean(0))[0] * (n - 1) ** .5
    return {x: N * (m[x] + .10 * E[:, 0] + sd * E[:, k + 1]) for k, x in enumerate(b)}, N * (antes + .10 * E[:, 0])
ARREGLA, QUEDA, SIRVE = "arregla al NEAT de siempre, sin entrenarlo antes", "Para escribir que hace falta mirar la red queda una prueba", "Separar la tabla por estado sirve"
CASOS = [      # nombre, robot, qué cambia respecto de BASE, desvío, la red que ya tenía, qué tiene que decir, qué no puede decir; al final, si va con una sola semilla
    ("arregla, por la señal, y separar por estado no agrega nada", "hopper", {}, .08, .8, ["Seguir igual ya da 55 de cada 100", "En Hopper, el AOS con estado (Q-learning) " + ARREGLA, "recupera 89 de cada 100", "también recuperan la mitad la mezcla fija escrita a mano, su gemelo y la mezcla fija escrita a mano que borra más", "Y es por la señal", "separar la tabla por estado no agrega nada", "Llega solo a lo mismo"], ["ya recuperan la mitad, sin señal nueva", "poco que arreglar", QUEDA]),
    ("mejora, y no arregla", "hopper", {"qsana": .70, "bsana": .70, FIJA: .70}, .08, .8, ["mejora al NEAT de siempre, pero no lo arregla: recupera menos de la mitad", "recupera 33 de cada 100"], ["por la señal", "por estado", "quien ya sabe"]),
    ("el AOS sin estado hace lo mismo", "hopper", dict(ap=.95), .08, .8, ["mejora a seguir igual, pero el AOS sin estado (AP) hace lo mismo", "también recuperan la mitad el AOS sin estado (AP), la mezcla", "separar la tabla por estado no agrega nada"], [ARREGLA, "por la señal"]),
    ("los dos hacen lo mismo", "hopper", dict(ap=.95, parejo=.95), .08, .8, ["mejora a seguir igual, pero el AOS sin estado (AP) y repartir parejo hacen lo mismo"], [ARREGLA]),
    ("uno hace lo mismo y el otro rinde más: manda el peor", "hopper", dict(ap=.95, parejo=1.05), .08, .8, ["mejora a seguir igual, pero repartir parejo rinde más ("], [ARREGLA, "hace lo mismo ("]),
    ("no se separa de los dos", "hopper", dict(ap=.89, parejo=.89), .16, .8, ["mejora a seguir igual, pero no se demostró que haga falta: no se separa del AOS sin estado (AP) y repartir parejo"], [ARREGLA]),
    ("no lo arregla", "hopper", dict(qsana=.56), .08, .8, ["(Q-learning) no arregla al NEAT de siempre", "recuperan la mitad la mezcla fija escrita a mano, su gemelo"], ["no se demostró que", "también", "por la señal"]),
    ("lo empeora", "hopper", dict(qsana=.40), .08, .8, ["(Q-learning) empeora al NEAT de siempre"], ["por la señal"]),
    ("no se demostró que lo arregle", "hopper", {"qsana": .60, "bsana": .60, FIJA: .60}, .20, .8, ["no se demostró que el AOS con estado (Q-learning) arregle al NEAT de siempre"], ["por la señal", "por estado", "quien ya sabe"]),
    ("hay poco que arreglar, y lo mejora", "walker", {**dict.fromkeys(BASE, .93), "qsana": 1.10, "bsana": 1.10}, .08, .8, ["En Walker2d hay poco que arreglar: seguir igual ya da 93 de cada 100 de empezar de nuevo. El AOS con estado (Q-learning) mejora al NEAT de siempre, sin entrenarlo antes", "recupera todo lo perdido"], ["arregla al"]),
    ("hay poco que arreglar, y no lo mejora", "walker", {**dict.fromkeys(BASE, .93)}, .06, .8, ["hay poco que arreglar", "no mejora al NEAT de siempre"], ["arregla al", "por la señal"]),
    ("seguir igual rinde más que empezar de nuevo", "hopper", {**dict.fromkeys(BASE, 1.05), "qsana": 1.30}, .08, .8, ["hay poco que arreglar: seguir igual ya da 105 de cada 100", "mejora al NEAT de siempre, sin entrenarlo antes"], ["recupera todo", "de lo perdido"]),
    ("la mejora de una red que casi no lo necesitaba, corta", "hopper", {**dict.fromkeys(BASE, .905), "qsana": .95}, .02, .8, ["hay poco que arreglar", "mejora al NEAT de siempre, pero recupera menos de la mitad"], ["no lo arregla"]),
    ("bastan los arreglos: repartir parejo hace lo mismo", "hopper", dict(parejoc=.95), .08, .8, ["los dos arreglos del programa ya recuperan la mitad, sin señal nueva (repartir parejo contra seguir como venía", "Pero, sin la señal, repartir parejo hace lo mismo"], ["y con la señal rinde más", "Y es por la señal"]),
    ("bastan los arreglos, y con la señal rinde más", "hopper", dict(parejoc=.80, apc=.80), .08, .8, ["ya recuperan la mitad, sin señal nueva", "y con la señal rinde más", "Y es por la señal"], ["hacen lo mismo"]),
    ("sin la señal, los dos hacen lo mismo", "hopper", dict(parejoc=.95, apc=.95), .08, .8, ["Pero, sin la señal, el AOS sin estado (AP) y repartir parejo hacen lo mismo"], ["Y es por la señal"]),
    ("sin la señal, uno rinde más", "hopper", dict(parejoc=1.05, apc=.95), .08, .8, ["Pero, sin la señal, repartir parejo rinde más"], ["hace lo mismo", "Y es por la señal"]),
    ("no se separa de AP con los arreglos", "hopper", dict(apc=.89), .16, .8, ["no se demostró que sea por la señal: no se separa del AOS sin estado (AP)"], ["Y es por la señal"]),
    ("le gana al gemelo y a lo escrito a mano: queda una prueba", "walker", {"bsana": .75, FIJA: .80}, .08, .8, [SIRVE, "Rinde más que una mezcla fija", QUEDA], ["no agrega nada"]),
    ("separar por estado sirve, y lo escrito a mano hace lo mismo", "walker", dict(bsana=.75), .08, .8, [SIRVE, "Llega solo a lo mismo"], [QUEDA]),
    ("separar por estado perjudica", "hopper", dict(bsana=1.06), .08, .8, ["Separar la tabla por estado perjudica"], [QUEDA]),
    ("lo escrito a mano rinde más", "hopper", {FIJA: 1.06}, .08, .8, ["Una mezcla fija escrita a mano rinde más"], [QUEDA]),
    ("no se puede decir: ni el estado ni lo escrito a mano", "hopper", {"bsana": .89, FIJA: .89}, .16, .8, ["Si separar la tabla por estado sirve, no se puede decir", "Si rinde más o menos que una mezcla fija escrita a mano, no se puede decir"], [QUEDA]),
    ("gana, por menos de 10 %", "hopper", dict(bsana=.90), .03, .8, [SIRVE, "por menos de 10 %"], [QUEDA]),
    ("mismo gasto: conviene arreglar", "hopper", dict(qsana=1.20, bsana=1.20), .08, .8, ["Con el mismo gasto, conviene arreglar", "Valió la pena seguir"], []),
    ("mismo gasto: conviene empezar de nuevo", "hopper", dict(qsana=.80), .08, .95, ["Con el mismo gasto, conviene empezar de nuevo", "Más valía quedarse con la red que ya había"], []),
    ("mismo gasto: no se distinguen", "hopper", dict(qsana=.93), .20, .87, ["Con el mismo gasto, arreglar y empezar de nuevo no se distinguen: 11.7 y 12.6 m", "Si valió la pena seguir, no se puede decir"], []),
    ("péndulo: arreglar da lo mismo y cuesta la mitad", "idp", dict(qsana=.99), .08, .99, ["Conviene arreglar: da lo mismo que empezar de nuevo y gasta la mitad", "Seguir no agrega nada", "Para quien no tiene una mezcla afinada, empezar de nuevo repartiendo parejo da 15.4 s: ahí conviene arreglar"], ["mismo gasto"]),
    ("primera semilla: corre la segunda", "hopper", {}, .08, .8, ["queda sobre los tres", "Corre la segunda, data/ciclo/SIEMPRE3b_hopper.txt. Todavía no se escribe nada a favor"], ["arregla al", "por la señal", "por estado", "conviene"], True),
    ("primera semilla: se para", "hopper", dict(parejo=1.10, bsana=.70, apc=.70), .08, .8, ["no queda sobre los tres", "No corre la segunda. Se escribe lo que salió, y nada a favor", "mejora a seguir igual, pero repartir parejo rinde más", "¿Sirve separar la tabla por estado? Con una sola semilla no se escribe a favor", "¿Valió la pena seguir? Con una sola semilla no se escribe a favor"], [ARREGLA, "por la señal", SIRVE, "Valió la pena seguir ("], True),
    ("primera semilla en el péndulo", "idp", {}, .08, .7, ["Falta la segunda, la de la prueba E de la 62.1. Todavía no se escribe nada a favor"], ["Corre la segunda", "arregla al"], True)]
def ensayo():
    import numpy as np
    rng = np.random.default_rng(7); n = mal = 0
    def ve(nombre, o, si, no=()): nonlocal n, mal; f = [x for x in si if x not in o] + ["(sobra) " + x for x in no if x in o]; n += 1; mal += bool(f); print(f"[{'MAL' if f else 'bien'}] {nombre}: {o}" + (f"\n      LE FALTA O LE SOBRA: {f}" if f else ""))
    def caso(r, m, sd=.08, an=.8, dos=True): T, a = inventa(r, {**BASE, **m}, sd, an, rng); return veredicto(r, T, a, dos)
    for t, r, m, sd, an, si, no, *una in CASOS: ve(t, " ".join(caso(r, m, sd, an, not una)[1]), si, no)
    v = np.zeros(40, bool); s = v.copy(); s[:30] = True
    for t, m, a, b, d in (("mecanismo que calza", {}, s, v, "El mecanismo calza"), ("sube sin red sana", {}, v, v, "la explicación está mal"), ("red sana sin subir", dict(qsana=.55), s, v, "falta algo que la señal no ve"), ("nada", dict(qsana=.55), v, v, "Ni sube el examen")): ve(t, mecanismo(caso("hopper", m)[0], a, b), [d])
    for t, X, si, no in (("juntos, por la señal", ({}, {}, {}), ["Juntando el péndulo, Hopper y Walker2d, es por la señal", "separar la tabla por estado no agrega nada", "Esto no dice en cuál robot. El péndulo siguió un cuarto"], []), ("juntos: en uno los arreglos hacen lo mismo y en los otros no", (dict(parejoc=.95), {}, {}), ["es por la señal"], []), ("juntos: sin la señal, lo mismo", tuple([dict(parejoc=.95)] * 3), ["sin la señal, repartir parejo hace lo mismo"], ["es por la señal"])):
        ve(t, " ".join(juntos({r: caso(r, m, .12)[0] for r, m in zip(ROB, X)})[2]), si, no)
    H = {r: caso(r, dict(bsana=.70), .08, .8, r != "walker")[0] for r in ROB}; ve("juntos: falta una segunda semilla", " ".join(juntos({r: H[r] for r in ("hopper", "walker")})[2]), ["Todavía no hay lectura conjunta"]); H["walker"].update(sigue=False); ve("juntos: uno se paró en la primera", " ".join(juntos(H)[2]), ["¿sirve separar la tabla por estado? Con una sola semilla en Walker2d no se escribe a favor"], ["separar la tabla por estado sirve", "es por la señal ("])
    SI, NO, X = {}, dict(qsana=.56), dict(parejo=.95); INI = "El AOS con estado (Q-learning), sin entrenarlo antes y con los mismos números, arregla al NEAT de siempre "
    for t, Z, va, si in (("los tres", (SI, SI, SI), 1, [INI + "en los tres robots."]), ("el péndulo y uno", (SI, NO, SI), 1, [INI + "en el péndulo y en Walker2d; en Hopper no lo arregla."]), ("sólo el péndulo, con la red vaciada", (SI, NO, NO), 1, [INI + "sólo en el péndulo; en Hopper no lo arregla (ahí la red llena no es lo que frena al robot); en Walker2d no lo arregla (ahí"]), ("sólo el péndulo, sin vaciar la red", (SI, NO, X), 0, ["en Hopper no lo arregla (ahí la tabla no logró vaciarla); en Walker2d mejora a seguir igual, pero repartir parejo hace lo mismo (ahí la tabla"]), ("los otros dos", (X, SI, SI), 1, [INI + "en Hopper y en Walker2d; en el péndulo mejora a seguir igual, pero repartir parejo hace lo mismo, y con la tabla entrenada antes sí (63.1)."]), ("uno de los otros dos", (NO, SI, NO), 1, [INI + "en Hopper; en el péndulo no lo arregla; en Walker2d no lo arregla."]),
            ("ninguno", (NO, NO, X), 1, ["No se demostró en ninguno de los tres", "Queda lo de la 63.1"]), ("ninguno, y en uno había poco que arreglar", (NO, NO, {**dict.fromkeys(BASE, .93), "qsana": 1.1}), 1, ["No se demostró en ninguno de los tres que arregle al NEAT de siempre; en Walker2d, donde había poco que arreglar, lo mejora, sin entrenarlo antes. Queda"])): ve("tres robots, " + t, tres({r: {**caso(r, m)[0], "vacia": bool(va)} for r, m in zip(ROB, Z)}), si)
    ve("tres robots, falta uno", tres({r: caso(r, {})[0] for r in ROB[:2]}), ["todavía no se escribe; falta Walker2d"]); print(f"{n - mal} de {n} bien\n"); azar(rng); return mal
DESV, YA = dict(idp=9.7, hopper=2.8, walker=3.3), dict(idp=25.4, hopper=10.8, walker=8.8)      # desvío de la diferencia entre dos ramas de una misma población (lo midió el diseño en ramas viejas), y lo que da la mejor red que ya tenían
def prueba(r, m, rng):
    """Una prueba inventada entera, por etapas: la primera semilla y, si lo pide, la segunda. m = {brazo: nivel}, en la unidad del robot. En el péndulo los brazos de la 63 llevan una semilla y los demás, dos. Lo que da empezar de nuevo también se sortea, con su error. Devuelve los hechos y si se paró en la primera."""
    N = SANO[r]; SANO[r] = (N[0] + rng.normal() * N[1], N[1])
    try: return etapas(r, m, rng)
    finally: SANO[r] = N
def etapas(r, m, rng):
    sd, n = DESV[r] / 2 ** .5, len(POB); z = lambda k=1: rng.normal(size=n) * sd / k ** .5; antes = YA[r] + z()
    if r == "idp": return veredicto(r, {b: v + z(1 if b in ("seguir", "reparar") + RIVAL else 2) for b, v in m.items()}, antes)[0], False
    T = {b: v + z() for b, v in m.items()}; h = veredicto(r, T, antes, False)[0]; return (veredicto(r, {b: x if b == "reparar" else (x + m[b] + z()) / 2 for b, x in T.items()}, antes)[0], False) if h["sigue"] else (h, True)
def azar(rng, n=1500):
    """La regla entera sobre pruebas inventadas. Con todo igual, ¿cada cuánto sale una frase a favor? Y si pasa lo que se espera, ¿cada cuánto se alcanza a decir?"""
    esp = {r: {b: v[0] for b, v in ESPERA[r].items() if b in BASE} for r in ROB}; s = {r: esp[r]["seguir"] for r in ROB}; D = dict(idp=12, hopper=2, walker=2); C0 = "seguir reparar ap apc".split()
    for t, M in (("TODOS LOS BRAZOS RINDEN IGUAL", {r: dict.fromkeys(BASE, s[r]) for r in ROB}), ("CUALQUIER CAMBIO ARREGLA LO MISMO (2 m; 12 s en el péndulo)", {r: {b: s[r] + D[r] * (b != "seguir") for b in BASE} for r in ROB}), ("REPARTIR PAREJO HACE LO MISMO QUE LA TABLA (2 m), Y AP NO ARREGLA NADA", {r: {b: s[r] + D[r] * (b not in C0) for b in BASE} for r in ROB}), ("PASA LO QUE SE ESPERA", esp)):
        C = collections.defaultdict(collections.Counter)
        for _ in range(n):
            H, A = {}, []
            for r in ROB:
                h, para = prueba(r, M[r], rng); H[r] = h; g = lambda k, w="gana": h.get(k) == w and (h["dos"] or w != "gana"); x = {"la principal: arregla (o mejora, si había poco)": h["1"] == "arregla", "es por la señal": g("2"), "separar por estado sirve": g("4a"), "separar por estado no agrega nada": g("4a", "da lo mismo"), "rinde más que lo escrito a mano": g("5"), "lo mismo que lo escrito a mano": g("5", "da lo mismo"), "conviene arreglar": g("empezar"), "conviene empezar de nuevo": g("empezar", "pierde"), "se para en la primera semilla": para, "hay poco que arreglar": h["poco"]}
                x["alguna frase a favor de la tabla"] = any(x[k] for k in list(x)[:3] + ["rinde más que lo escrito a mano", "conviene arreglar"]); C[r].update(k for k, v in x.items() if v); A.append(x)
            C["dos"].update(k for k in x if A[1][k] or A[2][k]); a = [r for r in ROB if H[r]["arregla"]]; C["tres"][len(a) if len(a) != 1 or a == ["idp"] else "uno de los otros"] += 1; C["cuales"]["+".join(NOM[r] for r in a) or "ninguno"] += 1; j = juntos(H)[0]
            C["juntos"].update(k for k, (q, w) in {"es por la señal": ("2", "gana"), "separar por estado sirve": ("4a", "gana"), "separar por estado no agrega nada": ("4a", "da lo mismo"), "rinde más que lo escrito a mano": ("5", "gana"), "lo mismo que lo escrito a mano": ("5", "da lo mismo")}.items() if j.get(q) == w)
        print(f"SI {t}. De cada 100 pruebas inventadas ({n}):\n   {'':50s}" + "".join(f"{c:>14s}" for c in [NOM[r] for r in ROB] + ["H. o W.", "juntos"])); [print(f"   {k:50s}" + "".join(f"{100 * C[c][k] / n:14.1f}" for c in (*ROB, "dos")) + (f"{100 * C['juntos'][k] / n:14.1f}" if k in ("es por la señal", "separar por estado sirve", "separar por estado no agrega nada", "rinde más que lo escrito a mano", "lo mismo que lo escrito a mano") else "")) for k in x]
        print("   ¿Dónde arregla? " + "; ".join(f"{k}, {100 * v / n:.1f}" for k, v in C["cuales"].most_common()) + ".")
def inventado(carpeta, robots=ROB, dos=True):
    """Archivos completos con datos inventados, para probar leer y figura: una fila por cada rama que tendría que haber, en los niveles que se esperan."""
    import numpy as np
    rng = np.random.default_rng(11); VACIA = dict(qsana=346, bsana=346, reparar=1580, reparac=1360, fijac=658, fija=840, q=856, gemelo=1800)
    for r in robots:
        sd, N = DESV[r] / 2 ** .5, SANO[r][0]; po = {p: rng.normal() * .08 * N for p in POB}; an = {p: YA[r] + po[p] + rng.normal() * sd for p in POB}; mo = {p: rng.random() < .3 for p in POB}; oc = {p: rng.uniform(300, 420) for p in POB}; F = []
        for x in ramas(r, dos):
            p, v = x.poblacion, x.brazo in VACIA; g = int(VACIA.get(x.brazo, 0) * rng.uniform(.8, 1.3)); g = g if v and g < LARGO[r] else ""; h = np.full(11, .05); h[[2, 10]] = (.2, .35) if v else (.08, .08); h /= h.sum(); e = max(.3, ESPERA[r].get(x.brazo, (N,))[0] + po[p] + rng.normal() * sd); u = ",".join(str(int(1000 * z)) for z in h); a = max(.3, an[p])
            F.append([r, p, x.brazo, x.semilla, x.archivo, f"{e:.4f}", f"{a:.4f}", f"{max(e, a):.4f}", f"{max(e, a):.4f}", f"{.95 * e:.4f}", f"{.94 * e:.4f}", f"{(.94 if LARGO[r] == 1875 else .85) * e:.4f}", f"{oc[p]:.1f}", f"{rng.uniform(0, 4) if g else oc[p] * 1.2:.1f}", "1500.0", "300.0" if g else "1700.0", g, "0.10", "0.40", *(["1.00"] * 2 if S.VIT[r] else ["", ""]), "0.00", "1.00" if g else "0.00", *([f"{mo[p] / 2:.3f}"] * 2), "0.0000" if "op-mask" in x.ops else "0.0500", "0.0900"] + [f"{z:.4f}" for z in h] + [f"llena:{u}" + f" vaciada:{u}" * bool(g), "mullo" if x.binario == R13 else "xi"])
        with open(f"{carpeta}/siempre3_{r}.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(CAMPOS); w.writerows(F)
# ---------------------------------------------------------------- figura
def figura(robots, sale="results/figs_azar100/siempre3.png", aviso=False):
    """Un panel por robot. Punto chico: una corrida; punto grande: promedio de las 40; barra: intervalo t de 95 %. Líneas: la mejor red que esas corridas ya tenían, y empezar de nuevo (media corrida desde cero)."""
    import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
    INK, TXT, BG, ORA, AZU, GRI, CLA = "#14213D", "#4A5568", "#F7F6F2", "#D9661F", "#2A5FA5", "#8A93A0", "#C3C8CE"; COL = dict(qsana=AZU, ap=ORA, apc=ORA, apsana=ORA)
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 14, "xtick.color": TXT, "ytick.color": INK, "text.color": TXT, "axes.labelcolor": TXT, "axes.edgecolor": "#C9CDD3", "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})
    P = {r: carga(r)[1:] for r in robots}; hay = lambda b: all(b in T for T, *_ in P.values()); G1 = [b for b in ("qsana", "bsana", "apsana", "fijac", "reparac", "parejoc", "apc") if hay(b)]; G2 = [b for b in ("reparar", "parejo", "ap", "seguir") if hay(b)]; n = len(G1) + len(G2)
    NF = dict(qsana="AOS con estado (Q-learning)", bsana="el mismo, sin separar por estado", apsana="AOS sin estado, señal nueva", fijac="mezcla fija a mano, borra más", reparac="mezcla fija a mano", reparar="mezcla fija a mano", parejoc="repartir parejo", parejo="repartir parejo", apc="AOS sin estado (AP)", ap="AOS sin estado (AP)", seguir="seguir con las tasas de NEAT")
    Y = {b: n - k + 1.05 for k, b in enumerate(G1)} | {b: len(G2) - k for k, b in enumerate(G2)}; alto = n + 1.95; W = 3.55 + 3.75 * len(P)
    def corta(s, pt, peso):
        """Un texto en los renglones que hagan falta para que quepa a lo ancho."""
        R = [""]
        for p in s.split():
            x = f"{R[-1]} {p}".strip(); cabe = TextPath((0, 0), x, size=pt, prop=FontProperties(family="Liberation Sans", weight=peso)).get_extents().width / 72 < W - .45
            if cabe: R[-1] = x
            else: R.append(p)
        return R
    TI = corta("DATOS INVENTADOS: así se verá" if aviso else "Una corrida normal de NEAT que se llenó de neuronas: ¿quién la arregla?", 18, "bold"); SU = corta(f"Las mismas {len(POB)} corridas{' de cada robot' * (len(P) > 1)}, seguidas de cada forma. Punto chico, una corrida; punto grande, el promedio, con su intervalo de 95 %", 14, "normal")
    baja = .3 * len(TI) - .3; sobra = baja + .25 * len(SU) - .25; H = 2.05 + .56 * alto + sobra; fig, A = plt.subplots(1, len(P), figsize=(W, H), squeeze=False); fig.subplots_adjust(left=3.3 / W, right=1 - .25 / W, top=1 - (1.67 + sobra) / H, bottom=.72 / H, wspace=.13); g = np.random.default_rng(1)
    for a, (r, (T, antes, dos)) in zip(A[0], P.items()):
        N = SANO[r][0]; ya = antes.mean(); tope = 50 if r == "idp" else 5 * int(np.ceil(max(np.quantile(T[b], .995) for b in Y) / 5)); X = range(0, tope + 1, 10 if tope > 25 else 5); a.vlines(X, .35, alto, color="#E3E3DE", lw=.8, zorder=0)
        for x, et, ha in ((ya, "lo que ya\ntenían", "right" if ya < N else "left"), (N, "empezar\nde nuevo", "left" if ya < N else "right")): a.plot([x, x], [.35, alto], color=INK, lw=1.2, ls=(0, (4, 3)), zorder=1); a.text(x, alto + .08, et, ha=ha, va="bottom", fontsize=12, color=TXT, linespacing=1.05)
        for b, k in Y.items():
            x = T[b]; m, e, gl = par(x); e *= tq(.95, gl); c = COL.get(b, GRI); a.plot(np.clip(x, 0, tope), k - .02 + g.uniform(-.17, .17, len(x)), "o", ms=4.6, color=CLA, mec=BG, mew=.6, zorder=2, clip_on=False); a.plot([m - e, m + e], [k, k], color=c, lw=3.4, solid_capstyle="round", zorder=3); a.plot(m, k, "o", ms=12.5, color=c, mec=BG, mew=2, zorder=4)
            a.annotate(f"{m:.1f}", (m, k), xytext=(0, 10.5), textcoords="offset points", ha="center", va="bottom", fontsize=12.5, color=INK, fontweight="bold", zorder=5, bbox=dict(boxstyle="square,pad=.12", fc=BG, ec="none"))      # con fondo: las líneas cortadas no cruzan el número
        a.set_xlim(0, tope); a.set_ylim(.35, alto); a.set_xticks(X); a.tick_params(length=0); a.set_xlabel(("segundos en pie (de 50)" if r == "idp" else "metros") + ("" if dos else "; una semilla")); a.set_title(NOM[r][0].upper() + NOM[r][1:], loc="left", fontsize=16, color=INK, fontweight="bold", pad=39)
        a.annotate({1875: "un cuarto de corrida más", 3750: "media corrida más"}.get(LARGO[r], f"{LARGO[r]} generaciones más"), (1, 1), xycoords="axes fraction", xytext=(0, 39), textcoords="offset points", ha="right", va="baseline", fontsize=12.5, color=TXT); a.set_yticks(list(Y.values()), [NF[b] for b in Y] if a is A[0][0] else [""] * n)
        if a is A[0][0]:
            for l, b in zip(a.get_yticklabels(), Y): l.set_color(COL.get(b, TXT)); l.set_fontweight("bold" if b in COL else "normal")
            for y, s in ((n + 1.62, "con los dos arreglos del programa"), (len(G2) + .58, "tal como hasta ahora")): a.annotate(s, (0, y), xycoords=("axes fraction", "data"), xytext=(-7, 0), textcoords="offset points", ha="right", va="center", fontsize=12, color=GRI, style="italic")
    for k, s in enumerate(TI): fig.text(.2 / W, 1 - (.42 + .3 * k) / H, s, fontsize=18, color=INK, fontweight="bold")
    for k, s in enumerate(SU): fig.text(.2 / W, 1 - (.75 + baja + .25 * k) / H, s, fontsize=14, color=TXT)
    fig.savefig(sale, dpi=110); print("->", sale)
if __name__ == "__main__":
    a, z = sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:]
    if a in ("prepara", "escribe") and len(z) == 1 and z[0] in ROB: {"prepara": prepara, "escribe": escribe}[a](z[0])
    elif a in ("exportar", "costo") and z and z[0] in ROB: {"exportar": exporta, "costo": costo}[a](z[0], cuales=tuple(z[1:]))
    elif a == "ensayo": sys.exit(ensayo())
    elif a == "figura" and len(z) == 2 and z[0] == "inventado": inventado(z[1]); RES = z[1]; figura(ROB, z[1] + "/siempre3_inventado.png", True)      # con las dos semillas en Hopper y Walker2d
    elif a == "figura" and set(z) <= set(ROB): figura(z or [r for r in ROB if pedazos(r)] or sys.exit("Todavía no hay ningún results/siempre3_<robot>.csv"))
    elif a == "leer" and set(z) <= set(ROB): lee(z or [r for r in ROB if pedazos(r)] or sys.exit("Todavía no hay ningún results/siempre3_<robot>.csv"))
    else: sys.exit(__doc__)
