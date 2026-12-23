#!/usr/bin/env python3
"""Deja en este computador TODAS las corridas terminadas de la tesis, en versión liviana, y las ordena. Con esto evoviz no necesita los clusters.

  python3 evoviz/tools/evoviz_datos.py              # trae lo que falte de xi y mullo (por ssh, sólo lectura), rehace el orden y los números de la app
  python3 evoviz/tools/evoviz_datos.py --sin-red    # sólo rehace el orden y los números con lo que ya está en el computador
  python3 evoviz/tools/evoviz_datos.py --solo F1P20 # trae sólo las carpetas cuyo nombre contiene ese texto
  neat-snn/build/evoviz/evoviz_tabla                # después: simula el episodio que muestra la app de cada corrida de la tabla (episodio.tray)

Destino: la carpeta datos_tesis, al lado del repositorio (o la que diga EVOVIZ_DATOS):
  corridas/<cluster>/<carpeta>/<entorno>/<brazo>/s<semilla>/   la misma ruta que en el cluster: así todo se puede rastrear hasta las notas
  tabla/<camino>/<fase>/<caso>/<robot>/                        accesos directos a esas corridas, ordenados como la tabla de la tesis
  indice.csv                                                   una fila por corrida: sección de la tesis, robot, brazo, semilla, examen, tamaño de la red
  LEEME.md                                                     qué es cada carpeta
Los números que dibuja la app van en el repositorio (evoviz/numeros): tabla.json, corridas.json y graficos.json (este último lo hace
evoviz_graficos.py, y las frases de resultado de cada campaña, evoviz_resultados.py).

De cada corrida se guarda: config.txt, best_genome.txt, generalization.txt (el examen) y test.csv enteros; gen.csv y ops.csv adelgazados a unas 50
generaciones (en ops.csv, los hijos creados y mejorados se suman por tramo); critico.csv e islas.csv si los hay; y campeon.txt, la red de best_genome.txt con
todos sus decimales, sacada del último punto de control (best_genome.txt redondea los pesos y así el examen no se repite igual). El linaje completo y los
puntos de control (decenas de GB) se quedan en los clusters. En los clusters no se escribe ni se borra nada."""
import argparse, collections, csv, io, os, re, shutil, subprocess, sys, tarfile, threading, time

AQUI = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(AQUI)); sys.path.insert(0, AQUI)
from evoviz_corridas import SECCIONES, campana, detalle, escribir as escribir_corridas, preparar, robot, rotulo, unidades  # noqa: E402
DATOS = os.path.abspath(os.path.expanduser(os.environ.get("EVOVIZ_DATOS") or os.path.join(REPO, "..", "datos_tesis")))
CORRIDAS = os.path.join(DATOS, "corridas"); NUMEROS = os.path.join(os.path.dirname(AQUI), "numeros")

ROBOTS = [("idp", "Doble péndulo", 187.0, "s"), ("hopper", "Hopper", 125.0, "m"), ("walker", "Walker2d", 125.0, "m"), ("ant", "Ant", 20.0, "m")]


# ---------------------------------------------------------------------------------------------- copia por ssh (corre en el cluster, sólo lee)

REMOTO = r'''
import gzip, io, os, re, sys, tarfile, time
os.nice(19); os.chdir(os.path.expanduser('~/aoSNN/neat-snn/runs_cluster'))
fin = time.time() + float(sys.argv[1]); gz = gzip.GzipFile(fileobj=sys.stdout.buffer, mode='wb', compresslevel=3); out = tarfile.open(fileobj=gz, mode='w|')
def poner(nombre, datos):
    t = tarfile.TarInfo(nombre); t.size = len(datos); out.addfile(t, io.BytesIO(datos))
def corto(v):
    try: return '%.5g' % float(v)
    except ValueError: return v
def leer(p):                                          # texto sin los bytes nulos que deja un corte del nodo a mitad de una escritura
    b = open(p, 'rb').read()
    if b'\0' in b: sys.stderr.write('bytes nulos: %s (%d)\n' % (p, b.count(b'\0'))); b = b.replace(b'\0', b'')
    return b.decode('utf-8', 'replace')
def tabla(p):                                         # encabezado y filas completas, en orden; si una generación se repite vale la última
    l = leer(p).split('\n'); n = l[0].count(','); return l[0], [x for x in l[1:] if x.count(',') == n and x.split(',', 1)[0].isdigit()]
def campeon(d):                                       # el campeón con 17 cifras: el genoma que sigue a «best_ever» en el último punto de control
    p = d + '/checkpoint.txt'
    if not (os.path.exists(p) and os.path.exists(d + '/generalization.txt')): return None
    n = os.path.getsize(p); f = open(p, 'rb'); i = -1
    for k in (1 << 18, 1 << 21, n):
        f.seek(max(0, n - k)); b = f.read(); i = b.rfind(b'\nbest_ever\n')
        if i >= 0 or k >= n: break
    if i < 0: return None
    l = b[i + 11:].decode().split('\n'); c = l[0].split()
    ex = dict(x.split('=', 1) for x in open(d + '/generalization.txt').read().split('\n') if '=' in x)
    if c[0] != 'genome' or 'train_fitness' not in ex or abs(float(c[2]) - float(ex['train_fitness'])) > 1e-4 * max(1.0, abs(float(c[2]))): return None      # el punto de control no es el del campeón examinado
    return ('\n'.join(l[:1 + int(c[-2]) + int(c[-1])]) + '\n').encode()
def una(d):
    if os.path.exists(d + '/gen.csv'):
        h, filas = tabla(d + '/gen.csv'); por = {int(x.split(',', 1)[0]): x for x in filas}
        if por:
            ultimo = max(por); paso = max(1, ultimo // 50); quedan = [g for g in sorted(por) if g % paso == 0 or g == ultimo]
            poner(d + '/gen.csv', ('\n'.join([h] + [por[g] for g in quedan]) + '\n').encode())
            if os.path.exists(d + '/ops.csv'):
                quedan = set(quedan); suma = {}; sal = {}
                for x in tabla(d + '/ops.csv')[1]:
                    c = x.split(',', 6); g = int(c[0]); k = c[1]; a = suma.get(k, (0, 0)); a = (a[0] + int(float(c[4])), a[1] + int(float(c[5])))
                    if g in quedan: sal[(g, int(k))] = '%s,%s,%s,%s,%d,%d' % (c[0], k, c[2], corto(c[3]), a[0], a[1]); a = (0, 0)
                    suma[k] = a
                poner(d + '/ops.csv', ('\n'.join(['gen,op_id,op_name,prob,applied,improved'] + [sal[k] for k in sorted(sal)]) + '\n').encode())
    for a in ('critico.csv', 'islas.csv'):
        if os.path.exists(d + '/' + a):
            h, filas = tabla(d + '/' + a); poner(d + '/' + a, ('\n'.join([h] + [','.join(corto(v) for v in x.split(',')) for x in filas]) + '\n').encode())
    for a in ('config.txt', 'best_genome.txt', 'test.csv', 'best_genome_reeval.txt', 'generalization_reeval.txt', 'best_genome_g300.txt', 'generalization_g300.txt', 'generalization.txt'):
        if os.path.exists(d + '/' + a): poner(d + '/' + a, leer(d + '/' + a).encode())
def lista(d):                                         # la red final se escribe antes que el examen: si la corrida pide examen y todavía no está, queda para otra vez
    if os.path.exists(d + '/generalization.txt') or not os.path.exists(d + '/config.txt'): return True
    m = re.search('^test_episodes=([0-9]+)', leer(d + '/config.txt'), re.M); return not m or int(m.group(1)) == 0
for linea in sys.stdin.read().split('\n'):
    if time.time() > fin: break                       # el resto queda para la próxima vuelta: ninguna conexión dura más de un minuto
    d = linea.strip()
    if not d or not os.path.exists(d + '/best_genome.txt') or not lista(d): continue
    try: una(d); c = campeon(d)
    except Exception as e: sys.stderr.write('%s: %r\n' % (d, e)); c = None
    poner(d + '/campeon.txt', c or b'no hay\n')        # va al final: si está, la corrida llegó entera
out.close(); gz.close()
'''
LISTAR = "cd ~/aoSNN/neat-snn/runs_cluster && nice -n 19 find . -name best_genome.txt -printf '%h\\n' | sed 's#^\\./##'"


def ssh(host, orden, entrada=b"", plazo=600):
    return subprocess.run(["ssh", "-o", "ConnectTimeout=20", host, orden], input=entrada, capture_output=True, timeout=plazo)


def entera(h, d):
    """La corrida ya está en este computador, con su examen si lo pide."""
    p = os.path.join(CORRIDAS, h, d)
    if not os.path.exists(os.path.join(p, "campeon.txt")):
        return False
    return os.path.exists(os.path.join(p, "generalization.txt")) or (ficha(os.path.join(p, "config.txt")).get("test_episodes") or "0") == "0"


def traer(h, host, corridas=None, solo="", segundos=40):
    """Copia lo que falte de un cluster. `corridas` = rutas relativas a runs_cluster (None: todas las terminadas). Devuelve las que siguen faltando."""
    if corridas is None:
        r = ssh(host, LISTAR)
        if r.returncode:
            print(f"{h}: sin conexión ({r.stderr.decode(errors='replace').strip()[-200:]})", flush=True); return None
        corridas = [d for d in r.stdout.decode().split("\n") if d and campana(d.split("/")[0])[0] and (not solo or solo in d.split("/")[0])]
        corridas.sort(key=lambda d: (campana(d.split("/")[0])[0], d))
    falta = [d for d in corridas if not entera(h, d)]
    print(f"{h}: {len(corridas)} corridas terminadas, faltan {len(falta)} aquí", flush=True)
    t00, total = time.time(), len(falta)
    while falta:
        t0 = time.time()
        r = ssh(host, "python3 -c \"$(cat <<'FINPY'\n" + REMOTO + f"\nFINPY\n)\" {segundos}", "\n".join(falta[:4000]).encode())
        aviso = r.stderr.decode(errors="replace").strip()
        if aviso:
            print("  " + h + ": " + aviso[-700:].replace("\n", "\n  "), flush=True)
        if r.returncode:
            break
        n, hechas = 0, set()
        with tarfile.open(fileobj=io.BytesIO(r.stdout), mode="r:gz") as t:
            for m in t:
                if not m.isfile() or m.name.startswith("/") or ".." in m.name.split("/"):
                    continue
                p = os.path.join(CORRIDAS, h, m.name); d = os.path.dirname(p)
                if d not in hechas:
                    os.makedirs(d, exist_ok=True); hechas.add(d)
                with open(p, "wb") as f:
                    f.write(t.extractfile(m).read())
                n += m.name.endswith("/campeon.txt")
        falta = [d for d in falta if not entera(h, d)]
        ritmo = (total - len(falta)) / max(1.0, time.time() - t00)
        print(f"  {h}: +{n} en {time.time() - t0:.0f} s ({len(r.stdout) / 1e6:.1f} MB), faltan {len(falta)}" + (f", unos {len(falta) / ritmo / 60:.0f} min" if ritmo > 0 and falta else ""), flush=True)
        if n == 0:
            break
    return falta


def traer_optuna(h, host):
    """Los estudios de Optuna (study.db) y las notas de procedencia de cada campaña."""
    r = ssh(host, "cd ~/aoSNN/neat-snn/runs_cluster && nice -n 19 tar -czf - $(ls -d F0_optuna*/study.db F1_optuna_*/study.db *PROVENANCE*.txt 2>/dev/null)")
    if r.returncode or not r.stdout:
        return
    n = 0
    with tarfile.open(fileobj=io.BytesIO(r.stdout), mode="r:gz") as t:
        for m in t:
            if m.isfile() and not m.name.startswith("/") and ".." not in m.name.split("/"):
                p = os.path.join(DATOS, "optuna" if m.name.endswith(".db") else "procedencia", h, m.name); os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "wb") as f:
                    f.write(t.extractfile(m).read())
                n += 1
    print(f"{h}: {n} estudios de Optuna y notas de procedencia", flush=True)


# ---------------------------------------------------------------------------------------------- orden

def ficha(p):
    """clave=valor de un archivo de texto (config.txt, generalization.txt)."""
    d = {}
    try:
        for l in open(p, encoding="utf-8", errors="replace"):
            if "=" in l:
                k, v = l.rstrip("\n").split("=", 1); d[k.strip()] = v.strip()
    except OSError:
        pass
    return d


def todas():
    """Todas las corridas que ya están en el computador: (cluster, ruta relativa)."""
    for h in ("xi", "mullo"):
        base = os.path.join(CORRIDAS, h)
        for raiz, dirs, files in os.walk(base):
            if "campeon.txt" in files or "best_genome.txt" in files:
                dirs[:] = []; yield h, os.path.relpath(raiz, base)


def ultima(p):
    """Última generación de gen.csv (la corrida pudo alargarse después de escribir config.txt)."""
    try:
        with open(p, "rb") as f:
            f.seek(max(0, os.path.getsize(p) - 400)); return int(f.read().decode(errors="replace").strip().split("\n")[-1].split(",")[0])
    except (OSError, ValueError):
        return None


def flotante(t):
    try:
        return float(t)
    except (TypeError, ValueError):
        return None


def leer_todas():
    """Una ficha por corrida, en el orden de la tesis."""
    F, visto = [], {}
    for h, d in todas():                         # primero xi y después mullo
        c = d.split("/"); raiz = os.path.join(CORRIDAS, h, d); cambia = c[0].startswith("F3_")          # si la tarea cambia a mitad de camino vale el examen de la red elegida en la tarea nueva (metodologia-aos.md, secciones 28.1 y 29)
        cfg, ex = ficha(os.path.join(raiz, "config.txt")), ficha(os.path.join(raiz, "generalization_reeval.txt" if cambia else "generalization.txt"))
        env, brazo, sub = c[-3], c[-2], "/".join(c[1:-3]); div, uni = unidades(env)
        igual = (d, ex.get("test_mean")) if not c[0].startswith("P0_") else (d, "")       # la misma corrida copiada a los dos clusters cuenta una vez; en la grilla P0 las repetidas valen las de xi
        if visto.setdefault(igual, h) != h and igual[1] is not None:
            continue
        try:
            with open(os.path.join(raiz, "best_genome.txt"), encoding="utf-8", errors="replace") as f:
                cab = f.readline()
        except OSError:
            cab = ""
        m = re.search(r"n=(\d+) \(h=(\d+)\) c=(\d+) \(on=(\d+)\) fit=(\S+)", cab)
        F.append(dict(carpeta=c[0], sub=sub, env=env, brazo=brazo, cluster=h, semilla=c[-1].lstrip("s"), valor=flotante(ex.get("test_mean")), entreno=flotante(m[5]) if m else None, div=div, unidad=uni, redes=cfg.get("pop_size", ""),
                      gens=(cfg.get("generations") if c[0] == "_piloto_v0" else None) or ultima(os.path.join(raiz, "gen.csv")) or cfg.get("generations", ""), ocultas=m[2] if m else "", conexiones=m[4] if m else "", ruta=f"corridas/{h}/{d}", cfg=cfg if (campana(c[0])[0] or "").startswith("3.") else None))
    F.sort(key=lambda f: (campana(f["carpeta"])[0] or "9", f["carpeta"], f["sub"], f["env"], f["brazo"], int(f["semilla"]) if f["semilla"].isdigit() else 0))
    preparar(F); return F


def indice(F):
    """indice.csv: una fila por corrida."""
    nombre = {i: n for i, n, _ in SECCIONES}
    with open(os.path.join(DATOS, "indice.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow("seccion,campaña,robot,brazo_en_palabras,semilla,examen,unidad,examen_en_puntos,neuronas_ocultas,conexiones,redes,generaciones,cluster,carpeta,entorno,brazo,ruta".split(","))
        for r in F:
            sec, camp, _ = campana(r["carpeta"]); v = r["valor"]
            w.writerow([nombre.get(sec, ""), camp, robot(r["env"]), rotulo(r["carpeta"], r["sub"], r["env"], r["brazo"]), r["semilla"], f"{v / r['div']:.3f}" if v is not None else "", r["unidad"] if v is not None else "", v if v is not None else "",
                        r["ocultas"], r["conexiones"], r["redes"], r["gens"], r["cluster"], r["carpeta"] + ("/" + r["sub"] if r["sub"] else ""), r["env"], r["brazo"], r["ruta"]])


CAMINO = {1: "camino1_recursos_amplios", 2: "camino2_recursos_limitados"}
FASE = {0: "fase0_mezcla_fija", 1: "fase1_AOS_sin_estado", 2: "fase2_AOS_con_estado"}
CASO = {1: "caso1_uniforme", 2: "caso2_afinada", 3: "caso3_aleatorias"}


def accesos(cat, ruta):
    """tabla/<camino>/<fase>/<caso>/<robot>[/mezcla<k>]/s<semilla> -> la corrida. Son enlaces: borrar esta carpeta no borra ningún dato."""
    base = os.path.join(DATOS, "tabla"); nombre = {r: n.replace(" ", "_") for r, n, _, _ in ROBOTS}; n = 0
    if os.path.isdir(base):
        shutil.rmtree(base)                      # sólo tiene enlaces hechos por esta misma función
    for r, T in cat.items():
        for (cam, fase, caso, mez), (suyas, _, _) in T.items():
            d = os.path.join(base, CAMINO[cam], FASE[fase], CASO[caso], nombre[r], *([f"mezcla{mez}"] if mez else []))
            for c in suyas:
                p = os.path.join(CORRIDAS, ruta(c))
                if os.path.isdir(p):
                    os.makedirs(d, exist_ok=True); os.symlink(os.path.relpath(p, d), os.path.join(d, f"s{c[3]}")); n += 1
    return n


def leeme(F):
    por = collections.OrderedDict(); det = {}
    for r in F:
        sec, camp, que = campana(r["carpeta"])
        if que not in det:
            det[que] = detalle(que, F)
        que = det[que]; fam = re.sub(r"_(idp|hopper|walker|ant)(_.*)?$", "_*", r["carpeta"]); g = por.setdefault(sec, collections.OrderedDict()).setdefault(camp, dict(que=que, carpetas=collections.OrderedDict(), n=collections.Counter())); g["carpetas"][fam] = 1; g["n"][r["cluster"]] += 1
    tam = sum(os.path.getsize(os.path.join(r, a)) for r, _, fs in os.walk(CORRIDAS) for a in fs)
    L = ["# Datos de la tesis", "", f"Todas las corridas terminadas de xi y mullo: {len(F)} corridas, {tam / 1e9:.1f} GB. Actualizado el {time.strftime('%d-%m-%Y a las %H:%M')}.", "",
         "Actualizar: `python3 evoviz/tools/evoviz_datos.py` (trae sólo lo que falte; en los clusters no escribe nada).", "",
         "| Carpeta | Qué tiene |", "|---|---|",
         "| `tabla/` | La tabla de la tesis: camino → fase → caso → robot → semilla. Son enlaces a las corridas. |",
         "| `corridas/<cluster>/<carpeta>/<entorno>/<brazo>/s<semilla>/` | Las corridas, con la misma ruta que en el cluster. |",
         "| `indice.csv` | Una fila por corrida: sección, brazo en palabras, semilla, examen en segundos o metros, tamaño de la red y ruta. Se abre con Excel o LibreOffice. |",
         "| `optuna/`, `procedencia/` | Los estudios de Optuna y las notas de con qué programa se hizo cada campaña. |", "",
         "Cada corrida tiene: `config.txt` (cómo se lanzó), `campeon.txt` (la red final con todos sus decimales), `best_genome.txt` (la misma, redondeada), `generalization.txt` (el examen de 100 episodios), `test.csv` (curva de aprendizaje), `gen.csv` y `ops.csv` (población y operadores, unas 50 generaciones repartidas en la corrida), `critico.csv` si usó el AOS con estado y `episodio.tray` si evoviz ya simuló su examen. El linaje y los puntos de control siguen sólo en los clusters.", "",
         f"Excepciones: {sum(r['valor'] is None for r in F)} corridas no tienen examen y {sum(not os.path.exists(os.path.join(DATOS, r['ruta'], 'test.csv')) for r in F)} no tienen curva; casi todas son anteriores a la tesis final. En las carpetas `F3_*` la tarea cambia a mitad de la corrida: el cambio está en el nombre de la carpeta del entorno (no en `config.txt`) y el examen válido es `generalization_reeval.txt`, el de `best_genome_reeval.txt`. Las corridas que están copiadas en los dos clusters se cuentan una vez.", "",
         "«Recursos amplios» = 150 redes por 1000 generaciones; «recursos limitados» = 20 redes por 7500 generaciones.", ""]
    for sid, nombre, det in SECCIONES:
        if sid not in por:
            continue
        L += [f"## {nombre}", "", det + ".", "", "| Campaña | Carpetas | Corridas | Qué se probó |", "|---|---|---|---|"]
        L += [f"| {camp} | {', '.join(f'`{c}`' for c in list(g['carpetas'])[:8])}{' …' if len(g['carpetas']) > 8 else ''} | {' + '.join(f'{n} de {h}' for h, n in sorted(g['n'].items()))} | {g['que']} |" for camp, g in por[sid].items()] + [""]
    with open(os.path.join(DATOS, "LEEME.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--xi", default="xi"); ap.add_argument("--mullo", default="mullo"); ap.add_argument("--sin-red", action="store_true"); ap.add_argument("--solo", default=""); ap.add_argument("--sin-orden", action="store_true")
    a = ap.parse_args(); os.makedirs(CORRIDAS, exist_ok=True)
    open(os.path.join(DATOS, ".trackerignore"), "a").close()          # que el buscador del escritorio no lea cientos de miles de archivos chicos
    print(f"Destino: {DATOS}", flush=True)
    if not a.sin_red:
        hs = dict(xi=a.xi, mullo=a.mullo); ts = [threading.Thread(target=lambda h=h, d=d: (traer(h, d, solo=a.solo), traer_optuna(h, d))) for h, d in hs.items()]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
    if a.sin_orden:
        return
    from evoviz_tabla import ROBOTS as RT, catalogo, ruta
    from evoviz_tabla_numeros import escribir
    F = leer_todas(); indice(F); leeme(F); cat = {r: catalogo(r) for r, _ in RT}; print(f"Índice: {len(F)} corridas · tabla: {accesos(cat, ruta)} accesos", flush=True)
    os.makedirs(NUMEROS, exist_ok=True); escribir_corridas(F, os.path.join(NUMEROS, "corridas.json")); escribir(cat, CORRIDAS, ruta, os.path.join(NUMEROS, "tabla.json"))
    import evoviz_graficos, evoviz_resultados                          # al final: leen lo que se acaba de escribir
    evoviz_graficos.main(); evoviz_resultados.main(F)


if __name__ == "__main__":
    main()
