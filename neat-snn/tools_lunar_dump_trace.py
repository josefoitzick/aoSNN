#!/usr/bin/env python
"""Vuelca trazas de Gymnasium LunarLander-v3 (discreto) para validar el puerto C++ (tests/validate_lunar_vs_gym.cpp).

Intercepta el generador np_random del entorno para registrar cada sorteo uniforme (alturas del terreno, fuerza
inicial y dispersión de los motores) y así reproducir el episodio exactamente en C++.
Formato (texto): por episodio
    EPISODE <id> <politica> <n_pasos>
    HEIGHTS h0 ... h11
    FORCE fx fy
    WIND wind_idx torque_idx                      (sólo episodios con viento; política "heuristic_wind" / "random_wind")
    STEP a d0 d1 s0 ... s7 reward terminated      (uno por paso; el primero es el step(0) interno de reset)
Uso: ~/neat-venv/bin/python tools_lunar_dump_trace.py tests/data/lunar_traces.txt [n_heuristic=5] [n_random=5]
(escribe n_heuristic + n_random episodios sin viento y otros tantos con enable_wind=True)
Requiere: pip install Box2D pygame (gymnasium 1.x).
"""
import sys
import numpy as np
import gymnasium as gym
from gymnasium.envs.box2d.lunar_lander import heuristic

class RecordingRNG:
    """Envuelve np.random.Generator: delega y registra los sorteos uniformes en orden."""
    def __init__(self, rng):
        self._rng = rng
        self.log = []
    def uniform(self, low=0.0, high=1.0, size=None):
        v = self._rng.uniform(low, high, size)
        self.log.extend(np.atleast_1d(v).tolist())
        return v
    def integers(self, low, high=None, size=None):
        v = self._rng.integers(low, high, size)
        self.log.extend(np.atleast_1d(v).tolist())
        return v
    def __getattr__(self, name):
        return getattr(self._rng, name)

def run_episode(ep_id, policy, seed, out):
    wind = policy.endswith("_wind")
    env = gym.make("LunarLander-v3", enable_wind=wind)
    u = env.unwrapped
    u.reset(seed=seed)                      # fija np_random
    rec = RecordingRNG(u.np_random)
    u._np_random = rec
    s, _ = u.reset()                        # usa rec: 12 alturas, 2 fuerzas, 2 dispersiones del step(0)
    log = rec.log
    heights, force = log[:12], log[12:14]
    k0 = 14
    windidx = None
    if wind:
        windidx = (int(log[14]), int(log[15])); k0 = 16
    disp0 = log[k0:k0 + 2]
    steps = [(0, disp0[0], disp0[1], list(map(float, s)), 0.0, False)]   # reset = step(0); reward descartado por gym
    rng_pol = np.random.default_rng(seed + 1000)
    terminated = truncated = False
    n = 0
    while not (terminated or truncated) and n < 1000:
        a = int(heuristic(env, s)) if policy.startswith("heuristic") else int(rng_pol.integers(0, 4))
        k = len(rec.log)
        s, r, terminated, _, _ = u.step(a)
        d = rec.log[k:k + 2]
        steps.append((a, d[0], d[1], list(map(float, s)), float(r), bool(terminated)))
        n += 1
    out.write(f"EPISODE {ep_id} {policy} {len(steps)}\n")
    out.write("HEIGHTS " + " ".join(repr(h) for h in heights) + "\n")
    out.write("FORCE " + " ".join(repr(f) for f in force) + "\n")
    if wind:
        out.write(f"WIND {windidx[0]} {windidx[1]}\n")
    for a, d0, d1, s_, r, t in steps:
        out.write(f"STEP {a} {d0!r} {d1!r} " + " ".join(repr(x) for x in s_) + f" {r!r} {int(t)}\n")
    total = sum(st[4] for st in steps)
    print(f"ep {ep_id} {policy:9s} seed {seed}: {len(steps)-1} pasos, retorno {total:+.2f}")
    env.close()

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "tests/data/lunar_traces.txt"
    n_h = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    n_r = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    with open(path, "w") as out:
        ep = 0
        for i in range(n_h):
            run_episode(ep, "heuristic", 100 + i, out); ep += 1
        for i in range(n_r):
            run_episode(ep, "random", 200 + i, out); ep += 1
        for i in range(n_h):
            run_episode(ep, "heuristic_wind", 300 + i, out); ep += 1
        for i in range(n_r):
            run_episode(ep, "random_wind", 400 + i, out); ep += 1
    print("escrito", path)
