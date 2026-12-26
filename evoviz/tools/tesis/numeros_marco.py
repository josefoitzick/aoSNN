"""Capítulo 2, Lo que hay que saber. Los valores con que corre cada método, leídos del programa que los lanza.

    ap.n operadores   ap.pmin y ap.pmax (de cada 100 hijos)   ap.beta   ap.ventana   ap.linaje (antepasados)   ap.gamma   ap.intentos
    ap.sube1 y ap.sube2      lo que recibe el mejor operador una y dos generaciones después de partir de la mezcla uniforme
"""
import re

from banco import numeros
from estilo import OPERADORES, Falla

AP = {"--selector": "ap", "--pmin": "0.02", "--beta": "0.8", "--aos-window": "300", "--credit": "rank", "--lineage": "3"}      # lo que explican los textos; si cambia, hay que releerlos


@numeros
def ap(N):
    linea = re.search(r'ap_ranklin_b08\)\s+echo "([^"]+)"', N.texto("scripts_mullo_f1b.sh")).group(1).split(); q = dict(zip(linea[::2], linea[1::2]))
    if q != AP: raise Falla(f"los parámetros de ap_ranklin_b08 cambiaron: {' '.join(linea)}")
    fijo = lambda k: float(re.search(rf"\b{k}\s*=\s*([\d.]+)", N.texto("include/neat/config.hpp")).group(1))                       # noqa: E731
    n, piso, beta = len(OPERADORES), float(q["--pmin"]), float(q["--beta"]); techo = 1 - (n - 1) * piso
    guion, conf = dict(fuente="scripts_mullo_f1b.sh, ap_ranklin_b08", seccion="14"), dict(fuente="include/neat/config.hpp", seccion="14")
    N.pon("ap.n", n, "operadores", 0); N.pon("ap.beta", beta, "", 1, nombre="Cuánto se acerca en cada generación (β)", **guion)
    N.pon("ap.pmin", 100 * piso, "%", 0, nombre="Mínimo de cada operador", **guion); N.pon("ap.pmax", 100 * techo, "%", 0, nombre="Máximo del mejor operador", fuente="src/selector.cpp", seccion="14")
    N.pon("ap.ventana", int(q["--aos-window"]), "premios", 0, nombre="Premios que recuerda de cada operador", **guion)
    N.pon("ap.linaje", int(q["--lineage"]), "antepasados", 0, nombre="Antepasados que también cobran", **guion); N.pon("ap.gamma", fijo("lineage_gamma"), "", 1, nombre="Descuento por antepasado (γ)", **conf)
    N.pon("ap.intentos", fijo("max_operator_tries"), "intentos", 0, nombre="Intentos antes de dejar al hijo sin cambio", **conf)
    p = 1 / n
    for k in (1, 2): p += beta * (techo - p); N.pon(f"ap.sube{k}", 100 * p, "%", 0)
