import glob, os, re, sys, csv, statistics as st
from collections import defaultdict
try:
    from scipy.stats import mannwhitneyu, wilcoxon
except Exception:
    mannwhitneyu = wilcoxon = None
import pathlib
R = str(pathlib.Path(__file__).resolve().parent.parent / "runs")  # ejecutar desde cualquier cwd
def load(d):
    out = {}
    for f in glob.glob(d + "/s*/gen.csv"):
        m = re.search(r"s(\d+)", os.path.basename(os.path.dirname(f)))
        if not m: continue
        rows = list(csv.DictReader(open(f)))
        if len(rows) < 600 and not os.path.exists(os.path.dirname(f) + "/best_genome.txt"): continue
        out[int(m.group(1))] = float(rows[-1]["best_ever"])
    return out
def a12(a, b):
    n = 0
    for x in a:
        for y in b:
            n += 1 if x > y else (0.5 if x == y else 0)
    return n / (len(a) * len(b))
def cmp(name, base, test):
    seeds = sorted(set(base) & set(test))
    a = [base[s] for s in seeds]; b = [test[s] for s in seeds]
    p = mannwhitneyu(b, a, alternative="greater").pvalue if mannwhitneyu else float("nan")
    try: pw = wilcoxon(b, a, alternative="greater").pvalue if wilcoxon else float("nan")
    except Exception: pw = float("nan")
    wins = sum(x > y for x, y in zip(b, a))
    print(f"  {name:28s} n={len(seeds):2d}  base mean {st.mean(a):8.2f} med {st.median(a):8.2f} | test mean {st.mean(b):8.2f} med {st.median(b):8.2f} | gap {st.mean(b)-st.mean(a):+8.2f}  MWU p={p:.3f} Wilcoxon p={pw:.3f} A12={a12(b,a):.2f} wins {wins}/{len(seeds)}")
envs = {
  "dpole_nv": {"static": "exp3/dpole_nv/static", "mw_rank_lin": "exp3/dpole_nv/mw_rank_lin", "mwctx3": "exp4/dpole_nv/mwctx3_rank_lin", "mwctx2": "exp4/dpole_nv/mwctx2_rank_lin"},
  "popgym_rp4": {"static": "screen/popgym_rp4/static", "mw_rank_lin": "screen/popgym_rp4/mw_rank_lin", "mwctx3": "exp4/popgym_rp4/mwctx3_rank_lin"},
  "popgym_npcp": {"static": "screen/popgym_npcp/static", "mw_rank_lin": "screen/popgym_npcp/mw_rank_lin", "mwctx3": "exp4/popgym_npcp/mwctx3_rank_lin"},
}
for env, conds in envs.items():
    print(f"\n== {env}")
    D = {k: load(f"{R}/{v}") for k, v in conds.items()}
    for k, v in D.items(): print(f"  {k}: {len(v)} seeds, mean {st.mean(v.values()):.2f}" if v else f"  {k}: 0 seeds")
    for t in [k for k in conds if k.startswith("mwctx")]:
        cmp(f"{t} vs static", D["static"], D[t])
        cmp(f"{t} vs mw_rank_lin", D["mw_rank_lin"], D[t])
    cmp("mw_rank_lin vs static", D["static"], D["mw_rank_lin"])
    # tail
    for k in D:
        v = list(D[k].values())
        if v: print(f"  {k:12s} top-5 mean {st.mean(sorted(v)[-5:]):.1f}  min {min(v):.1f}  max {max(v):.1f}")
    # learned per-context policy (mean prob over gens 300-600, mwctx3)
    probs = defaultdict(lambda: defaultdict(list))
    for f in glob.glob(f"{R}/{conds['mwctx3']}/s*/ctx_probs.csv"):
        for r in csv.DictReader(open(f)):
            if int(r["gen"]) >= 300: probs[int(r["ctx"])][r["op_name"]].append(float(r["prob"]))
    if probs:
        ops = sorted(probs[0], key=lambda o: -st.mean(probs[0][o]))
        print("  política aprendida (prob media gens 300-600) por contexto 0=<p50 1=p50-90 2=top10%:")
        print("   " + " ".join(f"{o[:9]:>9s}" for o in ops))
        for c in sorted(probs): print(f"  {c}" + " ".join(f"{st.mean(probs[c][o]):9.3f}" for o in ops))
