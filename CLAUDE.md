# AOS_RL — tesis: selección adaptativa de operadores (AOS) para NEAT sobre SNN de Izhikevich

Este archivo es el punto de entrada para cualquier sesión nueva de Claude Code (por ejemplo en el cluster).
Las sesiones y la memoria automática de Claude NO viajan con el repo: todo el estado del proyecto está aquí,
en `docs/notes/` (notas por tema, en inglés, formato memoria) y en `neat-snn/README.md` (diseño y resultados, en español).
Leer, en este orden: la entrada más nueva de «Agenda pendiente» de este archivo (lo que corre y dónde) → `docs/guion-tesis.md` (qué afirma la tesis hoy) → `docs/cluster.md`, última sección (cómo se trabaja en xi) → `docs/metodologia-aos.md` (reglas escritas antes y resultados, por sección) → `docs/notes/autoresearch-aos.md` (cuaderno). El fenotipo congelado está en `docs/metodologia-fenotipo.md`.

## Qué es el proyecto

- Objetivo: demostrar una **mejora medible y grande** de NEAT con AOS frente a NEAT base, evolucionando redes de
  neuronas de Izhikevich (sinapsis de corriente con decaimiento exponencial, sin potencial de reversión: hasta el 24 dic decía por error «de conductancia»; decodificación por tasa) en tareas de control.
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
| **`mjidp_p` a ventana 100 ms** (resembrado, 40 pares, 1500 gens; Campaña G, `docs/notes/campaign-g-mjidp-w100.md`) | 522 → 646 (+24 %), **A12 0.77, p < 0.0001**, 31/40; brecha creciente (+4 % g150 → +24 % g1500); examen en estados nuevos +14 % (A12 0.73, p 0.0004); el AOS gana **podando** (campeones 16 neuronas / 16 conexiones vs 48 / 117) | **efecto grande; tercer entorno** (librería MuJoCo sin tocar; ventana afinada sobre la estática). Pendiente: persistencia a 5000 gens |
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
  LunarLander completo y con viento = empate (Campaña D), vocp = pierde; MuJoCo a 50 ms (Campaña E) empataba; **a ventana 100 ms (Campaña G, 2026-11-02) `mjidp_p` gana +24 % con A12 0.77 y p < 0.0001:
  tercer entorno de efecto grande**, con mecanismo distinto (poda). Siguiente: persistencia a 5000 gens, 200 ms, `_fs`, Hopper-P. AOS con estado como sección de resultado negativo.

## Agenda pendiente (en orden)

Plan detallado de campañas (A: npcp horizonte largo, B: AOS con estado vuelta 2, C: corridas largas), criterios de éxito,
reparto por cluster y escenarios de cierre: **`docs/plan-campanas.md`**.

**2026-11-04 11:00 — xi: RÉPLICA INDEPENDIENTE del entorno establecido CONFIRMADA** (`X_mjidp_p_w100_5k`, mjidp_p 100 ms, 40 pares, 5000 gens,
80/80): mejor-de-gen +14 % (g600) → +35 % (g1500) → +37 % (g3000) → **+43 % (g5000, A12 0.84, 32/40)**; curva reservada +18 → +29 → **+40 %**
(A12 0.86, 36/40); **examen +32 % (273 → 359, A12 0.83, Wilcoxon p < 0.0001, 34/40)**; campeón reevaluado +30 % (A12 0.81). Mullo había dado
examen +27 % (A12 0.78) y g5000 +42 % (A12 0.83): las dos réplicas coinciden (a diferencia de dpole_nv). `X_mjidp_w200_5k`: sólo el brazo
static ha corrido (37/40 en g4150–5000; los AOS esperan cola, array con tope 32) → fin estimado 5 nov; acelerar con
`scontrol update JobId=1310556 ArrayTaskThrottle=64`.

**2026-11-09 21:40 — APP `evoviz` AMPLIADA (pedido del autor: "necesito ver por qué las cosas fallan"; README en `neat-snn/evoviz/`).**
(1) **Telemetría en el controlador**: `neat::g_telemetry` (nullptr durante la evolución; verificado `gen.csv` y campeón bit a bit
idénticos en Walker y péndulo Poisson) registra por decisión observación, z antes del recorte, entrada por neurona, disparos, potencial
y salida del lector. (2) **Diagnóstico** (`evoviz/src/diag.*`): alertas por episodio (sensores saturados o que no llegan a la red,
motores sin camino / sin señal / pegados, causa de término, sobrevive sin avanzar, desvío lateral y vuelco en Ant, inconsistencia entre
episodios, entrenamiento vs examen). (3) **`evoviz_diag`**: lo mismo en texto y sin pantalla, corre en xi
(`cmake -S . -B build -DNEAT_BUILD_EVOVIZ=ON -DEVOVIZ_GUI=OFF && cmake --build build -j8 --target evoviz_diag`; no toca el binario
congelado). (4) Pestañas nuevas **Robot** (sensores y motores en vivo), **Red** (actividad en vivo + ráster) y **Diagnóstico**.
(5) **Carrera de generaciones** (fantasmas en la misma pista, violeta → amarillo), **vista cenital**, estelas y marcas de distancia
(en Ant: estela por generación vista desde arriba). (6) `evoviz_shot` (`-DEVOVIZ_SHOT=ON`): capturas de la ventana completa con EGL sin
pantalla; así se probó toda la interfaz en mullo. Falta estrenar la ventana GLFW en el notebook. **Las fases 1 y 2 deben lanzarse con
`--keep-checkpoints`** (la grilla P0 sólo guarda al campeón final: sirve para Robot / Red / Diagnóstico, no para la carrera).
Ideas acordadas para después de la fase 2: pista de etapas (piso resbaloso, subida, lomos) y daño a mitad de la evolución como
experimento de readaptación del AOS; caja de arena en la app. Hoja de ruta de la app: `docs/notes/evoviz-roadmap.md` (el autor la abrió
en el notebook: "faltan muchas mejoras"; pedirle la lista concreta el viernes antes de programar).

**2026-12-27, 14:05 — WALKER2D LEÍDO: EL AOS CON ESTADO (Q-LEARNING ENTRENADO ANTES) RECUPERA LAS MALAS MEZCLAS EN LOS TRES ROBOTS (metodología 58.6 y 58.7; completa la entrada de abajo).** (1) *Desde 10 de las peores mezclas, Walker2d:* mezcla mala 8.0 m, AOS sin estado (AP) 10.4, repartir parejo 11.7, **Q-learning 12.8**. Sobre la mezcla mala ×1.63 [1.26, 2.12] y sobre AP ×1.23 [1.13, 1.34], con 97.5 %; contra repartir parejo no se puede decir, ×1.09 [0.95, 1.25]. Durante la corrida también va arriba de AP, ×1.23 [1.06, 1.42]. (2) *Se puede escribir, como primera lectura,* «un solo método que protege de 10 de las peores mezclas en los tres robots». «Se logra» espera la confirmación con semillas nuevas. (3) *Decir al lado:* AP también queda sobre la mezcla mala en los tres; en el péndulo y en Walker2d la tabla pide siempre el mismo operador, así que ganó por aprender qué le sirve al robot y no por mirar la red. (4) *Criterio del autor (27 dic):* le basta con recuperar las malas mezclas en los tres robots; no hace falta superar a Optuna. (5) *mullo sigue sin usarse:* «no quiero desfavorecer a mis compañeros». (6) *Sigue, en xi:* líneas de referencia de Walker2d (28 en la mañana) y con ellas la lectura del Q-learning sin entrenar (`SANAA`, ya completas Hopper y Walker2d, sin abrir). Antes hay que instalar `espera_25dic/decisiones/lectores_nuevo/`. Si gana el entrenado antes, su confirmación se manda antes del 2 de enero.

**2026-12-26, 11:48 — EL AUTOR ACEPTA LA REGLA DE EMPATES Y LA COPIA DE MULLO; LA CURVA DEL PÉNDULO NO PASA; REGLAS 62.9 Y 62.10 PUESTAS (completa las entradas de abajo).** (1) *Decidido:* la tesis puede usar la regla de empates del NEAT original en las versiones con el premio nuevo, y lo declara. Al instalar los lectores nuevos hay que anotarlo: `sana_etapas.py fija T empates si`. (2) *Permiso del autor:* «cualquiera cosa que no sean git commit o push, puedes hacerlo». En mullo sólo se ha leído. (3) *Curva del Q-learning en el péndulo:* 31.0 s contra 27.7 de AP, ×1.13 [0.96, 1.33]; no se puede decir que ahí rinda más durante la corrida. La app ya está al día. (4) *Por hacer, en este orden:* terminar la revisión de la 62.9 y de `espera_25dic/decisiones/lectores_nuevo/`, y de `llegada_walker/`, `llegada_premio/` y `llegada_confirma/`, que esperan sin instalar; leer Walker2d (27 en la mañana); mover `14y7w0b1zz_TALLERqn_walker.txt` a la prioridad `14y7w0at2` cuando aparezca; el taller; y, si gana el entrenado antes, mandar su confirmación **antes del 2 de enero** (`genera_confirma_rlqn.py`). Fase 2 lista, estimado: cerca del 5 de enero.

**2026-12-26, 05:41 — `evoviz`: UN DOCUMENTO DE WORD POR CAPÍTULO, UN ARCHIVO PARA OVERLEAF Y AVISO DE CAMBIOS; LA LLEGADA DE WALKER2D ESTÁ ENSAYADA (completa la entrada de abajo).** (1) `construye.py` deja en `~/Escritorio/aoSNN/informe_tesis/` la carpeta `word/` (un documento por capítulo y la tesis completa) y `tesis_overleaf.zip`. **Un documento en que el autor escribió no se toca:** el nuevo queda al lado con «(nuevo)» en el nombre. No se han abierto en Word, en Google Docs ni en Overleaf de verdad; en el notebook no hay programa para Word. (2) La app guarda cómo era cada elemento cuando el autor lo usó (`evoviz/tesis/mis_usos.json`; sus notas, `mis_notas.json`) y avisa si después cambió. Los dos archivos son del autor: no borrarlos ni dejar en ellos notas de prueba (para probar, `EVOVIZ_TESIS=<copia>`). (3) *Cuando estén las 50 corridas del Q-learning en Walker2d* (domingo 27 en la mañana): seguir `neat-snn/logs/trabajo/espera_25dic/llegada_walker/LEEME.md`, que está sólo en el notebook. Su paso 0 (arreglar los programas de la app) ya está hecho: `tesis.json`, las figuras y la carpeta del informe salieron idénticos, y de los 616 números de control no difiere ninguno.

**2026-12-26, 01:21 — `evoviz` 5.0 INSTALADA CON TODO LO QUE VA EN EL INFORME; EN HOPPER, CON EL AOS CON ESTADO EL ROBOT SUBE ANTES; FECHAS NUEVAS (completa las dos entradas de abajo).** (1) *App:* `cd neat-snn && ./build/evoviz/evoviz`. Tres pestañas: **Tesis** (117 elementos: ocho capítulos, los 11 operadores y 25 preguntas de defensa, más el glosario y las referencias; cada uno trae figura, pie, tabla, qué se puede escribir y qué no), **Explicar** (la pregunta 5 es ahora «Las 10 peores mezclas», con el Q-learning) y **Corridas**. Los archivos para pegar quedan en `~/Escritorio/aoSNN/informe_tesis/`, numerados como en un informe. **Regla de trabajo: cada resultado que se lee se lleva ese mismo día a la app:** el CSV a `neat-snn/results/` (redes y curvas de las 10 peores, a `neat-snn/logs/trabajo/p10_xi/<robot>/`), `calendario.json`, el `estado` de la ficha, y después `python3 evoviz/tools/tesis/construye.py`, `revisa.py` y `banco.py --comprobar`. Manual: `evoviz/README.md`; cómo agregar un elemento: `evoviz/tesis/LEEME.md`. (2) *Visto en Hopper al mirar las curvas, sin regla escrita antes:* desde las 10 peores mezclas, con el AOS con estado (Q-learning entrenado antes) el robot va en promedio en 12.0 m durante la corrida y con el AOS sin estado (AP), en 10.0 (×1.20 [1.07, 1.35], con 97.5 %); va más arriba en 9 de las 10 mezclas y pasa por el nivel final de AP cerca de la generación 3200 de 7500. Contra repartir parejo, ×1.08 [0.99, 1.19]. **No se escribe «aprende más rápido»:** en la prueba no aprende, su tabla ya viene hecha; se escribe que el robot sube antes. Se mide de nuevo, ya con la regla escrita, en Walker2d y en la confirmación. (3) *Reglas escritas antes de leer Walker2d:* metodología 62.6 (qué cuenta como «hace algo que AP no hace»), 62.7 (la medida durante la corrida) y 62.8 (cómo se escribe cada caso). (4) *Con qué se lee lo que llegue:* `neat-snn/logs/trabajo/espera_25dic/lectores/COMO_LEER.md` (en el notebook); `analysis/sana.py` y `analysis/rl_prueba.py` no sirven para estas lecturas. (5) *Cola de xi:* la sesión `PASO` (`scripts_xi_paso.py`) pone en pausa corridas menos urgentes para que Walker2d no espere (`docs/cluster.md`). Fechas: Q-learning entrenado antes en Walker2d, 27; Q-learning y AP con el premio nuevo y líneas de referencia de Walker2d, 29; control del premio nuevo, 30; confirmación, cerca del 3 de enero. (6) *Para decidir con el autor:* la regla de empates del NEAT original en los brazos del premio nuevo (hace falta el 28 o 29); si se copian de mullo, sólo leyendo, las curvas del Q-learning en el péndulo (`AR_P10rlqn_idp_idp`, 50 archivos `test.csv`); y la pregunta, la hipótesis, las conclusiones y el resumen, que son borradores para acordar con el profesor.

**2026-12-25, 22:50 — GUION DE LA TESIS REHECHO Y `evoviz` 5.0 EN CONSTRUCCIÓN (pedido del autor, 19:26: que la app sea «un repositorio vivo de elementos necesarios cuando escriba el informe final»).** (1) *Guion:* `docs/guion-tesis.md` está rehecho y revisado contra los resultados; de dónde sale cada número, y qué frases sobre el Q-learning se pueden escribir y cuáles no, en `docs/guion-fuentes.md`. Literatura del rescate de malas mezclas en `docs/notes/literatura-rescate.md`: antes de decir que no se encontró otro trabajo que parta a propósito de las peores mezclas hay que leer Tuson y Ross (1996), que hay que pedir en la biblioteca. Inventario de todo lo probado al día en `docs/notes/todo-lo-probado.md`. (2) *Lectura nueva de las cien mezclas* (regla del 22 dic, `analysis/azar100_comun.py`): 12 de 100 [6, 18] llegan al 80 % de la mejor referencia en los tres robots a la vez, así que **no se puede escribir «ninguna mezcla fija sirve en los tres robots»**. (3) *Entrenamiento del Q-learning:* en el péndulo bastan unas 100 medias corridas; en Hopper lo aprendido es débil (no se distingue si conviene cambiar el signo o borrar neurona), de modo que ahí sólo se puede decir que deja atrás la mezcla mala y termina al nivel de la uniforme. (4) *Metodología 62.5,* escrita con 0 corridas: cómo se contesta si el AOS sin estado (AP) mejora con otro premio. (5) *`evoviz` 5.0:* pestaña nueva **Tesis**, por capítulos; cada elemento trae figura lista para pegar, texto de pie, tabla, qué se puede escribir y de dónde sale. El contrato está en `evoviz/docs/tesis.md`; cómo agregar un elemento, en `evoviz/tesis/LEEME.md`; se rehace con `python3 evoviz/tools/tesis/construye.py` y se comprueba con `revisa.py`; las figuras y tablas para el informe quedan en `~/Escritorio/aoSNN/informe_tesis/`. La app nueva quedó instalada el 26 (entrada de arriba).

**2026-12-25, 19:05 — ¿SE PUEDE MEJORAR CADA AOS? (corridas ya hechas; cuaderno, entrada de esta hora).** (1) *Cota:* los métodos evolutivos publicados promedian 48.7 s, 17 a 18 m y 16 a 33 m; lo nuestro, 38.6 s, 13.5 m y 11.7 m. Elegir siempre bien el operador daría sólo 0.1 a 0.7 m, por eso Optuna, la uniforme y los AOS coinciden. (2) *AOS sin estado:* sólo el premio que mira la red del hijo promete, cerca de 1 m en Hopper y Walker2d, con la uniforme como techo; ya está en la cola. (3) *AOS con estado:* de 16 variables ninguna cambia qué operador conviene; ver las caídas y el paso fino de los pesos quedan descartados. (4) No se agregan pruebas nuevas. (5) *Aprobado por el autor a las 19:14 y en la cola de xi:* la confirmación de la sección 58, 10 semillas nuevas por mezcla en los tres robots (metodología 62.4). AP y repartir parejo van en `14y7w2a-c` (semillas 6 a 10) y `14y7w3a-c` (11 a 15); `qsana` y `apc` esperan en `15y1` y `15y2` y se adelantan sólo si `qsana` gana el taller (`14y7w0at1_SANAT_*` contra `TALLERqn_*`); si gana el Q-learning entrenado antes, hay que generar su brazo con las semillas 6 a 15. Fin estimado, cerca del 3 de enero.

**2026-12-25, 17:12 — DECISIÓN DEL AUTOR: NADA MÁS A MITAD DE CORRIDA; xi QUEDA PARA LAS 10 PEORES MEZCLAS DESDE EL INICIO (metodología 62.3; reemplaza lo que las entradas de abajo digan del orden de la cola, del rescate a mitad de corrida y de la sección 65).** (1) *Sus palabras:* «no me interesa casos rebuscados a mitad de corrida. me interesa q-learning funcione». Las dos preguntas: ¿el AOS con estado (Q-learning tabular) recupera las 10 peores mezclas en los tres robots?, ¿mejora el AOS sin estado si se le cambia el premio? (2) **Retirado de xi** a las 17:07: los entrenamientos del rescate en Hopper, en Walker2d y el segundo del péndulo (sesiones `RESCATE_h`, `RESCATE_w` y `VEZ2` cerradas). No se borró nada: los archivos y cómo relanzarlos están en `neat-snn/logs/cola/retiradas_25dic/LEEME.md` de xi. No siguen tampoco la prueba B en Hopper y Walker2d, la E ni la sección 65. (3) **Cola de xi, de primero a último,** con la hora en que se estima que termina: `14y7w0aa1` Q-learning entrenado antes en Walker2d (sesión `RL`; escribe solo las tandas que faltan y su prueba en las 10 peores, `14y7w0aa1z_P10rlqn_walker`; 28 dic, 07:00); `14y7w0aq3_SANAA_walker` (26 dic, 13:00), `14y7w0aq5_SANAA_hopper` (27 dic, 04:00) y `14y7w0ar5_SANAA_idp` (26 dic, 19:00), que son el Q-learning tabular con el premio nuevo (`qsana`), sin entrenarlo antes; `14y7w0as1_SANAA_*`, el AOS sin estado con el premio nuevo (`apsana`; péndulo y Hopper el 27 en la mañana, Walker2d esa noche); `14y7w0at5_P10ref_walker`, líneas de referencia de Walker2d (29 dic, 14:00); `14y7w0au_SANAA_*`, su control sin el premio nuevo (`apc`; 29 dic, 16:30); y los talleres. (4) **Antes de abrir la primera etapa de la prueba A** la regla pide tener las líneas de referencia de Walker2d; si se quiere leer antes del 29, hay que adelantarlas con `scripts_xi_prioridad.py`. (5) En Walker2d las corridas de `SANAA` van ahora con 4 hebras: pedían 3 y SLURM les reservaba 4. (6) El aviso `14y7w0ar_RLqn2_walker COMPLETA` son sólo sus 4 corridas que ya iban; el resto de esa tanda está en `14y7w0aa1`.

**2026-12-25, 16:29 — HOPPER LEÍDO Y RESCATE DEL PÉNDULO CON LA SEÑAL NUEVA (metodología 58.5 y 62.2; completa la entrada de abajo).** (1) **Hopper desde las 10 peores mezclas, Q-learning tabular entrenado antes:** 13.3 m; mezcla mala 6.0, AOS sin estado (AP) 12.3, repartir parejo 13.4, Optuna 13.5. Protege y ninguna de 50 fracasa; contra AP ×1.08 [0.99, 1.18] (97.5 %, no pasa); contra repartir parejo ×1.00 [0.90, 1.11]. Figura `results/figs_azar100/peores10_tres.png`. (2) **Señal «red sana», rescate del péndulo, 1080 de 1080, sin entrenar antes:** seguir igual 1.7 s, parejo 2.6, AP sin la señal 5.6, **AP con la señal 28.8, Q-learning con la señal 31.0**, su gemelo de una fila 30.9, mezcla fija escrita a mano 33.1. Al AOS sin estado le faltaba la señal; separar la tabla por estado no agrega nada (+0.0 s [−3.6, +3.7]). (3) La regla de empates no se demostró necesaria (+6.5 s [−6.8, +19.9]; con nuestro cruce 24.4 s y 78 de cada 100 redes sanas). *Para decidir con el autor:* si la tesis la usa. (4) **En la cola de xi:** la prueba A desde las 10 peores mezclas en los tres robots: primera etapa, `qsana` (más `ap35` en el péndulo); segunda, `apsana` y `apc`. El orden, los nombres de los archivos y por qué la segunda ya no espera a la primera están en la entrada de arriba. (5) Los agentes llegaron al límite semanal el 24 en la noche: quedaron a medias la lectura por etapas (`logs/trabajo/sana/etapas/`, revisar `revisor/` antes de instalar), el calendario, el cierre de la sección 65 (`logs/trabajo/siempre3/final/`) y la red liviana.

**2026-12-24, 23:28 — PRUEBA DEL Q-LEARNING TABULAR EN HOPPER CORRIENDO Y PRIMERA PRUEBA DE LA SEÑAL «RED SANA» EN LA COLA (completa la entrada de abajo; cuaderno, 23:20).** (1) **Hopper, Q-learning entrenado antes, desde las 10 peores mezclas (58):** el entrenamiento terminó a las 23:27 (tandas de 11.1 m al azar y 13.1, 11.6, 11.7 y la cuarta); la tabla final pide borrar neurona en siete casillas y cambiar el signo en dos (`data/politica/rl/qn_hopper.txt`, sólo en xi). Sus 50 corridas enteras (`14y7w0a91_P10rlqn_hopper`) partieron a las 23:28 y deberían terminar mañana entre las 9 y las 11. Se leen una vez, completas, con `logs/trabajo/lectura_hopper/` (en preparación) y la regla de la 58; sus rivales corrieron en mullo. (2) **62.1, prueba B del péndulo** (1080 corridas, `14y7w0ab1` y `14y7w0ab2`), lanzada con el visto bueno de una revisión independiente: ¿rescata el Q-learning con la señal nueva, sin entrenarlo antes?, ¿era la señal lo que le faltaba al AOS sin estado (AP)? Se lee con las dos vueltas completas (`analysis/sana.py`). La prueba A va por etapas (enmienda de las 23:17 en la 62.1; programa en `logs/trabajo/sana/etapas/`, en revisión, sin instalar). (3) **65, ¿destraba el AOS con estado una corrida normal de NEAT en Hopper y Walker2d?** La crítica (`logs/trabajo/siempre3/critica/informe.md`) pidió seis cambios y se aceptaron; otro agente cierra el texto y el programa. Primero cuatro brazos en Hopper. (4) Los entrenamientos del rescate (`14y7w0al_RSq4_hopper`, `14y7w0aq_RSq2_walker`) quedaron en pausa a las 23:28 para dejarle lugar a lo anterior; siguen solos desde su punto de control cuando haya hebras. (5) *Para decidir con el autor:* si la tesis puede usar la regla de empates del NEAT original (`--tie-rule chica`). La llevan los seis brazos principales de la 62.1; si dice que no, esa sección queda sólo como prueba.

**2026-12-24, 22:37 — TODO EL TRABAJO CORRE EN xi Y mullo QUEDÓ VACÍO (pedido del autor, 21:45: «vamos mudando todo el desarrollo a xi, cancela cosas innecesarias de xi, centrémonos en AOS basado en estado, lo de Q y demás, y vamos dejando mullo vacío»; reemplaza lo que las entradas de abajo digan de colas, sesiones de tmux y plazos en mullo).** (1) **mullo no se usa hasta que el autor lo diga.** Sus datos siguen en su disco; lo que hacía falta se copió a xi y se comparó archivo por archivo. (2) **Cómo se trabaja en xi:** `docs/cluster.md`, última sección (cola `scripts_xi_cola.py`, sesiones `COLA`, `RESCATE_h`, `RESCATE_w`, `RL` y `VEZ2`, cómo ver el avance y relanzar). R14, R16 y R17 están compilados ahí; R16 y R17, `VALIDADO` en los tres robots. (3) **Orden de lo que sigue,** todo del Q-learning tabular (corregido a las 22:55): Q-learning entrenado antes desde las 10 peores mezclas en Hopper (58); la señal nueva «red sana» (62.1), primero el rescate del péndulo y después sólo el Q-learning desde las 10 peores en los tres robots; las líneas de referencia de Walker2d; corridas normales y otras malas configuraciones del péndulo (62.1); rescate en Hopper y Walker2d (59); Q-learning desde el inicio en Walker2d (58); los rivales sin estado de la 62.1; corridas normales de NEAT en Hopper y Walker2d (65); SARSA y PPO al final. **No cabe todo antes del 6 de enero:** la 62.1 entera son 50 000 a 80 000 hebras-hora y xi da 6144 por día, con cada hebra 2 a 3 veces más lenta que en mullo porque sus dos nodos están en modo de ahorro, a 1.5 GHz (`docs/cluster.md`; sólo lo cambia el administrador de xi, y hay que pedírselo). (4) **Cancelado en xi:** la prueba de tamaño (1328772, secciones 40 y 60); sus corridas siguen donde iban si se relanza. Ant con la mezcla de Optuna (1328566) se dejó terminar, cerca de la 01:00 del 25. (5) **Fuera de la cola por no ser del Q-learning** (órdenes guardadas en `neat-snn/logs/cola/retiradas_24dic/` de xi; no se borró nada): motores del péndulo (61), robots nuevos (64), H6b de Hopper, AP en las cien mezclas, el premio con tamaño y el `ql` de la 57 en Hopper y Walker2d, y lo que quedaba del controlador. (6) **Segunda semilla del rescate de corridas normales (péndulo, metodología 63.2; 160 de 160):** promedio de las dos semillas, seguir igual 15.7 s, AOS sin estado (AP) 20.0, repartir parejo 25.3, el mismo Q-learning sin mirar la red 24.7, mezcla escrita a mano 30.0, **AOS con estado (Q-learning) 31.2**, mezcla fija que borra lo mismo 34.2 (AP, parejo y seguir, con una semilla). Se repite que el Q-learning arregla esas corridas y AP no; queda cerrado en el péndulo que mirar la red no hizo falta. Con una sola semilla una diferencia de menos de 5 s no se lee. (7) **Entrenamiento en Hopper y Walker2d, a media lectura:** rescate en Hopper, 7.9 m al azar y 8.4, 8.2 y 9.2 en sus tres tandas; en Walker2d, 6.5 y 7.1. Desde el inicio, Hopper 11.1 al azar y 13.1, 11.6 y 11.7; Walker2d 9.3 y 11.5. (8) *Para decidir con el autor:* si la tesis adopta la regla de empates del NEAT original (`--tie-rule chica`), que la 62.1 usa en todos sus brazos.

**2026-12-24, 13:45 — EL Q-LEARNING TABULAR PROTEGE EN EL PÉNDULO SIN NECESITAR MIRAR LA RED, Y PARTIÓ EL RESCATE A MITAD DE CORRIDA EN LOS TRES ROBOTS (completa la entrada de abajo; metodología 58.3 y 59; cuaderno, desde las 12:31).** (1) **Q-learning en el péndulo, leído con su regla (58.3),** desde las 10 peores mezclas, corridas enteras: mezcla mala 2.8 s, repartir parejo 16.5, NEAT estándar 25.4, Optuna 36.0, AOS sin estado (AP) 36.9, **Q-learning 38.6 [37.3, 39.8]**; bajo la mitad de Optuna quedan 0 de sus 50 corridas (AP, 2). Empata con AP (×1.05 [0.98, 1.13]) y pide «agregar conexión» en todas las casillas: mirar la red no hizo falta. Hopper va en su segunda tanda (al azar 11.1 m, primera 13.1; pide cambiar el signo) y Walker2d en la primera (tmux `RL`). Los brazos `ql`, `premio10` y `premio100` del péndulo se leen juntos cuando termine `ql` (sección 57). (2) **Por qué el AOS sin estado hace lo mismo en los tres robots** (predicción escrita antes; `analysis/rl_brujula.py`): su premio ordena los operadores +0.24 / −0.14 / −0.25 contra lo que de verdad rinde en las cien mezclas; cuánto avanza el robot en los 10 tramos siguientes, +0.64 / +0.26 / +0.23. (3) **Rescate, sección 59 (aprobado por el autor, 12:14):** 60 poblaciones por robot de las 10 peores mezclas, tomadas en la generación 3750, siguen de siete formas con la misma semilla. El Q-learning se entrena con otras 60 poblaciones dañadas, mira si la red está inflada o no y no suelta su tabla en toda la corrida; SARSA y PPO aprenden al lado de la misma tanda al azar. *Corriendo en mullo:* tmux `RESCATE` (`rq` en los tres robots), `RESCATE2` (`rs` y `rp`, péndulo y Hopper; faltan `rs:walker rp:walker`, para el final) e `INICIO` (la misma tabla del rescate puesta desde la generación 0 en las 10 peores, brazos `rlrq`, `rlrs`, `rlrp`; `analysis/rl_rescate_inicio.py`). Entrenan solos y al terminar dejan la prueba en la cola; avance `tail logs/rl/rq_*.out`; relanzar sigue donde iba. Orden de la cola: `14y7w0ac` a `14y7w0af4` son del rescate; `14y7w1f_RS0_walker.txt` y `14y7w1g_RS0_hopper.txt` quedaron vacíos a propósito. *Péndulo:* siguiendo con la mezcla mala se llega a 1.8 s (5 de cada 100 de una media corrida sana), así que hay algo que rescatar. Entrenamiento (24 dic, 16:37): 5.2 s con decisiones al azar; 16.2, 23.2 y 20.5 en las tres tandas aprendidas; fracasan 92, 52, 32 y 42 de cada 100. La tabla pide lo mismo desde la segunda tanda: red inflada, borrar neurona; si no, agregar conexión. La cuarta y última tanda corre desde las 16:34; después salen solas la política final, su gemelo sin estado y la prueba (las dos vueltas: tmux `VUELTA2`, `scripts_rl_vuelta2.sh`). Lectura secundaria por tipo de daño: `analysis/rescate_dano.py`. Falta la prueba con las 60 poblaciones que no vio; el rival difícil es la mezcla fija que repara y lo más probable ahí es un empate. Las poblaciones y los rivales de la segunda vuelta del péndulo ya corren (`14y7w0af0az_RESCATE59b_idp`) y no se abren hasta que la primera diga si toca. *Segundo entrenamiento declarado* (semillas 5101 a 5460), para después de la primera lectura y antes del 31: `analysis/rl_rescate_vez2.py entrena <robot>`, luego `prueba <robot>`; se lee con `analysis/lee_segundo.py`. Lo que un control independiente deja esperar: que rescate y le gane a repartir parejo; que mirar la red *haga falta*, poco probable, porque en el simulador una mezcla fija escrita a mano para reparar la red empata. Programas: `analysis/rl_rescate.py`, `rl_receta.py`, `genera_prueba.py`, `lee_rescate.py`; ensayo sin NEAT, `logs/trabajo/rl/rescate/esqueleto/ensayo.sh`. (4) Página privada con los gráficos: https://claude.ai/artifact/9gZu6r3QVFD23aAJZ7gjbC (fuente en `neat-snn/logs/trabajo/pagina24/`). (5) *Por qué el AOS sin estado ayuda sólo en el péndulo (sección 60, corregida a las 15:12; ver 60.4).* Mirada a 5863 redes viejas, más las cien mezclas, las 10 peores y el Ant; un programa independiente la rehízo. **Las corridas del péndulo llegan a su mejor nivel cuando a cada motor le llegan cerca de 6 de cada 10 sensores; las de Hopper y Walker2d, con 1 a 3 (corregido a las 17:50: es lo que la búsqueda encuentra, no lo que la tarea pide; lo que el péndulo no puede perder son tres señales).** Repartir parejo deja a cada motor con un quinto a un tercio (péndulo 32 %, Hopper 21, Walker2d 34); AP conserva 83, 70 y 57 %, y eso le gana a repartir parejo sólo en el péndulo. *AP conserva la red del comienzo, no repara una dañada.* Las neuronas ocultas no hacen falta en ninguno y sobre 32 dañan en los tres. *Error que tuvo la primera versión:* `ent_salida` contaba todo lo que entra al motor, no sólo sensores; la medida buena es `logs/trabajo/entradas/sensores.py` y las tablas, `corrige.py`. *Razón concreta para mirar la red:* «agregar conexión» casi nunca une un sensor con un motor si hay ocultas (100, 80 y 73 de cada 100 sin ocultas; 3, 7 y 13 con 11 a 32; ninguna con más de 100), así que en una red inflada hay que borrar neuronas primero y agregar conexiones después. La prueba de causa es la de tamaño que corre en xi (trabajo 1328772; Hopper y Walker2d, 360 corridas, no se leen hasta que estén todas; secciones 40 y 60, `analysis/tamano.py` y `tamano_porque.py`). **Lo que separa al péndulo (60.5, 24 dic, 15:44):** cada sensor llega a 2 motores en el péndulo, 6 en Hopper y 12 en Walker2d; si queda una parte *f* de esas conexiones, un sensor se pierde con probabilidad (1 − *f*)^motores. Desde las 10 peores mezclas se pierden 65, 42 y 13 % de los sensores (repartir parejo 45, 29 y 2; AP 7, 1 y 0), y seis de las 18 entradas del péndulo no tienen reemplazo. Una red inflada falla por lo mismo que una pelada. *Al lado siempre:* explica cerca de un tercio de lo que le falta a repartir parejo y la causa no está probada. La prueba de causa (las mismas cien mezclas con seis motores y con «ningún sensor suelto», binario R15) está en preparación en `logs/trabajo/motores/` y será la sección 61. La 60.6 agrega una predicción para la prueba de tamaño que corre en xi. Figura `results/figs_azar100/sensores_perdidos.png`. Faltan dos revisiones (`logs/trabajo/entradas/{literatura,control}`). Figuras `results/figs_azar100/aguante.png` y `sin_sensores.png` (noviembre, sin sensores de velocidad: péndulo 27.9 → 1.0 s, Hopper 10.9 → 6.5 m, Walker2d 9.5 → 11.0, Ant 47.1 → 47.8; si van a la tesis lo decide el autor). (6) *Sección 57 leída en el péndulo (57.1):* agregarle el tamaño al premio de AP (34.1 y 34.3 s) o ponerle estado dentro de la corrida (36.9) no lo mejora (36.9); faltan Hopper y Walker2d, en la cola. (7) *Otras lecturas del 24 en la tarde:* las cien mezclas en Walker2d (metodología 34.4): ahí la mezcla pesa menos que el azar entre semillas (0.9 contra 3.5 m) y ninguna queda bajo la mitad de repartir parejo; las neuronas ocultas casi nunca hacen falta en las 41 tareas corridas (cuaderno, 16:26), que es la razón de fondo para esperar un empate con la mejor regla fija; guion de la tesis reescrito con el rumbo actual (`docs/guion-tesis.md`); lector de la predicción 60.6, `analysis/tamano_hilos.py`. (8) *Agregado a las 16:52.* **El péndulo cae cuando su red pierde uno de tres sensores** (el ángulo entre las dos barras y la velocidad de giro de cada una; 60.5, puntos 9 y 10; `results/figs_azar100/tres_sensores.png`): en las cien mezclas fallan 221 de 380 redes y a 75 de cada 100 de ellas les falta uno; de las 159 que no fallan, a 2. **Rescatar es volver a conectarlos** (220 episodios de entrenamiento; sección 59, «Lectura del mecanismo»): los que los recuperan llegan a 24.0 s y los que no, a 2.9; con la red no inflada lo logra «agregar conexión» (95 de cada 100) y con la inflada «borrar neurona» (68 contra 8). Las 120 poblaciones de la prueba parten sin ellos. Lectores secundarios listos y probados antes de abrir la prueba: `analysis/rescate_camino.py` (cuánto se demora), `analysis/rescate_sensores.py` (cuántos los recuperan); los dos con `exportar` en mullo y `leer` aquí. **Hopper, 10 peores con sus líneas completas (35.3):** repartir parejo 13.4 m, igual que Optuna 13.5 y que la mejor mezcla fija conocida 13.3; partiendo de cero no queda espacio para que un AOS le gane ahí. En el peor de los tres robots, como fracción de Optuna: repartir parejo 0.46, AOS sin estado 0.89. Literatura revisada, con lo que la tesis puede y no puede afirmar: `docs/notes/literatura-sensores-y-operadores.md` (hay que citar GNARL, 1994; su forma de elegir la conexión nueva es un rival sin estado que se decide después de leer el rescate). (9) *Agregado a las 17:34.* **Con qué red termina la corrida va junto con quién gana (metodología 60.7; `results/figs_azar100/redes_sanas.png`).** Tres clases, medidas en la población final: le falta un sensor sin reemplazo, llena (más de 32 ocultas), sana. Terminan sanas, de cada 100: repartir parejo 0, 60 y 94; AP 90, 74 y 60; Optuna y Q-learning 100 en el péndulo. Entre las sanas el método casi no importa, salvo que AP rinde menos que repartir parejo en Hopper (12.9 contra 14.4 m) y en Walker2d (10.9 contra 11.9): ahí el premio de siempre estorba. **Rescate, péndulo:** la tabla final quedó anotada con su md5 antes de abrir la prueba (red inflada, borrar neurona; si no, agregar conexión) y la prueba corre desde las 17:14 (`RESCATE59v1_idp`; la segunda vuelta, `RESCATE59bv1_idp`, detrás). En Hopper rescatar también es volver a conectar los sensores sin reemplazo (altura y velocidad de avance). En las ramas H6 viejas, con la red pelada, AP los recupera en 10 de cada 100 y una tabla que mira la red en 90. **Sección 62 (escrita antes de abrir la prueba): cambiarle la señal al AOS.** Premiar lo que el operador le hace a la red del hijo (sensores que vuelven a llegar a un motor, neuronas que sobran), sin corridas previas y con los mismos números en los tres robots. Brazos: `qsana` (Q-learning tabular dentro de la corrida, el principal), `bsana` (su gemelo sin estado) y `apsana` (AP con la señal sumada). Binario R16 y programas en preparación, `logs/trabajo/sana/`. *Binario R15* (seis motores y sensores que no se sueltan) instalado y `VALIDADO` en mullo para la sección 61. (10) *Agregado a las 19:10.* **Rescate del péndulo, definitivo (120 redes dañadas, metodología 59.2):** seguir igual 1.8 s, repartir parejo 2.2, AOS sin estado (AP) 4.0, pasar a Optuna 15.2, **AOS con estado (Q-learning tabular) 20.5**, su gemelo que no mira la red 24.9, mezcla fija que repara escrita a mano 27.3. **El Q-learning rescata y el AOS sin estado no** (+16.5 s [+8.6, +24.3]); mirar la red no ayudó (−4.4 [−8.5, −0.3] contra su gemelo). Rescatar es volver a conectar tres señales: las redes que las recuperan llegan a 28.2 s y las que no, a 2.4; las recuperan 0 de cada 100 repartiendo parejo, 7 con AP y 78 con el Q-learning. Figura `results/figs_azar100/rescate59_camino.png`. **Sección 63** (rescatar corridas normales de NEAT, que terminan con unas 360 ocultas) en la cola de mullo desde las 18:36 (`14y7w0af0bz_SIEMPRE_idp`, 240 ramas); se lee una vez con `analysis/siempre.py`. Por qué la tabla pierde contra su gemelo: `logs/trabajo/rescate59/porque/`. *Segundo entrenamiento* del mismo Q-learning, en la cola desde las 18:40 y adelantado a las 21:33 (tmux `VEZ2`; `14y7w0af0bzf_RS0b_idp` y las tandas que siguen; `analysis/lee_segundo.py`); hasta leerlo no se escribe «el método rescata». **Sección 61, prueba de causa del péndulo** (600 medias corridas con seis y doce neuronas de motor y con ningún sensor suelto, binario R15), en la cola desde las 18:43 (`14y7w1h3`, `14y7w1h4`); se lee una sola vez, con todas, con `analysis/motores.py`. (11) *Agregado a las 20:37.* **El Q-learning tabular arregla corridas normales de NEAT (péndulo, metodología 63.1, primera semilla, 240 de 240 ramas).** 40 corridas con las tasas estándar que se llenaron de neuronas, un cuarto de corrida más: seguir igual 15.7 s, AOS sin estado (AP) 20.0, el mismo Q-learning sin mirar la red 24.0, repartir parejo 25.3, **AOS con estado (Q-learning) 29.8**, mezcla fija escrita a mano para reparar 31.6. Contra AP +9.8 s [+6.1, +13.5]; contra repartir parejo +4.5 [+0.6, +8.5]; contra su gemelo +5.8 [+1.9, +9.8], la primera vez que mirar la red da una diferencia a favor; contra la escrita a mano no se distingue. Vacía la red en 38 de 40; AP, en ninguna. *Al lado:* esas corridas ya habían tenido una red de 25.4 s, y empezar de nuevo da 36.4. Figura `results/figs_azar100/siempre.png`. *Corriendo en mullo:* la segunda semilla (`14y7w0af0bzc_SIEMPREb_idp`) y, agregada antes de abrir la prueba, una mezcla fija que borra tanto como la tabla (`14y7w0af0bzb_SIEMPREf_idp`): sin ella no se escribe «hace falta mirar la red». Se leen con `siempre.py exportar` en mullo y `leer` en el notebook, cada una cuando esté completa. *Segundo daño del péndulo que el tamaño no muestra:* cambiarle el tipo a una neurona de motor; en 4361 corridas viejas, 33 y 30 s con las dos de fábrica, 25 y 23 con una cambiada, 16 y 14 con las dos (`logs/trabajo/motores_tipo/`; en Walker2d no se repite). *Señal nueva (sección 62):* binario R16 instalado y `VALIDADO` en mullo (fuentes en `~/aoSNN_r16src`, no borrar); con el premio «red sana» y la regla de empates del NEAT original (`--tie-rule chica`) se sanaron 7 de 8 redes llenas, y con una sola de las dos cosas ninguna. **Si la tesis adopta esa regla de empates lo decide el autor.** La 62.1 se lanza apenas cierre su revisión (`logs/trabajo/sana/final/`). *Sección 64, ¿es casualidad lo del péndulo?:* seis robots de librería no usados en la tesis; la calibración está en la cola (`14y7w1h5a_SUITE0piloto` y siguientes), los pasos en `logs/trabajo/robots/final/lanzar.md`, y no se lee antes que la 61. (12) *Agregado a las 20:58.* **Los tres momentos (péndulo; metodología 59.3; `results/figs_azar100/tres_momentos.png`).** La misma tabla del Q-learning que rescata, puesta desde el inicio en las 10 peores mezclas, da 38.7 s y ninguna de 50 corridas fracasa (AP 36.9, empate). Con la red ya dañada a mitad de corrida, 20.5 contra 4.0 de AP; al final de una corrida normal que se llenó, 29.8 contra 20.0. *El AOS sin estado protege si está desde el comienzo, pero no repara; el AOS con estado hace las dos cosas.* Al lado: un robot, una tabla entrenada una vez, y la mezcla fija escrita a mano hace lo mismo o más en los dos momentos en que se corrió; desde el inicio está corriendo (`P10rep_idp`). (13) *Agregado a las 21:13.* **«Hace falta mirar la red» pierde su apoyo (63.1).** La mezcla fija que borra tanto como la tabla, leída con 40 de 40, da 32.8 s contra 29.8 de la tabla (−3.0 [−7.4, +1.3]): arreglar una corrida llena va junto con vaciarla, y para eso basta borrar bastante, se mire o no la red. Sigue en pie que el AOS con estado las arregla y AP no. La segunda semilla (`SIEMPREb_idp`, 160) decide con `siempre.py`. (14) *Agregado a las 21:29.* **Lo que cuesta correr cada red** (63.1; `scripts_costo_red.sh siempre`, `analysis/costo_lee.py`): en operaciones de sinapsis por segundo, la corrida normal que sigue igual 41 200, AP 18 200, el Q-learning 2 600 y la mezcla fija que borra lo mismo 1 300. *Por qué la tabla del rescate pierde contra las mezclas fijas:* 59.2, rehecha con el porqué (llega tarde; la diferencia con su gemelo es débil). *Idea en preparación, sección 66 («red liviana»):* donde la red sana está en una esquina (todos los sensores conectados y ninguna oculta) una mezcla fija que empuja hacia allá basta; para entregar una red con una parte de las conexiones sin soltar sensores haría falta mirar la red. En campeones viejos, Hopper y Walker2d rinden igual o más con 30 a 45 de cada 100 conexiones. Binario R17 y programas en `logs/trabajo/liviana/`; nada lanzado. *Sección 65, lo mismo que la 63 en Hopper y Walker2d:* en `logs/trabajo/siempre3/`, sin lanzar.

**2026-12-24, 11:54 — LAS 10 PEORES LEÍDAS EN LOS TRES ROBOTS Y LA SEGUNDA VERSIÓN DEL Q-LEARNING APRENDE EN EL PÉNDULO (completa la entrada de abajo; metodología 58.2 corregida).** (1) **10 peores mezclas, corridas enteras (mala / repartir parejo / AOS sin estado, AP):** péndulo 2.8 / 16.5 / 36.9 s; Hopper 6.0 / 13.4 / 12.3 m (AP contra parejo ×0.92 [0.84, 1.02]); Walker2d 8.0 / 11.7 / 10.4 m (×0.89 [0.77, 1.02]). AP rescata de la mezcla mala en los tres, pero en Hopper y Walker2d no supera a repartir parejo. Lo que comparten las 10 peores: borran demasiadas conexiones (en los tres) y en Walker2d además agregan demasiadas neuronas. (2) **Q-learning, versión 2 (premio a 10 tramos, `analysis/rl_pasos.py`), péndulo:** su primera tanda da 33.6 ± 1.4 s a media corrida (decidir al azar 15.8, versión 1 17.8), con 20 % de decisiones al azar; pide «agregar conexión» en todas las casillas, o sea que ahí no usa el estado. En Hopper y Walker2d pide «cambiar el signo», con efectos chicos (0.2 a 0.35 m). Entrena en mullo, tmux `RL`, los tres robots (`tail logs/rl/qn_*.out`); estuvo parado de 01:10 a 11:52. `P10rlqn_idp` y `TALLERqn_idp` están completas y **no se leen hasta que termine de entrenar**. (3) **HORIZONTE leída (150 redes × 7500 generaciones, péndulo):** NEAT estándar baja de 34.8 a 33.1 s con 19 veces las neuronas; con el controlador `mantiene` sube a 39.8; pasa la regla de la 43.1, que no se lanza todavía porque su brazo es el controlador descartado por el autor. (4) **Sección 40 en el péndulo (180/180):** el tamaño es causa: normal 37.1 s, 0.25 de las conexiones 17.0, 4 veces las neuronas 3.0. (5) Las corridas del controlador en Walker2d y Hopper pasaron al final de la cola (`15z_`). **No correr `rl_pasos.py prueba` en el notebook: lo dejó sin memoria y cerró VS Code; va en mullo.**

**2026-12-23, 23:21 — DECISIÓN DEL AUTOR (22:32): EL AOS CON ESTADO ES APRENDIZAJE POR REFUERZO CLÁSICO (Q-LEARNING TABULAR; SARSA Y PPO AL LADO), NI ÁRBOLES NI MW NI EL CONTROLADOR `mantiene` / `aprende`; Y AL AOS SIN ESTADO HAY QUE CAMBIARLE LA SEÑAL (reemplaza lo que digan las entradas de abajo sobre cuál es el AOS con estado; metodología 56 y 57, escritas con 0 corridas).** (1) **Q-learning tabular:** cada 75 generaciones elige el operador que recibe la mitad de los hijos; estado = neuronas y conexiones de la red en veces las iniciales (3 × 3 casillas); premio = cuánto subió el robot en ese tramo. Se entrena antes, por robot, en 260 medias corridas que no usan las cien mezclas, y se prueba en las 10 peores con las semillas de la sección 35. Va solo en mullo: tmux `RL` (`scripts_rl_entrena.sh q gemelo sarsa ppo`; `analysis/rl_aos.py`, `analysis/rl_ppo.py`), avance `tail logs/rl/*.out`, caídas `logs/rl/caidas.txt`, política final `data/politica/rl/<algo>_<robot>.txt`, prueba final `AR_P10rl<algo>_<robot>_<robot>`. (2) **Cuadro de 2 × 2 (sección 57):** señal de siempre o avance del robot, sin estado o con estado: `ap`, `ql` (Q-learning dentro de la corrida, binario R14), `rlgemelo`, `rlq`; al lado `premio10` y `premio100`, AP con el tamaño dentro del premio. (3) **Lo que ya se sabe, con corridas viejas:** ninguno de 23 premios por hijo orienta en los tres robots, porque compara hermanos de una misma red; el avance del robot sí ve el estado de la red en los tres, pero es tan ruidoso que no se aprende dentro de una sola corrida. AP le da a borrar neurona 75, 60 y 29 % de los hijos, que casi no le sirve al robot, y deja en el mínimo lo que sí sirve; agregar neurona daña en los tres y borrar conexión, en el péndulo y en Hopper (en Walker2d no es seguro: −0.4 m [−0.8, 0.2]) (`results/figs_azar100/que_empuja.png`, `analysis/fig_que_empuja.py`). (4) **Cola de mullo:** 65 archivos retirados a `logs/cola/retiradas/` (no se borra nada). Se quedan las 10 peores, H6b de Hopper, AP en las cien mezclas y, al final, la sección 40. La segunda vuelta de Walker2d, la elección de sus 10 y sus brazos siguen solos. (5) **R14** (`build/neat_snn_R14` en mullo, `VALIDADO` en los tres robots; fuentes en `~/aoSNN_r14src`, no borrar): R13 más `--selector q|sarsa` y el tamaño en duplicaciones para PPO. (6) Plazos estimados: Hopper, 10 peores sin Q-learning, madrugada del 24; Q-learning en el péndulo, mañana del 24; en los tres robots, entre la noche del 24 y el 25; gemelo, PPO y SARSA, 25 a 27.

**2026-12-23, 21:53 — PRUEBA NUEVA EN LA COLA: CIEN CONFIGURACIONES DE NEAT SORTEADAS, CON EL ROBOT (metodología 55), Y LA PRUEBA DE LA CAUSA PASA ADELANTE (completa la entrada de abajo).** (1) **Sección 55** (escrita con 0 corridas; 1720 medias corridas, semillas 1601–1700): las cien configuraciones de la sección 54, solas y con repartir parejo, red completa y sin tocarla, AOS sin estado (AP) y AOS con estado simple, en los tres robots; en el péndulo además no tocar la estructura, la mezcla de Optuna y la regla de Kennedy. Mide cuánto rinden y cuántas fracasan. *Ocupa el lugar de la 43.1 y del quinto brazo de Hopper,* que salen sin haber partido; `HORIZONTE` (xi) se lee igual, pero ya no decide si se lanza otra cosa. **Se espera que partir con la red completa y no tocar su estructura empate o gane por poco en el péndulo: hay que decirlo siempre al lado.** Archivos `14y7wn_z*_CONFROB_idp` y `14y7wu_CONFROB_*`; se lee con `analysis/conf_robot.py` (`exportar` en mullo, `leer` en el notebook) y `fig_conf_robot.py`, robot por robot y completo. (2) **Sección 40, redes del tamaño que se pida,** es la que dice si el tamaño es la causa y la única en que no basta con no tocar la estructura: el péndulo va detrás de las 10 peores de Walker2d (`14y7wk_TAMANO`) y los otros dos detrás de la sección 42 (`14y7wrz_TAMANO`); figura `analysis/fig_tamano.py`. *Si el piloto deja la primera versión* (`aprende`), en mullo `python3 scripts_version_cola.py --ya` pasa toda la cola a ella (metodología 53.3; sin `--ya` sólo cuenta) y dice lo que hay que hacer a mano. (3) **Metodología 53.2:** todos los programas de lectura están revisados; cambian el rescate de H6 y las lecturas que usan la línea de Optuna. Las líneas de referencia de Hopper corren justo detrás de sus 10 peores. (4) **La cuenta sin robot acierta en el péndulo y en Hopper exagera el daño más o menos al doble** (cuaderno, 17:30): de las predicciones de la sección 39 en Hopper hay que esperar la mitad.

**2026-12-23, 16:27 — EL AOS CON ESTADO SIMPLE NO HAY QUE REAJUSTARLO SI CAMBIA LA CONFIGURACIÓN DE NEAT, Y SEGUNDA REVISIÓN DE LOS PROGRAMAS DE LECTURA (completa la entrada de abajo).** (1) **Sección 54 leída (54.1; 600 corridas sin robot, 0 fallos):** en cien configuraciones de NEAT sorteadas (10 a 150 redes, especies, cruce, empates, red inicial, con y sin operadores que borren), con las mismas constantes la red se queda en el tamaño pedido en 91 [85, 96] con la segunda versión (`mantiene`) y en 97 con la primera (`aprende`, que persigue una zona). La mezcla sola, 5; SharpNEAT, 4; el AOS sin estado con el tamaño en el premio, 35; la regla de Kennedy (1999), 65. Con la red inicial completa no falla nunca (46 de 46). Con el robot, en el péndulo, mantiene el tamaño en 197 de 200 corridas de las cien mezclas (la mezcla sola, en 22; `analysis/conf_azar.py robot`, en mullo). *Decir al lado:* es sin robot, no dice cuánto rinde; y con operadores que borren la regla de Kennedy obedece en 64 de 66 y la segunda versión en 59, así que la ventaja está donde no se puede borrar (32 de 34 contra 1). Figura `neat-snn/results/figs_azar100/conf_azar.png`; en la página del autor y en el guion (paso 7). (2) **Metodología 53.1 (escrita con 0 corridas de las secciones 44, 48, 49 y 52):** los programas del premio, los rivales, Ant, la tabla, `malconf.py`, `mezcla_buena.py` y `suite.py` ya no escriben frases antes de que el piloto elija la versión; si la gemela sin estado es `reparar` corre una sola vez por robot; cambian la lectura 2 de Ant y la 1 de la sección 52. Si queda adoptada `aprende`, lo que le falta en el péndulo está en `data/ciclo/aprende/` (`RIVAL_idp.txt`, `MALOTROS.txt`; reemplazan a `RIVALa_idp.txt` y `MALOTROSa.txt`, que ya no existen). (3) **Cola de mullo:** 220 corridas de H6 no habrían partido nunca (esperaban marcas vacías); arreglado. H6b de Hopper, que pregunta si la mezcla que conviene depende de cómo está la red, pasó adelante (`14y7wce_H6b_hopper`, detrás de los pilotos).

**2026-12-23, 16:00 — BINARIO R13 (MISMOS NÚMEROS, MÁS RÁPIDO CON REDES INFLADAS) EN TODA LA COLA, Y EL PILOTO QUE ELIGE LA VERSIÓN DEL AOS CON ESTADO SIMPLE PASA ADELANTE (completa la entrada de abajo).** (1) **R13** (metodología 41.1): agregar una conexión recorría todas las conexiones por cada pareja de neuronas; corregido sin cambiar ningún resultado, `VALIDADO` en mullo (tres robots) y en xi (`results/motor_rapido/prueba_R13.log`). Reúne todas las opciones de R1 a R12 y `scripts_ciclo.sh`, `scripts_azar100.sh` y `scripts_suite.sh` lo usan siempre que exista; las fuentes están en `~/aoSNN_r13src` de cada cluster (no borrar) y, sin commit, en `src/operators.cpp`. (2) **Cola de mullo:** detrás de las 10 peores de Hopper van ahora `14y7wcc_PILm` y `14y7wcd_PILf`; al terminar, `python3 analysis/piloto_lectura.py exportar` en mullo y `adopcion` en el notebook deciden entre `mantiene` y `aprende` (sección 53; hace falta antes el nivel sano de Walker2d). El programa dice qué escribir en `data/politica/elegida.txt`, aquí y en mullo: la versión elegida y, mientras no se elija su gemela sin estado, `pendiente` en la segunda línea. Si gana `aprende`, lo que falta está en `data/ciclo/aprende/`. (3) **Sección 54, cien configuraciones de NEAT sin robot:** las 600 corridas están completas (`results/conf_azar.csv`); se lee con `analysis/conf_azar.py leer` cuando termine la revisión de los programas que faltaban (premio, rivales, Ant, tabla de la tesis, rescate, H6). (4) **Video** de las 10 peores mezclas del péndulo, solas y con el AOS con estado simple, en la página del autor; se hace con `render/dos_paneles.py` en mullo, y para Hopper y Walker2d el mismo programa dibuja una carrera.

**2026-12-23, 14:55 — EN HOPPER CASI CUALQUIER MEZCLA SIRVE (metodología 34.3), Y ANT CON EL AOS CON ESTADO SIMPLE PUESTO EN LAS DOS MÁQUINAS (completa la entrada de abajo).** (1) **Hopper, media corrida, referencias con 40 semillas:** repartir parejo 12.6 m, Optuna 11.5 (no se distinguen). De las cien mezclas al azar, 91 [81, 100] llegan al 80 % de la de Optuna (péndulo: 20 [8, 33]) y ninguna queda bajo la mitad (péndulo: 51). La predicción esperaba que importara más. Las 10 peores caminan 6.3 m en el filtro; descontado el azar, cerca de 8. Nivel de referencia de Hopper desde ahora: 12.6 m (`results/sano_media_corrida.txt`, aquí y en mullo). (2) **Ant** (sección 44): en xi parten solas a las 00:01 del 24 la comprobación del binario (1328565) y, si dice `VALIDADO`, las 10 corridas que faltaban de la mezcla de Optuna (1328566) y las 35 del AOS con estado simple (1328567); **entonces hay que cancelar a mano 1328321.** En mullo, `14y7wy_ANTes`. Se lee con `analysis/ant_simple.py`, una sola vez, con las 10 semillas. (3) Página del autor al día con Hopper.

**2026-12-23, 14:33 — LAS 10 PEORES DE HOPPER ELEGIDAS, LOS PROGRAMAS DE LECTURA REVISADOS ANTES DE LEER HOPPER Y WALKER2D (metodología 53, leerla antes de leer cualquier resultado), Y LA COLA DE MULLO LLENA HASTA EL 28 (completa las entradas de abajo; cuaderno, registro desde las 13:31).** (1) **Hopper, 10 peores:** m092 m056 m097 m051 m058 m047 m004 m050 m044 m001; 6.3 m en el filtro contra 11.8 de las cien. Las 10 terminan con la red deformada y 6 son también de las 10 peores del péndulo (por azar, 1; metodología 34.2). Su comparación con los AOS es lo primero de la cola (`14y7wcb*`, 250 corridas enteras, semillas nuevas); se espera de madrugada y se lee con `peores10.py exportar` en mullo y `leer` en el notebook. (2) **Sección 53:** cuatro revisores y cuatro verificadores probaron con datos inventados los programas de las secciones 35, 36, 39, 40, 42, 42.1, 43, 50 y H6b. Casi todos tenían fallas que podían cambiar una conclusión; están corregidos aquí y en mullo, y con el péndulo dan los mismos números. Lo que la regla dejaba abierto quedó fijado ahí. Antes de decidir nada en un robot hay que escribir su nivel de referencia con las 40 semillas: `python3 analysis/nivel_sano.py escribir <robot>`. (3) **Sección 52, rival nuevo:** el AOS sin estado (AP) con el tamaño de la red dentro del premio (`--premio-talla`, binario R12, `VALIDADO`; `analysis/premio.py`). Dice si lo que protege es tener un estado o sólo tener ese dato. (4) **Sección 40 corregida antes de correr:** en el péndulo los brazos que piden pocas conexiones no obedecían. (5) **Cola de mullo,** en orden: referencias de Hopper, filtro de Walker2d, 10 peores de Hopper, sección 39 en Hopper y Walker2d, 10 peores de Walker2d, pilotos, las cien mezclas con el AOS con estado simple encima en Hopper y Walker2d, 39.2, 52, 36.2, 40 y 42 del péndulo, 42 y 42.1 en los tres, rivales, 40 en los otros dos y la suite. El quinto brazo de Hopper espera en `logs/cola/retiradas/` a que se lea `HORIZONTE` (xi). Falta encolar: la comparación de la suite, H6b de Walker2d, la tabla (48), Ant (44) y, si toca, la 43.1. (6) **Para el autor:** inventario de todo lo probado desde octubre (`docs/notes/todo-lo-probado.md`: 71 AOS sin estado y 19 con estado) y guion de la tesis (`docs/guion-tesis.md`). (7) El AOS con estado de árboles aprende con el gasto de Optuna en el péndulo y no concluye en Hopper; el que sólo mira la mezcla ordena igual o mejor, y la tabla de Q-learning no aprende nada útil.

**2026-12-23, 12:46 — EN LOS TRES ROBOTS NEAT ESTÁNDAR DEJA DE MEJORAR CUANDO LA RED SE LLENA DE NEURONAS, Y UNA PRUEBA NUEVA PARA HOPPER Y WALKER2D QUE QUEDA CONDICIONADA (completa la entrada de abajo; cuaderno, punto 29 y registro desde las 12:37; metodología 42, 43.1 y 51).** (1) **Punto 29, con corridas viejas y sin regla previa** (20 redes, 7500 generaciones, 20 semillas; figura `neat-snn/results/figs_azar100/se_estanca.png`, `analysis/fig_se_estanca.py`): entre la mitad y el final de la corrida NEAT con las tasas estándar pasa de 11.9 a 9.6 s, de 8.1 a 8.3 m y de 6.2 a 6.5 m, con unas 400 neuronas en los tres robots; en Walker2d la uniforme, con 55, sigue subiendo hasta 11.2 m. **Conservar el tamaño hace falta pero no alcanza:** en Hopper y Walker2d la uniforme y la cargada a los pesos lo conservan las dos y difieren en 2 a 3 m. Por eso la predicción para NEAT estándar con el AOS con estado simple encima es modesta (×1.10 en Hopper, ×1.15 en Walker2d; sección 42). (2) **Sección 43.1, escrita con 0 corridas:** población de 150 redes y 7500 generaciones en Hopper y Walker2d (80 corridas, unas 18 horas de mullo entero, semillas 1381–1390). Se lanza **sólo si** en el péndulo (`HORIZONTE`, xi 1328443, se lee con `analysis/horizonte.py` al terminar) la ventaja del AOS con estado crece con las generaciones; toma el lugar del quinto brazo de Hopper (`P10uni_hopper`), que si no se lanza corre como estaba escrito. Tiene que partir antes del 29 de diciembre. (3) **Sección 42.1, escrita con 0 corridas: «sin afinar nada».** Repartir parejo con el AOS con estado simple encima contra NEAT con las tasas estándar, en los tres robots (`data/ciclo/PAREJO.txt`, 360 corridas, `analysis/parejo.py`); va después de la sección 42 y entra a la 51 como titular 2 bis. La suite (sección 50) lleva dos brazos más por lo mismo. (4) **Figuras nuevas:** `como_trabaja.png` (el mismo método frena una red que se infla y sostiene una que se vacía) y `quien_se_hunde.png` (se llena con Hopper y Walker2d; `analysis/fig_hunde.py`). Página del autor actualizada. (5) `HORIZONTE` no cabe en 16 horas: los trabajos 1328550 a 1328562 de xi retoman solos lo que se corte.

**2026-12-23, 12:27 — HOPPER, PRIMERA VUELTA DE LAS CIEN MEZCLAS: IMPORTA BASTANTE MENOS QUE EN EL PÉNDULO, Y DOS PREDICCIONES NO PASAN SU REGLA (completa la entrada de abajo; metodología 34.1; cuaderno, registro de esta hora).** (1) **Hopper, media corrida, 2 semillas por mezcla, 200 de 200:** promedio 11.8 m, de 3.9 a 15.7; el desvío entre mezclas (1.6 m) es menor que entre semillas (2.8). Las que deforman la red caminan 10.9 m y las que la conservan 13.2 (×1.21 [1.13, 1.30]; en el péndulo ×2.37). La forma de la red explica 50 % [23, 100] y la
calculada sin robot 75 % [43, 100]: **no pasan** (piso pedido, 50 %). Elegir sin robot da +1.2 m [+0.1, +2.2]. No hay calendario que probar (H8). (2) **Todavía no se puede decir si «cualquier mezcla sirve» en Hopper:** faltan las 40 semillas de la uniforme y de Optuna, que ahora corren justo después de la segunda vuelta (`14y7ca`, y `14y7wca` en Walker2d; antes `14y7x` y `14y7y`). (3) Las 10 peores salen solas al terminar la segunda vuelta (`14y7c`); traer todo con `neat-snn/logs/trabajo/cierre_robot.sh hopper`.
(4) **H6b de Hopper** sorteada y en la cola (`14y9mb_H6b_hopper`, 120). (5) La semilla 801 de xi no se terminó: se cortó a las 05:52 con 42 exámenes y no entra en nada.

**2026-12-23, 11:59 — LOS CÁLCULOS SE REHICIERON DESDE CERO, LO QUE LA TESIS DIRÁ EN CADA CASO QUEDÓ ESCRITO ANTES DE LEER HOPPER Y WALKER2D (metodología 51), Y PRUEBAS NUEVAS EN LA COLA (completa las entradas de abajo; cuaderno, registro de esta hora).** (1) **Revisión:** seis programas independientes rehicieron desde las corridas crudas las 10 peores, las cien mezclas, H6, la cuenta del
tamaño y el algoritmo. Todos los números salen iguales; varias frases decían de más y se corrigieron aquí, en la metodología (35.2, 47) y en el cuaderno. *Frases permitidas:* «podar ayuda a una red inflada y deja de ayudar a una pelada»; «una corrida con el AOS con estado simple da una red como la mejor de 4 corridas con mezclas al azar»; del tamaño, «va junto con» y no «porque», hasta leer la sección 40. (2) **La cuenta del tamaño
(neuronas ocultas = (agregar − borrar) × generaciones) no vale cuando se agrega lo mismo que se borra:** la uniforme termina con unas 330 neuronas ocultas en el péndulo. (3) **Con 150 redes y 1000 generaciones, que son las mismas evaluaciones, el problema casi desaparece:** péndulo, tasas estándar 36.3 s contra 22.8 con 20 redes. Decir «pocas redes y corrida larga», no «recursos limitados» a secas. (4) **36.1:** el algoritmo exacto del
AOS con estado simple (`mantiene`) y de dónde sale cada número suyo. (5) **En la cola de mullo, sólo péndulo:** 39.2, tres AOS sin estado más y las reglas publicadas en las dos malas configuraciones (`14y7wo_MALOTROS`, `malconf.py otros`); 36.2, ¿empeora una mezcla que ya era buena? (`14y7wp_BUENAopt_idp` y `BUENAseis_idp`, `analysis/mezcla_buena.py`); 40, tamaño a pedido, la prueba de la causa (`14y7wq_TAMANO`, `analysis/tamano.py`). (6) **H6b** reemplaza a
las semillas extra de H6 en Hopper y Walker2d: 10 redes infladas y 10 peladas, cada una de una mezcla distinta, con la uniforme al lado (`analysis/h6b.py elegir <robot>` en mullo cuando el filtro del robot termine). H7 se retiró sin partir. (7) **Para leer un robot recién cuando esté completo:** `neat-snn/logs/trabajo/cierre_robot.sh <robot>` ya no deja en el notebook los robots a medias. (8) **Conviene que el autor haga un commit de la metodología y
el cuaderno antes de que se lean Hopper y Walker2d,** para que quede constancia de que las reglas son anteriores; mientras tanto hay copia con fecha y md5 en mullo, `neat-snn/logs/reglas/`.

**2026-12-23, 11:19 — PRIMERA SITUACIÓN EN QUE EL AOS CON ESTADO GANA Y EL AOS SIN ESTADO SE HUNDE (péndulo; metodología 39.1), Y LAS 10 PEORES DEL PÉNDULO COMPLETAS (completa las entradas de abajo; cuaderno, registro desde las 11:04).** (1) **Otras malas configuraciones, péndulo, media corrida, 10 semillas, segundos:** sin operadores que borren (como el NEAT original), AOS sin estado 6.3, **AOS con estado simple 35.0**, uniforme 24.9, tasas de NEAT 2002 13.1, no tocar la
estructura 34.7; con la red inicial casi sin conexiones, 11.6, **27.9**, 2.1, 2.6 y 0.6. El AOS sin estado rescataba en el péndulo porque su premio favorece borrar y eso le deja la red chica; si no puede borrar, o si la red necesita crecer, falla. Quien ya sabe cuál es el problema puede armar una mezcla fija para él (32.4 y 31.0; con la red rala basta con ella, y sin operadores que borren no se separan): decirlo al lado. Es un robot. **La misma prueba está en la cola de mullo para Hopper y Walker2d** (`14y7wd_MALCONF`,
`14y7wda_MALCONFa`), antes de las 10 peores de Hopper; se lee con `analysis/malconf.py leer mantiene` (en mullo, `exportar` primero; el CSV del péndulo sale de xi) y con la lectura 8, «¿hay un solo método que no se hunda en ninguna de las tres situaciones?». (2) **10 peores mezclas del péndulo, 380 de 380:** AOS sin estado 36.9 s, supera a la uniforme (×2.47, 99 % [1.44, 4.24]) y a NEAT estándar (×1.45). Los cuatro AOS y Optuna terminan con 20 a 23 neuronas; la uniforme y las tasas
estándar, con unas 390. (3) **El AOS con estado simple ahorra afinado en el péndulo:** desde una mezcla cualquiera (32.6 s a media corrida) una corrida con él da una red como la mejor de 4 corridas con mezclas al azar [3, 5] (corregido a las 11:51; decía 50 mezclas con piso en 13, que sólo vale para quien elige una mezcla y la vuelve a correr; `analysis/azar100_afinar.py`). (4) H8 en el péndulo: las mezclas buenas al principio son las mismas que al final; cambiar daría a lo más 1.6 s. (5) Página del autor actualizada.

**2026-12-23, 10:53 — RIVALES PUBLICADOS Y SUITE CORREGIDOS TRAS UNA REVISIÓN, BINARIO R11, Y COLA DE MULLO REORDENADA (completa la entrada de abajo; cuaderno, registro de esta hora).** (1) **R11** instalado y validado en mullo (`results/motor_rapido/prueba_R11.log`; fuentes en `~/aoSNN_r11src`): la regla de SharpNEAT tal como está en su código (`--forma-modo sharpneat`), la de Kennedy y Giraud-Carrier con el mismo tamaño pedido que la nuestra, y `--init-exacta`. R9 y R10 no se usan. Los dos rivales entran a la **tabla principal** (sección 42, `data/ciclo/USUALr.txt`, los tres robots); en el péndulo desde mezclas malas, `RIVAL_idp.txt` (sección 49, reemplaza a `TALLA_idp`), que espera a saber qué versión del AOS con estado simple queda. (2) **Suite de Gymnasium** (sección 50): la calibración ya está en la cola (`14y7z*`, sigue sola). Trampa encontrada: en mullo el idioma es español y `awk` y `sort` leen «-7.61» como «-7»; todo guion que los use necesita `export LC_ALL=C`. (3) **Cola:** al terminar cada filtro parten primero, juntos, los brazos que deciden las 10 peores (`14y7we*` Hopper, `14y7wj*` Walker2d) y después lo demás; las corridas de las que depende el paso siguiente van con más hebras (`scripts_mullo_acelera.py <archivo de la cola> 6:2.0 4:1.2`; el resultado no cambia). Estimado, si nadie más ocupa mullo: Hopper en la noche del 23, Walker2d el 24 cerca de mediodía.

**2026-12-23, 10:15 — LAS 10 PEORES DEL PÉNDULO LEÍDAS Y LAS CIEN MEZCLAS CON EL AOS CON ESTADO SIMPLE ENCIMA (completa las entradas de abajo; cuaderno, registro desde las 09:51; metodología 35.2).** (1) **10 peores mezclas, péndulo, corridas enteras con semillas nuevas, segundos en pie:** la mezcla mala 2.8, la uniforme 16.5, NEAT con las tasas estándar 25.4, AOS con estado (árboles) 34.4, AOS con estado simple 35.8 (`mantiene`; la primera versión 32.3), AOS sin estado 36.8 (faltan 2 de 50), Optuna 36.0. Los tres AOS con estado superan a la uniforme (99 %). **Hay que decir al lado que en el péndulo el AOS sin estado y el simple no se distinguen** (×0.97 [0.87, 1.08]) y que los AOS van puestos desde la primera generación: esto mide cuánto protegen, no un rescate a mitad de camino. Gráfico con las dos cotas que pidió el profesor: `neat-snn/results/figs_azar100/peores10_simple.png`. (2) **Las cien mezclas con el AOS con estado simple encima, péndulo:** el promedio pasa de 18.4 a 32.6 s y las corridas que fracasan (bajo la mitad de Optuna) de 103 a 12 de 200. No se dice «da lo mismo con qué mezcla se parta»: se dice «pesa mucho menos». (3) **H6 también pasa en el péndulo** con 20 semillas (+6.4 s [+3.4, +9.6]): en los tres robots podar ayuda a una red inflada y deja de ayudar a una pelada (frase corregida a las 11:51). (4) **Página para el autor:** https://claude.ai/artifact/MfXcxyBvbgsdhH41ACbzQ7 (privada; se arma con `neat-snn/logs/trabajo/pagina/construye.py` y se actualiza al terminar Hopper y Walker2d). (5) **Corriendo en mullo:** filtro de las cien mezclas en Hopper y en Walker2d; después eligen las 25 y las 10 peores solas y parte su comparación. (6) **Los rivales publicados y la suite (secciones 49 y 50) siguen sin lanzarse:** la revisión del diseño pidió darle a la regla de Kennedy el mismo tamaño pedido que a la nuestra, usar semillas nuevas y llevar los rivales a la tabla principal.

**2026-12-23, 08:01 — RIVALES PUBLICADOS LISTOS, POR QUÉ LA SELECCIÓN NO FRENA EL TAMAÑO, Y LA PRUEBA EN TODAS LAS TAREAS MuJoCo DE GYMNASIUM ESCRITA (completa la entrada de abajo; cuaderno, puntos 27 y 28 y registro desde las 07:29).** (1) **Punto 28, medido en 3469 corridas:** las 20 redes de una población difieren en ±1 a 2 % de neuronas y su tamaño no se relaciona con el puntaje; crecen todas juntas, así que la selección no tiene con qué elegir (figura `neat-snn/results/figs_azar100/crecen_juntas.png`, `analysis/quien_mueve.py`). (2) **Punto 27:** las redes del AOS con estado de árboles rinden más y activan 12, 8 y 2.4 veces menos sinapsis por segundo que las de NEAT estándar (péndulo, Hopper, Walker2d); con el simple se mide solo, `bash scripts_costo_red.sh usual|pedido|suite` en mullo y los lectores `usual.py` y `suite.py`. (3) **Literatura comprobada:** `docs/notes/trabajos-relacionados-tamano.md` (qué se puede y qué no se puede afirmar). (4) **Sección 49, rivales publicados** (reemplaza a `FASES_idp`): la regla del SharpNEAT de hoy, la de Green, la de Kennedy red por red y nuestro método sin aprender; `data/ciclo/RIVAL_idp.txt`, binario R10, `VALIDADO` en mullo (`results/motor_rapido/prueba_R10.log`; fuentes en `~/aoSNN_r10src`). (5) **Sección 50, la suite:** InvertedPendulum, Swimmer, HalfCheetah, Reacher, Pusher y Ant, las tareas que no se usaron para diseñar el método, con la receta de la fase 0 y los cuatro brazos de la sección 42 (`scripts_suite.sh`, `fenotipo_suite.sh`, `data/ciclo/SUITE.txt` y `SUITEant.txt`, `analysis/suite.py`). (6) **Sección 48, archivos y lector listos:** `data/ciclo/TABLAap_{lim,amp}.txt`, `TABLAes_{lim,amp}.txt`, `analysis/tabla_tesis.py`. Nada de (4), (5) y (6) está lanzado a esta hora: los rivales y la suite esperan una revisión del código.

**2026-12-23, 07:24 — PODAR AYUDA A UNA RED INFLADA Y DEJA DE AYUDAR A UNA PELADA, TAMBIÉN EN HOPPER Y WALKER2D (H6 leída; título corregido a las 11:51: decía que el estado importa para elegir operador, y eso falta probarlo con H6b), Y LO QUE GANA CUALQUIER AOS VA JUNTO CON CUÁNTO ARREGLA EL TAMAÑO DE LA RED (completa la entrada de abajo; cuaderno, punto 26 y registro desde las 07:01).** (1) **H6:** se dañaron poblaciones de dos formas (red inflada, red pelada) y se siguió cada una con una mezcla que poda y otra que agrega. La ventaja de podar sobre agregar cambia con el daño: +2.8 m en Hopper (intervalo de 99 % [+0.4, +5.4]) y +4.4 m en Walker2d ([+1.5, +7.3]); en el péndulo +6.4 s con 20 semillas. Falta comparar con la uniforme en Hopper y Walker2d para decir que mirar el estado sirve (H6b). En el péndulo, con la red inflada, la uniforme rinde 9.6 s más que la mezcla de Optuna, sin achicar la red. (2) **Punto 26:** en 63 comparaciones viejas (AP, variante MW y árboles contra su mezcla fija) la ganancia va junto con el tamaño de la red (correlación 0.79 [0.69, 0.89]); de dos AOS con la misma partida gana el que mejor lo mantiene en 15 de 17. El AOS con estado de árboles había aprendido solo a mantener las neuronas, no las conexiones. Figura `neat-snn/results/figs_azar100/gana_tamano.png`. (3) **Pruebas nuevas, con su regla escrita:** 47, rescate a mitad de la carrera de las 25 peores mezclas (`data/ciclo/RESCATE_idp.txt`, 350 corridas, `analysis/rescate_media.py`); 48, la tabla de la tesis con AP y el AOS con estado simple en las semillas del de árboles (580 corridas, por lanzar cuando se sepa qué versión queda); 49, el rival publicado, la búsqueda por fases de Green (2004; `--forma-modo fases`, binario R9; `data/ciclo/FASES_idp.txt`). (4) **Novedad, corregido:** elegir operadores según el tamaño ya existe (Kennedy y Giraud-Carrier 1999 en programación genética; Green 2004 en NEAT). Lo nuestro es la cuenta del tamaño, la evidencia de que eso es lo que ganaban los AOS, y un método que aprende qué hace cada operador y corrige sólo lo justo. (5) **Cola de mullo reordenada a las 07:17:** después de las 10 peores del péndulo van el filtro de Hopper y el de Walker2d, y las pruebas sueltas del péndulo (cien mezclas con el AOS encima, NEAT estándar con y sin AOS, rescate) pasan detrás de los pilotos de Hopper y Walker2d. Las 10 peores de Walker2d salen como `14zd7*`.

**2026-12-23, 06:55 — ESTADO DE LA NOCHE: EL PÉNDULO CONFIRMÓ POR QUÉ UNA MEZCLA ES MALA, SUS 10 PEORES YA ESTÁN ELEGIDAS Y COMPARÁNDOSE, Y HAY SEGUNDA VERSIÓN DEL AOS CON ESTADO SIMPLE (cuaderno, registro desde las 04:16; metodología, secciones 34 a 46).** (1) **Filtro del péndulo, completo** (0 fallos): las cien mezclas van de 2.0 a 39.3 s, mediana 17.7; Optuna 36.4 con 40 semillas (decía 38.1, con 2). **Las 10 peores** (elegidas por el programa a las 06:13): m092 m007 m056 m086 m097 m001 m024 m058 m034 m050, 2.6 s en promedio con 6 semillas; gráfico con las dos cotas, `neat-snn/results/figs_azar100/cien_mezclas.png`. Su comparación con los AOS corre en mullo (380 corridas) y se lee con `analysis/peores10.py` y `fig_peores10.py`. Dos predicciones escritas antes pasan: la forma de la red explica de qué depende el nivel (correlación +0.85) y se puede predecir **sin correr el robot** (+0.80; NEAT con puntaje al azar más una recta vieja). Fuera de su tamaño terminan 69 de las cien: 12.9 s contra 30.6. **Elegir sin robot:** las 10 mezclas que esa predicción pone arriba promedian 31.8 s (las cien, 18.4); regla escrita para Hopper y Walker2d. (2) **Piloto del péndulo** (leído a las 04:50 y 06:34, antes que Hopper y Walker2d), en fracción de los 34.0 s que se usaban de referencia: primera versión (`aprende`) 0.90, segunda (`mantiene`) 1.02, mezclas fijas corregidas a mano (`congelar`, `cuidar`, `reparar`) 1.02–1.05. Con los 36.4 s definitivos, `mantiene` y `congelar` quedan en 0.95. (3) **Segunda versión, `mantiene`** (binario R6): *a cada hijo se le sortea el operador con la mezcla más parecida a la tuya que acerca la red al tamaño pedido* (algoritmo exacto en la metodología, 36.1). Regla escrita a las 05:16: reemplaza a `aprende` sólo si en su peor robot queda 0.05 arriba y en ninguno 0.05 abajo; no habrá tercera versión antes de leer las secciones 35 y 36. (4) **Motor rápido** R5 y R6: los mismos números bit a bit, validado en mullo y en xi (sección 41). (5) **H5 leída: AP sigue igual que en la fase 1**; corregirle el defecto no lo mejora (péndulo ×0.85 [0.67, 1.00], Hopper ×0.91, Walker2d ×0.96). `permiso_P10.txt` ya está escrito en las dos máquinas. **Secciones nuevas:** 40, tamaño a pedido (prueba de causa); 42, NEAT con las tasas que se usan, con y sin AOS sin estado y con estado (la comparación más simple de contar); 43, ¿población chica o corrida larga?; 44, Ant (su tamaño de red, calculado sin robot, calza con el real: correlación 0.996 en 105 corridas); 45, ¿y si el tamaño se cuida al elegir padres? (`--talla`, binario R7); 46, ¿es cosa de las neuronas de pulsos? (`--neuronas tasa`, binario R8). (6) **Relectura de octubre y noviembre** (`analysis/meta_tamano.py`): el AOS sin estado (variante MW) ganaba donde dejaba la red más chica (correlación −0.72 en 22 comparaciones con episodios nuevos) y empataba donde no le cambiaba el tamaño, como en Walker2d y HalfCheetah. (7) **Máquinas:** mullo corre el filtro completo de los tres robots y lo que sigue, solo (tmux `COLA` y `TOPE`; ver `python3 scripts_mullo_cola.py --ver`); xi, `MALCONF` del péndulo (1328390 y, con el AOS sin estado, 1328482) y `HORIZONTE` (1328443), que se leen solas; Ant sigue en las dos (mullo tmux `ANT_R5`, xi 1328001). Después vienen, solas: las cien mezclas con el AOS con estado encima (`CIEN`), NEAT estándar con y sin AOS (`USUAL`), el filtro de Hopper, los pilotos en Hopper y Walker2d, y el filtro de Walker2d. (8) **Lo que hay que declarar en la tesis:** `mantiene` se diseñó mirando el piloto del péndulo; `congelar` (no tocar la estructura) es un rival más simple que en el péndulo rinde igual, y donde no puede funcionar es si la red inicial es mala (sección 39) o si se quiere otro tamaño (sección 40).

**2026-12-23, 03:20 — EL AOS CON ESTADO SIMPLE DE LA TESIS ES `aprende`, Y HAY UNA CUENTA QUE EXPLICA EL TAMAÑO DE LA RED (cuaderno `docs/notes/autoresearch-aos.md`, puntos 12 a 21 de «Por qué tiene sentido mirar el tamaño» y la sección de las 02:46; metodología 36 y 39; ningún examen nuevo leído).** (1) **AOS con estado `aprende`** (`--selector forma --op-mask`, binario `build/neat_snn_R3`, mismo comando en todos los robots, sin corridas previas): mira cuántas neuronas y conexiones tiene la red en veces la inicial, aprende mirando a los hijos qué le hace cada operador, y si la red se sale de su zona (más de 1.1 veces las neuronas, menos de 0.8 o más de 1.5 veces las conexiones) le da a la mitad de los hijos el operador que la devuelve. Frase: *la selección cuida el fitness; el AOS cuida lo que la selección no puede ver*. Quedó elegido a las 02:58, antes de leer nada; termostato, tabla y rescate son sólo comparación. En la cola de mullo: piloto `14y5b5_PILf_idp` y `14zd5a_PILf`, redes dañadas de H6 `14y5d1zzz`, `14y9h4`, `14y9w4`. **Corrige la entrada de abajo:** una mezcla fija que empuja hacia la red inicial (`reparar`, `cuidar`) también puede parar, así que es el rival sin estado que hay que ganar o empatar; si empata se dice. (2) **Neuronas ocultas = (probabilidad de agregar − probabilidad de borrar) × generaciones.** En 2132 corridas viejas de 14 tareas con 30 conexiones iniciales o más, lo medido es 0.99 veces la cuenta (80 de cada 100 grupos entre 0.80 y 1.35). En redes más chicas frenan las especies, no la tarea; sin tarea, con el puntaje al azar, sale lo mismo, y en neat-python también. Por eso las tasas estándar de NEAT, pensadas para corridas de unas 30 generaciones, inflan la red en las de 7500. Figura `neat-snn/results/figs_azar100/ley_tamano.png`. (3) **Trampa:** la línea «operators» de `config.txt` trae siempre las tasas por defecto; las de verdad están en `ops.csv`. (4) Cola de mullo a las 03:18: 186 de 204 del filtro del péndulo, 0 fallos.

**2026-12-23, 01:27 — LA FORMA DE LA RED EXPLICA QUÉ MEZCLAS SON MALAS, Y EL AOS CON ESTADO SIMPLE PASA A SER UNA TABLA QUE SE LEE (cuaderno `docs/notes/autoresearch-aos.md`; metodología 36 a 38; nada de esto se apoya en exámenes nuevos).** (1) *Corridas viejas:* con tres números de la forma de la red (cuánto crecieron las neuronas, cuánto crecieron y cuánto se perdieron las conexiones) una recta predice el nivel de mezclas que no vio, casi hasta donde el azar lo permite (R² 0.70 / 0.57 / 0.42 en péndulo, Hopper y Walker2d, de un máximo de 0.89 / 0.58 / 0.45). Si la red conserva su forma (hasta 1.1 veces las neuronas iniciales, entre 0.67 y 1.5 veces las conexiones), casi cualquier mezcla llega a 0.93–1.00 de Optuna. La selección y el crédito de un AOS sin estado no lo ven, porque daña a las 20 redes por igual. AP, además, falla por otra cosa: su premio favorece los cambios chicos. La predicción quedó congelada para las 100 mezclas (`analysis/azar100_tamano.py leer`). (2) **AOS con estado = tabla sin memoria** según la forma de la red. *Prevenir* (desde el inicio): sección 37, 243 corridas con tablas sorteadas (`14zd5_TABLAS`), que se aprende sola y dice si hace falta mirar el estado; el termostato `tamano.txt` queda superado (acumulaba correcciones). *Rescatar* (población ya dañada): brazo `rescate` en H6 (`14y5d1z`, `14y9h`, `14y9w`; lectura `analysis/h6_estado.py --rescate`): las mezclas fijas arreglan la red pero se pasan de largo (podar: de 378 neuronas y 789 conexiones a 28 y 10; agregar: de 10 conexiones a 1237), y una tabla que mira la red puede parar (corregido a las 02:28: una mezcla fija que empuja hacia la red inicial también puede; ver la entrada de arriba). (3) *Empates en el cruce* (sección 38, `14y5a9_EMPATES`, binario `build/neat_snn_R2`, opción `--tie-rule chica`): en el péndulo la uniforme se infla porque, cuando los dos padres empatan, nuestro cruce le pasa al hijo los genes de los dos; el NEAT original deja sólo los del más chico. Si explica lo mal que rinde la uniforme ahí, hay que decidir con el autor si se repite el péndulo. (4) Orden de la cola de mullo: las 10 peores del péndulo, H6 en el péndulo, semilla 802 de Hopper, comparación del péndulo, H6 en Hopper y Walker2d, filtro de Walker2d, tablas, y el resto.

**2026-12-23, 00:25 — QUÉ HACE MALA A UNA MEZCLA, Y UN AOS CON ESTADO SIMPLE EN PILOTO (cuaderno `docs/notes/autoresearch-aos.md`; metodología 35.1 y 36, escritas sin leer ninguna corrida nueva).** (1) En las mezclas fijas viejas (43 en el péndulo, 38 y 38 en los robots) importa cuántas neuronas se agregan por cada una que se borra: si la red conserva su tamaño, 31.0 s, 11.1 m y 9.1 m a media corrida; si no, 11.7 s, 8.0 m y 7.2 m; las 8 peores de cada robot terminan todas fuera de su tamaño. Las 100 mezclas lo ponen a prueba (`analysis/azar100_tamano.py`). (2) **AOS con estado simple = termostato del tamaño de la red** (`neat-snn/data/politica/tamano.txt`, opción `--policy`, decide cada 75 generaciones, sin corridas previas, igual en los tres robots); al lado va su gemela sin estado, «equilibrada». Piloto en la cola de mullo: `14y5b_PILa_idp` y `14y5cz_PILb` (semillas 1361–1370). Si pasa su regla: las 100 mezclas con el método encima (sección 36) y un brazo más en las 10 peores. **La versión que aprende su tabla sola** ya está en la cola (`14y5z_TABLAS`, 243 medias corridas con tablas sorteadas; metodología 37; lectura `analysis/tablas_sorteadas.py`): dice qué conviene hacer en cada casilla, si hace falta mirar el estado y qué saca Q-learning tabular con las mismas corridas. (3) **Medida nueva: de cada 100 corridas, cuántas fracasan** (bajo la mitad de Optuna, promedio de los tres robots; `analysis/fracasos.py`): mezcla al azar 37, NEAT estándar 27, uniforme 24, AOS sin estado (AP) 14, cargada a los pesos 10, AOS con estado 2, Optuna 2. Son corridas viejas; se confirma en la sección 35.1 con dos controles nuevos, NEAT 2002 y «pesos» (`14zt` a `14zv`). (4) AP pierde en Hopper y Walker2d porque parte lento (recorta `perturb_w` y gasta 30 a 73 % en borrar neurona), no porque dañe la red.

**2026-12-22, 23:15 — RUMBO NUEVO DEL AUTOR PARA EL AOS CON ESTADO (completa la entrada de abajo).** Pidió no exigir que el AOS con estado gaste menos que Optuna, sino que sea «un AOS con estado con sentido»: el crítico de árboles le parece «demasiado rebuscado». Orden: (1) las 10 peores de las 100 mezclas en los tres robots (el péndulo primero, porque ahí se nota); (2) un AOS con estado simple; (3) buscar libremente «una nueva forma en que sí se logre que el AOS sea protagonista», con el notebook, xi y mullo. Dos planes en estudio, sin corridas todavía: **plan T**, una tabla legible (filas: red pelada / normal / inflada; columnas: grupo de operadores que se refuerza) aprendida con Q-learning tabular o Monte Carlo, usando `--policy` y `--adopt` del binario R1 y las poblaciones que guarda el filtro, con un gemelo sin estado al lado; **plan B**, los mismos métodos en todas las tareas MuJoCo de Gymnasium salvo los humanoides. Regla de cada uno en la metodología antes de lanzar. En mullo, los archivos del péndulo se llaman ahora `14y5a` a `14y5g` y van primero (desde las 23:30 la cola adelanta lo de más prioridad y pone en pausa, sin perder nada, lo de menos: las corridas de Walker2d del filtro, `14za`, siguen cuando haya lugar); las ramas de H6 que quedan, `14y6a` a `14y6d` (cambiado el 23 dic, 00:28). La semilla 802 de Hopper corre en mullo (`14y5d2`) y se lleva a xi con `bash neat-snn/scripts_azar100_sync.sh 1328262 logs/tasks_AZ100_filtro_20261222_190055.txt "802"` desde el notebook. La comparación de las 10 peores parte sola sin el AOS sin estado; sus corridas esperan `data/ciclo/permiso_P10.txt`, que se escribe con H5 leída.

**2026-12-22, 22:45 — CICLO DE INVESTIGACIÓN AUTÓNOMO EN MARCHA (pedido del autor: «avances de manera indefinida… monitorees y revises; lo primero las peores mezclas, luego el AOS con estado, y en paralelo investigar qué opciones hay para que el AOS tenga sentido en Hopper o Walker2d»; commits y push sólo del autor). Cuaderno con hipótesis, reglas y registro: `docs/notes/autoresearch-aos.md` (leerlo primero).** Corriendo: (1) **filtro de las 100 mezclas** (sección 34 de la metodología), a media corrida, cada robot en una sola máquina: **Hopper en xi** (1328262, 204 corridas; coordinador 1328263; referencias 1328266, 76; la semilla 802 corre además en mullo, archivo `14y5d2`, y se copia a xi), **Walker2d en mullo** (archivos `14za` a `14zg`) y **el péndulo doble en mullo** (`14y5a` a `14y5g`, visto bueno del autor el 22 dic en la noche). Las dos cadenas siguen solas sin el notebook: eligen las 25 peores, corren 4 semillas más y eligen las 10. Con mullo entero, la vuelta 1 de los tres estaría el miércoles 23 en la mañana y las 10 peores ese día en la tarde. Avance: `ls runs_cluster/AZ100_*/*/*/s*/best_genome.txt | wc -l`; resultados en `results/azar100_<robot>_vuelta<k>.csv` y `data/rates/azar100_<robot>_peores10.txt`. (2) **mullo: una cola que sigue sin el notebook, con tope automático** (tmux `TOPE`, `scripts_mullo_tope.py`, registro `logs/tope.out`: hasta 560 hebras si los demás no usan la máquina; si alguien lanza algo baja solo, nunca bajo 250, y pone en pausa lo que sobra sin perder nada; el autor autorizó usarla entera cuando esté vacía) (tmux `COLA`; avance `python3 scripts_mullo_cola.py --ver`; se le agregan pruebas con `RUN=cola PRIO=nn bash scripts_ciclo.sh data/ciclo/<prueba>.txt`). Orden: poblaciones de H6, sonda de operadores, ramas principales de H6 (¿cambia la mezcla que conviene según el daño de la red?), H5 (AP con el defecto corregido), filtro de Walker2d, resto de H6, H7 (la variante MW del AOS sin estado contra la uniforme, Walker2d, recursos amplios, semillas nuevas 931–960) y H2 (red inicial rala, primero sólo con la uniforme). H1 y H4 se retiraron sin partir: con 10 semillas no decidían nada. Lectores: `analysis/ciclo_lectura.py <prueba>`, `analysis/h6_estado.py`, `analysis/sonda_operadores.py`, `analysis/paso_quinto.py`; para las 100 mezclas, además de `azar100_lectura.py`: `azar100_operadores.py` (qué operador hace mala a una mezcla), `azar100_critico.py` (¿el AOS con estado sabe cuáles son malas?, ¿con cuántas corridas previas aprende?), `azar100_etapas.py` (H8, ¿cambia al principio lo que conviene?) y `azar100_barato.py` (¿aprende el AOS con estado con sólo lo que gasta Optuna, 90 medias corridas?; se corre en mullo con `~/neat-venv/bin/python`; si aprende, su brazo entra a la comparación con `peores10.py prueba <robot> --barato`), cada uno con su regla ya escrita en el cuaderno. Binario `build/neat_snn_R1` (`--adopt`, `--policy`, `--op-mask`, `--portfolio <archivo>`, `--init-conn`, `--opprobe`): validado en mullo y en xi; el código está en la carpeta del notebook sin commit y en `~/aoSNN_r1src` de cada cluster (no borrar). (3) **Comparación de las 10 peores: sección 35 de la metodología, escrita con 0 corridas del filtro terminadas.** Cuatro brazos por mezcla (mezcla mala, uniforme, AOS sin estado, AOS con estado), un quinto sólo en Hopper (AOS con estado partiendo de la uniforme) y NEAT con las tasas estándar como línea base, semillas propias por mezcla (1001–1150), dos etapas con regla de parada y cotas en el gráfico. **Parte sola al terminar el filtro de cada robot si existe `data/ciclo/permiso_P10.txt` en esa máquina: escribirlo cuando H5 esté leída (vacío, o `--mascara` si H5 adopta la corrección); R1 ya está validado en las dos.** Se lee con `peores10.py exportar` (en el cluster) y `peores10.py leer`. **Idea que espera a H6:** AP con arranque tarde (mezcla uniforme hasta la generación 1500 y AP después), para que en Walker2d y Hopper no quede bajo la uniforme; sólo si la rama «sana» de H6 pasa la regla de las 21:18 del cuaderno. **Respuestas del autor, 22 dic en la noche:** el péndulo entra en las 100 mezclas y en la comparación, y en mullo se puede lanzar sin preguntar si está vacío.

**Lo que ya dicen las corridas viejas (22 dic, tres revisiones; evidencia en `neat-snn/logs/diseno_aos_estado_22dic/`, sólo en el notebook):** (a) desde las dos mezclas malas de noviembre, en Hopper y Walker2d **olvidar la mezcla y repartir parejo rescata casi lo mismo que el AOS con estado** (AOS con estado / uniforme, con todas sus partidas, ×1.10 [1.02, 1.21] y ×0.97 [0.88, 1.08]; contra las uniformes de sus mismas semillas, ×1.01 y ×1.07; el ×1.16 que se dijo antes usaba sólo las dos partidas en que salió mejor); en el péndulo no: 8.5 s la mala, 14.7 la uniforme, 34.4 el AOS sin estado y 36.5 el AOS con estado. Por eso el rival de la sección 35 es la uniforme. (b) **PPO no va al cluster** (no pasó su prueba en el simulador; pide unas 150 corridas por robot) y el **Q-learning tabular sólo si H6 pasa**. (c) Techo en Hopper y Walker2d: elegir bien el operador vale 1.1 a 1.2 veces en eficiencia (+0.1 a +0.7 m) y elegirlo según el estado no agrega nada; el AOS sin estado cambia el operador de sólo 10 a 12 de cada 100 hijos y el AOS con estado de 5 a 9. Probabilidad estimada de que ninguna configuración haga ganar a un AOS en esos dos robots: 0.7 a 0.75. (d) Palancas más grandes que el AOS en Hopper: 150 redes en vez de 20 (+1.8 m) y elegir al campeón con 30 episodios nuevos (+1.0 m; `--reeval-top 10`, ya incluido en las pruebas nuevas). (e) **Mejor pista:** la variante MW del AOS sin estado con recursos amplios en Walker2d, 14.2 contra 12.7 m de la uniforme, +1.46 [0.42, 2.55], 40 semillas (en Hopper −0.5). Esas semillas son las mismas con que se eligió, así que H7 la repite con semillas nuevas; su mezcla promedio fija entra sólo si la ventaja se repite. (f) **Contra NEAT con las tasas estándar de la tesis (60 % a los pesos) los dos AOS ganan en los tres robots con recursos limitados:** 24.7 s, 10.1 m y 8.8 m; AOS con estado 36.0, 13.7 y 12.9 (×1.46 [1.18, 1.92], ×1.35 [1.17, 1.61], ×1.48 [1.27, 1.77]); AOS sin estado (AP) 34.8, 11.7 y 10.4 (×1.41, ×1.16 [0.99, 1.40], ×1.19). En el peor de los tres robots, como fracción de Optuna: AOS con estado 0.95 [0.87, 0.99], AOS sin estado 0.79, NEAT estándar 0.65, uniforme 0.39; la mejor de diez mezclas fijas, 0.81. Decir siempre al lado que en Hopper y Walker2d la uniforme también supera a NEAT estándar (×1.22 y ×1.52) y que el AOS con estado usó más de 500 corridas previas por robot. Evidencia: `neat-snn/logs/diseno_aos_estado_22dic/estandar/`; se confirma con semillas nuevas en la sección 35. **Cuándo se deja de buscar una ventaja en Hopper y Walker2d** (regla 5 del cuaderno): quedan cuatro pruebas (quinto brazo de Hopper, H7, H8 y H2), tope 800 corridas o el 10 de enero.

**2026-12-22, noche — OBJETIVO NUEVO TRAS LA REUNIÓN: AOS CON ESTADO A FONDO Y 100 MEZCLAS AL AZAR (lanzado a las 19:01, ver la entrada de arriba).** El profesor indicó (a) sortear 100 mezclas, quedarse con las 10 peores y comparar ahí contra los AOS para que se note la diferencia, y ver con las 100 si «cualquier cosa es válida»; (b) dibujar en los gráficos una cota superior y una inferior. El autor quiere retomar el AOS con estado (Q-learning tabular o PPO) y ver si rescata mezclas malas, en Hopper y Walker2d, con xi y mullo. **Archivos:** `neat-snn/data/rates/azar100.txt` (sorteo, semilla 20261222, `analysis/mezclas_azar100.py`) y `neat-snn/scripts_azar100.sh` (hay que copiarlos a mano al cluster). **Filtro en dos vueltas, a media corrida (g3750):** 2 semillas a las 100 (801–802) más la uniforme con 40; 4 semillas más (803–806) a las 25 peores; las 10 elegidas se repiten con semillas nuevas (821 en adelante) para comparar fija, AOS sin estado y AOS con estado. Con 4 semillas las 10 peores se ven unos 2 m peores de lo que son: ninguna corrida del filtro se usa en la comparación. **Cotas propuestas:** abajo la mezcla mala fija, arriba la mejor mezcla fija conocida (Hopper `sube_del_node` 14.3 m, n 20; Walker2d aleatoria 5, 13.8 m, n 40), uniforme al medio; red sin evolucionar 0.7 y 0.3 m. **Lo medido hoy con corridas ya hechas:** (1) el estado predice a dónde llega la corrida (R² 30–56 %) pero no qué operador conviene en Hopper ni Walker2d, ni hijo por hijo ni por población (sólo en el péndulo, en premio inmediato); (2) el crédito inmediato ordena mal a largo plazo: agregar neurona es el peor operador a 3000 gens en los dos robots y el crédito lo deja 6.º y 4.º; (3) **defecto de AP: pide borrar neurona cuando no hay ocultas y, tras 3 intentos (`max_operator_tries`), el hijo nace sin operador: 16 % en Walker2d, 27 % en Hopper, 38 % en el péndulo (uniforme 0 %)**; no hay señal de que lo perjudique (Spearman con el examen +0.10 a +0.30), pero hay que corregirlo antes de compararlo con un AOS con estado; en UCB es 40–98 %, así que su mal resultado no sirve para juzgar el método; (4) la idea «podar temprano y parar a tiempo» perdió fuerza: AP borra conexiones casi tanto como la uniforme (235 contra 255 cada 150 gens en Walker2d) y la ganancia estimada es ~0.1 m con IC que incluye 0; (5) con mezcla fija mala, 70–100 % de los campeones finales son anteriores a g3750: en un rescate hay que examinar también al mejor campeón posterior al cambio. Evidencia completa (sólo en el notebook, sin versionar): `neat-snn/logs/diseno_aos_estado_22dic/` (`res_*.json`; `codigo/entrega/` trae un parche probado, sin aplicar, para seguir una población guardada con otro selector). Faltan: diseños de Q-learning y PPO, su crítica, y las secciones 34 y 35 de la metodología antes de lanzar.

**2026-12-22 — EL AOS SIN ESTADO DE LA FASE 2 SE COMPARA AHORA CON AP (lo notó el autor: «si el AOS sin estado consolidado era AP»; `docs/metodologia-aos.md` sección 31.2).** El crítico se lanzó el 30 nov junto a MW, un día antes de elegir AP, y sus tandas del 10 dic repitieron MW. Corregidos la pregunta 5 de evoviz y las láminas 20, 23, 24, 28, 29 y 30 (gráficos: `cd neat-snn && python3 analysis/figs_critico_ap.py`). **Crítico de 4 variables / AP, recursos limitados: péndulo ×1.05 [0.97, 1.14], Hopper ×1.10 [1.00, 1.21], Walker ×1.30 [1.14, 1.47]; recursos amplios ×0.93 [0.87, 0.98] / ×1.00 / ×0.98. Peor celda contra la mezcla afinada: AP 0.90 y 0.65, crítico 0.84 y 0.90 (amplios y limitados).** Es indicativo: AP corrió en xi con las semillas 701–710 y el crítico en mullo con 711–720. **Falta, con visto bueno del autor:** AP en mullo con las semillas del crítico (camino 2, partidas uni, opt, a1, a3 y a5, 140 corridas, binario `neat_snn_F2d`, carpetas `F2P20_<robot>/<env>/ap_*`).

**2026-12-22 — `evoviz` 4.0: LA TESIS ENTERA EN EL NOTEBOOK (pedidos del autor la noche antes de la reunión: Explicar como una pestaña más, Biblioteca por camino, fase, caso y robot, un estudio por casilla con las redes reales, datos en local, gráficos esenciales e icono nuevo).** Cinco pestañas siempre a la vista: **Explicar** (4 robots × 5 preguntas), **Gráficos** (18; 9 esenciales), **Biblioteca** (la tabla de la tesis y las 40 campañas, cada una con qué se probó y qué mostró), **Estudio** (una casilla: robots, examen, aprendizaje, operadores, red) y **Visor** (cualquier corrida, con sensores, motores y alertas). Abrir: `cd neat-snn && ./build/evoviz/evoviz`; probar antes de presentar: `--probar`. No se conecta a los clusters (el catálogo de antes quedó en `--avanzado`). Icono nuevo: el Ant de MuJoCo en metal líquido (`evoviz/assets/icon/`; se rehace con `fuente/hacer.sh`; para instalarlo, `bash evoviz/install_desktop.sh`). **Datos: `~/Escritorio/aoSNN/datos_tesis`, fuera del repositorio: las corridas terminadas de xi y mullo con la red final, el examen, las curvas y los operadores; `LEEME.md` explica cada campaña e `indice.csv` tiene una fila por corrida.** Ponerlos al día cuando termine Ant: los cuatro comandos de «Los datos» en `evoviz/README.md` (el primero, `python3 evoviz/tools/evoviz_datos.py`, sólo lee de los clusters). Regla del autor: nunca «AOS» a secas, siempre «AOS sin estado» o «AOS con estado». Para repetir un examen usar `campeon.txt` (17 decimales): `best_genome.txt` está redondeado y no lo reproduce; las corridas de mullo salen idénticas en el notebook y algunas de xi difieren un poco por el procesador. Ojo al citar: la pregunta 3 de Explicar usa las 10 semillas de xi (701–710) y la lámina de recursos limitados las 20 de mullo; en Ant los «metros» son puntaje / 20 (6 a 9 m menos que la distancia recorrida). Cuándo mostrarla en la reunión: `docs/notes/preguntas-22dic.md`.

**2026-12-21 23:56 — TOPE DE 250 HEBRAS EN mullo (reemplazado el 22 dic, 22:38, por el tope automático de la entrada de arriba) (pedido del autor: otro usuario necesita 300 de las 576).** tmux `ANT_tope` (`neat-snn/scripts_mullo_tope.py`, revisa cada 30 s): pone en pausa las corridas de Ant que no caben (SIGSTOP: quedan en memoria, no pierden avance ni cambian resultados) y las sigue cuando se libera lugar. Orden: Optuna, mezcla de Optuna, camino 2 por semilla. Al activarlo: 52 corridas activas y 38 en pausa. Ver: `python3 scripts_mullo_tope.py --ver`; cambiar el tope: `echo 576 > logs/tope_hebras`; terminar: cerrar la sesión `ANT_tope` y luego `--soltar` (sin eso las pausadas quedan detenidas). Las horas de mullo de la entrada de abajo se atrasan: Optuna quizá hasta la madrugada del 23, camino 2 entre el 23 en la noche y el 24, Ant completo ~24–25 dic. **Cuando el otro usuario termine, volver a 576.**

**2026-12-21 — ANT REPARTIDO ENTRE xi Y mullo POR BLOQUES DE SEMILLA (aprobado por el autor; regla D1: todos los brazos de una semilla en la misma máquina; `docs/metodologia-aos.md` sección 33).** xi: camino 1 completo (1328019, GPU; últimas corridas ~10:00 del 22) y camino 2 semillas 701–705 (1328001 + las seis más atrasadas con 10 núcleos: 1328244 GPU y 1328245 batch, `ant_lentas`). mullo: camino 2 semillas 706–710 (tmux `ANT_c2`, 60 corridas, ~390 gens/h, fin ~18:00 del 22) y el Optuna de población 20 (tmux `ANT_optuna`, `scripts_mullo_ant.sh`; al terminar lanza solo la mezcla de Optuna en 706–710, tmux `ANT_c2opt`). **Paso manual cuando termine ese Optuna (22 dic, 18:00–22:00): `bash neat-snn/scripts_ant_cierre.sh mezcla`** (trae la mezcla, la copia a xi y lanza 701–705); avance de todo: `bash neat-snn/scripts_ant_cierre.sh estado`. Ant completo ~24 dic. El estudio de Optuna de xi quedó congelado (`MOVIDO_A_MULLO.txt`); en mullo la carpeta del intento del 23 nov se renombró `_F0_optuna20_ant_intento_20261123`. Ya no hace falta subir el tope del 1328001. Los scripts copiados a mano en los clusters van a chocar con el próximo `git pull`: apartarlos antes.

**2026-12-20 — PRESENTACIÓN COMPLETA PARA LA REUNIÓN DEL MARTES 22: https://claude.ai/artifact/LajwfcSUGxvaVpkPXm6kWT** (25 láminas desde el 22 dic: parte paso a paso y el resumen va al final, pedido del autor; tres robots, notas para hablar en todas; el profesor no ha visto estos resultados; Ant sólo «en curso»). Preguntas difíciles y ruta corta de 15 láminas: `docs/notes/preguntas-22dic.md`. **Desde el 22 dic las láminas principales hablan sólo de los dos AOS consolidados (pedido del autor): sin estado = AP, con estado = crítico de árboles de 4 variables; MW, las ideas en línea, el recorrido y las otras vías ya no están en la presentación.** Gráficos: `neat-snn/analysis/figs_consolidado.py` (AP), `neat-snn/analysis/figs_22dic.py` y, los tres del crítico, `neat-snn/analysis/figs_critico_ap.py` → `neat-snn/results/figs_22dic/`. Corrección respecto del 15 dic: el caso 2 se llama «mezcla afinada», no «la mejor mezcla fija» (en Hopper con población 20 dos variantes fijas la superan, ×1.18–1.19). **22 dic:** la lámina de los robots lleva videos de los controladores definitivos (se mueven solos al presentar; en PDF o PowerPoint queda la imagen).

**2026-12-20 — SESIÓN DESDE EL NOTEBOOK (mullo y xi sin internet: se operan por `ssh`; GitHub sólo desde el notebook) Y OPTUNA DE ANT REANUDADO EN xi.** El Optuna de población 20 (1328000) se cortó a las 15:39 por el límite de 5 días con 12 de 30 pruebas (mejor hasta ahora: prueba 2, «pesos», 1347; 1/11 1152; defecto 1114). `analysis/optuna_rates.py` corregido: al reanudar, las pruebas a medias siguen con su número, semillas y punto de control (antes se descartaban y partían de cero); probado con dos cortes: 32 archivos idénticos al estudio sin cortar. Lanzado con `scripts_xi_optuna20_ant_reanudar.sh`: **1328177** (`opt20_ant`, las 28 corridas a medias, 2 hebras cada una) y **1328178** (coordinador, 48 núcleos, parte cuando termina 1328177: anota esas pruebas y corre las 8 que faltan), límite 15 días; respaldo en `runs_cluster/_respaldo_F0_optuna20_ant_20261220`. Tope del camino 2 (1328001) bajado de 32 a 17 para hacerle espacio: **volver a 32 cuando partan las 28, o el 24 dic al liberarse la reserva** (`scontrol update JobId=1328001 ArrayTaskThrottle=32`). Al 20 dic: camino 1 86/120, camino 2 25/120. `alea3__fija` del camino 2 es muy lenta (s701 cortada en g6660 por los 5 días): relanzar `TANDA=c2` con la cola de ese array vacía las retoma. Al existir `data/rates/ant_optuna20.txt`: `TANDA=c2opt PART=batch bash scripts_xi_ant.sh`. Los CSV que sólo estaban en xi quedaron en el repo.

**2026-12-15 15:44 — ANT LANZADO EN xi (fases 0 y 1, los dos caminos; las dos comprobaciones `VALIDADO`; reemplaza el `TANDA=todo` de la entrada de abajo).** Trabajos: Optuna de población 20 **1328000** (batch, 60 núcleos, 10 pruebas a la vez × 2 hebras), camino 2 **1328001** (batch, 120 corridas, tope 32, 17 al partir), camino 1 **1328019** (GPU, 120 corridas, 18 a la vez). El Optuna de 120 núcleos no cabe: la reserva `cpu1` quita 64 CPU por nodo de batch hasta el 24 dic. Fin estimado: Optuna vie 18–sáb 19, camino 2 dom 20–lun 21, camino 1 23–24 dic (~27 sin el traslado). **Paso manual al terminar el Optuna:** `TANDA=c2opt PART=batch bash scripts_xi_ant.sh` (20 corridas) y pasar la cola pendiente del camino 1 a batch. Después: CSV de exámenes de xi, `analysis/f1_tabla_ap.py` y decidir la fase 2 de Ant (regla en la sección 33).

**2026-12-15 14:50 — ANT EN TODA LA TABLA (pedido del autor: «mandemos ant para todos los casos caminos fases en xi»; `docs/metodologia-aos.md` sección 33): LANZADOR LISTO Y PROBADO EN MULLO (humo 26/26), LO LANZA EL AUTOR EN xi.** `scripts_xi_ant.sh`: `TANDA=verif` y luego `TANDA=todo` = Optuna de población 20 (90 corridas, 120 núcleos) + camino 2 (120 + 20 que esperan al Optuna, semillas 701–710) + camino 1 (120, semillas 101–110), 4 hebras, AP = `ap_ranklin_b08`, binario F1s. Necesita `data/rates/ant_optuna2.txt`, que sólo está en xi (puede haber quedado en `~/optuna2_xi_respaldo/`). Estimado ~6 días con 256 núcleos, ~12 con 128. Fase 2 de Ant: después, sólo si el crítico entrenado con esas corridas (~200 por camino) pasa el R² de la regla. Lectura: `analysis/f1_tabla_ap.py` (ya incluye Ant; hay que traer el CSV de exámenes de xi). Página de lectura para el autor: https://claude.ai/artifact/6mH72shvPXpTsp6SxJDnJm. Ojo al citar la peor celda: el «sin estado» del gráfico (0.92 / 0.58) es MW; con AP es 0.86 / 0.65 (otras semillas).

**2026-12-15 11:55 — VERSIÓN CORTA PARA LA REUNIÓN (pedido del autor: simple, resumida y autoexplicativa): https://claude.ai/artifact/VxRM4L8jiZCaWWaxEJcXJD** (5 láminas: portada, qué se comparó, tres hallazgos con su número, peor celda, dónde estamos y pregunta al profesor). La de 33 láminas queda como respaldo. Generador en el scratchpad (`deckfinal/build_short.py`); no se revisó el aspecto en pantalla.

**2026-12-14 20:20 — PRESENTACIÓN DEL MARTES 15 (resultado final, 33 láminas): https://claude.ai/artifact/1hPDtsoakkL8TJszpUYBf8** (tipo Slides; exporta a PowerPoint o PDF). Orden: pregunta y montaje, recorrido, diseño camino × caso × fase, lección de octubre–noviembre, fase 0 (fenotipo, casos, escalera, add_node), fase 1 (búsqueda, confirmación, misma mezcla, ancla del MW, tabla con AP), fase 2 (en línea, señal entre corridas, crítico en los dos caminos, objeción, ramas, otras vías), tabla final, peor celda, conclusiones y cierre. Gráficos: `neat-snn/results/figs_15dic/` con `analysis/figs_15dic.py` (lee la salida de los tres lectores; el uso está en su cabecera). Ojo: con todos los datos la peor celda del AOS sin estado en el camino 2 es 0.58 (péndulo a3), no 0.25 (ese valor era de un parcial). No se revisó el aspecto en pantalla: falta que el autor la mire y pida cambios.

**2026-12-14 20:05 — PARTIDA OPTUNA DEL CAMINO 1 LEÍDA (450/450, 0 fallos; nada corriendo en mullo; `docs/metodologia-aos.md` sección 32.2): TODOS LOS DATOS DE LA TABLA camino × caso × fase ESTÁN COMPLETOS.** Caso 2 en semillas 521–530: péndulo 37.2 s, Hopper 14.4 m, Walker 12.7 m. Crítico de 4 desde Optuna: ×1.07 [1.00, 1.13] / ×1.00 / ×1.09 [0.99, 1.20] sobre la fija (no daña). Crítico / caso 2: péndulo 0.84–1.07 (a1 ×0.84 [0.70, 0.98]), Hopper 0.90–1.00 (a3 ×0.90 [0.83, 0.99]), Walker 0.96–1.09. Peor celda contra el caso 2: crítico 0.84, sin estado 0.92, fija 0.49 → en el camino 1 el sin estado queda igual o mejor que el crítico. Falta: metodología 20.1 y resultado de la 22, tabla final en una lámina y gráficos (reunión martes 15); en mullo el autor tiene pendiente commit + `git pull --rebase` (xi empujó 9debd8f).

**2026-12-14 12:30 — TABLA DE LA FASE 1 CON AP COMPLETA (2 caminos × 3 casos × 3 robots; lector `analysis/f1_tabla_ap.py`, datos de xi en `results/examenes_xi.csv`, commit 9debd8f hecho en xi, + caso 3 del camino 1 de mullo).** Camino 1, AP / caso 2: péndulo 0.93–1.01 desde las 7 partidas, Hopper 0.86–1.00 (alea4 ×0.86 [0.73, 0.98]), Walker 0.86–1.00 (alea5 ×0.90 [0.83, 0.99]); rescates: péndulo alea1 25.7 → 39.7 s, alea4 22.1 → 38.9 s, Walker alea3 11.1 → 14.3 m (×1.29 [1.20, 1.38]; el MW ahí 10.5 m). Camino 2, AP / caso 2: **péndulo 0.94–1.10 desde las 7 partidas** (caso 3 junto AP / fija ×2.66 [2.12, 3.54]; alea1 3.0 → 36.5 s; el MW se quedaba en 21.0 y 15.2 s desde alea1 y alea3), Hopper 0.78–1.08 (rescata alea1 y alea3 ×1.6–1.7; alea4 ×0.78 [0.57, 0.97]), **Walker: AP PIERDE desde toda partida (0.65–0.84 de 1/11; desde 1/11 ×0.72 [0.56, 0.87])**, igual que el MW (0.48–0.82). Lectura: AP sin ancla es mejor que el MW en el péndulo y en rescates; en Walker con pob 20 ningún AOS sin estado llega a 1/11. Pendiente del autor en mullo: commit de lo preparado y `git pull --rebase` para traer el CSV de xi.

**2026-12-14 11:30 — CONFIRMACIÓN DE LAS RAMAS LEÍDA (xi 880/880, 20 pares; `docs/metodologia-aos.md` sección 27.1) Y PARTIDA OPTUNA DEL CAMINO 1 LANZADA EN MULLO (tmux `F2_crit4_c1`, 90 corridas, tasas `data/rates/*_optuna2.txt` ya en el repo; fin Walker ~20:00–21:00; lectura `~/neat-venv/bin/python analysis/f2_crit_c1_lectura.py`).** Ramas: de 19 cambios a mitad de corrida sólo 2 con IC sobre 1 (péndulo p50 baja_tau ×1.06 [1.01, 1.11]; Walker p25 a5 ×1.09 [1.01, 1.20]); en ambos la misma mezcla fija desde el inicio rinde igual o más (Walker a5 14.6 m fija, 14.0 con cambio) → sin evidencia de que convenga cambiar la mezcla durante la corrida; cota del AOS con estado sobre la mejor fija ~0–6 %. Hopper: el caso 2 de pob 20 no era la mejor fija (ini sube_del_node ×1.19 [1.03, 1.43], baja_i_offset ×1.18 [1.02, 1.42]). En xi el pull exigió apartar los `*_optuna2.txt` locales (quedaron en `~/optuna2_xi_respaldo/`); xi autentica con token guardado. Falta: leer la partida opt, lector de la tabla con AP (CSV de xi), metodología 20.1 y resultado de la 22, tabla final y láminas.

**2026-12-14 09:40 — CRÍTICO DE 4 VARIABLES LEÍDO EN LOS DOS CAMINOS (camino 2 140/140, camino 1 360/360, 0 fallos; nada corriendo en mullo; `docs/metodologia-aos.md` secciones 31.1 y 32.1; reunión martes 15).** Camino 2 (`analysis/f2_crit_lectura.py`): crit4 = crit de 11 en 13 de 14 celdas (péndulo a5 ×0.93 [0.88, 0.99] → no reemplaza, ablación); peor celda contra el caso 2 0.90 (Walker a3; el de 11 0.79, sin estado 0.25); gana al sin estado con IC sobre 1 en 7 de 14 celdas (péndulo uni ×1.33, a1 ×1.51, a3 ×1.73; Hopper opt ×1.18, a1 ×1.28, a3 ×1.40; Walker a1 ×1.22). **Camino 1 (lector nuevo `analysis/f2_crit_c1_lectura.py`, semillas 521–530, sin partida opt): el crítico iguala a la referencia desde todas las partidas (crit4 / caso 1 0.93–1.09, IC incluyen 1), rescata la única mezcla mala (péndulo a1 18.2 → 31.3 s, ×1.72 [1.23, 2.79]) pero NO supera al AOS sin estado en ninguna celda (péndulo uni ×0.90 [0.78, 0.99]); peor celda contra el caso 1: crítico 0.93, sin estado 1.01, fija 0.54 → la regla 1 de la sección 32 no pasa; el sin estado mejora a 1/11 en el péndulo (×1.12 [1.02, 1.28]).** Lectura: el estado sólo aporta sobre el sin estado con recursos limitados y partida mala. Falta: partida opt del camino 1 (archivos `data/rates/{idp,hopper,walker}_optuna2.txt` de xi; relanzar el comando de la entrada del 10 dic 22:45, 90 corridas), confirmación de las ramas (xi, salida por pegar; lector por escribir), lector de la tabla con AP, metodología 20.1 y resultado de la 22, tabla final y láminas.

**2026-12-10 22:45 — CRÍTICO DE 4 VARIABLES: PARCIAL DEL CAMINO 2 (136/140) Y CAMINO 1 LANZADO EN MULLO (el autor: «completemos el caso que falta, en base al estado simple, tenemos el cluster completo»; reunión el martes 15; `docs/metodologia-aos.md` secciones 31 y 32).** Camino 2, `crit4` contra `crit` (11 variables): 13 de 14 celdas sin diferencia (péndulo ×0.93–1.07, Hopper ×0.93–1.09, Walker ×1.02–1.13); una bajo 1 (péndulo a5 ×0.93 [0.88, 0.99]) → por la regla 2 no reemplaza, queda como ablación; peor celda contra el caso 2 0.87 (Walker a3; el de 11 0.79, el sin estado 0.25); gana al sin estado con IC sobre 1 en 7 de 14 celdas. Faltan 4 corridas (madrugada) y leer `critico.csv`. **Camino 1 (hueco de la tabla): crítico de 4 variables entrenado con las corridas de pob 150 de mullo (`data/critic/<robot>_c1_s4.txt`; 704 / 647 / 640 corridas; R² 0.58 / 0.52 / 0.37; binario F2d = sklearn, diferencia 0). Tanda: tmux `F2_crit4_c1` (`TANDA=crit4 CAMINO=1 S0=521 S1=530 ARMS="crit4_* mw_* fija_*" ORDEN="walker hopper idp" JOBS=270 bash scripts_f2.sh`), semillas nuevas 521–530, partidas uni, a1, a3, a5, brazos crit4 / mw / fija en la misma máquina, 360 corridas, carpetas `runs_cluster/F2P150_<robot>/`.** Falta la partida opt (caso 2 del camino 1 = Optuna v2): los archivos `data/rates/{idp,hopper,walker}_optuna2.txt` están sólo en xi; cuando el autor los pegue, relanzar el mismo comando (agrega 90 corridas). Fin estimado: sábado 12 en la mañana. Por hacer: lector del camino 1 (`f2_crit_lectura.py` sólo lee F2P20), confirmación de las ramas (xi, ~sábado), lector de la tabla con AP (datos de xi por CSV), metodología 20.1 y resultado de la 22, tabla final y láminas el lunes 14.

**2026-12-10 12:30 — FASE 2: CRÍTICO CON ESTADO DE 4 VARIABLES LANZADO EN MULLO (pregunta del autor: «11 variables es mucho, metió ruido»; «ok lanzalo»; `docs/metodologia-aos.md` sección 31, escrita antes).** Acordado: fases 0 y 1 cerradas; la fase 2 se presenta con lo ya hecho (AOS con estado en línea = negativos con causa; crítico fuera de línea = el que funciona; ramas = cota). Prueba sin corridas (`analysis/f2_estado_chico.py`): R² con 11 / 7 / 5 / 4 / 1 variables: péndulo 0.48 / 0.46 / 0.46 / 0.46 / 0.24, Hopper 0.37 / 0.34 / 0.31 / 0.31 / 0.18, Walker 0.26 / 0.21 / 0.20 / 0.20 / 0.13: quitar variables no mejora (no hay ruido) pero con 4 se pierde poco; lo que suma la mezcla sobre el estado: péndulo +7 a +19 puntos, Hopper 0 a +3, Walker nada. **Tanda: tmux `F2_crit4_c2` (`TANDA=crit4 ORDEN="walker hopper idp" JOBS=90 bash scripts_f2.sh`), brazos `crit4_<partida>` (uni, opt, a1, a3, a5), semillas 711–720, 140 corridas, binario F2d sin cambios, crítico `data/critic/<robot>_c2_s4.txt` (estado = avance, calidad, tendencia, especies; `f2_critico_entrenar.py --estado frac,L,trend,species --tag _s4`; verificado: los árboles sólo usan esas 4, predicción del binario = sklearn, los archivos de 11 no cambiaron).** Regla: pasa si su peor celda contra el caso 2 supera 0.25; reemplaza al de 11 si no queda bajo `crit` con IC entero bajo 1 en ninguna celda. Lectura: `~/neat-venv/bin/python analysis/f2_crit_lectura.py` (última sección). Fin estimado: Hopper jueves 10 ~21:00, Walker ~medianoche, péndulo viernes 11 de madrugada. Propuesto y sin lanzar: crítico entrenado con 50 y 200 corridas (prueba de costo).

**2026-12-10 11:30 — VUELTAS 2 Y 3 DEL PORTAFOLIO v2 TERMINADAS (210/210, 0 fallos; nada corriendo en mullo): EL PORTAFOLIO v2 SE DESCARTA (`docs/metodologia-aos.md` sección 30.3).** `v2b_pes_p00` (mezcla cargada a pesos): péndulo 16.0 s contra 35.0 de `ref_pesos` clásico en las mismas semillas (regla de la 30.2: no llega), Hopper 10.4 m (1/11 clásico 12.8), Walker 10.2 m (12.5). Uniforme con poda corregida: péndulo 4.8 / 5.2 / 5.4 s, Hopper 5.6 / 5.8 / 9.0 m, Walker 7.6 / 8.5 / 9.5 m (umbral 0.05 / 0.01 / 0). AP nunca supera a la uniforme (Hopper ×0.50–0.59 con IC bajo 1) y pone 75–85 % en «podar». Utilidad por etapa: correlación de rangos 1.00 en los tres robots. Secciones 29 y 30 cerradas como negativas. Recomendación dicha al autor: no lanzar otra vuelta; cerrar la tesis con lo que se sostiene y conversarlo con el profesor. Pendiente: confirmación de las ramas en xi (~sábado 12; lector `analysis/f2_confirma_lectura.py` por escribir) y lector de la tabla con AP.

**2026-12-09 19:40 — VUELTA 2 DEL PORTAFOLIO v2, PARCIAL (péndulo 60/60, Hopper 49/60, Walker 21/60): CORREGIR «podar» NO BASTA; VUELTA 3 LANZADA (`docs/metodologia-aos.md` sección 30.2).** `v2b_uni` (umbral 0.05 / 0.01 / 0): péndulo 4.8 / 5.2 / 5.4 s (1/11 clásico 14.1, Optuna 38.3), Hopper 5.6 / 5.8 / 8.8 m (12.8), Walker parcial 5.5–7.3 m (12.5): ningún umbral es sano. Utilidad por etapa: correlación de rangos 1.00 en los tres robots. **AP pone 75–85 % en «podar» desde el primer cuarto (el crédito por rango premia al que menos altera al hijo)**: péndulo 4.4–10.6 s, Hopper 1.6–4.1 m. La mezcla uniforme se degrada después de g1000 (7–11 ocultas, 17–25 conexiones; la clásica «pesos» mantiene 2 ocultas y 31–42 conexiones y llega a 36 s). Vuelta 3 (tmux `F4_p3`, `TANDA=p3 JOBS=30`, 30 corridas): `v2b_pes_p00` = mezcla fija afinar 0.15, sacudir 0.40, recablear 0.12, crecer 0.04, podar 0.04, neuronas 0.25, para saber si el portafolio puede llegar al nivel clásico; regla: al nivel de `ref_pesos` en el péndulo = viable (falla la partida 1/6 y el crédito), si no se descarta. Fin estimado: péndulo y Hopper jueves 10 de madrugada, Walker jueves en la mañana (junto con lo que falta de la vuelta 2). Lectura: `~/neat-venv/bin/python analysis/f4_lectura.py --base v2b_uni_p00`.

**2026-12-09 11:40 — PORTAFOLIO v2, PRUEBA 1 LEÍDA (270/270) Y VUELTA 2 LANZADA; CAMBIO DE SIGNO CERRADO (1020/1020) SIN SEÑAL (`docs/metodologia-aos.md` sección 30.1).** Prueba 1: v2 rinde muy bajo el clásico (`v2_uni` péndulo 3.9 s contra 14.1 de 1/11 y 38.3 de Optuna; Hopper 4.7 m contra 12.8; Walker 7.4 contra 12.5); la utilidad por operador no cambia con la etapa (correlación de rangos 0.94 / 1.00 / 0.83, «afinar» siempre primero); ningún AOS supera a `v2_uni`; único especialista que separa: Hopper `v2_esp_neuronas` ×1.84 [1.31, 2.63]. **Causa: defecto de «podar» (borra al menos una conexión por aplicación a tasa 1/6; las redes del péndulo quedan en 5–13 conexiones de 36 iniciales): no es evidencia sobre el AOS.** Vuelta 2: flag `--prune-fallback 0` (sin peso muerto no se aplica), binario `build/neat_snn_F4b` (md5 a0e60f93; por defecto = F4 bit a bit), tmux `F4_p2` (`TANDA=p2 JOBS=90 bash scripts_f4_operadores.sh`): `v2b_uni_p05 / _p01 / _p00` (umbral de poda 0.05 / 0.01 / 0; corren primero) y `v2b_ap_p*`, semillas 701–710, 180 corridas, 90 a la vez (otros usuarios ocupan ~390 hebras de mullo). Regla: umbral con mejor peor robot contra el 1/11 clásico; sano si ningún IC queda bajo 1. Fin estimado: fijos jueves 10 en la mañana (Walker), AP viernes 11 en la mañana. Lectura: `~/neat-venv/bin/python analysis/f4_lectura.py --base v2b_uni_p01`. **Signo (sección 29), 10 semillas: ninguna de las 32 mezclas supera al control en ningún robot (IC sobre 1: 0 de 96; péndulo 13 bajo 1, Hopper 8, Walker 11); la señal de Walker `g_signo` se desinfló (×0.99 [0.71, 1.36]); las predichas quedan igual o peor (Walker sube_toggle ×0.65 [0.48, 0.88], péndulo sube_flip ×0.91 [0.86, 0.97]). Sección 29 cerrada como negativa.**

**2026-12-08 13:10 — GRAVEDAD CORTADA Y PORTAFOLIO v2 EN PRUEBA (decisión del autor: «el cuello de botella son los operadores»; «implementa los operadores y prueba si el AOS puede lograr algo, itera de manera indefinida en mullo»; `docs/metodologia-aos.md` secciones 29.1 y 30).** Parcial de la sección 29 (n 4–6): las predicciones no se cumplen (subir el grupo predicho rinde igual o peor en 4 de 6 celdas; única señal Walker hacia atrás `g_signo` ×1.27 [0.96, 1.67]); gravedad cortada con 513/1020, signo sigue (tmux `F3_signo`, 438 corridas, tope 60; lector `analysis/f3_cambios_lectura.py`). **Lectura de SNAP-NEAT (Kohl 2009, cap. 7; texto extraído en el scratchpad): el AOS (AP) elige sólo entre 3 mutaciones ESTRUCTURALES muy distintas (NEAT, RBF, cascada), los pesos mutan aparte; AP puro rendía la mitad y necesitó crédito continuo (al operador que modificó por última vez a cada individuo, actualizado cuando mejora) + un quinto de la corrida inicial sin adaptar; se compara contra cada especialista, no contra una mezcla afinada; en el péndulo doble sólo empata con NEAT.** Condiciones del autor: el análisis es sobre el AOS (utilidad que cambie durante la búsqueda), todos los robots reciben los mismos operadores, robots = péndulo, Hopper, Walker (Ant sólo si resulta). **Portafolio v2 (`--portfolio v2`, binario `build/neat_snn_F4` md5 0130a141; clásico = F3b bit a bit): 6 operadores-estrategia: afinar, sacudir, recablear (flip/toggle/reassign), crecer (add_node/add_conn), podar (en bloque, `--prune-frac 0.05`), neuronas (tipo/i_offset/tau).** Prueba 1 lanzada 13:07 (tmux `F4_p1`, `scripts_f4_operadores.sh`, camino 2, semillas 701–710, 270 corridas, 215 a la vez): `v2_uni`, 6 especialistas `v2_esp_<op>` (50 % / 10 %), `v2_ap`, `v2_apx`; carpetas `runs_cluster/F4_<robot>/`; lectura `~/neat-venv/bin/python analysis/f4_lectura.py` (utilidad por cuarto de corrida, especialistas, AOS y referencias F1P20). Reglas en la sección 30. Fin estimado: péndulo esta tarde–noche, Hopper noche, Walker madrugada del miércoles 9. Después: iterar sobre operadores o crédito según la lectura (cada vuelta se anota en la sección 30 antes de lanzar).

**2026-12-07 21:35 — CAMBIOS QUE PIDEN OTRO OPERADOR (sección 29; el autor: «probemos 1, 2», mullo completo).** Idea: la subida sólo pide reajustar pesos; el cambio tiene que volver útil a otro grupo de operadores. (1) **Signo**: péndulo con motor del carro invertido (`mjidp_inv`), Hopper y Walker caminando hacia atrás (`_bk`, `forward_reward_weight = −1` de Gymnasium) → predicción: `g_signo` / `sube_flip`. (2) **Gravedad**: péndulo Luna 0.17 g (`mjidp_gv17`; con Marte casi no cambia), Hopper y Walker Marte 0.4 g (`_gv40`) → predicción: `g_dinamica` (neuron_type, i_offset, tau). Binario `build/neat_snn_F3b` (md5 d8b8de46; sin sufijo = F2e bit a bit). Lanzador `scripts_f3_cambios.sh`: desde `F2R_*/p50_base` (g3750), semillas 711–720, 33 mezclas (`data/rates/cambio_<robot>.txt` = ramas + 4 por grupo) + `cero`, 2040 corridas, tmux `F3_cambios`, carpetas `runs_cluster/F3_<robot>/<env><sufijo>/`. La subida queda pausada (piloto como registro).

**2026-12-07 21:00 — PILOTO DE LA SUBIDA LEÍDO (90/90) Y AP DE MULLO TERMINADO (60/60; la tabla con AP queda completa en datos).** Problema de medición: el campeón examinado es el mejor de toda la corrida y en `cont` suele ser un genoma de plano (examen engañoso: péndulo 3° 2.1 s con la población en 39 s). Desviación anotada en la sección 28.1: en la subida se mide la curva reservada en el entorno vigente y, desde la prueba de espacio, el examen del campeón reevaluado en subida (`--reeval-top 10`, ya en `scripts_f3_subida.sh`). **Ángulos por la regla: péndulo 8°, Hopper 8°, Walker 3°** (Walker a 5° no se recupera: 2.4 de 9.2 m). La población se adapta rápido (péndulo 3–5° recupera 80 % en 375 gens). **Prueba de espacio lista, sin lanzar (pide visto bueno):** `TANDA=espacio ANG="idp:80 hopper:80 walker:30" JOBS=140 bash scripts_f3_subida.sh` (930 corridas, ~1 día dentro de la mitad de mullo).

**2026-12-07 18:13 — xi: CONFIRMACIÓN DE LAS RAMAS LANZADA por el autor (commit cc0caf9): bases 1326906 (60), desde el inicio 1326907 (320), ramas 1326908 (500, `afterok` de las bases: si una base falla quedan en espera sin partir; revisar con `squeue -u $USER -h -o '%j %T %r' | sort | uniq -c`). Avance: `ls runs_cluster/F2C_*/*/*/s*/best_genome.txt | wc -l` (meta 880). Fin estimado ~sábado 12.**

**2026-12-07 18:10 — PLAN NUEVO DEL AUTOR («vamos con todo», semana sin reunión): (1) xi = confirmación de las ramas (sección 27); (2) mullo = SUBIDA, cambio de terreno a mitad de la evolución (sección 28; el autor descartó dañar un motor porque no se ve).** Subida = sufijo `_sl<k>` (décimas de grado) en `mjidp`, `mjhopper_h0`, `mjwalker_h0`: gravedad girada (`include/neat/slope.hpp`, `applySlope` en `mujoco_idp.cpp`, sufijo leído en `env_factory.cpp`); binario congelado `build/neat_snn_F3` (md5 cfe5f03b; sin sufijo bit a bit igual a F2e; reanudar una corrida de plano con el entorno inclinado funciona, `config.txt` no se reescribe: el ángulo queda en el nombre de la carpeta). Lanzador `scripts_f3_subida.sh` (`TANDA=caida | piloto | espacio`), carpetas `runs_cluster/F3_<robot>/<env>_sl<k>/`. **Caída inmediata (30 campeones de g3750, `results/f3_caida.csv`): a la mitad con 1.5° en péndulo y Walker y con 5° en Hopper; a 3° el péndulo queda en 0.09 y Walker en 0.07.** Por eso el ángulo se elige por recuperación: **piloto corriendo desde las 18:00 (tmux `F3_piloto`, 90 corridas: `cont` y `cero` a 3°, 5° y 8°, semillas 736–740; regla escrita en la sección 28: el ángulo mayor con caída ≤ 60 % y recuperación ≥ 50 %); fin estimado péndulo ~21:00, Hopper ~medianoche, Walker martes en la mañana.** Después: `TANDA=espacio ANG="idp:K hopper:K walker:K" bash scripts_f3_subida.sh` (29 mezclas + plano + cero, semillas 711–720; ~960 corridas, tope dentro de la mitad de mullo). **Confirmación para xi: `scripts_f2_confirma.sh` (880 corridas: 60 bases + 500 ramas + 320 desde el inicio, semillas 721–740, binario F1s; ramas desde copias de punto de control, verificado bit a bit contra el método de la sección 25); comando: `PART=batch bash scripts_f2_confirma.sh` tras `git pull` (DRY=1 antes).** Lectores por escribir: `analysis/f2_confirma_lectura.py`, lector del piloto y del espacio de la subida; evoviz debe dibujar el piso inclinado.

**2026-12-07 12:15 — RAMAS TERMINADAS Y AP COMPLETO EN xi; ÚLTIMAS 60 DE AP LANZADAS EN MULLO.** Ramas (252/252, 0 fallos, n 10 en las prometedoras): péndulo p25 baja_del_node ×1.10 [1.02, 1.18], baja_tau ×1.09 [1.03, 1.15]; p50 a1 ×1.08, baja_tau ×1.06, sube_add_node ×1.06 (IC sobre 1); Hopper p25 otra ×1.10 [1.00, 1.23], baja_add_conn ×1.07 [1.01, 1.15]; Hopper p50 y Walker: nada separa y muchos cambios empeoran (Hopper p50 12 de 28 con IC bajo 1, Walker p25 10 de 26). Espacio a lo más 5–10 %, sin confirmar (maldición del ganador). Siguiente según la sección 25: confirmación de las 3 mejores por robot y punto con semillas 721–740 (+ brazo «misma mezcla desde el inicio» para separar cambio de mezcla fija mejor); lanzador por escribir y aprobar. xi: AP camino 2 250/250, camino 1 casos 1–2 60/60, caso 3 101–106 90/90, nada en cola. mullo: tmux `F1cierre_c1_caso3_ap` (camino 1, caso 3, AP, semillas 107–110, 60 corridas × 2 hebras); fin estimado péndulo hoy en la tarde, Hopper esta noche, Walker martes 8. Después: lector de la tabla con AP (los datos de xi deben traerse por CSV o leerse allá).**

**2026-12-02 16:20 — ERROR EN EL RECORTE DE LAS 12:48: el filtro sólo relanzó el péndulo (la expresión no aceptaba dígitos en `mjhopper_h0` / `mjwalker_h0`); Hopper y Walker estuvieron detenidos 12:48–16:15. Corregido: tmux `F2_ramas_prom2` (`logs/tasks_F2R_prom2_20261202.txt`, 168 corridas, tope 142 en `logs/jobs_F2R_prom2`), retoman desde su punto de control. Péndulo prometedor terminado (82/84, n 10): p25 baja_del_node ×1.10 [1.02, 1.18], baja_tau ×1.09 [1.03, 1.15]; p50 a1 ×1.08 [1.02, 1.16], baja_tau ×1.06 [1.02, 1.12], sube_add_node ×1.06 [1.01, 1.11]. Ojo: con 27 comparaciones algunas pasan por azar (por eso la confirmación con 20 semillas), y sin un brazo «baja_tau desde el inicio» no se sabe si gana el cambio a mitad de corrida o una mezcla fija mejor. Fin estimado Hopper jueves 3, Walker jueves noche–viernes 4.**

**2026-12-02 12:48 — RAMAS RECORTADAS A LO PROMETEDOR (pedido del autor: «deja corriendo lo prometedor nomás»). Por robot y punto se siguen sólo el control `igual` y las 8 mezclas mejor ubicadas en la lectura parcial de las 12:45 (lista en `neat-snn/logs/F2R_prometedoras_20261202.txt`); quedan 84 corridas (168 hebras) en tmux `F2_ramas_prom` (`logs/tasks_F2R_prom_20261202.txt`, tope `logs/jobs_F2R_prom`). Al detener la cola anterior con SIGTERM, parallel mató también las 272 corridas en curso (error mío): todas retoman desde su punto de control (cada 375 gens). Las 20 mezclas descartadas quedan incompletas (4–7 semillas en p25, ~4 en p50); para la regla de la sección 25 sólo cuentan las top 3, que siguen. Anotar la desviación en la metodología.**

**2026-12-02 12:40 — mullo A LA MITAD (pedido del autor: «dejemos espacio para los demás»): `F2_ramas` limitado a 144 corridas × 2 hebras = 288 hebras (`logs/jobs_F2R_p25` y `jobs_F2R_p50` en 72 cada uno y en sólo lectura, para que el bucle del lanzador no suba `p50` a 275). Baja sola a medida que terminan las corridas en curso (279 a las 12:40; ~4 h). Fin estimado nuevo: péndulo y Hopper ~viernes 4, Walker ~sábado 5. Parcial de las ramas (4–7 semillas): casi ningún cambio de mezcla mejora al control (péndulo: baja_tau ×1.08 [1.00, 1.16], baja_toggle ×1.07 [1.02, 1.13]); en Hopper y Walker 11 de 26–27 cambios empeoran con IC bajo 1. Las 60 corridas de AP del camino 1 en mullo (semillas 107–110) siguen sin lanzar: esperan hebras libres dentro del mismo tope.**

**2026-12-01 23:15 — DECISIÓN DEL AUTOR: LA FASE 1 SE CIERRA CON AP (`ap_ranklin_b08`) Y SE ASUME EL LÍMITE DEL AOS SIN ESTADO (`docs/metodologia-aos.md` sección 26, párrafos «Piloto 2» y «Decisión del autor»).** Pilotos en mullo: el crédito retrasado ordena igual que el inmediato (0.90–0.97) y `ppmed` no olvida la partida → fuera; `ppme` olvida la partida (0.93–0.98) pero lleva los tres robots a la misma mezcla (correlación entre robots 0.85–0.98: i_offset + del_node, el resto al 1 %); péndulo 18–39 s (1/11 11.3, Optuna 43.2), Hopper peor que las fijas a g2500 (4–8 vs 10.8 m), Walker empata. Causa: con crédito justo el orden de éxito por operador (y de éxito × tamaño) es el mismo en los tres robots; un AOS que aprende hijo por hijo no puede distinguirlos. **Tabla completa con AP (2 caminos × 3 casos × 3 robots), todo con `build/neat_snn_F1s` (mismo binario que las fijas y el MW ya corridos): xi camino 2 `TANDA=xi BIN=build/neat_snn_F1s RUN=slurm PART=batch MAXCONC=128 bash scripts_f1_par.sh` (250: AP desde 7 partidas + fijas 1/11 y Optuna, semillas 701–710, `F1N_<robot>/`); xi camino 1 `CAMINO=1 AOS=ap TANDA=casos12 RUN=slurm ... bash scripts_f1_cierre.sh` (60, `F0_casos_*/ap_caso1|ap_caso2v2`, semillas 101–110) y `CAMINO=1 AOS=ap TANDA=caso3 S0=101 S1=106 RUN=slurm ...` (90, `C3P150_*/alea<k>__ap`); mullo `CAMINO=1 AOS=ap TANDA=caso3 S0=107 S1=110 JOBS=60 bash scripts_f1_cierre.sh` (60). Después fase 2 (AOS con estado), a conversar con la lectura de la prueba de espacio (`F2_ramas`, péndulo y Hopper mié 2 en la mañana).** Lector de la tabla con AP: por escribir.

**2026-12-01 15:40 — FASE 1 REHECHA EN CURSO (reunión del 1 dic cancelada por el autor: «quiero llevar la conversación al AOS sin estado»; `docs/metodologia-aos.md` sección 26, escrita antes de lanzar).** Hallazgos del día: (1) **el MW (`mw_*`, el AOS elegido) tiene un ancla: cada generación calcula «mezcla de partida × exp(2·z)»**; la mezcla final depende de la partida (correlación entre partidas 0.08–0.22; PM y AP 0.93–0.99): lo medido con el MW desde mezclas malas (caso 3) mide el ancla. (2) `analysis/f1_adapta.py` (`results/f1_adapta_{p20,b150}.csv`): ninguna de las 37 variantes aprende una mezcla distinta por robot (no se mueven, se mueven al azar, o empujan la misma dirección con distinta fuerza; AP: borrar neurona 77 / 56 / 32 %). (3) Ruido de 4 episodios moderado (concordancia con 100 episodios 0.64–0.77); la causa del sesgo es el crédito: 21–43 % de los hijos no cambian nada y cobran el lugar de su padre (perturbar pesos 0 %). **Diseño nuevo:** crédito pareado `--credit par` (hijo vs su padre reevaluado en los mismos episodios, neutros fuera, éxito 0/1; ~3.5 evaluaciones extra por generación, presupuesto igualado con `--max-evals 150020`), variante retrasada `--credit pardelay --delay 25`, selector `ppm` sin ancla (tasa de éxito encogida, paso 5 % desde la mezcla vigente) con reparto exponencial relativo `--ppm-temp 0.15` (el proporcional quedaba casi en 1/11). Binario congelado `build/neat_snn_F1n` (md5 275fb2d2; sin opciones nuevas = F2e bit a bit; reanudación idéntica). Lanzador `scripts_f1_par.sh` (`TANDA=verif | piloto | piloto2 | xi`); lector del piloto `analysis/f1n_piloto.py`. **En mullo:** piloto 1 (`F1Npiloto`, reparto proporcional; sirve para la regla del brazo retrasado) y piloto 2 (`F1Npiloto2`, tmux `F1N_piloto2`, 72 corridas, `ppme` y `ppmed`). **Para xi (cuando el piloto 2 pase):** commit y pull, compilar y copiar a `build/neat_snn_F1n`, `TANDA=verif bash scripts_f1_par.sh` (debe decir VALIDADO), `TANDA=xi RUN=slurm PART=batch MAXCONC=128 bash scripts_f1_par.sh` (650 corridas, semillas 701–710, pareadas con `C3P20` de xi). Sigue corriendo la prueba de ramas (`F2_ramas`).

**2026-12-01 11:55 — CRÍTICO LEÍDO, TESIS REENCUADRADA POR EL AUTOR Y PRUEBA DE ESPACIO LANZADA EN MULLO («hazlo, puedes usar todo el cluster»; reunión con el profesor hoy 14:00; `docs/metodologia-aos.md` sección 25, escrita antes de lanzar).** (1) **Crítico por robot (sección 23), 10 semillas en los 3 robots, 0 fallos (lector `analysis/f2_crit_lectura.py`; ojo: el patrón `s71*` deja fuera la semilla 720 al contar): crítico / caso 2 en 13 de 14 celdas con IC que incluye 1 (péndulo 1.03 / 1.03 / 0.95 / 0.91 / 1.01 desde uni / opt / a1 / a3 / a5; Hopper 1.08 / 0.98 / 1.12 / 1.02 / 1.03; Walker 1.01 / — / 1.10 / 0.79 [0.62, 0.97] / 1.04); sin estado 0.25–1.09; peor celda crítico 0.79 contra 0.25 del sin estado: pasa la regla.** Segunda versión (sección 24): `crit1` peor celda 0.90, `crite` 0.84, pero cada una queda bajo `crit` en una celda con IC bajo 1 (crit1 péndulo uni ×0.89 [0.82, 0.97] n 7; crite Walker a1 ×0.76 [0.54, 0.98]): por la regla ninguna reemplaza; la decisión temprana no funcionó. Red contra árboles (`analysis/f2_critico_red.py`, R2 en semillas 711–720): péndulo 0.543 / 0.554–0.569, Hopper 0.412 / 0.375–0.418, Walker 0.212 / 0.245–0.255: la red predice al menos igual (sin probar dentro del binario). (2) **Objeción del autor, aceptada: el crítico por robot equivale a un afinado más caro (unas 500 corridas contra unas 45 de Optuna), termina en la misma mezcla desde cualquier partida y la mezcla fija sola (`q_propio`) rinde igual: no hay evidencia de que el estado aporte. Tesis en palabras del autor: un AOS sólo puede superar a la mejor mezcla fija si conviene cambiar la mezcla durante la corrida; lo alcanzable es llegar al nivel de Optuna sin pagar el afinado por robot y no hundirse desde una mezcla mala. Si el AOS con estado pide más datos que Optuna, debe ganarle.** Rechazó el crítico entrenado en otros robots («es adecuarse a los entornos escogidos»): no volver a proponerlo. Tabla de orden acordada: pregunta 1 ¿importa la mezcla? (casos fijos), 2 ¿un AOS sin información previa llega al nivel afinado? (pob 150 sí en los 3; pob 20 sólo péndulo), 3 ¿el estado agrega algo? (abierta). (3) **Prueba de espacio (tmux `F2_ramas`, `scripts_f2_ramas.sh`, binario F2e, carpetas `runs_cluster/F2R_<robot>/<env>/`): el caso 2 se corre hasta la generación 1875 y 3750; desde cada punto, misma población, se continúa con 29 mezclas (`data/rates/ramas_<robot>.txt`: igual = control, cada operador ×3 y ÷3, otra, critico, sinestado, a1, a3, a5), semillas 711–720, 1740 continuaciones; bases también para 721–740 (confirmación). Etapas encadenadas: base25 (90 × 6 hebras) → p25 (185 a la vez) + base50 → p50; tope 275 corridas.** Regla: las 3 mejores por robot y punto se confirman con 20 semillas nuevas; hay espacio si alguna confirma con IC sobre 1; si ninguna, la fase 2 se cierra como resultado negativo con causa demostrada. Señal previa sin corridas: la mezcla que recomienda el crítico casi no cambia entre inicio, medio y final. Pendiente: lector de las ramas (`analysis/f2_ramas_lectura.py`, por escribir), lanzador de la confirmación, verificar que las bases reproducen F1P20 `ref_*`. Fin estimado: péndulo y Hopper miércoles 2 en la mañana, Walker miércoles tarde–noche. Idea del autor sin decidir: volver a buscar entornos donde el AOS importe (ya se intentó en noviembre sin éxito).**

**2026-11-30 23:37 — CRÍTICO, PARCIAL BUENO Y SEGUNDA VERSIÓN LANZADA EN MULLO (el autor: «el que decidas, diséñalo, hazlo y córrelo en las hebras restantes»; reunión con el profesor el martes 1 dic; `docs/metodologia-aos.md` sección 24, escrita antes de lanzar).** Tanda de la sección 23 a las 23:19: 253/370, 0 fallos (péndulo 108/130, Hopper 108/130, Walker 37/110, termina de madrugada). Lector nuevo `analysis/f2_crit_lectura.py`. **Examen, péndulo y Hopper con 10 semillas en casi todas las celdas: el crítico llega al nivel del caso 2 desde las cinco partidas (crítico / caso 2 entre 0.90 y 1.12, todos los IC incluyen 1); péndulo: 1/11 37.8 s, Optuna 38.1, aleatoria 1 34.2, aleatoria 3 32.2 (n 7), aleatoria 5 37.0 (caso 2 36.8); Hopper: 13.9 / 12.6 / 14.4 / 13.1 / 13.2 m (caso 2 12.9). El AOS sin estado en el péndulo queda en 0.73 (1/11), 0.66 (a1), 0.27 (a3) del caso 2 con IC bajo 1; crítico / sin estado con IC sobre 1 en péndulo 1/11 ×1.42 [1.07, 2.23], péndulo a1 ×1.50 [1.06, 2.49], Hopper a1 ×1.26 [1.05, 1.59].** Walker parcial (2–6 por celda, sin lectura): 1/11 y a1 ~12–13 m (nivel del caso 2), a3 7.4 m = 0.64 del caso 2 (la fija 3.6), a5 por ver. **Registro `critico.csv`: dentro de cada robot el crítico termina en casi la misma mezcla desde cualquier partida (funciona como «llevar a la mezcla buena del robot»; el estado casi no cambia la recomendación); su punto débil es el arranque: primera decisión en la generación 375 y medio paso; desde a3 la red ya está inflada (85 / 99 / 114 neuronas contra 21–52).** Costo (`analysis/f2_critico_costo.py`, `results/f2_critico_costo.txt`): R2 en corridas no vistas con 50 / 200 / 400 / todas las corridas previas: péndulo 0.33 / 0.46 / 0.52 / 0.54, Hopper 0.27 / 0.32 / 0.39 / 0.41, Walker −0.33 / 0.12 / 0.21 / 0.21 (Walker necesita ~400). **Segunda versión (tmux `F2_crit2_c2`, `TANDA=crit2 ORDEN="walker hopper idp" JOBS=185 bash scripts_f2.sh`, 280 corridas, semillas 711–720, binario congelado `build/neat_snn_F2e` md5 77e16e61; sin `--critic-early` bit a bit igual a F2d, reanudación idéntica, predicción = sklearn): `crit1_<partida>` = paso completo (`--critic-alpha 1`), `crite_<partida>` = decisión extra en la generación 25 con paso completo (`--critic-early 25 --critic-early-alpha 1`) y después igual; partidas uni, opt, a1, a3, a5.** Regla sección 24: una variante reemplaza al crítico si mejora su peor celda contra el caso 2 y no queda bajo `crit` con IC entero bajo 1 en ninguna celda. Lectura: `~/neat-venv/bin/python analysis/f2_crit_lectura.py` (cubre las dos tandas). Fin estimado: péndulo y Hopper martes en la mañana, Walker hacia mediodía. Propuesto y sin lanzar: crítico entrenado con 50 y 200 corridas (prueba de costo). Falta escribir en la metodología 20.1 (islas) y el resultado de la 22.**

**2026-11-30 13:02 — FASE 2, DISEÑO NUEVO LANZADO EN MULLO («ok vamos con 550 hebras… si es algo que hacen en otros papers me sirve»; `docs/metodologia-aos.md` §23, escrita antes de lanzar).** AOS con estado = **crítico aprendido fuera de línea por robot** (esquema de la literatura, tipo DE-DDQN: la política se entrena antes y luego se usa): modelo «estado + mezcla -> progreso» (`analysis/f2_critico_entrenar.py` -> `data/critic/<robot>_c2.txt`; péndulo 602, Hopper 556, Walker 531 corridas de pob 20, sin las semillas 711–720; R² por corrida 0.48 / 0.37 / 0.26). Flag `--critic` (+ `--critic-alpha 0.5`, `--critic-margin 0.01`): en cada sonda (5 % de la corrida) calcula el estado, busca la mejor de 4000 mezclas candidatas y mueve la mezcla vigente la mitad del camino si la ganancia predicha supera el margen; fija pasado el 80 %; registro `critico.csv`. Binario congelado `build/neat_snn_F2d` (md5 b8f14175; sin `--critic` bit a bit igual a F1i; predicción en el binario = sklearn, diferencia 0, `analysis/f2_critico_verificar.py`; reanudación idéntica). **Tanda: tmux `F2_crit_c2` (`TANDA=crit ORDEN="walker hopper idp" JOBS=275 bash scripts_f2.sh`), camino 2, semillas 711–720, 370 corridas, carpetas `runs_cluster/F2P20_<robot>/<env>/{crit,mw,fija}_<partida>/`: partidas uni (1/11), opt (Optuna pob 20; no en Walker), a1 / a3 / a5 (mezclas aleatorias 1, 3, 5); desde cada una el crítico (`crit_*`), el AOS sin estado (`mw_*` = mw_ranklin_e2) y la fija (`fija_a*`; 1/11 y Optuna fijas = F1P20 `ref_*`).** Regla §23: el crítico pasa si su peor celda (robot × partida) contra el caso 2 supera a la del AOS sin estado; además rescate desde las aleatorias y no dañar desde 1/11 y Optuna. Pendiente: lector de esta tanda (por partida; `f2_lectura.py` no la cubre), curva de R² contra número de corridas (costo del crítico). Fin estimado: péndulo y Hopper martes 1 dic en la mañana, Walker martes tarde–noche (máquina llena, 550 hebras).**

**2026-11-30 12:50 — COMPROBACIÓN `F2_critico_c2` (90/90) E ISLAS (90/90) CERRADAS, 0 fallos; nada corriendo en mullo.** Camino 2, semillas 701–710, examen (`analysis/f2_lectura.py`). **Mezclas fijas del modelo entre corridas (regla §22): `q_propio` péndulo 38.4 s (/ 1/11 ×2.84 [1.88, 5.27]; / caso 2 ×0.97), Hopper 13.0 m (×1.09 [0.97, 1.24]), Walker 13.1 m (×1.02 [0.86, 1.22]); `q_ajeno` 33.2 s / 12.8 m / 11.3 m (Walker ×0.88 de 1/11); `q_comun` 36.4 s / 12.5 m / 10.8 m (Walker ×0.84 [0.70, 1.01]).** Pareado: q_ajeno / q_propio péndulo ×0.86 [0.80, 0.93], Hopper ×0.98, Walker ×0.86 [0.64, 1.08]; q_comun / q_propio Walker ×0.82 [0.71, 0.94]. **Lectura por la regla: nada supera a 1/11 en Hopper ni Walker con IC sobre 1 → la vía «aprender entre entornos y trasladar» se descarta en los robots; la predicción «add_node frena en los 4 robots, hay espacio sobre 1/11» NO se confirmó.** Lo que sí queda: `q_propio` es el único de los 19 brazos probados que no cae en ningún robot (peor robot / caso 2 0.97; mw_ranklin_e2 0.92), pero es una mezcla fija por robot sacada de > 500 corridas de ese robot (equivale a otro afinado, no es AOS). **Islas, final: islas_ctrl 27.5 s / 10.2 m / 10.6 m, islas_libre 26.7 / 10.3 / 11.5, islas_mw 34.9 / 10.1 / 10.9 (peor robot 0.69 / 0.67 / 0.77): dividir la población cuesta 15–20 % en los robots y ninguna variante lo recupera; la prueba entre islas declara «evidencia» en 40 / 50 / 60 % de las ventanas del control (péndulo / Hopper / Walker), igual que en los brazos que adaptan (40–57 %), repartida mitad y mitad; lambda_c final 0.57 / 0.56 / 0.38.** Falta escribir §20.1 y el resultado de §22 en la metodología; decidir con el autor el diseño de la fase 2.**

**2026-11-29 21:10 — ANÁLISIS PREVIO DE LA FASE 2 Y COMPROBACIÓN LANZADA (el autor descartó el piso por operador: «sería configurar a mano»; pidió analizar todo lo necesario para la fase 2 con 100 hebras; `docs/metodologia-aos.md` §22).** Pregunta: si ninguna señal DENTRO de una corrida distingue entornos, ¿la información está ENTRE corridas y se traslada de un robot a otro? `analysis/f2_estado_extraer.py` arma una tabla (estado de la búsqueda, mezcla del tramo siguiente, progreso en episodios reservados) con las corridas ya hechas: camino 2 = 1799 corridas completas (péndulo 622, Hopper 576, Walker 541, Ant 60; > 50 brazos por robot), camino 1 = 1991. `analysis/f2_estado_analisis.py` (árboles con refuerzo de gradiente, progreso de 4 tramos ~ estado + mezcla): **camino 2: el estado explica 17–23 % del progreso que viene y la mezcla suma ≤ 1.7 puntos (efecto chico por tramo, se acumula); pero el modelo del propio robot ordena bien brazos que no vio (Spearman 0.57–0.59 con el examen final en péndulo, Hopper y Walker); dejando un robot fuera: péndulo 0.76, Hopper 0.27, Walker −0.02. Efecto por operador según el modelo (3 → 20 %): add_node frena el progreso en los cuatro robots (péndulo −5.0, Walker −3.7, Hopper −2.1, Ant −0.7), add_conn y reassign_w ayudan; el perfil de efectos de péndulo y Walker se parece (0.86).** Camino 1: efectos chicos y sin parecido entre robots; traslado nulo (−0.07, −0.12); modelo propio 0.28 (Hopper) y 0.52 (péndulo). Variables de estado tempranas revisadas (primer 10 % de la corrida, por semilla): rango de una copia y neuronas ocultas del mejor no separan entornos; «perturb_w entre los creadores de campeón» separa en parte (péndulo 0.72, Hopper 0.24, Walker 0.26, Ant 0.08). Otro crédito probado sin corridas: operador que crea al nuevo campeón y su linaje de 10 pasos = crédito inmediato en Hopper y Walker (0.98–1.00). **Comprobación lanzada 20:59 (tmux `F2_critico_c2`, `TANDA=critico`, binario F1i): mezclas fijas recomendadas por el modelo (`analysis/f2_estado_mezclas.py`, `data/rates/q_*.txt`): `q_propio` (modelo del robot), `q_ajeno` (modelo sin ese robot) y `q_comun` (una para todos), camino 2, semillas 701–710, péndulo / Hopper / Walker, 90 corridas, tope total 50 corridas = 100 hebras (tmux `cap_critico` sube la concurrencia cuando terminan las islas).** Regla §22: si q_propio supera a 1/11, aprender entre corridas sirve por entorno; si q_ajeno no queda bajo q_propio, se traslada (base de una fase 2 que aprende entre entornos); si q_comun supera a 1/11 en los tres, 1/11 no era lo mejor en los robots y sí había espacio; si nada supera a 1/11 en Hopper ni Walker, se descarta. Lectura: `python3 analysis/f2_lectura.py` (brazos q_*). Fin estimado: lunes 30 a mediodía–tarde. Islas: 57/90, terminan de madrugada.**

**2026-11-29 20:15 — ISLAS, PARCIAL (55/90, 0 fallos; péndulo 3/8/8, Hopper 9/8/10, Walker 3/2/4 de 10 por brazo ctrl/libre/mw): LA COMPARACIÓN ENTRE ISLAS NO TIENE SEÑAL.** En `islas_ctrl` (las dos islas con la MISMA mezcla) la prueba declara «evidencia» en 42 % (péndulo), 50 % (Hopper) y 61 % (Walker) de las ventanas: son falsos positivos (pendiente con serie autocorrelacionada), a la misma tasa que en los brazos que adaptan (41–57 %). En `islas_mw` gana la isla de lambda alta 24–30 % y la de lambda baja 23–30 % en los tres robots, también en el péndulo; lambda_c termina en 0.55 / 0.56 / 0.41 (péndulo / Hopper / Walker): paseo al azar, sin diferencia por entorno. Examen parcial: péndulo islas_mw 36.4 s (×0.96 del sin estado; le basta el crédito a media fuerza), islas_libre 24.3, islas_ctrl 17.2 (n 3); Hopper islas_ctrl 9.6 m (×0.79 [0.52, 1.08] de 1/11: dividir la población cuesta), libre 9.3, mw 10.1; Walker sin lectura. **Lectura: ni en el péndulo, donde la mezcla cambia el resultado final ×2.7, se ve una diferencia de progreso entre dos subpoblaciones de 10 en ventanas de 100 generaciones; el efecto de la mezcla aparece a escala de miles de generaciones (1/11 en el péndulo se degrada pasada la gen ~2000).** Con esto, todas las señales disponibles DENTRO de una corrida (crédito inmediato, mejora sobre el campeón, genealogía, progreso de la población, competencia entre islas) fallan en distinguir entornos; la única que lo hace es comparar corridas completas (Optuna). Pendiente: terminar Walker (~madrugada), tabla final y decidir con el autor el encuadre de la fase 1.**

**2026-11-29 12:10 — ARREGLO DE LA FASE 1 LANZADO EN MULLO («vamos con eso, 200 hebras»; objetivo del autor: un AOS que se acomode a cada entorno; `docs/metodologia-aos.md` §20).** Revisión previa: la señal de genealogía de los sobrevivientes correlaciona 0.96–0.97 con el crédito inmediato en Hopper y Walker (no sirve), y en las 30 mezclas de Optuna de pob 20 la tasa de perturb_w correlaciona +0.63 con el resultado en Walker (el AOS la baja a 2 %) y flip +0.49 en Hopper (el AOS lo baja a 3–6 %): lo que distingue entornos sólo se ve a nivel de mezcla y de corrida. Las especies de NEAT viven una mediana de 1 generación con pob 20 (no sirven como grupos). **Diseño: 2 islas aisladas de igual tamaño, cada una con su mezcla; cada 100 gens se compara su progreso (pendiente de la diferencia del cuartil superior, mismos episodios) y sólo con |t| > 2 cambia la mezcla; el campeón de la isla más avanzada migra a la otra.** Brazos: `islas_ctrl` (sin adaptación), `islas_libre` (la que progresa menos copia la mezcla de la otra + cambio), `islas_mw` (lambda del crédito de mw_ranklin_e2 decidido por la competencia; parte con una isla en la mezcla base). Flags `--islands 2 --island-mode none|free|lambda`, `--island-*`; registro `islas.csv` por corrida. Binario `build/neat_snn_F1i` (md5 289a2311; sin islas bit a bit igual a F2c; reanudación idéntica; islas 10 y 10). tmux `F2_islas_c2`: camino 2, semillas 701–710, 90 corridas, carpetas `F2P20_*/…/islas_*`; lectura `python3 analysis/f2_lectura.py` (y `islas.csv` para ver lambda y mezclas). Fin ~medianoche. Las ideas de operador fino (12 operadores) y de límites al AOS se dejaron fuera: no hacen que el AOS se acomode al entorno.**

**2026-11-29 11:50 — FASE 2, SEGUNDA VUELTA CERRADA (540/540, 0 fallos): NINGÚN BRAZO PASA LA REGLA §19, Y QUEDA EXPLICADO POR QUÉ FALLA EL AOS SIN ESTADO.** Camino 2, peor robot contra el caso 2 (10 semillas): mw_ranklin_e2 0.92 (referencia), mw_champ_e1 0.84, mwg 0.80, mw_rankcen_e2 0.79, sa_n 0.53, sa_s 0.50, mw_champ_e2 0.42, freno 0.42, timon 0.29, freno_f 0.24. Walker pob 20: los brazos que casi no se apartan de 1/11 quedan en su nivel (freno 12.2, freno_f 12.8 m; 1/11 12.5) y TODOS los que adaptan la mezcla quedan en 10.2–11.1 m (mwg 11.1, champ_e1 10.8, sa 10.6–10.7, rankcen 10.2, champ_e2 10.2). Camino 1: todo empata (peor robot 0.83–1.00; rankcen 1.00/1.01/1.00; champ_e2 Walker ×1.12 [0.99, 1.22]). **Por qué falla: la mezcla final del AOS es casi la misma en los 3 robots con los tres créditos probados (correlación entre robots de la mezcla, camino 2: ranklin 0.82–0.97, champ_e1 0.90–0.96, rankcen 0.95–0.98): el crédito inmediato aprende una clasificación general de operadores, no lo que pide cada tarea. Esa mezcla no se parece a la afinada: Optuna pob 20 pone flip en 21 % (péndulo) y 29 % (Hopper) y add_conn en 23–27 %; el AOS deja flip en 3–6 %.** Corregir el sesgo de poda (H5) y el linaje (H3) cambia la mezcla pero no la vuelve específica ni mejora el resultado. Único brazo con mezclas distintas por robot: sa_n (política heredada; correlación −0.2 a 0.0 con pob 20; con pob 150 sube perturb_w a 24–25 % en Hopper y Walker, al revés que el crédito, y empata), pero con pob 20 falla en el péndulo (21 s). Siguiente (propuesto al autor, sin programar): rehacer el AOS con señal de largo plazo (participación de cada operador en la genealogía de los sobrevivientes), que es lo que sí distingue entornos.**

**2026-11-28 22:15 — FASE 2, SEGUNDA VUELTA, PARCIAL (284/540, 0 fallos; quinta hipótesis H5 agregada a mediodía: `mw_champ_e1/e2` = `--credit champ`, crédito = mejora sobre el campeón de la especie reevaluado en los mismos episodios; binario `neat_snn_F2c`, tmux `F2_sel3_c1/c2`, §19.1).** Motivo de H5 (pregunta del autor «¿hay algo mal implementado?»): con 1/11 fijo el crédito por rango ordena los operadores casi igual en los 3 robots (arriba i_offset, del_node, add_conn; abajo perturb_w 0.27–0.41) y una copia sin cambio (élite reevaluada) caería en 0.60 en Hopper y 0.54 en Walker, igual que los mejores operadores: mide «daño menor». Mezcla final de mw_ranklin_e2: perturb_w 2–4 % en todo; del_node 40–45 % péndulo, 31 / 13 % Hopper (pob 20 / 150), 18 / 11 % Walker. **Camino 2, péndulo (n 9–10) y Hopper (n 6–10) casi completos: NINGÚN brazo supera al AOS sin estado.** Péndulo (sin estado 36.7 s): mw_rankcen_e2 35.8 (×0.98), mw_champ_e1 34.7 (×0.94 [0.81, 1.06]), mwg 31.8 (×0.85 [0.72, 0.93]), sa_n 21.2, sa_s 19.8, freno 16.5, mw_champ_e2 11.7 (inestable: add_node 25 %, 532 neuronas), timon 9.8, freno_f 9.6. **H1 refutada en el péndulo: el freno casi nunca se dispara (add_node en 9 % el 99 % del tiempo) y la red sigue en 22–26 neuronas hasta media corrida con mal rendimiento: el daño de 1/11 no es el tamaño (igual que H20-A).** Hopper: todos ≈ 1/11 (mwg 12.9, rankcen 12.4, freno 11.9–12.1, champ_e1 11.3; sa 9.8). H5 con eta 1 quita la carga de poda (del_node 15 % péndulo, 14 % Hopper, contra 40 y 31 %) y rinde lo mismo; perturb_w sigue en 2–3 % → eso no era sesgo. **Walker camino 2 sin lectura (1–4 de 10 por brazo; las que terminan primero son las que no dieron el salto: freno s701 es bit a bit igual a 1/11 hasta g2500, un solo paso del freno cambia la trayectoria y pierde el salto de g4000–6000, 598 contra 1739 → Walker con pob 20 es de cola pesada y las semillas pareadas no ayudan).** Walker corriendo en g4475–7426 (fin ~02:00–03:00 del domingo); camino 1 ~40 % (fin domingo mañana–mediodía). Domingo: leer Walker completo y aplicar la regla §19.**

**2026-11-28 11:50 — FASE 2, SEGUNDA VUELTA LANZADA EN MULLO («plantea hipótesis y pruébalas, usa todo el cluster» del autor; `docs/metodologia-aos.md` §19, escrita antes de lanzar; revisión de literatura en `reports/AOS con estado para NEAT.md`).** Cuatro hipótesis, 7 brazos, todos desde 1/11: H1 `freno`, `freno_f`, `timon` (controlador por reglas: si la red crece > 10 % sin récord del cuartil superior, add_* se divide por 2; se suelta tras 5 ventanas estancadas; `timon` además puede subir al doble); H2 `mwg` (mw_ranklin_e2 con compuerta: sólo se aparta de la mezcla base cuando no hay récords); H3 `mw_rankcen_e2` (crédito de linaje centrado); H4 `sa_n`, `sa_s` (política de mutación heredada en el genoma, sin crédito). **Hallazgo en el código: el crédito por linaje de mw_ranklin_e2 (gamma^k · crédito con rango, neutro 0.5) entra a la ventana como valores 0.06–0.5 y BAJA la calidad del operador del ancestro: diluye en vez de premiar.** Código: `BrakeSelector`, `GatedMWSelector`, `LoggedSelector` (selector.cpp), política `sa` en population.cpp (campo `Genome::sa`, bloque `sa` en el punto de control), flags `--brake-*`, `--sa-*`, `--lineage-mode`. Binario congelado `build/neat_snn_F2b` (md5 645b4ae5; static y mw_ranklin_e2 bit a bit iguales a F2; reanudación idéntica en los 5 selectores; humo 42/42). Tandas: tmux `F2_sel2_c2` (camino 2, semillas 701–710, 210 corridas a la vez, carpetas `F2P20_*`) y `F2_sel2_c1` (camino 1, semillas 501–510, 75 a la vez, `F2P150_*`); 420 corridas, ~570 hebras. Lectura: `python3 analysis/f2_lectura.py` y `--prefix F2P150 --ref F1B --c2 ref_uniforme`. Fin estimado: péndulo esta tarde, todo ~medianoche–madrugada del domingo. Regla §19: pasa el brazo con mejor peor robot contra el caso 2 si supera a mw_ranklin_e2; se permite una vuelta de ajuste de parámetros de H1/H2. Caso 3 del camino 1 en mullo (semillas 107–110) COMPLETO 120/120; falta la parte de xi (101–106) para cerrar la tabla de las fases 0 y 1.**

**2026-11-27 22:50 — FASE 2, PRIMERA VUELTA DE `qmix` DESCARTADA Y DETENIDA (visto bueno del autor). 114 corridas sin fallos. Camino 1, péndulo 10/10: qmix_n_g0 25.0 s (/ caso 1 ×0.69 [0.46, 0.92]), qmix_s_g0 19.5 (×0.54), qmix_s_g05 24.2 (×0.67), contra mw_ranklin_e2 36.9 (×1.02). Camino 2 parcial (n 5–8): péndulo 4–7 s, Hopper 3–5 m (sin estado 36.7 s, 12.8 m). Mecanismo: los tres brazos suben el grupo add_* de 18 % a 27–35 % (el sin estado lo baja a 11 %) y las redes se inflan (campeón camino 1 ~80 neuronas vs 22). Falla también el brazo sin estado → falla de diseño (acción = empujón acumulado con premio poblacional desfasado → deriva), no del estado. Tmux F2_sel y F2_sel_c1 detenidos (carpetas F2P20_*, F2P150_* quedan como registro, reanudables). Sigue el caso 3 del camino 1 en mullo (F1cierre_c1_caso3). Siguiente: rediseño escrito de la fase 2 para aprobación (sin tocar código).**

**2026-11-28 17:08 — FASE 2 (AOS CON ESTADO) LANZADA EN MULLO («parte con esos 2 y continúa hasta tener la fase 2 corriendo» del autor;
`docs/metodologia-aos.md` §18).** Diagnóstico previo (`analysis/f2_diagnostico.py`): el crédito inmediato por operador casi no cambia con
el tamaño del padre ni con la fase (con pob 20 ≥ 95 % de los padres del mismo tamaño) → un bandido contextual por hijo tiene poco de donde
agarrarse; y el AOS sin estado con pob 20 carga del_node en los robots (Hopper 30.9 %, Walker 17.6 %; con pob 150 12.5 / 11.0 %): el
crédito inmediato premia lo que menos daña al hijo. **Diseño: selector `qmix`** (`src/selector.cpp`, flags `--rl-*`): inclinación por grupo
(parámetros / add_* / del_*) decidida cada ~500 hijos por Q-learning tabular sobre el estado de la búsqueda (fase × estancamiento ×
tendencia del tamaño), premio = mejora del cuartil superior de la población entre ventanas (crédito por generaciones). Binario congelado
`build/neat_snn_F2` (md5 cbd32305; reproduce bit a bit F1P20 con mw y con 1/11; reanudación verificada). **Tanda de selección: tmux
`F2_sel`, `scripts_f2.sh`, camino 2, desde 1/11, semillas 701–710, 3 brazos (qmix_n_g0 sin estado, qmix_s_g0 bandido contextual, qmix_s_g05
RL), 90 corridas, carpetas `runs_cluster/F2P20_*`, pareadas con F1P20 de mullo.** Lectura: `~/neat-venv/bin/python analysis/f2_lectura.py`.
Fin estimado: péndulo ~5 h, Hopper ~8 h, Walker ~12 h. **17:15: también el camino 1** («ok lanza eso»): tmux `F2_sel_c1`
(`CAMINO=1 JOBS=80 bash scripts_f2.sh`), mismos 3 brazos, pob 150 × 1000, semillas 501–510, pareado con F1B (ref_uniforme y mw_ranklin_e2
de mullo; validado bit a bit contra F1B Walker s501), carpetas `runs_cluster/F2P150_*`; lectura `analysis/f2_lectura.py --prefix F2P150 --ref
F1B --c2 ref_uniforme`; fin ~1 día. Mullo con ~490 de 576 hebras nuestras. Escalón 3 (DDQN/PPO entre corridas) queda para después de leer esta tanda.

**2026-11-24 22:50 — CIERRE DE LA FASE 1 LANZADO EN xi (plan del autor tras la reunión: llenar la tabla camino × caso × fase con
péndulo, Hopper y Walker; Ant al final de la tesis; sin análisis nuevos; xi entre semana, ranokau y su hermano lascar los fines de
semana).** Regla en `docs/metodologia-aos.md` §17; lanzador `neat-snn/scripts_f1_cierre.sh` (`CAMINO`, `TANDA`, `RUN`), lector
`analysis/caso3_lectura.py`. Un solo AOS: `mw_ranklin_e2`. **Caso 3 = mezcla aleatoria** (pedido del profesor en la reunión, en vez
de la peor mezcla de Optuna): 5 mezclas Dirichlet(1) con piso 0.005, semilla 20261125, `data/rates/aleatoria_{1..5}.txt`, cada una fija
y con el AOS partiendo de ella. Validado en mullo: los comandos reproducen bit a bit corridas de F1P20, F1B y las referencias de F1P20;
humo 66/66. **xi, batch (256 núcleos libres; GPU llena por otros):** 1325080 camino 2 confirmación (AOS en semillas 711–720 + caso 1 y
caso 2 en esas semillas, 80 corridas, 40 a la vez), 1325121 camino 1 confirmación (AOS en 101–120 pareado con caso1 / caso2v2 de
F0_casos, 60, 30 a la vez), 1325152 camino 2 caso 3 (300; tope subido a 128 el mié 25 ~20:30: toma solo los núcleos que liberan las confirmaciones).
**Mié 25 20:30, parcial:** confirmación camino 2 ~47/80: péndulo AOS / caso 1 ×2.13 [1.54, 3.22], / caso 2 ×0.93 (n 8) = confirma la
búsqueda; Hopper ×0.79 / ×0.68 con n 6 (sesgo: terminan primero las que caen); Walker n 1. Camino 1 confirmación 27/60, caso 3 71/300. **Jue 26, CONFIRMACIÓN DEL CAMINO 2 (xi, semillas 711–720, AOS 30/30, casos 49/50): péndulo AOS / caso 1 ×2.50 [1.76, 3.96], / caso 2
×0.92 [0.72, 1.08] (CONFIRMA); Hopper ×0.93 [0.70, 1.15] / ×0.78 [0.58, 0.97] (el caso 2 rindió ×1.20 sobre 1/11 en xi, ×1.02 en mullo);
WALKER ×0.77 [0.58, 0.98] vs 1/11 = el AOS PIERDE (en la búsqueda ×0.97: maldición del ganador de elegir 1 de 37 con 10 semillas).
La afirmación del martes («96 % de la mejor mezcla en el peor robot») NO se sostiene: con semillas nuevas el peor robot queda en
~0.77–0.78. Lo que se sostiene: el AOS sirve cuando la mezcla de partida es mala para la tarea (péndulo); en los robots no aporta y en
Walker cuesta. Caso 3 camino 2 parcial (161/300): péndulo AOS / fija ×2.50 [1.81, 3.66] (n 33, rescata; nivel 0.74 del caso 2),
Hopper ×1.13 [0.86, 1.50] (n 22), Walker ×0.86 [0.66, 1.05] (n 12). Camino 1 confirmación 54/60. Dicho al autor; sin proponer nada nuevo.
**Jue 26, CONFIRMACIÓN DEL CAMINO 1 (xi, pob 150, semillas 101–120, pareado con F0_casos): péndulo AOS / caso 1 ×1.08 [1.02, 1.15]
(35.8 → 38.7 s; caso 2 39.5), / caso 2 ×0.98 [0.92, 1.03]; Hopper ×0.96 [0.91, 1.02] / ×0.93 [0.87, 1.00]; Walker (14/20 pares) ×1.17
[1.06, 1.29] / ×1.08 [1.00, 1.16] (12.9 → 15.1 m; caso 2 13.9).** Cuadro AOS / caso 2 con semillas nuevas: camino 1 0.98 / 0.93 / 1.08,
camino 2 0.92 / 0.78 / 0.77 → con recursos amplios el AOS iguala al afinado en los 3 robots; con recursos limitados sólo en el péndulo.
Hipótesis dicha al autor, sin probar: con pob 20 hay ~19 hijos por generación para 11 operadores → crédito muy ruidoso.
**Vie 27, xi: confirmación camino 2 CERRADA (80/80): Walker AOS / 1/11 ×0.71 [0.51, 0.93] (peor que el parcial); camino 1 58/60 (Walker
18 pares ×1.15 [1.03, 1.29] / caso 2 ×1.07). Caso 3 camino 2 204/300 (96 corriendo, nada en cola): péndulo AOS / fija ×2.56 [1.93, 3.58]
(n 40; alea1 3.0 → 21.0 s, alea4 5.5 → 37.6 s; alea3, 31 % add_node, 7 s en los dos brazos), Hopper ×1.10 [0.90, 1.36] (mejora mezclas malas,
alea1 ×1.74; empeora las buenas, alea5 ×0.83), Walker ×0.81 [0.65, 0.98] (n 18). Patrones: el AOS ayuda cuanto peor es la mezcla de partida;
en Walker pob 20 el AOS termina en ~9–10 m desde cualquier partida → pista para la fase 2: revisar a qué mezcla converge (ops.csv).**
**Sáb 28 (xi): confirmación camino 1 COMPLETA (60/60); caso 3 camino 2 284/300 (16 de Walker corriendo): péndulo ×2.20 [1.70, 2.97] (n 47,
nivel 0.77 del caso 2), Hopper ×1.06 [0.93, 1.23] (n 49), Walker ×0.87 [0.75, 0.99] (n 41). Caso 3 camino 1 (1325807) 47/300: péndulo
×1.20 [1.04, 1.47] (n 17), nivel 0.97 del caso 2; fin estimado dom–lun (Walker). Ranokau y lascar no se usan este fin de semana.**
**Sáb 28: caso 3 camino 1 REPARTIDO (no son semillas extra): xi corre semillas 101–106 (1325807; se cancelaron sus índices 180–299, ninguno
había partido) y MULLO corre 107–110 (tmux `F1cierre_c1_caso3`, 120 corridas a la vez, binario neat_snn_F1s; los dos brazos de cada mezcla
en la misma máquina). Ranokau y lascar no se usan. Con esto se completa la tabla de las fases 0 y 1 en los 3 robots; después: fase 2.**
Comandos del fin de semana dados al autor: ranokau S0=101 S1=105, lascar S0=106 S1=110 (150 corridas cada uno; DRY=1 antes).
**Fin de semana (ranokau y lascar): camino 1 caso 3**
(`CAMINO=1 TANDA=caso3 RUN=slurm ...`, 300 corridas). Después: diseño de la fase 2. Ant de camino 1 confirmado empate: 1326 → 1437
(66.3 → 71.8 m), ×1.08 [0.97, 1.23], 13/20. Presentación del 24 hecha; el autor no la usará más.

**2026-11-24 12:05 — PRESENTACIÓN DEL MARTES 24 (14:00): https://claude.ai/artifact/PjGW2xmbbRm87trpFW9zrT** (9 láminas; gráficos
matplotlib en `neat-snn/results/figs_24nov/`, script en el scratchpad `deck24/figs.py`). Encuadre propuesto al autor: tres referencias fijas
(tasas estándar de NEAT, caso 1 = 1/11, caso 2 = Optuna) en dos caminos; medida = rendimiento en el PEOR robot como fracción de la mejor
mezcla (pob 20: 1/11 0.37, estándar 0.64, AOS mw_ranklin_e2 0.96, Optuna 1.00); AOS / estándar pob 20: péndulo ×1.41 [1.01, 2.30],
Hopper ×1.32 [1.01, 1.80], Walker ×1.53 [1.24, 2.00]. Contra 1/11 en los robots el AOS no tiene espacio (dicho al autor). xi 11:45:
confirmación de Ant camino 1 5/20 (15 en g969–995; fin ~13:00), parcial ×1.36 (65.3 → 88.6 m, 4/5); 0 filas repetidas por el duplicado.

**2026-11-24 11:40 — PRUEBAS DE HIPÓTESIS LEÍDAS (`docs/metodologia-aos.md` §16.3): LA CAUSA EN EL PÉNDULO ES `add_node`.** Péndulo población 20,
1/11 sin add_node: 34.1 s, ×2.52 [1.61, 4.94] vs 1/11 y ×0.97 vs pesos; sin los tres operadores de neuronas 36.4 s. Tope de red (A),
bono (B) y ventana (C, Ant a 50 ms) no explican; ventana 8 ms en el péndulo no aprende (E, sin lectura). Campeones: el péndulo se
resuelve con 0–2 neuronas ocultas; Hopper 2, Walker 8, Ant 26 → el péndulo no necesita estructura oculta y add_node a 0.09 lo daña;
los robots sí la usan. **Retiro la idea «equilibrio vs robótica» como explicación**: lo que separa es cuánta estructura oculta
necesita la tarea. Ant población 20 (39/60): 1/11 63.4 m, pesos ×0.90, mw_ranklin_e2 ×0.97, mw_raw_e1 ×1.04 (defecto/estructura
pendientes, ~g6500). H20 sin_delnodo 4/10 (corriendo). Hoy 14:00: presentación del autor.

**2026-11-23 22:32 — PRUEBA E (ESPEJO DE LA VENTANA) LANZADA ("ok lancemos espejo" del autor; tmux `H20_E`, §16.2): péndulo con ventana 8 ms /
2 spikes, 1/11 y pesos, 20 corridas.** El autor quiere todo antes de las 12:00 del martes para afinar la presentación de las 14:00.
Estimado: D y E (péndulo) mañana temprano; C le faltan 2; B Hopper mañana en la mañana, B Walker incierto; **Ant población 20 va en
g2750–4260 (mediana 3741) a ~290 gens/h: a las 12:00 habrá terminado cerca de la mitad** (mullo en carga 440 sobre 288 núcleos reales;
`renice` no ayuda porque la contención es por hiperhilos; la única forma de acelerar Ant es pausar otras corridas, no se hizo). Un
primer intento mío de lanzar E sin visto bueno fue bloqueado por permisos: las pruebas nuevas se proponen antes, aunque haya hebras.
Martes temprano: `~/neat-venv/bin/python analysis/h20_lectura.py` (agregarle D y E), `f1_metodos.py --prefix F1P20`, Ant parcial por
curva (`test.csv`), xi (confirmación de Ant 1324701), y armar la tabla de los dos caminos.

**2026-11-23 22:30 — LECTURA DE LA NOCHE EN MULLO (`analysis/h20_lectura.py`): CASO 2 DEL CAMINO 2 MEDIDO, PRUEBA A NEGATIVA, PRUEBA D LANZADA.**
AOS de población 20 completos (1350/1350, 0 fallos). **Caso 2 medido (mezcla de Optuna fija, 20 semillas, pareado con 1/11): péndulo
14.1 → 38.3 s de 50, ×2.71 [1.99, 4.06] (vs pesos ×1.06 [0.98, 1.15]; red de 21 neuronas); Hopper 12.8 → 13.0 m, ×1.02 [0.86, 1.21]
(empate); Walker: caso 2 = 1/11.** AOS desde 1/11 (10 semillas): mw_ranklin_e2 péndulo 36.7 s (×2.71 [1.75, 5.11] vs caso 1; ×0.92
[0.79, 1.05] vs caso 2), Hopper ×1.07 / ×0.98, Walker ×0.97; mw_raw_e1 péndulo 31.7 (×0.80 [0.70, 0.88] vs caso 2: no llega), Hopper
×1.09, Walker ×1.01. **H20-A (tope de 16 ocultas): NO arregla a 1/11** (16.6 s, ×1.23 [0.90, 1.89]; vs pesos ×0.47): la red inflada es
síntoma, no causa; **retiro esa explicación para 1/11** (sí vale para «defecto»: con tope 31.5 s, ×0.90 de pesos). **H20-C (Hopper a
50 ms), 18/20: con 50 ms la red de 1/11 SÍ se infla (126 neuronas vs 33 a 8 ms) y pesos pasa adelante (14.7 vs 13.3 m; 1/11 / pesos
×0.90 [0.59, 1.19], no concluyente)**; además Hopper rinde más a 50 ms que a 8 ms con población 20. **H20-B (bono)**: Hopper 14/40,
Walker 0/40 (g4000–7200); parcial sesgado. **Prueba D lanzada 22:24 (tmux `H20_D`, 40 corridas, §16.1)**: péndulo, 1/11 sin
neuron_type / sin del_node / sin add_node / sin los tres; pista: las mezclas buenas del péndulo (Optuna, pesos) tienen esos tres en
0.01–0.02 y 1/11 en 0.09. Ant población 20: 0/60, g2700–4200 de 7500 (~290 gens/h con la máquina llena → fin martes 11:00–14:30,
puede no llegar). Sin lanzar: 16 episodios por evaluación (el autor no respondió), Optuna de Ant, Ant población 150.

**2026-11-23 12:15 — BÚSQUEDA DE LITERATURA «SNN + NEAT + MuJoCo» (pedido del autor): NO ENCONTRÉ NINGÚN TRABAJO CON LAS TRES COSAS.** Lo más
cercano: (1) **Loyola-Jara, Fernandez-Rodriguez y Baladron (USACH, Depto. de Ingeniería Informática), Frontiers in Neuroscience 2026,
doi 10.3389/fnins.2026.1697163**: NEAT sobre SNN en ANNarchy, LIF vs Izhikevich, sinapsis de conductancia, 2 neuronas de entrada por
variable (positiva / negativa) con corriente, acción = más disparos en 50 ms; sólo control clásico (CartPole, Acrobot, MountainCar) y
clasificación; población 50, 50 gens, 31 corridas, **fitness = media de 100 episodios**, hiperparámetros de NEAT afinados con Optuna
TPE (100 conjuntos; rangos: agregar neurona 0.02–0.04, agregar conexión 0.01–0.05, cambiar peso 0.7–0.9); Izhikevich gana a LIF.
(2) Ambrogi, tesis de magíster UvA 2018 («Evolving a SNN controller for low gravity environments»): SNN de arquitectura FIJA (no NEAT)
con GA / NES / evolución diferencial en Swimmer-v2, HalfCheetah-v2 y Ant-v2, población 100, 400 gens, fitness = media de 15 pruebas;
resultados bajos (HalfCheetah 181, Ant 1214 con bono). (3) Otros vistos sólo por resumen de búsqueda (sin leer): «Evolving Connectivity
for Recurrent SNNs» (arXiv 2305.17650; locomoción, no NEAT), Qiu et al. 2018 (NEAT + SNN en control no lineal), Custode et al.
(control clásico), TensorNEAT (NEAT sin spikes en Hopper/HalfCheetah de Brax). Dos lecturas para nosotros: las tasas estructurales
habituales en NEAT son bajas y la de pesos alta (1/11 está lejos de eso), y los dos trabajos promedian 15–100 episodios por
evaluación (nosotros 4): apunta a la hipótesis del fitness ruidoso, aún sin probar.

**2026-11-23 11:50 — PRIORIDAD DEL AUTOR: LAS PRUEBAS DE HIPÓTESIS (H20) ANTES DE LAS 14:00 DEL MARTES.** Hecho: `logs/jobs_H20` = 120 (las 114
que faltan corren todas) y **Optuna de Ant de población 20 DETENIDO** (iba 0/30 a las 2 h; se pierden esas 2 h; relanzar después de la
presentación con el comando de `runs_cluster/F0_PROVENANCE_optuna20.txt`, paso optuna20_ant). Ritmos de H20 a los 57 min: A tope
(péndulo) g2000–6900, termina hoy; C ventana (Hopper 50 ms) g600–2100; B bono Hopper g600–740; **B bono Walker ~300–400 gens/h → es el
riesgo: puede ir en 60–80 % a las 14:00 (leer por la curva reservada y las neuronas por generación)**. Siguen: Ant población 20 (60),
caso 2 del camino 2 (40), últimos 24 AOS.

**2026-11-23 11:40 — mullo SATURADO (carga 568/576; son 288 núcleos físicos × 2): PROTEGER LO QUE HACE FALTA PARA LA PRESENTACIÓN DEL MARTES 14:00.**
Bajé `logs/jobs_H20` de 45 a 25 y **cancelé la espera `F1B_ant_espera`** (Ant población 150, camino 1): relanzar DESPUÉS de la
presentación con `ROBOTS=ant ARMS='ref_uniforme mw_ranklin_e2 mw_raw_e1' THR=4 JOBS=30 SESS=F1B_ant bash scripts_mullo_f1b.sh` (~22 h+).
Ritmos reales con la máquina llena: Ant población 20 va en g507–615 a las 1.9 h (~300 gens/h → fin ~martes 09:30–11:00, justo);
Optuna de Ant de población 20: 0/30, cada tanda ~12 h → **miércoles**, no martes (estimé mal); AOS 1325/1350; caso 2 del camino 2 0/40
(Hopper esta noche, péndulo noche–mañana); H20 5/120 (martes tarde). xi: confirmación de Ant 1324701 (~martes 06–09). ranokau: 717/720,
falta que el autor pegue la tabla final.

**2026-11-23 10:46 (hora de mullo) — PRUEBAS DE UNA VARIABLE «¿POR QUÉ EL PÉNDULO SÍ Y HOPPER/WALKER NO?» LANZADAS EN LAS HEBRAS SOBRANTES
(pedido del autor: «plantear diferentes hipótesis e ir probando una por una»; `scripts_mullo_h20.sh`, tmux `H20`, `docs/metodologia-aos.md`
§16 con predicciones escritas antes).** Población 20, 7500 gens, semillas 701–710, 120 corridas, 45 a la vez × 2 hebras (subir en
`logs/jobs_H20` cuando se liberen hebras), carpetas `runs_cluster/H20_<prueba>_<robot>/<env>/<mezcla>/`. **A tope**: péndulo, 1/11 y
defecto con `--max-hidden 16` (¿la red inflada es causa o síntoma?). **C ventana**: Hopper sin bono con ventana 50 ms / 10 spikes, 1/11 y
pesos (¿es la ventana del controlador?). **B bono**: Hopper y Walker con la recompensa por defecto (`mjhopper`, `mjwalker`), 4 mezclas
(¿es lo que se premia?). Corrección hecha al autor: Hopper y Walker TAMBIÉN terminan al caer, así que «pierde cuando cae» no distingue
al péndulo; que la causa sea la forma de la recompensa era suposición mía sin probar. Ant de población 20 (sale el martes) informa la
hipótesis de la ventana: comparte los 50 ms del péndulo. Lectura por escribir: examen y neuronas medias finales por celda contra las
referencias de F1P20. Fin estimado: martes mediodía.

**2026-11-23 12:00 — `hopper stand` Y `walker stand` DE dm_control PORTADOS Y VALIDADOS ("puedes portarlas por mientras y validarlas" del autor;
`docs/notes/dmc-port.md`, sección nueva).** Entornos `dmc_hopper_stand` (15 entradas, 8 salidas) y `dmc_walker_stand` (24 entradas, 12
salidas), sufijo `_p` sin velocidades; clases `DmcHopper` y `DmcWalker`; modelos de la librería sin tocar en `data/mujoco/dmc/`.
**Validación: 12/12 episodios idénticos a dm_control en cada una** (`./build/validate_dmc hopper_stand tests/data/dmc_hopper_stand_traces.txt`,
ídem `walker_stand`); las 7 tareas anteriores siguen pasando. Se recompiló `build/neat_snn` (los binarios congelados no se tocaron).
**Lo que son de verdad (leído en el código de la librería): las dos parten con las articulaciones al azar (pose cualquiera, tumbado o
de cabeza) → hay que LEVANTARSE y luego mantenerse; no es «partir de pie».** Hopper stand: premio de todo o nada (0 si torso − pie
< 0.6 m; 0.8–1 si está de pie): calza con la hipótesis del puntaje bimodal, pero es exploración difícil (humo: mejor 0–3.6 de 1000 en
6 gens). Walker stand: premio gradual; tumbado ya cobra ~140–250 de 1000. Costo (pob 150, 4 hebras, mullo cargado): Hopper stand ~12 s
por generación, Walker stand ~31 s. Sin fase 0 (ganancia, calibración) todavía. No se lanzó ninguna sonda: esperar al autor después de
la presentación del martes 24.

**2026-11-23 11:00 — IDEA DEL AUTOR PARA EL LARGO PLAZO (resultados principales hasta enero): TESIS «EQUILIBRIO VS ROBÓTICA» 3 CONTRA 3, CON
RECURSOS AMPLIOS Y LIMITADOS. Acordado: probarlo de forma acotada, sin búsqueda bruta; hoy no se lanza nada de esto.** Lado robótica:
Hopper, Walker, Ant (Gymnasium). Lado equilibrio: péndulo doble (único con efecto hoy) + dos por encontrar. Descartadas al conversar:
InvertedPendulum-v5 (se satura en 44–63 gens), HumanoidStandup-v5 (no es de equilibrio, 348 entradas), humanoide de dm_control (muy
grande), tareas de levantar y equilibrar (cartpole swingup, pendulum, acrobot: el problema es levantar). Candidatas: dm_control
`cartpole balance` y `balance_sparse` (ya portadas y validadas; probablemente fáciles) y **`hopper stand` y `walker stand`** (por
portar; dificultad media, mismo tipo de cuerpo que los robots; riesgo: premio gradual y sin término por caída, y lo que parece romper a
1/11 en el péndulo es el puntaje de todo o nada). El autor acepta mezclar Gymnasium y dm_control (los dos son MuJoCo, tareas de
librería sin tocar; declararlo). Embudo propuesto: (1) sonda de 4 mezclas fijas con población 20, 10 semillas, en las portadas;
(2) portar y sondar las dos de pararse; (3) fase 0 con la receta de los robots y los dos caminos para las 3 elegidas (mediados de
diciembre). Regla de pasar: no se satura y mejor/peor mezcla con IC entero sobre 1. **Regla de salida: si tras (1) y (2) hay menos de
dos tareas nuevas con efecto, se abandona el 3 contra 3 y la tesis queda con los 4 entornos actuales en los dos caminos.** Mi
estimación dicha al autor: ~1 en 4 de lograr tres de equilibrio con efecto. El conjunto seguro (péndulo doble, Hopper, Walker, Ant) no
se toca.

**2026-11-23 09:50 — mullo A TOPE ("ok lanza ambos" del autor): OPTUNA DE ANT CON POBLACIÓN 20 Y FASE 1 DE ANT DEL CAMINO 1.** (1) tmux
`F0_optuna20_ant`: `optuna_rates.py ant --pop 20 --target-species 2 --gens 3750 --trials 30 --seeds-per-trial 3 --par 10 --startup 10
--threads 4 --no-prune --tag optuna20 --prefix F0_optuna20` (120 hebras; log `logs/F0_optuna20_ant.out`; fin ~martes en la mañana;
reanudar = mismo comando). (2) tmux `F1B_ant_espera`: cuando termine la sesión `F1P20` lanza sola `ROBOTS=ant ARMS='ref_uniforme
mw_ranklin_e2 mw_raw_e1' THR=4 JOBS=30 SESS=F1B_ant bash scripts_mullo_f1b.sh` (Ant, población 150, 1000 gens, semillas 501–510, 30
corridas × 4 hebras, carpetas `runs_cluster/F1B_ant/`; ~22 h por corrida: 79 s por generación en el humo; no llega a la presentación).
`scripts_mullo_f1b.sh` ganó `THR` (hebras, defecto 2) y `SESS` (nombre de la sesión); sin ellos se comporta igual. Se usan los mismos
dos AOS en los dos caminos a propósito (una sola configuración de AOS). Pendiente: borrar `runs_cluster/F1Bsmoke_ant` cuando termine.

**2026-11-23 09:45 — mullo: CASO 2 DEL CAMINO 2 Y ANT CON POBLACIÓN 20 LANZADOS ("ok lancemos" del autor; `scripts_mullo_f1p20_extra.sh`,
`docs/metodologia-aos.md` §15).** tmux `F1P20_caso2`: brazo `ref_optuna20` (mezcla de Optuna fija, semillas 701–720) en péndulo (prueba
25, tasas con 3 decimales en `data/rates/idp_optuna20_r3.txt`; el archivo exacto quedó en xi) y Hopper (prueba 4), 40 corridas × 2
hebras; Walker no (su caso 2 = 1/11). tmux `F1P20_ant`: Ant población 20, 4 mezclas fijas + `mw_ranklin_e2` y `mw_raw_e1` desde 1/11,
semillas 701–710, 60 corridas × 4 hebras (humo: ~5 s por generación → ~11–15 h por corrida). Carpetas `runs_cluster/F1P20_<robot>/`;
lectura `f1_metodos.py --prefix F1P20 --ref ref_uniforme` (revisar que acepte `ant`). El autor rechazó repetir semillas de AOS («más
de lo mismo»): sólo completar los dos caminos. **xi 09:28:** Walker camino 1 confirmado, empate: 1579 → 1699 (12.6 → 13.6 m), ×1.08
[0.99, 1.18], 12/20; **Optuna de población 20 del péndulo: mejor prueba 25 = 7749 (41.4 s; defecto 31.8, 1/11 22.8)**; confirmación de
Ant: 1324701 (20 corriendo, el original) y se canceló el duplicado 1324721 (12 de sus tareas corrieron unas horas sobre las mismas
carpetas: al terminar, revisar filas repetidas en gen.csv/test.csv de Ant caso2v2). Error mío: dije que el primer lanzamiento no se
había enviado y sí estaba.

**2026-11-23 09:30 — CONCLUSIÓN DE POBLACIONES (ranokau 717/720, mullo F1P20 1305/1350 sin fallos, Optuna de población 20 de Hopper y Walker
TERMINADOS en mullo). El autor deja ranokau sólo para fines de semana; se sigue en xi y mullo. Presenta el MARTES 24 A LAS 14:00.**
(1) **Mezclas fijas, ranokau, 20 semillas:** pob 150 todo empata (péndulo 1/11 35.6 s; Hopper 14.4 m; Walker 13.6 m); péndulo pesos / 1/11
**pob 30 ×1.42 [1.20, 1.78] (36.6 vs 25.7 s), pob 20 ×1.94 [1.48, 2.87] (36.6 vs 18.8 s)**; Hopper: ninguna mezcla gana a 1/11 con
ninguna población; Walker: 1/11 es la mejor siempre (pob 30: defecto ×0.68 [0.56, 0.83], pesos ×0.81 [0.69, 0.96]; pob 20: defecto ×0.85).
Mejor/peor: péndulo ×1.05 / 1.42 / 1.94; Hopper ×1.07 / 1.18 / 1.22; Walker ×1.16 / 1.46 / 1.18. (2) **Optuna de población 20 (30 pruebas,
3 semillas, sin confirmar; `data/rates/<robot>_optuna20.txt`, `results/optuna20_<robot>.csv`): Hopper mejor prueba 4 = 14.9 m vs 1/11
13.8 (×1.08, dentro del ruido; es la misma mezcla que ganó el Optuna v2 de Ant); WALKER: LA MEJOR DE LAS 30 ES 1/11 (12.8 m; siguientes
11.5)** → en Walker el caso 2 = caso 1; rango de las 30 mezclas: Hopper 2.4–14.9 m (mediana 10.3), Walker 3.6–12.8 (mediana 8.3): la
mezcla importa mucho, pero 1/11 está arriba. El del péndulo corre en xi (1324698): pedir su resultado. (3) **AOS desde 1/11, población 20
(`results/f1p20_mullo.csv`): mw_ranklin_e2 = péndulo 37.5 s (×2.66), Hopper 12.8 m (×1.00), Walker 12.5 m (×1.00), puntaje 1.554
[1.286, 2.014]; mw_raw_e1 31.7 s / 13.1 m / 13.0 m (×2.25 / 1.03 / 1.04), 1.440 [1.206, 1.850]; mw_raw_e2 ×2.66 / 1.01 / 0.87;
ap_ranklin_b08 ×2.59 / 0.87 / 0.95.** Las mezclas fijas en la misma escala: pesos 1.393 (×2.55 / 0.87 / 0.76), defecto 1.081, estructura
1.072. Los indicios de +30–50 % de AOS sobre 1/11 en Hopper/Walker (2–4 semillas) se desinflaron a ×1.00–1.04. **Lectura honesta: con
población 20 el caso 2 supera al caso 1 SÓLO en el péndulo; en Hopper y Walker 1/11 ya es (casi) la mejor mezcla. Lo que sí sostienen
los datos: una sola configuración de AOS partiendo de 1/11 iguala a la mejor mezcla conocida en los tres robots, y ninguna mezcla fija
lo hace.** Pendiente: confirmación con semillas nuevas (caso 2 del péndulo y de Hopper; mw_ranklin_e2 y mw_raw_e1), tabla final de
ranokau (720), xi (Walker y Ant del camino 1, Optuna del péndulo).

**2026-11-22 13:15 (hora de mullo) — OPTUNA DE POBLACIÓN 20 DE HOPPER Y WALKER MOVIDOS A MULLO (visto bueno del autor; presenta avances el
MARTES 24 A LAS 14:00).** En xi el autor canceló 1324699 y 1324700 (estaban en cola; el del péndulo, 1324698, sigue allá). En mullo: tmux
`F0_optuna20_hopper` y `F0_optuna20_walker` (misma receta: 30 pruebas, 3 semillas nuevas, 3750 gens, pruebas 0–3 = defecto, 1/11, pesos,
estructura; 10 pruebas a la vez, TPE desde la 10; logs `logs/F0_optuna20_<robot>.out`; reanudar = mismo comando, está en
`runs_cluster/F0_PROVENANCE_optuna20.txt`), y la concurrencia de F1P20 bajó de 250 a 190 (`logs/jobs_F1P20`). Estimado: Hopper lunes
tarde, Walker lunes noche–martes temprano, F1P20 lunes noche. Ritmos medidos: F1P20 ~39 corridas/h; duración media péndulo 2.8–5.4 h,
Hopper 4.1–7.7 h, Walker 8.6–10.9 h; en xi las corridas de Walker a g1000 tardan > 25 h (confirmación: lunes en la mañana) y Ant ~42 h
(martes en la mañana, justo). Parcial pareado por semilla en F1P20 (2–4 semillas, no afirmar): Hopper mw_raw_e1 14.8 m vs 1/11 10.0;
Walker 17 de 23 AOS sobre 1/11 (15–17 m vs 11.3). Para el martes: seguro camino 1 en 3 robots + camino 2 (caso 1, 37 AOS, mecanismo de
redes infladas, caso 2 del péndulo sin confirmar); probable Ant y casos 2 de Hopper/Walker sin confirmar.

**2026-11-22 15:00 — CIERRE DEL DOMINGO. El autor quiere DOS CAMINOS LIMPIOS (recursos amplios: población 150 × 1000 gens; recursos
limitados: población 20 × 7500 gens), cada uno con caso 1 = 1/11 y caso 2 = Optuna, y NO más análisis ni campañas nuevas por ahora
(«sólo quieres agregar más análisis»; no proponer exploraciones extra hasta leer el martes).** Su criterio: sin diferencia entre caso 1
y caso 2 no hay tesis de AOS. Dicho al autor: en el camino 2 el caso 2 todavía no existe (lo de hoy fueron 3 mezclas a mano); la
diferencia en Hopper y Walker se sabrá con el Optuna de población 20 (xi, martes) y su confirmación con semillas nuevas. Partida mala
terminada (360/360): la señal de Walker desde mala7 se desinfló con 10 semillas (recuperación ×1.05–1.07, IC incluyen 1); queda sólo lo
ya anotado (péndulo ×2.8–2.9, Hopper ×1.35–1.45). F1P20 664/1350. **Martes: (1) xi: `tail -n 3 logs/F0_optuna20_*.out`, tablas de
Walker y Ant; (2) mullo: `f1_metodos.py --prefix F1P20 --ref ref_uniforme` y `analysis/f1p20_porque.py`; (3) ranokau: tabla final;
(4) lanzar la confirmación del caso 2 de población 20 (lanzador por escribir: 20 semillas nuevas, 7500 gens, contra 1/11).**

**2026-11-22 14:00 — POR QUÉ EL PÉNDULO SÍ Y HOPPER/WALKER NO: LAS REDES SE INFLAN (análisis pedido por el autor; `analysis/f1p20_porque.py`,
referencias de F1P20 en mullo, 20 semillas).** Auditoría: las corridas están bien lanzadas en los 3 robots (población 20, 7500 gens,
cruce 0.75, fenotipo congelado, tasas aplicadas = pedidas, 2–3 especies, **18.6 hijos con operador por generación y 52–54 % sin cruce en
los tres**: cada operador a 1/11 recibe ~1.7 hijos por generación en todos → la cantidad de pruebas por operador NO explica la
diferencia). **Mecanismo: con población 20 y 7500 gens las redes crecen sin freno según la mezcla** (neuronas medias al 10/25/50/100 %
de la corrida): péndulo 1/11 26 → 35 → 87 → **346** (examen 13.8 s; las únicas semillas buenas, 37 y 38 s, tienen 24 y 40 neuronas);
péndulo pesos 22 fijo (36.0 s); defecto 374, estructura 522. **Hopper 1/11 se queda en 33 neuronas y Walker en 61** (por eso 1/11 es la
mejor ahí); defecto y estructura se inflan a 374–409 en los dos y rinden menos (Hopper 10.1 y 12.0 vs 12.8 m; Walker 8.8 y 9.5 vs
12.5 m). Con población 150 y 1000 gens el péndulo 1/11 tiene 25 neuronas: la inflación aparece pasadas ~2000 generaciones, así que
la condición es «población chica + muchas generaciones» (linajes largos), no la población sola. **Los AOS que ganan en el péndulo son
los que mantienen la red chica: ap_rank_b03 20, mw_raw_e2 21, mw_rank_e1 22, ap_ranklin_b08 20 neuronas (36–40 s); los que fallan se
inflan: pm_ranklin_p02 329, frrmab_c1_w150 358 (14–15 s).** Mismo mecanismo que la Campaña G vieja («gana podando»). Sin explicar
todavía: por qué 1/11 se infla en el péndulo y no en Hopper/Walker (hipótesis: en el péndulo el fitness es ruidoso y bimodal → selección
débil → deriva). Crítica previsible: «baje las tasas estructurales y listo»; respuesta: en Hopper/Walker pesos (pocas estructurales) es
peor que 1/11 → la mezcla correcta cambia por robot.

**2026-11-22 13:10 — ranokau, ESCALERA PARCIAL (531/720, n 10–17 por celda): EL EFECTO DE LA MEZCLA CON POBLACIÓN CHICA ES CLARO SÓLO EN EL
PÉNDULO.** Mejor mezcla / 1/11: péndulo pob150 ×1.02 [0.95, 1.09], **pob30 pesos ×1.52 [1.23, 2.02], pob20 pesos ×2.12 [1.53, 3.43]**
(1/11 cae 36.3 → 23.8 → 17.3 s; pesos se mantiene en 36–37 s con cualquier población); Hopper pob20 pesos ×1.09 [0.96, 1.28] (mejor/peor
×1.09 → 1.24 → 1.35); Walker pob20 pesos ×1.04 [0.82, 1.27] (pob30: defecto ×0.72 [0.56, 0.92]). pob150 empata en los tres (tercera
máquina). **La regla escrita (IC entero > 1 en los tres robots) NO se cumple: pasa sólo el péndulo.** Ojo: en Hopper pob20 ranokau da
pesos 13.5 m (×1.09) y mullo 11.0 m (×0.87 [0.74, 0.98], 20 semillas): el efecto en Hopper es chico y de signo incierto. Hopper y Walker
con 1/11 pierden sólo 13–18 % al bajar de 150 a 20. Encuadre honesto dicho al autor: la segunda condición vale para el péndulo; en
Hopper y Walker hay que esperar F1P20 y el Optuna de población 20. xi: confirmación de Ant lanzada de verdad a las 12:38, trabajo
1324721 (el primer intento no se había enviado).

**2026-11-22 13:00 — xi: HOPPER CONFIRMADO (EMPATE), OPTUNA DE ANT TERMINADO, OPTUNA DE POBLACIÓN 20 LANZADO.** Hopper caso2v2 / caso1, 20 semillas,
g1000: examen 1830 → 1887 (14.6 → 15.1 m), **×1.03 [0.97, 1.10]**, 15/20; parte lento (×0.71 a g50) y empata desde g200. Walker 2/20
(18 corriendo, 1324661). **Optuna v2 de Ant: mejor prueba 2 = 1378** (defecto 1221, 1/11 1182; perturb_w 0.008, reassign_w 0.020, add_conn
0.274, add_node 0.005, toggle 0.028, flip 0.288, neuron_type 0.008, i_offset 0.203, tau 0.040, del_conn 0.113, del_node 0.012; en xi
`data/rates/ant_optuna2.txt`, sin subir al repo). **Optuna de población 20 en batch: trabajos 1324698 (péndulo) → 1324699 (Hopper) →
1324700 (Walker)**, 8 pruebas a la vez (48 núcleos), ~2 días; avance `tail -n 3 logs/F0_optuna20_*.out`. Comando dado para la
confirmación de Ant (`... TAG=confa ROBOTS=ant PART=batch MAXCONC=20 TIME=96:00:00`): verificar con el autor que la lanzó.
Preferencia del autor: en mensajes de commit no usar el símbolo de sección ni caracteres poco comunes.

**2026-11-22 12:30 — mullo, F1P20 PARCIAL (645/1350, 0 fallos; referencias 232/240): PREMISA CONFIRMADA Y PRIMER ×2–3 DE AOS CONTRA 1/11
(péndulo, n 5).** Referencias con población 20 (20 semillas): **péndulo 1/11 13.8 s de 50 (n 19), pesos 36.0 s, ×2.61 [1.86, 4.00]**,
defecto 24.7 (×1.86 [1.20, 3.10]), estructura 16.0; **Hopper: 1/11 es la mejor fija (12.8 m)**, estructura ×0.94, pesos ×0.87
[0.74, 0.98], defecto ×0.79; **Walker: 1/11 la mejor (12.5 m)**, pesos y estructura ×0.76, defecto ×0.70 [0.57, 0.84] → la mezcla buena
cambia por robot. **AOS desde 1/11, péndulo (n 5, pareado ×4.3–4.8 [2.1, 13]; contra la media de 1/11 ≈ ×2.6–2.9): ap_rank_b03 40.2 s
(vs pesos ×1.14 [1.05, 1.25]), mw_raw_e2 39.1, mw_rank_e1 38.0, mw_ranklin_e2 36.6, ap_ranklin_b08 36.0, ap_raw_b03 35.6,
mw_ranklin_e1 34.7**; frrmab 15–19 s, pm_ranklin_p02 14.4, UCB 1.5–4.3. Hopper (n 4–5, sesgado a la baja: terminan primero las que no
aprenden): mejores mw_raw_e1 14.3 m (×1.29 [0.96, 2.17]), recpm, ap_raw_b08, frrmab_c1_w300 ×1.2–1.3 sin separarse; varios AOS quedan
bajo 1/11 (pm_ranklin_p02, ap_ranklin_b03 ×0.47). Walker AOS n 1–3: sin lectura. Ningún AOS es claro en los tres todavía (candidatos a
mirar: mw_raw_e1, mw_ranklin_e2, ap_raw_b08). Lectura rápida: `scratchpad/read20.py` sobre el CSV de `f1_metodos.py`. F1R terminó
(360/360), lectura final pendiente. Tiempos: ~1350 el martes.

**2026-11-21 16:55 — mullo: `F1P20` LANZADA ("ok lancemos" del autor; 500 hebras; `scripts_mullo_f1p20.sh`, `docs/metodologia-aos.md` §14).**
Búsqueda bruta de AOS con **población 20** (2 especies, 7500 gens = mismas evaluaciones): los 37 AOS de F1B con los mismos flags (leídos
de `scripts_mullo_f1b.sh`), desde 1/11, semillas 701–710, + 4 referencias fijas (`ref_uniforme`, `ref_pesos`, `ref_defecto`,
`ref_estructura`) con semillas 701–720 y primero en la cola; péndulo/Hopper/Walker; 1350 corridas, 250 × 2 hebras; carpetas
`runs_cluster/F1P20_<robot>/<env>/<brazo>/`; humo 123/123 OK; fin ~lunes 23. Lectura: `~/neat-venv/bin/python analysis/f1_metodos.py
--prefix F1P20 --ref ref_uniforme`. **Punto de control (domingo 22 en la mañana): con 10 semillas de referencias del péndulo,
`ref_pesos` / `ref_uniforme` debe tener el IC entero sobre 1; si no, avisar al autor.** Motivo: **ranokau parcial (276/720): con
población chica la mezcla importa** (mejor/peor: péndulo ×1.06 → ×1.38 → ×2.66 para pob 150/30/20; Hopper ×1.11 → 1.44 → 1.75; Walker
1.30 → 1.62 → 1.40; péndulo pob 20: 1/11 18.1 s, pesos 37.5 s, ×1.86 [1.22, 3.73]; Hopper: 1/11 de las mejores, estructura ×0.65);
ranokau termina ~lunes (repo allá en `/workspace1/users/josefoitzick/aoSNN`; 2 logs con error por revisar). El autor decidió: sólo
población 20 (no 30) y todos los AOS. La confirmación de finalistas con población 150 queda en espera. **xi 16:43:** confirmación de
Hopper 4/20 (16 corriendo), Walker 8 corriendo + 12 en cola, caso 1 de Ant a g1000 completo (20 semillas 101–120), Optuna de Ant ~19/30
(mejor prueba 2: 1378; defecto 1221; 1/11 1182; fin ~domingo mediodía).

**2026-11-21 17:30 — ACORDADO: OPTUNA CON POBLACIÓN 20 (caso 2 de la segunda condición); LANZADOR LISTO, SIN LANZAR.**
`scripts_slurm_f0_optuna20.sh` (xi o ranokau; `PART=<partición> bash scripts_slurm_f0_optuna20.sh`, `DRY=1` muestra): receta del v2 con
población 20 y 2 especies, 3750 gens, 30 pruebas (0 defecto, 1 = 1/11, 2 pesos, 3 estructura), 3 semillas nuevas por prueba, 10 pruebas a
la vez y TPE desde la prueba 10 (60 núcleos por robot, encadenados); salidas `data/rates/<robot>_optuna20.txt`. `optuna_rates.py` ganó
`--pop`, `--target-species`, `--startup` (humo OK en mullo; sin esos flags se comporta igual que antes). Sólo péndulo, Hopper y Walker;
Ant si hay efecto. Después: confirmación con 20 semillas nuevas a 7500 gens (lanzador por escribir). **Orden acordado:** (1) domingo
mañana: punto de control de F1P20 en mullo; (2) domingo: confirmaciones de Hopper y Walker y Optuna de Ant en xi → al liberarse xi,
lanzar allí el Optuna de población 20; (3) lunes: ranokau termina la escalera (regla §12) y mullo termina F1P20 (regla §14);
(4) lunes–martes: confirmación de Ant; (5) martes–miércoles: confirmación del caso 2 de población 20 y de los AOS finalistas.
Cuidado con el encuadre: lo demostrado hasta ahora es que la MEZCLA importa con pocos recursos; que el AOS lo aproveche es lo que mide F1P20.

**2026-11-21 16:45 — mullo: F1B TERMINADA (1170/1170, 0 fallos) Y PARTIDA MALA CASI (341/360, faltan 19 de Walker).** **F1B
(`results/f1b_mullo.csv`): ningún AOS se separa de 1/11**: pm_ranklin_p02 1.035 [0.967, 1.114], ap_ranklin_b08 1.034 [0.970, 1.106],
mw_raw_e1 1.026, frrmab_c1_w150 1.022; 17 brazos entre 0.99 y 1.035; peores con IC bajo 1: dyts, aucmab_c01, faucmab_c05, UCB
(0.38–0.66). Sin quedar bajo 1 en ningún robot: ap_ranklin_b08 (×1.04/1.00/1.07) y frrmab_c1_w150 (×1.03/1.03/1.00); pm_ranklin_p02
×0.99 en el péndulo. **Partida mala (`analysis/f1r_partida.py`, §13): primer efecto grande.** Sólo 2 de 6 celdas siguen malas a g1000
(péndulo-mala7 fija 12.4 s vs 36.2 de 1/11, ×0.34 [0.17, 0.58]; Hopper-mala6 9.9 vs 13.9 m, ×0.71 [0.55, 0.92]); en las otras 4 la mezcla
«mala» de g300 ya alcanzó a 1/11. **Péndulo-mala7: ap_ranklin_b08, mw_rank_e2, pm_ext_p02 y pm_ranklin_p02 vuelven a 35–36 s, ×2.8–2.9
[1.7, 5.7] contra la mezcla fija y al nivel de 1/11 (×0.96–0.99); mw_ranklin_e1 se queda en 19.6 s.** Hopper-mala6: pm_ext_p02 ×1.45,
pm_ranklin_p02 ×1.44, ap_ranklin_b08 ×1.35 (nivel ×0.97–1.04); mw más lento (×1.19–1.21, nivel ×0.85–0.87). ap_ranklin_b08 y los dos pm
se recuperan en las dos celdas. Señal sin confirmar (n 8–9, muchas comparaciones): Walker partiendo de mala7, mw_ranklin_e1 ×1.24
[1.09, 1.44] y mw_rank_e2 ×1.22 [1.06, 1.41] contra 1/11. Ojo: en las celdas de control la etiqueta «SE RECUPERA» del script no aplica.

**2026-11-20 19:10 — mullo: EXPLORACIÓN «PARTIDA MALA» LANZADA (tmux `F1R`, `scripts_mullo_f1r.sh`, `docs/metodologia-aos.md` §13; "ok usemos
esas 200" del autor, que busca un efecto ×2 y no le interesa sumar semillas a F1B).** Dos mezclas malas del Optuna v1 (`mala6`: mala en
los 3 robots; `mala7`: ×0.12 en el péndulo y normal en Hopper/Walker), cada una fija y con 5 AOS partiendo de ella (pm_ranklin_p02,
pm_ext_p02, ap_ranklin_b08, mw_ranklin_e1, mw_rank_e2), péndulo/Hopper/Walker, semillas 501–510 (pareadas con `ref_uniforme` de F1B),
1000 gens, 360 corridas, 100 × 2 hebras; carpetas `runs_cluster/F1R_<robot>/<env>/<mezcla>__<brazo>/`; fin ~domingo 22. Humo: pm, ap y mw
parten de la mezcla; **frrmab ignora `--probs`** (bandido sin mezcla inicial: su brazo de F1B es su resultado). Lectura por escribir
(recuperación = AOS / mezcla fija; nivel = AOS / ref_uniforme de F1B). Dicho al autor: ×2 contra 1/11 en el nivel final no es posible
con el fenotipo congelado (péndulo a 36 s de 50); el ×2 posible es contra una mezcla mala (robustez). F1B a las 18:56: 812/1170, mejor
pm_ranklin_p02 1.044 [0.965, 1.140]. Ranokau (nombre del cluster SLURM nuevo): la escalera de población la lanza el autor allá. En xi:
confirmaciones Hopper 1324656 y Walker 1324661 (los duplicados 1324662/63 se cancelaron). Ofrecido y sin aprobar: AOS con población
chica en mullo, portafolio de 12 operadores con paso fino, mezcla por etapas.

**2026-11-20 17:30 — ESTADO Y SEGUNDA CONDICIÓN (ESCALERA DE POBLACIÓN) LISTA PARA UN CLUSTER SLURM NUEVO ("hazlo" del autor; ~300 hebras).**
(1) **Fase 0, xi: péndulo CERRADO**: caso 2 (Optuna v2, prueba 24) vs caso 1, 20 semillas, g1000: 35.8 → 39.5 s de 50, **×1.10 [1.05, 1.16]**,
16/20. Optuna v2 de Hopper (mejor = la misma prueba 24 del péndulo, 1918 vs 1/11 1816) y de Walker (prueba 29, 1875 vs 1420) terminados;
ojo: con 21 pruebas a la vez el muestreador sortea casi todo antes de recibir resultados → fue en la práctica búsqueda aleatoria de 30
mezclas (decirlo en la tesis). Confirmaciones de Hopper y Walker por lanzar en GPU (`TAG=confh/confw ... PART=GPU`); Optuna de Ant
corriendo en batch (1324057, fin ~dom 22); caso 1 de Ant semillas 111–120 a g1000 corriendo (1324646). (2) **mullo, F1B: 737/1170**
(mullo sobrecargado, carga 871/576 por otro usuario; fin ~sáb 21 tarde); parcial: ningún AOS se separa aún de 1/11 (mejores 1.05–1.06
[0.96, 1.16]: pm_ranklin_p02, frrmab_c1_w150); frrmab_c1_w150 es el único sobre 1 en los 3 robots; UCB (0.35–0.62) y DYTS (0.87–0.90)
claramente peores. (3) **Escalera de población** (`docs/metodologia-aos.md` §12, `scripts_slurm_s0_pob.sh`): población 150 / 30 / 20
(10 / 2 / 2 especies; 1000 / 5000 / 7500 gens = mismas evaluaciones) × 4 mezclas × péndulo/Hopper/Walker × semillas 601–620 = 720 corridas,
carpetas `runs_cluster/S0POB_<robot>/<env>/pob<N>__<mezcla>/`, lectura `python3 analysis/s0_sens.py --prefix S0POB`; humo de las tres
poblaciones OK en mullo; RAM ~20 MB por corrida (máx 100), disco ~7 GB. En el cluster nuevo: clonar, `bash scripts_cluster_setup.sh`,
`PART=<partición> bash scripts_slurm_s0_pob.sh`. Encuadre conversado: tesis con dos condiciones (recursos amplios vs limitados) y tres
afirmaciones (NEAT robusto a la mezcla; AOS como alternativa al afinado; condiciones en que el AOS aporta).

**2026-11-19 11:30 — FASE 1 DESDE CERO: BÚSQUEDA BRUTA DE AOS SIN ESTADO LANZADA EN MULLO** (pedido del autor: "probar todo lo posible",
mullo libre con ~350 hebras; `docs/metodologia-aos.md` §11). tmux `F1B` (`scripts_mullo_f1b.sh`), 1170 corridas = 39 brazos (37 AOS de 9
métodos + `ref_uniforme`, `ref_defecto`) × péndulo/Hopper/Walker × semillas 501–510, 1000 gens, todos desde 1/11, 175 × 2 hebras;
carpetas `runs_cluster/F1B_<robot>/<env>/<brazo>/s<semilla>`; humo 39/39 OK. Fin estimado ~1 día (Walker manda). Avance:
`ls runs_cluster/F1B_*/*/*/s*/best_genome.txt | wc -l` (meta 1170); concurrencia en caliente `logs/jobs_F1B`. Lectura:
`~/neat-venv/bin/python analysis/f1_metodos.py --prefix F1B --ref ref_uniforme`. Decisiones del día: observación completa con los 4
robots (péndulo doble, Hopper, Walker2d, Ant: los cuatro en la tabla 1 de TD3, verificado en el artículo); xi sigue cerrando la fase 0.

**2026-11-19 11:00 — DECISIÓN DEL AUTOR: OBSERVACIÓN PARCIAL DESCARTADA (no es de librería → no comparable con otros trabajos). SE CIERRA
LA FASE 0 CON OBSERVACIÓN COMPLETA.** Piloto P0P (mullo, 120/120): péndulo-P muro (1.0 s de 50), Hopper-P 6.5 m (completa 11.0),
Walker-P 11.0 m (9.2), Ant-P 47.8 m con g14 y 57.0 con g20; sensibilidad S0P en xi parcial (Hopper-P mejor/peor ×1.36, mejor vs 1/11
×1.11 [0.92, 1.38]). Todo queda como registro (`runs_cluster/P0P_*`, `P0Pdiag_*`, `S0P_sens_*`). En xi: cancelar 1324466, 1324531,
1324532; siguen la confirmación del péndulo (1324596: prueba 24 de Optuna v2, 20 semillas 101–120, g1000, `caso2v2`), los Optuna v2 de
Hopper/Walker/Ant (1324055–57, liberados) y el alargue de Ant (1323859). Optuna v2 del péndulo revisado: 70 % de la diferencia entre
pruebas es real; mejor prueba 40.6 s medidos → ~36 s esperados (1/11 ~32.5 s): confirmar. **Comparabilidad**: `_h0` justificado por ARS
(Mania et al. 2018, §4.1: restan el bono de supervivencia al entrenar y evalúan con la recompensa estándar; verificado en el texto);
retorno estándar de los campeones P0v2 (150 gens, 30 episodios): Hopper 2117, Walker 2018, Ant 1919 (ARS tabla 3, -v1: 3306 a 2 M pasos,
4205 a 5 M, 2072 a 10 M). Pendiente: reevaluar con recompensa estándar los campeones finales de g1000 (lanzador por escribir) y reportar
pasos de simulación. **Pendiente de decisión del autor: reemplazar el péndulo por HalfCheetah** (los 4 robots de locomoción canónicos de
la literatura; ya portado y validado; sin bono ni caída, recompensa estándar tal cual; falta su fase 0: piloto de ganancias, calibración y casos).

**2026-11-18 22:10 — OBSERVACIÓN PARCIAL (decisión del autor: "vamos con observación parcial"; pidió que reciba todas las mejoras y se
pruebe a fondo en mullo antes de xi). Regla escrita en `docs/metodologia-aos.md` §10 (y el resultado de §9: ninguna configuración con
observación completa separa las mezclas en los dos robots).** (1) **Fenotipo -P**: `fenotipo idp_p | hopper_p | walker_p | ant_p` en
`fenotipo_congelado.sh` (casos nuevos; las 4 filas completas no cambian, verificado), entornos `mjidp_p`, `mjhopper_p_h0`, `mjwalker_p_h0`,
`mjant_p_h0`; las -P son las PRIMERAS variables de la completa con la misma escala (5/9, 5/11, 8/17, 13/27) → calibración = subconjunto de
la v2 (`data/obsnorm/<env>_v2.txt`, md5 en el fenotipo); mismas ganancias, ventana, codificador, lector, población, cruce, examen.
(2) **Humo en los 4 robots** (scratchpad): calibración recortada = archivo completo (bit a bit), reanudar desde punto de control =
corrida directa (bit a bit), `config.txt` correcto, entradas 10/10/16/26, `evoviz_diag` nombra bien los sensores -P (las posiciones van
primero). Costo por generación igual que la completa (Ant ~78 s/gen con 4 hebras: aguanta el episodio entero desde el inicio).
(3) Adaptados: `optuna_rates.py` (robots -P), `scripts_xi_f0_casos.sh` (md5 -P, 4 hebras para ant_p, el caso 2 sólo se exige si se
lanza), `scripts_xi_s0_sens.sh` (`PREFIX`, hebras de Ant), `s0_sens.py --prefix`, `p0_fixedpoint.py --dir --ref --out`,
`scripts_p0_fixedpoint.sh` (`PREFIX`, `FP`), reglas de evoviz (`s0p_sens`, `p0p`, `f0p_casos`, `f0_optuna2`, `s0_sens`, `s0_genea`).
(4) **mullo: PILOTO `P0P` LANZADO 22:09** (`scripts_mullo_p0p.sh`, tmux `P0P_cheap` 5 × 2 hebras y `P0P_ant` 10 × 4): NEAT clásico con
tasas por defecto, ganancia congelada y sus dos vecinas (péndulo 20/28/40, Hopper 28/40/57, Walker 40/57/80, Ant 10/14/20), 150 gens,
semillas 1–10, 120 corridas; fin estimado ~10–12 h (Ant manda). Lectura `~/neat-venv/bin/python analysis/p0p_gain.py` (examen por
ganancia, razón contra la congelada, nivel frente a la observación completa P0v2). Regla: la ganancia se mantiene salvo vecina con IC
entero > 1; calibración: diagnóstico de punto fijo sólo informativo (la receta ya usó su única recalibración). **Después, en xi:**
sensibilidad -P (`PREFIX=S0P_sens CONFIGS=base`, 4 mezclas × 4 robots × semillas 301–310, 500 gens); se adopta si la mejor mezcla
supera a 1/11 con IC > 1 en péndulo-P y Hopper-P. Los Optuna retenidos de observación completa (1324055–57) siguen retenidos.
**22:30 — HALLAZGO: EL PÉNDULO SIN VELOCIDADES ES UN MURO** (examen ~1.0 s de 50 a 150 gens con cualquier ganancia, ~0.8 s sin normalizar,
~1.1 s a 1000 gens con la curva plana; `runs_cluster/P0Pdiag_idp_p_*`, tmux `P0P_diag`). Hopper-P y Walker-P sí aprenden. La regla del
paso 2 exige péndulo-P y Hopper-P → fallaría por construcción: **pedir decisión al autor** (propuesta: decidir con Hopper-P y Walker-P,
informar Ant-P, péndulo completo como contraste). Anotado en `docs/metodologia-aos.md` §10.

**2026-11-18 09:30 — LECTURAS DE LA MAÑANA Y `cruce05` LANZADO EN MULLO ("hazlo" del autor; 70 hebras libres).** (1) **`S0_genea`
(mullo, 20 pares, g1000): EMPATE**: examen 36.4 → 38.0 s de 50, ×1.04 [0.97, 1.13], 12/20; curva ×0.96 [0.88, 1.03]: una mezcla casi
sin `perturb_w` llega igual que 1/11 (tercer caso del patrón con la configuración base). (2) **Sensibilidad en xi (array 1324058,
186/400 a las 09:15; pob50 = 1324059 aún sin partir; fin estimado esta noche)**, parcial (péndulo n 6–7, Hopper n 4–5): base empata
(mejor ×1.05 [0.98, 1.13]); **fino: péndulo defecto 39.7 vs 32.5 s, ×1.21 [1.06, 1.55], y supera a la mejor de base (35.5)**; sin
cruce la mezcla importa mucho (×2.3–3.4) pero 1/11 se hunde a 10–14 s (sincruce descalificada por la regla del 10 %); Hopper
fino_sincruce defecto ×1.34 [1.08, 1.62]; Hopper base/fino sin datos aún. Lectura: el cruce es lo que iguala las mezclas; el autor
NO acepta quitarlo (es la base de NEAT): candidato = fino; si fino y pob50 no separan en los dos robots → observación parcial.
(3) **Optuna v2 del péndulo terminado**: mejor prueba 24 = 7589 (40.6 s; defecto 32.6, 1/11 35.2; i_offset 0.37, perturb_w 0.17,
flip 0.16, del_node 0.10), en `data/rates/idp_optuna2.txt`; sin confirmar (máximo de 30 pruebas de 3 semillas); la confirmación
sólo si se queda la configuración base. (4) **mullo, tmux `S0_sensm`** (`scripts_mullo_s0_sens.sh`, reutiliza la lista de tareas de
`scripts_xi_s0_sens.sh` con `EMIT=`): configuración nueva **`cruce05`** (cruce 0.5, bajado, no eliminado) × uniforme/defecto/pesos ×
péndulo/Hopper × semillas 301–310, 500 gens, 60 corridas, 35 × 2 hebras; humo: 50 % de hijos cruzados, tasas aplicadas = pedidas.
Lectura en mullo: `~/neat-venv/bin/python analysis/s0_sens.py` (razón pareada dentro de mullo; el nivel contra la base de xi es sólo
aproximado). Mañana: tabla completa de xi + cruce05 → decidir configuración. **09:41, tmux `S0_pob30`** (pedido del autor: "necesito
encontrar el caso en que caso 1 y 2 se diferencian"): péndulo, **población 30 con `--target-species 2`** (~15 por especie como 150/10;
el flag ya existía), **2500 gens = mismas evaluaciones que 150 × 500**, uniforme vs defecto, semillas 301–310, 20 corridas, 5 × 2 hebras
(`CONFIGS=pob30 MIXES="uniforme defecto" ROBOTS=idp GENS=2500 JOBS=5 SESS=S0_pob30 bash scripts_mullo_s0_sens.sh`). **Ojo con pob50 de
xi**: deja target_species 10 (10 especies de 5) y tiene un tercio de las evaluaciones: mezcla tamaño, especiación y presupuesto.

**2026-11-17 17:45 — mullo: `S0_genea` LANZADO (pedido del autor; 30 hebras).** Análisis por operador con 1/11: (a) «el hijo supera al
padre» favorece a los operadores que casi no cambian nada (sesgo: el padre fue elegido con suerte en sus episodios); (b) **genealogía del
campeón** (`scratchpad/ancestry.py`; sobre-representación de cada operador entre los ancestros, 1.0 = azar): `perturb_w` 0.39–0.69 en los
3 robots (aporta poco: **retiro mi diagnóstico del sábado de que los AOS «aprendían al revés» al bajarlo**); en el péndulo la utilidad
CAMBIA con las generaciones (`add_conn` 1.19 → 1.60, `i_offset` 1.24 → 1.61, `del_node` 1.01 → 1.54; `add_node` 1.10 → 0.68, `toggle`
1.02 → 0.67). Tensión sin resolver: las tasas por defecto (`perturb_w` 0.5) aprendían 2× más rápido al inicio en el péndulo. Prueba
(`scripts_mullo_s0_genea.sh`, tmux `S0_genea`): mezcla «genealógica» ∝ razón² (perturb_w 0.017, reassign 0.086, add_conn 0.173, add_node
0.061, toggle 0.049, flip 0.045, neuron_type 0.053, i_offset 0.164, tau 0.117, del_conn 0.068, del_node 0.168) vs 1/11, péndulo, 1000 gens,
semillas NUEVAS 401–420, 15 a la vez; ~10 h. Regla escrita: gana si el IC de la razón de examen queda entero sobre 1. Lectura:
`python3 analysis/f0_curvas.py --prefix S0_genea --a uniforme --b genea --robots idp`.

**2026-11-17 17:30 — DECISIÓN DEL AUTOR (tras la reunión): PAUSAR EL OPTUNA v2 Y BUSCAR UNA CONFIGURACIÓN EN QUE LA MEZCLA IMPORTE.**
Preocupación del autor: si 1/11 y las tasas afinadas dan lo mismo, la tesis de AOS queda en riesgo. Pausar con `scontrol hold 1324055
1324056 1324057` (el del péndulo, 1324054, termina). **Prueba de sensibilidad** (`docs/metodologia-aos.md` §9, `scripts_xi_s0_sens.sh`,
`analysis/s0_sens.py`): NEAT clásico, 4 configuraciones (base · fino = + perturb_w_fine 0.25 σ 0.5 · sincruce = cruce 0 · fino_sincruce)
× 4 mezclas fijas (uniforme, defecto, pesos, estructura) × péndulo y Hopper × semillas 301–310, 500 gens = 320 corridas (~13–14 h en
batch). Regla escrita: gana la configuración donde la mejor mezcla supera a 1/n con IC > 1 en los dos robots, sin empeorar más de 10 %
a NEAT base; si ninguna, siguiente palanca = observación parcial. Humo de las tres variantes OK (tasas aplicadas = pedidas; sin cruce
0/750 hijos cruzados; con cruce 0.75 ~57 % al inicio porque las especies chicas no tienen segundo padre). Si cambia la configuración,
el caso 1 y el Optuna se rehacen con ella; el alargue de Ant (GPU) sigue por ahora.

**2026-11-17 13:00 — CASO 2 REHECHO (OPTUNA v2) ENCOLADO EN xi; `F1_largo` DETENIDO EN MULLO (decisión del autor: la fase 1 se abrió antes
de cerrar la fase 0).** `F1_largo` quedó con ~22/40 por brazo (reanudable desde sus puntos de control; no se usa). Optuna v2
(`analysis/optuna_rates.py`, `scripts_xi_f0_optuna2.sh`): 500 gens, objetivo = examen final (100 episodios nuevos; la curva reservada se
correlaciona 0.10 con el examen a g1000), 3 semillas NUEVAS por prueba (10000 + 10·prueba + i), 30 pruebas por robot (prueba 0 = tasas
por defecto, 1 = 1/11), sin poda; salidas `data/rates/<robot>_optuna2.txt`, `results/optuna2_<robot>.csv`, estudio
`runs_cluster/F0_optuna2_<robot>/`. Trabajos en `batch` encadenados: 1324054 péndulo (2 h × 2 tandas), 1324055 Hopper, 1324056 Walker
(2 hebras, 21 pruebas a la vez), 1324057 Ant (4 hebras, 10 a la vez, 72 h). Estimado: baratos ~25 h, Ant ~53 h. Revisión de cordura
con ~5 pruebas: pruebas 0 y 1 coherentes con el examen conocido. **Después de cada Optuna: confirmación a 1000 gens con 20 semillas**
(`RATES_TAG=optuna2 CASOS=caso2 CASO2_NAME=caso2v2 GENS=1000 S0=101 S1=120 TAG=conf ROBOTS=<robot> bash scripts_xi_f0_casos.sh`,
contra el caso 1 ya corrido). Expectativa dicha al autor: lo más probable es que la mejor prueba quede cerca de las tasas por defecto;
eso cierra la fase 0 igual. Lección de la revisión: el modo alargue del lanzador ahora exige `EXTEND=1` (antes se activaba con GENS>300 y
se habría saltado las corridas nuevas de la confirmación). Riesgo pendiente de Ant: falta completar el caso 1 a 1000 gens con 20 semillas
(hoy 10 en alargue, 1323859).

**2026-11-17 12:00 — DECISIONES DEL AUTOR PARA LA FASE 0.** (1) **Presupuesto = 1000 generaciones en TODAS las fases.** (2) **Rehacer el caso 2
(Optuna)**: semillas NUEVAS en cada prueba (antes las 3 mismas, 201–203, en las 100 pruebas) y **evaluación a 1000 gens** (el autor:
«una aproximación golosa a 300 puede no servir para 1000»; los datos lo apoyan: las mezclas de Optuna de Hopper/Walker partían lentas y
empataban al final); presupuesto reducido en pruebas/semillas, no en generaciones; los mejores se confirman con semillas que Optuna no vio
y el ganador con 101–140. Diseño concreto y costo por proponer (Ant es el caso caro). (3) **La fase 0 se cierra antes de hablar de AOS**:
sacó de la presentación la lámina de fase 1 (`F1_largo` sigue corriendo en mullo como exploración). (4) Después de la fase 1: **los 4 robots
con observación parcial (POMDP)**, empezando por medir cómo rinde NEAT clásico ahí. Presentación de la reunión (7 láminas, gráficos en
`scratchpad/deck/figs.py`): https://claude.ai/artifact/9rzmwJU8SiFSXyEgYEzXoy. Preferencias del autor para láminas: minimalistas, gráficos
de Python simples, reportar cada valor junto al máximo del entorno (péndulo «de 50 s»; robots con el tope del episodio).

**2026-11-17 10:30 — FASE 0 A 1000 GENS (xi, 40 pares; Walker 36) Y PRIMER RESULTADO DE FASE 1 (mullo, 18 pares).** xi, examen a g1000,
caso2/caso1: péndulo 6542 → 6748, ×1.03 [0.98, 1.09]; Hopper 1814 → 1822, ×1.00 [0.96, 1.05]; Walker 1615 → 1670, ×1.03 [0.95, 1.12];
Ant (g300, 40 pares) ×1.06 [0.98, 1.14]. Mesetas de los casos fijos: péndulo plano desde ~g600 (≈ 6300, 67 % del tope), Hopper
+3/+3/+1 % por tramo desde g450, Walker +3 % por tramo desde g600. **mullo `F1_largo` (74/160, 0 fallos): `frrmab_w150` desde 1/11 vs
caso1, examen g1000 ×1.11 [1.04, 1.19], 14/18; curva ×1.13–1.17 desde g650 (hasta g600 pegado a 1/11); alcanza al caso 2 (6994 vs
7057) sin tasas afinadas; no pasa la meseta. `mw_c2` vs caso2 ×0.94 [0.89, 1.00].** Ojo: en esos 18 pares caso2/caso1 da ×1.12 en
mullo (en xi, 40 pares, ×1.03): el efecto puede encogerse con las 40. F1_largo termina ~medianoche (3.3 h por corrida, 20 a la vez;
mullo a 524/576 por otro usuario). Presupuesto: los casos fijos se aplanan hacia g600, pero el efecto del AOS aparece después de g650
→ propuesta para la reunión: 1000 gens (costo: Ant ~1 día por corrida).

**2026-11-16 20:22 — mullo: `F1_largo` LANZADO (decisión del autor: «mandemos en mullo ahora», 40 hebras).** tmux `F1_largo`,
`scripts_mullo_f1_largo.sh`: péndulo, 1000 gens, semillas 101–140, 4 brazos en la misma máquina y pareados por semilla (semilla por
fuera): `caso1`, `caso2`, `mw_c2` (mw_rank_lin partiendo de las tasas del caso 2; arranca con `perturb_w` 0.45) y `frrmab_w150`
(desde 1/11); 160 corridas, 20 a la vez × 2 hebras, binario `neat_snn_F1s`, `--keep-checkpoints`; carpeta
`runs_cluster/F1_largo_idp/mjidp/<brazo>/`. Humo de los dos AOS OK. Se corren también los dos casos fijos en mullo porque xi no
replica a mullo semilla a semilla. Avance: `ls runs_cluster/F1_largo_*/*/*/s*/best_genome.txt | wc -l` (meta 160; ~8 h con mullo
cargado). Lectura: `python3 analysis/f0_curvas.py --prefix F1_largo --a caso2 --b mw_c2 --robots idp` y `--a caso1 --b frrmab_w150`.
Pregunta: ¿algún AOS pasa la meseta de 6300–6800 del péndulo? Concurrencia en caliente: `logs/jobs_F1_largo`.

**2026-11-16 20:30 — CURVA LARGA PARCIAL (xi, alargue a medio camino: 23 / 18 / 11 pares completos; 0 errores): LOS DOS CASOS SIGUEN
PEGADOS HASTA g1000; MÁS GENERACIONES NO LOS SEPARAN.** Péndulo: **meseta desde ~g450 en 6300–6800 (≈ 70 % del tope 9350) en los dos
casos**; razón caso2/caso1 0.95–1.11 entre g350 y g1000; examen a g1000 6608 → 6862, ×1.04 [0.97, 1.11] (a g300 era ×1.10). Hopper:
sube lento hasta ~g600 (1628 → 1840) y se aplana; razón ≈ 1.0; examen g1000 ×1.03 [0.96, 1.10]. Walker: **sigue subiendo ~5 % cada
200 gens hasta g1000** (1275 → 1654), sin meseta; razón ≈ 1.0; examen g1000 ×0.98 [0.83, 1.14] (11 pares). Lectura: las tasas fijas
sólo cambian la velocidad de los primeros ~200 gens (péndulo); el nivel al que se llega no depende de la mezcla probada. Mi hipótesis
«300 es corto para que las tasas importen» queda SIN apoyo. Tiempos: el alargue termina martes 09:00–12:00 (estimé mal: dije lunes
noche); Ant largo va en g450–500 tras 11 h, no llega a g1000 antes de la reunión. **Lo no medido con este controlador: un AOS a
presupuesto largo** (`F1_largas` se canceló con 5/240). Propuesto al autor para esta noche (espera «hazlo»): péndulo, 1000 gens,
semillas 101–140, `mw_rank_lin` partiendo del caso 2 y `frrmab_w150` partiendo de 1/11, pareados con los casos fijos ya corridos,
en las 16 hebras de GPU que libera Ant (~7 h). Según lo dicho el 16 en la mañana, la observación parcial pasa a ser opción seria.

**2026-11-16 09:30 — xi: ALARGUE DE ANT ENCOLADO, array 1323859 `F0_casos_ant_largo`** (GPU, 20 corridas: caso1/caso2 × semillas 101–110,
de g300 a g1000, 12 a la vez × 4 hebras; ~1 día). Junto con 1323761 (`F0_casos_largo`, batch) da la curva larga en los 4 robots.
Revisión acordada: lunes 21:00 (`python3 analysis/f0_curvas.py`; la tabla sólo muestra una generación cuando todas las corridas del
robot la alcanzaron, y la línea «examen final» mezcla g300 y g1000 mientras dure el alargue).

**2026-11-16 09:10 — xi: ANT CASI LISTO (38/40 pares; 4 corridas en GPU) Y ALARGUE CORRIENDO (64 a la vez; 64 corridas ya pasaron
de g300, la más avanzada en g900; 0 errores).** **Ant, caso 2 (= tasas por defecto) / caso 1, 38 pares: curva ×1.10 a g50–100
[1.00, 1.21], ×1.08 a g150–250, ×1.05 a g300 [0.97, 1.13]; examen 1064 → 1124, ×1.06 [0.98, 1.14], 21/38**: mismo patrón que el
péndulo pero más chico (ventaja temprana que se cierra); curvas aún subiendo +16–20 % entre g150 y g300. Ant tardó ~7 h por corrida
(menos que lo estimado). GPU con 32 núcleos libres. **El autor plantea pasar los entornos a observación parcial (POMDP)**; evidencia
propia mixta: ganó `mjidp_p` a 100 ms (+24 a +43 %) pero también `mjidp` completo a 200 ms (+100 %), y perdió Walker2d-P dos veces y
empató HalfCheetah-P; lo que predijo la ganancia fue estar lejos del tope con presupuesto largo, no la máscara sola. Pendiente de
conversar; decidir después de leer el alargue (martes temprano).

**2026-11-15 23:02 (hora de xi) — ALARGUE A 1000 GENS ENCOLADO EN xi: array 1323761 `F0_casos_largo`** (240 corridas de péndulo, Hopper y
Walker, caso1/caso2, semillas 101–140, de g300 a g1000 desde su punto de control; tras `F0_casos_ant_a`; `GENS=1000 TAG=largo bash
scripts_xi_f0_casos.sh`; el campeón y el examen de g300 quedan como `*_g300.txt`). Fin estimado martes de madrugada. Avance:
`for f in runs_cluster/F0_casos_{idp,hopper,walker}/*/caso*/s*/test.csv; do tail -n 1 $f | cut -d, -f1; done | sort -n | uniq -c`.
Lectura: `python3 analysis/f0_curvas.py` (curva hasta g1000; fijar el presupuesto con regla escrita ANTES de rehacer el Optuna).
Orden acordado de la fase 0: Ant termina → alargue y presupuesto → Optuna rehecho (curva como objetivo, más semillas, dos etapas)
→ confirmación con 101–140 → cierre.

**2026-11-16 00:10 — EL AUTOR CUESTIONA EL PRESUPUESTO DE 300 GENS (debe ser el mismo en todas las fases y dejarle espacio al AOS).**
Hechos: el piloto que fijó 300 fue sólo péndulo y Hopper, 20 semillas, **con tasas por defecto** (reservada: péndulo g300 6686 →
g450 5951 → g600 6427; Hopper g300 1656 → g600 1724, +4 %): meseta sí en esos dos y con esa mezcla; **Walker y Ant heredaron 300 sin
piloto y 1/11 nunca se midió más allá de 300** (en xi, caso 1 sube +18–42 % entre g150 y g300). **Verificado en mullo: una corrida
terminada se puede ALARGAR desde su punto de control relanzando el mismo comando con `--gens` mayor; resultado bit a bit idéntico a una
corrida nueva más larga** (test.csv y campeón; humo Hopper 4 → 8 gens). Propuesta al autor (espera respuesta): decidir el presupuesto
ANTES de rehacer el Optuna, alargando en xi las 240 corridas de `F0_casos` (péndulo, Hopper, Walker; 40 semillas × 2 casos) de 300 a
1000 gens (~11–15 h en batch cuando termine Ant; el lanzador necesita una opción para no saltarse las que ya tienen best_genome.txt)
y fijar G con una regla escrita sobre esas curvas.

**2026-11-15 23:50 — AUDITORÍA PEDIDA POR EL AUTOR («¿cómo dos casos tan distintos dan lo mismo?»): EL CÓDIGO ESTÁ BIEN.**
(1) `population.cpp`: cada hijo recibe exactamente un operador sorteado con las tasas del caso (`applyOperator`); no hay otra mutación
de fondo; **el 75 % de los hijos nace además de un cruce (`crossover_prob 0.75`)**, fuente de variación independiente de las tasas.
(2) Tasa pedida = tasa aplicada en los dos casos (humo de Hopper). (3) Los casos NO dan lo mismo: curvas distintas (×2.13 a g50 en el
péndulo) y campeones de forma distinta. **Las 313 pruebas de Optuna muestran que las tasas sí cambian el resultado a g300**: péndulo
578–8132 (p10–p90 3519–7255), Hopper 1151–1994, Walker 748–1868, Ant 606–1406; 1/11 es una mezcla mediana, no mala. Correlación de
rango tasa–valor (qué operador ayuda cambia por robot): péndulo `add_conn` +0.45, `tau` +0.42, `perturb_w` +0.36, `toggle` −0.40,
`add_node` −0.38; Ant `perturb_w` +0.43; Hopper `tau` −0.55, `del_node` +0.43; Walker `del_conn` +0.46, `flip` +0.45, `del_node` −0.46,
`perturb_w` −0.29. Propuesta en espera de «hazlo»: Optuna rehecho (objetivo = media de la curva reservada g50–g300; 60 pruebas × 4
semillas + las 8 mejores con 10 semillas nuevas; confirmación con 101–140 contra el caso 1 ya corrido; péndulo primero, en xi cuando
se libere batch). El autor pidió no pensar en la fase 1 por ahora.

**2026-11-15 23:30 — DIAGNÓSTICO DE LA FASE 1 (palancas de xi releídas por generación, péndulo, 10 semillas).** Ningún AOS desde 1/11
recupera la ventaja temprana del caso 2 (×2.13 a g50): a g50 van ×0.89–1.29 (IC incluyen 1); `frrmab_w150` es el único arriba en toda
la curva (×1.2–1.8) pero examen ×1.00; `mw_base` examen ×0.83. **Mecanismo confirmado: todos BAJAN `perturb_w` bajo 1/11 en las gens
0–100 (media: mw_ext 0.063, mw_eta2 0.068, mw_base 0.071, pm_pmin05 y pm_ext 0.078, frrmab_w150 0.083, recpm 0.090; uniform 0.091),
cuando la mezcla buena lo tiene en 0.50.** Ni el crédito por valor extremo lo sube. Ojo: que la ventaja del caso 2 en el péndulo venga
de `perturb_w` es lo más probable pero no está aislado (las tasas por defecto difieren de 1/11 en varios operadores). **Pregunta
concreta para la fase 1 (propuesta al autor): qué AOS, partiendo de 1/11, cierra la brecha con el caso 2 en el péndulo (efecto 2×,
distinguible con 10 semillas); medir por curva completa, no sólo examen final.** Siguiente análisis gratis: por operador, fracción de
hijos que mejoran y salto máximo (ops.csv del caso 1, 40 semillas) para ver qué señal de crédito sí distingue a `perturb_w`.

**2026-11-15 23:00 — LOS DOS CASOS POR GENERACIÓN (`analysis/f0_curvas.py`, xi, 40 pares, curva reservada, razón caso2/caso1):
LAS TASAS SÍ IMPORTAN, PERO EN LA VELOCIDAD, NO EN EL PUNTO FINAL A g300.** Péndulo (caso 2 = tasas por defecto): **×2.13 a g50
[1.64, 2.73], ×1.95 a g100, ×1.28 a g150–200, ×1.10 a g300**; examen ×1.10 [1.03, 1.17], 28/40 (real pero chico; el caso 1 alcanza:
sube +42 % entre g150 y g300). Hopper: caso 2 parte más lento (×0.79 a g50 [0.68, 0.92]) y empata desde g150 (examen ×0.99
[0.92, 1.06]). Walker: ×0.86 a g50 → ×0.97 a g300 (examen ×0.96 [0.87, 1.06]). Todas las curvas siguen subiendo 16–42 % entre g150 y
g300. Lectura: Optuna eligió por el valor a g300, donde ya se emparejan; **la medida de un solo punto final esconde el efecto de las
tasas**. Propuesto al autor: (1) leer las palancas con la misma lente (¿algún AOS desde 1/11 recupera la ventaja temprana del
péndulo?); (2) medir los AOS también por velocidad (curva completa); (3) decidir presupuesto más largo para Hopper/Walker cuando
termine Ant. Autocrítica anotada: el Optuna con 3 semillas y sin la validación prevista (semillas 221–240) fue un error de diseño mío;
regla: nada elegido con pocas semillas se da por bueno sin confirmarlo con semillas nuevas.

**2026-11-15 22:30 — xi: LOS DOS CASOS EN LOS 3 ROBOTS BARATOS (240/240, 0 errores) Y PALANCAS COMPLETAS (630/630).** **Caso 2 vs caso 1,
40 semillas (101–140), examen: péndulo 33.9 vs 30.9 s (×1.10), Hopper 12.5 vs 12.6 m (×0.99), Walker 10.3 vs 10.7 m (×0.96); puntaje
1.016, IC [0.970, 1.071]: los casos NO se distinguen.** La ganancia que Optuna midió con 3 semillas (Hopper +22 %, Walker +38 %, y
1/11 «muy abajo» en el péndulo) NO se sostiene con semillas nuevas: era el sesgo de elegir el máximo de 100 pruebas ruidosas.
Lectura: a 300 gens y con este controlador, NEAT clásico es casi insensible a las tasas de operadores. **Palancas (21 brazos, 10
semillas, caso 1): ninguno se distingue de 1/11**; primeros pm_pmin05 1.040 [0.93, 1.18] y frrmab_w150 1.030 [0.94, 1.15] (lo esperable
por azar con 20 brazos); claramente peor sólo frrmab_c03 0.75 [0.62, 0.90] (redes el doble de grandes); mw_nolin 0.87 y frrmab_w600
0.90 en el borde. CSV en xi: `results/f0_casos_xi.csv`, `results/f1_palancas_xi.csv` (subirlos por el repo). Ant: 44 corriendo
(32 batch + 12 GPU), 0/80 terminadas. **Pendiente de conversar con el autor (lunes): qué significa para la fase 1; hipótesis a
proponer: el presupuesto de 300 gens es corto para que las tasas importen (en las campañas anteriores la brecha del AOS era +4–10 % a
g150–300 y crecía después).**

**2026-11-15 12:30 — LAS 4 TASAS DE OPTUNA LISTAS Y ANT ENCOLADO EN xi.** Ant terminó 02:56 (82 completas, 18 podadas): **mejor = tasas
por defecto** (1406; siguientes 1364 y 1357; 1/11 901), igual que el péndulo. En xi quedan encolados `F0_casos_ant_a` (batch, semillas
101–132, 64 corridas, 32 a la vez, tras 1323343) y `F0_casos_ant_b` (GPU, semillas 133–140, 16 corridas, 12 a la vez, tras 1322844).
Estado xi 12:00: baratos 153/240 (última tanda corriendo, fin ~15:00–16:00), palancas 580/630 (fin ~21:00); Ant estimado lunes
mediodía (batch) y lunes tarde (GPU). **mullo ocupado por otros usuarios (~550 hebras): en pausa, se sigue sólo en xi.** Lunes: tabla
de los dos casos en los 3 baratos, tabla de palancas completa (`analysis/f1_metodos.py --prefix F1_palancas`), elegir método y palancas.
Dashboard de Optuna en mullo con los 4 estudios (tmux `optuna_dash`).

**2026-11-14 23:20 — CIERRE DEL DÍA.** xi: **array 1323343 `F0_casos_baratos` encolado a las 23:11** (240 corridas: péndulo, Hopper,
Walker × caso1/caso2 × semillas 101–140; parte al terminar las palancas 1322843 y 1322933). **Domingo (plan del autor):** (1) lanzar
Ant en xi cuando exista `data/rates/ant_optuna.txt` (subirlo por el repo; copiar el estudio al dashboard de Optuna); (2) leer las
palancas de xi (`python3 analysis/f1_metodos.py --prefix F1_palancas --out results/f1_palancas_xi.csv`) y ver qué método tiene más
futuro; (3) empezar a explorar palancas de AOS sin estado en mullo (cada tanda con su brazo de referencia en la misma máquina).

**2026-11-14 23:15 — CIERRE DE LA FASE 0: OPTUNA DE TASAS LISTO EN 3 ROBOTS Y LANZADOR DE LOS DOS CASOS PARA xi.** Optuna (100 pruebas,
3 semillas, curva reservada): **péndulo = tasas por defecto** (8132; ninguna prueba las supera, 1/11 4841; NEAT clásico al 87 % del tope),
**Hopper prueba 54: 1994** (defecto 1633, 1/11 1612; +22 %), **Walker prueba 47: 1868** (defecto 1352, 1/11 1109; +38 %; casi apaga
`perturb_w`, carga `del_conn` 0.38 y `toggle` 0.23); Ant en la prueba ~79, sigue ganando la de tasas por defecto. Tasas en
`data/rates/<robot>_optuna.txt`, pruebas en `results/optuna_<robot>.csv`. **`scripts_xi_f0_casos.sh`** (decisión del autor: 40 semillas
101–140, todo en xi, palancas se dejan terminar): caso1 y caso2 por el mismo camino (`--selector static --probs`; 1/11 = 0.090909 × 11),
binario `neat_snn_F1s`, 300 gens, `--keep-checkpoints`, carpetas `runs_cluster/F0_casos_<robot>/<env>/caso{1,2}/s<semilla>`, procedencia
`runs_cluster/F0_PROVENANCE_xi.txt`; regla nueva en `evoviz/tools/catalog_rules.json`. Probado en seco y con humo en mullo. **Esta noche
el autor encola en xi péndulo, Hopper y Walker (240 corridas, `AFTER=1322843:1322933 bash scripts_xi_f0_casos.sh`); Ant el domingo en la
mañana (`ROBOTS=ant TAG=ant ...`, 80 corridas × 4 hebras; definir reparto batch / GPU con `S0`/`S1` y `PART`).** xi no acepta
`--partition=batch,GPU`. Dashboard propio de Optuna en mullo: tmux `optuna_dash`, puerto 8089 sólo local, copia de los estudios en
`~/optuna_dash/fase0.db` (túnel: `ssh -N -L 8090:127.0.0.1:8089 mullo`); falta copiarle Ant cuando termine.

**2026-11-14 16:45 — PLAN VIGENTE DEL AUTOR (reemplaza el orden de las entradas de más abajo):** (1) **cerrar la fase 0**: Optuna de
tasas en los 4 robots (corre en mullo; baratos esta noche, Ant domingo de madrugada); (2) **mudarse a xi** y lanzar allí las corridas
de **los dos casos (1/11 y tasas de Optuna) en los 4 robots**, con puntos de control para ver los robots en evoviz (lanzador por
escribir; las tasas viajan por el repo: `data/rates/<robot>_optuna.txt`; semillas y número por acordar con el autor); (3) sólo
después, **fase 1**: explorar AOS sin estado cuidando que cada uno tenga una configuración buena o al menos decente. **Detenido en
mullo a las 16:40 por contradecir ese orden:** las tres esperas `F1_metodos2_{idp,hopper,walker}` (nada había partido; relanzar =
`bash scripts_mullo_f1_metodos2.sh <robot> <n>`) y una espera huérfana de `optuna_aos.py recpm` de la sesión `F1_optuna_aos` del sábado
05:55 (la sesión tmux se había cerrado pero el `nohup` seguía vivo e iba a lanzar el Optuna de recpm esta noche). **Lección: matar la
sesión tmux no mata lo lanzado con `nohup`; revisar con `ps` después de cancelar.** En xi siguen las palancas ronda 1 (fase 1, caso 1;
fin ~domingo 08:00) lanzadas antes de este plan. **Regla para elegir el AOS sin estado aprobada por el autor ("me sirve la
regla") y escrita en `docs/metodologia-aos.md` §8**: elegir con semillas 201–210 (puntaje = examen del AOS / examen del caso fijo,
promedio de los dos casos; fuera el que no adapta o queda bajo 1 en algún robot) y confirmar con 101–140 contra los dos casos; lo que
se reporta es la confirmación. Pendiente de su respuesta: número de semillas de las corridas de los dos casos en xi (propuse 40).

**2026-11-14 16:30 — NOMBRES DE LAS FASES SEGÚN EL AUTOR (usar éstos al hablar con él):** **fase 0** = fenotipo congelado **más** el caso 2
(Optuna de las tasas de operadores) **en los 4 robots**; se cierra cuando existen las tasas de Optuna de los cuatro. **Fase 1** = AOS
sin estado; en el caso 2 su punto de partida son las tasas que dejó el Optuna de la fase 0. Las notas anteriores llaman "fase 1" al
Optuna de tasas: es la misma tarea con otro nombre.

**2026-11-14 16:00 — `evoviz` MOVIDA A LA RAÍZ DEL REPOSITORIO (`evoviz/`, pedido del autor: "es un componente por sí solo") Y ASPECTO
NUEVO (2.1; pedido: "azul con tintes de morado", "como twitch.tv", "más amigable, menos diseño de IA generativa").** (1) `git mv
neat-snn/evoviz evoviz`; se sigue compilando desde `neat-snn/` (`add_subdirectory(../evoviz evoviz)`: usa la biblioteca `neat`), los
binarios siguen en `neat-snn/build/evoviz/`; `EVOVIZ_DIR` (tipografías, herramientas) separado de `EVOVIZ_ROOT` (neat-snn); los clones
de imgui / implot van en `evoviz/external/` (si quedaron en `neat-snn/evoviz/external/`, CMake los usa desde ahí y `setup_ubuntu.sh` los
mueve). **En el notebook el repositorio está en `~/Escritorio/aoSNN/aoSNN`** (no `~/aoSNN`). (2) Aspecto: superficies planas sin bordes,
acento azul-violeta con degradado en la marca y las barras, Plus Jakarta Sans, rótulos sin mayúsculas, **Biblioteca como grilla de
tarjetas con miniatura** (curvas reales del estudio, distintivo "En curso", avance) y barra lateral "Corriendo ahora"; un clic abre las
carpetas del estudio debajo, doble clic va al resumen. Probado sin pantalla en mullo (`evoviz_shot`); falta verlo en el notebook.
**17:00, segunda vuelta del aspecto (pedido: "azul y verde", "como la interfaz de la Crew Dragon", letra más grande, "que se noten las
articulaciones que controla la SNN"):** fondo casi negro con paneles de línea fina, marca azul + verde (`ACCENT`, `MINT`), tipografía
Barlow ~2 puntos más grande, cabecera de la Biblioteca con anillos de avance de lo que corre, y en la escena una rótula clara con eje
verde en cada articulación con motor (casilla "articulaciones"). El autor no quiso usar skills de diseño por ahora; ofrecí maqueta web
previa si pide otro cambio grande de aspecto. **17:45, icono oficial** (dibujo del autor, dos hojas): `evoviz/assets/icon/`
(PNG transparente recoloreado con el verde y el azul de la app + versión con fondo para el lanzador); en la barra superior (va dentro
del atlas de fuentes, sin OpenGL propio), en la ventana (`glfwSetWindowIcon`) y en el dock de Ubuntu con `bash evoviz/install_desktop.sh`
(crea `evoviz.desktop`, `StartupWMClass=evoviz`; la app se abre desde Actividades). El icono de ventana y del dock no se pudieron probar
en mullo (sin pantalla).

**2026-11-14 14:30 — APP `evoviz` 2.0: CENTRO DE MANDO CON BIBLIOTECA Y CONEXIÓN INTEGRADAS (pedido del autor: "que no tengamos que hacer
comandos", "interfaz a nivel de grandes empresas de robótica", "información para entender cómo van las cosas y posibles fallos"; trabajo
autónomo con "confío en ti"; README en `evoviz/`, capturas en `evoviz/docs/` y en https://claude.ai/artifact/VASzUpPrPeGHsneTGyCdug).** (1) **Datos**: `evoviz/tools/evoviz_pack.py`
(Python estándar; `scan` = catálogo incremental de todas las carpetas de `runs_cluster/` con estados, exámenes, curvas, Optuna desde
`study.db` y estado de la máquina; `pack` = paquete liviano por campaña con los 5 mejores genomas por punto de control, `pop.csv` y la
calibración usada) + `catalog_rules.json` (**para que una campaña nueva salga con nombre y fase: agregar una regla ahí**). En mullo ya
existe `neat-snn/evoviz_data/` (no versionado). (2) **Conexión**: la app sube el empaquetador y lo ejecuta por `ssh`, descarga con
`rsync` (avance, cancelación, errores en castellano); biblioteca local en `~/.local/share/evoviz`; nunca guarda contraseñas.
(3) **Pantallas**: Biblioteca, Estudio (puntaje por brazo con IC como `f1_metodos.py`, curvas, dispersión por semilla, lectura
automática; variantes para Optuna y para grillas de una condición), Visor (rehecho: escena oscura con grilla, rótulos propios, línea de
tiempo, pestañas Curvas / Operadores / Robot / Red / Diagnóstico / Exportar), Estado (carga, tmux o SLURM, en curso, detenidas) y
Máquinas. Relee las máquinas cada 10 min y avisa cuando algo termina o se detiene. (4) **Probado** sin pantalla en mullo
(`evoviz_shot`, `evoviz_lib`) y con un `ssh` simulado; **falta estrenar en el notebook**: `git pull`, `bash evoviz/setup_ubuntu.sh`,
`./build/evoviz/evoviz`, Máquinas → nombre de red y usuario de mullo y xi → Probar conexión → Actualizar. Nada de esto tocó los binarios
congelados ni lo que corre. Pendiente: lo que el autor vea mal al estrenarla (`docs/notes/evoviz-roadmap.md`).

**2026-11-14 11:10 — xi: PALANCAS RONDA 1 CORRIENDO (arrays 1322843 `F1_palancas_r1a`, batch, semillas 201–207, 64 a la vez; 1322844
`F1_palancas_r1b`, GPU, semillas 208–210, 24 a la vez; fin ~domingo 08:00).** xi sólo tiene 128 + 48 núcleos útiles: xicpu03 y xigpu02
están en la reserva `hpc` hasta 2027-11-11, y no acepta `--partition=batch,GPU`. **Las corridas largas `F1_largas` se cancelaron**
(decisión del autor; 5/240 terminadas; reanudables desde su punto de control): **relanzar el domingo cuando terminen las palancas**
con `bash scripts_xi_f1_largas.sh` (sus topes por defecto, 64 y 24, ya llenan la máquina).

**2026-11-14 11:00 — PALANCAS DE LOS AOS, RONDA 1, LISTA PARA xi ("hazlo" del autor; §5c de `docs/metodologia-aos.md`).**
`scripts_xi_f1_palancas.sh`: 19 brazos (uniform + bases y variantes de mw, frrmab, pm, recpm; una palanca por brazo: agresividad, crédito,
memoria) × péndulo/Hopper/Walker × semillas 201–210, 300 gens, caso 1 = 570 corridas (`runs_cluster/F1_palancas_<robot>/`; ~20 h con
64–88 a la vez). Humo de los 19 brazos OK en mullo. Hallazgo que la motiva (ops.csv de la prueba de métodos): recpm y frrmab_c5 no
adaptan (son 1/11), aucmab/faucmab apuestan todo a un operador por generación, y ningún AOS favorece a `perturb_w`: el crédito por
"mejoró al padre" premia operadores seguros. **El crédito por valor extremo ya existía (`--extreme`, pm/ap/mw): brazos extra `mw_ext` y `pm_ext`
(`TAG=r1c PART=batch MAXCONC=16 ARMS="mw_ext pm_ext" bash scripts_xi_f1_palancas.sh`, 60 corridas); **lanzado en xi 11:09, array 1322933**; meta total de la ronda 630 corridas).** Tabla en xi: `python3 analysis/f1_metodos.py --prefix F1_palancas --out results/f1_palancas_xi.csv`.

**2026-11-14 10:50 — PLAN DEL AUTOR PARA EL MARTES 17 (14:00): (1) cerrar los dos casos base (caso 1 = 1/11 listo; caso 2 = Optuna de
tasas, corriendo); (2) prueba de métodos AOS sin Optuna EN LOS DOS CASOS; (3) después, explorar a mano palancas de los AOS que se vean
mejor. SIN Optuna de AOS** (sesión `F1_optuna_aos` cancelada antes de partir; no proponerlo de nuevo antes de la reunión). Encadenado
en mullo: tmux `F1_metodos2_{idp,hopper,walker}` (`scripts_mullo_f1_metodos2.sh`, §5b de la metodología): cada uno espera
`data/rates/<robot>_optuna.txt` y corre 10 brazos (optuna + 9 AOS partiendo de esas tasas) × semillas 201–210, binario `neat_snn_F1c`;
avance `ls runs_cluster/F1_metodos2_*/*/*/s*/best_genome.txt | wc -l` (meta 300). Optuna de tasas a las 10:38: péndulo 34/100 (fin
~20:00), Hopper 21 (dom ~04:00), Walker 16 (dom ~12:00), Ant 34 + 4 podadas (dom ~09:00); mejores hasta ahora (reservada, 3 semillas):
péndulo y Ant = tasas por defecto (43.5 s, 70 m), Hopper 14.1 m (defecto 13.1), Walker 11.9 m (defecto 10.8). Tabla del caso 2:
`python3 analysis/f1_metodos.py --prefix F1_metodos2 --ref optuna`. xi (10:40): corridas largas 5/240, topes reales 64 y 24 (no 80/48),
libres 128 de batch + 48 de GPU: disponibles para la exploración de palancas. Lección: el autor quiere pocas opciones y el orden
natural (cerrar una etapa antes de abrir la siguiente); no adelantar etapas por plazo sin preguntarle en una línea.

**2026-11-14 06:00 — PRUEBA DE MÉTODOS TERMINADA (330/330, 0 fallos; `docs/metodologia-aos.md` §5, `analysis/f1_metodos.py`,
`results/f1_metodos_mullo.csv`).** Puntaje (examen / examen de 1/11, media de péndulo, Hopper y Walker; 10 semillas, 300 gens):
recpm 1.06 [0.93, 1.23], default 1.04, frrmab_c1 1.03, pm 1.02, **uniform 1.00**, mw_rank_lin 1.00, frrmab_c5 0.94, ap 0.93, faucmab
0.81, aucmab 0.80, dyts 0.79. **Ningún AOS se distingue de 1/11**; dyts, aucmab y faucmab quedan bajo 1/11 (IC entero bajo 1). Por la
regla escrita pasan **recpm y frrmab_c1** (IC que se cruzan); ojo: recpm es casi uniforme y su puntaje viene de Walker (×1.28).
**Corriendo en mullo (391 núcleos nuestros, en el tope):** Optuna de tasas de Ant (19/100 a las 05:48, ~37 h en total sin poda; la
mejor es la prueba 0 = tasas por defecto, 1406 vs ≤ 1166 del resto), Optuna de tasas de péndulo / Hopper / Walker (partió 05:48,
~16 h), y tmux `F1_optuna_aos` (`scripts_mullo_f1_optuna_aos.sh`): Optuna de recpm espera a que terminen péndulo y Hopper, el de
frrmab a Walker (60 pruebas, par 4; logs `logs/F1_optunaaos_{recpm,frrmab}.out`). `analysis/optuna_aos.py` probado (humo, péndulo).
Binario de la campaña final congelado: `build/neat_snn_F1c`. **Para decidir con el autor:** (1) mover el Optuna de los AOS a xi para
ganar ~1 día (96 núcleos de batch libres; referencia = brazo uniform de `F1_largas` a g300); (2) §8 (campaña final) por escribir y
aprobar: brazos 1/11, tasas Optuna, recpm y frrmab desde cada caso (6 brazos × 40 semillas × 4 robots); (3) **poda verificada 06:40**: la primera prueba
podada de Ant (prueba 28, 484 a g100) está en el cuartil inferior de las 20 completas (corte 546); las de 623–739 siguen.

**2026-11-13 23:10 — NOCHE: TODO ENCADENADO, SIN DECISIONES PENDIENTES.** (a) **Podador corregido**: `PercentilePruner(25)` conservaba
sólo el 25 % superior; ahora 75 (corta el 25 % inferior); Optuna de Ant **relanzado desde cero a las 22:55** (tmux `F1_optuna_ant`; el
estudio de 25 min quedó en `runs_cluster/_F1_optuna_ant_descartado_poda`). (b) tmux `F1_optuna_baratos`
(`scripts_mullo_f1_optuna_baratos.sh`): espera a que termine `F1_metodos` y lanza Optuna de tasas de péndulo (4 a la vez), Hopper (8) y
Walker (14), 100 pruebas, logs `logs/F1_optuna_{idp,hopper,walker}.out` (~16 h desde que partan). **Sábado en la mañana:** (1) tabla de
los 11 brazos de `F1_metodos` (examen; regla §5) y elección del método; (2) escribir `analysis/optuna_aos.py` y lanzarlo para el
ganador; (3) programar el arranque desde las tasas del caso para los bandidos; (4) revisar xi con el autor (`F1_largas`); (5) confirmar
con las primeras pruebas podadas que el podador corta el cuartil inferior. Ojo al matar procesos: `pkill -f` con un patrón que aparezca
en la misma línea de comandos mata la propia shell (pasó dos veces); usar `/proc/<pid>/cmdline` desde un script.

**2026-11-13 22:45 — xi: CORRIDAS LARGAS LANZADAS por el autor** (`scripts_xi_f1_largas.sh` con `MAXCONC_BATCH=80 MAXCONC_GPU=48`; xi con
todos sus núcleos libres: 256 batch + 96 GPU; quedan 96 de batch para explorar AOS con estado): uniform, default, mw_rank_lin, dyts ×
péndulo/Hopper/Walker × semillas 201–220, 1500 gens (§6 de `docs/metodologia-aos.md`; ~40 h). Avance en xi:
`ls runs_cluster/F1_largas_*/*/*/s*/best_genome.txt | wc -l` (meta 240). **Idea anotada para el final (con las 3 fases completas)**:
edición razonada de pesos por un modelo de lenguaje, `docs/notes/weight-space-programming.md`. Pendiente mío: proponer 2–3 definiciones
de estado para AOS con estado (empezar por Q-learning tabular; DDQN/PPO requieren plan propio).

**2026-11-13 22:26 — LANZADOS EN MULLO (el autor: 100 pruebas de Optuna, confía en las configuraciones; meta: AOS sin estado abordado
para la reunión del martes 17 a las 14:00; recursos: ~400 hebras en mullo, xi de reserva).** (1) tmux `F1_metodos`
(`scripts_mullo_f1_metodos.sh`, §5 de la metodología): 11 brazos (uniform, default, pm, ap, mw_rank_lin, frrmab_c5, frrmab_c1, aucmab,
faucmab, dyts, recpm) × péndulo/Hopper/Walker × semillas 201–210, 300 gens, desde 1/11, 80 a la vez × 2 hebras; avance
`ls runs_cluster/F1_metodos_*/*/*/s*/best_genome.txt | wc -l` (meta 330; ~6 h). (2) tmux `F1_optuna_ant`: `analysis/optuna_rates.py ant
--gens 300 --trials 100 --par 10 --threads 8` (240 hebras; log `logs/F1_optuna_ant.out`; estudio `runs_cluster/F1_optuna_ant/study.db`;
~1.5 días; **reanudar = mismo comando**). Optuna ahora con **poda** (PercentilePruner 25 %, desde la prueba 21, informes cada 50 gens
desde la 100). Binario de la fase 1: `build/neat_snn_F1s` (md5 en `runs_cluster/F1_PROVENANCE.txt`). **Siguiente (orden):** al terminar
`F1_metodos` → tabla de los 11 brazos y elección del método (regla §5) + Optuna de tasas de péndulo, Hopper y Walker (100 pruebas, en
las 160 hebras que libera) → Optuna del AOS ganador (script por escribir: `analysis/optuna_aos.py`) → campaña final en los 3 baratos
(semillas 101–140; 4 brazos) → domingo: campaña final de Ant. Para el caso 2 falta programar cómo parten de las tasas de Optuna los
bandidos (primera generación sorteada con las tasas del caso).

**2026-11-13 21:10 — PILOTO CERRADO: PRESUPUESTO G = 300 GENERACIONES (40/40, 0 fallos; `docs/metodologia-aos.md` §2).** Curva reservada
150 → 300 → 450: péndulo 23.5 → 35.8 → 31.8 s, Hopper 11.8 → 13.2 → 13.3 m. Rige para Optuna y toda la fase 1 (Walker y Ant lo heredan
sin piloto). **AOS sin estado programados y verificados contra los artículos** (PDF en `docs/papers/`, sin versionar): `frrmab`,
`aucmab`, `faucmab`, `dyts`, `recpm` (+ `pm`, `ap`, `mw`); flags `--decay`, `--ts-cap`, `--recpm-gamma`; `config.txt` ahora registra
crédito y parámetros AOS; prueba sintética `build/test_selectors` (frrmab con C = 5 del artículo casi no aprende; faucmab con D = 1 no
sigue cambios; recpm queda casi uniforme); static/uniform/mw_rank_lin idénticos bit a bit; `build/neat_snn_F1` es el binario del piloto
(sin los selectores nuevos: **congelar uno nuevo antes de la fase 1**). **Camino acordado con el autor (simple):** (1) casos base: 1/11
y Optuna de tasas por robot; (2) probar los 8 AOS sin Optuna, en los 3 robots baratos, 10 semillas, desde 1/11, cada uno con 1–2
configuraciones que pasen la prueba sintética (tabla a aprobar por el autor antes de lanzar); (3) Optuna sólo para el ganador;
(4) campaña final con semillas 101–140. La primera generación de todo AOS se sortea con las tasas del caso. **Pendiente de decisión
del autor: número de pruebas de Optuna de tasas (él acostumbra 30; opciones 50 / 100 / 150; a 300 gens con 160 hebras: 50 pruebas =
baratos ~8 h + Ant ~1 día; 150 = ~1 día + 3.5 días). No lanzar Optuna hasta que lo diga.** Recursos: sólo mullo, tope 160 hebras.

**2026-11-13 20:20 — PLAN DE CASOS BASE Y FASE 1 APROBADO; PILOTO DE PRESUPUESTO CORRIENDO EN MULLO (`docs/metodologia-aos.md`).**
Estructura del profesor: **caso 1 = operadores a 1/11; caso 2 = tasas afinadas con Optuna (sólo tasas, una búsqueda por robot)**; las
tasas por defecto quedan como referencia. **Fase 1 = AOS sin estado, fase 2 = AOS con estado.** El autor pidió AOS del estado del arte,
no sólo los ya programados: candidatos PM, AP, **FRRMAB** (Li 2014), **F-AUC-MAB** (Fialho 2010), **DYTS** (Sun y Li 2020), **RecPM-AOS**
(Sharma 2018) y nuestro `mw_rank_lin`; referencias: revisión de Pei et al. (sin estado / con estado) y marco unificado de Sharma,
López-Ibáñez y Kazakov (afinan cada método con irace → nosotros: cada AOS afinado con Optuna con el mismo presupuesto que el caso 2, una
configuración por método para los 4 robots; cada AOS se mide partiendo de 1/11 y de Optuna). **Leer los 4 artículos originales antes de
programar los selectores.** Paso 0 (tmux `F1_piloto`, `scripts_mullo_f1_piloto.sh`): NEAT clásico, péndulo y Hopper, semillas 201–220,
600 gens, binario `build/neat_snn_F1` → regla escrita: presupuesto G = el más corto de 150/300/600 con ganancia < 5 % en las 150 gens
siguientes, en los dos robots. Paso 1 listo y probado: `analysis/optuna_rates.py <robot> --gens G` (Optuna 5.0 instalado en
`~/neat-venv`; 150 pruebas × 3 semillas, objetivo = curva reservada; salida `data/rates/<robot>_optuna.txt`); validación con semillas
221–240. Semillas finales 101–140. Auditoría pendiente de `selector.cpp`: la ventana se mide en recompensas por operador (los operadores
raros casi no renuevan) y el defecto difiere (50 en `selector.hpp`, 300 en el flag). Plan: `~/.claude/plans/tidy-plotting-thunder.md`.

**2026-11-13 20:00 — FASE 0 CERRADA: FENOTIPO CONGELADO (`neat-snn/fenotipo_congelado.sh`; `docs/metodologia-fenotipo.md` §12).**
Repetición con calibración v2: 240/240, 0 fallos (`results/p0v2_runs_mullo.csv`). Examen, 20 semillas: **péndulo g28 27.9 s** (g40 27.7,
g57 23.4), **Hopper g40 10.9 m** (g28 10.2, g20 9.6), **Walker g57 9.5 m** (g40 8.8, g28 8.3), **Ant g14 47.1 m** (g20 46.7, g10 44.6).
Común: `--encoder current --decode trace --decode-tau 50`, calibración `data/obsnorm/<env>_v2.txt`, ventana de la librería. Honesto: las
tres ganancias de cada robot no se distinguen (IC de la diferencia pareada incluyen el cero); Hopper y Walker eligen el extremo alto
(anotado, sin más iteraciones: D5); v2 sólo mejora al péndulo (24.0 → 27.7 s a igual ganancia; Hopper 12.1 → 10.2, Walker 9.4 → 8.8,
Ant 49.0 → 47.1). Dispersión de NEAT clásico: cv 0.27 / 0.27 / 0.31 / 0.15. Las carpetas `P0v2_*` tienen puntos de control cada 50 gens
(sirven para la carrera de evoviz). **Pendiente acordado**: (1) reorganizar el repositorio (propuesta hecha, espera "hazlo"; etiqueta
en git antes; verificar los 4 robots bit a bit); (2) **hecho 20:10**: cambio del autor del simulador aplicado en `snn-simulator/src/core/neuron.cpp` (no consultar el RNG si
`noise == 0`); verificado en los 4 robots con el fenotipo congelado: campeón, examen, `ops.csv` y `gen.csv` (salvo `elapsed_s`) idénticos
bit a bit; tiempo de CPU al evaluar campeones: péndulo −20 %, Ant −15 %, Hopper −6 %, Walker −4 % (no 1.8×: en Hopper y Walker manda la
física con ventana de 8 ms). `build/neat_snn` ya lo incluye; `build/neat_snn_P0` (binario de la grilla) no se toca; (3) fase AOS sin estado: búsqueda sobre varios algoritmos (MW, AP, PM, UCB…) y sus hiperparámetros en los 4 robots.

**2026-11-13 16:09 — REPETICIÓN CON CALIBRACIÓN v2 LANZADA EN MULLO (el autor: "haz lo que tú recomiendas" = con ganancias vecinas; D5 en
la metodología, escrita antes de lanzar).** tmux `P0v2_ant` (60 corridas, 60 a la vez × 4 hebras) y `P0v2_cheap` (180 corridas, 30 a la vez ×
2 hebras): `current` + `trace50`, 20 semillas, ganancias péndulo 28/40/57, Hopper 20/28/40, Walker 28/40/57, Ant 10/14/20, calibración
`data/obsnorm/<env>_v2.txt`, `--keep-checkpoints` (sirven para la carrera de evoviz); carpetas `runs_cluster/P0v2_*`. Fin estimado ~20:00.
**Regla: ganancia final = la de mayor examen medio entre las tres con v2; sin más iteraciones.** Al terminar: exportar, tabla final,
congelar la configuración (codificador, lector, ganancia por robot, calibración v2) y cerrar la fase 0. Avance:
`ls runs_cluster/P0v2_*/*/static/s*/best_genome.txt | wc -l` (meta 240). Grilla de mullo completa (Walker `_pp` 500/500; CSV reexportado).

**2026-11-13 16:05 — FASE 0: DECISIÓN TOMADA Y VERIFICACIÓN DE PUNTO FIJO FALLIDA EN LOS 4 ROBOTS (falta la repetición con v2).**
Grilla completa: xi 8254 corridas (`results/p0_runs_xi.csv`) + mullo 1806 (`results/p0_runs_mullo.csv`; quedan 2 de las 40 de Walker
poblacional s15 relanzadas a las 15:36: la tanda `_pp` recibió SIGHUP el 12 nov ~06:00 con 40 sin partir). `analysis/p0_decision.py`:
**ganadora `current` + `trace50`, puntaje 0.966, IC 95 % [0.93, 1.00]; segunda `current`+count 0.637 (diferencia pareada [+0.28, +0.38]):
sin empate.** Ganancias (examen, n 20): **péndulo 40 (24.0 s; g28 23.8), Hopper 28 (12.1 m; g57 11.8), Walker 40 (9.4 m; g57 9.4),
Ant 14 (49.0 m)**; ningún borde. Costo del lector único: péndulo −13.7 % (membrana da 27.8 s), los otros tres 0 %. **E1 se cumple** con todo
(Poisson 0.12 / 0.82 / 0.77; poblacional 0.13 / 0.68 / 0.70) y sólo con semillas 1–10 de xi (0.11 / 0.75 / 0.73; 0.14 / 0.74 / 0.73: D4);
rebanada en Ant (count, g7/10/14): current 45–47 m, Poisson 31–34, poblacional 16–29. Bloques por máquina: trace50 primero en Ant y Walker en
ambos. **Punto fijo** (`analysis/p0_fixedpoint.py --pick mjidp:40,mjhopper_h0:28,mjwalker_h0:40,mjant_h0:14 --write`, top 10 de 20 campeones):
supera 25 % en los 4 (péndulo 3 variables, máx. +103 %; Hopper 2, +363 %; Walker 10, −80 %; Ant 6, +858 %) → **calibración v2 escrita en
`data/obsnorm/<env>_v2.txt`** y repetición de la configuración elegida lista en `scripts_mullo_p0_v2.sh` (carpetas `P0v2_*`, 20 semillas,
todo mullo, con `--keep-checkpoints`; `MODE=strict` 80 corridas o `MODE=vecinas` 240 con la ganancia anterior y siguiente): **pendiente de
visto bueno del autor**. xi: grilla terminada (Ant A 500/500), nada corriendo.

**2026-11-11 21:32 — xi: EL `scancel` DE LAS SEMILLAS 16–20 CANCELÓ ENTEROS LOS ARRAYS DE WALKER POISSON Y POBLACIONAL (1319328, 1319330;
aún no habían empezado: faltaban sus semillas 11–20).** Walker `current` (1319327) intacto: semillas 11–14 completas y la 15 terminando.
Además **xi tiene reservados xicpu03 (128 núcleos) y xigpu02 (48)**: sólo quedan 128 en `batch` (xicpu02) + 48 en `GPU` (xigpu01) → por eso
había "núcleos libres" sin usar. Decisión (mandato del autor: cerrar lo antes posible con mullo): **las 500 corridas que faltan de Walker
Poisson/poblacional, semillas 11–15, van a mullo** (tmux `P0_walker_mullo_pp`, `ENCS="poisson population" TAG=_pp scripts_mullo_p0_cheap.sh
walker 11 15`, parte con 10 a la vez y `P0_subir_walker_pp` la sube a 150 cuando termine `P0_walker_mullo`); desviación **D4** en la
metodología (E1 se reporta también sólo con semillas 1–10, todo xi). **En xi NO relanzar Walker**; xi queda para la ronda A de Ant
(1314333, tope 48; pedir `scontrol update JobId=1314333 Partition=batch,GPU` para que use xigpu01).

**2026-11-11 21:40 — ANÁLISIS DE CIERRE LISTO (probado con el bloque de mullo).** `analysis/p0_export.py <maquina>` (CSV por máquina en
`results/p0_runs_<maquina>.csv`; subir el de xi por el repo), `analysis/p0_decision.py results/p0_runs_xi.csv results/p0_runs_mullo.csv`
(decisión con IC por remuestreo, costo del lector único, E1 + rebanada, bloques por máquina; duplicados: vale xi),
`scripts_p0_fixedpoint.sh <maquina> <robot> <enc> <lector> <ganancia>` (volcado por campeón en `data/obsnorm/fp/`, en cada máquina) y
`analysis/p0_fixedpoint.py [--write]` (top 10 entre máquinas vs v1, umbral 25 %). **Adelanto: la verificación de punto fijo casi seguro
FALLA en Ant** (10 campeones de mullo de trace50 g14: 7 de 27 variables cambian > 25 %; v25 de sd 0.038 a 0.335) → según el preregistro,
recalibrar una vez los 4 robots (v2) y repetir sólo la configuración elegida (4 celdas × 20 semillas; ~5 h en mullo, las cuatro en la
misma máquina). Ganancias provisionales de `current`+`trace50`: péndulo 40 (28 empata), Hopper 28, Walker 57, Ant 14.

**2026-11-11 21:14 — mullo: WALKER SEMILLAS 16–20 LANZADO ("hazlo" del autor; desviación D3 en la metodología).** tmux `P0_walker_mullo`,
750 corridas, 90 a la vez × 2 hebras (presupuesto del autor: 300 hebras, junto con `antconf`); tmux `P0_subir_walker` sube la concurrencia
a 150 cuando termine `antconf` (escribe `logs/jobs_P0_walker_mullo`). Avance: `ls runs_cluster/P0_walker_*/mjwalker_h0/static/s{16..20}/best_genome.txt | wc -l`
(meta 750) y `ls runs_cluster/P0_ant_{poisson,population}_*/mjant_h0/static/s*/best_genome.txt | wc -l` (meta 60). **Falta en xi**: cancelar las
tareas pendientes de esas semillas (`scancel -t PENDING 1319327_[250-499] 1319328_[250-499] 1319330_[250-499]`) y subir topes (Ant 1314333 a 48,
Walker a 64, particiones `batch,GPU`).

**2026-11-11 21:04 — mullo: `antconf` LANZADA** (tmux `P0_antconf_mullo`, 60 corridas: poisson/population × count × ganancias 7/10/14,
semillas 1–10, 30 a la vez × 4 hebras; cubierta por el visto bueno del 10 nov a "lo de Ant"). Lanzador listo y probado en seco para
**Walker semillas 16–20 en mullo** (`scripts_mullo_p0_cheap.sh walker 16 20`, 750 corridas, 120 a la vez × 2 hebras; sería la desviación
D3): **pendiente de "hazlo"** y de cancelar en xi las tareas que aún no parten: `scancel -t PENDING 1319327_[250-499] 1319328_[250-499]
1319330_[250-499]` (duplicados: vale la de xi).

**2026-11-11 21:00 — CUADRO DE xi (péndulo y Hopper con 20 semillas; Walker 10–15; Ant xi 6–10): GANADORA CLARA `current` + `trace50`,
puntaje 0.97 (péndulo 0.86 g40 24.0 s; Hopper 1.00 g28 12.1 m; Walker 1.00 g57 9.7 m; Ant 1.00 g20 47.8 m); segundas count y trace20 con
0.64, membrana 0.51 (gana el péndulo, 27.8 s, y deja quietos a Hopper y Walker), latencia 0.23.** Ningún óptimo de trace50 en el borde.
**E1 se cumple**: Poisson (3.3 s / 9.9 m / 7.4 m) y poblacional (3.6 / 8.3 / 7.4) bajo el líder en los tres baratos y < 50 % en el péndulo.
Estado xi 20:58: péndulo y Hopper 3000/3000, Walker A 1500 + B 210/1500, Ant A 391/500; 0 errores; **128 núcleos libres en `batch` y 96 en
`GPU`** con arrays de Walker B (1319327 current corriendo a tope 32; 1319328 poisson y 1319330 population en espera por Priority/Resources:
revisar por qué) y Ant A a tope 16 (1314333). Arrays ronda B: Hopper 1319323–25, Walker 1319327/28/30.

**2026-11-11 21:00 — RONDA B DE ANT TERMINADA EN MULLO: 500/500, 0 errores (joblog), 500 exámenes; media 184 min por corrida, máx. 271.**
Bloque mullo (semillas 11–20, n 10 por celda, examen en m): trace50 50.8 (g14; 49.7 g10), count 47.3 (g7), membrane 39.9 (g80),
trace20 37.3 (g20), latencia negativa; ≥ g40 no camina salvo membrana. Ningún óptimo en el borde. Falta: `antconf 1 10` (60 corridas,
pendiente de visto bueno), juntar con el bloque de xi (semillas 1–10) y comprobar que el orden de candidatas coincide entre bloques (D1).

**2026-11-10 18:32 — RONDA B DE ANT LANZADA EN MULLO (decisión del autor: cerrar la fase 0 antes del fin de semana para explorar AOS).**
tmux `P0_ant_mullo`, 500 corridas (semillas 11–20 de las 50 celdas `current`), 75 a la vez × 4 hebras, lanzador
`neat-snn/scripts_mullo_p0_ant.sh ant 11 20` (relanzar = reanudar; concurrencia en caliente: `neat-snn/logs/jobs_P0_ant_mullo`).
Binario `build/neat_snn_P0` de mullo = código `608fa1e` compilado en `~/aoSNN_p0src` (worktree; no borrar mientras corra: el binario
enlaza su MuJoCo por esa ruta); calibración v1 traída de xi por el repo (commit 24383f0; los 4 md5 coinciden con `P0_PROVENANCE.txt`);
procedencia `runs_cluster/P0_PROVENANCE_mullo.txt`. Humo: 53 s/gen al inicio (xi promedia 123 s/gen) → fin estimado mié 11 noche–jue 12.
**Desviaciones D1 (máquina como bloque) y D2 (sin E2 antes de la ronda B de Ant) anotadas en `docs/metodologia-fenotipo.md` §11.**
Avance: `ls runs_cluster/P0_ant_*/mjant_h0/static/s{11..20}/best_genome.txt | wc -l` (en `neat-snn/`). Pendiente: `antconf 1 10` en mullo
al terminar (60 corridas); **en xi NO lanzar `round ant 11 20`**; juntar las dos mitades de Ant para el cuadro (copiar a mullo
`config.txt`, `test.csv`, `generalization.txt` de `P0_ant_*` de xi, o correr `grid_table.py` en cada máquina y reportar por bloque).

**2026-11-10 18:45 — xi: ronda B barata reemplazada por el trabajo 1318814** (`afterany` de los 5 arrays vivos de Hopper y Walker,
`MAXCONC_CHEAP=32`: SLURM reparte solo; Walker toma los núcleos cuando péndulo y Hopper B terminen) y tope de `P0_walker_population_all`
(1314383) subido a 64. Fin estimado de la fase 0: **viernes 13** (ronda B de Walker jue 12 noche–vie 13; falta decisión + verificación de
punto fijo de la calibración, 25 %; si no pasa, +1 día).

**2026-11-10 18:15 — revisión de xi: 4205/5000 de la ronda A, 0 fallos, 0 errores** (2688 tareas completadas desde anoche). Péndulo 1500/1500,
Hopper 1365, Walker 1120, Ant 220/500 (semilla 7). Duración media real: péndulo 4 min, Hopper 30, Walker 73 (máx. 234), Ant 308 (máx. 589).
36 núcleos libres en `batch` (arrays que se van acabando) → sugerido `scontrol update JobId=1314383 ArrayTaskThrottle=64`. Estimado: Hopper
termina hoy ~21:00, Walker mié 11 en la mañana (ahí arranca sola la ronda B barata, 1315576), Ant ronda A jue 12 ~mediodía; ronda B de
Walker = la más lenta (~60 h con tope 10 por array: subirlo cuando péndulo y Hopper B terminen).

**2026-11-09 21:40 — CIERRE; xi sano tras la mantención; se retoma el viernes 13 nov.** 1520/5000 listas (péndulo 1151, Hopper 196,
Walker 98, Ant 75), 0 fallos y 0 errores desde las 20:18, 256/256 núcleos en `batch` y 96/96 en `GPU`. Corriendo: Ant 40, Hopper 30,
Walker 54 (tope subido a 32 por array; `population` espera recursos), péndulo 12 (el array Poisson del péndulo ya terminó); ronda B
barata (1315576) en espera por dependencia. Viernes: mismo bloque de revisión + `python3 analysis/grid_table.py`, verificar E1, aplicar E2,
`bash scripts_xi_p0.sh round ant 11 20` y `round antconf 1 10`; pedir al autor la lista de mejoras de evoviz.

**2026-11-09 19:10 — P0 a las 8.5 h: 1097/5000, sin fallos; MANTENCIÓN de xi 16:18–20:18 (reserva `sroot_19`, IGNORE_JOBS) dejó en espera todo
lo nuevo (Ant siguió corriendo); `batch` volvió a 256 núcleos.** Topes subidos (`scontrol update ArrayTaskThrottle`): Walker 16, Hopper 10,
péndulo 6 por array (antes 3; tareas baratas = 2 núcleos) → 192 + 64 de Ant = 256. Ronda B barata reemplazada por el trabajo **1315576**
(`afterany` de los 9 arrays, `MAXCONC_CHEAP=10`). Duración media por corrida: péndulo 4 min, Hopper 23, Walker 47 (sólo count y trace20),
Ant 194 (máx. 506, sesgada a la baja). Fin estimado: baratos ronda A mié 11, ronda B vie 13–sáb 14, Ant ronda A jue 12–vie 13.
Provisional (1 semilla; péndulo 4–8): **Walker SÍ camina con trace20: examen 8.9 m (g40), 7.8 m (g28)**; count sigue en 2–4 m; Ant 50–56 m
(count g14 49.9, trace20 g14 50.9, trace50 g20 55.9; ≥ g40 no camina; latencia negativa); Hopper 11–13 m (count g28, trace20 g40, trace50 g20;
membrana quieta); péndulo membrana 28.2 s (g20), trace50 24.2 (g28), count 10.4; Poisson/poblacional ≤ 3.7 s en péndulo y bajo `current`
en Hopper (10.1 vs 12.9) y Walker (6.3 vs 8.9): E1 se sostiene por ahora.

**2026-11-09 14:30 — P0 a las 4 h: infraestructura sana (639/5000, sin fallos, 0 errores en logs, configs correctas, semillas parejas).**
Lectura con 1–5 semillas (provisional): **Hopper igual que el piloto** (count 11.8 m g28, trace20 12.3 m g40); **Ant mejor que antes con v1**
(reservada parcial: count 35.7 m g14, trace20 46.7 m g14, trace50 61.7 m g20; el óptimo ya no está en el borde); péndulo a 150 gens: membrana
30 s y trace50 26 s por encima de count 9 s (n 3; en el piloto a 300 gens empataban); Poisson y poblacional ≤ 3.5 s en el péndulo.
**Walker2d NO mejoró con la calibración v1** (semilla 1: count 0–3.9 m, trace20 4.1 m, poisson count 5.2 m; media ≈ piloto): la hipótesis
"era la calibración" queda en duda; con velocidades ocultas caminaba 7–9 m al mismo presupuesto. Decidir el viernes con 10 semillas: si sigue
en 2–4 m, o se acepta como robot difícil para NEAT clásico o se revisa una regla común (observación o generaciones), nunca un trato aparte.
Ojo E1: en Walker Poisson no está dominado con n = 1 → si se mantiene, la contingencia manda correr Poisson en Ant.

**2026-11-09 10:30 (hora de xi) — P0 LANZADA; el autor viaja, se retoma el viernes 13 nov.** Procedencia `runs_cluster/P0_PROVENANCE.txt`
(commit f56b3be, binario md5 f5f6f9bf…). Arrays ronda A: Ant GPU 1314308 (ganancias 5/7/10, 24 simult.), Ant batch 1314333 (14–113, 16),
péndulo 1314350/54/58, Hopper 1314362/66/70, Walker 1314374/79/83 (current/poisson/population, 3 simult. c/u), y `P0_roundB_cheap` 1314384
(encadenado: semillas 11–20 de los baratos). **Calibración v1 (10 mejores campeones del piloto por robot)**: péndulo, campeones con mediana
= episodio completo, sd algo menores que v0; Hopper, campeones 12–14 m (v4 con sd 0.004: actuará como sensor de signo); **Walker, campeones
5.6–9.9 m: v5 y v8 suben de sd 0.09/0.08 a 0.20/0.19 (igual que la calibración vieja de caminantes) y v1 se recentra**; **Ant, campeones 35–46 m:
la v0 (un solo campeón) era estrecha: varias posiciones pasan de sd 0.04–0.06 a 0.23–0.39 y cambian de media, velocidades 2–6× más anchas**.
**Los archivos v1, sus copias `_v0` y `raw/` existen sólo en xi: subirlos al repo desde allí.** Piloto en `runs_cluster/_piloto_v0/`.
Viernes: `cd ~/aoSNN/neat-snn && squeue -u $USER -h -o '%j %T' | sort | uniq -c; python3 analysis/grid_table.py` → verificar E1, aplicar E2,
`bash scripts_xi_p0.sh round ant 11 20` y `round antconf 1 10`. Riesgo principal a mirar primero: que Walker camine con v1.

**2026-11-09 13:00 — TODO DESDE CERO: GRILLA P0 CON METODOLOGÍA DE PAPER (`docs/metodologia-fenotipo.md` = preregistro v2; leerlo primero).**
Decisión del autor: nada de tratar a Walker distinto; una sola receta y descarte rápido tipo racing. Lo corrido el 7–9 nov pasa a ser
**piloto** (`runs_cluster/_piloto_v0/`; no se reporta). Cambios respecto de G2: (1) **calibración v1 con la misma receta en los 4 robots**
(`scripts_xi_recal.sh`: top 10 campeones del piloto por examen, 30 episodios; v0 guardada en `data/obsnorm/<env>_v0.txt`); (2) **150 gens en
los 4** (el péndulo ya no lleva 300); (3) escalera de ganancia **5…113** (10 niveles; el óptimo de Ant caía en el borde inferior 10);
(4) **5 lectores**: count, trace20, trace50, membrane, latency (la traza τ20 gana en Hopper y falla en el péndulo; τ50 al revés);
(5) **medida primaria = examen** (100 episodios), no la reservada; (6) **carrera**: tareas con la semilla por fuera (grilla balanceada en
todo momento), dos rondas de 10 semillas; Ant sólo `current` (regla E1 con el piloto, se verifica con la ronda A; rebanada de confirmación
`round antconf`); ronda B de Ant tras la regla E2; (7) `runs_cluster/P0_PROVENANCE.txt` (commit, md5). Lanzador único
`neat-snn/scripts_xi_p0.sh` (carpetas `P0_<robot>_<enc>_<lector>_g<g>/`); cuadro y decisión `analysis/grid_table.py`. Ronda A = 5000 corridas
(GPU: Ant ganancias 5/7/10; batch: resto de Ant + 9 arrays baratos); ronda B de los baratos encadenada. **Para las fases siguientes**:
semillas 101–140 (disjuntas de la selección), todos los brazos en la misma máquina, reportar también el retorno estándar con bono.
Corrección a mi análisis previo: "Poisson no puede ganar aritméticamente" era falso con dos robots sin medir; la regla E1 es de dominancia.

**2026-11-09 10:30 — REVISIÓN DE G2 A LAS 33 h (2492/8640; sin fallos de infraestructura) Y DOS CORRECCIONES PROPUESTAS.**
Cuadro parcial (`neat-snn/analysis/grid_table.py`, reservada / examen): **péndulo (20 semillas, g300)** corriente+conteo máx. en ganancia 28:
31.2 / 33.9 s (20: 25.5; 14: 18.9; 57: 16.7; ≥ 80 cae); corriente+membrana 34 s en ganancias 28–80; traza τ20 ≤ 5.4 s (τ20 no sirve a 50 ms;
τ50 daba 23.8); latencia 1 s; **Poisson ≤ 3.1 s y poblacional ≤ 2.3 s en todas las ganancias** (720/720 y 257/720): pierden por 10×.
**Hopper completo (g100)**: corriente+traza 11.3 / 12.3 m (g40), conteo 9.4–9.5 m (g28–80), latencia 9.9 m (g80), membrana quieta; Poisson 8.2 m
(g40, n 4), poblacional 5.7 m (g28). **Walker2d completo: NO CAMINA en ninguna celda (máx. 3.6 m traza g40; conteo 1.9 m)**: la calibración v0
salió de campeones parados (1.6 m) y en 4 de 8 posiciones la sd es 2.2–2.7× menor y la media está corrida 1.3–1.8 sd respecto de la de
campeones que caminan (Hopper v0 ≈ la vieja, por eso sí funciona) → `scripts_xi_walker_recal.sh` (top 10 campeones por examen → v1 →
aparta `_walker_v0/` y relanza Walker). **Ant**: corriente+conteo g10 34.6 / 37.3 m (n 16), g57–160 negativo; membrana g80 31.1 m; Poisson g10 21.5 m.
Las celdas buenas de Ant tardan ~8–11 h por corrida (episodios completos): la grilla entera de Ant no cabe en la semana → propuesta: cancelar
Ant Poisson/poblacional (no pueden ganar el promedio tras el péndulo), pasar las ganancias 28/40 de Ant corriente a batch y subir topes.
**Error del 7 nov detectado**: en `scripts_xi_phase0.sh` los dos lanzamientos de Ant cayeron en el mismo segundo y compartieron archivo de
tareas → las ganancias 10/20/40 de Ant de la grilla G nunca corrieron (G2 las cubre enteras; las de 80/160 corrieron duplicadas, deterministas, sin daño).

**2026-11-08 00:35 — CIERRE; G2 LANZADA EN xi; el autor viaja, se retoma el viernes 13 nov.** Arrays G2: Ant GPU 1311871/1311872/1311873
(current/poisson/population, ganancias 10–40), Ant batch 1311874/1311879/1311880 (57–160), péndulo 1311881/1311882/1311883, Hopper
1311884/1311886/1311887, Walker 1311888/1311889/1311892; 6249 corridas nuevas + las de la grilla G del 7 nov (que sigue corriendo; su
`neat_CAL_build` ya construyó `data/obsnorm/mjhopper_h0.txt` y `mjwalker_h0.txt` y lanzó Hopper/Walker completos: **subirlos al repo desde xi**).
**Hoja de ruta del autor**: ventana (hecha: periodo de la librería) → codificador único + lector único + ganancia por robot (G2) → recalibración
de punto fijo → definir los casos de la fase 1 (tasas por defecto / uniformes 1/11 / Optuna, una configuración desde el péndulo; Optuna por
robot como cota superior opcional) → fase 2 AOS sin estado → fase 3 AOS con estado. Fenotipo y búsqueda son capas separadas: el fenotipo se fija
con NEAT clásico por defecto y no se cruza con las tasas. Viernes: `squeue -u $USER -h -o "%j %T" | sort | uniq -c; ls runs_cluster/G_*/*/static/s*/best_genome.txt | wc -l`
(meta 8640); si falta, el mismo bloque de lanzamiento reanuda.

**2026-11-08 00:40 — CODIFICADORES NUEVOS Y GRILLA G2 (el autor viaja 5 días; "démosle más chance a codificadores y lectores, con más
semillas").** Flags `--encoder current|poisson|population` y `--pop-n 5` (config.txt los registra; `current` = histórico bit a bit; render y
evoviz leen las claves nuevas). Poisson: spike forzado (v = 30) con prob. |z|·i_max/100 por ms, RNG resembrado fijo en cada `reset()` →
reproducible (verificado). Poblacional: 5 neuronas por variable, campos gaussianos en [−1, 1], σ 0.5, 5×obs_dim entradas (Hopper 55, Ant 135).
Humo OK en péndulo, Hopper y Ant. **G2 (`neat-snn/scripts_xi_grid2.sh`)**: 3 codificadores × 4 lectores × 9 ganancias (10…160, ×√2) × 4 robots
× 20 semillas = 8640 corridas (las de `current` reutilizan las carpetas G_ del 7 nov; las nuevas en `G_<robot>_<enc>_<lector>_g<g>/`);
~4–4.5 días en xi; Ant partida por ganancias entre GPU (10–40) y batch (57–160). Regla de decisión preregistrada en
`docs/notes/phase1-phenotype-protocol.md` (mejor ganancia por celda → normalizar por robot → promedio de 4 → codificador y lector únicos;
ganancia por robot = la de esa celda; empates < 3 % al mecanismo más simple). Al volver (viernes 13 nov): leer con
`python3 analysis/probe_summary.py runs_cluster/G_<robot>_*` y armar el cuadro; luego recalibración de punto fijo con la configuración elegida.

**2026-11-07 22:00 — RELANZADO LIMPIO DESDE CERO EN xi con `neat-snn/scripts_xi_phase0.sh` (el autor pidió "todo junto, sin mini arreglos").**
Arrays: Ant GPU 1311520 (ganancias 10/20/40, 24 simult.), Ant batch 1311545 (80/160, 10), péndulo 1311546 (12), calibración Hopper 1311547 y
Walker 1311548 (10 c/u), y `neat_CAL_build` 1311549 (afterok de las dos: construye `data/obsnorm/mjhopper_h0.txt` y `mjwalker_h0.txt` y lanza
`G_hopper_*` y `G_walker_*` con 12 simult. c/u). Revisar mañana: `squeue -u $USER -h -o '%j %T' | sort | uniq -c; ls runs_cluster/G_*/*/static/s*/best_genome.txt | wc -l;
grep -E 'variables|sd' logs/CAL_build_*.out`. Los archivos de calibración nacen en xi: subirlos al repo desde allí (`git add data/obsnorm`).
Si `neat_CAL_build` no corrió (alguna calibración falló): `bash scripts_xi_calib.sh build && ROBOTS="hopper walker" bash scripts_xi_grid.sh`.

**2026-11-07 21:40 — OBSERVACIÓN COMPLETA EN LOS 4 ROBOTS (decisión del autor: "nos permite compararnos con los demás").** Hopper y Walker2d
pasan de -P a la observación de la librería: `mjhopper_h0` (11 entradas), `mjwalker_h0` (17); péndulo `mjidp` (9) y `mjant_h0` (27, sin fuerzas de
contacto) ya lo eran. Los resultados -P quedan como variante "velocidades ocultas" (análisis secundario). Calibración v0 de `--obs-norm` para los dos
robots completos con receta uniforme (`scripts_xi_calib.sh`): sonda static SIN normalizar, 10 semillas, 100 gens, ventana 8 ms, ganancia previa
(Hopper 120, Walker 60) → `runs_cluster/CAL_<robot>/`; `build` = volcado de 30 episodios por campeón + suma. Codificador fijado por diseño (corriente
proporcional retenida en la ventana; su parámetro = ganancia, barrida en la grilla); codificación poblacional = trabajo futuro.

**2026-11-07 20:28 — GRILLA COMPLETA LECTOR × GANANCIA LANZADA EN xi (`neat-snn/scripts_xi_grid.sh`; decisión del autor: "la
rigurosidad que necesitamos"; todo lo anterior de xi cancelado: W_*, K persistencia, X_mjidp_w200_5k, reanudables).** NEAT clásico, 10 semillas,
ventana = periodo de control de la librería (Hopper/Walker2d 8 ms `--max-spikes 2`, péndulo/Ant 50 ms `--max-spikes 10`), normalización vigente,
**4 lectores (count, trace τ20, membrane, latency) × 5 ganancias IGUALES en los 4 robots (10, 20, 40, 80, 160)** = 80 celdas, 800 corridas
(`runs_cluster/G_<robot>_<lector>_g<ganancia>/`; péndulo 300 gens, robots 150; `--test-every 50`, examen 100). Primer lanzamiento (Hopper/Walker en -P) cancelado a las 21:40 y relanzado limpio a las 22:00 con observación completa (ver arriba). Decisión: por robot, mejor valor de cada lector sobre sus ganancias; **lector único = mejor promedio normalizado en los 4**;
de paso queda la ganancia por robot. Leer: `python3 analysis/probe_summary.py runs_cluster/G_hopper_*` (pegar desde xi). Sonda previa D_* en mullo
(ganancia actual, 10 semillas; Ant interrumpida en g125): péndulo count 31.0 s > trace τ50 23.8 > membrane 20.5 > latency 1.1; Hopper count 7.2 m >
latency 5.9 > trace τ20 5.9 > τ50 3.7 > membrane 1.7 (quieto); Walker trace τ50 8.2 ≈ count 7.0 > latency 4.4 > membrane 1.6. Grilla frente a
bayesiana: grilla porque el espacio es chico y queremos la superficie completa; Optuna queda para las tasas de operadores (`static_optuna`).

**2026-11-07 — PROTOCOLO DE FASE 0/1 (`docs/notes/phase1-phenotype-protocol.md`).** mullo prestado a un compañero (no lanzar nada allí);
xi por consola del autor. Decisiones: misma ventana y mismos recursos en los 4 robots (si el péndulo no comparte ventana, se descarta);
normalización en todos; ganancia por robot afinada sobre static; orden: ventana → ganancia → normalización de punto fijo (máx. 1 repetición)
→ preregistro → static 40 semillas. Sondas de ventana `runs_cluster/W_*` en xi (static, 10 semillas, 50 y 25 ms robots; péndulo normalizado
g20/40/60 a 50/100 ms): Hopper y Walker pasan a 50 ms; Ant pendiente. Binario de xi recompilado (el viejo no tenía `--obs-norm`).

**2026-11-06 23:15 — PUNTOS DE CONTROL, PRIOR UNIFORME y APP `evoviz` (decisión del autor: "llevar la tesis al siguiente nivel").**
(1) `--checkpoint-every K [--keep-checkpoints]`: guarda TODO el estado (población, especies, innovaciones, RNG, selector AOS,
linaje) en `<out>/checkpoint.txt` y reanuda solo al relanzar el mismo comando (logs truncados y en append). Verificado: corrida
matada en g19 reanudada desde g10 = logs y campeón **bit a bit idénticos**; también con `mwctx`. Los lanzadores ponen
`--checkpoint-every ${CKPT:-50}`. (2) `--prior uniform` (caso 1 del profesor: el AOS parte de 1/n); condiciones nuevas
`mw_rank_lin_uni`, `mwctx3_rank_lin_uni` en ambos lanzadores; `config.txt` registra aos_prior y checkpoint_every.
(3) Fábrica de entornos movida a `src/env_factory.cpp` (`makeEnvironmentByName`); `g_trace` thread_local; `readCheckpointPopulation`.
(4) **`neat-snn/evoviz/`** (README allí): app C++ MuJoCo + GLFW + ImGui + ImPlot que carga una campaña y simula con la red real a
los robots de cualquier generación con punto de control (pistas estilo Isaac Gym, línea de tiempo, carrusel, paneles de fitness /
operadores / red, exportar mp4). Núcleo probado en mullo (`build/evoviz/evoviz_replay` con N y K); la ventana pasa la sintaxis pero
**se compila y estrena en el notebook Ubuntu del autor** (`evoviz/setup_ubuntu.sh`). Las campañas nuevas deben llevar
`--keep-checkpoints` para que evoviz tenga generaciones intermedias.

**2026-11-06 20:40 — DECISIÓN DEL AUTOR: 4 ENTORNOS por complejidad del robot (doble péndulo → Hopper → Walker2d → Ant); fin de
la exploración; fin de semana = AOS** (40 pares × 4 brazos: static, mw_rank_lin, mwctx3_rank_lin, MW con prior uniforme = caso 1 del
profesor, por implementar; antes implementar puntos de control). **mullo se detiene a las 00:00** (`neat-snn/logs/stop_midnight.sh`:
mata sondas, escribe `docs/notes/pause-2026-11-06-night-status.txt`, exporta CSV, `git add -A`); xi lo pausa el autor. **Doble péndulo
normalizado: reservada 40.3 s a g100 (K static 3.1 s, K AOS 3.2 s) → el clásico casi resuelve: régimen de techo**; decidir entorno 1
(sin normalizar / todos normalizados / mjidp_p normalizado). Nota: `docs/notes/pause-2026-11-06-night.md`.

**2026-11-06 18:27 — sonda de doble péndulo NORMALIZADO (pedido del autor; el entorno 1 sin normalizar sigue siendo el fijado).**
Calibración `data/obsnorm/mjidp.txt` con los 40 campeones static de K (30 episodios c/u, eval-seed 4242; reevaluación 4713 vs examen
4488): a ganancia 60, 1 sd de las variables de operación = 3–5 de corriente (umbral ~4; cos θ 0.5–1), salvo la posición del carro (20).
`runs_cluster/O_idp_on_g60/` (tmux `on_idp_g60`): mjidp, static, 20 semillas, 600 gens, mismos flags que K + `--obs-norm`, 4 hebras.
Comparar con K static (examen 24.0 s; reservada g600). Ojo: si el clásico se acerca al techo (K ganancia 80: 40 s), el AOS empató.

**2026-11-06 17:45 — `--obs-norm` confirmado en Hopper y Walker (curva reservada = columna 3 de test.csv, metros).** Hopper-P
normalizado: g20 examen 8.05 m, g40 9.27 m (16/20), g80 9.68 m (7/20), g120 reservada 9.27 m a g200 (la mejor; 18/20 en g300),
g160 8.09 m a g200; sin normalizar 3.18 m de examen → ×2.5–3. Observación completa sin normalizar g120: examen 9.16 m (cv 0.51).
**Walker2d-P normalizado g60 (contra lo predicho): reservada 9.6 m a g100 (N static 2.2 m) y 9.8 m a g200** (16/20; las corridas
lentas son las buenas, sesgo a la baja). Lanzados 17:43 en mullo (cluster libre): `O_walker_p_on_g40/_g80` (cadena cancelada,
arrancan ya) y **Ant normalizado** `O_ant_on_g20/_g40` (10 semillas, 300 gens, 4 hebras, mismos flags que A_ant; ya no hace falta
xi). Ant ronda 1 a g100: g40 w200 19.7 m (máx 35), g60 w200 15.2, g60 w100 11.0 (g200 14.5); M_ant g80 no camina.

**2026-11-06 14:06 — tercer entorno en duda entre Walker2d (bípedo; el autor se quiere dedicar a robótica) y Hopper (monópodo
clásico, ~2× más barato: 2.8–4.6 h vs 7.4 h por corrida). AOS: Walker pierde dos veces (g20 −16 % examen; N g60 −33 %); Hopper nunca se
comparó.** Sonda de Walker2d normalizado lanzada: calibración con los 40 campeones static de N (`data/obsnorm/mjwalker_p_h0.txt`, 30 episodios
c/u; reproduce el examen 8.91 vs 8.84 m; las variables ya están sobre el umbral: 1 sd = 8–13 de corriente a g60, en Hopper eran 1–2 →
se espera menos ganancia que en Hopper). `runs_cluster/O_walker_p_on_g60/` (tmux `on_walker_g60`, mismos flags que N sin `--reeval-top`);
g40 y g80 encadenadas (tmux `on_walker_chain`, arrancan al terminar `on_hopper_g20/40/80`). Comparar con la curva reservada y el examen
de N static. Decisión Walker vs Hopper con esos datos.

**2026-11-06 13:55 — DECISIÓN DEL AUTOR: entorno 2 = Ant (asume el riesgo); entorno 3 propuesto = Hopper-P sin bono con `--obs-norm`
(pendiente de confirmar). `--obs-norm` es la palanca más grande de Hopper**: curva reservada (probe_gen_best/125, 20 semillas) a g200:
sin normalizar g160/g200 2.29 m, observación completa g120 4.74 m, normalizado g20 3.96, g40 6.05 (cv 0.29), **g80 7.51 m (cv 0.21,
mín 4.6, máx 10.4)** → ×3.3; sigue subiendo (g300 7.7 m, n 11). Lanzados 13:52 `O_hopper_p_on_g120`, `_g160` (tmux `on_hopper_g120/160`).
Walker2d N (−33 %) queda como caso de contraste ya pagado. Ojo: en `test.csv` la reservada es la columna 3 (probe_gen_best), no la 2.

**2026-11-06 13:45 — videos de campeones (`neat-snn/render/`, decisión del autor: "quiero ver al robot caminar").** `--trace` ahora
guarda qpos por paso + modelo + dt en los robots (ant, hopper, walker, halfcheetah, swimmer, ip; mjidp sin cambio de formato);
`render/trace_runs.py` (campeón → episodio mediano de 9 nuevos con la config de su `config.txt`) y `render/render_mj.py` (mp4 con MuJoCo
fuera de pantalla en mullo vía EGL de Mesa; modos `lanes` estilo Isaac Gym y `split`); `render/make_videos.sh` = galería de 8 videos
publicada en https://claude.ai/artifact/Dr5kpNYnQeL94DY25iSKpi (Walker 20 semillas, Walker mejor 17.7 m, HalfCheetah 233 m, Ant mullo
12.4 m, Hopper 20 (caen en ~1.5 s), doble péndulo K 10 pares (aguantan 50 s: 3 vs 6), Walker N 10 pares (9.1 vs 4.7 m)). Pendiente:
campeones de Ant del PC (25 m) y re-render tras la ronda de palancas.

**2026-11-06 11:40 — `--obs-norm` implementado y sonda de Hopper lanzada.** Flags: `--dump-obs F` (con `--eval-genome`: por variable
de entrada "n suma suma2", sumables entre campeones) y `--obs-norm F [--obs-norm-k 2]` (z = (x − media)/(k·sd) sobre la observación ya
escalada a mano, antes del recorte y de la ganancia; variables constantes intactas; `config.txt` registra obs_norm). Calibración en
`neat-snn/data/obsnorm/` (`raw/` = un archivo por campeón): Hopper-P h0 = 4 campeones que avanzan 2.8–3.7 m (B g200 s11, M w200 g80 s5/s9/s13);
Ant h0 = 1 campeón (M_ant_g80 s5, 7.5 m; recalibrar con los del PC, que caminan 25 m). Hallazgo: muchas variables usan 2–5 % del rango
(sd 0.024–0.06: con ganancia 60 dan < 4 de corriente, bajo el umbral) y Ant tiene offsets constantes (cuaternión w ≈ 0.96). Smoke Hopper
g40 normalizado: 244 a g14 vs ~130 sin normalizar. **Sonda (mullo, static, 20 semillas, 600 gens, mismos flags que B_hopper)**:
`runs_cluster/O_hopper_p_on_g{20,40,80}/` (tmux `on_hopper_g*`). Ant normalizado → xi (requiere subir el código y los archivos de calibración).

**2026-11-06 09:30 — DECISIONES DEL AUTOR Y RONDA 1 DE PALANCAS.** (1) **Entorno 1 FIJADO: doble péndulo completo (`mjidp`), ventana 200 ms,
ganancia 60** (K: examen +34 %, A12 0.65; el AOS al 66 % del umbral 9100 de la librería). (2) Método nuevo: **primero resolver de manera
decente** cada robot moviendo palancas (no buscar más entornos: lección de dpole), **después** AOS sin estado y con estado (`mwctx3_rank_lin`,
ya en los dos lanzadores); un empate o pérdida del AOS sin estado no descarta el entorno. Uno o dos entornos a la vez: **Ant + Hopper**.
Walker2d-P h0 g60 (9.8 m, decente; AOS sin estado −35 %, A12 0.27, el MW recorta perturb_w a 0.24) y HalfCheetah-P g60 (examen 3357 = 70 % del
umbral 4800) quedan en fila para la fase AOS. Umbrales de Gymnasium: IDP 9100, HalfCheetah 4800, Hopper 3800 y Ant 6000 (con bono),
Swimmer 360, IP 950, Reacher −3.75, Pusher 0, Walker2d ninguno. PC: Ant h0 g60 w200 4 semillas 300 gens = examen 490 (~25 m en 50 s,
cv 0.30, camina); g120 no aprende; mullo g80 no aprende (mediana 2.8): en Ant la ganancia buena es ≤ 60. **Ronda 1 (mullo, static)**:
Ant h0 300 gens 10 semillas × 4 hebras: `A_ant_g40_w200`, `A_ant_g60_w200`, `A_ant_g60_w100` (~9–17 h); Hopper 600 gens 20 semillas:
`B_hopper_p_g160`, `B_hopper_p_g200`, `B_hopper_full_g120` (observación completa de la librería, nunca probada; ~10 h). Siguiente palanca
por implementar: normalización por variable calibrada (`--obs-norm`), sugerida por un compañero; las escalas fijas actuales (ángulos /3,
velocidades /10) dejan las variables de operación casi bajo el umbral de disparo.

**2026-11-05 22:05 — ENFOQUE DEL AUTOR: tesis sólo MuJoCo y centrada en robótica** (robots de Gymnasium que se ven moverse:
Walker2d, Hopper, Ant, HalfCheetah; el doble péndulo es el entorno 1; dm_control = secundario, "veamos cómo le va"). Lanzadas en mullo
sondas static de ventana 200: `M_walker_w200_g60` (Walker2d-P h0, ganancia 60) y `M_hopper_w200_g80` (Hopper-P h0, ganancia 80), 20
semillas, 600 gens (tmux `walker_w200`, `hopper_w200`). xi: `X_K_imax60_w200_1500` (persistencia de K, 40 pares, 1500 gens) y
`H2_hopper_g120`. Pendiente para la tesis (DESPUÉS de fijar los 3 entornos, decisión del autor): videos de campeones (static vs AOS) de los robots: `--trace` sólo llena cartpole y mjidp →
añadir traza de qpos en los entornos de robots y renderizar fuera de pantalla con MuJoCo en el PC (mullo no tiene pantalla).
Blindaje posterior (opcional): Optuna sobre NEAT clásico en el doble péndulo y luego 40 pares contra el AOS con esa configuración.

**2026-11-05 21:40 — CAMPAÑA K CERRADA y CAMPAÑA N LANZADA (aprobada).** K (mjidp completo 200 ms, 40 pares, 600 gens): **ganancia 60
examen 24.0 → 32.1 s (+34 %, mediana 23 → 38 s), A12 0.65, Wilcoxon p 0.011, 26/40; reevaluado +33 %; redes AOS 30/62 vs 46/114 (p < 0.001)**;
reservada +103 % (g300) → +53 % (g600, A12 0.68); ganancia 80 empate (38.7 → 40.1 s, A12 0.58, p 0.47; ≥ 48 s 8 → 14 semillas).
**Pusher = muro** (reservada plana en −36 desde g100, cv 0.03, ganancia 60 peor): sondas matadas a las 21:37 (reanudables). **N**:
`mjwalker_p_h0` ventana 100 ganancia 60, static vs mw_rank_lin, 40 pares, 600 gens, `--reeval-top 10` (tmux `N_walker`,
`runs_cluster/N_walker_p_h0_g60/`, 75 × 2 hebras; config verificada; fin estimado 6 nov 09:00–13:00). Base: sonda static g60 reservada
g600 8.6 m (vs 2.5 m a ganancia 20, donde el AOS perdía).

**2026-11-05 18:10 — Pusher-v5 portado (12/12 idéntico a Gymnasium, Δobs 0) y sondas de mullo con ganancia.** `MjPusherSim` en
`src/mujoco_gym.cpp`, entornos `mjpusher` (19 entradas) / `mjpusher_p` (12; la meta y la z del objeto son constantes y no van a la red),
14 salidas = 7 torques ×2, 100 pasos, quieto ≈ −50…−63; trazas `tests/data/mjpusher_traces.txt` (`validate_mjgym mjpusher`); ~0.5 s/gen.
Sonda static (tmux `pusher_w{50,100}_g{20,60}`, `runs_cluster/P_pusher_w*_g*/`, 20 semillas, 1500 gens, ambos entornos, fin ~21–23 h).
**K cerrando**: ganancia 60 examen 23.6 → 31.7 s (+34 %, A12 0.65, p 0.016, 39 pares); ganancia 80 empate (+3 %, 37 pares).
**Sondas static de ganancia 60 (mullo, `runs_cluster/M_*`)**: Walker2d-P h0 reservada g300 2.1 → 6.2 m (cv 0.67), ball_in_cup-P 139 → 337
(cv 0.71), point_mass hard-P 34 → 86 (g500), mjidp_p 100 ms examen 355 (cv 0.25, poca subida), Ant h0 ganancia 80 (8 semillas, 300 gens,
fin 6 nov). Candidatas a 40 pares con AOS (pendiente de aprobación): Walker2d-P h0 y ball_in_cup-P a ganancia 60.

**2026-11-05 11:00 — Ant-v5 portado y validado (14/14 idéntico a Gymnasium, con fuerzas de contacto)**: `src/mujoco_ant.cpp`,
`src/env_mjant.cpp`, `data/mujoco/ant.xml`, validador `validate_mjant` + `tools_mjant_dump_trace.py` (`tests/data/mjant_traces.txt`). Entornos
`mjant` (27: posiciones + velocidades = `include_cfrc_ext_in_observation=False`), `mjant_p` (13, Ant-P), `mjant_c` (105, por defecto), sufijos
`_h0`, `_fs<k>`, `_rn<k>` (k/100); 16 salidas = 8 torques. **Acción cero aguanta 1000 pasos y cobra ~990 de bono** (atractor de quieto más
fuerte que Walker/Hopper) → usar `_h0`. **Costo: ~115 s/gen** (mjant_h0, ventana 200, i_max 80, 8 hebras en mullo cargado): ~100× mjidp;
600 gens ≈ 19 h por corrida. Se correrá en el PC del autor (Ryzen 7 8700F, WSL) tras medir el tiempo por generación allí.

**2026-11-05 10:00 — xi leído.** (1) **`X_mjidp_w200_5k` (ganancia 20), 40 pares: la brecha CRECE con el presupuesto**: best_fit +13 % (g600) →
+31 % (g1500) → +60 % (g2000) → +80 % (g4000, A12 0.89, 35/38); reservada +12 → +27 → +51 → +64 % (g3500, A12 0.90); static plano en ~450–500
reservado desde g1500; examen provisional 19 pares +23 % (A12 0.68). 24 AOS siguen (16–18 h). (2) **Palancas cerradas (static, 20 semillas,
600 gens)**: **i_max 40 final = 2248 (12 s; mediana 1008, cv 0.98, máx 7774)** — la cifra 1132 era parcial; w600 589 (+31 %), ep8 515 (+15 %),
w400 516, fs3 1185 (en segundos +56 %). (3) **Operador fino: el static lo aprovecha (528 vs 448, +18 %) y el AOS no (549 vs 567)** → con fino
la brecha a g600 cae de +27 % (A12 0.70) a +4 % (A12 0.53): parte de la ventaja del AOS en mjidp 200 ms es suplir un paso de pesos fino que
el portafolio clásico no tiene (n = 20, 600 gens: confirmar). xi batch: 160 de 256 CPUs libres.

**2026-11-05 09:18 — CAMPAÑA K LANZADA (aprobada por el autor)**: `mjidp` completo, ventana 200, `--i-max` 60 y 80, static vs mw_rank_lin,
40 pares, 600 gens, mismos flags que las sondas `imax_w200` + `--reeval-top 10` (tmux `K_imax60`, `K_imax80`; 160 corridas a la vez × 2 hebras;
`runs_cluster/K_imax60_w200/`, `K_imax80_w200/`; config verificada). Fin estimado ~15:00–17:00 (las corridas largas de la sonda: 4.7–6.2 h).
Pregunta: ¿sobrevive la ventaja del AOS con la palanca? 60 = punto de máxima dispersión (cv 0.72), 80 = cerca del techo (40 s de 50).

**2026-11-05 09:15 — NOCHE DE MULLO CERRADA (todo terminado).** (1) **Ganancia de entrada en mjidp completo 200 ms (static, 20 semillas,
600 gens, examen de 100; tope 9350 = 50 s)**: 20 → 2.4 s, 40 → 6.1 s (xi), **60 → 20.9 s (cv 0.72, máx 47 s, mediana 11 s)**, **80 → 39.9 s
(cv 0.37, 5/20 ≥ 9000)**, **120 → 45.1 s (cv 0.17, 6/20 ≥ 9000)**: la ganancia es LA palanca; a 80–120 el clásico casi resuelve (régimen de
techo, donde el AOS empata históricamente); 60 es el punto con más dispersión y margen. Costo: 1.4 / 3.2 / 3.8 h por corrida (2 hebras).
(2) **J reacher hard -P, 40 pares, 1500 gens: EMPATE** (examen +1 %, A12 0.51; reevaluado +7 %, A12 0.62, p 0.04; reservada −10 → +18 → 0 →
+8 %); campeones AOS la mitad (30 vs 63 neuronas, 72 vs 196 conexiones). Contraste: poda sin retorno. (3) **Walker2d-P sin bono, 20 pares,
600 gens: el AOS PIERDE temprano** (reservada −15 % g100 A12 0.23 p 0.01 → −12 % g300 → −6 % g600 n.s.; examen −16 %, A12 0.40) — brecha que
se cierra, redes iguales (57 vs 61). Ganancia 40 duplica al clásico (2.7 → 5.4 m, cv 0.55, máx 13 m). (4) Walker2d-P con bono: atractor de
pie confirmado (948, cv 0.13). (5) Reacher con ganancia 40: peor (337 vs ~377 a g600): la palanca no sirve en reacher.

**2026-11-04 22:03 — barrido de ganancia a 200 ms (autor: "el resultado principal es el de mayor mejora con aporte del AOS; nos quedamos
con 200 ms y exploramos en torno a él")**: `mjidp` completo, ventana 200 (`--max-spikes 40`), NEAT clásico, 20 semillas, 600 gens, mismos flags
que `L_*` de xi, `--i-max` 60 / 80 / 120 (tmux `imax60`, `imax80`, `imax120`, 12 × 2 hebras cada una, `runs_cluster/imax_w200/imax<g>/`).
Referencias en xi: base (20) 448 = 2.4 s, i_max 40 1132 = 6.1 s. Siguiente: mejor ganancia (+ ventana 400/600 si suma) → 40 pares AOS vs static.

**2026-11-04 21:40 — Walker2d-P sin bono ABRE COLA tarde y brazo AOS lanzado** (mullo, tmux `walker_aos`, 20 × 3 hebras,
`runs_cluster/walker_probe/mjwalker_p_h0/mw_rank_lin/`, mismo binario congelado y flags que el static; fin ~04:00): static ganancia 20 curva
reservada 186 → 263 (g300, cv 0.16) → 318 (g600, **cv 0.43**, máx 790), examen 338 (cv 0.49, 17/20); i_max 40 a g300: 409 (+55 %, cv 0.47).
Lectura de 20 pares mañana → si hay brecha, 40 pares (¿ganancia 20 o 40?). J reacher 17 pares a g1500: reservada +6 % (A12 0.55), examen
+7 % (A12 0.54), examen con reevaluación +10 % (A12 0.65, p 0.05): empate o ganancia chica. i_max 40 en reacher: 318–405, cv 0.3–0.44 (base
static J a g600 ≈ 390): sube la dispersión, no la media.

**2026-11-04 18:36 — sondas i_max 40 en mullo** (la palanca de xi aplicada a las candidatas con poca dispersión): `mjwalker_p_h0`
(ventana 100, 20 × 2 hebras, tmux `imax_walker`, `runs_cluster/imax40_walker/`) y `dmc_reacher_hard_p` (protocolo J: ventana 50,
`--reeval-top 10`, 20 × 3 hebras, tmux `imax_reacher`, `runs_cluster/imax40_reacher/`), static, 20 semillas, 600 gens. Comparar contra
`walker_probe/mjwalker_p_h0` y el brazo static de J_reacher a g600 (reservada, cv, examen). Si abre cola (cv ≥ 0.3) → 40 pares con i_max 40.

**2026-11-04 17:30 — xi: PALANCAS leídas (mjidp completo 200 ms, static, 20 semillas, 600 gens; examen de 100).** Base 448 (cv 0.21);
ventana 400 → 516 (+15 %); 600 → 584 (+30 %, 16/20); **fs3 → 1171 (+161 %, cv 0.42, máx 2839)**; **i_max 40 → 1132 (+153 %, cv 0.63,
máx 2941; reservada máx 6006; sólo 11/20 listas y las que faltan son las de episodios largos)**; ep8 y fino recién arrancan. i_max es del
controlador (igual para ambos brazos) y abre cola pesada: el régimen donde el AOS paga. Ojo: fs2 había triplicado a los dos y empatado.
**200 ms a 5000 gens**: 40 pares a g1000: reservada +19 % (A12 0.73), best_fit +25 % (A12 0.70); examen 6 pares +50 % (A12 0.81); el
brazo AOS sigue (32 corriendo, 11 en cola). scipy de xi roto (numpy 2.2 vs scipy viejo): p = nan; usar el script `~/xi_status.py`.

**2026-11-04 15:50 — ball_in_cup DETENIDO** (sin señal: curva reservada +18 % g200 → −2 % → −10 % → −13 % g500, A12 0.42–0.56, 16 pares;
examen de las corridas listas 128 vs 137): se liberan ~128 hebras (50 para un compañero). 5 corridas completas quedan en
`runs_cluster/J_dmc_ballincup_p/`; relanzar = reanudar con el mismo comando. Siguen J_reacher y walker_probe.

**2026-11-04 15:01 — Walker2d-v5 portado (14/14 idéntico a Gymnasium) y sonda lanzada** (`docs/notes/walker-port.md`): `mjwalker_p` (con bono
de la librería) y `mjwalker_p_h0` (sin bono, sólo avance), static, 20 semillas, 600 gens, ventana 100, resembrado, `--test-every 100`
(tmux `walker_probe`, `runs_cluster/walker_probe/`, 40 × 2 hebras, ~3–4 h). Razón: la tarea de Gymnasium más parecida a `mjidp_p`
(equilibrio con caída, velocidades ocultas). Campaña J a las 14:40: reacher +16–21 % en la curva reservada desde g600 (n.s., 15 pares),
ball_in_cup empate; cierre real mañana (corridas de ~5 h, no 2.5).

**2026-11-04 12:40 — operador fino implementado (`--fine-rate r --fine-sigma 0.5`)**: `perturb_w_fine` mueve 1 peso (o 2, prob. 0.5) con σ 0.5;
con r > 0 se añade como 12.º operador (índice 11, al final: los logs antiguos no cambian) con tasa estática r restada a perturb_w; con r = 0 el
portafolio es el clásico de 11 (todo lo anterior intacto); `config.txt` registra fine_rate/fine_sigma. Smoke OK (el MW lo usa: 0.13 a g5).
Lanzador `neat-snn/scripts_xi_fine.sh`: `L_fine_w200` static y mw_rank_lin con fine 0.15, más `L_base_w200/mw_rank_lin` (AOS clásico),
20 semillas, 600 gens, mjidp 200 ms → cuatro brazos (static/AOS × 11/12 operadores).

**2026-11-04 12:00 — sonda de PALANCAS del fenotipo para subir el absoluto (autor: "el objetivo es que la tarea se resuelva mejor").**
Base = mjidp completo, ventana 200 (examen static 549 a g1500 en mullo). Nuevo flag `--i-max` (ganancia de entrada, default 20). Lanzador
`neat-snn/scripts_xi_levers.sh` (xi, partición GPU, sólo CPUs): NEAT clásico, 20 semillas, 600 gens, resembrado + examen + curva reservada;
brazos `L_base_w200`, `L_w400`, `L_w600`, `L_fs3_w200` (decide cada 30 ms), `L_imax40_w200`, `L_ep8_w200` (8 episodios por evaluación).
Criterio: la palanca que suba claramente el examen de NEAT clásico pasa a 40 pares con AOS (la brecha debe sobrevivir). Siguiente palanca
por implementar: operador de pesos fino (1–2 pesos, σ chico) como brazo extra del bandido.

**2026-11-04 11:30 — absolutos de la réplica xi (mjidp_p 100 ms, g5000, examen de 100 episodios; máximo ≈ 9350 = 1000 pasos = 50 s)**:
static media 273 = 29 pasos = 1.5 s (2.9 %), mediana 270, cuartiles 241–292, mejor semilla 444 (2.4 s), mejor episodio 1211 (6.5 s, 13 %);
AOS media 359 = 38 pasos = 1.9 s (3.8 %), mediana 367, cuartiles 303–416, mejor semilla 480 (2.6 s), mejor episodio 1816 (9.7 s, 19 %).
El primer cuartil del AOS (303) supera la mediana estática (270): ganancia pareja, no de cola. Absolutos muy lejos del máximo (fenotipo).

**2026-11-04 10:15 — CAMPAÑA J lanzada (dos candidatas de dm_control a 40 pares; `docs/notes/dmc-port.md`, tabla de la mañana).**
Sondas leídas: cartpole denso plano (empate), cartpole esparso casi muro, point_mass easy satura (lo difícil de hard son las ganancias
ocultas), point_mass hard plano con redes que se duplican (reserva); **reacher hard -P** (curva reservada 272 → 397 → 445, cv 0.35, red
23 → 52) y **ball_in_cup** (92–114 → 180–208, cv 0.70–0.87, máx 575, redes 86–99) pasan el filtro. Sondas restantes matadas (autor: "darle
el cómputo a las candidatas"). Lanzadas: tmux `J_reacher` (`dmc_reacher_hard_p`, 1500 gens) y `J_ballincup` (`dmc_ballincup_catch_p`,
600 gens), static vs mw_rank_lin, 40 pares, `--episodes 4 --reseed --test-episodes 100 --test-every 100 --reeval-top 10 --max-hidden 512
--window 50 --max-spikes 10`, 32 simultáneas × 4 hebras cada una → `runs_cluster/J_dmc_reacher_hard_p/`, `J_dmc_ballincup_p/`. Fin estimado
reacher ~18:00, ball_in_cup ~22:00. Medida primaria: examen (y generalization_reeval.txt); curva: test.csv.

**Cierre 2026-11-03 23:10 (`docs/notes/pause-2026-11-03-night.md`).** Estado: **un entorno establecido** (MuJoCo mjidp_p 100 ms + variante
completa 200 ms), **dos por definir**; dpole_nv cayó en la réplica de xi. ball_in_cup portado y validado (12/12; `dmc_ballincup_catch[_p]`,
10 sub-pasos, 4.8 s/gen a 16 hebras). Corriendo en mullo (carga ~560, autorizada): sondas dm_control cartpole / pointmass hard / reacher hard
(cierre ~02:00), ball_in_cup 600 gens (~04:00), pointmass easy (calibración, ~02:00). xi: X_mjidp_w200_5k y X_mjidp_p_w100_5k (4–5 nov).
Mañana: filtro sobre las sondas (curva reservada, cv, examen, crecimiento) → 40 pares para las que pasen. CSV mullo exportado (3191 corridas).

**2026-11-03 22:35 — Reacher Gymnasium DESCARTADO (muro: sin progreso ni dispersión; `reacher-port.md`)**: ventana 50, 20 semillas, 1500 gens:
mejor-de-gen −6.8 plano desde g300, examen −7.8 (cv 0.07; quieto ≈ −9, resuelto −3.75), redes de 69 neuronas sin ganancia; ventana 100 igual.
Sonda matada 22:30 y **barrido de ventana `mjidp_winup2` cancelado antes de arrancar** (el autor lo deja para otro día; relanzar con el mismo
comando cuando toque). Prioridad: definir los 3 entornos. **Señales tempranas dm_control (g100–200, curva reservada)**: reacher hard 268 → 355
(completo) y 282 → 407 (-P), cv ~0.5, máx 629, progreso sostenido → mejor candidato; point_mass hard 35–48 reservado (cv 0.8–1.0, máx 121),
lento con cola → segundo; cartpole swingup denso -P plano en 381 desde g100 (cv 0.04, redes de 12) → empate predicho; swingup_sparse -P 12–17
reservado (cv 0.83) → casi sin señal. Cierre de las sondas ~02:00 (ahora con los núcleos del Reacher).

**2026-11-03 22:30 — la ventana de mjidp completo NO está en el techo a 200 ms.** Reevaluando campeones AOS de I_mjidp_w200 en 100 episodios
nuevos con otras ventanas (divisor escalado, 200 Hz): s1 100 ms 837 → 200 ms 1012 → 300 ms 1385 → 400 ms 1512 → **600 ms 1579 (+56 %)**;
s25 537 → 691 (300 ms); s12 plano (486 → 414). Con observación completa no hay memoria que diluir y la ventana sigue siendo palanca.
**Barrido encadenado** (tmux `mjidp_winup2`, arranca al cerrar `reacher_probe`): `mjidp` static, ventanas 300 y 600 (divisor 60/120), 20 semillas,
600 gens, resembrado, `--test-every 100`, 16 simultáneas → `runs_cluster/mjidp_w300/`, `mjidp_w600/`. Si 600 sube media y cola → 40 pares a esa
ventana (el +100 % de 200 ms podría crecer). Nota: `phenotype-window.md` debe actualizarse con esto.

**2026-11-03 22:10 — dm_control (DeepMind Control Suite) portado, validado y en sonda (`docs/notes/dmc-port.md`).** Revisadas las tres
ramas (suite 51 tareas, manipulation 25, locomotion); top 3 por el perfil que paga: **cartpole swingup_sparse -P** (balance + escalera larga,
recompensa esparsa), **point_mass hard** (ganancias de actuadores barajadas por episodio: estado oculto por diseño) y **reacher hard** (hermano
esparso del Reacher de Gymnasium). Entornos `dmc_cartpole_{swingup,swingup_sparse,balance,balance_sparse}`, `dmc_pointmass_{easy,hard}`,
`dmc_reacher_{easy,hard}` (+ `_p`), base `DmcSim` con copia de modelo por hilo y paso "legacy" de dm_control; **72/72 episodios idénticos**
(validate_dmc). Sondas estáticas lanzadas 20:00 con 100 hebras cada una (tmux `dmc_cartpole`, `dmc_pointmass`, `dmc_reacher`; 20 semillas,
1500 gens, ventana 50, `--test-every 100`; `runs_cluster/dmc_*/`), cierre ~01:00. Smoke: en point_mass hard y reacher hard el fitness de
4 episodios es "suerte" (train 150–450 vs examen 0–6): sólo vale la curva reservada. Reacher Gymnasium: sonda en curso (tmux `reacher_probe`).

**2026-11-03 21:40 — Reacher-v5 portado y validado bit a bit (`docs/notes/reacher-port.md`)**: entornos `mjreacher` / `mjreacher_p` (sufijos
`_fs<k>`, `_rn<k>`), 12/12 episodios idénticos a Gymnasium; recompensa de la librería = −distancia − |a|² (peso de control 1 en el código de
Gymnasium 1.4), 50 pasos, objetivo nuevo por episodio (no memorizable por construcción). Baratísimo (1500 gens ≈ 10 min). **Sonda estática
lanzada 19:40** (tmux `reacher_probe`): 20 semillas, 1500 gens, resembrado, ventanas 50/100/200, ambos entornos → `runs_cluster/reacher_w*/`;
filtro: progreso + examen + cv ≥ 0.3 + crecimiento de la red clásica → 40 pares. Scripts: `mjreacher*` añadido al case de flags en
`scripts_round4_static.sh` y `scripts_slurm_campaign.sh` (sin eso MJIDP_FLAGS se ignoraba). **Barrido de ventana de InvertedPendulum-P fs8:
ninguna ventana abre cola** (cv 0.12–0.19; 100 ms sigue siendo la mejor): IP-P queda como ganancia modesta, no candidato grande.

**2026-11-03 21:00 — xi: corridas largas LANZADAS y verificadas** (config.txt idéntico al de mullo + flags nuevos): `runs_cluster/X_mjidp_w200_5k/`
(mjidp completo, ventana 200, divisor 40; persistencia del +100 %) y `runs_cluster/X_mjidp_p_w100_5k/` (mjidp_p 100 ms; réplica independiente
del resultado principal), static vs mw_rank_lin, 40 pares, 5000 gens, `--test-every 100 --reeval-top 10`, 32 simultáneas cada una (arrays
1310556 y 1310589, partición batch), fin estimado 1–2 días. Para revisar: pegar la salida del script pareado (`pairs.py` adaptado, sin
pandas) desde xi, como se hizo con I_dpole_reseed5k. **mullo 21:00**: sonda de ventana de InvertedPendulum-P fs8 lanzada (static, 20 semillas,
600 gens, ventanas 50 y 200 ms; tmux `ip_win50`, `ip_win200`; `runs_cluster/ip_fs8_w50/`, `ip_fs8_w200/`; la de 100 ms ya existe en
`I_ip_mjip_p_fs8/`): criterio para 40 pares = cola pesada (cv ≥ 0.3) + examen que acompaña.

**2026-11-03 20:30 — reporte honesto del entrenamiento + flags nuevos.** El "mejor histórico" (best_ever) es un máximo sobre 225 000
evaluaciones de 4 episodios y duplica al examen (mjidp 200 ms: 2375 vs 1096); el **mejor de cada generación** (columna best_fit de gen.csv)
queda a 20–30 % del examen y mantiene las brechas (mjidp_p g1500 338 → 412 +22 % A12 0.76; g5000 367 → 522 +42 % A12 0.83; 200 ms 660 → 1406
+113 % A12 0.87; dpole H 154 → 203 +32 % A12 0.64). La ppt y las figuras usan ahora best_fit. **Flags nuevos (verificados con smoke)**:
`--test-every K --probe-episodes 20` (cada K gens evalúa al mejor de la gen y al best_ever en 20 episodios reservados → `test.csv`: curva de
aprendizaje honesta) y `--reeval-top 10 --reeval-episodes 30` (al final reevalúa a los 10 mejores de la última población + best_ever en 30
episodios nuevos y elige campeón por esa media, Such et al. 2017 → `best_genome_reeval.txt`, `generalization_reeval.txt` con el mismo examen
de 100). `best_genome.txt` y `generalization.txt` no cambian (comparables con todo lo anterior). Lectura: Henderson 2018, Agarwal 2021 (rliable).
Plan acordado: **xi = corridas largas** (persistencia 5000 gens de mjidp 200 ms y réplica de mjidp_p 100 ms, con los flags nuevos);
**mullo = búsqueda de los entornos 2 y 3** (siguiente: barrido de ventana de InvertedPendulum-P fs8; después Reacher-P/Pusher-P).
Paper revisado por pedido de la profesora: TensorNEAT (Wang et al., GECCO 2024; NEAT tensorizado en JAX/Brax, 60–544× vs NEAT-Python,
sólo velocidad, feedforward, sin AOS, interfaz abierta que admite SNN): no cambiar la pila de la tesis; GPU como trabajo futuro o spike acotado.

**2026-11-03 18:40 — CAMPAÑA I CERRADA (`docs/notes/campaign-i-third-env.md`).** (1) `mjidp` completo a 200 ms, 40 pares, 1500 gens:
**+92 % entrenamiento [+43, +158], +100 % examen [+27, +200], A12 0.83 / 0.75, p < 0.0001**, redes AOS −39 % neuronas: el mayor efecto honesto
medido; variante del entorno 2, no cuenta como tercero. (2) **HalfCheetah-P: EMPATE** (−4 % entrenamiento, −1 % examen, A12 0.45 / 0.49; redes
iguales; cv 0.17): locomoción MuJoCo cerrada (Swimmer, Hopper, Cheetah). (3) **xi: dpole_nv resembrado 5000 gens, 40 pares, config idéntica
a H: EMPATE** (g1500 +12 % A12 0.48; g5000 +12 % A12 0.51; examen 132 → 157, +19 % [−12, +62], A12 0.56, p 0.34; redes −55 %, p 0.002).
Los brazos estáticos coinciden entre réplicas (224 vs 225) y el AOS no (302 vs 250): el efecto en dpole_nv es de cola pesada (2–6 semillas
despegan) y 40 semillas no lo fijan; 80 pares juntos ≈ +23 %, A12 ≈ 0.58, **bajo la vara**. **Cuadro vigente: el entorno robusto es
MuJoCo `mjidp_p` a 100 ms (A12 0.73–0.82 a 1500 y 5000 gens, examen +14 → +27 %) y su variante completa a 200 ms; dpole_nv pasa a "cola
pesada, requiere 80–100 semillas"; péndulo simple -P fs8 ganancia modesta (+14 %, A12 0.66); el resto empata.** CSV mullo exportado
(2985 corridas). PPT breve de la reunión: https://claude.ai/artifact/JD6KdeSgRLbCCSCqb6aXkj (actualizar la fila de dpole_nv con las dos réplicas).

**2026-11-03 11:05 — péndulo simple -P fs8, 40 pares: ganancia pequeña pero real, en el borde de la vara.** Examen 39 → 44 (+14 % [+4, +24],
A12 0.66, Wilcoxon p 0.006, MW p 0.014, 23/40); entrenamiento 92 → 103 (+12 %, A12 0.68, p 0.004); MA50 +12 % (A12 0.69, p 0.0009).
En segundos: 6.2 → 7.1 s de 40. Cumple A12 ≥ 0.65 y p < 0.01 (Wilcoxon) pero no "efecto grande". fs7 (+10 %, A12 0.64) y fs8 (+14 %,
A12 0.66) dicen lo mismo: InvertedPendulum-P es un entorno de ganancia modesta y consistente, no un tercero de efecto grande.

**2026-11-03 11:00 — visualizador `neat_viz` (raylib, como el `neurofest-game` del grupo)**: `neat-snn/viz/neat_viz.cpp` + `viz/README.md`;
opción CMake `NEAT_BUILD_VIZ=ON` (raylib 5.5 clonado en `external/raylib`, no versionado; mullo no tiene X11: compilar en el PC). Corre
un episodio nuevo con los campeones static y AOS (mismo entorno y SNN reales) y anima los dos carros lado a lado (paso, fitness,
acción; teclas espacio/R/+/−). Nuevo `--trace` en `--eval-genome` (JSON paso a paso). Genomas campeones versionados en `viz/champions/`
(dpole_nv s37 mediano y s3 mayor brecha; mjidp_p s25 y s29). Sintaxis verificada en mullo; falta compilar con pantalla.

**2026-11-03 10:35 — péndulo simple -P fs7, 40 pares: NO cumple la vara.** Examen 72 → 80 (+10 % [0, +21], A12 0.64, p 0.04–0.05);
entrenamiento +7 % (A12 0.63, p 0.04); brecha chica y plana (+3 → +12). Ganancia marginal, no tercer entorno (el +19 % con 21 pares
regresó a la media). fs8 corriendo (24/80).

**2026-11-03 10:10 — provisionales**: péndulo simple -P fs7, 21 pares: **examen +19 % [+7, +33], A12 0.72, Wilcoxon p 0.007**; entrenamiento
+7 % (A12 0.65). `mjidp` completo a 200 ms, 7 pares: +81 % entrenamiento, +48 % examen (A12 0.80–0.88), redes AOS 34 % más pequeñas (variante
del entorno 3, no cuenta como tercero pero refuerza el mecanismo "mezcla"). Esperar los 40.

**2026-11-03 09:50 — escalera completa del péndulo simple (-P)**: fs5 satura (100 %), fs5+ruido 0.30 90 %, **fs7 57 % y subiendo (cv 0.15)**,
fs8 37 %, fs10 muro (19 %). Punto dulce fs7 (una decisión cada 140 ms). Comparaciones de 40 pares lanzadas para fs7 y fs8 (tmux `ip_cmp`,
`runs_cluster/I_ip_mjip_p_fs7/`, `_fs8/`; 10 min/corrida, ~40 min cada una). Riesgo: dispersión moderada (cv 0.15 < 0.3).

**2026-11-03 09:25 — escalera del péndulo simple, primer peldaño**: fs5 satura (todas en el tope 400), fs10 es muro (37/200, plano; con ruido
0.10, 33). Segundo peldaño lanzado (tmux `ip_ladder2`): fs7, fs8 y fs5 + ruido 0.30. Cheetah va a ~70 gens/h con 80 simultáneas → ~16:30.
xi: nodos `batch` de vuelta (idle); lanzada allí dpole_nv resembrado 5000 gens, 40 pares, 64 simultáneas (`runs_cluster/I_dpole_reseed5k/`).

**2026-11-03 09:00 — plan B del tercer entorno: escalera de dificultad con argumentos de la librería.** Nuevo sufijo `_rn<k>` (reset_noise
k/100) para `mjip`, `mjswimmer`, `mjhalfcheetah` (además de `_fs<k>`). Sonda lanzada (tmux `ip_ladder`, `runs_cluster/ip_ladder/`):
InvertedPendulum-P con `frame_skip` 5, 10 y 10 + ruido 0.10, static, 10 semillas, 600 gens, resembrado (el péndulo simple saturaba con
fs 2; con decisiones cada 100–200 ms y velocidad oculta debería caer en el régimen de dpole_nv). Criterio: progreso lento + cv ≥ 0.3 +
examen que acompaña → 40 pares. Plan C si Cheetah queda corto: Cheetah con `frame_skip` 10 / ruido 0.3 / costo de control 1.0.

**2026-11-03 08:25 — CAMPAÑA I lanzada (`docs/notes/campaign-i-third-env.md`; "búsqueda agresiva del tercero", máquina vacía)**: tres
comparaciones de 40 pares en paralelo, protocolo honesto: HalfCheetah-P 600 gens (tmux `I_cheetah`, ~12 h), `mjidp` completo a 200 ms
1500 gens (`I_mjidp200`, ~5 h), dpole_nv resembrado 5000 gens (`I_dpole5k`, ~3 h; persistencia del entorno 1). 451 núcleos nuestros. **08:35 (autor)**: dpole_nv 5000 resembrado matado (ya verificado a 1500; se repite de noche) y sonda
HalfCheetah matada (redundante): sus hebras a Cheetah, que corre con las **80 a la vez** → fin ~14:30.

**2026-11-03 08:20 — RESULTADOS DE LA NOCHE.** (1) **H dpole_nv resembrado, 40 pares: el AOS GANA en control**: examen en estados nuevos
112 → 146 (+30 % [+7, +58], A12 0.67, MW p 0.010, Wilcoxon 0.023); entrenamiento 224 → 302 (+35 %, A12 0.68, p 0.007); brecha creciente
(+5 → +13 → +18 → +35 % a g300/600/1000/1500); campeones AOS más pequeños (14 vs 25 neuronas). Entorno 1 sobrevive (magnitud menor que
el +61 % memorizado). (2) **Comparación de reacción `fs2` + ventana 50: EMPATE** (4009 vs 4004; examen 1568 vs 1542, A12 0.51): la base
triplica para los dos y la ventaja desaparece; la apuesta "visible en segundos" falla. (3) **Persistencia mjidp_p 100 ms a 5000 gens:
la brecha sigue creciendo: +18 → +24 → +32 → +42 % [+27, +59] (A12 0.82, p < 0.0001); examen +27 % (A12 0.78)**: el entorno 3 es el
resultado más fuerte. (4) **Swimmer satura** (345/360 y 356/360, cv 0.03/0.01): empate seguro, cerrado. (5) **HalfCheetah-P corre**: 3057
de 4800 a g600 (cv 0.16, examen 2784, subiendo), 6 h/corrida; 8/20 listas; candidato a 40 pares. Cuadro vigente: **dos entornos con
ganancia de control verificada (dpole_nv +30 %, MuJoCo mjidp_p +27 % en estados nuevos) + npcp y rp4 como contrastes (aceleración
transitoria)**. Notas: campaign-h-reseeded.md, campaign-g-mjidp-w100.md, phenotype-window.md, mujoco-survey.md.

**Cierre 2026-11-03 01:20** (`docs/notes/pause-2026-11-02-night.md`): xi: F2 cancelada (memorización), lanzada `mjidp_fs2_long` (mjidp_p_fs2
ventana 50, resembrado, 40 pares, 5000 gens). mullo de noche: H dpole_nv, comparación fs2 (1500 gens), Swimmer, HalfCheetah, persistencia.
PPT para la reunión de las 14:00: https://claude.ai/artifact/6ju16PG7ffi5NrtQ9UwNnv (actualizar la diapositiva de rigor con H por la mañana).

**2026-11-03 01:05 — lanzada la comparación de reacción en MuJoCo** (decisión del autor: "un entorno más de control tipo MuJoCo; sondas
y variaciones de configuración"): `mjidp_p_fs2 --window 50 --max-spikes 10`, resembrado, static vs mw_rank_lin, 40 pares, 1500 gens
(tmux `mjidp_fs2cmp`, `runs_cluster/mjidp_p_fs2_w50/`, 20 simultáneas, fin ~03:00). Portando HalfCheetah-P (locomoción sin caída, pariente
de Swimmer) para sonda. Descartados sin sondar: Walker2d/Ant (atractor de pie como Hopper), Reacher/Pusher (recompensa de distancia).

**2026-11-03 01:00 — H npcp FINAL (40 pares): EMPATE en control.** Examen en episodios nuevos 84 vs 86 (A12 0.55, p 0.49); entrenamiento
263 vs 272 (+4 %, n.s.); sólo aceleración temprana (+11 % a g300, A12 0.70, p 0.002) que se cierra a g600. Redes mínimas (11–12 neuronas).
**El +24 % de la Campaña A era eficiencia de memorización sobre 4 episodios fijos: npcp pasa a caso de contraste (tipo rp4).**
dpole_nv H: 49/80, cierre ~01:30.

**2026-11-03 00:30 — H provisional (va rápido: 54/160)**: dpole_nv resembrado, 9 pares: examen static 113 vs AOS 201 (+77 %, A12 0.68, n.s.
aún; AOS con cv 0.64: algunas semillas despegan), entrenamiento 231 vs 417; npcp, 17 pares: examen 81 vs 86 (+7 %, A12 0.67, p 0.06–0.09),
entrenamiento 258 vs 268. Esperar los 40 pares (~03:00).

**2026-11-02 23:58 — CAMPAÑA H LANZADA** ("lanza H" del autor): dpole_nv y npcp resembrados, static vs mw_rank_lin, 40 pares, 1500 gens
(tmux `campH_dpole`, `campH_npcp`; `runs_cluster/H_dpole_reseed/`, `H_npcp_reseed/`; config verificada; 12+12 simultáneas; fin ~03:00).
Uso tras lanzar: 381 núcleos nuestros, carga 382. Hopper-P sin bono (3/20): dos atractores de "salto largo" (130 y ~210), plano desde
g150–300, examen = entrenamiento → empate predicho; locomoción MuJoCo = límite del fenotipo.

**2026-11-02 23:10 — InvertedPendulum descartado y Hopper con bono cerrado** (decisión del autor): `mjip` y `mjip_p` tocan el tope 1000
en las generaciones 44 y 63 (saturan incluso sin velocidades: empate seguro) → sonda matada; Hopper con bono (6/40, atractor "de
pie") matada. Hebras reasignadas: Hopper-P sin bono 20 (todas corriendo), Swimmer 40 (todas corriendo, fin ~03:00), persistencia 23 (todas, fin ~02:30). Uso tras subir: 329 núcleos, carga 416 (el autor pidió usar lo libre).

**2026-11-02 23:05 — `fs2` + ventana 50 ms = mismo rendimiento (7.2 s vs 7.3 s a g600) a 1/7.5 del costo (13 vs 99 min/corrida)**:
receta barata para la comparación de reacción en MuJoCo: `mjidp_p_fs2 --window 50 --max-spikes 10`, 40 pares a 1500 gens ≈ 2 h.
Pendiente de aprobación (como la Campaña H).

**2026-11-02 23:00 (mullo) — TOP 3 de MuJoCo portado, validado bit a bit y sondado** (`docs/notes/mujoco-survey.md`): nuevos entornos
`mjhopper_p_h0` (Hopper-P con `healthy_reward=0`, argumento del constructor: sólo avance, termina al caer), `mjip` / `mjip_p`
(InvertedPendulum-v5) y `mjswimmer` / `mjswimmer_p` (Swimmer-v5), sobre una base genérica `MjGymSim` (`src/mujoco_gym.cpp`,
`env_mjgym.cpp`; validador `validate_mjgym`, trazas en `tests/data/mjip_traces.txt`, `mjswimmer_traces.txt`; 12/12 y 12/12 idénticos;
Hopper 14/14). Sondas static resembradas (20 semillas, 600 gens, ventana 100) lanzadas 23:00: tmux `top3_hopper`, `top3_ip`, `top3_swim`
→ `runs_cluster/top3_hopper_h0/`, `top3_ip/`, `top3_swimmer/` (8 simultáneas cada una). Filtro: progreso sostenido, examen que acompaña,
cv ≥ 0.3, sin atractor trivial. Hopper con bono (sonda anterior): atractor "de pie", descartado.

**2026-11-02 22:05 (mullo) — sondas resembradas cerradas; CAMPAÑA H propuesta, NO lanzada (`docs/notes/campaign-h-reseeded.md`)**:
dpole_nv resembrado static 20 semillas 600 gens: best_ever 169 (cv 0.32), examen 93 (cv 0.18), redes de 15 neuronas, 5 min/corrida;
npcp 221 (cv 0.13), examen 73, redes de 10, 3 min. Rendimiento honesto ≈ 2 s en estados nuevos; sin fitness memorizable la estructura no
paga a 600 gens. Campaña H = rehacer entornos 1 y 2 con protocolo resembrado (4 episodios nuevos/gen + examen de 100), static vs
mw_rank_lin, 40 pares, 1500 gens, techo 512, medida primaria = examen; ~3 h en mullo. Comandos en la nota; pendiente de aprobación del
autor (el lanzamiento automático fue bloqueado por permisos).

**2026-11-02 21:55 (mullo) — HALLAZGO CRÍTICO: las ganancias de dpole_nv y npcp NO generalizan.** Reevaluando los campeones de las
Campañas C y A con `--eval-genome` en 100 episodios/estados nuevos: dpole_nv static 65 vs AOS 67 pasos (A12 0.47; en entrenamiento
272 vs 437); npcp static 59 vs AOS 58 (A12 0.46; en entrenamiento 289 vs 359). Ambos brazos **memorizan** los episodios fijos del
protocolo (1 estado fijo en dpole_nv; 4 episodios fijos en npcp). La única ganancia verificada en estados nuevos es la de MuJoCo
`mjidp_p` a 100 ms con protocolo resembrado (Campaña G: examen +14 %, A12 0.73, p 0.0004). Gruau (fitness de Stanley): sin ganancia.
**Consecuencia**: los entornos 1 y 2 deben rehacerse con protocolo resembrado (`--episodes 4 --reseed --test-episodes 100`), que
es el de la Campaña G; sondas static resembradas lanzadas 21:45–21:55 (`runs_cluster/dpole_reseed/`, `npcp_reseed/`, 20 semillas,
600 gens) para ver si la búsqueda conserva cola pesada con fitness no memorizable; después, comparaciones de 40 pares. Notas:
`campaign-c-long-runs.md`, `campaign-a-npcp-long.md`.

**2026-11-02 20:56 (mullo) — acuerdo con el autor: buscar PALANCAS, no entornos.** Diagnóstico honesto: donde el AOS gana estamos al
4–16 % del tope (4 s de ganancia absoluta); donde nos acercamos al tope (lunar, cartpole, vocp) el AOS empata. Encuadre defendible: ahorro
de cómputo (AOS a 1500 gens ≥ static a 5000: 3.3× menos evaluaciones) + techo del fenotipo identificado. Única palanca conocida que mueve
el techo: reacción (`fs2` triplica: 2.9 → 9.1 s). **Sondas static lanzadas (10 semillas, 600 gens)**: `mjidp_p_fs1` (cada 10 ms;
`runs_cluster/lever_fs1/`), `mjidp_p_fs2` con ventana 50 (`lever_fs2w50/`), dpole_nv con **población 1000** (la de Stanley;
`lever_pop1000/`; nuevo `POP=` en los scripts). tmux `lever_mj`, `lever_dp`. **Fitness de Gruau programada (21:45)**: sufijo `_gruau` (p.ej. `dpole_nv_gruau`): 0.1·t/max + 0.9·0.75/Σ(|x|+|ẋ|+|θ1|+|θ̇1|) de los
últimos 100 pasos; los campeones se comparan en PASOS con `--eval-genome` sobre `dpole_nv`. Sonda lanzada 21:45 (tmux `lever_gruau`,
`runs_cluster/lever_gruau/`): `dpole_nv_gruau` y `dpole_nv` static, 20 semillas, 600 gens. **Población 1000 (21:30): no es palanca**: 380 vs 254 a 600 gens, pero igual que
pop 150 a igual número de evaluaciones (≈ F1 static a g3000–5000: 328–374).

**2026-11-02 19:50 — F1 (xi) TERMINADA, 40 pares**: dpole_nv 5000 gens, tope 10 000, sin techo: brecha +16 % (g600, n.s.) → +38 % (g1500, A12 0.63,
p 0.003) → +50 % (g3000) → **+46 % a g5000 (374 → 545, IC [+21, +77], A12 0.64, Wilcoxon p 0.003, 27/40; semillas > 1000 pasos 1 vs 6)**. F2 npcp 15/80.

**2026-11-02 19:40 (mullo) — resultados de la tarde**: (1) **techo 128 = techo 64** en el brazo AOS (311/437 idénticos; A12 0.51): la hipótesis
"el techo regularizaba" queda **retirada**. La diferencia C vs F1 es que **xi no replica a mullo** (misma semilla, trayectorias distintas
desde g0): son dos realizaciones independientes, y su desacuerdo mide el ruido: IC bootstrap de la brecha a g1500: C +61 % [+23, +108],
F1 +33 % [+15, +55]; reportar siempre con IC (`campaign-f-long10k.md`, `docs/cluster.md`). (2) **size-penalty 0.5: sin ganancia** (vs AOS
sin techo +29 n.s.; opción queda apagada por defecto). (3) **Reacción `mjidp_p_fs2` (decidir cada 20 ms): la estática TRIPLICA** (9.1 s vs
2.9 s de equilibrio; examen 3.1 vs 1.3 s; 15/20 semillas, cv 0.17): el muro de reacción es el techo principal en MuJoCo; `frame_skip`
es argumento del constructor de Gymnasium (configuración de librería). Candidato a 40 pares (99 min/corrida static). (4) Persistencia
MuJoCo 22/80, Hopper 0/40 (gen ~300).

**2026-11-02 17:27 (mullo) — crédito consciente del tamaño programado y sondado**: flag `--size-penalty λ` (resta λ·crecimiento relativo
a los hijos que no suben en el ranking; registrado en config.txt; `docs/notes/aos-decomposition.md`). Sonda: dpole_nv AOS sin techo con
λ 0.5, 40 semillas, 1500 gens (tmux `dpole_sp`, `runs_cluster/dpole_sp05/`, fin ~19:00) → comparar con AOS techo 64 (311/437), 128 (corriendo)
y 512 (222/376) a g600/g1500.

**2026-11-02 17:10 (mullo) — prueba del techo 128 lanzada** (decisión del autor: "cualquier cosa que ayude a la brecha"): dpole_nv
`--max-hidden 128`, mw_rank_lin primero y luego static, 40 semillas, 1500 gens (tmux `dpole_h128`, `runs_cluster/dpole_h128/`, 16
simultáneas, fin ~19:00). Comparar el brazo AOS con techo 64 (C: 311 / 437 a g600 / g1500), 128 y 512 (F1: 222 / 376). Si 128 recupera
la brecha temprana → diseñar crédito consciente del tamaño en el bandido (frente 2).

**2026-11-02 17:05 — F1 (xi) provisional, 39 pares (`docs/notes/campaign-f-long10k.md`)**: dpole_nv 5000 gens, tope 10 000, sin techo:
brecha +8 % (g600) → +33 % (g1500) → +46 % (g3000) → **+49 % (g5000)**, A12 0.65, Wilcoxon p 0.005; semillas > 1000 pasos: 0 vs 5. Sigue
abriéndose, sin asíntota. Pero a presupuesto igual la brecha temprana es menor que en la Campaña C (+58 % a g600 con techo 64 vs +8 %
sin techo): el AOS sin techo crece redes más grandes y arranca más lento. Confirmado en dirección (17:15): campeones AOS a g600 53 neuronas / 186 conexiones sin techo vs 41 / 144 con techo 64 (static igual:
33 / 106 vs 36 / 117); fitness AOS 222 vs 311 (p 0.056). El techo 64 regularizaba al AOS. Propuesta: 40 semillas AOS con `--max-hidden 128`
(1500 gens, barato) y, si recupera la brecha temprana, crédito consciente del tamaño como mejora del AOS.

**2026-11-02 16:50 (mullo) — DESCOMPOSICIÓN COMPLETA (`docs/notes/aos-decomposition.md`)**: control `static_tuned` a 40 semillas en los tres:
dpole_nv **91–104 % adaptación temporal** (tuned 290 ≈ static 275; mw 442, A12 0.68 vs tuned, p 0.008), npcp 70 % mezcla / 30 % temporal,
mjidp_p **100 % mezcla / 0 % temporal** (tuned 680 ≥ mw 646). Frase de tesis: el AOS gana en los tres; en todos encuentra la mezcla de
operadores que el entorno premia sin afinado manual, y en dpole_nv (del todo) y npcp (en parte) explota además cambiarla durante la búsqueda.

**2026-11-02 16:45 (mullo) — control afinado de MuJoCo**: `static_tuned` (política media del MW, casi igual a la estática salvo
add_conn 0.12→0.09 y del_node 0.01→0.023) da 680 a g1500 vs static 522 y **mw 646**: toda la ganancia de `mjidp_p` es "tasas afinadas",
la adaptación temporal no añade (−5 %, n.s.); campeones idénticos (16 neuronas). Decodificación por latencia en MuJoCo: 258 vs 522 →
descartada. Encuadre: el AOS es una forma sin parámetros de hallar la mezcla estática correcta por entorno; la adaptación temporal
suma en dpole_nv (Exp. 3b) y en parte en npcp (30 %), no en MuJoCo. Control afinado de dpole_nv a 40 semillas: terminando.

**2026-11-02 16:10 (mullo) — Hopper-v5 portado y validado bit a bit** (`docs/notes/hopper-port.md`): entornos `mjhopper` (11 entradas) y
`mjhopper_p` (Hopper-P de Ni et al., 5 posiciones), 6 salidas = 3 torques; 9–13 s/gen (episodios largos: quieto aguanta ~150 pasos = 140
de retorno; la SNN a g10 ya 437). **Sonda static resembrada lanzada 16:10** (tmux `hopper`, `runs_cluster/hopper_probe/`, 20 semillas × 2,
600 gens, ventana 100, 8 simultáneas): una noche. Candidatos MuJoCo restantes: InvertedPendulum-P (control fácil), Walker2d-P, Ant-P.

**2026-11-02 15:47 (mullo) — lanzados además**: (c) control **`static_tuned` de dpole_nv** a 40 semillas, 1500 gens (política media MW de la
Campaña C: perturb_w 0.213, reassign 0.146, add_conn 0.168, add_node 0.073, toggle 0.059, flip 0.064, neuron_type 0.066, i_offset 0.084,
tau 0.063, del_conn 0.040, del_node 0.025; `logs/probs_dpole_nv_long.txt`), en `runs_cluster/long/dpole_nv/static_tuned/` (tmux `dpole_tuned`);
(d) sondas static de MuJoCo a 100 ms: decodificación por latencia (`runs_cluster/mjidp_p_w100_lat/`) y reacción `mjidp_p_fs2`
(`runs_cluster/mjidp_p_w100_fs2/`), 20 semillas, 1500 gens (tmux `mjidp_probe2`). Diagnósticos sobre corridas existentes (nota de
Campaña G): ni la política media del MW ni sus excursiones distinguen dónde gana → la descomposición válida es `static_tuned`.
Uso tras lanzar: 231 núcleos nuestros, carga 431.

**2026-11-02 15:45 (mullo) — blindaje del entorno 3 lanzado**: (a) persistencia `mjidp_p` 100 ms a **5000 gens**, 40 pares (tmux `mjidp_5k`,
`runs_cluster/mjidp_p_w100_5k/`, 16 simultáneas); (b) control **`static_tuned`** con la política media del MW de la Campaña G
(perturb_w 0.506, reassign 0.090, add_conn 0.093, add_node 0.044, toggle 0.035, flip 0.034, neuron_type 0.042, i_offset 0.061, tau 0.047,
del_conn 0.025, del_node 0.023; `logs/probs_mjidp_p_w100.txt`), 40 semillas, 1500 gens, misma carpeta `runs_cluster/mjidp_p_w100/` (tmux
`mjidp_tuned`, 12 simultáneas). Nota: en MuJoCo el MW mantiene perturb_w en 0.5 (en dpole/npcp lo recorta a 0.12–0.24) y casi no usa
del_*: la poda de los campeones viene de la selección, no de los operadores de borrado. Ventana 200 ms: `mjidp_p` colapsa (336, cv 0.05):
100 ms es la única ventana con cola. **Frente 2 (mejorar el AOS)**: AOS con estado vuelta 2 (fase de búsqueda), bandido por especie,
diagnóstico con crédito por rango; comparar contra `mw_rank_lin` en los 3 entornos.

**2026-11-02 14:45 (mullo) — CAMPAÑA G TERMINADA (`docs/notes/campaign-g-mjidp-w100.md`)**: `mjidp_p` a 100 ms, 40 pares, 1500 gens:
static 522 vs AOS 646 (+24 %), A12 0.77, MW p < 0.0001, Wilcoxon 0.0003, 31/40; brecha −6 % (g50) → +10 % (g300) → +18 % (g600) → +24 %
(g1500); examen +14 % (A12 0.73); semillas ≥ 600: 7 vs 21. **Cumple la vara: tercer entorno.** Mecanismo: poda (16 vs 48 neuronas).
Export con cortes a 5000 gens añadido (`analysis/export_results.py`). Sigue la sonda de 200 ms (12/40).

**2026-11-02 13:20 (mullo) — MuJoCo a 100 ms**: static resembrado 20 semillas 1500 gens: `mjidp` completo sube 827 → 1002 (máx 1418,
examen 436); `mjidp_p` baja de media (670 → 540) pero **aparece cola pesada** (cv 0.12 → 0.33, rango 386–971). Decisión del autor: lanzar
la **comparación de 40 pares de `mjidp_p` a 100 ms** (tmux `mjidp_w100cmp`, `runs_cluster/mjidp_p_w100/`, static vs mw_rank_lin, 1500 gens,
resembrado, `--window 100 --max-spikes 20 --max-hidden 512`, 20 simultáneas, fin ~16:30). Sigue la sonda de 200 ms (tmux `mjidp_winup`).
Pendiente tras eso: sonda de reacción `mjidp_p_fs1/_fs2`.

**2026-11-02 13:05 (mullo) — barrido de fenotipo en dpole_nv (`docs/notes/phenotype-window.md`)**: ventana 25/100/200 ms no mejora a 50
(177/171/150 vs 197); decodificación: latencia 240 (cv 0.15, redes mínimas), traza 139, membrana 40 vs conteo 197. Comparación con
latencia, 39 pares, 1500 gens: empate hasta g600 y luego +15 % (A12 0.66, p 0.013); la estática sube (301 vs 272) pero el AOS baja (346
vs 437): **conteo + AOS sigue siendo el mejor controlador absoluto**. Nuevo flag `--decode count|trace|membrane|latency` y entornos
`mjidp[_p]_fs<k>` (frame_skip de MuJoCo, ablación de reacción; tope escalado a 50 s), sin lanzar. **Foco del autor: lograr algo en
MuJoCo (robótica)**: plan en fases: (1) entender el muro con ventana 100/200 (corriendo, 20 simultáneas), `_fs1/_fs2`, latencia y
resolución de la acción; (2) sonda resembrada con la mejor configuración → 40 pares si hay cola; (3) Hopper/Walker2d -P.

**2026-11-02 11:12 (mullo) — la ventana mueve el techo (`docs/notes/phenotype-window.md`)**: en MuJoCo resembrado static, 10 ms → 222,
20 ms → 346, 50 ms → 670 (`mjidp_p`); el fitness se duplica con la ventana, y 50 ms nunca se afinó. Corrección: la ventana es tiempo
interno de la SNN por decisión, no tiempo de reacción en el entorno (eso sería `frame_skip`, no implementado). **Barrido hacia arriba
lanzado 11:12**: tmux `mjidp_winup` (100/200 ms, divisor 20/40, resembrado, 1500 gens) y `dpole_win` (dpole_nv static 25/100/200 ms,
600 gens; base 50 ms = 197 pasos). Regla acordada: hiperparámetros del controlador se afinan por entorno sobre la estática; luego
el AOS compite con la misma configuración. Si una ventana sube claramente el techo → relanzar los 40 pares de dpole_nv/npcp con ella.
F1 en xi: 31 pares, +52 %, A12 0.66, Wilcoxon p 0.005; faltan 9 AOS (las lentas, fitness alto).

**2026-11-02 10:50 (mullo) — sonda de ventana**: decisión del autor: la ventana de la SNN es un hiperparámetro por entorno (misma para
static y AOS), no hace falta revalidar los otros entornos. Lanzadas en tmux `mjidp_win` y `mjidp_wins` (16+8 corridas simultáneas):
`mjidp_p` y `mjidp` static, 20 semillas, 1500 gens, resembrado, `--window 10` y `--window 20`, con `--max-spikes` 10 (default) y
escalado (2 y 4: misma escala de 200 Hz) → `runs_cluster/mjidp_win{10,20,10s,20s}/`. Criterio: cola pesada (cv ≳ 0.3) + progreso
sostenido con fitness no memorizable → comparación de 40 pares con esa ventana. Flags existentes: `--window`, `--max-spikes`.

**2026-11-02 10:50 (mullo)**: sonda resembrada de MuJoCo terminada: progreso lento y honesto (examen 285 vs 150 con estado fijo) pero
**sin cola pesada** (cv 0.12 en `mjidp_p`, 0.18 en `mjidp`) → no se hace la comparación de 40 pares; MuJoCo queda como contraste.
Regla afinada (`campaign-e-mjidp.md`): el AOS paga cuando la varianza entre semillas la produce la **búsqueda** (escalera larga de mejoras
parciales no memorizables), no cuando la produce la memorización (estado fijo) ni un muro del fenotipo (MuJoCo cae en 5–11 pasos
frente a decisiones cada 50 ms; con observación completa tampoco pasa de ~90 pasos, el LQR aguanta 1000). Ablación propuesta (variante
propia, sólo de apoyo): `frame_skip` 1 en MuJoCo para ver si al ralentizar el sistema reaparecen la cola y la ganancia.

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
