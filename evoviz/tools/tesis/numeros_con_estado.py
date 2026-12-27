"""Capítulo 6, AOS con estado. Claves «p10»: las corridas enteras que parten de las 10 peores de las cien mezclas al azar.

    p10.<robot>.<metodo>              nivel, con su intervalo        p10.<robot>.<metodo>.fracasos      corridas bajo la mitad de Optuna, «2 de 50»
    p10.<robot>.<a>_<b>               a / b, mezcla por mezcla       p10.<robot>.<metodo>.neuronas      neuronas al final (mediana); .conexiones, igual
    gasto.<robot>.rlqn, gasto.optuna  medias corridas que se gastaron antes
"""
import numpy as np

from banco import control, numeros
from estilo import LOS3, METODOS, ROBOTS

BRAZOS = {"mala": "fija", "uniforme": "uniforme", "ap": "ap", "rlqn": "rlqn"}        # parten de cada una de las 10 mezclas: 10 × 5 corridas
LINEAS = {"estandar": "estandar", "optuna": "optuna", "mejor": "mejor"}              # no dependen de la mezcla mala: 40 corridas
SECCION = {"idp": "35.2, 58.3", "hopper": "35.3, 58.5", "walker": "35, 58.7"}
NOMBRE = {**{m: METODOS[m].nombre for m in METODOS}, "mejor": "Mejor mezcla fija conocida"}


def _brazo(N, robot: str, brazo: str):
    T = N.csv("results/peores10_*.csv").fillna({"mezcla": ""}).drop_duplicates(["robot", "mezcla", "brazo", "semilla"])
    return T[(T.robot == robot) & (T.brazo == brazo)].sort_values("semilla")


def corridas(N, robot: str, brazo: str, columna: str = "examen") -> dict:
    """{mezcla: valores} de un brazo; las líneas de referencia quedan bajo la clave "". Por mezcla, las 5 primeras semillas, como pide la regla."""
    return {m: (g if m == "" else g.head(5))[columna].to_numpy(float) for m, g in _brazo(N, robot, brazo).groupby("mezcla")}


def archivos(N, robot: str, *brazos) -> str:
    """De qué archivos salen esos brazos: el nombre dice en qué máquina se corrieron."""
    return ", ".join(f"results/{a}" for a in sorted({a for b in brazos for a in _brazo(N, robot, b).archivo}))


@numeros
def peores10(N):
    for r in LOS3:
        R = ROBOTS[r]; D = {}
        for m, brazo in {**BRAZOS, **LINEAS}.items():
            completa, x = 40 if m in LINEAS else 50, corridas(N, r, brazo)
            if sum(map(len, x.values())) >= completa: D[m] = x
            nota = ""
            if r == "walker" and m == "optuna": D[m] = x = D["uniforme"]; completa = 50; nota = " (es la uniforme: Optuna la eligió)"
            llega = {("walker", "rlqn"): "27 de diciembre", ("walker", "estandar"): "29 de diciembre", ("walker", "mejor"): "29 de diciembre"}.get((r, m), "")
            de = dict(seccion=SECCION[r], fuente=archivos(N, r, "uniforme" if nota else brazo))
            N.media(f"p10.{r}.{m}", x, R.unidad, completa=completa, **de, nombre=f"{NOMBRE[m]}, {R.nombre}{nota}", llega=llega)
            if m == "mejor": continue
            for c in ("neuronas", "conexiones"):
                brazo_c = "uniforme" if nota else brazo; v = np.concatenate(list(corridas(N, r, brazo_c, c).values())) if m in D else None
                N.pon(f"p10.{r}.{m}.{c}", None if v is None else np.median(v), c, 0, n=0 if v is None else len(v), **de)
        mitad = N[f"p10.{r}.optuna"].valor / 2
        for m in (*BRAZOS, "estandar", "optuna"):
            v = np.concatenate(list(D[m].values())) if m in D else None
            N.cuenta(f"p10.{r}.{m}.fracasos", None if v is None else int((v < mitad).sum()), None if v is None else len(v), seccion=SECCION[r], fuente=N[f"p10.{r}.{m}"].fuente)
        for a, b in (("rlqn", "mala"), ("rlqn", "ap"), ("rlqn", "uniforme"), ("ap", "mala"), ("ap", "uniforme")):
            que = f"{NOMBRE[a]} / {NOMBRE[b].lower() if b in ('mala', 'uniforme') else NOMBRE[b]}, {R.nombre}, mezcla por mezcla"
            for nivel, cola in ((95, ""), (97.5, ".regla")):                        # 97.5 %: lo que pide la regla de la sección 58.1 para afirmar una ventaja
                N.razon(f"p10.{r}.{a}_{b}{cola}", D.get(a), D.get(b), nivel, seccion=SECCION[r], fuente=archivos(N, r, BRAZOS[a], BRAZOS[b]), nombre=que if not cola else f"{que}, intervalo de 97.5 %")


def entrenado(N, robot: str) -> int | None:
    """Con cuántas medias corridas se hizo su tabla definitiva; None si todavía no está."""
    T = N.csv("evoviz/tesis/datos/q_apoyo.csv"); t = T[(T.robot == robot) & (T.final == 1)]; return int(t.corridas.iloc[0]) if len(t) else None


def gasto_dicho(N) -> str:
    """Lo que costó entrenar el AOS con estado, para una frase: nombra sólo los robots que ya tienen su tabla."""
    a, b = (f"{N[f'gasto.{r}.rlqn']:v}" for r in ("idp", "hopper"))
    if not N.hay("gasto.walker.rlqn"): return f"{a} en el doble péndulo y {b} en Hopper"
    w = f"{N['gasto.walker.rlqn']:v}"; return f"{a} en el doble péndulo y {b} en los otros dos" if w == b else f"{a} en el doble péndulo, {b} en Hopper y {w} en Walker2d"


def gasto_rango(N) -> tuple:
    """Lo mismo, de menos a más: (el mayor, «220 a 260»)."""
    x = sorted((N[f"gasto.{r}.rlqn"] for r in ("hopper", "idp", "walker") if N.hay(f"gasto.{r}.rlqn")), key=float); return x[-1], f"{x[0].v} a {x[-1].v}"


@numeros
def gasto(N):
    """Medias corridas del mismo robot que hicieron falta antes de la comparación."""
    N.pon("gasto.optuna", N.csv("results/optuna20_hopper.csv")[["v0", "v1", "v2"]].size, "medias corridas", 0, seccion="35", nombre="Corridas previas de Optuna, por robot")
    for r, n in (("idp", 220), ("hopper", 260)):
        N.pon(f"gasto.{r}.rlqn", n, "medias corridas", 0, fuente="docs/metodologia-aos.md", seccion="58.2, 58.4", nombre=f"Corridas previas del AOS con estado, {ROBOTS[r].nombre}")
    N.pon("gasto.walker.rlqn", entrenado(N, "walker"), "medias corridas", 0, fuente="evoviz/tesis/datos/q_apoyo.csv", seccion="58.2, 58.4", nombre=f"Corridas previas del AOS con estado, {ROBOTS['walker'].nombre}", llega="27 de diciembre")


# Lo que dice docs/metodologia-aos.md: «python3 banco.py --comprobar» avisa si el banco da otra cosa
for clave, sec, v, *ic in (
        ("p10.idp.mala", "35.2", 2.8, 2.5, 3.3), ("p10.idp.uniforme", "35.2", 16.5, 11.6, 21.8), ("p10.idp.ap", "35.2", 36.9, 33.4, 39.4),
        ("p10.idp.optuna", "35.2", 36.0, 34.4, 37.6), ("p10.idp.estandar", "35.2", 25.4, 21.8, 28.8), ("p10.idp.rlqn", "58.3", 38.6, 37.3, 39.8),
        ("p10.idp.rlqn_mala", "58.3", 13.82, 12.02, 15.88), ("p10.idp.rlqn_ap", "58.3", 1.05, 0.98, 1.13), ("p10.idp.rlqn_uniforme", "58.3", 2.60, 1.83, 3.69),
        ("p10.idp.mala.fracasos", "58.3", 50), ("p10.idp.uniforme.fracasos", "58.3", 28), ("p10.idp.estandar.fracasos", "58.3", 10), ("p10.idp.optuna.fracasos", "58.3", 0),
        ("p10.idp.ap.fracasos", "58.3", 2), ("p10.idp.rlqn.fracasos", "58.3", 0),
        ("p10.idp.mala.neuronas", "35.2", 102), ("p10.idp.uniforme.neuronas", "35.2", 395), ("p10.idp.ap.neuronas", "35.2", 20), ("p10.idp.optuna.neuronas", "35.2", 21), ("p10.idp.estandar.neuronas", "35.2", 380),
        ("p10.hopper.mala", "58.5", 6.0, 4.3, 7.9), ("p10.hopper.uniforme", "58.5", 13.4, 12.0, 14.5), ("p10.hopper.ap", "58.5", 12.3, 11.0, 13.3), ("p10.hopper.rlqn", "58.5", 13.3, 12.6, 14.0),
        ("p10.hopper.optuna", "35.3", 13.5, 12.4, 14.4), ("p10.hopper.mejor", "35.3", 13.3, 12.6, 14.0), ("p10.hopper.estandar", "35.3", 10.8, 9.9, 11.7),
        ("p10.hopper.rlqn_mala.regla", "58.5", 2.42, 1.62, 3.61), ("p10.hopper.rlqn_ap", "58.5", 1.08, 1.00, 1.17), ("p10.hopper.rlqn_ap.regla", "58.5", 1.08, 0.99, 1.18),
        ("p10.hopper.rlqn_uniforme", "58.5", 1.00, 0.90, 1.11), ("p10.hopper.ap_mala", "35.3", 2.24, 1.61, 3.11), ("p10.hopper.ap_uniforme", "35.3", 0.92, 0.84, 1.02),
        ("p10.hopper.mala.fracasos", "58.5", 29), ("p10.hopper.uniforme.fracasos", "58.5", 2), ("p10.hopper.ap.fracasos", "58.5", 3), ("p10.hopper.rlqn.fracasos", "58.5", 0),
        ("p10.hopper.mala.neuronas", "35.3", 540), ("p10.hopper.mala.conexiones", "35.3", 1172), ("p10.hopper.uniforme.neuronas", "35.3", 38), ("p10.hopper.uniforme.conexiones", "35.3", 52),
        ("p10.hopper.ap.neuronas", "35.3", 28), ("p10.hopper.ap.conexiones", "35.3", 158), ("p10.hopper.optuna.neuronas", "35.3", 28), ("p10.hopper.optuna.conexiones", "35.3", 162),
        ("p10.hopper.estandar.neuronas", "35.3", 383), ("p10.hopper.estandar.conexiones", "35.3", 1416),
        ("p10.walker.mala", "lector", 8.0, 6.5, 9.5), ("p10.walker.uniforme", "lector", 11.7, 10.4, 13.0), ("p10.walker.ap", "lector", 10.4, 9.2, 11.5),
        ("p10.walker.ap_mala", "lector", 1.33, 1.11, 1.58), ("p10.walker.ap_uniforme", "lector", 0.89, 0.77, 1.02)):
    control(sec, clave, v, *ic)
