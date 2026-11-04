#!/usr/bin/env python
"""Trazas de tareas de dm_control para validar los puertos C++ (validate_dmc).
Formato: EPISODE <id> <politica> <n> / QPOS / QVEL / PARAMS (point_mass: 4 wrap_prm; reacher: target x y) / OBS (aplanada) / STEP a... obs... r
Uso: tools_dmc_dump_trace.py <dominio> <tarea> <salida> [max_steps]"""
import sys, numpy as np
from dm_control import suite
dom, task, path = sys.argv[1], sys.argv[2], sys.argv[3]; max_steps = int(sys.argv[4]) if len(sys.argv) > 4 else 400
def flat(o): return np.concatenate([np.atleast_1d(np.asarray(v, dtype=np.float64)).ravel() for v in o.values()])
def rollout(policy, seed):
    env = suite.load(dom, task, task_kwargs={"random": seed}); rng = np.random.default_rng(seed + 7)
    ts = env.reset(); ph = env.physics; a = env.action_spec(); nu = a.shape[0]
    params = []
    if dom == "point_mass": params = ph.model.wrap_prm[:4].tolist()
    if dom == "reacher": params = [float(ph.named.model.geom_pos["target", "x"]), float(ph.named.model.geom_pos["target", "y"])]
    rec = dict(qpos=ph.data.qpos.copy(), qvel=ph.data.qvel.copy(), params=params, obs0=flat(ts.observation), steps=[]); n = 0
    while n < max_steps and not ts.last():
        if policy == "random": act = rng.uniform(a.minimum, a.maximum)
        elif policy == "zero": act = np.zeros(nu)
        else: act = 0.5 * np.sin(0.1 * n + np.arange(nu) * 2.0) + 0.05 * rng.standard_normal(nu)
        act = np.clip(act, a.minimum, a.maximum).astype(np.float64); ts = env.step(act); n += 1
        rec["steps"].append((act.copy(), flat(ts.observation), float(ts.reward)))
    return rec
with open(path, "w") as out:
    ep = 0
    for policy, seeds in [("random", range(100, 105)), ("zero", range(200, 203)), ("sine", range(300, 304))]:
        for sd in seeds:
            rec = rollout(policy, sd)
            out.write(f"EPISODE {ep} {policy} {len(rec['steps'])}\n")
            for key in ("qpos", "qvel", "params", "obs0"):
                out.write(key.upper().replace("OBS0", "OBS") + " " + " ".join(repr(float(x)) for x in rec[key]) + "\n")
            for a, s, r in rec["steps"]: out.write("STEP " + " ".join(repr(float(x)) for x in a) + " " + " ".join(repr(float(x)) for x in s) + f" {r!r}\n")
            print(f"ep {ep} {policy:6s} seed {sd}: {len(rec['steps'])} pasos, retorno {sum(x[2] for x in rec['steps']):+.3f}"); ep += 1
print("escrito", path)
