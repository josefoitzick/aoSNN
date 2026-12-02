#!/usr/bin/env python3
"""Seccion 25 de docs/metodologia-aos.md: mezclas con que se continúa el caso 2 desde un punto intermedio de la corrida.
  ~/neat-venv/bin/python analysis/f2_ramas_mezclas.py   ->  data/rates/ramas_<robot>.txt  (una línea: nombre tasas)
igual (control), sube_<op> (ese operador ×3), baja_<op> (÷3), otra (1/11; en Walker, donde la base es 1/11, la de Optuna de Hopper),
critico (data/rates/q_propio_<robot>.txt), sinestado (mezcla final media del AOS sin estado desde 1/11), a1 a3 a5 (aleatorias)."""
import glob, numpy as np, pandas as pd
OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
ENV = {"idp": "mjidp", "hopper": "mjhopper_h0", "walker": "mjwalker_h0"}
rd = lambda f: np.array([float(x) for x in open(f).read().replace("\n", "").split(",") if x.strip()])
def norm(p): p = np.maximum(np.asarray(p, float), 0.005); return p / p.sum()
uni = np.full(11, 1 / 11)
BASE = {"idp": rd("data/rates/idp_optuna20_r3.txt"), "hopper": rd("data/rates/hopper_optuna20.txt"), "walker": uni}
for r, b in BASE.items():
    b = b / b.sum(); M = [("igual", b)]
    for i, o in enumerate(OPS):
        for tag, f in (("sube", 3.0), ("baja", 1 / 3)):
            p = b.copy(); p[i] *= f; M.append((f"{tag}_{o}", norm(p)))
    M.append(("otra", norm(BASE["hopper"]) if r == "walker" else uni))
    M.append(("critico", norm(rd(f"data/rates/q_propio_{r}.txt"))))
    fin = []
    for f in glob.glob(f"runs_cluster/F2P20_{r}/{ENV[r]}/mw_uni/s7*/ops.csv"):
        o = pd.read_csv(f, usecols=["gen", "op_id", "prob"]); o = o[(o.gen == o.gen.max()) & (o.op_id < 11)].sort_values("op_id"); fin.append(o.prob.values)
    M.append(("sinestado", norm(np.mean(fin, axis=0))))
    for k in (1, 3, 5): M.append((f"a{k}", norm(rd(f"data/rates/aleatoria_{k}.txt"))))
    with open(f"data/rates/ramas_{r}.txt", "w") as f:
        for n, p in M: f.write(n + " " + ",".join(f"{x:.6f}" for x in p) + "\n")
    print(r, len(M), "mezclas; base", " ".join(f"{x:.3f}" for x in b), "| sinestado", " ".join(f"{x:.3f}" for x in M[-4][1]))
