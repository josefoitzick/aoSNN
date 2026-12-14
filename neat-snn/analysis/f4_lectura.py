"""Lectura de la seccion 30 (portafolio v2). Tres partes por robot:
 1. utilidad de cada operador por cuarto de la corrida (ops.csv del brazo --base, mezcla fija): tasa de exito, mejora media de los
    exitos y mejora maxima; correlacion de rangos entre el primer y el ultimo cuarto;
 2. especialistas: curva reservada al 25 / 50 / 100 % y examen, razon pareada contra el brazo base;
 3. AOS y referencias del portafolio clasico (F1P20), razon pareada contra el brazo base.
Uso: ~/neat-venv/bin/python analysis/f4_lectura.py [--base v2_uni] [--prefix F4]"""
import argparse, glob, os
import numpy as np, pandas as pd

ENV = {'idp': ('mjidp', 187.0, 's'), 'hopper': ('mjhopper_h0', 125.0, 'm'), 'walker': ('mjwalker_h0', 125.0, 'm')}
ap = argparse.ArgumentParser(); ap.add_argument('--base', default='v2_uni'); ap.add_argument('--prefix', default='F4')
ap.add_argument('--gens', type=int, default=7500); a = ap.parse_args()

def examen(d, f='generalization.txt'):
    try:
        for l in open(os.path.join(d, f)):
            if l.startswith('test_mean='): return float(l.split('=')[1])
    except FileNotFoundError: pass
    return None

def boot(r, n=4000, rng=np.random.default_rng(0)):
    r = np.asarray(r); i = rng.integers(0, len(r), (n, len(r))); m = np.exp(np.log(r)[i].mean(1))
    return np.exp(np.log(r).mean()), np.percentile(m, 2.5), np.percentile(m, 97.5)

def razon(x, y):   # dicts semilla -> valor
    s = sorted(set(x) & set(y)); r = [x[k] / y[k] for k in s if x[k] > 0 and y[k] > 0]
    return (boot(r) + (len(r),)) if len(r) >= 3 else None

def curva(d, gens):
    try: t = pd.read_csv(os.path.join(d, 'test.csv')); t = t[t.gen.isin(gens)]; return t.probe_gen_best.mean() if len(t) else None
    except Exception: return None

for robot, (env, esc, u) in ENV.items():
    top = f'runs_cluster/{a.prefix}_{robot}/{env}'
    if not os.path.isdir(top): continue
    arms = sorted(os.path.basename(p) for p in glob.glob(f'{top}/*') if os.path.isdir(p))
    ex = {arm: {int(d.rsplit('s', 1)[1]): examen(d) for d in glob.glob(f'{top}/{arm}/s*') if examen(d) is not None} for arm in arms}
    base = ex.get(a.base, {})
    print(f'\n===== {robot}: {a.base} examen {np.mean(list(base.values()))/esc:.1f} {u} (n {len(base)}) =====' if base else f'\n===== {robot}: sin {a.base} terminado =====')
    # 1. utilidad por etapa
    fr = []
    for d in glob.glob(f'{top}/{a.base}/s*'):
        try: o = pd.read_csv(os.path.join(d, 'ops.csv'))
        except Exception: continue
        o['q'] = np.minimum(3, (o.gen * 4 // a.gens)).astype(int); fr.append(o)
    if fr:
        o = pd.concat(fr); g = o.groupby(['q', 'op_name']).agg(ap=('applied', 'sum'), imp=('improved', 'sum'), mx=('max_delta', 'max')).reset_index()
        g['tasa'] = g.imp / g.ap.clip(lower=1)
        t = g.pivot(index='op_name', columns='q', values='tasa')
        print('  1. tasa de hijos que mejoran, por cuarto de la corrida (corridas en curso incluidas):')
        for op, row in t.iterrows(): print(f'     {op:10s} ' + '  '.join(f'{v:.3f}' if v == v else '  -  ' for v in row.values))
        if 0 in t.columns and t.columns.max() >= 1:
            ult = t.columns.max(); rho = t[0].rank().corr(t[ult].rank())
            print(f'     orden del primer cuarto contra el cuarto {ult + 1}: correlacion de rangos {rho:.2f}; mejor al inicio {t[0].idxmax()}, al final {t[ult].idxmax()}')
    # 2 y 3. brazos contra la base
    refs = {}
    for nombre, arm in (('clasico 1/11', 'ref_uniforme'), ('clasico Optuna', 'ref_optuna20'), ('clasico AP', 'ap_ranklin_b08')):
        ds = glob.glob(f'runs_cluster/F1P20_{robot}/{env}/{arm}/s*')
        v = {int(d.rsplit('s', 1)[1]): examen(d) for d in ds if examen(d) is not None}
        if v: refs[nombre] = v
    print('  2-3. examen y curva reservada (25 / 50 / 100 %), razon pareada del examen contra la base:')
    filas = []
    for arm in arms:
        cs = [np.nanmean([c for d in glob.glob(f'{top}/{arm}/s*') if (c := curva(d, [g])) is not None] or [np.nan]) / esc for g in (a.gens // 4, a.gens // 2, a.gens)]
        r = razon(ex[arm], base) if arm != a.base and base else None
        filas.append((np.mean(list(ex[arm].values())) / esc if ex[arm] else np.nan, arm, len(ex[arm]), cs, r))
    for nombre, v in refs.items(): filas.append((np.mean(list(v.values())) / esc, nombre, len(v), [np.nan] * 3, razon(v, base) if base else None))
    for m, arm, n, cs, r in sorted(filas, key=lambda f: -(f[0] if f[0] == f[0] else -1)):
        rr = f'x{r[0]:.2f} [{r[1]:.2f}, {r[2]:.2f}] n{r[3]}' if r else ''
        print(f'     {arm:18s} {m:6.1f} {u} (n {n:2d})  curva {cs[0]:5.1f} {cs[1]:5.1f} {cs[2]:5.1f}   {rr}')
