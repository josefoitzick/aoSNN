"""Experimento 0: perfil de utilidad de operadores en NEAT-SNN plano.

Lee runs/exp0/<env>_<selector>_s<seed>/{gen,ops,lineage}.csv y produce:
  - fitness_<env>.png        : best_ever vs generación (media ± std entre semillas) por selector
  - utility_<env>.png        : tasa de mejora inmediata por operador a lo largo del tiempo
  - rank_<env>.png           : ranking de operadores por ventana (¿se cruzan? -> no estacionariedad)
  - delayed_<env>.csv/.png   : crédito inmediato vs crédito diferido (mejor descendiente a K gens)
Uso: python exp0_analysis.py [runs/exp0]
"""
import glob
import os
import re
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = sys.argv[1] if len(sys.argv) > 1 else "runs/exp0"
OUT = os.path.join(ROOT, "plots")
os.makedirs(OUT, exist_ok=True)
WINDOW = 10          # generaciones por ventana para el perfil de utilidad
HORIZON = 5          # generaciones hacia adelante para el crédito diferido


def load_runs():
    runs = []
    for d in sorted(glob.glob(os.path.join(ROOT, "*_s*"))):
        m = re.match(r"(.+)_(static|uniform)_s(\d+)$", os.path.basename(d))
        if not m or not os.path.exists(os.path.join(d, "gen.csv")):
            continue
        runs.append(dict(env=m.group(1), sel=m.group(2), seed=int(m.group(3)), dir=d))
    return runs


def plot_fitness(runs, env):
    plt.figure(figsize=(7, 4))
    for sel, color in [("static", "C0"), ("uniform", "C1")]:
        curves = [pd.read_csv(os.path.join(r["dir"], "gen.csv"))["best_ever"].values
                  for r in runs if r["env"] == env and r["sel"] == sel]
        if not curves:
            continue
        n = min(map(len, curves))
        a = np.array([c[:n] for c in curves])
        mu, sd = a.mean(0), a.std(0)
        plt.plot(mu, color=color, label=f"{sel} (n={len(curves)})")
        plt.fill_between(range(n), mu - sd, mu + sd, color=color, alpha=0.2)
    plt.xlabel("generación"); plt.ylabel("mejor fitness hasta la fecha"); plt.title(env)
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(os.path.join(OUT, f"fitness_{env}.png"), dpi=130); plt.close()


def utility_profile(runs, env, sel="uniform"):
    """Tasa de mejora (hijos sin cruce) por operador y ventana, promediada entre semillas."""
    frames = [pd.read_csv(os.path.join(r["dir"], "ops.csv"))
              for r in runs if r["env"] == env and r["sel"] == sel]
    if not frames:
        return None
    df = pd.concat(frames)
    df = df[df.gen > 0]
    df["win"] = (df.gen - 1) // WINDOW
    g = df.groupby(["win", "op_name"]).agg(applied=("applied_nox", "sum"),
                                           improved=("improved_nox", "sum"),
                                           sum_delta=("mean_delta_nox", lambda s: 0.0)).reset_index()
    # mean_delta ponderado por applied
    w = df.assign(wd=df.mean_delta_nox * df.applied_nox).groupby(["win", "op_name"]).wd.sum().reset_index()
    g = g.merge(w, on=["win", "op_name"])
    g["improve_rate"] = g.improved / g.applied.replace(0, np.nan)
    g["mean_delta"] = g.wd / g.applied.replace(0, np.nan)
    return g


def plot_utility(g, env):
    ops = sorted(g.op_name.unique())
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    for op in ops:
        s = g[g.op_name == op].sort_values("win")
        x = s.win * WINDOW + WINDOW / 2
        axes[0].plot(x, s.improve_rate, marker=".", label=op)
        axes[1].plot(x, s.mean_delta, marker=".", label=op)
    axes[0].set_title(f"{env}: P(hijo > padre) por operador (sin cruce)")
    axes[1].set_title(f"{env}: Δfitness medio hijo−padre")
    for ax in axes:
        ax.set_xlabel("generación"); ax.grid(alpha=0.3)
    axes[1].legend(fontsize=7, ncol=2)
    plt.tight_layout(); plt.savefig(os.path.join(OUT, f"utility_{env}.png"), dpi=130); plt.close()

    # Ranking por ventana (1 = mejor tasa de mejora)
    piv = g.pivot(index="op_name", columns="win", values="improve_rate")
    rank = piv.rank(ascending=False, axis=0)
    plt.figure(figsize=(9, 4.5))
    plt.imshow(rank.values, aspect="auto", cmap="viridis_r")
    plt.yticks(range(len(rank.index)), rank.index)
    plt.xticks(range(len(rank.columns)), [int(c * WINDOW) for c in rank.columns])
    plt.colorbar(label="ranking (1 = mejor)")
    plt.title(f"{env}: ranking de operadores por ventana de {WINDOW} gens")
    plt.xlabel("generación"); plt.tight_layout()
    plt.savefig(os.path.join(OUT, f"rank_{env}.png"), dpi=130); plt.close()
    # Medida escalar de no estacionariedad: correlación de Spearman media entre ventanas consecutivas
    cors = []
    cols = list(rank.columns)
    for a, b in zip(cols[:-1], cols[1:]):
        ra, rb = rank[a], rank[b]
        ok = ra.notna() & rb.notna()
        if ok.sum() >= 4:
            cors.append(np.corrcoef(ra[ok], rb[ok])[0, 1])
    return float(np.nanmean(cors)) if cors else float("nan")


def delayed_credit(runs, env, sel="uniform"):
    """Crédito inmediato vs. diferido: mejor fitness entre descendientes a <= HORIZON gens."""
    rows = []
    for r in runs:
        if r["env"] != env or r["sel"] != sel:
            continue
        lin = pd.read_csv(os.path.join(r["dir"], "lineage.csv"))
        by_id = lin.set_index("id")
        children = defaultdict(list)
        for row in lin.itertuples(index=False):
            if row.parent_a >= 0: children[row.parent_a].append(row.id)
            if row.parent_b >= 0: children[row.parent_b].append(row.id)
        ops = lin[(lin.op >= 0) & (lin.crossover == 0)]
        for row in ops.itertuples(index=False):
            best = row.fitness
            frontier = [row.id]
            for _ in range(HORIZON):
                nxt = []
                for pid in frontier:
                    for cid in children.get(pid, []):
                        best = max(best, by_id.loc[cid, "fitness"])
                        nxt.append(cid)
                frontier = nxt
                if not frontier:
                    break
            rows.append(dict(op=row.op, immediate=row.fitness - row.parent_fitness,
                             delayed=best - row.parent_fitness))
    if not rows:
        return None
    d = pd.DataFrame(rows)
    names = pd.read_csv(os.path.join(runs[0]["dir"], "ops.csv")).drop_duplicates("op_id").set_index("op_id").op_name
    d["op_name"] = d.op.map(names)
    summ = d.groupby("op_name").agg(n=("immediate", "size"),
                                    imm_mean=("immediate", "mean"),
                                    imm_pos=("immediate", lambda s: (s > 0).mean()),
                                    del_mean=("delayed", "mean"),
                                    del_pos=("delayed", lambda s: (s > 0).mean()))
    summ["delayed_gain"] = summ.del_mean - summ.imm_mean
    summ = summ.sort_values("del_mean", ascending=False)
    summ.to_csv(os.path.join(OUT, f"delayed_{env}.csv"))
    ax = summ[["imm_mean", "del_mean"]].plot.bar(figsize=(9, 4))
    ax.set_title(f"{env}: crédito inmediato vs. diferido ({HORIZON} gens) por operador")
    ax.set_ylabel("Δfitness vs padre"); ax.grid(alpha=0.3, axis="y")
    plt.tight_layout(); plt.savefig(os.path.join(OUT, f"delayed_{env}.png"), dpi=130); plt.close()
    return summ


def main():
    runs = load_runs()
    envs = sorted({r["env"] for r in runs})
    print(f"{len(runs)} corridas, entornos: {envs}")
    for env in envs:
        plot_fitness(runs, env)
        finals = {sel: [pd.read_csv(os.path.join(r["dir"], "gen.csv")).best_ever.iloc[-1]
                        for r in runs if r["env"] == env and r["sel"] == sel] for sel in ("static", "uniform")}
        print(f"\n=== {env} ===")
        for sel, v in finals.items():
            if v:
                print(f"  final best_ever {sel:8s}: media {np.mean(v):9.2f}  std {np.std(v):7.2f}  n={len(v)}")
        g = utility_profile(runs, env)
        if g is not None:
            rho = plot_utility(g, env)
            print(f"  estabilidad del ranking entre ventanas (Spearman medio): {rho:.2f}  "
                  f"(1 = estacionario, ~0 = los operadores cambian de orden)")
            tot = g.groupby("op_name").agg(applied=("applied", "sum"), improved=("improved", "sum"))
            tot["rate"] = tot.improved / tot.applied
            print("  tasa de mejora global por operador (sin cruce):")
            print(tot.sort_values("rate", ascending=False).to_string())
        summ = delayed_credit(runs, env)
        if summ is not None:
            print(f"  crédito inmediato vs diferido ({HORIZON} gens):")
            print(summ.round(3).to_string())
    print(f"\nGráficos en {OUT}")


if __name__ == "__main__":
    main()
