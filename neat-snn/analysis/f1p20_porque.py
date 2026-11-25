import glob,os,statistics as st,collections
U={"idp":("mjidp",187,"s"),"hopper":("mjhopper_h0",125,"m"),"walker":("mjwalker_h0",125,"m")}
def exam(d):
    for l in open(d+"/generalization.txt"):
        if l.startswith("test_mean="): return float(l.split("=")[1])
def gen_rows(d):
    L=open(d+"/gen.csv").read().strip().split("\n"); h=L[0].split(","); return h,[l.split(",") for l in L[1:]]
def curve(d):
    out={}
    for l in open(d+"/test.csv").read().strip().split("\n")[1:]:
        p=l.split(","); out[int(p[0])]=float(p[2])
    return out
def summarize(pfx,r,a,fr):
    env,div,u=U[r]
    ds=sorted(d for d in glob.glob(f"runs_cluster/{pfx}_{r}/{env}/{a}/s*") if os.path.exists(d+"/best_genome.txt"))
    if not ds: return
    ex=[exam(d)/div for d in ds]; nsp=[];neu=[];con=[];mneu=[];cur=collections.defaultdict(list); spk=[]
    for d in ds:
        h,R=gen_rows(d); i=h.index
        nsp.append(st.mean(float(x[i("n_species")]) for x in R[len(R)//10:]))
        neu.append(float(R[-1][i("best_neurons")])); con.append(float(R[-1][i("best_conns")])); mneu.append(float(R[-1][i("mean_conns")]))
        c=curve(d); G=max(c)
        for f in fr:
            g=min(c,key=lambda k:abs(k-f*G)); cur[f].append(c[g]/div)
    q=st.quantiles(ex,n=4) if len(ex)>3 else [0,0,0]
    print(f"  {pfx[-3:]:4s}{a:15s} n{len(ds):2d} examen {st.mean(ex):5.1f} mediana {st.median(ex):5.1f} [{q[0]:4.1f},{q[2]:5.1f}] min {min(ex):4.1f} | especies {st.mean(nsp):3.1f} | campeon {st.mean(neu):4.0f} neur {st.mean(con):4.0f} conx (pobl. {st.mean(mneu):4.0f} conx) | curva "+" ".join(f"{st.mean(cur[f]):5.1f}" for f in fr))
fr=[0.05,0.1,0.2,0.4,0.6,0.8,1.0]
for r in U:
    print(f"==== {r} ({U[r][2]}) curva reservada al 5/10/20/40/60/80/100 % del presupuesto")
    for a in ["ref_uniforme","ref_defecto"]: summarize("F1B",r,a,fr)
    for a in ["ref_uniforme","ref_pesos","ref_defecto","ref_estructura"]: summarize("F1P20",r,a,fr)
print()
print("==== por operador con 1/11 y poblacion 20: hijos por generacion, % que supera al padre, y % cruzados")
for r in U:
    env=U[r][0]; ap=collections.Counter(); im=collections.Counter(); nox=collections.Counter(); gens=0; md=collections.defaultdict(list)
    for d in glob.glob(f"runs_cluster/F1P20_{r}/{env}/ref_uniforme/s*"):
        if not os.path.exists(d+"/best_genome.txt"): continue
        L=open(d+"/ops.csv").read().strip().split("\n")[1:]
        for l in L:
            p=l.split(","); ap[p[2]]+=int(p[4]); im[p[2]]+=int(p[5]); nox[p[2]]+=int(p[8])
        gens+=len(L)/11
    tot=sum(ap.values())
    print(f"  {r}: hijos con operador por generacion {tot/gens:.1f}; sin cruce {100*sum(nox.values())/tot:.0f} %")
    print("     "+"  ".join(f"{o} {100*im[o]/max(1,ap[o]):.1f}%" for o in ap))
