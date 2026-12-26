"""Apoyo, Operadores. Lo que pide cada método, de cada 100 hijos (evoviz/tesis/datos/op_reparto.csv, que arma extrae_operadores.py).

    op.<robot>.<metodo>.<operador>    en cuántos pide ese operador, promedio de la corrida        op.<robot>.<metodo>.ninguno     cuántos nacen sin operador
    op.<robot>.<metodo>.primero       en cuántas de cada 100 generaciones el más pedido es el que más pide en promedio
    op.<robot>.<metodo>.segundo       lo que pide para el segundo de su lista
"""
from banco import numeros
from estilo import LOS3, METODOS, OPERADORES, ROBOTS

METODOS_OP = ("estandar", "uniforme", "optuna", "ap", "rlqn")
LLEGA = {("walker", "rlqn"): "27 de diciembre"}


@numeros
def reparto(N):
    T = N.csv("evoviz/tesis/datos/op_reparto.csv").set_index(["robot", "metodo", "operador"]).sort_index()
    for r in LOS3:
        for m in METODOS_OP:
            es_de = "uniforme" if (r, m) == ("walker", "optuna") else m                                    # en Walker2d la mezcla que eligió Optuna es la uniforme
            hay = (r, es_de) in T.index.droplevel("operador"); t = T.loc[(r, es_de)] if hay else None
            n = int(t.corridas.iloc[0]) if hay and t.corridas.notna().iloc[0] else None
            meta = dict(n=n, fuente=t.fuente.iloc[0] if hay else "", seccion="58" if m == "rlqn" else "14", llega=LLEGA.get((r, m), ""))
            de = f"{METODOS[m].nombre}, {ROBOTS[r].nombre}"
            for o, (nombre, _) in OPERADORES.items():                                                      # en la ficha se nombran sólo los que un AOS carga; los demás están en la figura
                N.pon(f"op.{r}.{m}.{o}", t.pide[o] if hay else None, "%", 0, nombre=f"{de}: pide {nombre}" if m in ("ap", "rlqn") and hay and t.pide[o] > 100 / 9 else "", **meta)
            if m == "rlqn": N.pon(f"op.{r}.{m}.ninguno", 0 if hay else None, "%", 0, **meta)               # sortea sólo entre los que ese hijo puede recibir
            else: N.pon(f"op.{r}.{m}.ninguno", t.recibe["ninguno"], "%", 0, nombre=f"{de}: hijos que nacen sin operador" if m == "ap" else "", **meta)
            if not hay: N.pon(f"op.{r}.{m}.segundo", None, "%", 0, **meta); continue
            p = t.pide.drop("ninguno", errors="ignore").sort_values(ascending=False); N.pon(f"op.{r}.{m}.segundo", p.iloc[1], "%", 0, **meta)
            if m in ("ap", "rlqn"): N.pon(f"op.{r}.{m}.primero", t.primero[p.index[0]], "%", 0, nombre=f"{de}: generaciones en que lo más pedido es {OPERADORES[p.index[0]][0]}", **meta)
