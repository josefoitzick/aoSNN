#!/usr/bin/env python3
"""Da más hebras a las corridas más atrasadas de una prueba de la cola de mullo, cuando lo que sigue las está esperando.

  python3 scripts_mullo_acelera.py <archivo de logs/cola> <hebras>:<horas> [<hebras>:<horas> ...]        --ver sólo muestra
    p. ej. 6:2.0 4:1.25 = 6 hebras a las que les falten más de 2 horas y 4 a las que les falte más de 1.25

A esas corridas les cambia «--threads» en la cola y las corta justo después de un punto de control; la cola las
vuelve a lanzar desde ahí. El resultado no cambia (la evolución no depende del número de hebras y reanudar da lo mismo bit a bit). Los cortes no cuentan como fallos:
pasan a logs/cola/cortes_a_proposito.csv. Sólo toca corridas de esa prueba, lanzadas por la cola y de este usuario.
"""
import glob, os, re, signal, sys, time

os.chdir(os.path.dirname(os.path.abspath(__file__))); VER = "--ver" in sys.argv; a = [x for x in sys.argv[1:] if x != "--ver"]
if len(a) < 2: sys.exit(__doc__)
F = "logs/cola/" + os.path.basename(a[0]); PLAN = sorted(((float(x.split(":")[1]), int(x.split(":")[0])) for x in a[1:]), reverse=True); HECHO = "logs/cola/hecho.csv"


def procesos():
    r = {}
    for p in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{p}").st_uid != os.getuid(): continue
            c = open(f"/proc/{p}/cmdline", "rb").read().decode(errors="replace").split("\0")
        except OSError: continue
        if os.path.basename(c[0]).startswith("neat_snn") and "--out" in c: r[c[c.index("--out") + 1]] = int(p)
    return r


def ritmo(d):
    """(última generación, segundos por generación): mediana de las últimas 60, que no se mueve si la corrida estuvo en pausa."""
    with open(d + "/gen.csv", "rb") as f: n = f.seek(0, 2); f.seek(max(0, n - 20000)); L = [l.split(",") for l in f.read().decode().split("\n")[1:] if l.count(",") >= 14]
    t = sorted(float(l[-1]) for l in L[-60:]); return int(L[-1][0]), t[len(t) // 2]


def cambia(i, H):
    """Reescribe una sola línea del archivo de la cola, que identifica cada orden por su número de línea."""
    L = open(F).read().split("\n"); L[i] = re.sub(r"--threads \d+", f"--threads {H}", L[i]); open(F + ".tmp", "w").write("\n".join(L)); os.replace(F + ".tmp", F)


T = {}
P = procesos()
for i, l in enumerate(open(F).read().splitlines()):
    m = re.search(r"--out (\S+)", l)
    if not m or l.startswith("#") or m[1] not in P: continue
    g, s = ritmo(m[1]); G = int(re.search(r"--gens (\d+)", l)[1]); C = int(re.search(r"--checkpoint-every (\d+)", l)[1]); h = (G - g) * s / 3600
    H = next((n for f, n in PLAN if h > f), 0)
    if H > int(re.search(r"--threads (\d+)", l)[1]): T[m[1]] = (h, i, C, G, H)
T = dict(sorted(T.items(), key=lambda x: -x[1][0]))
print(time.strftime("%F %T"), f"{len(T)} corridas de {F} por acelerar: " + ", ".join(f"{sum(x[4] == n for x in T.values())} con {n} hebras (más de {f} h)" for f, n in PLAN), flush=True)
if VER:
    for d, (h, i, C, G, H) in T.items(): print(f"  {d}  faltan {h:.1f} h, generación {ritmo(d)[0]} -> {H} hebras")
    sys.exit()
cortadas = set()
while T:
    P = procesos()
    for d, (h, i, C, G, H) in list(T.items()):
        if d not in P or os.path.exists(d + "/best_genome.txt"): del T[d]; continue
        g, s = ritmo(d); r = g % C; k = d + "/checkpoint.txt"
        if G - g < C / 3: del T[d]; continue                                                 # ya casi termina
        if r < C / 8 and g > C and os.path.exists(k) and time.time() - os.path.getmtime(k) < C / 8 * s * 2 + 60:
            cambia(i, H); os.kill(P[d], signal.SIGTERM); cortadas.add(i); del T[d]; print(time.strftime("%T"), f"{d}: generación {g}, sigue con {H} hebras", flush=True)
    time.sleep(15)
time.sleep(60); b = os.path.basename(F)                                                      # los cortes no son fallos
L = open(HECHO).read().splitlines(keepends=True); mio = [l for l in L if (c := l.split(","))[1] == b and int(c[2]) in cortadas and c[3] == "-15"]
if mio:
    n = len(L); L2 = open(HECHO).read().splitlines(keepends=True); open(HECHO + ".tmp", "w").writelines(l for l in L2 if l not in mio); os.replace(HECHO + ".tmp", HECHO); open("logs/cola/cortes_a_proposito.csv", "a").writelines(mio)
print(time.strftime("%F %T"), f"listo: {len(cortadas)} corridas aceleradas", flush=True)
