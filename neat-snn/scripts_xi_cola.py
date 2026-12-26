#!/usr/bin/env python3
"""Cola de corridas de xi (SLURM) para el ciclo de investigación (docs/notes/autoresearch-aos.md). Sigue sola aunque el notebook esté apagado.

Lee los mismos archivos que la cola de mullo: logs/cola/<prioridad>_<prueba>.txt, una orden por línea (las escribe scripts_ciclo.sh con RUN=cola). Orden alfabético = prioridad.
  Una línea «# espera: <patrón de archivos> <n>» deja el archivo en espera hasta que existan n archivos con ese patrón.
Cada minuto manda a SLURM, como arreglos, sólo lo que cabe en los núcleos libres más un colchón de COLCHON hebras en espera. Así lo que llega con más prioridad
parte antes que lo viejo, y quien más use xi no queda detrás de miles de trabajos nuestros (además van con --nice). Nunca usa la partición GPU.
Una corrida que sale de SLURM sin dejar su examen se manda otra vez (hasta INTENTOS veces) y sigue desde su punto de control. Cerrar la cola no mata nada.

  tmux new-session -d -s COLA "python3 scripts_xi_cola.py >> logs/cola/cola.out 2>&1"
  python3 scripts_xi_cola.py --ver        avance por prueba
  echo 4 > logs/cola/hebras_max           tope de hebras por corrida (el resultado no cambia); sin el archivo, las que pida cada orden
  echo 200 > logs/tope_hebras             tope de hebras nuestras en la partición, contando lo que no lanzó la cola; sin el archivo, toda la partición
"""
import collections, glob, os, re, subprocess, sys, time

os.chdir(os.path.dirname(os.path.abspath(__file__))); DIR = "logs/cola"; ENV, HECHO = f"{DIR}/enviado_xi.csv", f"{DIR}/hecho_xi.csv"
COLCHON, INTENTOS, PART, GRACIA = 32, 3, "batch", 240                                    # GRACIA: segundos que se espera a que un archivo recién escrito se vea por NFS
hebras = lambda t: int(m[1]) if (m := re.search(r"--threads (\d+)", t)) else 1          # noqa: E731
salida = lambda t: m[1] if (m := re.search(r"--out (\S+)", t)) else t                     # noqa: E731


def dice(*a): print(time.strftime("%F %T"), *a, flush=True)
def numero(f, d):
    try: return int(open(f).read())
    except (OSError, ValueError): return d
def orden(*a):
    r = subprocess.run(a, capture_output=True, text=True, timeout=60); return r.stdout if r.returncode == 0 else None
def llena(p):
    try: return os.path.getsize(p) > 0
    except OSError: return False


def terminada(t):
    """¿Dejó todos sus resultados?"""
    f = ["best_genome.txt", "generalization.txt"] + ["generalization_post.txt"] * ("--adopt" in t) + ["generalization_reeval.txt"] * ("--reeval-top" in t)
    return "--out " in t and all(llena(f"{salida(t)}/{x}") for x in f)


def pruebas(cumplidas):
    """[(archivo, ¿puede partir?, {número: orden})]"""
    r = []
    for f in sorted(glob.glob(f"{DIR}/*.txt")):
        try: L = open(f).read().splitlines()
        except OSError: continue
        b = os.path.basename(f); w = [m for m in (re.match(r"# espera: (\S+) (\d+)", l) for l in L) if m]
        if b not in cumplidas and all(sum(map(llena, glob.glob(m[1]))) >= int(m[2]) for m in w): cumplidas.add(b)
        r.append((b, b in cumplidas, {i: l for i, l in enumerate(L) if l.strip() and not l.startswith("#")}))
    return r


def activos():
    """{trabajo_índice: (estado, hebras)} de todo lo nuestro en la partición; None si SLURM no contesta. Lo que espera a otro trabajo o al tope de su propio arreglo no ocupa lugar: «QUIETO»."""
    s = orden("squeue", "-h", "-r", "-u", os.environ["USER"], "-p", PART, "-o", "%i|%T|%C|%r")
    return None if s is None else {a: ("QUIETO" if b == "PENDING" and r in ("Dependency", "DependencyNeverSatisfied", "JobArrayTaskLimit", "BeginTime", "JobHeldUser", "JobHeldAdmin") else b, int(c)) for a, b, c, r in (l.split("|", 3) for l in s.splitlines())}


def historia():
    viva, ok, mal = {}, set(), collections.Counter()                                      # viva: {(archivo, línea): trabajo_índice}
    for l in open(ENV).read().splitlines() if os.path.exists(ENV) else []: _, f, i, j = l.split(","); viva[f, int(i)] = j
    for l in open(HECHO).read().splitlines() if os.path.exists(HECHO) else []:
        _, f, i, j, rc = l.split(","); k = (f, int(i))
        if rc == "0": ok.add(k)
        else: mal[k] += 1
        if viva.get(k) == j: del viva[k]
    return viva, ok, mal


def ver():
    viva, ok, mal = historia(); act = activos() or {}; e = collections.Counter(s for s, _ in act.values()); h = collections.Counter()
    for s, c in act.values(): h[s] += c
    print(f"{time.strftime('%d %b %H:%M')}  xi, partición {PART}: nuestras {h['RUNNING']} hebras corriendo y {h['PENDING']} en espera ({e['RUNNING']} y {e['PENDING']} corridas); núcleos libres {libres()}")
    for f, lista, L in pruebas(set()):
        k = [(f, i) for i in L]; est = [act.get(viva.get(x, ""), ("", 0))[0] for x in k]; n = sum(x in ok for x in k)
        if n < len(k) or "--todo" in sys.argv:
            print(f"  {f:40s} {len(L):4d} corridas: {n:4d} listas, {est.count('RUNNING'):3d} corriendo, {est.count('PENDING'):3d} en SLURM, {sum(mal[x] >= INTENTOS and x not in ok for x in k):2d} fallidas" + ("" if lista else "   (en espera de sus poblaciones)"))


def libres():
    s = orden("sinfo", "-h", "-p", PART, "-o", "%C"); return int(s.split("/")[1]) if s else 0


def anota(archivo, *c):
    with open(archivo, "a") as g: g.write(",".join([time.strftime("%F %T"), *map(str, c)]) + "\n")


def manda(f, L, h):
    """Un arreglo de SLURM con esas líneas del archivo, todas con h hebras."""
    os.makedirs(f"{DIR}/log", exist_ok=True); n = re.sub(r"^[^_]*_", "", f[:-4])
    s = orden("sbatch", "--parsable", f"--job-name=c_{n}"[:60], "--array=" + ",".join(map(str, L)), f"--cpus-per-task={h}", "--mem-per-cpu=1G", "--time=96:00:00", f"--partition={PART}", "--nice=100", "--open-mode=append",
              f"--output={DIR}/log/{f[:-4]}_%a.out", f"--export=ALL,TASKS={DIR}/{f},ROOT={os.getcwd()},HEBRAS={h}", "scripts_slurm_job.sh")
    return s.strip().split(";")[0] if s else None


def main():
    os.makedirs(DIR, exist_ok=True); viva, ok, mal = historia(); cumplidas, sin = set(), {}; dice("cola de xi abierta")
    while True:
        act, P = activos(), pruebas(cumplidas); O = {(f, i): t for f, _, L in P for i, t in L.items()}
        if act is None: dice("SLURM no contesta"); time.sleep(120); continue
        for k, j in list(viva.items()):                                                     # salieron de SLURM: ¿terminaron?
            if j in act: sin.pop(k, None); continue
            t = O.get(k); bien = t is not None and terminada(t); sin.setdefault(k, time.time())
            if bien or time.time() - sin[k] > GRACIA:
                anota(HECHO, *k, j, 0 if bien else 1); del viva[k], sin[k]
                if bien: ok.add(k)
                else: mal[k] += 1; dice("sin terminar", *k, f"(intento {mal[k]})")
        nues = sum(c for _, c in act.values()); cupo = min(libres() + COLCHON - sum(c for s, c in act.values() if s == "PENDING"), numero("logs/tope_hebras", 10 ** 6) - nues); hm = numero(f"{DIR}/hebras_max", 999)
        lote = collections.OrderedDict()
        for f, lista, L in P:
            if not lista or cupo <= 0: continue
            for i, t in sorted(L.items(), key=lambda x: (mal[f, x[0]] > 0, x[0])):          # lo que falló una vez, al final de su prueba
                k = (f, i)
                if k in ok or k in viva or mal[k] >= INTENTOS: continue
                if terminada(t): ok.add(k); anota(HECHO, *k, 0, 0); continue                 # ya venía hecha (de otra máquina o de antes)
                h = min(hebras(t), hm)
                if cupo <= 0: break
                lote.setdefault((f, h), []).append(i); cupo -= h
        for (f, h), L in lote.items():
            j = manda(f, L, h)
            if j is None: dice("sbatch falló", f, L[:3]); break
            for i in L: viva[f, i] = f"{j}_{i}"; anota(ENV, f, i, f"{j}_{i}")
            dice(f"enviadas {len(L)} de {f} con {h} hebras, trabajo {j}")
        time.sleep(60)


if __name__ == "__main__": ver() if "--ver" in sys.argv else main()
