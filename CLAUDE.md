# AOS_RL — tesis: selección adaptativa de operadores (AOS) para NEAT sobre SNN de Izhikevich

Este archivo es el punto de entrada para cualquier sesión nueva de Claude Code (por ejemplo en el cluster).
Las sesiones y la memoria automática de Claude NO viajan con el repo: todo el estado del proyecto está aquí,
en `docs/notes/` (notas por tema, en inglés, formato memoria) y en `neat-snn/README.md` (diseño y resultados, en español).
Leer, en este orden: este archivo → `docs/notes/pause-2026-11-01-night.md` (último estado) → `neat-snn/README.md`.

## Qué es el proyecto

- Objetivo: demostrar una **mejora medible y grande** de NEAT con AOS frente a NEAT base, evolucionando redes de
  neuronas de Izhikevich (sinapsis de conductancia, decodificación por tasa en ventanas de 50 ms) en tareas de control.
- La tesis necesita **3 entornos**. Criterio del autor: un entorno cuenta sólo si la ganancia es grande en unidades de la
  tarea (pasos, cartas), no sólo p < 0.05. Preferir entornos de librería (POPGym, rl-tools, bsuite) a entornos propios.
- `snn-simulator/`: simulador SNN del colega (C++17), usado sólo como fenotipo. Cambios nuestros: peso por sinapsis en
  `Synapse`, `getNeuronMut()`, test de regresión. Un test preexistente del colega falla (ISI de FS, calibración).
- `neat-snn/`: nuestra capa NEAT + AOS en C++17 (CMake propio; Box2D 2.3 de pybox2d compilado dentro para `lunar`). 11 operadores, un operador por hijo, selectores
  `static | uniform | pm | ap | ucb | mw | mwctx`. Receta ganadora **`mw_rank_lin` = `--selector mw --credit rank --lineage 3`**.

## Estado (2026-11-01)

| entorno | efecto AOS sin estado (`mw_rank_lin` vs `static`, 40 semillas, 600 gens) | veredicto |
|---|---|---|
| `dpole_nv` (doble péndulo sin velocidades) | 197 → 311 pasos (+58 %), p = 0.002, A12 0.70; **a 1500 gens (Campaña C) 272 → 437 (+61 %), p = 0.0009, A12 0.72, 2 semillas AOS tocan el tope 1000**; la brecha sigue creciendo | **efecto grande**; entorno 1 (`docs/notes/campaign-c-long-runs.md`) |
| `popgym_npcp1_l1000` (NoisyPositionOnlyCartPole σ 0.1, tope 1000; Campaña A, 1500 gens) | 289 → 360 pasos (+24 %), p = 0.001, A12 0.72, 30/40; brecha crece −4 → +70 entre gens 50 y 1500 | **efecto grande**; entorno 2 (`docs/notes/campaign-a-npcp-long.md`). Con tope 200 era +10 pasos: el techo aplastaba la cola |
| `popgym_npcp2_l1000` (σ 0.2) | 178 → 205 (+15 %), p < 0.001, A12 0.73, 33/40; brecha creciente | confirmación secundaria (misma dirección, tarea más lenta) |
| `popgym_rp4` (RepeatPrevious k = 4) | −0.100 → −0.068 (+0.8 cartas de 47), p = 0.008, A12 0.67 a 600 gens; **a 1500 gens la brecha se cierra: −0.025 → −0.009 (+0.4 cartas), A12 0.55, p = 0.45** (Campaña C) | pequeño y **transitorio** (aceleración temprana, misma asíntota); caso de contraste |
| `popgym_vocp_l2000` / `_l5000` (VelocityOnlyCartPole; 40 semillas, 600 gens, 2026-11-01) | **el AOS pierde**: 1407 → 1208 (−14 %, A12 0.38, p 0.07) y 1923 → 1582 (−18 %, A12 0.37, p 0.04) | **resultado negativo con signo invertido** (`docs/notes/vocp-and-tuned-control.md`); acota la afirmación |
| `popgym_npcp1_l1000` control `static_tuned` (tasas fijas = política media del MW; 40 semillas, 1500 gens) | tuned 339 vs static 289 (+50, A12 0.67, p 0.01); mw 359 vs tuned +20 (A12 0.56, p 0.38, n.s.) | en npcp ~70 % de la ganancia es "afinado automático de tasas"; la adaptación temporal suma +20 no significativo (distinto de dpole_nv) |
| `lunar_wind` (viento de la librería; 40 semillas, 600 gens, resembrado) | **empate** (40 pares: examen 25 vs 20, A12 0.47, p 0.70; aterrizajes 24 vs 23 %; entrenamiento 202 vs 198); campeones AOS 25 % más pequeños (p < 0.001) | LunarLander cerrado (`docs/notes/campaign-d-lunar.md`): observación completa → empate aunque haya cola pesada |
| `mjidp_p` / `mjidp` (MuJoCo InvertedDoublePendulum-v5 sólo posiciones / completo; Campaña E, 40 semillas, 5000 gens, `--max-hidden 512`) | `mjidp_p`: **empate tirando a negativo** (1587 → 1446, −9 %, A12 0.42, p 0.20; examen A12 0.38); `mjidp`: **ventaja transitoria** (+38 % a g1500, A12 0.66, p 0.01 → +17 % a g5000, A12 0.58, p 0.23); el AOS hace redes +50–64 % más grandes sin retorno | **descartado como tercer entorno** (`docs/notes/campaign-e-mjidp.md`); segundo caso de contraste junto a rp4 |
| todo lo demás (rl-tools pendulum/acrobot/memory*, cartpole_su, dpole con velocidades, pole2 ≠ 0.05, rp5/6/8, npcp_med, npcp_l1000 n = 10, bsuite, tmaze) | empate o trivial | descartado |

- Control "estático afinado" (Exp. 3b): tasas fijas iguales a la política aprendida NO reproducen la ganancia → la ventaja es
  **adaptación temporal**. El diagnóstico de "relevo de ranking" (`neat-snn/analysis/rankdiag.py`) predice dónde gana el AOS.
- **AOS con estado (Exp. 4, `mwctx`, contexto = rango de fitness del padre)**: aprende la política esperada (recorta `perturb_w`
  para padres élite) pero **no supera a `mw_rank_lin`**; en dpole_nv es peor (240 vs 311 pasos). Resultado negativo documentado.
  Hipótesis: fragmentar la evidencia en contextos pierde la adaptación temporal; el crédito por rango es poblacional y sesga el
  contexto élite; la selección ya explota la señal por individuo. Segunda vuelta propuesta: estado = fase de la búsqueda,
  MW global + ajuste pequeño por contexto. Debe compararse contra `mw_rank_lin`, no contra `static`.
- Encuadre vigente de la tesis (2026-10-31 noche): **dos entornos con ganancia grande y persistente** (dpole_nv +61 % a 1500 gens,
  npcp σ 0.1 tope 1000 +24 % y creciendo) + **rp4 como análisis de convergencia** (misma asíntota, 2.5× más rápido a −0.1).
  LunarLander completo y con viento = empate (Campaña D), vocp = pierde; MuJoCo (Campaña E, sin techo) = empate en `mjidp_p` y ventaja transitoria en `mjidp`: **descartado**; no hay candidato vigente a
  tercer entorno grande (queda Campaña F en xi, y como opción no portada Hopper-P / Walker2d-P). AOS con estado como sección de resultado negativo.

## Agenda pendiente (en orden)

Plan detallado de campañas (A: npcp horizonte largo, B: AOS con estado vuelta 2, C: corridas largas), criterios de éxito,
reparto por cluster y escenarios de cierre: **`docs/plan-campanas.md`**.

**2026-11-02 09:42 (mullo)**: F1 en xi 65/80 (faltan 15 AOS, las lentas = fitness alto; 25 pares provisionales +35 %, A12 0.59, sesgado a la
baja). Perfil afinado tras MuJoCo (`campaign-e-mjidp.md`): además de estado oculto + supervivencia + progreso lento, hace falta que la
fitness NO sea memorizable (1 estado fijo → memorización) y que la caída sea lenta frente a la ventana de 50 ms. **Sonda lanzada 09:42
(tmux `mjidp_reseed`, `runs_cluster/mjidp_reseed/`)**: `mjidp_p` y `mjidp` static, 20 semillas, 1500 gens, `--episodes 4 --reseed
--test-episodes 100 --max-hidden 512`, 12×4 hebras. Si hay progreso lento y cola pesada → comparación de 40 pares esta noche; si no →
Hopper-P (MuJoCo, por portar) como última apuesta, y respaldo: terna = 2 grandes + rp4 convergencia + lunar/MuJoCo como contrastes.

**2026-11-02 09:30 (mullo)**: Campaña E (sin techo) terminada 03:47, 160/160 (`docs/notes/campaign-e-mjidp.md`): `mjidp_p` empate/negativo
(A12 0.42–0.47 en todos los presupuestos), `mjidp` transitorio (+325 a g1500 con A12 0.66 p 0.01, +221 a g5000 n.s.). Mismo cuadro que
con techo: el techo no creó ni ocultó nada aquí, sólo duplicó el tamaño de las redes. **MuJoCo descartado.** CSV exportado. Pendiente:
traer el CSV de F1 desde xi (comandos en `docs/cluster.md`).

**2026-11-01 19:00 (mullo) — HALLAZGO (`docs/notes/hidden-cap.md`)**: el tope `max_hidden = 64` muerde en las corridas largas: en
dpole_nv/npcp a 1500 gens las poblaciones AOS llegan al tope hacia la gen 1100–1300 (25/40 y 21/40 campeones en el tope; static 8/40 y
4/40); en mjidp (Campaña E) ambos brazos están en el tope casi siempre (AOS ~g1300, static ~g2400). No desperdicia hijos (se reintenta
otro operador) pero congela la topología: los resultados a > 1000 gens son "con techo de 64 ocultas". Nuevo flag `--max-hidden`
(default 64 para reproducir lo histórico; `config.txt` ahora lo registra). **Hecho 19:37–19:45**: Campaña E relanzada en mullo con `--max-hidden 512` (tmux `mjidp_h512`, `runs_cluster/mjidp_h512/`, fin ~00:30;
la corrida con techo quedó en `runs_cluster/mjidp/`, 109/160, como registro) y Campaña F relanzada en xi con `--max-hidden 512`
(`runs_cluster/long10k_dpole` y `long10k_npcp`, 24 simultáneas en los nodos GPU, `config.txt` verificado). Resultado provisional de E (19 pares, tope 64): `mjidp_p` empate (A12 0.46–0.57),
`mjidp` AOS +22 % (A12 0.62–0.65, p 0.15–0.24): lo contrario de la predicción; esperar los 40 pares.

**2026-11-01 15:45 (mullo)**: `lunar_wind` empate (40 pares a las 16:30, A12 0.47; nota en `campaign-d-lunar.md`). Perfil del entorno que paga
(`docs/notes/mjidp-port.md`, "Why"): estado oculto difícil + fitness de supervivencia sin tope cercano + progreso estático lento.
**MuJoCo InvertedDoublePendulum-v5 portado** (`mjidp`, `mjidp_p`; `external/mujoco` no versionado, lo baja `scripts_cluster_setup.sh`),
validado 12/12 episodios bit a bit. Sonda static larga (20 semillas, 3000 gens, ambos) terminada 16:40 → `runs_cluster/mjidp_static3k/`, CSV exportado (996 corridas).
**Campaña E lanzada en mullo 16:43 (tmux `mjidp_e`, 24×4 hebras, fin ~19:15; en xi los dos nodos `batch` están drenados por
"Prolog error" desde el 30/31-10 y el autor prefiere no usar la partición GPU)**: `OUT=runs_cluster/mjidp`, mismo diseño que para xi: `OUT=runs_cluster/mjidp ENVS="mjidp_p mjidp" CONDS="static mw_rank_lin" NSEEDS=40 GENS=5000 MAXCONC=64`
(160 corridas, xi = 2 nodos × 128 núcleos, protocolo dpole_nv + `--test-episodes 100`). Predicción preregistrada: `mjidp_p` gana (A12 ≥ 0.65, p < 0.01, brecha
creciente), `mjidp` empata. Comandos en `docs/cluster.md`.

**2026-11-01 12:10 (mullo)**: Campaña D cerrada: **lunar = empate en todo** (40 pares; `docs/notes/campaign-d-lunar.md`). Sondas
POMDP (`docs/notes/pomdp-family.md`): `lunar_p` nadie aprende (−6 de entrenamiento, 1 % aterrizajes); `lunar_v` aprende con poca
dispersión (cv 0.10); `pendulum_p`/`_np` progreso lento con redes de 9 neuronas y recompensa moldeada → empates predichos; la
máscara -P sola NO basta: hacen falta estimador grande + fitness de supervivencia con cola pesada + progreso no nulo.
**`lunar_wind` (static, 20 semillas): cola pesada (cv 0.52, 1…202) y progreso sostenido → candidato a comparación de 40 semillas**
(60 corridas, ~50 min c/u), pendiente de aprobación del autor.

**2026-11-01 08:40 (mullo)**: lectura del patrón (`docs/notes/pomdp-family.md`, por escribir con los resultados): el AOS gana en los
entornos "-P" (inferir velocidades exige un estimador recurrente grande: campeones de 50–57 ocultas, el AOS +15–65 % conexiones),
pierde en "-V" (integrar es fácil, redes de 13 ocultas) y empata con observación completa (lunar, pendulum_sb). Es la familia
POMDP de Ni et al. 2022 (pomdp-baselines) y de POPGym. **Nuevos entornos**: `lunar_p`, `lunar_v` (máscaras de Ni et al.: índices
0,1,4,6,7 y 2,3,5,6,7), `pendulum_p`, `pendulum_np` (POPGym PositionOnlyPendulum / Noisy σ 0.1; física rl-tools = Pendulum-v1).
**Sondas lanzadas 08:40 en tmux `pomdp`**: static, 20 semillas, 600 gens, protocolo resembrado, `runs_cluster/pomdp/`. Regla:
comparar a 40 semillas sólo donde haya cola pesada y progreso sostenido; predicción preregistrada: lunar_p y pendulum_(n)p ganan,
lunar_v empata o pierde.

**2026-11-01 07:30 (mullo)**: noche analizada (`docs/notes/vocp-and-tuned-control.md`): vocp el AOS pierde; npcp control afinado
recupera 50 de 70 pasos; **lunar (Campaña D) empate** (34 pares: test 215 vs 219, aterrizajes 80 vs 81 %, misma velocidad; la SNN
resuelve la tarea en ~400 gens, sin cola pesada). Sonda lanzada 07:30 en tmux `lunar_wind`: `lunar_wind` static, 20 semillas,
600 gens, protocolo resembrado (`--episodes 8 --reseed --test-episodes 100`), para ver si con viento hay progreso lento y cola pesada.

**Cierre 2026-10-31 23:15**: corriendo de noche en mullo (tmux) `lunar` (Campaña D, 80 corridas, fin ~07:00), `vocp` (comparación
vocp_l2000 a 40 semillas, fin ~02:00), `vocp5000` (encadenada: tope 5000 cuando acabe vocp), `npcp_tuned` (control `static_tuned`
de npcp1_l1000 con la política media del MW, fin ~05:00). Lista de la mañana en `docs/notes/pause-2026-10-31-night.md`.

**Estado en mullo al 2026-10-31 18:20** (detalle en `docs/notes/round4-survival.md` y `docs/cluster.md`; todo sin commit, en staging):
- Corriendo en tmux: `npcp_long` = Campaña A (240 corridas, 236 listas a las 20:20); `long` = Campaña C (160 corridas, 97 listas);
  `round5` = sondeo `static` de `popgym_vocp_l2000` y `popgym_bandit` (20 semillas, 16 listas); **`lunar` = Campaña D lanzada
  en mullo a las 20:22** (decisión del autor: hay hueco; 80 corridas, JOBS=32×4 hebras, `--episodes 8 --reseed --test-episodes 100`,
  1000 gens; `generalization.txt` por corrida). Los scripts SLURM quedan para el cluster 2 (segunda tanda e16, static_tuned). Avance: contar `best_genome.txt`
  en `neat-snn/runs_cluster/<campaña>/`. Subir concurrencia de round5 editando `neat-snn/logs/jobs_round5` (GNU parallel lo relee).
- Hecho hoy: dpole_nv validado contra NEAT 1.2.1 (física idéntica); `pendulum_sb` (rl-tools, fitness supervivencia) empate predicho
  y confirmado a 40 semillas; `cartpole_sb` descartado; ronda 4b (variantes de dpole_nv) matada por desviarse del foco.
- **Foco acordado con el autor**: definir los entornos de la terna con entornos de LIBRERÍA; variantes propias sólo como ablación.
- Al terminar A y C: `~/neat-venv/bin/python analysis/export_results.py runs_cluster results_cluster` y copiar a
  `results/best_ever_by_run_mullo.csv`; análisis pareado (40 semillas: Mann-Whitney, A12, brecha en pasos, brecha por gens).
- **Campaña A TERMINADA (20:37, 240/240, 40 pares; `docs/notes/campaign-a-npcp-long.md`)**: `popgym_npcp1_l1000` static 289 vs mw 360 pasos
  (+70, +24 %), Mann-Whitney p = 0.0009, A12 0.72, 30/40, brecha −4/+17/+29/+40/+56/+70 en gens 50/150/300/600/1000/1500, cola sólo
  en AOS (4 semillas > 500, máx 578 vs 404) → **cumple todos los criterios preregistrados: segundo entorno de efecto grande**.
  `npcp2_l1000` (σ 0.2) 178 vs 205 (+15 %), p = 0.0004, A12 0.73, 33/40, también creciente: confirmación secundaria. `npcp1_l2000`
  = l1000 (nadie pasa de 1000 pasos de media): reportar uno solo. CSV ya exportado (510 corridas). Terna: dpole_nv + npcp1_l1000 + rp4.
- **Campaña C TERMINADA (22:19, 160/160, 40 pares, 1500 gens; `docs/notes/campaign-c-long-runs.md`)**: `dpole_nv` static 272 vs mw 437
  (+165, +61 %), p = 0.0009, A12 0.72, 29/40; brecha +4/+42/+114/+135/+165 en gens 50/300/600/1000/1500 (sigue abriéndose, ya lineal);
  2 semillas AOS tocan el tope 1000, ninguna estática (máx 768); a g600 reproduce EXACTAMENTE el Exp. 3 del PC (197/311).
  `popgym_rp4`: la brecha **se cierra**: +0.047 (A12 0.78, g50) → +0.032 (0.67, g600) → +0.016 (A12 0.55, p 0.45, g1500): el efecto
  en rp4 es de **velocidad**, no de asíntota; reportar siempre la brecha a dos presupuestos. Figura `neat-snn/results/figs/gap_vs_gens.png`
  (`analysis/long_curves.py`, curvas por gen de dpole_nv / npcp1_l1000 / rp4). CSV exportado (552 corridas).
- **Mecanismo releído (19:10, `docs/notes/round4-survival.md`)**: `perturb_w` (90 % de los pesos, σ 2) deja al hijo en ~50 % del
  fitness del padre pero da los saltos más grandes; el MW lo recorta de 0.5 a 0.12–0.24 de media y lo sube a ráfagas (el líder
  cambia ~330 veces en 1500 gens). El diagnóstico "relevo de ranking" (P(mejorar|op), ventanas de 150 gens) mira la señal y
  la escala equivocadas: hay que rediseñarlo con crédito por rango. En pendulum_sb (empate) el MW no se aleja de la estática.
- **LunarLander portado y validado (19:20–19:50)**: entornos `lunar` y `lunar_wind` (opción `enable_wind` de la librería), Box2D 2.3
  de pybox2d, 19/20 episodios idénticos a Gymnasium (`docs/notes/lunar-port.md`). Nuevo `--eval-genome` (generalización a
  episodios no vistos). **Hallazgo**: con 4 episodios fijos la tarea se satura en 40–80 gens y los genomas memorizan los terrenos
  → Campaña D con 8 episodios nuevos por generación (sondas: 16 fijos o 8 resembrados generalizan a ~60 % de aterrizajes;
  viento demasiado difícil, reserva). Detalle: `docs/notes/lunar-protocol.md`. Scripts SLURM listos: `scripts_cluster_setup.sh`,
  `scripts_slurm_campaign.sh`.

1. Mudanza al cluster (ver `docs/cluster.md`). Completar baselines de `popgym_npcp` (static 39/40, mw_rank_lin 10/40):
   relanzar `neat-snn/scripts_exp4.sh` o su equivalente en el cluster.
   - 2026-10-31, **mullo**: repo en `~/aoSNN`; compilado y smoke OK. mullo no tiene colas (servidor único 288 núcleos,
     compartido): ver `docs/cluster.md`. Script listo `neat-snn/scripts_npcp_long.sh` (tmux + GNU parallel), **sin lanzar**
     hasta aprobación del autor.
2. ~~Campaña `popgym_npcp` horizonte largo~~ **hecha 2026-10-31 en mullo** (`docs/notes/campaign-a-npcp-long.md`): `popgym_npcp1_l1000` +24 %,
   A12 0.72, p = 0.001, brecha creciente → segundo entorno de efecto grande. Pendiente: control `static_tuned` (ítem 3) y figuras.
3. **Campaña D en el cluster 2 (SLURM, 128 hebras)**: `lunar --episodes 8 --reseed --test-episodes 100`, static vs mw_rank_lin,
   40 semillas, 1000 gens (protocolo en `docs/notes/lunar-protocol.md`; plan en `docs/plan-campanas.md`; comandos en `docs/cluster.md`).
   El autor clona el repo allí y lanza `scripts_cluster_setup.sh` + `scripts_slurm_campaign.sh`. Segunda tanda: 16 episodios fijos.
   Después, en ese cluster: control `static_tuned` de npcp σ 0.2 (`--probs` con la política media del MW).
4. Rediseñar el diagnóstico con crédito por rango (sólo análisis sobre corridas static existentes) y validarlo en los 4 entornos
   (dpole_nv y npcp ganan; pendulum_sb y memory empatan).
5. AOS con estado, vuelta 2 (bandido jerárquico; rasgo de estado = fase de búsqueda).
6. ~~Validar `dpole_nv` contra el código original de Stanley~~ **hecho 2026-10-31**: física idéntica hasta redondeo
   (`neat-snn/tests/validate_dpole_vs_stanley.cpp`, `docs/notes/dpole-validation.md`); desviaciones de protocolo documentadas
   (estado inicial aleatorizado, fitness = pasos en vez de Gruau). Corrida larga de rp4 hecha (Campaña C, `docs/notes/campaign-c-long-runs.md`).

## Cómo compilar y correr

```bash
# Linux (WSL Ubuntu 24.04 probado: g++ 13, cmake 3.28). Dependencias: CLI11 (header-only), rl-tools (header-only), OpenMP.
git clone --depth 1 https://github.com/rl-tools/rl-tools snn-simulator/external/rl-tools   # no se versiona (7.7 MB)
git clone --depth 1 https://github.com/pybox2d/pybox2d neat-snn/external/pybox2d            # Box2D 2.3 para `lunar`, no se versiona (4 MB)
curl -sSL https://github.com/google-deepmind/mujoco/releases/download/3.17.0/mujoco-3.17.0-linux-x86_64.tar.gz | tar xz -C neat-snn/external && mv neat-snn/external/mujoco-3.17.0 neat-snn/external/mujoco   # MuJoCo 3.17 para `mjidp*`, no se versiona (95 MB)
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
