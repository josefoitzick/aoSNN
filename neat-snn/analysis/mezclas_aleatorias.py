#!/usr/bin/env python3
"""Caso 3 (mezcla aleatoria, pedido del profesor 2026-11-24): sortea UNA vez 5 mezclas de los 11 operadores, uniformes sobre el
simplex (Dirichlet(1,...,1)), con piso 0.005 por operador (el mismo del espacio de Optuna) y semilla fija. Mismas mezclas para los
robots y los dos caminos. Escribe data/rates/aleatoria_<k>.txt (una línea, 11 tasas, orden de --probs). No volver a sortear.
  python3 analysis/mezclas_aleatorias.py            (sólo muestra si los archivos ya existen; --write los crea)"""
import os, random, sys
SEED, K, FLOOR = 20261125, 5, 0.005
OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
rng = random.Random(SEED)
for k in range(1, K + 1):
    g = [rng.expovariate(1.0) for _ in OPS]                 # Dirichlet(1) = exponenciales normalizadas
    p = [max(FLOOR, x / sum(g)) for x in g]; p = [x / sum(p) for x in p]
    line = ",".join(f"{x:.6f}" for x in p)
    f = f"data/rates/aleatoria_{k}.txt"
    if "--write" in sys.argv:
        if os.path.exists(f) and open(f).read().strip() != line: sys.exit(f"{f} existe y es distinto: no se sobrescribe")
        open(f, "w").write(line + "\n")
    print(f"aleatoria_{k}: " + "  ".join(f"{o}={x:.3f}" for o, x in zip(OPS, p)))
