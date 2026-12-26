#!/usr/bin/env python3
"""¿El AOS con estado simple empeora una mezcla que ya era buena? (docs/metodologia-aos.md, sección 36.2; 23 dic 2026). Péndulo, media corrida.

  python3 analysis/mezcla_buena.py exportar      en mullo: results/mezcla_buena.csv (biblioteca estándar)
  python3 analysis/mezcla_buena.py leer          aplica la regla escrita, sólo con todo completo (40 + 40 y 6 x 2 x 10 corridas)
  python3 analysis/mezcla_buena.py inventado [cambio]     lo mismo con datos inventados
"""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEIS = ["m063", "m078", "m028", "m081", "m064", "m077"]; CSV = "results/mezcla_buena.csv"

if sys.argv[1:2] == ["exportar"]:
    F = []
    for par, pat in (("optuna", "runs_cluster/AR_BUENAopt_idp_idp/mjidp/optuna_mantiene/s*"), ("optuna", "runs_cluster/AZ100_idp/mjidp/optuna/s*"), ("", "runs_cluster/AR_BUENAseis_idp_idp/mjidp/m*/s*")):
        for d in sorted(glob.glob(pat)):
            g = d + "/generalization.txt"; s = int(d.rsplit("/s", 1)[1]); b = d.split("/")[-2]
            if not (os.path.exists(g) and os.path.getsize(g)) or (par and not 801 <= s <= 840): continue
            u = [l for l in open(d + "/gen.csv").read().split("\n") if l]; h = u[0].split(","); z = u[-1].split(",")
            F.append([par or b[:4], "mantiene" if b.endswith("_mantiene") else "fija", s, f"{float(re.search(r'test_mean=(\S+)', open(g).read())[1]) / 187:.4f}", z[h.index("mean_neurons")], z[h.index("mean_conns")]])
    with open(CSV, "w", newline="") as o: w = csv.writer(o); w.writerow("mezcla brazo semilla examen neuronas conexiones".split()); w.writerows(F)
    print(len(F), "corridas en", CSV); sys.exit()

import numpy as np, pandas as pd
from scipy.stats import t as T_
if sys.argv[1:2] == ["inventado"]:
    rng = np.random.default_rng(5); c = float(sys.argv[2]) if len(sys.argv) > 2 else 0.; print("DATOS INVENTADOS, cambio", c)
    D = pd.DataFrame([(m, b, s, rng.normal(mu + c * (b == "mantiene"), 6), 22, 36) for m, mu, S in [("optuna", 36.4, range(801, 841))] + [(m, 30, range(1551, 1561)) for m in SEIS] for b in ("fija", "mantiene") for s in S], columns="mezcla brazo semilla examen neuronas conexiones".split())
elif sys.argv[1:2] == ["leer"]: D = pd.read_csv(CSV)
else: sys.exit(__doc__)
_L = [l.split()[0] for l in open("data/politica/elegida.txt") if l.strip() and l[0] != "#"]; YA = sys.argv[1] == "inventado" or len(_L) == 2 and _L[0] == "mantiene"
print("AOS con estado simple: «mantiene», la única con corridas en esta prueba" + ("" if YA else ". PROVISIONAL: el piloto todavía no elige la versión, o la adoptada es la otra; van los números y ninguna frase"))


def ic(d, k): d = np.asarray(d, float); e = T_.ppf(.5 + k / 200, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d)); return d.mean(), d.mean() - e, d.mean() + e


tx = lambda v: f"{v[0]:+.1f} s [{v[1]:+.1f}, {v[2]:+.1f}]"; M = 3.6  # noqa: E731  (0.10 de los 36.4 s de Optuna a media corrida, redondeado como en la regla)
P = {m: D[D.mezcla == m].pivot(index="semilla", columns="brazo", values="examen").reindex(columns=["fija", "mantiene"]).dropna() for m in ["optuna"] + SEIS}; n = {m: len(p) for m, p in P.items()}
if n["optuna"] < 40 or min(n[m] for m in SEIS) < 10: sys.exit(f"incompleto, no se lee: {n}")
v = ic(P["optuna"].mantiene - P["optuna"].fija, 95); f = lambda x: int((x < 18.2).sum())  # noqa: E731
print(f"1. Mezcla de Optuna: sola {P['optuna'].fija.mean():.1f} s, con el AOS con estado simple encima {P['optuna'].mantiene.mean():.1f}; diferencia {tx(v)} (95 %, 40 pares); fracasan {f(P['optuna'].fija)} y {f(P['optuna'].mantiene)} de 40")
if YA: print("   → " + (f"le quita entre {-v[2]:.1f} y {-v[1]:.1f} s a una mezcla afinada" if v[2] < 0 else f"no se ve que empeore una mezcla afinada; a lo más pierde {max(-v[1], 0):.1f} s" if v[1] > -M else "no alcanza para decidir"))
X = np.mean([(P[m].mantiene - P[m].fija).sort_index().to_numpy() for m in SEIS], 0); v = ic(X, 95)
print(f"2. Las seis que más bajaron, con semillas nuevas: {np.mean([P[m].fija.mean() for m in SEIS]):.1f} s solas, {np.mean([P[m].mantiene.mean() for m in SEIS]):.1f} con él; diferencia {tx(v)} (95 %, promedio de las seis en 10 semillas)")
if YA: print("   → " + ("a esas mezclas les hace daño" if v[2] < 0 else "las caídas eran azar" if v[1] > -M else "no alcanza para decidir"))
for m in SEIS: w = ic(P[m].mantiene - P[m].fija, 99.2); print(f"     {m}: {P[m].fija.mean():5.1f} → {P[m].mantiene.mean():5.1f}; {tx(w)} (99.2 %)" + ("  ← dañada" if YA and w[2] < 0 else ""))
