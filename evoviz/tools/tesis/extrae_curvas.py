#!/usr/bin/env python3
"""Curva de aprendizaje de cada método desde las 10 peores mezclas (metodología, secciones 35, 58 y 62.7). De test.csv de cada corrida toma, cada 375 generaciones, el nivel de la mejor red
de la generación en 20 episodios que no se usan para elegir, y escribe evoviz/tesis/datos/curvas_p10.csv: una fila por corrida, en segundos o metros. Las corridas están en neat-snn/logs/trabajo,
que no va al repositorio; el CSV sí. Cuando lleguen otras se dejan en p10_xi/<robot>/ (mismo nombre de carpeta que en el servidor) y se corre de nuevo."""
from pathlib import Path

import pandas as pd

from estilo import ROBOTS

RAIZ = Path(__file__).resolve().parents[3]; TRABAJO = RAIZ / "neat-snn/logs/trabajo"
CARPETAS = [(TRABAJO / "entradas/replica/traidas/mullo", c) for c in ("AR_P10_idp_idp", "AR_P10ap_idp_idp", "AR_P10ref_idp_idp", "AR_P10_hopper_hopper", "AR_P10ap_hopper_hopper", "AR_P10ref_hopper_hopper",
                                                                      "AR_P10_walker_walker", "AR_P10u_walker_walker", "AR_P10ap_walker_walker")]
CARPETAS += [(TRABAJO / "p10_xi" / r, f"AR_P10{b}_{r}_{r}") for r in ("idp", "hopper", "walker") for b in ("rlqn", "ref")]
GENS = list(range(375, 7501, 375))


def main():
    F = {}
    for base, c in CARPETAS:
        r = c.rsplit("_", 1)[1]
        for f in sorted((base / c).glob("*/*/s*/test.csv")):
            carpeta, s = f.parts[-3], int(f.parts[-2][1:]); mezcla, brazo = carpeta.split("__") if "__" in carpeta else ("", carpeta)
            t = pd.read_csv(f).drop_duplicates("gen", keep="last").set_index("gen").probe_gen_best
            if t.index.max() < GENS[-1]: continue                                                        # sólo corridas terminadas
            F[r, brazo, mezcla, s] = [round(t[g] / ROBOTS[r].por_unidad, 3) for g in GENS]
    T = pd.DataFrame([(*k, *v) for k, v in sorted(F.items())], columns=["robot", "brazo", "mezcla", "semilla", *(f"g{g}" for g in GENS)])
    sal = RAIZ / "evoviz/tesis/datos/curvas_p10.csv"; T.to_csv(sal, index=False); print(f"{sal.relative_to(RAIZ)}: {len(T)} corridas"); print(T.groupby(["robot", "brazo"]).size().to_string())


if __name__ == "__main__": main()
