"""Nivel sano a media corrida (generación 3750, recursos limitados), uno solo por robot: el examen medio de la mejor referencia del filtro de las cien mezclas (Optuna; en Walker2d, la que quede arriba) con 40 semillas.
Se lee de results/sano_media_corrida.txt, una línea «robot valor» por robot. Mientras falte alguno se usa el de corridas viejas. Es sólo la escala con que se juntan robots y partidas: no cambia quién gana."""
import os
VIEJO = {"idp": 34.0, "hopper": 11.6, "walker": 11.0}
_F = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results/sano_media_corrida.txt")
NUEVO = {l.split()[0]: float(l.split()[1]) for l in open(_F) if l.strip() and not l.startswith("#")} if os.path.exists(_F) else {}
SANO = {**VIEJO, **NUEVO}
DE = ", ".join(f"{r} {'filtro, 40 semillas' if r in NUEVO else 'corridas viejas'}" for r in SANO)
