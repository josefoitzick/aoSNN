#!/usr/bin/env python3
"""Nivel sano a media corrida (generación 3750, recursos limitados), uno solo por robot: el examen medio de la mejor de las dos referencias del filtro de las cien mezclas (la uniforme y la de Optuna; en Walker2d son la misma mezcla), con las 40 semillas 801–840.
Se lee de results/sano_media_corrida.txt, una línea «robot valor» por robot. Mientras falte alguno se muestra el de corridas viejas, pero ninguna lectura con cortes (0.50, 0.85, 0.10, 0.05) decide nada de ese robot: el nivel cambia los cortes (23 dic 2026, 13:50).

  python3 analysis/nivel_sano.py escribir <robot>      exige las 40 semillas de las dos referencias en results/azar100_examenes.csv y escribe su línea
"""
import os, sys
VIEJO = {"idp": 34.0, "hopper": 11.6, "walker": 11.0}
_F = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results/sano_media_corrida.txt")
NUEVO = {l.split()[0]: float(l.split()[1]) for l in open(_F) if l.strip() and not l.startswith("#")} if os.path.exists(_F) else {}
SANO = {**VIEJO, **NUEVO}
DE = ", ".join(f"{r} {'filtro, 40 semillas' if r in NUEVO else 'corridas viejas'}" for r in SANO)
NOMBRE = {"idp": "el péndulo", "hopper": "Hopper", "walker": "Walker2d"}


def sin_nivel(robots=("idp", "hopper", "walker")):
    """Robots cuyo nivel todavía es el viejo: con ellos ninguna regla con cortes decide."""
    return [f"nivel sano de {NOMBRE[r]} con 40 semillas" for r in robots if r not in NUEVO]


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "escribir" or sys.argv[2] not in VIEJO: sys.exit(__doc__)
    import csv
    r = sys.argv[2]; X = {}
    for l in csv.DictReader(open(os.path.join(os.path.dirname(_F), "azar100_examenes.csv"))):
        if l["robot"] == r and l["mezcla"] in ("uniforme", "optuna") and 801 <= int(l["semilla"]) <= 840: X.setdefault(l["mezcla"], {})[int(l["semilla"])] = float(l["examen_m"])
    REF = ("uniforme",) if r == "walker" else ("uniforme", "optuna")           # en Walker2d la mezcla que eligió Optuna es la uniforme
    if any(len(X.get(b, {})) != 40 for b in REF): sys.exit(f"{r}: faltan semillas ({', '.join(f'{b} {len(X.get(b, {}))} de 40' for b in REF)}); no se escribe nada")
    m = {b: sum(X[b].values()) / 40 for b in REF}; b = max(m, key=m.get); L = [l for l in open(_F) if l.strip() and l.split()[0] != r] if os.path.exists(_F) else []
    with open(_F + ".nuevo", "w") as f: f.writelines(L); f.write(f"{r} {m[b]:.4f}\n")
    os.replace(_F + ".nuevo", _F); print(f"{r}: " + ", ".join(f"{k} {v:.2f}" for k, v in m.items()) + f" → nivel sano {m[b]:.4f} ({b})")
