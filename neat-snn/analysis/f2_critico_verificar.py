#!/usr/bin/env python3
"""Comprueba que el crítico dentro del binario predice igual que el modelo de sklearn: relee critico.csv de una corrida.
  ~/neat-venv/bin/python analysis/f2_critico_verificar.py <carpeta de la corrida> <robot> [camino]"""
import sys, pickle, numpy as np, pandas as pd
d, e = sys.argv[1], sys.argv[2]; cam = sys.argv[3] if len(sys.argv) > 3 else "2"
P = pickle.load(open(f"results/f2_critico_{e}_c{cam}.pkl", "rb")); m = P["model"]
c = pd.read_csv(d + "/critico.csv"); c = c[c.q_cur.notna()]
S = c.columns[1:12]; T = [x for x in c.columns if x.startswith("t_")]; Pm = [x for x in c.columns if x.startswith("p_")]
qt = m.predict(np.hstack([c[S].values, c[T].values]))
print(f"{len(c)} decisiones; diferencia máxima q_tgt binario vs sklearn: {np.abs(qt - c.q_tgt.values).max():.3g}; movió {int(c.moved.sum())}")
