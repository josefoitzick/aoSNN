"""PPO con los mismos nombres que receta_rescate.py (al_azar, aprende, sortea, voto, politica_corrida, politica_final...): así entra en rl_rescate.py como un algoritmo más, sin cambiar nada. La cuenta está en ppo_comun.py."""
import ppo_comun as P; from ppo_comun import Z
globals().update({k: v for k, v in vars(Z).items() if not k.startswith("__")})      # constantes, zonas, tanda al azar y archivos de política: los de la receta común
def agente(E, tandas, algo="ppo"): return P.aprende(E, tandas, "gemelo" if Z.una_sola(algo) else "ppo")
def aprende(E, tandas, algo="ppo"):
    """Para mostrar: lo que gana cada operador en cada casilla si después se sigue con la política de ahora, y cuántas decisiones hay (9 x 11; 1 x 11 en el gemelo)."""
    a = agente(E, tandas, algo); return (a.Q, a.n) if a.una else (a.Q[Z.ZONA], a.n[Z.ZONA])
def sortea(E, tandas, M, rng, algo="ppo"): return P.tablas(agente(E, tandas, algo), M, rng)      # la tanda siguiente: un operador por zona y por corrida, sorteado con la política
def voto(E, tandas, rng=None, algo="ppo"): return agente(E, tandas, algo).reparto()             # la política terminada: qué parte le toca a cada operador en cada casilla
