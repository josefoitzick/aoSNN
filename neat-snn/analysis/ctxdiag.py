"""P(mejora | operador, contexto) en corridas static: ¿cambia el mejor operador según el estado del individuo?"""
import sys,glob,pandas as pd,numpy as np
root=sys.argv[1]; files=sorted(glob.glob(root+"/s*/lineage.csv"))[:int(sys.argv[2]) if len(sys.argv)>2 else 40]
ops=["perturb_w","reassign_w","add_conn","add_node","del_conn","del_node","toggle","neuron_type","tau","i_offset","flip_polarity"]
dfs=[]
for f in files:
    d=pd.read_csv(f); d=d[(d.crossover==0)&(d.op>=0)].copy()
    d["imp"]=(d.fitness>d.parent_fitness).astype(float)
    d["prank"]=d.groupby("gen").parent_fitness.rank(pct=True)          # rango del padre en su generación
    d["size_q"]=pd.qcut(d.neurons.rank(method="first"),3,labels=["chica","media","grande"])
    d["phase"]=pd.cut(d.gen,[-1,150,300,450,10000],labels=["0-150","150-300","300-450","450+"])
    d["fit_q"]=pd.cut(d.prank,[0,0.5,0.9,1.0],labels=["padre<p50","p50-p90","top10%"])
    dfs.append(d)
d=pd.concat(dfs); d["opn"]=d.op.map(lambda i: ops[int(i)] if int(i)<len(ops) else str(i))
def table(col):
    t=d.groupby([col,"opn"],observed=True).imp.agg(["mean","size"])
    m=(1000*t["mean"]).unstack(0).round(0); n=t["size"].unstack(0)
    m=m[[c for c in m.columns]]; print(f"\n== P(mejora|op) x1000 por {col} (n hijos por columna: {n.sum().astype(int).to_dict()})")
    print(m.loc[m.mean(1).sort_values(ascending=False).index].to_string())
    print("mejor op por columna:", {c: m[c].idxmax() for c in m.columns})
for col in ["fit_q","size_q","phase"]: table(col)
# interacción: dentro de cada fase, por rango del padre
t=d.groupby(["phase","fit_q","opn"],observed=True).imp.mean().unstack()
print("\n== mejor op por (fase, rango del padre):"); print(t.idxmax(1).unstack().to_string())
