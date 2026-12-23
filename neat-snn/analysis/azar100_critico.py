#!/usr/bin/env python3
"""¿Sabe el AOS con estado (crítico de 4 variables) qué mezclas son malas, y con cuántas corridas previas lo aprende? (cuaderno, reglas del 22 dic 2026, 20:59 y 22:00)

  python3 analysis/azar100_critico.py [results/azar100_examenes.csv]

Compara el nivel que el crítico previó para cada una de las 100 mezclas, guardado antes de que terminara ninguna corrida, con el examen medio de las semillas 801-802.
"""
import os, sys
import numpy as np, pandas as pd

EV = "logs/diseno_aos_estado_22dic/"; NOMBRE = {"hopper": "Hopper", "walker": "Walker2d", "idp": "Doble péndulo"}
rg = lambda x: (lambda r: r - r.mean(-1, keepdims=True))(np.argsort(np.argsort(x, axis=-1), axis=-1).astype(float))


def rho(a, b): a, b = rg(a), rg(b); return (a * b).sum(-1) / np.sqrt((a ** 2).sum(-1) * (b ** 2).sum(-1))


def lee(robot, X, p, desq, C, uni, rng, B=4000):
    """X: exámenes 100 × 2; p: previsto con todas las corridas; C: {corridas: repeticiones × 100}."""
    y = X.mean(1); i = rng.integers(0, 100, (B, 100)); r = rho(p, y); lo, hi = np.percentile(rho(p[i], y[i]), [2.5, 97.5])
    v = "SABE" if r >= 0.3 and lo > 0 else "NO SABE" if hi < 0.3 else "no concluye"
    c = np.corrcoef(X.T)[0, 1]; techo = np.sqrt(max(0, 2 * c / (1 + c)))                    # parecido máximo que deja ver el ruido de dos semillas
    print(f"\n== {NOMBRE[robot]}: orden previsto contra examen, correlación de rangos {r:+.2f} [{lo:+.2f}, {hi:+.2f}] -> {v} qué mezclas son malas (con dos semillas no se puede pasar de {techo:.2f})")
    print(f"  de las 25 peores previstas, {len(set(np.argsort(p)[:25]) & set(np.argsort(y)[:25]))} están entre las 25 peores medidas (por azar, 6); bajo la uniforme: previstas {(p < C['uni']).sum()}, medidas {(y < uni.mean()).sum()}")
    print(f"  regla sin modelo (desequilibrio entre agregar y borrar): {rho(-desq, y):+.2f}")
    if v != "SABE": print("  curva de costo: no se lee, porque el crítico completo no pasó la regla"); return
    N = sorted(n for n in C if n != "uni"); R = {n: rho(C[n], y[None]).mean() for n in N}; full = R[N[-1]]; ok = [n for k, n in enumerate(N) if all(R[m] >= 0.9 * full for m in N[k:])]
    for n in N:
        q = np.mean([rho(z[i], y[i]) for z in C[n]], 0); m = np.mean([y[np.argsort(-z)[:10]].mean() for z in C[n]])
        print(f"  con {n:4d} corridas previas: {R[n]:+.2f} [{np.percentile(q, 2.5):+.2f}, {np.percentile(q, 97.5):+.2f}], {100 * R[n] / full:3.0f} % de lo que logra con todas; las 10 mezclas que preferiría rinden {m:.1f} (uniforme {uni.mean():.1f})")
    print(f"  le bastan {ok[0]} corridas previas" + (" (las que gasta Optuna)" if ok[0] <= 50 else f": más que las 45 de Optuna"))


if __name__ == "__main__":
    f = next((a for a in sys.argv[1:] if a.endswith(".csv")), "results/azar100_examenes.csv"); T = pd.read_csv(f); P = pd.read_csv(EV + "prediccion_azar100/prediccion.csv"); K = pd.read_csv(EV + "costo_critico/prediccion_costo.csv")
    for robot in ("hopper", "walker", "idp"):
        W = T[(T.robot == robot) & T.mezcla.str.fullmatch(r"m\d{3}") & T.semilla.isin([801, 802])].pivot(index="mezcla", columns="semilla", values="examen_m").sort_index(); uni = T[(T.robot == robot) & (T.mezcla == "uniforme")].examen_m.to_numpy()
        if W.shape != (100, 2) or W.isna().any().any(): print(f"{NOMBRE[robot]}: primera vuelta incompleta ({int(W.notna().sum().sum())} de 200)"); continue
        p = P[P.robot == robot].set_index("mezcla"); k = K[K.robot == robot]; C = {int(n): g[g.mezcla != "uniforme"].pivot(index="repeticion", columns="mezcla", values="previsto").reindex(columns=W.index).to_numpy() for n, g in k.groupby("corridas")}
        C["uni"] = {"hopper": 12.8, "walker": 11.8, "idp": 18.8}[robot]                  # lo que el crítico prevé para la uniforme a media corrida (prediccion_azar100/salida.txt)
        lee(robot, W.to_numpy(), p.critico_media_corrida.reindex(W.index).to_numpy(), p.desequilibrio.reindex(W.index).to_numpy(), C, uni, np.random.default_rng(1))
