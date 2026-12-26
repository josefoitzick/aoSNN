#!/usr/bin/env python3
"""Brazos que se agregan a la comparación de las 10 peores mezclas (metodología, secciones 56 y 57), con las mismas semillas que los demás. python3 analysis/peores10_extra.py <idp|hopper|walker>
  P10ql_<robot>.txt       Q-learning de libro que aprende dentro de la corrida, hijo por hijo, con el premio de siempre (binario R14)
  P10premio_<robot>.txt   el AOS sin estado de la tesis (AP) con el tamaño de la red dentro de su premio, con peso 10 y 100 (binario R12 o posterior)"""
import os, sys; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); r = sys.argv[1]
M = open(f"data/rates/azar100_{r}_peores10.txt").read().split(); assert len(M) == 10, M; cab = lambda bin: f"# robots: {r}\n# gens: 7500\n# te: 375\n# reeval: 10\n# binario: {bin}\n# semillas: 1-5\n"; s = lambda k: f"{{s+{1000 + 15 * k}}}"
with open(f"data/ciclo/P10ql_{r}.txt", "w") as f:
    f.write("# Las 10 peores mezclas: Q-learning de libro que aprende dentro de la corrida, hijo por hijo, con el premio de siempre (metodología, sección 56, contraste); mismas semillas que los otros brazos\n" + cab("build/neat_snn_R14"))
    for k, m in enumerate(M): f.write(f"{m}__ql | {s(k)} --selector q --credit rank --op-mask --rl-alpha 0.1 --rl-gamma 0.9 --rl-eps 0.1 --probs @{m}\n")
with open(f"data/ciclo/P10premio_{r}.txt", "w") as f:
    f.write("# Las 10 peores mezclas: el AOS sin estado de la tesis (AP) con el tamaño de la red dentro del premio, peso 10 y 100 (metodología, sección 57); mismas semillas que los otros brazos\n" + cab("build/neat_snn_R12"))
    for k, m in enumerate(M):
        for w in (10, 100): f.write(f"{m}__premio{w} | {s(k)} --selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3 --premio-talla {w} --op-mask --probs @{m}\n")
print(r, "P10ql y P10premio escritos")
