"""Capítulo 2, Lo que hay que saber: figuras y tablas."""
from estilo import Tabla, tabla


@tabla("ap")
def t_ap(N):
    F = [("n", "Operadores entre los que elige", f"{N['ap.n']:v}"),
         ("p mín", "Lo menos que recibe cada operador", N["ap.pmin"]),
         ("p máx", "Lo más que recibe el de mejor nota", N["ap.pmax"]),
         ("β", "Cuánto se acerca a esos dos valores en cada generación", N["ap.beta"]),
         ("V", "Premios que recuerda de cada operador", f"{N['ap.ventana']:v}"),
         ("k", "Antepasados que también cobran", f"{N['ap.linaje']:v}"),
         ("γ", "Lo que se descuenta por cada antepasado hacia atrás", N["ap.gamma"]),
         ("", "Operadores que prueba antes de dejar al hijo sin cambio", f"{N['ap.intentos']:v}")]
    return Tabla(columnas=["Símbolo", "Qué es", "Valor"], filas=F, alinea="llr", nota="Los mismos valores en los tres robots y con cualquier mezcla de partida.")
