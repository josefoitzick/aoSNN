#!/usr/bin/env python3
"""Gemelo sin estado del crítico (docs/notes/autoresearch-aos.md, 22 dic 2026): la mezcla que el crítico recomienda en promedio, sin mirar el estado.

  python3 analysis/critico_gemelo.py        lee las decisiones ya registradas (../../datos_tesis/corridas/mullo/F2P20_<robot>/*/crit4_*/s*/critico.csv)
Escribe data/critic/gemelo_<robot>_c2_s4.txt, una política de una sola fila para --policy: en cada sonda (cada 375 generaciones, igual que el crítico)
mueve la mezcla la mitad del camino hacia esa mezcla constante. Si el crítico no le gana a su gemelo, el estado no aporta.
"""
import csv, glob, statistics as st

OP = "perturb_w reassign_w add_conn add_node toggle flip_polarity neuron_type i_offset tau del_conn del_node".split()
for r, e in (("hopper", "mjhopper_h0"), ("walker", "mjwalker_h0")):
    T = [[float(d["t_" + o]) for o in OP] for f in sorted(glob.glob(f"../../datos_tesis/corridas/mullo/F2P20_{r}/{e}/crit4_*/s*/critico.csv")) for d in csv.DictReader(open(f))]
    T = [t for t in T if sum(t) > 0.5]; m = [st.fmean(c) for c in zip(*T)]; z = sum(m); m = [v / z for v in m]; lejos = st.fmean(sum(abs(a - b) for a, b in zip(t, m)) / 2 for t in T)
    with open(f"data/critic/gemelo_{r}_c2_s4.txt", "w") as g:
        g.write("politica 1\nescala 2500 H 4 piso 0 paso 0.5 temp 0 eps 0 directa 0\nvars 0\nacciones 1\nm " + " ".join(f"{v:.6f}" for v in m) + "\ntabla\n0\nend\n")
    print(f"{r}: {len(T)} decisiones; lo que cambia con el estado: {100 * lejos:.0f} % de la mezcla; gemelo: " + ", ".join(f"{o} {100 * v:.0f}" for o, v in zip(OP, m)))
