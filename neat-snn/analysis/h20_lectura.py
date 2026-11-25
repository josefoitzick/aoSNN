#!/usr/bin/env python3
"""Lectura del camino 2 (caso 2 medido) y de las pruebas de una variable H20 (docs/metodologia-aos.md §15 y §16). Biblioteca estándar.
  python3 analysis/h20_lectura.py [--root runs_cluster]
Por celda: n, examen medio (100 episodios nuevos), neuronas medias de la población al final y razón pareada por semilla con IC 95 %
por remuestreo contra la referencia indicada. Incluye corridas terminadas solamente."""
import argparse, glob, os, random, statistics as st
ap = argparse.ArgumentParser(); ap.add_argument("--root", default="runs_cluster"); a = ap.parse_args(); random.seed(1)
DIV = {"idp": (187.0, "s"), "hopper": (125.0, "m"), "walker": (125.0, "m")}


def cell(pat):
    out = {}
    for d in glob.glob(pat):
        if not os.path.exists(d + "/best_genome.txt"): continue
        ex = None
        for l in open(d + "/generalization.txt"):
            if l.startswith("test_mean="): ex = float(l.split("=")[1])
        L = open(d + "/gen.csv").read().strip().split("\n"); h = L[0].split(","); x = L[-1].split(",")
        out[int(d.rsplit("/s", 1)[1])] = (ex, float(x[h.index("mean_neurons")]))
    return out


def ratio(den, num):
    s = sorted(set(den) & set(num))
    if len(s) < 5: return None
    bs = []
    for _ in range(4000):
        i = [random.choice(s) for _ in s]; bs.append(sum(num[k][0] for k in i) / sum(den[k][0] for k in i))
    bs.sort(); return sum(num[k][0] for k in s) / sum(den[k][0] for k in s), bs[100], bs[3900], len(s)


def row(name, c, div, refs):
    if not c: print(f"  {name:34s} sin corridas terminadas"); return
    txt = f"  {name:34s} n{len(c):2d}  examen {st.mean(v[0] for v in c.values()) / div:6.1f}  neuronas {st.mean(v[1] for v in c.values()):5.0f}"
    for rn, rc in refs:
        q = ratio(rc, c)
        if q: txt += f"   vs {rn} ×{q[0]:.2f} [{q[1]:.2f}, {q[2]:.2f}] ({q[3]} pares)"
    print(txt)


R = a.root
print("==== CAMINO 2: caso 2 medido (mezcla de Optuna fija) contra caso 1 (1/11), población 20")
for r, env in (("idp", "mjidp"), ("hopper", "mjhopper_h0"), ("walker", "mjwalker_h0")):
    div, u = DIV[r]; uni = cell(f"{R}/F1P20_{r}/{env}/ref_uniforme/s*"); pes = cell(f"{R}/F1P20_{r}/{env}/ref_pesos/s*")
    opt = cell(f"{R}/F1P20_{r}/{env}/ref_optuna20/s*")
    print(f" {r} ({u})"); row("caso 1 = 1/11", uni, div, []); row("pesos", pes, div, [("caso 1", uni)])
    row("caso 2 = Optuna" if opt else "caso 2 = Optuna (Walker: es 1/11)", opt, div, [("caso 1", uni), ("pesos", pes)])
    for arm in ("mw_ranklin_e2", "mw_raw_e1"):
        row("AOS " + arm, cell(f"{R}/F1P20_{r}/{env}/{arm}/s*"), div, [("caso 1", uni)] + ([("caso 2", opt)] if opt else []))
print("\n==== H20-A tope: péndulo con --max-hidden 16 (¿la red inflada es la causa?)")
div = 187.0; uni = cell(f"{R}/F1P20_idp/mjidp/ref_uniforme/s*"); pes = cell(f"{R}/F1P20_idp/mjidp/ref_pesos/s*"); dfe = cell(f"{R}/F1P20_idp/mjidp/ref_defecto/s*")
row("1/11 sin tope (F1P20)", uni, div, []); row("pesos sin tope (F1P20)", pes, div, []); row("defecto sin tope (F1P20)", dfe, div, [])
row("1/11 CON tope 16", cell(f"{R}/H20_tope_idp/mjidp/uniforme/s*"), div, [("1/11 sin tope", uni), ("pesos", pes)])
row("defecto CON tope 16", cell(f"{R}/H20_tope_idp/mjidp/defecto/s*"), div, [("defecto sin tope", dfe), ("pesos", pes)])
print("\n==== H20-C ventana: Hopper con ventana 50 ms / 10 spikes (¿es el controlador?)")
div = 125.0
row("1/11, ventana 8 ms (F1P20)", cell(f"{R}/F1P20_hopper/mjhopper_h0/ref_uniforme/s*"), div, [])
row("pesos, ventana 8 ms (F1P20)", cell(f"{R}/F1P20_hopper/mjhopper_h0/ref_pesos/s*"), div, [])
u50 = cell(f"{R}/H20_ventana_hopper/mjhopper_h0/uniforme/s*"); p50 = cell(f"{R}/H20_ventana_hopper/mjhopper_h0/pesos/s*")
row("1/11, ventana 50 ms", u50, div, [("pesos 50 ms", p50)]); row("pesos, ventana 50 ms", p50, div, [])
print("\n==== H20-B bono: recompensa por defecto de la librería (¿es lo que se premia?)  [examen en unidades con bono]")
for r, env in (("hopper", "mjhopper"), ("walker", "mjwalker")):
    print(f" {r}"); ub = cell(f"{R}/H20_bono_{r}/{env}/uniforme/s*")
    for m in ("uniforme", "pesos", "defecto", "estructura"):
        row(m + " con bono", cell(f"{R}/H20_bono_{r}/{env}/{m}/s*"), 1.0, [] if m == "uniforme" else [("1/11", ub)])

print("\n==== H20-D nodos: péndulo, 1/11 con operadores de neuronas apagados (¿es el recambio de neuronas?)")
div = 187.0
row("1/11 completo (F1P20)", uni, div, []); row("pesos (F1P20)", pes, div, [])
for m in ("sin_tipo", "sin_delnodo", "sin_addnodo", "sin_nodos"):
    row("1/11 " + m, cell(f"{R}/H20_nodos_idp/mjidp/{m}/s*"), div, [("1/11", uni), ("pesos", pes)])
print("\n==== H20-E ventana8: péndulo con ventana 8 ms / 2 spikes (espejo de C)")
u8 = cell(f"{R}/H20_ventana8_idp/mjidp/uniforme/s*"); p8 = cell(f"{R}/H20_ventana8_idp/mjidp/pesos/s*")
row("1/11, ventana 50 ms (F1P20)", uni, div, []); row("pesos, ventana 50 ms (F1P20)", pes, div, [])
row("1/11, ventana 8 ms", u8, div, [("pesos 8 ms", p8)]); row("pesos, ventana 8 ms", p8, div, [])
print("\n==== Ant, población 20 (cuarto robot; examen en m, /20)")
A = "mjant_h0"; div = 20.0; ua = cell(f"{R}/F1P20_ant/{A}/ref_uniforme/s*")
row("1/11", ua, div, [])
for m in ("ref_pesos", "ref_defecto", "ref_estructura", "mw_ranklin_e2", "mw_raw_e1"):
    row(m, cell(f"{R}/F1P20_ant/{A}/{m}/s*"), div, [("1/11", ua)])
