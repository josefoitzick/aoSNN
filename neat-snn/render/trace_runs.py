#!/usr/bin/env python3
"""Repite campeones de corridas NEAT-SNN y escribe una traza JSON por corrida (qpos por paso) para render_mj.py.

Cada corrida es una carpeta runs_cluster/<campaña>/<env>/<cond>/s<semilla>/ con config.txt y best_genome.txt. El campeón
se reevalúa con el binario actual (build/neat_snn) y la MISMA configuración del controlador que registró config.txt
(env, ganancia, ventana, max_spikes, decodificación, normalización), en episodios nuevos (--eval-seed). De `--candidates`
episodios se elige uno según `--pick`: median (por defecto: episodio representativo, honesto para la tesis), best o first.

  ~/neat-venv/bin/python render/trace_runs.py --out render/traces/walker runs_cluster/N_walker_p_h0_g60/mjwalker_p_h0/static/s{1..20}
  ~/neat-venv/bin/python render/trace_runs.py --out render/traces/k60 --pick median runs_cluster/K_imax60_w200/mjidp/{static,mw_rank_lin}/s7

Salida: <out>/<cond>_s<semilla>.json con los campos del binario (env, model, dt, fitness, steps, states) más label, group,
run, eval_seed, pick y candidates (fitness de todos los episodios probados).
"""
import argparse
import concurrent.futures as cf
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent          # neat-snn/
GROUPS = {"static": "NEAT clásico", "mw_rank_lin": "AOS", "mwctx3_rank_lin": "AOS con estado", "uniform": "uniforme"}


def read_cfg(run):
    cfg = {}
    for line in open(run / "config.txt"):
        if "=" in line:
            k, v = line.rstrip("\n").split("=", 1)
            cfg[k] = v
    return cfg


def controller_flags(cfg):
    f = ["--env", cfg["env"], "--i-max", cfg["i_max"], "--window", cfg["window_ms"], "--max-spikes", cfg["max_spikes"]]
    if cfg.get("decode"):
        f += ["--decode", cfg["decode"]]
    if cfg.get("decode_tau") and cfg["decode_tau"] not in ("0", "0.0"):
        f += ["--decode-tau", cfg["decode_tau"]]
    if cfg.get("encoder"):
        f += ["--encoder", cfg["encoder"], "--pop-n", cfg.get("pop_n", "5")]
    on = cfg.get("obs_norm", "none")
    if on and on != "none":
        f += ["--obs-norm", on, "--obs-norm-k", cfg.get("obs_norm_k", "2")]
    return f


def trace_run(run, args):
    run = pathlib.Path(run).resolve()
    cfg = read_cfg(run)
    genome = run / ("best_genome_reeval.txt" if args.reeval and (run / "best_genome_reeval.txt").exists() else "best_genome.txt")
    cond, seed = run.parent.name, run.name
    cands = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(args.candidates):
            es = args.eval_seed + i
            tf = pathlib.Path(tmp) / f"e{es}.json"
            cmd = [str(args.bin), *controller_flags(cfg), "--eval-genome", str(genome), "--eval-episodes", "1",
                   "--eval-seed", str(es), "--trace", str(tf), "--threads", "1", "--quiet"]
            res = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if res.returncode != 0:
                sys.exit(f"falló {' '.join(cmd)}\n{res.stderr}")
            d = json.load(open(tf))
            if not d.get("model"):
                sys.exit(f"{cfg['env']}: el entorno no escribe traza de qpos (sólo robots MuJoCo y mjidp)")
            cands.append((d["fitness"], es, d))
    order = sorted(cands, key=lambda c: c[0])
    pick = {"median": order[len(order) // 2], "best": order[-1], "first": cands[0]}[args.pick]
    fit, es, d = pick
    d.update(label=f"{cond} {seed}", group=GROUPS.get(cond, cond), cond=cond, seed=seed, run=str(run.relative_to(ROOT)),
             eval_seed=es, pick=args.pick, candidates=[c[0] for c in cands], i_max=cfg["i_max"], window_ms=cfg["window_ms"])
    out = args.out / f"{cond}_{seed}.json"
    json.dump(d, open(out, "w"))
    return out, fit, [round(c[0], 1) for c in order]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", help="carpetas de corrida (con config.txt y best_genome.txt)")
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--pick", choices=["median", "best", "first"], default="median")
    ap.add_argument("--candidates", type=int, default=9, help="episodios nuevos probados por campeón")
    ap.add_argument("--eval-seed", type=int, default=7000, help="semilla base de los episodios (distinta del examen, 999)")
    ap.add_argument("--reeval", action="store_true", help="usar best_genome_reeval.txt si existe")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--bin", type=pathlib.Path, default=ROOT / "build" / "neat_snn")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(args.jobs) as ex:
        for out, fit, order in ex.map(lambda r: trace_run(r, args), args.runs):
            print(f"{out}: fitness {fit:.1f} ({args.pick} de {order})")


if __name__ == "__main__":
    main()
