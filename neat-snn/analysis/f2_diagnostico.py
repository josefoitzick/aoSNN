#!/usr/bin/env python3
"""Diagnóstico previo a la fase 2 (AOS con estado), sobre corridas ya hechas en mullo. Sólo lee lineage.csv / ops.csv.
  ~/neat-venv/bin/python analysis/f2_diagnostico.py [--seeds 701-710]
(1) ¿El valor de cada operador depende del contexto? En las corridas con 1/11 FIJO de F1P20 (el operador se sortea sin mirar al padre:
    comparación sin sesgo), para cada hijo nacido sin cruce: crédito = rango normalizado de (hijo − padre) entre los hijos de su
    generación (0 peor, 1 mejor; 0.5 = neutro), cruzado por (a) tamaño del padre relativo a la mediana de su generación (tercios) y
    (b) avance de la corrida (tercios). Si el orden de los operadores cambia entre celdas, el contexto informa y un AOS con estado puede
    usarlo.
(2) ¿A qué mezcla converge el AOS sin estado (mw_ranklin_e2)? Probabilidad media por operador en el último tercio, población 20 (F1P20)
    y población 150 (F1B)."""
import argparse, glob, os
import numpy as np, pandas as pd

OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
ENV = {"idp": "mjidp", "hopper": "mjhopper_h0", "walker": "mjwalker_h0"}
ap = argparse.ArgumentParser(); ap.add_argument("--seeds", default="701-710"); a = ap.parse_args()
s0, s1 = map(int, a.seeds.split("-"))


def credit_table(r):
    rows = []
    for s in range(s0, s1 + 1):
        f = f"runs_cluster/F1P20_{r}/{ENV[r]}/ref_uniforme/s{s}/lineage.csv"
        if not os.path.exists(f): continue
        d = pd.read_csv(f, usecols=["gen", "id", "parent_a", "crossover", "op", "parent_fitness", "fitness", "neurons"])
        size = d.set_index("id")["neurons"]
        d = d[d.op >= 0].copy()
        d["psize"] = d.parent_a.map(size)
        d["delta"] = d.fitness - d.parent_fitness
        d["credit"] = d.groupby("gen")["delta"].rank(pct=True)
        med = d.groupby("gen")["psize"].transform("median")
        d["rel"] = d.psize / med
        d["prog"] = d.gen / d.gen.max()
        rows.append(d[d.crossover == 0][["op", "credit", "rel", "prog", "psize"]])
    return pd.concat(rows) if rows else None


for r in ENV:
    t = credit_table(r)
    if t is None: print(f"\n{r}: sin datos"); continue
    t["tam"] = pd.cut(t.rel, [0, 0.9, 1.1, np.inf], labels=["chico", "medio", "grande"])
    t["fase"] = pd.cut(t.prog, [-0.01, 1 / 3, 2 / 3, 1.01], labels=["inicio", "mitad", "final"])
    print(f"\n=== {r}: crédito medio por operador (0.5 = neutro), 1/11 fijo, hijos sin cruce, n = {len(t)}; neuronas del padre mediana "
          f"{t.psize.median():.0f}")
    for col in ["tam", "fase"]:
        p = t.pivot_table(index="op", columns=col, values="credit", aggfunc="mean", observed=True)
        n = t.groupby(col, observed=True).size()
        p.index = [OPS[i] for i in p.index]
        print(f"  por {'tamaño del padre (vs mediana de su generación)' if col == 'tam' else 'avance de la corrida'}  (n: "
              + ", ".join(f"{k} {v}" for k, v in n.items()) + ")")
        print("   " + p.round(3).to_string().replace("\n", "\n   "))
        rk = p.rank(ascending=False)
        print("   orden (1 = mejor):  " + "  ".join(f"{c}: " + ",".join(rk[c].sort_values().index[:3]) for c in p.columns))

print("\n=== mezcla del AOS sin estado (mw_ranklin_e2) en el último tercio de la corrida, % (1/11 = 9.1)")
for r in ENV:
    for pref, lab in [("F1P20", "pob 20"), ("F1B", "pob 150")]:
        fs = sorted(glob.glob(f"runs_cluster/{pref}_{r}/{ENV[r]}/mw_ranklin_e2/s*/ops.csv"))
        if not fs: continue
        ms = []
        for f in fs:
            d = pd.read_csv(f, usecols=["gen", "op_id", "prob"])
            d = d[d.gen >= d.gen.max() * 2 / 3]
            ms.append(d.groupby("op_id").prob.mean())
        m = pd.concat(ms, axis=1).mean(axis=1) * 100
        print(f"  {r:7s} {lab:8s} n{len(fs):<3d} " + "  ".join(f"{OPS[i]} {m[i]:.1f}" for i in m.index))
