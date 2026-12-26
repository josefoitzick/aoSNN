"""Capítulo 6: cuánto rinde cada método durante la corrida, y no sólo al final (metodología, sección 62.7).

    curva.<robot>.<metodo>            promedio de la corrida entera: 20 mediciones por corrida, una cada 375 generaciones       curva.<robot>.<metodo>.comienzo   lo mismo en el primer cuarto
    curva.<robot>.<a>_<b>[.regla]     a / b, mezcla por mezcla, con 95 % (.regla: 97.5 %)                                        curva.<robot>.<a>_<b>.resta       a − b, en segundos o metros
    curva.<robot>.<a>_<b>.mezclas     en cuántas mezclas va a más arriba que b
    curva.<robot>.<metodo>.final      promedio de las tres últimas mediciones                                                    curva.<robot>.rlqn.alcanza       generación en que pasa por el nivel final de AP, con 95 %
"""
import numpy as np

from banco import control, numeros
from estilo import LOS3, METODOS, ROBOTS

BRAZO = {"mala": "fija", "uniforme": "uniforme", "ap": "ap", "rlqn": "rlqn"}; GENS = list(range(375, 7501, 375)); COLS = [f"g{g}" for g in GENS]
LLEGA = {"idp": "", "walker": "27 de diciembre"}


def curvas(N, robot: str, metodo: str) -> dict:
    """{mezcla: tabla de 5 corridas × 20 mediciones}; vacío si faltan corridas."""
    T = N.csv("evoviz/tesis/datos/curvas_p10.csv").fillna({"mezcla": ""}); g = T[(T.robot == robot) & (T.brazo == BRAZO[metodo])].sort_values("semilla")
    D = {m: x.head(5)[COLS].to_numpy(float) for m, x in g.groupby("mezcla")}
    return D if sum(map(len, D.values())) >= 50 else {}


def suave(y: np.ndarray) -> np.ndarray: return np.convolve(np.r_[y[0], y, y[-1]], np.ones(3) / 3, "valid")


def linea(D: dict) -> np.ndarray:
    """La curva promedio, cada mezcla con el mismo peso; cada punto junta tres mediciones seguidas."""
    return suave(np.mean([x.mean(0) for x in D.values()], 0))


def banda(D: dict, veces: int = 4000) -> tuple:
    """Intervalo de 95 % de la curva: sortea mezclas y, dentro de cada una, corridas."""
    az = np.random.default_rng(7); X = np.stack(list(D.values())); k, s = X.shape[:2]
    i = az.integers(0, k, (veces, k)); j = az.integers(0, s, (veces, k, s)); Y = X[i[:, :, None], j].mean((1, 2))
    return tuple(np.percentile(np.apply_along_axis(suave, 1, Y), (2.5, 97.5), 0))


def alcanza(y: np.ndarray, nivel: float) -> float | None:
    """Generación en que la curva pasa por ese nivel."""
    i = int(np.argmax(y >= nivel))
    if y[i] < nivel: return None
    return GENS[0] * nivel / y[0] if i == 0 else GENS[i - 1] + 375 * (nivel - y[i - 1]) / (y[i] - y[i - 1])


def cruce(A: dict, B: dict, veces: int = 6000) -> tuple | None:
    """Intervalo de 95 % de la generación en que A pasa por el nivel final de B: sortea mezclas, las mismas para los dos, y dentro de cada una sus corridas. None si muchas veces no llega."""
    az = np.random.default_rng(2); K = sorted(set(A) & set(B)); a, b = (np.stack([D[m] for m in K]) for D in (A, B)); k, s = a.shape[:2]; i = az.integers(0, k, (veces, k))[:, :, None]
    Ya, Yb = (X[i, az.integers(0, s, (veces, k, s))].mean((1, 2)) for X in (a, b)); g = [alcanza(suave(y), v) for y, v in zip(Ya, Yb[:, 17:].mean(1))]
    lo, hi = np.percentile([np.inf if x is None else x for x in g], (2.5, 97.5), method="nearest"); return None if np.isinf(hi) else (round(lo, -2), round(hi, -2))


@numeros
def durante(N):
    for r in LOS3:
        R = ROBOTS[r]; C = {m: curvas(N, r, m) for m in BRAZO}; de = dict(seccion="62.7", fuente="evoviz/tesis/datos/curvas_p10.csv")
        for m, D in C.items():
            for cola, corte, que in (("", slice(0, 20), "promedio de la corrida"), (".comienzo", slice(0, 5), "primer cuarto de la corrida"), (".final", slice(17, 20), "tres últimas mediciones")):
                N.media(f"curva.{r}.{m}{cola}", {k: x[:, corte].mean(1) for k, x in D.items()}, R.unidad, completa=50, **de, nombre=f"{METODOS[m].nombre}, {R.nombre}, {que}", llega=LLEGA.get(r, "") if m == "rlqn" else "")
        P = {m: {k: x.mean(1) for k, x in D.items()} for m, D in C.items()}
        for a, b in (("rlqn", "ap"), ("rlqn", "uniforme"), ("ap", "uniforme"), ("ap", "mala")):
            que = f"{METODOS[a].nombre} / {METODOS[b].nombre}, {R.nombre}, promedio de la corrida, mezcla por mezcla"
            N.razon(f"curva.{r}.{a}_{b}", P[a], P[b], **de, nombre=que); N.razon(f"curva.{r}.{a}_{b}.regla", P[a], P[b], 97.5, **de, nombre=f"{que}, intervalo de 97.5 %")
            N.resta(f"curva.{r}.{a}_{b}.resta", P[a], P[b], R.unidad, 97.5, **de)
            K = sorted(set(P[a]) & set(P[b])); N.cuenta(f"curva.{r}.{a}_{b}.mezclas", sum(P[a][k].mean() > P[b][k].mean() for k in K) if K else None, len(K) or None, **de, nombre=f"Mezclas en que va más arriba {METODOS[a].nombre} que {METODOS[b].nombre}, {R.nombre}")
        g = alcanza(linea(C["rlqn"]), np.mean([x[:, 17:].mean() for x in C["ap"].values()])) if C["rlqn"] else None
        N.pon(f"curva.{r}.rlqn.alcanza", None if g is None else round(g, -2), "", 0, ic=None if g is None else cruce(C["rlqn"], C["ap"]), **de, nombre=f"Generación en que el AOS con estado pasa por el nivel final del AOS sin estado, {R.nombre}")


# Lo que dice docs/metodologia-aos.md: «python3 banco.py --comprobar» avisa si el banco da otra cosa
for clave, v, *ic in (("curva.hopper.mala", 4.1), ("curva.hopper.ap", 10.0), ("curva.hopper.uniforme", 11.1), ("curva.hopper.rlqn", 12.0), ("curva.hopper.rlqn_ap.regla", 1.20, 1.07, 1.35), ("curva.hopper.rlqn_ap.resta", 2.0, 0.7, 3.2),
                      ("curva.hopper.rlqn_uniforme.regla", 1.08, 0.99, 1.19), ("curva.hopper.rlqn.comienzo", 8.7), ("curva.hopper.ap.comienzo", 6.1), ("curva.hopper.ap.final", 12.5), ("curva.hopper.rlqn.alcanza", 3200, 1700, 6300)):
    control("62.7", clave, v, *ic)
