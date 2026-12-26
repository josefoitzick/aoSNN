#!/usr/bin/env python3
"""El informe como proyecto de LaTeX: ../informe_tesis/tesis_overleaf.zip, listo para subir a Overleaf. Todo sale de tesis.json y de los PDF de las figuras.

    python3 overleaf.py <tesis.json> <carpeta informe_tesis> <salida.zip>          para probarlo solo

Se imprime lo que puede ir en el informe. Lo demás (qué falta y cuándo llega, qué no se puede escribir, de dónde sale) va como comentario, arriba de cada
sección. Compila con pdfLaTeX, que es lo que usa Overleaf si no se le dice otra cosa, y con XeLaTeX. Contrato: evoviz/docs/tesis.md, punto 3.
"""
from __future__ import annotations

import io
import json
import re
import sys
import textwrap
import zipfile
from pathlib import Path
from types import SimpleNamespace

from estilo import ANCHO, CUERPO, FIJO, Falla, ancho_texto, parte
from informe import AFIRMA, HOLGURA, PARA_EL_LECTOR, SEPARA, _capitulos, _celda_tex, _estado, _hilo, anchos_bajos, numerado, tex

ZIP = "tesis_overleaf.zip"
FUERA = ("defensa",)                            # las preguntas de la defensa no van en el informe
MARCA = {"figura": "fig", "tabla": "tab", "": "sec"}      # \ref{fig:peores10}, \ref{tab:diez_peores_lista}, \ref{sec:conclusiones}
RESUMEN = "resumen"                             # este elemento va antes del índice, y no en las conclusiones
PASA = set("ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝßàáâãäåæçèéêëìíîïñòóôõöøùúûüýÿĂăĄąĆćČčĎďĘęĚěĞğĹĺĽľŁłŃńŇňŐőŒœŔŕŘřŚśŞşŠšŢţŤťŮůŰűŸŹźŻżŽž¡¿«»‹›“”‘’–—…·ªº§")   # lo que pdfLaTeX imprime sin ayuda
LETRA = 1.09                                    # la letra de LaTeX es hasta un 9 % más ancha que la de la app
LARGA = 720                                     # puntos que puede sumar la cuenta de tabla(), que exagera al menos un 11 %: la página mide 653
TABLA = re.compile(r"\\begin\{table\}\[htbp\]\n  \\centering\n  \\caption\{([^\n]*)\}\n  \\label\{[^\n]*\}\n  (\\fontsize[^\n]*)\n  \\begin\{tabular\}([^\n]*)\n    \\toprule\n(.*?)\n    \\midrule\n(.*)\n    \\bottomrule\n  \\end\{tabular\}\n(.*)\\end\{table\}", re.S)      # como la escribe informe.latex_tabla


# --------------------------------------------------------------------------------------------------------------------------- de texto a LaTeX

def _revisa(s: str, donde: str) -> str:
    """Falla si queda un carácter que pdfLaTeX no conoce."""
    for c in s:
        if ord(c) > 126 and c not in PASA: raise Falla(f"{donde}: no sé escribir «{c}» (U+{ord(c):04X}) en LaTeX. Cámbialo en el texto, o agrega su traducción a _TEX, en informe.py")
    return s


class Texto:
    """Pasa los textos de la app a LaTeX: escapa, y cambia las citas y los nombres de figura por \\citet y \\ref."""

    def __init__(self, J: dict):
        self.anexos = {c["id"] for c in J["capitulos"] if not c["numero"]}; self.cambia = {}
        for r in J["referencias"]:
            quien, cuando = _autor(r); formas = {f"{quien} ({cuando})": "citet", f"({quien}, {cuando})": "citep", f"{quien}, {cuando}": "citealp"} if cuando else {quien: "citeauthor"}
            for f, orden in {(g(forma).replace("~", " "), orden) for forma, orden in formas.items() for g in (tex, _celda_tex)}:                      # en una tabla, «Giraud-Carrier» viene en un \mbox
                if f in self.cambia: raise Falla(f"dos referencias se citan igual, «{r['corta']}»: agrégale una letra al año en referencias.json")
                self.cambia[f] = rf"\{orden}{{{r['clave']}}}"
        for e in J["elementos"]:                                                    # «(figura: Sensores perdidos)» pasa a «(figura 4.10)», y el nombre solo, entre comillas, a «la figura 4.10»
            if e["capitulo"] in FUERA or e["id"].startswith("hilo_") or e["id"] == RESUMEN: continue
            clase = self.lleva(e); q = rf"{clase or 'sección'}~\ref{{{MARCA[clase]}:{e['id']}}}"; corto = tex(e["corto"]).replace("~", " ")
            for n in ("tabla", "texto", "fórmula", "figura", "diagrama"): self.cambia[f"({n}: {corto})"] = f"({q})"
            if clase and corto.count(" ") > 1: self.cambia[f"«{corto}»"] = "la " + q                 # con menos palabras puede ser otra cosa: «Agregar neurona»
        self.busca = re.compile(r"(?<![^\W_])(?:" + "|".join(re.escape(f).replace(r"\ ", "[ ~]") for f in sorted(self.cambia, key=len, reverse=True)) + ")")

    def lleva(self, e: dict) -> str:
        """Lo que LaTeX le numera a un elemento: su tabla, o su figura. En un capítulo, sólo la figura que tiene número en la app; en el anexo, todas."""
        if e["tipo"] == "tabla": return "tabla" if e.get("tabla") else ""
        return "figura" if not _sin_dibujo(e) and (e.get("numero") or e["capitulo"] in self.anexos) else ""

    def remata(self, s: str, donde: str) -> str:
        """Lo que tex() no hace: citas, comillas y guiones de una orden de la terminal, y dónde se puede cortar una ruta larga. Falla si queda un carácter que pdfLaTeX no conoce."""
        s = self.busca.sub(lambda m: self.cambia[m.group(0).replace("~", " ")], s)
        s = re.sub(r"([-<>,])(?=\1)", r"\1{}", s).replace('"', r"\textquotedbl{}").replace("'", r"\textquotesingle{}").replace("`", r"\textasciigrave{}")
        return _revisa(re.sub(r"[^\s{}]{16,}", lambda m: re.sub(r"(/|\\_|=)(?=.)", r"\1\\allowbreak ", m.group(0)), s), donde)

    def linea(self, s: str, donde: str) -> str: return self.remata(tex(s), donde)

    def parrafos(self, s: str, donde: str) -> str:
        """Párrafos y listas, separados por una línea en blanco, como en la app."""
        return "\n\n".join(self.lista([x[2:] for x in q.split("\n")], donde) if q.startswith("- ") else self.linea(q, donde) for q in s.split("\n\n"))

    def lista(self, L: list[str], donde: str) -> str: return "\n".join([r"\begin{itemize}", *(rf"  \item {self.orden(x, donde)}" for x in L), r"\end{itemize}"])

    def orden(self, s: str, donde: str) -> str:
        """Un punto de una lista. Si después de los dos puntos viene una orden de la terminal, va aparte, con letra de máquina, y sólo se corta en los espacios."""
        que, _, orden = s.partition(": ")
        if " --" in orden: return rf"{self.linea(que, donde)}:\par {{\small\ttfamily\raggedright {self.linea(orden, donde)}\par}}".replace(r"\allowbreak ", "")
        t = self.linea(s, donde); return "{}" * (t[:1] in "[*") + t                          # «\item [10, 12]» sería el nombre del punto


def nota(s: str = "", sangria: str = "") -> str:
    """Un comentario de LaTeX, cortado en líneas que se leen sin moverse de lado."""
    return "\n".join(textwrap.wrap(s.replace(FIJO, " "), 110, initial_indent="% " + sangria, subsequent_indent="% " + " " * len(sangria), break_long_words=False, break_on_hyphens=False)) or "%"


def notas(titulo: str, L: list[str]) -> list[str]: return ["%", nota(titulo), *(nota(x, "  - ") for x in L)] if L else []


# ------------------------------------------------------------------------------------------------------------------------------- las partes

def _autor(r: dict) -> tuple[str, str]:
    """«Stanley y Miikkulainen (2002)» en sus dos partes. Sin año entre paréntesis, la cita es sólo el nombre."""
    m = re.fullmatch(r"(.+) \((.+)\)", r["corta"]); return m.groups() if m else (r["corta"], "")


def _sin_dibujo(e: dict) -> bool:
    """Las fórmulas dibujadas no se llevan: en LaTeX van de verdad."""
    return not e.get("figura") or e["figura"]["origen"].startswith("_formula_")


def _sale(e: dict) -> list[str]:
    return notas("De dónde sale:", [f"{t}: {v}" for t, v in (("Corridas", e.get("corridas", "")), ("Metodología", e.get("seccion", "")), ("Datos", ", ".join(e.get("datos", [])))) if v])


def ficha(e: dict) -> str:
    """Lo que hay que saber al escribir esta sección y no se imprime."""
    raya = "% " + "-" * 110; L = [raya, nota(f"{numerado(e) + '. ' if e.get('numero') else ''}{e['corto']} ({e['id']})")]
    if _estado(e): L.append(nota(_estado(e)))
    return "\n".join([*L, *notas("No se puede escribir:", e.get("no", [])), *notas("Ojo:", e.get("ojo", [])), *_sale(e), raya])


def figura(e: dict, T: Texto) -> str:
    n = T.lleva(e); corto = T.linea(e["corto"], e["id"]); pie = T.linea((e.get("pie") or e["corto"]).replace("\n\n", " "), e["id"])
    return "\n".join([r"\begin{figure}[htbp]", r"  \centering", rf"  \includegraphics[width=\textwidth]{{{e['archivos']['pdf']}}}",
                      *([rf"  \caption[{{{corto}}}]{{{pie}}}", rf"  \label{{fig:{e['id']}}}"] if n else [rf"  \caption*{{{pie}}}"]), r"\end{figure}"])


def tabla(e: dict, T: Texto, pie: str = "") -> str:
    """La tabla que ya trae tesis.json. Con un pie propio no se numera ni flota: es la de los números de una figura. Si es más alta que la página, sigue en la otra, con los títulos repetidos."""
    t, d = e["tabla"], e["id"]; m = TABLA.fullmatch(T.remata(t["latex"].split("\n", 1)[1].strip(), d))
    if not m: raise Falla(f"{d}: las tablas de informe.py cambiaron de forma. Pon al día TABLA, en overleaf.py")
    titulo, letra, columnas, cabeza, filas, abajo = m.groups(); filas = re.sub(r"(?m)^( {4})(?=[\[*])", r"\1{}", filas)                                   # un corchete después de \\ sería un largo
    titulo = rf"  \caption*{{{pie}}}" if pie else rf"  \caption[{{{T.linea(e['corto'], d)}}}]{{{titulo}}}" + "\n" + rf"  \label{{tab:{d}}}"; cabeza = "\n".join([r"    \toprule", cabeza, r"    \midrule"])
    w = t["anchos"]; libre = ANCHO - SEPARA * (len(w) - 1)
    if "p{" in columnas and sum(otros := anchos_bajos(SimpleNamespace(**{"destaca": [], **t}), lambda c, p: LETRA * ancho_texto(c, CUERPO, p) + HOLGURA, libre)) <= libre + 0.05:      # con los de la app, que son para su letra, aquí algún número se corta en dos
        w = otros; va = iter(w); columnas = re.sub(r"p\{[\d.]+cm\}", lambda _: f"p{{{next(va):.2f}cm}}", columnas)
    F = [[c.replace("\n", " ") for c in f] for f in [t["columnas"], *t["filas"]]]; lineas = lambda x, w, tam=CUERPO: parte(x, w / LETRA, tam).count("\n") + 1                    # noqa: E731
    if sum(11.7 * max(map(lineas, f, w)) + 2 for f in F) + 13.6 * lineas(pie or e.get("pie") or "", ANCHO, 11) + 12 * lineas(t.get("nota") or "", ANCHO, 10) + 30 > LARGA:
        return "\n".join(["{" + letra, rf"\begin{{longtable}}{columnas}", titulo + r" \\", cabeza, r"    \endfirsthead", cabeza, r"    \endhead", r"    \bottomrule", r"    \endfoot", filas, r"\end{longtable}", abajo + "}"])
    cabe = "p{" in columnas or LETRA * sum(max(ancho_texto(c, peso="semibold") for c in C) for C in zip(*F)) + SEPARA * (len(F[0]) - 1) <= ANCHO
    achica = ("", "") if cabe else (r"  \resizebox{\ifdim\width>\textwidth\textwidth\else\width\fi}{!}{%   se achica sólo si no cabe" + "\n", "}")
    return "\n".join([rf"\begin{{table}}[{'H' if pie else 'htbp'}]", r"  \centering", titulo, "  " + letra, achica[0] + rf"  \begin{{tabular}}{columnas}", cabeza, filas, r"    \bottomrule", r"  \end{tabular}" + achica[1], abajo + r"\end{table}"])


def formulas(e: dict, T: Texto) -> str:
    """Las ecuaciones, numeradas, con la explicación de cada una. Dentro de una ecuación no se toca nada."""
    return "\n".join((_revisa if q.startswith(("  ", r"\begin{eq", r"\end{eq")) else T.remata)(q, e["id"]) for q in e["latex"].strip().split("\n")[1:])


def bloques(L: list[tuple], corrido: bool) -> list[str]:
    """Títulos y textos: seguidos en la misma línea si acompañan a una figura, o como apartados si el texto es la sección."""
    if not corrido: return [x for t, s in L for x in (rf"\subsection{{{t}}}", s)]
    return [rf"\paragraph{{{t}.}}" + (r"\leavevmode\nopagebreak" + "\n" if s.startswith(r"\begin") else " ") + s for t, s in L]


def seccion(e: dict, T: Texto) -> str:
    """Un elemento entero: ficha, título, respuesta, figura o tabla, textos, lo que se puede escribir y fórmulas."""
    d = e["id"]; L = [ficha(e), rf"\section{{{T.linea(e['titulo'], d)}}}" + "\n" + rf"\label{{sec:{d}}}", T.linea(e["respuesta"], d)]
    if T.lleva(e) == "tabla": L.append(tabla(e, T))
    elif not _sin_dibujo(e): L.append(figura(e, T))
    else:
        if e.get("pie"): L.append(T.parrafos(e["pie"], d))
        if e.get("latex"): L.append(formulas(e, T))
        if e.get("tabla"): L.append(tabla(e, T, T.linea(e["corto"], d)))
    B = [(T.linea(b["titulo"], d), T.parrafos(b["texto"], d)) for b in e.get("bloques", [])]
    if e.get("si"): B.append((AFIRMA, T.lista(e["si"], d)))
    L += bloques(B, not e.get("bloques") or any(b["titulo"] == "Qué muestra" for b in e["bloques"]))
    if e.get("latex") and not _sin_dibujo(e): L += bloques([("Las fórmulas", formulas(e, T))], True)
    return "\n\n".join(L)


# ----------------------------------------------------------------------------------------------------------------------------- los archivos

def capitulo(c: dict, E: list[dict], T: Texto) -> str:
    """Un capítulo. El hilo dice cómo empieza y cómo termina; el orden y lo que hay que declarar quedan como comentario."""
    n = c["numero"]; hilo, H = _hilo(E); empieza, ordenado, termina = (H.get(t, "") for t in PARA_EL_LECTOR)
    L = [nota(f"{'Capítulo ' + n if n else 'Anexo'}. {c['nombre']}. {c['detalle']}")]
    if hilo: L += [nota(), nota("Cómo se cuenta: " + hilo["respuesta"])]
    for t, s in H.items():
        if t not in PARA_EL_LECTOR: L += ["%", nota(t + ":"), *(nota(q.removeprefix("- "), "  - ") for q in s.replace("\n\n", "\n").split("\n"))]
    sale = ["\n".join(L + notas("Ojo:", hilo.get("ojo", [])) + _sale(hilo)), rf"\chapter{{{T.linea(c['nombre'], c['id'])}}}" + "\n" + rf"\label{{cap:{c['id']}}}"]
    if empieza: sale.append(T.parrafos(empieza, hilo["id"]))
    va = {"figure": 0, "table": 0}
    for e in E:
        if e is hilo or e["id"] == RESUMEN: continue
        if e.get("numero") and T.lleva(e):                                      # los números los pone LaTeX; si la app se salta uno, se le avisa
            q = "table" if T.lleva(e) == "tabla" else "figure"; k = int(e["numero"].split(".")[1])
            if k != va[q] + 1: sale.append(rf"\setcounter{{{q}}}{{{k - 1}}}")
            va[q] = k
        sale.append(seccion(e, T))
    if ordenado: sale.append(rf"\section{{{PARA_EL_LECTOR[1]}}}" + "\n\n" + T.parrafos(ordenado, hilo["id"]))
    if termina: sale.append(r"\bigskip" + "\n" + T.parrafos(termina, hilo["id"]))
    if N := [e for e in E if e.get("tabla") and e["tipo"] != "tabla" and not _sin_dibujo(e)]:
        sale += [nota("Los números de cada figura, por si hay que ponerlos en el texto o en un anexo. Si no van en el informe, borra desde aquí hasta el final."), rf"\section{{Los números de cada figura}}" + "\n" + rf"\label{{sec:numeros_{c['id']}}}",
                 *(tabla(e, T, rf"Figura~\ref{{fig:{e['id']}}}. {T.linea(e['corto'], e['id'])}") for e in N)]
    return "\n\n".join(sale) + "\n"


def resumen(e: dict, T: Texto) -> str:
    """El resumen y el abstract, cada uno con sus palabras clave."""
    B = {b["titulo"]: T.parrafos(b["texto"], e["id"]) for b in e["bloques"]}; crudo = {b["titulo"]: b["texto"] for b in e["bloques"]}; van = ("Resumen", "Palabras para la ficha", "Abstract", "Keywords")
    L = [ficha(e) + "\n" + nota(e["respuesta"]) + "".join("\n%\n" + nota(t + ":") + "\n" + "\n".join(nota(q.removeprefix("- "), "  - ") for q in s.split("\n") if q) for t, s in crudo.items() if t not in van)]
    if "Resumen" in B: L += [r"\chapter*{Resumen}", B["Resumen"]]
    if "Palabras para la ficha" in B: L.append(r"\textbf{Palabras clave:} " + B["Palabras para la ficha"])
    if "Abstract" in B: L += [r"\begin{otherlanguage}{english}", r"\chapter*{Abstract}", B["Abstract"], *([r"\textbf{Keywords:} " + B["Keywords"]] if "Keywords" in B else []), r"\end{otherlanguage}"]
    return "\n\n".join(L) + "\n"


def glosario(J: dict, T: Texto) -> str:
    return "\n".join([r"\chapter*{Glosario}", r"\addcontentsline{toc}{chapter}{Glosario}", "", r"\begin{description}",
                      *(rf"  \item[{{{T.linea(g['termino'], 'glosario')}}}] {T.parrafos(g['definicion'], 'glosario')}" for g in J["glosario"]), r"\end{description}", ""])


def referencias(J: dict, T: Texto, citadas: set) -> str:
    L = [nota("La lista se arma a mano para que diga «y», y no «and», y para que no haga falta BibTeX. Antes de entregar, borra las que no se citan."), r"\begin{thebibliography}{99}"]
    for r in J["referencias"]:
        donde = f"referencia {r['clave']}"; quien, cuando = map(tex, _autor(r))
        L += ["", nota(r["para_que"]), *([nota("Todavía no se cita en ningún capítulo.")] if r["clave"] not in citadas else []), _revisa(rf"\bibitem[{{{quien}}}({cuando})]{{{r['clave']}}}", donde),
              T.linea(r["texto"], donde) + (_revisa(rf" \url{{{r['enlace']}}}", donde) if r.get("enlace") else "")]
    return "\n".join([*L, "", r"\end{thebibliography}", ""])


PRINCIPAL = r"""% Hecho por evoviz con los datos del @FECHA@. Es un punto de partida: cámbialo sin miedo.
% Compila con pdfLaTeX, que es lo que usa Overleaf, y también con XeLaTeX.
\documentclass[12pt,letterpaper]{report}

\usepackage[textwidth=16cm,vmargin=2.5cm]{geometry}   % 16 cm es lo que miden las figuras

\usepackage{iftex}
\ifPDFTeX
  \usepackage[utf8]{inputenc}
  \usepackage[T1]{fontenc}
  \usepackage{textcomp,lmodern}
\else
  \usepackage{fontspec}
\fi
\usepackage[english,spanish,es-tabla,es-nodecimaldot,es-noshorthands,es-nolists]{babel}   % «Tabla» y no «Cuadro»; los decimales, como están escritos
\addto\captionsspanish{\renewcommand{\appendixname}{Anexo}}
\renewcommand{\bfdefault}{b}                           % la negrita angosta: con la ancha, los títulos de las columnas no caben
\usepackage{microtype}
\usepackage{parskip}                                  % párrafos separados por un espacio, sin sangría

\usepackage{amsmath}
\usepackage{graphicx}
\usepackage{booktabs,array,longtable}
\setlength{\extrarowheight}{2pt}                      % un poco de aire entre las filas de una tabla
\usepackage[labelfont=bf,labelsep=period,font=small]{caption}
\usepackage{float}
\IfFileExists{placeins.sty}{\usepackage[section]{placeins}}{}   % una figura no se va de su sección. Es el único paquete que puede faltar en una instalación chica
\renewcommand{\topfraction}{0.9}                      % una figura grande comparte la página con el texto
\renewcommand{\bottomfraction}{0.8}
\renewcommand{\textfraction}{0.07}
\renewcommand{\floatpagefraction}{0.85}

\usepackage[round]{natbib}                            % \citet{clave}: Autor (año). \citep{clave}: (Autor, año)
\renewcommand{\bibsection}{\chapter*{Referencias}\addcontentsline{toc}{chapter}{Referencias}}
\usepackage[hidelinks,pageanchor=false]{hyperref}
\urlstyle{same}                                       % los enlaces, con la letra del texto

\exhyphenpenalty=10000                                % «Q-learning» no se corta en el guion
\emergencystretch=2em
\setcounter{tocdepth}{1}
\makeatletter
\renewcommand*{\l@section}{\@dottedtocline{1}{1.5em}{3em}}   % en el índice, un número de dos cifras no toca el título
\@beginparpenalty=10000                               % una lista no se separa de lo que la presenta
\g@addto@macro\UrlNoBreaks{\do\:}                     % un enlace no se corta después de «https:»
\makeatother

\title{@TITULO@}
\author{Nombre del autor}
\date{}

\begin{document}

\maketitle                                            % aquí va la portada de la universidad
@RESUMEN@
\tableofcontents
% \listoffigures
% \listoftables

% Mientras escribes un capítulo, pon un % delante de los otros: compila más rápido.
@CAPITULOS@
@ANEXOS@
\input{capitulos/glosario}

\input{capitulos/referencias}
% Si prefieres BibTeX, cambia la línea de arriba por estas dos. La lista dirá «and» en vez de «y»:
% \bibliographystyle{plainnat}
% \bibliography{referencias}

\end{document}
"""

LEEME = """Punto de partida del informe en LaTeX. Lo arma evoviz con lo mismo que muestra la app.
Para subirlo: en overleaf.com, New Project, Upload Project, y elige este zip. Siempre crea un proyecto nuevo, así que no pisa lo que ya escribiste: lleva a tu proyecto sólo lo que cambió.
tesis.tex es el principal. En capitulos/ hay un archivo por capítulo, más el resumen, el anexo de operadores, el glosario y las referencias; en figuras/, los dibujos.
Lo que no va en el informe está en las líneas que empiezan con %, arriba de cada sección: qué falta y cuándo llega, qué no se puede escribir y de dónde sale cada número.
referencias.bib trae la bibliografía para BibTeX. No hace falta, porque la lista ya viene armada.
"""


def archivos(J: dict, informe: Path) -> dict[str, bytes]:
    """{"tesis_overleaf.zip": …}. Sale idéntico, byte a byte, si nada cambió."""
    T = Texto(J); F, P, cap, anexo = {}, {}, [], []
    for c, E in _capitulos(J):
        if c["id"] in FUERA: continue
        n = c["numero"]; b = f"capitulos/{n or chr(65 + len(anexo))}_{c['id']}"; F[b + ".tex"] = capitulo(c, E, T)
        (cap if n else anexo).append((rf"\setcounter{{chapter}}{{{int(n) - 1}}}" + "\n" if n and int(n) != len(cap) + 1 else "") + rf"\input{{{b}}}")        # un capítulo todavía vacío no corre los números
        for e in E:
            if _sin_dibujo(e): continue
            p = Path(informe) / e["archivos"]["pdf"]
            if not p.is_file(): raise Falla(f"falta {p}, la figura de «{e['id']}»: corre construye.py sin --solo")
            P[e["archivos"]["pdf"]] = p.read_bytes()
    if r := next((e for e in J["elementos"] if e["id"] == RESUMEN), None): F["capitulos/resumen.tex"] = resumen(r, T)
    F["capitulos/glosario.tex"] = glosario(J, T); F["capitulos/referencias.tex"] = referencias(J, T, set(re.findall(r"\\cite\w*\{([^}]*)\}", "".join(F.values()))))
    M = re.findall(r"\\label\{([^}]*)\}", "".join(F.values()))
    if rep := sorted({m for m in M if M.count(m) > 1}): raise Falla(f"hay marcas repetidas en el LaTeX: {', '.join(rep)}")
    cambia = {"FECHA": J["fecha"], "TITULO": T.linea(J["titulo"], "el título"), "RESUMEN": r"\input{capitulos/resumen}" * bool(r), "CAPITULOS": "\n".join(cap), "ANEXOS": "\n".join(["", r"\appendix", *anexo, ""]) if anexo else ""}
    F["tesis.tex"] = re.sub("@([A-Z]+)@", lambda m: cambia[m.group(1)], PRINCIPAL)
    F["referencias.bib"] = "\n\n".join(r["bib"].strip() for r in J["referencias"]) + "\n"; F["LEEME.txt"] = LEEME
    sale = io.BytesIO()
    with zipfile.ZipFile(sale, "w", zipfile.ZIP_DEFLATED) as z:
        for f, b in sorted({**{f: s.encode() for f, s in F.items()}, **P}.items()):
            i = zipfile.ZipInfo(f, (1980, 1, 1, 0, 0, 0)); i.compress_type, i.create_system, i.external_attr = zipfile.ZIP_DEFLATED, 3, 0o100644 << 16; z.writestr(i, b)    # sin la hora de ahora
    return {ZIP: sale.getvalue()}


def main(a: list[str]) -> int:
    if len(a) != 3: print(__doc__); return 2
    try: b = archivos(json.loads(Path(a[0]).read_text("utf-8")), Path(a[1]))[ZIP]
    except Falla as x: print(f"No se armó el zip. {x}"); return 2
    Path(a[2]).write_bytes(b); print(f"{a[2]} · {len(b) / 1e6:.1f} MB"); return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
