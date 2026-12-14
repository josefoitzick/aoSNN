"""Lectura de la seccion 29 (cambios que piden otro operador): por robot y cambio, razon pareada por semilla del examen del campeon
reevaluado en el entorno cambiado (generalization_reeval.txt) contra el control m_igual, con IC 95 % por remuestreo.
Uso: ~/neat-venv/bin/python analysis/f3_cambios_lectura.py [--top 8]"""
import argparse, glob, os, re
import numpy as np

CELDAS = [('idp', 'mjidp_inv', 'signo (motor invertido)'), ('hopper', 'mjhopper_h0_bk', 'signo (hacia atras)'),
          ('walker', 'mjwalker_h0_bk', 'signo (hacia atras)'), ('idp', 'mjidp_gv17', 'gravedad (Luna)'),
          ('hopper', 'mjhopper_h0_gv40', 'gravedad (Marte)'), ('walker', 'mjwalker_h0_gv40', 'gravedad (Marte)')]
ESC = {'idp': (187.0, 's'), 'hopper': (125.0, 'm'), 'walker': (125.0, 'm')}
PRED = {'signo': {'g_signo', 'sube_flip', 'sube_toggle'}, 'gravedad': {'g_dinamica', 'sube_tau', 'sube_neuron_type', 'sube_i_offset'}}

def examen(d):
    for f in ('generalization_reeval.txt',):
        p = os.path.join(d, f)
        if os.path.exists(p):
            for l in open(p):
                if l.startswith('test_mean='): return float(l.split('=')[1])
    return None

def boot(r, n=4000, rng=np.random.default_rng(0)):
    i = rng.integers(0, len(r), (n, len(r))); m = np.exp(np.log(r)[i].mean(1))
    return np.exp(np.log(r).mean()), np.percentile(m, 2.5), np.percentile(m, 97.5)

ap = argparse.ArgumentParser(); ap.add_argument('--top', type=int, default=8); a = ap.parse_args()
for robot, env, nombre in CELDAS:
    top = f'runs_cluster/F3_{robot}/{env}'
    if not os.path.isdir(top): continue
    datos = {}
    for d in glob.glob(f'{top}/*/s*'):
        x = examen(d)
        if x is not None: datos.setdefault(os.path.basename(os.path.dirname(d)), {})[int(d.rsplit('s', 1)[1])] = x
    ctl = datos.get('m_igual', {}); esc, u = ESC[robot]
    fam = 'signo' if 'signo' in nombre else 'gravedad'
    print(f'\n{robot} · {nombre}: control {np.mean(list(ctl.values()))/esc:.1f} {u} (n {len(ctl)}); cero {np.mean(list(datos.get("cero", {0: np.nan}).values()))/esc:.1f}')
    filas = []
    for arm, v in datos.items():
        if arm in ('m_igual', 'cero'): continue
        s = sorted(set(v) & set(ctl))
        r = np.array([v[k] / ctl[k] for k in s if v[k] > 0 and ctl[k] > 0])
        if len(r) < 3: continue
        g, lo, hi = boot(r); filas.append((g, lo, hi, arm, len(r), np.mean([v[k] for k in s]) / esc))
    filas.sort(reverse=True)
    print(f'  {len(filas)} mezclas: IC entero sobre 1: {sum(f[1] > 1 for f in filas)}; bajo 1: {sum(f[2] < 1 for f in filas)}')
    for g, lo, hi, arm, n, m in filas[:a.top]:
        print(f'    {arm[2:] if arm.startswith("m_") else arm:18s} {m:6.1f} {u}  x{g:.2f} [{lo:.2f}, {hi:.2f}] n{n}{"  <- predicha" if arm[2:] in PRED[fam] else ""}')
    for g, lo, hi, arm, n, m in filas:
        if arm[2:] in PRED[fam] and (g, lo, hi, arm, n, m) not in filas[:a.top]:
            print(f'    {arm[2:]:18s} {m:6.1f} {u}  x{g:.2f} [{lo:.2f}, {hi:.2f}] n{n}  <- predicha')
