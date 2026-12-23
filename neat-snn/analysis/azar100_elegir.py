#!/usr/bin/env python3
"""Filtro de las 100 mezclas al azar (docs/metodologia-aos.md, sección 34): elige sin intervención humana.

  python3 analysis/azar100_elegir.py <hopper|walker|idp> 1   con las semillas 801-802 de las 100 mezclas -> las 25 de menor examen medio
  python3 analysis/azar100_elegir.py <hopper|walker|idp> 2   con las semillas 801-806 de esas 25         -> las 10 de menor examen medio

Usa sólo el examen de 100 episodios a media corrida (g3750), en metros (en segundos en el péndulo). Escribe results/azar100_<robot>_vuelta<k>.csv y
data/rates/azar100_<robot>_peores<25|10>.txt (una línea, de peor a mejor). Sale con código 3 y la lista de lo que falta si hay corridas
sin terminar; no elige nada con datos incompletos. Sólo biblioteca estándar.
"""
import os, sys, statistics as st

ENV = {"hopper": "mjhopper_h0", "walker": "mjwalker_h0", "idp": "mjidp"}; PUNTOS = {"hopper": 125, "walker": 125, "idp": 187}      # puntos del examen por metro (o por segundo)
VUELTA = {1: (range(801, 803), 25), 2: (range(801, 807), 10)}
MED = 3750


def examen(d):
    """Examen a media corrida; si la corrida ya se alargó, el guardado en g3750. None si no terminó."""
    f = f"{d}/generalization_g{MED}.txt" if os.path.exists(f"{d}/best_genome_g{MED}.txt") else f"{d}/generalization.txt"
    if not os.path.exists(f) or not (os.path.exists(f"{d}/best_genome.txt") or os.path.exists(f"{d}/best_genome_g{MED}.txt")): return None
    v = dict(l.strip().split("=", 1) for l in open(f) if "=" in l)
    if int(float(v["test_episodes"])) != 100: raise SystemExit(f"{f}: el examen no es de 100 episodios")
    if f.endswith("generalization.txt"):
        ult = [l for l in open(f"{d}/test.csv") if l.strip()][-1].split(",")[0]
        if int(ult) != MED: raise SystemExit(f"{d}: terminó en g{ult}, no en g{MED}")
    return float(v["test_mean"])


def main():
    robot, k = sys.argv[1], int(sys.argv[2]); pt, un = PUNTOS[robot], "s" if robot == "idp" else "m"
    sem, corta = VUELTA[k]; base = f"runs_cluster/AZ100_{robot}/{ENV[robot]}"
    todas = [l.split()[0] for l in open("data/rates/azar100.txt") if l.strip()]
    assert len(todas) == 100 and len(set(todas)) == 100
    M = todas if k == 1 else open(f"data/rates/azar100_{robot}_peores25.txt").read().split()
    X, falta = {}, []
    for m in M:
        x = [examen(f"{base}/{m}/s{s}") for s in sem]
        falta += [f"{m}/s{s}" for s, v in zip(sem, x) if v is None]
        X[m] = x
    if falta: print(f"{robot} vuelta {k}: faltan {len(falta)} corridas: {' '.join(falta[:40])}"); sys.exit(3)
    orden = sorted(M, key=lambda m: (st.fmean(X[m]), m)); el = orden[:corta]
    os.makedirs("results", exist_ok=True)
    with open(f"results/azar100_{robot}_vuelta{k}.csv", "w") as f:
        f.write(f"puesto,mezcla,media_{un}," + ",".join(f"s{s}" for s in sem) + ",elegida\n")
        for i, m in enumerate(orden): f.write(f"{i+1},{m},{st.fmean(X[m])/pt:.3f}," + ",".join(f"{v/pt:.3f}" for v in X[m]) + f",{int(m in el)}\n")
    with open(f"data/rates/azar100_{robot}_peores{corta}.txt", "w") as f: f.write(" ".join(el) + "\n")
    a = [st.fmean(X[m]) / pt for m in orden]
    print(f"{robot} vuelta {k}: {len(M)} mezclas x {len(list(sem))} semillas; media {st.fmean(a):.1f} {un}, mediana {st.median(a):.1f}, peor {a[0]:.1f}, mejor {a[-1]:.1f}; "
          f"las {corta} elegidas promedian {st.fmean(a[:corta]):.1f} {un}: {' '.join(el)}")


main()
