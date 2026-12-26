#!/usr/bin/env python3
"""Cambia la prioridad de lo que todavía no parte de un archivo de la cola de xi (scripts_xi_cola.py), sin tocar lo que ya corre ni lo terminado.

  python3 scripts_xi_prioridad.py <archivo de logs/cola> <prioridad nueva> [--para] [--solo <patrón>]

Las órdenes que faltan pasan a logs/cola/<prioridad nueva>_<prueba>.txt. El archivo viejo queda en su lugar, con esas líneas en blanco: conserva los números de línea de lo que
corre y el nombre que buscan los entrenadores para saber que su tanda ya se mandó. Con --para, además cancela lo que está corriendo de ese archivo y lo pasa también (sigue desde su
punto de control). Con --solo pasan sólo las órdenes cuya carpeta de salida calza con el patrón (por ejemplo __qsana/ para un solo brazo). Cierra la cola mientras cambia los archivos y la vuelve a abrir."""
import os, re, subprocess, sys, time
import scripts_xi_cola as C                                  # se para solo en la carpeta del repositorio


def sh(*a): return subprocess.run(a, capture_output=True, text=True)


def main():
    viejo, pr = sys.argv[1], sys.argv[2]; para = "--para" in sys.argv; solo = re.compile(sys.argv[sys.argv.index("--solo") + 1] if "--solo" in sys.argv else ""); n = re.sub(r"^[^_]*_", "", viejo); nuevo = f"{pr}_{n}"; D = C.DIR
    assert os.path.exists(f"{D}/{viejo}"), viejo; assert not os.path.exists(f"{D}/{nuevo}"), f"ya existe {nuevo}"; assert re.fullmatch(r"[0-9a-z]+", pr), pr
    sh("tmux", "kill-session", "-t", "COLA"); time.sleep(2)
    try:
        viva, ok, mal = C.historia(); T = open(f"{D}/{viejo}").read().split("\n"); mios = {i: j for (f, i), j in viva.items() if f == viejo and solo.search(C.salida(T[i]))}; act = C.activos(); assert act is not None, "SLURM no contesta"
        if para and any(j in act for j in mios.values()):
            sh("scancel", *[j for j in mios.values() if j in act])
            for _ in range(40):
                time.sleep(3); act = C.activos()
                if act is not None and not any(j in act for j in mios.values()): break
            else: sys.exit("no terminan de salir de SLURM: no se cambió nada")
        L = T; cab = [l for l in L if l.startswith("#")]; pasa = []
        for i, l in enumerate(L):
            if l.strip() and not l.startswith("#") and not (viva.get((viejo, i)) in act) and not C.terminada(l) and solo.search(C.salida(l)): pasa.append(l); L[i] = ""
        if not pasa: print("no queda nada por mandar"); return
        open(f"{D}/{viejo}.nuevo", "w").write("\n".join(L)); os.replace(f"{D}/{viejo}.nuevo", f"{D}/{viejo}")
        open(f"{D}/{nuevo}.nuevo", "w").write("\n".join(cab + pasa) + "\n"); os.replace(f"{D}/{nuevo}.nuevo", f"{D}/{nuevo}")
        print(f"{len(pasa)} órdenes pasan de {viejo} a {nuevo}")
    finally: sh("tmux", "new-session", "-d", "-s", "COLA", "python3 scripts_xi_cola.py >> logs/cola/cola.out 2>&1")


main()
