#!/usr/bin/env python3
"""Segundo entrenamiento del AOS con estado que rescata (Q-learning tabular; metodología, sección 59, «Segundo entrenamiento, declarado ahora»). En mullo, con ~/neat-venv/bin/python, dentro de neat-snn:

  python analysis/rl_rescate_vez2.py entrena idp      entrena solo, de cero: otra tanda al azar y cuatro tandas aprendidas (260 medias corridas)
  python analysis/rl_rescate_vez2.py prueba idp       con la política ya anotada y la segunda vuelta de la primera tabla ya escrita, encola la suya en esas mismas 60 poblaciones
  python analysis/rl_rescate_vez2.py comprueba        semillas y nombres, sin lanzar nada

Es el mismo programa (rl_rescate.py) con otras semillas (5101 a 5860), otros sorteos y otras carpetas: aquí sólo se cambia eso. No mira nada del primer entrenamiento ni de la prueba."""
import os, re, sys
import numpy as np
import rl_rescate as R
R.SEM0 = 5100; R.POL = "data/politica/rescate2"                                 # semillas: 5101 a 5200 la tanda al azar; 5301 en adelante las aprendidas
R.prueba_de = lambda algo, t, robot: f"RS0b_{robot}" if t == 0 else f"RS{algo[1:]}{t}b_{robot}"
R.azar = lambda algo, robot, t: np.random.default_rng([5902, R.NUM[algo] if t else 0, R.ROB.index(robot), t])
R.prio = lambda algo, robot: os.environ.get("PRIO2", "14y7w1zzk")
def prueba(algo, robot):
    """Sólo la segunda vuelta (60 poblaciones nuevas), al lado de la primera tabla: el mismo archivo, con la política cambiada y sin su gemelo."""
    base = f"data/ciclo/RESCATE59bv1_{robot}.txt"; p = f"RESCATE59t2bv1_{robot}"; f = f"data/ciclo/{p}.txt"; suya, mia = f"data/politica/rescate/rq_{robot}.txt", f"{R.POL}/rq_{robot}.txt"
    if not os.path.exists(base): print(f"  la segunda vuelta de la primera tabla todavía no está escrita ({base}): encolar después con «prueba {robot}»"); return
    assert os.path.exists(mia), f"falta {mia}"
    if not os.path.exists(f):
        L = open(base).read().split("\n"); q = [l for l in L if "__q |" in l]; assert len(q) == 60 and all(l.count(suya) == 1 for l in q), (len(q), base)
        with open(f + ".tmp", "w") as g: g.write("# Segundo entrenamiento del Q-learning en las 60 poblaciones de la segunda vuelta (metodología, sección 59). Escrito por rl_rescate_vez2.py\n" + "\n".join([l for l in L if re.match(r"# [a-z]+:", l)] + [l.replace(suya, mia) for l in q]) + "\n")
        os.replace(f + ".tmp", f)
    import glob
    if not glob.glob(f"logs/cola/*_{p}.txt"): R.manda(p, R.prio("prueba", robot))
    # el gemelo de este entrenamiento, en las mismas 60 (agregado el 24 dic 2026, 18:40, después de leer la primera vuelta y antes de que este entrenamiento parta; metodología, 59.1)
    pg, gs, gm = f"RESCATE59t2gv1_{robot}", f"data/politica/rescate/rg_{robot}.txt", f"{R.POL}/rg_{robot}.txt"; h = f"data/ciclo/{pg}.txt"; L = open(base).read().split("\n"); q = [l for l in L if "__gemelo |" in l]
    if len(q) != 60 or not os.path.exists(gm): print(f"  sin gemelo que correr ({len(q)} líneas en la segunda vuelta)"); return
    assert all(l.count(gs) == 1 for l in q)
    if not os.path.exists(h):
        with open(h + ".tmp", "w") as g: g.write("# Gemelo del segundo entrenamiento del Q-learning en las 60 poblaciones de la segunda vuelta (metodología, 59.1). Escrito por rl_rescate_vez2.py\n" + "\n".join([l for l in L if re.match(r"# [a-z]+:", l)] + [l.replace(gs, gm) for l in q]) + "\n")
        os.replace(h + ".tmp", h)
    if not glob.glob(f"logs/cola/*_{pg}.txt"): R.manda(pg, R.prio("prueba", robot))
R.prueba = prueba
if __name__ == "__main__":
    os.chdir(R.AQUI); os.makedirs("logs/rl", exist_ok=True)
    if sys.argv[1] == "entrena": R.entrena("rq", sys.argv[2])
    elif sys.argv[1] == "prueba": prueba("rq", sys.argv[2])
    else:
        import rl_receta as Z
        for r in R.ROB:
            S = [R.semilla("azar", 0, i) for i in range(Z.TANDAS[0])] + [R.semilla("rq", t, i) for t in range(1, len(Z.TANDAS)) for i in range(Z.TANDAS[t])]; assert len(set(S)) == len(S) and 5101 <= min(S) and max(S) <= 5860
            A = Z.al_azar(Z.TANDAS[0], R.azar("azar", r, 0)); A0 = Z.al_azar(Z.TANDAS[0], np.random.default_rng([590, 0, R.ROB.index(r), 0])); print(f"{r}: semillas {min(S)} a {max(S)}; carpeta {R.carpeta('rq', 1, r, 0)}; política {R.politica('rq', 1, r, 0)}; operadores por zona en la tanda al azar {[np.bincount(A[:, u], minlength=11).tolist() for u in Z.UNA]}; tablas iguales a las del primer entrenamiento: {int((A == A0).all(1).sum())} de {len(A)}")
