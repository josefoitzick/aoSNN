# Clusters

## mullo (DIINF) — relevado el 2026-10-31

**No es un cluster con colas: es un único servidor compartido.** No hay SLURM/PBS/HTCondor (`sbatch`, `srun`, `qsub`
no existen) ni sistema de módulos (`module` no existe). Las corridas se lanzan directamente, dentro de `tmux`.

| dato | valor |
|---|---|
| host | `mullo`, Ubuntu 24.04.4 LTS, kernel 6.8 |
| CPU | 2 x AMD EPYC 9825 (144 núcleos c/u) = **288 núcleos físicos / 576 hilos**, 2 nodos NUMA |
| RAM | **754 GB** |
| gestor de colas | **ninguno** (usar `tmux` + GNU `parallel`, instalado en `/usr/bin/parallel`) |
| límite de tiempo por tarea | **ninguno** (`ulimit -t unlimited`; sin cuota de CPU/memoria en el cgroup del usuario) |
| compilador | g++ 13.3.0 y cmake 3.28.3 del sistema (sin `module load`) |
| dependencias del sistema | CLI11 2.4.1 (`libcli11-dev`, no hace falta instalarlo en `~/.local`), OpenMP (libgomp/libomp) |
| internet | sí (git clone de GitHub funciona; `ping` bloqueado) |
| disco | `$HOME` en `/` (3.6 TB, 3.1 TB libres, compartido); sin `$SCRATCH` ni comando `quota` |
| Python | miniconda en `~/miniconda3` sin pandas; para análisis: `~/neat-venv` (venv con `analysis/requirements.txt`) |
| repo | `~/aoSNN` (no `~/AOS_RL`) |

**Convivencia**: la máquina es compartida. El 2026-10-31 otro usuario tenía ~288 procesos Python de un hilo
(load average ≈ 288, es decir, la mitad de los hilos). Lanzar con `nice -n 10` y no pasar de ~160–200 hilos propios
sin consultar `uptime`/`htop` antes. El script de campaña lo deja configurable (`JOBS` x `THREADS`).

### Puesta en marcha (hecho el 2026-10-31)

```bash
cd ~/aoSNN
git clone --depth 1 https://github.com/rl-tools/rl-tools snn-simulator/external/rl-tools
git clone --depth 1 https://github.com/pybox2d/pybox2d neat-snn/external/pybox2d      # Box2D 2.3 para `lunar` (2026-10-31)
curl -sSL https://github.com/google-deepmind/mujoco/releases/download/3.17.0/mujoco-3.17.0-linux-x86_64.tar.gz | tar xz -C neat-snn/external && mv neat-snn/external/mujoco-3.17.0 neat-snn/external/mujoco   # MuJoCo para `mjidp*` (2026-11-01)
cd neat-snn && cmake -S . -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j32
python3 -m venv ~/neat-venv && ~/neat-venv/bin/pip install -r analysis/requirements.txt
```

Smoke test (5 gens, pob. 150, `mw_rank_lin`, 4 hilos): `dpole_nv`, `popgym_npcp --episodes 8`, `popgym_rp4 --episodes 8`
(encuentra `data/popgym/`), `popgym_npcp1_l1000` y `popgym_npcp1_l2000 --episodes 4`: todos OK.

### Lanzar una campaña (Campaña A de `docs/plan-campanas.md`)

```bash
cd ~/aoSNN/neat-snn
DRY=1 bash scripts_npcp_long.sh                       # lista lo pendiente sin correr nada
tmux new -s npcp_long 'bash scripts_npcp_long.sh 2>&1 | tee logs/npcp_long.log'
# desacoplar: Ctrl-b d ; volver: tmux attach -t npcp_long
# avance: ls runs_cluster/npcp_long/*/*/s*/best_genome.txt | wc -l
```
Relanzar el mismo comando reanuda (salta corridas con `best_genome.txt`). Ajustes: `JOBS=48 THREADS=4 bash ...`.
Al terminar: `~/neat-venv/bin/python analysis/export_results.py runs_cluster results_cluster` y versionar el CSV
(copiarlo a `results/` con otro nombre o fusionarlo; `runs_cluster/` y `results_cluster/` no se versionan).

### Estimación de costo (medida en mullo)

Corrida de medición `popgym_npcp1_l2000 --episodes 4`, pob. 150, `mw_rank_lin`, 4 hilos: **300 gens en 2 min 57 s**
(≈ 0.6 s/gen con fitness medio ≈ 120 pasos; mejor 239), RSS 4.6 MB, ~3 MB de salida. El costo por generación escala con la
duración media de los episodios: si la población llega a ~1000 pasos de media, ~5 s/gen. Estimación por corrida de 1500 gens:
**0.5–2 h** (l2000 más cara que l1000). Campaña A completa (240 corridas, `JOBS=40`): 6 tandas, **~6–12 h** de pared;
disco total < 10 GB; RAM despreciable.

## Cluster 2 (SLURM, 128 hebras) — sólo ejecución, el desarrollo se hace en mullo/PC

Scripts listos en `neat-snn/` (2026-10-31): `scripts_cluster_setup.sh` (dependencias + compilación + validación de lunar +
humo), `scripts_slurm_campaign.sh` (enumera corridas pendientes, saltando las terminadas, y envía UN job array) y
`scripts_slurm_job.sh` (elemento del array). Salida `runs_cluster/<campaña>/<env>/<cond>/s<seed>/`, igual que en mullo.

```bash
git clone https://github.com/josefoitzick/aoSNN ~/aoSNN && cd ~/aoSNN/neat-snn
bash scripts_cluster_setup.sh                 # MODULES="gcc/13 cmake" bash ... si el cluster usa módulos
DRY=1 bash scripts_slurm_campaign.sh          # lista las 80 corridas de la Campaña D (lunar)
# Campaña E (MuJoCo doble péndulo sin velocidades, 2026-11-01; GENS según la sonda de mullo, ver docs/notes/mjidp-port.md):
OUT=runs_cluster/mjidp ENVS="mjidp_p mjidp" CONDS="static mw_rank_lin" NSEEDS=40 GENS=5000 MAXCONC=64 bash scripts_slurm_campaign.sh   # xi: 2 nodos x 128 núcleos, partición batch sin límite
bash scripts_slurm_campaign.sh                # PARTITION=xxx MAXCONC=32 TIME=12:00:00 SBATCH_EXTRA="--account=yyy" si hace falta
squeue -u $USER ; ls runs_cluster/lunar/*/*/s*/best_genome.txt | wc -l
# al terminar: ~/neat-venv/bin/python analysis/export_results.py runs_cluster results_cluster  (o python3 con pandas)
```
Relanzar `scripts_slurm_campaign.sh` reanuda (sólo envía lo que no tiene `best_genome.txt`). **Estado xi 2026-11-01**: instalado, compilado y validado (MuJoCo bit a bit, humo OK); los dos nodos `batch` (xicpu02/03) drenados
por "Prolog error" desde 2026-10-30/31 → avisar al administrador; los nodos GPU (xigpu01/02, 48 núcleos c/u) estaban libres pero el
autor prefiere no usarlos. Diagnóstico: `sinfo -N -o "%N %P %T %C %E" ; sinfo -R`. xi tiene 2 nodos de 128 núcleos (partición `batch`, sin límite de tiempo, g++ 11.4, cmake 3.22, sin módulos; CLI11 se instala en
`~/.local`): con 4 hebras por corrida, `MAXCONC=64`; 160 corridas = 3 tandas. Datos a relevar la primera vez: partición por defecto, límite de tiempo, módulos
(`module avail gcc cmake`), si los nodos tienen internet (si no, clonar las dependencias en el login: el setup lo hace ahí).

## Plantilla genérica SLURM (referencia; los scripts de arriba la reemplazan)

```bash
#!/bin/bash
#SBATCH --job-name=neat_aos
#SBATCH --array=0-239            # 3 entornos x 2 condiciones x 40 semillas
#SBATCH --cpus-per-task=4
#SBATCH --time=12:00:00
#SBATCH --output=logs/%A_%a.out
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}
cd $ROOT
ENVS=(popgym_npcp1_l1000 popgym_npcp1_l2000 popgym_npcp2_l1000)
CONDS=("static|--selector static" "mw_rank_lin|--selector mw --credit rank --lineage 3")
NSEEDS=40
i=$SLURM_ARRAY_TASK_ID
seed=$(( i % NSEEDS + 1 ))
c=$(( (i / NSEEDS) % ${#CONDS[@]} ))
e=$(( i / (NSEEDS * ${#CONDS[@]}) ))
name=${CONDS[$c]%%|*}
flags=${CONDS[$c]#*|}
env=${ENVS[$e]}
out=runs_cluster/npcp_long/$env/$name/s$seed
[ -f $out/best_genome.txt ] && exit 0
./build/neat_snn --env $env --episodes 4 $flags --seed $seed --pop 150 --gens 1500 \
  --threads $SLURM_CPUS_PER_TASK --out $out --quiet
```
Datos a relevar en ese cluster: gestor de colas, núcleos y RAM por nodo, límite de tiempo, módulos de gcc/cmake
(`module avail gcc cmake`), internet desde los nodos de cómputo, cuota en `$HOME`/`$SCRATCH`. Claude corre en el login
y sólo lanza con `sbatch`.

**Reproducibilidad entre máquinas (2026-11-02):** la misma semilla NO da la misma trayectoria en mullo y en xi (compilador/libstdc++
distintos → punto flotante y consumo del RNG distintos): a g600 sólo 1/40 corridas static y 0/39 AOS de dpole_nv coinciden entre la
Campaña C (mullo) y F1 (xi). Dentro de una máquina sí es determinista (techo 64 vs 128: bit a bit hasta que el techo muerde). Por tanto,
campañas en máquinas distintas son réplicas independientes, no la misma corrida; comparar siempre dentro de la misma máquina y
reportar la brecha con IC bootstrap (`docs/notes/campaign-f-long10k.md`).

## xi desde el 24 dic 2026: cola propia sobre SLURM (todo el trabajo corre aquí)

mullo quedó vacío esa noche por pedido del autor y no se usa hasta que lo diga. xi tampoco tiene internet: se opera por `ssh xi` desde el notebook y los archivos van con `scp`.

- **Cola:** `neat-snn/scripts_xi_cola.py`. Lee `logs/cola/*.txt` (una orden por línea; el orden alfabético es la prioridad) y manda a la partición `batch` sólo lo que cabe. Un archivo se agrega con `RUN=cola PRIO=<prioridad> bash scripts_ciclo.sh data/ciclo/<prueba>.txt`.
  - Avance: `python3 scripts_xi_cola.py --ver`.
  - Relanzarla: `tmux new-session -d -s COLA "python3 scripts_xi_cola.py >> logs/cola/cola.out 2>&1"`. Cerrarla no mata las corridas en curso.
  - Hebras por corrida: `echo 4 > logs/cola/hebras_max`. Tope de hebras nuestras: `echo 200 > logs/tope_hebras`.
- **Dar paso a algo urgente que entrena por tandas:** `neat-snn/scripts_xi_paso.py`. La cola no interrumpe corridas, así que una tanda nueva puede quedar horas esperando hebras. Este programa mira cada 2 minutos y, si lo urgente no cabe, pone en pausa las corridas menos avanzadas de las pruebas que se le nombren; siguen donde iban cuando hay lugar. El 25 de diciembre a las 23:55 quedó en la sesión `PASO`: `tmux new-session -d -s PASO "python3 scripts_xi_paso.py 14y7w0aa1 SANAA_walker,P10ref_walker,SANAA_idp P10rlqn_walker"`. Registro: `logs/cola/paso.out`. Con `--mira` sólo dice lo que haría. Se cierra solo cuando termina la última prueba que se le nombra.
- **Entrenamientos del Q-learning** (una sesión de tmux cada uno; si se relanzan siguen donde iban): desde el 25 de diciembre sólo queda `RL` = `bash scripts_rl_pasos.sh qn:hopper qn:walker`; las de rescate (`RESCATE_h`, `RESCATE_w`, `VEZ2`) se cerraron ese día. Avance: `tail logs/rl/*.out`.
- **Capacidad:** 256 hebras en dos nodos (`xicpu02` y `xicpu03`), sin límite de tiempo. No se usa la partición GPU. En el nodo de login no se corre nada pesado: hasta los ensayos van por SLURM.
- **Velocidad (medida el 24 dic 2026, 22:50): los dos nodos trabajan a 1.5 GHz y pueden llegar a 2.6, y hasta 3.6 en ráfagas.** Están en modo de ahorro (`/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor` dice `powersave` en las 128 CPU de cada nodo). Las mismas corridas de Hopper rinden por hebra unas 3.4 veces menos que en mullo; las ramas de rescate, 1.8 a 2 veces menos. Sólo lo puede cambiar el administrador (`cpupower frequency-set -g performance` en `xicpu02` y `xicpu03`); no cambia ningún resultado y todo avanzaría cerca del doble de rápido.
- **Cambiar el orden de algo que ya está en la cola:** `python3 scripts_xi_prioridad.py <archivo de logs/cola> <prioridad nueva>` mueve lo que todavía no parte. Con `--solo <texto>` mueve sólo las corridas cuya carpeta trae ese texto; con `--para` detiene además las que corren, que siguen donde iban. El archivo viejo queda con las líneas en blanco: no borrarlo, porque es la marca con que los entrenamientos saben que ya mandaron eso.
- **Trampas:** `scancel -n` no acepta una lista de nombres: hay que cancelar por número de trabajo. La carpeta personal está en un disco de red lento, así que copiar miles de archivos chicos demora (unos 25 a 50 por segundo). Más de unas 10 conexiones `ssh` a la vez y rechaza las demás. No tiene `scipy` ni `sklearn`. Los resultados no son idénticos a los de mullo corrida por corrida: los brazos que se comparan entre sí van en la misma máquina.
- **Binarios:** `build/neat_snn_R13`, `R14`, `R16` y `R17`, compilados ahí mismo (fuentes en `~/aoSNN_r13src`, `r14src`, `r16src`, `r17src`; no borrar). R16 y R17 dan los mismos números que R13 con las opciones viejas, en los tres robots (`results/motor_rapido/prueba_xi_R1*.log`, «VALIDADO»).
