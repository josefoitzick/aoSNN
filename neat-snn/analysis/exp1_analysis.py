"""Experimento 1: AOS vs NEAT estático con presupuesto igualado.

Lee runs/exp1/<env>/<cond>/s<seed>/gen.csv y reporta por entorno y condición:
  media, desviación, mediana del mejor fitness final; Mann-Whitney U (dos colas) y
  tamaño de efecto A12 de Vargha-Delaney contra `static`; y curvas de convergencia.
Uso: python exp1_analysis.py [runs/exp1]
"""
import glob
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

ROOT = sys.argv[1] if len(sys.argv) > 1 else "runs/exp1"
OUT = os.path.join(ROOT, "plots")
os.makedirs(OUT, exist_ok=True)
BASE = "static"


def a12(x, y):
    """P(x > y) + 0.5 P(x == y): 0.5 = sin efecto, >0.56 pequeño, >0.64 mediano, >0.71 grande."""
    x, y = np.asarray(x), np.asarray(y)
    gt = (x[:, None] > y[None, :]).mean()
    eq = (x[:, None] == y[None, :]).mean()
    return gt + 0.5 * eq


def load(env):
    data = {}
    for cdir in sorted(glob.glob(os.path.join(ROOT, env, "*"))):
        cond = os.path.basename(cdir)
        curves = []
        for run in sorted(glob.glob(os.path.join(cdir, "s*", "gen.csv"))):
            g = pd.read_csv(run)
            curves.append(g.best_ever.values)
        if curves:
            data[cond] = curves
    return data


def main():
    envs = [os.path.basename(d) for d in sorted(glob.glob(os.path.join(ROOT, "*"))) if os.path.isdir(d) and os.path.basename(d) != "plots"]
    rows = []
    for env in envs:
        data = load(env)
        if BASE not in data:
            print(f"{env}: falta baseline {BASE}")
            continue
        base_final = [c[-1] for c in data[BASE]]
        print(f"\n=== {env} (n por condición = {len(base_final)}) ===")
        print(f"{'cond':12s} {'media':>9s} {'std':>8s} {'mediana':>9s} {'p(MWU)':>8s} {'A12':>6s}  vs {BASE}")
        for cond, curves in data.items():
            final = [c[-1] for c in curves]
            if cond == BASE:
                p, a = float("nan"), 0.5
            else:
                p = mannwhitneyu(final, base_final, alternative="two-sided").pvalue
                a = a12(final, base_final)
            mark = ""
            if cond != BASE and p < 0.05:
                mark = " *" if a > 0.5 else " (peor)"
            print(f"{cond:12s} {np.mean(final):9.2f} {np.std(final):8.2f} {np.median(final):9.2f} {p:8.3f} {a:6.2f}{mark}")
            rows.append(dict(env=env, cond=cond, n=len(final), mean=np.mean(final), std=np.std(final),
                             median=np.median(final), p_vs_static=p, a12_vs_static=a))

        # Curvas de convergencia (media entre semillas)
        plt.figure(figsize=(8, 4.5))
        for cond, curves in data.items():
            n = min(map(len, curves))
            a = np.array([c[:n] for c in curves])
            lw = 2.5 if cond == BASE else 1.2
            plt.plot(a.mean(0), label=cond, lw=lw, ls="--" if cond in (BASE, "uniform") else "-")
        plt.xlabel("generación"); plt.ylabel("mejor fitness (media entre semillas)")
        plt.title(env); plt.legend(fontsize=7, ncol=2); plt.grid(alpha=0.3); plt.tight_layout()
        plt.savefig(os.path.join(OUT, f"convergence_{env}.png"), dpi=130); plt.close()

        # Boxplot del fitness final
        plt.figure(figsize=(9, 4))
        conds = list(data.keys())
        plt.boxplot([[c[-1] for c in data[k]] for k in conds], tick_labels=conds)
        plt.xticks(rotation=30, ha="right"); plt.ylabel("mejor fitness final"); plt.title(env)
        plt.grid(alpha=0.3, axis="y"); plt.tight_layout()
        plt.savefig(os.path.join(OUT, f"final_{env}.png"), dpi=130); plt.close()

    pd.DataFrame(rows).to_csv(os.path.join(OUT, "summary.csv"), index=False)
    print(f"\nTabla en {OUT}/summary.csv, gráficos en {OUT}")


if __name__ == "__main__":
    main()
