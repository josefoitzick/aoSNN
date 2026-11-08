# Fase 0/1 — protocolo para congelar el fenotipo y correr NEAT clásico en los 4 robots (2026-11-07)

Decisiones del autor (7 nov): cuatro entornos ordenados por complejidad del cuerpo (doble péndulo → Hopper → Walker2d → Ant),
**mismos recursos y misma ventana en los cuatro**; normalización en todos; la ganancia puede ser por robot (calibración del
sensor) y se afina sobre NEAT clásico, nunca sobre el AOS. Si los robots comparten ventana y el péndulo no, el péndulo se descarta
(o queda como apéndice). Primero cerrar NEAT clásico; AOS después.

## Las tres palancas, en una frase cada una
- **Normalización** (`--obs-norm F --obs-norm-k 2`): por sensor, z = (x − media)/(2·sd), recorte a ±1, antes de la ganancia. Medida con
  episodios reales y congelada (como Salimans et al. 2017; Isaac Gym usa estadísticas en marcha y las congela al desplegar). Importa
  más en SNN que en ANN: una entrada bajo el umbral de corriente (~4) es un sensor apagado.
- **Ganancia** (`--i-max`): corriente que inyecta una desviación típica. Baja = red sorda; alta = saturación (techo). Depende del número
  de entradas (Ant 13 tolera 20, Hopper 5 tolera 120), por eso es por robot.
- **Ventana** (`--window`, `--max-spikes` escalado a 200 Hz): tiempo interno de la SNN por decisión = costo y resolución de la acción.
  Con entradas normalizadas, ventanas cortas rinden igual o mejor (Hopper 25 ms > 100 ms).

## Orden de la fase 0 (sondas static, 10 semillas, 150 gens; péndulo 300)
1. **Ventana común** (`runs_cluster/W_*` en xi): la más corta que conserve ≥ 90 % de la curva reservada a g100 (g300 péndulo) en los cuatro.
   Lecturas 7 nov: Hopper 50 ms 120 %, 25 ms 131 %; Walker 50 ms 99 %, 25 ms 92 %; péndulo sin normalizar falla bajo 200 (76 % / 57 %),
   normalizado g60 a 100 ms = techo (40 s); Ant pendiente a g100. Candidata: **50 ms**.
2. **Ganancia a la ventana común**: confirmar la candidata (Hopper 120, Walker 60, Ant 20, péndulo 20/40 normalizado) con dos vecinos;
   medir de paso una ganancia común (20) en Hopper y Walker: si cuesta < ~15 %, uniforme.
3. **Normalización de punto fijo**: remedir con los 10 campeones del paso 2 (`--eval-genome --dump-obs`, 30 episodios c/u); si ninguna sd
   cambia > 25 % (ni media > 0.5 sd) se congela la actual; si no, adoptar la nueva y repetir el paso 2 sólo para ese robot. **Máximo una
   repetición.** Nunca calibrar con campeones del AOS. Variante "pura" (pendiente de decidir): v0 desde la población inicial aleatoria
   (requiere flag nuevo `--calib-obs`).
4. **Preregistro**: tabla por robot (ventana, ganancia, archivo de calibración e historial, presupuesto) y campaña static 40 semillas
   (600 gens robots, 1500 péndulo) con `--keep-checkpoints`; mismas semillas para los brazos AOS posteriores.

## Fase 1 (NEAT clásico, 40 semillas, 4 robots): tres brazos estáticos
`static` (tasas clásicas), `uniform` (1/11), `static_optuna` (tasas fijas optimizadas con Optuna sobre NEAT clásico en el péndulo, una
sola configuración para los cuatro). Son los dos casos del profesor + referencia. Fase 2: AOS partiendo de cada prior, comparado contra
el estático de su prior. Riesgo anotado: el MW multiplicativo se queda cerca del prior cuando el crédito no distingue operadores
(MuJoCo perturb_w fijo en 0.5; en dpole lo recorta a 0.12) → sonda barata `mw_rank_lin_uni` en el péndulo antes de la fase 2 (¿sale de 1/11?).

## Literatura para la sección de fenotipo
Engstrom et al. 2020 (Implementation Matters), Huang et al. 2022 (37 details of PPO), Salimans et al. 2017 (ES, normalización fija),
Such et al. 2017 (Deep GA), Tang/Kumar/Michmizos CoRL 2020 (PopSAN: SNN en Hopper/Walker/Ant/Cheetah, codificación por población =
trabajo futuro), Bohte et al. 2002, Izhikevich 2003; legged_gym (escalas fijas por magnitud).

## Giro 2026-11-07 18:00 — ventana = periodo de control de la librería (tiempo real); se elige el LECTOR, no la ventana
Decisión del autor: no buscar "la mejor ventana"; la red corre en tiempo real (1 ms de red por 1 ms de robot, mismo cómputo neuronal
por segundo de mundo en los 4) y el robot lee la salida cada periodo de control de Gymnasium: Hopper/Walker2d 8 ms, Ant/doble péndulo 50 ms.
Lo que debe ser único en los 4 es el lector (decodificador) y su tau. Criterio: UN lector = el de mejor suma normalizada en los 4 robots.
Flag nuevo `--decode-tau T` (traza con tau fijo, normalizada por 200 Hz·tau; 0 = histórico tau = ventana). Sonda en mullo (todo el
servidor, 180 corridas, `scripts_decode_probe.sh`, `runs_cluster/D_<robot>_<lector>/`): count / trace τ50 / membrane / latency × 4 robots
(+ trace τ20/τ100 en Hopper), static, 10 semillas, 150 gens (péndulo 300), normalizado, ganancias vigentes (idp 20, hopper 120, walker 60,
ant 20). Las sondas de ventana de xi (W_*) quedan como ablación "acelerada". Taxonomía de lectores para el paper: conteo (Adrian), latencia
(Thorpe), rank-order, vector de población (Georgopoulos), tren filtrado / integrador con fuga (Gerstner; SuperSpike, LSNN, Lava), membrana
no pulsante (PopSAN).

## 2026-11-07 20:28 — full decoder × gain grid on xi (`scripts_xi_grid.sh`)

The D_* probe on mullo compared decoders at the gain tuned *with count*: a conditional comparison, biased toward count
(membrane is the most gain-sensitive reader). Author's decision: cancel everything on xi and run the full grid, same gains
in all four robots, every decoder. Design: static, 10 seeds, window = library control period, current normalization files,
4 decoders (count, trace τ = 20 ms, membrane, latency) × 5 gains (10, 20, 40, 80, 160) × 4 robots = 80 cells, 800 runs.
Layout `runs_cluster/G_<robot>_<decoder>_g<gain>/<env>/static/s<seed>`. Ant split over the GPU partition (gains 10/20/40)
and batch (80/160) so the whole grid finishes in ~13–15 h instead of Ant trailing for days.

Decision rule: per robot, each decoder's best held-out value over its gains (g100 for robots, g300 for the pendulum; exam as
secondary); normalize per robot by the best decoder; average across the four; single decoder = highest average. The gain of
the winning decoder per robot becomes the fixed gain of step 3 (so steps 2 and 3 are merged). Grid rather than Bayesian
search because the space is small and discrete and the paper wants the whole response surface; Optuna is reserved for the
11 continuous operator rates of the `static_optuna` arm.

Note on levers: gain and normalization are nearly the same knob — input current = i_max · (x − mean)/(k·sd) clipped to ±1;
k sets how many sd saturate, i_max the current at saturation. The gain ladder is therefore also the input-scale ladder.

D_* partial results (mullo, gain as before): pendulum count 31.0 s, trace τ50 23.8, membrane 20.5, latency 1.1 (g300);
Hopper count 7.2 m, latency 5.9, trace τ20 5.9, τ50 3.7, τ100 2.2, membrane 1.7 (still); Walker trace τ50 8.2, count 7.0,
latency 4.4, membrane 1.6 (still). Ant cells killed at g125 (resumable).

## 2026-11-07 21:40 — full observation in all four robots; encoder fixed by design

Reviewer argument: with IDP and Ant fully observed and Hopper/Walker2d position-only, the "AOS vs robot complexity" trend is
confounded with observability. Author's decision: library observation in all four (comparable to RL baselines and Gymnasium
thresholds; a real robot has velocity estimates). Ant stays at 27 (no contact forces, library constructor flag; declared).
The -P runs become the hidden-velocity variant (secondary analysis).

Consequence: Hopper and Walker grid arrays cancelled and relaunched on `mjhopper_h0` / `mjwalker_h0` after a v0 calibration
with a uniform recipe (`scripts_xi_calib.sh`): unnormalized static probe, 10 seeds, 100 gens, real-time window, previous gain
→ `--eval-genome --dump-obs`, 30 new episodes per champion → column-wise sum → `data/obsnorm/<env>.txt`. Step 4 (fixed point)
recalibrates with the champions of the final configuration.

Encoder: constant input current proportional to the normalized sensor value, held for the window (zero-order hold, as a real
sensor sample; the most direct sensor→SNN interface in neuromorphic hardware, bias/current inputs). Two input neurons per
variable (sign split). Its single parameter is the gain, swept in the grid. Population (Gaussian receptive field) coding
(Bohte 2002; PopSAN) is declared future work, not tested: it would change the input-layer size per robot and confound
"robot complexity" with input dimensionality.

## 2026-11-08 00:40 — G2: encoder × decoder × gain grid, 20 seeds (preregistration)

Author away ~5 days (Sun–Thu); xi runs one large grid so the phenotype decision is made with data, not by design.
Encoders implemented today (`--encoder current|poisson|population`, `--pop-n 5`; recorded in config.txt; `current` is
bit-identical to the historical behaviour):
- **current**: constant current ∝ clipped normalized value, held for the window; 2 neurons/variable (sign split).
- **poisson**: each ms the input neuron is forced to spike (v set to the 30 mV threshold before integration) with probability
  |z| · i_max/100 (gain 20 → 200 Hz max, capped at 1 spike/ms); sign split; RNG reseeded with a fixed constant at every
  `reset()` → frozen noise realization per episode, runs reproducible (verified: identical gen.csv and champion across runs/threads).
- **population**: pop_n = 5 neurons per variable, Gaussian receptive fields with centres at −1, −0.5, 0, 0.5, 1 and σ = 0.5,
  current i_max · exp(−(z − c)²/2σ²). Input layer = 5 × obs_dim (Hopper 55, Ant 135). PopSAN-style; the gain here scales the
  peak current.
Gain mapping across encoders: "gain 20" is the nominal strength in all three (20 of current / 200 Hz / 20 peak current).

Grid (`scripts_xi_grid2.sh`): 3 encoders × 4 decoders (count, trace τ 20 ms, membrane, latency) × 9 gains (10, 14, 20, 28,
40, 57, 80, 113, 160; ×√2) × 4 robots (full observation, library window) × 20 seeds = 8640 runs; the `current` cells reuse
the G folders of 7 Nov (seeds 1–10 at gains 10/20/40/80/160 already done). Estimated 19 000–22 000 CPU-h ≈ 4–4.5 days on
224 cores; Ant (≈ 80 % of the cost) is split by gain between the GPU partition (gains 10–40) and batch (57–160).

**Decision rule, fixed before the data:** per robot and per (encoder, decoder) cell, take the best gain by the held-out
curve (probe_gen_best at g100 for robots, g300 for the pendulum; exam of 100 episodes as secondary check). Normalize per
robot by the best cell of that robot; average over the four robots; the single encoder and single decoder for the thesis are
the pair with the highest average; the gain of each robot is the gain of that pair's best cell in that robot. Ties (< 3 %)
go to the simpler mechanism (current over poisson/population; count over the rest). Membrane and latency failures are
reported as such. Then step 4 (fixed-point normalization) with the chosen configuration.
