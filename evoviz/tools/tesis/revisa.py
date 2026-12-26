#!/usr/bin/env python3
"""Revisa todo lo escrito en evoviz/tesis: números que no salen del banco, textos que rompen las reglas de contenido, figuras sin pie, enlaces que no
llevan a nada, textos cortados o encimados dentro de una figura. Termina con «LISTO» o con la lista de lo que falta. No cambia ningún archivo.
Contrato: evoviz/docs/tesis.md, puntos 8 y 9.

    python3 revisa.py                       todo
    python3 revisa.py --solo con_estado     un capítulo, o un elemento por su id
"""
from __future__ import annotations

import re
import sys
from functools import lru_cache

from contenido import CLAVE, SUELTO, Aviso, Elemento, Marco, escribe, lee_ver, numeros_a_mano, secciones, ver_ruta
from estilo import DATOS, EVOVIZ, FIGURAS, FUENTES, REPO, TABLAS, TESIS, Falla

SOLO_SIGLA = re.compile(r"\bAOS\b(?!\s+(?:sin|con)\s+estado)")
SIGLA_PRESENTADA = re.compile(r"[Oo]peradores\s+\($")                                # «selección adaptativa de operadores (AOS)»
UNIFORME = re.compile(r"\buniforme[^.;:]{0,60}?\b(rescat\w+|proteg\w+|salva\w*)|\b(rescat\w+|proteg\w+|salva\w*)[^.;:]{0,30}\buniforme", re.I)
FORMATO = re.compile(r"\*\*|__|`|\]\(|^\s*\||^#{1,6} ")
LARGA = 42                                                                          # palabras: más que eso no se lee de una vez


@lru_cache(None)
def _signos() -> set:
    """Los que se pueden escribir: los que trae Barlow y los que completa Inter, en la app y en las figuras."""
    from matplotlib.ft2font import FT2Font
    s = set()
    for f in ("Barlow-Regular.ttf", "Inter-Regular.ttf"):
        if (FUENTES / f).exists(): s |= set(FT2Font(str(FUENTES / f)).get_charmap())
    return s


@lru_cache(None)
def _metodologia(f: str) -> str: return (REPO / f).read_text(encoding="utf-8")


def textos(e: Elemento):
    """(texto, línea, dónde) de todo lo que se lee: los campos y cada párrafo o punto de los bloques."""
    for k in ("titulo", "corto", "respuesta"):
        if e.campos.get(k): yield e.campos[k], e.lineas[k], k
    for b in e.bloques:
        for p in b.partes:
            if p.tipo != "f": yield re.sub(r"^\d+\. ", "", p.texto) if b.titulo == "LaTeX" else p.texto, p.linea, b.titulo      # el número de un paso no es un dato


def revisa_texto(s: str, donde: str, sitio: str, a_mano: set | None = None) -> list[Aviso]:
    """Las reglas que valen para cualquier frase: de un elemento, de un capítulo, del glosario o de la bibliografía."""
    A = []; falla = lambda q: A.append(Aviso("falla", sitio, q))                                              # noqa: E731
    limpio = CLAVE.sub(" ", s)
    if a_mano is not None:
        sueltos = [m.group(0) for m in SUELTO.finditer(limpio) if m.group(0).lstrip("−-") not in a_mano]
        if sueltos: falla(f"número suelto: {', '.join(dict.fromkeys(sueltos))}. Si es un resultado, {{{{clave}}}} del banco; si es una constante del montaje, a_mano")
    for m in SOLO_SIGLA.finditer(limpio):
        if not SIGLA_PRESENTADA.search(limpio[:m.start()]): falla(f"«AOS» a secas: «…{limpio[max(0, m.start() - 20):m.end() + 20].strip()}…». Siempre «AOS sin estado» o «AOS con estado»"); break
    if donde != "No se puede escribir" and (m := UNIFORME.search(limpio)): falla(f"la mezcla uniforme es un nivel de referencia, no «{next(g for g in m.groups() if g)}» a nadie")
    if m := FORMATO.search(limpio): falla(f"formato dentro del texto («{m.group(0).strip()}»): los bloques son párrafos y listas con «- »")
    raros = sorted({c for c in s if ord(c) > 126 and ord(c) not in _signos() and c != "\u00a0"})
    if raros: falla(f"la letra Barlow no trae {' '.join(raros)}")
    for f in re.split(r"(?<=[.;:?!])\s", limpio):
        if len(f.split()) > LARGA: A.append(Aviso("aviso", sitio, f"frase de {len(f.split())} palabras: conviene cortarla («{f.strip()[:45]}…»)"))
    return A


def revisa_elemento(e: Elemento, M: Marco, N, ids: set, graficos: set) -> list[Aviso]:
    """Lo que hay que arreglar en un elemento. Las claves que no existen son graves: la app mostraría un hueco."""
    A = []; falla = lambda k, q: A.append(Aviso("falla", e.donde(k), q)); grave = lambda k, q: A.append(Aviso("grave", e.donde(k), q))      # noqa: E731
    if not M.capitulo(e.capitulo): grave(1, f"la carpeta «{e.capitulo}» no es un capítulo de capitulos.json")
    a_mano = numeros_a_mano(e.a_mano); vistos = set()
    for s, linea, donde in textos(e):
        try: escribe(s, N, M.referencias)
        except Falla as x: grave(linea, str(x))
        A += revisa_texto(s, donde, e.donde(linea), a_mano); vistos |= numeros_a_mano(CLAVE.sub(" ", s))
    if e.corridas: A += [Aviso("grave", e.donde("corridas"), x.que) for x in _claves(e.corridas, "", N, M)]
    if sobra := [x for x in a_mano if x not in vistos]: A.append(Aviso("aviso", e.donde("a_mano"), f"a_mano trae números que ya no están en el texto: {', '.join(sorted(sobra))}"))

    dibujado = bool(e.figura) or (e.tipo == "formula" and e.bloque("LaTeX"))
    if e.estado != "falta":
        if e.tipo == "formula" and not dibujado: falla("tipo", "es una fórmula y le falta el bloque «## LaTeX»")
        if e.tipo in ("figura", "diagrama") and not dibujado: falla("tipo", "le falta el campo «figura»: el nombre del dibujo")
        if e.tipo == "tabla" and not e.tabla: falla("tipo", "es una tabla y le falta el campo «tabla»")
        presta = e.figura != e.id and e.figura in ids                              # la figura es de otro elemento: el pie se toma de allá
        if (e.tipo in ("figura", "diagrama", "tabla") or e.figura) and not presta and not (e.bloque("Pie") and e.bloque("Pie").partes): falla(1, "falta el bloque «## Pie»")
        pide = ("corridas", "seccion", "datos") if e.tipo == "figura" else ()
        for k in pide:
            if not e.campos.get(k): falla("figura", f"toda figura lleva «{k}»")
        if e.tipo in ("tabla", "diagrama", "formula") and not (e.datos or e.seccion): falla("tipo", "falta decir de dónde sale: «datos» o «seccion»")
    if e.estado in ("en_curso", "falta") and not e.llega: falla("estado", f"con estado «{e.estado}» hay que decir cuándo llega, en «llega»")
    if e.figura and e.figura not in FIGURAS: grave("figura", _falta("figura", e.figura, FIGURAS, N))
    if e.tabla and e.tabla not in TABLAS: grave("tabla", _falta("tabla", e.tabla, TABLAS, N))
    if e.grafico and e.grafico.split()[0] not in graficos: falla("grafico", f"no hay un gráfico «{e.grafico}» en evoviz/numeros/graficos.json; están {', '.join(sorted(graficos))}")
    for p in e.lista("datos"):
        try: N.ruta(p)
        except Falla as x: falla("datos", str(x))
    if e.seccion:
        try:
            f, L = secciones(e.seccion); texto = _metodologia(f)
            if faltan := [x for x in L if not re.search(rf"^#+ {re.escape(x)}[. ]", texto, re.M)]: falla("seccion", f"en {f} no hay una sección {', '.join(faltan)}")
        except Falla as x: falla("seccion", str(x))
    previstos = M.previstos(); nuevos = []
    for r in e.lista("relacionados"):
        if r == e.id: falla("relacionados", "se nombra a sí mismo")
        elif r not in ids and r not in previstos: falla("relacionados", f"no hay un elemento «{r}»" + _cerca(r, ids | set(previstos)))
        elif r not in ids: nuevos.append(r)
    if nuevos: A.append(Aviso("aviso", e.donde("relacionados"), f"todavía no están escritos: {', '.join(nuevos)}"))
    if e.ver:
        try:
            v = lee_ver(e.ver)
            if v["tipo"] == "carpeta" and DATOS.exists():
                c = DATOS / "corridas" / v["carpeta"] / v["env"]
                for b in v["brazos"]:
                    if not (c / b).is_dir(): falla("ver", f"no está la carpeta {c / b}")
        except Falla as x: falla("ver", str(x))
    todo = " ".join(s for s, _, _ in textos(e))
    if re.search(r"\bárboles\b", todo) and "ersión anterior" not in todo: A.append(Aviso("aviso", e.donde(1), "habla del modelo de árboles sin decir que es «una versión anterior» del AOS con estado"))
    return A


def _cerca(x, opciones) -> str:
    import difflib
    c = difflib.get_close_matches(x, opciones, 1, 0.6)
    return f"; ¿quisiste decir «{c[0]}»?" if c else ""


def _falta(que: str, id: str, hay: dict, N) -> str:
    c = _cerca(id, hay)
    return f"no hay una {que} «{id}»{c}{'' if c else '.'} Se hace en un fig_<capítulo>.py, con @{que}(\"{id}\")" + (f". Ojo, que no cargó {'; '.join(N.rotos)}" if N.rotos else "")


def revisa_marco(M: Marco, ids: set, N) -> list[Aviso]:
    """capitulos.json, calendario.json, glosario.md y las referencias."""
    from contenido import _linea
    A, previstos = [], M.previstos(); conoce = lambda i: i in ids or i in previstos                            # noqa: E731
    if M.principal and not conoce(M.principal): A.append(Aviso("grave", _linea("capitulos.json", '"principal"'), f"la figura principal, «{M.principal}», no existe"))
    for t in [M.titulo, *M.frases]: sitio = _linea("capitulos.json", t[:40]); A += revisa_texto(t, "", sitio, M.a_mano) + _claves(t, sitio, N, M)
    for c in M.capitulos: A += revisa_texto(f"{c.get('nombre', '')}. {c.get('detalle', '')}", "", _linea("capitulos.json", f'"{c.get("id", "")}"'), M.a_mano)
    for q in M.calendario:
        A += revisa_texto(q.get("que", ""), "", _linea("calendario.json", q.get("que", "")))
        for i in q.get("elementos", []):
            if not conoce(i): A.append(Aviso("falla", _linea("calendario.json", q.get("que", "")), f"no hay un elemento «{i}»{_cerca(i, ids | set(previstos))}"))
    for g in M.glosario:
        sitio = ver_ruta(TESIS / "glosario.md", g["linea"]); A += revisa_texto(g["definicion"], "", sitio) + _claves(g["definicion"], sitio, N, M)
        for i in g["elementos"]:
            if not conoce(i): A.append(Aviso("falla", sitio, f"no hay un elemento «{i}»{_cerca(i, ids | set(previstos))}"))
    for k, r in M.referencias.items(): A += revisa_texto(r.get("para_que", ""), "", _linea("referencias.json", f'"{k}"'))
    return A


def _claves(s: str, sitio: str, N, M) -> list[Aviso]:
    try: escribe(s, N, M.referencias); return []
    except Falla as x: return [Aviso("grave", sitio, str(x))]


def revisa_control(N) -> list[Aviso]:
    """El banco contra docs/metodologia-aos.md."""
    from banco import diferencias
    return [Aviso("falla", "docs/metodologia-aos.md", f"la sección {s} dice {dice} y el banco da {da} ({k})") for s, k, dice, da, bien in diferencias(N) if not bien]


if __name__ == "__main__":
    import construye
    sys.exit(construye.main([*sys.argv[1:], "--revisar"]))
