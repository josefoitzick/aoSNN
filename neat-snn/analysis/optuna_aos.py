#!/usr/bin/env python3
"""Fase 1, paso 3: Optuna sobre los parámetros PROPIOS de un AOS sin estado (docs/metodologia-aos.md §7).

  ~/neat-venv/bin/python analysis/optuna_aos.py <pm|ap|mw|frrmab|aucmab|faucmab|dyts|recpm> --gens 300
        [--trials 60] [--robots idp,hopper,walker] [--seeds 201,202,203] [--par 8] [--threads 2] [--bin build/neat_snn_F1s]

Una sola configuración del método para todos los robots: el objetivo de una prueba es la media, entre robots, de
(curva reservada final media de las semillas) / (referencia del robot). La referencia es la curva reservada final media del brazo
`uniform` de la prueba de métodos (runs_cluster/F1_metodos_<robot>/<env>/uniform/, todas sus semillas), fija durante el estudio:
objetivo 1.0 = igual que 1/11. NEAT y el fenotipo quedan congelados; el AOS parte de 1/11 (caso 1).
Prueba 0 fija = la configuración de la prueba de métodos (§5). TPE multivariado; poda del cuartil inferior desde la prueba 13,
con informes cada 50 generaciones desde la 100. Reanudable (estudio en runs_cluster/F1_optunaaos_<método>/study.db).
Salida: data/aos/<método>_optuna.txt (flags) y results/optuna_aos_<método>.csv.
"""
import argparse, concurrent.futures as cf, glob, os, subprocess, sys, threading, time

import optuna

# método -> (flags fijos, [(nombre, flag, tipo, lo, hi | opciones)], configuración de la prueba de métodos)
SPACES = {
    "pm":      ("--selector pm --prior uniform",
                [("pmin", "--pmin", "logf", 0.005, 0.08), ("window", "--aos-window", "logi", 50, 1500), ("credit", "--credit", "cat", ["raw", "rank"])],
                {"pmin": 0.02, "window": 300, "credit": "raw"}),
    "ap":      ("--selector ap --prior uniform",
                [("pmin", "--pmin", "logf", 0.005, 0.08), ("beta", "--beta", "f", 0.05, 0.9), ("window", "--aos-window", "logi", 50, 1500), ("credit", "--credit", "cat", ["raw", "rank"])],
                {"pmin": 0.02, "beta": 0.3, "window": 300, "credit": "raw"}),
    "mw":      ("--selector mw --prior uniform",
                [("eta", "--eta", "logf", 0.25, 4.0), ("pmin", "--pmin", "logf", 0.005, 0.08), ("window", "--aos-window", "logi", 50, 1500),
                 ("credit", "--credit", "cat", ["raw", "rank"]), ("lineage", "--lineage", "cat", [0, 3])],
                {"eta": 1.0, "pmin": 0.05, "window": 300, "credit": "rank", "lineage": 3}),
    "frrmab":  ("--selector frrmab",
                [("c", "--ucb-c", "logf", 0.05, 10.0), ("decay", "--decay", "f", 0.3, 1.0), ("window", "--aos-window", "logi", 75, 1500)],
                {"c": 1.0, "decay": 1.0, "window": 300}),
    "aucmab":  ("--selector aucmab",
                [("c", "--ucb-c", "logf", 0.01, 10.0), ("decay", "--decay", "f", 0.3, 1.0), ("window", "--aos-window", "logi", 75, 1500)],
                {"c": 0.5, "decay": 0.5, "window": 300}),
    "faucmab": ("--selector faucmab",
                [("c", "--ucb-c", "logf", 0.01, 10.0), ("decay", "--decay", "f", 0.3, 1.0), ("window", "--aos-window", "logi", 75, 1500)],
                {"c": 0.5, "decay": 0.5, "window": 300}),
    "dyts":    ("--selector dyts", [("cap", "--ts-cap", "logf", 20.0, 3000.0)], {"cap": 100.0}),
    "recpm":   ("--selector recpm --prior uniform",
                [("gamma", "--recpm-gamma", "f", 0.05, 0.95), ("pmin", "--pmin", "logf", 0.005, 0.08)], {"gamma": 0.46, "pmin": 0.02}),
}


def fenotipo(robot):
    out = subprocess.run(["bash", "-c", f"source fenotipo_congelado.sh && fenotipo {robot}"], capture_output=True, text=True, check=True)
    return out.stdout.split()


def curve(path):
    try:
        rows = [l.split(",") for l in open(path).read().split("\n")[1:] if l.strip()]
        return {int(r[0]): float(r[2]) for r in rows}
    except (OSError, ValueError, IndexError):
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=sorted(SPACES))
    ap.add_argument("--gens", type=int, required=True)
    ap.add_argument("--trials", type=int, default=60)
    ap.add_argument("--robots", default="idp,hopper,walker")
    ap.add_argument("--seeds", default="201,202,203")
    ap.add_argument("--par", type=int, default=8)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--bin", default="build/neat_snn_F1s")
    ap.add_argument("--root", default="runs_cluster")
    ap.add_argument("--ref-root", default="runs_cluster", help="dónde están las carpetas F1_metodos_<robot> de referencia")
    ap.add_argument("--prune-after", type=int, default=12)
    ap.add_argument("--no-prune", action="store_true")
    ap.add_argument("--poll", type=float, default=15.0)
    a = ap.parse_args()
    seeds = [int(s) for s in a.seeds.split(",")]
    robots = a.robots.split(",")
    fixed, space, start = SPACES[a.method]
    flags = {r: fenotipo(r) for r in robots}
    env = {r: flags[r][flags[r].index("--env") + 1] for r in robots}
    steps = [g for g in range(100, a.gens + 1, 50)]
    # referencia por robot y generación: brazo uniform de la prueba de métodos
    ref = {}
    for r in robots:
        cs = [curve(f) for f in glob.glob(f"{a.ref_root}/F1_metodos_{r}/{env[r]}/uniform/s*/test.csv")]
        cs = [c for c in cs if a.gens in c]
        if len(cs) < 5:
            sys.exit(f"faltan corridas uniform terminadas de {r} en {a.ref_root}/F1_metodos_{r} (hay {len(cs)})")
        ref[r] = {g: sum(c[g] for c in cs) / len(cs) for g in steps}
        print(f"referencia {r}: uniform, {len(cs)} semillas, reservada final {ref[r][a.gens]:.1f}", flush=True)
    base = f"{a.root}/F1_optunaaos_{a.method}"
    os.makedirs(base, exist_ok=True)
    lock = threading.Lock()

    def flags_of(params):
        out = fixed.split()
        for name, flag, *_ in space:
            v = params[name]
            if name == "lineage" and int(v) == 0:
                continue
            out += [flag, f"{v:.6g}" if isinstance(v, float) else str(v)]
        return out

    def evaluate(trial, params):
        d = f"{base}/t{trial.number:04d}"
        os.makedirs(d, exist_ok=True)
        mflags = flags_of(params)
        with open(f"{d}/flags.txt", "w") as f:
            f.write(" ".join(mflags) + "\n")
        dirs, procs = {}, {}
        for r in robots:
            for s in seeds:
                ds = f"{d}/{env[r]}/s{s}"
                dirs[(r, s)] = ds
                if os.path.exists(f"{ds}/best_genome.txt"):
                    continue
                os.makedirs(ds, exist_ok=True)
                cmd = [a.bin] + flags[r] + ["--test-every", "50", "--checkpoint-every", "50"] + mflags + ["--seed", str(s), "--gens", str(a.gens),
                                                                                                        "--threads", str(a.threads), "--out", ds, "--quiet"]
                procs[(r, s)] = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def score(g, curves):
            return sum(sum(curves[(r, s)][g] for s in seeds) / len(seeds) / ref[r][g] for r in robots) / len(robots)

        reported = set()
        while True:
            alive = any(p.poll() is None for p in procs.values())
            curves = {k: curve(f"{ds}/test.csv") for k, ds in dirs.items()}
            for g in steps[:-1]:
                if g in reported or not all(g in c for c in curves.values()):
                    continue
                v = score(g, curves)
                reported.add(g)
                with lock:
                    trial.report(v, g)
                    stop = (not a.no_prune) and trial.should_prune()
                if stop:
                    for p in procs.values():
                        if p.poll() is None:
                            p.terminate()
                    for p in procs.values():
                        p.wait()
                    raise optuna.TrialPruned(f"podada en la generación {g} con {v:.3f}")
            if not alive:
                break
            time.sleep(a.poll)
        for k, p in procs.items():
            if p.returncode != 0:
                raise RuntimeError(f"{dirs[k]}: código {p.returncode}")
        curves = {k: curve(f"{ds}/test.csv") for k, ds in dirs.items()}
        if not all(a.gens in c for c in curves.values()):
            raise RuntimeError(f"{d}: alguna corrida no llegó a la generación {a.gens}")
        per = {r: sum(curves[(r, s)][a.gens] for s in seeds) / len(seeds) / ref[r][a.gens] for r in robots}
        return score(a.gens, curves), per

    def suggest(trial):
        params = {}
        for name, _flag, kind, *rng in space:
            if kind == "logf": params[name] = trial.suggest_float(name, rng[0], rng[1], log=True)
            elif kind == "f":  params[name] = trial.suggest_float(name, rng[0], rng[1])
            elif kind == "logi": params[name] = trial.suggest_int(name, rng[0], rng[1], log=True)
            else: params[name] = trial.suggest_categorical(name, rng[0])
        return params

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    storage = f"sqlite:///{base}/study.db"
    name = f"aos_{a.method}_g{a.gens}"
    try:
        n_prev = len(optuna.load_study(study_name=name, storage=storage).trials)
    except KeyError:
        n_prev = 0
    sampler = optuna.samplers.TPESampler(seed=2026 + n_prev, constant_liar=True, multivariate=True, n_startup_trials=12)
    pruner = optuna.pruners.PercentilePruner(75.0, n_startup_trials=a.prune_after, n_warmup_steps=0, n_min_trials=min(10, a.prune_after))   # conserva el 75 % superior
    study = optuna.create_study(study_name=name, storage=storage, direction="maximize", sampler=sampler, pruner=pruner, load_if_exists=True)
    ST = optuna.trial.TrialState
    if not study.trials:
        study.enqueue_trial(start)                       # prueba 0: la configuración de la prueba de métodos
    for t in study.get_trials(deepcopy=False, states=[ST.RUNNING]):
        study.enqueue_trial(t.params)
        study.tell(t.number, state=ST.FAIL)
    done = len(study.get_trials(deepcopy=False, states=[ST.COMPLETE, ST.PRUNED]))
    left = max(0, a.trials - done)
    print(f"{a.method}, {a.gens} generaciones, robots {robots}: {done} pruebas hechas, faltan {left}; {a.par} en paralelo × {len(robots) * len(seeds)} corridas × {a.threads} hebras", flush=True)

    with cf.ThreadPoolExecutor(a.par) as pool:
        running = {}
        while left > 0 or running:
            while left > 0 and len(running) < a.par:
                with lock:
                    trial = study.ask()
                params = suggest(trial)
                running[pool.submit(evaluate, trial, params)] = trial
                left -= 1
            finished, _ = cf.wait(running, return_when=cf.FIRST_COMPLETED)
            for fut in finished:
                trial = running.pop(fut)
                try:
                    val, per = fut.result()
                except optuna.TrialPruned as e:
                    with lock:
                        study.tell(trial, state=ST.PRUNED)
                    print(f"prueba {trial.number:4d}: {e}", flush=True)
                    continue
                except Exception as e:
                    print(f"prueba {trial.number}: FALLÓ: {e}", flush=True)
                    with lock:
                        study.tell(trial, state=ST.FAIL)
                    continue
                for r, v in per.items():
                    trial.set_user_attr(r, v)
                with lock:
                    study.tell(trial, val)
                print(f"prueba {trial.number:4d}: {val:6.3f}  (" + ", ".join(f"{r} {v:.2f}" for r, v in per.items()) + f")   mejor {study.best_value:.3f} (prueba {study.best_trial.number})", flush=True)

    best = study.best_trial
    os.makedirs("data/aos", exist_ok=True); os.makedirs("results", exist_ok=True)
    with open(f"data/aos/{a.method}_optuna.txt", "w") as f:
        f.write(" ".join(flags_of(best.params)) + "\n")
    comp = study.get_trials(deepcopy=False, states=[ST.COMPLETE])
    with open(f"results/optuna_aos_{a.method}.csv", "w") as f:
        f.write("trial,value," + ",".join(robots) + "," + ",".join(n for n, *_ in space) + "\n")
        for t in comp:
            f.write(f"{t.number},{t.value}," + ",".join(str(t.user_attrs.get(r, "")) for r in robots) + "," + ",".join(str(t.params[n]) for n, *_ in space) + "\n")
    t0 = next((t.value for t in comp if t.number == 0), float("nan"))
    print(f"\nmejor: prueba {best.number}, objetivo {best.value:.3f} (1.0 = uniform; configuración de partida {t0:.3f})")
    print("flags: " + " ".join(flags_of(best.params)))
    edge = [n for n, _f, kind, *rng in space if kind != "cat" and (best.params[n] <= rng[0] * 1.02 or best.params[n] >= rng[1] * 0.98)]
    print("parámetros en el borde del espacio: " + (", ".join(edge) if edge else "ninguno"))


if __name__ == "__main__":
    sys.exit(main())
