#!/usr/bin/env python3
"""Rescatar al NEAT de siempre (docs/metodologia-aos.md, sección 63; la regla se escribió antes de correr nada). Las 40 corridas del péndulo con las tasas estándar terminan con la red llena de neuronas; cada una sigue un cuarto de corrida más de seis formas.

  python3 analysis/siempre.py prepara               en mullo: runs_cluster/SIEMPRE_pob_idp/ con enlaces a las 40 corridas ya terminadas (no copia ni toca nada de ellas)
  python3 analysis/siempre.py escribe [--segunda|--fija]   escribe data/ciclo/SIEMPRE_idp.txt (seis brazos, semillas 8001-8040), SIEMPREb_idp.txt (los brazos de la regla 2, semillas 8041-8080) o SIEMPREf_idp.txt (la mezcla fija que borra tanto como la tabla). No lanza nada
  python3 analysis/siempre.py exportar              en mullo, con la prueba completa -> results/siempre.csv
  python3 analysis/siempre.py leer                  en el notebook
  python3 analysis/siempre.py ensayo                datos inventados: comprueba que sale la frase que corresponde"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import genera_prueba as G
NS = G.NS; POB = range(851, 891); G0, G1 = 7500, 9375; ESC = 187.; SANO, MARGEN = 36.4, 3.64; EST = "0.50,0.10,0.12,0.05,0.03,0.04,0.05,0.05,0.03,0.02,0.01"
POL = dict(q=("data/politica/rescate/rq_idp.txt", "f0e261910b14774e91efeb076bc84883"), gemelo=("data/politica/rescate/rg_idp.txt", "3b68bc37c1e63030d5a6013ba8daaa82"))
BR = dict(seguir=(4, f"--selector static --probs {EST}"), ap=(4, G.AP.replace("@{m}", EST)), parejo=(4, G.FIJOS["parejo"]), reparar=(2, G.REPARAR),
          gemelo=(2, f"--selector static --probs {EST} --policy {POL['gemelo'][0]} --op-mask"), q=(2, f"--selector static --probs {EST} --policy {POL['q'][0]} --op-mask"))
FIJA = "--selector static --probs 0.041429,0.041428,0.150000,0.005000,0.041429,0.041429,0.041428,0.041429,0.041428,0.005000,0.550000 --op-mask"      # agregado el 24 dic, 20:10, con la prueba sin abrir: misma dosis de «borrar neurona» que la tabla y misma máscara, sin mirar la red
NOM = dict(fija="mezcla fija que borra lo mismo", seguir="seguir como venía", ap="AOS sin estado (AP)", parejo="repartir parejo", reparar="mezcla fija que repara", gemelo="gemelo que no mira la red", q="AOS con estado (Q-learning)", qsana="Q-learning dentro de la corrida (qsana)", bsana="su gemelo (bsana)")
SEG = ("reparar", "gemelo", "q"); ORI = "runs_cluster/AR_P10ref_idp_idp/mjidp/estandar"; PAR = "runs_cluster/SIEMPRE_pob_idp/mjidp/estandar"; SALE = "results/siempre.csv"
CAB = "vuelta poblacion brazo semilla examen antes ocultas_ini ocultas_fin sueltos_ini sueltos_fin tres_ini tres_fin gen_vacia".split()
def carpeta(v, p, b): return f"runs_cluster/AR_SIEMPRE{'b' if v == 2 else 'f' if b == 'fija' else ''}_idp_idp/mjidp/p{p}__{b}/s{semilla(v, p)}"
def semilla(v, p): return 8000 + 40 * (v - 1) + p - 850
def media(f): return next(float(l.split("=")[1]) for l in open(f) if l.startswith("test_mean="))
def prepara():
    for p in POB:
        o, d = f"{ORI}/s{p}", f"{PAR}/s{p}"; os.makedirs(d + "/ckpt", exist_ok=True); assert open(o + "/checkpoint.txt").read(60).split("\n")[1].split()[0] == str(G0), f"{o}: no está en la generación {G0}"
        for a, b in [(x, x) for x in ("gen.csv", "ops.csv", "lineage.csv", "test.csv")] + [("checkpoint.txt", f"ckpt/gen_{G0:05d}.txt")]:
            if not os.path.lexists(f"{d}/{b}"): os.symlink(os.path.abspath(f"{o}/{a}"), f"{d}/{b}")
    print(f"{len(POB)} poblaciones en {PAR}")
def escribe(seg, fija=False):
    v, B = (2, SEG + ("fija",)) if seg else (1, ("fija",) if fija else tuple(BR)); f = f"{NS}/data/ciclo/SIEMPRE{'b' if seg else 'f' if fija else ''}_idp.txt"; X = {**BR, "fija": (2, FIJA)}
    with open(f, "w") as g:
        g.write(f"# Rescatar al NEAT de siempre (metodología, sección 63){', segunda semilla de los brazos de la regla 2' if seg else ', la mezcla fija que borra tanto como la tabla' if fija else ''}. Escrito por analysis/siempre.py\n# robots: idp\n# semillas: 1-1\n# gens: {G1}\n# te: 75\n# reeval: 10\n# binario: build/neat_snn_R13\n# desde: runs_cluster/SIEMPRE_pob_{{robot}}/{{env}}/estandar/s{{s}}@{G0}\n")
        for p in POB:
            for b in B: g.write(f"p{p}__{b} | {{s+{semilla(v, p) - 1}}} {{sde={p}}} {{h={X[b][0]}}} {X[b][1]}\n")
    print("->", f, len(POB) * len(B), "ramas")
def lee_rama(v, p, b):
    import rescate_sensores as S
    d = carpeta(v, p, b)
    if not all(os.path.exists(f"{d}/{x}") for x in ("generalization_post.txt", "generalization_reeval.txt", "checkpoint.txt", "gen.csv")): return None
    c = dict(l.rstrip("\n").split("=", 1) for l in open(d + "/config.txt") if "=" in l); assert c.get("adopt_gen") == str(G0) and c["generations"] == str(G1) and c["seed"] == str(semilla(v, p)), f"{d}: no es la corrida que toca"
    if b in POL: import hashlib; assert c.get("policy") == POL[b][0] and hashlib.md5(open(POL[b][0], "rb").read()).hexdigest() == POL[b][1], f"{d}: otra política"
    g = [(int(l["gen"]), float(l["mean_neurons"]) - 20) for l in csv.DictReader(open(d + "/gen.csv")) if l["gen"].isdigit() and int(l["gen"]) >= G0]; assert g[-1][0] == G1, d
    vac = next((k - G0 for k, h in g if h < 32), ""); a, f = S.poblacion(f"{ORI}/s{p}/checkpoint.txt", "idp"), S.poblacion(d + "/checkpoint.txt", "idp")
    return [v, p, b, semilla(v, p), f"{media(d + '/generalization_post.txt') / ESC:.4f}", f"{media(f'{ORI}/s{p}/generalization.txt') / ESC:.4f}", f"{S.med(a, 2):.1f}", f"{S.med(f, 2):.1f}", f"{S.med(a, 1):.2f}", f"{S.med(f, 1):.2f}", f"{S.med(a, 0):.2f}", f"{S.med(f, 0):.2f}", vac]
def exporta():
    F = []
    for v, B in ((1, tuple(BR)), (1, ("fija",)), (1, ("qsana", "bsana")), (2, SEG + ("fija",))):      # cada grupo se exporta cuando está completo: la fija puede llegar después de la prueba principal
        B = [b for b in B if any(os.path.isdir(carpeta(v, p, b)) for p in POB) or (v == 1 and b in BR)]
        if not B: continue
        X = {(p, b): lee_rama(v, p, b) for p in POB for b in B}; n = sum(x is None for x in X.values())
        if n: print(f"vuelta {v}: faltan {n} de {len(X)} ramas ({', '.join(f'{b} {sum(X[p, b] is None for p in POB)}' for b in B)}). No se escribe ningún resultado de ella."); continue
        F += list(X.values()); print(f"vuelta {v}: completa, {len(X)} ramas")
    if F:
        with open(SALE + ".tmp", "w", newline="") as g: w = csv.writer(g); w.writerow(CAB); w.writerows(F)
        os.replace(SALE + ".tmp", SALE); print("->", SALE)
def dif(T, a, b, niv):
    from scipy.stats import t
    x = (T[a] - T[b]).dropna(); assert len(x) == len(POB), f"{a} - {b}: {len(x)} poblaciones"; s = x.std(ddof=1) / len(x) ** .5 * t.ppf(.5 + niv / 2, len(x) - 1); return x.mean(), x.mean() - s, x.mean() + s
de = lambda x: f"{x[0]:+.1f} s [{x[1]:+.1f}, {x[2]:+.1f}]"
def veredicto(D):
    """Aplica la regla de la sección 63. Devuelve (hechos, frases)."""
    T1 = D[D.vuelta == 1].pivot_table(index="poblacion", columns="brazo", values="examen"); dos = (D.vuelta == 2).any(); T2 = D.pivot_table(index="poblacion", columns="brazo", values="examen") if dos else T1; h, F = {}, []
    I = {b: dif(T1, "q", b, .975) for b in ("seguir", "ap", "parejo")}; J = {b: dif(T2, "q", b, .9875 if dos else .975) for b in ("reparar", "gemelo", "fija") if b in T2 and T2[b].notna().sum() == len(POB)}; uno = all(x[1] > 0 for x in I.values()); h["1"] = uno
    F.append(("El AOS con estado rescata al NEAT de siempre" if uno else "No se demostró que el AOS con estado rescate al NEAT de siempre") + ": " + "; ".join(f"contra {NOM[b]}, {de(x)}" for b, x in I.items()) + ".")
    s = {b: "gana" if x[1] > 0 else "pierde" if x[2] < 0 else "igual" if max(-x[1], x[2]) < MARGEN else "no se sabe" for b, x in J.items()}; h["2"] = s; t = "; ".join(f"contra {dict(reparar='la mezcla que repara', gemelo='el gemelo', fija='la mezcla fija que borra lo mismo')[b]}, {de(x)}" for b, x in J.items()); h["dosis"] = s.get("fija")
    if not uno: F.append("Con eso se cierra (regla 4). Al lado, " + t + ".")
    elif s["reparar"] == s["gemelo"] == "gana" and "fija" not in s: F.append("Les gana también a la mezcla que repara y al gemelo (" + t + "). Falta la mezcla fija que borra lo mismo: hasta que corra no se escribe que haga falta mirar la red.")
    elif s["reparar"] == s["gemelo"] == "gana" and s["fija"] != "gana": F.append("Les gana a la mezcla que repara y al gemelo, pero no a una mezcla fija que borra lo mismo (" + t + "): lo que sirve es borrar más neuronas cuando la red está llena, y no hace falta mirarla.")
    elif all(v == "gana" for v in s.values()): F.append("Y hace falta mirar la red: " + t + ".")
    elif not dos and not any(v == "pierde" for v in s.values()) and not all(v == "igual" for v in s.values()): h["otra"] = True; F.append("Si hace falta mirar la red queda en duda (" + t + "): corren una vez más esos tres brazos con las semillas 8041 a 8080 (regla 2).")
    else: F.append("No se demostró que haga falta mirar la red ni en el caso más favorable: " + t + (". Hacen lo mismo" if all(v == "igual" for v in s.values()) else "") + ". No se busca más en el péndulo.")
    return h, F
def lee(f=f"{NS}/{SALE}"):
    import pandas as pd
    D = pd.read_csv(f); assert not D.duplicated(["vuelta", "poblacion", "brazo"]).any(), "filas repetidas"; h, F = veredicto(D); d1 = D[D.vuelta == 1]
    print("NEAT de siempre, péndulo: 40 corridas que terminaron con la red llena, un cuarto de corrida más (examen, segundos de 50)")
    for b in [b for b in NOM if (d1.brazo == b).any()]:
        d = d1[d1.brazo == b]; vac = d.gen_vacia.notna(); print(f"  {NOM[b]:42s} {d.examen.mean():5.1f} ± {d.examen.std(ddof=1) / len(d) ** .5:.1f} | supera al campeón que ya tenía {(d.examen > d.antes).sum():2d} de 40 | ocultas al final (mediana) {d.ocultas_fin.median():4.0f} | baja de 32 ocultas en {vac.sum():2d}" + (f", a las {d.gen_vacia.median():.0f} generaciones" if vac.any() else "") + f" | con las tres señales {(d.tres_fin > .5).sum():2d}")
    print(f"  (el campeón que esas corridas ya tenían: {d1[d1.brazo == 'q'].antes.mean():.1f} s; empezar de nuevo con una mezcla sana, {SANO} s en media corrida)"); print("\n".join("- " + x for x in F))
    for b in [b for b in ("qsana", "bsana") if (d1.brazo == b).any()]:
        T = d1.pivot_table(index="poblacion", columns="brazo", values="examen"); print(f"- {NOM[b]} (sección 62, intervalo de 99 %): " + "; ".join(f"contra {NOM[c]}, {de(dif(T, b, c, .99))}" for c in ("ap", "parejo", "reparar", "q", "bsana") if c in T and c != b) + ".")
def ensayo():
    import numpy as np, pandas as pd
    def inventa(m, seg=False, sem=1):
        r = np.random.default_rng(sem); F = []
        for v, B in ((1, tuple(BR) + (("fija",) if "fija" in m else ())), (2, SEG))[:2 if seg else 1]:
            for p in POB:
                q = r.normal(0, 4)
                for b in B: F.append(dict(vuelta=v, poblacion=p, brazo=b, semilla=semilla(v, p), examen=float(np.clip(m[b] + q + r.normal(0, 8), .5, 50)), antes=25.))
        return pd.DataFrame(F)
    base = dict(seguir=8, ap=14, parejo=18, reparar=20, gemelo=19, q=33); casos = [("gana a todos", base, False, lambda h: h["1"] and all(v == "gana" for v in h["2"].values())), ("empata con la que repara", {**base, "reparar": 33, "gemelo": 32}, False, lambda h: h["1"] and h.get("otra")),
        ("gana a los dos y empata con la fija que borra lo mismo", {**base, "fija": 32}, False, lambda h: h["1"] and h["2"]["reparar"] == "gana" and h["dosis"] != "gana"), ("gana también a la fija", {**base, "fija": 20}, False, lambda h: h["1"] and h["dosis"] == "gana"),
        ("sigue en duda con dos semillas", {**base, "reparar": 32, "gemelo": 31}, True, lambda h: h["1"] and not h.get("otra") and h["2"]["reparar"] != "gana"), ("no le gana a parejo", {**base, "parejo": 32}, False, lambda h: not h["1"]), ("la que repara gana", {**base, "reparar": 45}, False, lambda h: h["1"] and h["2"]["reparar"] == "pierde" and not h.get("otra"))]
    mal = 0
    for n, m, s, ok in casos: h, F = veredicto(inventa(m, s)); mal += not ok(h); print(f"[{'bien' if ok(h) else 'MAL'}] {n}: " + " ".join(F))
    igual = dict.fromkeys(BR, 20.); k = [veredicto(inventa(igual, sem=i))[0] for i in range(2000)]; print(f"seis brazos idénticos: «rescata» sale en {100 * np.mean([x['1'] for x in k]):.1f} de cada 100 pruebas"); sys.exit(mal)
if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    if a == "prepara": prepara()
    elif a == "escribe": escribe("--segunda" in sys.argv, "--fija" in sys.argv)
    elif a == "exportar": exporta()
    elif a == "leer": lee(*sys.argv[2:3])
    elif a == "ensayo": ensayo()
    else: print(__doc__)
