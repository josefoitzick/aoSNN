#!/usr/bin/env python
"""Vuelca trazas de Gymnasium Walker2d-v5 (MuJoCo) para validar el puerto C++ (tests/validate_mjwalker_vs_gym.cpp).
Formato: EPISODE <id> <politica> <n> / QPOS q0..q8 / QVEL v0..v8 / OBS o0..o16 / STEP a0..a5 o0..o16 reward terminated
Políticas: "random" (U(-1,1)^6, cae en ~20-60 pasos), "zero" (acción 0: se queda en pie un rato), "sine" (torques senoidales
pequeños, episodios intermedios). Uso: ~/neat-venv/bin/python tools_mjwalker_dump_trace.py tests/data/mjwalker_traces.txt
"""
import sys, numpy as np, gymnasium as gym
def rollout(env, policy, seed, max_steps=1000):
    rng=np.random.default_rng(seed+7); s,_=env.reset(seed=seed)
    rec=dict(qpos=env.data.qpos.copy(), qvel=env.data.qvel.copy(), obs0=s.copy(), steps=[]); n=0
    while n<max_steps:
        if policy=="random": a=rng.uniform(-1,1,6)
        elif policy=="zero": a=np.zeros(6)
        else: a=0.3*np.sin(0.05*n+np.array([0,1,2,3,4,5]))+0.05*rng.standard_normal(6)
        a=np.clip(a,-1,1).astype(np.float64)
        s,r,term,_,_=env.step(a); n+=1; rec["steps"].append((a.copy(),s.copy(),float(r),bool(term)))
        if term: break
    return rec
if __name__=="__main__":
    path=sys.argv[1] if len(sys.argv)>1 else "tests/data/mjwalker_traces.txt"
    env=gym.make("Walker2d-v5").unwrapped; ep=0
    with open(path,"w") as out:
        for policy,seeds in [("random",range(100,106)),("zero",range(200,203)),("sine",range(300,305))]:
            for sd in seeds:
                rec=rollout(env,policy,sd)
                out.write(f"EPISODE {ep} {policy} {len(rec['steps'])}\n")
                out.write("QPOS "+" ".join(repr(float(x)) for x in rec["qpos"])+"\n"); out.write("QVEL "+" ".join(repr(float(x)) for x in rec["qvel"])+"\n")
                out.write("OBS "+" ".join(repr(float(x)) for x in rec["obs0"])+"\n")
                for a,s,r,t in rec["steps"]: out.write("STEP "+" ".join(repr(float(x)) for x in a)+" "+" ".join(repr(float(x)) for x in s)+f" {r!r} {int(t)}\n")
                print(f"ep {ep} {policy:6s} seed {sd}: {len(rec['steps'])} pasos, retorno {sum(x[2] for x in rec['steps']):+.2f}"); ep+=1
    print("escrito",path)
