# AOS_RL — tesis: selección adaptativa de operadores (AOS) para NEAT sobre SNN de Izhikevich

Este archivo es el punto de entrada para cualquier sesión nueva de Claude Code (por ejemplo en el cluster).
Las sesiones y la memoria automática de Claude NO viajan con el repo: todo el estado del proyecto está aquí,
en `docs/notes/` (notas por tema, en inglés, formato memoria) y en `neat-snn/README.md` (diseño y resultados, en español).
Leer, en este orden: este archivo → `docs/notes/pause-2026-10-31.md` (último estado) → `neat-snn/README.md`.

## Qué es el proyecto

- Objetivo: demostrar una **mejora medible y grande** de NEAT con AOS frente a NEAT base, evolucionando redes de
  neuronas de Izhikevich (sinapsis de conductancia, decodificación por tasa en ventanas de 50 ms) en tareas de control.
- La tesis necesita **3 entornos**. Criterio del autor: un entorno cuenta sólo si la ganancia es grande en unidades de la
  tarea (pasos, cartas), no sólo p < 0.05. Preferir entornos de librería (POPGym, rl-tools, bsuite) a entornos propios.
- `snn-simulator/`: simulador SNN del colega (C++17), usado sólo como fenotipo. Cambios nuestros: peso por sinapsis en
  `Synapse`, `getNeuronMut()`, test de regresión. Un test preexistente del colega falla (ISI de FS, calibración).
- `neat-snn/`: nuestra capa NEAT + AOS en C++17 (CMake propio). 11 operadores, un operador por hijo, selectores
  `static | uniform | pm | ap | ucb | mw | mwctx`. Receta ganadora **`mw_rank_lin` = `--selector mw --credit rank --lineage 3`**.

## Estado (2026-10-31)

| entorno | efecto AOS sin estado (`mw_rank_lin` vs `static`, 40 semillas, 600 gens) | veredicto |
|---|---|---|
| `dpole_nv` (doble péndulo sin velocidades) | 197 → 311 pasos (+58 %), p = 0.002, A12 0.70; la brecha acelera con las gens | **efecto grande**; entorno 1 |
| `popgym_npcp` (NoisyPositionOnlyCartPole σ 0.1, tope 200) | 162 → 170 pasos, A12 0.64–0.72 (n = 10–23) | pequeño; **pendiente** horizonte largo (tope 1000–2000, 1000–1500 gens) |
| `popgym_rp4` (RepeatPrevious k = 4) | −0.100 → −0.068 (+0.8 cartas de 47), p = 0.008, A12 0.67 | pequeño pero sólido; caso de contraste |
| todo lo demás (rl-tools pendulum/acrobot/memory*, cartpole_su, dpole con velocidades, pole2 ≠ 0.05, rp5/6/8, npcp_med, npcp_l1000 n = 10, bsuite, tmaze) | empate o trivial | descartado |

- Control "estático afinado" (Exp. 3b): tasas fijas iguales a la política aprendida NO reproducen la ganancia → la ventaja es
  **adaptación temporal**. El diagnóstico de "relevo de ranking" (`neat-snn/analysis/rankdiag.py`) predice dónde gana el AOS.
- **AOS con estado (Exp. 4, `mwctx`, contexto = rango de fitness del padre)**: aprende la política esperada (recorta `perturb_w`
  para padres élite) pero **no supera a `mw_rank_lin`**; en dpole_nv es peor (240 vs 311 pasos). Resultado negativo documentado.
  Hipótesis: fragmentar la evidencia en contextos pierde la adaptación temporal; el crédito por rango es poblacional y sesga el
  contexto élite; la selección ya explota la señal por individuo. Segunda vuelta propuesta: estado = fase de la búsqueda,
  MW global + ajuste pequeño por contexto. Debe compararse contra `mw_rank_lin`, no contra `static`.
- Encuadre vigente de la tesis: 3 entornos que cubren el espectro grande / por confirmar / pequeño, explicados por el
  diagnóstico; AOS con estado como sección de resultado negativo.

## Agenda pendiente (en orden)

Plan detallado de campañas (A: npcp horizonte largo, B: AOS con estado vuelta 2, C: corridas largas), criterios de éxito,
reparto por cluster y escenarios de cierre: **`docs/plan-campanas.md`**.

1. Mudanza al cluster (ver `docs/cluster.md`). Completar baselines de `popgym_npcp` (static 39/40, mw_rank_lin 10/40):
   relanzar `neat-snn/scripts_exp4.sh` o su equivalente en el cluster.
   - 2026-10-31, **mullo**: repo en `~/aoSNN`; compilado y smoke OK. mullo no tiene colas (servidor único 288 núcleos,
     compartido): ver `docs/cluster.md`. Script listo `neat-snn/scripts_npcp_long.sh` (tmux + GNU parallel), **sin lanzar**
     hasta aprobación del autor.
2. Campaña `popgym_npcp` horizonte largo: `popgym_npcp1_l1000`, `popgym_npcp1_l2000`, también σ 0.2 (`npcp2_*`), 40 semillas,
   1000–1500 gens, `static` vs `mw_rank_lin`, `--episodes 4`. Es el experimento que puede dar el segundo entorno de efecto grande.
3. AOS con estado, vuelta 2 (bandido jerárquico; rasgo de estado = fase de búsqueda).
4. Pendiente antiguo: validar `dpole_nv` paso a paso contra el código original de Stanley; corrida larga (1500 gens) de rp4.

## Cómo compilar y correr

```bash
# Linux (WSL Ubuntu 24.04 probado: g++ 13, cmake 3.28). Dependencias: CLI11 (header-only), rl-tools (header-only), OpenMP.
git clone --depth 1 https://github.com/rl-tools/rl-tools snn-simulator/external/rl-tools   # no se versiona (7.7 MB)
cd neat-snn && cmake -S . -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j16
./build/neat_snn --env dpole_nv --pop 150 --gens 600 --seed 1 --selector mw --credit rank --lineage 3 --threads 4 --out runs/x --quiet
./build/neat_snn --help
```
- Sin sudo y sin CLI11 instalado: clonar `https://github.com/CLIUtils/CLI11`, `cmake --install` a `~/.local` y pasar
  `-DCMAKE_PREFIX_PATH=$HOME/.local`. En el WSL de este PC no hay sudo (ver `docs/notes/snn-simulator-build-wsl.md`).
- Python para análisis: `pip install -r neat-snn/analysis/requirements.txt` (pandas, scipy, matplotlib). En WSL: `~/neat-venv`.
- Los entornos POPGym usan bancos de episodios en `neat-snn/data/popgym/*.txt` (versionados). Todo rl-tools vive en un solo
  TU (`src/env_pendulum.cpp`) porque sus headers definen funciones no-inline.

## Reglas de trabajo (acordadas con el autor)

- Comparaciones con presupuesto igualado (misma población y generaciones), semillas pareadas, **≥ 40 semillas** antes de afirmar
  nada: un A12 ≈ 0.68 con 10 semillas resultó ruido dos veces. Reportar Mann-Whitney, A12 de Vargha-Delaney y la **brecha en
  unidades del entorno** (pasos, cartas, %).
- El binario usa OpenMP con todos los hilos por defecto: pasar siempre `--threads k` con k ≈ núcleos / cadenas en paralelo.
- Los scripts de campaña (`neat-snn/scripts_*.sh`) saltan las corridas que ya tienen `best_genome.txt`: relanzar = reanudar.
- `runs/` no se versiona (~9 GB). Tras cada campaña: `python analysis/export_results.py runs results` y versionar
  `neat-snn/results/best_ever_by_run.csv`. Actualizar `neat-snn/README.md` (Resultados) y la nota correspondiente en `docs/notes/`.
- Rutas en los scripts actuales: `/mnt/c/Users/user/Desktop/AOS_RL/neat-snn` (WSL). En el cluster, parametrizar con `$ROOT`.
- Idioma con el autor: español. Las notas técnicas en `docs/notes/` pueden quedar en inglés.

## Protocolo de trabajo en varias máquinas (PC + 2 clusters)

El repositorio es la única fuente de verdad; la memoria automática y las sesiones de Claude Code son locales a cada máquina.
- **Al abrir una sesión**: `git pull --rebase` y arrancar `claude` en la raíz del repo. Leer `docs/notes/pause-*.md` o la nota
  más reciente para saber qué corre en las otras máquinas.
- **Al cerrar una sesión** (el autor dice "cerremos"): (1) exportar resultados si hubo campaña (`analysis/export_results.py`),
  (2) actualizar/crear la nota en `docs/notes/` y la sección Estado/Agenda de este archivo, (3) dejar los cambios preparados con
  `git add -A` y listar qué contienen. **Los commits y los push los hace el autor**, no Claude, salvo que lo pida explícitamente en ese
  momento. Si el push falla por cambios remotos: `git pull --rebase` y volver a pushear.
- Una nota por campaña (`docs/notes/<campaña>.md`) y cada máquina trabaja en campañas distintas: así no hay conflictos de merge.
- En el cluster, Claude corre en el nodo de login y lanza trabajos con `sbatch`; nunca cómputo pesado en el login. Los resultados
  crudos se quedan en `runs_cluster/` del cluster; al repo sólo va el CSV exportado.
