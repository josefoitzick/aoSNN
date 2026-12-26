#!/usr/bin/env python3
"""Arma todo lo de la tesis: números → figuras → tablas → evoviz/tesis/tesis.json (lo que muestra la app) → ../informe_tesis (lo que se lleva al informe).

    python3 construye.py                       todo lo que cambió
    python3 construye.py --solo peores10       un elemento, o varios separados por comas
    python3 construye.py --solo con_estado     un capítulo
    python3 construye.py --rapido              sólo lo que lee la app: sin PDF, SVG ni la carpeta del informe
    python3 construye.py --todo                de nuevo entero, aunque nada haya cambiado
    python3 construye.py --revisar             sin escribir nada: lo mismo que revisa.py

Mientras se escribe, lo más cómodo es --solo con lo que se está tocando: los errores de los demás capítulos no estorban. Cada mensaje dice el archivo y
la línea. Con una falla grave (una clave que no existe, una figura que no se pudo dibujar) tesis.json queda como estaba y el programa termina con 2;
si no, termina con 0. La última línea es siempre el resumen, y es la que muestra la app cuando se pulsa «Actualizar». Un documento de informe_tesis que el
autor cambió no se toca: lo nuevo queda al lado, como «(nuevo)». Contrato: evoviz/docs/tesis.md.
"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")       # corre en el notebook de trabajo: que no se note

import errno
import fcntl
import hashlib
import importlib
import json
import re
import resource
import time
from datetime import datetime
from pathlib import Path

import banco
import contenido as C
import estilo
import informe
import revisa
import word
from contenido import Aviso, Elemento, Marco, Parte, escribe, escribe_formula, une, ver_ruta
from estilo import ANCHO_PX, EVOVIZ, FIGURAS, INFORME, PANTALLA, PAPEL, TABLAS, TESIS, Falla, Registro

MEMORIA_MAX = 2_500_000 * 1024                       # si un programa pide más que esto, falla él y no el computador
OVERLEAF = "tesis_overleaf.zip"


# ------------------------------------------------------------------------------------------------------------------------------- dibujar

class PorDibujar(Falla):
    """Al revisar no se dibuja nada: una figura vieja sólo se avisa."""


class Dibujos:
    """Las figuras ya hechas. Una figura se vuelve a dibujar sólo si cambió su programa, el estilo, un número que usa o un archivo que lee."""

    def __init__(self, N, todo: bool, rapido: bool, mirar: bool):
        self.N, self.todo, self.vector, self.mirar = N, todo, not rapido, mirar
        self.memoria, self.hechas, self.de_esta_vez = banco.Memoria("figuras"), 0, {}

    def carpeta(self, id: str) -> Path: return banco.CACHE / "figuras" / id

    def figura(self, reg: Registro, huella: str) -> dict:
        """{alto, huella, defectos, claves} de una figura, dibujándola si hace falta."""
        if reg.id in self.de_esta_vez: return self.de_esta_vez[reg.id]
        m, d = self.memoria.get(reg.id), self.carpeta(reg.id)
        sirve = (m and not self.todo and m["codigo"] == huella and banco.vigente(m["archivos"]) and all(self.N.numeros.get(k) == v for k, v in m["claves"].items()) and all(k in self.N and self.N.numeros[k].hay == v for k, v in m.get("mirados", {}).items())
                 and all((d / a).exists() for a in ("papel.png", "pantalla.png", "mini.png", "mini_osc.png", *(("figura.pdf", "figura.svg") if self.vector else ()))))
        if not sirve:
            if self.mirar: raise PorDibujar(f"la figura «{reg.id}» cambió y falta dibujarla: corre construye.py")
            m = self._dibuja(reg, huella, d); self.memoria.pon(reg.id, m); self.hechas += 1
        self.de_esta_vez[reg.id] = m
        return m

    def _dibuja(self, reg, huella, d: Path) -> dict:
        t0 = time.time(); d.mkdir(parents=True, exist_ok=True); suma = hashlib.sha256()
        with self.N.anota() as uso:
            papel, pantalla = (estilo.dibuja(reg, T, self.N) for T in (PAPEL, PANTALLA))
        malos = estilo.defectos(papel)                                                                            # antes de guardar el PDF, que mueve los rótulos de los ejes
        for fig, T, grande, mini in ((papel, PAPEL, "papel.png", "mini.png"), (pantalla, PANTALLA, "pantalla.png", "mini_osc.png")):
            a = estilo.pixeles(fig, T); b = estilo.png(a, reg.foto); suma.update(b); (d / grande).write_bytes(b)
            if not T.papel and (a[..., 3] > 0).all(): raise Falla(f"{reg.donde}: la variante de pantalla quedó con el fondo pintado; no pongas facecolor en la figura ni en los ejes")
            (d / mini).write_bytes(estilo.png(estilo.miniatura(a), reg.foto))
        for f in ("figura.pdf", "figura.svg"):
            (d / f).unlink(missing_ok=True)
            if self.vector: (d / f).write_bytes(estilo.vectorial(papel, PAPEL, f[-3:]))
        print(f"  dibujé {reg.id:<26} {time.time() - t0:4.1f} s   {reg.donde}", flush=True)
        return dict(codigo=huella, claves=uso.claves, mirados=uso.mirados, archivos=uso.archivos, alto=a.shape[0], huella=suma.hexdigest()[:12], defectos=malos)


def formula(e: Elemento, N, refs) -> tuple[Registro, str, list]:
    """Un bloque ## LaTeX como figura: (la figura, su huella, los pasos)."""
    pasos = []
    for p in e.bloque("LaTeX").partes:
        if p.tipo == "f":
            try: f = escribe_formula(p.texto, N)
            except Falla as x: raise Falla(f"{e.donde(p.linea)}: {x}") from None
            if q := estilo.formula_valida(f): raise Falla(f"{e.donde(p.linea)}: esta fórmula no se puede dibujar: {q}")
            if not pasos: pasos.append(["", []])
            pasos[-1][1].append(f)
        else: pasos.append([escribe(p.texto, N, refs), []])
    P = [tuple(x) for x in pasos]
    reg = Registro(f"_formula_{e.id}", lambda fig, T, N: estilo.dibuja_formulas(fig, T, P), estilo.alto_formulas(P), False, e.ruta, e.bloque("LaTeX").linea)
    return reg, hashlib.sha256((json.dumps(P, ensure_ascii=False) + banco._texto(banco.AQUI / "estilo.py")).encode()).hexdigest(), P


# ----------------------------------------------------------------------------------------------------------------- un elemento, como lo lee la app

def arma(e: Elemento, N, M: Marco, D: Dibujos, todos: dict) -> tuple[dict, list[Aviso]]:
    """El elemento con sus números puestos, sus figuras dibujadas y su tabla hecha. todos: {id: Elemento}, por si reutiliza la figura de otro."""
    A: list[Aviso] = []; t = lambda s: escribe(s, N, M.referencias)                                             # noqa: E731
    r = dict(id=e.id, capitulo=e.capitulo, tipo=e.tipo, numero="", titulo=t(e.titulo), corto=t(e.corto), respuesta=t(e.respuesta), estado=e.estado, llega=e.llega, actualizado="")
    arch, usos = {}, []

    def bloque(nombre):
        b = e.bloque(nombre) or (todos[e.figura].bloque(nombre) if nombre == "Pie" and e.figura != e.id and e.figura in todos else None)
        return [Parte(p.tipo, t(p.texto), p.linea) for p in b.partes] if b else []
    with N.anota() as u:
        r["pie"] = une(bloque("Pie"))
        r["bloques"] = [dict(titulo=b.titulo, texto=une(bloque(b.titulo))) for b in e.bloques if b.titulo not in ("Pie", "Se puede escribir", "No se puede escribir", "Ojo", "LaTeX") and b.partes]
        r["si"], r["no"], r["ojo"] = ([p.texto for p in bloque(b)] for b in ("Se puede escribir", "No se puede escribir", "Ojo"))
        for k in ("titulo", "corto", "respuesta", "corridas"): t(e.campos.get(k, ""))
    usos.append(u.claves)

    if e.bloque("LaTeX"):
        try: reg, huella, pasos = formula(e, N, M.referencias); r["latex"] = informe.latex_formulas(pasos, r["corto"], e.id)
        except Falla as x: A.append(Aviso("grave", "", str(x))); reg = None
    else: reg = None
    try:
        if e.figura:
            if e.figura not in FIGURAS: reg = None                                                              # ya lo dice revisa.py
            else: reg = FIGURAS[e.figura]; huella = banco.huella_codigo(reg.archivo, reg.funcion.__name__)
        if reg:
            m = D.figura(reg, huella); usos.append(m["claves"])
            r["figura"] = dict(ancho=ANCHO_PX, alto=m["alto"], huella=m["huella"], origen=reg.id)
            for q in m["defectos"]: A.append(Aviso("falla", reg.donde, f"figura «{reg.id}»: {q}"))
            arch |= {x: f"figuras/{e.capitulo}/{e.id}.{x}" for x in ("pdf", "svg", "png")}
    except PorDibujar as x: A.append(Aviso("falla", reg.donde, str(x)))
    except Exception as x: A.append(Aviso("grave", "", f"la figura «{reg.id if reg else e.figura}» no se pudo dibujar. {banco.lugar(x)}"))     # noqa: BLE001
    if e.tabla in TABLAS:
        q = TABLAS[e.tabla]
        try:
            with N.anota() as u: tb = q.funcion(N)
            if not isinstance(tb, estilo.Tabla): raise Falla(f"{q.donde}: tiene que devolver una Tabla(columnas=[…], filas=[…])")
            usos.append(u.claves); tb.nota, tb.columnas, tb.filas = t(tb.nota), [t(c) for c in tb.columnas], [[t(c) for c in f] for f in tb.filas]      # en las celdas también hay números escritos a mano
            r["tabla"] = dict(columnas=tb.columnas, alinea=tb.alinea, filas=tb.filas, nota=tb.nota, anchos=informe.anchos(tb), latex=informe.latex_tabla(tb, r["pie"] if e.tipo == "tabla" else r["corto"], e.id), markdown=informe.markdown_tabla(tb))
            if tb.destaca: r["tabla"]["destaca"] = tb.destaca
            if (x := informe.sobra(tb)) > 0.1: A.append(Aviso("falla", q.donde, f"la tabla «{q.id}» no cabe en 16 cm: le sobran {x:.1f} cm. Quítale columnas o acorta sus títulos"))
            arch |= {x: f"tablas/{e.capitulo}/{e.id}.{x}" for x in ("html", "tex", "csv", "md")}
            for i, f in enumerate([tb.columnas, *tb.filas, [tb.nota]]):
                for c in f: A += revisa.revisa_texto(c, "", f"{q.donde} (tabla «{q.id}», {'títulos' if i == 0 else 'nota' if i > len(tb.filas) else f'fila {i}'})")
        except Exception as x: A.append(Aviso("grave", "", f"la tabla «{q.id}» no se pudo hacer. {banco.lugar(x)}"))                        # noqa: BLE001
    if r.get("latex") and "tex" not in arch: arch["tex"] = f"textos/{e.capitulo}/{e.id}.tex"

    claves = dict.fromkeys(k for u in usos for k in u)                                                          # en el orden en que aparecen: texto, figura, tabla
    r["numeros"] = [{k: v for k, v in dict(clave=x.clave, nombre=t(x.nombre), valor=str(x) if x.hay or not x.llega else "", ic=x.texto_ic, n=x.n, fuente=x.fuente, seccion=x.seccion, llega=x.llega).items() if v not in ("", None)}
                    for x in (N.numeros[k] for k in claves if k in N.numeros) if x.nombre]
    r |= dict(corridas=t(e.corridas), seccion=C.seccion_larga(e.seccion), datos=e.lista("datos"), etiquetas=e.lista("etiquetas"), relacionados=e.lista("relacionados"), grafico=e.grafico, archivos=arch)
    try: r["ver"] = C.lee_ver(e.ver)
    except Falla: pass
    return {k: v for k, v in r.items() if v not in ("", [], {}, None) or k in ("numero", "actualizado")}, A


# ---------------------------------------------------------------------------------------------------------------------------- escribir y copiar

def escribe_si_cambia(f: Path, b: bytes | str) -> bool:
    """Deja el archivo con ese contenido. Si ya lo tenía no lo toca, para que su fecha diga cuándo cambió de verdad."""
    b = b.encode() if isinstance(b, str) else b
    if f.exists() and f.stat().st_size == len(b) and f.read_bytes() == b: return False
    f.parent.mkdir(parents=True, exist_ok=True); t = f.with_name(f".{f.name}.{os.getpid()}"); t.write_bytes(b); os.replace(t, f)
    return True


def comparable(r: dict) -> str:
    """Lo que tiene que cambiar para que cambie la fecha «actualizado»."""
    return json.dumps({k: v for k, v in r.items() if k not in ("actualizado", "numero")}, sort_keys=True, ensure_ascii=False)


def limpia(hechos: set[Path], lista: Path) -> int:
    """Borra lo que este programa hizo una vez y ya no corresponde a ningún elemento. Sólo toca lo que está anotado en su propia lista."""
    try: viejos = set(json.loads(lista.read_text()))
    except (OSError, ValueError): viejos = set()                                                                  # la primera vez, o la lista está dañada
    n = 0
    for f in viejos - {str(h) for h in hechos}:
        p = Path(f)
        if p.is_file() and (p.is_relative_to(TESIS / "figuras") or p.is_relative_to(INFORME)) and p.suffix not in PARA_ESCRIBIR: p.unlink(); n += 1
    escribe_si_cambia(lista, json.dumps(sorted(str(h) for h in hechos), indent=0))
    return n


# ------------------------------------------------------------------------------------------------------------ los documentos en que se puede escribir

PARA_ESCRIBIR = (".docx", ".zip")                    # el autor puede haber trabajado en ellos: sólo los toca entrega(), que lo comprueba


def documentos(J: dict, todo: bool) -> tuple[dict[str, bytes], list[str]]:
    """Los de Word y el proyecto de Overleaf, y lo que no se pudo armar: un defecto en uno no detiene lo demás, porque la app no los necesita.
    Armarlos toma unos segundos: si no cambió nada de lo que llevan, se usan los de la vez anterior."""
    memoria, docs, no, nuevo = banco.Memoria("documentos"), {}, [], False
    llevan = json.dumps([J, [(f := INFORME / e["archivos"][x]).exists() and banco._sello(f) for e in J["elementos"] if e.get("figura") for x in ("png", "pdf")]], sort_keys=True)
    for que, modulo, hace in (("los documentos de Word no se pudieron", "word", "documentos"), ("el proyecto de Overleaf no se pudo", "overleaf", "archivos")):
        try:
            hace = getattr(importlib.import_module(modulo), hace); sello = hashlib.sha256((banco.huella_codigo(banco.AQUI / f"{modulo}.py", "") + llevan).encode()).hexdigest(); m = memoria.get(modulo)
            if todo or not m or m["sello"] != sello: m = dict(sello=sello, docs=hace(J, INFORME)); memoria.pon(modulo, m); nuevo = True
            docs |= m["docs"]
        except Exception as x: no.append(f"{que} armar, y sigue la versión anterior. {banco.lugar(x)}")                                    # noqa: BLE001
    if nuevo: memoria.guarda()
    return docs, no


def _abierto(p: Path) -> bool:
    """LibreOffice o Word lo tienen abierto: si se le cambiara por debajo, el autor taparía lo nuevo al guardar."""
    return any(p.with_name(x).exists() for x in (f".~lock.{p.name}#", f"~${p.name[2:]}"))


def entrega(docs: dict[str, bytes], entera: bool) -> list[str]:
    """Deja los documentos en informe_tesis sin pisar nunca lo que el autor escribió, y devuelve los que tuvieron que quedar al lado, como «… (nuevo)».
    Un archivo es de este programa sólo si su huella está anotada en .evoviz.json. Si no lo está, el autor lo cambió y se queda como está; con la anotación
    perdida, lo que no sea idéntico se trata igual. Una misma versión se deja una sola vez: si el autor trabajó encima de ella, o borró el «(nuevo)», no vuelve.
    De cada documento queda anotado el que trae lo de ahora, y así sabe la app cuál abrir. entera: se armó todo, y se puede borrar también lo anotado que ya no
    corresponde a nada (un capítulo que cambió de nombre)."""
    lista = INFORME / ".evoviz.json"; suma = lambda b: hashlib.sha256(b).hexdigest()                              # noqa: E731
    anota = lambda d: escribe_si_cambia(lista, json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n")                                       # noqa: E731
    try: antes = {f: [str(h) for h in H] for f, H in json.loads(lista.read_text(encoding="utf-8")).items()}
    except (OSError, ValueError, AttributeError, TypeError): antes = {}
    mias = {h for H in antes.values() for h in H}; original = lambda f: re.sub(r" \(nuevo[ \d]*\)(?=\.\w+$)", "", f); quedan, al_lado = {}, []            # noqa: E731
    if {*(vienen := {f: suma(b) for f, b in docs.items()}).values()} - mias:                                      # antes de escribir: si lo cortan a la mitad, la próxima vez reconoce lo viejo y lo nuevo
        anota(antes | {f: [*antes.get(f, []), "por dejar", h] for f, h in vienen.items()})
    for f, b in docs.items():
        p = q = INFORME / f; h, n = vienen[f], 0
        while q.exists() and (hay := q.read_bytes()) != b and ((suya := suma(hay) not in mias) or _abierto(q)):
            if not suya: quedan[str(q.relative_to(INFORME))] = [suma(hay)]                                        # sólo está abierto: cuando lo cierre se pone al día
            n += 1; q = p.with_name(f"{p.stem} (nuevo{f' {n}' * (n > 1)}){p.suffix}")
        if n and (ya := {x: H for x, H in antes.items() if original(x) == f and H == [h]}): quedan |= ya; continue
        if escribe_si_cambia(q, b) and n: al_lado.append(p.name)
        quedan[str(q.relative_to(INFORME))] = [h]
    sobran = {f for f in antes.keys() - quedan.keys() if entera or original(f) in docs}
    for f in sobran:
        p = INFORME / f
        if p.suffix in PARA_ESCRIBIR and p.resolve().is_relative_to(INFORME) and p.is_file() and suma(p.read_bytes()) in mias: p.unlink()
    anota({f: H for f, H in antes.items() if f not in sobran} | quedan)
    return al_lado


# ---------------------------------------------------------------------------------------------------------------------------------- el programa

def construir(solo: list[str], rapido: bool, todo: bool, mirar: bool) -> int:
    t0 = time.time(); E, A = C.lee_elementos(); M, a = C.lee_marco(); A += a
    N = banco.cargar(todo and not solo); rotos = [*N.rotos, *banco.importa("fig")]; N.rotos = rotos
    ids, caps = {e.id for e in E}, {c["id"] for c in M.capitulos}
    if malos := [s for s in solo if s not in ids | caps]:
        print(f"--solo: no hay un elemento ni un capítulo «{malos[0]}»{revisa._cerca(malos[0], ids | caps)}\nNO SE CAMBIÓ NADA"); return 2
    tocan = lambda e: not solo or e.id in solo or e.capitulo in solo                                              # noqa: E731
    mios = [e for e in E if tocan(e)]
    viejo = {}
    try: viejo = json.loads((TESIS / "tesis.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError): pass
    antes = {r["id"]: r for r in viejo.get("elementos", [])}
    if solo:                                                                                                      # de lo ajeno sólo importa lo que rompe la lista
        suyos = {ver_ruta(e.ruta) for e in E if not tocan(e)}
        A = [x for x in A if x.donde.rsplit(":", 1)[0] not in suyos]
    A += [Aviso("aviso" if solo else "grave", "", f"no cargó {q}") for q in rotos]
    if not solo: A += revisa.revisa_control(N)
    A += revisa.revisa_marco(M, ids, N)

    graficos = {g["id"] for g in json.loads((EVOVIZ / "numeros" / "graficos.json").read_text(encoding="utf-8"))["graficos"]}
    D, nuevos, todos = Dibujos(N, todo, rapido, mirar), {}, {e.id: e for e in E}
    con_error = {x.donde.rsplit(":", 1)[0] for x in A if x.nivel == "grave"}
    for e in mios:
        if ver_ruta(e.ruta) in con_error: continue                                                                # ya se dijo qué línea no se entiende
        a = revisa.revisa_elemento(e, M, N, ids, graficos); A += a
        if any(x.nivel == "grave" for x in a): continue
        nuevos[e.id], a = arma(e, N, M, D, todos); A += a
    if not mirar: D.memoria.guarda(limpia=not solo)

    A = list({str(x): x for x in A}.values()); graves, fallas, avisos = ([x for x in A if x.nivel == n] for n in ("grave", "falla", "aviso"))
    for titulo, L in (("Fallas graves", graves), ("Por arreglar", fallas), ("Para saber", avisos)):
        if L: print(f"\n{titulo}"); [print(f"  {x}") for x in L]
    cuenta = f"{len(mios)} elemento{'s' * (len(mios) != 1)}, {D.hechas} figura{'s' * (D.hechas != 1)} nueva{'s' * (D.hechas != 1)}, {len(N.numeros)} números ({sum(not x.hay for x in N.numeros.values())} pendientes)"
    if mirar:
        for e in mios:
            if e.id in nuevos and (e.id not in antes or comparable(antes[e.id]) != comparable(nuevos[e.id])): fallas.append(e)
        if fallas and not graves and all(isinstance(x, Elemento) for x in fallas): print(f"\nPor construir: {', '.join(x.id for x in fallas)}. Corre construye.py")
        print(f"\n{'LISTO' if not graves and not fallas else f'HAY QUE ARREGLAR {len(graves) + len(fallas)}' + (f', {len(graves)} de ellas graves' if graves else '')} · {cuenta} · {time.time() - t0:.1f} s")
        return 1 if graves or fallas else 0
    if graves:
        if not solo: print("\nPara seguir con lo tuyo mientras tanto: construye.py --solo <capítulo>")
        primera = "" if sys.stdout.isatty() else ". " + str(graves[0]).replace(f"{TESIS}/", "")                     # la app muestra sólo la última línea
        print(f"\nNO SE REEMPLAZÓ tesis.json: {len(graves)} falla{'s' * (len(graves) != 1)} grave{'s' * (len(graves) != 1)}{primera}"); return 2

    # tesis.json: lo nuevo, y lo que no se tocó esta vez queda como estaba
    hoy, orden = datetime.now().strftime("%Y-%m-%d"), {c["id"]: i for i, c in enumerate(M.capitulos)}
    lista = [(e, nuevos.get(e.id) or antes.get(e.id)) for e in sorted(E, key=lambda e: (orden.get(e.capitulo, 99), float(e.orden or 0) if e.orden.replace(".", "").isdigit() else 0, e.id))]
    lista = [(e, r) for e, r in lista if r]; n = {}
    for e, r in lista:
        c = M.capitulo(e.capitulo) or {}; q = {"figura": "f", "diagrama": "f", "tabla": "t"}.get(e.tipo)      # como en un informe: las figuras y las tablas se cuentan aparte; lo demás no lleva número
        if q: n[e.capitulo, q] = n.get((e.capitulo, q), 0) + 1
        r["numero"] = f"{c['numero']}.{n[e.capitulo, q]}" if q and c.get("numero") else ""
        if e.id in nuevos: r["actualizado"] = antes[e.id]["actualizado"] if e.id in antes and antes[e.id].get("actualizado") and comparable(antes[e.id]) == comparable(r) else hoy
    t = lambda s: escribe(s, N, M.referencias)                                                                    # noqa: E731
    J = dict(version=1, fecha="", titulo=t(M.titulo), frases=[t(f) for f in M.frases], principal=M.principal, archivos=dict(pagina="todo.html", word=word.COMPLETA, overleaf=OVERLEAF),
             capitulos=[dict(id=c["id"], numero=c["numero"], nombre=c["nombre"], detalle=c["detalle"], grupo=c["grupo"], previstos=c.get("previstos", []), **({"archivos": {"word": word.nombre(c)}} if any(r["capitulo"] == c["id"] for _, r in lista) else {})) for c in M.capitulos], elementos=[r for _, r in lista],
             calendario=M.calendario, glosario=[dict(termino=g["termino"], definicion=t(g["definicion"]), elementos=g["elementos"]) for g in M.glosario],
             referencias=[dict(clave=k, corta=r["corta"], texto=r["texto"], para_que=r["para_que"], bib=r["bib"], enlace=r.get("enlace", "")) for k, r in sorted(M.referencias.items(), key=lambda q: C._sin_tildes(q[1]["corta"]))])
    sola = lambda J: json.dumps({**J, "fecha": "", "archivos": {}, "capitulos": [{**c, "archivos": {}} for c in J.get("capitulos", [])]}, sort_keys=True)          # noqa: E731
    igual = sola(J) == sola(viejo); J["fecha"] = viejo.get("fecha", "") if igual else datetime.now().strftime("%Y-%m-%d %H:%M")

    # las imágenes de la app llevan el nombre del elemento; las del informe, además, su capítulo
    apps, papeles = set(), set()
    for e, r in lista:
        if not r.get("figura"): continue
        d, g = D.carpeta(r["figura"]["origen"]), TESIS / "figuras"
        for a, b in ((d / "papel.png", g / f"{e.id}.png"), (d / "pantalla.png", g / f"{e.id}_osc.png"), (d / "mini.png", g / "mini" / f"{e.id}.png"), (d / "mini_osc.png", g / "mini" / f"{e.id}_osc.png")):
            apps.add(b)
            if e.id in nuevos: escribe_si_cambia(b, a.read_bytes())
        if not rapido and e.id in nuevos:
            for a, x in (("figura.pdf", "pdf"), ("figura.svg", "svg"), ("papel.png", "png")): escribe_si_cambia(INFORME / "figuras" / e.capitulo / f"{e.id}.{x}", (d / a).read_bytes())
        papeles |= {INFORME / "figuras" / e.capitulo / f"{e.id}.{x}" for x in ("pdf", "svg", "png")}
    docs, no, al_lado = {}, [], []
    if not rapido:
        for f, b in informe.archivos(J).items(): escribe_si_cambia(INFORME / f, b); papeles.add(INFORME / f)
        if (TESIS / "referencias.bib").exists(): escribe_si_cambia(INFORME / "referencias.bib", (TESIS / "referencias.bib").read_bytes()); papeles.add(INFORME / "referencias.bib")
        docs, no = documentos(J, todo)
        try: al_lado = entrega(docs, entera=not solo and not no)
        except OSError as x: docs = {}; no.append(f"los documentos de Word y de Overleaf no se pudieron escribir: {_que_paso(x)}")
        if no: print("\nPara saber", *no, sep="\n  ")
    # tesis.json va al final y nombra sólo los documentos que traen lo de ahora, porque al abrir uno la app anota que el autor se llevó estos números
    if rapido and igual: J = viejo
    else:
        J["archivos"] = {k: f for k, f in J["archivos"].items() if f in docs or k == "pagina"}
        for c in J["capitulos"]:
            if "archivos" in c and c["archivos"]["word"] not in docs: del c["archivos"]
    escribe_si_cambia(TESIS / "tesis.json", json.dumps(J, ensure_ascii=False, indent=1) + "\n")
    if not rapido and not solo: limpia(papeles | apps, banco.CACHE / "hechos.json")
    donde = f"{ver_ruta(TESIS / 'tesis.json')}{' (sin cambios)' if igual else ''}{'' if rapido else ' · ' + ver_ruta(INFORME)}"
    dice = f"{cuenta} · {time.time() - t0:.1f} s" + (f" · por arreglar: {len(fallas)}" if fallas else "")
    if al_lado: no.append(f"no se {f'tocó «{al_lado[0]}», que cambiaste o tienes abierto' if len(al_lado) == 1 else f'tocaron {len(al_lado)} documentos que cambiaste o tienes abiertos'}: lo nuevo quedó al lado, como «(nuevo)»")
    if no: donde, dice = f"{donde} · {dice}", ". ".join(no)                                                       # la app muestra unos segundos la última línea: que diga sólo esto
    print(f"\n{donde}\nLISTO · {dice}")
    return 0


def _que_paso(x: OSError) -> str:
    """Un error del disco, dicho para el autor."""
    que = {errno.EACCES: "no hay permiso para escribir", errno.ENOSPC: "el disco está lleno"}.get(x.errno, x.strerror or str(x))
    return f"{que}, en {ver_ruta(Path(str(x.filename)).parent)}" if x.filename else que


def cuida_el_computador():
    """Baja la prioridad y pone un tope de memoria."""
    if os.nice(0) < 10: os.nice(10 - os.nice(0))
    blando, duro = resource.getrlimit(resource.RLIMIT_AS); tope = MEMORIA_MAX if duro == resource.RLIM_INFINITY else min(MEMORIA_MAX, duro)
    if blando == resource.RLIM_INFINITY or blando > tope: resource.setrlimit(resource.RLIMIT_AS, (tope, duro))


def main(args: list[str]) -> int:
    if {"-h", "--help", "--ayuda"} & set(args): print(__doc__); return 0
    solo, i = [], 0
    while i < len(args):
        if args[i] == "--solo":
            if i + 1 == len(args): print("--solo necesita el id de un elemento o de un capítulo"); return 2
            solo += [x.strip() for x in args[i + 1].split(",") if x.strip()]; i += 1
        elif args[i] not in ("--rapido", "--todo", "--revisar"): print(f"no conozco «{args[i]}»; están --solo, --rapido, --todo y --revisar"); return 2
        i += 1
    cuida_el_computador()
    banco.CACHE.mkdir(parents=True, exist_ok=True)
    with open(banco.CACHE / "candado", "w") as f:                                                                 # si otro está construyendo, se lo espera: los dos escriben tesis.json
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: print("Otro construye.py está trabajando; espero a que termine…", flush=True); fcntl.flock(f, fcntl.LOCK_EX)
        try: return construir(solo, "--rapido" in args, "--todo" in args, "--revisar" in args)
        except Falla as x: print(f"\nNO SE CAMBIÓ NADA. {x}"); return 2
        except OSError as x: print(f"\nNO SE TERMINÓ: {_que_paso(x)}"); return 2


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
