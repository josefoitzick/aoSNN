#!/bin/bash
# Se corre en el notebook (xi y mullo no se ven entre sí). Lleva a xi las corridas del filtro de las 100 mezclas que mullo ya terminó
# (docs/metodologia-aos.md, sección 34: una semilla entera por máquina). Por cada una: si su índice en xi sigue en espera, lo cancela y copia la
# carpeta; si xi ya la empezó, se queda la de xi. Relanzar es inofensivo: copia sólo lo que falta. No copia lineage.csv ni ckpt/ (quedan en mullo).
#   bash scripts_azar100_sync.sh <trabajo de xi> <archivo de tareas en xi> "<semillas>"      R=hopper por defecto      DRY=1 sólo muestra
#   vuelta 1: bash scripts_azar100_sync.sh 1328262 logs/tasks_AZ100_filtro_20261222_190055.txt "802"
set -euo pipefail
J=${1:?trabajo}; T=${2:?archivo de tareas}; SEM=${3:?semillas}; R=${R:-hopper}; DRY=${DRY:-0}; D=aoSNN/neat-snn; B=runs_cluster/AZ100_$R
rem() { timeout 300 ssh -o ConnectTimeout=8 -o BatchMode=yes "$@"; }
listas=$(rem mullo "cd $D; for s in $SEM; do ls $B/*/*/s\$s/best_genome.txt 2>/dev/null; done; true" | sed 's|/best_genome.txt$||')
[ -n "$listas" ] || { echo "mullo no tiene corridas terminadas de $R con esas semillas"; exit 0; }
pedir=$(rem xi "cd $D; python3 - $J $T $DRY" <<E
import os, re, subprocess, sys, time
J, T, DRY = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
listas = """$listas""".split()
idx = {m[1]: i for i, l in enumerate(open(T)) if (m := re.search(r"--out (\S+)", l))}
espera = lambda: {int(k) for k in subprocess.run(["squeue", "-j", J, "-h", "-r", "-t", "PENDING", "-o", "%K"], capture_output=True, text=True).stdout.split()}
P = espera(); n = dict(ya=0, empezada=0); van = []
for d in listas:
    if os.path.exists(f"{d}/best_genome.txt"): n["ya"] += 1
    elif os.path.isdir(d): n["empezada"] += 1
    else: van.append(d)
can = [idx[d] for d in van if idx.get(d) in P]
if can and not DRY:
    subprocess.run(["scancel", f"{J}_[{','.join(map(str, sorted(can)))}]"], check=True); time.sleep(5)
    malas = [d for d in van if os.path.isdir(d)]; van = [d for d in van if d not in malas]     # partió justo al cancelarla: la retoma el coordinador
    if malas: print("partieron al cancelarlas:", *malas, file=sys.stderr)
print(f"terminadas en mullo {len(listas)}; ya estaban en xi {n['ya']}; las empezó xi {n['empezada']}; por copiar {len(van)} (índices cancelados {len(can)})", file=sys.stderr)
print(*van)
E
)
[ -n "${pedir// /}" ] || exit 0
[ "$DRY" = 1 ] && { echo "$pedir" | tr ' ' '\n' | head -5; exit 0; }
rem mullo "cd $D; tar czf - --exclude=lineage.csv --exclude=ckpt $pedir" | rem xi "cd $D; mkdir -p runs_cluster/_llega && tar xzf - -C runs_cluster/_llega && for d in $pedir; do [ -d \$d ] || { mkdir -p \$(dirname \$d); touch runs_cluster/_llega/\$d/.de_mullo; mv runs_cluster/_llega/\$d \$d; }; done; rm -rf runs_cluster/_llega"
a=$(rem mullo "cd $D; for d in $pedir; do md5sum \$d/generalization.txt; done" | md5sum); b=$(rem xi "cd $D; for d in $pedir; do md5sum \$d/generalization.txt; done" | md5sum)
[ "$a" = "$b" ] && echo "copiadas $(echo $pedir | wc -w), exámenes idénticos" || { echo "OJO: los exámenes copiados no coinciden"; exit 1; }
