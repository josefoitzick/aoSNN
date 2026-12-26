#!/usr/bin/env python3
"""La tabla que se entrenó para rescatar, puesta desde el inicio en las 10 peores mezclas (metodología, sección 59, «La misma tabla desde el inicio»). Corridas enteras, semillas 1 a 5 de cada mezcla, las mismas de la sección 35. En mullo, dentro de neat-snn:

  python3 analysis/rl_rescate_inicio.py espera rq:idp rq:hopper rq:walker rs:idp rp:idp     duerme hasta que cada política esté anotada (data/politica/rescate/<algo>_<robot>.txt) y ahí encola lo suyo
  python3 analysis/rl_rescate_inicio.py escribe rq idp                                      sólo escribe data/ciclo/P10rl<algo>_<robot>.txt, sin encolar

No mira ningún resultado: la política ya quedó anotada con su md5 antes de la prueba del rescate."""
import glob, os, subprocess, sys, time
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "analysis")
import genera_prueba as G
PRIO = {("rq", "idp"): "14y7w0af0", ("rq", "hopper"): "14y7w0af3", ("rq", "walker"): "14y7w0af4"}          # detrás de la prueba del rescate de cada robot; SARSA y PPO, detrás de sus propias tandas
def escribe(algo, robot):
    f, p = f"data/politica/rescate/{algo}_{robot}.txt", f"data/ciclo/P10rl{algo}_{robot}.txt"; assert G.explora(f) == 0, f"{f} todavía decide al azar"
    L = [l.split("|") for l in open(f"data/ciclo/P10ap_{robot}.txt") if "__ap" in l and not l.startswith("#")]; assert [b.split("__")[0].strip() for b, _ in L] == G.peores(robot), "las 10 mezclas no son las mismas"
    if not os.path.exists(p):
        with open(p + ".tmp", "w") as g:
            g.write(f"# Las 10 peores mezclas con la tabla del rescate ({algo}) puesta desde el inicio, mismas semillas que los otros brazos (metodología, sección 59)\n# robots: {robot}\n# semillas: 1-5\n# gens: 7500\n# te: 75\n# reeval: 10\n# binario: build/neat_snn_{'R14' if G.pide(f) is None else 'R13'}\n")
            for b, o in L: m = b.split("__")[0].strip(); s = o.split()[0]; assert s.startswith("{s+"), o; g.write(f"{m}__rl{algo} | {s} {{h=4}} --selector static --probs @{m} --policy {f} --op-mask\n")
        os.replace(p + ".tmp", p)
    return p
if sys.argv[1] == "escribe": print(open(escribe(*sys.argv[2:4])).read())
elif sys.argv[1] == "espera":
    falta = [tuple(x.split(":")) for x in sys.argv[2:]]
    while falta:
        for a, r in list(falta):
            if os.path.exists(f"data/politica/rescate/{a}_{r}.txt"):
                p = escribe(a, r); n = os.path.basename(p)[:-4]
                if not glob.glob(f"logs/cola/*_{n}.txt"): subprocess.run(["bash", "scripts_ciclo.sh", p], env=dict(os.environ, RUN="cola", PRIO=PRIO.get((a, r), "14y7w1b2"), LC_ALL="C"), check=True)
                falta.remove((a, r)); print(time.strftime("%d %b %H:%M"), n, "en la cola", flush=True)
        time.sleep(60)
else: sys.exit(__doc__)
