#!/usr/bin/env python3
"""Pasa la cola de mullo a la primera versión del AOS con estado simple (`aprende`), si el piloto la deja adoptada (docs/metodologia-aos.md, secciones 36 y 53). Casi toda la cola está escrita con la segunda (`mantiene`).

  python3 scripts_version_cola.py          en seco: cuenta qué cambiaría en cada archivo y muestra una línea de ejemplo
  python3 scripts_version_cola.py --ya     lo cambia; antes copia los archivos que toca a logs/cola/antes_de_aprende/

Cambia sólo las corridas que no han partido (sin carpeta de salida) y las deja en su misma línea, porque la cola recuerda lo hecho por archivo y número de línea. Lo que ya partió sigue como estaba.
No toca lo que lleva las dos versiones o necesita la segunda: pilotos, 10 peores, sección 39, H6 y la sección 49, que compara `mano` contra `mantiene`. Los nombres nuevos son los que esperan los programas de lectura.
"""
import collections, glob, os, re, shutil, sys
os.chdir(os.path.dirname(os.path.abspath(__file__))); DIR = os.environ.get("COLA_DIR", "logs/cola"); YA = "--ya" in sys.argv; MODO = " --forma-modo mantiene"
TAM = {l.split(" | ")[0]: re.sub(r"^\[[^\]]*\] ", "", l.split(" | ", 1)[1].strip()) for l in open("data/ciclo/TAMANOa.txt") if " | " in l and l[0] != "#"}


def nueva(l):
    """La misma corrida con la primera versión, o None si a esa prueba no se le cambia nada."""
    m = re.search(r"--out (runs_cluster/AR_(\w+?)_(?:idp|hopper|walker|ant|ip|swimmer|cheetah|reacher|pusher)/[^/]+/([^/]+)/s\d+)", l)
    if MODO not in l or not m: return None
    s, p, b = m[1], m[2], m[3]; q = l.replace(MODO, "")
    if p == "CIEN_mantiene": t = s.replace("/AR_CIEN_mantiene_", "/AR_CIEN_simple_")
    elif p.startswith(("USUAL", "PAREJO", "ANTes", "CONFROB", "MALOTROS", "SUITE")) and b.endswith("mantiene"): t = s.replace(f"/{b}/", f"/{b[:-8]}aprende/")
    elif p.startswith("RESCATE") and b.endswith("estado"): t = s.replace(f"/{b}/", f"/{b[:-6]}aprende/")
    elif p == "TAMANO" and b in TAM:
        pr = re.search(r"--probs (\S+)", l)[1]; q, n = re.subn(r"--selector forma .*?--tie-rule chica", lambda _: TAM[b].replace("@uniforme", pr), q); t = s.replace("/AR_TAMANO_", "/AR_TAMANOa_")
        if n != 1: return None
    else: return None
    return q.replace(s, t)


L = {f: open(f).read().split("\n") for f in sorted(glob.glob(f"{DIR}/*.txt"))}; sal = lambda l: m[1] if (m := re.search(r"--out (\S+)", l)) else ""  # noqa: E731
hay = collections.Counter(sal(l) for x in L.values() for l in x if sal(l)); C = {}; total = 0
for f, x in L.items():
    cam, par, dup, ej, y = 0, 0, 0, "", list(x)
    for i, l in enumerate(x):
        n = nueva(l) if l and l[0] != "#" else None
        if n is None: continue
        if os.path.exists(sal(l)): par += 1
        elif hay[sal(n)] or os.path.exists(sal(n)): dup += 1          # la misma corrida ya está en la cola con la primera versión
        else: y[i] = n; cam += 1; ej = ej or n
    if cam: C[f] = y
    total += cam
    if cam + par + dup: print(f"{os.path.basename(f):34s} cambian {cam:4d}; ya partieron {par:3d}; estaban en la cola con la primera versión {dup:3d}"); ej and print("    " + ej[ej.index("--selector"):][:260])
print(f"\n{total} corridas en {len(C)} archivos")
B = [f for f in L if "_BUENA" in f and not any(os.path.exists(sal(l)) for l in L[f] if sal(l))]; print("se retiran (sección 36.2, sólo vale para `mantiene`):", ", ".join(map(os.path.basename, B)) or "ninguno")
if YA:
    os.makedirs(f"{DIR}/antes_de_aprende", exist_ok=True); os.makedirs(f"{DIR}/retiradas", exist_ok=True)
    for f, y in C.items(): shutil.copy2(f, f"{DIR}/antes_de_aprende/"); open(f + ".nuevo", "w").write("\n".join(y)); os.replace(f + ".nuevo", f)
    for f in B: os.replace(f, f"{DIR}/retiradas/{os.path.basename(f)}")
    print("hecho")
print("""
Después, a mano:
  mullo   RUN=cola PRIO=14y7wva bash scripts_ciclo.sh data/ciclo/aprende/RIVAL_idp.txt        (sección 49: se agrega, no reemplaza)
  xi      cancelar los trabajos de ANTes que no hayan partido y lanzar data/ciclo/aprende/ANTes.txt con S0=701 S1=705
  Lo que no está en la cola (secciones 48 y 50): data/ciclo/aprende/{TABLAes_lim,TABLAes_amp,SUITE,SUITEant}.txt en vez de los de siempre""")
