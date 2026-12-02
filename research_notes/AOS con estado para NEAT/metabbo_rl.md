# MetaBBO con aprendizaje por refuerzo para el control de operadores y parámetros en algoritmos evolutivos

Alcance: métodos MetaBBO-RL (y vecinos: neuroevolución, aprendizaje supervisado) que deciden operadores, estrategias o parámetros dentro de un algoritmo evolutivo, y si alguno sirve para la tesis (AOS en NEAT sobre SNN de Izhikevich; 11 operadores, un operador por hijo; corridas de 3 a 25 h; unas 10 semillas por brazo; genealogía completa de unas 90 corridas con operadores sorteados a 1/11).
Revisado el 2026-11-27. Los números vienen de los artículos originales (HTML de arXiv o ar5iv) salvo que se indique otra cosa.

## Q1. Los métodos principales: qué deciden, con qué estado y recompensa, cómo se entrenan y contra qué se compararon

### Takeaway
Los métodos de referencia (DE-DDQN, LDE, RL-DAS, GLEET, SYMBOL, ConfigX, LES/LGA) se entrenan todos fuera de línea sobre miles de corridas baratas de funciones sintéticas (BBOB/CEC, 10–30 D, 10^4 evaluaciones o menos), y deciden por individuo o cada pocos miles de evaluaciones. Cuando se comparan con AOS adaptativo sin estado o con DE adaptativo fuerte (jDE, MadDE, SHADE), la ventaja es chica o no significativa. Las victorias grandes que reportan son contra los algoritmos base estáticos.

### Cited Findings

**Survey (marco general)**
- Ma, Guo, Gong, Zhang, Tan, "Toward Automated Algorithm Design: A Survey and Practical Guide to Meta-Black-Box-Optimization", arXiv 2411.00625 (nov. 2024), IEEE TEVC 2025. Organiza MetaBBO en cuatro tareas: selección de algoritmo, configuración, manipulación de soluciones y generación de algoritmos. Cubre cuatro formas de entrenamiento: supervisado, RL, neuroevolución y aprendizaje en contexto. Señala como decisiones de diseño clave la arquitectura de la red, la extracción de rasgos de estado, la distribución de problemas de entrenamiento y el meta-objetivo. Lista viva: github.com/MetaEvo/Awesome-MetaBBO — [arXiv 2411.00625](https://arxiv.org/html/2411.00625v3)

**MetaBox (NeurIPS 2023, Datasets and Benchmarks, oral)**
- Ma, Guo, Chen, Li, Peng, Gong, Y. Ma, Cao, "MetaBox: A Benchmark Platform for Meta-Black-Box Optimization with Reinforcement Learning", arXiv 2310.08252. Más de 300 instancias, 19 baselines y tres métricas: AEI (Aggregated Evaluation Indicator), MGD (Meta Generalization Decay) y MTE (Meta Transfer Efficiency). Código en GMC-DRL/MetaBox — [NeurIPS](https://papers.neurips.cc/paper_files/paper/2023/hash/232eee8ef411a0a316efa298d7be3c2b-Abstract-Datasets_and_Benchmarks.html), [arXiv](https://ar5iv.labs.arxiv.org/html/2310.08252)
- Qué controla cada baseline RL:
  - Estrategia de actualización (operador): DE-DDQN, DEDQN y QLPSO (familia Q-learning).
  - Hiperparámetros: LDE, RLPSO y RLEPSO (gradiente de política).
  - Las dos cosas: RL-HPSDE.
  - Baselines clásicos: RS, BO, CMA-ES, DE, JDE21, MadDE, NL-SHADE-LBC, PSO, GLPSO, sDMSPSO, SAHLPSO.

  [MetaBox](https://ar5iv.labs.arxiv.org/html/2310.08252)
- Entrenamiento: 1.5×10^6 pasos de meta-nivel, 51 corridas de prueba, maxFEs 2×10^4. No se reporta el tiempo de entrenamiento. Tiempo de prueba en Noisy-Synthetic-easy: CMA-ES 3.3×10^2 ms frente a DEDDQN 2.8×10^4 ms — [MetaBox](https://ar5iv.labs.arxiv.org/html/2310.08252)

**MetaBox-v2 (arXiv 2505.17745, mayo 2025; no encontré la sede)**
- Ma, Gong, Guo, Qiu et al. Pasa de 8 a 23 baselines y de 3 a 18 suites de prueba, con más de 1900 instancias. El caso de estudio compara PSO, DE, SHADE, JDE21 y MadDE con 15 métodos MetaBBO: DEDDQN, DEDQN, LDE, RLPSO, RLEPSO, NRLPSO, RLDAS, RLDEAFL, RNNOPT, GLHF, B2OPT, LES, GLEET, OPRO y SYMBOL. Se entrenó con 1600 episodios por instancia de entrenamiento — [MetaBox-v2](https://arxiv.org/html/2505.17745v2)

**DE-DDQN (Sharma, Komninos, López-Ibáñez, Kazakov, GECCO 2019, pp. 709–717, doi 10.1145/3321707.3321813)**
- Decide uno de 4 operadores de mutación de DE (rand/1, rand/2, rand-to-best/2, curr-to-rand/1) **por individuo**, con recompensa después de cada acción.
- Estado de 99 rasgos: posición y dispersión del fitness, presupuesto restante, estancamiento, distancias a los padres, y tasas de éxito y mejora por operador en ventanas recientes.
- Recompensas probadas:
  - R1: mejora sobre el padre, recortada en 0.
  - R2: 10 si supera al mejor histórico, 1 si supera al padre, 0 en otro caso. Fue la mejor, aunque "the differences between reward definitions were not statistically significant".
  - R3: R1 escalada por la distancia al óptimo.
- Entrenamiento fuera de línea con 16 funciones CEC2005 × D 10 y 30 (32 problemas). Convergió tras 1890 ciclos, es decir 60 480 problemas.

  [DE-DDQN](https://ar5iv.arxiv.org/html/1905.08006)
- **Contra AOS sin estado**, rango medio sobre 10 problemas de prueba con 25 corridas (menor es mejor): IPOP-CMAES 2.3, **DDQN2 3.3**, DDQN3 4.1, **RecPM-AOS 4.4**, LR-CMAES 4.4, **PM-AdapSS 4.9**, DDQN1 5.4, **F-AUC 7.2**, Random 10.5, DE fijos 10.8–11.5.
  - Post-hoc de Li con DDQN2 como control: significativo sólo contra los DE fijos y Random (p ≤ 0.0001).
  - **No significativo contra F-AUC (0.066), PM-AdapSS (0.50), RecPM (0.60), LR-CMAES (0.60) ni IPOP-CMAES (0.62).**

  [DE-DDQN](https://ar5iv.arxiv.org/html/1905.08006)
- En MetaBox-v2 se dice que DEDDQN "achieves the best performance while consuming hundreds of hours for training" — [MetaBox-v2](https://arxiv.org/html/2505.17745v2)

**LDE (Sun, Liu, Bäck, Xu, IEEE TEVC 25(4):666–680, 2021, doi 10.1109/TEVC.2021.3060811)**
- Plantea el control de parámetros de DE como un MDP de horizonte finito y lo resuelve con gradiente de política; el controlador es una LSTM que fija F y CR. Compara contra 9 algoritmos evolutivos en CEC'13 y CEC'17 y reporta "competitive performance" — [arXiv 2102.03572](https://www.arxiv.org/abs/2102.03572), [Leiden](https://scholarlypublications.universiteitleiden.nl/access/item%3A3277009/view)
- En MetaBox, LDE "outperforms JDE21, the winner of IEEE CEC 2021 BBO Competitions, on the Synthetic-difficult testsuites" y generaliza bien: −2.2 % de AEI al pasar de Noisy-Synthetic a Synthetic, y MTE 20 % — [MetaBox](https://ar5iv.labs.arxiv.org/html/2310.08252)
- En MetaBox-v2, los agentes LSTM (LDE) y MLP (RLEPSO) "degrade sharply in higher-dimensional tasks" al probarlos en neuroevolución de Ant — [MetaBox-v2](https://arxiv.org/html/2505.17745v2)

**RL-DAS (Guo, Ma, Ma, Chen, Zhang, Cao, Zhang, Gong; arXiv 2403.02131, aceptado en IEEE Trans. SMC: Systems, no en TEVC)**
- Selección dinámica entre tres DE de CEC2021: JDE21, MadDE y NL-SHADE-RSP. Decide cada 2500 evaluaciones (unas 8 decisiones por corrida en 10 D) y usa una memoria de contexto para el arranque en caliente al cambiar de algoritmo.
- Estado: 9 rasgos de análisis de paisaje (FDC, dispersión, NSC, ANR, etc.) más vectores de historia por algoritmo.
- Recompensa: bajada de costo normalizada. Se entrena con PPO sobre CEC2021 aumentado (2048 instancias por clase).

  [RL-DAS](https://arxiv.org/html/2403.02131v3)
- **Tamaño del efecto (10 D, clase mixta C11)**: RL-DAS 93.94 %, MadDE 93.71 %, NL-SHADE-RSP 92.86 %, JDE21 92.02 %, cambio aleatorio Rand-DAS 93.69 %, y AS* (el mejor algoritmo por instancia) 93.71 %.
  - Victorias/empates/derrotas contra Rand-DAS: 7/4/0.
  - Sin la memoria de contexto cae de 85.97 % a 56.34 %.
  - Costo de cómputo por corrida: 1.43 s frente a 0.75–0.91 s de los algoritmos base.
  - Transferencia sin reentrenar: TS1 92.86 % frente a 92.62 % de MadDE.

  [RL-DAS](https://arxiv.org/html/2403.02131v3)

**GLEET (Ma, Chen, Guo, Y. Ma, Gong; GECCO 2024; arXiv 2404.08239)**
- Fija hiperparámetros **por individuo y en cada paso**: en PSO, c1,i (con c2,i = 4 − c1,i); en DE, F y CR.
- Estado de 9 rasgos por individuo, entre ellos el estancamiento y las distancias a gBest y pBest. Recompensa: mejora normalizada de gBest. Actor tipo Transformer con codificador "fully informed".
- Se entrena con PPO, 128 instancias por clase de CEC2021, población 100 y 100 épocas.
- Rangos medios: GLEET-DMSPSO 1.09 (10 D) y 1.55 (30 D); GLEET-DE 1.91 y 1.82. Los baselines incluyen MadDE, NL-SHADE-LBC, GLPSO, sDMSPSO, DE-DDQN, DE-DQN, RLHPSDE y RLEPSO.
- Limitación declarada: los rasgos hechos a mano pueden fallar en alta dimensión, y la población no puede cambiar de tamaño.

  [GLEET](https://arxiv.org/html/2404.08239v1)
- MetaBox-v2: entrenado en bbob-10D y probado en neuroevolución de Ant, GLEET alcanza "performance parity or superiority over advanced BBO baselines" — [MetaBox-v2](https://arxiv.org/html/2505.17745v2)

**SYMBOL (Chen, Ma, Guo, Y. Ma, Zhang, Gong; ICLR 2024)**
- Genera con RL reglas de actualización simbólicas, en forma cerrada, para cada paso. Tres variantes de entrenamiento: desde cero, con un optimizador maestro, o mixto. Reporta generalización sin reentrenar a nuevas dimensiones, tamaños de población y horizontes — [ICLR 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/b742b708fc846830e3aaeba2e6becd47-Abstract-Conference.html), [arXiv](https://arxiv.org/html/2402.02355v2)

**ConfigX (Guo, Ma, Chen, Y. Ma, Cao, Zhang, Gong; arXiv 2412.07507)**
- Política de configuración universal basada en Transformer, entrenada con RL multitarea sobre algoritmos evolutivos modulares. Dice superar a SMAC3 sin reentrenar y admitir ajuste fino. **No pude confirmar la sede** — [arXiv](https://arxiv.org/html/2412.07507v2)

**LES (Lange et al., "Discovering Evolution Strategies via Meta-Black-Box Optimization", ICLR 2023, arXiv 2211.11260)**
- Aprende los pesos de recombinación (atención sobre rasgos de fitness por miembro) y las tasas de aprendizaje (una MLP); el conjunto tiene menos de 500 parámetros.
- Meta-entrenamiento con CMA-ES: 1500 meta-generaciones, M = 256 y 128 tareas BBOB por generación (D 1–10, N = 16). Cuesta **≈ 1 h en una V100**.
- Al transferir a Brax (8 tareas, MLP Tanh de 4 capas): "outperforms baselines on 5 out of 7 tasks" con presupuesto chico (baselines OpenES, PGPE, ASEBO, SNES, sep-CMA-ES).
- Limitaciones: las tasas aprendidas "can struggle to generalize to long time horizons" (sobreajuste temporal). **Un LES congelado y preentrenado no generalizó a Brax**; sí lo hizo la versión entrenada de forma autorreferencial. Fijar las tasas de aprendizaje casi no empeora el resultado: lo que importa es la recombinación.

  [LES](https://ar5iv.labs.arxiv.org/html/2211.11260)

**LGA (Lange, Schaul, Chen, Lu, Zahavy, Dalibard, Flennerhag; arXiv 2304.03995, abril 2023; GECCO 2023 según una lámina del autor, sin verificar en la ACM)**
- Selección y adaptación de la tasa de mutación con atención cruzada y autoatención, meta-evolucionadas sobre tareas diversas. Dice superar a GA adaptativos del estado del arte — [arXiv](https://arxiv.org/pdf/2304.03995), [búsqueda](https://www.paperswithcode.com/paper/discovering-attention-based-genetic)

**Otros trabajos de RL para seleccionar operadores**
- Tian et al., "Deep Reinforcement Learning Based Adaptive Operator Selection for Evolutionary Multi-Objective Optimization", IEEE TETCI. Las variables de decisión son el estado y los operadores son las acciones, con un DQN — [PDF](https://www.researchgate.net/profile/Ye-Tian-84/publication/357676903_Deep_Reinforcement_Learning_Based_Adaptive_Operator_Selection_for_Evolutionary_Multi-Objective_Optimization/links/61d98f3be669ee0f5c932f02/Deep-Reinforcement-Learning-Based-Adaptive-Operator-Selection-for-Evolutionary-Multi-Objective-Optimization.pdf)
- Selección de operadores con DQN en CMOEA (2024) — [arXiv 2402.12381](https://arxiv.org/html/2402.12381v1); DDQN sobre 5 operadores — [arXiv 2404.08161](https://arxiv.org/html/2404.08161v1)
- MetaMTO (arXiv 2511.15199, nov. 2025): una sola política RL elige el operador (de 4), la fuerza de mutación y el cruce en multitarea evolutiva — [arXiv](https://arxiv.org/pdf/2511.15199)
- "Reinforcement learning to choose optimizers" (van der Schelling, Toshniwal, Bessa; arXiv 2609.01811, sep. 2026). Una política recurrente elige el optimizador siguiente y por cuánto tiempo. Supera a cada optimizador del portafolio "at all but the smallest budgets"; el resumen no menciona comparación con bandidos — [arXiv](https://arxiv.org/abs/2609.01811)

### Inferences
- Cuando la comparación incluye AOS adaptativo sin estado, los métodos RL **no se separan de forma significativa**: DE-DDQN frente a PM-AdapSS, RecPM y F-AUC, con p 0.07–0.60. RL-DAS mejora 0.2 puntos porcentuales sobre MadDE y sobre el cambio aleatorio. Esto coincide con lo que la tesis ya midió: el mejor AOS sin estado sólo iguala a las tasas afinadas por Optuna.
- Los métodos que funcionan deciden **por individuo**, con un estado **por individuo** (GLEET, DE-DDQN), o deciden pocas veces entre algoritmos completos (RL-DAS). El primer intento de la tesis (`qmix`) decidía una inclinación por grupo cada ~500 hijos, con un estado global grueso: no se parece a ninguno de los diseños que han funcionado.
- DE-DDQN es el análogo más cercano a la tesis: un operador por hijo, estado de 99 rasgos y entrenamiento fuera de línea con datos de corridas. Aun así sólo empata con PM y RecPM, dos métodos que la tesis ya probó.

### Gaps
- No verifiqué individualmente RLEPSO, RL-HPSDE, QLPSO, las variantes de DE con Q-learning ni RLDEAFL (sólo su descripción en MetaBox y MetaBox-v2).
- No obtuve los números de LGA, ConfigX ni SYMBOL.
- No encontré las sedes de MetaBox-v2 ni de ConfigX.
- No obtuve los baselines ni los números del artículo de Tian et al. (no confirmé si incluye a FRRMAB).
- Ningún artículo reporta el tiempo real de entrenamiento salvo LES (≈ 1 h en GPU) y la mención cualitativa de "hundreds of hours" para DEDDQN.

## Q2. ¿Transfieren las políticas entrenadas en problemas baratos a problemas caros? ¿Se puede entrenar con un sustituto?

### Takeaway
Existe transferencia sin reentrenar de BBOB y CEC sintéticos a problemas reales de dimensión chica (Protein-Docking) y, en algunos casos, a neuroevolución en Brax o Ant (LES autorreferencial, GLEET). Pero es frágil: LES congelado no transfirió a Brax, LDE y RLEPSO se degradan en alta dimensión, y MetaBox-v2 dice que los métodos MetaBBO "overestimate their generalization potential". Ninguno se ha probado en algo parecido a NEAT con operadores estructurales ni a un fitness de muchas horas por corrida.

### Cited Findings
- MetaBox: "the pre-trained RLEPSO exhibits negative transferability, with an MTE value of 0"; preentrenado en Protein-Docking-easy pierde 40.3 % de AEI. LDE se degrada sólo −7 % entre suites — [MetaBox](https://ar5iv.labs.arxiv.org/html/2310.08252)
- MetaBox-v2: "traditional BBO algorithms such as DE, SHADE demonstrate empirical robustness across testsuites, contrasting with MetaBBO baselines that appear to overestimate their generalization potential". Además, el resultado de DEDDQN fuera de distribución invierte su ventaja dentro de distribución, lo que "might indicates that the overfitting issue should be addressed" — [MetaBox-v2](https://arxiv.org/html/2505.17745v2)
- MetaBox-v2, cambio extremo (de bbob-10D a neuroevolución de Ant): GLEET llega a "parity or superiority", mientras LDE y RLEPSO "degrade sharply" — [MetaBox-v2](https://arxiv.org/html/2505.17745v2)
- LES: meta-entrenado en BBOB de D ≤ 10, supera a OpenES, PGPE y SNES en 5 de 7 tareas de Brax con presupuesto chico; el LES congelado no generalizó a Brax — [LES](https://ar5iv.labs.arxiv.org/html/2211.11260)
- GLEET: transfiere sin reentrenar de CEC 10D f_mix a Protein-Docking 12D con la mejor media (468.1 frente a 489.5 de RLEPSO y 515.3 de PSO) — [GLEET](https://arxiv.org/html/2404.08239v1)
- Surr-RLDE (Ma, Huang, Chen, Cao, Gong; GECCO 2025; arXiv 2503.18060): entrena una KAN como sustituto de las funciones de entrenamiento, con una pérdida que respeta el orden relativo, y entrena con RL la política que configura la mutación de DE **sobre el sustituto**. Reporta rendimiento "competitive" y generalización a dimensiones mayores. El resumen no da la magnitud del ahorro — [arXiv](https://arxiv.org/abs/2503.18060)
- Los presupuestos de entrenamiento usuales son grandes:
  - DE-DDQN: 60 480 problemas — [DE-DDQN](https://ar5iv.arxiv.org/html/1905.08006)
  - MetaBox: 1.5×10^6 pasos — [MetaBox](https://ar5iv.labs.arxiv.org/html/2310.08252)
  - MetaBox-v2: 1600 episodios por instancia — [MetaBox-v2](https://arxiv.org/html/2505.17745v2)
  - RL-DAS: 2048 instancias por clase — [RL-DAS](https://arxiv.org/html/2403.02131v3)

### Inferences
- Con 3 a 25 h por corrida no se puede entrenar sobre la tarea real. Entrenar en línea dentro de una sola corrida (lo que hace `qmix`) da a lo más unas decenas de transiciones de alto nivel por corrida. Eso está órdenes de magnitud bajo los 10^3–10^6 episodios de la literatura, lo que explica bien que `qmix` haya salido peor.
- Hay tres caminos con respaldo parcial:
  1. **Proxy barato**: entrenar en tareas cortas (péndulo, pocas generaciones, población chica) y transferir sin reentrenar. La evidencia de LES y GLEET dice que puede funcionar, y la de LDE, RLEPSO y LES congelado dice que suele fallar.
  2. **Sustituto aprendido** al estilo Surr-RLDE.
  3. **RL fuera de línea, o bandido contextual, con los datos ya registrados.** Las unas 90 genealogías con operadores sorteados a 1/11 son datos de una política de comportamiento uniforme y conocida. Eso permite estimar sin sesgo, por muestreo de importancia, el valor de cualquier política de operadores por contexto, y entrenar sin correr nada nuevo, que es el mismo espíritu del entrenamiento fuera de línea de DE-DDQN. Esto es inferencia mía: no encontré trabajos MetaBBO que usen evaluación fuera de política de forma explícita.
- La tesis ya midió que el crédito inmediato por operador casi no cambia con el tamaño del padre ni con la fase. Eso indica, antes de entrenar nada, que el techo de cualquier política contextual con esos rasgos es bajo. Conviene medir la heterogeneidad del efecto por contexto con los datos de 1/11 antes de construir un agente.

### Gaps
- No encontré ningún trabajo MetaBBO-RL aplicado a NEAT, a neuroevolución con topología variable ni a SNN.
- No encontré estudios que cuantifiquen la transferencia desde problemas baratos hacia problemas de horas por evaluación.
- No obtuve los números de ahorro de Surr-RLDE.

## Q3. Fallas y críticas conocidas

### Takeaway
Los propios autores de MetaBox admiten que los optimizadores hechos a mano siguen ganando y que la literatura sobreestima a MetaBBO. Los bancos de prueba con verdad conocida (Biedenkapp et al.) muestran que aplicar RL de forma ingenua al control dinámico de parámetros rinde poco en cuanto la complejidad es moderada, y que el diseño de la recompensa es decisivo.

### Cited Findings
- MetaBox (2023): "although hand-crafted optimizers currently outperform learning-based optimizers (e.g., MetaBBO-RL)"; "the pursuit of state-of-the-art performance continues to present challenges for current MetaBBO-RL approaches"; "CMA-ES remains a strong baseline" — [MetaBox](https://ar5iv.labs.arxiv.org/html/2310.08252)
- MetaBox-v2 (2025): "Current literature overestimates MetaBBO capabilities through narrow evaluation practices"; "no baseline participating in this case study dominates all the others". Dentro de distribución, en bbob-10D, sí dice que MetaBBO "advance traditional BBO baselines by orders of magnitudes" en 14 de 16 instancias — [MetaBox-v2](https://arxiv.org/html/2505.17745v2)
- MetaBox-v2 tiene una inconsistencia interna: el texto dice que DEDDQN "ranks the first place on average", pero la tabla 3 pone primero a LDE — [MetaBox-v2](https://arxiv.org/html/2505.17745v2)
- Biedenkapp, Dang, Krejca, Hutter, Doerr, "Theory-inspired Parameter Control Benchmarks for Dynamic Algorithm Configuration", GECCO 2022 (doi 10.1145/3512290.3528846). Con LeadingOnes y RLS, donde la política óptima se conoce, "a naïve application of RL to DAC settings can be fairly limited, with unfavorable performance in settings of merely moderate complexity" — [arXiv 2202.03259](https://arxiv.org/abs/2202.03259)
- Nguyen, Le, Biedenkapp, Doerr, Dang, GECCO 2025 (OneMax con el (1+(λ,λ))-GA): con un desplazamiento adaptativo de la recompensa, las políticas RL superan a la política teórica de Doerr y Doerr (2018), y la recompensa cambia la velocidad de aprendizaje en varios órdenes de magnitud — [arXiv 2502.20265](https://arxiv.org/html/2502.20265)
- DE-DDQN: sin diferencia significativa frente a PM-AdapSS, RecPM y F-AUC (ver Q1) — [DE-DDQN](https://ar5iv.arxiv.org/html/1905.08006)
- RL-DAS frente al cambio aleatorio: 93.94 % contra 93.69 % — [RL-DAS](https://arxiv.org/html/2403.02131v3)

### Inferences
- Para la tesis, el resultado negativo de `qmix` es coherente con la literatura: no hay evidencia de que un RL con estado, entrenado dentro de la corrida, supere a un bandido bien afinado. Un resultado negativo bien documentado de AOS con estado no contradice a nadie.
- Si se intenta un escalón 3 (DDQN o PPO entre corridas), el diseño con más respaldo es el de DE-DDQN o GLEET: decisión por hijo, estado por individuo (fitness relativo del padre, tamaño, estancamiento del linaje, éxito reciente por operador), recompensa de tipo R2 (escalonada) y entrenamiento fuera de línea sobre muchas corridas cortas o sobre los datos registrados. Incluso así, la expectativa realista (por DE-DDQN y RL-DAS) es empatar con PM, RecPM o MW, no superarlos. Esto es inferencia.

### Gaps
- No encontré un metaestudio independiente (fuera del grupo de Gong y Ma, autores de casi todo MetaBBO-RL) que compare sistemáticamente MetaBBO-RL con jDE, SHADE o bandidos bajo el mismo presupuesto. MetaBox y MetaBox-v2 son del mismo grupo que propone GLEET, RL-DAS, SYMBOL y ConfigX: hay posible conflicto de interés.
