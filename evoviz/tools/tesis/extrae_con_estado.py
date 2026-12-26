#!/usr/bin/env python3
"""Resume el entrenamiento y la prueba del Q-learning tabular (capítulo 6, AOS con estado) y lo deja chico en evoviz/tesis/datos/.

    python3 extrae_con_estado.py

  q_tandas.csv    cuánto rindió cada tanda del entrenamiento, a media corrida. con: con cuántas medias corridas se había hecho la tabla que obedecía (0: decidía al azar);
                  antes: cuántas medias corridas de entrenamiento se habían gastado hasta ahí; nivel y error (estándar), en segundos o metros; fracasan: cuántas de sus
                  corridas quedan bajo la mitad de lo que da Optuna a media corrida. En el doble péndulo no hay tanda 1: esas 40 las gastó la primera versión del
                  método, y la tabla que obedeció la tanda 2 se hizo con ellas y con las 100 al azar (140). La definitiva ya no las usa (sección 58.2)
  q_apoyo.csv     cuántas decisiones respaldan cada casilla de la última tabla. ventaja: valor del operador que pide menos el promedio de los once; final: 1 si es la definitiva
  q_visitas.csv   cuántas decisiones cayeron en cada casilla, con el operador que pide la tabla. de: «prueba» (corridas enteras desde las 10 peores mezclas) o
                  «entrenamiento» (la última tanda, que además decidía al azar 10 de cada 100 veces)
  q_firme.csv     qué tan firme es lo que pide la casilla en que la red pasa más tiempo: sorteando 2000 veces las primeras corridas del entrenamiento, en cuántas de cada 100 pide
                  lo mismo que la tabla definitiva, según cuántas corridas se usen (sólo el doble péndulo: en Hopper y Walker2d las tandas confirman lo que ya pedía la tabla)
  q_alcance.csv   de cada 100 repeticiones de la prueba, en cuántas se vería una ventaja sobre el AOS sin estado (AP), según su tamaño y las semillas por mezcla. Sin tamaño
                  en la columna ventaja: con la que supone la sección 62.4. «regla»: en Hopper, en Walker2d o en los dos juntos, que es lo que pide la 62.6
  q_lectura.csv   el día en que se leyó Walker2d; existe sólo cuando el lector ya terminó (lo usa la línea de tiempo de la introducción)

Casillas de 0 a 8: 3 × (neuronas: hasta 1.25 veces las iniciales, hasta 3, más) + (conexiones: hasta 0.5 veces, hasta 0.9, más).

CUANDO LLEGUE WALKER2D (27 de diciembre). El lector de neat-snn/logs/trabajo/espera_25dic/lectores/walker_rlqn/ deja todo en su carpeta salida/. Lo demás lo hace
neat-snn/logs/trabajo/espera_25dic/llegada_walker/lleva.sh: copia los datos a su lugar, corre los extractores (éste entre ellos), construye y revisa. Las figuras y las
tablas se completan solas; estas frases de tesis/contenido/con_estado/ se cambian a mano, con lo que haya salido (las de los otros capítulos, en el LEEME de esa carpeta):
       en los cuatro        estado y llega (q_tabla, q_entrenamiento, peores10_detalle, q_operadores); corridas y datos, que nombran sólo dos robots
       q_tabla              respuesta; el final del Pie («Walker2d no ha terminado.»); en Ojo, «En Walker2d pide invertir signo desde las primeras 100 medias corridas.»
       q_entrenamiento      respuesta; el final del Pie («En Walker2d faltan tandas.»); en Qué muestra, «En Walker2d se ha leído una tanda»; en Se puede escribir, lo que costó
       peores10_detalle     respuesta («en los dos robots leídos»); el final del Pie; en Qué muestra, «en los dos robots» y «en esos dos robots»; Se puede y No se puede escribir
       q_operadores         respuesta; el final del Pie («Walker2d está pendiente.»); Qué muestra
       hilo_con_estado      lo que costó, los niveles, «en los dos robots», la diferencia con el AOS sin estado (AP) y Cómo termina
       confirmacion         en No se puede escribir, «mientras falte Walker2d»
     Claves para Walker2d, con el mismo nombre que las de Hopper: qtab.walker.*, qent.walker.* (t1 a t4: sus cuatro tandas), p10d.walker.* y p10.walker.rlqn. Para lo que
     costó entrenarlo, gasto.walker.rlqn (es lo mismo que qtab.walker.corridas).
"""
import csv
import math
import os
import re
from datetime import date

import numpy as np
import pandas as pd

from estilo import LOS3, NEAT, ORDEN_DATOS, ROBOTS, TESIS

TRABAJO = NEAT / "logs/trabajo"
ENTRENA = TRABAJO / "espera_25dic/entrenamiento/datos/xi"                          # el registro de los tres robots y las corridas de Hopper y de Walker2d, traídos de xi el 25 de diciembre
REGISTROS = [ENTRENA / "registro_entrenamiento_qn.txt", *(NEAT / f"logs/rl/qn_{r}.out" for r in LOS3)]                             # el último que exista manda
CASILLAS = {"hopper": TRABAJO / "lectura_hopper/salida/casillas.csv", "walker": TRABAJO / "espera_25dic/lectores/walker_rlqn/salida/casillas.csv"}
TABLA = re.compile(r"\bqn (\w+) tabla (?:con (\d+) episodios, antes de la tanda (\d)|final, con (\d+) episodios|tras la tanda (\d))")
FILA = re.compile(r"neuronas (.+?)\s+conexiones (.+?)\s+decisiones\s+(\d+)\s+mejores: (\w+) ([+-][\d.]+)")
TANDA = re.compile(r"tanda (\d): +(\d+) episodios, examen +([\d.]+) ± ([\d.]+) \w, bajo la mitad del nivel sano: (\d+) %")
NEURONAS, CONEXIONES = ("hasta 1.25 x", "1.25 a 3 x", "más de 3 x"), ("hasta 0.5 x", "0.5 a 0.9 x", "más de 0.9 x")
CORRIDA, AZAR, TANDA_DE = 49, 100, 40                                             # decisiones que se anotan en una media corrida; medias corridas al azar con que parte el entrenamiento; las de cada tanda
corta = lambda f: str(f.relative_to(NEAT.parent))                                 # noqa: E731


def registro(r: str) -> list:
    """Las tablas de ese robot que anotó el entrenador, en orden: [dict(con, antes_de, final, casillas, tandas, fuente)]. La misma puede estar dos veces: el entrenador las vuelve a escribir
    al retomar. La primera del doble péndulo («tras la tanda 1») no dice con cuántas corridas se hizo; salen de sus decisiones."""
    T = []
    for f in REGISTROS:
        if not f.exists(): continue
        nuevas, robot = [], ""
        for l in f.read_text(encoding="utf-8").splitlines():
            if m := TABLA.search(l): robot = m[1]; nuevas.append(dict(con=int(m[2] or m[4] or 0), antes_de=int(m[3] or 5) if not m[5] else int(m[5]) + 1, final=bool(m[4]), casillas={}, tandas={}, fuente=corta(f))) if robot == r else None
            elif re.search(r"\bqn \w+ tabla ", l): raise SystemExit(f"{f}: una tabla que no sé leer: {l}")
            elif robot == r and (m := FILA.search(l)): nuevas[-1]["casillas"][3 * NEURONAS.index(m[1].strip()) + CONEXIONES.index(m[2].strip())] = (int(m[3]), m[4], float(m[5]))
            elif robot == r and (m := TANDA.search(l)): nuevas[-1]["tandas"][int(m[1])] = (int(m[2]), float(m[3]), float(m[4]), int(m[5]))
        for t in nuevas: t["con"] = t["con"] or sum(n for n, _, _ in t["casillas"].values()) // CORRIDA
        if nuevas and (not T or nuevas[-1]["con"] >= T[-1]["con"]): T = nuevas
    return T


def mitad(r: str) -> float:
    """La mitad de lo que da Optuna a media corrida (en Walker2d es la uniforme): bajo eso, una corrida fracasa."""
    t = pd.read_csv(NEAT / "results/azar100_examenes.csv"); x = t[(t.robot == r) & (t.mezcla == ("uniforme" if r == "walker" else "optuna"))].examen_m; assert len(x) == 40, (r, len(x)); return float(x.mean()) / 2


def crudas(r: str, tanda: int) -> list:
    """El examen de cada corrida de una tanda, en segundos o metros, si está en este computador."""
    if tanda == 0:
        t = pd.read_csv(NEAT / "results/rl_episodios.csv"); return t[(t.robot == r) & (t.algo == "azar")].examen.tolist()
    fs = (ENTRENA / f"crudo/runs_cluster/AR_RLqn{tanda}_{r}_{r}/{ROBOTS[r].entorno}").glob("*/s*/generalization.txt")
    return [float(re.search(r"^test_mean=(.+)$", f.read_text(), re.M)[1]) / ROBOTS[r].por_unidad for f in fs]


def tandas() -> list:
    F = []
    for r in LOS3:
        T, bajo, con = registro(r), mitad(r), {}
        for t in T: con.setdefault(t["antes_de"], t["con"])                        # la que obedeció una tanda es la primera anotada antes de ella: las otras son la misma cuenta, hecha al retomar
        for k, (n, nivel, error, mal) in sorted(T[-1]["tandas"].items()):
            x = crudas(r, k); de, mal = T[-1]["fuente"], round(mal * n / 100)       # el registro da el porcentaje bajo la mitad de su nivel sano, que sólo en Hopper no es el de Optuna; ahí están las corridas
            if len(x) == n:                                                        # si están las corridas, sus decimales en vez de los del registro
                assert abs(np.mean(x) - nivel) < 0.06, (r, k, np.mean(x), nivel); mal = int((np.array(x) < bajo).sum())
                nivel, error, de = np.mean(x), np.std(x, ddof=1) / math.sqrt(n), "neat-snn/results/rl_episodios.csv" if k == 0 else corta(ENTRENA / f"crudo/runs_cluster/AR_RLqn{k}_{r}_{r}")
            elif r == "hopper": raise SystemExit(f"Hopper, tanda {k}: faltan sus corridas y el registro cuenta los fracasos con otro nivel")
            F.append((r, k, con[k] if k else 0, AZAR + TANDA_DE * (k - 1) if k else 0, n, nivel, error, mal, de))
            print(f"  {r:<7} tanda {k}: tabla hecha con {F[-1][2]:>3}, gastadas antes {F[-1][3]:>3}  n {n:>3}  {nivel:5.2f} ± {error:.2f} {ROBOTS[r].unidad}, fracasan {mal:>2} de {n}")
    return F


def apoyo() -> list:
    return [(r, c, n, o, v, T["con"], int(T["final"]), T["fuente"]) for r in LOS3 for T in registro(r)[-1:] for c, (n, o, v) in sorted(T["casillas"].items())]


def visitas() -> list:
    F = []
    for r in LOS3:
        if r in CASILLAS and CASILLAS[r].exists():
            t = pd.read_csv(CASILLAS[r]); n = t.groupby(["mezcla", "semilla"]).ngroups; assert t.decisiones.sum() == 100 * n, (r, t.decisiones.sum(), n)
            F += [(r, c, ORDEN_DATOS[o], k, n, "prueba", corta(CASILLAS[r])) for (c, o), k in t.groupby(["casilla", "operador"]).decisiones.sum().items()]
            continue
        T = registro(r)
        if not T[-1]["final"]: print(f"  {r}: pendiente, falta la tabla final"); continue
        antes = T[-2]["casillas"]; corridas = T[-1]["con"] - T[-2]["con"]           # la última tanda: lo que le agregó a la tabla final. Obedecía la tabla anterior
        F += [(r, c, antes[c][1], n - antes[c][0], corridas, "entrenamiento", T[-1]["fuente"]) for c, (n, _, _) in sorted(T[-1]["casillas"].items()) if n > antes[c][0]]
    return F


def firme() -> list:
    t = pd.read_csv(TRABAJO / "espera_25dic/entrenamiento/salida/remuestra_idp.csv"); t = t[(t.manera == "orden") & (t.corridas <= 100)]        # las 100 que decidían al azar
    return [("idp", int(q.corridas), 100 * float(q.frec_el_de_la_final), "neat-snn/logs/trabajo/espera_25dic/entrenamiento/salida/remuestra_idp.csv") for q in t.itertuples()]


# --------------------------------------------------------------------------------------------------------- ¿qué diferencia se alcanza a ver?

ENSAYOS, VENTAJAS = 20_000, (0, 5, 10, 15, 20, 25, 30, 35, 40)                     # en % sobre AP


def ap(r: str) -> list:
    """Los 5 exámenes de AP en cada una de las 10 peores mezclas. 5 corridas se apartan de su propio promedio menos que del verdadero: se corrige con la raíz de 5/4."""
    t = pd.concat([pd.read_csv(f) for f in sorted((NEAT / "results").glob("peores10_*.csv"))]).drop_duplicates(["robot", "mezcla", "brazo", "semilla"])
    X = [g.sort_values("semilla").examen.to_numpy(float)[:5] for _, g in t[(t.robot == r) & (t.brazo == "ap")].groupby("mezcla")]; assert [len(x) for x in X] == [5] * 10
    return [np.clip(x.mean() + (x - x.mean()) * math.sqrt(5 / 4), 0.05, None) for x in X]


def se_ve(X: dict, veces: dict, semillas: int, azar, cualquiera: bool = False) -> float:
    """De cada 100 repeticiones, en cuántas el intervalo de 97.5 % de la razón (t de los 10 logaritmos, sección 58) queda entero sobre 1, si el método rinde «veces» lo de AP
    con su misma dispersión. Con varios robots: promedio de sus promedios y grados de libertad de Welch, como en la sección 62.1. cualquiera: basta con que gane en uno de ellos
    o en todos juntos, que es lo que pide la 62.6."""
    from scipy.stats import t
    M, V = [], []
    for r, x in X.items():
        s = lambda: np.stack([m[azar.integers(0, 5, (ENSAYOS, semillas))].mean(1) for m in x], 1)                                   # noqa: E731, B023
        L = np.log(veces[r] * s() / s()); M.append(L.mean(1)); V.append(L.var(1, ddof=1) / L.shape[1])

    def gana(m, v): gl = v.sum(0) ** 2 / (v ** 2 / 9).sum(0); return m.mean(0) > t.ppf(0.9875, gl) * np.sqrt(v.sum(0)) / len(m)
    M, V = np.array(M), np.array(V); G = gana(M, V)
    if cualquiera: G = np.any([G, *(gana(M[[k]], V[[k]]) for k in range(len(M)))], axis=0)
    return 100 * float(G.mean())


def alcance() -> list:
    azar, X, F = np.random.default_rng(7), {r: ap(r) for r in LOS3}, []; nivel = {r: np.mean([x.mean() for x in X[r]]) for r in X}
    for r in LOS3:
        for s in (5, 10): F += [(r, s, v, v / 100 * nivel[r], se_ve({r: X[r]}, {r: 1 + v / 100}, s, azar)) for v in VENTAJAS]
    supuesto = {"hopper": 1.0, "walker": 1.3}                                      # la ventaja en metros que supone la sección 62.4
    for quienes in (("hopper",), ("walker",), ("hopper", "walker")):
        for s in (5, 10): F.append(("+".join(quienes), s, None, supuesto[quienes[0]] if len(quienes) == 1 else None, se_ve({r: X[r] for r in quienes}, {r: 1 + supuesto[r] / nivel[r] for r in quienes}, s, azar)))
    los2 = {r: X[r] for r in supuesto}
    for s in (5, 10): F.append(("regla", s, None, None, se_ve(los2, {r: 1 + supuesto[r] / nivel[r] for r in los2}, s, azar, True)))
    F.append(("regla.nada", 10, None, None, se_ve(los2, dict.fromkeys(los2, 1.0), 10, azar, True)))                                 # sin ventaja: cuántas veces se diría que sí por azar
    for f in F[-9:]: print(f"  ventaja supuesta en la 62.4, {f[0]}, {f[1]} semillas: se vería {f[4]:.1f} de cada 100 veces")
    return F


def main():
    D = TESIS / "datos"; D.mkdir(parents=True, exist_ok=True)
    for nombre, columnas, filas in (("q_tandas", "robot tanda con antes corridas nivel error fracasan fuente", tandas()), ("q_apoyo", "robot casilla decisiones operador ventaja corridas final fuente", apoyo()),
                                    ("q_visitas", "robot casilla operador decisiones corridas de fuente", visitas()), ("q_firme", "robot corridas de_cada_100 fuente", firme()),
                                    ("q_alcance", "robots semillas ventaja en_unidades se_ve", alcance())):
        with open(D / f"{nombre}.csv", "w", newline="", encoding="utf-8") as g:
            w = csv.writer(g); w.writerow(columnas.split()); w.writerows([round(x, 4) if isinstance(x, float) else x for x in f] for f in filas)
        print(D / f"{nombre}.csv", len(filas), "filas")
    hecho = CASILLAS["walker"].with_name("hecho")                                 # lo último que escribe el lector: su hora es la de la lectura
    if hecho.exists(): (D / "q_lectura.csv").write_text(f"robot,fecha,fuente\nwalker,{date.fromtimestamp(hecho.stat().st_mtime)},{corta(hecho)}\n", encoding="utf-8"); print(D / "q_lectura.csv")


if __name__ == "__main__": os.nice(10); main()
