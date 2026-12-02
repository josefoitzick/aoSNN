"""Fase 1 revisada: ¿cada AOS adapta la mezcla y la mezcla depende del robot?
Para cada brazo de F1P20 (pob 20, gen >= 5000) y F1B (pob 150, gen >= 667), mezcla final por semilla.
Mide: dist = distancia de variación total a 1/11 (cuánto se mueve);
sep = distancia media entre las medias por robot / distancia media entre semillas del mismo robot
(> 1: los robots se distinguen más que las semillas); r2 = fracción de la varianza explicada por el robot
(permutación de etiquetas: p)."""
import pandas as pd, numpy as np, glob, os, sys
from multiprocessing import Pool
R = "runs_cluster"; ROB = [("idp", "mjidp"), ("hopper", "mjhopper_h0"), ("walker", "mjwalker_h0")]
def final_mix(args):
    d, g0 = args
    if not os.path.exists(d + "/best_genome.txt"): return None
    o = pd.read_csv(d + "/ops.csv", usecols=["gen", "op_id", "prob"])
    o = o[o.gen >= g0]; v = o.groupby("op_id").prob.mean().values
    return v / v.sum()
def tv(a, b): return 0.5 * np.abs(a - b).sum()
def r2(X, y):
    tot = ((X - X.mean(0)) ** 2).sum(); w = sum(((X[y == k] - X[y == k].mean(0)) ** 2).sum() for k in np.unique(y))
    return 1 - w / tot
def main(pref, g0, out):
    arms = sorted({os.path.basename(p) for rob, env in ROB for p in glob.glob(f"{R}/{pref}_{rob}/{env}/*") if os.path.isdir(p)})
    jobs = [(f"{R}/{pref}_{rob}/{env}/{a}/s{s}", g0) for a in arms for rob, env in ROB for s in range(501, 521) if pref == "F1B"] + \
           [(f"{R}/{pref}_{rob}/{env}/{a}/s{s}", g0) for a in arms for rob, env in ROB for s in range(701, 721) if pref == "F1P20"]
    with Pool(16) as p: res = p.map(final_mix, jobs, chunksize=8)
    M = {}
    for (d, _), v in zip(jobs, res):
        if v is None: continue
        a, rob = d.split("/")[-2], d.split("/")[1].split("_", 1)[1]; M.setdefault(a, {}).setdefault(rob, []).append(v)
    rng = np.random.default_rng(0); rows = []
    for a, by in M.items():
        if len(by) < 3 or min(len(v) for v in by.values()) < 3: continue
        X = np.vstack([np.array(by[r]) for r, _ in ROB]); y = np.concatenate([[k] * len(by[r]) for k, (r, _) in enumerate(ROB)])
        means = [X[y == k].mean(0) for k in range(3)]
        between = np.mean([tv(means[i], means[j]) for i in range(3) for j in range(i + 1, 3)])
        within = np.mean([tv(X[i], X[j]) for k in range(3) for i in np.where(y == k)[0] for j in np.where(y == k)[0] if i < j])
        r = r2(X, y); perm = [r2(X, rng.permutation(y)) for _ in range(500)]
        cr = np.corrcoef(means)[np.triu_indices(3, 1)]
        rows.append(dict(brazo=a, n=len(y), mueve=np.mean([tv(x, np.full(11, 1 / 11)) for x in X]), entre_robots=between, entre_semillas=within,
                         sep=between / within if within > 0 else np.nan, r2_robot=r, p=np.mean(np.array(perm) >= r), corr_robots=cr.mean()))
    df = pd.DataFrame(rows).sort_values("sep", ascending=False).round(3); df.to_csv(out, index=False)
    pd.set_option("display.width", 220); print(df.to_string(index=False))
if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
