#!/usr/bin/env python
"""Vuelca trazas de un entorno MuJoCo de Gymnasium (InvertedPendulum-v5, Swimmer-v5, ...) para validar los puertos C++.
Formato: EPISODE <id> <politica> <n> / QPOS ... / QVEL ... / OBS ... / STEP a... o... reward terminated
Políticas: random (U(-1,1)^nu escalado al ctrlrange), zero, sine. Uso: tools_mjgym_dump_trace.py <EnvId> <salida> [max_steps]
"""
import sys, numpy as np, gymnasium as gym
env_id, path = sys.argv[1], sys.argv[2]; max_steps = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
env = gym.make(env_id).unwrapped; nu = env.model.nu; lo, hi = env.action_space.low, env.action_space.high
def rollout(policy, seed):
    rng = np.random.default_rng(seed + 7); s, _ = env.reset(seed=seed)
    rec = dict(qpos=env.data.qpos.copy(), qvel=env.data.qvel.copy(), obs0=s.copy(), steps=[]); n = 0
    while n < max_steps:
        if policy == "random": a = rng.uniform(lo, hi)
        elif policy == "zero": a = np.zeros(nu)
        else: a = 0.5 * hi * np.sin(0.1 * n + np.arange(nu) * 2.0) + 0.05 * rng.standard_normal(nu)
        a = np.clip(a, lo, hi).astype(np.float64); s, r, term, _, _ = env.step(a); n += 1
        rec["steps"].append((a.copy(), s.copy(), float(r), bool(term)))
        if term: break
    return rec
with open(path, "w") as out:
    ep = 0
    for policy, seeds in [("random", range(100, 105)), ("zero", range(200, 203)), ("sine", range(300, 304))]:
        for sd in seeds:
            rec = rollout(policy, sd)
            out.write(f"EPISODE {ep} {policy} {len(rec['steps'])}\n")
            out.write("QPOS " + " ".join(repr(float(x)) for x in rec["qpos"]) + "\n"); out.write("QVEL " + " ".join(repr(float(x)) for x in rec["qvel"]) + "\n")
            out.write("OBS " + " ".join(repr(float(x)) for x in rec["obs0"]) + "\n")
            for a, s, r, t in rec["steps"]: out.write("STEP " + " ".join(repr(float(x)) for x in a) + " " + " ".join(repr(float(x)) for x in s) + f" {r!r} {int(t)}\n")
            print(f"ep {ep} {policy:6s} seed {sd}: {len(rec['steps'])} pasos, retorno {sum(x[2] for x in rec['steps']):+.3f}"); ep += 1
print("escrito", path)
