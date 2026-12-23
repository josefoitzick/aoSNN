#!/usr/bin/env python3
"""Pasa las corridas de Ant de mullo (tmux ANT_c2, binario F1s) al binario R5, que da los mismos números en la mitad del tiempo (metodología, sección 41).
Cada corrida se corta cuando conviene (recién pasado un punto de control) y sigue desde ahí con el mismo comando y las mismas hebras. Antes de cortarla se guarda su curva;
cuando la nueva vuelve a pasar por esas generaciones se comparan una a una, y si algo difiere se avisa en el registro. Las que están por terminar no se tocan.
  tmux new-session -d -s ANT_R5 "python3 scripts_mullo_ant_r5.py >> logs/ANT_R5.log 2>&1"
"""
import os, re, signal, shutil, subprocess, sys, time

os.chdir(os.path.dirname(os.path.abspath(__file__))); VIEJO, NUEVO, FIN = "build/neat_snn_F1s", "build/neat_snn_R5", 350
ver = os.environ.get("VER") == "1"; G = "logs/r5_ant_traslape"; os.makedirs(G, exist_ok=True)
hora = lambda: time.strftime("%F %T")                                                     # noqa: E731


def vivas():
    r = {}
    for p in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{p}").st_uid != os.getuid(): continue
            a = open(f"/proc/{p}/cmdline", "rb").read().decode(errors="replace").split("\0")[:-1]
        except OSError: continue
        if a and a[0] == VIEJO and "--out" in a and re.search(r"runs_cluster/(F1N_ant|C3P20_ant)/", a[a.index("--out") + 1]): r[a[a.index("--out") + 1]] = (int(p), a)
    return r


def filas(f):
    L = open(f).read().split("\n")[1:-1]                                                   # sin cabecera y sin la última línea, que puede estar a medias
    return {int(x.split(",")[0]): x.rsplit(",", 1)[0] for x in L if x}                     # sin elapsed_s


hijos, comparar, quietas, avisadas = {}, {}, {}, set()
print(hora(), "parte", flush=True)
while True:
    V = vivas(); quedan = 0
    for d, (p, a) in sorted(V.items()):
        F = filas(d + "/gen.csv"); g = max(F); c = int(open(d + "/checkpoint.txt").read(200).split("\n")[1].split()[0]); s = g - c
        if g > 7500 - FIN:
            if d not in avisadas: avisadas.add(d); print(hora(), d, f"en g{g}: termina sola", flush=True)
            continue
        quedan += 1
        if s >= 187:
            if d not in avisadas: avisadas.add(d); print(hora(), d, f"en g{g}, punto de control g{c}: espera al siguiente", flush=True)
            continue
        k = d.replace("runs_cluster/", "").replace("/", "_"); print(hora(), d, f"en g{g}: sigue desde g{c} con R5", flush=True)
        if ver: continue
        os.kill(p, signal.SIGCONT); os.kill(p, signal.SIGTERM)
        for _ in range(50):
            if not os.path.exists(f"/proc/{p}"): break
            time.sleep(0.2)
        shutil.copy(d + "/gen.csv", f"{G}/{k}_F1s_gen.csv"); comparar[d] = (c, filas(f"{G}/{k}_F1s_gen.csv")); a[0] = NUEVO
        h = open(f"logs/ANT_R5_{k}.out", "a"); hijos[d] = subprocess.Popen(a, stdout=h, stderr=subprocess.STDOUT, start_new_session=True); quedan -= 1
    for d, (c, F) in list(comparar.items()):
        N = filas(d + "/gen.csv")
        if not N or max(N) < max(F): continue
        m = [g for g in F if N.get(g) != F[g]]; n = sum(g > c for g in F); del comparar[d]
        print(hora(), d, f"IDENTICA en las {n} generaciones repetidas (g{c + 1} a g{max(F)})" if not m else f"DISTINTA desde g{min(m)}", flush=True)
    for d, q in list(hijos.items()):
        if q.poll() is not None: del hijos[d]; print(hora(), d, f"terminó, rc {q.returncode}", flush=True)
    if ver or (not quedan and not hijos): break
    time.sleep(15)
print(hora(), "FIN", flush=True)
