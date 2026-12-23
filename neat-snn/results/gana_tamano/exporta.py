# Examen final y tamaño de la red (a media corrida y al final) por método, recursos limitados. Corridas viejas ya leídas.
import glob, os, csv, sys, re
I={"idp":(20,36,"mjidp",187.),"hopper":(28,132,"mjhopper_h0",125.),"walker":(46,408,"mjwalker_h0",125.)}
G=["F1P20","F2P20","C3P20","F1N"]
w=csv.writer(sys.stdout); w.writerow("robot grupo brazo semilla n_med c_med n_fin c_fin examen".split())
for r,(n0,c0,e,u) in I.items():
    for g in G:
        for d in sorted(glob.glob(f"runs_cluster/{g}_{r}/{e}/*/s*")):
            f=d+"/generalization.txt"
            if not os.path.exists(f): continue
            t=open(f).read(); m=re.search(r"test_mean=(-?[\d.]+)",t)
            if not m: continue
            F=[l.split(",") for l in open(d+"/gen.csv") if l[0].isdigit()]
            if len(F)<7000: continue
            a,b=F[3750],F[-1]; p=d.split("/")
            w.writerow([r,g,p[3],p[4][1:],f"{float(a[9])/n0:.4f}",f"{float(a[10])/c0:.4f}",f"{float(b[9])/n0:.4f}",f"{float(b[10])/c0:.4f}",f"{float(m.group(1))/u:.4f}"])
