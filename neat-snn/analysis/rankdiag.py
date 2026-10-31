import sys,glob,csv,collections
root=sys.argv[1]; W=int(sys.argv[2]) if len(sys.argv)>2 else 150
app=collections.defaultdict(lambda:collections.defaultdict(float)); imp=collections.defaultdict(lambda:collections.defaultdict(float))
for f in glob.glob(root+"/s*/ops.csv"):
    for r in csv.DictReader(open(f)):
        w=int(r['gen'])//W; app[r['op_name']][w]+=float(r['applied_nox']); imp[r['op_name']][w]+=float(r['improved_nox'])
ws=sorted({w for o in app for w in app[o]})
print("P(improve|op) x1000, windows of %d gens"%W)
for o in sorted(app,key=lambda o:-sum(imp[o].values())/max(1,sum(app[o].values()))):
    print("%-12s"%o, " ".join("%6.1f"%(1000*imp[o][w]/app[o][w] if app[o][w] else 0) for w in ws), "  n=%d"%sum(app[o].values()))
