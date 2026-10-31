"""Diagnóstico Exp 1: ¿hacia dónde mueve el AOS la probabilidad y qué pasa con el tamaño de red?"""
import glob, os, sys
import numpy as np, pandas as pd
ROOT = sys.argv[1] if len(sys.argv) > 1 else "runs/exp1"
for env in ["dpole_nv", "pendulum"]:
    print(f"\n=== {env} ===")
    rows = []
    for cdir in sorted(glob.glob(f"{ROOT}/{env}/*")):
        cond = os.path.basename(cdir)
        gens = [pd.read_csv(f) for f in glob.glob(f"{cdir}/s*/gen.csv")]
        opsf = [pd.read_csv(f) for f in glob.glob(f"{cdir}/s*/ops.csv")]
        last = pd.concat([g.iloc[-1:] for g in gens])
        # probabilidad media por operador en las últimas 50 gens
        o = pd.concat(opsf); o = o[o.gen > 100]
        p = o.groupby("op_name").prob.mean()
        top = ", ".join(f"{k}:{v:.2f}" for k, v in p.sort_values(ascending=False).head(4).items())
        rows.append(dict(cond=cond, neurons=last.mean_neurons.mean(), conns=last.mean_conns.mean(),
                         best_n=last.best_neurons.mean(), best_c=last.best_conns.mean(),
                         spikes=last.mean_spikes.mean(), species=last.n_species.mean(), top_ops=top))
    df = pd.DataFrame(rows).set_index("cond")
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80)
    print(df.round(1).to_string())
