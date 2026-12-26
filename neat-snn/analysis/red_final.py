"""Las 10 peores mezclas (corridas enteras) y las líneas de referencia: ¿con qué red termina cada corrida? Tres datos de la población final: qué parte de los sensores sin reemplazo llega a un motor, cuántos sensores no llegan a ninguno y cuántas neuronas ocultas hay (metodología, 60.7).  Dentro de neat-snn, con las carpetas que se nombren:  python3 analysis/red_final.py AR_P10rlqn_hopper_hopper"""
import csv, glob, os, re, sys
sys.path.insert(0, "analysis"); import rescate_sensores as Z, lee_rescate as L
from concurrent.futures import ProcessPoolExecutor
def uno(d):
    m = re.match(r"runs_cluster/AR_(P10\w*)_(hopper|walker|idp)/[^/]+/([^/]+)/s(\d+)$", d)
    if not m or not os.path.exists(d + "/generalization.txt") or not os.path.exists(d + "/checkpoint.txt"): return None
    p, r, b, s = m.groups(); P = Z.poblacion(d + "/checkpoint.txt", r); x = float(re.search(r"test_mean=(\S+)", open(d + "/generalization.txt").read())[1]) / L.ESC[r]
    return [r, p, b, s, round(Z.med(P, 0), 2), round(Z.med(P, 1), 2), round(Z.med(P, 2), 1), round(x, 2)]
if __name__ == "__main__":
    w = csv.writer(sys.stdout); w.writerow("robot prueba brazo semilla tienen sueltos ocultas examen".split())
    with ProcessPoolExecutor(6) as E: w.writerows(x for x in E.map(uno, sorted(g for q in sys.argv[1:] for g in glob.glob(f"runs_cluster/{q}/*/*/s*")), chunksize=10) if x)
