"""Trayectoria de probabilidades de operador de una condición (media entre semillas)."""
import glob, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, pandas as pd
d = sys.argv[1]            # p.ej. runs/exp2/dpole_nv/mw_rank_lin
df = pd.concat(pd.read_csv(f) for f in glob.glob(f"{d}/s*/ops.csv"))
p = df.groupby(["gen", "op_name"]).prob.mean().unstack()
p = p.rolling(10, min_periods=1).mean()
ax = p.plot(figsize=(9, 4.5), lw=1.4)
ax.set_title(f"{os.path.basename(d)}: probabilidad de cada operador (media entre semillas, suavizado 10 gens)")
ax.set_xlabel("generación"); ax.set_ylabel("probabilidad"); ax.grid(alpha=0.3); ax.legend(fontsize=7, ncol=3)
plt.tight_layout(); out = os.path.join(os.path.dirname(os.path.dirname(d)), "plots", f"probs_{os.path.basename(d)}.png")
plt.savefig(out, dpi=130); print(out)
print(p.iloc[[0, 50, 100, 150, 200, 250, -1]].round(2).to_string())
