"""Exporta a results/ un CSV compacto con el best_ever final (y en gens 50/150/300/450/600)
por corrida, para todas las campañas en runs/. Así los resultados viajan en el repo sin los 8 GB de logs.
Uso: python analysis/export_results.py [runs] [results]
"""
import csv, glob, os, re, sys
runs = sys.argv[1] if len(sys.argv) > 1 else "runs"
out = sys.argv[2] if len(sys.argv) > 2 else "results"
os.makedirs(out, exist_ok=True)
MARKS = [50, 150, 300, 450, 600, 1000, 1500, 2000, 3000, 4000, 5000]   # corridas largas (Campañas E, F): brecha por presupuesto
rows = []
for f in glob.glob(os.path.join(runs, "*", "*", "*", "s*", "gen.csv")):
    parts = f.replace("\\", "/").split("/")
    camp, env, cond, seed_dir = parts[-5], parts[-4], parts[-3], parts[-2]
    m = re.fullmatch(r"s(\d+)", seed_dir)
    if not m: continue
    try:
        g = list(csv.DictReader(open(f)))
    except Exception:
        continue
    if not g: continue
    done = os.path.exists(os.path.join(os.path.dirname(f), "best_genome.txt"))
    row = {"campaign": camp, "env": env, "cond": cond, "seed": int(m.group(1)), "gens": len(g),
           "finished": int(done), "best_ever": g[-1]["best_ever"]}
    for k in MARKS:
        row[f"best_ever_g{k}"] = g[k - 1]["best_ever"] if len(g) >= k else ""
    for col in ("best_neurons", "best_conns", "n_species"):
        for c in g[-1]:
            if c == col:
                row[col.replace("best_","").replace("n_","")] = g[-1][c]; break
    rows.append(row)
rows.sort(key=lambda r: (r["campaign"], r["env"], r["cond"], r["seed"]))
cols = ["campaign", "env", "cond", "seed", "gens", "finished", "best_ever"] + [f"best_ever_g{k}" for k in MARKS] + ["neurons", "conns", "species"]
with open(os.path.join(out, "best_ever_by_run.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
print(f"{len(rows)} corridas exportadas a {out}/best_ever_by_run.csv")
