"""Curvas de best_ever medio por generación (static vs mw_rank_lin) y brecha, para las campañas largas.
Uso: python analysis/long_curves.py [runs_cluster] [results/figs]
Lee gen.csv de runs_cluster/long/{dpole_nv,popgym_rp4} y runs_cluster/npcp_long/popgym_npcp1_l1000; sólo corridas con
best_genome.txt. Salida: gap_vs_gens.png y gap_vs_gens.csv (medias por gen).
"""
import glob, os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

runs = sys.argv[1] if len(sys.argv) > 1 else "runs_cluster"
out = sys.argv[2] if len(sys.argv) > 2 else "results/figs"
os.makedirs(out, exist_ok=True)
PANELS = [("long", "dpole_nv", "dpole_nv (pasos)"),
          ("npcp_long", "popgym_npcp1_l1000", "popgym_npcp1_l1000 (pasos)"),
          ("long", "popgym_rp4", "popgym_rp4 (retorno)")]
CONDS = {"static": "tab:gray", "mw_rank_lin": "tab:red"}

def curves(camp, env, cond):
    rows = []
    for f in glob.glob(os.path.join(runs, camp, env, cond, "s*", "gen.csv")):
        if not os.path.exists(os.path.join(os.path.dirname(f), "best_genome.txt")): continue
        rows.append(pd.read_csv(f, usecols=["gen", "best_ever"]).set_index("gen")["best_ever"])
    return pd.concat(rows, axis=1) if rows else None

fig, axes = plt.subplots(2, 3, figsize=(13, 6.5), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
table = []
for j, (camp, env, label) in enumerate(PANELS):
    cs = {c: curves(camp, env, c) for c in CONDS}
    if any(v is None for v in cs.values()): continue
    ax, axg = axes[0, j], axes[1, j]
    for c, col in CONDS.items():
        m = cs[c].mean(axis=1); se = cs[c].std(axis=1) / np.sqrt(cs[c].shape[1])
        ax.plot(m.index, m, color=col, label=f"{c} (n={cs[c].shape[1]})")
        ax.fill_between(m.index, m - se, m + se, color=col, alpha=0.2)
    gap = cs["mw_rank_lin"].mean(axis=1) - cs["static"].mean(axis=1)
    axg.plot(gap.index, gap, color="k"); axg.axhline(0, color="k", lw=0.5, ls=":")
    ax.set_title(label); ax.legend(loc="upper left", fontsize=8); ax.grid(alpha=0.3); axg.grid(alpha=0.3)
    axg.set_xlabel("generación"); axg.set_ylabel("brecha mw − static")
    if j == 0: ax.set_ylabel("best_ever medio ± EE")
    d = pd.DataFrame({"gen": gap.index, "env": env, "static": cs["static"].mean(axis=1).values,
                      "mw_rank_lin": cs["mw_rank_lin"].mean(axis=1).values, "gap": gap.values})
    table.append(d)
fig.suptitle("Campañas A y C (mullo, 40 semillas pareadas, 1500 gens): la brecha crece en dpole_nv y npcp, se cierra en rp4")
fig.tight_layout()
fig.savefig(os.path.join(out, "gap_vs_gens.png"), dpi=130)
pd.concat(table).to_csv(os.path.join(out, "gap_vs_gens.csv"), index=False, float_format="%.4f")
print("escrito", os.path.join(out, "gap_vs_gens.png"))
