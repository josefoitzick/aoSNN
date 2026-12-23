#!/usr/bin/env python3
"""100 mezclas al azar de los 11 operadores (pedido del profesor, reunión del 22 dic 2026; metodología sección 34). Mismo sorteo que las
5 aleatorias de noviembre (analysis/mezclas_aleatorias.py): uniformes sobre el simplex (Dirichlet(1,...,1)), piso 0.005 por operador,
semilla fija; aquí con una semilla nueva, así que ninguna se repite. Escribe data/rates/azar100.txt: una línea por mezcla, «nombre tasas»
(orden de --probs). Se sortea UNA vez y sirve para todos los robots: no volver a sortear.
  python3 analysis/mezclas_azar100.py          muestra un resumen      --write crea el archivo (se niega si existe y es distinto)"""
import os, random, sys
SEED, K, FLOOR, OUT = 20261222, 100, 0.005, "data/rates/azar100.txt"
OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
rng = random.Random(SEED); lines = []; M = []
for k in range(1, K + 1):
    g = [rng.expovariate(1.0) for _ in OPS]                 # Dirichlet(1) = exponenciales normalizadas
    p = [max(FLOOR, x / sum(g)) for x in g]; p = [x / sum(p) for x in p]
    M.append(p); lines.append(f"m{k:03d} " + ",".join(f"{x:.6f}" for x in p))
txt = "\n".join(lines) + "\n"
if "--write" in sys.argv:
    if os.path.exists(OUT) and open(OUT).read() != txt: sys.exit(f"{OUT} existe y es distinto: no se sobrescribe")
    open(OUT, "w").write(txt); print("escrito", OUT)
elif os.path.exists(OUT): print(OUT, "coincide con el sorteo" if open(OUT).read() == txt else "ES DISTINTO del sorteo")
print(f"{'operador':12s} media  mín    máx    (1/11 = 0.091)")
for i, o in enumerate(OPS):
    c = [p[i] for p in M]; print(f"{o:12s} {sum(c)/K:.3f}  {min(c):.3f}  {max(c):.3f}")
mx = sorted(max(p) for p in M); print(f"operador dominante de cada mezcla: mediana {mx[K//2]:.2f}, máximo {mx[-1]:.2f}")
