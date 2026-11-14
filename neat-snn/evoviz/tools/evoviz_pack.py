#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""evoviz_pack: biblioteca liviana de campañas para la app evoviz (corre en el cluster; la app lo sube y lo llama por SSH).

  python3 evoviz_pack.py scan --runs runs_cluster --out evoviz_data [--rules catalog_rules.json] [--machine mullo]
  python3 evoviz_pack.py pack --runs runs_cluster --out evoviz_data [--top 5] <carpeta>...

scan  recorre <runs>/<carpeta>/<env>/<brazo>/s<semilla>/ leyendo sólo archivos chicos y escribe <out>/catalog.json:
      carpetas (corridas hechas / en curso / detenidas, examen y curva reservada por brazo), estudios (agrupación con nombre
      legible, según las reglas), estudios de Optuna (study.db) y el estado de la máquina (carga, sesiones tmux, cola SLURM).
      Es incremental: guarda en <out>/.cache/scan.json lo ya leído de cada corrida y sólo relee lo que cambió.
pack  arma <out>/campaigns/<carpeta>/ con lo que la app necesita para simular y mostrar esa campaña:
      config, curvas, operadores, examen, campeón, los `top` mejores genomas de cada punto de control (en vez de la población
      entera), percentiles de la población por generación (pop.csv) y la calibración de observaciones que usó.
      Los archivos chicos se enlazan (hardlink) en vez de copiarse cuando el sistema de archivos lo permite.

Sólo biblioteca estándar; compatible con Python 3.6. La última línea de la salida es un JSON con el resultado.
Las líneas "@progress i n texto" informan el avance a la app.
"""
import argparse
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import time

SCHEMA = 1
SMALL = ["config.txt", "gen.csv", "test.csv", "ops.csv", "generalization.txt", "best_genome.txt",
         "best_genome_reeval.txt", "generalization_reeval.txt"]
ROBOTS = [("mjidp", "idp"), ("mjhopper", "hopper"), ("mjwalker", "walker"), ("mjant", "ant"), ("mjhalfcheetah", "cheetah"),
          ("mjswimmer", "swimmer"), ("mjip", "ip"), ("mjreacher", "reacher"), ("mjpusher", "pusher"), ("dmc_", "dmc"),
          ("dpole", "dpole"), ("popgym", "popgym"), ("lunar", "lunar"), ("pendulum", "pendulum"), ("cartpole", "cartpole")]
PHENO_KEYS = ["window_ms", "i_max", "max_spikes", "decode", "decode_tau", "encoder", "obs_norm", "pop_size", "episodes_per_eval",
              "test_episodes", "max_hidden"]


VISITED = set()


def now():
    return time.time()


def progress(i, n, text):
    sys.stdout.write("@progress %d %d %s\n" % (i, n, text))
    sys.stdout.flush()


def robot_of(env):
    for prefix, name in ROBOTS:
        if env.startswith(prefix):
            return name
    return env


def read_config(path):
    cfg = {}
    try:
        with open(path, errors="replace") as f:
            for line in f:
                k = line.find("=")
                if k > 0:
                    cfg[line[:k]] = line[k + 1:].strip()
    except OSError:
        pass
    return cfg


def mtime(path):
    try:
        st = os.stat(path)
        return st.st_mtime, st.st_size
    except OSError:
        return 0.0, -1


def head_tail(path, tail_bytes=6000):
    """Cabecera y últimas filas de un CSV sin leerlo entero."""
    try:
        with open(path, "rb") as f:
            header = f.readline().decode("utf-8", "replace").strip().split(",")
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - tail_bytes))
            chunk = f.read().decode("utf-8", "replace")
    except OSError:
        return [], []
    lines = chunk.split("\n")
    if size > tail_bytes:
        lines = lines[1:]                 # la primera puede venir cortada
    rows = [l.split(",") for l in lines if l.strip() and not l.startswith(header[0] + ",")]
    return header, rows


def fnum(s, default=None):
    try:
        v = float(s)
        return v if v == v and abs(v) != float("inf") else default
    except (TypeError, ValueError):
        return default


# ------------------------------------------------------------------------------------------------ corridas

def scan_run(rdir, cache, stall_s, t_now):
    """Metadatos de una corrida. Usa la caché si no cambiaron los archivos que se miran."""
    g_m, g_s = mtime(os.path.join(rdir, "gen.csv"))
    b_m, _ = mtime(os.path.join(rdir, "best_genome.txt"))
    x_m, _ = mtime(os.path.join(rdir, "generalization.txt"))
    t_m, t_s = mtime(os.path.join(rdir, "test.csv"))
    sig = [round(g_m, 3), g_s, round(b_m, 3), round(x_m, 3), round(t_m, 3), t_s]
    VISITED.add(rdir)
    c = cache.get(rdir)
    if c is not None and c.get("sig") == sig:
        r = c
    else:
        cfg = read_config(os.path.join(rdir, "config.txt"))
        r = {"sig": sig, "gens": int(fnum(cfg.get("generations"), 0) or 0), "cfg": {k: cfg[k] for k in PHENO_KEYS if k in cfg},
             "selector": cfg.get("selector", ""), "done": b_m > 0, "done_t": b_m, "act_t": max(g_m, b_m, x_m, t_m),
             "gen": -1, "spg": None, "train": None, "best_fit": None, "neurons": None, "conns": None, "exam": None,
             "curve": [], "ckpt": [], "ops_bytes": 0, "genome_bytes": 0}
        header, rows = head_tail(os.path.join(rdir, "gen.csv"))
        if rows:
            col = {name: i for i, name in enumerate(header)}
            last = rows[-1]

            def cell(name):
                i = col.get(name)
                return fnum(last[i]) if i is not None and i < len(last) else None
            g = cell("gen")
            r["gen"] = int(g) if g is not None else -1
            r["train"], r["best_fit"] = cell("best_ever"), cell("best_fit")
            n, k = cell("best_neurons"), cell("best_conns")
            r["neurons"], r["conns"] = (int(n) if n is not None else None), (int(k) if k is not None else None)
            ie = col.get("elapsed_s")
            if ie is not None:
                el = [fnum(x[ie]) for x in rows[-12:] if ie < len(x)]
                el = [e for e in el if e is not None and e > 0]
                if el:
                    r["spg"] = round(sum(el) / len(el), 3)
        try:
            with open(os.path.join(rdir, "generalization.txt")) as f:
                for line in f:
                    if line.startswith("test_mean="):
                        r["exam"] = fnum(line[10:])
        except OSError:
            pass
        try:
            with open(os.path.join(rdir, "test.csv")) as f:
                lines = f.read().split("\n")
            for l in lines[1:]:
                p = l.split(",")
                if len(p) >= 3 and fnum(p[0]) is not None and fnum(p[2]) is not None:
                    r["curve"].append([int(float(p[0])), fnum(p[2])])
        except OSError:
            pass
        ck = set()
        try:
            for name in os.listdir(os.path.join(rdir, "ckpt")):
                m = re.match(r"gen_(\d+)\.txt$", name)
                if m:
                    ck.add(int(m.group(1)))
        except OSError:
            pass
        try:
            with open(os.path.join(rdir, "checkpoint.txt")) as f:
                f.readline()
                h = f.readline().split()
                if h:
                    ck.add(int(h[0]))
        except (OSError, ValueError):
            pass
        r["ckpt"] = sorted(ck)
        r["ops_bytes"] = max(0, mtime(os.path.join(rdir, "ops.csv"))[1])
        r["genome_bytes"] = max(0, mtime(os.path.join(rdir, "best_genome.txt"))[1])
        cache[rdir] = r
    if r["done"]:
        state = "d"
    elif r["act_t"] > 0 and t_now - r["act_t"] <= stall_s:
        state = "r"
    else:
        state = "s"
    return r, state


def list_runs(folder_dir):
    """[(env, brazo, semilla, ruta)] de una carpeta de campaña <env>/<brazo>/s<semilla>/config.txt."""
    out = []
    try:
        envs = sorted(e.name for e in os.scandir(folder_dir) if e.is_dir() and not e.name.startswith((".", "_")))
    except OSError:
        return out
    for env in envs:
        try:
            conds = sorted(e.name for e in os.scandir(os.path.join(folder_dir, env)) if e.is_dir())
        except OSError:
            continue
        for cond in conds:
            cdir = os.path.join(folder_dir, env, cond)
            try:
                seeds = [e.name for e in os.scandir(cdir) if e.is_dir() and re.match(r"s\d+$", e.name)]
            except OSError:
                continue
            for s in sorted(seeds, key=lambda x: int(x[1:])):
                rdir = os.path.join(cdir, s)
                if os.path.exists(os.path.join(rdir, "config.txt")):
                    out.append((env, cond, int(s[1:]), rdir))
    return out


def scan_folder(name, folder_dir, cache, stall_s, t_now, expected):
    runs = list_runs(folder_dir)
    if not runs:
        return None
    cells, envs, conds, seeds = {}, [], [], set()
    n_done = n_run = n_stall = 0
    gens = 0
    last_act = 0.0
    done_times, prog = [], 0.0
    pheno, ckpt, est = {}, [], 0
    eta_runs = []
    for env, cond, seed, rdir in runs:
        r, state = scan_run(rdir, cache, stall_s, t_now)
        if env not in envs:
            envs.append(env)
        if cond not in conds:
            conds.append(cond)
        seeds.add(seed)
        c = cells.setdefault(env, {}).setdefault(cond, {"seeds": [], "state": "", "gen": [], "exam": [], "train": [], "heldout": [],
                                                         "neurons": [], "conns": [], "_curves": []})
        c["seeds"].append(seed)
        c["state"] += state
        c["gen"].append(r["gen"])
        c["exam"].append(r["exam"])
        c["train"].append(r["train"])
        c["heldout"].append(r["curve"][-1][1] if r["curve"] else None)
        c["neurons"].append(r["neurons"])
        c["conns"].append(r["conns"])
        c["_curves"].append(r["curve"])
        gens = max(gens, r["gens"])
        last_act = max(last_act, r["act_t"])
        if state == "d":
            n_done += 1
            done_times.append(r["done_t"])
            prog += 1.0
        else:
            if state == "r":
                n_run += 1
                if r["spg"] and r["gens"] > 0 and r["gen"] >= 0:
                    eta_runs.append((r["gens"] - r["gen"]) * r["spg"])
            else:
                n_stall += 1
            if r["gens"] > 0 and r["gen"] >= 0:
                prog += min(1.0, (r["gen"] + 1.0) / (r["gens"] + 1.0))
        if not pheno and r["cfg"]:
            pheno = r["cfg"]
        if len(r["ckpt"]) > len(ckpt):
            ckpt = r["ckpt"]
        est += 45000 + r["ops_bytes"] + max(1, len(r["ckpt"])) * 6 * max(r["genome_bytes"], 4000)
    for env in cells:
        for cond in cells[env]:
            c = cells[env][cond]
            by_gen = {}
            for cur in c.pop("_curves"):
                for g, v in cur:
                    by_gen.setdefault(g, []).append(v)
            gs = sorted(by_gen)
            c["curve"] = {"g": gs, "mean": [round(sum(by_gen[g]) / len(by_gen[g]), 3) for g in gs],
                          "lo": [round(min(by_gen[g]), 3) for g in gs], "hi": [round(max(by_gen[g]), 3) for g in gs],
                          "n": [len(by_gen[g]) for g in gs]}
    n = len(runs)
    exp = max(expected or 0, n)
    # ritmo: corridas terminadas en las últimas 3 h (o 12 h si no hay) -> estimación de fin
    rate, eta = 0.0, None
    for hours in (3.0, 12.0):
        k = sum(1 for t in done_times if t_now - t <= hours * 3600)
        if k >= 2:
            rate = k / hours
            break
    remaining = exp - n_done
    if remaining > 0 and (n_run > 0 or rate > 0):
        if rate > 0:
            eta = remaining / rate * 3600.0
        if eta_runs and remaining <= n_run:
            eta = max(eta_runs)          # sólo quedan las que ya están corriendo
    f = {"name": name, "kind": "campaign", "envs": envs, "robots": sorted({robot_of(e) for e in envs}), "conds": conds,
         "seeds": sorted(seeds), "gens": gens, "n_runs": n, "n_done": n_done, "n_running": n_run, "n_stalled": n_stall,
         "expected": exp, "progress": round(prog / exp, 4) if exp else 0.0, "rate_h": round(rate, 3), "eta_s": eta,
         "last_activity": last_act, "cells": cells, "pheno": pheno, "ckpt_gens": ckpt, "est_bytes": est}
    return f


# ------------------------------------------------------------------------------------------------ Optuna

def scan_optuna(name, folder_dir, target):
    db = os.path.join(folder_dir, "study.db")
    out = {"name": name, "kind": "optuna", "target": target, "states": {}, "trials": [], "ops": [], "best": None,
           "last_activity": mtime(db)[0], "error": ""}
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=5.0)
        cur = con.cursor()
        direction = "MAXIMIZE"
        for row in cur.execute("select direction from study_directions limit 1"):
            direction = row[0]
        out["direction"] = direction
        trials = {}
        for tid, number, state, t0, t1 in cur.execute("select trial_id, number, state, datetime_start, datetime_complete from trials"):
            trials[tid] = {"n": number, "state": state, "value": None, "t0": t0, "t1": t1, "rates": {}, "inter": []}
            out["states"][state] = out["states"].get(state, 0) + 1
        for tid, value in cur.execute("select trial_id, value from trial_values"):
            if tid in trials:
                trials[tid]["value"] = value
        for tid, key, value in cur.execute("select trial_id, key, value_json from trial_user_attributes"):
            if tid in trials and key.startswith("p_"):
                try:
                    trials[tid]["rates"][key[2:]] = float(json.loads(value))
                except (ValueError, TypeError):
                    pass
        for tid, step, value in cur.execute("select trial_id, step, intermediate_value from trial_intermediate_values order by step"):
            if tid in trials and value is not None:
                trials[tid]["inter"].append([step, value])
        con.close()
    except sqlite3.Error as e:
        out["error"] = str(e)
        return out
    ops = []
    for t in trials.values():
        for k in t["rates"]:
            if k not in ops:
                ops.append(k)
    order = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "flip_polarity", "neuron_type", "i_offset",
             "tau", "del_conn", "del_node"]
    ops.sort(key=lambda k: order.index(k) if k in order else 99)
    out["ops"] = ops

    def unix(s):
        if not s:
            return None
        try:
            return time.mktime(time.strptime(s.split(".")[0], "%Y-%m-%d %H:%M:%S"))
        except ValueError:
            return None
    best = None
    for t in sorted(trials.values(), key=lambda t: t["n"]):
        row = {"n": t["n"], "state": t["state"], "value": t["value"], "t0": unix(t["t0"]), "t1": unix(t["t1"]),
               "rates": [round(t["rates"].get(k, 0.0), 5) for k in ops], "inter": t["inter"]}
        out["trials"].append(row)
        if t["state"] == "COMPLETE" and t["value"] is not None:
            if best is None or (t["value"] > best["value"] if direction == "MAXIMIZE" else t["value"] < best["value"]):
                best = row
    out["best"] = best["n"] if best else None
    # ritmo y fin estimado: pruebas completas en las últimas 6 h
    ends = sorted(r["t1"] for r in out["trials"] if r["t1"] and r["state"] in ("COMPLETE", "PRUNED"))
    t_now = now()
    done = out["states"].get("COMPLETE", 0) + out["states"].get("PRUNED", 0) + out["states"].get("FAIL", 0)
    recent = [t for t in ends if t_now - t <= 6 * 3600]
    out["rate_h"] = round(len(recent) / 6.0, 3) if len(recent) >= 2 else 0.0
    out["eta_s"] = (target - done) / out["rate_h"] * 3600.0 if out["rate_h"] > 0 and target and target > done else None
    out["done"] = done
    return out


# ------------------------------------------------------------------------------------------------ reglas y estado

def load_rules(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"studies": []}


def classify(name, rules):
    for i, s in enumerate(rules.get("studies", [])):
        if re.search(s["match"], name):
            return i, s
    return None, None


def run_cmd(cmd, timeout=15):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True, timeout=timeout)
        return p.stdout if p.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def machine_status(runs_dir):
    st = {"hostname": socket.gethostname(), "time": now(), "user": os.environ.get("USER", ""), "ncpu": os.cpu_count() or 0}
    try:
        st["load"] = list(os.getloadavg())
    except OSError:
        st["load"] = []
    try:
        du = shutil.disk_usage(runs_dir)
        st["disk_free"], st["disk_total"] = du.free, du.total
    except OSError:
        pass
    procs, threads, others = 0, 0, {}
    out = run_cmd(["ps", "-eo", "user:32=,nlwp=,comm="])
    for line in out.split("\n"):
        p = line.split(None, 2)
        if len(p) == 3 and p[2].startswith("neat_snn"):
            try:
                k = int(p[1])
            except ValueError:
                continue
            if p[0] == st["user"]:
                procs += 1
                threads += k
            else:
                others[p[0]] = others.get(p[0], 0) + k
    st["procs"], st["threads"], st["others"] = procs, threads, others
    st["tmux"] = [s for s in run_cmd(["tmux", "ls", "-F", "#{session_name}"]).split("\n") if s]
    slurm = {}
    out = run_cmd(["squeue", "-u", st["user"], "-h", "-r", "-o", "%j|%T|%P|%r"]) if st["user"] else ""
    for line in out.split("\n"):
        p = line.split("|")
        if len(p) == 4:
            j = slurm.setdefault(p[0], {"name": p[0], "running": 0, "pending": 0, "other": 0, "partition": p[2], "reason": ""})
            if p[1] == "RUNNING":
                j["running"] += 1
            elif p[1] == "PENDING":
                j["pending"] += 1
                j["reason"] = p[3]
            else:
                j["other"] += 1
    st["slurm"] = sorted(slurm.values(), key=lambda j: j["name"])
    st["has_slurm"] = bool(shutil.which("squeue"))
    return st


def cmd_scan(a):
    t0 = now()
    runs_dir, out_dir = a.runs, a.out
    os.makedirs(os.path.join(out_dir, ".cache"), exist_ok=True)
    cache_path = os.path.join(out_dir, ".cache", "scan.json")
    try:
        with open(cache_path) as f:
            cache = json.load(f)
        if cache.get("_schema") != SCHEMA:
            cache = {}
    except (OSError, ValueError):
        cache = {}
    rules = load_rules(a.rules or os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog_rules.json"))
    try:
        names = sorted(e.name for e in os.scandir(runs_dir) if e.is_dir() and not e.name.startswith((".", "_")))
    except OSError as e:
        print(json.dumps({"ok": False, "error": "no se puede leer %s: %s" % (runs_dir, e)}))
        return 1
    t_now = now()
    folders, optuna, used = [], [], set()
    for i, name in enumerate(names):
        if i % 10 == 0:
            progress(i, len(names), name)
        d = os.path.join(runs_dir, name)
        idx, rule = classify(name, rules)
        if os.path.exists(os.path.join(d, "study.db")):
            o = scan_optuna(name, d, (rule or {}).get("expected", 100))
            o["study"] = rule["id"] if rule else "archivo"
            optuna.append(o)
            used.add(o["study"])
            continue
        f = scan_folder(name, d, cache, a.stall_min * 60.0, t_now, (rule or {}).get("expected"))
        if f is None:
            continue
        f["study"] = rule["id"] if rule else "archivo_" + re.split(r"[_\d]", name)[0].lower()
        f["final"] = bool(rule and name in rule.get("final", []))
        man = os.path.join(out_dir, "campaigns", name, "manifest.json")
        try:
            with open(man) as fh:
                m = json.load(fh)
            f["packed"] = {"at": m.get("packed_at"), "bytes": m.get("bytes"), "files": m.get("files"), "top": m.get("top"),
                           "src_activity": m.get("src_activity")}
        except (OSError, ValueError):
            f["packed"] = None
        folders.append(f)
        used.add(f["study"])
    # estudios: los de las reglas (en su orden) y, para lo demás, uno por prefijo dentro de "Archivo"
    studies = []
    for i, s in enumerate(rules.get("studies", [])):
        if s["id"] in used and not any(x["id"] == s["id"] for x in studies):
            studies.append({"id": s["id"], "title": s.get("title", s["id"]), "phase": s.get("phase", ""), "desc": s.get("desc", ""),
                            "ref": s.get("ref", ""), "order": i, "kind": s.get("kind", "campaign")})
    extra = sorted({f["study"] for f in folders if f["study"].startswith("archivo_")} | ({"archivo"} if "archivo" in used else set()))
    for j, sid in enumerate(extra):
        studies.append({"id": sid, "title": "Exploración · " + (sid[8:] or "varios"), "phase": "Archivo", "desc": "", "ref": "static",
                        "order": 1000 + j, "kind": "campaign"})
    cache = {k: v for k, v in cache.items() if k in VISITED}          # olvidar corridas que ya no existen
    cache["_schema"] = SCHEMA
    tmp = cache_path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(cache, fh)
    os.replace(tmp, cache_path)
    cat = {"schema": SCHEMA, "machine": a.machine or socket.gethostname(), "generated": t_now, "runs_root": os.path.abspath(runs_dir),
           "stall_min": a.stall_min, "studies": studies, "folders": folders, "optuna": optuna, "status": machine_status(runs_dir)}
    tmp = os.path.join(out_dir, "catalog.json.tmp")
    with open(tmp, "w") as fh:
        json.dump(cat, fh, separators=(",", ":"))
    os.replace(tmp, os.path.join(out_dir, "catalog.json"))
    print(json.dumps({"ok": True, "folders": len(folders), "optuna": len(optuna), "runs": sum(f["n_runs"] for f in folders),
                      "seconds": round(now() - t0, 2)}))
    return 0


# ------------------------------------------------------------------------------------------------ paquete liviano

def link_or_copy(src, dst):
    """Enlace duro si se puede (no ocupa espacio y refleja lo que se va agregando); copia si no. Devuelve bytes."""
    try:
        s = os.stat(src)
    except OSError:
        return 0
    try:
        d = os.stat(dst)
        if d.st_ino == s.st_ino and d.st_dev == s.st_dev:
            return s.st_size
        if d.st_size == s.st_size and int(d.st_mtime) == int(s.st_mtime) and d.st_nlink == 1:
            return s.st_size
        os.remove(dst)
    except OSError:
        pass
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)
    return s.st_size


def light_checkpoint(src, dst, top):
    """Punto de control con sólo los `top` mejores genomas y el mejor histórico (mismo formato que lee neat::readCheckpointPopulation)."""
    with open(src) as f:
        lines = f.read().split("\n")
    if len(lines) < 5 or not lines[0].startswith("neat_ckpt"):
        raise ValueError("no es un punto de control")
    t = lines[3].split()
    if t[0] != "tracker":
        raise ValueError("sin sección tracker")
    i = 4 + int(t[3]) + int(t[4])
    if not lines[i].startswith("genomes "):
        raise ValueError("sin sección genomes")
    n = int(lines[i].split()[1])
    i += 1
    blocks = []
    for _ in range(n):
        h = lines[i].split()
        if h[0] != "genome":
            raise ValueError("genoma mal formado")
        length = 1 + int(h[-2]) + int(h[-1])
        blocks.append((float(h[2]), i, i + length))
        i += length
    while i < len(lines) and lines[i].strip() != "best_ever":
        i += 1
    if i + 1 >= len(lines):
        raise ValueError("sin best_ever")
    h = lines[i + 1].split()
    be = lines[i + 1:i + 2 + int(h[-2]) + int(h[-1])]
    blocks.sort(key=lambda b: -b[0])
    out = [lines[0], lines[1], "rng 0", "tracker 0 0 0 0", "genomes %d" % min(top, len(blocks))]
    for _, a, b in blocks[:top]:
        out.extend(lines[a:b])
    out.append("species 0")
    out.append("best_ever")
    out.extend(be)
    tmp = dst + ".tmp"
    with open(tmp, "w") as f:
        f.write("\n".join(out) + "\n")
    os.replace(tmp, dst)
    return os.path.getsize(dst), int(lines[1].split()[0])


def pct(v, q):
    return v[min(len(v) - 1, int(q * (len(v) - 1) + 0.5))]


def pop_csv(src, dst):
    """lineage.csv (una fila por individuo evaluado) -> percentiles de la población por generación."""
    by = {}
    with open(src, errors="replace") as f:
        header = f.readline().strip().split(",")
        col = {name: i for i, name in enumerate(header)}
        ig, ifit, inn, inc, isp = col.get("gen"), col.get("fitness"), col.get("neurons"), col.get("conns"), col.get("species")
        if ig is None or ifit is None:
            return 0
        need = max(x for x in (ig, ifit, inn, inc, isp) if x is not None)
        for line in f:
            p = line.split(",")
            if len(p) <= need:
                continue
            try:
                g = by.setdefault(int(p[ig]), ([], [], [], set()))
                g[0].append(float(p[ifit]))
                if inn is not None:
                    g[1].append(int(p[inn]))
                if inc is not None:
                    g[2].append(int(p[inc]))
                if isp is not None:
                    g[3].add(p[isp])
            except ValueError:
                continue
    tmp = dst + ".tmp"
    with open(tmp, "w") as f:
        f.write("gen,n,fit_min,fit_p10,fit_p25,fit_p50,fit_p75,fit_p90,fit_max,neurons_p50,neurons_max,conns_p50,conns_max,species\n")
        for g in sorted(by):
            fit, nn, nc, sp = by[g]
            fit.sort()
            nn.sort()
            nc.sort()
            f.write("%d,%d,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%d,%d,%d,%d,%d\n" % (
                g, len(fit), fit[0], pct(fit, 0.10), pct(fit, 0.25), pct(fit, 0.50), pct(fit, 0.75), pct(fit, 0.90), fit[-1],
                pct(nn, 0.5) if nn else 0, nn[-1] if nn else 0, pct(nc, 0.5) if nc else 0, nc[-1] if nc else 0, len(sp)))
    os.replace(tmp, dst)
    return os.path.getsize(dst)


def pack_run(rdir, ddir, top, assets, runs_parent):
    """Arma el paquete de una corrida. Devuelve (bytes, archivos, [errores])."""
    os.makedirs(os.path.join(ddir, "ckpt"), exist_ok=True)
    sig_path = os.path.join(ddir, ".sig")
    src_sig = {"top": top, "schema": SCHEMA}
    for name in SMALL + ["lineage.csv", "checkpoint.txt"]:
        m, s = mtime(os.path.join(rdir, name))
        src_sig[name] = [round(m, 3), s]
    try:
        cks = sorted(n for n in os.listdir(os.path.join(rdir, "ckpt")) if re.match(r"gen_\d+\.txt$", n))
    except OSError:
        cks = []
    for n in cks:
        m, s = mtime(os.path.join(rdir, "ckpt", n))
        src_sig["ckpt/" + n] = [round(m, 3), s]
    try:
        with open(sig_path) as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    nbytes, nfiles, errors = 0, 0, []
    for name in SMALL:
        if src_sig[name][1] >= 0:
            nbytes += link_or_copy(os.path.join(rdir, name), os.path.join(ddir, name))
            nfiles += 1
    have = set()
    for n in cks:
        dst = os.path.join(ddir, "ckpt", n)
        if old.get("ckpt/" + n) != src_sig["ckpt/" + n] or old.get("top") != top or not os.path.exists(dst):
            try:
                light_checkpoint(os.path.join(rdir, "ckpt", n), dst, top)
            except (OSError, ValueError, IndexError) as e:
                errors.append("%s/ckpt/%s: %s" % (rdir, n, e))
                continue
        have.add(int(n[4:9]) if len(n) >= 9 else -1)
        nbytes += os.path.getsize(dst)
        nfiles += 1
    # el punto de control vivo (checkpoint.txt) entra como ckpt/gen_<N>.txt si esa generación no está ya
    if src_sig["checkpoint.txt"][1] >= 0:
        try:
            with open(os.path.join(rdir, "checkpoint.txt")) as f:
                f.readline()
                g = int(f.readline().split()[0])
            dst = os.path.join(ddir, "ckpt", "gen_%05d.txt" % g)
            if g not in have:
                if old.get("checkpoint.txt") != src_sig["checkpoint.txt"] or old.get("top") != top or not os.path.exists(dst):
                    light_checkpoint(os.path.join(rdir, "checkpoint.txt"), dst, top)
                nbytes += os.path.getsize(dst)
                nfiles += 1
                have.add(g)
        except (OSError, ValueError, IndexError) as e:
            errors.append("%s/checkpoint.txt: %s" % (rdir, e))
    # puntos de control que ya no existen en el origen
    for n in os.listdir(os.path.join(ddir, "ckpt")):
        m = re.match(r"gen_(\d+)\.txt$", n)
        if not m or int(m.group(1)) not in have:
            os.remove(os.path.join(ddir, "ckpt", n))
    if src_sig["lineage.csv"][1] >= 0:
        dst = os.path.join(ddir, "pop.csv")
        if old.get("lineage.csv") != src_sig["lineage.csv"] or not os.path.exists(dst):
            try:
                pop_csv(os.path.join(rdir, "lineage.csv"), dst)
            except (OSError, ValueError) as e:
                errors.append("%s/lineage.csv: %s" % (rdir, e))
        if os.path.exists(dst):
            nbytes += os.path.getsize(dst)
            nfiles += 1
    on = read_config(os.path.join(rdir, "config.txt")).get("obs_norm", "none")
    if on and on != "none":
        assets.add(on)
    with open(sig_path, "w") as f:
        json.dump(src_sig, f)
    return nbytes, nfiles, errors


def cmd_pack(a):
    t0 = now()
    runs_dir, out_dir = a.runs, a.out
    runs_parent = os.path.dirname(os.path.abspath(runs_dir))
    result = {"ok": True, "packed": [], "errors": []}
    for name in a.folders:
        src = os.path.join(runs_dir, name)
        runs = list_runs(src)
        if not runs:
            result["errors"].append("%s: sin corridas" % name)
            continue
        dst = os.path.join(out_dir, "campaigns", name)
        os.makedirs(dst, exist_ok=True)
        assets, nbytes, nfiles, last_act = set(), 0, 0, 0.0
        keep = set()
        for i, (env, cond, seed, rdir) in enumerate(runs):
            if i % 5 == 0:
                progress(i, len(runs), "%s  %s/%s/s%d" % (name, env, cond, seed))
            rel = os.path.join(env, cond, "s%d" % seed)
            keep.add(rel)
            b, n, errs = pack_run(rdir, os.path.join(dst, rel), a.top, assets, runs_parent)
            nbytes += b
            nfiles += n
            result["errors"].extend(errs[:3])
            last_act = max([last_act] + [mtime(os.path.join(rdir, n))[0] for n in ("gen.csv", "best_genome.txt", "generalization.txt", "test.csv")])
        # corridas que desaparecieron del origen
        for env, cond, seed, rdir in list_runs(dst):
            rel = os.path.join(env, cond, "s%d" % seed)
            if rel not in keep:
                shutil.rmtree(rdir, ignore_errors=True)
        for rel in sorted(assets):
            s = rel if os.path.isabs(rel) else os.path.join(runs_parent, rel)
            if not os.path.exists(s):
                s = rel
            if os.path.exists(s) and not os.path.isabs(rel):
                d = os.path.join(dst, "_assets", rel)
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copy2(s, d)
                nbytes += os.path.getsize(d)
                nfiles += 1
        man = {"schema": SCHEMA, "folder": name, "packed_at": now(), "top": a.top, "runs": len(runs), "bytes": nbytes,
               "files": nfiles, "src_activity": last_act, "machine": socket.gethostname(), "assets": sorted(assets)}
        with open(os.path.join(dst, "manifest.json"), "w") as f:
            json.dump(man, f)
        progress(len(runs), len(runs), name)
        result["packed"].append({"folder": name, "runs": len(runs), "bytes": nbytes, "files": nfiles})
    result["seconds"] = round(now() - t0, 2)
    result["ok"] = bool(result["packed"]) or not a.folders
    print(json.dumps(result))
    return 0 if result["ok"] else 1


def main():
    ap = argparse.ArgumentParser(description="Biblioteca liviana de campañas para evoviz")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("scan")
    s.add_argument("--runs", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--rules", default="")
    s.add_argument("--machine", default="")
    s.add_argument("--stall-min", type=float, default=45.0, help="minutos sin escribir para dar por detenida una corrida sin terminar")
    p = sub.add_parser("pack")
    p.add_argument("--runs", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--top", type=int, default=5, help="genomas de la población que se guardan por punto de control")
    p.add_argument("folders", nargs="*")
    a = ap.parse_args()
    if a.cmd == "scan":
        return cmd_scan(a)
    if a.cmd == "pack":
        return cmd_pack(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
