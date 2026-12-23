#!/usr/bin/env python3
"""Caso 2 del profesor: Optuna sobre las 11 tasas estáticas de los operadores, por robot (docs/metodologia-aos.md §3).

  ~/neat-venv/bin/python analysis/optuna_rates.py <idp|hopper|walker|ant> --gens G
        [--trials 100] [--seeds 201,202,203] [--par 8] [--threads 2] [--bin build/neat_snn_F1] [--root runs_cluster]

NEAT clásico (`--selector static --probs ...`) con el fenotipo congelado (fenotipo_congelado.sh). Nada más se toca.
  espacio   11 pesos log-uniformes en [0.01, 1], normalizados a suma 1, con piso 0.005 por operador.
  objetivo  --objective exam (por defecto, versión 2): media entre semillas del examen final (test_mean de generalization.txt,
            100 episodios nuevos al campeón). --objective probe: la curva reservada final (versión 1; casi no predice el examen a g1000).
  semillas  --seeds-per-trial k (versión 2): semillas NUEVAS en cada prueba, 10000 + 10·prueba + i (disjuntas de 101–140 y 201–240).
            --seeds 201,202,203 (versión 1): las mismas semillas en todas las pruebas.
  muestreo  TPE (semilla 2026, multivariado, constant_liar para pruebas en paralelo); pruebas 0 y 1 fijas: tasas por defecto y 1/11.
  poda      cada 50 generaciones desde la 100 se informa la media reservada; desde la prueba 21 una prueba se corta si queda en el
            25 % inferior de las anteriores en esa misma generación (PercentilePruner con percentil 75: conserva el 75 % superior). --no-prune la desactiva.
Reanudable: el estudio vive en <root>/<prefijo>_<robot>/study.db y cada corrida salta si ya tiene best_genome.txt.
Las pruebas cortadas a medias (límite de tiempo) se retoman con su mismo número y semillas desde su punto de control (2026-12-20).
Al terminar escribe data/rates/<robot>_<tag>.txt (11 tasas separadas por coma) y results/<tag>_<robot>.csv (todas las pruebas).
Versión 2 (caso 2 rehecho, 2026-11-17): --gens 500 --trials 50 --seeds-per-trial 3 --tag optuna2 --prefix F0_optuna2 --no-prune.
"""
import argparse, concurrent.futures as cf, os, subprocess, sys, threading, time

import optuna

OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
DEFAULT = [0.50, 0.10, 0.12, 0.05, 0.03, 0.04, 0.05, 0.05, 0.03, 0.02, 0.01]
PESOS = [0.40, 0.20, 0.03, 0.02, 0.02, 0.02, 0.02, 0.15, 0.10, 0.02, 0.02]        # mezclas de la escalera de población
ESTRUCTURA = [0.05, 0.03, 0.25, 0.15, 0.10, 0.10, 0.07, 0.03, 0.02, 0.10, 0.10]
FLOOR, LO, HI = 0.005, 0.01, 1.0


def rates_of(weights):
    s = sum(weights)
    p = [max(FLOOR, w / s) for w in weights]
    s = sum(p)
    return [x / s for x in p]


def fenotipo(robot):
    out = subprocess.run(["bash", "-c", f"source fenotipo_congelado.sh && fenotipo {robot}"], capture_output=True, text=True, check=True)
    return out.stdout.split()


def exam_of(path):
    for line in open(path):
        if line.startswith("test_mean="):
            return float(line.split("=")[1])
    raise RuntimeError(f"{path}: sin test_mean")


def last_probe(path):
    rows = [l for l in open(path).read().split("\n")[1:] if l.strip()]
    gen, _best, probe = rows[-1].split(",")[:3]
    return int(gen), float(probe)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("robot", choices=["idp", "hopper", "walker", "ant", "idp_p", "hopper_p", "walker_p", "ant_p"])
    ap.add_argument("--gens", type=int, required=True)
    ap.add_argument("--trials", type=int, default=100)
    ap.add_argument("--no-prune", action="store_true", help="sin poda (todas las pruebas corren completas)")
    ap.add_argument("--prune-after", type=int, default=20, help="pruebas completas antes de empezar a podar")
    ap.add_argument("--poll", type=float, default=15.0, help="segundos entre revisiones de las corridas")
    ap.add_argument("--seeds", default="201,202,203", help="versión 1: las mismas semillas en todas las pruebas")
    ap.add_argument("--seeds-per-trial", type=int, default=0, help="versión 2: k semillas nuevas por prueba (0 = usar --seeds)")
    ap.add_argument("--objective", choices=["exam", "probe"], default="exam")
    ap.add_argument("--tag", default="optuna", help="nombre de las salidas: data/rates/<robot>_<tag>.txt, results/<tag>_<robot>.csv")
    ap.add_argument("--prefix", default="F1_optuna", help="carpeta del estudio: <root>/<prefix>_<robot>")
    ap.add_argument("--par", type=int, default=8, help="pruebas en paralelo")
    ap.add_argument("--threads", type=int, default=2, help="hebras por corrida")
    ap.add_argument("--bin", default="build/neat_snn_F1s")
    ap.add_argument("--root", default="runs_cluster")
    ap.add_argument("--pop", type=int, default=0, help="población (0 = la del fenotipo congelado, 150)")
    ap.add_argument("--target-species", type=int, default=0, help="especies objetivo (0 = la del binario, 10)")
    ap.add_argument("--startup", type=int, default=20, help="pruebas al azar antes de que TPE use su modelo")
    a = ap.parse_args()
    fixed_seeds = [int(s) for s in a.seeds.split(",")]
    def seeds_of(n):
        return [10000 + 10 * n + i for i in range(a.seeds_per_trial)] if a.seeds_per_trial else fixed_seeds
    nseeds = a.seeds_per_trial or len(fixed_seeds)
    flags = fenotipo(a.robot)
    if a.pop:
        flags[flags.index("--pop") + 1] = str(a.pop)
    if a.target_species:
        flags += ["--target-species", str(a.target_species)]
    env = flags[flags.index("--env") + 1]
    base = f"{a.root}/{a.prefix}_{a.robot}"
    os.makedirs(base, exist_ok=True)
    every = 50 if a.gens % 50 == 0 else a.gens

    prune_steps = [g for g in range(100, a.gens, 50)]      # generaciones en que se informa el valor intermedio
    lock = threading.Lock()

    def curve(path):
        try:
            rows = [l.split(",") for l in open(path).read().split("\n")[1:] if l.strip()]
            return {int(r[0]): float(r[2]) for r in rows}
        except (OSError, ValueError, IndexError):
            return {}

    def evaluate(trial, probs):
        """Corre las semillas en paralelo; informa la media de la curva reservada en prune_steps y corta la prueba si el podador lo pide."""
        d = f"{base}/t{trial.number:04d}"
        os.makedirs(d, exist_ok=True)
        with open(f"{d}/probs.txt", "w") as f:
            f.write(",".join(f"{p:.6f}" for p in probs) + "\n")
        dirs = {s: f"{d}/{env}/static/s{s}" for s in seeds_of(trial.number)}
        procs = {}
        for s, ds in dirs.items():
            if os.path.exists(f"{ds}/best_genome.txt") and (a.objective != "exam" or os.path.exists(f"{ds}/generalization.txt")):
                continue                                   # terminada (el campeón se escribe antes del examen: sin examen, se repite sólo eso)
            os.makedirs(ds, exist_ok=True)
            cmd = [a.bin] + flags + ["--test-every", str(every), "--checkpoint-every", "50", "--selector", "static",
                                     "--probs", ",".join(f"{p:.6f}" for p in probs), "--seed", str(s), "--gens", str(a.gens),
                                     "--threads", str(a.threads), "--out", ds, "--quiet"]
            procs[s] = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        reported = set()
        while True:
            alive = any(p.poll() is None for p in procs.values())
            curves = [curve(f"{ds}/test.csv") for ds in dirs.values()]
            for g in prune_steps:
                if g in reported or not all(g in c for c in curves):
                    continue
                v = sum(c[g] for c in curves) / len(curves)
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
                    raise optuna.TrialPruned(f"podada en la generación {g} con {v:.2f}")
            if not alive:
                break
            time.sleep(a.poll)
        for s, p in procs.items():
            if p.returncode != 0:
                raise RuntimeError(f"{dirs[s]}: código {p.returncode}")
        vals = []
        for s, ds in dirs.items():
            gen, probe = last_probe(f"{ds}/test.csv")
            if gen != a.gens:
                raise RuntimeError(f"{ds}: test.csv termina en la generación {gen}, no en {a.gens}")
            vals.append(exam_of(f"{ds}/generalization.txt") if a.objective == "exam" else probe)
        return list(dirs), vals

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    storage = f"sqlite:///{base}/study.db"
    try:        # al reanudar, la semilla del muestreador avanza con las pruebas ya hechas (si no, repetiría los mismos puntos)
        n_prev = len(optuna.load_study(study_name=f"rates_{a.robot}_g{a.gens}", storage=storage).trials)
    except KeyError:
        n_prev = 0
    sampler = optuna.samplers.TPESampler(seed=2026 + n_prev, constant_liar=True, multivariate=True, n_startup_trials=a.startup)
    pruner = optuna.pruners.PercentilePruner(75.0, n_startup_trials=a.prune_after, n_warmup_steps=0, n_min_trials=min(10, a.prune_after))
    study = optuna.create_study(study_name=f"rates_{a.robot}_g{a.gens}", storage=storage, direction="maximize", sampler=sampler, pruner=pruner, load_if_exists=True)
    ST = optuna.trial.TrialState
    if not study.trials:
        study.enqueue_trial({f"w_{o}": p for o, p in zip(OPS, DEFAULT)})                # prueba 0: tasas por defecto
        study.enqueue_trial({f"w_{o}": 0.1 for o in OPS})                                # prueba 1: 1/11
        if a.pop:                                                                        # condición de población chica: las otras dos
            study.enqueue_trial({f"w_{o}": p for o, p in zip(OPS, PESOS)})               # mezclas de la escalera, pruebas 2 y 3
            study.enqueue_trial({f"w_{o}": p for o, p in zip(OPS, ESTRUCTURA)})
    resume = []                                                                          # reanudar: las que quedaron a medias siguen con
    for t in study.get_trials(deepcopy=False, states=[ST.RUNNING]):                      # su número, semillas, carpeta y punto de control
        if all(f"w_{o}" in t.params for o in OPS):
            resume.append(t)
        else:                                                                            # cortada antes de tener su mezcla completa
            study.tell(t.number, state=ST.FAIL)
    done = len(study.get_trials(deepcopy=False, states=[ST.COMPLETE, ST.PRUNED]))
    left = max(0, a.trials - done)
    print(f"{a.robot} ({env}), {a.gens} generaciones, objetivo {a.objective}: {done} pruebas hechas, faltan {left}; "
          f"{a.par} en paralelo × {nseeds} semillas × {a.threads} hebras", flush=True)
    if resume:
        print("retomadas desde su punto de control: " + " ".join(str(t.number) for t in resume), flush=True)

    # Un solo hilo pide y entrega las pruebas (ask/tell); las corridas van en un grupo de hilos.
    fallidas = []
    with cf.ThreadPoolExecutor(a.par) as pool:
        running = {}
        while left > 0 or running:
            while left > 0 and len(running) < a.par:
                with lock:
                    trial = optuna.trial.Trial(study, resume.pop(0)._trial_id) if resume else study.ask()
                probs = rates_of([trial.suggest_float(f"w_{o}", LO, HI, log=True) for o in OPS])
                for o, pr in zip(OPS, probs):
                    trial.set_user_attr(f"p_{o}", pr)
                running[pool.submit(evaluate, trial, probs)] = trial
                left -= 1
            finished, _ = cf.wait(running, return_when=cf.FIRST_COMPLETED)
            for fut in finished:
                trial = running.pop(fut)
                try:
                    used, vals = fut.result()
                except optuna.TrialPruned as e:
                    with lock:
                        study.tell(trial, state=ST.PRUNED)
                    print(f"prueba {trial.number:4d}: {e}", flush=True)
                    continue
                except Exception as e:                      # corrida fallida o detenida: la prueba queda abierta y se retoma al relanzar
                    print(f"prueba {trial.number}: FALLÓ: {e}", flush=True)
                    fallidas.append(trial.number)
                    continue
                for i, (sd, v) in enumerate(zip(used, vals)):
                    trial.set_user_attr(f"v{i}", v)
                    trial.set_user_attr(f"seed{i}", sd)
                with lock:
                    study.tell(trial, sum(vals) / len(vals))
                print(f"prueba {trial.number:4d}: {sum(vals) / len(vals):10.2f}   mejor {study.best_value:10.2f} (prueba {study.best_trial.number})", flush=True)

    if fallidas:                                            # sin todas las pruebas no se escriben las tasas
        print(f"INCOMPLETO: pruebas sin terminar: {' '.join(map(str, sorted(fallidas)))}; no se escriben las tasas (relanzar la misma orden las retoma)", flush=True)
        return 1

    best = study.best_trial
    probs = [best.user_attrs[f"p_{o}"] for o in OPS]
    os.makedirs("data/rates", exist_ok=True)
    os.makedirs("results", exist_ok=True)
    with open(f"data/rates/{a.robot}_{a.tag}.txt", "w") as f:
        f.write(",".join(f"{p:.6f}" for p in probs) + "\n")
    with open(f"results/{a.tag}_{a.robot}.csv", "w") as f:
        f.write("trial,value," + ",".join(f"v{i}" for i in range(nseeds)) + "," + ",".join(f"seed{i}" for i in range(nseeds)) + "," + ",".join(OPS) + "\n")
        for t in study.get_trials(deepcopy=False, states=[optuna.trial.TrialState.COMPLETE]):
            f.write(f"{t.number},{t.value}," + ",".join(str(t.user_attrs.get(f"v{i}", "")) for i in range(nseeds)) + ","
                    + ",".join(str(t.user_attrs.get(f"seed{i}", "")) for i in range(nseeds)) + "," + ",".join(f"{t.user_attrs[f'p_{o}']:.6f}" for o in OPS) + "\n")
    comp = study.get_trials(deepcopy=False, states=[optuna.trial.TrialState.COMPLETE])
    ref = {t.number: t.value for t in comp if t.number in (0, 1)}
    print(f"\nmejor: prueba {best.number}, objetivo {best.value:.2f}  (por defecto {ref.get(0, float('nan')):.2f}, 1/11 {ref.get(1, float('nan')):.2f})")
    print("tasas: " + "  ".join(f"{o} {p:.3f}" for o, p in zip(OPS, probs)))
    edge = [o for o, p in zip(OPS, probs) if p <= FLOOR * 1.05]
    print("operadores en el piso: " + (", ".join(edge) if edge else "ninguno"))


if __name__ == "__main__":
    sys.exit(main())
