"""Los documentos de Word, en ../informe_tesis/word: uno por capítulo y uno con todo. Son un punto de partida para escribir. El texto va limpio y sólo con los
estilos de fábrica de Word, así un trozo copiado a la plantilla de la universidad toma la forma de allá; lo que no es para el informe va al margen, en
comentarios firmados por evoviz. Los entrega construye.py, que nunca pisa uno que el autor cambió. Contrato: evoviz/docs/tesis.md, punto 3.

Un .docx es un zip con XML y aquí se escribe a mano, sin python-docx. Las etiquetas van en el orden de los esquemas (ECMA-376): con una fuera de lugar Word
dice que el archivo está dañado. No lleva ninguna hora adentro, así que si nada cambió sale idéntico byte a byte.
"""
from __future__ import annotations

import io
import re
import unicodedata
import zipfile
from functools import lru_cache
from html import escape, unescape
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote

import matplotlib

from estilo import ANCHO, CUERPO, FIJO, Falla
from informe import AFIRMA, HOLGURA, PARA_EL_LECTOR, SEPARA, _capitulos, _estado, _hilo, _medidas, anchos_bajos

COMPLETA = "word/Tesis completa.docx"
APARTE = {"operadores": "Anexo - Operadores", "defensa": "Defensa - Preguntas"}                              # los que no son un capítulo del informe
AVISO = ["Lo armó evoviz con lo que hay en la app, y es un punto de partida: reescríbelo con tus palabras y borra estos comentarios. Antes de trabajar en él, copia el archivo a otra carpeta, porque el de aquí se rehace cada vez que se actualiza."]
FORMULAS = "Las fórmulas de la figura, en LaTeX. Para tenerlas como ecuaciones de Word: Insertar, Ecuación, elige LaTeX, pega una y conviértela."


def nombre(c: dict) -> str:
    """Dónde queda el documento de un capítulo. Sin los signos que un nombre de archivo no admite."""
    s = f"Capítulo {c['numero']} - {c['nombre']}" if c["numero"] else APARTE.get(c["id"], c["nombre"])
    return f"word/{' '.join(re.sub(r'[¿?:/\\|<>*"]', '', s).split())}.docx"


# --------------------------------------------------------------------------------------------------------------------- las piezas del XML

NS = dict(w="http://schemas.openxmlformats.org/wordprocessingml/2006/main", r="http://schemas.openxmlformats.org/officeDocument/2006/relationships",
          wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing", a="http://schemas.openxmlformats.org/drawingml/2006/main", pic="http://schemas.openxmlformats.org/drawingml/2006/picture")
PAQUETE = "http://schemas.openxmlformats.org/package/2006/"


def _xml(raiz: str, dentro: str, **ns) -> str:
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<{raiz} ' + " ".join(f'xmlns{":" * (k != "_")}{k.strip("_")}="{v}"' for k, v in ns.items()) + f">{dentro}</{raiz}>"


def _t(s: str) -> str: return escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", s))                # un signo invisible, pegado de un PDF, bastaría para que Word diga que el archivo está dañado
def _w(raiz: str, dentro: str, *mas: str) -> str: return _xml(f"w:{raiz}", dentro, **{k: NS[k] for k in ("w", *mas)})
def _tw(cm: float) -> int: return round(cm / 2.54 * 1440)                                                      # Word mide las hojas y las tablas en veinteavos de punto
def _emu(cm: float) -> int: return round(cm * 360_000)                                                          # y las figuras, en esto


def _corre(s: str, estilo: str = "", idioma: str = "") -> str:
    """Un trozo de texto."""
    como = (f'<w:rStyle w:val="{estilo}"/>' if estilo else "") + (f'<w:lang w:val="{idioma}"/>' if idioma else "")
    return f'<w:r>{f"<w:rPr>{como}</w:rPr>" if como else ""}<w:t xml:space="preserve">{_t(s)}</w:t></w:r>'


def _parrafo(dentro: str, estilo: str = "", mas: str = "") -> str:
    como = (f'<w:pStyle w:val="{estilo}"/>' if estilo else "") + mas
    return f'<w:p>{f"<w:pPr>{como}</w:pPr>" if como else ""}{dentro}</w:p>'


def _campo(orden: str, valor: str) -> str:
    """Un campo: Word lo cuenta de nuevo cuando se actualiza, y mientras tanto muestra el valor que trae."""
    marca = lambda t: f'<w:r><w:fldChar w:fldCharType="{t}"/></w:r>'                                             # noqa: E731
    return f'{marca("begin")}<w:r><w:instrText xml:space="preserve"> {orden} </w:instrText></w:r>{marca("separate")}{_corre(valor)}{marca("end")}'


# ------------------------------------------------------------------------------------------------------------------------------- los estilos
# Son los de fábrica: en otra plantilla ya existen, y allá mandan los suyos. La letra y el interlineado van en los valores de partida del documento y no en
# «Normal», porque lo que diga «Normal» le gana al estilo de la tabla y las tablas no podrían ir a 9 puntos.

JUNTO = "<w:keepNext/>"                                                                                        # no se separa de lo que sigue; es lo mismo que pone Word al insertar un título de figura
NEGRITA = "<w:b/><w:bCs/>"
HOJA, ALTO, MARGEN = 12240, 15840, 1440                                                                         # carta


def _letra(pt: float) -> str: return f'<w:sz w:val="{round(pt * 2)}"/><w:szCs w:val="{round(pt * 2)}"/>'
def _aire(antes: int, despues: int, linea: int = 240) -> str: return f'<w:spacing w:before="{antes}" w:after="{despues}" w:line="{linea}" w:lineRule="auto"/>'
def _raya(lado: str, grueso: int, color: str = "000000") -> str: return f'<w:{lado} w:val="single" w:sz="{grueso}" w:space="0" w:color="{color}"/>'


def _estilo(id: str, nombre: str, prioridad: int, parrafo: str = "", letra: str = "", tipo: str = "paragraph", base: str = "", mas: str = "") -> str:
    base = base or {"paragraph": "Normal", "character": "DefaultParagraphFont", "table": "TableNormal"}[tipo]; sigue = '<w:next w:val="Normal"/>' if tipo == "paragraph" and prioridad <= 35 else ""
    return (f'<w:style w:type="{tipo}" w:styleId="{id}"><w:name w:val="{nombre}"/><w:basedOn w:val="{base}"/>{sigue}<w:uiPriority w:val="{prioridad}"/>{"<w:qFormat/>" * (prioridad <= 35)}'
            + (f"<w:pPr>{parrafo}</w:pPr>" if parrafo else "") + (f"<w:rPr>{letra}</w:rPr>" if letra else "") + mas + "</w:style>")


ESTILOS = _w("styles", "".join([
    '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:eastAsia="Arial" w:hAnsi="Arial" w:cs="Arial"/>', _letra(11), '<w:lang w:val="es-CL" w:eastAsia="es-CL" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>',
    f'<w:pPrDefault><w:pPr>{_aire(0, 160, 276)}</w:pPr></w:pPrDefault></w:docDefaults>',
    '<w:latentStyles w:defLockedState="0" w:defUIPriority="99" w:defSemiHidden="1" w:defUnhideWhenUsed="1" w:defQFormat="0" w:count="376"/>',
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>',
    '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont"><w:name w:val="Default Paragraph Font"/><w:uiPriority w:val="1"/><w:semiHidden/><w:unhideWhenUsed/></w:style>',
    '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:uiPriority w:val="99"/><w:semiHidden/><w:unhideWhenUsed/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/>'
    '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>',
    '<w:style w:type="numbering" w:default="1" w:styleId="NoList"><w:name w:val="No List"/><w:uiPriority w:val="99"/><w:semiHidden/><w:unhideWhenUsed/></w:style>',
    _estilo("Title", "Title", 10, _aire(0, 360), NEGRITA + _letra(22)),
    _estilo("Heading1", "heading 1", 9, f'{JUNTO}<w:keepLines/><w:pageBreakBefore/>{_aire(0, 200)}<w:outlineLvl w:val="0"/>', NEGRITA + _letra(18)),
    _estilo("Heading2", "heading 2", 9, f'{JUNTO}<w:keepLines/>{_aire(480, 120)}<w:outlineLvl w:val="1"/>', NEGRITA + _letra(14)),
    _estilo("Heading3", "heading 3", 9, f'{JUNTO}<w:keepLines/>{_aire(240, 80)}<w:outlineLvl w:val="2"/>', NEGRITA),
    _estilo("NoSpacing", "No Spacing", 1, _aire(0, 0)),                                                         # para las figuras: con el interlineado del texto Word les deja un hueco encima
    _estilo("Caption", "caption", 35, f"<w:keepLines/>{_aire(120, 200)}", _letra(10)),
    _estilo("ListBullet", "List Bullet", 36, f'<w:numPr><w:numId w:val="1"/></w:numPr>{_aire(0, 100, 276)}'),
    _estilo("FootnoteText", "footnote text", 99, _aire(100, 200), _letra(CUERPO)),                              # la nota de las tablas
    _estilo("Bibliography", "Bibliography", 37, '<w:ind w:left="567" w:hanging="567"/>', "<w:noProof/>"),        # títulos en inglés y apellidos: sin subrayado rojo
    _estilo("Footer", "footer", 99, f'{_aire(0, 0)}<w:jc w:val="center"/>', _letra(CUERPO)),
    _estilo("CommentText", "annotation text", 99, _aire(0, 80), _letra(10)),
    _estilo("CommentReference", "annotation reference", 99, "", _letra(8), "character"),
    _estilo("Strong", "Strong", 22, "", NEGRITA, "character"),
    _estilo("Hyperlink", "Hyperlink", 99, "", '<w:color w:val="0563C1"/><w:u w:val="single"/>', "character"),
    _estilo("PlainTable2", "Plain Table 2", 42, _aire(0, 0), _letra(CUERPO), "table", "",                        # sólo rayas horizontales
            f'<w:tblPr><w:tblStyleRowBandSize w:val="1"/><w:tblBorders>{_raya("top", 8)}{_raya("bottom", 8)}{_raya("insideH", 4, "BFBFBF")}</w:tblBorders><w:tblCellMar><w:top w:w="60" w:type="dxa"/>'
            f'<w:left w:w="{_tw(SEPARA / 2)}" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/><w:right w:w="{_tw(SEPARA / 2)}" w:type="dxa"/></w:tblCellMar></w:tblPr>'
            f'<w:tblStylePr w:type="firstRow"><w:rPr>{NEGRITA}</w:rPr><w:tcPr><w:tcBorders>{_raya("bottom", 6)}</w:tcBorders><w:vAlign w:val="bottom"/></w:tcPr></w:tblStylePr>')]))

# lo que es igual en todos los documentos
FIJOS = {
    "word/styles.xml": ESTILOS,
    "word/settings.xml": _w("settings", '<w:defaultTabStop w:val="708"/><w:characterSpacingControl w:val="doNotCompress"/><w:compat>' + "".join(                                       # 15: sin esto Word lo abre «en modo de compatibilidad»
        f'<w:compatSetting w:name="{k}" w:uri="http://schemas.microsoft.com/office/word" w:val="{v}"/>' for k, v in dict(compatibilityMode=15, overrideTableStyleFontSizeAndJustification=1, enableOpenTypeFeatures=1, doNotFlipMirrorIndents=1, differentiateMultirowTableHeaders=1).items())
        + '</w:compat><w:themeFontLang w:val="es-CL"/>'),
    "word/numbering.xml": _w("numbering", '<w:abstractNum w:abstractNumId="0"><w:nsid w:val="0E702121"/><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:pStyle w:val="ListBullet"/>'
                             '<w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="357" w:hanging="357"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'),
    "word/footer1.xml": _w("ftr", _parrafo(_campo("PAGE", "1"), "Footer"))}
CLASES = {"document": "document.main", "styles": "styles", "settings": "settings", "numbering": "numbering", "comments": "comments", "footer1": "footer"}
CONTENIDO = _xml("Types", '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
                 + "".join(f'<Override PartName="/word/{k}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{v}+xml"/>' for k, v in CLASES.items())
                 + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>', _=PAQUETE + "content-types")


# ------------------------------------------------------------------------------------------------------------------------------- las tablas

@lru_cache(None)
def _helvetica(p: str) -> dict:
    """Lo que mide cada letra, en milésimas del cuerpo. Arial puede no estar en el equipo; Helvetica, que mide lo mismo, viene con matplotlib."""
    s = (Path(matplotlib.get_data_path()) / "fonts" / "afm" / ("phvb8a.afm" if p == "semibold" else "phvr8a.afm")).read_text(encoding="latin-1")
    return {chr(int(c)): int(w) for c, w in re.findall(r"^C (\d+) ; WX (\d+)", s, re.M)}


@lru_cache(None)
def _arial(s: str, p: str) -> float:
    """El ancho de un texto en Arial del cuerpo de las tablas, en cm. Una letra con tilde mide lo mismo que sin ella; un signo que no está en la lista, a lo más 600."""
    m = _helvetica(p); return sum(m.get(c, 600) for c in unicodedata.normalize("NFD", s.replace(FIJO, " ")) if not unicodedata.combining(c)) / 1000 * CUERPO / 72 * 2.54 + HOLGURA


def _tabla(t: dict) -> str:
    """Una tabla de Word de verdad: números a la derecha, encabezado que se repite en cada página, y filas que no se parten ni quedan solas: la primera va con la segunda, y la última con la anterior y con la nota."""
    T = SimpleNamespace(**{"destaca": [], **t}); k = len(T.columnas); n = len(T.filas); pega = {0, n - 2} | ({n - 1} if t.get("nota") else set())
    # medida en Arial, que es más ancha que Barlow: con los anchos que trae tabla.anchos los números se cortan en dos líneas
    separa = max(0.1, min(SEPARA, (ANCHO - sum(_medidas(T, _arial)[0])) / k)); w = [_tw(x + separa) for x in anchos_bajos(T, _arial, ANCHO - separa * k)]
    lado = {"l": "", "r": '<w:jc w:val="right"/>', "c": '<w:jc w:val="center"/>'}
    fila = lambda f, mas="", como="", pegada=True: f'<w:tr><w:trPr><w:cantSplit/>{mas}</w:trPr>' + "".join(                                                        # noqa: E731
        f'<w:tc><w:tcPr><w:tcW w:w="{x}" w:type="dxa"/></w:tcPr>{_parrafo(_corre(" ".join(c.split(chr(10))), como), "", JUNTO * pegada + lado[a])}</w:tc>' for c, x, a in zip(f, w, T.alinea)) + "</w:tr>"
    margen = "" if separa == SEPARA else f'<w:tblCellMar><w:left w:w="{_tw(separa / 2)}" w:type="dxa"/><w:right w:w="{_tw(separa / 2)}" w:type="dxa"/></w:tblCellMar>'
    return (f'<w:tbl><w:tblPr><w:tblStyle w:val="PlainTable2"/><w:tblW w:w="{sum(w)}" w:type="dxa"/><w:tblLayout w:type="fixed"/>{margen}<w:tblLook w:val="0420" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
            f'<w:tblGrid>{"".join(f"""<w:gridCol w:w="{x}"/>""" for x in w)}</w:tblGrid>{fila(T.columnas, "<w:tblHeader/>")}{"".join(fila(f, "", "Strong" if i in T.destaca else "", i in pega) for i, f in enumerate(T.filas))}</w:tbl>')


# --------------------------------------------------------------------------------------------------------------------------- un documento

def _al_margen(e: dict) -> list[list[str]]:
    """Lo que hay que saber de un elemento y no es para el informe: un comentario por asunto, cada uno con sus párrafos."""
    C = [[s]] if (s := _estado(e).strip()) else []
    C += [[t, *e[k]] for k, t in (("no", "No se puede escribir"), ("ojo", "Ojo")) if e.get(k)]
    D = [f"{t}: {v}." for t, v in (("Corridas", e.get("corridas", "")), ("Metodología", e.get("seccion", "")), ("Datos", ", ".join(e.get("datos", [])))) if v]
    if _al_final(e): D.append("Sus números están en una tabla, al final del capítulo.")
    if D: C.append(["De dónde sale", *D])
    if F := re.findall(r"\\begin\{equation\}\n(.*?)\n\s*\\label", e.get("latex", ""), re.S): C.append([FORMULAS, *(f.strip().replace(r"\dfrac", r"\frac") for f in F)])
    return C


def _al_final(e: dict) -> bool: return bool(e["tipo"] != "tabla" and e.get("figura") and e.get("tabla"))       # la tabla con los números de una figura


class Documento:
    """Lo que se va juntando: el cuerpo, los comentarios, y las figuras y enlaces que usa."""

    def __init__(self, informe: Path):
        self.informe, self.cuerpo, self.notas, self.lazos, self.fotos = informe, [], [], {}, {}
        for k, f in (("styles",) * 2, ("settings",) * 2, ("numbering",) * 2, ("comments",) * 2, ("footer", "footer1")): self.lazo(k, f"{f}.xml")

    def lazo(self, tipo: str, destino: str) -> str: return f"rId{self.lazos.setdefault((tipo, destino), len(self.lazos) + 1)}"
    def pon(self, texto: str, estilo: str = "", mas: str = ""): self.cuerpo.append(_parrafo(texto, estilo, mas))

    def titulo(self, s: str, estilo: str, *notas: list[str]):
        """Un título con sus comentarios al margen."""
        ids = range(len(self.notas), len(self.notas) + len(notas)); self.notas += notas
        self.pon("".join(f'<w:commentRangeStart w:id="{i}"/>' for i in ids) + _corre(s)
                 + "".join(f'<w:commentRangeEnd w:id="{i}"/><w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:commentReference w:id="{i}"/></w:r>' for i in ids), estilo)

    def texto(self, s: str, idioma: str = "", aire: int = 0):
        """Párrafos y listas, separados por una línea en blanco. `aire`: el que se deja antes del primero."""
        for i, q in enumerate(s.split("\n\n") if s else []):
            for x in q.split("\n") if q.startswith("- ") else [q]: self.pon(_corre(x.removeprefix("- "), "", idioma), "ListBullet" if q.startswith("- ") else "", f'<w:spacing w:before="{aire}"/>' if aire and not i else "")

    def pie(self, e: dict, mas: str = ""):
        """«Figura 6.4. …». El 4 es un campo que Word cuenta de nuevo en cada capítulo (\\s 1) y ya trae el número de la app. Lo que en la app no lleva número, aquí tampoco."""
        clase = "Tabla" if e["tipo"] == "tabla" else "Figura"; cap, _, n = e["numero"].rpartition("."); P = e.get("pie", "").split("\n\n")
        self.pon((_corre(f"{clase} {cap}.") + _campo(rf"SEQ {clase} \* ARABIC \s 1", n) + _corre(f". {P[0]}".rstrip()) if n else _corre(P[0])), "Caption", mas)
        for q in P[1:]: self.pon(_corre(q), "Caption", mas)

    def figura(self, e: dict):
        f = e["figura"]; foto = self.fotos.setdefault(f["huella"], e["archivos"]["png"]); rid = self.lazo("image", f"media/{Path(foto).name}")         # la misma figura en dos elementos va una sola vez
        n, medida = len(self.cuerpo), f'cx="{_emu(ANCHO)}" cy="{_emu(ANCHO * f["alto"] / f["ancho"])}"'
        self.pon(f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent {medida}/><wp:docPr id="{n + 1}" name="{e["id"]}" descr="{_t(e["corto"] + ". " + e["respuesta"])}"/>'
                 '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr><a:graphic><a:graphicData uri="' + NS["pic"] + f'"><pic:pic><pic:nvPicPr><pic:cNvPr id="{n + 1}" name="{Path(foto).name}"/><pic:cNvPicPr/></pic:nvPicPr>'
                 f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext {medida}/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>',
                 "NoSpacing", JUNTO if e.get("pie") else "")

    def tabla(self, t: dict):
        self.cuerpo.append(_tabla(t))
        if t.get("nota"): self.pon(_corre(t["nota"]), "FootnoteText")

    def elemento(self, e: dict):
        self.titulo(e["titulo"], "Heading2", *_al_margen(e)); self.texto(e["respuesta"]); suya = e["tipo"] == "tabla"
        if e.get("figura"): self.figura(e)
        if e.get("pie") and not suya: self.pie(e)                                                                # el de una figura va abajo; el de una tabla, arriba
        if e.get("tabla") and not _al_final(e):
            if suya: self.pie(e, JUNTO)
            self.tabla(e["tabla"])
        for b in e.get("bloques", []): self.titulo(b["titulo"], "Heading3"); self.texto(b["texto"], "en-US" if b["titulo"] in ("Abstract", "Keywords") else "")
        if e.get("si"): self.titulo(AFIRMA, "Heading3"); self.texto("\n".join(f"- {x}" for x in e["si"]))

    def capitulo(self, c: dict, E: list[dict], *notas: list[str]):
        """Un capítulo. De «El hilo del capítulo» va en el cuerpo lo que es para el lector: cómo empieza y cómo termina. Lo que es para quien escribe (el orden, a quién citar, qué declarar) queda al margen del título."""
        hilo, H = _hilo(E); guia = [[t, *re.sub(r"^- ", "", s, flags=re.M).replace("\n\n", "\n").split("\n")] for t, s in H.items() if t not in PARA_EL_LECTOR]
        self.titulo(f"{c['numero']}. {c['nombre']}" if c["numero"] else f"{'Anexo. ' * (c['id'] == 'operadores')}{c['nombre']}", "Heading1", *notas,
                    [hilo.get("titulo", "De qué trata"), c["detalle"], *([hilo["respuesta"]] if hilo else [])], *guia, *(_al_margen(hilo) if hilo else []))
        empieza, ordenado, termina = (H.get(t, "") for t in PARA_EL_LECTOR); self.texto(empieza)
        for e in E:
            if e is not hilo: self.elemento(e)
        if ordenado: self.titulo(PARA_EL_LECTOR[1], "Heading2"); self.texto(ordenado)
        if termina: self.texto(termina, aire=480)
        if T := [e for e in E if _al_final(e)]: self.titulo("Los números de cada figura", "Heading2")
        for e in T: self.titulo(e["titulo"], "Heading3"); self.tabla(e["tabla"])

    def citadas(self, R: list[dict], guia: str = "") -> list[dict]:
        """Las que cita el cuerpo y las que `guia` pide citar; lo que dicen los comentarios no cuenta. En los textos se escribe «Thierens (2005)» o, dentro de un paréntesis, «Thierens, 2005»."""
        s = "\n".join([unescape(re.sub(r"<[^>]+>", "", "".join(self.cuerpo).replace("</w:p>", "\n"))), guia]).replace(FIJO, " ")
        return [r for r in R if any(re.search(rf"(?<!\w){re.escape(x)}", s) for x in (r["corta"], re.sub(r"\s*\((\w+)\)$", r", \1", r["corta"])))]

    def referencias(self, R: list[dict]):
        for r in R:
            u = r.get("enlace", ""); d = quote(u, safe="%:/?#@!$&'()*+,;=~")                                     # con un espacio o un «<» en la dirección, Word también da el archivo por dañado
            self.pon(_corre(r["texto"]) + (f'{_corre(" ")}<w:hyperlink r:id="{self.lazo("hyperlink", d)}">{_corre(u, "Hyperlink")}</w:hyperlink>' if u else ""), "Bibliography")

    def archivo(self, titulo: str) -> bytes:
        """El .docx. Las figuras se leen de a una y van tal cual, sin comprimir otra vez."""
        if self.cuerpo[-1].startswith("<w:tbl>"): self.cuerpo.append(_parrafo(""))                              # Word pide un párrafo después de una tabla
        nota = lambda P: "".join(_parrafo(('<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:annotationRef/></w:r>' if i == 0 else "") + _corre(s, "Strong" if i == 0 and len(P) > 1 else ""), "CommentText") for i, s in enumerate(P))      # noqa: E731
        izq = (HOJA - _tw(ANCHO)) // 2
        F = {"[Content_Types].xml": CONTENIDO,
             "_rels/.rels": _xml("Relationships", f'<Relationship Id="rId1" Type="{NS["r"]}/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="{PAQUETE}relationships/metadata/core-properties" Target="docProps/core.xml"/>', _=PAQUETE + "relationships"),
             "docProps/core.xml": _xml("cp:coreProperties", f"<dc:title>{_t(titulo)}</dc:title><dc:creator>evoviz</dc:creator><dc:language>es-CL</dc:language>", cp=PAQUETE + "metadata/core-properties", dc="http://purl.org/dc/elements/1.1/"),
             "word/document.xml": _w("document", f'<w:body>{"".join(self.cuerpo)}<w:sectPr><w:footerReference w:type="default" r:id="{self.lazo("footer", "footer1.xml")}"/><w:pgSz w:w="{HOJA}" w:h="{ALTO}"/>'
                                     f'<w:pgMar w:top="{MARGEN}" w:right="{HOJA - _tw(ANCHO) - izq}" w:bottom="{MARGEN}" w:left="{izq}" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body>', "r", "wp", "a", "pic"),
             "word/_rels/document.xml.rels": _xml("Relationships", "".join(f'<Relationship Id="rId{i}" Type="{NS["r"]}/{t}" Target="{_t(d)}"{" TargetMode=" + chr(34) + "External" + chr(34) if t == "hyperlink" else ""}/>' for (t, d), i in self.lazos.items()), _=PAQUETE + "relationships"),
             "word/comments.xml": _w("comments", "".join(f'<w:comment w:id="{i}" w:author="evoviz" w:initials="ev">{nota(P)}</w:comment>' for i, P in enumerate(self.notas))), **FIJOS}
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            def guarda(ruta, dentro, como):
                i = zipfile.ZipInfo(ruta, (1980, 1, 1, 0, 0, 0)); i.compress_type, i.create_system, i.external_attr = como, 0, 0; z.writestr(i, dentro)
            for ruta, s in F.items(): guarda(ruta, s.encode(), zipfile.ZIP_DEFLATED)
            for foto in self.fotos.values():
                if not (self.informe / foto).is_file(): raise Falla(f"falta {foto}: corre construye.py sin --solo")
                guarda(f"word/media/{Path(foto).name}", (self.informe / foto).read_bytes(), zipfile.ZIP_STORED)
        return b.getvalue()


def documentos(J: dict, informe: Path) -> dict[str, bytes]:
    """{ruta dentro de informe_tesis: contenido}: un documento por capítulo y «Tesis completa», que no lleva las preguntas de defensa."""
    sale, todo = {}, Documento(informe); todo.titulo(J["titulo"], "Title", AVISO)
    for f in J["frases"]: todo.texto(f)
    for c, E in _capitulos(J):
        d = Documento(informe); d.capitulo(c, E, AVISO)
        if R := d.citadas(J["referencias"], "\n".join(_hilo(E)[1].values())): d.titulo("Referencias", "Heading2"); d.referencias(R)
        sale[nombre(c)] = d.archivo(c["nombre"])
        if c["id"] != "defensa": todo.capitulo(c, E)
    if J["glosario"]: todo.titulo("Glosario", "Heading1")
    for g in J["glosario"]: todo.pon(_corre(g["termino"], "Strong") + _corre(f". {g['definicion']}"))
    if J["referencias"]:
        si = todo.citadas(J["referencias"]); solas = [r["corta"] for r in J["referencias"] if r not in si]
        todo.titulo("Referencias", "Heading1", *([["Están todas las de la app. El texto de este documento no cita " + "; ".join(solas) + "."]] if solas else [])); todo.referencias(J["referencias"])
    return sale | {COMPLETA: todo.archivo(J["titulo"])}
