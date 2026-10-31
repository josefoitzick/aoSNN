"""Vuelca episodios de POPGym RepeatPrevious a un banco de texto que lee neat-snn.
Formato: primera línea "k n_episodes len n_suits reward_scale"; luego una línea por episodio con los
índices de palo (0..3) de las cartas repartidas, en orden (len+1 cartas: la inicial + una por paso).
Las recompensas se recomputan en C++ con la misma regla que popgym (±1/(num_cards-k) cuando hay >= k cartas)."""
import sys, numpy as np
from popgym.envs.repeat_previous import RepeatPrevious
out, k, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
env = RepeatPrevious(num_decks=1, k=k)
rows = []
for ep in range(n):
    obs, _ = env.reset(seed=1000 + ep)
    cards = [obs]
    for _ in range(env.max_episode_length):
        obs, r, term, trunc, _ = env.step(0)
        cards.append(int(obs))
        if term or trunc: break
    rows.append(cards)
L = len(rows[0]) - 1
assert all(len(r) == L + 1 for r in rows)
with open(out, "w") as f:
    f.write(f"{k} {n} {L} 4 {1.0/(env.deck.num_cards-k):.10f}\n")
    for r in rows: f.write(" ".join(map(str, r)) + "\n")
# verificación: recompensa máxima por episodio según popgym = (len - k + 1) * scale
print(f"k={k} episodios={n} pasos={L} scale={1.0/(env.deck.num_cards-k):.5f} max_return={(L-k+1)/(env.deck.num_cards-k):.4f}")
