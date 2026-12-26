# neat-snn — NEAT con selección adaptativa de operadores sobre SNN de Izhikevich

Capa evolutiva (NEAT + AOS) construida sobre el núcleo de `../snn-simulator`
(neurona de Izhikevich + red con sinapsis de corriente que decae exponencialmente). El simulador se usa
sólo como **fenotipo**: por cada evaluación se construye una `Network` fresca
desde el genoma; las mutaciones nunca tocan la `Network`.

## Compilar y correr (WSL Ubuntu)

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j16
./build/neat_snn --env dpole_nv --pop 150 --gens 150 --seed 1 --selector static --out runs/mi_corrida
./build/neat_snn --help
```

Requiere `libcli11-dev` (apt), `../snn-simulator/external/rl-tools` (clonado), `external/pybox2d` (Box2D 2.3 para `lunar`) y
`external/mujoco` (tarball oficial `mujoco-3.17.0-linux-x86_64` para `mjidp*`; `scripts_cluster_setup.sh` descarga ambos).

## Diseño

**Genoma** (`genome.hpp`)
- `NeuronGene`: id, rol (in/hid/out), tipo de Izhikevich, `i_offset`, `tau_exc`, `tau_inh`.
- `ConnectionGene`: número de innovación, pre, post, **magnitud ≥ 0**, **polaridad** (exc/inh), habilitada.
  Magnitud y polaridad están separadas a propósito: "cambiar signo" y "perturbar peso" son operadores distintos.
- Innovaciones globales a toda la corrida (`InnovationTracker`).

**Fenotipo / controlador** (`controller.cpp`)
- Observación normalizada a [-1,1]; con `split_inputs` cada observación alimenta dos neuronas
  (parte positiva y negativa) como corriente en [0, `i_max`] mA.
- Por cada paso del entorno se simulan `window_ms` (50 ms, dt = 1 ms) **sin reiniciar la membrana**:
  la red conserva memoria entre pasos (importante en tareas no markovianas).
- Salida: tasa de disparo de cada neurona de salida, `min(1, spikes / max_spikes)`.
  Acciones continuas en push-pull: `a = r0 − r1`.

**Operadores** (`operators.cpp`) — el portafolio del AOS, con las tasas estáticas del baseline:

| id | operador | qué hace | tasa estática |
|---|---|---|---|
| 0 | `perturb_w` | gaussiana sobre el 90 % de las magnitudes | 0.50 |
| 1 | `reassign_w` | una magnitud uniforme nueva | 0.10 |
| 2 | `add_conn` | conexión nueva (pre cualquiera, post no-entrada) | 0.12 |
| 3 | `add_node` | divide una conexión; tipo de neurona aleatorio | 0.05 |
| 4 | `toggle` | habilita/deshabilita una conexión | 0.03 |
| 5 | `flip_polarity` | exc ↔ inh | 0.04 |
| 6 | `neuron_type` | cambia el tipo de Izhikevich de una neurona | 0.05 |
| 7 | `i_offset` | perturba la corriente de offset de una neurona | 0.05 |
| 8 | `tau` | perturba (log-normal) tau_exc o tau_inh de una neurona | 0.03 |
| 9 | `del_conn` | borra una conexión | 0.02 |
| 10 | `del_node` | borra una neurona oculta y sus conexiones | 0.01 |

Las tasas **no están afinadas** a propósito: no existen tasas canónicas para estos operadores en SNN.

**Reproducción** (`population.cpp`): cada hijo = (cruce NEAT con prob. 0.75) + **exactamente un
operador** elegido por el `OperatorSelector`. Esto es la formulación estándar de AOS (un operador por
descendiente) y hace limpia la asignación de crédito. El baseline "NEAT estático" es el selector con la
distribución fija de arriba; `uniform` es la ablación sin información.

**Especiación**: distancia NEAT (excedentes, disjuntos, diferencia de peso normalizada) más un término
SNN (fracción de neuronas comunes con tipo distinto). Umbral dinámico hacia `target_species`.

**Crédito**: tras evaluar, `selector->reward(op, fitness_hijo − fitness_padre_más_apto)`. Las condiciones
iniciales del entorno son fijas durante toda la corrida (flag `--reseed` para cambiarlas por generación):
si no, la diferencia hijo−padre es ruido del entorno y el AOS aprende ruido.

**Selectores AOS** (`selector.cpp`), todos con ventana deslizante de las últimas `--aos-window` recompensas
por operador y crédito = parte positiva de la mejora (Fialho et al.):

| `--selector` | regla | notas |
|---|---|---|
| `static` | distribución fija de la tabla | baseline NEAT |
| `uniform` | 1/K | ablación sin información |
| `pm` | Probability Matching: `p_i = p_min + (1 − K p_min) q_i / Σq` | arranca en la distribución estática (piso ≈ baseline) |
| `ap` | Adaptive Pursuit (Thierens): el mejor persigue `p_max`, el resto `p_min`, tasa `--beta` | ídem |
| `ucb` | UCB con ventana deslizante, exploración `--ucb-c`; las selecciones pendientes de la generación cuentan en el término de exploración | determinista salvo empates |
| `mw` | pesos multiplicativos sobre el prior estático: `p_i ∝ static_i · exp(eta · z_i)`, `z_i` = calidad estandarizada entre operadores | sin información es **exactamente** el baseline; **receta ganadora `mw_rank_lin` = `--selector mw --credit rank --lineage 3`** |
| `mwctx` | **AOS con estado** (bandido contextual): un `mw` independiente por contexto; contexto = cubeta del rango de fitness del padre, cortes `--ctx q1,q2,...` (p.ej. `--ctx 0.5,0.9` → <p50, p50–p90, top 10 %) | cada contexto arranca en el prior estático; escribe `ctx_probs.csv`; ver Experimento 4 (no supera a `mw`) |

Crédito (`--credit`): `raw` = parte positiva de hijo − padre; `rank` = rango normalizado en [0,1] de hijo − padre
entre los hijos de la generación (libre de escala, robusto a valores extremos). `--credit-nox`: sólo los hijos
nacidos sin cruce dan crédito (el 75 % de los hijos nace de cruce y ese efecto contamina la atribución al operador).

Modificadores ortogonales:
- `--extreme`: la calidad `q_i` es el máximo de la ventana en vez de la media (premia operadores raros pero grandes).
- `--lineage K --gamma g`: crédito diferido. Una mejora del hijo acredita además `g^k · Δ` al operador que creó a su
  ancestro de hace `k ≤ K` generaciones (traza de elegibilidad sobre el árbol genealógico). Es la respuesta al
  hallazgo del Experimento 0: los operadores estructurales pagan tarde.

## Resultados hasta ahora

**Campaña G, MuJoCo `mjidp_p` a ventana 100 ms (mullo, 2026-11-02; `docs/notes/campaign-g-mjidp-w100.md`)**: InvertedDoublePendulum-v5
sólo posiciones, 4 estados iniciales nuevos por generación, `--window 100 --max-spikes 20 --max-hidden 512`, 40 semillas pareadas, 1500
gens: static 522 vs AOS 646 (**+24 %, A12 0.77, p < 0.0001**, 31/40), brecha creciente desde g150, generalización a estados nuevos +14 %
(A12 0.73, p 0.0004). **Tercer entorno de efecto grande, de librería y sin tocar la física.** Mecanismo distinto a dpole_nv/npcp: el AOS
gana podando (campeones de 16 neuronas y 16 conexiones frente a 48 y 117). La ventana se eligió sobre la línea base estática
(`docs/notes/phenotype-window.md`: a 50 ms el mismo entorno empata; 100 ms baja la media estática pero destapa la cola entre semillas).

**Campaña E, MuJoCo InvertedDoublePendulum-v5 (mullo, 2026-11-01/02; `docs/notes/campaign-e-mjidp.md`)**: `mjidp_p` (sólo posiciones) y
`mjidp` (observación completa), 40 semillas pareadas, 5000 gens, `--max-hidden 512`. `mjidp_p`: **empate tirando a negativo** (1587 vs 1446,
A12 0.42, p 0.20; en examen A12 0.38). `mjidp`: **ventaja transitoria** del AOS (+38 % a g1500, A12 0.66, p 0.01; +17 % a g5000, A12 0.58,
p 0.23). En los dos el AOS construye redes 50–64 % más grandes sin retorno en fitness. Nadie pasa de ~170 pasos en pie de 1000.
**MuJoCo descartado como tercer entorno**; segundo caso de contraste junto a rp4. Hallazgo colateral (`docs/notes/hidden-cap.md`): el
tope `max_hidden = 64` muerde en todas las corridas largas (nuevo flag `--max-hidden`; las campañas a > 1000 gens deben declararlo).

**Campaña D, LunarLander (mullo, 2026-11-01; `docs/notes/campaign-d-lunar.md`)**: `lunar` con 8 episodios nuevos por generación y
examen de 100 episodios, 40 semillas pareadas, 1000 gens: **empate** en todas las medidas (examen 213 vs 217, aterrizajes 79 vs 81 %,
entrenamiento 263 vs 264, misma velocidad de convergencia; A12 0.50–0.57). Ambos resuelven la tarea en ~400 gens sin cola pesada.
Sondas static de la familia -P/-V (`docs/notes/pomdp-family.md`): `lunar_p` demasiado difícil (nadie aprende), `lunar_v` y los
péndulos sin velocidad con poca dispersión (empates predichos). **`lunar_wind` a 40 semillas (600 gens, 16:30): también empate**
(examen 25 vs 20, A12 0.47, p 0.70; aterrizajes 24 vs 23 %); el AOS sólo deja campeones 25 % más pequeños. LunarLander cerrado:
con observación completa no hay ganancia aunque haya cola pesada. Sucesor: MuJoCo `mjidp_p` (`docs/notes/mjidp-port.md`, Campaña E en xi).

**Noche 2026-10-31 → 2026-11-01 (mullo; `docs/notes/vocp-and-tuned-control.md`)**: `popgym_vocp` (VelocityOnlyCartPole) a 40
semillas y 600 gens: **el AOS pierde** (tope 2000: 1407 → 1208 pasos, −14 %, A12 0.38, p 0.07; tope 5000: 1923 → 1582, −18 %,
A12 0.37, p 0.04): primer entorno con signo invertido; hipótesis: el crédito por rango premia operadores estructurales y
engorda redes que aquí no lo necesitan. Control `static_tuned` en `popgym_npcp1_l1000` (1500 gens): tasas fijas iguales a la
política media del MW dan 339 vs 289 de static (+50, A12 0.67, p 0.01); el MW suma +20 sobre ellas (A12 0.56, p 0.38, n.s.):
en npcp la mayor parte de la ganancia es afinado automático de tasas, a diferencia de dpole_nv (Exp. 3b).

**Campaña A (mullo, 2026-10-31; `docs/notes/campaign-a-npcp-long.md`)**: `popgym_npcp1_l1000` (σ 0.1, tope 1000), 1500 gens,
40 semillas pareadas: static 289 ± 54 vs mw_rank_lin 360 ± 96 pasos (**+70, +24 %**), A12 0.72, Mann-Whitney p = 0.0009,
AOS mejor en 30/40; la brecha crece linealmente (+17 a g150 → +70 a g1500). σ 0.2: 178 → 205 (+15 %), A12 0.73, p = 0.0004.
Con el tope 200 de la librería el mismo entorno daba sólo +8 pasos: el tope ocultaba el efecto. **Segundo entorno confirmado.**

**Campaña C, corridas largas (mullo, 2026-10-31; `docs/notes/campaign-c-long-runs.md`, figura `results/figs/gap_vs_gens.png`,
script `analysis/long_curves.py`)**: `dpole_nv` y `popgym_rp4` a **1500 gens**, 40 semillas pareadas. `dpole_nv`: static 272 vs
mw_rank_lin 437 pasos (**+165, +61 %**), p = 0.0009, A12 0.72, 29/40; la brecha sigue abriéndose (+4 / +42 / +114 / +135 / +165 en
gens 50/300/600/1000/1500), 2 semillas AOS alcanzan el tope de 1000 pasos y ninguna estática (máx 768); a 600 gens reproduce
exactamente el Exp. 3 del PC (197 / 311). `popgym_rp4`: la brecha **se cierra** con el presupuesto: +0.047 (≈ 1.1 cartas, A12 0.78)
a g50, +0.032 (0.8 cartas, A12 0.67, p 0.008) a g600, **+0.016 (0.4 cartas, A12 0.55, p 0.45) a g1500**. En rp4 el AOS acelera la
búsqueda pero la asíntota es la misma: efecto **transitorio**, a reportar con su curso temporal. Espectro de la terna: dos efectos
crecientes (dpole_nv, npcp largo) y uno transitorio (rp4).

- **Experimento 0** (`runs/exp0b`): la utilidad de los operadores es no estacionaria (perturbar pesos domina
  las primeras 40 generaciones del doble péndulo y luego se desploma), `perturb_w` es de alta varianza, y el
  crédito diferido reordena a los operadores. Justifica el AOS.
- **Experimento 1** (`runs/exp1`, 150 gens, crédito `raw`, ventana 50): **ningún AOS supera a `static`**.
  Diagnóstico (`analysis/exp1_diag.py`): PM/AP aplanan la distribución hacia uniforme porque las calidades
  medias son casi iguales (señal débil: 2–4 % de hijos mejoran), y eso duplica el tamaño de las redes;
  UCB converge a ~50 % `perturb_w`, es decir redescubre el baseline y empata. De ahí `mw`, `rank`, `--credit-nox`
  y ventana 300 (Experimento 2).
- **Experimento 2** (`runs/exp2`, 300 gens, 11 condiciones × 20 semillas): en **dpole_nv**, `mw_rank_lin`
  (pesos multiplicativos + crédito por rango + linaje 3) obtiene media 224.6 / mediana 190.5 frente a 164.9 / 146
  de `static` (p = 0.051, A12 = 0.68); sigue a `static` hasta ~gen 150 y después diverge hacia arriba, bajando
  `perturb_w` de 0.45 a 0.23 y subiendo `add_conn`, `reassign_w` e `i_offset` (coincide con el perfil del Exp 0).
  Sin linaje, `mw_rank` infla las redes (46 neuronas) y no mejora; `ucb_rank` es el peor (p = 0.001).
  En **pendulum** todas las condiciones empatan (ninguna p < 0.25): el entorno no discrimina entre selectores.
  Se confirma con el Experimento 3.
- **Experimento 3** (`runs/exp3`, dpole_nv, 600 gens, 40 semillas nuevas, 7 condiciones): **`mw_rank_lin` supera a
  `static`: media 311.1 / mediana 254.5 frente a 197.4 / 179 (Mann-Whitney p = 0.002, A12 = 0.70)**. Es la única
  condición significativa. Las curvas van juntas hasta ~gen 150 y luego divergen y la brecha crece hasta el final
  (gen 300: 195 vs 153; gen 600: 311 vs 197), es decir, la ventaja es de fase tardía y no se satura a 600 gens.
  6 de 40 semillas pasan de 500 pasos (ninguna en `static`). Las variantes vecinas van en la misma dirección sin
  llegar a significancia (`mw_rank_lin_x25` 259.8, A12 0.59; `mw_rank_lin5` 226.0, A12 0.59); `mw_raw_lin`
  (crédito raw) no mejora (172.2, A12 0.40): el crédito por rango es necesario. Política aprendida: `perturb_w`
  0.50 → 0.21, `add_conn` 0.12 → 0.17, `reassign_w` 0.10 → 0.15, `i_offset` 0.05 → 0.09. Las redes son algo más
  grandes que en `static` (37 vs 32 neuronas) pero mucho menores que `uniform` (57), que no mejora.
  Gráficos: `runs/exp3/plots/convergence_dpole_nv.png`, `runs/exp3/plots/boxplot_dpole_nv.png`,
  `runs/exp3/dpole_nv/mw_rank_lin/probs.png`.
- **Experimento 3b, control "estático afinado"** (`scripts_exp3b.sh`, flag `--probs`): NEAT con tasas fijas iguales a la
  política aprendida por `mw_rank_lin` (promedio de la corrida, `static_tuned`, y promedio de gens 300–600, `static_late`),
  40 semillas, 600 gens. `static_tuned` 206.1 / 177 y `static_late` 227.3 / 190.5: ninguno se separa de `static`
  (p = 0.91 y 0.38) y ambos quedan por debajo del AOS (AOS vs `static_tuned` p = 0.004, A12 = 0.69; vs `static_late`
  p = 0.031, A12 = 0.64). Con las mismas tasas fijas desde el inicio las redes se inflan (44 y 40 neuronas vs 37 del AOS).
  Conclusión: **la ventaja viene de adaptar las tasas en el tiempo, no de haber encontrado mejores tasas fijas.**

- **Sondeo de entornos** (`runs/screen`, `scripts_screen*.sh`, `analysis/screen_analysis.py runs/screen`; `static` vs `mw_rank_lin`,
  600 gens, semillas pareadas). Descartados por **empate**: `dpole` (A12 0.46), `dpole_nv_gen` (0.33), `acrobot`, `acrobot_nv`,
  `cartpole_su`, `cartpole_su_nv` (fitness con forma: meseta en gen 150 y sd entre semillas 1.6–4.5, todos caen al mismo atractor),
  `pendulum`, rl-tools `memory` (−20.0 vs −20.8, 0.46) y `memory_long` (−72.0 vs −71.6, 0.49), `popgym_rp8` (0.53). Descartados por
  **triviales**: `cartpole_nv` (resuelto antes de gen 50). Barrido del poste corto (`--pole2`): 0.1 empata (n = 40, A12 0.50);
  0.03 y 0.075 daban A12 0.69/0.68 con n = 10 pero **no replican** con n = 40 (0.48 y 0.53): el efecto en dpole_nv está en el
  poste canónico de 0.05 y nunca hay que creer un A12 ≈ 0.68 con 10 semillas.
- **POPGym RepeatPrevious k = 4** (`popgym_rp4`, 40 semillas pareadas, 600 gens, 8 episodios): **`mw_rank_lin` supera a `static`:
  media −0.068 / mediana −0.073 frente a −0.100 / −0.112 (p = 0.008, A12 = 0.67, mejor en 29 de 40 semillas)**. Escala −1..+1,
  azar −0.5; nadie resuelve la tarea (≈ 46 % de aciertos) y la curva de `static` sigue subiendo en gen 600. La ventaja aparece ya
  en gen 150 (−0.124 vs −0.172) y se mantiene. Segundo entorno con mejora y el primero de librería.
- **Diagnóstico de "relevo de ranking"** (P(mejora | operador) por ventanas de 150 gens en las corridas `static`, sólo hijos sin
  cruce): el AOS paga únicamente donde el orden de utilidad de los operadores cambia con el tiempo. En `dpole_nv` `perturb_w` cae
  de 63 a 53 por mil mientras `reassign_w`/`neuron_type`/`i_offset` suben de 43 a 52. En `popgym_rp4` `perturb_w` es el **peor**
  operador útil (≈ 80 por mil, plano) aunque el prior estático le da el 50 %, `i_offset` lidera (≈ 148) y `reassign_w`/`add_node`/
  `del_conn` suben con el tiempo (76→109, 93→124, 67→96); el AOS baja `perturb_w` de 0.45 a 0.09 desde gen 150. En todos los
  entornos empatados (`dpole`, `dpole_nv_gen`, `memory`, `memory_long`, postes 0.03/0.075/0.1) un mismo operador es el mejor en
  todas las ventanas. El selector mueve probabilidades siempre; sólo gana cuando hay otro operador que realmente mejora.
- **Tamaño del efecto en unidades del entorno** (criterio del autor: un entorno "cuenta" sólo si la ganancia es grande en unidades
  de la tarea, no sólo significativa): `dpole_nv` +114 pasos de media (+58 %), mediana 179 → 254; `popgym_rp4` +0.8 cartas de 47
  (≈ 45 % → 47 % de aciertos), pequeño. **Con ese criterio, sólo `dpole_nv` cuenta como efecto grande.**
- **Sondeo ronda 4** (2026-10-31, mullo, `scripts_round4_static.sh`, `docs/notes/round4-survival.md`): hipótesis enunciada antes de correr:
  el AOS sin estado paga con fitness de **supervivencia** sin techo (cola pesada) **y** relevo de ranking. `pendulum_sb` (péndulo de rl-tools,
  fitness = pasos en equilibrio tras subir): fase 1 (`static`, 20 semillas) mostró cola pesadísima (8/20 semillas a 550–800, el resto en
  50–80) pero **sin relevo** (`perturb_w` primero en todas las ventanas) → predicción escrita: empate. Fase 2 (40 semillas pareadas):
  static 367 vs mw_rank_lin 396 pasos, +8 %, **A12 0.52, p = 0.78: empate, predicción cumplida**. Cola pesada es necesaria pero no
  suficiente. `cartpole_sb` descartado (la SNN no sube el poste con ±10 N).
- **Sondeo ronda 3** (2026-10-30, n = 10, 600 gens, `scripts_screen9..12.sh`): POPGym `popgym_npcp` (NoisyPositionOnlyCartPole σ 0.1,
  tope 200) 160.6 → 170.2 pasos (+9.6, A12 0.72, 7/10); `popgym_npcp_med` (σ 0.2) 110 → 116 (0.63); `popgym_rp5` +0.7 cartas (0.65, 8/9);
  `popgym_rp6` +0.8 cartas (0.68, 8/10); `popgym_npcp1_l1000` (tope 1000, 4 episodios) 225 → 246 (+21, A12 0.57, p = 0.62, empate; la
  brecha llega a +34 en gen 150 y luego se encoge); `popgym_npcp2_l1000` 158 → 164 (0.61); `memory_sparse` empate; `bsuite_mem10`,
  `bsuite_mem10b3`, `bsuite_mem30` y `tmaze10/30` **triviales** (ambos selectores llegan al máximo en < 10 gens: la SNN retiene un bit
  con actividad persistente). POPGym `CountRecall` y `Autoencode` no se portaron (salida de 27 clases / recitar 52 cartas no encaja con
  salidas por tasa). Conclusión: el AOS sin estado gana **mucho** sólo en `dpole_nv`; gana **poco pero consistentemente** (A12 0.63–0.72,
  < 1 carta / < 10 pasos) en toda la familia POPGym; empata en el resto.
- **Por qué `dpole_nv` es único**: fitness de supervivencia con tope alto (1000) y cola pesada (sd 180–250 entre semillas; 6/40 semillas
  AOS > 500 pasos), dos habilidades en serie que requieren operadores distintos (relevo de ranking temporal) y búsqueda aún viva a las
  600 gens: la brecha **se acelera** (+5 / +11 / +42 / +79 / +114 pasos en gens 50/150/300/450/600). En `popgym_npcp` el tope 200 aplasta
  la cola (brecha 0 / +5 / +3 / +7 / +10) y en `popgym_rp4` la brecha es constante (≈ 0.03–0.05) desde gen 50.
- **Diagnóstico contextual** (P(mejora | operador, cuantil de fitness del padre), hijos sin cruce de las corridas `static`; script
  `analysis/ctxdiag.py`): en **todos** los entornos `perturb_w` es el mejor operador para padres bajo la mediana y, con mucho, el peor para
  el top 10 % (por mil: `dpole_nv` 155 vs 9, mejor élite `neuron_type` 22 / `add_node` 20; `popgym_rp4` 139 vs 2, `neuron_type` 65;
  `memory` 230 vs 25; `popgym_npcp` 162 vs 8, `i_offset` 45 / `add_node` 39). Tamaño de red y fase importan mucho menos. Motivó el
  Experimento 4.
- **Experimento 4, AOS con estado** (`runs/exp4`, `scripts_exp4.sh`, selector `mwctx`, 40 semillas pareadas, 600 gens): el selector
  **aprende** la política que predijo el diagnóstico (en `dpole_nv`, prob. media de `perturb_w` en gens 300–600: 0.17 para padres < p50,
  0.13 en p50–p90, 0.09 en el top 10 %; `add_conn` 0.17 → 0.22; igual dirección en `popgym_npcp`; en `popgym_rp4` los contextos quedan
  indistinguibles), **pero no mejora el resultado**: `dpole_nv` `mwctx3` 240.0 / 183 frente a 311.1 / 254.5 de `mw_rank_lin` y 197.4 / 179
  de `static` (vs static p = 0.24, A12 0.55; vs mw A12 0.37); `mwctx2` (`--ctx 0.9`) 222.6 / 215.5 (vs static p = 0.024, A12 0.63; vs mw
  A12 0.39). La cola pesada se encoge (media de las 5 mejores semillas: 735 mw, 562 mwctx3, 404 mwctx2). `popgym_rp4`: mwctx3 −0.072 vs
  mw −0.068 (A12 0.47, empate) y vs static p = 0.012, A12 0.65. `popgym_npcp` (baselines parciales, 23 static / 10 mw): 169 vs 162 static
  (A12 0.64) y vs mw A12 0.39. **Resultado negativo**: repartir la evidencia en 3 contextos le quita al bandido la velocidad de adaptación
  temporal (que es donde está la ganancia según el Exp. 3b); el crédito por rango es poblacional, así que en el contexto élite casi
  todos los operadores "fallan"; y la señal por individuo probablemente ya la explota la propia selección (los hijos malos de élite mueren).
  Análisis: `analysis/exp4_analysis.py`.
- **Terna de la tesis (encuadre vigente)**: tres entornos que cubren el espectro del efecto y que el diagnóstico de relevo de ranking
  explica: `dpole_nv` (efecto grande; benchmark canónico de Wieland/Stanley, reimplementado), POPGym `NoisyPositionOnlyCartPole`
  con horizonte largo (`popgym_npcp1_l1000`: **efecto grande confirmado** en la Campaña A, abajo; con tope 200 el techo escondía la cola) y
  POPGym `RepeatPrevious` k = 4 (efecto pequeño y constante; caso de contraste: el operador útil no cambia con el tiempo). Dos
  mecanismos de ganancia: relevo de operadores a mitad de la búsqueda (dpole_nv) y prior estático mal calibrado más deriva de utilidad
  (popgym_rp4). El AOS con estado por rango del padre queda como resultado negativo documentado; la segunda vuelta propuesta usa como
  estado la **fase de la búsqueda** (generaciones sin mejora, diversidad) con un MW global más un ajuste pequeño por contexto.

## Experimento 4 (AOS con estado)

`scripts_exp4.sh`: `mwctx3_rank_lin` = `--selector mwctx --ctx 0.5,0.9 --credit rank --lineage 3` en dpole_nv, popgym_rp4 y
popgym_npcp (`--episodes 8`), más `mwctx2_rank_lin` (`--ctx 0.9`) en dpole_nv; 40 semillas, 600 gens, `--threads 5` por cadena.
Baselines: dpole_nv en `runs/exp3`, popgym_rp4 y popgym_npcp en `runs/screen`. Análisis pareado por semilla y política por
contexto: `python analysis/exp4_analysis.py`. Estado al pausar (2026-10-31): mwctx completo (160/160); baselines de popgym_npcp
incompletos (static 39/40, mw_rank_lin 10/40); relanzar el mismo script retoma lo que falta (salta las corridas con `best_genome.txt`).

## Resultados compactos (viajan en el repo)

`runs/` pesa ~9 GB y no se versiona. `python analysis/export_results.py runs results` genera `results/best_ever_by_run.csv`
(una fila por corrida: campaña, entorno, condición, semilla, `best_ever` final y en gens 50/150/300/450/600, tamaño de la mejor red),
suficiente para rehacer todas las tablas de este README.

## Experimento 3

`scripts_exp3.sh` (`run_exp3.sh` lo lanza en 4 tandas de 10 semillas): dpole_nv, 600 gens, 40 semillas,
condiciones `static`, `static_x25`, `mw_rank_lin`, `mw_rank_lin_x25`, `mw_rank_lin5` (linaje 5, γ 0.7),
`mw_raw_lin`, `uniform`. Análisis con `analysis/exp1_analysis.py runs/exp3` y `analysis/prob_traj.py`.

## Experimento 1

`scripts_exp1.sh` (variables `SEEDS`, `GENS`, `OUT`) corre 11 condiciones × 20 semillas × {dpole_nv, pendulum}
con presupuesto igualado (misma población y generaciones). `analysis/exp1_analysis.py runs/exp1` reporta media,
desviación, mediana, Mann-Whitney U y A12 de Vargha-Delaney contra `static`, más curvas de convergencia y boxplots.

## Reevaluar un genoma guardado

`./build/neat_snn --env lunar --eval-genome runs/.../best_genome.txt --eval-episodes 100` lee el `best_genome.txt` de una
corrida y lo evalúa en episodios NO vistos en la evolución (semillas `--eval-seed`+k): media, mediana, mín/máx y fracción
por encima del umbral "resuelto" del entorno. Sirve para medir generalización frente a la fitness de entrenamiento con
episodios fijos (`src/genome_io.cpp`).

## Salidas por corrida (`--out`)

- `gen.csv`: por generación: mejor, media, mejor histórico, nº especies, umbral, tamaños, spikes, resuelto, tiempo.
- `ops.csv`: por generación y operador: probabilidad, aplicado, mejoró, Δ medio, Δ máx (y lo mismo sólo para hijos sin cruce: `*_nox`).
- `lineage.csv`: una fila por genoma: id, padres, cruce, operador, fitness del padre, fitness, tamaño, spikes, fracción silenciosa,
  contexto (`ctx`, cubeta de rango del padre; 0 si no hay `--ctx`). Es la materia prima del crédito por linaje y del AOS contextual.
- `ctx_probs.csv` (sólo con `mwctx`): por generación y contexto, probabilidad de cada operador.
- `best_genome.txt`, `config.txt`.
- `generalization.txt` (sólo con `--test-episodes N`): el mejor genoma de la corrida evaluado en N episodios con semillas nunca
  usadas en el entrenamiento (media, mediana, mín, máx, fracción ≥ umbral de resuelto). Obligatorio en entornos con condiciones
  aleatorias por episodio (`lunar`, `popgym_npcp*`): con pocos episodios fijos el fitness de entrenamiento puede ser memorización
  (lunar, 4 episodios fijos, semilla 2: 266 en entrenamiento y −42 en 100 episodios nuevos).

## Entornos

| nombre | obs | notas |
|---|---|---|
| `cartpole` | x, ẋ, θ, θ̇ | sólo para depurar: se resuelve en pocas generaciones |
| `cartpole_nv` | x, θ | no markoviano |
| `dpole` | 6 | doble péndulo con velocidades |
| `dpole_nv` | x, θ1, θ2 | **benchmark principal**: no markoviano, NEAT llega con alta varianza. Física validada paso a paso contra NEAT 1.2.1 (idéntica hasta redondeo; `tests/validate_dpole_vs_stanley.cpp`, `docs/notes/dpole-validation.md`); difiere del protocolo original en estado inicial aleatorizado y fitness = pasos (no Gruau) |
| `pendulum` | cos θ, sin θ, θ̇ | swing-up continuo (rl-tools), óptimo ≈ −150..−200 |
| `acrobot` | cos/sin θ1, cos/sin θ2, θ̇1, θ̇2 | swing-up (Sutton & Barto, RK4, dt 0.2, 500 pasos); fitness = altura media de la punta en [0,100] |
| `acrobot_nv` | cos/sin θ1, cos/sin θ2 | ídem sin velocidades (no markoviano) |
| `acrobot_bal`, `acrobot_bal_nv` | ídem | equilibrio invertido (pasos hasta caer); con dt 0.2 cae en 7 pasos, descartado |
| `lunar` | x, y/1.5, ẋ/2, ẏ/2, θ/(π/2), θ̇, 2 contactos de patas (8) | Gymnasium `LunarLander-v3` discreto (Box2D): puerto C++ sobre la misma fuente Box2D 2.3 de pybox2d (`external/pybox2d`, no versionada), validado paso a paso contra la librería (`tests/validate_lunar_vs_gym.cpp`, `docs/notes/lunar-port.md`). 4 acciones = argmax de 4 salidas; fitness = retorno de la librería (aterrizar +100, chocar −100, shaping, combustible), tope 1000. Con 4 episodios fijos se satura en 40–80 gens (≈ 270) y los genomas memorizan los terrenos (1–40 % de aterrizajes en episodios nuevos, `--eval-genome`): usar más episodios. **Campaña D** (cluster SLURM) |
| `lunar_wind` | ídem | `LunarLander-v3` con `enable_wind=True` de la librería (viento lateral 15 + turbulencia 1.5 mientras no toca el suelo): el heurístico de la librería baja de media 232 / 92 % aterrizajes a 100 / 51 %. Validado igual que `lunar` |
| `mjidp` | x, sin θ1, sin θ2, cos θ1, cos θ2, q̇/10 (3), fuerza de restricción/10 (9) | Gymnasium `InvertedDoublePendulum-v5` (MuJoCo 3.17, `external/mujoco` no versionado, XML de la librería en `data/mujoco/`): termina cuando la punta baja de 1 m, tope 1000, acción continua = r0 − r1 (gear 500); fitness = retorno de la librería (≈ 9.36 por paso en pie, máx ≈ 9360, resuelto 9100). Validado bit a bit contra la librería (`tests/validate_mjidp_vs_gym.cpp`, `docs/notes/mjidp-port.md`) |
| `mjidp_p` | x, sin/cos de los dos ángulos (5) | ídem sin velocidades ni fuerza de restricción (máscara -P de Ni et al. 2022): **gemelo de librería de `dpole_nv`**. Protocolo de dpole_nv (1 episodio fijo por semilla) + `--test-episodes 100` |
| `cartpole_su`, `cartpole_su_nv` | cos/sin θ (+ velocidades) | swing-up del carro-péndulo, fitness con forma en [0,100]; fallo sólo por \|x\| > 2.4 |
| `dpole_nv_n<d>`, `dpole_nv_g<F>`, `dpole_nv_a<d>` | x, θ1, θ2 | **ronda 4b**: dpole_nv + segunda habilidad: ruido N(0, d/10) en la observación normalizada (`_n1`, `_n2`), ráfagas de ±F N al carro (P 0.02/paso, 0.2 s; `_g5`), ruido N(0, d/10·10 N) en la acción (`_a1`). Combinables (`dpole_nv_n1_g5`). `dpole_nv` sin sufijo queda bit a bit igual |
| `pendulum_sb` | cos θ, sin θ, θ̇ | **ronda 4**: mismo péndulo de rl-tools con fitness de **supervivencia**: arranca colgando, fitness = pasos con \|θ\| < 12°, termina al caer (> 36°) tras subir; tope `--max-steps` (1000). Dos habilidades en serie (subir, sostener) |
| `cartpole_sb`, `cartpole_sb_nv` | como `cartpole_su` | ídem sobre el carro-péndulo de Wieland; **descartado**: con ±10 N la SNN no llega a subir el poste (ni con `cartpole_su` guiado, meseta ~60/100) → fitness 0 |
| `memory` | 1 (rl-tools) | `rl_tools::rl::environments::Memory`, horizonte 10, 20 pasos, modo COUNT_INPUT; usado directo de la librería |
| `memory_long` | 1 | ídem, 60 pasos |
| `memory_sparse` | 1 | ídem, 40 pasos, probabilidad de entrada 0.2 (`MemParams<10,40,2>`); empate |
| `popgym_rp4`, `popgym_rp5`, `popgym_rp6`, `popgym_rp8` | one-hot de 4 palos | POPGym `RepeatPrevious` k = 4/5/6/8: 64 episodios de 51 cartas volcados de la librería (`tools_popgym_dump*.sh` → `data/popgym/`); recompensa ±1/(52−k) por acierto; k = 4 es el **segundo benchmark** |
| `popgym_pcp`, `popgym_npcp`, `popgym_npcp_med`, `popgym_npcp_hard` | x/4.8, θ/0.4189 (+ ruido N(0,σ) recortado) | POPGym `(Noisy)PositionOnlyCartPole`, σ = 0 / 0.1 / 0.2 / 0.3, física Euler de Gymnasium (dt 0.02, fuerza ±10), tope 200 pasos; fitness = pasos sobrevividos; **tercer benchmark (σ 0.1)** |
| `popgym_vocp`, `popgym_vocp_l<L>` | ẋ/2, θ̇/3 | POPGym `VelocityOnlyCartPole`: misma física, sólo velocidades (hay que integrar); tope 200 de la librería es trivial (resuelto en 30 gens), `_l<L>` tope largo. **Ronda 5** |
| `popgym_bandit` | bit de pago + one-hot de la acción previa (11) | POPGym `MultiarmedBanditEasy` (10 brazos, 200 pasos): probabilidades por episodio volcadas de la librería (`tools_popgym_dump_bandit.py` → `data/popgym/bandit10.txt`), pagos sorteados en C++; retorno en [−1, 1], óptimo ≈ 0.81; explorar y luego explotar. **Ronda 5** |
| `popgym_npcp<s10>_l<L>` | ídem | σ = s10/10, tope L (`max_episode_length` de la librería), p.ej. `popgym_npcp1_l1000` |
| `bsuite_mem<L>[b<B>]` | contexto + bit(s) + reloj | bsuite `MemoryChain` (memory_len L, memory_size B); **trivial** para esta SNN, descartado |
| `tmaze<N>` | 3 (señal, pasillo, bifurcación) | T-maze de Bakker 2002 con pasillo N; **trivial**, descartado |

Flags: `--pole2 h` (semilongitud del poste corto, 0.05 canónico), `--episodes n` (episodios por evaluación, semillas fijas por
generación), `--probs p1,...,p11` (tasas fijas de operador, control "estático afinado"), `--ctx q1,q2,...` (contextos del selector
`mwctx`), `--threads k` (hilos OpenMP; **obligatorio** al correr varias cadenas en paralelo: k ≈ núcleos / cadenas, si no el CPU se
sobresuscribe y cada corrida tarda 4×).

Fitness en la familia cartpole = pasos sobrevividos (`--max-steps`, 1000 por defecto).
Mismas semillas de episodio para todos los genomas de una generación (comparación justa).

## Experimento 0

`scripts_exp0.sh` lanza 5 semillas × {dpole_nv, pendulum} × {static, uniform} × 150 gens.
`analysis/exp0_analysis.py runs/exp0` produce curvas de fitness, perfil de utilidad por operador
en el tiempo, ranking por ventana (no estacionariedad) y crédito inmediato vs diferido a 5 generaciones.
