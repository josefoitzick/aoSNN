#!/usr/bin/env python3
"""Fase 2, critico de 4 variables en el camino 1 (docs/metodologia-aos.md seccion 32): examen final por robot y partida,
pareado por semilla (521-530), carpetas runs_cluster/F2P150_<robot>/<env>/{crit4,mw,fija}_<partida>/.
  ~/neat-venv/bin/python analysis/f2_crit_c1_lectura.py
Partidas: uni (1/11 = caso 1), a1/a3/a5 (aleatorias), opt (Optuna v2, si existe). Razon de medias pareada con IC 95 % por remuestreo."""
import os, numpy as np
ROB = [("idp", "mjidp", 187.0, "s"), ("hopper", "mjhopper_h0", 125.0, "m"), ("walker", "mjwalker_h0", 125.0, "m")]
PART = ["uni", "opt", "a1", "a3", "a5"]; SEEDS = range(521, 531); rng = np.random.default_rng(0)


def exam(d):
    try:
        for l in open(d + "/generalization.txt"):
            if l.startswith("test_mean="): return float(l.split("=")[1])
    except OSError: pass
    return np.nan


def arm(r, e, a): return {s: exam(f"runs_cluster/F2P150_{r}/{e}/{a}/s{s}") for s in SEEDS}


def ratio(A, B):
    k = [s for s in SEEDS if not np.isnan(A[s]) and not np.isnan(B[s])]
    if len(k) < 3: return None
    a = np.array([A[s] for s in k]); b = np.array([B[s] for s in k]); i = rng.integers(0, len(k), (4000, len(k)))
    bs = a[i].mean(1) / b[i].mean(1)
    return a.mean() / b.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), len(k)


def fmt(x): return "        —          " if x is None else f"×{x[0]:.2f} [{x[1]:.2f}, {x[2]:.2f}] n{x[3]}"
def mean(A):
    v = [x for x in A.values() if not np.isnan(x)]; return (np.mean(v), len(v)) if v else (np.nan, 0)


worst = {"crit4": [], "mw": [], "fija": []}
for r, e, u, un in ROB:
    c1 = arm(r, e, "fija_uni"); c2 = arm(r, e, "fija_opt"); hay2 = mean(c2)[1] > 0
    print(f"\n== {r} (camino 1; caso 1 = {mean(c1)[0]/u:.1f} {un}" + (f"; caso 2 = {mean(c2)[0]/u:.1f} {un}" if hay2 else "; caso 2 sin correr") + ")")
    print(f"{'partida':8}{'fija':>8}{'mw':>8}{'crit4':>8}   {'crit4 / fija':24}{'crit4 / mw':24}{'crit4 / caso 1':24}{'mw / caso 1':24}" + ("crit4 / caso 2" if hay2 else ""))
    for p in PART:
        F, M, C = arm(r, e, f"fija_{p}"), arm(r, e, f"mw_{p}"), arm(r, e, f"crit4_{p}")
        if mean(C)[1] == 0: continue
        print(f"{p:8}{mean(F)[0]/u:8.1f}{mean(M)[0]/u:8.1f}{mean(C)[0]/u:8.1f}   {fmt(ratio(C, F)):24}{fmt(ratio(C, M)):24}{fmt(ratio(C, c1)):24}{fmt(ratio(M, c1)):24}" + (fmt(ratio(C, c2)) if hay2 else ""))
        base = c2 if hay2 else c1
        for k, A in (("crit4", C), ("mw", M), ("fija", F)):
            x = ratio(A, base)
            if x: worst[k].append((x[0], r, p))
print("\nPeor celda (robot x partida) contra " + "el caso 1 (1/11 fija; el caso 2 del camino 1 falta mientras no esten las tasas de Optuna v2):")
for k in worst:
    if worst[k]: w = min(worst[k]); print(f"  {k:6} {w[0]:.2f}  ({w[1]} {w[2]})")
