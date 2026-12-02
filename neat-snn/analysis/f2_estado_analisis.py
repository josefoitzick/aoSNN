#!/usr/bin/env python3
"""Fase 2, análisis previo (docs/metodologia-aos.md §22) sobre results/f2_estado_c<camino>.pkl (analysis/f2_estado_extraer.py).
  ~/neat-venv/bin/python analysis/f2_estado_analisis.py --camino 2 [--H 4]
Preguntas, con corridas ya hechas (muchas mezclas distintas por robot):
  P1  ¿El estado en un punto de la corrida predice el progreso que viene?            (¿hay un «crítico» aprendible entre corridas?)
  P2  ¿La mezcla del tramo siguiente agrega predicción, dado el estado?               (¿la mezcla importa a esa escala?)
  P3  ¿Lo aprendido en unos robots sirve en otro que el modelo no vio?                (dejar un robot fuera)
  P4  ¿Qué mezcla recomienda el modelo en cada robot y fase, y coincide con lo que se sabe?
Progreso = cambio del nivel en episodios reservados (media de las dos sondas de test.csv) en H puntos de sonda, en unidades del robot."""
import argparse, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.model_selection import GroupKFold
from scipy.stats import spearmanr
warnings.filterwarnings("ignore")

OPS = ["perturb_w", "reassign_w", "add_conn", "add_node", "toggle", "flip", "neuron_type", "i_offset", "tau", "del_conn", "del_node"]
ap = argparse.ArgumentParser(); ap.add_argument("--camino", type=int, default=2); ap.add_argument("--H", type=int, default=4)
ap.add_argument("--jobs", type=int, default=32); a = ap.parse_args()
d = pd.read_pickle(f"results/f2_estado_c{a.camino}.pkl")
Gmain = d.G.mode()[0]
d = d[(d.G == Gmain) & (d.islands == 1) & (d.max_hidden > 100)].copy()          # presupuesto completo, sin islas, sin tope de red
d["lvl"] = 0.5 * (d.probe_gen + d.probe_best)
scale = d[d.k == d.groupby("dir").k.transform("max")].groupby("env").lvl.quantile(0.9)   # escala por robot: p90 del nivel final
d["L"] = d.lvl / d.env.map(scale); d["Tb"] = d.train_best / d.env.map(scale); d["Tm"] = d.train_mean / d.train_best.replace(0, np.nan)
d = d.sort_values(["dir", "k"]); gb = d.groupby("dir")
H = a.H
d["L_prev"] = gb.L.shift(H); d["neur_prev"] = gb.neur.shift(H)
d["trend"] = d.L - d.L_prev; d["grow"] = d.neur / d.neur_prev
d["L_next"] = gb.L.shift(-H); d["y"] = d.L_next - d.L
for o in OPS:                                              # mezcla media en los H tramos SIGUIENTES
    s = gb["p_" + o].shift(-1)
    for j in range(2, H + 1): s = s + gb["p_" + o].shift(-j)
    d["a_" + o] = s / H
t = d.dropna(subset=["y", "trend", "a_perturb_w"]).copy()
t["run"] = t.dir
S = ["frac", "L", "trend", "neur", "grow", "conns", "best_neur", "species", "silent", "Tb", "Tm"]
A = ["a_" + o for o in OPS]
print(f"camino {a.camino}: {t.dir.nunique()} corridas, {len(t)} transiciones de {H} tramos ({H * Gmain // 20} gens); escala por robot (p90 del nivel final): "
      + ", ".join(f"{k} {v:.0f}" for k, v in scale.items()))
print(t.groupby("env").agg(corridas=("dir", "nunique"), brazos=("arm", "nunique"), y_media=("y", "mean"), y_sd=("y", "std")).round(3).to_string())


def fit(X, y): return HGB(max_iter=300, learning_rate=0.06, max_leaf_nodes=24, min_samples_leaf=40, l2_regularization=1.0).fit(X, y)
def r2(y, p): return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def cv_pred(df, feats, groups, k=5):
    p = np.zeros(len(df)); X = df[feats].values; y = df.y.values
    for tr, te in GroupKFold(k).split(X, y, groups):
        p[te] = fit(X[tr], y[tr]).predict(X[te])
    return p


print("\nP1 y P2. Dentro de cada robot (validación cruzada por corrida): R² del progreso que viene")
print(f"  {'robot':7s} {'sólo estado':>12s} {'estado + mezcla':>16s} {'ganancia por la mezcla':>24s}")
t["pS"] = np.nan; t["pSA"] = np.nan
for e, g in t.groupby("env"):
    k = 5 if g.run.nunique() >= 50 else 3
    ps = cv_pred(g, S, g.run, k); psa = cv_pred(g, S + A, g.run, k)
    t.loc[g.index, "pS"] = ps; t.loc[g.index, "pSA"] = psa
    print(f"  {e:7s} {r2(g.y.values, ps):12.3f} {r2(g.y.values, psa):16.3f} {r2(g.y.values, psa) - r2(g.y.values, ps):24.3f}")

print("\nP3. Dejar un robot fuera (se entrena con los demás y se predice el que no vio)")
print(f"  {'robot':7s} {'R² estado':>10s} {'R² est+mezcla':>14s}   efecto de la mezcla que se traslada (Spearman entre lo que el modelo ajeno atribuye a la mezcla y el residuo real)")
uni = np.full(11, 1 / 11)
for e in sorted(t.env.unique()):
    tr = t[t.env != e]; te = t[t.env == e]
    mS = fit(tr[S].values, tr.y.values); mSA = fit(tr[S + A].values, tr.y.values)
    Xu = te[S + A].values.copy(); Xu[:, len(S):] = uni
    attr = mSA.predict(te[S + A].values) - mSA.predict(Xu)             # lo que el modelo ajeno atribuye a apartarse de 1/11
    resid = te.y.values - te.pS.values                                 # progreso real no explicado por el estado (modelo propio)
    rho, pv = spearmanr(attr, resid)
    print(f"  {e:7s} {r2(te.y.values, mS.predict(te[S].values)):10.3f} {r2(te.y.values, mSA.predict(te[S + A].values)):14.3f}   rho {rho:+.3f} (p {pv:.2g})")

print("\nP3b. Por brazo: ¿el modelo ordena bien los brazos del robot? (examen final real del brazo contra ventaja predicha frente a 1/11)")
fin = d[d.k == d.groupby("dir").k.transform("max")].groupby(["env", "arm"]).agg(exam=("exam", "mean"), n=("dir", "nunique")).reset_index()
for e in sorted(t.env.unique()):
    te = t[t.env == e]; tr = t[t.env != e]
    mOut = fit(tr[S + A].values, tr.y.values)
    Xu = te[S + A].values.copy(); Xu[:, len(S):] = uni
    te = te.assign(adv_out=mOut.predict(te[S + A].values) - mOut.predict(Xu))
    # modelo propio con validación cruzada por brazo (no ve el brazo que predice)
    adv_in = np.zeros(len(te)); X = te[S + A].values; y = te.y.values
    for a_tr, a_te in GroupKFold(min(5, te.arm.nunique())).split(X, y, te.arm):
        m = fit(X[a_tr], y[a_tr]); Xa = X[a_te].copy(); Xa[:, len(S):] = uni
        adv_in[a_te] = m.predict(X[a_te]) - m.predict(Xa)
    te = te.assign(adv_in=adv_in)
    ag = te.groupby("arm").agg(adv_out=("adv_out", "mean"), adv_in=("adv_in", "mean")).reset_index().merge(fin[fin.env == e], on="arm")
    ag = ag[ag.n >= 5]
    if len(ag) < 6: print(f"  {e:7s} pocos brazos ({len(ag)})"); continue
    ro, po = spearmanr(ag.adv_out, ag.exam); ri, pi = spearmanr(ag.adv_in, ag.exam)
    print(f"  {e:7s} {len(ag):3d} brazos   modelo de OTROS robots: rho {ro:+.2f} (p {po:.2g})    modelo del MISMO robot (brazo no visto): rho {ri:+.2f} (p {pi:.2g})")

print("\nP4. Efecto de cada operador sobre el progreso que viene, por robot (modelo del propio robot; diferencia de progreso predicho al pasar")
print("    ese operador de 3 % a 20 % con el resto repartido igual; en % de la escala del robot por tramo; por fase de la corrida)")
rows = []
for e, g in t.groupby("env"):
    m = fit(g[S + A].values, g.y.values)
    for ph, lo, hi in (("inicio", 0, 0.34), ("mitad", 0.34, 0.67), ("final", 0.67, 1.01)):
        gp = g[(g.frac > lo) & (g.frac <= hi)]
        if len(gp) < 200: continue
        gp = gp.sample(min(len(gp), 3000), random_state=1); X = gp[S + A].values
        for i, o in enumerate(OPS):
            out = []
            for v in (0.03, 0.20):
                mix = np.full(11, (1 - v) / 10); mix[i] = v
                Xm = X.copy(); Xm[:, len(S):] = mix; out.append(m.predict(Xm).mean())
            rows.append(dict(env=e, fase=ph, op=o, efecto=100 * (out[1] - out[0])))
eff = pd.DataFrame(rows)
for ph in ("inicio", "mitad", "final"):
    print(f"  fase {ph}:")
    print("   " + eff[eff.fase == ph].pivot(index="op", columns="env", values="efecto").reindex(OPS).round(2).to_string().replace("\n", "\n   "))
tot = eff.groupby(["env", "op"]).efecto.mean().unstack(0).reindex(OPS)
print("  promedio de las tres fases:\n   " + tot.round(2).to_string().replace("\n", "\n   "))
c = tot.corr(method="spearman")
print("  parecido entre robots del efecto por operador (Spearman):\n   " + c.round(2).to_string().replace("\n", "\n   "))
tot.to_csv(f"results/f2_estado_efectos_c{a.camino}.csv")
