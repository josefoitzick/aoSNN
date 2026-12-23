#!/usr/bin/env python3
"""Reparte mullo con los demás usuarios (el autor, 22 dic 2026: «si ves vacío el cluster manda nomás cosas»; antes había un tope fijo de 250
hebras porque un colega necesita 300 de las 576).

Cada 30 s mide cuántas hebras usan los demás y fija nuestro tope en logs/tope_hebras, que también lee scripts_mullo_cola.py:
  tope = 560 menos 1.25 veces el máximo que usaron los demás en la última media hora; nunca menos de 250 (lo acordado) ni más de 560.
Si lo nuestro no cabe, pone en pausa (SIGSTOP) las corridas de menor prioridad y las sigue (SIGCONT) cuando hay lugar. No mata nada ni cambia
resultados: una corrida en pausa queda en memoria y continúa donde iba (sólo la columna elapsed_s de gen.csv incluye la espera).
Prioridad: 1) Ant (Optuna, mezcla de Optuna, camino 2 por semilla); 2) la cola, en el orden de logs/cola/*.txt; 3) lo demás nuestro.
Además deja lo nuestro con la prioridad más baja del sistema (nice 19): si otro usuario lanza algo, toma la CPU en el acto.
Sólo toca procesos propios cuyo programa empieza por neat_snn (y la cola, para que lo que lance nazca con esa prioridad).

  python3 scripts_mullo_tope.py --ver       mide 10 s y muestra qué haría, sin tocar nada
  tmux new-session -d -s TOPE "python3 scripts_mullo_tope.py >> logs/tope.out 2>&1"
  python3 scripts_mullo_tope.py --soltar    sigue todas las que estén en pausa y termina (cerrar antes la sesión TOPE)
  echo 300 > logs/tope_manual               fija el tope a mano; borrar el archivo para volver al automático
"""
import collections, glob, os, re, signal, sys, time

os.chdir(os.path.dirname(os.path.abspath(__file__)))
TOPE, MANUAL, MAXIMO, MINIMO, CADA, MEMORIA = "logs/tope_hebras", "logs/tope_manual", 560, 250, 30, 1800
ANT = re.compile(r"runs_cluster/(F0_optuna20_ant|F1N_ant|C3P20_ant)/"); HZ = os.sysconf("SC_CLK_TCK"); YO = os.getuid()


def ticks_ajenos():
    """{pid: (CPU usada, hora de inicio)} de los procesos de los demás usuarios."""
    d = {}
    for p in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{p}").st_uid != YO:
                s = open(f"/proc/{p}/stat").read().rsplit(")", 1)[1].split(); d[p] = (int(s[11]) + int(s[12]), int(s[19]))
        except (OSError, IndexError):
            continue
    return d


def uso(a, b, dt):
    """Hebras que usaron los demás entre las dos fotos. Un proceso nuevo cuenta sólo si nació en el intervalo."""
    ahora = float(open("/proc/uptime").read().split()[0]); r = 0
    for p, (t, ini) in b.items():
        if p in a and a[p][1] == ini: r += t - a[p][0]
        elif ahora - ini / HZ < dt + 5: r += t
    return r / HZ / dt


def corridas():
    """[(orden, pid, hebras, en pausa, carpeta)] de los programas neat_snn propios, de mayor a menor prioridad."""
    lugar = {m[1]: (i, j) for i, f in enumerate(sorted(glob.glob("logs/cola/*.txt"))) for j, l in enumerate(open(f)) if (m := re.search(r"--out (\S+)", l))}
    r = []
    for p in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{p}").st_uid != YO: continue
            a = open(f"/proc/{p}/cmdline", "rb").read().decode(errors="replace").split("\0")
            if not os.path.basename(a[0]).startswith("neat_snn") or "--threads" not in a or "--out" not in a: continue
            estado = open(f"/proc/{p}/stat").read().rsplit(")", 1)[1].split()[0]
        except (OSError, IndexError):
            continue                                                                       # terminó mientras se leía
        h, out = int(a[a.index("--threads") + 1]), a[a.index("--out") + 1]; s = int(m[1]) if (m := re.search(r"/s(\d+)$", out)) else 0
        if ANT.search(out): orden = (0, 0 if "F0_optuna20_ant" in out else 1 if "/opt__" in out else 2, s, -h, out)
        elif out in lugar: orden = (1, *lugar[out], 0, out)
        else: orden = (2, 0, 0, 0, out)
        r.append((orden, int(p), h, estado in "Tt", out))
    return sorted(r)


def baja_prioridad(pid):
    for t in os.listdir(f"/proc/{pid}/task"):                                              # en Linux la prioridad es de cada hebra
        if os.getpriority(os.PRIO_PROCESS, int(t)) < 19: os.setpriority(os.PRIO_PROCESS, int(t), 19)
    try:
        if " nice 19" not in open(f"/proc/{pid}/autogroup").read(): open(f"/proc/{pid}/autogroup", "w").write("19")
    except OSError:
        pass                                                                               # sin grupos automáticos no hace falta


def pasada(tope, ver=False):
    C = corridas(); usa = activas = pausa = 0
    for _, pid, h, parada, out in C:
        sigue = usa + h <= tope; usa += h * sigue; activas += sigue; pausa += not sigue
        if ver:
            if not sigue or parada: print("sigue " if sigue else "PAUSA ", f"{h:3d} hebras ", out)
            continue
        try:
            if sigue == parada: os.kill(pid, signal.SIGCONT if sigue else signal.SIGSTOP)
            baja_prioridad(pid)
        except (ProcessLookupError, FileNotFoundError, PermissionError):
            pass
    return activas, pausa, usa


def elegir(memoria):
    try: return int(open(MANUAL).read()), "a mano"
    except (OSError, ValueError): pass
    m = max(memoria); return (MAXIMO if m < 4 else min(MAXIMO, max(MINIMO, int((MAXIMO - 1.25 * m) // 10 * 10)))), f"los demás {m:.0f} hebras a lo más en la última media hora"


def main():
    if "--soltar" in sys.argv:
        for _, pid, _, parada, _ in corridas():
            if parada: os.kill(pid, signal.SIGCONT)
        print("todas siguen"); return
    ver = "--ver" in sys.argv; memoria = collections.deque(maxlen=MEMORIA // CADA); a, t = ticks_ajenos(), time.time(); antes = None
    while True:
        time.sleep(10 if ver or not memoria else CADA); b, u = ticks_ajenos(), time.time(); memoria.append(uso(a, b, u - t)); a, t = b, u
        tope, motivo = elegir(memoria)
        if ver:
            n = pasada(tope, True); print(f"tope {tope} ({motivo}): {n[0]} corridas seguirían, {n[1]} en pausa, {n[2]} hebras"); return
        with open(TOPE + ".tmp", "w") as f: f.write(f"{tope}\n")
        os.replace(TOPE + ".tmp", TOPE); n = pasada(tope)
        for p in filter(str.isdigit, os.listdir("/proc")):                                 # lo que lance la cola nace con la prioridad baja
            try:
                if os.stat(f"/proc/{p}").st_uid == YO and b"scripts_mullo_cola.py" in open(f"/proc/{p}/cmdline", "rb").read() and os.path.basename(os.readlink(f"/proc/{p}/exe")).startswith("python"): baja_prioridad(p)
            except OSError:
                continue
        if (tope, n[1]) != antes: print(time.strftime("%d %b %H:%M"), f"tope {tope} ({motivo}): {n[0]} corridas siguen, {n[1]} en pausa, {n[2]} hebras", flush=True); antes = (tope, n[1])


main()
