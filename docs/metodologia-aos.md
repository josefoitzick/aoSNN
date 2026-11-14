# Metodología de los casos base y de la fase 1 (AOS sin estado) — preregistro

Sigue a `docs/metodologia-fenotipo.md` (fase 0, cerrada el 2026-11-13). El controlador está congelado en
`neat-snn/fenotipo_congelado.sh` y no se toca. Cada paso se escribe aquí **antes** de lanzarlo; las desviaciones se anotan al final.

## 1. Estructura (definida por el profesor guía)

Dos casos base; cada AOS se mide contra los dos, partiendo de la distribución del caso:

- **Caso 1:** los 11 operadores con la misma probabilidad, 1/11 (`--selector uniform`).
- **Caso 2:** probabilidades afinadas con Optuna, solo las tasas de los operadores, una búsqueda por robot con el mismo procedimiento.

Las tasas por defecto de NEAT (0.50 / 0.10 / 0.12 / …) quedan como referencia, no como caso. Fase 1 = AOS sin estado; fase 2 = AOS con estado.

Semillas: 201–220 piloto y búsquedas; 221–240 validación de los casos base; 101–140 campaña final. Brazos que se comparan entre sí,
en la misma máquina.

## 2. Paso 0 — Piloto de presupuesto (escrito el 2026-11-13, antes de lanzar)

**Pregunta:** ¿cuántas generaciones usan Optuna y las comparaciones? En la fase 0 fueron 150; las tasas afinadas para un presupuesto
no son las mejores para otro, así que hay que fijarlo antes.

**Diseño:** NEAT clásico (`--selector static`, tasas por defecto), fenotipo congelado, péndulo (`mjidp`) y Hopper (`mjhopper_h0`),
semillas 201–220, 600 generaciones, `--test-every 50` (curva reservada: 20 episodios nuevos al mejor de la generación), en mullo.
Carpetas `runs_cluster/F1_piloto_<robot>/`. Binario `build/neat_snn_F1` (código de la fase 0 + el cambio del simulador que no altera
resultados; md5 en `runs_cluster/F1_PROVENANCE.txt`).

**Regla (fijada antes de mirar):** con la media entre semillas de la curva reservada, se toma el presupuesto más corto G entre
150, 300 y 600 tal que la ganancia entre G y G + 150 sea menor que 5 % en los dos robots (para 600 se usa 450 → 600 como última
ventana: si aún gana ≥ 5 %, se queda en 600 y se anota que no se aplanó). El mismo G para los 4 robots, para Optuna y para todas las
comparaciones de la fase 1.

**Límite conocido:** se decide con los dos robots baratos; Walker2d y Ant heredan el presupuesto sin piloto propio (su curva de la
fase 0 seguía subiendo a 150 generaciones). Se anota como amenaza a la validez.

**Resultado (2026-11-13 21:06; 40/40 corridas, 0 fallos).** Curva reservada, media de 20 semillas:

| generación | 50 | 100 | 150 | 200 | 250 | 300 | 350 | 400 | 450 | 500 | 550 | 600 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| péndulo (s) | 9.0 | 16.5 | 23.5 | 27.0 | 30.0 | 35.8 | 32.5 | 33.6 | 31.8 | 31.9 | 34.1 | 34.4 |
| Hopper (m) | 8.5 | 11.3 | 11.8 | 12.5 | 12.4 | 13.2 | 13.1 | 13.0 | 13.3 | 13.5 | 13.5 | 13.8 |

De 150 a 300: péndulo +52 %, Hopper +12 % (≥ 5 % en ambos → 150 no). De 300 a 450: péndulo −11 %, Hopper +0.3 % (< 5 % en ambos).
**Presupuesto G = 300 generaciones** para los 4 robots, Optuna y todas las comparaciones. Examen a 600 generaciones (sólo registro):
péndulo 35.5 s, Hopper 12.6 m. Costo medido hasta la generación 300 (hebras-hora por corrida, mullo cargado): péndulo 0.8, Hopper 2.9
con 8 hebras (≈ 2.4 con 2); extrapolado Walker2d ≈ 4.5 y Ant ≈ 30.

## 3. Paso 1 — Caso 2: Optuna sobre las tasas de operadores, por robot (escrito el 2026-11-13, antes de lanzar)

**Qué se busca:** sólo las 11 tasas estáticas (`--selector static --probs`). Fenotipo congelado, población, especiación y el resto
de NEAT sin cambios. Una búsqueda por robot con el mismo procedimiento (decisión del autor: es el rival más fuerte para el AOS).

**Procedimiento** (`neat-snn/analysis/optuna_rates.py <robot> --gens G`, G = presupuesto del paso 0):
- Espacio: 11 pesos log-uniformes en [0.01, 1], normalizados a suma 1, con piso 0.005 por operador (ninguno queda apagado).
- Objetivo de una prueba: media entre 3 semillas (201, 202, 203) de la curva reservada final (20 episodios nuevos al mejor de la
  última generación). El examen de 100 episodios no entra en el objetivo.
- Muestreador TPE de Optuna (multivariado, `constant_liar` para pruebas en paralelo), **100 pruebas por robot** (decisión del autor el
  13 nov, antes de lanzar; el borrador decía 150): pruebas 0 y 1 fijas (tasas por defecto y 1/11), 18 al azar, 80 guiadas.
- **Poda** (añadida el 13 nov antes de lanzar): cada 50 generaciones desde la 100 se informa la media reservada de las 3 semillas; desde
  la prueba 21, una prueba se corta si queda en el 25 % inferior de las anteriores en esa misma generación (`PercentilePruner`). Las
  pruebas podadas cuentan dentro de las 100. Riesgo conocido: una configuración de arranque lento puede ser cortada; por eso el umbral
  es el cuartil inferior y no la mediana.
- Las pruebas corren en paralelo, así que la secuencia exacta no es reproducible bit a bit; se guarda el estudio completo
  (`runs_cluster/F1_optuna_<robot>/study.db`) y todas las pruebas (`results/optuna_<robot>.csv`).
- Salida: `data/rates/<robot>_optuna.txt`. Si algún operador termina en el piso se anota; no se amplía el espacio.

**Validación (lo que se reporta como casos base):** por robot, tres brazos con 20 semillas nuevas (221–240), G generaciones, examen
de 100 episodios, todos en mullo: tasas por defecto (referencia), 1/11 (caso 1, `--selector uniform`) y Optuna (caso 2). Reporte:
examen medio, IC por remuestreo, A12 y Wilcoxon pareado entre casos. Si Optuna no supera a las tasas por defecto en la validación,
se reporta así y el caso 2 sigue siendo el de Optuna (es lo que define el profesor); no se repite la búsqueda.

**Máquinas:** la búsqueda de un robot corre entera en una máquina (péndulo, Hopper y Walker2d en mullo; Ant puede ir a xi). La
validación de los 4 robots, en mullo.

**Amenaza conocida:** 3 semillas por prueba con cv 0.15–0.31 entre semillas: el objetivo es ruidoso y Optuna puede elegir una
configuración afortunada. Por eso la tabla de casos base sale de la validación con semillas nuevas, no del valor del estudio.

## 4. Fase 1 — AOS sin estado: candidatos y estado de la implementación (borrador, 2026-11-13; aún no es preregistro)

Marco: revisión de Pei et al. (métodos sin estado / con estado) y marco unificado de Sharma, López-Ibáñez y Kazakov (arXiv 2005.05613),
que afinan cada método con irace antes de compararlos. Aquí: cada método se afina con Optuna con el mismo presupuesto de pruebas que
el caso 2, y queda **una configuración por método para los 4 robots**.

| método | `--selector` | crédito | palancas a afinar | estado |
|---|---|---|---|---|
| Probability Matching | `pm` | mejora hijo − padre (o rango) | ventana, p_min | programado |
| Adaptive Pursuit (Thierens 2005) | `ap` | ídem | ventana, p_min, beta | programado |
| FRRMAB (Li, Fialho, Kwong, Zhang 2014) | `frrmab` | tasa de mejora (FIR, Ec. 6), suma por operador en ventana global, rango con decaimiento (Ec. 7–8) | W (`--aos-window`), C (`--ucb-c`), D (`--decay`); artículo: C = 5, W = 0.5 N, D = 1 | **verificado contra el artículo** (Alg. 1 y 2) |
| AUC-Bandit y F-AUC-Bandit (Fialho, Schoenauer, Sebag 2010) | `aucmab`, `faucmab` | área bajo la curva de rangos con pesos D^r (W − r), normalizada a suma 1; AUC-B ordena por mejora, F-AUC-B por el fitness del hijo que mejoró | W, C, D; artículo: D ∈ {0.5, 1}, C ∈ {0.01, 0.1, 1, 10}, W ∈ {50, 100} | **verificado** (Alg. 1, Ec. 1) |
| DYTS (Sun y Li 2020) | `dyts` | binario: el hijo supera al padre | C (`--ts-cap`); artículo: 100 | **verificado** (Alg. 1–3) |
| RecPM-AOS (Sharma, López-Ibáñez, Kazakov 2018) | `recpm` | fracción de la población que son hijos del operador que superaron al padre, acumulada con peso 0.5 (Ec. 10); calidad de Bellman con P_kj = p_k + p_j (Ec. 9), softmax, PM | gamma (`--recpm-gamma`), p_min; artículo: 0.46 y 0.11 | **verificado**; su esquema ya es generacional (Alg. 1 del artículo), no necesita adaptación |
| MW con rango y linaje (propio) | `mw --credit rank --lineage 3` | rango normalizado + crédito a ancestros | ventana, eta, p_min, profundidad | programado |

Los PDF están en `docs/papers/` (no se versionan si el autor no lo decide: son artículos con derechos).

**Adaptaciones al esquema generacional** (FRRMAB, AUC y DYTS son de estado estable; aquí los 150 hijos de una generación se eligen
antes de evaluar a ninguno): (a) en los bandidos UCB las selecciones de la generación en curso cuentan como jugadas en el término de
exploración; (b) un operador que no se pudo aplicar entra a la ventana como aplicación sin recompensa (en DYTS, fracaso); (c) en FRRMAB
el denominador de FIR tiene piso (1 % del mayor |fitness| visto) porque nuestro fitness puede ser cercano a 0 o negativo y se maximiza.
Se reportan en el paper.

**Punto de partida y casos.** PM, AP y MW parten de una distribución: 1/11 en el caso 1 y las tasas de Optuna en el caso 2
(`--probs` + `--prior`). FRRMAB, F-AUC-MAB y DYTS no tienen distribución inicial por diseño: corren tal como se publicaron y se comparan
contra los dos casos base. (Decisión por tomar con el autor antes del preregistro.)

**Auditoría** (`neat-snn/tests/test_selectors.cpp`, objetivo `test_selectors`): bandido sintético de 11 operadores, 150 hijos por
generación, el mejor operador cambia en la generación 100. Fracción de jugadas del mejor operador al final de cada fase (azar 0.09),
13 nov: pm 0.44/0.47, ap 0.79/0.80, mw 0.50/0.52 (rango 0.46/0.49), ucb 1.00/1.00, dyts 1.00/1.00, frrmab con C = 1 0.78/0.79,
aucmab y faucmab con D = 0.5 0.65/0.93–0.98. **Tres avisos**: (1) frrmab con el C = 5 del artículo queda en 0.14/0.14 (explora casi
todo el tiempo en nuestra escala); (2) faucmab con D = 1 encuentra el mejor pero no sigue el cambio (0.65 → 0.04): D < 1 importa;
(3) **recpm queda en 0.09/0.10, es decir, prácticamente uniforme** con cualquier gamma: la recompensa por operador es una fracción chica
de la población y el softmax casi no distingue; en una corrida real partiendo de las tasas por defecto vuelve a 1/11 en 30 generaciones.
Es el método tal como está publicado; se mantiene como candidato y se reporta así. Los selectores previos dan resultados idénticos bit a
bit tras los cambios (static, uniform, mw_rank_lin) y los nuevos reanudan desde un punto de control con resultado idéntico.

**Correcciones a la auditoría inicial:** (1) el valor por defecto de la ventana no es inconsistente: rige el de `Config` (300), el 50 de
`AosParams` nunca se usa; (2) sigue pendiente decidir si la ventana de PM/AP/MW se mide en generaciones en vez de recompensas por operador
(los operadores raros casi no renuevan su estimación): se haría como opción nueva, sin tocar la receta histórica.

## 5. Fase 1, paso 2 — Prueba de los métodos sin Optuna (escrito el 2026-11-13, antes de lanzar)

**Camino acordado con el autor** (reemplaza el borrador "Optuna para cada método"): (1) casos base; (2) probar todos los métodos con
configuraciones fijas; (3) Optuna sólo para el método que gane; (4) campaña final con semillas 101–140 contra los dos casos.

**Diseño:** tres robots baratos (péndulo, Hopper, Walker2d), fenotipo congelado, 300 generaciones, semillas 201–210, todos los brazos en
mullo, binario `build/neat_snn_F1s`. Todos los AOS parten de 1/11 (caso 1). Carpetas `runs_cluster/F1_metodos_<robot>/<env>/<brazo>/`.
Lanzador `neat-snn/scripts_mullo_f1_metodos.sh`.

**Regla para fijar la configuración de cada método** (sin cómputo): los valores de su artículo si pasan la prueba sintética del §4; si
no, el valor más cercano dentro del rango del artículo que sí pasa. Memoria de 300 aplicaciones (dos generaciones de hijos) en todos.

| brazo | flags | origen |
|---|---|---|
| `uniform` | `--selector uniform` | caso 1 (referencia) |
| `default` | `--selector static` | tasas por defecto (referencia) |
| `pm` | `--selector pm --prior uniform --pmin 0.02` | pasa la prueba sintética |
| `ap` | `--selector ap --prior uniform --pmin 0.02 --beta 0.3` | pasa |
| `mw_rank_lin` | `--selector mw --credit rank --lineage 3 --prior uniform` | receta propia de las campañas anteriores |
| `frrmab_c5` | `--selector frrmab --ucb-c 5 --decay 1` | valores del artículo; en la prueba sintética casi no aprende |
| `frrmab_c1` | `--selector frrmab --ucb-c 1 --decay 1` | ajustado; pasa |
| `aucmab` | `--selector aucmab --ucb-c 0.5 --decay 0.5` | dentro del rango del artículo; pasa |
| `faucmab` | `--selector faucmab --ucb-c 0.5 --decay 0.5` | ídem |
| `dyts` | `--selector dyts --ts-cap 100` | valor del artículo; pasa |
| `recpm` | `--selector recpm --prior uniform --recpm-gamma 0.46 --pmin 0.02` | descuento del artículo (p_min 0.11 era para 4 operadores); queda casi uniforme |

**Medida y elección:** examen de 100 episodios. Puntaje de un brazo = examen medio / examen medio de `uniform` en ese robot, promediado
en los tres robots. Pasa al paso 3 el AOS de mayor puntaje; si el segundo queda a menos de 3 % o sus IC por remuestreo se cruzan, pasan
los dos. Se reportan los 11 brazos, también los que no superan a `uniform`. Con 10 semillas este paso **ordena métodos, no prueba
ganancias**: la afirmación de la tesis sale de la campaña final.

## 6. Corridas largas en xi (exploratorio; escrito el 2026-11-13, antes de lanzar)

**Pregunta:** ¿la brecha entre AOS y tasas fijas se abre tarde (como en las campañas antiguas, 600–1500 generaciones) o a 300 ya se ve
todo? No decide nada del camino de mullo; es análisis de convergencia. **Diseño:** 4 brazos (`uniform`, `default`, `mw_rank_lin`,
`dyts`, con los flags del §5) × péndulo, Hopper, Walker2d × semillas 201–220, **1500 generaciones**, `--test-every 50`, todo en xi
(los 4 brazos en la misma máquina; no se mezclan con mullo). Lanzador `neat-snn/scripts_xi_f1_largas.sh`, carpetas
`runs_cluster/F1_largas_<robot>/`. `mw_rank_lin` y `dyts` se eligieron antes de ver la prueba de métodos (el propio y el que mejor
siguió el cambio en la prueba sintética): si el método que gane el §5 es otro, se añade como quinto brazo. **Lectura:** curva reservada
por brazo cada 50 generaciones y brecha AOS − `uniform` a 300, 600, 1000 y 1500, con IC por remuestreo. Con 20 semillas es descriptivo.
