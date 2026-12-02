#!/usr/bin/env python3
"""Fase 2, análisis previo: ¿hay un estado medible dentro de la corrida que diga qué mezcla conviene? (docs/metodologia-aos.md §22)
Extrae, de corridas ya hechas, una tabla con una fila por (corrida, punto de sonda): estado de la búsqueda en ese punto, mezcla usada
en el tramo siguiente y progreso medido en episodios reservados (test.csv). No lanza nada.
  ~/neat-venv/bin/python analysis/f2_estado_extraer.py --camino 2 [--procs 48]
Salida: results/f2_estado_c<camino>.pkl (pandas). Lectura: analysis/f2_estado_analisis.py"""
import argparse, glob, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd

OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
ENVS = {"mjidp": "idp", "mjhopper_h0": "hopper", "mjwalker_h0": "walker", "mjant_h0": "ant"}
PREF = {2: ["F1P20", "F2P20", "F0_optuna20", "H20_tope", "H20_nodos"], 1: ["F1B", "F2P150", "F1R", "C3P150", "S0_genea"]}


def cfg(d):
    c = {}
    try:
        for l in open(d + "/config.txt"):
            if "=" in l:
                k, v = l.rstrip("\n").split("=", 1); c[k] = v
    except OSError:
        pass
    return c


def one(d):
    try:
        c = cfg(d)
        env = c.get("env", "")
        if env not in ENVS: return None
        G = int(c["generations"]); pop = int(c["pop_size"])
        t = pd.read_csv(d + "/test.csv")
        if len(t) < 4 or t.gen.iloc[-1] < G: return None            # corrida incompleta
        g = pd.read_csv(d + "/gen.csv").drop_duplicates("gen", keep="last").set_index("gen")
        o = pd.read_csv(d + "/ops.csv", usecols=["gen", "op_id", "prob", "applied"])
        o = o[o.op_id < 11]
        if c.get("fine_rate", "0") not in ("0", "0.0"): return None
        P = o.pivot_table(index="gen", columns="op_id", values="prob", aggfunc="last").reindex(columns=range(11))
        A = o.pivot_table(index="gen", columns="op_id", values="applied", aggfunc="last").reindex(columns=range(11)).fillna(0)
        exam = np.nan
        try:
            for l in open(d + "/generalization.txt"):
                if l.startswith("test_mean="): exam = float(l.split("=")[1])
        except OSError:
            pass
        parts = d.split("/")
        ie = parts.index(env)
        camp = parts[ie - 1] if not parts[ie - 1].startswith("t0") else parts[ie - 2]
        arm = (parts[ie - 1] + "/" if parts[ie - 1].startswith("t0") else "") + "/".join(parts[ie + 1:-1])
        seed = int(parts[-1][1:])
        n0 = g.mean_neurons.iloc[0]; c0 = max(1.0, g.mean_conns.iloc[0])
        rows = []; prev = 0
        for k, r in enumerate(t.itertuples()):
            gg = int(r.gen); w = g.loc[max(0, gg - 49):gg]; seg = slice(prev + 1, gg)
            row = dict(dir=d, camp=camp, env=ENVS[env], arm=arm, seed=seed, pop=pop, G=G, selector=c.get("selector", ""),
                       islands=int(c.get("islands", 1)), max_hidden=int(c.get("max_hidden", 0)), k=k, gen=gg, frac=gg / G,
                       probe_gen=r.probe_gen_best, probe_best=r.probe_best_ever, train_best=w.best_fit.mean(), train_mean=w.mean_fit.mean(),
                       best_ever=r.best_ever_fit, neur=w.mean_neurons.mean() / n0, conns=w.mean_conns.mean() / c0,
                       neur_abs=w.mean_neurons.mean(), n0=n0, best_neur=w.best_neurons.mean() / n0,
                       spikes=w.mean_spikes.mean(), silent=w.mean_silent.mean(), species=w.n_species.mean(), exam=exam)
            pm = P.loc[seg].mean(); am = A.loc[seg].sum()
            for i in range(11):
                row["p_" + OPS[i]] = pm.get(i, np.nan)            # mezcla media en el tramo ANTERIOR a este punto
                row["n_" + OPS[i]] = am.get(i, 0.0)
            rows.append(row); prev = gg
        return rows
    except Exception as ex:                                      # corrida ilegible: se salta
        return [dict(dir=d, error=str(ex)[:80])]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--camino", type=int, default=2); ap.add_argument("--procs", type=int, default=48)
    ap.add_argument("--root", default="runs_cluster"); a = ap.parse_args()
    dirs = []
    for p in PREF[a.camino]:
        dirs += [os.path.dirname(f) for f in glob.glob(f"{a.root}/{p}_*/**/s*/test.csv", recursive=True)]
    dirs = sorted(set(dirs)); print(len(dirs), "corridas candidatas", file=sys.stderr)
    with Pool(a.procs) as pool:
        res = pool.map(one, dirs, chunksize=8)
    rows = [r for x in res if x for r in x]
    df = pd.DataFrame(rows)
    err = df[df.get("error").notna()] if "error" in df else df.iloc[0:0]
    df = df[df.get("error").isna()].drop(columns=["error"]) if "error" in df else df
    out = f"results/f2_estado_c{a.camino}.pkl"; df.to_pickle(out)
    print(f"{out}: {df.dir.nunique()} corridas, {len(df)} filas; ilegibles {len(err)}")
    print(df.groupby(["env", "camp"]).dir.nunique().unstack(fill_value=0).to_string())
