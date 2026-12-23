#!/usr/bin/env python3
"""Cola de corridas de mullo para el ciclo de investigación (docs/notes/autoresearch-aos.md). Sigue sola aunque el notebook esté apagado.

Tareas: logs/cola/<prioridad>_<prueba>.txt, una orden por línea (las escribe scripts_ciclo.sh con RUN=cola). Orden alfabético = prioridad.
  Una línea «# espera: <patrón de archivos> <n>» deja el archivo en espera hasta que existan n archivos con ese patrón.
Hebras: nunca más que logs/tope_hebras (250) contando todo lo nuestro. Ant conserva las suyas mientras a la cola le queden al menos MIN (60);
si no, scripts_mullo_tope.py pausa las corridas de Ant que no caben. Cuando Ant termina, la cola ocupa todo el tope.
Una tarea que falla se reintenta dos veces al final de su prueba. Nada se mata: si la cola se cierra, lo que corre sigue, y al reabrirla no se repite.
Lo de más prioridad no espera turno: parte apenas cabe junto a lo que va antes que él, y scripts_mullo_tope.py pone en pausa lo de menor prioridad (sin perder nada).

  tmux new-session -d -s COLA "python3 scripts_mullo_cola.py >> logs/cola/cola.out 2>&1"
  python3 scripts_mullo_cola.py --ver        avance por prueba y hebras en uso
"""
import collections, glob, os, re, subprocess, sys, time

os.chdir(os.path.dirname(os.path.abspath(__file__))); DIR = "logs/cola"; HECHO = f"{DIR}/hecho.csv"; MIN, INTENTOS = 60, 3
ANT = re.compile(r"runs_cluster/(F0_optuna20_ant|F1N_ant|C3P20_ant)/")
hebras = lambda t: int(m[1]) if (m := re.search(r"--threads (\d+)", t)) else 1          # noqa: E731
salida = lambda t: m[1] if (m := re.search(r"--out (\S+)", t)) else t                     # noqa: E731
PAUSA = set()


def llena(p):
    """¿Existe y tiene algo? Hasta el binario R10 el examen del campeón reelegido se crea vacío y se llena unos segundos después."""
    try: return os.path.getsize(p) > 0
    except OSError: return False


def terminada(t):
    """¿Dejó todos sus resultados? Para lo que termina mientras la cola está cerrada."""
    f = ["best_genome.txt", "generalization.txt"] + ["generalization_post.txt"] * ("--adopt" in t) + ["generalization_reeval.txt"] * ("--reeval-top" in t)
    return "--out " in t and all(llena(f"{salida(t)}/{x}") for x in f)


def procesos():
    """{carpeta de salida: hebras} de los programas neat_snn propios, separados en Ant y el resto."""
    ant, otros = {}, {}; PAUSA.clear()
    for p in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{p}").st_uid != os.getuid(): continue
            a = open(f"/proc/{p}/cmdline", "rb").read().decode(errors="replace").split("\0"); e = open(f"/proc/{p}/stat").read().rsplit(")", 1)[1].split()[0]
        except (OSError, IndexError):
            continue
        if not os.path.basename(a[0]).startswith("neat_snn") or "--threads" not in a: continue
        out = a[a.index("--out") + 1] if "--out" in a else p; k = out if out not in otros else f"{out}#{p}"
        (ant if ANT.search(out) else otros)[k] = int(a[a.index("--threads") + 1])
        if e in "Tt": PAUSA.add(k)
    return ant, otros


def pruebas():
    """[(archivo, ¿puede partir?, [(número, orden)])]"""
    r = []
    for f in sorted(glob.glob(f"{DIR}/*.txt")):
        L = open(f).read().splitlines(); w = [re.match(r"# espera: (\S+) (\d+)", l) for l in L]; w = [m for m in w if m]
        r.append((os.path.basename(f), all(sum(map(llena, glob.glob(m[1]))) >= int(m[2]) for m in w), [(i, l) for i, l in enumerate(L) if l.strip() and not l.startswith("#")]))
    return r


def historia():
    ok, mal = set(), collections.Counter()
    if os.path.exists(HECHO):
        for l in open(HECHO).read().splitlines():
            _, f, i, rc, _ = l.split(","); ok.add((f, int(i))) if rc == "0" else mal.update([(f, int(i))])
    return ok, mal


def tope():
    try: return int(open("logs/tope_hebras").read())
    except (OSError, ValueError): return 250


def ver():
    ok, mal = historia(); ant, otros = procesos(); T = tope()
    print(f"{time.strftime('%d %b %H:%M')}  tope {T}: Ant {sum(h for o, h in ant.items() if o not in PAUSA)}, resto {sum(h for o, h in otros.items() if o not in PAUSA)}; en pausa {len(PAUSA)} corridas")
    for f, lista, L in pruebas():
        n = [(f, i) for i, _ in L]; c = sum(salida(t) in otros for _, t in L); z = sum(salida(t) in PAUSA for _, t in L)
        print(f"  {f:34s} {len(L):4d} corridas: {sum(k in ok for k in n):4d} listas, {c - z:3d} corriendo, {sum(mal[k] >= INTENTOS and k not in ok for k in n):2d} fallidas" + (f", {z} en pausa" if z else "") + ("" if lista else "   (en espera de sus poblaciones)"))


def main():
    os.makedirs(DIR, exist_ok=True); hijos = {}
    print(time.strftime("%F %T"), "cola abierta", flush=True)
    while True:
        for k, (p, t0) in list(hijos.items()):
            if p.poll() is not None:
                del hijos[k]
                with open(HECHO, "a") as h: h.write(f"{time.strftime('%F %T')},{k[0]},{k[1]},{p.returncode},{time.time() - t0:.0f}\n")
        ok, mal = historia(); ant, otros = procesos(); cupo = max(tope() - sum(ant.values()), MIN); P = pruebas()
        with open(HECHO, "a") as g:                                                        # terminaron mientras la cola estaba cerrada
            for f, _, L in P:
                for i, t in L:
                    if (f, i) not in ok and (f, i) not in hijos and salida(t) not in otros and terminada(t): ok.add((f, i)); g.write(f"{time.strftime('%F %T')},{f},{i},0,0\n")
        lugar = {salida(t): (f, i) for f, _, L in P for i, t in L}; usa = [(lugar.get(o.split("#")[0], ("~", 0)), h) for o, h in otros.items()]
        usa += [((f, i), hebras(t)) for f, _, L in P for i, t in L if (f, i) in hijos and salida(t) not in otros]      # recién lanzadas
        cand = [((f, i), t) for f, lista, L in P if lista for i, t in L if (f, i) not in ok and (f, i) not in hijos and mal[f, i] < INTENTOS and salida(t) not in otros]
        for k, t in sorted(cand, key=lambda c: (c[0][0], mal[c[0]] > 0, c[0][1])):         # lo que falló una vez, al final de su prueba
            h = hebras(t)
            if sum(x for l, x in usa if l < k) + h > cupo: break                             # sólo cuenta lo que va antes; lo de después se pausa solo
            os.makedirs(f"{DIR}/log", exist_ok=True); g = open(f"{DIR}/log/{k[0][:-4]}_{k[1]}.out", "a")
            hijos[k] = (subprocess.Popen(t, shell=True, executable="/bin/bash", stdout=g, stderr=subprocess.STDOUT, start_new_session=True), time.time()); usa.append((k, h))
        time.sleep(20)


ver() if "--ver" in sys.argv else main()
