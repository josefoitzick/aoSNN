"""Vuelca las probabilidades de pago de POPGym MultiarmedBandit a un banco de texto que lee neat-snn
(popgym_bandit). Formato: primera línea "K n_episodes"; luego una línea por episodio con las K probabilidades
p_i ~ U(0,1) tal como las genera la librería con reset(seed=1000+ep). Los pagos por tirada se sortean en C++.
Uso: ~/neat-venv/bin/python tools_popgym_dump_bandit.py data/popgym/bandit10.txt 64
"""
import sys
from popgym.envs.multiarmed_bandit import MultiarmedBanditEasy
out, n = sys.argv[1], int(sys.argv[2])
env = MultiarmedBanditEasy()
rows = []
for ep in range(n):
    env.reset(seed=1000 + ep)
    rows.append([float(p) for p in env.bandits])
with open(out, "w") as f:
    f.write(f"{env.num_bandits} {n}\n")
    for r in rows: f.write(" ".join(f"{p:.8f}" for p in r) + "\n")
best = sum(max(r) for r in rows) / n
print(f"K={env.num_bandits} episodios={n} pasos={env.max_episode_length} media de max p = {best:.3f} -> retorno óptimo esperado ≈ {2*best-1:.3f}")
