import warnings, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.model_selection import GroupKFold
from scipy.stats import spearmanr
warnings.filterwarnings("ignore")
OPS = ["perturb_w","reassign_w","add_conn","add_node","toggle","flip","neuron_type","i_offset","tau","del_conn","del_node"]
A = ["a_"+o for o in OPS]; H = 4
SETS = {"11 (critico)": ["frac","L","trend","neur","grow","conns","best_neur","species","silent","Tb","Tm"],
        "7": ["frac","L","trend","neur","grow","species","silent"],
        "5": ["frac","L","trend","species","neur"],
        "4 (avance, calidad, estanc., diversidad)": ["frac","L","trend","species"],
        "1 (solo avance)": ["frac"], "0 (sin estado)": []}
d = pd.read_pickle("results/f2_estado_c2.pkl"); G = d.G.mode()[0]
d = d[(d.G == G) & (d.islands == 1) & (d.max_hidden > 100) & ~d.seed.between(711, 720)].copy()
d["lvl"] = 0.5*(d.probe_gen + d.probe_best); rng = np.random.default_rng(1)
mk = lambda: HGB(max_iter=300, learning_rate=0.06, max_leaf_nodes=24, min_samples_leaf=40, l2_regularization=1.0, early_stopping=False, random_state=0)
def cv(t, cols):
    if not cols: return 0.0
    X = t[cols].values; y = t.y.values; p = np.zeros(len(t))
    for tr, te in GroupKFold(5).split(X, y, t.dir): p[te] = mk().fit(X[tr], y[tr]).predict(X[te])
    return 1 - ((y-p)**2).sum()/((y-y.mean())**2).sum()
for e in ["idp","hopper","walker"]:
    g = d[d.env == e].sort_values(["dir","k"]).copy(); gb = g.groupby("dir")
    scale = float(g[g.k == gb.k.transform("max")].lvl.quantile(0.9))
    g["L"] = g.lvl/scale; g["Tb"] = g.train_best/scale; g["Tm"] = g.train_mean/g.train_best.replace(0, np.nan)
    g["trend"] = g.L - gb.L.shift(H); g["grow"] = g.neur/gb.neur.shift(H); g["y"] = gb.L.shift(-H) - g.L
    for o in OPS:
        s = gb["p_"+o].shift(-1)
        for j in range(2, H+1): s = s + gb["p_"+o].shift(-j)
        g["a_"+o] = s/H
    t = g.dropna(subset=["y","a_perturb_w"])
    lo = np.maximum(0.01, t[A].quantile(0.02).values); hi = t[A].quantile(0.98).values
    cand = []
    while len(cand) < 2000:
        c = rng.dirichlet(np.ones(11)*rng.choice([0.5,1,2,4]), 4000); cand += list(c[((c >= lo) & (c <= hi)).all(1)])
    cand = np.array(cand[:2000])
    print(f"== {e}: {t.dir.nunique()} corridas, {len(t)} transiciones")
    print(f"   {'estado':42s} R2 estado  R2 estado+mezcla  aporte mezcla  recomendacion inicio/medio/final (Spearman)  misma mejor mezcla")
    for name, S in SETS.items():
        r_s = cv(t, S); r_sm = cv(t, S + A)
        m = mk().fit(t[S + A].values, t.y.values)
        preds = []
        for a0, a1 in [(0, .25), (.4, .6), (.75, 1.01)]:
            st = t[(t.frac >= a0) & (t.frac < a1)][S].median().values if S else np.array([])
            X = np.hstack([np.tile(st, (len(cand), 1)), cand]) if S else cand
            preds.append(m.predict(X))
        c1 = spearmanr(preds[0], preds[1])[0]; c2 = spearmanr(preds[0], preds[2])[0]
        top = [set(np.argsort(-p)[:40]) for p in preds]; ov = len(top[0] & top[2])/40
        print(f"   {name:42s} {r_s:8.3f}  {r_sm:15.3f}  {r_sm-r_s:+12.3f}   {c1:5.2f} / {c2:5.2f}                               {100*ov:3.0f} % de las 40 mejores")
