#!/usr/bin/env python
"""Vuelca trazas de Gymnasium InvertedDoublePendulum-v5 (MuJoCo) para validar el puerto C++ (tests/validate_mjidp_vs_gym.cpp).

La física de MuJoCo es determinista dado (qpos, qvel) inicial y la secuencia de acciones, así que basta registrar el
estado tras reset() y, por paso, la acción, la observación (9 valores), la recompensa y terminated.
Formato (texto): por episodio
    EPISODE <id> <politica> <n_pasos>
    QPOS q0 q1 q2
    QVEL v0 v1 v2
    OBS  o0 ... o8                          (observación devuelta por reset)
    STEP a o0 ... o8 reward terminated      (uno por paso)
Políticas: "random" (acciones U(-1,1), caen en 5-11 pasos) y "linear" (LQR sobre la linealización numérica del paso de
MuJoCo + ruido de acción N(0, 0.05-0.5), para episodios largos que ejercitan el equilibrio, el límite del carro y qfrc_constraint).
Uso: ~/neat-venv/bin/python tools_mjidp_dump_trace.py tests/data/mjidp_traces.txt [n_linear=6] [n_random=6]
Requiere: pip install mujoco imageio (gymnasium 1.x).
"""
import sys
import numpy as np
import gymnasium as gym

def make():
    return gym.make("InvertedDoublePendulum-v5").unwrapped

def rollout(env, K, seed, noise=0.0, max_steps=1000, record=None):
    rng = np.random.default_rng(seed + 7)
    s, _ = env.reset(seed=seed)
    if record is not None:
        record["qpos"] = env.data.qpos.copy(); record["qvel"] = env.data.qvel.copy(); record["obs0"] = s.copy(); record["steps"] = []
    total, n = 0.0, 0
    while n < max_steps:
        a = float(np.clip(K @ s + noise * rng.standard_normal(), -1, 1)) if K is not None else float(rng.uniform(-1, 1))
        s, r, term, _, _ = env.step(np.array([a]))
        total += r; n += 1
        if record is not None:
            record["steps"].append((a, s.copy(), float(r), bool(term)))
        if term:
            break
    return total, n

def lqr_gain(env):
    """LQR discreto sobre la linealización numérica (diferencias finitas) de un paso de env (frame_skip x timestep)
    alrededor del equilibrio invertido. Sólo sirve para generar episodios largos; actúa sobre (qpos, qvel)."""
    import mujoco
    from scipy.linalg import solve_discrete_are
    m, d = env.model, env.data
    def f(x, u):
        mujoco.mj_resetData(m, d); d.qpos[:] = x[:3]; d.qvel[:] = x[3:]; d.ctrl[:] = u
        mujoco.mj_step(m, d, nstep=env.frame_skip)
        return np.concatenate([d.qpos, d.qvel])
    x0, u0, eps = np.zeros(6), 0.0, 1e-5
    A = np.zeros((6, 6)); B = np.zeros((6, 1))
    for i in range(6):
        e = np.zeros(6); e[i] = eps
        A[:, i] = (f(x0 + e, u0) - f(x0 - e, u0)) / (2 * eps)
    B[:, 0] = (f(x0, eps) - f(x0, -eps)) / (2 * eps)
    Q = np.diag([1, 10, 10, 0.1, 0.1, 0.1]); R = np.array([[0.1]])
    P = solve_discrete_are(A, B, Q, R)
    K = np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A)
    return K[0]

def rollout_lqr(env, K, seed, noise, max_steps=1000, record=None):
    rng = np.random.default_rng(seed + 7)
    s, _ = env.reset(seed=seed)
    if record is not None:
        record["qpos"] = env.data.qpos.copy(); record["qvel"] = env.data.qvel.copy(); record["obs0"] = s.copy(); record["steps"] = []
    total, n = 0.0, 0
    while n < max_steps:
        x = np.concatenate([env.data.qpos, env.data.qvel])
        a = float(np.clip(-K @ x + noise * rng.standard_normal(), -1, 1))
        s, r, term, _, _ = env.step(np.array([a]))
        total += r; n += 1
        if record is not None:
            record["steps"].append((a, s.copy(), float(r), bool(term)))
        if term:
            break
    return total, n

def write_episode(out, ep_id, policy, rec):
    out.write(f"EPISODE {ep_id} {policy} {len(rec['steps'])}\n")
    out.write("QPOS " + " ".join(repr(float(x)) for x in rec["qpos"]) + "\n")
    out.write("QVEL " + " ".join(repr(float(x)) for x in rec["qvel"]) + "\n")
    out.write("OBS " + " ".join(repr(float(x)) for x in rec["obs0"]) + "\n")
    for a, s, r, t in rec["steps"]:
        out.write(f"STEP {a!r} " + " ".join(repr(float(x)) for x in s) + f" {r!r} {int(t)}\n")

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "tests/data/mjidp_traces.txt"
    n_l = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    n_r = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    env = make()
    K = lqr_gain(env)
    print("ganancia LQR:", np.round(K, 3))
    with open(path, "w") as out:
        ep = 0
        for i in range(n_l):
            rec = {}; tot, n = rollout_lqr(env, K, 100 + i, noise=[0.05, 0.1, 0.2, 0.3, 0.4, 0.5][i % 6], record=rec)
            write_episode(out, ep, "linear", rec); print(f"ep {ep} linear seed {100+i}: {n} pasos, retorno {tot:+.2f}"); ep += 1
        for i in range(n_r):
            rec = {}; tot, n = rollout(env, None, 200 + i, record=rec)
            write_episode(out, ep, "random", rec); print(f"ep {ep} random seed {200+i}: {n} pasos, retorno {tot:+.2f}"); ep += 1
    print("escrito", path)
