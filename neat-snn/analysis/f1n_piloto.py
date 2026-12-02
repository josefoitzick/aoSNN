"""Piloto de la fase 1 rehecha (metodología, sección 26). Dos preguntas antes de lanzar en xi:
1) ¿El crédito retrasado ordena los operadores distinto que el éxito inmediato pareado? Por robot y operador:
   (a) éxito inmediato = fracción de hijos sin cruce y no neutros que mejoran a su padre en los mismos episodios;
   (b) tamaño de la mejora cuando mejora (mediana, relativa a la mediana de |diferencia| del robot);
   (c) retrasado = fracción de esos hijos con algún descendiente en el cuartil superior de la población K generaciones después.
   Regla: si Spearman(a, c) < 0.5 en algún robot, se agrega un brazo con crédito retrasado.
2) Criterios 1 y 2 sobre la mezcla final de ppm (gen >= 1000): ¿olvida la partida? ¿cambia por robot?
Uso: python analysis/f1n_piloto.py [--prefix F1Npiloto] [--k 25] [--g0 1000]"""
import argparse, glob, os
import numpy as np, pandas as pd
from scipy.stats import spearmanr

OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
ROB = [("idp", "mjidp"), ("hopper", "mjhopper_h0"), ("walker", "mjwalker_h0")]


def run_stats(d, K):
    L = pd.read_csv(d + "/lineage.csv", usecols=["gen", "id", "parent_a", "crossover", "op", "parent_fitness", "fitness"])
    par = dict(zip(L.id.values, L.parent_a.values))
    gen_of = dict(zip(L.id.values, L.gen.values))
    marked = set()
    for g, grp in L.groupby("gen"):
        if g - K < 1: continue
        top = grp[grp.fitness >= grp.fitness.quantile(0.75)].id.values
        for x in top:
            a = x
            for _ in range(K):
                a = par.get(a, -1)
                if a < 0: break
            if a >= 0 and gen_of.get(a) == g - K: marked.add(a)
    C = L[(L.crossover == 0) & (L.op >= 0)].copy()
    C["d"] = C.fitness - C.parent_fitness
    C["neutro"] = C.d == 0
    C["retr"] = C.id.isin(marked)
    C = C[C.gen <= L.gen.max() - K]
    return C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default="F1Npiloto"); ap.add_argument("--k", type=int, default=25); ap.add_argument("--g0", type=int, default=1000)
    a = ap.parse_args()
    pd.set_option("display.width", 220)
    print(f"== 1) éxito inmediato vs crédito retrasado (K = {a.k} generaciones) ==")
    for rob, env in ROB:
        runs = [d for d in glob.glob(f"runs_cluster/{a.prefix}_{rob}/{env}/*/s*") if os.path.exists(d + "/lineage.csv")]
        if not runs: continue
        C = pd.concat([run_stats(d, a.k) for d in runs])
        nn = C[~C.neutro]
        scale = nn.d.abs().median()
        t = pd.DataFrame({
            "hijos": C.groupby("op").size(),
            "neutros": C.groupby("op").neutro.mean(),
            "a_exito": nn.groupby("op").d.apply(lambda x: (x > 0).mean()),
            "b_tamano": nn[nn.d > 0].groupby("op").d.median() / scale,
            "c_retrasado": nn.groupby("op").retr.mean(),
        })
        t.index = [OPS[i] for i in t.index]
        r = spearmanr(t.a_exito, t.c_retrasado).statistic
        rb = spearmanr(t.a_exito * t.b_tamano, t.c_retrasado).statistic
        print(f"\n{rob}: {len(runs)} corridas; Spearman(a, c) = {r:.2f}; Spearman(a×b, c) = {rb:.2f}"
              f"  -> {'AGREGAR brazo retrasado' if r < 0.5 else 'el retraso no reordena'}")
        print(t.round(3).sort_values("c_retrasado", ascending=False).to_string())

    print(f"\n== 2) mezcla final de cada AOS (gen >= {a.g0}) ==")
    rows = {}
    for rob, env in ROB:
        for d in glob.glob(f"runs_cluster/{a.prefix}_{rob}/{env}/*__*/s*"):
            if not os.path.exists(d + "/best_genome.txt"): continue
            o = pd.read_csv(d + "/ops.csv", usecols=["gen", "op_id", "prob"]); o = o[o.gen >= a.g0]
            st, arm = os.path.basename(os.path.dirname(d)).split("__")
            rows.setdefault((arm, rob, st), []).append(o.groupby("op_id").prob.mean().values)
    if not rows: return
    M = pd.DataFrame({k: np.mean(v, 0) * 100 for k, v in rows.items()}, index=OPS).T.round(1)
    for arm in sorted(M.index.get_level_values(0).unique()):
        S = M.loc[arm]; print(f"\n-- {arm} --"); print(S.to_string())
        for rob, _ in ROB:
            if rob in S.index.get_level_values(0) and len(S.loc[rob]) > 1:
                X = S.loc[rob].values; print(f"{rob}: correlación entre partidas {np.corrcoef(X)[np.triu_indices(len(X), 1)].mean():.2f} (n partidas {len(X)})")
        means = S.groupby(level=0).mean()
        if len(means) > 1: print("correlación entre robots:", np.corrcoef(means.values)[np.triu_indices(len(means), 1)].round(2), list(means.index))
    print("\n== 3) examen (100 episodios), sólo como control de cordura; fijas de F1P20 en las mismas semillas ==")
    def exam(d):
        try: return float([l for l in open(d + "/generalization.txt") if l.startswith("test_mean")][0].split("=")[1])
        except Exception: return np.nan
    for rob, env in ROB:
        div = 187.0 if rob == "idp" else 125.0
        seeds = sorted({os.path.basename(d) for d in glob.glob(f"runs_cluster/{a.prefix}_{rob}/{env}/*/s*")})
        if not seeds: continue
        line = []
        for ref in ["ref_uniforme", "ref_optuna20"]:
            v = [exam(f"runs_cluster/F1P20_{rob}/{env}/{ref}/{s}") for s in seeds]
            if not all(np.isnan(v)): line.append(f"{ref} {np.nanmean(v) / div:.1f}")
        for d in sorted(glob.glob(f"runs_cluster/{a.prefix}_{rob}/{env}/*__*")):
            v = [exam(f"{d}/{s}") for s in seeds]; k = np.sum(~np.isnan(v))
            if k: line.append(f"{os.path.basename(d)} {np.nanmean(v) / div:.1f} (n {k})")
        print(f"{rob} [{'s de 50' if rob == 'idp' else 'm'}]: " + " | ".join(line))


if __name__ == "__main__":
    main()
