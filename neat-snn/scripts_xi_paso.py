#!/usr/bin/env python3
"""Da paso en xi a lo que más apura. La cola (scripts_xi_cola.py) sólo reparte núcleos libres: si una prueba urgente llega cuando los tienen corridas largas nuestras, espera horas.
Este programa mira cada dos minutos y, si lo urgente no cabe, pone en pausa las corridas menos avanzadas de otras pruebas nuestras, sólo las que hacen falta. Las pausadas siguen solas desde
su punto de control en cuanto hay lugar (se pierden a lo más las generaciones desde el último, 375) y quedan en el mismo lugar de la cola. Nunca toca corridas de otras personas.

  python3 scripts_xi_paso.py <prefijo urgente> <pruebas que ceden, en orden, con comas> <prueba final> [--mira]        --mira: dice qué haría, una vez, y sale
  tmux new-session -d -s PASO "python3 scripts_xi_paso.py 14y7w0aa1 SANAA_walker,P10ref_walker,SANAA_idp P10rlqn_walker >> logs/cola/paso.out 2>&1"
Termina solo cuando la prueba final está completa."""
import os, re, string, subprocess, sys, time
import scripts_xi_cola as C                                  # se para solo en la carpeta del repositorio

prueba = lambda f: re.sub(r"^[^_]*_", "", f[:-4])            # noqa: E731


def generacion(d):
    """Última generación escrita por la corrida."""
    try:
        with open(f"{d}/gen.csv", "rb") as g: g.seek(0, 2); g.seek(max(0, g.tell() - 4000)); return int(g.read().decode(errors="ignore").strip().split("\n")[-1].split(",")[0])
    except (OSError, ValueError, IndexError): return 0


def mira(pref, cede, final):
    """(hebras que hay que soltar para que parta todo lo urgente, [(generación, hebras, archivo, orden)] de lo que puede ceder, ¿terminó la prueba final?)"""
    viva, ok, _ = C.historia(); act = C.activos(); hm = C.numero(f"{C.DIR}/hebras_max", 999); hebras = lambda t: min(C.hebras(t), hm)     # noqa: E731
    if act is None: return 0, [], False
    est = lambda f, i: act.get(viva.get((f, i), ""), ("", 0))[0]                             # noqa: E731
    P = C.pruebas(set()); falta, pueden, fin = 0, [], []; antes = sum(c for s, c in act.values() if s == "PENDING")     # lo que ya espera en SLURM parte primero: también hay que hacerle lugar
    for f, _, L in P:
        for i, t in L.items():
            if prueba(f) == final: fin.append((f, i) in ok or C.terminada(t))
            if f.startswith(pref) and (f, i) not in ok and est(f, i) != "RUNNING" and not C.terminada(t): falta += hebras(t); antes -= hebras(t) * (est(f, i) == "PENDING")
            if prueba(f) in cede and not f.startswith(pref) and est(f, i) == "RUNNING": pueden.append((cede.index(prueba(f)), generacion(C.salida(t)), hebras(t), f, t))
    return falta + max(antes, 0) * (falta > 0), [x[1:] for x in sorted(pueden)], bool(fin) and all(fin)


def nueva(f):
    """La misma prioridad con una letra más: queda justo detrás del archivo viejo y delante de lo que sigue."""
    p = re.match(r"[^_]*", f)[0]
    for a in string.ascii_lowercase[1:]:
        if not os.path.exists(f"{C.DIR}/{p}{a}_{prueba(f)}.txt"): return p + a


def main():
    pref, cede, final = sys.argv[1:4]; cede = cede.split(","); solo_mira = "--mira" in sys.argv; veces = 0; C.dice(f"doy paso a {pref}*; ceden {', '.join(cede)}")
    while True:
        falta, pueden, listo = mira(pref, cede, final)
        if listo: C.dice(f"{final} completa: termino"); return
        libres = C.libres(); veces = veces + 1 if falta > libres else 0
        if veces >= 2 or (solo_mira and falta > libres):                                     # dos miradas seguidas: la cola ya tuvo su oportunidad
            suma, pausa = 0, []
            for g, h, f, t in pueden:
                if suma >= falta - libres: break
                pausa.append((g, h, f, t)); suma += h
            C.dice(f"lo urgente necesita {falta} hebras y hay {libres} libres: pausa de {len(pausa)} corridas ({suma} hebras; van en las generaciones {[g for g, *_ in pausa]}), siguen {len(pueden) - len(pausa)}")
            if not solo_mira:
                for f in sorted({f for _, _, f, _ in pausa}):
                    r = subprocess.run([sys.executable, "scripts_xi_prioridad.py", f, nueva(f), "--para", "--solo", "(" + "|".join(re.escape(C.salida(t)) for _, _, x, t in pausa if x == f) + ")$"], capture_output=True, text=True)
                    C.dice((r.stdout + r.stderr).strip())
                veces = 0; time.sleep(600)
        elif solo_mira: C.dice(f"lo urgente necesita {falta} hebras y hay {libres} libres: nada que hacer")
        if solo_mira: return
        time.sleep(120)


if __name__ == "__main__": main()
