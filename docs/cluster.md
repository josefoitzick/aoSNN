# Mudanza al cluster (borrador: completar con los datos de cada cluster)

Datos que faltan por cluster: gestor de colas (¿SLURM?), núcleos y RAM por nodo, límite de tiempo por tarea, versión de g++
(`g++ --version` o `module avail gcc`), cmake ≥ 3.16, si hay internet desde los nodos, cuota de disco en `$HOME` / `$SCRATCH`.

## Paquete

1. `git clone <repo privado>` en el cluster (o `scp` de un tarball si no hay internet).
2. `git clone --depth 1 https://github.com/rl-tools/rl-tools snn-simulator/external/rl-tools`; CLI11 si no está (ver `CLAUDE.md`).
3. `module load gcc cmake` (ajustar nombres) y compilar `neat-snn` en Release. Smoke: `--env dpole_nv --gens 5` y
   `--env popgym_npcp --episodes 8 --gens 5` (verifica que encuentra `data/popgym/`).
4. Lanzar cada campaña como array de SLURM: una tarea por (entorno, condición, semilla), `--threads` = CPUs de la tarea.

## Plantilla SLURM (array)

```bash
#!/bin/bash
#SBATCH --job-name=neat_aos
#SBATCH --array=0-159            # 2 entornos x 2 condiciones x 40 semillas
#SBATCH --cpus-per-task=4
#SBATCH --time=06:00:00
#SBATCH --output=logs/%A_%a.out
ROOT=$HOME/AOS_RL/neat-snn
cd $ROOT
ENVS=(popgym_npcp1_l1000 popgym_npcp1_l2000)
CONDS=("static|--selector static" "mw_rank_lin|--selector mw --credit rank --lineage 3")
NSEEDS=40
i=$SLURM_ARRAY_TASK_ID
seed=$(( i % NSEEDS + 1 ))
c=$(( (i / NSEEDS) % ${#CONDS[@]} ))
e=$(( i / (NSEEDS * ${#CONDS[@]}) ))
name=${CONDS[$c]%%|*}
flags=${CONDS[$c]#*|}
env=${ENVS[$e]}
out=runs_cluster/long/$env/$name/s$seed
[ -f $out/best_genome.txt ] && exit 0
./build/neat_snn --env $env --episodes 4 $flags --seed $seed --pop 150 --gens 1500 \
  --threads $SLURM_CPUS_PER_TASK --out $out --quiet
```

Al terminar: `python analysis/export_results.py runs_cluster results_cluster` y traer sólo el CSV (`rsync` o `scp`),
no la carpeta `runs_cluster/` (varios GB).

## Estimación de costo

Localmente una corrida de 600 gens x pob. 150 tarda 3–10 min según entorno e hilos. Con tope 1000–2000 pasos y 1500 gens,
estimar x10–20 por corrida: reservar 6 h por tarea hasta medir. Una campaña de 160–240 tareas cabe en una tarde si el cluster
da 40 o más tareas concurrentes.
