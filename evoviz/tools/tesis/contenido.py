"""Lee lo que se escribe a mano en evoviz/tesis: los elementos (contenido/<capitulo>/<id>.md), capitulos.json, calendario.json, el glosario y las
referencias. No juzga el contenido (eso es de revisa.py): sólo dice qué línea no se entiende. Contrato: evoviz/docs/tesis.md, puntos 3 y 4.
"""
from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from estilo import AJUSTES, FIJO, ROBOTS, TESIS, Falla, error_json, ver_ruta

TIPOS = ("figura", "tabla", "diagrama", "formula", "texto", "operador", "pregunta")
ESTADOS = ("listo", "en_curso", "falta", "borrador")
CAMPOS = ("id tipo orden titulo corto respuesta estado llega figura tabla grafico corridas seccion datos etiquetas relacionados ver a_mano").split()
OBLIGA = ("id", "tipo", "orden", "titulo", "corto", "respuesta", "estado")
BLOQUES = ("Pie", "Qué muestra", "Cómo se hizo", "Se puede escribir", "No se puede escribir", "Ojo", "LaTeX")
ESTADOS_CALENDARIO = ("corriendo", "en_cola", "listo", "plan")


@dataclass
class Aviso:
    """Algo que arreglar. nivel: grave (no se reemplaza tesis.json), falla (la revisión no da LISTO) o aviso (para saberlo)."""
    nivel: str; donde: str; que: str
    def __str__(self): return f"{self.donde}: {self.que}" if self.donde else self.que


@dataclass
class Parte:
    tipo: str; texto: str; linea: int             # tipo: p (párrafo), li (punto de una lista), f (fórmula)


@dataclass
class Bloque:
    titulo: str; linea: int; partes: list[Parte] = field(default_factory=list)


@dataclass
class Elemento:
    ruta: Path
    capitulo: str
    campos: dict = field(default_factory=dict)
    lineas: dict = field(default_factory=dict)
    bloques: list[Bloque] = field(default_factory=list)

    @property
    def id(self) -> str: return self.campos.get("id", self.ruta.stem)
    def __getattr__(self, k):
        if k in CAMPOS: return self.campos.get(k, "")
        raise AttributeError(k)
    def lista(self, k: str) -> list[str]: return [x.strip() for x in self.campos.get(k, "").split(",") if x.strip()]
    def donde(self, k: str | int | None = None) -> str: return ver_ruta(self.ruta, k if isinstance(k, int) else self.lineas.get(k, 1))
    def bloque(self, titulo: str) -> Bloque | None: return next((b for b in self.bloques if b.titulo == titulo), None)


def _parecido(x: str, opciones) -> str:
    c = difflib.get_close_matches(x, opciones, 1, 0.55)
    return f"; ¿quisiste decir «{c[0]}»?" if c else f"; pueden ser: {', '.join(opciones)}"


def _partes(lineas: list[tuple[int, str]]) -> list[Parte]:
    """Párrafos (separados por una línea en blanco) y listas con «- »."""
    sale: list[Parte] = []; abierta = False
    for n, l in lineas:
        s = l.strip()
        if not s: abierta = False; continue
        if s.startswith("- "): sale.append(Parte("li", s[2:].strip(), n)); abierta = True
        elif abierta: sale[-1].texto += " " + s
        else: sale.append(Parte("p", s, n)); abierta = True
    return sale


def _formulas(lineas: list[tuple[int, str]]) -> list[Parte]:
    """El bloque LaTeX: líneas de texto, que explican, y líneas entre $$, que son la fórmula."""
    sale: list[Parte] = []; abierta = False
    for n, l in lineas:
        s = l.strip()
        if not s: abierta = False; continue
        if s.startswith("$$"):
            if not (s.endswith("$$") and len(s) > 4): raise Falla(f"{n}|la fórmula tiene que ir en una sola línea, entre $$ y $$")
            sale.append(Parte("f", s[2:-2].strip(), n)); abierta = False
        elif abierta: sale[-1].texto += " " + s
        else: sale.append(Parte("p", s, n)); abierta = True
    return sale


def lee_elemento(ruta: Path) -> tuple[Elemento, list[Aviso]]:
    e, A = Elemento(ruta, ruta.parent.name), []
    grave = lambda n, q: A.append(Aviso("grave", ver_ruta(ruta, n), q))                                      # noqa: E731
    L = ruta.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    fin = next((i for i, l in enumerate(L[1:], 1) if l.strip() == "---"), None)
    if L[0].strip() != "---" or fin is None: grave(1, "tiene que empezar con los campos entre dos líneas «---»"); return e, A
    ultimo = None
    for i, l in enumerate(L[1:fin], 2):
        if not l.strip() or l.startswith("#"): continue
        if l[0] in " \t" and ultimo: e.campos[ultimo] = f"{e.campos[ultimo]} {l.strip()}".strip(); continue   # sigue en la línea de abajo, con sangría
        k, dos, v = l.partition(":"); k = k.strip()
        if not dos: grave(i, f"no se entiende «{l.strip()[:50]}»: cada campo va como «nombre: valor»"); continue
        if k not in CAMPOS: grave(i, f"no hay un campo «{k}»{_parecido(k, CAMPOS)}"); continue
        if k in e.campos: grave(i, f"el campo «{k}» está dos veces"); continue
        e.campos[k], e.lineas[k] = v.strip(), i; ultimo = k
    for k in OBLIGA:
        if not e.campos.get(k): grave(e.lineas.get(k, 1), f"falta el campo «{k}»")
    if e.campos.get("id") and e.campos["id"] != ruta.stem: grave(e.lineas["id"], f"el id «{e.campos['id']}» y el nombre del archivo «{ruta.stem}.md» tienen que ser iguales")
    if e.tipo and e.tipo not in TIPOS: grave(e.lineas["tipo"], f"no hay un tipo «{e.tipo}»{_parecido(e.tipo, TIPOS)}")
    if e.estado and e.estado not in ESTADOS: grave(e.lineas["estado"], f"no hay un estado «{e.estado}»{_parecido(e.estado, ESTADOS)}")
    if e.orden and not re.fullmatch(r"\d+(\.\d+)?", e.orden): grave(e.lineas["orden"], f"orden: tiene que ser un número y dice «{e.orden}»")
    bloque, crudo = None, []

    def cierra():
        if bloque is None: return
        try: bloque.partes = (_formulas if bloque.titulo == "LaTeX" else _partes)(crudo)
        except Falla as x: n, _, q = str(x).partition("|"); grave(int(n), q)
        e.bloques.append(bloque)
    for i, l in enumerate(L[fin + 1:], fin + 2):
        if l.startswith("## "):
            cierra(); t = l[3:].strip(); bloque, crudo = Bloque(t, i), []
            if any(b.titulo == t for b in e.bloques): grave(i, f"el bloque «{t}» está dos veces")
            c = difflib.get_close_matches(t.lower(), [b.lower() for b in BLOQUES], 1, 0.8)
            if t not in BLOQUES and c: grave(i, f"el bloque «{t}» se escribe «{next(b for b in BLOQUES if b.lower() == c[0])}»")
        elif bloque is None:
            if l.strip(): grave(i, f"texto fuera de un bloque: «{l.strip()[:50]}». Cada bloque empieza con «## Pie», «## Qué muestra», …")
        else: crudo.append((i, l))
    cierra()
    return e, A


def lee_elementos() -> tuple[list[Elemento], list[Aviso]]:
    E, A, visto = [], [], {}
    for f in sorted((TESIS / "contenido").glob("*/*.md")):
        if f.name.startswith("_"): continue                                       # un borrador que todavía no se quiere mostrar
        try: e, a = lee_elemento(f)
        except UnicodeDecodeError: A.append(Aviso("grave", ver_ruta(f), "el archivo no está en UTF-8")); continue
        A += a
        if e.id in visto: A.append(Aviso("grave", e.donde("id"), f"el id «{e.id}» ya lo usa {ver_ruta(visto[e.id])}")); continue
        visto[e.id] = f; E.append(e)
    return E, A


# --------------------------------------------------------------------------------------------------------------- el texto, con sus números

CLAVE = re.compile(r"\{\{\s*([^{}|]+?)\s*(?:\|\s*(\w+)\s*)?\}\}")
SUELTO = re.compile(r"(?<![\w.,])[−-]?\d+(?:[.,]\d+)*(?![\w])")                    # «50», «0.02», «1.000»; no el 2 de Walker2d
_SIN_CAMBIO = re.compile(r"(?:secci[oó]n(?:es)?|MuJoCo|Python|versi[oó]n|tabla|cap[ií]tulo)\s$", re.I)


def numeros_a_mano(s: str) -> set:
    """«10, 0.02, −65» → los números, sin signo."""
    return {m.group(0).lstrip("−-") for m in SUELTO.finditer(s)}


def escribe(texto: str, N, refs: dict | None = None) -> str:
    """Cambia cada {{clave}} por su número y cada {{ref.clave}} por la cita, y pone el separador decimal que diga ajustes.json."""
    def uno(m):
        k, forma = m.group(1), m.group(2) or ""
        if k.startswith("ref."):
            if not refs or k[4:] not in refs: raise Falla(f"no está la referencia «{k[4:]}» en referencias.json")
            c = refs[k[4:]]["corta"]; antes = texto[:m.start()]                          # dentro de un paréntesis el año va con coma: «(Stanley y Miikkulainen, 2002)»
            return re.sub(r"\s*\((\d{4}[a-z]?)\)$", r", \1", c) if antes.count("(") > antes.count(")") else c
        return format(N[k], forma)

    def coma(m):
        s = m.group(0)
        return s if _SIN_CAMBIO.search(texto2[:m.start()]) or s.count(".") != 1 else s.replace(".", ",")
    if AJUSTES["decimal"] == ",":                                                  # los números escritos a mano llevan punto en el .md; los del banco ya salen bien
        trozos, i = [], 0
        for m in CLAVE.finditer(texto):
            texto2 = texto[i:m.start()]; trozos += [SUELTO.sub(coma, texto2), uno(m)]; i = m.end()
        texto2 = texto[i:]
        return "".join([*trozos, SUELTO.sub(coma, texto2)])
    return CLAVE.sub(uno, texto)


_EN_FORMULA = re.compile(r"\{\{\s*([a-z0-9_]+(?:\.[a-z0-9_]+)+)\s*(?:\|\s*v\s*)?\}\}")               # con un punto en la clave: así no se confunde con las llaves de LaTeX


def escribe_formula(f: str, N) -> str:
    """Una fórmula con sus números: {{ap.beta}} queda como 0.8, sin unidad. Con coma decimal, 0.5 pasa a 0{,}5, que es como LaTeX la escribe pegada."""
    if AJUSTES["decimal"] == ",": f = re.sub(r"(?<=\d)\.(?=\d)", "{,}", f)
    return _EN_FORMULA.sub(lambda m: format(N[m.group(1)], "v").replace(",", "{,}").replace(FIJO, r"\,").replace("−", "-"), f)


def une(partes: list[Parte]) -> str:
    """Un bloque como texto: párrafos separados por una línea en blanco; los puntos de una lista van seguidos, cada uno con «- »."""
    s = ""
    for i, p in enumerate(partes): s += ("" if not i else "\n" if p.tipo == "li" and partes[i - 1].tipo == "li" else "\n\n") + ("- " if p.tipo == "li" else "") + p.texto
    return s


METODOLOGIAS = {"": "docs/metodologia-aos.md", "fenotipo": "docs/metodologia-fenotipo.md"}


def secciones(s: str) -> tuple[str, list[str]]:
    """El campo «seccion»: «35.2, 58.3» son de docs/metodologia-aos.md; «fenotipo 2 y 12», de docs/metodologia-fenotipo.md. (archivo, [números])."""
    m = re.match(r"([a-záéíóú]+)[,:]?\s+(.*)", s, re.S)
    if m and m.group(1) not in METODOLOGIAS: raise Falla(f"«{m.group(1)}»: el campo «seccion» lleva los números de las secciones, y «fenotipo» adelante si son de esa metodología")
    return METODOLOGIAS[m.group(1) if m else ""], [x for x in re.split(r",\s*|\s+y\s+", m.group(2) if m else s) if x]


def seccion_larga(s: str) -> str:
    """«35.2, 58.3» → «secciones 35.2 y 58.3 de metodologia-aos.md»."""
    if not s: return ""
    f, L = secciones(s)
    return f"{'sección' if len(L) == 1 else 'secciones'} {', '.join(L[:-1])}{' y ' if len(L) > 1 else ''}{L[-1]} de {f.partition('/')[2]}"


# --------------------------------------------------------------------------------------------------- capítulos, calendario, glosario, referencias

def _json(nombre: str, A: list[Aviso], falta):
    f = TESIS / nombre
    if not f.exists(): A.append(Aviso("grave", ver_ruta(f), "falta este archivo")); return falta
    try: return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e: A.append(Aviso("grave", ver_ruta(f, e.lineno), f"no se entiende: {error_json(e)}")); return falta


def _linea(nombre: str, busca: str) -> str:
    """La línea de un archivo donde aparece un texto: para que el mensaje lleve hasta ahí."""
    f = TESIS / nombre
    n = next((i for i, l in enumerate(f.read_text(encoding="utf-8").split("\n"), 1) if busca in l), 1) if f.exists() else 1
    return ver_ruta(f, n)


@dataclass
class Marco:
    """Todo lo que no es un elemento."""
    titulo: str; frases: list; principal: str; capitulos: list; calendario: list; glosario: list; referencias: dict; a_mano: set = field(default_factory=set)
    def previstos(self) -> dict: return {i: c["id"] for c in self.capitulos for i in c.get("previstos", [])}
    def capitulo(self, id: str): return next((c for c in self.capitulos if c["id"] == id), None)


def lee_marco() -> tuple[Marco, list[Aviso]]:
    A: list[Aviso] = []
    C = _json("capitulos.json", A, {})
    caps, n = C.get("capitulos", []), 0
    for c in caps:
        for k in ("id", "nombre", "detalle", "grupo"):
            if not c.get(k): A.append(Aviso("grave", _linea("capitulos.json", f'"{c.get("id", "")}"'), f"al capítulo «{c.get('id', '?')}» le falta «{k}»"))
        if c.get("grupo") not in ("informe", "apoyo"): A.append(Aviso("grave", _linea("capitulos.json", f'"{c.get("id", "")}"'), "grupo: tiene que ser «informe» o «apoyo»"))
        n += c.get("grupo") == "informe"; c["numero"] = str(n) if c.get("grupo") == "informe" else ""
    cal = _json("calendario.json", A, [])
    for q in cal:
        if q.get("estado") not in ESTADOS_CALENDARIO: A.append(Aviso("grave", _linea("calendario.json", q.get("que", "")), f"estado «{q.get('estado')}»{_parecido(str(q.get('estado')), ESTADOS_CALENDARIO)}"))
        for k in ("que", "cuando"):
            if not q.get(k): A.append(Aviso("grave", _linea("calendario.json", q.get("que", "")), f"falta «{k}»"))
    return Marco(C.get("titulo", ""), C.get("frases", []), C.get("principal", ""), caps, cal, _glosario(A), _referencias(A), numeros_a_mano(C.get("a_mano", ""))), A


def _glosario(A) -> list:
    """glosario.md: «## término», su definición en párrafos y, si se quiere, una línea «elementos: id, id»."""
    f = TESIS / "glosario.md"; sale = []
    if not f.exists(): return sale
    for i, l in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
        s = l.strip()
        if s.startswith("## "): sale.append(dict(termino=s[3:].strip(), definicion="", elementos=[], linea=i)); hueco = False
        elif not sale: continue                                                    # lo que va antes del primer término es para quien lo edita
        elif not s: hueco = bool(sale[-1]["definicion"])
        elif s.startswith("elementos:"): sale[-1]["elementos"] = [x.strip() for x in s[10:].split(",") if x.strip()]
        else: d = sale[-1]; d["definicion"] += ("\n\n" if hueco else " " if d["definicion"] else "") + s; hueco = False
    for g in sale:
        if not g["definicion"]: A.append(Aviso("grave", ver_ruta(f, g["linea"]), f"«{g['termino']}» no tiene definición"))
    return sorted(sale, key=lambda g: _sin_tildes(g["termino"]))


def _sin_tildes(s: str) -> str: return s.lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))


def _referencias(A) -> dict:
    """referencias.json dice qué es y para qué sirve cada una; referencias.bib trae la entrada para LaTeX. Se juntan por la clave."""
    R = _json("referencias.json", A, {}); f = TESIS / "referencias.bib"; bib, texto = {}, f.read_text(encoding="utf-8") if f.exists() else ""
    for m in re.finditer(r"@\w+\{\s*([^,\s]+)\s*,", texto):
        n, i = 0, m.start() + texto[m.start():].index("{")
        for j in range(i, len(texto)):
            n += (texto[j] == "{") - (texto[j] == "}")
            if n == 0: bib[m.group(1)] = texto[m.start():j + 1]; break
        else: A.append(Aviso("grave", ver_ruta(f, texto[:m.start()].count("\n") + 1), f"la entrada «{m.group(1)}» no se cierra: falta una llave"))
    for k, r in R.items():
        for c in ("corta", "texto", "para_que"):
            if not r.get(c): A.append(Aviso("grave", _linea("referencias.json", f'"{k}"'), f"a la referencia «{k}» le falta «{c}»"))
        if k not in bib: A.append(Aviso("falla", _linea("referencias.json", f'"{k}"'), f"«{k}» no está en referencias.bib"))
        r["bib"] = bib.get(k, "")
    for k in bib.keys() - R.keys(): A.append(Aviso("falla", ver_ruta(f, texto[:texto.index(k)].count("\n") + 1), f"«{k}» está en referencias.bib y no en referencias.json"))
    return R


# --------------------------------------------------------------------------------------------------------------------------- el enlace «ver»

def lee_ver(s: str) -> dict:
    """«explicar hopper 5 | Ver los robots» → {"tipo": "explicar", "robot": "hopper", "pregunta": 5, "texto": "Ver los robots"}."""
    if not s: return {}
    orden, _, texto = s.partition("|"); p = orden.split(); v = {"tipo": p[0] if p else ""}
    robot = lambda r: r if r in ROBOTS else _mal(f"no hay un robot «{r}»; son {', '.join(ROBOTS)}")          # noqa: E731
    ent = lambda x, que, de: int(x) if x.isdigit() and int(x) in de else _mal(f"{que}: tiene que ser {' o '.join(map(str, de))} y dice «{x}»")   # noqa: E731
    if v["tipo"] == "explicar" and len(p) == 3: v |= dict(robot=robot(p[1]), pregunta=ent(p[2], "pregunta", range(1, 6)))
    elif v["tipo"] == "casilla" and len(p) in (5, 6):
        v |= dict(camino=ent(p[1], "camino", (1, 2)), fase=ent(p[2], "fase", (0, 1, 2)), caso=ent(p[3], "caso", (1, 2, 3)), robot=robot(p[4]))
        if len(p) == 6 and v["caso"] != 3: _mal("la mezcla sólo se dice en el caso 3")
        if v["caso"] == 3: v["mezcla"] = ent(p[5], "mezcla", range(6)) if len(p) == 6 else 0                # 0: las cinco juntas
    elif v["tipo"] == "carpeta" and len(p) == 4: v |= dict(carpeta=p[1], env=p[2], brazos=[b for b in p[3].split(",") if b])
    else: _mal(f"«{orden.strip()}» no se entiende; puede ser «explicar <robot> <pregunta>», «casilla <camino> <fase> <caso> <robot> [mezcla]» o «carpeta <ruta> <entorno> <brazo,brazo>»")
    v["texto"] = texto.strip() or "Ver los robots"
    return v


def _mal(q: str): raise Falla(q)
