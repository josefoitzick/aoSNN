"""Lo que se lleva al informe, en ../informe_tesis: tablas en cuatro formatos, los textos de cada capítulo y todo junto en una página (todo.html).
Todo sale de tesis.json, así que dice exactamente lo mismo que la app. Contrato: evoviz/docs/tesis.md, punto 3.
"""
from __future__ import annotations

import csv
import html
import io
import re
from functools import lru_cache

from estilo import ANCHO, CUERPO, FIJO, FUENTES, PAPEL as P, ancho_texto

# ------------------------------------------------------------------------------------------------------------------------- tablas

SEPARA = 0.36                                   # cm entre dos columnas
HOLGURA = 0.05                                  # cm de más por columna: el navegador y LaTeX no miden la letra exactamente igual


def _barlow(c: str, p: str) -> float: return ancho_texto(c, CUERPO, p) + HOLGURA


def _medidas(t, mide=_barlow) -> tuple[list, list, list]:
    """De cada columna, en cm: la palabra más larga (menos que eso no puede medir), la celda más larga y el título entero."""
    celdas = [[(f[j], "semibold" if i in t.destaca else "normal") for i, f in enumerate(t.filas)] for j in range(len(t.columnas))]
    palabra = [max(mide(w, p) for c, p in [*C, (h, "semibold")] for w in re.split(r"[ \n]", c)) for C, h in zip(celdas, t.columnas)]
    return palabra, [max([m, *(mide(c, p) for c, p in C)]) for m, C in zip(palabra, celdas)], [mide(h, "semibold") for h in t.columnas]


def _reparte(menos: list, mas: list, hay: float) -> list:
    """Anchos entre menos y mas que suman lo que hay: nadie baja de su palabra más larga, y las columnas anchas son las que ceden."""
    if sum(mas) <= hay: return list(mas)
    lo, hi = 0.0, max(mas)
    for _ in range(40):
        c = (lo + hi) / 2; lo, hi = (c, hi) if sum(min(b, max(a, c)) for a, b in zip(menos, mas)) <= hay else (lo, c)
    return [min(b, max(a, lo)) for a, b in zip(menos, mas)]


def anchos(t, mide=_barlow, libre: float = 0) -> list[float]:
    """Cuánto mide cada columna, en cm, para que la tabla quepa en 16. Primero cortan línea los títulos, después el texto y sólo al final los números.
    mide y libre (los cm que quedan para las letras) cambian con quien la dibuja: word.py usa Arial y deja margen también en los bordes."""
    palabra, celda, titulo = _medidas(t, mide); libre = libre or ANCHO - SEPARA * (len(celda) - 1); entera = [max(a, b) for a, b in zip(celda, titulo)]
    if sum(entera) <= libre: return [round(x, 2) for x in entera]
    menos = [p if a == "l" else c for p, c, a in zip(palabra, celda, t.alinea)]
    return [round(x, 2) for x in _reparte(menos if sum(menos) <= libre else palabra, celda, libre)]


def anchos_bajos(t, mide, libre: float) -> list[float]:
    """Los de anchos(), pero para que la tabla salga lo más baja posible: una columna le pasa centímetros a otra mientras eso ahorre renglones. Con los de anchos()
    las columnas que cortan línea quedan iguales, y el texto largo sale en una tira al lado de otra casi vacía. Los usan word.py y overleaf.py."""
    w = anchos(t, mide, libre); palabra, celda, titulo = _medidas(t, mide)
    if sum(map(max, celda, titulo)) <= libre: return w
    piso = [p if a == "l" else c for p, c, a in zip(palabra, celda, t.alinea)]; piso = piso if sum(piso) <= libre else palabra
    F = [(t.columnas, "semibold"), *((f, "semibold" if i in t.destaca else "normal") for i, f in enumerate(t.filas))]

    def renglones(s: str, p: str, x: float) -> int:
        n, va = 1, ""
        for q in re.split(r"[ \n]+", s):
            if va and mide(f"{va} {q}", p) > x: n, va = n + 1, q
            else: va = f"{va} {q}".strip()
        return n

    @lru_cache(None)
    def columna(j: int, x: float) -> list[int]: return [renglones(f[j], p, x) for f, p in F]

    def alto(w: list) -> float: L = [columna(j, x) for j, x in enumerate(w)]; return sum(map(max, *L)) + 0.01 * sum(map(sum, L))
    while True:
        otros = [[round(x - s if k == i else x + s if k == j else x, 2) for k, x in enumerate(w)] for i in range(len(w)) for j in range(len(w)) if i != j for s in (0.2, 0.5, 1, 2, 3) if w[i] - s >= piso[i]]
        mejor = min(otros, key=alto, default=w)
        if alto(mejor) >= alto(w): return w
        w = mejor


def sobra(t) -> float:
    """Cuántos cm le sobran a la tabla aunque cada celda se corte en todas las palabras que se pueda. 0 si cabe."""
    return max(0.0, sum(_medidas(t)[0]) + SEPARA * (len(t.columnas) - 1) - ANCHO)


def _cabe(t) -> bool:
    _, celda, titulo = _medidas(t); return sum(max(a, b) for a, b in zip(celda, titulo)) + SEPARA * (len(celda) - 1) <= ANCHO


GUION = re.compile(r"[^\s()\[\]]*\w-\w[^\s()\[\]]*")                          # «Q-learning»: una palabra con guion no se corta


_TEX = {"&": r"\&", "%": r"\%", "#": r"\#", "_": r"\_", "$": r"\$", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "\\": r"\textbackslash{}", FIJO: "~",
        "×": r"$\times$", "−": "$-$", "≥": r"$\geq$", "≤": r"$\leq$", "≈": r"$\approx$", "→": r"$\rightarrow$", "←": r"$\leftarrow$", "±": r"$\pm$", "°": r"$^{\circ}$", "²": "$^2$", "³": "$^3$", "½": "$1/2$",
        "∞": r"$\infty$", "Δ": r"$\Delta$", "α": r"$\alpha$", "β": r"$\beta$", "γ": r"$\gamma$", "δ": r"$\delta$", "ε": r"$\varepsilon$", "θ": r"$\theta$", "λ": r"$\lambda$", "μ": r"$\mu$", "π": r"$\pi$", "σ": r"$\sigma$", "τ": r"$\tau$"}


def tex(s: str) -> str: return "".join(_TEX.get(c, c) for c in s)
def _celda_tex(s: str) -> str: return GUION.sub(lambda m: rf"\mbox{{{m.group(0)}}}", tex(s))


def latex_tabla(t, titulo: str, id: str) -> str:
    """La tabla para LaTeX, con booktabs. Si no cabe en 16 cm, las columnas de texto llevan un ancho fijo y cortan línea."""
    w = anchos(t); cabe = _cabe(t); pos = {"l": "raggedright", "r": "raggedleft", "c": "centering"}
    col = "".join(a if cabe else rf">{{\{pos[a]}\arraybackslash}}p{{{x:.2f}cm}}" for a, x in zip(t.alinea, w))
    fila = lambda f, neg=False: " & ".join((rf"\textbf{{{_celda_tex(c)}}}" if neg and c else _celda_tex(c)) for c in f).replace("\n", " ") + r" \\"           # noqa: E731
    L = [f"% Hecha por evoviz. Pide \\usepackage{{booktabs,array}}", r"\begin{table}[htbp]", r"  \centering", f"  \\caption{{{tex(' '.join(titulo.split(chr(10) + chr(10))))}}}", f"  \\label{{tab:{id}}}",
         rf"  \fontsize{{{CUERPO}}}{{{CUERPO * 1.3:.1f}}}\selectfont \setlength{{\tabcolsep}}{{{SEPARA / 2:.2f}cm}}", rf"  \begin{{tabular}}{{@{{}}{col}@{{}}}}", r"    \toprule", "    " + fila(t.columnas, True), r"    \midrule", *("    " + fila(f, i in t.destaca) for i, f in enumerate(t.filas)), r"    \bottomrule", r"  \end{tabular}"]
    if t.nota: L += [r"  \par\smallskip", rf"  \parbox{{\linewidth}}{{\footnotesize {tex(t.nota)}}}"]
    return "\n".join([*L, r"\end{table}", ""])


def latex_formulas(pasos: list, titulo: str, id: str) -> str:
    """Un bloque de fórmulas listo para pegar: cada explicación con su ecuación numerada."""
    L = [f"% {titulo}. Hecha por evoviz. Pide \\usepackage{{amsmath}}"]; k = 0
    for texto, formulas in pasos:
        if texto: L += [""] * (k > 0) + [tex(texto)]                                                           # una línea en blanco: cada paso es un párrafo
        for f in formulas: k += 1; L += [r"\begin{equation}", f"  {f}", f"  \\label{{eq:{id}_{k}}}", r"\end{equation}"]
    return "\n".join(L) + "\n"


def markdown_tabla(t) -> str:
    c = lambda s: s.replace("|", "\\|").replace("\n", " ")                                                   # noqa: E731
    return "\n".join(["| " + " | ".join(map(c, t.columnas)) + " |", "|" + "|".join({"l": ":---", "r": "---:", "c": ":---:"}[a] for a in t.alinea) + "|",
                      *("| " + " | ".join(f"**{c(x)}**" if i in t.destaca and x.strip() else c(x) for x in f) + " |" for i, f in enumerate(t.filas))]) + (f"\n\n{t.nota}\n" if t.nota else "\n")


def csv_tabla(t: dict) -> bytes:
    b = io.StringIO(); w = csv.writer(b, lineterminator="\r\n"); w.writerow(t["columnas"]); w.writerows(t["filas"])
    return b.getvalue().encode("utf-8-sig")                                                                   # con marca: Excel reconoce las tildes


def html_tabla(t: dict) -> str:
    """La tabla a su medida del informe (9 puntos, 16 cm a lo más) y con el estilo escrito en cada celda, para que al copiarla del navegador a Word llegue igual."""
    A = {"l": "left", "r": "right", "c": "center"}; al = [A[a] for a in t["alinea"]]; n, k = len(t["filas"]), len(al); ancho = min(ANCHO, sum(t["anchos"]) + SEPARA * (k - 1))
    lados = lambda j, y: f"padding:{y} {0 if j == k - 1 else SEPARA / 2}cm {y} {0 if j == 0 else SEPARA / 2}cm"                                                        # noqa: E731
    celda = lambda q, c, j, mas: f'<{q} style="text-align:{al[j]};{lados(j, "3.5pt")};{mas}">{GUION.sub(lambda m: f'<span style="white-space:nowrap">{m.group(0)}</span>', html.escape(c))}</{q}>'                                                    # noqa: E731
    h = "".join(celda("th", c, j, f"border-top:1pt solid {P.tinta};border-bottom:0.75pt solid {P.tinta};font-weight:600;vertical-align:bottom") for j, c in enumerate(t["columnas"]))
    f = "\n".join("<tr>" + "".join(celda("td", c, j, f"border-bottom:{'1pt solid ' + P.tinta if i == n - 1 else '0.5pt solid ' + P.linea};vertical-align:top" + (";font-weight:600" if i in t.get("destaca", []) else "")) for j, c in enumerate(q)) + "</tr>"
                   for i, q in enumerate(t["filas"]))
    c = "".join(f'<col style="width:{w + SEPARA * (1 if 0 < j < k - 1 else 0.5):.2f}cm">' for j, w in enumerate(t["anchos"]))
    return f'<table style="border-collapse:collapse;width:{ancho:.2f}cm;font-family:Barlow,Calibri,sans-serif;font-size:{CUERPO}pt;line-height:1.3;color:{P.tinta}"><colgroup>{c}</colgroup>\n<thead><tr>{h}</tr></thead>\n<tbody>\n{f}\n</tbody></table>'


# --------------------------------------------------------------------------------------------------------------------- páginas y textos

CSS = f"""@font-face{{font-family:Barlow;font-weight:400;src:local("Barlow"),local("Barlow Regular"),url("LETRAS/Barlow-Regular.ttf")}}
@font-face{{font-family:Barlow;font-weight:600;src:local("Barlow SemiBold"),url("LETRAS/Barlow-SemiBold.ttf")}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth;scroll-padding-top:24px}}
body{{margin:0;background:#fff;color:{P.tinta};font:17px/1.55 Barlow,"Segoe UI",system-ui,sans-serif}}
main{{max-width:940px;padding:56px 40px 120px}} main :is(h1,h2,h3,h4,p,ul,ol,figcaption,.nota){{max-width:740px}}
h1{{font-size:34px;line-height:1.2;font-weight:600;margin:0 0 20px}}
h2{{font-size:26px;line-height:1.25;font-weight:600;margin:88px 0 6px;padding-top:28px;border-top:1px solid {P.linea2}}}
h3{{font-size:21px;line-height:1.3;font-weight:600;margin:64px 0 8px}}
h4{{font-size:17px;font-weight:600;margin:24px 0 4px}}
p{{margin:0 0 12px}} ul,ol{{margin:0 0 12px;padding-left:22px}} li{{margin:0 0 6px}}
.num{{color:{P.tinta3};font-weight:400;margin-right:10px}}
.det,.nota,.meta,figcaption{{color:{P.tinta2}}}
.nota,.meta,figcaption{{font-size:15px;line-height:1.5}}
.meta{{color:{P.tinta3};margin-top:18px}} .meta a{{margin-right:14px}}
.est{{font-size:15px;color:{P.acento}}}
figure{{margin:22px 0}} figure img{{display:block;width:100%;height:auto}} figcaption{{margin-top:10px}}
a{{color:{P.acento};text-decoration:none}} a:hover{{text-decoration:underline}}
.tabla{{zoom:1.42;margin:14px 0 8px;overflow-x:auto}}
summary{{cursor:pointer;color:{P.acento}}} pre{{font:14px/1.45 ui-monospace,Consolas,monospace;background:{P.tarjeta};padding:14px 16px;overflow-x:auto}}"""
CSS_TODO = f"""
.hoja{{display:grid;grid-template-columns:270px minmax(0,1fr)}}
nav{{position:sticky;top:0;height:100vh;overflow:auto;padding:56px 18px 40px 28px;border-right:1px solid {P.linea};font-size:15px;line-height:1.35}}
nav a{{display:block;color:{P.tinta2};padding:3px 0}} nav a.cap{{color:{P.tinta};font-weight:600;margin-top:16px}}
@media(max-width:900px){{.hoja{{display:block}} nav{{position:static;height:auto;border:0;padding-bottom:0}} main{{padding:32px 20px 80px}}}}
@media print{{nav{{display:none}} .hoja{{display:block}} main{{max-width:none;padding:0}} .tabla{{zoom:1}} h2{{break-before:page}} figure,table{{break-inside:avoid}}}}"""


def html_texto(s: str) -> str:
    """Párrafos y listas (separados por una línea en blanco) como HTML."""
    sale = []
    for q in s.split("\n\n"):
        L = q.split("\n")
        sale.append("<ul>" + "".join(f"<li>{html.escape(x[2:])}</li>" for x in L) + "</ul>" if L[0].startswith("- ") else f"<p>{html.escape(q)}</p>")
    return "".join(sale)


def _pagina(titulo: str, cuerpo: str, letras: str, mas: str = "") -> str:
    return f'<!DOCTYPE html>\n<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(titulo)}</title>\n<style>{CSS.replace("LETRAS", letras)}{mas}</style></head>\n<body>{cuerpo}</body></html>\n'


def numerado(e: dict) -> str:
    """«Figura 6.5» o «Tabla 3.4»: el nombre que lleva en el informe."""
    return f"{'Tabla' if e['tipo'] == 'tabla' else 'Figura'} {e['numero']}"


def _estado(e: dict) -> str:
    q = e.get("llega", ""); llega = f"Llega el {q}." if q[:1].isdigit() else f"Llega {q[:1].lower()}{q[1:]}." if q else ""        # «28 de diciembre» o «Cerca del 3 de enero»
    return {"en_curso": f"En curso. {llega}", "falta": f"Falta. {llega}", "borrador": "Borrador: hay que reescribirlo con las palabras propias."}.get(e["estado"], "")


def _elemento_html(e: dict) -> str:
    esc = html.escape; n = f'<span class="num">{numerado(e)}</span>' if e.get("numero") else ""; h = [f'<section id="{e["id"]}"><h3>{n}{esc(e["titulo"])}</h3><p class="det">{esc(e["respuesta"])}</p>']
    if _estado(e): h.append(f'<p class="est">{esc(_estado(e))}</p>')
    if e.get("figura"): h.append(f'<figure><img src="{e["archivos"]["png"]}" width="{e["figura"]["ancho"]}" height="{e["figura"]["alto"]}" loading="lazy" alt="{esc(e["corto"])}">' + (f"<figcaption>{html_texto(e['pie'])}</figcaption>" if e.get("pie") else "") + "</figure>")
    elif e.get("pie") and not e.get("tabla"): h.append(html_texto(e["pie"]))
    if e["tipo"] == "tabla" and e.get("tabla"): h.append(_tabla_html(e))
    for b in e.get("bloques", []): h.append(f"<h4>{esc(b['titulo'])}</h4>{html_texto(b['texto'])}")
    if e["tipo"] != "tabla" and e.get("tabla"): h.append(_tabla_html(e))
    if e.get("latex") and e["tipo"] != "formula": h.append(f'<details><summary>Las fórmulas, en LaTeX</summary><pre>{esc(e["latex"])}</pre></details>')
    for k, t in (("si", "Se puede escribir"), ("no", "No se puede escribir"), ("ojo", "Ojo")):
        if e.get(k): h.append(f"<h4>{t}</h4><ul>" + "".join(f"<li>{esc(x)}</li>" for x in e[k]) + "</ul>")
    m = [f"{t}: {esc(v)}." for t, v in (("Corridas", e.get("corridas", "")), ("Metodología", e.get("seccion", "")), ("Datos", ", ".join(e.get("datos", [])))) if v]
    a = "".join(f'<a href="{e["archivos"][k]}">{t}</a>' for k, t in (("pdf", "PDF"), ("svg", "SVG"), ("png", "PNG"), ("html", "Tabla para Word"), ("tex", "LaTeX"), ("csv", "CSV")) if e.get("archivos", {}).get(k))
    if m or a: h.append(f'<p class="meta">{" ".join(m)}{"<br>" if m and a else ""}{a}</p>')
    return "\n".join(h) + "</section>"


def _tabla_html(e: dict) -> str:
    t = e["tabla"]; pie = html_texto(e["pie"]) if e["tipo"] == "tabla" and e.get("pie") else ""
    return f'<div class="nota">{pie}</div><div class="tabla">{html_tabla(t)}</div>' + (f'<p class="nota">{html.escape(t["nota"])}</p>' if t.get("nota") else "")


# «Se puede escribir» le habla al autor; en un documento que va a ser el informe, el título de esa lista es otro
AFIRMA = "Qué se puede afirmar"
PARA_EL_LECTOR = ("Cómo empieza", "Cómo está ordenado el informe", "Cómo termina")       # de «El hilo del capítulo», lo que va en el informe; el orden y lo que hay que declarar son para quien escribe


def _hilo(E: list[dict]) -> tuple[dict, dict]:
    """El elemento que dice cómo se cuenta el capítulo, y sus textos por título. Vacíos si el capítulo no lo tiene."""
    h = next((e for e in E if e["id"].startswith("hilo_")), {}); return h, {b["titulo"]: b["texto"] for b in h.get("bloques", [])}


def _capitulos(J: dict):
    for c in J["capitulos"]:
        E = [e for e in J["elementos"] if e["capitulo"] == c["id"]]
        if E: yield c, E


def todo_html(J: dict) -> str:
    esc = html.escape; nav, cuerpo = [], [f"<h1>{esc(J['titulo'])}</h1>", "<ol>" + "".join(f"<li>{esc(f)}</li>" for f in J["frases"]) + "</ol>", f'<p class="meta">Armado por evoviz el {J["fecha"]}.</p>']
    for c, E in _capitulos(J):
        n = f'<span class="num">{c["numero"]}</span>' if c["numero"] else ""
        nav.append(f'<a class="cap" href="#c_{c["id"]}">{esc((c["numero"] + " " if c["numero"] else "") + c["nombre"])}</a>' + "".join(f'<a href="#{e["id"]}">{esc(e["corto"])}</a>' for e in E))
        cuerpo.append(f'<h2 id="c_{c["id"]}">{n}{esc(c["nombre"])}</h2><p class="det">{esc(c["detalle"])}</p>' + "\n".join(map(_elemento_html, E)))
    if J["glosario"]:
        nav.append('<a class="cap" href="#c_glosario">Glosario</a>')
        cuerpo.append('<h2 id="c_glosario">Glosario</h2>' + "".join(f"<h4>{esc(g['termino'])}</h4>{html_texto(g['definicion'])}" for g in J["glosario"]))
    if J["referencias"]:
        nav.append('<a class="cap" href="#c_referencias">Referencias</a>')
        cuerpo.append('<h2 id="c_referencias">Referencias</h2>' + "".join(f"<p>{esc(r['texto'])}" + (f' <a href="{esc(r["enlace"])}">{esc(r["enlace"].removeprefix("https://"))}</a>' if r.get("enlace") else "") + f'<br><span class="nota">{esc(r["para_que"])}</span></p>' for r in J["referencias"]))
    return _pagina(J["titulo"], f'<div class="hoja"><nav>{"".join(nav)}</nav><main>{chr(10).join(cuerpo)}</main></div>', "letras", CSS_TODO)


def textos_md(c: dict, E: list[dict]) -> str:
    """El capítulo entero como texto: para copiar trozos al escribir."""
    L = [f"# {(c['numero'] + '. ') if c['numero'] else ''}{c['nombre']}", "", c["detalle"], ""]
    for e in E:
        L += [f"## {(numerado(e) + '. ') if e.get('numero') else ''}{e['titulo']}", "", e["respuesta"], ""]
        if _estado(e): L += [_estado(e), ""]
        if e.get("figura"): L += [f"![{e['corto']}](../{e['archivos']['png']})", ""]
        if e.get("pie"): L += ["**Pie.** " + e["pie"], ""]
        for b in e.get("bloques", []): L += [f"**{b['titulo']}.** " + b["texto"] if not b["texto"].startswith("- ") else f"**{b['titulo']}.**\n\n{b['texto']}", ""]
        if e.get("tabla"): L += [e["tabla"]["markdown"], ""]
        for k, t in (("si", "Se puede escribir"), ("no", "No se puede escribir"), ("ojo", "Ojo")):
            if e.get(k): L += [f"**{t}.**", "", *(f"- {x}" for x in e[k]), ""]
        L += [" ".join(f"{t}: {v}." for t, v in (("Corridas", e.get("corridas", "")), ("Metodología", e.get("seccion", "")), ("Datos", ", ".join(e.get("datos", [])))) if v), ""]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(L)).strip() + "\n"


LEEME = """Esta carpeta la arma evoviz: es lo que se lleva al informe. No edites aquí, porque se rehace.
Para cambiar algo: evoviz/tesis/LEEME.md. Para ponerla al día: python3 evoviz/tools/tesis/construye.py

word/               Un documento de Word por capítulo y uno con todo, para empezar a escribir. Copia el que quieras a otra carpeta y trabaja allá.
                    El texto va limpio; lo que no es para el informe está al margen, en comentarios. Google Docs también los abre.
                    Con LibreOffice, mejor de a un capítulo: en «Tesis completa» cuenta las figuras de corrido.
tesis_overleaf.zip  Lo mismo en LaTeX. En overleaf.com: New Project, Upload Project, y elige este archivo.
todo.html           Todo junto en una página. Ábrela en el navegador: para leer de corrido, o para copiar una tabla y pegarla en Word.
figuras/            Un PDF, un SVG y un PNG por figura, por capítulo. Todas miden 16 cm de ancho: insértalas a ese tamaño y la letra queda pareja.
                    En LaTeX conviene el PDF; en Word, el PNG o el SVG.
tablas/             Cada tabla en cuatro formatos. Para Word: abre el .html en el navegador, selecciona la tabla, copia y pega.
textos/             Los textos de cada capítulo, con sus números. Las fórmulas, además, en .tex.
referencias.bib     La bibliografía para LaTeX.

Si de todos modos escribiste en un documento de word/, o lo tienes abierto, evoviz no lo toca y deja lo nuevo al lado, como «(nuevo)». Con el zip, lo mismo.
"""


def archivos(J: dict) -> dict:
    """{ruta dentro de informe_tesis: contenido} de todo lo que no es una figura."""
    F = {"todo.html": todo_html(J), "LEEME.txt": LEEME}
    for f in ("Barlow-Regular.ttf", "Barlow-SemiBold.ttf"):
        if (FUENTES / f).exists(): F[f"letras/{f}"] = (FUENTES / f).read_bytes()
    for c, E in _capitulos(J):
        F[f"textos/{c['id']}.md"] = textos_md(c, E)
        for e in E:
            if t := e.get("tabla"):
                b = f"tablas/{c['id']}/{e['id']}"; F |= {f"{b}.tex": t["latex"], f"{b}.md": t["markdown"], f"{b}.csv": csv_tabla(t)}
                F[f"{b}.html"] = _pagina(e["corto"], f'<main><h3 style="margin-top:0">{html.escape(e["corto"])}</h3>{_tabla_html(e)}</main>', "../../letras")
            if e.get("latex"): F[f"textos/{c['id']}/{e['id']}.tex"] = e["latex"]
    return F
