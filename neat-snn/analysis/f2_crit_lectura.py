#!/usr/bin/env python3
"""Fase 2, tanda del crítico (docs/metodologia-aos.md seccion 23): examen final por robot y partida, pareado por semilla (711-720).
  ~/neat-venv/bin/python analysis/f2_crit_lectura.py
Brazos: crit_<partida>, mw_<partida> (AOS sin estado), fija_<partida>; partidas uni (1/11), opt (Optuna pob 20), a1/a3/a5 (aleatorias).
Fijas de uni y opt = F1P20 ref_uniforme y ref_optuna20 (caso 1 y caso 2). Razón de medias pareada con IC 95 % por remuestreo."""
import glob, os, numpy as np
ROB = [("idp", "mjidp", 187.0, "s"), ("hopper", "mjhopper_h0", 125.0, "m"), ("walker", "mjwalker_h0", 125.0, "m")]
PART = ["uni", "opt", "a1", "a3", "a5"]; SEEDS = range(711, 721); rng = np.random.default_rng(0)


def exam(d):
    try:
        for l in open(d + "/generalization.txt"):
            if l.startswith("test_mean="): return float(l.split("=")[1])
    except OSError: pass
    return np.nan


def arm(r, e, a): return {s: exam(f"runs_cluster/F2P20_{r}/{e}/{a}/s{s}") for s in SEEDS}


def ratio(A, B):
    k = [s for s in SEEDS if not np.isnan(A[s]) and not np.isnan(B[s])]
    if len(k) < 3: return None
    a = np.array([A[s] for s in k]); b = np.array([B[s] for s in k]); i = rng.integers(0, len(k), (4000, len(k)))
    bs = a[i].mean(1) / b[i].mean(1)
    return a.mean() / b.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), len(k)


def fmt(x): return "      —       " if x is None else f"×{x[0]:.2f} [{x[1]:.2f}, {x[2]:.2f}] n{x[3]}"
def mean(A):
    v = [x for x in A.values() if not np.isnan(x)]; return (np.mean(v), len(v)) if v else (np.nan, 0)


worst = {"crit": [], "mw": []}
for r, e, u, un in ROB:
    def ref(a):
        x = arm(r, e, a)
        if mean(x)[1] == 0: x = {s: exam(f"runs_cluster/F1P20_{r}/{e}/{a}/s{s}") for s in SEEDS}
        return x
    c1 = ref("ref_uniforme"); c2 = ref("ref_optuna20") if r != "walker" else c1
    print(f"\n{r}: caso 1 (1/11) {mean(c1)[0] / u:.1f} {un} (n {mean(c1)[1]}), caso 2 {mean(c2)[0] / u:.1f} {un} (n {mean(c2)[1]})")
    print(f"  {'partida':7s} {'fija':>9s} {'sin estado':>11s} {'crítico':>9s}   {'crítico / sin estado':24s} {'crítico / fija':24s} {'sin estado / fija':24s} crítico / caso 2   sin estado / caso 2")
    for p in PART:
        if r == "walker" and p == "opt": continue
        C = arm(r, e, "crit_" + p); M = arm(r, e, "mw_" + p)
        F = c1 if p == "uni" else c2 if p == "opt" else arm(r, e, "fija_" + p)
        cc = ratio(C, c2); mc = ratio(M, c2)
        if cc: worst["crit"].append((cc[0], r, p))
        if mc: worst["mw"].append((mc[0], r, p))
        print(f"  {p:7s} {mean(F)[0] / u:6.1f} n{mean(F)[1]:<2d} {mean(M)[0] / u:7.1f} n{mean(M)[1]:<2d} {mean(C)[0] / u:6.1f} n{mean(C)[1]:<2d}   {fmt(ratio(C, M)):24s} {fmt(ratio(C, F)):24s} {fmt(ratio(M, F)):24s} {fmt(cc):18s} {fmt(mc)}")
print("\n\nSeccion 24: variantes del crítico (crit1 = paso completo; crite = decisión extra en la generación 25)")
w2 = {"crit": [], "crit1": [], "crite": []}
for r, e, u, un in ROB:
    c1 = arm(r, e, "ref_uniforme")
    if mean(c1)[1] == 0: c1 = {s: exam(f"runs_cluster/F1P20_{r}/{e}/ref_uniforme/s{s}") for s in SEEDS}
    c2 = c1
    if r != "walker":
        c2 = arm(r, e, "ref_optuna20")
        if mean(c2)[1] == 0: c2 = {s: exam(f"runs_cluster/F1P20_{r}/{e}/ref_optuna20/s{s}") for s in SEEDS}
    print(f"\n{r}\n  {'partida':7s} {'crit':>9s} {'crit1':>9s} {'crite':>9s}   {'crit1 / crit':24s} {'crite / crit':24s} {'crit1 / caso 2':24s} crite / caso 2")
    for p in PART:
        if r == "walker" and p == "opt": continue
        C = arm(r, e, "crit_" + p); C1 = arm(r, e, "crit1_" + p); CE = arm(r, e, "crite_" + p)
        for k, X in (("crit", C), ("crit1", C1), ("crite", CE)):
            x = ratio(X, c2)
            if x: w2[k].append((x[0], r, p))
        print(f"  {p:7s} {mean(C)[0] / u:6.1f} n{mean(C)[1]:<2d} {mean(C1)[0] / u:6.1f} n{mean(C1)[1]:<2d} {mean(CE)[0] / u:6.1f} n{mean(CE)[1]:<2d}   {fmt(ratio(C1, C)):24s} {fmt(ratio(CE, C)):24s} {fmt(ratio(C1, c2)):24s} {fmt(ratio(CE, c2))}")
print("\nPeor celda contra el caso 2")
for k in w2:
    if w2[k]: w = min(w2[k]); print(f"  {k}: {w[0]:.2f} ({w[1]}, {w[2]}); celdas con lectura {len(w2[k])} de 14")
print("\nRegla (1): peor celda contra el caso 2")
for k in ("crit", "mw"):
    if worst[k]: w = min(worst[k]); print(f"  {'crítico' if k == 'crit' else 'sin estado'}: {w[0]:.2f} ({w[1]}, {w[2]}); celdas con lectura {len(worst[k])} de 14")

print("\n\nSeccion 31: crítico con estado de 4 variables (crit4) contra el de 11 (crit)")
w4 = []
for r, e, u, un in ROB:
    c1 = arm(r, e, "ref_uniforme")
    if mean(c1)[1] == 0: c1 = {s: exam(f"runs_cluster/F1P20_{r}/{e}/ref_uniforme/s{s}") for s in SEEDS}
    c2 = c1
    if r != "walker":
        c2 = arm(r, e, "ref_optuna20")
        if mean(c2)[1] == 0: c2 = {s: exam(f"runs_cluster/F1P20_{r}/{e}/ref_optuna20/s{s}") for s in SEEDS}
    print(f"\n{r}\n  {'partida':7s} {'crit':>9s} {'crit4':>9s}   {'crit4 / crit':24s} {'crit4 / sin estado':24s} crit4 / caso 2")
    for p in PART:
        if r == "walker" and p == "opt": continue
        C = arm(r, e, "crit_" + p); C4 = arm(r, e, "crit4_" + p); M = arm(r, e, "mw_" + p)
        x = ratio(C4, c2)
        if x: w4.append((x[0], r, p))
        print(f"  {p:7s} {mean(C)[0] / u:6.1f} n{mean(C)[1]:<2d} {mean(C4)[0] / u:6.1f} n{mean(C4)[1]:<2d}   {fmt(ratio(C4, C)):24s} {fmt(ratio(C4, M)):24s} {fmt(x)}")
if w4: w = min(w4); print(f"\nPeor celda de crit4 contra el caso 2: {w[0]:.2f} ({w[1]}, {w[2]}); celdas con lectura {len(w4)} de 14")
