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
  la prueba 21, una prueba se corta si queda en el 25 % inferior de las anteriores en esa misma generación (`PercentilePruner` con
  percentil 75, que en Optuna significa "se conserva el 75 % superior"; el primer lanzamiento de Ant llevaba 25 por error, lo que habría
  cortado el 75 %: se detectó en la prueba corta del péndulo antes de que la poda actuara, y la búsqueda de Ant se relanzó desde cero a
  los 25 minutos; el estudio descartado quedó en `runs_cluster/_F1_optuna_ant_descartado_poda`). Las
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

**Resultado (2026-11-14 05:48; 330/330 corridas, 0 fallos; `analysis/f1_metodos.py`, datos en `neat-snn/results/f1_metodos_mullo.csv`).**
Examen medio (n 10) y puntaje con IC 95 % por remuestreo de semillas:

| brazo | puntaje | IC 95 % | péndulo (s) | Hopper (m) | Walker (m) |
|---|---|---|---|---|---|
| `recpm` | 1.064 | [0.93, 1.23] | 32.3 | 12.2 | 12.2 |
| `default` | 1.039 | [0.92, 1.20] | 33.8 | 13.0 | 10.5 |
| `frrmab_c1` | 1.030 | [0.92, 1.18] | 31.8 | 13.0 | 10.8 |
| `pm` | 1.021 | [0.91, 1.18] | 31.7 | 13.3 | 10.3 |
| `uniform` | 1.000 | — | 32.7 | 13.3 | 9.5 |
| `mw_rank_lin` | 0.999 | [0.90, 1.15] | 32.4 | 12.2 | 10.3 |
| `frrmab_c5` | 0.937 | [0.81, 1.10] | 29.9 | 12.4 | 9.1 |
| `ap` | 0.934 | [0.81, 1.09] | 31.6 | 11.3 | 9.3 |
| `faucmab` | 0.814 | [0.69, 0.97] | 21.0 | 11.3 | 8.9 |
| `aucmab` | 0.803 | [0.67, 0.96] | 25.4 | 9.7 | 8.5 |
| `dyts` | 0.790 | [0.66, 0.94] | 20.4 | 10.0 | 9.4 |

- **Regla aplicada:** mayor puntaje entre los AOS = `recpm`; segundo = `frrmab_c1`, a 0.033 pero con IC que se cruzan (diferencia por
  réplica [−0.08, +0.14]) → **pasan los dos al paso 3**.
- **Lectura honesta:** ningún AOS tiene el IC entero sobre 1.0: con 10 semillas y 300 generaciones **ninguno se distingue de 1/11**.
  El puntaje de `recpm` viene casi todo de Walker (×1.28; péndulo ×0.99, Hopper ×0.92) y en la prueba sintética `recpm` queda casi
  uniforme: su ventaja puede ser ruido de Walker. Los tres bandidos agresivos (`dyts`, `aucmab`, `faucmab`) sí quedan **bajo** 1/11
  (IC entero bajo 1.0; en el péndulo pierden 22–38 %). `mw_rank_lin` empata con 1/11. La curva reservada da el mismo orden
  (`recpm` 1.08, `default` 1.06, `mw_rank_lin` 1.03, `frrmab_c1` 1.02).
- **Paso 3 lanzado encadenado** (`neat-snn/scripts_mullo_f1_optuna_aos.sh`, tmux `F1_optuna_aos`): Optuna de `recpm` parte al terminar
  los estudios de tasas de péndulo y Hopper, el de `frrmab` al terminar el de Walker (para no pasar el tope de hebras); 60 pruebas, 4 a
  la vez. Binario de la campaña final congelado: `build/neat_snn_F1c` (md5 en `runs_cluster/F1_PROVENANCE.txt`).

**Cambio de plan (autor, 2026-11-14 10:45):** el Optuna de los AOS **se cancela** (la sesión `F1_optuna_aos` se cerró antes de partir;
el §7 queda como diseño, sin ejecutar). Plan para la reunión del martes 17: cerrar los dos casos base, tener la prueba de métodos sin
Optuna **en los dos casos** (§5b) y después explorar a mano las palancas de los AOS que se vean mejor.

## 5b. Prueba de los métodos en el caso 2 (escrito el 2026-11-14, antes de tener las tasas de Optuna)

Igual que el §5 (mismos 9 AOS, misma configuración, 3 robots baratos, semillas 201–210, 300 generaciones, mullo), con dos diferencias:
el punto de partida son **las tasas de Optuna del robot** (`data/rates/<robot>_optuna.txt`) y la referencia es el brazo `optuna` (esas
tasas fijas). `pm`, `ap`, `mw_rank_lin` y `recpm` parten de esa distribución (`--prior static --probs`); `frrmab`, `aucmab`, `faucmab` y
`dyts` sortean con ella su primera generación (verificado: con tasas 0.30/0.10/0.15/… la generación 1 aplica 45/15/23/… de 150).
Binario `build/neat_snn_F1c`. Lanzador `neat-snn/scripts_mullo_f1_metodos2.sh <robot>`: cada robot espera a que termine su Optuna de
tasas y usa las hebras que libera; carpetas `runs_cluster/F1_metodos2_<robot>/<env>/<brazo>/`. Puntaje = examen medio / examen medio de
`optuna`, promediado en los tres robots. Lectura: igual que el §5, **ordena métodos, no prueba ganancias** (10 semillas). Aviso: las
tasas de Optuna se eligieron con las semillas 201–203, que están dentro de las 201–210 de esta prueba, así que el brazo `optuna` parte
con una ventaja de selección pequeña; la comparación limpia queda para la campaña final (semillas 101–140).

## 5c. Exploración de palancas de los AOS, ronda 1, en xi (exploratorio; escrito el 2026-11-14, antes de lanzar)

**Motivo** (uso de operadores en la prueba del §5, `ops.csv`, generaciones 50–300): `recpm` y `frrmab_c5` no adaptan (entropía
normalizada del reparto por generación 0.98–0.99: son 1/11 en la práctica); `mw_rank_lin`, `pm`, `frrmab_c1`, `ap`, `dyts` concentran con
moderación (0.57–0.97), sobre todo en `i_offset` y `add_conn`; `aucmab` y `faucmab` apuestan casi todo a un operador por generación
(0.16–0.17) y pierden ~20 %. Ningún AOS favorece a `perturb_w` (50 % en las tasas por defecto): el crédito "el hijo mejoró al padre"
premia operadores seguros y castiga a los de saltos raros y grandes.

**Palancas:** (1) crédito (qué se premia), (2) agresividad (cuánto se concentra), (3) memoria (ventana).
**Diseño:** cada brazo cambia una sola cosa respecto del §5; caso 1 (desde 1/11), péndulo/Hopper/Walker, semillas 201–210, 300
generaciones, binario `neat_snn_F1s`, todo en xi (se repiten allí las cuatro bases y `uniform` para comparar dentro de la máquina).
Lanzador `neat-snn/scripts_xi_f1_palancas.sh`; carpetas `runs_cluster/F1_palancas_<robot>/`; 19 brazos × 30 = 570 corridas.

| método | brazos (base primero) |
|---|---|
| `mw` | `mw_base` (rank, linaje 3, eta 1, piso 0.05); `mw_eta05`, `mw_eta2`; `mw_pmin02`; `mw_raw` (crédito por mejora cruda); `mw_nolin` (sin linaje) |
| `frrmab` | `frrmab_base` (C 1, W 300); `frrmab_c03`, `frrmab_c3`; `frrmab_w150`, `frrmab_w600` |
| `pm` | `pm_base` (piso 0.02); `pm_pmin005`, `pm_pmin05`; `pm_rank` (crédito por rango) |
| `recpm` | `recpm_base` (gamma 0.46, piso 0.02); `recpm_g08`; `recpm_pmin005` |
| referencia | `uniform` |

**Lectura:** `python3 analysis/f1_metodos.py --prefix F1_palancas --out results/f1_palancas_xi.csv` (puntaje contra `uniform` de xi).
Es exploración con 10 semillas: sirve para elegir qué mover en la ronda 2, no para afirmar ganancias. **Añadido el 14 nov 11:10 (antes de ver datos):** el crédito por valor extremo (premiar el mejor
salto de la ventana en vez del promedio; Fialho et al.) ya existía en el binario (`--extreme`, para pm/ap/mw): entra en esta misma
ronda como dos brazos extra, `mw_ext` (crédito crudo, linaje 3, extremo; se compara con `mw_raw`) y `pm_ext` (se compara con
`pm_base`), 60 corridas más (`TAG=r1c ARMS="mw_ext pm_ext"`). Con crédito por rango el extremo no tiene sentido (el máximo de la
ventana vale casi siempre ~1), por eso va con crédito crudo.

## 6. Corridas largas en xi (exploratorio; escrito el 2026-11-13, antes de lanzar)

**Pregunta:** ¿la brecha entre AOS y tasas fijas se abre tarde (como en las campañas antiguas, 600–1500 generaciones) o a 300 ya se ve
todo? No decide nada del camino de mullo; es análisis de convergencia. **Diseño:** 4 brazos (`uniform`, `default`, `mw_rank_lin`,
`dyts`, con los flags del §5) × péndulo, Hopper, Walker2d × semillas 201–220, **1500 generaciones**, `--test-every 50`, todo en xi
(los 4 brazos en la misma máquina; no se mezclan con mullo). Lanzador `neat-snn/scripts_xi_f1_largas.sh`, carpetas
`runs_cluster/F1_largas_<robot>/`. `mw_rank_lin` y `dyts` se eligieron antes de ver la prueba de métodos (el propio y el que mejor
siguió el cambio en la prueba sintética): si el método que gane el §5 es otro, se añade como quinto brazo. **Lectura:** curva reservada
por brazo cada 50 generaciones y brecha AOS − `uniform` a 300, 600, 1000 y 1500, con IC por remuestreo. Con 20 semillas es descriptivo.

## 7. Fase 1, paso 3 — Optuna del método ganador (escrito el 2026-11-13, antes de ver la prueba de métodos)

**Qué se afina:** sólo los parámetros propios del AOS que pase el §5. NEAT y el fenotipo, congelados. El AOS parte de 1/11.
**Una configuración para todos los robots**: el objetivo de una prueba es la media, entre péndulo, Hopper y Walker2d, de la curva
reservada final (media de las semillas 201–203) dividida por la del brazo `uniform` de la prueba de métodos en ese robot (1.0 = igual
que 1/11). **Ant queda fuera del afinado**: en la campaña final es el robot que mide si la configuración se transfiere.
Script `neat-snn/analysis/optuna_aos.py <método> --gens 300`: **60 pruebas** (los métodos tienen 1–5 parámetros), prueba 0 = la
configuración del §5, TPE multivariado con 12 pruebas iniciales, poda del cuartil inferior desde la prueba 13.

| método | parámetros y rangos |
|---|---|
| `pm` | p_min 0.005–0.08 (log), ventana 50–1500 (log), crédito raw/rank |
| `ap` | los de `pm` + beta 0.05–0.9 |
| `mw` | eta 0.25–4 (log), p_min 0.005–0.08, ventana 50–1500, crédito raw/rank, linaje 0/3 |
| `frrmab` | C 0.05–10 (log), D 0.3–1, W 75–1500 (log) |
| `aucmab`, `faucmab` | C 0.01–10 (log), D 0.3–1, W 75–1500 (log) |
| `dyts` | tope C 20–3000 (log) |
| `recpm` | gamma 0.05–0.95, p_min 0.005–0.08 |

**Validación:** el valor del estudio es optimista (3 semillas, selección sobre ruido). La configuración elegida se mide en la campaña
final (§8, por escribir) con semillas 101–140; si un parámetro termina en el borde del espacio se anota y no se amplía.

**Caso 2 (arranque desde las tasas de Optuna):** `pm`, `ap`, `mw` y `recpm` parten de esa distribución (`--probs`, `--prior static`);
`frrmab`, `aucmab`, `faucmab` y `dyts` no tienen distribución inicial, así que **su primera generación se sortea con las tasas del
caso** y desde la segunda decide el método (programado el 13 nov en `Population::applyOperator`; sin `--probs` el comportamiento es
idéntico bit a bit al del binario `neat_snn_F1s`). El binario de la campaña final se congela con este cambio (`neat_snn_F1c`).

## 8. Plan vigente y regla para elegir el AOS sin estado (acordado con el autor el 2026-11-14, 17:00; escrito antes de abrir la fase 1)

**Nombres de las fases según el autor** (rigen desde aquí; en las secciones anteriores el Optuna de tasas aparece dentro de la
"fase 1"): **fase 0** = fenotipo congelado + los dos casos base en los 4 robots; **fase 1** = AOS sin estado; fase 2 = AOS con estado.

**Orden** (una etapa se cierra antes de abrir la siguiente):

1. Cerrar la fase 0: Optuna de tasas en los 4 robots (§3; mullo).
2. En xi, correr los dos casos — 1/11 fijo y tasas de Optuna fijas — en los 4 robots, con puntos de control
   (`--keep-checkpoints`), semillas 101–140. Estas corridas son la referencia contra la que se medirá todo AOS.
3. Fase 1: explorar AOS sin estado, cuidando que cada método tenga una configuración buena o al menos decente (palancas a
   mano, §5c; sin Optuna de AOS). Las pruebas de §5b y el Optuna del método ganador de §7 quedan detenidos: se retoman, si
   corresponde, dentro de este paso.

**Cómo se mide un AOS** (lo habitual en la literatura: Fialho et al. 2010, Li et al. 2014, Sharma et al. 2019):

- Contra las dos referencias fijas, con el mismo presupuesto (población, generaciones) y las mismas semillas: en el caso 1 el AOS
  parte de 1/11 y se compara con 1/11 fijo; en el caso 2 parte de las tasas de Optuna y se compara con esas tasas fijas.
- Medida primaria: examen (100 episodios nuevos) del campeón, en unidades del robot. Puntaje de un AOS en un caso = media entre
  robots de (examen del AOS / examen de la referencia del caso), con IC 95 % por remuestreo de semillas
  (`analysis/f1_metodos.py`). Secundarias: curva reservada, A12, Wilcoxon pareado, tamaño de la red.
- Implementación correcta, aparte del rendimiento: (a) prueba sintética (`build/test_selectors`: encuentra el mejor brazo y sigue
  el cambio); (b) adaptación real en las corridas (`ops.csv`): las probabilidades no se quedan en 1/11 ni colapsan en un operador.

**Regla de elección** (semillas 201–210; fijada antes de mirar los datos de la fase 1):

- Candidatos: cada método con su mejor configuración entre las exploradas a mano.
- Se descarta el método que no pasa (a) o (b), y el que queda con el IC entero bajo 1 en algún robot en cualquiera de los casos.
- Entre los que quedan, se elige el de mayor promedio del puntaje de los dos casos. Si los IC del primero y el segundo se cruzan,
  pasan los dos a la confirmación.

**Confirmación** (semillas 101–140, 4 robots, misma máquina que las referencias): sólo el elegido (y el segundo, si pasó) contra
los dos casos. Lo que salga ahí es lo que se reporta: ganancia, empate o pérdida, por robot y por caso, junto con el costo de cada
alternativa (el caso 2 costó 100 pruebas × 3 semillas de Optuna por robot; el AOS, ninguna). Con 10 semillas no se distinguen 9
métodos (en el caso 1 ninguno se separó de 1/11): la elección es sólo un filtro y la afirmación sale de la confirmación.

## 9. Sensibilidad a la mezcla de operadores (fase 0, 2026-11-17; escrita antes de lanzar)

**Motivo.** Con la configuración congelada, 1/11 y las tasas afinadas llegan al mismo examen a g1000 en los cuatro robots: la mezcla fija
sólo cambia la velocidad de los primeros ~200 gens. Para una tesis de selección adaptativa de operadores hace falta una configuración en
la que la elección de operadores tenga consecuencias. Se elige con NEAT clásico, antes del caso 2 y de cualquier AOS.

**Diseño** (`scripts_xi_s0_sens.sh`, lectura `analysis/s0_sens.py`): configuraciones base (cruce 0.75, 11 operadores), fino (+ perturb_w_fine
con tasa 0.25 en la mezcla por defecto, σ 0.5), sincruce (cruce 0), fino_sincruce y pob50 (población 50 en vez de 150: menos hijos por generación, un tercio de las
evaluaciones; agregada a pedido del autor); mezclas fijas uniforme (1/n), defecto, pesos y
estructura; péndulo y Hopper; 500 gens; semillas 301–310; examen de 100 episodios.

**Regla.** Se elige la configuración en que la mejor mezcla supera a la uniforme con el IC 95 % entero sobre 1 en los dos robots, con la
mayor razón media. Queda descalificada si su mejor mezcla rinde más de 10 % bajo la mejor mezcla de la configuración base. Si ninguna
configuración cumple, la siguiente palanca es la observación parcial (sin velocidades). Cautela: la mejor de tres mezclas tiene un sesgo
de selección pequeño; la configuración elegida se confirma con el caso 2 rehecho y 20 semillas a 1000 gens.

**Resultado de §9 (2026-11-18, xi 399/400 + mullo cruce05 y pob30): ninguna configuración cumple.** Mejor mezcla / 1/11 (péndulo · Hopper):
base ×1.05 [0.99, 1.11] · ×1.02 [0.88, 1.19]; fino ×1.21 [1.00, 1.52] · ×0.97; sincruce ×2.05 [1.37, 3.83] · ×1.07 (descalificada: −13 %);
fino_sincruce ×2.76 · ×1.14 [1.00, 1.31] (descalificada en Hopper: −24 %); pob50 ×1.14 · ×1.25 (ruidosa; mezcla tamaño, especiación y
presupuesto); cruce05 ×1.08 [1.01, 1.17] · ×0.98; pob30 (péndulo, mismas evaluaciones) ×1.23 [0.89, 1.77], sin Hopper. Lectura: con
observación completa la mezcla sólo protege de caer cuando la búsqueda escasea (1/11 se hunde sin cruce o con población chica), pero
ninguna mezcla pasa el techo de la base (~35 s, ~13.5 m). Por la regla, la siguiente palanca es la observación parcial (§10).

## 10. Observación parcial (fase 0, 2026-11-18; escrita antes de lanzar)

**Motivo.** Evidencia previa (otro controlador, 40 semillas): sin velocidades las tasas fijas sí movieron el resultado (`mjidp_p` tasas
afinadas +30 % sobre las por defecto; `npcp` +17 %, A12 0.67), y con observación completa no (§9). Sin velocidades la red debe estimarlas
con memoria interna, que construyen los operadores estructurales: utilidad distinta entre operadores y mejoras escasas aun con 150 hijos.

**Fenotipo.** El congelado, sin cambios salvo la máscara -P de Ni et al. 2022 (`fenotipo idp_p | hopper_p | walker_p | ant_p`;
entornos `mjidp_p`, `mjhopper_p_h0`, `mjwalker_p_h0`, `mjant_p_h0`). Las variables -P son las PRIMERAS de la observación completa con la
misma escala (5 de 9, 5 de 11, 8 de 17, 13 de 27), así que la calibración es el subconjunto de la v2 (primeras líneas; verificado: el
controlador da exactamente lo mismo con el archivo recortado que con el completo). Ganancia, ventana, codificador, lector, población,
cruce, episodios y examen: los congelados. La red recibe 2 neuronas de entrada por variable (10 / 10 / 16 / 26).

**Paso 1 — piloto en mullo** (`scripts_mullo_p0p.sh`, lectura `analysis/p0p_gain.py`): NEAT clásico con las tasas por defecto (como la
grilla P0), la ganancia congelada y sus dos vecinas de la escalera de la fase 0 (péndulo 20/28/40, Hopper 28/40/57, Walker 40/57/80,
Ant 10/14/20), 150 gens, semillas 1–10, examen de 100. Mide (a) cuánto rinde NEAT clásico sin velocidades frente a la observación
completa (P0v2, mismas semillas y máquina), (b) si la ganancia congelada queda claramente mal. **Regla de ganancia: se mantiene la
congelada salvo que una vecina la supere con el IC 95 % de la razón pareada entero sobre 1** (entonces esa vecina; si cae en el borde
se anota y no se itera). Criterio conservador a propósito: con observación completa las ganancias vecinas no se distinguían (§12 de la
metodología del fenotipo) y el fenotipo no se toca sin evidencia clara. (c) **Calibración: diagnóstico de punto fijo** con los 10
campeones de la ganancia elegida (`scripts_p0_fixedpoint.sh` con `PREFIX=P0P FP=data/obsnorm/fp_p`, `p0_fixedpoint.py --dir
data/obsnorm/fp_p --ref _v2`), **sólo informativo**: la receta de la fase 0 permite una recalibración y ya se usó (v1 → v2) para estos
mismos sensores, así que la v2 recortada queda. Ventaja adicional: la observación completa y la parcial difieren sólo en la máscara.

**Paso 2 — sensibilidad en xi** (`PREFIX=S0P_sens CONFIGS=base scripts_xi_s0_sens.sh`, lectura `s0_sens.py --prefix S0P_sens`): NEAT base,
mezclas uniforme / defecto / pesos / estructura, los 4 robots -P, 500 gens, semillas 301–310. **Regla (la de §9, misma comparación):
la observación parcial se adopta si la mejor mezcla supera a 1/11 con el IC 95 % entero sobre 1 en péndulo-P y en Hopper-P.** Walker-P
y Ant-P se informan con la misma medida; un robot donde la mezcla no importe queda en la tesis como caso de contraste, no se descarta.
Si se adopta: caso 1 (1/11) y caso 2 (Optuna v2: 30 pruebas, 500 gens, 3 semillas nuevas, objetivo examen) en los 4 robots -P, y
confirmación a 1000 gens con semillas 101–120/140. Si no se adopta: se informa y se conversa antes de abrir otra palanca.

**Hallazgo del piloto (2026-11-18, 22:30; antes de lanzar el paso 2): el péndulo sin velocidades es un muro para este controlador.**
Examen (de 50 s), semillas 1–10: v2 recortada a 150 gens ~1.0 s (genoma al azar 0.7 s; las tres ganancias iguales); sin normalizar
~0.8 s; v2 recortada a **1000 gens ~1.1 s, curva reservada plana hasta g850** (`runs_cluster/P0Pdiag_idp_p_*`). Con velocidades, la misma
configuración llega a 14–28 s a 150 gens. La calibración no es la causa (sin ella es peor); el diagnóstico de punto fijo sale enorme
(+286 a +748 % en ángulos) sólo porque un péndulo que cae recorre ángulos que un campeón con velocidades nunca visita. Consecuencia
para la regla del paso 2: con el péndulo-P en el piso, ninguna mezcla puede separarse de 1/11 ahí, así que exigirlo haría fallar la
prueba por construcción. **Pendiente de decisión del autor** (no se cambia la regla sin él): propuesta = decidir con Hopper-P y Walker-P
(los dos baratos que sí aprenden: Hopper-P ~3–4 m de reservada a g50, Walker-P ~8 m de entrenamiento a g26), informar Ant-P, y dejar el
péndulo con observación completa como robot de contraste (la mezcla no importa) y el péndulo-P como muro documentado.

**Resultado del piloto P0P (2026-11-19, 120/120, 0 errores; `analysis/p0p_gain.py`).** Examen, semillas 1–10, ganancia congelada (completa a
la misma ganancia, P0v2, mismas semillas): péndulo-P 1.0 s de 50 (26.8 s); Hopper-P 6.5 m (11.0 m); Walker-P 11.0 m (9.2 m); Ant-P 47.8 m
(47.4 m). Ganancias: péndulo, Hopper y Walker se mantienen (las vecinas iguales o peores); **Ant-P pasa a 20** (57.0 m, ×1.19 [1.04, 1.36],
7/10; en el borde de la escalera: se anota y no se itera). La sensibilidad de Ant-P se corre con ganancia 20.

**Decisión del autor (2026-11-19): la observación parcial se DESCARTA.** Motivo: la tesis debe ser comparable con otros trabajos y la
máscara -P no es una opción de la librería (viene de Ni et al. 2022 y usa las versiones de PyBullet de los robots), así que los números
no se pueden contrastar directamente. Lo corrido (piloto P0P en mullo, sensibilidad S0P parcial en xi, diagnósticos del péndulo-P) queda
como registro, no se reporta como resultado. La fase 0 se cierra con observación completa (Optuna v2 de los 4 robots + confirmación a
1000 gens con 20 semillas). Justificación del `_h0` para comparar: Mania, Guy y Recht 2018 (ARS, arXiv:1803.07055, §4.1, págs. 9–10)
restan el bono de supervivencia durante el entrenamiento en Hopper, Walker2d, Ant y Humanoid por el mismo atractor de «quedarse de pie»
y evalúan con la recompensa estándar; se reporta siempre el retorno estándar de Gymnasium (con bono) y los pasos de simulación consumidos.

## 11. Fase 1 desde cero — búsqueda bruta de AOS sin estado (2026-11-19; escrita al lanzar)

**Decisión del autor:** la fase 1 empieza desde cero (no se usan resultados AOS anteriores); se prueban "todos los AOS sin estado
posibles" en los robots con fase 0 lista; el que dé algo interesante pasa a Optuna y queda uno solo; después, fase 2.
**Diseño** (`scripts_mullo_f1b.sh`, mullo, 1170 corridas, 175 × 2 hebras): fenotipo congelado, observación completa; 37 configuraciones
de 9 métodos (PM, AP, MW con crédito bruto / rango / rango + linaje 3 / extremo y su agresividad; UCB; FRRMAB C 0.3/1 × ventana 150/300;
AUC-MAB y F-AUC-MAB C 0.1/0.5; DYTS C 100/1000; RecPM) + referencias fijas `ref_uniforme` (= caso 1) y `ref_defecto`; todos parten de
1/11 (`--probs`); péndulo, Hopper, Walker; 1000 gens; semillas 501–510 (nuevas). Humo: las 39 corren sin error y cada AOS mueve las tasas
(RecPM casi nada, como en la prueba sintética). **Lectura** `analysis/f1_metodos.py --prefix F1B --ref ref_uniforme`: puntaje = media en
los 3 robots de examen(AOS)/examen(1/11), pareado por semilla, IC 95 % por remuestreo. **Regla:** pasan a confirmación los 3 mejores
puntajes que no queden bajo 1 en ningún robot (estimación puntual); confirmación con 20 semillas nuevas, más Ant y partiendo también del
caso 2 (con sus referencias fijas en la misma máquina); el mejor confirmado pasa a Optuna.

## 12. Escalera de población — segunda condición de la fase 0 (2026-11-20; escrita antes de lanzar)

**Motivo.** Con la configuración estándar (población 150, cruce 0.75) las mezclas fijas razonables quedan en una meseta (§9); el caso 2
sólo se separa en el péndulo (×1.10 [1.05, 1.16], 20 semillas). Hipótesis medible: la mezcla importa más cuando hay menos hijos por
generación (hijos útiles = población × tasa × probabilidad de mejora). Señal previa sin confirmar: péndulo, población 30, ×1.23 [0.89, 1.77].
No reemplaza a la línea principal: es una segunda condición ("recursos limitados") sobre los mismos robots y tareas estándar.

**Diseño** (`scripts_slurm_s0_pob.sh`, cluster SLURM nuevo; lectura `analysis/s0_sens.py --prefix S0POB`): población 150 (10 especies) ·
30 (2 especies) · 20 (2 especies), con las MISMAS 150 000 evaluaciones (1000 / 5000 / 7500 generaciones); mezclas fijas uniforme, defecto,
pesos, estructura; péndulo, Hopper, Walker; observación completa, fenotipo congelado, cruce 0.75, 11 operadores; semillas 601–620;
examen de 100 episodios. 720 corridas. La población 150 se repite en esa máquina para que los tres peldaños compartan máquina y semillas.
Nota: con 2 especies de 10–15 individuos nace de un cruce ~49 % de los hijos (58 % con 150): se informa. *Corregido el 26 dic 2026: con 150 redes también es cerca de la mitad, 47 a 50 %; el 58 era de las primeras generaciones.*

**Regla.** En cada población, la mezcla "importa" si la mejor mezcla supera a 1/11 con el IC 95 % de la razón pareada entero sobre 1 en
los tres robots. Resultado a favor de la hipótesis: la razón mejor/1/11 crece al bajar la población. Si alguna población chica cumple,
se adopta como segunda condición: caso 1 = su brazo uniforme (ya corrido), caso 2 = Optuna v2 en esa población, y los AOS de la fase 1
se miden también ahí. Si ninguna cumple, se informa como evidencia de que la mezcla no importa en NEAT con cruce y no se abre otra palanca
sin conversarlo. Ant sólo si hay efecto en los otros tres. Cautela: la mejor de tres mezclas tiene sesgo de selección; por eso el IC y
la confirmación con Optuna.

## 13. Partida mala — ¿el AOS se recupera de una mezcla mala? (fase 1, exploración; 2026-11-20; escrita antes de lanzar)

**Pregunta.** Con mezclas razonables NEAT clásico empata (§9) y ningún AOS se separa de 1/11 (§11, parcial). Pero las mezclas malas
sí cuestan (Optuna v1 de tasas, g300: la peor del péndulo da 14 veces menos que la mejor). ¿Un AOS sin estado que parte de una mezcla
mala recupera el nivel de 1/11?

**Diseño** (`neat-snn/scripts_mullo_f1r.sh`, mullo, tmux `F1R`). Fenotipo congelado, población 150, cruce 0.75, 1000 generaciones,
péndulo, Hopper y Walker, semillas 501–510 (las de F1B, misma máquina: `ref_uniforme` de F1B queda pareada). Dos mezclas del Optuna v1,
las mismas en los tres robots, elegidas antes de correr nada con AOS:
- `mala6` (prueba 6): mala en los tres robots (a g300 contra 1/11: péndulo ×0.42, Hopper ×0.78, Walker ×0.67).
- `mala7` (prueba 7): la peor del péndulo (×0.12) y normal en Hopper y Walker (×1.05, ×1.13).
Cada mezcla corre fija y con 5 AOS partiendo de ella: `pm_ranklin_p02`, `pm_ext_p02`, `ap_ranklin_b08`, `mw_ranklin_e1`, `mw_rank_e2`
(mismos flags que en F1B). 2 × 6 × 3 × 10 = 360 corridas. Los bandidos (frrmab, aucmab, dyts) no tienen mezcla inicial: su brazo de
F1B ya es su resultado «desde cualquier partida» (verificado en el humo: frrmab ignora `--probs`).

**Medidas** (examen de 100 episodios nuevos, pareado por semilla, IC 95 % por remuestreo):
- recuperación = AOS desde la mezcla / la misma mezcla fija;
- nivel = AOS desde la mezcla / `ref_uniforme` de F1B.

**Regla.** Un AOS «se recupera» en una celda (mezcla × robot) si la recuperación tiene el IC entero sobre 1 **y** el nivel no queda
con el IC entero bajo 1. Sólo cuentan las celdas donde la mezcla fija resulta mala a g1000 (fija / `ref_uniforme` con IC entero bajo 1);
las demás se informan como control. Si la mezcla fija ya no es mala a g1000 en ningún robot, el resultado es que el presupuesto largo
borra también las mezclas malas, y se reporta así.

**Advertencias anotadas antes de lanzar.** Las mezclas se midieron a g300 con 3 semillas: a g1000 pueden haberse acercado (el caso 1
alcanzó al caso 2). En Hopper la brecha disponible es chica (peor prueba ×0.71 de la mediana). El efecto se mide contra la mezcla mala,
no contra 1/11: la afirmación posible es robustez a la elección de tasas, no mejora sobre NEAT bien configurado.

## 14. Fase 1 con población 20 — búsqueda bruta de AOS en la condición de recursos limitados (2026-11-21; escrita antes de lanzar)

**Motivo.** Con población 150 ni las mezclas fijas (§9, §12) ni los 37 AOS (§11: mejor 1.035 [0.967, 1.114]) se separan de 1/11. El
parcial de la escalera de ranokau (§12, 276/720, n 4–10 por celda) muestra que con población chica la mezcla sí importa: mejor / peor
mezcla en el péndulo ×1.06 (pob 150) → ×1.38 (pob 30) → ×2.66 (pob 20); con población 20, 1/11 da 18.1 s de 50 y «pesos» 37.5 s
(×1.86 [1.22, 3.73]); en Hopper 1/11 es de las mejores y «estructura» da ×0.65. Decisión del autor: una sola población chica (20) y
todos los AOS sin estado.

**Diseño** (`neat-snn/scripts_mullo_f1p20.sh`, mullo, tmux `F1P20`). Idéntico a F1B salvo la población: 20 individuos, 2 especies,
7500 generaciones (150 000 evaluaciones, como 150 × 1000), fenotipo congelado, cruce 0.75, péndulo, Hopper y Walker. Los 37 AOS de F1B
con sus mismos flags (el lanzador los lee de `scripts_mullo_f1b.sh`), todos desde 1/11, semillas 701–710. Referencias fijas en la misma
máquina: 1/11, defecto, pesos y estructura (las de ranokau), semillas 701–720, primero en la cola. 1350 corridas.

**Punto de control (premisa).** Cuando las referencias del péndulo tengan 10 semillas: si `ref_pesos` / `ref_uniforme` (examen, pareado,
IC 95 % por remuestreo) tiene el IC entero sobre 1, la campaña sigue; si no, se avisa al autor antes de seguir gastando cómputo.

**Medidas y regla.** Examen de 100 episodios nuevos. Por robot: nivel = AOS / `ref_uniforme` y alcance = AOS / mejor referencia fija de
ese robot. Un AOS «aporta» en un robot si su nivel tiene el IC entero sobre 1. Pasan a confirmación (20 semillas nuevas, más Ant) los
AOS que aportan en al menos un robot sin quedar con el IC entero bajo 1 en ninguno; si son más de 3, los 3 de mayor puntaje medio. Si
ninguno aporta, el resultado es que estos AOS no aprovechan el espacio aunque exista, y se reporta así.

**Advertencias anotadas antes de lanzar.** La premisa viene de un parcial sesgado a la baja (faltan las corridas lentas). Las ventanas de
los AOS se miden en créditos, así que en evaluaciones equivalen a las de población 150; lo que cambia es que el crédito por rango compara
contra 20 individuos. Con 37 brazos y 10 semillas habrá ganadores por azar: nada se afirma sin la confirmación.

## 15. Camino 2: caso 2 medido y Ant con población 20 (2026-11-23; escrita antes de lanzar)

**Qué faltaba.** Con población 20 el caso 2 sólo existía como el valor de Optuna (3 semillas, 3750 generaciones, máximo de 30 pruebas).
Igual que en el camino 1, se mide la mezcla elegida con semillas que Optuna no vio y a presupuesto completo.

**(a) Caso 2 medido** (`scripts_mullo_f1p20_extra.sh`, tmux `F1P20_caso2`): mezcla de Optuna fija (`--selector static --probs`),
población 20, 2 especies, 7500 generaciones, semillas 701–720, brazo `ref_optuna20` en las carpetas de F1P20. Péndulo: prueba 25
(tasas con 3 decimales tal como las imprime el registro de xi: 0.022, 0.014, 0.233, 0.012, 0.064, 0.213, 0.010, 0.090, 0.248, 0.078,
0.016; el archivo exacto está en xi, la diferencia es < 0.0005 por tasa). Hopper: prueba 4. Walker no se corre: la mejor de sus 30
pruebas fue 1/11, o sea caso 2 = caso 1. Medida: `ref_optuna20` / `ref_uniforme`, examen, pareado por semilla, IC 95 % por remuestreo.
Regla: el caso 2 se separa del caso 1 si el IC queda entero sobre 1.

**(b) Ant con población 20** (decisión del autor: saber si 1/11 también es la mezcla buena en un cuarto robot; tmux `F1P20_ant`): las
4 mezclas fijas (1/11, pesos, defecto, estructura) y `mw_ranklin_e2` y `mw_raw_e1` desde 1/11, semillas 701–710, 4 hebras por corrida,
60 corridas. Se lee igual que los otros robots. Sin Optuna de Ant por ahora (se decide al ver si las mezclas se separan).

**Advertencias.** Los dos AOS de Ant se eligieron mirando péndulo, Hopper y Walker: en Ant son una prueba limpia, pero con 10 semillas.
El caso 2 de Hopper viene de un ×1.08 con 3 semillas: lo esperable es un empate.

## 16. ¿Por qué 1/11 falla en el péndulo y no en Hopper ni Walker? Pruebas de una variable (2026-11-23; escrita antes de lanzar)

**Hecho medido (§14, `analysis/f1p20_porque.py`).** Con población 20 y 7500 generaciones, en el péndulo con 1/11 la red crece de 26 a
346 neuronas y el examen queda en 13.8 s de 50 (con «pesos»: 22 neuronas, 36.0 s). En Hopper y Walker con 1/11 la red se queda en 33 y
61 neuronas y 1/11 es la mejor mezcla. Los tres terminan el episodio al caer, así que eso no los distingue. La causa no se conoce.

**Pruebas** (`scripts_mullo_h20.sh`, tmux `H20`, hebras sobrantes de mullo; población 20, 2 especies, 7500 generaciones, semillas
701–710; cada una cambia una sola cosa respecto de F1P20; referencias = las de F1P20, mismas semillas y máquina). Se mide el examen y
las neuronas medias de la población al final.

| prueba | qué cambia | hipótesis | predicción si es cierta | predicción si es falsa |
|---|---|---|---|---|
| A tope | péndulo, 1/11 y defecto con `--max-hidden 16` | la red inflada es la CAUSA de la caída, no un síntoma | 1/11 con tope sube claramente sobre 13.8 s (hacia los 36 s de «pesos») | sigue cerca de 13.8 s |
| C ventana | Hopper sin bono con ventana 50 ms y 10 spikes (la del péndulo), 1/11 y pesos | la diferencia viene de la ventana del controlador | con 50 ms la red de 1/11 se infla (> 150 neuronas) y 1/11 queda bajo «pesos» | 1/11 sigue chica y no queda bajo «pesos» |
| B bono | Hopper y Walker con la recompensa por defecto de la librería (bono por seguir sano), 4 mezclas | la diferencia viene de lo que se premia (tiempo en pie contra distancia) | con bono 1/11 se infla y otra mezcla la supera con IC entero sobre 1 | 1/11 sigue arriba y chica |

**Regla.** Una hipótesis se da por apoyada sólo si se cumple su predicción con el IC de la razón pareada entero al lado que
corresponde; con 10 semillas, un resultado intermedio se informa como no concluyente. Las tres pueden ser falsas a la vez.

**Advertencias.** En C, la ganancia y la calibración de Hopper se eligieron con ventana de 8 ms: el nivel absoluto puede caer; se
compara 1/11 contra «pesos» dentro de la misma ventana. En B, el examen queda en unidades con bono (no comparables con F1P20): se
comparan mezclas dentro de la prueba. El tope de A limita neuronas, no conexiones.

### 16.1 Resultado de A y prueba D (2026-11-23 noche; D escrita antes de lanzar)

**A (tope), 10 semillas: la hipótesis NO se cumple para 1/11.** Péndulo, 1/11 con `--max-hidden 16`: 16.6 s con 31 neuronas, contra
14.1 s y 355 neuronas sin tope (×1.23 [0.90, 1.89]) y muy lejos de «pesos» (×0.47 [0.27, 0.67]). Limitar el tamaño no arregla a 1/11:
la red inflada es un síntoma, no la causa. En cambio «defecto» con tope sube de 24.7 a 31.5 s (×1.21 [0.96, 1.76]) y queda cerca de
«pesos» (×0.90 [0.80, 1.03]): ahí el tamaño sí pesa. (El tope limita neuronas, no conexiones.)

**Pista.** Las tres mezclas que funcionan en el péndulo tienen en común tasas bajas de los operadores que tocan neuronas: add_node /
neuron_type / del_node = 0.012 / 0.010 / 0.016 en la de Optuna (38.3 s, casi sin perturb_w: 0.022) y 0.02 / 0.02 / 0.02 en «pesos»
(36.0 s); 1/11 las tiene en 0.09 cada una y «defecto» en 0.05 / 0.05 / 0.01.

**D (nodos)**: péndulo, población 20, 7500 generaciones, semillas 701–710, 1/11 con esos operadores apagados (las demás tasas iguales
entre sí): `sin_tipo` (neuron_type 0), `sin_delnodo`, `sin_addnodo`, `sin_nodos` (los tres en 0). Predicción si la hipótesis «lo que
rompe a 1/11 es el recambio de neuronas» es cierta: `sin_nodos` sube con el IC de la razón contra 1/11 entero sobre 1 y se acerca a
«pesos»; las tres individuales dicen cuál operador pesa más. Si es falsa: `sin_nodos` sigue cerca de 14 s.

### 16.2 Prueba E, el espejo de C (2026-11-23 noche; escrita antes de lanzar)

C parcial (18/20): Hopper con ventana de 50 ms → la red de 1/11 se infla (126 neuronas contra 33 a 8 ms) y 1/11 / pesos = ×0.90
[0.59, 1.19], no concluyente. **E (ventana8)**: péndulo con ventana de 8 ms y 2 spikes (la de Hopper), 1/11 y pesos, población 20,
7500 generaciones, semillas 701–710. Predicción si la ventana es la causa: con 8 ms la red de 1/11 no se infla y 1/11 no queda bajo
«pesos» (IC de 1/11 / pesos que incluye o supera 1). Si es falsa: 1/11 sigue muy bajo «pesos», como a 50 ms (×0.39). Advertencia: el
péndulo se congeló con 50 ms; a 8 ms el nivel puede caer para las dos mezclas y la prueba quedaría sin lectura (se informa así).

### 16.3 Resultados de las pruebas de una variable (2026-11-24 11:40, `neat-snn/analysis/h20_lectura.py`; 10 semillas por celda)

| prueba | resultado | lectura |
|---|---|---|
| A tope (péndulo, ≤ 16 ocultas) | 1/11 16.6 s (×1.23 [0.90, 1.89] vs sin tope; ×0.47 vs pesos) | no se cumple: limitar el tamaño no arregla a 1/11 |
| C ventana (Hopper a 50 ms) | 1/11 se infla (118 neuronas) pero 1/11 / pesos ×0.92 [0.66, 1.16] | no concluyente: 1/11 no cae bajo pesos |
| B bono (Hopper, Walker con bono) | 1/11 sigue arriba; defecto ×0.78 [0.61, 0.98] y ×0.69 [0.53, 0.91] | no se cumple: con premio de «seguir en pie» 1/11 no falla |
| **D nodos (péndulo)** | **sin add_node: 34.1 s, ×2.52 [1.61, 4.94] vs 1/11, ×0.97 [0.86, 1.12] vs pesos; sin los tres: 36.4 s, ×2.69 [1.71, 5.30]**; sin neuron_type ×1.53 [0.89, 2.99]; sin del_node 4/10 | **se cumple: lo que rompe a 1/11 en el péndulo es add_node** |
| E ventana 8 ms (péndulo) | 0.7 y 0.8 s de 50 con las dos mezclas | sin lectura: a 8 ms el péndulo no aprende (advertido) |
| Ant población 20 (ventana 50 ms) | 1/11 63.4 m, pesos ×0.90 [0.74, 1.11] (defecto y estructura pendientes) | con la ventana del péndulo, 1/11 no falla: la ventana no es la causa |

*Agregado el 25 dic 2026, 23:21:* «sin del_node» terminó sus 10 corridas y no se había anotado: 25.0 s [18.5, 30.6] contra 13.5 de la uniforme en las
mismas semillas, ×1.85 [1.11, 3.67]. Sacar «borrar neurona» también mejora, aunque menos que sacar «agregar neurona» (34.1 s). O sea, agregar
neuronas no es lo único que daña a la uniforme en el péndulo.

**Neuronas ocultas de los campeones (mediana, población 20):** péndulo con pesos 2, con Optuna 1, sin add_node 0; péndulo con 1/11
6 (media 93); Hopper 2, Walker 8, Ant 26 (con 1/11). **El péndulo se resuelve con una red casi sin neuronas ocultas y las ocultas lo
dañan (con tope de 16 la mediana es 9 y sigue fallando); los robots las usan, más cuanto más complejo el robot.** Por eso 1/11, que da
9 % de los hijos a add_node, falla sólo en el péndulo: no es la tarea de equilibrio ni la ventana ni el premio, sino que el péndulo no
necesita estructura oculta y cada neurona agregada le estorba. Con población 150 y 1000 generaciones el daño no alcanza a acumularse.

## 17. Cierre de la fase 1 en péndulo, Hopper y Walker: confirmación del AOS y caso 3 (2026-11-24 noche; escrita antes de lanzar)

Plan del autor tras la reunión del 24: llenar la tabla camino × caso × fase con péndulo, Hopper y Walker (Ant al final de la tesis), sin
análisis nuevos. Un solo AOS, `mw_ranklin_e2` (elegido en F1P20 entre 37), con exactamente los flags de su búsqueda. Lanzador único
`neat-snn/scripts_f1_cierre.sh` (`CAMINO=1|2`, `TANDA=conf|caso3`, `RUN=parallel|slurm`); lector `neat-snn/analysis/caso3_lectura.py`.

**Caso 3 = mezcla aleatoria** (propuesta del profesor en lugar de una mezcla mala elegida): 5 mezclas sorteadas una sola vez, uniformes
sobre el simplex (Dirichlet(1,…,1)), piso 0.005 por operador, semilla 20261125 (`analysis/mezclas_aleatorias.py`,
`data/rates/aleatoria_{1..5}.txt`); las mismas en los 3 robots y los 2 caminos. Cada mezcla corre fija y con el AOS partiendo de ella.
Representa a quien configura NEAT sin saber nada; nadie eligió una mezcla mala a propósito. Nota: el AOS aplica su piso de 2.5 % desde
la generación 0, así que parte de la mezcla con los operadores menores a 2.5 % subidos a ese piso (igual que en §13).

| tanda | camino 1 (pob 150 × 1000) | camino 2 (pob 20 × 7500) |
|---|---|---|
| conf: AOS desde 1/11, semillas nuevas | 101–120 en `F0_casos_<robot>/<env>/mw_ranklin_e2`, pareado con caso1 y caso2v2 (xi) → **corre en xi** | 711–720 en `F1P20_<robot>/<env>/mw_ranklin_e2`, **en xi junto con ref_uniforme y ref_optuna20 en esas semillas** (decisión del autor: todo en xi), pareado dentro de xi |
| caso3: 5 mezclas × (fija, AOS) | semillas 101–110, `C3P150_<robot>/…/alea<k>__{fija,aos}` | semillas 701–710, `C3P20_<robot>/…` |
| corridas | 60 + 300 | 30 + 50 casos + 300 |

La confirmación corre en la misma máquina que sus casos (xi no replica a mullo semilla a semilla). En el caso 3 los dos brazos de una
mezcla van siempre juntos en la misma máquina; el nivel contra los casos 1 y 2 es una razón de medias (orientativa si son máquinas distintas).

**Reglas (examen de 100 episodios nuevos, IC 95 % por remuestreo de pares):**
1. Confirmación: se confirma lo de F1P20 / F1B si la razón AOS / caso 1 de las semillas nuevas cae dentro del IC de la búsqueda (camino 2:
   péndulo ×2.71 [1.75, 5.11], Hopper ×1.07, Walker ×0.97; camino 1: ningún AOS se separaba de 1/11). Se reporta la confirmación, no la búsqueda.
2. Caso 3: **el AOS rescata una mezcla aleatoria si AOS / fija, sobre los 50 pares mezcla-semilla de un robot, tiene el IC entero sobre 1.**
   Se reporta además por mezcla y el nivel del AOS como fracción del caso 2. Si la mezcla fija no es peor que 1/11 en un robot, ese robot
   no dice nada sobre rescate (se anota, no se descarta).

**Validación en mullo (2026-11-24 22:40):** los comandos del lanzador reproducen bit a bit corridas existentes (camino 2: F1P20 Hopper
mw_ranklin_e2 s701, 41 generaciones; camino 1: F1B Walker mw_ranklin_e2 s501, 16 generaciones; `config.txt` igual salvo `generations`);
humo de las 4 tandas, 66/66 sin fallos; el brazo fijo usa la mezcla exacta y el AOS parte de ella. Las referencias del camino 2 que
agrega la tanda conf reproducen bit a bit las de mullo (ref_uniforme y ref_optuna20, péndulo y Hopper, s711, 26 generaciones).

## 18. Fase 2: AOS con estado — diseño y primera tanda de selección (2026-11-28; escrita antes de lanzar)

**Objetivo.** La fase 1 dejó un problema concreto: con recursos limitados (camino 2) el AOS sin estado queda en 0.71–0.78 del caso 2 en
Walker y Hopper con semillas nuevas, y en Walker termina en ~9–10 m desde cualquier partida. **Criterio de éxito de la fase 2:** en el
camino 2, Hopper y Walker al menos al nivel de 1/11 (≈ caso 2) sin perder la ganancia del péndulo (×2 o más sobre 1/11); en el camino 1,
no quedar bajo el AOS sin estado.

**Diagnóstico previo** (`neat-snn/analysis/f2_diagnostico.py`, corridas ya hechas): (1) en las corridas con 1/11 fijo (operador sorteado
sin mirar al padre), el crédito inmediato por operador casi no cambia con el tamaño del padre ni con la fase de la corrida (i_offset,
add_conn, del_node y tau arriba; perturb_w abajo, en los tres robots), y con población 20 casi todos los padres tienen el mismo tamaño
(≥ 95 % en el tercio medio): un bandido contextual por hijo tendría poco de donde agarrarse. (2) El AOS sin estado (mw_ranklin_e2) con
población 20 carga del_node en los robots (Hopper 30.9 %, Walker 17.6 %; con población 150: 12.5 % y 11.0 %; péndulo 40–45 % en ambos):
el crédito inmediato premia a los operadores que menos dañan al hijo en el momento, y borrar neuronas puntúa alto, aunque Hopper y
Walker necesitan estructura oculta. **Conclusión: el problema principal es la señal de crédito, no la falta de contexto por hijo.**

**Método (escalones).** Escalón 1–2, selector `qmix` (`src/selector.cpp`): los operadores se agrupan en parámetros, crecimiento (add_*)
y poda (del_*); la mezcla es p ∝ base · exp(t_grupo) con piso p_min/2 (base = tasas del caso). Cada K generaciones (~500 hijos: K 25 con
población 20, 3 con 150) el agente observa el estado (fase de la corrida en tercios × estancamiento del mejor histórico × tendencia del
tamaño medio de red; 18 estados) y elige mantener o subir en ln 1.5 la inclinación de un grupo (recentrada, acotada a ±2). Premio = mejora
de la media del cuartil superior de la población entre la ventana siguiente y la anterior, escalada por la media móvil de |mejora|.
Q-learning tabular, epsilon 0.1, alfa 0.2. **Crédito por generaciones, no por hijo.** Escalón 3 (después, si 1–2 muestran señal o como
apuesta si hay tiempo): política entrenada entre corridas (DDQN o PPO, a lo DE-DDQN / LDE / MetaBox; leer los artículos antes).

**Verificación del código (mullo, 2026-11-28):** el binario congelado `build/neat_snn_F2` (md5 cbd32305…) reproduce bit a bit corridas de
F1P20 con mw_ranklin_e2 (Hopper s701, 41 gens) y con 1/11 fijo (Walker s701, 26 gens): el gancho nuevo no consume números aleatorios.
qmix cortado en g118 y reanudado desde el punto de control de g100 = corrida sin cortes (gen.csv, ops.csv y campeón idénticos).

**Tanda de selección** (`neat-snn/scripts_f2.sh`, `TANDA=sel`, mullo): camino 2, población 20 × 7500, desde 1/11, péndulo/Hopper/Walker,
semillas 701–710, 3 brazos: `qmix_n_g0` (sin estado, gamma 0: ablación del estado), `qmix_s_g0` (estado, gamma 0: bandido contextual),
`qmix_s_g05` (estado, gamma 0.5: aprendizaje por refuerzo). 90 corridas, pareadas en mullo con F1P20 ref_uniforme (caso 1), ref_optuna20
(caso 2) y mw_ranklin_e2 (AOS sin estado) en las mismas semillas. Lector `neat-snn/analysis/f2_lectura.py`.

**Reglas (examen de 100 episodios, IC 95 % por remuestreo):**
1. Pasa a confirmación el brazo con mejor peor robot (AOS / caso 2), siempre que en el péndulo AOS / caso 1 tenga el IC entero sobre 1.
   Si ninguno supera al AOS sin estado en el peor robot (0.92 en estas semillas, mw_ranklin_e2), se registra y se pasa a revisar el
   diseño (premio, período, acciones) antes de gastar en confirmación.
2. La ablación ordena la lectura: si `qmix_n_g0` ≈ `qmix_s_g0`, lo que ayuda es el crédito por generaciones y no el estado; si
   `qmix_s_g05` > `qmix_s_g0`, el horizonte largo aporta.
3. Confirmación del ganador: semillas nuevas en los dos caminos y con las tres partidas (1/11, Optuna, mezclas aleatorias), contra el AOS
   sin estado y el caso 2, igual que §17. Se reporta la confirmación, no la selección.
4. **Camino 1 en paralelo** (agregado antes de lanzar, 2026-11-28 17:15): los mismos 3 brazos con población 150 × 1000, semillas 501–510,
   pareados en mullo con F1B (ref_uniforme y mw_ranklin_e2). Sirve para la segunda mitad del criterio de éxito: el brazo elegido no debe
   quedar bajo el AOS sin estado en el camino 1 (IC de AOS con estado / mw_ranklin_e2 no entero bajo 1 en ningún robot).

### 18.1 Resultado de la primera vuelta (2026-11-27 noche)

Detenida con 114 corridas (0 fallos). Camino 1, péndulo, 10/10 semillas: `qmix_n_g0` 25.0 s (/ caso 1 ×0.69 [0.46, 0.92]), `qmix_s_g0` 19.5
(×0.54), `qmix_s_g05` 24.2 (×0.67); AOS sin estado 36.9 (×1.02). Camino 2 parcial (n 5–8): péndulo 4–7 s, Hopper 3–5 m. Los tres brazos
suben add_* de 18 % a 27–35 % e inflan las redes (campeón ~80 neuronas contra 22). Falla también el brazo sin estado: el problema es el
diseño (acción = empujón acumulado, premio poblacional con una ventana de desfase, ~300 decisiones por corrida), no el estado.

## 19. Fase 2, segunda vuelta: cuatro hipótesis en paralelo (2026-11-28; escrita antes de lanzar)

Pedido del autor: plantear hipótesis distintas y probarlas, con todo mullo. Revisión de literatura previa en
`reports/AOS con estado para NEAT.md` (ningún AOS con estado publicado cumple los cuatro criterios; lo que cabe en el cómputo son
reglas y cambios de crédito, no RL entrenado entre corridas).

**Qué hay que arreglar (datos de las fases 0 y 1, camino 2).** El AOS sin estado acierta en el péndulo (36.7 s contra 13.8 de 1/11) y
pierde en Walker con semillas nuevas (×0.71–0.77 contra 1/11, que ahí es la mejor mezcla). En el péndulo 1/11 falla porque add_node al 9 %
daña y la red se infla (20 → 346 neuronas); en Hopper y Walker con 1/11 la red casi no crece (28 → 33, 46 → 61). Un AOS con estado gana
si se aparta de la mezcla del caso sólo cuando el estado de la búsqueda lo pide.

**Hallazgo al leer el código.** El crédito por linaje de `mw_ranklin_e2` (`--lineage 3`, gamma 0.5) entrega al operador del ancestro
gamma^k · crédito del descendiente. Con crédito por rango (neutro 0.5) eso son valores de 0.06 a 0.5 que entran a una ventana cuya media
ronda 0.5: el crédito diferido BAJA la calidad de los operadores cuyos descendientes mejoran, al revés de lo que se pretendía.

**Hipótesis y brazos** (todos desde 1/11; binario congelado `build/neat_snn_F2b`, md5 645b4ae5; con static y con mw_ranklin_e2 reproduce
bit a bit al binario F2; reanudación idéntica en los cinco selectores nuevos):

| hipótesis | brazo | qué hace |
|---|---|---|
| H1. El estado que importa es «la red crece sin rendir» | `freno` | mezcla base; cada ~1000 hijos, si no hay récord de la media del cuartil superior y el tamaño medio creció > 10 % desde la referencia, add_* se divide por 2 (hasta 1/16); tras 5 ventanas sin récord y sin crecer se suelta un paso (hasta la base). Sin crédito por hijo. |
| | `freno_f` | lo mismo con ventana de ~500 hijos y umbral 5 % |
| | `timon` | `freno` que además puede subir add_* hasta el doble cuando la búsqueda está estancada con la red estable |
| H2. El AOS sin estado sólo debe actuar cuando la búsqueda se estanca | `mwg` | `mw_ranklin_e2` con compuerta: p ∝ base · exp(eta · d · z); d baja 0.25 por ventana con récord y sube 0.25 por ventana sin récord (d = 0 es la mezcla base) |
| H3. El crédito diferido debe premiar, no diluir | `mw_rankcen_e2` | `mw_ranklin_e2` con crédito de linaje centrado: neutro + gamma^k · (crédito − neutro) |
| H4. La selección natural puede asignar el crédito | `sa_n` | cada genoma hereda 11 logits propios (su mezcla); el hijo cambia uno con probabilidad 16·parámetros/generaciones, N(0, 0.5); sin crédito |
| | `sa_s` | lo mismo con un peso por operador para 4 rasgos del individuo (tamaño relativo, fase, si el padre mejoró, estancamiento de su especie) |

Predicciones: H1 arregla el péndulo sin tocar a Hopper ni a Walker (quedan en el nivel de 1/11); H2 igual, con riesgo de podar de más al
final de Walker; H3 puede ir en cualquier dirección (premia operadores cuyos hijos sobreviven); H4 es la de menor probabilidad con
población 20 (la selección sobre la política es de segundo orden).

**Tanda** (`TANDA=sel2 bash scripts_f2.sh`, y con `CAMINO=1`): 7 brazos × péndulo, Hopper, Walker × 10 semillas en cada camino
(camino 2: 701–710, carpetas `F2P20_*`, pareado con F1P20; camino 1: 501–510, `F2P150_*`, pareado con F1B) = 420 corridas.

**Reglas** (las de §18): pasa a confirmación el brazo con mejor peor robot contra el caso 2 en el camino 2, si supera al AOS sin estado
(0.92 en estas semillas) y en el péndulo queda con el IC entero sobre 1 contra el caso 1; en el camino 1 no debe quedar bajo el AOS sin
estado. Confirmación con semillas nuevas, los dos caminos y las tres partidas. Como los parámetros de las reglas (ventana, umbral, pasos)
se fijaron a ojo y sin afinar, si H1 o H2 pasan en dos robots y fallan en uno se permite UNA vuelta de ajuste antes de confirmar.

### 19.1 Quinta hipótesis: el crédito mide «daño menor», no progreso (2026-11-28 mediodía; escrita antes de lanzar)

Pregunta del autor: ¿hay algo mal implementado, dado que el AOS ni siquiera mejora en los robots partiendo de mezclas malas? Revisión
con las corridas de 1/11 fijo del camino 2 (operador sorteado sin mirar al padre; 6 semillas por robot, ~840 000 hijos cada uno):
la atribución del crédito está bien programada, pero lo que mide no es progreso.

- El orden de los operadores por crédito es casi el mismo en los tres robots: arriba i_offset, del_node y add_conn (0.56–0.62), abajo
  perturb_w (0.41 péndulo, 0.36 Hopper, 0.27 Walker).
- Una COPIA SIN CAMBIO (el campeón que el elitismo deja intacto y se reevalúa) caería en el rango 0.60 en Hopper y 0.54 en Walker: lo
  mismo que los mejores operadores (0.62 y 0.59). En los robots, el mejor operador según el crédito no vale más que no hacer nada.
- En consecuencia el AOS llega a la misma receta en los tres robots: perturb_w al piso (2 %) y del_node arriba (40 % péndulo, 31 %
  Hopper, 18 % Walker). Esa receta coincide con lo que necesita el péndulo (red chica) y no con lo que necesitan Hopper y Walker.

H5: el crédito debe medir progreso. Brazos `mw_champ_e2` y `mw_champ_e1` (`--selector mw --credit champ`, sin linaje): crédito del
hijo = max(0, fitness del hijo − fitness del campeón de su especie reevaluado en los mismos episodios de esa generación). Una copia sin
cambio vale 0 y no hay sesgo por haber elegido a un padre con suerte. Binario `build/neat_snn_F2c` (mw_ranklin_e2 bit a bit igual a
F2b; reanudación idéntica). Tanda `TANDA=sel3`, mismos caminos, semillas y regla que §19. Riesgo conocido: el crédito es escaso (pocos
hijos superan al campeón) y al principio la mezcla se concentra en los operadores que acertaron primero.

### 19.2 Resultado de la segunda vuelta (2026-11-29; 540 corridas, 0 fallos)

**Regla §19: ningún brazo pasa.** Camino 2, examen / caso 2 por robot (péndulo, Hopper, Walker; 10 semillas) y peor robot:

| brazo | péndulo | Hopper | Walker | peor |
|---|---|---|---|---|
| mw_ranklin_e2 (fase 1) | 0.92 | 0.98 | 0.97 | 0.92 |
| mw_champ_e1 (H5) | 0.87 | 0.86 | 0.84 | 0.84 |
| mwg (H2) | 0.80 | 0.98 | 0.86 | 0.80 |
| mw_rankcen_e2 (H3) | 0.90 | 0.94 | 0.79 | 0.79 |
| sa_n / sa_s (H4) | 0.53 / 0.50 | 0.85 / 0.87 | 0.83 / 0.82 | 0.53 / 0.50 |
| mw_champ_e2 (H5) | 0.42 | 0.74 | 0.79 | 0.42 |
| freno / freno_f / timon (H1) | 0.42 / 0.24 / 0.29 | 0.91 / 0.92 / 0.91 | 0.95 / 0.99 / 0.90 | 0.42 / 0.24 / 0.29 |

Camino 1: todos empatan con 1/11 y con el AOS sin estado (peor robot entre 0.83 y 1.00).

- H1 refutada: el freno casi no se dispara en el péndulo (add_node en 9 % el 99 % del tiempo); la red sigue en 22–26 neuronas hasta media
  corrida y rinde mal. El daño de 1/11 no es el tamaño.
- H2: la compuerta empeora el péndulo (×0.86 del sin estado) y no protege a Walker.
- H3 y H5: cambian la mezcla (menos poda: del_node 15–25 % en vez de 40 % en el péndulo) y rinden igual o peor.
- H4: única con mezclas distintas por robot, pero con población 20 no arregla el péndulo.

**Por qué falla el AOS sin estado.** Con los tres créditos probados (rango + linaje, rango + linaje centrado, mejora sobre el campeón) la
mezcla final es casi la misma en los tres robots: correlación entre robots de la mezcla, camino 2, 0.82–0.97, 0.95–0.98 y 0.90–0.96. El
crédito inmediato aprende una clasificación general de operadores, no lo que pide cada tarea. Y esa clasificación no coincide con la
mezcla afinada: Optuna de población 20 pone flip en 21 % (péndulo) y 29 % (Hopper) y add_conn en 23–27 %; el AOS deja flip en 3–6 %.
En Walker con población 20 todos los brazos que adaptan terminan en 10.2–11.1 m y los que se quedan cerca de 1/11 en 12.2–12.8 m.

## 20. Arreglo de la fase 1: un AOS que se acomode al entorno — mezclas en competencia (2026-11-29; escrita antes de lanzar)

**Objetivo del autor:** un AOS que se acomode a cada entorno. §19.2 mostró que ninguna señal por hijo lo permite: crédito inmediato,
mejora sobre el campeón y genealogía de los sobrevivientes ordenan los operadores casi igual en los tres robots (la genealogía, medida
con las corridas de 1/11 fijo, correlaciona 0.96–0.97 con el crédito inmediato en Hopper y Walker). Lo que sí cambia por entorno es el
resultado de la corrida completa según la mezcla (30 mezclas de Optuna con población 20: en Walker la tasa de perturb_w correlaciona
+0.63 con el resultado y el AOS la baja de 9 % a 2 %; en Hopper flip +0.49 y el AOS lo baja a 3–6 %).

**Diseño: comparar mezclas dentro de la corrida.** Las especies de NEAT no sirven como grupos (con población 20 viven una mediana de 1
generación), así que la población se divide en 2 islas aisladas y permanentes de igual tamaño (especiación, reparto de hijos y cruce
dentro de la isla), cada una con su mezcla. Cada ventana de max(40, 2000/población) generaciones se ajusta una recta a la diferencia
normalizada del cuartil superior de las dos islas (se evalúan en los mismos episodios): la pendiente dice cuál progresa más. Sólo si
|t| > 2 cambia la mezcla; si no, nadie se mueve. Al cierre de cada ventana el campeón de la isla más avanzada se copia a la otra.

| brazo | qué hace |
|---|---|
| `islas_ctrl` | las dos islas con 1/11, sin adaptación: mide el costo o beneficio de dividir la población |
| `islas_libre` | la isla 0 parte en 1/11 y la 1 en una variante (logits + N(0, 0.4)); la que progresa menos copia la mezcla de la otra con un cambio N(0, 0.4). Sin crédito por hijo |
| `islas_mw` | las islas usan base · exp(eta · lambda · z) con z del crédito de `mw_ranklin_e2` y lambda = lambda_c ∓ 0.25; lambda_c parte en 0.25 (una isla en la mezcla base) y se mueve 0.125 hacia la isla que progresa más: cuánto confiar en el crédito lo decide la tarea |

Binario `build/neat_snn_F1i` (sin islas, static y mw_ranklin_e2 bit a bit iguales a F2c; reanudación idéntica en los tres modos; las
islas conservan 10 y 10 individuos). Tanda `TANDA=islas bash scripts_f2.sh`: camino 2, semillas 701–710, péndulo, Hopper y Walker, 90
corridas, pareadas con F1P20.

**Predicción:** en el péndulo las islas detectan que conviene apartarse de 1/11 (islas_mw sube lambda; islas_libre baja add_node); en
Walker la evidencia no alcanza y se quedan cerca de 1/11. **Regla:** el arreglo sirve si un brazo queda con el IC entero sobre 1 contra
el caso 1 en el péndulo y no cae bajo `islas_ctrl` en Hopper ni Walker (IC de brazo / islas_ctrl no entero bajo 1); se compara además
con mw_ranklin_e2 y con el caso 2. Si `islas_ctrl` queda bajo 1/11 en algún robot, se anota como costo de dividir la población.
Riesgos: señal ruidosa con 10 individuos por isla; `islas_libre` busca en 11 dimensiones con ~75 comparaciones por corrida.

### 20.1 Resultado (30 nov 2026, 90 de 90 corridas, 0 fallos; pasado aquí el 23 dic, 13:34, con las cifras recalculadas)

| brazo | péndulo | Hopper | Walker2d | peor robot contra Optuna |
|---|---|---|---|---|
| `islas_ctrl`, dos poblaciones sin adaptar | 27.5 s | 10.2 m | 10.6 m | – |
| `islas_libre`, compiten y copian mezclas | 26.7 s | 10.3 m | 11.5 m | 0.67 |
| `islas_mw`, deciden cuánto creerle al premio | 34.9 s | 10.1 m | 10.9 m | 0.77 |

- *Dividir la población cuesta* 15 a 17 % en los dos robots que caminan (×0.85 [0.58, 1.13] y ×0.83 [0.66, 1.08] de la uniforme) y ninguna variante lo recupera.
- *Comparar las dos islas no da señal.* Con las dos islas iguales la prueba declara diferencias en 40, 50 y 60 % de las ventanas: son falsas alarmas, y tantas como en los brazos que adaptan.
- *Decisión.* `islas_mw` cumple en lo formal la regla escrita: supera a la uniforme en el péndulo (×2.58 [1.57, 5.06]) y no queda bajo `islas_ctrl` en Hopper ni Walker2d. Se descartó igual, porque no supera al AOS sin estado de entonces (la variante MW, ×0.95 [0.83, 1.08]) y porque lo que decide no tiene señal.

## 22. Análisis previo de la fase 2: ¿qué se puede aprender ENTRE corridas? (2026-11-29 noche; el autor autorizó 100 hebras)

Descartado el piso por operador (el autor: sería configurar a mano mirando nuestros robots). Pregunta: ya que ninguna señal dentro de
una corrida distingue entornos, ¿la información está en el conjunto de corridas, y se traslada de un robot a otro?

**Datos** (`analysis/f2_estado_extraer.py` -> `results/f2_estado_c2.pkl`): 1799 corridas completas de población 20 × 7500 (péndulo 622,
Hopper 576, Walker 541, Ant 60; más de 50 brazos por robot: mezclas fijas, 37 AOS de la fase 1, brazos de la fase 2). Por cada punto de
sonda (20 por corrida): estado de la búsqueda (avance, nivel en episodios reservados, tendencia, tamaño de red y su crecimiento,
especies, fracción de neuronas silenciosas, fitness de entrenamiento), mezcla media del tramo siguiente y progreso real en 1500 gens.

**Modelo** (`analysis/f2_estado_analisis.py`): árboles con refuerzo de gradiente, progreso ~ estado + mezcla.
- Dentro de cada robot el estado explica 17–23 % del progreso que viene; agregar la mezcla suma ≤ 1.7 puntos: el efecto de la mezcla por
  tramo es chico y se acumula (por eso no se ve dentro de una corrida).
- Aun así, el modelo del propio robot ordena bien brazos que no vio: Spearman 0.57–0.59 con el examen final en péndulo, Hopper y Walker.
- Dejando un robot fuera: péndulo 0.76, Hopper 0.27, Walker −0.02.
- Efecto por operador (3 % -> 20 %): add_node frena el progreso en los cuatro robots (péndulo −5.0, Walker −3.7, Hopper −2.1, Ant −0.7
  puntos de la escala por tramo); add_conn y reassign_w ayudan en péndulo, Hopper y Walker; del_node ayuda en los robots y no en el
  péndulo. Son predicciones contrafactuales del modelo sobre datos no aleatorizados: hay que comprobarlas.

**Comprobación (escrita antes de lanzar).** Tres mezclas fijas por robot sacadas del modelo (`analysis/f2_estado_mezclas.py`,
`data/rates/q_*.txt`; promedio del 1 % mejor entre 20 000 mezclas dentro del rango cubierto por los datos): `q_propio` (modelo del
propio robot), `q_ajeno` (modelo entrenado sin ese robot, aplicado a sus estados) y `q_comun` (una sola mezcla para todos). Camino 2,
semillas 701–710, péndulo, Hopper y Walker, 90 corridas, a lo más 100 hebras en total (`TANDA=critico`), pareadas con F1P20.
- Si `q_propio` supera a 1/11 en su robot (IC de la razón entero sobre 1 en el péndulo; no bajo 1 en Hopper ni Walker), aprender entre
  corridas funciona por entorno.
- Si `q_ajeno` no queda bajo `q_propio` de forma clara, lo aprendido se traslada a un robot no visto: base para una fase 2 que aprende
  entre entornos.
- Si `q_comun` supera a 1/11 en los tres, existe una mezcla general mejor que 1/11 y los robots sí tenían espacio para mejorar.
- Si ninguna supera a 1/11 en Hopper ni Walker, las predicciones del modelo no se sostienen fuera de sus datos y esta vía se descarta.

### 22.1 Resultado (30 nov 2026, 90 de 90 corridas; pasado aquí el 23 dic, 13:34, con las cifras recalculadas)

| mezcla fija sacada del modelo | péndulo | Hopper | Walker2d |
|---|---|---|---|
| del propio robot (`q_propio`) | 38.4 s, ×2.84 [1.88, 5.27] | 13.0 m, ×1.09 [0.97, 1.24] | 13.1 m, ×1.02 [0.86, 1.22] |
| de los otros robots (`q_ajeno`) | 33.2 s, ×2.45 [1.60, 4.94] | 12.8 m, ×1.07 [0.84, 1.38] | 11.3 m, ×0.88 [0.70, 1.08] |
| una para todos (`q_comun`) | 36.4 s, ×2.69 [1.78, 5.10] | 12.5 m, ×1.04 [0.87, 1.30] | 10.8 m, ×0.84 [0.70, 1.01] |

Las razones son contra la uniforme. Por la regla, ninguna la supera en Hopper ni Walker2d, así que trasladar lo aprendido de un robot a otro se descarta. La del propio robot es la única de las 19 medidas hasta ese día que no cae en ninguno (peor robot 0.97 de Optuna), pero es una mezcla fija sacada de más de 500 corridas de ese robot: un afinado, no un AOS.

## 23. Fase 2: AOS con estado = crítico aprendido fuera de línea (escrito antes de lanzar, 2026-11-30)

**Por qué este diseño.** Lo medido hasta §22 cierra dos caminos: dentro de una corrida ninguna señal distingue entornos (crédito
inmediato, genealogía, islas) y lo aprendido en unos robots no se traslada a otro. Queda aprender entre corridas del mismo entorno,
que es el esquema de los AOS con estado de la literatura (la política se entrena antes y después se usa; p. ej. DE-DDQN).

**Qué es.** Por robot, un modelo (árboles con refuerzo de gradiente) que predice el progreso en episodios reservados de los
siguientes 4 tramos (20 % de la corrida) a partir del estado de la búsqueda y la mezcla: `analysis/f2_critico_entrenar.py`,
`data/critic/<robot>_c2.txt`. Estado (11 variables, las de §22): fracción del presupuesto, nivel en episodios reservados y su
tendencia, tamaño medio de la red relativo al inicial y su crecimiento, conexiones, tamaño del mejor, especies, fracción de neuronas
mudas, mejor fitness de entrenamiento y razón media / mejor. Datos: corridas completas de población 20 de ese robot (péndulo 602,
Hopper 556, Walker 531; 54–61 brazos), **sin las semillas 711–720**, que quedan reservadas para la prueba. Validación cruzada por
corrida: R² 0.48 / 0.37 / 0.26.

**Cómo actúa (flag `--critic`, binario `build/neat_snn_F2d`).** En cada punto de sonda (cada 5 % de la corrida) calcula el estado,
evalúa 4000 mezclas candidatas dentro del rango que cubren los datos, toma el promedio del 1 % mejor como mezcla recomendada y, si
la ganancia predicha frente a la mezcla vigente supera 0.01 (1 % de la escala del robot), mueve la mezcla la mitad del camino hacia
ella. Hasta la primera sonda usa la mezcla de partida; pasado el 80 % de la corrida (sin datos de entrenamiento para ese horizonte)
la mezcla queda fija. Paso y margen fijados de antemano, sin afinar. Registro por corrida: `critico.csv`.
Verificado: sin `--critic` el binario es bit a bit igual a F1i (static y mw); la predicción en el binario coincide con sklearn
(diferencia 0); una corrida matada y reanudada es idéntica.

**Prueba (`TANDA=crit bash scripts_f2.sh`).** Camino 2 (población 20 × 7500), semillas 711–720, péndulo / Hopper / Walker, cinco
partidas: 1/11, Optuna de población 20 (péndulo y Hopper; en Walker es 1/11) y las mezclas aleatorias 1, 3 y 5. Desde cada partida:
crítico (`crit_*`), AOS sin estado de la fase 1 (`mw_*` = mw_ranklin_e2) y la mezcla fija (`fija_a*`; 1/11 y Optuna fijas ya están
en F1P20 `ref_*` con esas semillas). 370 corridas, todas en mullo.

**Regla.** Medida: examen, razón pareada por semilla contra el caso 2 (mejor mezcla fija conocida del robot), IC por remuestreo.
1. El crítico pasa si su peor celda (robot × partida) contra el caso 2 supera a la peor celda del AOS sin estado.
2. Rescate: desde cada mezcla aleatoria, crítico / mezcla fija y crítico / AOS sin estado.
3. No hacer daño: desde 1/11 y desde Optuna, crítico / mezcla fija con IC que no quede entero bajo 1.
Lo que no se puede afirmar aunque pase: que supere a Optuna donde Optuna ya es bueno, ni que sirva en un robot sin corridas previas.
Costo que se declara: el crítico usa del orden de 500 corridas previas por robot (más que el Optuna del caso 2, 30 pruebas × 3
semillas); se medirá sin corridas nuevas cuántas necesita (curva de R² contra número de corridas).

### 23.1 Resultado (1 dic 2026, 370 de 370 corridas, 0 fallos; `analysis/f2_crit_lectura.py`; pasado aquí el 23 dic, 13:34, con las cifras recalculadas)

| partida | péndulo, s (AOS con estado / sin estado MW / fija) | Hopper, m | Walker2d, m |
|---|---|---|---|
| uniforme | 37.8 / 26.7 / 14.7 | 13.9 / 13.0 / 13.5 | 12.2 / 12.2 / 12.1 |
| Optuna | 38.1 / 39.4 / 36.8 | 12.6 / 11.7 / 12.9 | – |
| aleatoria 1 | 35.0 / 24.2 / 3.4 | 14.4 / 11.4 / 11.4 | 13.3 / 12.2 / 9.4 |
| aleatoria 3 | 33.5 / 21.2 / 13.9 | 13.1 / 10.1 / 9.1 | 9.5 / 8.3 / 5.8 |
| aleatoria 5 | 37.0 / 32.0 / 14.3 | 13.2 / 13.4 / 13.7 | 12.6 / 13.2 / 13.6 |

- *Pasa la regla:* su peor casilla contra Optuna es 0.79 (Walker2d desde la aleatoria 3, [0.62, 0.97]) y la del AOS sin estado, 0.58. En una lectura a medias se citó 0.25 para ese último; el valor completo es 0.58.
- Contra Optuna empata en 13 de 14 casillas. Contra el AOS sin estado gana en 5 de 14, tres en el péndulo y dos en Hopper.
- *Lo que objetó el autor:* usa de 531 a 602 corridas previas por robot, contra unas 45 equivalentes de Optuna, y termina en casi la misma mezcla desde cualquier partida. Es un afinado más caro.

## 24. Crítico, segunda versión: corregir antes y de una vez (escrita el 30 nov 2026, 23:36, antes de lanzar)

**Motivo.** Con la tanda de la sección 23 a medio leer (péndulo y Hopper con 10 semillas, Walker parcial), el registro `critico.csv`
muestra dos cosas. (a) Dentro de cada robot el crítico termina en casi la misma mezcla desde cualquier partida. (b) Su primera
decisión ocurre en la generación 375 y avanza sólo la mitad del camino; desde la mezcla aleatoria 3 (31 % de add_node) la red ya
está inflada para entonces (85 neuronas en el péndulo, 99 en Hopper, 114 en Walker; desde las otras partidas 21 a 52) y en Walker
sigue inflada en la generación 1875. Esa es la peor celda del crítico (Walker, aleatoria 3: 0.64 del caso 2, parcial).

**Dos variantes, mismo crítico entrenado (archivos `data/critic/<robot>_c2.txt` sin cambio).**
- `crit1_<partida>`: paso completo en cada decisión (`--critic-alpha 1`). La primera decisión sigue en la generación 375.
- `crite_<partida>`: una decisión extra en la generación 25 con paso completo (`--critic-early 25 --critic-early-alpha 1`); después
  todo igual que en la sección 23 (paso 0.5 en cada sonda, fija pasado el 80 %). En la decisión temprana el estado se calcula como
  en el primer punto de sonda (sin tendencia; nivel medido en los mismos episodios reservados, sin escribir en `test.csv`). La
  fracción de la corrida (0.003) queda fuera del rango visto al entrenar (desde 0.05): es una extrapolación, se declara.

**Binario** `build/neat_snn_F2e` (md5 77e16e61). Verificado: sin `--critic-early` es bit a bit igual a F2d (péndulo y Hopper:
test.csv, campeón, ops.csv, examen, critico.csv, gen.csv); con decisión temprana, matar y reanudar da archivos idénticos; la
predicción del binario coincide con sklearn (diferencia 0), incluida la fila de la generación 25.

**Tanda.** `TANDA=crit2`, camino 2, semillas 711 a 720, partidas uni, opt (péndulo y Hopper), a1, a3, a5, tres robots: 280 corridas,
carpetas `runs_cluster/F2P20_<robot>/<env>/{crit1,crite}_<partida>/`. Se comparan pareadas por semilla contra `crit_<partida>`,
`mw_<partida>`, la fija y el caso 2 de la sección 23.

**Regla.** Una variante reemplaza al crítico de la sección 23 si (1) su peor celda contra el caso 2 es mayor que la de `crit` y
(2) en ninguna celda queda bajo `crit` con el intervalo entero bajo 1. Si las dos cumplen, se queda la de mejor peor celda. Si
ninguna cumple, se mantiene el crítico de la sección 23. No se espera superar al caso 2 donde ya es bueno; lo que se busca es que
el resultado dependa menos de la partida.

**Riesgo anotado.** Saltar entero puede dañar desde 1/11 y Optuna, donde `crit` no daña: por eso esas partidas van incluidas.

### 24.1 Resultado (1 dic 2026, 280 de 280 corridas; pasado aquí el 23 dic, 13:34, con las 10 semillas)

- *Paso completo (`crit1`).* Contra la versión de la sección 23 queda entre ×0.88 y ×1.14; un solo caso se separa y es a favor (péndulo desde la aleatoria 3, ×1.14 [1.01, 1.34]). Su peor casilla contra Optuna es 0.90, mejor que 0.79. **Por la regla escrita debía reemplazarla.** Se descartó con 7 semillas, cuando el péndulo desde la uniforme daba ×0.89 [0.82, 0.97]; con las 10 es ×0.94 [0.87, 1.01]. El error no cambia lo que vino después: la versión que quedó en la tesis es la de 4 datos (sección 31), que se comparó con la de la sección 23 y no con ésta.
- *Decisión temprana (`crite`).* Queda bajo la versión de la sección 23 en Walker2d desde la aleatoria 1 (×0.76 [0.53, 0.98]), así que no la reemplaza. Corregir antes no sirvió.

## 25. ¿Hay algo que ganar cambiando la mezcla durante la corrida? (escrita el 1 dic 2026, 11:50, antes de lanzar)

**Motivo.** Tesis vigente: un AOS sólo puede superar a la mejor mezcla fija si conviene cambiar la mezcla durante la corrida. Hasta
ahora se probaron diseños de AOS (unos 60 entre las fases 1 y 2); cuando uno falla no se sabe si falló el diseño o si no había nada
que ganar. El crítico por robot (sección 23) llega al nivel del caso 2 pero no lo supera, termina en la misma mezcla desde cualquier
partida y su mezcla recomendada casi no cambia entre el inicio, el medio y el final de la corrida. Además costó unas 500 corridas
por robot contra unas 45 de Optuna: con ese costo sólo se justifica si le gana. Esta prueba mide el espacio directamente, sin AOS.

**Diseño.** Camino 2 (población 20, 7500 generaciones), péndulo, Hopper y Walker. La base es el caso 2 de cada robot (mezcla de
Optuna de población 20; en Walker, 1/11). Se corre hasta la generación 1875 (25 %) y 3750 (50 %). Desde cada punto, con la misma
población y el mismo estado (copia del punto de control), se continúa hasta la 7500 con 29 mezclas (`data/rates/ramas_<robot>.txt`,
`analysis/f2_ramas_mezclas.py`): `igual` (control), cada operador multiplicado por 3 y dividido por 3 (22), `otra` (1/11; en Walker
la de Optuna de Hopper), `critico` (mezcla del modelo del robot), `sinestado` (mezcla final media del AOS sin estado) y las
aleatorias 1, 3 y 5. Semillas 711 a 720. Total 1740 continuaciones. Binario `neat_snn_F2e`. Verificado en Hopper: base más
continuación con la misma mezcla da archivos idénticos a la corrida directa (también con otro número de hebras), y con otra mezcla
las tasas aplicadas cambian desde la generación siguiente al punto de control.

**Medida.** Examen final (100 episodios nuevos) de cada continuación dividido por el del control, pareado por semilla, con intervalo
por remuestreo; por robot y punto.

**Regla.** (1) Búsqueda: por robot y punto se ordenan las 28 alternativas. Con 28 comparaciones por celda se espera cerca de una
con el intervalo sobre 1 por azar, así que la búsqueda sola no decide. (2) Confirmación: las 3 mejores de cada robot y punto se
repiten con 20 semillas nuevas (721 a 740; sus bases se corren desde ya) contra el control. Hay espacio en un robot si alguna
alternativa confirma con el intervalo entero sobre 1. (3) Si ninguna confirma en ningún robot, se concluye que en estos robots un
cambio de mezcla a mitad de corrida no mejora a la mejor mezcla fija, y la fase 2 se cierra como resultado negativo con esa causa.
(4) Si alguna confirma, la fase 2 se rediseña apuntando a ese cambio (qué operador, en qué momento).

**Límites declarados.** Se prueba un solo cambio, en dos momentos, entre 28 mezclas; no una adaptación continua. Un resultado
negativo descarta los cambios grandes y simples, no toda política posible. Walker con población 20 es de cola pesada: dos
continuaciones desde el mismo estado pueden separarse por azar, por eso la confirmación lleva 20 semillas.

**Señal previa (sin corridas).** Mezcla recomendada por el crítico según la fase, media de 40 a 50 corridas: casi constante
(péndulo add_node 5.2, 8.3, 8.6 %; Hopper flip 10.5, 13.0, 14.5 % e i_offset 11.7, 9.6, 8.2 %; Walker sin cambio) y la ganancia
predicha frente a la mezcla vigente es 0.1 en el primer cuarto y 0.0 después.

## 26. Fase 1 rehecha: un AOS que olvide la partida y lea el entorno (escrita el 1 dic 2026, antes de lanzar en xi)

**Motivo.** Revisión del 1 de diciembre (`analysis/f1_adapta.py`, `results/f1_adapta_{p20,b150}.csv`; diagnóstico de ruido en el
scratchpad, 30 poblaciones guardadas reevaluadas en 100 episodios):
1. El MW (`mw_*`, el AOS elegido) calcula cada generación «mezcla de partida × exp(2·z)»: la partida es un ancla permanente.
   Correlación de la mezcla final entre partidas distintas del mismo robot: 0.08–0.22 (PM y AP: 0.93–0.99). Lo medido con el MW
   desde mezclas malas (caso 3) mide el ancla, no la adaptación.
2. Con el crédito por rango, ninguna de las 37 variantes aprende una mezcla distinta por robot: o no se mueve de 1/11 (PM, RecPM,
   FRRMAB C 1), o se mueve al azar (UCB, AUC-MAB, DYTS; separación entre robots menor que entre semillas), o empuja la MISMA
   dirección en los tres robots con distinta fuerza (AP, MW sin linaje; correlación entre robots 0.86–0.98; AP deja borrar neurona
   en 77 / 56 / 32 %). Optuna separa con mezclas de otra forma (correlación péndulo–Hopper 0.70).
3. Causa: el crédito es el lugar de (hijo − padre) en la generación, con el padre medido en OTROS episodios. Entre 21 y 43 % de los
   hijos se comportan idéntico a otro (la mutación no cambió nada; perturbar pesos 0 %, corriente base 5 %): esos hijos cobran el
   lugar de su padre. El crédito mide «no rompió nada» y la calidad del padre, no lo que hizo el operador. El ruido de 4 episodios
   es moderado (concordancia de orden con 100 episodios 0.64–0.77; 32 episodios: 0.8–0.9) y no explica el sesgo.

**Diseño (`build/neat_snn_F1n`, md5 3ee8706b en mullo; el piloto usó `neat_snn_F1p`, md5 eabc9a49, idéntico en el camino pareado).**
- Crédito pareado `--credit par`: cada hijo sin cruce se compara con su padre evaluado en los MISMOS episodios de esa generación
  (la copia élite si el padre siguió como élite; si no, el padre se reevalúa: ~3.5 evaluaciones extra por generación, que cuentan en
  el presupuesto). Hijo idéntico (diferencia exactamente 0) = neutro: no cuenta. Recompensa 1 si mejora, 0 si empeora. Sin linaje.
  Los hijos con cruce no dan crédito (no tienen un padre único). Registro por generación y operador en `par.csv`.
- Selector `ppm`: tasa de éxito por operador en las últimas 100 aplicaciones no neutras, encogida hacia la tasa media (10
  aplicaciones equivalentes); objetivo = emparejamiento de probabilidades (piso 0.01); la mezcla se mueve 5 % por generación desde
  la VIGENTE hacia el objetivo (la partida pesa 0.95^g: 0.6 % a la generación 100). Varios operadores pueden quedar altos a la vez.
- Presupuesto igualado por evaluaciones: `--max-evals 150020` (= 20 × 7501, lo de 7500 generaciones sin crédito pareado).
- Parámetros fijados antes de mirar resultados (sin afinar): `--pmin 0.01 --beta 0.05 --aos-window 100 --ppm-k 10`.

**Verificación (mullo).** Sin `--credit par` ni `--selector ppm` el binario reproduce bit a bit a `neat_snn_F2e` (static, mw, ap y
pm; péndulo 200 gens y Hopper 80). Con crédito pareado: alargar una corrida y cortarla a mitad (kill) y reanudar dan archivos
idénticos a la corrida directa; `--max-evals` termina en la generación que alcanza el tope con sonda, punto de control y examen.
Piloto `F1Npiloto` (ppm desde 1/11, aleatorias 1, 3 y 5; semillas 701–703; 1500 gens; 3 robots): sólo para revisar criterios 1 y 2
antes de xi, no se reporta como resultado.

**Pregunta abierta antes de lanzar: ¿hace falta crédito retrasado?** Con la genealogía del piloto (`lineage.csv`) se calcula por
operador: (a) éxito inmediato pareado, (b) tamaño medio de la mejora, (c) crédito retrasado = fracción de sus hijos no neutros con
descendientes en el cuartil superior de la población 25 generaciones después. Regla: si el orden de los operadores por (c) difiere
del de (a) (Spearman < 0.5 en algún robot), se agrega en xi un brazo con crédito retrasado antes de lanzar; si no, se lanza sólo ppm.
El brazo retrasado ya está programado y verificado (`--credit pardelay --delay 25`: el hijo no neutro cobra 1 si algún genoma del
cuartil superior desciende de él 25 generaciones después, 0 si no; mismo selector `ppm`; reanudación idéntica; sin él, el binario
reproduce bit a bit a F2e y a F1p) como `ppmd` en `scripts_f1_par.sh`; se lanza sólo si la regla lo pide.

**Cambio tras el piloto 1 (1 dic, 15:30; sólo se miraron las mezclas, no el rendimiento).** Con reparto proporcional a la tasa
de éxito, el AOS sí olvida la partida (correlación entre partidas: péndulo 0.84, Hopper 0.96) y la mezcla difiere entre robots (0.74),
pero queda casi en 1/11 (todos los operadores entre 5 y 13 %): las tasas van de 0.21 a 0.45 y el reparto proporcional comprime esa
diferencia (la crítica de Thierens 2005 al emparejamiento de probabilidades). En el péndulo eso deja agregar neurona en ~9 %, como
1/11, que se infla. Cambio: objetivo ∝ exp((tasa / tasa media − 1) / 0.15) (`--ppm-temp 0.15`): una tasa 30 % sobre la media da
7 veces más probabilidad; no se estandariza por la dispersión entre operadores (lo que hacía que el MW amplificara ruido), así que
con tasas iguales la mezcla queda pareja; la diferencia es relativa, así sirve igual para el crédito inmediato (tasas ~0.3) que para
el retrasado (~0.05). Temperatura fijada sin mirar rendimiento. Brazos: `ppme` (pareado) y `ppmed` (retrasado). Binario
`neat_snn_F1n` md5 275fb2d2 (con `--ppm-temp 0` reproduce a F1p; sin las opciones nuevas, a F2e; reanudación idéntica). Piloto 2
(`F1Npiloto2`, 72 corridas): péndulo a presupuesto completo (control de cordura contra 1/11 y Optuna fijas de F1P20 en las mismas
semillas 701–703, sin valor de prueba con n 3), Hopper y Walker a 2500 generaciones (criterios 1 y 2).

**Piloto 1 completo (1 dic, 18:30; 36/36, `analysis/f1n_piloto.py --prefix F1Npiloto`).** Crédito retrasado contra éxito inmediato
pareado: Spearman 0.92 (péndulo), 0.90 (Hopper), 0.95 (Walker): **por la regla, el retraso no reordena y no se agrega brazo
retrasado** (`ppmed` sigue en el piloto 2 sólo como registro). Mezcla final de `ppm`: olvida la partida (0.86 / 0.97 / 0.98), pero
es casi pareja en los tres robots (correlación entre robots 0.64–0.93; único cambio claro: perturb_w 3–5 %). Hallazgo: con el
crédito justo, el orden de éxito por operador es casi el mismo en los tres robots (arriba i_offset, add_conn, del_node; abajo
perturb_w, flip, neuron_type); lo que sí cambia por robot es el tamaño de la mejora (perturb_w: la menor tasa de éxito pero
saltos de 0.92 en Hopper contra 0.46 en el péndulo, relativo a la mejora típica). Examen a 1500 generaciones (no comparable con las
fijas de 7500): péndulo 10–28 s, cerca de 1/11; agregar neurona queda en 8–10 %.

**Piloto 2 (1 dic, 22:40; 68/72, faltan 3 de `ppmed` y 1 de `ppme` en el péndulo).** `ppmed` (retrasado) no olvida la partida
(0.59 / 0.44 / 0.67): fuera. `ppme` olvida la partida (0.93 / 0.98 / 0.93) pero termina en la misma mezcla en los tres robots
(correlación entre robots 0.85–0.98; i_offset 20–40 %, del_node 10–40 %, casi todo lo demás en el piso de 1 %): **no cumple el
criterio 2**. Examen del péndulo a presupuesto completo (n 2–3): a1 17.8, uni 37.2, a3 36.0, a5 39.2 s (1/11 11.3, Optuna 43.2).
Curva reservada a ~g2500: Hopper 4–8 m contra 10.8 de 1/11 y de Optuna (daña), Walker 4.7–8.6 m contra 5.6 de 1/11 (empata).
Orden de "éxito × tamaño" por operador también casi igual entre robots: el tamaño de la mejora no rescata la diferencia.

**Decisión del autor (1 dic, 23:15).** Se asume que el AOS sin estado que aprende del efecto hijo por hijo llegó a su límite: con
crédito justo la señal ordena los operadores igual en los tres robots, así que cualquier AOS de esa clase (MW, AP, ppm) los lleva a
la misma mezcla; ayuda donde la partida es mala (péndulo) y no donde 1/11 ya es casi la mejor (Hopper, Walker). **La versión final
de la fase 1 es AP (`ap_ranklin_b08`)**; `ppm`/`ppme` quedan como registro (con la causa del límite) y no van a xi. Después, fase 2
(AOS con estado), cuyo diseño se conversa con la lectura de la prueba de espacio (sección 25).

**Tanda en xi (`scripts_f1_par.sh`, `TANDA=xi ARMS="ap fija"`).** Camino 2, semillas 701–710, 3 robots. Partidas: 1/11, Optuna
(péndulo y Hopper) y las 5 aleatorias. Brazos: `ap` (ap_ranklin_b08) desde cada partida (200 corridas) y las fijas 1/11 y Optuna
(50); las fijas aleatorias y el MW desde ellas ya están en xi (`C3P20`, mismas semillas y máquina). 250 corridas. Lectura por la
regla de la sección 17 (AOS / fija de la misma partida y AOS / caso 2), con AP en el lugar de `mw_ranklin_e2`.
Binario: `build/neat_snn_F1s`, el mismo de las fijas y del MW ya corridos (`C3P20`, `C3P150`, `F0_casos`), así AP queda pareado sin
recompilar. **Camino 1 con AP** (`scripts_f1_cierre.sh`, `AOS=ap`, población 150, 1000 gens, semillas 101–110): `TANDA=casos12` en
xi (AP desde 1/11 y desde Optuna v2, carpetas `F0_casos_<robot>/<env>/ap_caso1`, `ap_caso2v2`; 60 corridas) y `TANDA=caso3` en la
máquina donde está cada fija aleatoria (xi semillas 101–106, 90 corridas; mullo 107–110, 60 corridas; carpetas `alea<k>__ap`).
Con esto quedan los 2 caminos × 3 casos × 3 robots, fijas y AP.

**Regla (en este orden).**
1. Olvida la partida: correlación media de la mezcla final (gen ≥ 5000) entre partidas del mismo robot ≥ 0.8 en los tres robots.
2. Lee el entorno: la mezcla depende del robot más que de la semilla (separación > 1, permutación p < 0.05) y NO es la misma forma
   en los tres (correlación media entre robots < 0.8, la de Optuna es 0.70).
3. Rendimiento (examen, pareado por semilla): peor celda (robot × partida) contra la fija de Optuna (péndulo y Hopper) y 1/11
   (Walker) mejor que la de AP y la del MW; y ninguna celda bajo 1/11 con IC entero bajo 1.
Un AOS que no cumple 1 y 2 no se evalúa por 3. Si ppm cumple 1 y 2 pero no 3, se reporta así: adapta, pero adaptar no rinde con
este crédito.

### 25.1 Resultado de las ramas y desviación (7 dic 2026)

Desviación: el 2 dic, por pedido del autor (usar la mitad de mullo y dejar sólo lo prometedor), por robot y punto se siguieron hasta
10 semillas sólo el control y las 8 mezclas mejor ubicadas en la lectura parcial (lista en `neat-snn/logs/F2R_prometedoras_20261202.txt`);
las otras 20 quedaron con 4–7 semillas. La regla sólo usa las 3 mejores, que están completas. Lectura final (`analysis/f2_ramas_lectura.py`,
252 corridas de la tanda recortada, 0 fallos; razón pareada contra seguir con la mezcla del caso 2, IC 95 % por remuestreo, n 10):

| robot | punto | mejores cambios | cambios con IC entero bajo 1 |
|---|---|---|---|
| péndulo | 25 % | baja_del_node ×1.10 [1.02, 1.18], baja_tau ×1.09 [1.03, 1.15], sube_toggle ×1.07 [0.99, 1.15] | 0 de 27 |
| péndulo | 50 % | a1 ×1.08 [1.02, 1.16], baja_tau ×1.06 [1.02, 1.12], sube_add_node ×1.06 [1.01, 1.11] | 1 de 27 |
| Hopper | 25 % | otra ×1.10 [1.00, 1.23], sube_del_node ×1.08 [0.98, 1.19], baja_add_conn ×1.07 [1.01, 1.15] | 4 de 28 |
| Hopper | 50 % | sube_perturb_w ×1.05 [0.98, 1.13], otra ×1.02, baja_i_offset ×1.02 | 12 de 28 |
| Walker | 25 % | a5 ×1.10 [0.96, 1.27], sube_perturb_w ×1.05, sube_flip ×1.03 | 10 de 26 |
| Walker | 50 % | baja_reassign_w ×1.03 [0.96, 1.11], baja_perturb_w ×1.02, baja_del_conn ×1.02 | 2 de 23 |

El espacio aparente es de 5–10 % en el péndulo y en Hopper desde el 25 %, y nulo en Walker; son los mejores de 27 comparaciones con
10 semillas, así que están inflados por selección. Falta la confirmación (sección 27).

## 27. Confirmación de las ramas con semillas nuevas (escrita el 7 dic 2026, antes de lanzar en xi)

**Pregunta.** ¿Alguno de los cambios de mezcla a mitad de corrida de la sección 25 mejora de verdad a seguir con la mezcla del caso 2?
Y si mejora, ¿es por cambiar a mitad de corrida o porque esa mezcla ya era mejor desde el inicio?

**Diseño** (`neat-snn/scripts_f2_confirma.sh`, todo en xi, binario `neat_snn_F1s`, que con mezcla fija es bit a bit igual al de las ramas).
Población 20, 7500 generaciones, semillas 721–740 (20 nuevas). Como xi no reproduce a mullo semilla a semilla, las bases se rehacen en xi:
el caso 2 corre hasta la generación 3750 guardando una copia de cada punto de control, y las ramas del 25 % y del 50 % salen de las
copias de las generaciones 1875 y 3750 (verificado: reanudar desde la copia da el mismo resultado bit a bit que el método de la sección 25).
Brazos: control (`p25__igual`, `p50__igual`), las 3 mejores mezclas por robot y punto de la tabla 25.1 (en el péndulo al 50 % se agrega
`baja_del_node`, segunda por estimación pero con sólo 4 semillas por el recorte), y cada mezcla candidata fija desde la generación 0
(`ini__<mezcla>`; su control es `p50__igual`, que equivale al caso 2 corrido entero). 60 bases + 500 continuaciones + 320 corridas
desde el inicio = 880 corridas. Medida: examen de 100 episodios, razón pareada por semilla contra el control, IC 95 % por remuestreo.

**Regla.**
1. Un cambio queda confirmado si su razón contra el control del mismo punto tiene el IC entero sobre 1 con las 20 semillas nuevas.
2. Para cada cambio confirmado se mira `ini__<mezcla>` contra el caso 2 entero: si la mezcla fija desde el inicio rinde igual o más
   que el cambio a mitad de corrida, lo que existía era una mezcla fija mejor (el afinado quedó corto), no una ventaja de cambiar; si
   el cambio a mitad de corrida supera a las dos fijas (caso 2 y la candidata desde el inicio) con IC sobre 1, hay espacio para un AOS
   que cambie la mezcla en el tiempo.
3. Si ningún cambio cumple 1, en tarea fija no hay nada que ganar cambiando la mezcla: resultado negativo con causa demostrada.

### 27.1 Resultado de la confirmación (14 dic 2026; xi, 880/880, semillas 721–740, 20 pares por celda; `analysis/f2_confirma_lectura.py`, `results/f2_confirma_xi.csv` en xi)

Cambio de mezcla a mitad de corrida contra seguir igual (control del mismo punto):

- Péndulo (control 37.0 s de 50): p25 baja_del_node ×1.03 [0.96, 1.10], baja_tau ×1.03 [0.98, 1.08], sube_toggle ×1.03 [0.97, 1.09];
  p50 a1 ×1.01, baja_del_node ×1.02, **baja_tau ×1.06 [1.01, 1.11]**, sube_add_node ×1.01.
- Hopper (12.0 m): p25 baja_add_conn ×0.94, otra ×0.99, sube_del_node ×1.02; p50 baja_i_offset ×1.02, otra ×1.01, sube_perturb_w ×1.04
  (todos los IC incluyen 1).
- Walker (12.8 m): p25 **a5 ×1.09 [1.01, 1.20]**, sube_flip ×0.99, sube_perturb_w ×1.01; p50 ×0.96–0.99.

La misma mezcla fija desde el inicio, contra el caso 2 entero: péndulo baja_tau ×1.03 [0.97, 1.09] (38.1 s; con el cambio en g3750
39.3 s), baja_del_node ×1.00, sube_toggle ×1.03, a1 ×0.09; Hopper **sube_del_node ×1.19 [1.03, 1.43]** (14.3 m), **baja_i_offset
×1.18 [1.02, 1.42]** (14.2 m), baja_add_conn ×1.15 [0.97, 1.39]; Walker a5 ×1.15 [0.97, 1.38] (14.6 m; con el cambio en g1875 14.0 m),
sube_flip ×1.09, baja_perturb_w ×0.74 [0.59, 0.90].

Lectura:
1. De 19 cambios confirmados, 2 quedan con IC sobre 1 (péndulo p50 baja_tau, Walker p25 a5); por azar se espera cerca de 1. El de
   baja_tau repite el tamaño de la primera lectura (×1.06 las dos veces); los otros 8 que habían salido sobre 1 con 10 semillas se
   desinflaron (maldición del ganador). El espacio por cambiar la mezcla a mitad de corrida es a lo más 6–9 %.
2. En los dos casos que confirman, la misma mezcla fija desde el inicio rinde igual o más (Walker a5 14.6 m fija contra 14.0 m con
   cambio; péndulo baja_tau 38.1 contra 39.3 s, diferencia dentro del ruido). No hay evidencia de que convenga CAMBIAR la mezcla
   durante la corrida: lo que hay son mezclas fijas algo mejores que el caso 2.
3. En Hopper el caso 2 (Optuna de 30 pruebas) no era la mejor mezcla fija: dos variantes suyas rinden ×1.18–1.19 desde el inicio.
   El afinado de población 20 quedó corto en Hopper; no cambia la conclusión sobre el AOS.

Por la regla de la sección 25 formalmente «hay espacio» (alguna confirma), pero chico y explicable por una mezcla fija: la cota para
un AOS con estado sobre la mejor mezcla fija queda en cerca de 0–6 %.

## 28. Subida: un cambio de terreno a mitad de la evolución (escrita el 7 dic 2026, antes de lanzar la prueba de espacio)

**Motivo.** Un AOS sólo puede superar a la mejor mezcla fija si conviene cambiar la mezcla durante la corrida (sección 25). En las
tres tareas la tarea no cambia y el espacio medido es chico o nulo. La literatura de AOS justifica la adaptación con problemas que
cambian; aquí se prueba el caso más simple y visible: el robot evoluciona en piso plano y en la mitad de la corrida el piso se inclina
y tiene que subir. Elección del autor (7 dic): subida, porque el cambio se ve; se descartó debilitar un motor porque no se ve.

**Qué es la subida.** Sufijo `_sl<k>` en el nombre del entorno (k = décimas de grado; `mjhopper_h0_sl50` = 5°), sólo en péndulo, Hopper
y Walker. Se implementa girando la gravedad del modelo MuJoCo de la librería: g = (−g sen a, 0, −g cos a), o sea avanzar es subir; en
el péndulo queda el riel inclinado. La observación, la condición de término y la recompensa quedan en el marco del piso (la velocidad
de avance se mide a lo largo de la pendiente). No es un entorno de librería: es una variante nuestra y se reporta como experimento de
readaptación, aparte de la tabla de las fases 0 y 1. Todo lo demás es el fenotipo congelado, incluida la calibración de la
normalización (la del entorno plano). Binario `build/neat_snn_F3` (md5 cfe5f03b): sin el sufijo es bit a bit igual a `neat_snn_F2e`
(gen.csv y campeón, tres robots); una corrida en plano reanudada con el entorno inclinado conserva idéntica la parte en plano y
aplica la pendiente desde la reanudación (verificado con 30°: el mejor de la generación cae de 213 a −26).

**Protocolo.** Camino 2 (población 20, 2 especies, 7500 generaciones), que es donde la mezcla importa. La parte en plano son las bases
del caso 2 de la sección 25 (`F2R_<robot>/<env>/p50_base`, generación 3750, semillas 711–740, mullo). Desde esa población se continúa
en subida hasta la generación 7500. Lanzador `neat-snn/scripts_f3_subida.sh`, carpetas `runs_cluster/F3_<robot>/<env>_sl<k>/<brazo>/`.

**Paso 1, ángulo por robot (el ángulo es el único ajuste por robot, igual que la ganancia en la fase 0).** Dos mediciones:
caída inmediata (`TANDA=caida`: los 30 campeones de la generación 3750 evaluados en 50 episodios por pendiente, de 0.5° a 8°,
`results/f3_caida.csv`) y piloto de recuperación (`TANDA=piloto`, semillas 736–740, ángulos 3°, 5° y 8°: `cont` = la población sigue
en subida con la mezcla del caso 2; `cero` = evolución desde cero en subida con las 3750 generaciones que quedan). Regla, escrita
antes de leer el piloto: se elige el ángulo MAYOR (el más visible) que cumpla (a) caída inmediata media a 60 % o menos del nivel en
plano y (b) recuperación: mediana del examen final de `cont` de al menos 50 % del examen en plano de los campeones de la generación
3750 de esas semillas. Si ninguno de los tres cumple (b), se toma el mayor con recuperación de al menos 30 %; si tampoco, se amplía
el piloto hacia ángulos menores y se le informa al autor que el cambio visible no es recuperable. `cero` es informativo: dice cuánto
vale lo evolucionado en plano.

**Paso 2, prueba de espacio (`TANDA=espacio`, semillas 711–720).** Desde la población de la generación 3750, en subida, se continúa
con las 29 mezclas de `data/rates/ramas_<robot>.txt` (`m_igual` = control: seguir con la mezcla del caso 2). Referencias: `plano`
(seguir sin subida: cuánto costó el cambio) y `cero`. Regla: hay espacio en un robot si alguna mezcla supera al control por al menos
×1.10 con el IC entero sobre 1, se confirma con semillas nuevas (721–735, las 3 mejores por robot, IC sobre 1), y no es una de las
mezclas confirmadas en plano por la sección 27 (si lo es, la ganancia no viene del cambio de terreno). Si no hay espacio en ningún
robot, la subida se cierra: junto con la sección 27 es un resultado negativo con dos pruebas.

**Paso 3, sólo si hay espacio: AOS con estado.** AP con un detector de cambio: cuando el cuartil superior de la población cae de
golpe, la mezcla vuelve a explorar y se reaprende. Se compara, en corridas completas (plano hasta 3750 y subida hasta 7500), contra
la mezcla fija del caso 2 y contra AP sin detector, que es el AOS sin estado de la fase 1. El diseño concreto y su regla se escriben
antes de lanzarlo, con la lectura del paso 2 a la vista.

**Caída inmediata (7 dic, 30 campeones por robot, razón media contra plano).** Péndulo: 1° 0.76, 1.5° 0.48, 2° 0.27, 3° 0.09, 5° 0.04.
Hopper: 2° 0.84, 3° 0.68, 4° 0.58, 5° 0.46, 8° 0.24. Walker: 1° 0.79, 1.5° 0.51, 2° 0.23, 3° 0.07, 5° −0.10. Los campeones de plano
son frágiles: 1.5–2° ya los deja a la mitad en el péndulo y en Walker. Por eso el ángulo se decide por lo que la evolución logra
recuperar (piloto), no por la caída inmediata.

### 28.1 Piloto de la subida y desviación de la medida (7 dic 2026, 21:00; 90/90 corridas, 0 fallos)

**Problema de medición encontrado al leer.** El campeón que se examina (`best_genome.txt`) es el mejor de TODA la corrida, y en las
continuaciones `cont` ese máximo casi siempre es un genoma de la parte en plano (su puntaje de entrenamiento en plano no lo supera nadie
en subida). El examen final de `cont` medía entonces a un campeón de plano puesto en subida (péndulo a 3°: 2.1 s), aunque la población
sí se había adaptado (curva reservada 39 s). Verificado reevaluando: el campeón de `cont` s736 rinde 6601 en plano y 2388 en subida; el
de `cero`, 900 en plano y 5934 en subida. **Desviación:** en la subida la medida es (a) la curva reservada en el entorno vigente
(columna `probe_gen_best` de `test.csv`, mejor de la generación en 20 episodios reservados; media de las últimas 3 sondas) y (b) desde la
prueba de espacio, el examen del campeón elegido por reevaluación en subida (`--reeval-top 10`: los 10 mejores de la última población y
el mejor histórico, 30 episodios nuevos, examen de 100 en `generalization_reeval.txt`), que descarta a los campeones de plano. Agregado
al lanzador para todas las corridas de la subida.

**Lectura con la curva reservada** (mediana de 5 semillas; plano = mismas semillas en g3000–3750):

| robot | plano | 3°: cont (g4125 → fin) / cero | 5° | 8° |
|---|---|---|---|---|
| péndulo (s) | 39.0 | 32.0 → 39.1 / 36.5 | 31.3 → 34.2 / 34.1 | 14.3 → 22.6 / 15.5 |
| Hopper (m) | 10.1 | 9.8 → 13.3 / 10.3 | 10.5 → 13.6 / 8.8 | 8.4 → 13.2 / 12.2 |
| Walker (m) | 9.2 | 10.8 → 11.4 / 8.4 | −0.1 → 2.4 / −0.1 | −0.1 → 0.8 / −0.1 |

**Ángulo por la regla** (caída inmediata ≤ 60 % y fin de `cont` ≥ 50 % del plano, el mayor que cumpla; la recuperación se mide con la
curva reservada por lo de arriba): péndulo 8° (caída 0.04, recuperación 22.6 / 39.0 = 0.58), Hopper 8° (0.24; 1.31), Walker 3° (0.07;
1.24; a 5° queda en 2.4 / 9.2 = 0.26: subir 5° no se recupera). Observaciones: la población se adapta rápido (el péndulo a 3° y 5°
recupera 80 % en 375 generaciones; Hopper y Walker a 3° casi no caen en la curva), y lo evolucionado en plano sirve (péndulo 8°: `cont`
22.6 contra `cero` 15.5 con las mismas generaciones). Con esos ángulos se lanza la prueba de espacio (930 corridas).

## 29. Cambios que piden otro operador: signo y gravedad (escrita el 7 dic 2026, 21:30, antes de lanzar)

**Motivo** (conversado con el autor): la subida probablemente sólo pide reajustar pesos, y la mezcla de siempre ya trae de sobra ese
grupo. Para que un AOS tenga espacio, el cambio tiene que volver útil a **otro** grupo de operadores. Se prueban dos cambios visibles,
cada uno con su grupo predicho (elección del autor: «probemos 1, 2»; la subida queda pausada con su piloto como registro).

| cambio | péndulo | Hopper y Walker | grupo que debería volverse útil |
|---|---|---|---|
| signo | motor del carro invertido (`mjidp_inv`) | caminar hacia atrás (`_bk`: `forward_reward_weight = −1`, argumento del constructor de Gymnasium v5) | signo: `flip_polarity`, `toggle` |
| gravedad | gravedad de la Luna, 0.17 g (`mjidp_gv17`) | gravedad de Marte, 0.4 g (`_gv40`) | dinámica de la neurona: `neuron_type`, `i_offset`, `tau` |

Grupos de operadores (orden del portafolio): pesos = perturb_w, reassign_w; estructura = add_conn, add_node, del_conn, del_node; signo =
toggle, flip_polarity; dinámica = neuron_type, i_offset, tau. La gravedad del péndulo es la de la Luna porque con la de Marte casi no
cambia nada (campeones de g3750 a 0.95 de su nivel: con menos gravedad cae más lento); con la Luna quedan a 0.62. Caída inmediata de
los campeones de g3750 (semillas 711–713): péndulo invertido 8000 → 40 (se cae al instante); Hopper y Walker hacia atrás: el puntaje
cambia de signo exacto; Marte: Hopper a 0.07–0.16 y Walker a 0.13–0.52 de su nivel.

**Código.** Sufijos `_gv<k>`, `_inv`, `_bk` en `include/neat/slope.hpp` (junto con `_sl<k>`); binario congelado `build/neat_snn_F3b`
(md5 d8b8de46). Verificado: sin sufijo es bit a bit igual a `neat_snn_F2e` (gen.csv y campeón, tres robots) y con `_sl30` igual a
`neat_snn_F3`; humo desde las bases reales de g3750 con los seis cambios: el mejor de la generación cae al cambiar y empieza a subir,
y la reevaluación final elige campeones del entorno nuevo (Hopper hacia atrás: el campeón histórico da −1816 en el examen, el
reevaluado +29).

**Diseño** (`neat-snn/scripts_f3_cambios.sh`, mullo completo, 275 corridas a la vez × 2 hebras). Desde la población del caso 2 en la
generación 3750 (`F2R_<robot>/<env>/p50_base`, semillas 711–720), con el entorno cambiado, hasta la generación 7500, con 33 mezclas
(`data/rates/cambio_<robot>.txt`: las 29 de la sección 25 más 4 por grupo, `g_pesos`, `g_estructura`, `g_signo`, `g_dinamica`, cada
grupo ×3 y renormalizado) y `cero` (desde cero en el entorno cambiado, 3750 gens). Control = `m_igual` (seguir con la mezcla del caso 2).
2040 corridas. Medida: examen del campeón reevaluado en el entorno cambiado (`generalization_reeval.txt`) y curva reservada; `ops.csv`
queda para ver qué operadores crean a los hijos que mejoran después del cambio.

**Predicciones** (escritas antes): tras el cambio de signo, `g_signo` y `sube_flip` superan al control; tras la gravedad, `g_dinamica`
(o `sube_tau`, `sube_neuron_type`, `sube_i_offset`) supera al control. **Regla.** Hay espacio en un cambio y robot si alguna mezcla
supera al control por al menos ×1.10 con el IC 95 % entero sobre 1 (examen reevaluado, pareado por semilla, n 10); se confirma con
semillas nuevas (721–735, bases ya en mullo) para las 3 mejores. Que la ganadora sea la del grupo predicho es la lectura fuerte (el
cambio pide ese operador); si gana otra, se reporta como espacio sin el mecanismo predicho. Si no hay espacio en ningún cambio ni robot,
se reporta como resultado negativo junto con las secciones 25 y 27. Sólo con espacio confirmado se diseña el AOS con estado.

### 29.1 Parcial y corte de la gravedad (8 dic 2026, 12:00)

Con 1020 de 2040 corridas (4–6 semillas por celda) las predicciones no se cumplían: las mezclas que suben el grupo predicho rendían
igual o peor que el control en 4 de 6 celdas (péndulo motor invertido `sube_flip` ×0.92; Hopper hacia atrás `g_signo` ×0.53; péndulo
Luna `g_dinamica` ×0.92, `sube_tau` ×0.81; Hopper Marte `g_dinamica` ×0.76); única señal a favor: Walker hacia atrás `g_signo` ×1.27
[0.96, 1.67] (n 5). En Walker Marte 7 mezclas muy distintas superaban al control (n 4): se lee como control con mala suerte. La
población se readapta con la mezcla de siempre (péndulo invertido 37.2 s, Luna 41.9 s). **Decisión del autor (8 dic): se cortan las
corridas de gravedad** (quedan 513 de 1020 terminadas, como registro); las de signo siguen hasta completar (tmux `F3_signo`).

## 30. Portafolio v2: operadores que hagan sentido para un AOS (escrita el 8 dic 2026, antes de lanzar)

**Motivo.** Lectura de SNAP-NEAT (Kohl, tesis UT Austin 2009, cap. 7): el AOS (Adaptive Pursuit) funcionó eligiendo entre tres formas
distintas de construir la red (mutaciones de NEAT, neurona RBF, neurona en cascada), no entre ajustes parecidos; iguala al mejor
especialista por problema sin saber cuál es, y en el péndulo doble sólo empata con NEAT. Nuestros 11 operadores son ajustes chicos de
utilidad parecida: con cualquier mezcla decente el resultado es el mismo y el crédito por hijo ordena igual en los tres robots. El
autor fijó dos condiciones: el análisis es sobre el AOS (operadores cuya utilidad cambie durante la búsqueda), y todos los robots
reciben los mismos operadores. Robots: péndulo, Hopper y Walker; Ant sólo si esto resulta.

**Portafolio v2** (`--portfolio v2`, 6 operadores-estrategia, misma definición en todos los robots, 1/6 por defecto):

| operador | qué hace | hipótesis de cuándo sirve |
|---|---|---|
| afinar | mueve 1 o 2 pesos con σ 0.5 (el `perturb_w_fine` existente) | con un buen controlador ya formado |
| sacudir | mueve el 90 % de los pesos con σ 2 (el `perturb_w` clásico) | al inicio y para salir de un estancamiento |
| recablear | al azar: cambia el signo de una conexión, la apaga o prende, o le sortea el peso (flip, toggle, reassign) | piezas presentes pero mal conectadas |
| crecer | al azar: agrega neurona o conexión (add_node, add_conn; agrupados como en SNAP-NEAT) | falta capacidad |
| podar | de una vez borra conexiones apagadas o débiles (magnitud < 0.05 · w_max) y neuronas ocultas sin entrada o sin salida; si no hay, borra la conexión más débil | red inflada sin ganancia |
| neuronas | al azar: cambia el tipo, la corriente de base o una constante de tiempo de una neurona | estructura útil pero respuesta o ritmo inadecuados |

Binario congelado `build/neat_snn_F4` (md5 0130a141): con el portafolio clásico es bit a bit igual a `neat_snn_F3b` (gen.csv y
campeón, tres robots); con v2 una corrida reanudada es idéntica a la directa; los seis operadores se aplican (~1/6 cada uno) y AP corre.

**Prueba 1** (`neat-snn/scripts_f4_operadores.sh`, `TANDA=p1`): camino 2 (población 20, 2 especies, 7500 generaciones), semillas
701–710, pareadas con las referencias del portafolio clásico ya corridas en mullo (`F1P20`: `ref_uniforme`, `ref_optuna20`,
`ap_ranklin_b08`). Brazos: `v2_uni` (1/6 fijo), seis especialistas `v2_esp_<operador>` (ese operador al 50 %, los demás al 10 %),
`v2_ap` (el AP de la fase 1 partiendo de 1/6) y `v2_apx` (AP con crédito por valor extremo). 270 corridas.

**Qué se mide y regla** (escrita antes de leer):
1. *Utilidad por etapa* (`ops.csv` de `v2_uni`): por operador y cuarto de la corrida, fracción de hijos que mejoran y mejora máxima.
   Hay base para un AOS si, dentro de un robot, el orden de los operadores cambia entre el primer y el último cuarto (correlación de
   rangos bajo 0.5) en al menos dos robots.
2. *Especialistas*: examen final y curva reservada al 25, 50 y 100 % de cada especialista contra `v2_uni`. Hay base si el mejor
   especialista al 25 % no es el mejor al 100 %, o si los especialistas se separan entre sí con IC que no se cruzan.
3. *AOS*: `v2_ap` y `v2_apx` contra `v2_uni` (pareado) y contra el nivel del caso 2 clásico. El AOS «logra algo» si supera a
   `v2_uni` con IC entero sobre 1 en al menos dos robots sin quedar bajo el caso 2 clásico.
Según lo que salga se itera sobre los operadores (definición, tamaños de paso, agrupación) o sobre el crédito; cada vuelta se anota
aquí antes de lanzarse. Si tras las vueltas ni 1 ni 2 muestran base, el portafolio se descarta y la tesis queda con lo demostrado.

### 30.1 Resultado de la prueba 1 y vuelta 2 (9 dic 2026, escrita antes de lanzar)

**Prueba 1 (270/270, 0 fallos; `analysis/f4_lectura.py`).** El portafolio v2 rinde muy por debajo del clásico en los tres robots:
`v2_uni` péndulo 3.9 s (1/11 clásico 14.1, Optuna 38.3), Hopper 4.7 m (12.8), Walker 7.4 m (12.5). Regla 1 (la utilidad cambia con la
etapa): no se cumple, correlación de rangos entre el primer y el último cuarto 0.94 / 1.00 / 0.83, y «afinar» es siempre el primero
(el crédito por tasa de mejora premia al que menos cambia, como se anticipó). Regla 2 (especialistas): se separan poco; Hopper
`v2_esp_neuronas` x1.84 [1.31, 2.63] y `v2_esp_podar` bajo la base en péndulo (x0.68 [0.53, 0.85]) y Walker (x0.72 [0.56, 0.95]).
Regla 3: ningún AOS supera a `v2_uni` (v2_ap x0.83 / 0.79 / 0.73; v2_apx x1.17 / 0.73 / 1.08, todos los IC incluyen 1).

**Causa (defecto de diseño de los operadores, no evidencia sobre el AOS).** «podar» borra demasiado: con umbral 0.05 · w_max
(magnitud < 1) y, si no hay nada bajo el umbral, borrando igual la conexión más débil, cada aplicación quita al menos una conexión
con tasa 1/6, mientras «crecer» agrega una conexión con tasa 1/12. En el péndulo las redes pasan de 36 conexiones iniciales a 5–13
en toda la corrida (el clásico 1/11 tiene 17–100 a la generación 2000); el especialista de crecer es el único que mantiene 20–60 y
el de mejor récord de entrenamiento.

**Vuelta 2 (`TANDA=p2`, binario `build/neat_snn_F4b`, md5 a0e60f93; por defecto idéntico a F4).** Flag nuevo `--prune-fallback 0`:
si no hay peso muerto, «podar» no se aplica (se sortea otro operador). Tres umbrales de poda: `--prune-frac` 0.05, 0.01 y 0 (con 0
sólo borra conexiones apagadas y neuronas sueltas). Brazos: `v2b_uni_p05 / _p01 / _p00` (1/6 fijo) y `v2b_ap_p05 / _p01 / _p00`
(AP de la fase 1 desde 1/6). Camino 2, semillas 701–710, péndulo / Hopper / Walker, 180 corridas; los fijos corren primero.

**Reglas.** (a) Portafolio sano: se elige el umbral con mejor peor robot de `v2b_uni` contra el 1/11 clásico (F1P20 `ref_uniforme`,
mismas semillas); se considera sano si en ningún robot el IC de esa razón queda entero bajo 1. (b) Si ninguno es sano, la vuelta 3
revisa las tasas relativas de crecer y sacudir antes de volver a medir AOS. (c) Con el umbral elegido vale la regla 3 de la sección 30
para su brazo AP.

### 30.2 Resultado parcial de la vuelta 2 y vuelta 3 (9 dic 2026, 19:40, escrita antes de lanzar)

**Vuelta 2 (péndulo 60/60, Hopper 49/60, Walker 21/60).** Corregir «podar» no deja sano el portafolio: `v2b_uni` péndulo 4.8 / 5.2 /
5.4 s (umbral 0.05 / 0.01 / 0; 1/11 clásico 14.1, Optuna 38.3), Hopper 5.6 / 5.8 / 8.8 m (clásico 12.8), Walker parcial 5.5–7.3 m
(12.5). Regla (a): ningún umbral es sano (IC bajo el clásico en Hopper y Walker). La utilidad por operador no cambia con la etapa
(correlación de rangos 1.00 en los tres robots). AP: péndulo 4.4–10.6 s, Hopper 1.6–4.1 m; **AP pone 75–85 % en «podar» desde el
primer cuarto de la corrida** (el crédito por rango premia al operador que menos altera al hijo) y la red pierde conexiones (péndulo
5–28 al final). En la mezcla uniforme las curvas se degradan después de la generación ~1000 (mejor de la generación 1296 -> 439) con
7–11 neuronas ocultas y 17–25 conexiones; la mezcla clásica «pesos» mantiene 2 ocultas y 31–42 conexiones y llega a 36 s.

**Vuelta 3 (una sola pregunta: ¿el portafolio v2 puede llegar al nivel clásico con una mezcla fija razonable?).** Brazo `v2b_pes_p00`:
umbral 0, mezcla fija afinar 0.15, sacudir 0.40, recablear 0.12, crecer 0.04, podar 0.04, neuronas 0.25 (traducción de la mezcla
clásica «pesos»), camino 2, semillas 701–710, 3 robots, 30 corridas. Regla: si en el péndulo queda al nivel de `ref_pesos` (IC de la
razón incluye 1) el portafolio es viable y lo que falla es 1/6 como partida y el crédito; si no, el portafolio v2 se descarta.

### 30.3 Resultado de las vueltas 2 y 3 (10 dic, 210/210, 0 fallos): el portafolio v2 se descarta

Examen, 10 semillas (701–710), camino 2. Referencias clásicas (11 operadores, F1P20): péndulo 1/11 14.1 s, `ref_pesos` 35.0 s
(mismas semillas), Optuna 38.3 s, AP 36.6 s; Hopper 1/11 12.8 m, Optuna 13.0, AP 11.1; Walker 1/11 12.5 m, AP 11.2.

| brazo | péndulo (s de 50) | Hopper (m) | Walker (m) |
|---|---|---|---|
| `v2b_uni_p05` | 4.8 | 5.6 | 7.6 |
| `v2b_uni_p01` | 5.2 | 5.8 | 8.5 |
| `v2b_uni_p00` | 5.4 | 9.0 | 9.5 |
| `v2b_ap_p05` | 4.8 | 5.1 | 5.9 |
| `v2b_ap_p01` | 10.6 | 5.3 | 7.2 |
| `v2b_ap_p00` | 4.4 | 6.5 | 7.7 |
| `v2b_pes_p00` | 16.0 | 10.4 | 10.2 |

- Regla de la 30.2: `v2b_pes_p00` en el péndulo debía llegar al nivel de `ref_pesos`. Queda en 16.0 s contra 35.0 s, y su curva
  reservada se degrada durante la corrida (5.7 → 2.0 → 1.4 s). **El portafolio v2 se descarta.**
- Corregir «podar» (sin respaldo, umbral 0) es la mejor variante y aun así queda bajo el 1/11 clásico en Hopper y Walker
  (clásico / `v2b_uni_p00`: ×1.40 [0.97, 2.14] y ×1.45 [1.05, 1.98]).
- El AP no supera a la mezcla uniforme del mismo portafolio en ninguna celda; en cuatro queda bajo ella con IC bajo 1
  (Hopper p00 ×0.57, p01 ×0.59, p05 ×0.50; Walker p05 ×0.63). Pone 75–85 % en «podar» desde el primer cuarto.
- La utilidad por operador no cambia con la etapa de la búsqueda (correlación de rangos entre el primer y el último cuarto: 1.00
  en los tres robots). La condición que justificaba el rediseño (utilidad que cambie durante la corrida) no aparece.

Con esto se cierran las secciones 29 (cambios de entorno) y 30 (operadores nuevos) como resultados negativos.

## 31. Fase 2: crítico con estado de 4 variables (escrito antes de lanzar, 2026-12-10)

**Pregunta del autor.** El crítico de la sección 23 ve 11 variables de estado. ¿Es un estado demasiado grande, que mete ruido? ¿Basta
con las cuatro habituales de la literatura: avance, calidad, estancamiento y diversidad?

**Prueba sin corridas** (mismos datos de la sección 23, validación cruzada por corrida, R² de «estado + mezcla -> progreso»):

| estado | péndulo | Hopper | Walker |
|---|---|---|---|
| 11 variables | 0.48 | 0.37 | 0.26 |
| 7 (avance, calidad, tendencia, tamaño, crecimiento, especies, mudas) | 0.46 | 0.34 | 0.21 |
| 5 (avance, calidad, tendencia, especies, tamaño) | 0.46 | 0.31 | 0.20 |
| 4 (avance, calidad, tendencia, especies) | 0.46 | 0.31 | 0.20 |
| 1 (avance) | 0.24 | 0.18 | 0.13 |

Quitar variables no mejora la predicción (no hay señal de ruido), pero con 4 se pierde poco. Lo que agrega la mezcla sobre el estado:
péndulo +7 a +19 puntos según el estado, Hopper 0 a +3, Walker 0 o negativo, con cualquier tamaño de estado. Con 4 variables la
recomendación cambia más entre el inicio y el final de la corrida (péndulo: coinciden 35 % de las 40 mejores mezclas, contra 57 % con
11); no se sabe si eso es una política más reactiva o un modelo menos estable: se mide con corridas.

**Diseño.** Mismo crítico y mismo binario (`build/neat_snn_F2d`, flag `--critic`, paso 0.5, margen 0.01), entrenado con las mismas
corridas y las mismas mezclas candidatas, pero el modelo sólo puede usar 4 variables: fracción del presupuesto (avance), nivel en
episodios reservados (calidad), tendencia de ese nivel en 4 tramos (estancamiento) y número de especies (diversidad). Las otras 7 se
anulan al entrenar (`analysis/f2_critico_entrenar.py --estado frac,L,trend,species --tag _s4` -> `data/critic/<robot>_c2_s4.txt`); el
binario no cambia. Brazos `crit4_<partida>` con partidas uni, opt (no en Walker), a1, a3, a5; camino 2, semillas 711–720, 140 corridas,
carpetas `runs_cluster/F2P20_<robot>/<env>/crit4_*`, pareadas con `crit_*`, `mw_*` y `fija_*` de la sección 23 en mullo
(`TANDA=crit4 bash scripts_f2.sh`).

**Reglas.**
1. La de la sección 23: el crítico de 4 variables pasa si su peor celda (robot × partida) contra el caso 2 supera a la peor celda del
   AOS sin estado (0.25).
2. Reemplaza al de 11 como AOS con estado de la tesis (por ser más simple) si además no queda bajo `crit` con el IC entero bajo 1 en
   ninguna celda. Si queda bajo en alguna, se mantiene el de 11 y se reporta el de 4 como ablación.
3. Se reporta, con `critico.csv`, cuántas veces mueve la mezcla y si la mezcla final depende de la partida y del momento, para saber
   si el estado chico cambia la política o sólo la predicción.

Expectativa escrita antes: empate con el crítico de 11.

### 31.1 Resultado (14 dic 2026, 140/140, 0 fallos; `analysis/f2_crit_lectura.py`, última sección)

Examen, 10 semillas por celda. crit4 / crit (11 variables): péndulo ×0.94 / 0.97 / 1.04 / 1.09 / **0.93 [0.88, 0.99]** (uni / opt /
a1 / a3 / a5); Hopper ×0.97 / 1.09 / 1.02 / 1.08 / 0.93; Walker ×1.08 / — / 1.11 / 1.14 / 1.02. crit4 / caso 2: péndulo 0.94–1.00,
Hopper 0.96–1.13, Walker 0.90–1.22; todos los IC incluyen 1. crit4 / sin estado con IC sobre 1 en 7 de 14 celdas (péndulo uni ×1.33,
a1 ×1.51, a3 ×1.73; Hopper opt ×1.18, a1 ×1.28, a3 ×1.40; Walker a1 ×1.22).

- Regla 1 (pasa): peor celda contra el caso 2 = 0.90 (Walker a3); el de 11 variables 0.79, el sin estado 0.58 [0.30, 0.87] (péndulo a3, 21.2 contra 36.8 s;
  el 0.25 de la regla venía de una lectura parcial). Se cumple.
- Regla 2 (reemplaza al de 11): no, por una celda (péndulo a5, IC entero bajo 1). Queda como ablación: con 4 variables de estado
  el crítico rinde lo mismo que con 11 en 13 de 14 celdas. Las 7 variables quitadas no aportaban ni estorbaban.

### 31.2 Contra AP, el AOS sin estado definitivo (22 dic 2026; `analysis/figs_critico_ap.py`)

El «sin estado» de las secciones 23, 31 y 32 es MW (mw_ranklin_e2): el crítico se lanzó el 30 nov y AP se eligió el 1 dic (sección 26).
Las tandas del 10 dic repitieron MW; debieron llevar AP. Aquí se compara con las corridas de AP de la fase 1, que no están pareadas: AP en
xi con semillas 701–710 (camino 2) y en xi y mullo con 101–110 (camino 1); crítico en mullo con 711–720 y 521–530. Por eso se remuestrea
cada lado por separado y la lectura es indicativa.

| crit4 / AP | uni | opt | a1 | a3 | a5 | todas |
|---|---|---|---|---|---|---|
| camino 2, péndulo | ×0.98 | ×1.15 | ×1.00 | ×1.13 | ×0.99 | ×1.05 [0.97, 1.14] |
| camino 2, Hopper | ×1.21 | ×1.00 | **×1.18 [1.03, 1.38]** | ×1.12 | ×1.01 | ×1.10 [1.00, 1.21] |
| camino 2, Walker | **×1.28 [1.01, 1.67]** | — | **×1.59 [1.30, 2.03]** | ×1.16 | ×1.18 | **×1.30 [1.14, 1.47]** |
| camino 1, péndulo | ×0.88 | ×1.03 | **×0.79 [0.66, 0.92]** | ×0.95 | ×1.00 | **×0.93 [0.87, 0.98]** |
| camino 1, Hopper | ×0.94 | ×1.03 | ×1.06 | ×0.98 | ×0.98 | ×1.00 [0.94, 1.06] |
| camino 1, Walker | ×0.92 | ×1.07 | ×0.97 | ×0.92 | ×1.02 | ×0.98 [0.91, 1.05] |

En negrita, los IC que no incluyen el 1. Peor celda contra el caso 2 de cada tanda: camino 1 AP 0.90 (0.86 con las siete partidas de la
fase 1), crítico 0.84; camino 2 AP 0.65 (Walker a1), crítico 0.90.

Lectura: frente a AP, el crítico sólo gana con claridad en Walker con recursos limitados, donde AP se aleja de una mezcla (1/11) que ya era
la mejor de Optuna. En el péndulo y Hopper los dos quedan al nivel del caso 2, y con recursos amplios el crítico no aporta. La regla 1
(peor celda sobre la del sin estado) se sigue cumpliendo en el camino 2 y sigue sin cumplirse en el camino 1.

Para cerrarlo falta AP con las semillas del crítico y en la misma máquina: camino 2, 140 corridas. Sin lanzar; espera visto bueno del autor.

## 32. Fase 2 en el camino 1: crítico con estado de 4 variables (escrito antes de lanzar, 2026-12-10)

**Motivo.** La tabla camino × caso × fase tenía un hueco: el AOS con estado que funciona (el crítico) sólo se había corrido en el
camino 2. Decisión del autor: completarlo con el estado simple de la sección 31.

**Crítico.** Mismo procedimiento de las secciones 23 y 31, entrenado con las corridas completas de población 150 × 1000 ya hechas en
mullo (`results/f2_estado_c1.pkl`: péndulo 704, Hopper 647, Walker 640 corridas; 70–75 brazos; semillas 107–110, 401–420 y 501–510),
estado de 4 variables (avance, calidad, tendencia, especies): `analysis/f2_critico_entrenar.py --camino 1 --holdout 521-530 --estado
frac,L,trend,species --tag _s4` -> `data/critic/<robot>_c1_s4.txt`. R² por corrida 0.58 / 0.52 / 0.37. Binario `build/neat_snn_F2d` sin
cambios; verificado con población 150 que predice igual que el modelo (diferencia 0 en péndulo y Hopper). Decide en cada sonda (cada
50 generaciones), paso 0.5, margen 0.01, fija pasado el 80 %.

**Tanda (mullo, `TANDA=crit4 CAMINO=1 S0=521 S1=530 bash scripts_f2.sh`).** Semillas nuevas 521–530 (ninguna corrida del
entrenamiento las usa). Partidas: uni (caso 1), opt (caso 2 = Optuna v2 del camino 1; sus archivos están en xi, se agrega cuando
lleguen), a1, a3, a5 (caso 3). Desde cada partida, en la misma máquina y semillas: `crit4_*` (crítico), `mw_*` (AOS sin estado,
mw_ranklin_e2) y `fija_*` (mezcla fija). 360 corridas ahora (+ 90 de opt), carpetas `runs_cluster/F2P150_<robot>/<env>/`.

**Reglas** (las de la sección 23, con el caso 1 como referencia mientras no esté el caso 2 en estas semillas; en el camino 1 los dos
casos empatan, sección 17):
1. El crítico pasa si su peor celda (robot × partida) contra la referencia supera a la peor celda del AOS sin estado.
2. Rescate desde las aleatorias: crítico / fija y crítico / sin estado.
3. No dañar desde 1/11 (y desde Optuna cuando esté): el IC de crítico / fija no queda entero bajo 1.

Expectativa escrita antes: en el camino 1 las mezclas casi empatan, así que se espera que el crítico iguale a la referencia desde
todas las partidas y que la diferencia con el AOS sin estado sea chica.

### 32.1 Resultado (14 dic 2026, 360/360, 0 fallos; `analysis/f2_crit_c1_lectura.py`)

Examen, 10 semillas por celda (521–530), sin la partida opt (faltan las tasas de Optuna v2, que están en xi).

| robot | partida | fija | sin estado | crit4 | crit4 / fija | crit4 / sin estado | crit4 / caso 1 |
|---|---|---|---|---|---|---|---|
| péndulo (s de 50) | uni | 33.6 | 37.6 | 33.9 | ×1.01 [0.83, 1.21] | ×0.90 [0.78, 0.99] | ×1.01 |
| | a1 | 18.2 | 34.0 | 31.3 | ×1.72 [1.23, 2.79] | ×0.92 [0.71, 1.25] | ×0.93 [0.78, 1.08] |
| | a3 | 32.5 | 37.4 | 36.8 | ×1.13 [0.99, 1.36] | ×0.98 | ×1.09 |
| | a5 | 35.2 | 37.5 | 36.8 | ×1.04 [0.98, 1.12] | ×0.98 | ×1.09 |
| Hopper (m) | uni | 13.3 | 13.4 | 13.2 | ×0.99 | ×0.99 | ×0.99 |
| | a1 | 13.2 | 14.4 | 14.4 | ×1.09 [0.99, 1.20] | ×1.00 | ×1.08 |
| | a3 | 13.2 | 14.0 | 13.0 | ×0.99 | ×0.93 [0.85, 1.01] | ×0.98 |
| | a5 | 14.1 | 13.9 | 14.0 | ×1.00 | ×1.01 | ×1.05 |
| Walker (m) | uni | 12.6 | 14.1 | 12.2 | ×0.96 [0.87, 1.07] | ×0.86 [0.70, 1.05] | ×0.96 |
| | a1 | 12.9 | 13.2 | 13.0 | ×1.01 | ×0.98 | ×1.03 |
| | a3 | 12.0 | 12.7 | 13.2 | ×1.10 [0.95, 1.36] | ×1.04 | ×1.04 |
| | a5 | 13.7 | 13.5 | 13.1 | ×0.96 | ×0.97 | ×1.04 |

- Regla 1 (NO pasa): peor celda contra el caso 1: crítico 0.93 (péndulo a1), sin estado 1.01 (Walker a3), fija 0.54 (péndulo a1).
  El AOS sin estado no queda bajo la referencia en ninguna celda; el crítico no lo supera.
- Regla 2: el crítico rescata la única mezcla mala (péndulo a1, 18.2 → 31.3 s, ×1.72 [1.23, 2.79]), pero el sin estado la rescata
  igual o mejor (34.0 s). En ninguna celda el crítico supera al sin estado; en una queda bajo él con IC bajo 1 (péndulo uni ×0.90
  [0.78, 0.99]).
- Regla 3 (se cumple): desde 1/11 crítico / fija ×1.01, ×0.99, ×0.96, todos con IC que incluye 1.

Lectura: se cumple la expectativa. Con recursos amplios las mezclas casi empatan, el crítico iguala a la referencia desde todas las
partidas y no aporta sobre el AOS sin estado, que aquí además mejora a 1/11 en el péndulo (×1.12 [1.02, 1.28]). El estado sólo
muestra ventaja sobre el sin estado en el camino 2 (sección 31.1), donde el sin estado se hunde desde mezclas malas. Falta la
partida opt (90 corridas) para comparar contra el caso 2 del camino 1.

### 32.2 Partida Optuna y comparación contra el caso 2 (14 dic 2026, 20:00; 450/450, 0 fallos)

Las tasas de Optuna v2 llegaron desde xi (`data/rates/<robot>_optuna2.txt`; péndulo y Hopper comparten mezcla) y se corrieron las 90
que faltaban. Caso 2 (fija desde Optuna) en estas semillas: péndulo 37.2 s, Hopper 14.4 m, Walker 12.7 m (caso 1: 33.6 / 13.3 / 12.6).

Desde la partida Optuna: crítico / fija péndulo ×1.07 [1.00, 1.13] (39.6 s), Hopper ×1.00, Walker ×1.09 [0.99, 1.20]; crítico / sin
estado ×1.02 / ×0.99 / ×1.05 (IC incluyen 1). No daña (regla 3 cumplida también desde Optuna).

Crítico / caso 2 por partida (uni / opt / a1 / a3 / a5): péndulo 0.91 / 1.07 / **0.84 [0.70, 0.98]** / 0.99 / 0.99; Hopper
0.92 / 1.00 / 1.00 / **0.90 [0.83, 0.99]** / 0.97; Walker 0.96 / 1.09 / 1.02 / 1.04 / 1.03.

Peor celda contra el caso 2: crítico 0.84 (péndulo a1), sin estado 0.92 (péndulo a1), fija 0.49 (péndulo a1). La regla 1 no pasa:
en el camino 1 el AOS sin estado queda igual o mejor que el crítico. Conclusión de la sección sin cambio.

## 33. Ant en la tabla camino × caso, fases 0 y 1 (escrita el 15 dic 2026, antes de lanzar)

Pedido del autor: completar Ant en todos los caminos, casos y fases, en xi. Lanzador `scripts_xi_ant.sh` (`TANDA=verif | todo`).
Todo igual que en péndulo, Hopper y Walker: fenotipo congelado, AOS `ap_ranklin_b08`, binario F1s, 10 semillas por celda, examen de
100 episodios, razón pareada con IC por remuestreo. Sólo cambia el número de hebras (4), que no altera el resultado.

- **Camino 1** (semillas 101–110): AP desde los casos 1 y 2, y las cinco aleatorias fijas y con AP (120 corridas). Los casos 1 y 2
  fijos ya están en xi (`F0_casos_ant`, confirmados: ×1.08 [0.97, 1.23], 20 semillas).
- **Camino 2** (semillas 701–710): el caso 2 no existe; se hace el Optuna de población 20 con la receta de los otros robots (30
  pruebas × 3 semillas, 3750 gens). Corridas: 1/11, Optuna y aleatorias, fijas y con AP (140). Las referencias de mullo (`F1P20_ant`) no
  se mezclan: xi no reproduce a mullo semilla a semilla.

Reglas, las mismas de la tabla: se informa AP / fija y AP / caso 2 por partida, y la peor celda. Ant no participó en la elección de AP:
es una prueba limpia. Expectativa: en el camino 1, AP entre 0.85 y 1.05 del caso 2; en el camino 2, 1/11 no falla en Ant (63.4 m en
mullo, la mejor o casi la mejor de las cuatro fijas), así que AP no debería superarlo; sí debería rescatar aleatorias malas.

**Fase 2.** No se puede lanzar todavía: el crítico se entrena con corridas previas del mismo robot (531–704 en los otros) y en Ant habrá
unas 200 por camino al terminar esta tanda. Se decide con el R² por corrida (validación cruzada) del crítico de 4 variables entrenado con
ellas: si es ≤ 0.10 no se lanza y se informa que en Ant el costo de entrenarlo no se pagó; si es mayor, se corre con las semillas
reservadas 711–720 (camino 2) y 521–530 (camino 1), con los mismos brazos y partidas de las secciones 23 y 32.

**Lanzamiento (2026-12-15 15:44, xi).** Comprobación del binario correcta en las dos particiones. Optuna 1328000 (60 núcleos, 2 hebras por corrida en vez de 4: sólo cambia la velocidad), camino 2 1328001 (batch), camino 1 1328019 (GPU). Las 20 corridas del caso 2 del camino 2 se lanzan a mano cuando exista `data/rates/ant_optuna20.txt`.

**Reanudación del Optuna (2026-12-20, xi).** 1328000 se cortó por el límite de 5 días con 12 de 30 pruebas completas y 10 a medias. Las 10 siguen desde su punto de control con su mismo número, mezcla y semillas (1328177), y después el coordinador corre las 8 que faltan, 8 a la vez en lugar de 10 (1328178). No cambian las pruebas, las semillas, las generaciones ni el objetivo.


**Reparto con mullo (2026-12-21, escrito antes de lanzar; visto bueno del autor).** mullo quedó libre y xi está al tope (la reserva `cpu1` le quita la mitad de batch hasta el 24). Se cambia dónde corre lo que no había partido; no cambian comandos, mezclas, semillas, generaciones ni reglas de lectura.
- *Camino 2, por bloques de semilla:* xi corre 701–705 y mullo 706–710, con los 14 brazos de cada semilla en una sola máquina, incluido el caso 2. Es lo mismo que se hizo con el caso 3 del camino 1 (semillas 101–106 y 107–110). La frase de arriba sobre no mezclar las referencias de mullo sigue valiendo: `F1P20_ant` no entra a la tabla; mullo corre sus propias fijas 706–710. *Declarado el 21 de diciembre a las 22:36, un minuto después de lanzar y sin haber visto resultados:* las cinco de 1/11 (706–710) tienen el mismo comando y binario que corridas de noviembre (`F1P20_ant/ref_uniforme`) y su examen ya se conoce y es alto (55.0, 79.0, 70.7, 97.8 y 72.9 m; media 75.1, contra 63.4 en las diez semillas). Esa parte no es ciega: si AP rindiera lo mismo en todas las semillas, en este bloque AP / fija saldría bajo 1 sin que AP dañe nada. Sirven de validación: deben repetir bit a bit. *Comprobado a las 22:41:* las cinco son iguales a las de noviembre en las 40 a 42 generaciones que llevaban.
- *Optuna:* el estudio completo sigue en mullo desde sus puntos de control, otra vez con 10 pruebas a la vez como en el diseño original. Sólo elige una mezcla; su medición es el caso 2, con semillas aparte.
- *xi:* las seis corridas más atrasadas (aleatoria 3 fija, 701–705, y aleatoria 5 con AP, 705) siguen desde su punto de control con 10 núcleos: con redes de unas 580 neuronas no caben en el límite de 5 días con 4.
- *¿La máquina sesga?* En las 83 celdas ya corridas en las dos (péndulo, Hopper y Walker): mullo / xi ×0.99 [0.97, 1.01], con 8 de 83 bajo p 0.05 (por azar se esperan unas 4). Sin sesgo medio. Límites: de Ant sólo hay 3 pares (×0.91 [0.65, 1.32]); en el camino 2 la razón AOS / fija podría variar algo entre máquinas (×1.06 [0.98, 1.16]); y dos de esas 8 son la mezcla de Optuna del péndulo, con signos contrarios: ×1.16 [1.04, 1.31] en 701–710 (×1.08 [1.01, 1.16] con 20 semillas) y ×0.92 [0.85, 0.97] en 721–740, a 3750 generaciones. Las dos máquinas corrieron la misma mezcla; lo más probable es azar. No se repiten semilla a semilla; por eso el reparto es por bloques.
- *Punto de control entre máquinas:* una corrida de xi retomada con otro binario da la primera generación casi idéntica (mejor 940.94 contra 940.96) y después se separa por redondeo.
- *Lectura (fijada el 21 de diciembre a las 22:36, con 32 corridas de xi ya terminadas y sus exámenes extraídos, semillas 701–703; de mullo sólo se conocían las cinco de 1/11):* se informa el conjunto de 10 semillas y además cada bloque de 5; si una corrida existe en las dos máquinas, vale la de xi. AP / caso 2 no se lee hasta tener la mezcla de Optuna fija en las 10 semillas. Si en Ant el caso 2 no supera al caso 1 (posible: la prueba que va ganando se eligió con 3 semillas), AP se informa contra los dos.
- *Tope de hebras en mullo (21 de diciembre, 23:56):* otro usuario necesita la máquina y se baja de 420 a 250 hebras poniendo corridas en pausa, sin cortarlas. No cambia ningún resultado: cada corrida sigue donde iba y es determinista. Sólo cambia el orden en que terminan (primero el Optuna, después el camino 2 semilla por semilla) y la columna de tiempo de `gen.csv`, que incluye la espera.

## 34. Cien mezclas al azar: ¿sirve cualquier mezcla?, y las 10 peores (escrita el 22 dic 2026, antes de lanzar)

**Origen.** Pedido del profesor en la reunión del 22 de diciembre: sortear 100 mezclas en Hopper y Walker2d, quedarse con las 10 peores y
comparar ahí con los AOS, para que la diferencia se note; y mirar las 100 para saber si «cualquier cosa es válida». Recursos limitados
(población 20, 7500 generaciones), que es donde la mezcla importa.

**Sorteo.** `data/rates/azar100.txt` (md5 5bc26a5b…): Dirichlet(1) sobre los 11 operadores con piso 0.005, semilla 20261222, la misma
distribución de las cinco mezclas aleatorias de la fase 1. Las mismas 100 en los dos robots. Con esta distribución todas las mezclas son
igual de probables; con otra, las 10 peores serían otras.

**Filtro, en dos vueltas, a media corrida (3750 generaciones), examen de 100 episodios, todo en xi, binario F1s.**

1. Las 100 mezclas con 2 semillas (801–802). En las mismas semillas, la uniforme (1/11) y, en Hopper, la de Optuna; las dos se completan
   hasta 40 semillas (803–840) como referencia.
2. Las 25 de menor examen medio reciben 4 semillas más (803–806).
3. Se eligen las 10 de menor examen medio con esas 6 semillas, por robot.

La selección la hace `analysis/azar100_elegir.py` sin intervención (`scripts_azar100_coord.sh` encadena las vueltas). No se excluye ninguna
corrida: si una se corta, sigue desde su punto de control. La regla no cambia después de ver datos.

**Por qué así.** Entre semillas hay más dispersión que entre mezclas (Hopper 3.8 contra 2.8 m, Walker2d 3.3 contra 1.8 m), de modo que las
10 peores de 100 con 4 semillas se verían unos 2 m peores de lo que son. Simulado con la varianza medida, el filtro en dos vueltas elige 8 y
7 mezclas que están de verdad entre las 20 peores, igual que 5 semillas para todas, con el 60 % del costo. A media corrida el orden de las
mezclas, descontado el ruido de semilla, es casi el final (correlación 0.95 a 1.0 con las corridas ya hechas).

**Las corridas del filtro no se usan en ninguna comparación, ni alargadas.** Las 10 elegidas se repiten con semillas nuevas.

**Qué se informa de las 100.** La distribución completa, con la mediana, la uniforme y la de Optuna marcadas. Como las medias crudas exageran
las colas, se usan medias corregidas: media general + B × (media de la mezcla − media general), con B = √(varianza entre mezclas / (varianza
entre mezclas + varianza entre semillas / número de semillas)) y las varianzas estimadas sólo con las semillas 801–802. Se cuenta qué fracción
queda a menos de 10 % y de 20 % de la uniforme y bajo 70 %, con IC por remuestreo de mezclas y de la referencia.

**Predicciones, escritas antes.** (a) Entre 33 y 41 % de las mezclas a menos de 10 % de la uniforme, 54 a 62 % a menos de 20 % y una de cada
cuatro con más de 30 % de pérdida (a corrida entera; a media corrida, 17 y 36 % en Hopper y 22 y 47 % en Walker2d contra una mezcla del
percentil 95). Es decir: muchas mezclas sirven, pero no cualquiera. (b) Las 10 peores según su composición: Hopper m016, m006, m049, m070,
m025, m039, m060, m055, m024 y m017; Walker2d m016, m049, m024, m004, m070, m006, m044, m087, m025 y m080. (c) El filtro mostrará a las 10
elegidas cerca de 4.7 m (Hopper) y 4.9 m (Walker2d); repetidas con semillas nuevas deberían dar cerca de 6.2 y 6.5 m, también a media corrida.

**Comparación (los detalles se fijan en la sección 35 antes de lanzarla).** Para cada una de las 10 mezclas, a corrida entera, con semillas
nuevas y todos los brazos en la misma máquina: la mezcla fija, el AOS sin estado y el AOS con estado, los dos partiendo de esa mezcla. La
unidad es la mezcla: el IC remuestrea mezclas y semillas (remuestrear sólo semillas da 10 a 29 % de falsos positivos). La afirmación posible
es «rescata mezclas malas», no «es mejor que una mezcla al azar»; al lado se muestran las cinco aleatorias de la fase 1, que no se eligieron
por malas.

**Cotas de los gráficos.** Abajo, la mezcla mala fija, vuelta a medir; arriba, la mejor mezcla fija conocida, vuelta a medir (Hopper
`sube_del_node`, 14.3 m [13.6, 15.0], n 20; Walker2d aleatoria 5, 13.8 m [13.0, 14.6], n 40); al medio, la uniforme. No son cotas
matemáticas: un AOS puede cruzarlas. El eje parte de 0; una red sin evolucionar avanza 0.7 m en Hopper y 0.3 m en Walker2d.

**Cambio de máquina, 22 dic 2026, 21:10, con 0 corridas de Walker2d empezadas.** El filtro de Walker2d pasa entero de xi a mullo: las dos vueltas y la
uniforme con 40 semillas. En las corridas viejas, la misma corrida de Walker2d hasta la generación 3750 tarda 10.7 h de mediana en xi y 4.5 h en mullo;
Hopper, 6.3 y 2.9 h. Así los dos filtros avanzan a la vez y no uno detrás del otro. Hopper sigue en xi, donde ya llevaba dos horas. Cada robot queda
completo en una sola máquina, también para la comparación de la sección 35 (Hopper en xi, Walker2d en mullo): las razones son siempre dentro de una
máquina y nunca se compara un robot con otro. Todo lo demás queda igual: mezclas, semillas, binario F1s, 25 y 10 elegidas por el mismo programa
(`scripts_azar100_cola.sh` hace en la cola de mullo lo que `scripts_azar100_coord.sh` hace en xi).

**El péndulo entra, 22 dic 2026, 22:41, con 0 corridas del péndulo empezadas** (visto bueno del autor esa noche: las 100 mezclas van en los tres robots). Las mismas 100
mezclas y la misma regla: media corrida, semillas 801–802 para todas, 803–806 para las 25 peores, 10 elegidas por el mismo programa, examen en segundos (tope 50). Referencias
con 40 semillas: la uniforme y la de Optuna (prueba 25, `data/rates/idp_optuna20_r3.txt`). Todo en mullo, binario F1s. A media corrida el orden de las mezclas ya es casi el final
también aquí: con 21 mezclas fijas viejas y 390 corridas, correlación de rangos 0.89.

*Predicciones del péndulo, escritas antes* (`logs/diseno_aos_estado_22dic/prediccion_azar100/`, modelo del crítico corregido con esas 21 mezclas):

- Aquí la uniforme es de las malas: 15 s a media corrida, contra 37 de la de Optuna. Sólo unas 23 de las 100 mezclas [17, 29] quedarían bajo la uniforme, y la mediana de las 100
  estaría en 22 s. En Hopper y Walker2d se espera lo contrario, con la uniforme por encima de la mayoría.
- Cualquier mezcla no sirve: unas 21 de 100 [15, 28] llegarían al 80 % de la de Optuna.
- Las 10 elegidas mostrarían 6 s en el filtro y 7.4 s repetidas con semillas nuevas. Las candidatas según el modelo: m095, m026, m029, m050, m055, m058, m016, m061, m049 y m027.

Para la pregunta «¿cualquier cosa es válida?» se cuenta, además de lo dicho arriba, qué fracción de las mezclas llega al 80 % de la de Optuna, en los tres robots.

**Hopper: la semilla 802 corre en mullo, 22 dic 2026, 22:41, con 0 corridas de Hopper terminadas.** mullo quedó libre y ahí cada corrida tarda menos de la mitad. En vez de «todo un robot
en una sola máquina», en Hopper queda una semilla entera en cada máquina: la 801 en xi y la 802 en mullo, las 100 mezclas y las dos referencias en ambas. Así cada mezcla tiene una corrida
de cada lado y ninguna sale favorecida, que es lo que pide la regla D1 (todos los brazos de una semilla en la misma máquina). Lo que xi haya empezado de la 802 antes de que mullo lo termine se
queda en xi. En la segunda vuelta, igual: 803 y 804 en xi, 805 y 806 en mullo.

**Hopper pasa completo a mullo, 23 dic 2026, 05:07, sin haber leído ningún examen del filtro de Hopper.** Con el motor rápido (binario R5, sección 41, mismos números bit a bit) una vuelta
completa de Hopper toma en mullo cerca de una hora y media; en xi a la semilla 801 le faltaban de seis a diez horas. Las dos semillas de la primera vuelta, las cuatro de la segunda, las
referencias con 40 semillas y la comparación de la sección 35 corren en mullo, como en los otros dos robots, y las encadena el mismo programa (`scripts_azar100_cola.sh`). Así desaparece la
diferencia de máquina dentro del filtro. **La semilla 801 de xi se deja terminar y no entra en ninguna elección:** es una repetición independiente (con la misma semilla las dos máquinas no
dan la misma corrida) y sirve para medir cuánto cambia la nota de una mezcla de una vez a otra. Binario del filtro: F1s hasta el 23 dic, 04:30, y R5 desde entonces, también dentro de una
misma corrida (sigue desde su punto de control); la comprobación de que son idénticos está en la sección 41.

*Corregido el 23 dic, 12:27:* la semilla 801 de xi no se terminó. A las 05:52 se cancelaron las 58 corridas que faltaban, para usar xi en otras pruebas; quedan 42 con examen y no entran en nada.

### 34.1 Primera vuelta del péndulo y de Hopper (leída el 23 dic 2026: el péndulo a las 05:08, Hopper a las 12:18; 200 de 200 medias corridas en cada robot, 0 fallos)

Todas las lecturas usan las reglas escritas antes (arriba, y en el cuaderno para la forma de la red, los operadores, el crítico y las etapas). Entre corchetes, el intervalo de 95 %.

| 100 mezclas, semillas 801 y 802 | péndulo | Hopper |
|---|---|---|
| promedio; la peor y la mejor | 18.4 s; 2.0 y 39.3 | 11.8 m; 3.9 y 15.7 |
| desvío entre mezclas, y entre semillas de una misma mezcla | 10.1 y 9.4 s | 1.6 y 2.8 m |
| terminan fuera de su tamaño | 69 de 100 | 63 de 100 |
| rinden: las que se salen / las que lo conservan | 12.9 / 30.6 s, ×2.37 [1.98, 2.89] | 10.9 / 13.2 m, ×1.21 [1.13, 1.30] |
| de cada 100 corridas, terminan mal (bajo la mitad de Optuna, 40 semillas): fuera de su tamaño en g750 / en su tamaño | 62 / 6 | 8 / 1 |
| la forma de la red, con la recta congelada, explica de lo que no es azar | 100 % [86, 100]: pasa | 50 % [23, 100]: **no pasa** |
| la forma calculada sin correr el robot explica | 91 % [71, 100]: pasa | 75 % [43, 100]: **no pasa** |
| las 10 mejor puestas sin robot, menos el promedio de las cien | +13.4 s [+10.7, +16.2] | +1.2 m [+0.1, +2.2] |
| operadores que se relacionan con el nivel | borrar conexión −0.55, agregar conexión +0.49, agregar neurona −0.32 | borrar conexión −0.31 (99.7 %: [−0.59, +0.01]) y agregar neurona −0.22 [−0.39, −0.03] |
| ¿sabe el AOS con estado (árboles) qué mezclas son malas? | sí, +0.59 [0.45, 0.70] | no concluye, +0.29 [0.10, 0.46] |

1. *En Hopper la mezcla importa bastante menos.* Entre dos mezclas al azar hay menos distancia que entre dos semillas de la misma mezcla. En el péndulo son parecidas, y las dos son grandes.
2. *La relación con el tamaño de la red se repite, más débil.* Las mezclas que deforman la red caminan 10.9 m y las que la conservan 13.2, y salirse de tamaño temprano anuncia un mal final. Pero dos predicciones no llegan a su mínimo (piso sobre 50 %): con dos semillas por mezcla, sólo 39 % de lo que separa a las mezclas de Hopper no es azar, y así no se puede afirmar cuánto explica la forma.
3. *Falta para responder «¿cualquier mezcla sirve?» en Hopper (respondido en la 34.3):* las 40 semillas de la uniforme y de la de Optuna, que corren a continuación. Con las 2 que hay (10.7 y 14.5 m) la cuenta no sirve: llegarían al 80 % de Optuna 66 de 100, con intervalo [15, 94].
4. *El nivel de referencia viejo de Hopper a media corrida (11.6 m) está bajo:* el promedio de las cien mezclas al azar ya es 11.8. Se reemplaza por el de esas 40 semillas en todas las secciones que lo usan (36, 39 y 42), igual que se hizo en el péndulo.
5. *Exploratorio, sin regla, hecho después de ver el punto 2* (`analysis/azar100_forma_cv.py`): si la recta se ajusta con las mismas cien mezclas, prediciendo siempre las que no vio, los tres números de la forma explican 95 % [31, 100] en Hopper y 100 % [80, 100] en el péndulo, y agregar cuánto lleva la mezcla de cada operador no mejora nada (+4 y −9 puntos). O sea, en Hopper los datos son
   compatibles con que todo pase por la forma de la red, pero con dos semillas por mezcla no alcanzan para afirmarlo. La prueba de verdad es la intervención: fijar la forma y ver si la mezcla deja de importar (secciones 36 y 40).


### 34.2 Las 10 peores de Hopper (leídas el 23 dic 2026, 14:03; 100 de 100 medias corridas de la segunda vuelta, 0 fallos; `results/azar100_hopper_vuelta2.csv`)

| mezcla | metros, promedio de 6 semillas | neuronas y conexiones al final, en veces la inicial (medianas) | ¿está entre las 10 peores del péndulo? |
|---|---|---|---|
| m092 | 3.0 | 5.2 y 0.71 | sí |
| m056 | 3.6 | 13.9 y 5.2 | sí |
| m097 | 4.8 | 4.1 y 0.60 | sí |
| m051 | 6.5 | 6.3 y 2.0 | no |
| m058 | 7.1 | 15.8 y 6.6 | sí |
| m047 | 7.4 | 19.3 y 8.9 | no |
| m004 | 7.6 | 19.3 y 7.5 | no |
| m050 | 7.6 | 1.1 y 0.08 | sí |
| m044 | 7.7 | 7.6 y 5.6 | no |
| m001 | 7.7 | 1.3 y 0.11 | sí |

1. *Las 10 terminan con la red deformada* (la predicción pedía 8 o más): ocho llenas de neuronas y dos casi sin conexiones.
2. *Son en buena parte las mismas que en el péndulo:* 6 de las 10 y 14 de las 25; por azar tocarían 1 y 6. La correlación de rangos entre los dos robots, con las cien mezclas, es +0.41.
3. *En promedio caminan 6.3 m, contra 11.8 de las cien.* Están elegidas con estas mismas corridas, así que se ven peor de lo que son. La comparación de la sección 35 usa semillas nuevas.
4. *Cuánto se repite el orden:* en las 25 que siguieron, el promedio de las dos primeras semillas y el de las cuatro nuevas se correlacionan +0.45 (en el péndulo, +0.59).
5. *Nombrar a las peores sin correr el robot sirve a medias.* La lista calculada sin robot acertó 14 de las 25 que pasaron a la segunda vuelta (por azar, 6), pero sólo 2 de las 10. La que miraba únicamente la composición de la mezcla acertó 0 de 10.

### 34.3 ¿Cualquier mezcla sirve en Hopper? Casi (leído el 23 dic 2026, 14:50; las dos referencias con sus 40 semillas, 0 fallos)

| a media corrida, medias corregidas; entre corchetes, intervalo de 95 % | péndulo | Hopper |
|---|---|---|
| repartir parejo (la uniforme) | 15.4 s | 12.6 m [11.3, 13.7] |
| la mezcla de Optuna | 36.4 s | 11.5 m [10.3, 12.5] |
| de las 100 mezclas, a menos de 10 % de la uniforme o sobre ella | 62 [48, 72] | 69 [36, 93] |
| a menos de 20 % | 62 [52, 75] | 86 [70, 100] |
| pierden más de 30 % contra la uniforme | 35 [20, 46] | 7 [0, 16] |
| llegan al 80 % de la de Optuna | 20 [8, 33] | 91 [81, 100] |
| no llegan ni a la mitad de la de Optuna | 51 | 0 |

1. *En Hopper casi cualquier mezcla sirve; en el péndulo, no.* Es la respuesta a la pregunta del profesor en estos dos robots. Falta Walker2d.
2. *«Casi», porque unas pocas sí la arruinan.* Las 10 peores caminan 6.3 m, la mitad de la uniforme. Como se eligieron con esas mismas corridas se ven peor de lo que son: descontado el azar, cerca de 8 m. La medida buena es la de la sección 35, con semillas nuevas.
3. *En Hopper la mezcla de Optuna no supera a repartir parejo:* uniforme / Optuna ×1.10 [0.95, 1.27], arriba en 24 de 40 semillas; no se distinguen. Optuna la eligió entre 30 con 3 semillas cada una.
4. *La mezcla importa menos de lo que se predijo.* Contra una mezcla del percentil 95 se esperaban 17 y 36 mezclas a menos de 10 y 20 %; salieron 42 y 74.
5. *Nivel de referencia de Hopper a media corrida: 12.6 m, el de la uniforme* (antes 11.6, de corridas viejas). Lo usan desde ahora las secciones 36, 39, 42 y 52 (`results/sano_media_corrida.txt`).
6. *Elegir sin correr el robot llega al nivel de la mejor referencia:* las 10 mejor puestas promedian 13.0 m, 1.03 veces la uniforme [0.92, 1.16] (la regla pedía 0.90; en el péndulo, 0.87).
7. *Qué le deja esto a un AOS en Hopper.* Partiendo de una mezcla al azar hay poco que arreglar: las cien promedian 0.94 de la uniforme. Lo que queda por ver es si protege de las mezclas que deforman la red (sección 35) y de otras malas configuraciones (sección 39).
8. *Cuánto se puede ganar eligiendo bien (exploratorio, sin regla).* Una mezcla del percentil 95 rinde 2.2 veces la uniforme en el péndulo [1.7, 2.9] y 1.09 veces en Hopper [0.96, 1.22]; una del percentil 5, 0.32 y 0.69. En Hopper ningún método que sólo elija operadores le puede ganar por mucho a repartir parejo: lo que puede hacer es no caer.

### 34.4 Walker2d: entre dos mezclas hay menos diferencia que entre dos semillas (leído el 24 dic 2026, 16:31; 340 de 340 medias corridas, 0 fallos)

| a media corrida; entre corchetes, intervalo de 95 % | péndulo | Hopper | Walker2d |
|---|---|---|---|
| promedio de las cien; la peor y la mejor (2 semillas) | 18.4 s; 2.0 y 39.3 | 11.8 m; 3.9 y 15.7 | 8.7 m; 3.2 y 15.7 |
| desvío entre mezclas, y entre semillas de una misma mezcla | 10.1 y 9.4 s | 1.6 y 2.8 m | 0.9 y 3.5 m |
| repartir parejo, 40 semillas | 15.4 s | 12.6 m | 10.8 m |
| de las cien, a menos de 20 % de repartir parejo o sobre él | 62 [52, 75] | 86 [70, 100] | 51 [0, 100] |
| pierden más de 30 % contra repartir parejo | 35 [20, 46] | 7 [0, 16] | 14 [0, 39] |
| no llegan ni a la mitad de la mejor referencia | 51 | 0 | 0 |
| terminan con la red deformada; cuánto más rinden las que la conservan | 69; ×2.37 [1.98, 2.89] | 63; ×1.21 [1.13, 1.30] | 58; ×1.19 [1.06, 1.34] (9.6 contra 8.0 m) |
| la forma de la red explica, de lo que no es azar | 100 % [86, 100]: pasa | 50 % [23, 100]: no pasa | 100 % [45, 100] de sólo un 12 %: no pasa |
| las 10 mejor puestas sin correr el robot, menos el promedio de las cien | +13.4 s [+10.7, +16.2] | +1.2 m [+0.1, +2.2] | +0.6 m [−1.2, +2.5]: no sirve |
| operadores que se relacionan con el nivel | borrar conexión, agregar conexión, agregar neurona | agregar neurona −0.22 [−0.39, −0.03] | agregar neurona −0.33 [−0.49, −0.15] |

1. *Respuesta a la pregunta del profesor en Walker2d:* la mezcla pesa menos que el azar. Con dos semillas por mezcla no se puede decir cuántas de las cien sirven (51 de 100, con intervalo de 0 a 100). Sí se puede decir que ninguna cae bajo la mitad, y que en promedio las cien quedan bajo repartir parejo: 8.7 contra 10.8 m.
2. *Las 10 peores* (6 semillas): m056 4.8, m097 5.0, m039 5.3, m016 5.7, m004 5.9, m026 5.9, m009 6.1, m047 6.1, m069 6.3 y m092 6.5 m; 5.8 en promedio. Las 10 terminan con la red deformada: seis con 9 a 12 veces las neuronas iniciales, m056 con 5, m039 con 1.5, y m092 y m097 casi sin conexiones. Como se eligieron con estas corridas, se ven peor de lo que son.
3. *Hay mezclas malas en todas partes:* m056, m092 y m097 están entre las 10 peores de los tres robots. Walker2d comparte 5 de sus 10 con Hopper y 3 con el péndulo (por azar, 1). La correlación de rangos con las cien es +0.38 con Hopper y +0.23 con el péndulo.
4. *Lo único que se repite en los tres robots, operador por operador,* es que agregar neuronas baja el nivel.

## 35. Rescate: las 10 peores mezclas contra los dos AOS (escrita el 22 dic 2026, 20:55, con 0 corridas del filtro terminadas)

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33).*

**Pregunta.** Si alguien parte con una mezcla mala sin saberlo, ¿cuánto recupera cada AOS? ¿Y recupera más de lo que se consigue gratis, que es
olvidar la mezcla y repartir los operadores parejo?

**Por qué el rival es la uniforme.** Con las dos mezclas malas de noviembre (aleatorias 1 y 3; recursos limitados, corrida entera, promedio de las
dos) ya se ve el problema:

| | mezcla mala | uniforme | AOS sin estado (AP) | AOS con estado (crítico) | mezcla de Optuna |
|---|---|---|---|---|---|
| Doble péndulo (s de 50) | 8.5 | 14.7 | 34.4 | 36.5 | 36.8 |
| Hopper (m) | 8.8 | 12.4 | 12.5 | 14.3 | 13.3 |
| Walker2d (m) | 8.5 | 13.3 | 9.3 | 12.8 | la uniforme |

En Hopper y Walker2d, repartir parejo llega casi al mismo nivel que el AOS con estado (AOS con estado / uniforme ×1.16 [1.06, 1.27], o ×1.12
[1.02, 1.27] sólo con corridas de la misma máquina, y ×0.96 [0.83, 1.09]). Contando las cuatro variantes del crítico, ×1.11 [1.03, 1.21] y ×0.86
[0.78, 0.95]. Ganarle a la mezcla mala no demuestra nada si la uniforme hace lo mismo. En el péndulo no lo hace: ahí los dos AOS llegan a más
del doble.

*Corrección del 22 dic, 22:00.* Ese ×1.16 de Hopper es la lectura más favorable: toma las dos partidas en que el AOS con estado salió mejor. Con sus cinco
partidas es ×1.10 [1.02, 1.21], y contra las uniformes de sus mismas semillas y máquina, ×1.01 [0.94, 1.08]. En Walker2d, ×0.97 [0.88, 1.08] y ×1.07
[0.91, 1.29]. Recalculado desde `datos_tesis/indice.csv`; lo advirtió la revisión de esa noche.

**Diseño.** Por robot, las 10 mezclas que elija el filtro (sección 34) y cuatro brazos:

1. seguir con la mezcla mala (cota inferior);
2. la uniforme desde el inicio (rival principal);
3. el AOS sin estado consolidado, AP, partiendo de la mezcla mala; lleva la corrección de H5 si H5 la adopta;
4. el AOS con estado consolidado, el crítico de 4 variables de la sección 31 sin cambios, partiendo de la mezcla mala.

Población 20, 7500 generaciones, examen de 100 episodios, binario R1, todos los brazos de un robot en la misma máquina. Cada mezcla lleva sus
propias semillas: la mezcla k (0 es la peor del filtro) usa de 1001 + 15k a 1015 + 15k, nunca usadas antes. Líneas del gráfico, 40 semillas
(851–890): la mejor mezcla fija conocida (Hopper `sube_del_node`, Walker2d aleatoria 5, péndulo la de Optuna) y la de Optuna en Hopper. En
Walker2d la mejor de las 30 trials de Optuna fue la uniforme, que iba entre las cuatro que se le dieron de partida.

No va el gemelo sin estado del crítico. Mirar el estado cambia 4 a 6 de cada 100 hijos, y con ese cambio la diferencia entre los dos no se
vería con estas semillas. Por eso esta comparación **no puede decir que el estado ayude**; eso se busca en H6 (cuaderno).

**Quinto brazo, sólo en Hopper: el AOS con estado partiendo de la uniforme** (agregado el 22 dic, 22:00, con 0 corridas del filtro terminadas). Las 10
peores dicen cuánto rescata, pero no si le sirve a quien parte sin saber nada, que es el caso 1 de la tesis. Con corridas viejas desde la uniforme no se sabe:
×1.09 [0.99, 1.21] con todas las uniformes y ×1.00 [0.91, 1.09] con las de sus mismas semillas. Va el mismo crítico de 4 variables, sin cambios, con las semillas,
la máquina y el binario de la uniforme de esta sección. Todas las corridas parten de la misma mezcla, así que la unidad es la corrida.
*Cambio del 23 dic, 12:37, con 0 corridas de este brazo:* cede su lugar a la corrida larga con población normal en Hopper y Walker2d (sección 43.1). Si esa prueba no se lanza, porque en el péndulo la ventaja no crece con las generaciones, este brazo se corre como está escrito aquí.

- Etapa 1, 50 semillas: se cierra si la razón contra la uniforme es menor que 1.03.
- Etapa 2, 150 semillas: «supera» si la razón es 1.10 o más y el intervalo de 98.75 % queda sobre 1 (es una de cuatro pruebas; regla 5 del cuaderno); «cerrado» si el
  tope del de 95 % es menor que 1.10; si no, «no concluye» y se escribe el intervalo.
- Si supera, todavía no se sabe si es por adaptarse: se repite con 100 semillas nuevas (1151–1250) al lado de su mezcla promedio, fija.
- Cuánto acierta, remuestreando corridas viejas: sin ventaja queda cerrado en 96 de 100 ensayos y nunca dice «supera»; con 10 % de ventaja dice «supera» en 51 y con 15 %, en 97.
- Predicción: ×1.04, y 0.15 de probabilidad de que supere. En Walker2d no se corre, porque con las corridas viejas el tope ya queda bajo 10 %.

**Línea base: NEAT con las tasas estándar** (agregada el 22 dic, 22:13, con 0 corridas del filtro terminadas). La tesis partió preguntando cuánto mejora NEAT al
ponerle un AOS. Para eso el rival natural no es una mezcla sorteada, sino la que usa quien no afina nada: las tasas de la fase 0 (`ref_defecto`: 60 % de los hijos cambia
pesos, 12 % agrega una conexión, 5 % agrega una neurona y 23 % el resto). *Corregido el 23 dic, 00:06:* no son «las que traen las bibliotecas de NEAT», como decía aquí. No hay una sola
mezcla estándar: el linaje de NEAT 2002 pone 85 a 96 % en los pesos y las bibliotecas nuevas (neat-python, TensorNEAT) 36 a 38 %; la nuestra, 64 %, queda entre las dos. Por eso entra también la de
2002 (sección 35.1). Con corridas viejas de recursos limitados, todas
las partidas juntas (`logs/diseno_aos_estado_22dic/estandar/`, sólo en el notebook):

| | NEAT estándar (n 20) | AOS sin estado, AP (n 70–80) | AOS con estado, crítico de 4 (n 40–50) |
|---|---|---|---|
| Doble péndulo (s de 50) | 24.7 | 34.8, ×1.41 [1.13, 1.87] | 36.0, ×1.46 [1.18, 1.92] |
| Hopper (m) | 10.1 | 11.7, ×1.16 [0.99, 1.40] | 13.7, ×1.35 [1.17, 1.61] |
| Walker2d (m) | 8.8 | 10.4, ×1.19 [1.03, 1.42] | 12.9, ×1.48 [1.27, 1.77] |

- Se corre la mezcla estándar fija con 40 semillas (851–890, como las otras líneas del gráfico). No hay brazos nuevos de AOS: se comparan los que ya van, que parten de las
  10 peores mezclas. Es una comparación exigente, porque el AOS parte de más atrás que la mezcla estándar.
- «Supera a NEAT estándar» si el intervalo de 97.5 % (son dos AOS) queda entero sobre 1; «queda debajo» si queda entero bajo 1; si no, «no concluye». Con 5 semillas por
  mezcla, si la ventaja verdadera es de 35 % lo dice en 80 a 100 de cada 100 ensayos; si es de 20 %, en 36 a 68; si no hay ventaja, en 3 a lo más.
- Predicción: AOS con estado ×1.35 en Hopper y ×1.45 en Walker2d; AOS sin estado ×1.15 en los dos (es probable que éste no concluya).
- *Qué no dice.* Que un AOS le gane a cualquier mezcla fija: la uniforme también supera a NEAT estándar en Hopper (×1.22) y en Walker2d (×1.52), y queda bajo ella en el
  péndulo (×0.60). Por eso el rival principal de esta sección sigue siendo la uniforme.

**El AOS con estado simple entra en los tres robots** (precisado el 23 dic, 03:45, con 0 corridas de la comparación hechas y el piloto sin leer). Es `aprende`, partiendo de la mezcla mala, con las semillas de cada mezcla. Entra pase lo que pase en el piloto y se informa aunque salga mal: así el piloto no sirve para elegir qué se muestra. Con él los
AOS son tres (el sin estado, el de árboles y el simple) y valen los intervalos de 98.3 % de la sección 36. El gráfico lleva un panel por robot, sin promedio, y la comparación que lo titula es contra la uniforme.

**Dos etapas.** Etapa 1: 5 semillas por mezcla, 200 corridas por robot más las líneas. Etapa 2: 10 semillas más por mezcla para la uniforme y para
el método que no haya quedado decidido. No hay etapa 3.

**Lectura** (`analysis/peores10.py leer`). La unidad es la mezcla: se promedian sus semillas y se prueba el promedio de los 10 logaritmos de la
razón (t de Student). Así el intervalo incluye el azar de las corridas, el de la uniforme y el de qué mezclas salieron.

0. *Puerta.* Repetida con semillas nuevas, la mezcla mala debe rendir a lo más 0.80 de la uniforme. Si no, en ese robot no hay nada que
   rescatar y se informa sólo la distribución de las 100.
1. *Principal: cada AOS contra la uniforme.* Etapa 1: «supera» si el intervalo de 99 % queda entero sobre 1; «queda debajo» si el tope del de
   95 % es menor que 1; «no supera» si ese tope es menor que 1.10; en otro caso, etapa 2. Etapa 2: lo mismo con el intervalo de 95 %, y si no
   cae en ninguno, «no concluye».
2. *AOS con estado contra AOS sin estado*, intervalo de 95 %.
3. *Cada uno contra la mezcla mala*: cuánto rescata.
4. *AOS con estado contra Optuna.* El crítico usó más de 500 corridas previas por robot y Optuna 45. Si no la supera, se escribe que es otra forma
   de afinar, más cara (criterio del autor, sección 25).
5. *Medida de la tesis: el peor de los tres robots, como fracción de la mezcla de Optuna.* Con las dos mezclas de noviembre: uniforme 0.40, AOS
   sin estado 0.79 y AOS con estado 0.93 (juntando sus cuatro variantes). Sólo si está el péndulo. Con todas las partidas viejas (22 dic, 22:07): AOS con estado de 4
   variables 0.95 [0.87, 0.99], AOS sin estado 0.79 [0.71, 0.86], NEAT estándar 0.65 [0.50, 0.72], uniforme 0.39 [0.30, 0.49]. De las diez mezclas fijas probadas en los tres
   robots, la mejor llega a 0.81 [0.69, 0.92] y se sacó de más de 500 corridas por robot (`q_comun`); entre las que no usan corridas previas, 0.74 [0.59, 0.83].

Se informan y no deciden: el campeón elegido con 30 episodios nuevos entre los 10 mejores de la última población y el histórico (en corridas
viejas sube Hopper 1.0 m y Walker2d 0.3 m a todos los brazos), el promedio de la curva de toda la corrida (rapidez), el tamaño de la red y
las corridas previas que pidió cada método.

**Frases, escritas antes.** El programa imprime la que corresponda (el 23 dic, 12:05, «rescata» pasó a «protege» en lo que imprime, porque los AOS van puestos desde la primera generación; la regla no cambia, y de Hopper y Walker2d no había ninguna corrida de esta sección):

- supera: «Rescata mejor que repartir parejo: X % más [a, b].»
- no supera: «No rescata mejor que repartir parejo: a lo más b %.»
- queda debajo: «Rescata menos que repartir parejo: X % [a, b].»
- no concluye: «No se puede decir si rescata mejor que repartir parejo: entre a y b %.»

**Cuánto acierta la regla** (`peores10.py simular`: remuestrea corridas ya hechas, con un efecto que varía 10 % entre mezclas). Si un AOS rinde
igual que la uniforme, dice «supera» en 2 a 3 de cada 100 ensayos. Si rinde 20 % más, lo detecta en 9 de 10 en Hopper y Walker2d y en 6 a 7 de
10 en el péndulo; si rinde 10 % más, la mitad de las veces en los dos primeros. Un empate exacto termina en «no supera» o en «no concluye» casi
por partes iguales. Es decir: ventajas de menos de 10 % no se van a poder afirmar ni descartar.

**Predicciones.** Mezcla mala entre 6 y 8 m en los dos robots. AOS con estado / uniforme cerca de ×1.06 en Hopper y ×0.98 en Walker2d; AOS sin
estado / uniforme ×0.97 y ×0.77. Probabilidad de que el AOS con estado supere a la uniforme: 0.15 en Hopper y 0.07 en Walker2d; de que supere al
AOS sin estado: 0.3 y 0.7. En el péndulo, los dos AOS deberían superar a la uniforme casi con seguridad (×2.3 y ×2.5).

**Qué no se va a afirmar.** Que el AOS con estado gane porque mira el estado. Que la ventaja en las 10 peores sea la típica. Que las cotas sean
límites: un método puede cruzarlas. Que «no concluye» quiera decir «sin efecto»: siempre se escribe el intervalo.

**El péndulo** entra con el visto bueno del autor (22 dic, 22:41): mismos brazos, mismas etapas y misma lectura, en mullo. Es el robot donde se nota para qué sirve un AOS y sin él no
hay medida 5. Ojo con el rival: aquí la uniforme es una mezcla mala (15 s de 50; la de Optuna, 37), así que superarla dice poco. En el péndulo la lectura que importa es la 4, contra
Optuna, y la línea de NEAT estándar. La puerta (la mezcla mala rinde a lo más 0.80 de la uniforme) se aplica igual.

**El AOS sin estado se lanza aparte** (22 dic, 23:05, con 0 corridas de la comparación hechas). Los otros brazos parten apenas estén elegidas las 10 mezclas; el del AOS sin estado espera a H5, que decide
si lleva la corrección. Son las mismas semillas, la misma máquina y las mismas tareas que en un lanzamiento único (`peores10.py prueba <robot> --sin-ap` y `--solo-ap`).

**Cuándo.** Hopper en xi y Walker2d en mullo, al terminar el filtro de cada uno (hacia el 24 de diciembre; ver el cambio de máquina al final de la
sección 34), con `analysis/peores10.py prueba <robot>` y `scripts_ciclo.sh`. Parte sola si existe `data/ciclo/permiso_P10.txt`, que se escribe con
H5 leída y el binario R1 validado en esa máquina.

**Los tres robots en mullo y dos versiones del AOS con estado simple** (escrito el 23 dic 2026, 05:24, con 0 corridas de la comparación hechas en los tres robots; ya leídas la primera vuelta del filtro del péndulo y el piloto del péndulo).

- *Máquina.* Los tres robots corren en mullo, también Hopper (cambio del final de la sección 34). Dentro de un robot, todos los brazos siguen en la misma máquina. El binario es R5 para los brazos de antes y R6 para la segunda versión; dan los mismos números bit a bit (sección 41).
- *Quinto brazo desde cada mezcla mala: `mantiene`*, la segunda versión del AOS con estado simple (cuaderno, «Lectura del piloto en el péndulo y segunda versión», 23 dic, 05:16). Va en los tres robots, con las mismas 5 semillas por mezcla que los otros brazos, y se informa aunque salga mal, igual que la primera.
  En cada generación usa la mezcla más parecida a la de partida que lleva la red al tamaño pedido: 1.1 veces las neuronas y 1.0 veces las conexiones iniciales, lo mismo en los tres robots.
- *Cuál se muestra como «el AOS con estado simple».* La que quede elegida con la regla 1 del cuaderno, que se aplica con el piloto de los tres robots. No se elige con estas corridas. La otra queda en la tabla, con su nombre.
- *Intervalos.* Los AOS pasan a ser cuatro (sin estado, árboles y las dos versiones del simple): contra NEAT estándar, y en la cuenta de fracasos de la sección 35.1, cada uno se decide con el intervalo de 98.75 %. Contra la uniforme sigue la regla de dos etapas de esta sección, método por método.
- *Lo que hay que declarar.* La segunda versión se diseñó mirando el piloto del péndulo. En ese robot una ventaja suya sobre la primera no confirma nada; lo que la pone a prueba son Hopper y Walker2d, y en el péndulo, las 10 peores mezclas, que no estaban en el piloto.
- *Predicción.* En el péndulo, de 3 a 6 s las mezclas malas, 14 la uniforme y de 33 a 37 los cuatro AOS. En Hopper y Walker2d, `mantiene` entre 0.95 y 1.05 veces la uniforme; que la supere en alguno de los dos, 0.10 de probabilidad.

### 35.1 ¿Cuántas corridas fracasan? (escrita el 23 dic 2026, 00:06, con 0 corridas de la comparación hechas y sin leer ninguna del filtro)

*Se lee sólo completa: sección 53.2 (23 dic, 17:09).*

**Por qué.** El promedio por robot esconde lo que le pasa a quien corre una sola vez, sin saber si su mezcla sirve. La pregunta de esta lectura es: *de cada 100 corridas, ¿cuántas terminan mal?* No pide
corridas nuevas del AOS; se lee en las de la sección 35, con los tres robots juntos.

**Definición.** Una corrida fracasa si su examen queda bajo la mitad del promedio de la mezcla de Optuna en ese robot (en Walker2d, de la uniforme, que fue lo que eligió Optuna). Se cuenta por robot y se
promedian los tres con el mismo peso.

**Con las corridas viejas** (`python3 analysis/fracasos.py viejas`; recursos limitados, corrida entera). Con ellas se eligió la medida, así que no confirman nada:

| de cada 100 corridas, cuántas fracasan | Doble péndulo | Hopper | Walker2d | promedio |
|---|---|---|---|---|
| Mezcla al azar (las cinco de noviembre) | 72 | 19 | 19 | 37 [24, 49] |
| NEAT con las tasas estándar de la tesis | 40 | 15 | 25 | 27 [17, 37] |
| Uniforme | 65 | 5 | 2 | 24 [18, 30] |
| Cargada a los pesos | 0 | 15 | 15 | 10 [3, 18] |
| AOS sin estado (AP) | 9 | 16 | 17 | 14 [8, 19] |
| AOS con estado (crítico de 4) | 0 | 2 | 5 | 2 [0, 7] |
| Optuna | 0 | 2 | 2 | 2 [0, 4] |

**Controles nuevos** (`data/ciclo/P10ctl_<robot>.txt`, 40 semillas, 851–890, corrida entera, binario R1, en la misma máquina que los demás brazos de esas semillas):

- *NEAT 2002*: las tasas con que Stanley y Miikkulainen presentaron NEAT, las mismas en todos sus problemas y sin afinar, llevadas a un operador por hijo: 0.81 a perturbar pesos, 0.045 a reasignar uno, 0.06
  a agregar conexión, 0.04 a agregar neurona y 0.045 a cambiar de signo. Es la línea base que se cita.
- *Cargada a los pesos* (`ref_pesos`, de noviembre): la mezcla fija que menos fracasa de las que no se afinaron.

**Regla** (`analysis/fracasos.py leer`). *Protege* el AOS cuya diferencia de fracasos tenga el intervalo de 97.5 % (son dos AOS) entero bajo 0 contra **cada uno** de los tres rivales de quien no afina nada: la
uniforme, las tasas estándar de la tesis y las de NEAT 2002. El intervalo remuestrea mezclas de partida, corridas y la propia referencia de Optuna.

- La medida se retira si los tres rivales fracasan a lo más 10 de cada 100: no habría de qué proteger.
- No se usa como titular si el AOS mismo fracasa 10 o más de cada 100.
- Contra «cargada a los pesos» se informa el intervalo de 95 % y no decide. Si no se distinguen, se escribe al lado.
- Siempre se dice de qué robots sale la diferencia. Los límites de 40 y 60 % en vez de la mitad se muestran como apoyo.

**Cuánto acierta** (`analysis/fracasos.py simular`, sacando muestras de las corridas viejas). Un método que fracasa tanto como la uniforme o como la estándar no pasa en ninguno de 200 ensayos. El AOS con estado pasa en
todos si NEAT 2002 resulta tan malo como nuestras tasas estándar, y en 62 (etapa 1) a 79 (etapa 2) de cada 100 si resulta tan bueno como «cargada a los pesos». El AOS sin estado, en 26 a 53, o en ninguno.

**Predicciones.** Desde las 10 peores mezclas: AOS con estado 5 de cada 100; AOS sin estado 15; uniforme 24; tasas estándar 27; NEAT 2002 15; cargada a los pesos 10; Optuna 2. El AOS con estado protege con
probabilidad 0.65 y el AOS sin estado con 0.10.

**Qué no se va a afirmar.** Que sea por mirar el estado: una mezcla fija sacada de las más de 500 corridas con que se entrenó el AOS con estado (`q_propio`) fracasa igual de poco (1 de 30). La frase posible es
«es tan seguro como afinar en cada robot», con el costo de esas corridas previas al lado.

### 35.2 Resultado en el péndulo, etapa 1 (leído el 23 dic 2026, 10:08, y completo a las 11:10; 380 de 380 corridas enteras, 0 fallos; `results/peores10_mullo.csv`)

A las 10:08 al AOS sin estado le faltaban 2 de sus 50 corridas; su fila se decidió a las 11:10, con todas.

| con 10 de las peores de las 100 mezclas, elegidas por la regla | segundos en pie | menos la uniforme, s (99 %) | la regla: razón por mezcla contra la uniforme (promedio geométrico, 99 %) | contra la mezcla de Optuna | de 100 corridas, bajo la mitad de Optuna | neuronas de la mejor red de la última generación: mediana, y corridas con más de 60 |
|---|---|---|---|---|---|---|
| seguir con la mezcla mala | 2.8 [2.5, 3.3] | −13.7 [−21.1, −6.2] | | | 100 | 102; 26 de 50 |
| uniforme | 16.5 [11.6, 21.8] | | | | 56 | 395; 48 de 50 |
| AOS sin estado (AP) | 36.9 [33.4, 39.4] | +20.3 [11.0, 29.7] | ×2.47 [1.44, 4.24]: supera | ×1.02 [0.93, 1.11] | 4 | 20; 5 de 50 |
| AOS con estado (árboles) | 34.4 [31.3, 36.6] | +17.8 [10.9, 24.8] | ×2.29 [1.47, 3.58]: supera | ×0.95 [0.86, 1.03] | 2 | 23; 3 de 50 |
| AOS con estado simple, `mantiene` | 35.8 [32.9, 38.2] | +19.3 [11.7, 26.8] | ×2.39 [1.47, 3.90]: supera | ×0.99 [0.91, 1.07] | 2 | 22; 0 de 50 |
| AOS con estado simple, `aprende` | 32.3 [27.6, 36.0] | +15.7 [7.8, 23.7] | ×2.12 [1.38, 3.25]: supera | ×0.90 [0.76, 1.01] | 10 | 23; 0 de 50 |
| *líneas:* mezcla de Optuna (40 semillas) | 36.0 [34.4, 37.6] | | | | 0 | 21 |
| *líneas:* NEAT con las tasas estándar (40 semillas) | 25.4 [21.8, 28.8] | | | | 25 | 380 |

La red parte con 20 neuronas. *La mitad de las corridas de los cuatro AOS, con y sin estado, y de la mezcla de Optuna termina con 20 a 23 o menos; con la uniforme y las tasas estándar, con unas 390.* Es una descripción de cómo terminan las corridas, no una prueba de causa.

**Recalculado el 23 dic, entre las 11:00 y las 11:45, por otro programa desde las 380 corridas crudas: todos los números salen iguales.** Lo que se corrigió o se agregó con esa revisión:

- *Las razones no calzan con los segundos de su fila* porque son promedios geométricos por mezcla, que es lo que pide la regla. Con los segundos de la tabla: AP ×2.23, árboles ×2.08, `mantiene` ×2.17, `aprende` ×1.95. En láminas se muestran los segundos y la diferencia, no la razón.
- *Contra seguir con la mezcla mala* (lectura 3; razón de promedios, 95 %): AP ×13.0 [11.2, 14.9], `mantiene` ×12.6 [11.3, 14.0], árboles ×12.1 [10.9, 13.3], `aprende` ×11.4 [10.4, 12.4], uniforme ×5.8 [4.6, 7.2].
- *Contra Optuna* (lectura 4): el de árboles no la supera, y como manda la regla se escribe que es otra forma de afinar, más cara: 602 corridas previas contra 45.
- *Con el otro campeón* (elegido con 30 episodios nuevos; se informa y no decide), contra la uniforme: AP ×2.47 [1.43, 4.28], árboles ×2.31 [1.43, 3.73], `mantiene` ×2.42 [1.45, 4.06], `aprende` ×2.09 [1.32, 3.30]. Ahí `aprende` queda bajo Optuna, ×0.86 [0.73, 0.97].
- *El décimo lugar se decidió por centésimas* (m050, 3.14 s; la siguiente, 3.25). Se dice «10 de las peores, elegidas por la regla». Sacando una mezcla cada vez, el piso del 99 % contra la uniforme no baja de 1.27.
- *Los AOS van puestos desde la primera generación.* Esto mide cuánto protegen de una mala mezcla, no un rescate a mitad de camino (sección 47). Y AP abandona la mezcla mala casi de inmediato: después de la primera generación ya cambió el 57 % de ella.
- *Una diferencia más, además del selector:* las dos versiones del simple llevan la opción que evita operadores que no se pueden aplicar. Al AOS sin estado 40 de cada 100 hijos le nacen sin operador, contra 2 o 3 en los demás; corregírselo no lo ayuda (H5: ×0.85 [0.67, 1.00]).

- *Puerta:* se cumple (la mezcla mala rinde 0.17 de la uniforme).
- *Contra NEAT con las tasas estándar* (98.75 %): el AOS sin estado ×1.45 [1.19, 1.82], el de árboles ×1.35 [1.12, 1.68] y `mantiene` ×1.41 [1.17, 1.76] lo superan aun partiendo de las 10 peores mezclas; `aprende` ×1.27 [0.98, 1.62] no concluye.
- *Entre los AOS no hay diferencia que se pueda afirmar:* `mantiene` / AP ×0.97 [0.87, 1.08]; `mantiene` / árboles ×1.04 [0.96, 1.14]; `mantiene` / `aprende` ×1.13 [0.97, 1.31]. En el péndulo el AOS sin estado y el AOS con estado simple no se distinguen: la diferencia está entre 13 % menos y 8 % más. Que `mantiene` quede sobre `aprende` no confirma nada en este robot, porque se diseñó mirando su piloto.
- *Rapidez* (promedio de la curva, con las mismas generaciones en todos, cada 375): AP 27.7, `mantiene` 26.8, árboles 21.8, `aprende` 19.8, uniforme 7.7, la mezcla mala 1.4.
- *Predicción:* de 3 a 6 s las mezclas malas (2.8), 14 la uniforme (16.5) y de 33 a 37 los cuatro AOS (32.3 a 36.9). Se cumple casi entera.
- *No hay etapa 2 en este robot:* los cuatro AOS quedaron decididos en la primera.
- *Corridas previas por robot nuevo:* AOS sin estado 0, los dos simples 0, Optuna 45, árboles 602. Para diseñarlos sí se miraron corridas de estos tres robots: AP se eligió entre 37 variantes, y las reglas de los simples salieron de corridas viejas y del piloto del péndulo.

### 35.3 Resultado en Hopper (los brazos, leídos el 24 dic 2026, 11:54; con las tres líneas completas, 16:49; 320 corridas enteras, 0 fallos)

| con 10 de las peores de las 100 mezclas | metros | contra repartir parejo, por mezcla | neuronas y conexiones al final |
|---|---|---|---|
| seguir con la mezcla mala | 6.0 | ×0.41 | 540 y 1172 |
| repartir parejo | 13.4 | | 38 y 52 |
| AOS sin estado (AP) | 12.3 | ×0.92 [0.84, 1.02]; 99 % [0.80, 1.06]: no supera | 28 y 158 |
| AOS con estado (árboles, descartado) | 11.8 | ×0.89 [0.76, 1.03]: no supera | 30 y 80 |
| *línea:* mezcla de Optuna (40 semillas) | 13.5 [12.4, 14.4] | | 28 y 162 |
| *línea:* mejor mezcla fija conocida (40) | 13.3 [12.6, 14.0] | | |
| *línea:* NEAT con las tasas estándar (40) | 10.8 [9.9, 11.7] | | 383 y 1416 |

- *Repartir parejo ya llega al techo.* Rinde lo mismo que Optuna y que la mejor mezcla fija que se conoce (que con 20 semillas daba 14.3 y con 40 nuevas da 13.3). En Hopper no queda espacio para que un AOS, sin estado o con estado, supere a repartir parejo cuando se parte de cero.
- *El AOS sin estado sí saca de la mezcla mala* (×2.24 [1.61, 3.11]), y no se demuestra que supere a NEAT estándar (×1.14, 98.75 % [0.96, 1.33]).
- *El peor de los tres robots, como fracción de la mezcla de Optuna* (sección 51; en Walker2d Optuna eligió repartir parejo): seguir con la mala 0.08, repartir parejo 0.46 [0.34, 0.59] (péndulo), AOS sin estado 0.89 [0.79, 0.95] (Walker2d). Partiendo de las 10 peores mezclas, el AOS sin estado es el que no se hunde en ningún robot. El Q-learning entra a esta cuenta cuando termine en Hopper y Walker2d.
- Gráfico con las dos cotas: `results/figs_azar100/peores10_rl.png`. En Walker2d las líneas son todavía corridas de noviembre.

## 36. Las cien mezclas con un AOS encima (escrita el 23 dic 2026, 00:23, con 0 corridas de esta sección y sin leer ni el filtro ni el piloto)

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33) y, para la gemela, 53.1 y 53.2.*

**Pregunta.** La sección 34 dice cuánto importa con qué mezcla se parte. Ésta pregunta si *deja de importar* cuando se le pone un AOS encima. Las 10 peores (sección 35) muestran un rescate; las cien, qué le pasa a
cualquiera que parte sin saber si su mezcla sirve.

**Método nuevo: AOS con estado simple.** Lo pidió el autor el 22 dic: el crítico de árboles de la sección 31 es «demasiado rebuscado». Éste mira una sola cosa, el tamaño de la red, y funciona como un termostato: si la red
creció, se inclina hacia borrar; si se quedó sin conexiones, hacia agregar; si está en su tamaño, no toca la mezcla. La regla exacta, de dónde sale y su piloto están en el cuaderno (`docs/notes/autoresearch-aos.md`,
23 dic, 00:14; archivo `data/politica/tamano.txt`). Es la búsqueda por fases de Green (2004, incluida en SharpNEAT) hecha con las probabilidades de los operadores. No usa corridas previas de ningún robot, y es la misma en los tres.

**Precisión del 23 dic, 01:21 (0 corridas de esta sección).** El termostato acumula sus correcciones y no las deshace (sección 37). Por eso el AOS con estado simple que corre aquí es la tabla aprendida de la sección 37, con su gemela sin
estado sacada de las mismas corridas. Si esa prueba no alcanza a leerse, entra la que gane el piloto. La lectura de abajo no cambia.

**Precisión del 23 dic, 02:56 (0 corridas de esta sección, sin leer el piloto).** Hay un candidato más, y con preferencia: el AOS con estado que aprende solo qué le hace cada operador a la red (`--selector forma`, cuaderno, 23 dic, 02:46). Si en su peor robot queda a menos de
0.05 del mejor brazo con estado del piloto, es el que corre aquí. La gemela es la mejor mezcla fija del piloto (`equilibrada`, `cuidar` o `reparar`). La lectura no cambia.

**Precisión del 23 dic, 03:45 (0 corridas de esta sección; leído hasta aquí: sólo la mezcla uniforme de la sección 38).** Sale de la revisión crítica del diseño. Reemplaza a la lectura de abajo donde se contradigan.

- *El AOS con estado simple es `aprende`* (fijado a las 02:58). Su zona (hasta 1.1 veces las neuronas, 0.8 a 1.5 veces las conexiones) se eligió mirando corridas viejas de estos mismos tres robots. O sea, no pide corridas previas para usarse, pero su diseño sí las tuvo, y así hay que decirlo. Las
  pruebas limpias son las cien mezclas y Ant.
- *La gemela sin estado* es la de mejor peor robot entre `cuidar`, `reparar` y `congelar`. Esta última es nueva y es la más simple de todas: la mezcla propia sin los cinco operadores que cambian la estructura (agregar y borrar conexión, agregar y borrar neurona, encender y apagar). Conserva la red inicial
  sin mirar nada. En corridas viejas, las mezclas que dejan la red en su forma inicial llegan a 0.96, 1.00 y 0.88 de la referencia y fracasan 5 de 180 veces. «Equilibrada» sale: deja la red con pocas conexiones.
- *Lectura 1, por robot.* «Protege» si las corridas malas bajan con su intervalo de 95 % bajo 0 en al menos dos robots y en ninguno suben con el intervalo sobre 0. El promedio de los tres se informa y no decide: con corridas viejas, el AOS sin estado aprobaba la regla del promedio sólo por el péndulo.
- *Lectura 4, por nivel y no por fracasos.* La gemela casi no fracasa, así que contar fracasos no puede mostrar que haga falta el estado. «Hace falta mirar la red» si `aprende` le saca 0.05 o más de la referencia, con el intervalo de 95 % sobre 0, en al menos un robot, y en ninguno queda debajo con el intervalo bajo 0. Con 200 pares por
  robot el intervalo mide ±0.02 (péndulo) y ±0.045 (Hopper y Walker2d).
- *Orden.* Las tres lecturas van en cadena: contra la mezcla propia, contra la gemela y contra el AOS sin estado. Cada una confirma sólo si pasó la anterior; si no, es informativa.

**Precisión del 23 dic, 05:37 (0 corridas de esta sección; leídos el piloto y la primera vuelta del filtro, sólo en el péndulo).** El péndulo va primero y con las dos versiones del AOS con estado simple, `aprende` y `mantiene`: con el motor rápido cuesta minutos y la regla que elige versión (cuaderno, 05:16) necesita el piloto de
Hopper y Walker2d. En esos dos robots corre sólo la elegida. La lectura de la sección se hace una vez, con los tres robots y la versión elegida; antes de eso el péndulo se puede mostrar con las dos, diciendo que falta el resto. La gemela sin estado se elige con el piloto completo.

**Sólo cambia cómo se encola (23 dic, 13:36; 0 corridas de Hopper y Walker2d de estas secciones, ningún piloto suyo corrido).** Para que mullo no se quede sin trabajo si nadie lee los pilotos a tiempo, los brazos de Hopper y Walker2d de las secciones 36, 42, 42.1 y 49 quedan en la cola con la segunda versión (`mantiene`), detrás de los pilotos. La regla de adopción no cambia. Si los pilotos dejan la primera, los que lleven `mantiene` se retiran y entran los de `aprende`; lo que alcanzara a correr se informa como secundario.

**Condición.** El método nuevo y su gemela entran sólo si el piloto pasa su regla. El AOS sin estado (AP) entra igual, con la corrección de H5 si H5 la adopta.

**Diseño.** Cien mezclas × semillas 801 y 802 × tres robots, media corrida (g3750), examen de 100 episodios. Cada corrida se compara con la del filtro que tiene la misma mezcla y la misma semilla, en la misma máquina (en Hopper,
la 801 en xi y la 802 en mullo). Brazos, cada uno con 600 medias corridas:

1. la mezcla fija (ya está: es el filtro);
2. AOS con estado simple;
3. su gemela sin estado, «equilibrada»: la mezcla corregida una sola vez al partir (del total de agregar y borrar neurona, un tercio agrega y dos tercios borran; conexiones, mitad y mitad). Lleva `--op-mask`, igual que el brazo 2,
   para que la única diferencia sea mirar el estado (en el piloto no lo lleva);
4. AOS sin estado (AP).

**Lectura** (`analysis/azar100_aos.py`). La unidad es la mezcla; las mismas mezclas se remuestrean en los tres robots.

1. *Principal: corridas malas.* Una media corrida es mala si su examen queda bajo la mitad de la mejor referencia del filtro (40 semillas: la mezcla de Optuna; en Walker2d, la uniforme). Se promedian los tres robots. Un método
   «protege» si la diferencia con la mezcla fija tiene su intervalo de 95 % entero bajo 0.
2. *Cuánto pesa la partida.* Desvío entre mezclas, descontado el azar de las semillas, con el método y sin él. «Casi da lo mismo con qué mezcla se parta» sólo si queda menos de la mitad (tope del intervalo de 95 % bajo 0.5).
3. *Promedio.* Razón de los promedios de las cien mezclas, por robot.
4. *¿Sirve mirar el estado?* AOS con estado simple contra su gemela: promedio de los tres logaritmos de la razón. «Ayuda» si el intervalo de 95 % queda sobre 1; «no hace falta mirar nada» si queda entero dentro de 0.90 a 1.10 o
   bajo 1; si no, «no concluye». Con 600 pares, el intervalo mide cerca de ±7 %.
5. *AOS con estado simple contra AOS sin estado*, igual que 4.

**La pregunta práctica: ¿qué debería usar quien no sabe nada?** Partir de la uniforme con el AOS con estado simple encima. Va aparte, en corrida entera y con las semillas y la máquina de las líneas de la sección 35 (851–890), 40 por
robot (`data/ciclo/P10simuni_<robot>.txt`), contra Optuna, NEAT estándar, NEAT 2002, la uniforme y la gemela desde la uniforme.

- «Llega al nivel de Optuna sin afinar» si, en los tres robots, el piso del intervalo de 95 % contra Optuna (en Walker2d, la uniforme) queda en 0.85 o más.
- «Supera a NEAT sin afinar» si, promediando los tres robots, el intervalo de 97.5 % queda sobre 1 contra la estándar y contra la de 2002.
- Si la gemela desde la uniforme cumple lo mismo, la frase es «basta con borrar más neuronas de las que se agregan» y no se habla de estado.

**En las 10 peores** (sección 35) entra como quinto método, con las semillas de cada mezcla, 5 por mezcla y corrida entera. Se lee con la misma regla de esa sección. En la 35.1 los AOS pasan a ser tres y el intervalo que decide sube a
98.3 % para los tres. El mismo 98.3 % se usa contra NEAT estándar (precisado a las 00:43, con 0 corridas de la comparación hechas). El de la sección 31 se llama entonces «AOS con estado (árboles)» en tablas y gráficos.

**Predicciones** (sólo con corridas viejas). Corridas malas: mezcla fija 40 de cada 100, AOS sin estado 25, AOS con estado simple 15 y su gemela 17. Peso de la partida: queda la mitad con el AOS con estado simple. Contra la gemela: ×1.03,
con 0.25 de probabilidad de decir «ayuda». Desde la uniforme: péndulo 30 s, Hopper 12.5 m, Walker2d 12.5 m; probabilidad de llegar al nivel de Optuna en los tres robots, 0.35.

**Qué no se va a afirmar.** Que el tamaño de la red sea lo único que hace mala a una mezcla. Que el método haya aprendido algo: la tabla está escrita a mano, desde un libro y desde corridas viejas de estos robots. Si pasa, el paso
siguiente es que la tabla se aprenda sola (Q-learning tabular con el mismo estado y las mismas acciones) y se pruebe en Ant, que no se usó para nada de esto.

**Costo.** Unas 3500 horas-hebra por brazo de 600 medias corridas (6 a 7 horas de mullo entero) y 2400 por los 120 enteros desde la uniforme.

### 36.1 El AOS con estado simple, paso a paso, tal como lo hace el programa (escrita el 23 dic 2026, 11:50)

El párrafo «Método nuevo» de arriba describe el termostato, que ya no corre. Las dos versiones que corren están en el cuaderno (23 dic, 02:46 y 05:16), pero con ese texto no se podía rehacer el programa: faltaban dos números. Un segundo programa, escrito primero sólo con el texto y después con el código, reproduce las probabilidades de 15 corridas del péndulo con error de redondeo (menos de una millonésima). Lo que
sigue es la segunda versión, `mantiene` (`--selector forma --forma-modo mantiene --op-mask`), igual en los tres robots.

**En una frase:** a cada hijo se le sortea el operador con la mezcla más parecida a la tuya que acerca la red al tamaño pedido.

```
b      la mezcla propia (11 probabilidades);  N0, C0  neuronas y conexiones de la red inicial
dn, dc lo que cada operador le agrega a la red (neuronas, conexiones); parten en 0 y se aprenden
en cada generación:
  N, C = neuronas y conexiones promedio de la población
  pN = 0.2 · (1.1 · N0 − N),  sin pasar de media neurona por hijo hacia ningún lado
  pC = 0.2 · (1.0 · C0 − C),  sin pasar de media conexión por hijo
  para cada hijo (los campeones de especie pasan sin cambios):
    m = la mezcla propia repartida entre los operadores que ese hijo puede recibir
    q = la mezcla más parecida a m que en promedio agrega pN neuronas y pC conexiones:  q_i ∝ m_i · exp(x · dn_i + y · dc_i)
    si q cambia el operador de más de la mitad de los hijos, se queda a mitad de camino (tope 0.5)
    se sortea el operador con q, se aplica, y se anota cuánto cambió la red:  dn, dc = promedio de los usos, con más peso en los últimos (paso 0.05)
evaluar, separar en especies y elegir padres por puntaje, como en NEAT
```

x e y se calculan en cada decisión; no se ajustan. «Más parecida» es en divergencia de Kullback-Leibler, y se resuelve de forma aproximada (hasta 25 vueltas; difiere menos de 0.01 en promedio de la solución exacta). Es la misma fórmula de la variante MW del AOS sin estado; lo que cambia es que el exponente sale del tamaño de la red y no del premio.

**Los números del método y de dónde salieron:**

| número | valor | ¿se eligió mirando corridas de robots? |
|---|---|---|
| neuronas pedidas | 1.1 veces la inicial (2, 2.8 y 4.6 ocultas) | sí: corridas viejas de los tres robots |
| conexiones pedidas | 1.0 veces la inicial | sí: es conservar las conexiones con que parte la red, y se fijó después del piloto del péndulo. En las corridas viejas de Hopper y Walker2d rendían más con algo menos de 1 (cuaderno, 02:46) |
| parte de lo que falta que se pide por generación | un quinto | no: sólo mirando tamaños, sin robot |
| hijos que cambian de operador, a lo más | la mitad | no |
| cambio pedido por hijo, a lo más | media neurona y media conexión | no; estaba sólo en el código |
| paso con que se olvida lo aprendido | 0.05 | no; estaba sólo en el código |

**Lo que hace, medido en las 200 corridas del péndulo** (sección 36): la red queda en 1.10 veces las neuronas y 1.00 veces las conexiones; cambia de operador el 19 % de los hijos [18, 21] y el tope de la mitad actúa en 2 de cada 100 generaciones. *Lo que hay que decir:* (a) «corrige un quinto de lo que falta» es lo que se les pide a los operadores; la red se acerca más o menos rápido según qué padres tienen hijos. (b) Aprender qué
hace cada operador es casi trivial aquí: diez de los once dan siempre el mismo cambio, y sólo varía cuántas conexiones se lleva borrar una neurona (de 1.9 a 10.9, mediana 3.8). La ventaja de aprenderlo es no tener que escribir la tabla si cambian los operadores; cuánto vale lo dice el brazo `mano` de la sección 49. (c) Un operador que parte en 0 no aparece nunca. (d) La columna `prob` de `ops.csv` es
la mezcla antes de descontar los operadores que cada hijo no puede recibir. (e) `config.txt` escribe `forma_zona`, que este modo no usa.

*Corrige a «Qué no se va a afirmar» de la sección 36:* la tabla ya no está escrita a mano, se aprende; lo que se eligió mirando corridas de estos robots es el tamaño pedido.

### 36.2 ¿Empeora una mezcla que ya era buena? (escrita el 23 dic 2026, 11:50, con 0 corridas)

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33).*

**Por qué.** En las cien mezclas del péndulo el AOS con estado simple sube el promedio de 18.4 a 32.6 s, pero 16 de las cien bajan. Por azar, con dos semillas, se verían bajar 17 [11, 24] aunque no dañara a ninguna, así que no es una señal. Tampoco contesta la pregunta de quien ya afinó su mezcla: ¿pierdo algo si le pongo esto encima? El promedio de las cien queda en 0.90 [0.85, 0.95] de Optuna, y la duda es
legítima.

**Diseño.** Péndulo, media corrida, `mantiene`, binario R11.

1. `data/ciclo/BUENAopt_idp.txt`: la mezcla de Optuna con el AOS con estado simple encima, con las mismas 40 semillas (801–840) de su referencia sin AOS. 40 corridas.
2. `data/ciclo/BUENAseis_idp.txt`: las seis mezclas que más bajaron (m063, m078, m028, m081, m064 y m077), con y sin él, 10 semillas nuevas (1551–1560). 120 corridas.

**Lectura** (`analysis/mezcla_buena.py`), pareada por semilla, t de Student, margen de 0.10 del nivel de Optuna a media corrida (3.6 s).

1. *Optuna, con menos sin,* 95 %. Tope bajo 0: «le quita entre X y Z s a una mezcla afinada». Si no, piso sobre −3.6 s: «no se ve que empeore una mezcla afinada; a lo más pierde X s». Lo demás: no alcanza para decidir.
2. *Las seis, con menos sin,* promedio de las seis en cada semilla, 95 %. Tope bajo 0: «a esas mezclas les hace daño». Piso sobre −3.6 s: «las caídas eran azar». Cada mezcla suelta es descripción; se nombra una como dañada sólo si su intervalo de 99.2 % queda bajo 0.

**Predicciones.** (1) −0.5 s; que pierda menos de 3.6 s, 0.9; que se vea una pérdida, 0.1. (2) +2 s; que se vea daño en el promedio de las seis, 0.07.

**Costo.** 470 horas-hebra, una hora de mullo entero. En Hopper y Walker2d la misma pregunta la contesta la sección 48 (partidas de Optuna y uniforme, corrida entera).

## 37. Un AOS con estado que aprende su tabla (escrita el 23 dic 2026, 00:33; rediseñada a las 01:21, con 0 corridas en las dos ocasiones)

**Retirada de la cola el 23 dic, 03:41, con 0 de sus 243 corridas empezadas.** `aprende` (sección 36) ya aprende solo qué hace cada operador, dentro de la misma corrida, y contesta la objeción que motivaba esta prueba. Vuelve sólo si `aprende` no pasa el piloto en dos robots. La pregunta del autor, si sirve el
Q-learning tabular, se contesta con el mismo AOS con estado aprendiendo de esa forma (`--forma-modo q`, brazo `aprendeq` del piloto, 100 medias corridas). De paso se corrigió el lector, antes de usarlo: no contaba la generación 0, y en su propio mundo inventado elegía mal una casilla en 29 de 40 ensayos; corregido, en 1 de 40.

**Por qué.** El AOS con estado simple de la sección 36 tiene la regla escrita a mano. La objeción es inmediata: eso es configurar, no aprender. Aquí la tabla sale de los datos, y de paso se ve si hace falta mirar el estado.

**Qué cambió a las 01:21 y por qué.** En la primera versión cada respuesta multiplicaba las tasas vigentes, así que se iban acumulando y nunca se deshacían: con la mezcla aleatoria 3, el termostato terminaba dando 57 % de los hijos a borrar
neurona para siempre, aunque la red ya estuviera en su tamaño. Ahora la tabla no tiene memoria: lo que se hace depende sólo de cómo está la red en ese momento. También baja de seis casillas a cinco.

**Estado y respuestas.** Una frase: *según la forma de la red, cuánto se agrega por cada cosa que se borra*.

| | casilla 1 | casilla 2 | casilla 3 |
|---|---|---|---|
| Neuronas, sobre las iniciales | en su tamaño (hasta 1.05) | creció (más de 1.05) | |
| Conexiones, sobre las iniciales | pocas (menos de 2/3) | normales (hasta 1.5) | muchas (más de 1.5) |

En cada casilla caben tres respuestas: *borrar* (1 que agrega por 3 que borran), *parejo* (1 por 1) y *agregar* (3 por 1). Se reparte lo que la mezcla ya le daba a ese par de operadores; el resto de la mezcla no se mueve. Se decide cada 75
generaciones con el promedio de las últimas 50. En corridas viejas, los cortes dejan dentro de «en su tamaño» y «normales» a las redes que rinden, en los tres robots. Con `--op-mask`.

**Cómo aprende.** Cada corrida de entrenamiento lleva una tabla sorteada, fija de principio a fin, y al terminar se mira a dónde llegó. En cada casilla se queda la respuesta que rindió más en promedio. Es aprendizaje por refuerzo de Monte
Carlo explorando en la tabla y no en cada decisión (como PGPE; Sehnke y otros, 2010): una sola decisión cambia muy poco el resultado y el ruido la tapa, pero una tabla entera se nota.

**Diseño.** 81 tablas de las 243 posibles, por arreglo ortogonal: cada par y cada trío de respuestas aparece el mismo número de veces. Cada tabla parte de su propia mezcla al azar, sorteada aparte (ninguna es de las 100 del profesor, que
quedan para probar). Las mismas 81 tablas con las mismas mezclas en los tres robots: 243 medias corridas, semillas 1401–1481, `data/ciclo/TABLAS.txt`. Sólo aquí el tope de neuronas ocultas es 128 y no 512, para que las tablas que inflan la red
no tarden diez veces más.

**Lectura** (`analysis/tablas_sorteadas.py leer`). Examen como fracción de la mejor referencia del filtro, promediado en los tres robots. El efecto de una casilla se mide sólo entre las corridas que pasaron por ella antes de la generación 2250:
la respuesta se sorteó y no influye en entrar por primera vez, así que la comparación es justa. IC remuestreando tablas.

1. *Tabla aprendida:* en cada casilla, la respuesta de mejor promedio. El intervalo de 90 % se informa, no decide: en cinco mundos inventados, exigirlo sacaba tablas iguales o peores que quedarse con el mejor promedio.
2. *Su gemela sin estado:* la mejor respuesta siempre igual, sacada de las mismas 243 corridas.
3. *¿Depende del estado?* Se compara lo que vale borrar en vez de agregar en la primera casilla y en la última de cada par. «Depende» si el intervalo de 95 % de la diferencia no incluye 0.
4. *¿Hace falta mirarlo?* Si la tabla le saca a su gemela menos de 0.05 de la referencia, se escribe que no hace falta, aunque 3 diga que depende. Pueden pasar las dos cosas: que borrar convenga mucho cuando la red creció y no moleste cuando
   está en su tamaño. Entonces basta con borrar siempre.
5. *Q-learning tabular con las mismas decisiones* (6 casillas × 9 respuestas, premio = lo que sube el nivel hasta la decisión siguiente). Se informa qué tabla saca y cuánto cambia al repetir el sorteo de corridas. No decide nada: es para mostrar
   con datos propios si sirve o no el método que propuso el autor.

**La prueba.** La tabla aprendida y su gemela se congelan y entran a las 100 mezclas del profesor (sección 36), en lugar de la escrita a mano y de «equilibrada». Si las dos responden igual en todas las casillas, corre una sola y se escribe que no es
un AOS con estado. Después, Ant: ninguna de estas corridas lo usa, así que ahí se ve si lo aprendido sirve en un robot nuevo.

**Predicciones.** Neuronas: borrar cuando la red creció, y parejo o borrar cuando está en su tamaño. Conexiones: agregar cuando hay pocas y parejo cuando son normales; con muchas no apuesto, porque la recta congelada de las 01:03 dice que el péndulo pide
una cosa y Walker2d la contraria. Probabilidad de que la respuesta dependa del estado: 0.5 en neuronas y 0.4 en conexiones. Probabilidad de que además haga falta mirarlo (punto 4): 0.25. Q-learning tabular: tabla distinta, que cambia mucho al repetir
el sorteo.

**Cuánto ve** (`ensayo`, un mundo inventado donde inflarse y quedarse sin conexiones hacen daño, cuatro sorteos): encuentra «si creció, borra» las cuatro veces (+0.13 a +0.17 de la referencia, intervalo de ±0.09). Las casillas de pocas y muchas
conexiones las visitan sólo unas 65 de las 243 corridas y quedan con ±0.25: ahí la tabla puede salir mal. Si eso termina importando, se agregan otras 81 tablas partiendo de mezclas que las visiten.

**Costo.** 1900 horas-hebra, unas 4 horas y media de mullo entero.

## 38. Empates en el cruce: ¿explican lo mal que rinde la mezcla uniforme en el péndulo? (escrita el 23 dic 2026, 00:55, con 0 corridas)

**Qué encontré.** Al cruzar dos redes, los genes que tiene una sola de ellas se heredan de la de mejor fitness. Falta decidir qué pasa si las dos tienen exactamente el mismo fitness, y ahí hay tres versiones:

| versión | en un empate, el hijo recibe |
|---|---|
| nuestro programa, desde siempre | los genes sobrantes de las dos redes |
| artículo de NEAT (2002), figura 4 | los sobrantes se heredan «al azar», y el hijo dibujado los trae todos |
| código original de NEAT, en C++ | sólo los sobrantes de la red más chica («If they are the same, use the smaller one's disjoint and excess genes only») |

En casi todos los casos da lo mismo, porque los empates son raros: 4 a 6 % de los cruces en Hopper, 1 a 3 % en Walker2d y 0.6 a 3 % en Ant. La excepción es el péndulo con la mezcla uniforme: 9 % al principio y 50 % al final. Cada
cruce empatado agrega entre 0.16 y 0.34 neuronas y los demás no agregan ninguna, así que la red crece aunque agregar y borrar neurona tengan la misma probabilidad. Con las otras mezclas del péndulo los empates son 2 a 4 %.

**Por qué importa.** Buena parte de lo que mostramos con recursos limitados se apoya en que la uniforme rinde mal en el péndulo (14.1 s contra 36.8 s de Optuna). Si la causa fuera esta regla, el efecto sería en parte de nuestra versión
del cruce y no de la mezcla.

**Qué se corre.** Péndulo, recursos limitados, corridas enteras, con la regla del código original (`--tie-rule chica`, binario `neat_snn_R2`, que sin esa opción da lo mismo que los anteriores bit a bit): la uniforme en las semillas
701–720 y las aleatorias 1 y 3 en 711–720. Se comparan semilla a semilla con las corridas que ya existen, de la misma máquina. La aleatoria 1 deja la red casi sin conexiones y la 3 la infla por su cuenta (31 % de agregar neurona): son
las dos formas de mezcla mala.

**Regla.** Examen, razón regla original / regla nuestra con IC de 95 % pareado por semilla, en la uniforme.

- *Lo explica:* todo el intervalo sobre 1 y promedio de 29.4 s o más (80 % de Optuna).
- *Lo explica en parte:* todo el intervalo sobre 1 y promedio menor.
- *No lo explica:* el intervalo incluye 1.

**Qué se hace en cada caso.** Si no lo explica, la diferencia con el código original se declara en la tesis con esta prueba al lado. Si lo explica, entero o en parte, se le dice al autor de inmediato y con los números: cambiar la
regla obliga a repetir en el péndulo el filtro de las 100 mezclas y la comparación de las 10 peores, y eso lo decide el autor. En las aleatorias 1 y 3 se informa la misma razón; no deciden.

**Predicciones.** Lo explica 0.35, en parte 0.20, no 0.45. En contra pesa que, entre las 20 corridas viejas de la uniforme, las de red inflada no son las peores (las 6 con
más de 100 neuronas ocultas en su mejor red promedian 15.5 s y las otras 14, 13.5 s). La red final con la regla original: menos de 40 neuronas. Aleatoria 1: igual o peor, porque en los empates ganaría la red más pelada. Aleatoria 3: igual.

### 38.1 Resultado con la mezcla uniforme (leído el 23 dic 2026, 03:34, 20 de 20 corridas, 0 fallos)

**No lo explica.** Con la regla del código original la uniforme da 14.9 s y con la nuestra 14.1 s: razón 1.05 [0.69, 1.66], mejor en 9 de 20 semillas, y fracasan 14 de 20 en los dos casos. El péndulo no se repite y la diferencia con el código
original se declara en la tesis con esta prueba al lado.

**Lo que sí cambia es la red.** Al final de la corrida (mediana, partiendo de 20 neuronas y 36 conexiones):

| regla de empates | neuronas | conexiones | examen |
|---|---|---|---|
| nuestra | 406 | 753 | 14.1 s |
| código original | 25 | 13 | 14.9 s |

La regla original evita que la red se infle, pero la deja con un tercio de sus conexiones. Son dos deformaciones contrarias con el mismo resultado, y es lo que decía la recta de la forma, congelada a la 01:03 con otras corridas: 17.3 s con la regla
original y 17.0 con la nuestra a media corrida (curva reservada en esa generación, 13.6 y 14.1). O sea, la uniforme rinde mal en el péndulo porque saca a la red de su forma, para el lado que sea.

Las aleatorias 1 y 3 (informativas, no deciden; leídas a las 06:51, 20 de 20, 0 fallos) tampoco cambian: 3.1 contra 3.4 s (0.90 [0.59, 1.30]) y 16.1 contra 13.9 s (1.16 [0.58, 2.54]), con la red igual de pelada (7 y 12 conexiones) y de inflada (532 neuronas las dos). De las predicciones: «no lo explica» llevaba 0.45, la más alta de las tres; la red final de menos de 40 neuronas se cumplió.

## 39. Otras malas configuraciones: ¿el mismo AOS con estado protege cuando lo mal puesto no es la mezcla? (escrita el 23 dic 2026, 01:43, con 0 corridas)

*Precisiones a la lectura de esta sección: secciones 53 (23 dic, 14:33) y 53.2 (17:09). La sección 55 (21:52) hace la misma pregunta con cien configuraciones sorteadas, no elegidas.*

**Por qué.** La sección 36 pone el AOS con estado encima de cien mezclas mal elegidas. Queda la respuesta fácil: «use la uniforme y listo». Pero la uniforme anda bien porque nuestra lista de operadores está balanceada: por cada uno que
agrega hay uno que borra. El NEAT original no trae ninguno que borre, y por eso sus autores tuvieron que bajar a mano las tasas de agregar neurona y conexión a 3 y 5 %. Esas tasas cuidan la forma de la red, que es lo que mira el AOS con
estado. Si es así, el mismo método tiene que servir también cuando lo que está mal puesto es otra cosa.

**Dos configuraciones, las dos sacadas de la literatura.**

| | qué cambia | de dónde sale | qué le hace a la red |
|---|---|---|---|
| Sin operadores que borren | quedan 9 de los 11 operadores | NEAT (Stanley y Miikkulainen, 2002) | sólo puede crecer |
| Red inicial rala | parte con una sola entrada, al azar, conectada a todas las salidas | FS-NEAT (Whiteson y otros, 2005) | parte con 3 a 6 % de las conexiones de siempre |

**Cuatro brazos en cada una:** la uniforme sobre los operadores que hay; las tasas que eligieron a mano los autores de NEAT (0.81 a los pesos, 0.06 y 0.04 a agregar conexión y neurona); el AOS sin estado (AP); y el AOS con estado, que es la
tabla de rescate del cuaderno (23 dic, 01:25) sin afinarle nada. Dos cosas se adaptan porque la configuración obliga: sin operadores que borren, «reparar» es dejar de agregar; con la red rala, el tamaño se mide contra la red inicial
completa (todas las entradas con todas las salidas) y no contra la rala. Ahí parte ya en la casilla «pelada», porque la primera mirada es en la generación 0. El AOS sin estado lleva la corrección de H5
si H5 la adopta.

**Dos cambios antes de lanzar** (23 dic, 02:56, 0 corridas de esta sección, sin leer el piloto ni H6).

1. *El AOS con estado es ahora el que aprende solo qué le hace cada operador a la red* (cuaderno, 23 dic, 02:46; `--selector forma --op-mask`). La tabla de rescate había que escribirla distinta en cada configuración, y eso contradecía la pregunta. Éste corre con el mismo
   comando en las dos configuraciones y en los tres robots, sin adaptarle nada: descubre que no tiene con qué borrar y mide siempre contra la red inicial completa.
2. *Quinto brazo, `fija`, el rival sin estado* (cuaderno, 23 dic, 02:28): sin operadores que borren, la uniforme sin «agregar neurona»; con red rala, la uniforme que agrega tres conexiones por cada una que borra y borra tres neuronas por cada una que agrega. Es lo
   que haría a mano alguien que ya entendió el problema.

3. *Sexto brazo, `congelar`* (03:45): la uniforme sin los operadores que cambian la estructura. Es lo más simple que cualquiera propondría. Sin operadores que borren debería andar bien; con la red rala no puede funcionar, porque se queda para siempre con una sola entrada conectada. Es lo que separa a «no tocar la red» de «cuidar la red».

4. *Las dos versiones del AOS con estado* (05:37, 0 corridas): se agrega `mantiene` (cuaderno, 05:16) en las dos configuraciones, con el mismo comando de siempre y sin adaptarle nada. Decide la que quede elegida; la otra se informa. Los dos brazos del AOS sin estado van en un archivo aparte (`MALCONFa.txt`), porque esperan a H5. El péndulo corre primero.
   Sin robot, `mantiene` lleva la red rala a su tamaño normal en los tres robots, y sin operadores que borren la deja en su tamaño inicial.

**Diseño.** Tres robots × 10 semillas nuevas (1371–1380) × 12 brazos = 360 medias corridas (g3750), examen de 100 episodios, `data/ciclo/MALCONF.txt`, binario R3. Reemplaza a H2 (red inicial rala con la uniforme sola, 60 corridas, ninguna partió).

**Lectura** (`analysis/malconf.py`). Examen como fracción de la mejor referencia del filtro a media corrida, promediando los tres robots, pareado por semilla. Son dos configuraciones, así que decide el intervalo de 97.5 %.

1. *Principal:* AOS con estado menos uniforme. «Protege» si el intervalo queda entero sobre 0.
2. *AOS con estado menos AOS sin estado,* igual.
3. *AOS con estado menos las tasas de NEAT 2002.* Si la diferencia es menor que 0.05, se escribe que las tasas de sus autores también bastan.
4. *AOS con estado menos la mezcla fija que empuja a la red inicial* (`fija`). «Hace falta mirar la red» si el intervalo queda entero sobre 0. Si la diferencia es menor que 0.05: «basta una mezcla fija, si uno ya sabe qué está mal».
5. *¿Llega?* Si en los tres robots alcanza 0.85 del nivel de la configuración normal.
6. *Mecanismo:* neuronas y conexiones al final, en veces la red inicial completa.
7. *AOS con estado menos no tocar la estructura* (`congelar`; agregada el 23 dic, 10:36, sin leer ningún examen de esta sección). Con la red inicial rala, «ahí no basta con no tocar la estructura» si el intervalo queda entero sobre 0. Sin operadores que borren se espera un empate: si la diferencia es menor que 0.05, «ahí basta con no tocarla».

**Qué se dice en cada caso.** Si protege en las dos: el mismo AOS con estado corrige tres errores de configuración distintos (la mezcla, la lista de operadores y la red inicial), porque los tres dañan lo mismo, la forma de la red. Si protege en una,
se dice cuál. Si en ninguna, el método sólo sirve para mezclas malas.

**Qué no se va a afirmar.** Que estas configuraciones sean mejores que la normal: se usan porque son razonables y salen mal. Sin operadores que borren hay una respuesta sin estado igual de simple, no agregar nunca (en el péndulo da 34 a 36 s,
corridas del 24 de noviembre); lo que se prueba es que un solo método, sin saber cuál es el problema, sirva para los tres.

**Predicción sin robot** (23 dic, 03:45, 0 corridas). Se corrió cada brazo en un NEAT donde el puntaje es un número al azar (4 semillas, tarda minutos), se midió la forma que toma la red y la recta congelada del cuaderno la convirtió en nivel. En fracción de la configuración normal (péndulo / Hopper / Walker2d):

| | uniforme | NEAT 2002 | mezcla fija que empuja a la red inicial | sin tocar la estructura | AOS con estado |
|---|---|---|---|---|---|
| Sin operadores que borren | 0.38 / 0.36 / 0.40 | 0.65 / 0.58 / 0.57 | 0.88 / 0.90 / 0.71 | 0.86 / 0.94 / 0.79 | 0.92 / 0.85 / 0.67 |
| Red inicial rala | 0.24 / 0.65 / 0.48 | 0.54 / 0.63 / 0.63 | 0.82 / 0.88 / 0.67 | 0 / 0.58 / 0.40 | 0.72 / 0.90 / 0.74 |

O sea: el AOS con estado y la mezcla fija que empuja a la red inicial deberían empatar en las dos (0.81 y 0.83; 0.79 y 0.79). La diferencia es que la mezcla fija hubo que escribirla distinta en cada configuración, sabiendo cuál era el problema. «Sin tocar la estructura» debería empatar en la primera y fallar en la segunda. Y las tasas
de NEAT 2002 deberían quedar en 0.60 y no en el 0.75 de abajo, porque agregan 0.04 neuronas por generación y eso, a media corrida, son 150 neuronas ocultas. El AOS sin estado no se puede predecir así, porque aprende del puntaje.

**Predicciones.** Sin borrar: uniforme 0.45, NEAT 2002 0.75, AOS sin estado 0.5, AOS con estado 0.85. Rala: 0.4, 0.7, 0.45 y 0.8. Probabilidad de «protege»: 0.8 en cada una; de llegar a 0.85 en los tres robots, 0.35. Con 10 semillas se ve una
diferencia de 0.25 en 87 de cada 100 casos y una de 0.15 en 46.

**Costo.** 1700 horas-hebra, unas cuatro horas de mullo entero.

**Precisión del 23 dic, 06:04 (leídos sólo los tamaños de una semilla, a los 10 minutos; ningún examen).** La parte del péndulo corre completa en xi (trabajo 1328390, 120 medias corridas, binario R6 compilado ahí, md5 80b83cae…, con su batería aprobada), y los dos brazos del AOS sin estado, cuando H5 esté leída, también. Hopper y Walker2d corren en
mullo, cada robot entero en una sola máquina, y sólo con la versión del AOS con estado que quede elegida en el piloto.

**Cambios antes de lanzar Hopper y Walker2d** (23 dic, 11:17; leído el péndulo, que está en 39.1; 0 corridas de esta sección en los otros dos robots).

1. *Las dos versiones del AOS con estado simple corren también en Hopper y Walker2d,* para no esperar al piloto que elige una. Sigue decidiendo la elegida; la otra se informa. Son 40 medias corridas más.
2. *Además del promedio de los tres robots, se lee cada robot por separado,* porque la pregunta del autor es dónde sirve un AOS en Hopper y en Walker2d. Dos comparaciones por configuración: AOS con estado menos uniforme y menos AOS sin estado. Con 10 semillas decide el intervalo de 99 %. Si no decide y la diferencia es de 0.10 o más, se agregan 10 semillas (1531–1540) y decide el de 95 %.
3. *Lectura 8, «¿hay un solo método que no se hunda?»* Tres situaciones: las 10 peores mezclas (sección 35, corrida entera, contra Optuna), sin operadores que borren y red inicial rala. Un método se hunde en una situación si su promedio queda bajo la mitad de la referencia, que es el corte de «fracasa» de toda la tesis. Se escribe «el AOS con estado es el único que no se hunde en ninguna» sólo si se mantiene en 0.50 o más en las nueve
   casillas (tres situaciones por tres robots) y cada uno de los otros (uniforme, AOS sin estado, tasas de NEAT 2002 y no tocar la estructura) cae en alguna. Las mezclas `fija` no cuentan como un método: hubo que escribir una distinta para cada problema.
4. Los brazos que inflan la red llevan 4 hebras en vez de 2. El resultado no cambia.

*Predicción para Hopper y Walker2d*, en fracción del nivel sano. Sin operadores que borren: uniforme 0.55 y 0.60, NEAT 2002 0.55 y 0.60, AOS sin estado 0.45 y 0.45, sin tocar la estructura 0.95 y 0.85, AOS con estado 0.95 y 0.85. Red rala: 0.50 y 0.40, 0.50 y 0.45, 0.45 y 0.35, 0.35 y 0.25, 0.85 y 0.75. Probabilidad de que el AOS con estado supere al AOS sin estado en el promedio de los tres
robots: 0.97 y 0.93. De que además lo supere en Hopper solo y en Walker2d solo, en las dos configuraciones: 0.55. De que sea «el único que no se hunde»: 0.45; lo más dudoso es que los otros se hundan también en esos dos robots, donde la forma de la red pesa menos.

### 39.1 Resultado en el péndulo (leído el 23 dic 2026, 11:15; 140 de 140 medias corridas en xi, 0 fallos; `results/malconf.csv`)

Segundos en pie (fracción de los 36.4 s de la mezcla de Optuna con la configuración normal); 10 semillas; entre paréntesis, cuántas de las 10 corridas fracasan (bajo 18.2 s).

| | uniforme | NEAT 2002 | sin tocar la estructura | mezcla fija hecha para el problema | AOS sin estado (AP) | AOS con estado, `aprende` | AOS con estado, `mantiene` |
|---|---|---|---|---|---|---|---|
| Sin operadores que borren | 24.9 (2) | 13.1 (7) | 34.7 (0) | 32.4 (1) | **6.3 (9)** | 37.2 (0) | **35.0 (0)** |
| Red inicial rala | 2.1 (10) | 2.6 (10) | 0.6 (10) | 31.0 (1) | **11.6 (8)** | 27.1 (2) | **27.9 (3)** |

Diferencias en fracción del nivel sano, con intervalo de 97.5 % (`aprende` / `mantiene`):

| AOS con estado menos… | sin operadores que borren | red inicial rala |
|---|---|---|
| uniforme | +0.34 [0.12, 0.55] / +0.28 [0.02, 0.50]: protege | +0.69 [0.45, 0.89] / +0.71 [0.51, 0.88]: protege |
| AOS sin estado | +0.85 [0.70, 0.97] / +0.79 [0.60, 0.95] | +0.43 [0.17, 0.67] / +0.45 [0.09, 0.76] |
| NEAT 2002 | +0.66 [0.43, 0.85] / +0.60 [0.39, 0.79] | +0.67 [0.42, 0.89] / +0.69 [0.52, 0.86] |
| sin tocar la estructura | +0.07 [−0.06, 0.18]: no se separan / +0.01 [−0.19, 0.16]: basta con no tocarla | +0.73 [0.48, 0.94] / +0.75 [0.56, 0.92]: ahí no basta |
| mezcla fija hecha para el problema | +0.13 [−0.02, 0.32] / +0.07 [−0.14, 0.28] | −0.11 [−0.46, 0.24] / −0.08 [−0.34, 0.23] |

- *Es la primera vez que los dos AOS se separan con claridad en el péndulo.* El AOS sin estado queda debajo en las 10 semillas sin operadores que borren, y en 8 de 10 con la red rala.
- *Por qué falla el AOS sin estado.* Con la lista completa de operadores, su premio favorece borrar neuronas, y eso le deja la red chica sin que lo busque. Sin operadores que borren no tiene cómo: la red termina en 451 neuronas y 1370 conexiones (medianas), y además deja `perturb_w` en 2 %. La uniforme infla la red igual (436 neuronas y 1270 conexiones) y rinde 24.9 s, así que no todo es tamaño: ahí el AOS sin estado empeora a la mezcla de la que
  parte. Con la red rala hace lo contrario de lo que hace falta: gasta 23 % en borrar neurona y la red se queda con la mitad de las conexiones.
- *Qué hace el AOS con estado.* Sin que se le diga cuál es el problema, en un caso deja de agregar (0 % en los dos operadores que agregan) y en el otro agrega conexiones hasta completar la red (36 es la inicial normal; termina con 31 y 36, medianas de `aprende` y `mantiene`).
- *Con la red rala no recupera todo:* 0.74 y 0.77 del nivel normal, bajo el 0.85 que se pedía.
- *Lo que hay que decir al lado:* quien ya sabe cuál es el problema puede armar una mezcla fija para él: con la red rala basta con ella (−0.11 y −0.08), y sin operadores que borren no se separan (+0.13 y +0.07). Lo que el AOS con estado ahorra es saberlo. Y sin operadores que borren, contra `mantiene` basta con no tocar la estructura (+0.01), y contra `aprende` no se separan (+0.07).
- *Predicciones.* Acertó en quién gana; subestimó cuánto daña la red rala a la uniforme (0.4 previsto, 0.06 medido) y a las tasas de NEAT 2002 (0.7 y 0.07).
- Es un robot. No decide hasta tener los tres.
- *Precisión del 23 dic, 11:33.* Los intervalos de arriba salen de remuestrear 10 semillas, que los deja algo angostos. Con la t de Student todas las conclusiones se mantienen menos una: sin operadores que borren, `mantiene` contra la uniforme
  queda en [−0.03, 0.58], o sea que con esta versión y un solo robot «protege» no está del todo decidido ahí (con `aprende` sí, [0.07, 0.61]). La sección 39.2 lo repite con semillas nuevas en la otra máquina. Desde ahora, en cada robot por separado se usa la t.

### 39.2 ¿Es cosa de AP, o de cualquier AOS sin estado? ¿Y las reglas publicadas que miran el tamaño? (escrita el 23 dic 2026, 11:34, con 0 corridas; la tabla sin robot, 11:43)

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33).*

**Por qué.** 39.1 dice «el AOS sin estado se hunde», pero ese AOS es uno, AP. Y compara al nuestro con mezclas fijas, no con las reglas publicadas que también miran el tamaño (sección 49). Las dos preguntas las va a hacer cualquiera que lea la tabla.

**Diseño.** Péndulo, las mismas dos configuraciones, media corrida, 10 semillas nuevas (1541–1550), en mullo, 10 brazos en cada una: 200 medias corridas (`data/ciclo/MALOTROS.txt`, binario R11).

- *Repetición de 39.1 en otra máquina y con otras semillas:* uniforme, AP y AOS con estado (`mantiene`).
- *Otros tres AOS sin estado,* uno de cada familia de la fase 1 y con los parámetros de entonces: la variante MW, PM y el bandido FRRMAB.
- *Reglas publicadas que miran el tamaño:* la de Kennedy y Giraud-Carrier, red por red (`individuo`), y la que trae SharpNEAT (`sharpneat`).
- *Cuidar el tamaño al elegir padres,* con castigo suave y fuerte (`talla10`, `talla100`).

El AOS con estado de árboles no puede ir. Su crítico está entrenado con la lista completa de operadores y no se puede cargar con otra: habría que volver a correr y entrenar. Se dice en la tesis como una diferencia entre los dos.

**Lectura** (`analysis/malconf.py otros`). Pareada por semilla, con la t de Student, en fracción de los 36.4 s.

1. *¿Es cosa de AP?* AOS con estado menos cada uno de los cuatro AOS sin estado, intervalo de 98.75 %. Si en las dos configuraciones los cuatro intervalos quedan sobre 0: «ninguno de los cuatro AOS sin estado que probamos protege». Si alguno no se separa, se nombra. Si alguno llega a 0.85 en las dos, el problema era AP y el titular cambia.
2. *Las reglas publicadas y el castigo al tamaño.* Un método aguanta si su promedio es 0.50 o más en las dos configuraciones, que es el corte de la lectura 8. De los dos castigos cuenta el mejor. Si alguno aguanta, «el único que no se hunde» deja de ser cierto entre todos los métodos y queda sólo entre los que no miran el tamaño, y se escribe así: lo que
   protege es mirar el tamaño de la red, y no nuestro algoritmo en particular. Se informa además la diferencia con cada uno, con intervalo de 95 %; con 10 semillas no alcanza para decir que son iguales.
3. *Repetición.* AOS con estado menos uniforme y menos AP, intervalo de 97.5 %. Después se juntan las 20 semillas de las dos máquinas, cada una pareada con las suyas.

**Predicción sin robot** (puntaje al azar, 4 semillas, recta congelada; no vale para los AOS sin estado, que aprenden del puntaje):

| | sin operadores que borren | red inicial casi sin conexiones |
|---|---|---|
| uniforme | 0.40 (392 neuronas, 1161 conexiones) | 0.25 (29 y 12) |
| `individuo` | 0.37 (411 y 1168) | 0.81 (21 y 35) |
| `sharpneat` | 0.81 (32 y 72) | 0.31 (23 y 11) |
| `talla10` | 0.69 (238 y 834) | 0.58 (28 y 34) |
| `talla100` | 0.85 (25 y 55) | 0.68 (22 y 35) |
| AOS con estado, `mantiene` | 0.86 (20 y 36) | 0.78 (22 y 35) |

Una red normal tiene 20 a 22 neuronas y 36 conexiones. Con cientos de conexiones de más la recta queda fuera de lo que vio al ajustarse y no es de fiar: en 39.1 la uniforme sin operadores que borren dio 0.68, no 0.40.

- *`individuo` sin operadores que borren* no tiene con qué achicar la red, y su regla no dice qué hacer entonces: se comporta como la uniforme. Con la red rala debería andar tan bien como el nuestro.
- *`sharpneat`* deja de agregar cuando pasa el doble de las conexiones iniciales, así que sin operadores que borren se queda quieta ahí. Con la red rala no hace nada: sólo pone un techo.
- *`talla100`* podría aguantar las dos.

**Predicciones, en fracción del nivel sano** (sin borrar / rala): uniforme 0.60 / 0.07, AP 0.20 / 0.30, MW 0.35 / 0.20, PM 0.40 / 0.25, FRRMAB 0.35 / 0.25, `individuo` 0.62 / 0.80, `sharpneat` 0.60 / 0.10, el mejor castigo al tamaño 0.75 / 0.60, AOS con estado 0.93 / 0.78. Probabilidad de «ninguno de los cuatro AOS sin
estado protege»: 0.6. De que alguna regla publicada o el castigo aguante las dos: 0.7.

**Costo.** 600 horas-hebra, algo más de una hora de mullo entero. Va después de las 10 peores de Hopper y Walker2d y de los pilotos.

## 40. Tamaño a pedido: el AOS con estado convierte el tamaño de la red en una decisión (escrita el 23 dic 2026, 04:01, con 0 corridas)

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33).*

**Por qué.** Con una mezcla fija el tamaño de la red es un accidente: lo decide la cuenta «(agregar − borrar) × generaciones» y la evolución no lo nota. Hasta aquí el AOS con estado sólo se usó para defender el tamaño inicial, y ahí tiene un rival fácil: no tocar la estructura. Esta sección le pide algo que una mezcla fija no puede hacer,
**mantener el tamaño que uno elija**. Sirve para dos cosas.

1. *Como herramienta.* Hasta ahora la relación entre forma y nivel se vio comparando mezclas distintas, que también difieren en otras cosas. Aquí todos los brazos llevan la misma mezcla debajo (la uniforme) y sólo cambia el tamaño que se le pide a la red. Si el nivel cambia, la causa es el tamaño.
2. *Como uso propio del AOS.* Un controlador de neuronas con impulsos interesa en hardware neuromórfico, donde las neuronas y las sinapsis son pocas. Poder decir «dame una red de 100 sinapsis» es útil aunque no camine más lejos.

**El método.** Es el mismo AOS con estado simple (`--selector forma --op-mask`), con otra zona. Binario `build/neat_snn_R4` = R3 más dos opciones: `--forma-n-lo`, un mínimo de neuronas, y `--forma-hijo`, que elige el operador que más acerca **entre los que ese hijo puede recibir**. Esa segunda opción corrige un defecto que sólo aparece al
pedir menos conexiones: el mejor operador según la tabla era borrar neurona, que no se puede aplicar si no quedan ocultas. En la zona normal las dos versiones dan corridas idénticas bit a bit (12 de 12 sin robot), así que es un solo método.

**Lo que ya se sabe sin robot** (puntaje al azar, tarda minutos). Desde cuatro mezclas muy distintas (uniforme, tasas estándar, aleatorias 1 y 3), Hopper y Walker2d pasan entre 90 y 100 % de las generaciones a menos de 15 % de las conexiones pedidas. De las cien mezclas fijas, ninguna mantiene ninguno de los cinco tamaños en ninguno de los tres robots; el AOS con estado, partiendo de esas cien, los mantiene en las cien (Hopper y Walker2d).

**Diseño** (`data/ciclo/PEDIDO.txt`). Tres robots × cinco tamaños × 10 semillas = 150 medias corridas (g3750), examen de 100 episodios. Semillas 1361–1370, las del piloto, porque el control ya corre ahí: el mismo AOS desde la uniforme con su zona normal (`uni__aprende`).

| brazo | qué se le pide | péndulo | Hopper | Walker2d |
|---|---|---|---|---|
| `c012` | 0.12 veces las conexiones, neuronas en su tamaño | 4 | 16 | 49 conexiones |
| `c025` | 0.25 veces | 9 | 33 | 102 |
| `c050` | 0.5 veces | 18 | 66 | 204 |
| control | 0.8 a 1.5 veces | 36 | 132 | 408 |
| `n2` | 2 veces las neuronas, 0.8 veces las conexiones o más | 20 | 28 | 46 neuronas ocultas |
| `n4` | 4 veces | 60 | 84 | 138 |

**Dos versiones** (precisado el 23 dic, 05:37, con 0 corridas de esta sección). En el péndulo corren las dos versiones del AOS con estado simple, cada una con su control del piloto (`uni__aprende` y `uni__mantiene`), y las semillas son las mismas. La segunda pide el tamaño directo (`--forma-n-obj`, `--forma-c-obj`; `data/ciclo/PEDIDOm.txt`). En Hopper y Walker2d corre sólo
la elegida con la regla del cuaderno, y con ella se hace la lectura. Sin robot, la segunda versión cumple los cinco tamaños en Hopper y Walker2d (86 a 100 % del tiempo) y tres de los cinco en el péndulo: al pedir 0.12 y 0.25 veces las conexiones (4 y 9) se queda en 0.18 y 0.31, porque ahí el cruce agrega conexiones por su cuenta. Se espera entonces que en esas dos
casillas la regla 1 diga «no obedece»; el nivel se lee igual, contra el tamaño que de verdad tuvo la red.

**Lectura** (`analysis/pedido.py`), examen como fracción de la mejor referencia a media corrida (34.0 s, 11.6 m, 11.0 m), pareado por semilla:

1. *¿Obedece?* Fracción de las generaciones desde la 750 a menos de 15 % de lo pedido, o de una conexión si 15 % es menos que eso (precisado a las 04:08 con 0 corridas: en el péndulo 0.12 veces son 4 conexiones), por casilla. «Obedece» si la mediana de las semillas es 80 % o más en las 15 casillas; si no, se dice en cuáles.
2. *Principal, ¿el tamaño es la causa del nivel?* En cada robot, control menos el promedio de los dos extremos (`c012` y `n4`). «En este robot el tamaño de la red causa el nivel» si el intervalo de 98.3 % (son tres robots) queda entero sobre 0. Si queda entre −0.10 y +0.10, «aquí el tamaño no importa», y hay que corregir la explicación de por qué
   fallan las mezclas malas. Cualquier otra cosa, «no alcanza para decidir».
3. *¿Acierta la recta congelada?* Correlación entre lo que predijo y lo que salió en las 18 casillas (con el control). Acierta si es 0.7 o más.
4. *¿Cuánto se puede achicar?* El tamaño más chico cuyo nivel queda a menos de 0.10 del control. Exploratorio.
5. *¿Hay un tamaño mejor que el normal?* Si algún brazo supera al control con su intervalo de 99 % sobre 0, no se afirma nada todavía: se repite con 20 semillas nuevas (1501–1520), corrida entera, al lado de la uniforme y de la mezcla de Optuna.

**Predicciones** (recta congelada sobre la forma que toma la red sin robot, dos semillas):

| | c012 | c025 | c050 | control | n2 | n4 |
|---|---|---|---|---|---|---|
| Péndulo | 0.03 | 0.31 | 0.55 | 0.74 | 0.36 | 0.23 |
| Hopper | 0.69 | 0.77 | 0.85 | 0.91 | 0.81 | 0.64 |
| Walker2d | 0.58 | 0.65 | 0.71 | 0.77 | 0.71 | 0.55 |

Probabilidades: que obedezca, 0.9. Que el tamaño sea la causa: péndulo 0.95, Hopper 0.5, Walker2d 0.45. Que la recta acierte, 0.75. Mi apuesta contra la recta: en Walker2d `c050` queda igual o mejor que el control, porque las redes peladas de H6 van mejor que la uniforme a esa altura (cuaderno, 23 dic, 03:58). Que algún tamaño supere al control en Hopper o Walker2d y se
confirme: 0.15.

**El rival.** Un tope de neuronas (`--max-hidden`) también mantiene la red bajo un límite, si la mezcla la infla. Es la versión más tosca de lo mismo: también mira la red, hijo por hijo, y sólo sirve hacia arriba. Castigar el tamaño en el puntaje es la otra respuesta conocida; pide ajustar el castigo por robot y no entrega un tamaño elegido. Los dos se mencionan;
no se corren salvo que esta sección resulte. En programación genética hay un método parecido en el fin, que acepta o rechaza hijos según su tamaño (Dignum y Poli 2008; Silva, Dignum y Vanneschi 2012); aquí no se bota ningún hijo, se elige el operador.

**Qué no se va a afirmar.** Que una red más chica sea mejor, si sólo queda igual. Ni que esto mejore a Optuna: eso lo dice sólo la lectura 5 con su confirmación.

**Costo.** 1000 horas-hebra, unas dos horas y media de mullo entero. Va detrás del piloto en Hopper y Walker2d.

**Rediseño del 23 dic, 10:17 (0 corridas de esta sección en los tres robots). Reemplaza al diseño y a la lectura de arriba.** Sale de la revisión del diseño, que encontró dos problemas.

- *Tamaño y forma iban mezclados.* Los dos extremos de la lectura principal (`c012` y `n4`) también bajan las conexiones que hay por neurona. Si caen, no se sabe si importa el tamaño o la forma. En las cien mezclas del péndulo, las redes que crecieron con sus conexiones dan 18.9 s (15 mezclas) y las que crecieron sin ellas, 10.8 s (38).
- *Faltaba el rival más simple a igual tamaño:* partir con la red del tamaño que uno quiere, con las conexiones sorteadas, y no tocar nunca la estructura. Ahí también «se pide» un tamaño, y no hace falta ningún AOS.

*Archivo* `data/ciclo/TAMANO.txt`: 540 corridas **enteras** (g7500), semillas nuevas 1401–1420, mullo, binario R11, siempre con la mezcla uniforme debajo. Corre con la versión del AOS con estado simple que quede adoptada (está escrito con `mantiene`; si queda `aprende`, se cambia antes de lanzar).

| brazo | conexiones, en veces la inicial | neuronas | quién cuida el tamaño |
|---|---|---|---|
| `normal` | 1 | 1.1 | AOS con estado |
| `c050`, `c025`, `c012` | 0.5, 0.25 y 0.12 | 1 (decía 1.1; corregido a las 13:40, abajo) | AOS con estado |
| `q050`, `q025`, `q012` | 0.5, 0.25 y 0.12, sorteadas al partir | 1 | nadie: la mezcla no trae los operadores que cambian la estructura (cómo parten, abajo) |
| `n4` | 1 | 4 | AOS con estado |
| `n4c4` (péndulo y Hopper), `n2c2` (Walker2d) | 4 (2 en Walker2d) | 4 (2 en Walker2d) | AOS con estado |

*Cómo parten los brazos `q`* (corregido a las 10:36, con 0 corridas). Cada una de las 20 redes sortea exactamente la cantidad pedida de conexiones (`--init-exacta`), y el hijo de dos padres empatados hereda la estructura de uno solo (`--tie-rule chica`, como el NEAT original). Así la red tiene siempre el tamaño pedido, y el rival conserva su ventaja: la selección puede quedarse con el mejor de 20 sorteos. Con el sorteo por par y nuestro cruce, el péndulo se iba de 0.5 a entre 0.44 y 0.97 veces las conexiones, porque dos padres empatados suman sus genes.

*Lectura* (`analysis/tamano.py`), por robot, examen en fracción de la mezcla de Optuna a corrida entera (en Walker2d, de la uniforme; las 40 semillas de la sección 35), pareado por semilla, con t de Student. Cuando una regla tiene un margen de ±0.10, primero se mira si el intervalo cabe entero en él («en la práctica dan lo mismo») y sólo si no cabe se pregunta de qué lado queda.

1. *¿Obedece?* Igual que arriba: mediana de 80 % o más de las generaciones a menos de 15 % de lo pedido, casilla por casilla. En el péndulo `c012` puede quedar justo bajo el 80 % (corregido a las 13:40, abajo).
2. *Principal: a igual tamaño, ¿vale la pena buscar qué conexiones tener?* Promedio de `c012`, `c025` y `c050` menos el de `q012`, `q025` y `q050`, intervalo de 98.3 % (son tres robots). Sobre 0: «el AOS con estado entrega redes del tamaño pedido que rinden más que una red sorteada de ese tamaño». Dentro de ±0.10: «basta con sortear la red del tamaño que se quiere y no tocarla».
3. *¿Cambiar el tamaño cambia el nivel?* `normal` menos el promedio de `c012` y `n4`, intervalo de 98.3 %. Sobre 0: «sacar a la red de su forma baja el nivel».
4. *¿Es el tamaño o la forma?* `normal` menos la red agrandada con sus conexiones, y esa red menos `n4` (en Walker2d la agrandada es de 2 veces y `n4` de 4, así que sólo vale la primera resta), intervalos de 95 %. Si la primera cabe en ±0.10: «agrandar la red sin cambiarle la forma no cuesta: lo que importa es cuántas conexiones hay por neurona». Si la primera queda sobre 0 y la segunda cabe en ±0.10: «importa el tamaño». Si las dos
   quedan sobre 0: «importan las dos cosas». Lo demás: no se sabe.
5. *¿Cuánto se puede achicar?* El tamaño más chico en que el piso del intervalo de 95 % contra `normal` queda sobre −0.10. Se dice con sus conexiones y con los eventos de sinapsis por segundo.
6. *¿Hay un tamaño mejor que el normal?* Igual que la lectura 5 de arriba: si alguno lo supera con el intervalo de 99 %, se repite con las semillas 1501–1520 antes de decirlo.

*Predicciones.* Lectura 2: péndulo +0.25, Hopper +0.15, Walker2d +0.10; que quede sobre 0: 0.75, 0.6 y 0.45. Lectura 3: que quede sobre 0: 0.95, 0.4 y 0.35 (a corrida entera el efecto del tamaño se achica en los dos robots). Lectura 4: la recta congelada dice 0.44 para la red agrandada con sus conexiones en el péndulo, contra 0.79 la normal y menos de 0.1 `n4`, o sea «importan las dos cosas»; en Hopper
y Walker2d dice lo contrario que en el péndulo, 0.47 y 0.50 contra 0.73 y 0.67 de `n4`: ahí sobran las conexiones y no las neuronas. *Costo:* unas 7200 horas-hebra, catorce horas de mullo. Va después de las 10 peores y de la sección 42.

**El péndulo parte antes (23 dic, 11:50, 0 corridas de esta sección).** Sus 180 corridas pasan delante de la sección 42, con `mantiene`, que es la versión que ganó el piloto en ese robot. Dos de los revisores que rehicieron hoy los cálculos llegaron por separado a lo mismo: ninguna prueba terminada cambia sólo el tamaño de la red, y mientras eso falte se puede escribir «va junto con», no «porque». Ésta es la que lo decide. Se
lee sola cuando esté completa, porque las reglas ya son por robot. Si al final queda adoptada `aprende`, el péndulo se repite con ella. Hopper y Walker2d siguen donde estaban.

**El péndulo corre en xi** (24 dic, 00:24, 0 corridas de esta sección): las 180, trabajo 1328582, con el mismo archivo y el binario R13 de xi. Todos los brazos del péndulo van en la misma máquina. La mezcla de Optuna con que se expresan los niveles se midió en mullo; las comparaciones que deciden son entre brazos de esta misma prueba.

**Corregido el 23 dic, 13:40, con 0 corridas de esta sección: ahora los brazos `c` y sus rivales `q` miden de verdad lo mismo.** Un revisor probó el diseño sin robot y encontró que en el péndulo no obedecía sólo `c012`: tampoco `c025` ni `c050` (26 y 70 % de las generaciones; quedaban en 0.32 y 0.51 veces las conexiones). La lectura principal habría comparado redes más grandes contra redes más chicas. Hay dos causas y las dos se corrigen.

- *Pedían dos cosas que no caben juntas.* Con 1.1 veces las neuronas hay dos ocultas, y cada oculta trae al menos dos conexiones: no caben en una red de 4. Ahora `c012`, `c025` y `c050` piden las neuronas de la red inicial (1 vez), igual que `q012`, `q025` y `q050`.
- *El cruce agregaba conexiones por su cuenta* cuando empatan los dos padres. Ahora todos los brazos de la sección llevan el mismo cruce que ya llevaban los `q` (`--tie-rule chica`, el del NEAT original).

| sin robot, % de las generaciones que obedece | `c012` | `c025` | `c050` | `normal` | `n4` | `n4c4` |
|---|---|---|---|---|---|---|
| péndulo, como estaba | 18 a 31 | 26 a 39 | 70 a 72 | 84 | 82 | 100 |
| péndulo, corregido | 77 a 79 | 88 a 90 | 100 | 94 | 97 | 100 |
| Hopper, corregido | 98 | 100 | 100 | | | |
| Walker2d, corregido | 96 | 100 | 100 | | | |

Sólo `c012` en el péndulo queda justo bajo el 80 % (son 4 conexiones). La lectura no cambia. La predicción de la recta para los brazos `c` se recalcula con 1 vez las neuronas: péndulo 0.60, 0.36 y 0.10 (de 0.5 a 0.12), Hopper 0.86, 0.78 y 0.70, Walker2d 0.71, 0.64 y 0.56. *Lo que hay que decir al lado:* en esta sección el AOS con estado simple va con el cruce del NEAT original, y no con el nuestro, que es el de las demás.

### 40.1 Resultado en el péndulo (leído el 24 dic 2026; 180 de 180 corridas enteras en xi, 0 fallos)

Con la misma mezcla debajo y cambiando sólo el tamaño que se le pide a la red:

| lo que se pide | examen | fracción de Optuna (36.0 s) | red al final |
|---|---|---|---|
| tamaño normal | 37.1 s | 1.03 [0.96, 1.10] | 22 neuronas, 36 conexiones |
| la mitad de las conexiones | 34.3 s | 0.95 [0.90, 1.00] | 20 y 18 |
| un cuarto | 17.0 s | 0.47 [0.34, 0.60] | 20 y 9 |
| 0.12 veces | 3.2 s | 0.09 [0.08, 0.10] | 20 y 5 (no obedece: 65 %) |
| 4 veces las neuronas | 3.0 s | 0.08 [0.07, 0.10] | 80 y 35 |
| 4 veces todo | 24.3 s | 0.67 [0.53, 0.82] | 80 y 143 |
| la mitad, sorteadas y quietas | 7.7 s | 0.21 [0.11, 0.32] | 20 y 18 |
| un cuarto, sorteadas y quietas | 2.1 s | 0.06 [0.04, 0.08] | 20 y 9 |

1. *Obedece* en todos los tamaños menos el más chico.
2. *Principal, pasa:* a igual tamaño, elegir las conexiones rinde más que sortearlas y no tocarlas, +0.40 [+0.34, +0.46].
3. *Pasa: en el péndulo el tamaño de la red es una causa del nivel,* no sólo algo que va junto con él: tamaño normal menos los dos extremos, +0.94 [+0.85, +1.04].
4. *Importan las dos cosas,* el tamaño y cuántas conexiones hay por neurona: +0.36 [+0.20, +0.52] y +0.59 [+0.45, +0.73].
5. No se puede asegurar que alguna red más chica pierda menos de 0.10, y ninguna supera a la normal.
6. La recta congelada ordena bien los tamaños: correlación +0.98.

*Al lado:* quien mantuvo el tamaño fue el AOS con estado que el autor descartó el 23 de diciembre (`mantiene`, un controlador). Aquí sirve como instrumento de medida, no como el método de la tesis. Hopper y Walker2d corren en xi desde el 24 de diciembre a las 12:19 (trabajo 1328772, 360 corridas, todos los brazos en la misma máquina); no se leen hasta que estén completos.

## 41. Motor rápido de la red (binario R5): mismos números, menos tiempo (escrita el 23 dic 2026, 05:18)

**Por qué.** En el péndulo y en Ant casi todo el tiempo de una corrida se iba en integrar la red neurona por neurona. Hacerlo más rápido no cambia ninguna pregunta de la tesis, pero permite correr las cien mezclas con el AOS con estado encima, que antes no cabían.

**Qué cambió.** `include/neat/fast_net.hpp` y `src/fast_net.cpp` hacen el mismo cálculo que el simulador, en el mismo orden y con la misma precisión, con los datos en arreglos contiguos: integra 8 neuronas por instrucción y calcula una sola vez por episodio el decaimiento de cada sinapsis, que el simulador recalculaba dos veces por neurona en cada
milisegundo. El modelo de Izhikevich, el paso de 1 ms, las sinapsis, el codificador, el lector y la física no se tocaron. En el simulador del colega sólo se agregaron funciones para leer datos. La aplicación `evoviz` y el codificador de Poisson siguen por el camino de siempre.

**Cómo se comprobó que da lo mismo, bit a bit** (evidencia en `neat-snn/results/motor_rapido/`):

| comprobación | resultado |
|---|---|
| `test_fast_net`: voltajes, disparos y conductancias en cada milisegundo, redes al azar | iguales en el notebook, mullo y xi |
| Batería corta en los tres robots, 11 métodos (`scripts_probar_binario.sh`), mullo | todos los archivos iguales |
| Lo mismo contra el binario de xi (F1s), en Hopper | todos los archivos iguales |
| Diez medias corridas del filtro del péndulo repetidas de principio a fin (3750 generaciones, redes de 20 a 534 neuronas) | iguales en las diez |
| Ant: seis corridas en marcha, repetidas 15 generaciones desde su punto de control | iguales en las seis |
| Ant: cada corrida que cambió de motor a mitad de camino repite las generaciones que ya había hecho | iguales en todas (0 a 180 generaciones cada una) |
| Una misma corrida con 2, 5 y 10 hebras | iguales: el resultado no depende de cuántas hebras se usen |

**Cuánto gana** (por generación, mismas hebras): de 2 veces a cerca de 10 en el péndulo, según el tamaño de la red; de 1.1 a 2.3 en Hopper y Walker2d, donde manda la física; cerca de 2 en Ant.

**Desde cuándo.** En mullo, todo lo que partió desde el 23 de diciembre a las 04:30 usa R5, y las corridas que estaban a medias siguieron desde su punto de control con R5 (la lista línea por línea queda en `runs_cluster/R5_PROVENANCE.txt` de mullo). Ant en mullo, desde las 04:46; tres de sus corridas, ya por terminar, siguen con F1s. En xi, sólo las corridas 93 a 101 del
filtro de Hopper, desde las 05:05. Una campaña puede tener corridas de los dos binarios, y hasta una corrida puede empezar en uno y seguir en el otro, sin que cambie ningún número.

**R6** es R5 más el modo `mantiene` del AOS con estado simple (cuaderno, 23 dic, 05:16). Con los modos anteriores da lo mismo que R5, comprobado con la misma batería en los tres robots (VALIDADO a las 05:34; `results/motor_rapido/prueba_R6_*.log`), incluida la corrida cortada y reanudada de las dos versiones del AOS con estado simple.

### 41.1 Agregar una conexión ya no se vuelve lento con la red grande (binario R13; escrita el 23 dic 2026, 15:49)

**Qué pasaba.** Para agregar una conexión, el programa armaba la lista de parejas de neuronas todavía sin conectar, y por cada pareja recorría todas las conexiones. Con 20 neuronas no se nota. Con 540 neuronas y 1450 conexiones cada conexión agregada costaba 0.3 s, y mientras tanto las demás hebras esperaban. Se encontró porque la prueba sin robot de la sección 54 iba 20 veces más lenta de lo previsto.

**Qué cambió.** Sólo `AddConnection::apply`, en `src/operators.cpp`: marca primero a qué neuronas llega cada una y arma la misma lista, en el mismo orden. El sorteo es el mismo y el resultado también.

**Cómo se comprobó, contra R12** (`results/motor_rapido/prueba_R13.log`): la batería de siempre en los tres robots, en mullo (34 de 34 pruebas en cada uno), y en el péndulo contra R6 en xi, con cuatro corridas de la sección 43 seguidas desde su punto de control (`VALIDADO`); cinco corridas sin robot de 500 a 1500 generaciones y las primeras 24 de la sección 54; y seis generaciones más desde poblaciones de verdad con la red inflada, en los tres robots, con cuatro métodos cada una. Todos los archivos salen iguales.

**Cuánto gana.** Depende del tamaño de la red. Con las tasas estándar de NEAT, segundos por generación con R12 y con R13, en mullo ocupado:

| red | R12 | R13 |
|---|---|---|
| péndulo, 530 neuronas | 0.60 a 0.68 | 0.14 a 0.20 |
| péndulo, 216 neuronas | 0.88 | 0.75 |
| Hopper, 540 neuronas | 2.84 | 2.24 |
| Hopper, 380 neuronas | 3.61 | 3.39 |
| Walker2d, 558 neuronas | 2.25 | 1.65 |
| Walker2d, 160 neuronas | 4.71 | 4.71 |

Con redes de tamaño normal no cambia nada. Sin robot, donde casi no hay otra cosa que calcular, 20 veces o más.

**Desde cuándo.** En mullo, todo lo de la cola que no había partido el 23 de diciembre a las 15:46. En xi, las corridas de la sección 43 que no habían partido a las 15:48 y las que se retoman. R13 reúne todas las opciones de R1 a R12, y `scripts_ciclo.sh` lo usa siempre que exista en la máquina.

## 42. NEAT tal como se usa, con y sin AOS (escrita el 23 dic 2026, 05:37, con 0 corridas de los brazos nuevos)

*Precisiones a la lectura de esta sección: secciones 53 (23 dic, 14:33) y 53.2 (17:09).*

**Por qué.** La tesis partió preguntando cuánto mejora NEAT si se le pone un AOS. Las secciones 35 y 36 responden desde mezclas sorteadas, que nadie usaría a propósito. Aquí se parte de las mezclas que sí se usan. Todo lo demás es igual: los operadores, la población, las generaciones, el controlador y las semillas. Es la comparación más simple de contar:
NEAT, NEAT con AOS sin estado y NEAT con AOS con estado.

**Qué se espera y por qué.** La mezcla estándar de la tesis agrega 0.05 neuronas por generación y borra 0.01. Por la cuenta del tamaño (cuaderno, 02:46), en 7500 generaciones son unas 300 neuronas ocultas de más, en una red que parte con ninguna. En corridas viejas da 24.7 s, 10.1 m y 8.8 m; Optuna, 36.8 s, 13.3 m y 13.3 m. Si el tamaño es la causa, un AOS que sólo
cuida el tamaño debería recuperar casi toda esa distancia.

**Diseño** (`data/ciclo/USUAL_<robot>.txt`). Corrida entera, 40 semillas (851–890), examen de 100 episodios, tres robots, mullo. Los dos brazos de base ya van en las secciones 35 y 35.1, con las mismas semillas y máquina.

| brazo | qué es |
|---|---|
| `estandar` (sección 35) | NEAT con las tasas estándar de la tesis |
| `est_ap` | lo mismo, con el AOS sin estado (AP), con la corrección de H5 si H5 la adopta |
| `est_estado` | lo mismo, con el AOS con estado simple: en el péndulo las dos versiones, en Hopper y Walker2d la elegida |
| `est_congelar` | lo mismo, sin los cinco operadores que cambian la estructura: el rival más simple |
| `est_sharpneat` y `est_individuo` (agregados el 23 dic, 10:31, con 0 corridas) | lo mismo, con las reglas publicadas que cuidan el tamaño: la de SharpNEAT y la de Kennedy y Giraud-Carrier (sección 49; binario R11, `data/ciclo/USUALr.txt`) |
| `neat2002` (sección 35.1) y `n02_estado` | NEAT con las tasas de 2002, sin y con el AOS con estado |

**Lectura** (`analysis/usual.py`). Razón de los promedios, pareada por semilla, con intervalos por remuestreo.

1. *Principal: NEAT con AOS con estado contra NEAT.* «Mejora a NEAT» en un robot si el intervalo de 98.3 % (son tres robots) queda entero sobre 1. Se usa como titular sólo si pasa en los tres.
2. *NEAT con AOS sin estado contra NEAT*, igual.
3. *AOS con estado contra AOS sin estado*, intervalo de 95 %.
4. *AOS con estado contra no tocar la estructura*, intervalo de 95 %. Si no se distinguen, se escribe al lado del resultado principal: «lo mismo se consigue sin tocar la estructura».
5. *Con las tasas de 2002*, lo mismo que 1. Es secundaria.
6. *Fracción de Optuna* que alcanza cada brazo, y el tamaño final de la red.
7. *Cuánto trabaja la red final* (agregada el 23 dic a las 07:29, con corridas de esta sección en curso y ninguna leída). Sinapsis activadas por segundo de robot, contadas en 5 episodios nuevos de cada campeón (`analysis/costo_red.cpp`). NEAT dividido por NEAT con AOS con estado, razón de medianas pareada por semilla, intervalo de 98.3 %: entero sobre 1 en un robot, «deja redes más livianas». Si las lecturas 1 y 7 pasan en los tres, el titular es «rinde más y trabaja menos». Predicción: 12 veces menos en el péndulo, 3.5 en Hopper y 1.9 en Walker2d (el AOS con estado simple conserva las conexiones iniciales; el de árboles dejaba menos).

8. *Contra las reglas publicadas* (agregada el 23 dic a las 10:31, con 0 corridas de esos brazos). AOS con estado simple menos `est_individuo`, y menos `est_sharpneat`, en fracción de Optuna y **promediando los tres robots**: por robot, 40 semillas no alcanzan para decir que dos cosas dan lo mismo; los tres juntos sí. Intervalo de 97.5 % (son dos rivales). Entero dentro de ±0.10: «en la práctica da lo mismo». Si no cabe, sobre 0: «rinde más que la regla publicada»; bajo 0: «la regla publicada rinde más». Por robot se muestra la diferencia con su intervalo de 95 %, como descripción.

**Si no tocar la estructura empata en los tres robots** (escrito el 23 dic, 10:31, con corridas del péndulo en la cola y ninguna leída). El titular deja de ser el AOS y pasa a ser la causa: «en NEAT con las tasas estándar, lo que arruina una corrida larga es que la red crece sin control. El AOS con estado lo corrige solo, sin afinar nada; dejar la estructura quieta también lo corrige». Y se agrega cuándo no basta con dejarla quieta, sólo si las secciones 39 (redes que parten casi sin conexiones) y 40 (tamaño pedido) lo muestran.

**Predicciones.** Contra las reglas publicadas, promedio de los tres robots en fracción de Optuna: `individuo` da lo mismo, 0.75; `sharpneat` queda bajo el nuestro, 0.6. AOS con estado contra NEAT: ×1.45 en el péndulo, ×1.22 en Hopper y ×1.38 en Walker2d; probabilidad de pasar 0.95, 0.55 y 0.80, y 0.45 en los tres a la vez. AOS sin estado: ×1.4, ×1.10 y ×1.15 (0.9, 0.2 y 0.3). Contra no tocar la estructura, entre 0.95 y 1.05 en los tres. Con 40 pares, en Hopper y Walker2d se ve una mejora de 25 % en unas dos de cada tres veces.

*Predicción más fina para Hopper y Walker2d* (23 dic, 12:41, sin haber leído ninguna corrida de esta sección; punto 29 del cuaderno). Una mezcla que conserva el tamaño no llega sola al nivel de la uniforme: la cargada a los pesos lo conserva y queda 2 a 3 m abajo. El AOS con estado simple cambia lo menos posible la mezcla de la que parte, y las tasas estándar también van cargadas a los pesos. Así que
debería terminar cerca de esa mezcla (11.0 y 9.5 m) y no de la uniforme (12.4 y 13.3): ×1.10 sobre NEAT estándar en Hopper y ×1.15 en Walker2d. Probabilidad de que la lectura 1 pase, 0.35 y 0.45; en los tres robots, 0.25 (decía 0.45). Si sale así, se escribe que cuidar el tamaño hace falta pero no alcanza en esos dos robots.

**Qué no se va a afirmar.** Que la mejora venga de evolucionar mejor la estructura: si «no tocar la estructura» da lo mismo, lo que se arregla es un daño. Que las tasas estándar sean malas en general: se eligieron para corridas de unas decenas de generaciones, y aquí son 7500.

**Costo.** 160 a 240 corridas enteras por robot nuevo; unas 9 horas de mullo entero en total. El péndulo, primero.

### 42.1 Sin afinar nada: repartir parejo con el AOS con estado encima (escrita el 23 dic 2026, 12:51, con 0 corridas)

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33).*

**Por qué.** Un AOS se inventó para no tener que elegir las tasas. La sección 42 lo pone sobre las tasas estándar, que alguien eligió. Quien no sabe nada parte repartiendo parejo. En corridas viejas (20 semillas), repartir parejo rinde más que las tasas estándar en Hopper (12.8 contra 10.1 m) y en Walker2d (12.5 contra 8.8), y menos en el péndulo doble (14.1 contra 24.7 s), donde infla la red.
Si el AOS con estado evita eso, la receta «repartir parejo con el AOS con estado encima» serviría en los tres robots sin elegir ni una tasa.

**Qué se había leído al escribirla.** El piloto del péndulo desde la uniforme a media corrida (`mantiene` 35.3 s y no tocar la estructura 35.9, 10 semillas) y la primera vuelta de las cien mezclas en Hopper. Del AOS con estado simple en Hopper y Walker2d, nada.

**Diseño** (`data/ciclo/PAREJO.txt`). Corrida entera, semillas 851–890, examen de 100 episodios, tres robots, mullo: lo mismo que la sección 42. Tres brazos, los tres desde la mezcla uniforme.

| brazo | qué es |
|---|---|
| `uni_estado` | con el AOS con estado simple (la versión que deje la regla de adopción) |
| `uni_ap` | con el AOS sin estado (AP) |
| `uni_congelar` | sin los cinco operadores que cambian la estructura, y nada más |

Las tasas estándar y la mezcla de Optuna ya van con esas semillas. La uniforme sola va en la sección 35, con 50 corridas por robot en otras semillas.

**Lectura** (`analysis/parejo.py leer`, una sola vez, con los tres robots completos). Razones de promedios; intervalos por remuestreo, pareados por semilla cuando las semillas son las mismas.

1. *Principal: contra NEAT con las tasas estándar.* «Sin afinar nada, rinde más que NEAT con las tasas estándar» sólo si el intervalo de 98.3 % queda entero sobre 1 en los tres robots.
2. *Qué pone el AOS:* contra repartir parejo solo, por robot, intervalo de 95 %. Donde no se distingan se escribe al lado de la lectura 1: «en ese robot la mejora la pone repartir parejo, no el AOS».
3. *¿Hace falta mirar la red?* Contra `uni_congelar`, por robot, 95 %. Sí, si queda sobre 1 en algún robot y bajo 1 en ninguno.
4. *Contra el AOS sin estado*, por robot, 95 %.
5. *El peor de los tres robots*, en fracción de Optuna, de los cinco métodos que no piden afinar: tasas estándar, repartir parejo y los tres brazos. En cada remuestreo se toma el mínimo de los tres robots. «No falla en ningún robot» si el piso del intervalo de 95 % queda sobre 0.80. «Es el que mejor protege» si su diferencia con cada uno de los otros cuatro queda sobre 0 con intervalo de 98.75 %.

**Qué se escribe.** Si se cumplen la lectura 1 y la 5, y repartir parejo solo falla en algún robot: «sin afinar ni una tasa, NEAT con el AOS con estado rinde más que NEAT con las tasas estándar en los tres robots, y no falla en ninguno». Siempre con la lectura 2 al lado. Si `uni_congelar` tampoco falla, la frase cambia: «repartir parejo y cuidar el tamaño de la red, de cualquier manera».

**Qué no se va a afirmar.** Que el AOS con estado mejore a repartir parejo en Hopper o Walker2d: ahí lo esperable es que no agregue nada. Lo que hace es que esa receta no se caiga en el péndulo.

**Predicciones.** Lectura 1: ×1.43, ×1.25 y ×1.45; pasa con probabilidad 0.97, 0.75 y 0.95, y en los tres, 0.70. Lectura 2: ×2.2 en el péndulo y entre 0.95 y 1.08 en los otros dos. Lectura 3: iguales en el péndulo, ×1.1 en Hopper y ×1.2 en Walker2d; que pase, 0.55. Lectura 5: 0.92 en el peor robot; que no falle, 0.75; que sea el que mejor protege, 0.35.

**Costo.** 360 corridas enteras, unas 10 horas de mullo entero. Van después de la sección 42 y antes de las cien mezclas en Hopper y Walker2d.

## 43. ¿Población chica o corrida larga? (escrita el 23 dic 2026, 05:37, con 0 corridas)

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33).*

**Por qué.** La tesis tiene dos caminos con las mismas 150 000 evaluaciones: 150 redes por 1000 generaciones y 20 redes por 7500. En el primero la mezcla casi no importa; en el segundo, en el péndulo, lo cambia todo. Los llamamos «recursos amplios» y «recursos limitados», como si la causa fuera la población. La cuenta del tamaño dice otra cosa: cuánto se aleja la red de su
tamaño depende de las generaciones y no de la población. Con datos viejos calza: la mezcla estándar deja la red en 2.8 veces las neuronas con 150 redes (1000 generaciones) y en 18.7 con 20 redes (7500). Pero ahí cambian las dos cosas a la vez. Falta la casilla que las separa: **150 redes por 7500 generaciones**.

**Diseño** (`data/ciclo/HORIZONTE.txt`). Doble péndulo, 150 redes y 10 especies, 7500 generaciones (7.5 veces las evaluaciones de siempre), semillas nuevas 1381–1390, mullo, binario R6. Cuatro brazos, 40 corridas: la uniforme; la estándar; la estándar con el AOS con estado (segunda versión, la única con tamaño fijo en este robot); y la estándar sin tocar la estructura. Cada 250
generaciones se examina al mejor en 20 episodios reservados.

**Medida.** Nivel de la población en una generación: el promedio de las tres sondas más cercanas. *Ventaja*: nivel con el AOS con estado / nivel con la estándar, misma semilla.

**Lectura** (`analysis/horizonte.py`).

1. *¿El tamaño depende de la población?* Neuronas de la red media con la estándar en la generación 7500, contra las 18.7 veces de siempre con 20 redes. «No depende» si queda entre 0.8 y 1.25 veces eso.
2. *Principal: ¿la ventaja crece con las generaciones?* Ventaja en la 7500 contra ventaja en la 1000 (diferencia de logaritmos, pareada). «Lo que hay que cuidar es la corrida larga» si el intervalo de 95 % queda sobre 0.
3. *¿Qué le pasa a NEAT estándar?* Nivel en la 7500 contra nivel en la 1000: cae, se queda o sube.
4. *¿Y al AOS con estado?* Lo mismo: si sigue mejorando, la corrida larga sirve de algo sólo cuando se cuida el tamaño.

**Qué se dice.** Si 2 pasa: el AOS con estado hace falta en las corridas largas, con cualquier población, y los dos caminos de la tesis se distinguen por sus generaciones. Si no pasa y 1 dice «no depende»: con 150 redes la selección tolera redes infladas, y el daño necesita las dos cosas, población chica y corrida larga. Si 1 dice «depende», la cuenta del tamaño vale sólo para poblaciones chicas y
hay que corregirla.

**Predicciones.** Tamaño: 16 a 19 veces las neuronas (0.85 de probabilidad de «no depende»). Ventaja ×1.0 en la generación 1000 y ×1.4 en la 7500; que la regla 2 pase, 0.8. NEAT estándar baja de 37 a 28 s; el AOS con estado sube de 36 a 41.

**Qué no se va a afirmar.** Que pase igual en Hopper y Walker2d: es un solo robot, y ahí la red inflada daña menos.

**Costo.** Unas 500 horas-hebra, una hora de mullo entero, en corridas de 3 a 6 horas.

**Precisión del 23 dic, 05:46 (0 corridas).** (a) *Sin robot, con 150 redes* (`logs/diseno_aos_estado_23dic/neutro/horizonte/`): la mezcla estándar llega a 85 neuronas en la generación 3000 si no hay empates y a 291 en la 1540 si uno de cada cuatro cruces es un empate, que es lo medido en el péndulo con 20 redes. La cuenta daría 140 y 82. O sea, con 150 redes el programa sin
robot no reproduce la cuenta, y la predicción 1 queda más insegura de lo que se escribió: baja de 0.85 a 0.6. El robot de verdad, a 1000 generaciones, sí la cumple (56 neuronas contra 60). El AOS con estado (segunda versión) mantiene 1.12 veces las neuronas y 1.02 las conexiones durante las 7500 generaciones, aun en el caso con empates.
(b) *Sale el brazo de la uniforme*: no entra en ninguna de las cuatro lecturas y cuesta tanto como la estándar. Quedan tres brazos y 30 corridas. (c) *Costo corregido:* con redes de 300 neuronas y 150 redes por generación son unas 1000 horas-hebra, el doble de lo escrito. Va al final de la cola.
(d) *Máquina* (06:04, 0 corridas): xi y no mullo, las 30 en la misma máquina (trabajo 1328443, 6 hebras por corrida, binario R6 de xi).

### 43.0 Resultado en el péndulo (leído el 24 dic 2026; 30 de 30 corridas en xi, 0 fallos; `analysis/horizonte.py leer`, `results/figs_azar100/horizonte.png`)

Población de 150 redes, 7500 generaciones, segundos en pie y neuronas en veces las iniciales:

| | generación 1000 | 2500 | 5000 | 7500 |
|---|---|---|---|---|
| NEAT con las tasas estándar | 34.8 (×2.7) | 34.8 (×5.9) | 33.6 (×12.9) | 33.1 (×19.1) |
| NEAT con el AOS con estado (`mantiene`) | 34.8 (×1.1) | 36.2 | 37.3 | 39.8 (×1.1) |
| sin tocar la estructura | 32.6 (×1.0) | 33.5 | 33.7 | 34.2 (×1.0) |

1. *El tamaño no depende de la población:* NEAT estándar termina con 19.4 veces las neuronas, contra 18.7 con 20 redes.
2. *Principal, pasa:* la ventaja de cuidar el tamaño crece con las generaciones, de ×1.00 [0.96, 1.05] en la 1000 a ×1.22 [1.09, 1.36] en la 7500.
3. *NEAT estándar cae* al seguir evolucionando: ×0.94 [0.89, 1.00].
4. *Con el tamaño cuidado sube:* ×1.14 [1.09, 1.20].
5. *No basta con no tocar la estructura:* el que la cuida rinde ×1.17 [1.03, 1.32] más.

*Qué queda dicho:* en el péndulo, seguir evolucionando con las tasas estándar no mejora al robot porque la red se llena de neuronas, también con 150 redes. *Al lado:* es un robot, y el método es el controlador descartado. La 43.1 no se corre con él; si el Q-learning con estado logra lo mismo, se repite con el Q-learning.

### 43.1 Lo mismo en Hopper y Walker2d, sólo si en el péndulo se cumple (escrita el 23 dic 2026, 12:37, con 0 corridas; la prueba del péndulo va a la mitad y no se ha leído ningún puntaje suyo)

**No se corre** (23 dic, 21:52, con 0 corridas y sin haber leído la prueba del péndulo de la que dependía). Su lugar entre las cuatro pruebas de la regla 5 lo toma la sección 55, que cuesta lo mismo y mira cien configuraciones en vez de una. El quinto brazo de Hopper tampoco se corre. La sección 43 sigue igual.

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33).*

**Por qué.** 150 redes es la población con que se usa NEAT, y a las 1000 generaciones Walker2d todavía iba subiendo. Seguir evolucionando es lo que haría cualquiera. Según la cuenta del tamaño, con las tasas estándar eso agrega unas 300 neuronas en 7500 generaciones, con la población que sea. Si ese daño aparece, el AOS con estado haría falta en Hopper y Walker2d *con la población
normal*, que es algo que ninguna prueba ha mostrado hasta ahora: en esos robots, con 150 redes y 1000 generaciones, la mezcla casi no importa.

**Cuándo se lanza.** Sólo si en el péndulo pasa la lectura 2 de la sección 43 (la ventaja crece con las generaciones). Si no pasa, no se lanza y se escribe así.

**Qué reemplaza.** La regla 5 del cuaderno deja a lo más cuatro pruebas para Hopper y Walker2d, y una nueva sólo entra por una que no haya partido. Sale el quinto brazo de Hopper de la sección 35 (AOS con estado de árboles partiendo de la uniforme, 0 corridas). Si ésta no se lanza, el quinto brazo se corre como estaba.

**Diseño.** Hopper y Walker2d, 150 redes y 10 especies, 7500 generaciones, semillas 1381–1390, todo en mullo. Cuatro brazos, 80 corridas: NEAT con las tasas estándar, lo mismo con el AOS con estado simple (la versión adoptada), lo mismo sin tocar la estructura, y la uniforme. La uniforme entra aquí porque en estos dos robots, con 20 redes, sola ya rinde más que las tasas estándar. Sonda cada
250 generaciones y examen final de 100 episodios.

**Lectura, por robot, con la t sobre 10 pares** (niveles como en la sección 43).

1. *Principal:* AOS con estado simple / NEAT estándar en la generación 7500, intervalo de 97.5 % (son dos robots) entero sobre 1: «con la población normal y una corrida larga, el AOS con estado simple mejora a NEAT en este robot».
2. *¿Aparece con las generaciones?* La misma razón en la 7500 contra la de la 1000, intervalo de 95 %.
3. *Contra la uniforme*, intervalo de 95 %. Sobre 1: «repartir parejo no basta». Si incluye el 1 se escribe al lado del resultado principal: «repartir parejo también lo evita».
4. *Contra no tocar la estructura*, igual.
5. *¿Sirve la corrida larga?* El AOS con estado simple en la 7500 contra él mismo en la 1000, intervalo de 95 %: «seguir evolucionando mejora al robot si se cuida el tamaño de la red».
6. *Tamaño* de la red al final, en veces la inicial.

Se informan los dos robots, salga como salga. Si 1 no pasa en ninguno: «en Hopper y Walker2d la corrida larga no estropea a NEAT aunque la red crezca», o «no se pudo ver», según el tope del intervalo quede bajo 1.10 o no.

**Predicciones.** NEAT estándar termina con 9 a 11 veces las neuronas en Hopper y 6 a 8 en Walker2d. Ventaja en la 7500: ×1.15 y ×1.25. Probabilidad de que pase la principal: 0.45 y 0.6. De que la uniforme no baste: 0.15 en cada uno.

**Costo.** Unas 9000 horas-hebra, 18 horas de mullo entero, en corridas de 12 a 30 horas. Va después de las secciones 36, 40, 42 y 50, y tiene que partir antes del 29 de diciembre para alcanzar el cierre de los datos (6 de enero).

## 44. Ant: el AOS con estado simple en un robot que no se usó para diseñarlo (escrita el 23 dic 2026, 06:07, con 0 corridas)

*Cambian las lecturas 2 y 5 y la gemela: sección 53.1 (23 dic, 16:20).*

**Por qué.** La zona de tamaño del AOS con estado simple y su segunda versión salieron de mirar corridas del péndulo, de Hopper y de Walker2d. Ant no se usó para nada de eso. Además ya se sabe, sin correrlo, a qué mezclas les cambia el tamaño la red en Ant (cuaderno, punto 25): la aleatoria 1 la deja con 5 % de sus conexiones, la aleatoria 3 la lleva a 8 veces las neuronas y la aleatoria 2 al doble.
Las otras cuatro partidas (uniforme, Optuna y aleatorias 4 y 5) la conservan. Si la explicación es correcta, el AOS con estado tiene que servir en las primeras y no hacer nada en las segundas.

**Diseño.** Recursos limitados (20 redes por 7500 generaciones), las siete partidas de la tabla, 10 semillas, las mismas de sus corridas fijas y con AOS sin estado (701–705 en xi y 706–710 en mullo), 4 hebras, binario R6. El fenotipo y todo lo demás, sin cambios.

- *AOS con estado simple*, la versión que quede elegida con el piloto, desde las siete partidas: 70 corridas.
- *Su gemela sin estado*, la que salga del piloto, sólo desde las aleatorias 1, 2 y 3, que son las que tienen algo que arreglar: 30 corridas.

**Lectura.** Razón del examen con el AOS con estado / la misma mezcla fija, misma semilla y misma máquina. Se remuestrean las semillas dentro de cada partida.

1. *Principal.* «Rescata en un robot nuevo» si el promedio de los logaritmos de la razón en las cinco aleatorias tiene su intervalo de 95 % sobre 0.
2. *¿Sirve justo donde la mezcla le cambia el tamaño a la red?* Promedio en las aleatorias 1, 2 y 3 menos promedio en las otras cuatro partidas; intervalo de 95 % sobre 0.
3. *¿Daña?* Desde la uniforme y desde Optuna juntas: no daña si el piso del intervalo queda en 0.90 o más.
4. *Contra el AOS sin estado:* promedio de las siete partidas, y la peor partida de cada uno como fracción de la mezcla de Optuna fija.
5. *Contra la gemela,* en las tres partidas en que corre. Si no se distinguen, se escribe que la mezcla fija corregida hace lo mismo.
6. *Tamaño* de la red a media corrida y al final, en veces la inicial.

**Qué se sabe de Ant al escribir esto.** Con 150 redes, todo (entregado el 22 de diciembre): ahí la aleatoria 1 es la mejor partida (75.3 m) y la 3 la peor (56.0). Con 20 redes, el tamaño de todas las redes; los exámenes de 32 corridas (semillas 701–703) se extrajeron el 21 de diciembre y no se usaron ni para el método ni para esta regla.

**Predicciones** (con las rectas de Hopper y Walker2d, que no se ajustaron con Ant): ×1.6 desde la aleatoria 1, ×1.8 desde la 3, ×1.1 desde la 2 y ×1.0 desde las otras cuatro. Probabilidad de que pase la lectura 1, 0.7; la 2, 0.75; la 3, 0.8. Contra la gemela, 0.1 de probabilidad de superarla.

**Qué no se va a afirmar.** Que el tamaño pedido (1.1 veces las neuronas y las mismas conexiones) sea el mejor para Ant: es el mismo de los otros robots, a propósito.

**Costo.** Entre 40 y 65 horas-hebra por corrida; unas 5000 en total. Va después de la comparación de las 10 peores en Hopper y Walker2d.

**Cómo se lanza (23 dic, 14:37, con 0 corridas de esta sección).** El 24 a las 00:00 se liberan 128 núcleos de xi, y ahí las semillas 701–705 tienen que correr de todos modos porque sus mezclas fijas están en esa máquina. Parten entonces esa noche con la segunda versión (`mantiene`), sin esperar a los pilotos de Hopper y Walker2d (`data/ciclo/ANTes.txt`, 35 corridas; antes, una prueba de que el binario R6 da en Ant los mismos números que el de siempre en xi). La mitad de mullo (706–710) queda en la cola, detrás de lo demás.
Vale lo mismo que se escribió en la sección 36 a las 13:36: si los pilotos dejan la primera versión, la prueba se corre con ella y esto se informa como secundario. La lectura se hace una sola vez, con las 10 semillas. La gemela espera al piloto, que es el que la elige.

**Precisión de la lectura (23 dic, 14:48, con 0 corridas de esta sección; `analysis/ant_simple.py`).** La razón de una partida es el promedio de los exámenes de sus 10 semillas con un método dividido por el promedio con el otro, como en la tabla de la sección 33. Promediar razones semilla por semilla dejaría que un solo examen cercano a cero decidiera el resultado. Si falta una corrida, el programa no lee nada.

## 45. ¿Y si el tamaño de la red se cuida al elegir padres y no con los operadores? (escrita el 23 dic 2026, 06:39, con 0 corridas en robots)

**Por qué.** Es la primera pregunta de cualquier lector: si el problema es que la red se infla o se pela, ¿no basta con castigar el tamaño en el fitness? Es lo habitual en programación genética. Si eso rinde igual, la tesis no puede decir que el AOS con estado es *la* forma de cuidar el tamaño.

**Lo que ya se midió sin correr el robot** (puntaje al azar, 1500 generaciones, 4 semillas, cinco mezclas en los tres robots). La opción nueva `--talla λ` elige padres por *fitness − λ × desvío del fitness × duplicaciones de distancia al tamaño pedido*; los récords y el examen siguen siendo con el fitness de siempre.

- Un castigo moderado (λ de 0.3 a 3) casi no hace nada: desde la aleatoria 3 el péndulo termina en 18 a 21 veces las neuronas en vez de 27. La razón se ve en las corridas de verdad: las 20 redes de una población son casi del mismo tamaño. El desvío entre ellas es de media neurona y de una a dos conexiones (200 medias corridas del filtro y 24 grupos de corridas viejas). Hay muy poca diferencia de
  tamaño para que el fitness pueda castigarla.
- Un castigo que manda sobre el fitness sí funciona: con λ = 100 la red está en el tamaño pedido entre 98 y 100 % del tiempo en las 15 combinaciones. Con λ de 10 a 50 falla en algunas (la aleatoria 1 en Hopper y Walker2d).

O sea, la selección puede cuidar el tamaño, pero sólo si el tamaño pasa por delante del fitness al elegir padres. Lo que no se sabe es cuánto cuesta eso con un robot de verdad.

**Diseño y lectura** (cambiados el 23 dic, 10:31, con 0 corridas). Se junta con los rivales publicados en una sola tanda: mismas partidas (uniforme y aleatorias 1, 3 y 4), semillas nuevas 1421–1440, media corrida, con dos fuerzas, λ = 10 y λ = 100. El tamaño pedido es el mismo del AOS con estado (1.1 veces las neuronas, las mismas conexiones). El diseño completo y la regla están en la sección 49 (lectura 2). El
rival es la λ que quede arriba en ese robot: elegirla con los mismos datos la favorece a ella, no a nosotros. Si en el péndulo no cuesta nivel, λ = 100 entra como un brazo más en la sección 42, con los tres robots.

**Qué se dice.** Si da lo mismo, el resultado de la tesis es que hay que cuidar el tamaño, y el AOS con estado es una de dos formas; la otra no usa los operadores. Si cuesta, el lugar para cuidarlo son los operadores, porque al elegir padres compite con el fitness. Si es mejor en la selección, se escribe así.

**Predicciones.** Péndulo: λ = 100 llega a 0.95 del nivel sano; «cuesta» 0.25 de probabilidad, «da lo mismo» 0.35, «mejor en la selección» 0.05. En Hopper y Walker2d, donde el fitness distingue mejor a las redes, «cuesta» 0.35 en cada uno.

**Qué no se va a afirmar.** Que ninguna otra forma de castigar el tamaño funcione: se prueba una, con dos fuerzas.

## 46. ¿Es cosa de las neuronas de pulsos? (escrita el 23 dic 2026, 06:51, con 0 corridas)

**Por qué.** Todo lo de la tesis se midió con neuronas de Izhikevich. La cuenta del tamaño de la red no las usa: vale igual con el puntaje al azar y en neat-python. Pero que una red fuera de su tamaño *rinda* menos podría ser propio de las redes de pulsos, donde cada neurona agregada retrasa y filtra la señal. Las dos respuestas sirven: si pasa igual con neuronas
comunes, el resultado es de NEAT; si no, explica por qué en redes de pulsos hace falta un AOS que cuide el tamaño.

**Qué cambia.** Sólo la neurona (`--neuronas tasa`, `include/neat/rate_net.hpp`): en vez de disparar pulsos entrega un número entre 0 y 1, *tasa = max(0, tanh(ganancia × (entrada excitatoria − entrada inhibitoria + corriente de base) / 10))*, y sus dos entradas olvidan con las constantes de tiempo que ya tiene en el genoma. Se actualiza cada 10 ms (8 en Hopper y Walker2d).
Genoma, operadores, cruce, especies, episodios, sensores y lector quedan iguales. El operador que cambia el tipo de neurona no hace nada en esta red; se deja para no cambiar las mezclas.

**Calibración** (`data/ciclo/TASAcal.txt`). La ganancia se elige una vez por robot, como en la fase 0: 0.25, 0.5, 1 y 2, con la mezcla cargada a los pesos (la que mejor conserva el tamaño), 1000 generaciones, semillas 1391–1395. Queda la de mayor examen. Esas corridas no se usan para nada más.

**Prueba** (`data/ciclo/TASA.txt`). Media corrida, las cuatro partidas del piloto (uniforme y aleatorias 1, 3 y 4), semillas 1361–1370, tres brazos: la mezcla fija, el AOS con estado (segunda versión) y la mezcla sin los operadores de estructura. 120 corridas por robot.

**Lectura, por robot.**

1. *¿La red toma el mismo tamaño?* Neuronas y conexiones de la mezcla fija en la generación 3750, contra las del piloto con pulsos (misma mezcla): dentro de 0.8 a 1.25 veces.
2. *Principal: ¿el AOS con estado protege también aquí?* Promedio, sobre las cuatro partidas, del logaritmo de la razón AOS con estado / mezcla fija, pareado por semilla. «Pasa con neuronas comunes» si el intervalo de 95 % queda sobre 0 y la razón es 1.2 o más; «es cosa de los pulsos» si el intervalo queda entero bajo 1.2; lo demás, no se sabe.
3. *Contra no tocar la estructura:* la misma razón, informativa.
4. Si con la mejor ganancia los tres brazos pasan de 45 s en el péndulo, ese robot no se lee: la tarea quedó resuelta y no queda nada que proteger.

**Predicciones.** El tamaño, igual (0.9). El AOS con estado protege en el péndulo con 0.55 de probabilidad, en Hopper 0.5 y en Walker2d 0.45. El péndulo resuelto por los tres brazos, 0.3: en una prueba de 200 generaciones una red de tasa ya llegó al tope de entrenamiento.

**Qué no se va a afirmar.** Que una red de tasa sea mejor o peor que una de pulsos: la ganancia se calibra con mucho menos trabajo que el fenotipo de la tesis.

**Costo.** Unas 50 horas-hebra la calibración y unas 700 la prueba en los tres robots.

## 47. Rescate a mitad de la carrera (escrita el 23 dic 2026, 07:07, con 0 corridas)

*Precisiones a las lecturas 3, 5 y 6: sección 53.2 (23 dic, 17:09, con 0 corridas).*

**Por qué.** En las 10 peores mezclas (sección 35) el AOS está puesto desde la primera generación, cuando la red todavía está sana: mide cuánto *protege*. Rescatar es otra cosa: la corrida va por la mitad, va mal y la red ya está dañada. ¿Qué conviene hacer? H6 (cuaderno, 23 dic, 07:02, pregunta 4) muestra que, en el péndulo, depende de cómo está la red: volver a la mezcla de Optuna salva a
una red que perdió sus conexiones (22.4 s contra 2.3 de la uniforme) y no a una inflada (11.9 contra 21.5). Ninguna de esas cinco mezclas sirve para las dos (la que empuja hacia la red inicial, `reparar`, es la sexta y no se ha leído), y por eso la regla de H6, escrita antes, pide esta comparación. Aquella prueba usó sólo dos mezclas de origen; aquí van 25.

**Poblaciones.** Las que dejó el filtro de las cien mezclas en la generación 3750: las 25 peores, semillas 803 y 804, 50 poblaciones por robot. En el péndulo, mirando sólo tamaños, de las 100 de esas 25 mezclas 72 están infladas, 26 peladas y 2 en forma. Las 25 se eligieron por su resultado con estas mismas semillas; no importa, porque todos los brazos parten de las mismas
poblaciones y se comparan entre sí.

**Diseño** (`data/ciclo/RESCATE_<robot>.txt`, `analysis/rescate_media.py`). Desde cada población, 3750 generaciones más, hasta completar la corrida. El campeón se busca sólo entre los posteriores al cambio, examen de 100 episodios, binario R6, mullo.

| brazo | qué se hace en la generación 3750 |
|---|---|
| `seguir` | nada: sigue la mezcla mala |
| `uniforme` | se olvida la mezcla y se reparte parejo |
| `optuna` | se cambia a la mezcla de Optuna |
| `reparar` | se cambia a una mezcla fija que empuja hacia la red inicial (un cuarto agrega conexión, un cuarto borra neurona) |
| `ap` | se pone el AOS sin estado (AP) sobre la mezcla mala |
| `estado` | se pone el AOS con estado simple (segunda versión, `mantiene`) sobre la mezcla mala |
| `optuna_estado` | se cambia a la mezcla de Optuna y encima va el AOS con estado simple |

Si la regla de adopción deja la primera versión (`aprende`), se corre también. *Empezar de nuevo con lo que queda* es el rescate más simple y va como línea: media corrida desde cero con la mezcla de Optuna (40 semillas, ya en la cola) y con el AOS con estado desde la uniforme (piloto, 10 semillas).

**Lectura.** Segundos o metros. La unidad es la mezcla: se promedian sus dos semillas y se remuestrean las 25.

1. *Principal A, ¿aporta mirar la red?* `optuna_estado` menos `optuna`: misma mezcla y misma población, sólo cambia el AOS con estado. Intervalo de 97.5 %. Sobre 0: «a la mejor mezcla conocida le conviene llevar encima un AOS con estado cuando la red está dañada».
2. *Principal B, ¿rescata sin haber afinado nada?* `estado` menos `optuna`. Intervalo de 97.5 %. Primero se mira si cabe entero entre −2 y +2 s (±0.7 m): «rescata lo mismo». Si no cabe: sobre 0, «el AOS con estado rescata más que volver a la mezcla de Optuna, sin corridas previas»; bajo 0, «rescata menos»; con el piso sobre −2 s (−0.7 m), «no rescata menos». (Orden de las frases corregido el 23 dic, 10:31, con 0 corridas.)
3. *¿Hace falta mirar la red?* `estado` menos la mejor mezcla fija (uniforme, Optuna o reparar), elegida con la mitad de las mezclas y medida en la otra. Intervalo de 95 %. Si incluye 0, se escribe al lado de lo anterior: «una mezcla fija que empuja hacia la red inicial hace lo mismo».
4. *Contra el AOS sin estado:* `estado` menos `ap`, 95 %.
5. *¿Vale la pena rescatar?* `estado` contra empezar de nuevo con lo que queda. Si empezar de nuevo llega más alto, se dice: «no conviene rescatar; conviene haberlo puesto desde el principio».
6. *Mecanismo:* de cada 100 corridas, cuántas terminan con la red en forma. Y todo separado en redes infladas y peladas, como descripción.

**Predicciones** (péndulo). `seguir` 5 s; `uniforme` 14; `optuna` 17; `ap` 14; `reparar` 24; `estado` 25; `optuna_estado` 27. Principal A sobre 0: 0.75. Principal B sobre 0: 0.6. Que haga falta mirar la red (lectura 3): 0.15. Empezar de nuevo llega más alto que cualquier rescate: 0.8.

**Hopper y Walker2d.** Corren sólo si en la lectura del rescate de H6, con los tres robots juntos, algún brazo con estado queda sobre la mejor mezcla fija, aunque su intervalo incluya 0. En Walker2d no hay brazo `optuna` (es la uniforme) y `optuna_estado` pasa a ser la uniforme con el AOS con estado.

**Qué no se va a afirmar.** Que rescatar sea mejor que prevenir. Que la mezcla de Optuna sea mala: se afinó desde redes sanas.

**Costo.** 350 medias corridas en el péndulo. Las redes infladas son caras: entre 1000 y 1600 horas-hebra, dos o tres horas de mullo entero.

## 48. La tabla de la tesis con el AOS con estado simple (escrita el 23 dic 2026, 07:09, con 0 corridas)

*Precisión de la lectura 1 y errata de una predicción: sección 53.1 (23 dic, 16:20).*

**Por qué.** La tabla camino × caso × robot tiene hoy el AOS con estado de árboles, que pide más de 500 corridas previas por robot y cuesta explicar, y un AOS sin estado (AP) que corrió con otras semillas y en otra máquina. Esta sección llena la misma tabla con el AOS con estado simple y con AP, en las mismas semillas y la misma máquina que el de árboles. Contesta dos cosas: si el simple
puede ocupar su lugar, y cuánto le saca al AOS sin estado sin mezclar máquinas.

**Qué se sabe antes.** En corridas viejas, el de árboles termina con 1.0 a 1.2 veces las neuronas iniciales en los tres robots (cuaderno, punto 26 de «Por qué tiene sentido mirar el tamaño»): aprendió solo a hacer lo que el simple hace con una regla. En recursos amplios las redes cambian menos de tamaño (1000 generaciones en vez de 7500), así que ahí se espera poca diferencia entre todos.

**Diseño** (`data/ciclo/TABLAap_{lim,amp}.txt` y `TABLAes_{lim,amp}.txt`). Corrida entera, examen de 100 episodios, mullo, 10 semillas: 711–720 con recursos limitados y 521–530 con amplios. Partidas: uniforme, Optuna y aleatorias 1, 3 y 5 (en Walker2d con recursos limitados no hay Optuna aparte: es la uniforme). Dos brazos por partida: `ap` (AP, sin cambios) y `estado` (la versión del AOS con estado simple que deje
la regla de adopción). Son 290 corridas por brazo. La mezcla fija, el de árboles y la variante MW ya corrieron con esas semillas y no se repiten.

**Lectura** (`analysis/tabla_tesis.py`). Razones de promedios pareadas por semilla. Resumen por camino: promedio de los logaritmos de las celdas, remuestreando semillas dentro de cada celda.

1. *¿El simple puede ocupar el lugar del de árboles?* Sí en un camino, si el intervalo de 97.5 % de simple / árboles queda sobre 0.90. Si además queda entero sobre 1, se escribe «lo supera». Si no pasa, el de árboles se queda en la tabla y el simple va al lado.
2. *Simple contra AP*, por robot y camino, intervalo de 95 %.
3. *Cada uno contra su mezcla fija*, celda por celda: dónde ayuda, dónde da lo mismo y dónde daña.
4. *Medida de la tesis:* la peor celda como fracción de la mezcla de Optuna del mismo camino, para la mezcla fija, AP, el de árboles y el simple. Con intervalo, y sin elegir la celda antes de remuestrear.

**Predicciones.** Con recursos limitados, simple / árboles 1.02 y sobre 0.90 con probabilidad 0.8; simple / AP 1.0 en el péndulo, 1.10 en Hopper y 1.20 en Walker2d. Con amplios, todo entre 0.95 y 1.08. Peor celda, limitados: fija 0.09, AP 0.65, árboles 0.84, simple 0.85.

**Qué hay que declarar.** El simple se diseñó mirando corridas viejas de estos tres robots, y su segunda versión, el piloto del péndulo desde la uniforme y las aleatorias 1, 3 y 4. Tres de esas partidas están aquí. Lo que sostiene la afirmación general son las cien mezclas (sección 36), las 10 peores (sección 35) y Ant (sección 44); esta tabla ordena lo que ya se tenía.

**Cuándo.** Después de las 10 peores de los tres robots y antes de Ant. Costo: entre 6000 y 7000 horas-hebra, medio día de mullo entero.

## 49. Los rivales publicados del AOS con estado simple (escrita el 23 dic 2026, 07:24; ampliada a las 07:41 y corregida a las 10:31 y 10:41, con 0 corridas de la prueba y ningún examen leído; sólo 10 corridas cortas para ver el tamaño)

*Precisión de la lectura 3: sección 53.1 (23 dic, 16:20).*

**Por qué.** Mirar el tamaño de la red para decidir si agregar o borrar no es idea nuestra. Es lo primero que va a pedir quien revise la tesis, así que las reglas publicadas corren como rivales, con las mismas partidas y semillas.

*Cambio de las 07:41.* La primera versión traía sólo a Green (2004). La revisión de literatura (cuaderno, «Trabajos más cercanos») mostró dos rivales más fuertes: la regla que SharpNEAT trae hoy y la de Kennedy y Giraud-Carrier (1999), que decide red por red. Entraron los dos, y también nuestro método sin aprender, para saber qué agrega aprender.

*Cambio de las 10:31.* Una revisión del diseño encontró que los rivales iban con ajustes nuestros que los debilitaban. Se corrigen antes de correr:

- La regla de Kennedy usaba la zona de nuestra primera versión (0.8 a 1.5 veces las conexiones), que deja a la red pegada al borde de abajo. Ahora pide el mismo tamaño que nuestro método.
- La de SharpNEAT era una adaptación: contaba también las neuronas, apagaba lo que borra mientras crecía, conservaba al podar la parte de estructura de la mezcla y ponía el techo en el tamaño pedido, cuando en lo publicado es un máximo. Se reemplaza por la regla tal como está en su código, con el techo en 2 veces las conexiones iniciales.
- Sale `fases30`, nuestra adaptación de Green (2004) con los valores más bajos que menciona y sin su espera. SharpNEAT es el programa de Green, así que la idea queda representada.
- Los dos rivales van directo a la sección 42, la comparación que se va a contar, en los tres robots. Antes tenían que ganarse el lugar en el péndulo.
- Se junta con la sección 45: las tres formas de cuidar el tamaño se comparan en la misma tanda, con semillas nuevas.

| brazo | qué hace | de dónde sale |
|---|---|---|
| `sharpneat` | crece con la mezcla de siempre; cuando la red media pasa de 2 veces las conexiones iniciales, poda: 40 de cada 100 hijos pierden una conexión, los demás reciben un cambio que no toca la estructura, y no hay cruce. Vuelve a crecer tras más de 10 generaciones, bajo el techo y con el promedio de 100 generaciones sin bajar | SharpNEAT, leído en su código (`AbsoluteComplexityRegulationStrategy` y `NeatReproductionAsexualSettings`) |
| `individuo` | mira a cada hijo: si le sobran neuronas borra una (más de 1.1 veces las iniciales), si le sobran conexiones borra una (más de 1.05), si le faltan agrega una (menos de 0.95); si está bien, usa la mezcla | Kennedy y Giraud-Carrier (1999), de programación genética, llevada a NEAT |
| `talla10`, `talla100` | la mezcla no cambia; el tamaño se cuida al elegir padres | sección 45, lo habitual en programación genética |
| `mano` | nuestro método, con lo que hace cada operador escrito de antemano (agregar conexión +1; agregar neurona +1 y +2 conexiones; borrar, lo contrario; en verdad borrar una neurona quita de 2 a 3 conexiones). Sin robot deja la red en el mismo tamaño que aprendiendo | ablación: mide qué agrega aprender |
| `mantiene` | nuestro método: el AOS con estado simple, segunda versión. Si queda adoptada la primera, va ésa | sección 36 |

**Cómo se llevan a nuestro NEAT** (binario R11). `--selector forma --op-mask` con `--forma-modo sharpneat --forma-c-obj 2`; con `--forma-modo individuo --forma-n 1.1 --forma-c-lo 0.95 --forma-c-hi 1.05`; o con `--forma-modo mantiene --forma-tabla mano`. En `sharpneat`, una neurona que se queda sin conexiones desaparece, como allá. Quedan tres diferencias con el SharpNEAT publicado, que se dicen: aquí son 20 redes y una élite por especie (allá, 150 o más y 20 % de élite), el puntaje cambia de episodios en cada generación, y una conexión apagada cuenta como conexión.

**Qué se sabe antes** (NEAT sin robot, puntaje al azar, 3750 generaciones). `individuo` y `mano` cuidan el tamaño: 99 a 100 y 87 a 100 de cada 100 generaciones dentro del pedido, con la tolerancia del lector. `sharpneat` sólo sabe frenar: desde la uniforme y las aleatorias 1 y 4, que sin robot pierden conexiones solas, no se activa nunca y las conexiones quedan en 0.4, 0.1 y 0.2 veces las iniciales. Con robot, desde la uniforme sí le toca actuar: en las corridas viejas del péndulo la red pasa de 2 veces sus conexiones antes de la generación 3750 en 16 de 30 (desde las aleatorias 1 y 4, en ninguna de 30). Por eso a las 10:41 se le agregó esa partida. Desde las tasas estándar y la aleatoria 3 sí actúa: poda entre 17 y 80 de cada 100 generaciones y las conexiones van de casi nada a 2 veces las iniciales, con la mediana entre 0.9 y 1.7. Con robot, 10 corridas cortas del péndulo hechas sólo para ver el tamaño, con el techo en 1 vez las conexiones: también podó hasta dejar 1 a 3 de 36. Es propio de la regla en este NEAT; no prueba que falle como se publicó.

**Diseño.**

- *Desde mezclas malas, en el péndulo* (`data/ciclo/RIVAL_idp.txt`): media corrida, examen de 100 episodios, mullo, semillas nuevas 1421–1440. `mantiene`, `individuo`, `mano`, `talla10` y `talla100` desde la uniforme y las aleatorias 1, 3 y 4; `sharpneat` desde la uniforme y la aleatoria 3, las dos en que le toca actuar. Son 440 corridas.
- *Desde las tasas estándar, en los tres robots:* `est_sharpneat` y `est_individuo` son dos brazos más de la sección 42, con sus 40 semillas y corridas enteras. `est_talla100` se suma si en el péndulo no «cuesta nivel».

**Lectura en el péndulo** (`analysis/rivales.py`). La unidad es la semilla: promedio de las cuatro partidas en fracción del nivel sano, diferencias pareadas, intervalo de t de Student. En cada comparación se mira primero si el intervalo cabe entero en ±0.10 («en la práctica da lo mismo»), y sólo si no cabe se pregunta de qué lado de 0 queda. Si no se cumple nada de eso, no se sabe.

1. *AOS con estado simple − `individuo`*, 97.5 %. «Rinde más que la regla de Kennedy», «la regla de Kennedy rinde más: es el método simple que hay que usar» o «basta la regla de Kennedy».
2. *AOS con estado simple − la mejor de `talla10` y `talla100`*, 97.5 %. «Cuidar el tamaño al elegir padres cuesta nivel», «es mejor cuidarlo al elegir padres» o «da lo mismo dónde se cuide».
3. *AOS con estado simple − `mano`*, 95 %. «Aprender qué hace cada operador agrega nivel» o «aprender no agrega nivel: ahorra escribir la tabla».
4. *Desde la uniforme y la aleatoria 3, AOS con estado simple − `sharpneat`*, 95 %.
5. De cada 100 generaciones desde la 750, en cuántas la red está dentro del tamaño pedido.

**Lectura en los tres robots:** es la 8 de la sección 42.

**Qué cambia según salga.** Si en la sección 42 `individuo` da lo mismo o rinde más, la tesis dice que la idea de 1999 basta, y nuestro aporte es mostrar por qué en NEAT hace falta y cuánto vale. Esto no abre una tercera versión de nuestro método (regla de las 05:16): son reglas de otros.

**Predicciones.** En el péndulo, fracción del nivel sano: `mantiene` 0.95, `individuo` 0.93, `mano` 0.95, la mejor `talla` 0.90, `sharpneat` 0.55 desde la aleatoria 3 y 0.65 desde la uniforme. Que `individuo` dé lo mismo: 0.6; que rinda más el nuestro: 0.15. Que `mano` dé lo mismo: 0.75. Que cuidar el tamaño al elegir padres cueste nivel: 0.25.

## 50. La suite MuJoCo de Gymnasium sin los humanoides (escrita el 23 dic 2026, 07:57, con 0 corridas)

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33).*

**Por qué.** El AOS con estado simple se diseñó mirando el péndulo doble, Hopper y Walker2d. Falta saber si sirve en tareas que no se miraron. Para que nadie pueda decir que se eligieron, van **todas** las demás tareas MuJoCo de Gymnasium salvo las dos de humanoides (348 entradas y un costo que no cabe): InvertedPendulum, Swimmer, HalfCheetah, Reacher, Pusher y Ant. Son de librería y se usan como vienen, con su recompensa; Ant sin el bono por seguir en pie, como en toda la tesis.

**Qué se sabe antes, para declararlo.** De las sondas de noviembre, con otro controlador: InvertedPendulum llega al tope en 44 a 63 generaciones; Swimmer, a 345–356 puntos de unos 360; HalfCheetah seguía subiendo; Reacher y Pusher no avanzaban. En Ant ya se sabe que las redes se inflan con las tasas estándar (sección 44).

**Fenotipo: la receta de la fase 0, sin decidir nada a mano** (`scripts_suite.sh`; todo con NEAT estándar, que favorece a la base; población 150 por 150 generaciones). Ventana igual al periodo de control de la librería (40 ms en InvertedPendulum y Swimmer, 50 en HalfCheetah y Pusher, 20 en Reacher).

1. *Piloto* sin normalizar, ganancias 28, 57 y 113, semillas 1–10. Los 10 campeones de mayor examen dan la primera calibración.
2. *Escalera* de ganancias 10, 14, 20, 28, 40, 57 y 80, semillas 1–10. Los 10 campeones de mayor examen entre la mejor ganancia y sus dos vecinas dan la calibración definitiva.
3. *Vecinas:* esa ganancia y las dos de al lado, semillas 1–20. Queda la de mayor examen medio. Si cae en un extremo se anota y no se sigue buscando.

*Tres cambios del 23 dic, 10:31, con 0 corridas.* (a) En estas tres vueltas el campeón de cada corrida se elige reevaluando a los 10 mejores en 30 episodios nuevos, y no por el récord de entrenamiento. En InvertedPendulum la primera red que toca el tope queda de campeona para siempre, y el puntaje mide quién tuvo suerte primero. (b) La calibración definitiva usa los 10 mejores de 30 corridas (de 20 si la mejor ganancia queda en un extremo) y no 10 de 10, que era no elegir a nadie; en la fase 0 eran 10 de 20. (c) Si dos ganancias empatan, queda la más cercana a 28, el centro de la escalera.

**Comparación.** Recursos limitados (20 redes, 7500 generaciones), los mismos cuatro brazos de la sección 42: NEAT estándar, con AOS sin estado (AP), con AOS con estado simple (la versión que quede adoptada) y sin tocar la estructura (`congelar`). Semillas 851–890 en las cinco tareas (800 corridas) y 851–870 en Ant (80 corridas, porque cada una cuesta unas veinte veces más). Un rival publicado (sección 42, lectura 8) entra también aquí si allá da lo mismo o rinde más que el AOS con estado; si queda claramente abajo, no. Nada del método se ajusta por tarea.

*Por qué 40 semillas.* Con 20 (y 10 en Ant), un efecto grande en dos tareas y nada en las otras cuatro se detectaría 57 de cada 100 veces; con el doble, unas 80. El intervalo se probó con datos inventados sin diferencia: se equivoca 5.0 a 6.6 de cada 100 veces, contra 5 que debería.

**Lectura** (`analysis/suite.py leer`, una sola vez, con las seis tareas completas). La medida es la *probabilidad de mejora* (Agarwal y otros, 2021): con qué frecuencia una corrida con el AOS con estado le gana a una sin él, promediada entre tareas; un empate vale medio. El examen es el del campeón reelegido con 30 episodios nuevos (`generalization_reeval.txt`; cambiado el 23 dic, 10:31, con 0 corridas): en InvertedPendulum y en Reacher el récord de entrenamiento premia un episodio con suerte. Al lado se muestra lo mismo con el campeón de siempre, que es la medida de la sección 42.

1. **Principal: contra NEAT estándar.** Si el intervalo de 95 % queda sobre 0.5: «el AOS con estado mejora a NEAT también en tareas que no se usaron para diseñarlo». Bajo 0.5: «empeora a NEAT fuera de los tres robots», y se dice en el resumen de la tesis. Por tarea, la diferencia de examen con intervalo de 99.2 %: gana, pierde o no se distinguen.
2. Contra el AOS sin estado, con la misma cuenta.
3. Contra no tocar la estructura, con la misma cuenta. Si este brazo empata o gana, la tesis dice que en NEAT estándar basta con no tocar la estructura, y que mirar la red se justifica por las secciones 36, 39 y 40, no por esta. En ese caso el titular de la suite es la causa y no el AOS, con la frase escrita en la sección 42.
4. Tamaño final de las redes y eventos de sinapsis por segundo, como en la sección 42.
5. El promedio de las nueve tareas se muestra sólo como descripción: tres sirvieron para diseñar.

*Dos brazos más, agregados el 23 dic, 12:51, con 0 corridas de esta sección:* `uniforme` y `uni_estado` (repartir parejo, solo y con el AOS con estado simple encima; sección 42.1). Son 440 corridas más: por brazo, 200 en las cinco tareas y 20 en Ant (decía 240; corregido en la sección 53). Agregan la **lectura 1 bis**, tan principal como la 1: `uni_estado` contra NEAT estándar, con la misma cuenta. Como ahora son dos, las dos usan intervalo de 97.5 %. Si pasa: «sin afinar nada, también en tareas que no se usaron para
diseñarlo». Al lado va siempre `uni_estado` contra `uniforme`, con 95 %, que dice cuánto pone el AOS. Predicción: probabilidad de mejora 0.62 contra NEAT estándar, que pase 0.75; contra `uniforme`, 0.53.

**Predicciones.** Probabilidad de mejora contra NEAT estándar: InvertedPendulum 0.5, Swimmer 0.6, HalfCheetah 0.75, Reacher 0.5, Pusher 0.5 y Ant 0.7; promedio 0.61. Que pase la lectura 1: 0.8. Que no pierda en ninguna tarea: 0.7. Que contra `congelar` no se distinga: 0.7.

**Orden.** La calibración entra a la cola de mullo detrás de los bloques del péndulo. La comparación parte cuando se sepa qué versión del AOS con estado queda. No cuenta para el tope de pruebas en Hopper y Walker2d (regla 5 del cuaderno), porque no corre en ellos.

## 51. Qué va a decir la tesis según lo que salga en Hopper y Walker2d (escrita el 23 dic 2026, 11:58)

*Precisiones a la lectura de esta sección: sección 53 (23 dic, 14:33).*

**Por qué.** El péndulo ya se leyó (secciones 35.2, 36 y 39.1) y ahí casi todo salió como se esperaba. Faltan Hopper y Walker2d, donde la mezcla importa menos. Con tantas pruebas en curso siempre va a haber alguna que salga bien, y sería fácil elegirla después como si hubiera sido la pregunta. Por eso queda escrito ahora qué se dice en cada caso y en qué orden.

*Leído a esta hora:* las secciones 35, 36 (sólo `mantiene`) y 39 en el péndulo, y el contraste de H6 en los tres robots. *Sin leer:* las secciones 34, 35, 36, 39, 40 y 42 en Hopper y Walker2d, y las secciones 39.2, 40 y 42 en el péndulo. Dos de los revisores de hoy vieron cuatro exámenes sueltos del filtro de Hopper; no se usaron para nada de lo que sigue.

**Salga lo que salga, la tesis dice esto:**

1. En el péndulo doble la mezcla importa mucho. Las cien al azar van de 2.0 a 39.3 s y, descontado el azar de las semillas, sólo 20 de 100 [8, 33] llegan al 80 % de lo que da la de Optuna.
2. Con una mezcla fija, el tamaño final de la red queda decidido por la mezcla y no por el puntaje, porque las 20 redes de la población crecen juntas.
3. En el péndulo los dos AOS protegen de una mala mezcla. Si lo mal puesto es otra cosa (no hay operadores que borren, o la red parte casi sin conexiones), el AOS sin estado de la tesis se hunde y el AOS con estado no. Si eso vale para cualquier AOS sin estado lo dice la sección 39.2.
4. Los límites: en el péndulo ningún AOS supera a la mezcla de Optuna; ahí mismo, partiendo de una mala mezcla, no tocar la estructura rinde lo mismo; y elegir operadores según el tamaño no es una idea nueva.

**De cada robot, según las 10 peores mezclas** (sección 35; el AOS con estado es el simple que quede adoptado, y el de árboles se nombra aparte):

| Qué sale | Qué se escribe de ese robot |
|---|---|
| La puerta no se cumple: las 10 peores, repetidas, rinden más de 0.80 de la uniforme | «Aquí cualquier mezcla sirve.» Es un caso de contraste, y se dice cuántas de las 100 llegan al 80 % de la de Optuna |
| Se cumple y ningún AOS supera a la uniforme | «Una mala mezcla cuesta X m. Repartir parejo lo recupera, y un AOS no agrega nada» |
| Se cumple y los dos AOS superan a la uniforme | «Como en el péndulo: los dos AOS protegen más que repartir parejo» |
| Se cumple y supera a la uniforme sólo el AOS con estado | «Repartir parejo no alcanza; el AOS con estado sí.» Que el AOS sin estado se quede atrás se dice sólo si la lectura 2 los separa |
| Se cumple y supera a la uniforme sólo el AOS sin estado | se escribe así, y en ese robot el AOS con estado simple queda como el que perdió |
| Algún AOS queda debajo de la uniforme | se nombra: «con este AOS se avanza menos que repartiendo parejo» |

**El titular es el primero de esta lista que se cumpla.** Los demás que se cumplan van después, como segundo y tercer resultado. Los que no se cumplan se muestran igual.

1. *Un método que no se hunde* (sección 39, lectura 8): el AOS con estado se mantiene en 0.50 o más en las nueve casillas, y la uniforme, el AOS sin estado, las tasas de NEAT 2002 y no tocar la estructura caen en alguna.
   - *Lo que hay que reconocer antes de leer:* en el péndulo los otros cuatro ya cayeron, así que la segunda mitad de la condición está cumplida. Lo que falta por saber es si el AOS con estado aguanta en Hopper y Walker2d, y si los otros se hunden también ahí. El titular nombra los robots en que se hunden los otros cuatro: «en los tres robots» sólo si cada uno de los cuatro cae en alguna situación en los tres; si pasa sólo en el péndulo, lleva escrito «en el péndulo doble».
   - *El nombre lo pone la sección 39.2.* Si alguna regla publicada que mira el tamaño, o el castigo al tamaño, también aguanta, el titular es «lo que protege es mirar el tamaño de la red», y el AOS con estado se presenta como una forma de hacerlo.
2. *NEAT con las tasas estándar rinde más con el AOS con estado* (sección 42, lectura 1, en los tres robots), y «trabaja menos» si pasa también la lectura 7. Si no tocar la estructura empata en los tres, vale la frase que ya está escrita en esa sección.
3. *La causa:* «en una corrida larga con pocas redes, lo que arruina a NEAT es que la red pierde su forma, y el puntaje no lo ve». Pide la lectura 3 de la sección 40 en el péndulo y en al menos otro robot. Sin eso se escribe «va junto con», no «porque».
4. *Depende del robot.* Si no se cumple ninguno: «en el péndulo doble la mezcla decide y un AOS protege; en Hopper y Walker2d, no». Es la respuesta a la pregunta del profesor, si cualquier cosa es válida, y la tesis termina diciendo cuándo vale la pena un AOS y cuándo no.

**¿Hay alguna configuración en que un AOS sea útil en Hopper o Walker2d?** Sí, si en ese robot el AOS con estado supera a la uniforme en alguna de las dos configuraciones de la sección 39, con su regla por robot; se nombra cuál. Si no pasa en ninguna, se escribe «no encontramos ninguna», con la lista completa de lo que se probó, incluidas las pruebas de octubre a diciembre que salieron mal.

*Agregado el 23 dic, 12:42* (leída la primera vuelta de las cien mezclas en Hopper, sección 34.1; nada más de esos dos robots): cuenta también la corrida larga con población normal (sección 43.1), si se lanza y ahí el AOS con estado simple supera a la uniforme (su lectura 3). Son tres configuraciones y se informan las tres. La probabilidad del titular 2 baja de 0.45 a 0.25, por la
predicción más fina de la sección 42.

*Cambiado el 23 dic, 21:52* (leído lo mismo que en los párrafos de esta sección, más la segunda vuelta de Hopper, sus referencias y la sección 54.1): la 43.1 no se corre. En su lugar contesta esta pregunta la sección 55, cien configuraciones sorteadas: en ese robot, «sí, en el promedio de cien configuraciones sorteadas» si el AOS con estado simple da 10 % o más que repartir parejo, con el intervalo de 98.75 % entero sobre 0. Los números del péndulo de esa sección van al lado del titular 1.

*Agregado el 23 dic, 12:51* (leído lo mismo que en el párrafo anterior): entra un titular más, el **2 bis**, entre el 2 y el 3: *sin afinar nada* (sección 42.1), con la frase y las condiciones que están ahí. Probabilidad, 0.6. Si se cumplen el 2 y el 2 bis, manda el 2.

**Lo que no se va a hacer después de leer:** agregar entornos, medidas, márgenes o versiones del AOS con estado para salvar un resultado; sacar un robot del promedio; sumar semillas fuera de las segundas etapas que ya están escritas (secciones 35, 39 y 40). Si algo no concluye, se escribe el intervalo. Los datos se cierran el 6 de enero.

**Predicciones.** La puerta se cumple en Hopper, 0.9, y en Walker2d, 0.85. El AOS con estado simple supera a la uniforme desde las 10 peores en Hopper, 0.10, y en Walker2d, 0.05. El AOS sin estado queda debajo de la uniforme en Hopper, 0.3, y en Walker2d, 0.6. Titular 1, 0.85: con «en los tres robots», 0.1; nombrando el péndulo y otro robot, 0.25; sólo «en el péndulo doble», 0.5. Titular 2, 0.45. Titular 3, 0.6. Que no quede más que el 4, 0.05.

## 52. ¿Dónde hay que mirar el tamaño de la red: en el premio o en el estado? (escrita el 23 dic 2026, 13:16, con 0 corridas en robots; sin leer nada nuevo de Hopper ni Walker2d)

*Precisión de la lectura 1: sección 53.1 (23 dic, 16:20).*

**Por qué.** El AOS con estado simple sabe algo que al AOS sin estado nadie le dice: cuánto mide la red. Cuando el primero protege y el segundo se hunde (sección 39.1) no se sabe si es por tener un *estado* o sólo por tener ese *dato*. La comparación justa es darle el mismo dato al AOS sin estado, en lo único que mira, que es el premio. Es también lo primero que se le ocurriría a cualquiera: si el premio no ve el daño, que lo vea.

El tamaño se puede mirar en tres lugares, y con esto quedan los tres medidos: **al elegir padres** (secciones 45 y 49, `talla`), **en el premio** del AOS sin estado (aquí) y **en el estado** (nuestro método).

**El rival.** AP con los parámetros de la tesis y un premio nuevo: al premio de siempre se le resta λ por lo que el hijo se alejó del tamaño pedido, y se le suma si se acercó. La distancia se mide en duplicaciones, neuronas más conexiones, y el tamaño pedido es el mismo que usa el nuestro (1.1 veces las neuronas iniciales y 1 vez las conexiones). AP sigue eligiendo sin mirar cómo está la red: una sola mezcla para todos, que se mueve con los premios recientes. Opción `--premio-talla λ`, binario R12 (R11 más esa opción; con ella apagada, los mismos números bit a bit).

**Cómo se eligen λ y la máscara, sin robot.** Puntaje al azar, tamaño del péndulo, 3750 generaciones, 2 semillas, seis partidas (uniforme, aleatorias 1, 3 y 4, sin operadores que borren, red rala). Se prueban λ = 1, 10 y 100, con `--op-mask` y sin ella (sin ella, AP puede quedarse pidiendo un operador que nadie puede recibir). *Van al robot las dos combinaciones que mejor mantienen el tamaño:* menor distancia al tamaño pedido en la segunda mitad de la corrida, promediada en las seis partidas. Es la elección más generosa para el rival que se puede hacer sin mirar un examen.

**Lo que se vio sin robot** (13:24; 83 corridas, `results/quien_mueve/premio_sin_robot.csv`). Distancia al tamaño pedido en la segunda mitad de la corrida, en duplicaciones:

| | desde las cuatro mezclas | red rala | sin operadores que borren | hijos que se gastan en agregar o borrar (cuatro mezclas) |
|---|---|---|---|---|
| AP como está | 1.77 | 1.92 | 7.93 | 32 % |
| AP, λ = 10, con máscara | 0.69 | 0.69 | 5.45 | 31 % |
| AP, λ = 100, con máscara | 0.53 | 0.70 | 5.25 | 73 % |
| AOS con estado simple | 0.07 a 0.12 | – | – | 41 a 50 % |

- *Van al robot λ = 10 y λ = 100, las dos con máscara.* Es un cambio a la regla de arriba, hecho antes de correr el robot: por distancia, el segundo lugar era λ = 100 sin máscara (1.46 en promedio, contra 1.48 de λ = 10), pero sería casi el mismo rival dos veces. Con λ = 10 el puntaje pesa más, y eso le da una oportunidad distinta.
- *Darle el dato en el premio sí sirve:* desde las mezclas y con la red rala la deja unas tres veces más cerca de su tamaño que AP como está. No llega al nuestro, por dos razones que se ven en las corridas. La primera es el vaivén: para saber cuánto premio da cada operador tiene que usarlos, así que agrega y borra por turnos, y con λ = 100 gasta en eso tres de cada cuatro hijos. La segunda es que
  no puede dejar de probar: con un piso de 2 % por operador y 3750 generaciones, sin operadores que borren la red suma unas 75 neuronas sólo por probar. El AOS con estado sabe qué hace cada operador y no necesita volver a probarlo.

**Diseño** (`data/ciclo/PREMIO_idp.txt`, `PREMIOmal_idp.txt` y `PREMIOmal.txt`). Medias corridas, pareadas por semilla y en la misma máquina que los brazos con que se comparan.

- *Mezclas malas, péndulo:* desde la uniforme y las aleatorias 1, 3 y 4, semillas 1421–1440, junto a los brazos de la sección 49. Tres brazos: AP como está y AP con el tamaño en el premio, en sus dos combinaciones. 240 corridas.
- *Otras malas configuraciones, péndulo:* sin operadores que borren y con la red rala, semillas 1541–1550, junto a los brazos de la sección 39.2. Las dos combinaciones. 40 corridas.
- *Lo mismo en Hopper y Walker2d,* semillas 1371–1380, junto a los brazos de la sección 39. 80 corridas.

**Lectura** (`analysis/premio.py`). En fracción del nivel normal, pareada por semilla, con la t de Student. En las mezclas malas la unidad es la semilla: promedio de las cuatro partidas. De las dos combinaciones cuenta la que tenga mejor peor caso en las tres situaciones del péndulo; se informa la otra.

1. *Principal, péndulo.* AOS con estado (la versión adoptada) menos AP con el tamaño en el premio, en cada una de las tres situaciones, intervalo de 98.3 %.
   - Sobre 0 en al menos una y bajo 0 en ninguna: el estado rinde más, y se nombra dónde. Si además el rival se hunde ahí (menos de 0.50), «darle el tamaño en el premio no alcanza; hace falta mirarlo en el estado». Si se mantiene en 0.50 o más en las tres, «mirar el tamaño en el premio también protege, y mirarlo en el estado rinde más».
   - Intervalo de 95 % dentro de ±0.10 en las tres: «da lo mismo mirar el tamaño en el premio o en el estado; lo que protege es mirarlo».
   - Bajo 0 en alguna: se escribe que ahí rinde más el AOS sin estado con el tamaño en el premio, y ése pasa a ser un segundo método de la tesis.
   - Si no pasa nada de eso: «no se separan», con el intervalo.
2. *¿Sirve poner el tamaño en el premio?* AP con el tamaño en el premio menos AP como está, en cada situación, intervalo de 95 %.
3. *Cuánto cuida el tamaño cada uno:* distancia al tamaño pedido en la segunda mitad de la corrida.
4. *Hopper y Walker2d:* la lectura 1 en las dos configuraciones de la sección 39, por robot, intervalo de 97.5 %. No cambia el titular; dice si lo del péndulo se repite.

**Qué cambia en el titular** (sección 51). Si AP con el tamaño en el premio se mantiene en 0.50 o más en las tres situaciones del péndulo, vale lo que ya está escrito para las reglas publicadas: el titular 1 pasa a ser «lo que protege es mirar el tamaño de la red», y se dice en qué lugares.

**Predicciones.** AP con el tamaño en el premio, en fracción del nivel normal: mezclas malas 0.85, sin operadores que borren 0.55, red rala 0.55. Probabilidad de que se mantenga en 0.50 o más en las tres: 0.45. De que el AOS con estado quede sobre él en al menos una: 0.8. De que en alguna gane el rival: 0.05.

**Costo.** 360 medias corridas, unas 1500 horas-hebra: tres horas de mullo entero.


## 53. Precisiones a las reglas tras revisar los programas de lectura (escrita el 23 dic 2026, 14:33)

**Por qué.** Los programas que leen los resultados se escribieron rápido y casi ninguno se había usado en Hopper ni en Walker2d. Antes de que lleguen esas corridas, cuatro revisores buscaron con datos inventados casos en que un programa dijera algo distinto de lo que dice la regla, y otros cuatro intentaron refutarlos. Aparecieron fallas en casi todos. Se corrigieron y con el péndulo dan los mismos números de antes.
La revisión también mostró sitios donde la regla admitía dos lecturas. Aquí se fija cuál vale. **No cambia ninguna pregunta ni entra ningún brazo.** Donde había que elegir, se eligió lo más exigente para el AOS con estado.

*Qué se había leído al escribir esto:* el péndulo en las secciones 34, 35, 36 y 39.1; el filtro completo de Hopper, con sus 10 peores mezclas; y, por adelantado, 24 y 25 de las 40 corridas de sus dos referencias (a las 14:03). *Sin leer:* todas las comparaciones de Hopper y Walker2d, y en el péndulo las secciones 39.2, 40, 42, 42.1, 43 y 52.

**Para todas las secciones**

1. *Con qué versión del AOS con estado simple se lee.* Con la que esté en `data/politica/elegida.txt`; el programa dice cuál es. Si los exámenes llegan antes que el piloto que la elige, se muestran las dos versiones y todavía no se escribe ninguna frase.
2. *Nivel sano a media corrida.* El de la mejor de las dos referencias del filtro (la uniforme y la de Optuna), con sus 40 semillas. En Walker2d son la misma mezcla. Mientras falten, en ese robot no se decide nada que use cortes de 0.90, 0.85, 0.50, 0.10 o 0.05, tampoco el piloto. Lo escribe `analysis/nivel_sano.py escribir <robot>`, que exige las 40.
3. *Nada a medias.* Una casilla, un robot o un titular se lee sólo con todas sus corridas. Si falta algo, el programa dice qué falta.
4. *Un resultado que no decide se escribe con su intervalo:* «no se puede decir: entre a y b». No se convierte en «no hay diferencia».

**El piloto que elige la versión** (cuaderno, 05:16; en Hopper y Walker2d no ha partido ninguna de sus corridas). La regla dice que `mantiene` reemplaza a `aprende` «si en su peor robot queda 0.05 o más por encima de `aprende` y en ningún robot queda más de 0.05 por debajo». La primera mitad se puede entender de dos maneras: comparar el peor robot de una con el peor robot de la otra, o mirar sólo
el robot donde a `mantiene` le va peor. Vale la primera, que es como se usa «el peor robot» en toda la tesis. La segunda la rechazaría aunque le ganara por mucho en un robot y empatara en los otros dos. El programa escribe también qué habría dicho la segunda. *Hay que decirlo:* casi toda la cola está escrita con `mantiene`, así que nos conviene que se adopte.

La regla compara sólo las dos versiones, así que se aplica una sola vez, apenas las dos tengan sus 10 semillas en los tres robots (`analysis/piloto_lectura.py adopcion`; anotado a las 15:58, con 0 corridas del piloto de Hopper y Walker2d). Las mezclas fijas del piloto (`congelar`, `cuidar`, `reparar`) corren después y sólo eligen cuál va de gemela en la sección 36.

**Sección 35, las 10 peores mezclas**

- La puerta se mira una sola vez, con las 5 semillas de la primera etapa, y es la razón de los dos promedios. Si no se cumple, de ese robot sólo se escribe «aquí cualquier mezcla sirve».
- Lo que decidió la primera etapa no se vuelve a decidir. La segunda se corre siempre junto con la uniforme. Cada frase lleva el intervalo que la decidió (99 o 95 %).
- Las 10 mezclas tienen que estar en los dos métodos. Al comparar un AOS con otro se usan las mismas semillas en ambos.
- «Las 10 peores» son las que eligió la regla con 6 semillas, y puede haber otras igual de malas. En el texto se escribe «10 de las peores».

**Sección 51, qué se escribe de cada robot**

- Si ningún AOS supera a la uniforme, la frase es «una mala mezcla cuesta X m frente a repartir parejo, y un AOS no agrega nada a eso». Decía «repartir parejo lo recupera», pero la uniforme no recupera nada: es otra corrida, que parte de otra mezcla.
- Fila nueva: si un AOS queda sin decidir, «no se puede decir si un AOS agrega algo: entre a y b».
- Si un AOS queda sobre la uniforme y el otro debajo, se dicen las dos cosas. «Rinde más que el otro» sólo si la comparación entre los dos los separa.
- Si supera sólo el AOS con estado de árboles, va aparte y con sus corridas previas al lado.
- El titular 1 nombra los robots donde se hunden los otros cuatro métodos, sean uno, dos o tres. No se usa si algún otro AOS sin estado de la sección 39.2 se mantiene en 0.50 o más en las dos configuraciones.
- Los titulares 2 y 2 bis usan las mismas 40 corridas de NEAT estándar. Si salen los dos, no son dos confirmaciones independientes, y se dice.
- El 2 bis se llama «sin afinar ni una tasa». «Sin afinar nada» decía de más: la ganancia y la calibración del controlador se eligieron, y con NEAT estándar.

**Sección 36, las cien mezclas con un AOS encima.** «Perjudica» lleva el mismo margen que «hace falta mirar la red», 0.05; si queda debajo por menos que eso se escribe «rinde algo menos». La condición de no quedar debajo en ningún robot sigue sin margen. «No hace falta mirar la red» se escribe si en los tres robots el intervalo de 95 % queda dentro de ±0.10 de la referencia (la regla decía 0.90 a 1.10, pero la lectura pasó a ser una diferencia). «Casi da lo mismo con qué mezcla se parta» casi no puede salir en Hopper ni en Walker2d, porque ahí las mezclas se distinguen poco; si no sale, no quiere decir que el método falle. La comparación desde la uniforme de «La pregunta práctica» queda reemplazada por la sección 42.1. En la **36.2** el margen es 3.6 s (0.10 de 36.4), y se mira primero si el intervalo queda entero bajo 0.

**Sección 39, otras malas configuraciones**

1. *Promedio de los tres robots:* sólo con las 10 semillas del diseño y con t de Student. Remuestrear 10 semillas daba 2.0 % de falsas alarmas donde se prometía 1.25. El péndulo ya estaba leído y casi decide solo este promedio, así que al lado va el de Hopper y Walker2d juntos. «Protege» y «mejor que el AOS sin estado» se escriben sin nombrar robots sólo si los dos promedios quedan sobre 0; si queda sólo el de los tres, la frase lleva «en el péndulo doble».
2. *Segunda etapa:* sólo en Hopper y Walker2d, y sólo para lo que quedó sin decidir con 0.10 o más a favor del AOS con estado. No vuelve a decidir lo ya decidido, y sus 10 semillas no entran en el promedio ni en la lectura 8.
3. *Lectura 8, ¿quién no se hunde?* NEAT 2002 y no tocar la estructura no aplican en las 10 peores mezclas, porque reemplazan la mezcla de partida. La frase dice «de los cinco métodos». Si en alguna casilla del AOS con estado el intervalo de 95 % cruza 0.50, se dice cuál.
4. *Sección 39.2:* «ninguno de los cuatro AOS sin estado protege» pide dos cosas, que el AOS con estado los supere en las dos configuraciones y que cada uno se hunda en alguna. Del castigo al tamaño cuenta el que mejor sale en su peor configuración, igual que en la sección 52. Las 20 semillas juntas de xi y mullo se leen con 97.5 % y sólo se informan. Si queda adoptada `aprende`, ese brazo se cambia por ella antes de correr.
5. *Falsas alarmas.* La pregunta de la sección 51, si hay alguna configuración útil en Hopper o Walker2d, mira cuatro comparaciones. Con datos inventados sin ninguna diferencia dice que sí 9 a 10 veces de cada 100. Ese número va al lado de la respuesta.
6. *Al lado de la tabla se dice* que la opción que evita operadores imposibles (`--op-mask`) va en el AOS con estado, en la mezcla `fija` y en las reglas publicadas, y no en el AOS sin estado ni en las otras mezclas. Al AOS sin estado agregársela no lo mejoró (H5, 10 semillas). También se dice que el péndulo de 39.1 corrió en xi y su nivel sano se midió en mullo.

**Sección 40, tamaño a pedido**

- La corrección de las 13:40 reemplaza en la tabla del rediseño el 1.1 de `c050`, `c025` y `c012` por 1, y en la lectura 1, el 0.18 esperado.
- La referencia de Walker2d son las 50 corridas de la uniforme de la primera etapa de la sección 35. No existe una línea de 40, como decía.
- *Lectura 2:* si algún brazo no obedece, la frase nombra los tamaños que las redes tuvieron de verdad.
- *Lectura 3:* primero el signo y después el margen de ±0.10, donde la frase es «aquí sacar a la red de su forma no cuesta».
- *Lectura 4,* frases que faltaban: «agrandarla con sus conexiones es lo que más cuesta»; «agrandarla cuesta, y no se sabe si más o menos que sin sus conexiones»; en Walker2d, «agrandarla cuesta; en este robot no se separa el tamaño de la forma»; y «la red agrandada rinde más que la normal». «Lo que importa es cuántas conexiones hay por neurona» pide además que la red agrandada con sus conexiones le gane a `n4`; en Walker2d no se puede escribir.
- *Lectura 5:* va con las conexiones y con los eventos de sinapsis por segundo. Si ninguno pasa, no quiere decir que la red no se pueda achicar.
- *Lectura 6:* se confirma sólo el que ganó, contra `normal`, con las semillas 1501–1520 y esas 20 solas; intervalo de 95 % sobre 0. Un brazo `q` también cuenta, y se nombra.
- «No se sabe» no quiere decir que el tamaño no importe. Si queda adoptada `aprende`, sus corridas van en `data/ciclo/TAMANOa.txt`.

**Sección 42, NEAT tal como se usa**

- *Cuándo el titular pasa a ser la causa y no el AOS.* La regla decía «si no tocar la estructura empata en los tres robots». Quiere decir que empata o rinde más: en ningún robot la razón del AOS con estado queda entera sobre 1, y su ventaja promedio, en fracción de Optuna, tiene el tope del intervalo de 95 % bajo +0.10. Pide también que no tocar la estructura le gane a NEAT estándar en los tres (98.3 %).
- «Lo que arruina una corrida larga» se escribe sólo si pasa la lectura 3 de la sección 40; si no, «va junto con».
- En cualquier otro caso va al lado del titular lo que dice la lectura 4 en cada robot. Si no se distinguen en ninguno, la frase es la que ya estaba: «lo mismo se consigue sin tocar la estructura».
- La lectura 8 se hace con las dos reglas publicadas completas en los tres robots. Si falta un brazo no hay titular.

**Sección 42.1, sin afinar ni una tasa**

- «No falla»: el piso del intervalo de 95 % del peor robot queda sobre 0.80. «Falla»: el tope queda bajo 0.80. En el medio, «no se puede decir que no falle».
- El titular pide las lecturas 1 y 5 para el AOS con estado, y que repartir parejo solo falle. Si no tocar la estructura tampoco falla, vale la frase que ya estaba, «repartir parejo y cuidar el tamaño de la red, de cualquier manera», y al lado se dice cuál de los dos le gana a NEAT estándar en los tres robots. Si el AOS sin estado también cumple las lecturas 1 y 5, la frase dice «cualquiera de los dos AOS». «Es el que mejor protege» es un extra.
- *Lectura 2:* donde la lectura 1 pasó y no se distingue de la uniforme, «ahí no se ve que el AOS con estado agregue algo a repartir parejo: entre a y b». Donde quede debajo, «con este AOS se avanza menos que repartiendo parejo».
- *Lectura 3:* «rinde más que no tocar la estructura» pide 98.3 %, porque basta con un robot de tres; para «rinde menos» basta 95 %. En Walker2d la referencia de Optuna es la uniforme misma.

**Secciones 43 y 43.1, corrida larga con población normal**

- *Lectura 2 de la 43:* t de Student con 10 pares. Pasa si la ventaja crece **y** en la generación 7500 su intervalo de 95 % queda sobre 1. Si crece y no llega a eso: «crece, pero no se ve que al final sea una ventaja». «No crece» sólo si el tope del crecimiento es menor que 1.10; si no, «no se puede decir».
- Se agrega, como descripción, la razón contra no tocar la estructura en la 7500.
- Si la lectura 2 no pasa o no decide, la 43.1 no se lanza y corre el quinto brazo de Hopper. En la 43.1, «repartir parejo también lo evita» pide que la lectura principal haya pasado y que la uniforme le gane a NEAT estándar o quede a menos de 10 % del AOS con estado.

**Sección 50, la suite.** Son 1320 corridas (1200 y las 120 de Ant), 440 más que las 880 del primer diseño y no 240: faltaba contar los dos brazos nuevos con sus 40 semillas en cinco tareas. Las lecturas 2 y 3 van con 95 %. Un rival publicado que entre se compara con el AOS con estado y con NEAT estándar, 95 %. Se muestran las dos medidas del examen. Los eventos de sinapsis llevan intervalo de 99.2 % por tarea y van con las conexiones.
La frase de la 1 bis es «sin afinar ni una tasa, también en tareas que no se usaron para diseñarlo».

**H6b (cuaderno).** «Pelada» se pide en las dos semillas de la mezcla de origen. Si se pierde una mezcla entera, el robot no se lee. La frase sale sólo del examen.


### 53.1 Segunda revisión: premio, rivales, Ant, la tabla y la gemela (escrita el 23 dic 2026, 16:20)

Faltaban por revisar los programas de las secciones 44, 48, 49 y 52, y la lectura contra la gemela de la 36. Se probaron igual que los otros, con datos inventados: dos revisores buscaron casos en que el programa dijera algo distinto de la regla y dos verificadores intentaron refutarlos. De las secciones 44, 48, 49 y 52 hay 0 corridas hechas; de la 36 sólo se ha leído el péndulo con `mantiene`, y nada contra la gemela. No cambia ninguna pregunta ni entra ningún brazo.

- *Antes del piloto no hay frases.* Los programas de las secciones 36.2, 39, 39.2, 49, 50 y 52 escribían su conclusión aunque el piloto no hubiera elegido la versión, y varios leían siempre `mantiene`. Ahora dicen qué versión leen y, sin elegida, muestran las dos con sus números y ninguna frase (punto 1 de la sección 53).
- *Si la gemela es `reparar`* (secciones 36 y 44). Esa mezcla es la misma desde cualquier partida, así que correrla desde cada una sería repetir las mismas corridas. En la 36 corre una sola vez por robot, con las semillas 801–840, y el intervalo remuestrea las mezclas del método y las semillas de la gemela. En la 44 corre sólo desde la uniforme (10 corridas y no 30) y en la lectura 5 se remuestrean las mismas 10 semillas en las tres partidas. Como estaba, en la 36 eran 600 medias corridas con sólo 6 distintas, y decía que había diferencia sin haberla 93 de cada 100 veces; así, 17.
- *Sección 44, lectura 2,* se reemplaza. ¿Sirve justo donde la mezcla le cambia el tamaño a la red? Sí, si se cumplen dos cosas: el promedio en las aleatorias 1, 2 y 3 menos el promedio en las otras cuatro partidas tiene su intervalo de 95 % sobre 0, y el promedio en las aleatorias 1, 2 y 3 también. Con sólo lo primero se escribe que hay diferencia, pero que no se ve ganancia en las aleatorias 1, 2 y 3; y si en las otras cuatro el intervalo queda bajo 0, que ahí pierde. La regla de antes daba un «sí» falso cuando el método no ganaba en ninguna parte y perdía en las otras cuatro.
- *Sección 44, lectura 5.* Si no se distinguen: «no se puede decir que mirar la red agregue algo a la mezcla fija corregida: entre a y b». Decía que la mezcla fija hace lo mismo, y con 10 semillas eso no se puede saber.
- *Sección 48.* El programa nombra la versión que leyó y no acepta mezclarlas. Lectura 1, si el intervalo cruza 0.90: «no se puede decir si puede ocupar su lugar: entre a y b».
- *Sección 49, lectura 3.* Se hace siempre con `mantiene`, que es la pareja de `mano`, sea cual sea la versión adoptada. Si queda `aprende`, sus corridas se agregan (`data/ciclo/aprende/`) y las de `mantiene` no se retiran.
- *Sección 52, lectura 1.* «Darle el tamaño en el premio no alcanza; hace falta mirarlo en el estado» se escribe sólo si el rival se hunde en la misma situación en que el estado le gana. Si se hunde sólo donde no se separan: «el estado rinde más en X; el tamaño en el premio se hunde en Y, y ahí no se separan», con los dos intervalos. La lectura 4 usa sólo las semillas 1371–1380.

*Errata de la sección 48.* La predicción ponía 0.84 como peor celda del AOS con estado de árboles con recursos limitados. Ese número es el de recursos amplios, 0.84 [0.70, 0.90]. Con limitados las corridas ya hechas dan 0.90 [0.66, 0.96].

### 53.2 Tercera tanda: el rescate, la gemela de las cien mezclas, la tabla principal y las corridas que fracasan (escrita el 23 dic 2026, 17:09)

Con esto quedan revisados todos los programas de lectura. El método fue el mismo: un revisor busca con datos inventados y otro intenta refutarlo. Los veinticuatro reparos resultaron ciertos; con los datos reales del péndulo los números no cambian.

*Qué se había leído.* De H6, el contraste entre podar y agregar en los tres robots y, en el péndulo, las preguntas 2 a 4; los revisores vieron además, en el péndulo, los brazos `reparar` e `igual`. *Con 0 corridas terminadas:* en Hopper y Walker2d, todos los otros brazos de H6; la sección 47; los brazos de la 42 (120 del péndulo empezadas y en pausa); la gemela de la 36, y los controles de la 35.1. Las comparaciones de Hopper de la sección 35 están corriendo y nadie las ha mirado.

**Rescate de H6** (cuaderno, 23 dic, 01:25; `analysis/h6_estado.py --rescate`)

- *Lectura 1.* La mejor mezcla fija se elige por separado en cada robot, y en el péndulo la de Optuna cuenta entre las fijas. Decía «la mejor mezcla fija» sin aclararlo, y con una sola para los tres robots la frase salía aunque en cada robot hubiera una fija igual de buena. Con este mismo número se decide si la sección 47 corre en Hopper y Walker2d.
- La frase pide, además, que el intervalo quede sobre 0 contra la mejor fija de cada robot elegida con todas las semillas. Sin ninguna ventaja verdadera, alguno de los tres brazos con estado pasaba 7 a 12 veces de cada 100, y se prometían 2.5; así pasa entre 0 y 5. Cuesta algo de vista: una ventaja verdadera de 0.15 se ve 81 veces de cada 100 (antes 91) y una de 0.10, 38 (antes 63).
- La frase es «rescata más que las mezclas fijas que se probaron», que son cinco, y seis en el péndulo. Decía «que cualquier mezcla fija». Se escribe sólo para `rescate` y para la versión adoptada. Por robot no lleva frase.
- *Lectura 2.* «En forma» es hasta 1.5 veces las neuronas iniciales y entre 2/3 y 1.5 veces las conexiones, como en la tabla del método; el programa aceptaba entre la mitad y el doble. Los 80 y los 30 de cada 100 son el promedio de los tres robots y las dos redes. «Cada mezcla fija» son uniforme, podar, crecer y ajustar. `reparar` se informa aparte, porque está hecha para terminar en forma.
- *Lectura 4.* Por robot, con 95 %: «no baja» si el piso es 0.90 o más, «baja» si el tope es menor que 0.90, y si no, no se puede decir. Con 10 semillas el intervalo mide cerca de ±0.2, así que casi nunca va a decidir.
- El programa se niega a mostrar nada hasta tener las corridas de los tres robots y sus tres niveles sanos, porque se mira una sola vez. Las preguntas 1 a 4 de H6 también piden las 10 semillas en cada brazo.

**Sección 47.** «En forma», igual que arriba. En la lectura 3, «hace falta mirar la red» pide el intervalo sobre 0 contra cada una de las mezclas fijas, no sólo contra la elegida: sin ventaja verdadera salía 5 a 8 veces de cada 100, y se prometían 2.5. Si incluye 0 se escribe «no se puede decir que haga falta mirar la red: entre a y b», y no «una mezcla fija hace lo mismo». La lectura 5 usa en Walker2d la uniforme, y pide las 40 y las 10 corridas que parten de cero. Si queda adoptada `aprende`, sus brazos se escriben aparte (`data/ciclo/aprende/`) y se lee con ellos.

**Sección 36, contra la gemela.** Pueden cumplirse a la vez «hace falta mirar la red» (0.05 o más en algún robot) y «no hace falta» (los tres intervalos dentro de ±0.10). Entonces se escriben las dos cosas y no se dice que haga falta: «mirando la red rinde más en X, y en los tres robots la diferencia queda dentro de ±0.10: es poco». Lo mismo si perjudica, o si ayuda en uno y rinde menos en otro.

**Sección 42.** El titular pide completos todos los brazos menos los dos con las tasas de NEAT 2002. Ésos responden sólo la lectura 5, que es secundaria y no entra en el titular, y son los últimos de la cola.

**Secciones 35, 35.1 y 39.** La línea de Optuna se usa sólo con sus 40 corridas; en Walker2d, las 50 de la uniforme. Vale para las comparaciones contra Optuna, para la tabla del peor de los tres robots y para la lectura 8 de la 39 en las 10 peores mezclas. La 35.1 no se lee hasta tener completos los tres robots, los cuatro AOS y los controles.

### 53.3. Si el piloto deja adoptada la primera versión (23 dic 2026, 18:15; ningún piloto de Hopper ni de Walker2d leído)

Casi toda la cola está escrita con la segunda versión (`mantiene`). El cambio a la primera (`aprende`) queda hecho y probado de antes en un solo programa, `scripts_version_cola.py`, para no decidir nada con los resultados a la vista.

- *Cambian de versión las corridas que no hayan partido:* sección 36 en Hopper y Walker2d, y las secciones 39.2, 40, 42, 42.1, 44, 47 y 55. Las secciones 48 y 50, que todavía no están en la cola, usan los archivos de `data/ciclo/aprende/`.
- *Se agrega* el brazo de la sección 49, que además necesita la segunda. *Se retira* la 36.2, porque sus seis mezclas se eligieron entre las que más bajaron con la segunda.
- *Sección 40 con la primera versión* (`data/ciclo/TAMANOa.txt`). Esta versión cuida una zona: la que se pide es el tamaño más o menos 10 % en conexiones, y más o menos 5 % en neuronas cuando se piden más que las iniciales. El brazo `normal` lleva su zona de siempre, y ahí «obedece» quiere decir quedarse en ella. Sin robot cumple entre 96 y 100 % de las generaciones en los 18 casos (tres robots, seis tamaños, dos semillas), también con 4 conexiones en el péndulo. Las demás lecturas no cambian.

## 54. ¿Hay que reajustar el AOS con estado simple si cambia la configuración de NEAT? Cien configuraciones al azar, sin robot (escrita el 23 dic 2026, 14:56, con 0 corridas)

**Por qué.** En la tesis el AOS con estado simple usa siempre las mismas constantes, pero siempre con el mismo NEAT: 20 redes, 2 especies, cruce 0.75 y la red inicial completa. Quien lea va a preguntar si hay que volver a ajustarlas cuando eso cambia. Con los robots serían miles de corridas (cuánto rinden, con menos corridas y otra pregunta, va en la sección 55). Sin robot se puede ver la mitad de la pregunta, si mantiene el tamaño de la red, porque el tamaño sale casi igual con puntaje al azar que en los robots (cuaderno, puntos 17 a 23).
*Lo que esto no dice:* cuántos segundos o metros da cada configuración.

**Diseño** (`analysis/conf_azar.py`). Cien configuraciones sorteadas una sola vez (`data/prediccion/conf_azar.csv`, semilla 20261223), todas con 150 000 evaluaciones:

- redes por población: 10, 20, 30, 50, 100 o 150; especies pedidas: 1, 2, 5 o 10, con al menos 5 redes por especie;
- cruce entre 0 y 0.9; entre padres empatados, el hijo junta los genes de los dos o recibe los del más chico; empates en 0, 5 o 25 % de las comparaciones;
- red inicial completa (la mitad de las veces) o con el 50, 25 o 10 % de las conexiones;
- los once operadores (70 %) o sin los que borran (30 %), y una mezcla de partida sorteada;
- entradas y salidas de uno de los cuatro robots.

*Métodos, con las mismas constantes en las cien:* la mezcla sola; las dos versiones del AOS con estado simple; la regla de Kennedy y Giraud-Carrier; la de SharpNEAT; y el AOS sin estado con el tamaño en el premio (peso 100, sección 52). Son 600 corridas, una semilla por configuración: la unidad es la configuración. Tamaño pedido: 1.1 veces las neuronas y las mismas conexiones de la red inicial completa, también cuando la red parte rala.

**Lectura**, con las 600 completas, sobre la segunda mitad de cada corrida:

1. *Principal.* Una configuración «obedece» si la red está a menos de 15 % del tamaño pedido (o a una neurona o conexión) en 80 % de las generaciones. «No hay que reajustarlo» si obedecen 90 o más de las cien. Entre 70 y 89, «casi siempre sirve tal cual», y se dice cuándo no. Con menos de 70, hay que reajustarlo según la configuración. Vale para la versión que elija el piloto; la otra se informa al lado. *Agregado a las 14:59, con 15 de las 600 corridas vistas:* la primera versión no persigue un tamaño sino una zona (hasta 1.1 veces las neuronas y entre 0.8 y 1.5 veces las conexiones), así que para ella obedecer es estar en su zona con la misma tolerancia. Las 600 se volvieron a empezar.
2. *Contra cada uno de los otros cuatro:* distancia al tamaño pedido, en duplicaciones de neuronas más duplicaciones de conexiones; mediana de la diferencia por configuración, intervalo de 98.75 % (cuatro comparaciones). La regla de SharpNEAT no pide un tamaño exacto, sólo un techo, así que contra ella se cuenta también cuántas quedan a menos de una duplicación.
3. *¿Dónde falla?* Exploratorio: fallas por población, especies, empates, red inicial, operadores y robot.

**Predicciones.** Obedecen: `mantiene` 85 de 100, `aprende` 50 (80 si se mira su zona), Kennedy 40, SharpNEAT 10, AOS sin estado con el tamaño en el premio 5, la mezcla sola 5. `mantiene` falla sobre todo cuando no hay operadores que borren y el cruce entre empatados junta genes, y cuando hay que construir una red grande en pocas generaciones.

### 54.1 Resultado: con las mismas constantes obedece en 91 de las cien (leído el 23 dic 2026, 16:25; 600 de 600 corridas, 0 fallos; `results/conf_azar.csv`)

El programa se había probado antes contra la regla escrita aparte (50 lecturas con datos inventados, 0 diferencias). El piloto todavía no elige la versión, así que van las dos.

| | obedece | a menos de una duplicación del tamaño pedido | distancia, mediana (duplicaciones) | se esperaba que obedeciera |
|---|---|---|---|---|
| la mezcla sola | 5 de 100 [1, 10] | 15 | 3.90 | 5 |
| regla de SharpNEAT | 4 [1, 8] | 13 | 2.33 | 10 |
| AOS sin estado con el tamaño en el premio | 35 [26, 45] | 59 | 0.47 | 5 |
| regla de Kennedy y Giraud-Carrier (1999) | 65 [55, 74] | 69 | 0.16 | 40 |
| **AOS con estado simple, 2.ª versión (`mantiene`)** | **91 [85, 96]** | 98 | 0.09 | 85 |
| **AOS con estado simple, 1.ª versión (`aprende`), que persigue una zona** | **97 [93, 100]** | 100 | 0.34 | 80 |

1. *Según la regla, no hay que reajustarlo,* con cualquiera de las dos versiones. La segunda pasa justo: el corte era 90 y su intervalo baja a 85.
2. *Queda más cerca del tamaño pedido que los otros cuatro métodos* (segunda versión; intervalos de 98.75 %): que la mezcla sola por 3.59 duplicaciones, que SharpNEAT por 2.18, que el AOS sin estado con el tamaño en el premio por 0.32 [0.16, 0.58] y que Kennedy por 0.12 [0.08, 0.18]. A los rivales les fue mejor de lo esperado, sobre todo a la regla de Kennedy. *Con los once operadores esa regla obedece en 64 de 66 y la segunda versión del nuestro en 59 (la primera, en 65).* La ventaja está donde no hay operadores que borren: 32 de 34 contra 1 de 34, porque la regla de Kennedy sólo sabe corregir borrando.
3. *Dónde falla* (exploratorio). Con la red inicial completa, nunca: 46 de 46. Las 9 fallas de la segunda versión y las 3 de la primera parten de una red rala. Siete de las 9 se quedan cerca, casi siempre porque hay pocas generaciones para construir la red. Las otras dos son fallas de verdad, y la primera versión las sostiene:
   - *c069* termina con 7 veces las neuronas. Lo que la infla es el cruce y no los operadores: con padres empatados el hijo junta los genes de los dos. Con la regla del NEAT original, que deja sólo los del más chico, la misma configuración obedece.
   - *c047* termina con 5 veces las neuronas. El 52 % de su mezcla agrega neuronas y no hay operadores que borren. La segunda versión cambia a lo más la mitad de la probabilidad, y ahí no alcanza.

4. *¿Y con el robot?* (exploratorio, agregado después de leer lo de arriba; `analysis/conf_azar.py robot`). En el péndulo ya están las cien mezclas con dos semillas. Con la misma definición, la segunda versión mantiene el tamaño pedido en 197 de 200 medias corridas, y la mezcla sola en 22 de 200. Hopper y Walker2d, cuando terminen las suyas.

*Qué se puede escribir.* «Con las mismas constantes, en 91 de 100 configuraciones de NEAT sorteadas el AOS con estado simple mantiene la red del tamaño pedido; la mezcla sola, en 5.» *Qué no:* cuánto rinde en cada una. Es sin robot, con puntaje al azar y una corrida por configuración. Figura: `results/figs_azar100/conf_azar.png`.

## 55. Cien configuraciones de NEAT sorteadas, ahora con el robot (escrita el 23 dic 2026, 21:52, con 0 corridas)

**Por qué.** Hay dos huecos.

- El profesor pidió sortear cien *mezclas* para ver si cualquier cosa sirve. Pero la mezcla es sólo una de las cosas que se eligen al usar NEAT. También se eligen cuántas redes, cuántas especies, cuánto cruce, cómo parte la red y qué operadores hay.
- Las dos malas configuraciones de la sección 39 las elegimos nosotros. Aquí no se eligieron una por una: las cien se sortearon a las 14:49 para la sección 54, antes de pensar en esta prueba. *Los rangos sí los pusimos nosotros,* y 73 de las cien traen al menos uno de los dos problemas de la sección 39: 34 no tienen operadores que borren y 54 parten con la red rala. Por eso, con lo leído en 39.1, las dos lecturas principales casi no pueden salir mal en el péndulo. Lo que se mide ahí es cuánto y dónde. Lo que está abierto es Hopper y Walker2d, y los rivales simples.

La sección 54 dice que el AOS con estado simple (segunda versión) mantiene el tamaño de la red en 91 de las cien, sin robot y con 150 000 evaluaciones. Con las 75 000 de aquí y el tamaño de red de cada robot, también sin robot, son 77 en el péndulo, 95 en Hopper y 84 en Walker2d. Nada de eso dice cuánto rinden.

**Pregunta.** ¿Cuánto rinde, en promedio, una de estas cien configuraciones de NEAT, sola y con cada AOS encima, siempre con las mismas constantes? Y de las cien corridas, ¿cuántas fracasan?

*Qué se había leído al escribirla:* en el péndulo, las secciones 35.2, 36 y 39.1 y el piloto; en Hopper, la 34.3; y la 54.1. De esta prueba, nada.

**Diseño** (`analysis/conf_robot.py`, `data/prediccion/conf_azar.csv`). Las cien, tal como salieron: población de 10 a 150, 1 a 10 especies, cruce de 0 a 0.9, las dos reglas de empate, red inicial completa (46) o con 50, 25 o 10 % de las conexiones (54), los once operadores (66) o sin los que borran (34), y su mezcla. De la tabla no se usan ni el robot ni el porcentaje de empates, que eran para la prueba sin robot. Media corrida, 75 000 evaluaciones: 500 generaciones con 150 redes y 7500 con 10. Una corrida por configuración, cada una con su semilla (1601–1700), la misma en todos los brazos. Controlador congelado, examen de 100 episodios nuevos, binario R13, todo en mullo.

| brazo | qué cambia de la configuración sorteada | péndulo | Hopper y Walker2d |
|---|---|---|---|
| la configuración sola | nada | sí | sí |
| repartir parejo | la mezcla se reemplaza por partes iguales entre los operadores que hay | sí | sí |
| no tocar la estructura | la misma mezcla, sin los operadores que agregan, borran o apagan | sí | |
| red completa y sin tocarla | la red parte con todas las conexiones, y la misma mezcla sin esos operadores. *Es el rival más simple:* nuestro método también lleva la red a ese tamaño, aunque la configuración la haya pedido rala | sí | sí |
| la mezcla de Optuna | la afinada para ese robot, con 20 redes, la red completa y los once operadores. Sólo en las 66 configuraciones que los tienen todos | sí | |
| AOS sin estado (AP) | se le pone encima | sí | sí |
| regla de Kennedy y Giraud-Carrier (1999) | se le pone encima. Es el rival publicado más serio según 54.1 | sí | |
| AOS con estado simple | se le pone encima, en la versión que elija el piloto | sí | sí |

*Diferencias que hay que saber.* La opción que evita operadores imposibles (`--op-mask`) va en el AOS con estado simple y en la regla de Kennedy, que no corren sin ella, y no en los demás. Ponérsela al AOS sin estado no lo mejoró (H5), pero eso se probó sólo con 20 redes, la red completa y los once operadores. Esos dos métodos piden siempre el tamaño de la red completa, también en las 54 ralas; los demás no tienen ese dato.

*Hopper y Walker2d corren salga lo que salga en el péndulo.* Si el 6 de enero no están completos, no se leen, y se dice.

**Lectura** (`analysis/conf_robot.py leer`). Robot por robot, una sola vez y con todas sus corridas. La unidad es la configuración, pareada, con t de Student. Fracasa la corrida que queda bajo la mitad del nivel sano, como en toda la tesis.

1. *Principal A:* AOS con estado simple menos la configuración sola, promedio de las cien, intervalo de 97.5 %. Sobre 0: «en las cien configuraciones sorteadas, ponerle encima el AOS con estado simple, siempre con las mismas constantes, sube el promedio de a a b».
2. *Principal B:* AOS con estado simple menos AOS sin estado, igual: «en promedio rinde más el AOS con estado simple» o «el AOS sin estado», con los dos promedios.
   En A y en B sigue la frase de los fracasos, con 95 %: «fracasan menos», «fracasan más» o «en fracasos no se puede decir». Y se dice cuánto de la diferencia ponen las 27 configuraciones con la red completa y los once operadores, y cuánto las otras 73. *«Protege más» se escribe sólo si rinde más y además fracasan menos.* «En los tres robots», sólo si pasa en los tres.
3. *Contra lo más simple,* con 98.75 %: repartir parejo, no tocar la estructura (péndulo), y partir con la red completa y no tocarla.
4. *Contra lo publicado, la regla de Kennedy* (péndulo). De 54.1 sale una predicción concreta: gana el AOS con estado simple donde no hay operadores que borren (34 configuraciones) y empatan donde sí los hay (66). Decide la primera parte, con 98.75 %. La segunda y el promedio de las cien se informan con 95 %.
5. *¿Y el AOS sin estado?* AOS sin estado menos la configuración sola, con 95 %.
6. *Contra la mezcla de Optuna* (péndulo), en las 66 con los once operadores, con 95 %.
7. *¿Dónde?* Exploratorio: red inicial completa o rala, con o sin operadores que borren, y pocas redes con muchas generaciones (10 a 30) o al revés (50 a 150). Población y generaciones van siempre juntas, así que no se puede decir cuál importa. Son 12 intervalos de 95 %: aunque nada cambie nada, en la mitad de las lecturas alguno queda fuera de 0. De ahí no sale ninguna frase.
8. *Predicción sin robot contra lo medido,* por brazo. Como descripción.

En 3 a 6 primero se mira si el intervalo cabe entero en ±0.10 del nivel sano: «en la práctica da lo mismo». Si además queda entero a un lado de 0, se escriben las dos cosas. Si no decide se escribe «no se puede decir: entre a y b». Antes de que el piloto elija la versión no se escribe ninguna frase.

*Cuánto ve.* Con cien configuraciones se ven, 80 de cada 100 veces, diferencias de unos 3 a 5 s en el péndulo y de unos 15 fracasos de cada cien. «En la práctica da lo mismo» casi no puede salir. No se escribe «cuánto pesa la configuración»: con una corrida por configuración no se separa del azar de la semilla.

**Qué se hace con esto.** No cambia el orden de los titulares de la sección 51.

- *Si sale el titular 1* («un método que no se hunde»), al lado van siempre tres números del péndulo: en cuántas de las cien fracasan la configuración sola, el AOS sin estado y el AOS con estado simple. Si pasa la principal B se escribe «también rinde más en cien configuraciones sorteadas». Si el AOS con estado simple fracasa en 10 o más, el corte de la sección 35.1, de las sorteadas no se dice «no se hunde», sino «fracasa en N, contra M del AOS sin estado». Si la B no pasa, el titular lleva «en las dos configuraciones que elegimos; en cien sorteadas no se vio», con el intervalo. Si sale en contra, se dice que ahí rinde más el AOS sin estado.
- *Los rivales simples van en la misma frase* si no quedan debajo del AOS con estado simple: la regla de Kennedy, no tocar la estructura, y partir con la red completa y no tocarla. Si este último queda igual o arriba en un robot, ahí se escribe: «basta con partir con la red completa y no tocar su estructura; el AOS con estado simple llega a lo mismo sin que haya que saberlo».
- *La pregunta de la sección 51,* si hay alguna configuración en que un AOS sea útil en Hopper o Walker2d, la contesta también esta prueba. Es la cuarta y última de la regla 5 del cuaderno: *ocupa el lugar de la sección 43.1 y del quinto brazo de Hopper,* que salen sin haber partido y sin haber leído de qué dependían. Con la regla 5: «sí, en el promedio de cien configuraciones sorteadas» si el AOS con estado simple da 10 % o más que repartir parejo y el intervalo de 98.75 % queda entero sobre 0. Si sale mal, va en la lista de lo que se probó.

*Por qué cede su lugar la 43.1.* Cuesta lo mismo (unas 9000 horas-hebra), pregunta por una sola configuración, y dependía de una prueba que recién se lee el 25. Ésta mira cien.

**Predicciones.** Salen de la cuenta sin robot, corregida con lo que dieron las cien mezclas ya leídas (cuaderno, 23 dic, 17:30: en el péndulo acierta, en Hopper exagera el daño al doble; Walker2d lleva la corrección de Hopper). El AOS sin estado no se puede calcular así: va a mano, desde 35.2 y 39.1. Promedio y, entre paréntesis, cuántas fracasan de cada cien.

| | sola | parejo | sin tocar | completa y sin tocarla | Optuna (66) | AOS sin estado | Kennedy | AOS con estado simple |
|---|---|---|---|---|---|---|---|---|
| Péndulo, s | 19 (50) | 16 (57) | 21 (40) | 33 (3) | 30 (10) | 17 (50) | 28 (18) | 30 (12) |
| Hopper, m | 11.4 (7) | 11.6 (6) | | 13.5 (1) | | 10.5 (12) | | 13.3 (1) |
| Walker2d, m | 9.6 (8) | 9.8 (7) | | 10.9 (3) | | 8.7 (15) | | 10.7 (3) |

*Lo que se espera leer.* Principal A sobre 0: péndulo 0.99, Hopper 0.85, Walker2d 0.6. Principal B sobre 0: 0.97, 0.85 y 0.75. Contra repartir parejo, con la regla 5: Hopper 0.7, Walker2d 0.4. *Contra partir con la red completa y no tocarla:* que el AOS con estado simple quede arriba, 0.02 en el péndulo y 0.1 en los otros dos; que quede abajo, 0.25, 0.1 y 0.1. Contra la regla de Kennedy donde no se puede borrar, arriba 0.85. Contra la mezcla de Optuna, arriba 0.02.

**Qué no se va a afirmar.** Que estas cien sean como se usa NEAT de verdad: los rangos los pusimos nosotros, y cuántas fracasan depende de ellos. Tampoco que esto reemplace al afinado: la mezcla de Optuna de la tabla se afinó para otra configuración, y nadie afinó las cien.

**Costo.** Péndulo, 720 medias corridas, unas 2500 horas-hebra (cinco horas de mullo). Hopper y Walker2d, 500 cada uno, unas 8500 (quince horas).

## 56. AOS con estado con los algoritmos clásicos de aprendizaje por refuerzo (escrita el 23 dic 2026, 22:50, con 0 corridas)

**Por qué.** Pedido del autor (23 dic, 22:32): dejar los árboles, la variante MW y el controlador, y probar los algoritmos clásicos con estado: Q-learning tabular, SARSA y PPO. El Q-learning se había descartado sin una prueba justa: el de noviembre acumulaba empujones a la mezcla y el del 23 de diciembre aprendió de corridas con mezcla fija, donde ninguna decisión cambia a mitad de camino.

**Qué premio, y por qué no el de AP** (sin corridas nuevas; `logs/trabajo/rl/premios_extrae.py` y `premios_lee.py`, 800 corridas de las cien mezclas). Se calcularon 23 premios por hijo (corregido a las 23:12: decía 25, contando dos medidas de tamaño que no son premios): mejorar al padre, cuánto, rango en la generación, saltos extremos, ser récord, tener hijos, tener descendencia viva 5, 25, 100 y 400 generaciones después, estar en la línea del campeón. *Todos ordenan los once operadores casi igual en los tres robots* (correlación de rangos entre robots de 0.75 a 1.00), y ninguno orienta en los tres: medido en la mitad de las mezclas y probado en la otra mitad, el mejor de cada robot llega a +0.25 en el péndulo, +0.06 en Hopper y −0.18 en Walker2d. Un premio por hijo compara hermanos, y lo que hace mala a una mezcla le llega por igual a toda la población. *Entonces el premio tiene que ser el avance del robot,* y la decisión tiene que cambiar lo que recibe toda la población. *Lo único que se mide en el hijo y tiene el mismo signo en los tres robots es cuántas neuronas agrega:* −0.23 en el péndulo, −0.31 en Hopper y −0.25 en Walker2d, o sea que las mezclas que más agregan rinden menos. No es un premio de rendimiento, y por eso va aparte: es lo que prueba la sección 52, el tamaño dentro del premio de AP.

*¿Hay algo que aprender mirando el estado?* Sí, en los tres robots (`estado_avance.py`; 800 corridas, tramos de 75 generaciones). Con menos de 0.4 veces las conexiones iniciales el robot avanza menos que el promedio: −18.7 ± 0.8 s, −7.2 ± 0.8 m y −6.2 ± 1.0 m si ese ritmo durara media corrida; entre 0.75 y 1.5 veces, +20.7 ± 2.7, +2.7 ± 0.5 y +0.6 ± 0.4. *Pero un tramo es muy ruidoso:* el avance varía 3.3 s, 0.9 m y 0.7 m de un tramo a otro. Por eso no se puede aprender dentro de una sola corrida, que tiene 50 tramos, y hay que entrenar en muchas.

**El problema, igual en los tres robots y para los tres algoritmos.**

- *Episodio:* una corrida de NEAT con recursos limitados hasta la generación 3750, desde una mezcla al azar que no está entre las cien (`data/rates/azar_rl.txt`).
- *Decisión:* cada 75 generaciones se elige un operador. Hasta la decisión siguiente recibe la mitad de los hijos y los otros diez, 5 % cada uno.
- *Estado:* cuántas neuronas tiene la red (hasta 1.25 veces las iniciales, hasta 3, más) y cuántas conexiones (menos de 0.4 veces, hasta 1.5, más). Son 9 casillas. Los cortes se eligieron con las corridas viejas (`cortes.py`).
- *Premio:* cuánto subió en ese tramo el mejor de la generación (promedio de sus últimas 50 generaciones), menos lo que subieron en promedio, en ese mismo tramo, las corridas de la tanda 0. No usa evaluaciones extra.
- *Descuento:* 0.95 por tramo.

**Algoritmos.** *Q-learning tabular* (Watkins, 1989), que repasa todas las experiencias guardadas. *SARSA tabular,* que aprende sólo de lo que hace su propia política. *PPO* (Schulman, 2017), con una red chica y más estado: además del tamaño, en qué nivel va el robot, si viene avanzando, la fracción de neuronas calladas y las especies. *Gemelo sin estado:* el mismo Q-learning con una sola casilla; dice cuánto se debe a mirar el estado y cuánto a cambiar el premio.

**Entrenamiento, por robot.** Tanda 0: 100 episodios con decisiones al azar, compartida por todos (semillas 2001–2100). Después cada algoritmo sigue por su cuenta: Q-learning, SARSA y el gemelo, cuatro tandas de 40, con decisión al azar en 30, 20, 10 y 10 de cada 100 (semillas 2101–2260, 2301–2460 y 2501–2660); PPO, seis tandas de 40 (2701–2940). La política final es la de la última tabla, sin decisiones al azar. No se elige entre tandas.

**Prueba.** Las 10 peores mezclas de cada robot, que no se usaron para entrenar, con las semillas de la sección 35, 5 por mezcla, corridas enteras (7500 generaciones). Así queda pareado con lo que ahí ya se corre: la mezcla mala, repartir parejo, el AOS sin estado (AP) y las referencias de Optuna y de NEAT con las tasas estándar.

*Regla, escrita antes de leer.* El AOS con estado de la tesis pasa a ser el Q-learning tabular; SARSA y PPO van al lado y no se elige el mejor de los tres después de ver la prueba. Por robot, media de 50 corridas con el intervalo de la sección 35 (remuestreo por mezcla y semilla):

1. *¿Rescata?* Q-learning sobre la mezcla mala, intervalo de 95 % entero sobre 1.
2. *¿Hace algo que el AOS sin estado no hace?* Q-learning sobre AP, ídem. Se dice «sirve donde el AOS sin estado no» sólo en los robots en que pasa.
3. *¿Vale la pena frente a repartir parejo?* Q-learning sobre la uniforme, ídem.
4. *¿Es por el estado?* Q-learning sobre su gemelo, ídem. Si no pasa, se escribe que lo que hacía falta era cambiar el premio, y no el estado.
5. *Frase fuerte,* «un solo método que rescata las peores mezclas en los tres robots»: necesita el punto 1 en los tres, y que en ninguno quede bajo la uniforme ni bajo AP con el intervalo entero.

**Lo que hay que decir al lado.** Entrena con 260 medias corridas por robot, o sea más que el afinado de Optuna (90). La política es por robot, igual que la mezcla de Optuna.

**Contraste: los mismos algoritmos sin entrenar antes.** Q-learning y SARSA que aprenden dentro de la corrida, hijo por hijo, con el premio de siempre (el rango de la mejora sobre el padre). Antes lo hicieron así Chen y otros (2005), con SARSA, y Buzdalova y otros (2014), con Q-learning. (*Cita corregida el 24 dic:* decía Pettinger y Everson, 2002, pero ellos entrenan antes y dejan la tabla fija.) Se corre en las mismas 10 peores. *Predicción:* en el péndulo se parece a AP y en Hopper y Walker2d no lo supera, porque usa el mismo premio.

**Predicciones.** Q-learning entrenado: rescata en los tres (0.95, 0.9, 0.8); supera a AP en Hopper 0.6, en Walker2d 0.65, en el péndulo 0.15; supera a la uniforme en el péndulo 0.95, en Hopper 0.3, en Walker2d 0.15; supera a su gemelo en el péndulo 0.8, en Hopper 0.45, en Walker2d 0.35.

**Costo.** Tanda 0, unas 2100 horas-hebra. Cada algoritmo tabular, unas 3300; PPO, unas 5000. Cada brazo de la prueba, unas 2000.

**Precisiones (23 dic, 23:04; 8 episodios de la tanda 0 del péndulo terminados, ninguno leído).** Los números de cada algoritmo salen de un NEAT de juguete, no de los robots: `python3 analysis/rl_aos.py prueba` y `rl_ppo.py prueba`. En el juguete las decisiones al azar llegan a 3.7, el Q-learning entrenado a 8.5 y PPO a 7.2.

- *Q-learning, SARSA y gemelo* (`analysis/rl_aos.py`): la tabla parte en cero, con un peso equivalente a 10 visitas, y repasa todas las experiencias hasta que deja de cambiar. SARSA usa la acción que de verdad vino después, y lo de cada tanda pesa la mitad que lo de la siguiente.
- *PPO* (`analysis/rl_ppo.py`): una capa de 16 unidades, recorte 0.2, 10 pasadas por tanda, paso 0.01, entropía 0.001, ventaja generalizada con 0.95 y descuento 0.95. Su primer lote es la tanda 0, que es su propia política inicial. El nivel y el avance que mira salen de los 40 episodios reservados que se corren en cada decisión: 0.7 % más de evaluaciones, que se declaran.
- *Q-learning que aprende dentro de la corrida* (brazo `ql`, archivos `P10ql_<robot>.txt`): tasa 0.1, descuento 0.9, al azar 10 de cada 100; premio = rango de la mejora del hijo, menos 0.5; estado siguiente = el tamaño con que nació el hijo. No usa la mezcla de partida.
- *Error corregido a las 23:09, antes de aprender nada:* los programas leían la columna `Tm` de `politica.csv`, que es la razón entre el promedio y el mejor de la generación, y no `Tb`, que es el mejor de la generación en segundos o metros. El premio definido arriba es con `Tb`. Ninguna tanda se había lanzado con la columna equivocada.
- *Binario R14:* igual que R13 bit a bit en todo lo anterior; agrega `--selector q` y `sarsa`, y el tamaño en duplicaciones para PPO. Comprobado en mullo (`results/motor_rapido/valida_R14_*.log`).
- *Cómo se calcula cada razón (23 dic, 23:40; 0 corridas de la prueba final).* Los brazos comparten semillas, así que la razón es el promedio de los 10 logaritmos, uno por mezcla, con su intervalo de t de Student: lo mismo que decide en la sección 35. El remuestreo por mezcla y semilla queda para los niveles en segundos y metros. Cada punto se lee cuando sus dos brazos tienen las 50 corridas; el cuadro de la sección 57, cuando están los cuatro. Programa: `analysis/rl_prueba.py`, probado con datos inventados (`ensayo`): recupera los efectos puestos y no lee brazos a medias.

## 57. ¿Qué le falta al AOS: otra señal o mirar el estado? (escrita el 23 dic 2026, 23:17, con 0 corridas de los brazos nuevos)

**Por qué.** El autor (23 dic, 22:32): el AOS sin estado hace lo mismo en los tres robots, no recibe una señal que le sirva al robot; si la recibiera, ayudaría en las peores mezclas de los tres. Hay dos cosas que se le pueden cambiar, *la señal* (el premio) y *lo que mira* (el estado), y hasta ahora siempre se cambiaron juntas. Aquí van por separado, en las 10 peores mezclas de cada robot, con las mismas semillas de la sección 35 y en la misma máquina.

| | no mira el estado | mira el estado (neuronas y conexiones) |
|---|---|---|
| **señal de siempre:** cuánto mejora el hijo sobre el padre; aprende dentro de la corrida | AP, el AOS sin estado de la tesis (`ap`) | Q-learning dentro de la corrida (`ql`) |
| **otra señal:** cuánto avanza el robot; se entrena antes en otras corridas del mismo robot | gemelo sin estado (`rlgemelo`) | Q-learning tabular, el AOS con estado de la tesis (`rlq`) |

*Y el cambio más simple que se le puede hacer a AP:* dejar su premio y agregarle el tamaño de la red (sección 52), con peso 10 y 100 (`premio10` y `premio100`, `data/ciclo/P10premio_<robot>.txt`). Es lo único medido en el hijo que apunta para el mismo lado en los tres robots (sección 56).

**Lectura, escrita antes.** Por robot, 10 mezclas de 5 semillas; la unidad es la mezcla y se prueba el promedio de los 10 logaritmos, como en la sección 35. Intervalo de 95 %, salvo que se diga otro. Se lee cada robot sólo cuando tiene todos sus brazos.

1. *¿Cuánto aporta la señal?* Mitad de (gemelo − AP) más (Q-learning entrenado − Q-learning dentro de la corrida), en logaritmos.
2. *¿Cuánto aporta mirar el estado?* Mitad de (Q-learning dentro de la corrida − AP) más (Q-learning entrenado − gemelo).
3. *¿Hacen falta las dos cosas juntas?* (Q-learning entrenado − gemelo) menos (Q-learning dentro de la corrida − AP). Sobre 0: mirar el estado sirve sólo si la señal es la correcta.
4. *¿Basta con agregarle el tamaño al premio?* `premio10` y `premio100` sobre la mezcla mala, sobre AP y sobre la uniforme, con intervalo de 97.5 % porque son dos brazos. «Basta con agregarle el tamaño al premio para que el AOS sin estado rescate las peores mezclas» se dice si un mismo peso queda entero sobre la mezcla mala en los tres robots y en ninguno queda entero bajo la uniforme.

Lo que se escribe en la tesis: «al AOS le faltaba una señal del robot», si en Hopper y en Walker2d el punto 1 queda entero sobre 0; «al AOS le faltaba mirar el estado», si pasa el punto 2; las dos cosas, si pasan los dos. Si no pasa ninguno, se escribe que ni la señal ni el estado mejoran al AOS sin estado en esos dos robots, con el tope del intervalo.

**Predicciones.** La señal aporta: Hopper 0.55, Walker2d 0.6, péndulo 0.1 (ahí AP ya llega a Optuna). El estado aporta: péndulo 0.3, Hopper 0.3, Walker2d 0.25. `premio10` rescata: 0.95, 0.85 y 0.75; supera a AP: 0.05, 0.25 y 0.4.

**Costo.** `premio10` y `premio100`, unas 4000 horas-hebra. Los demás brazos ya estaban en la sección 56.

**Lo que se retira de la cola por decisión del autor** (sin leer; los archivos quedan en `logs/cola/retiradas/` y se pueden reponer). Todo lo que servía para elegir o defender el controlador del tamaño: secciones 36.2, 39.2, 42, 42.1, 43, 44 (sólo la mitad de mullo), 46, 47, 49, 50, 52 (reemplazada por ésta) y 55, los pilotos y las semillas extra de H6. *Se quedan:* H6b en Hopper (¿conviene otra mezcla según cómo está la red?), el AOS sin estado en las cien mezclas, las mezclas fijas de control y, al final, la sección 40 (redes del tamaño que se pida), que responde si el péndulo aguanta redes más chicas que los otros dos. En Walker2d la comparación de las 10 peores va sin el AOS con estado de árboles.

### 57.1 Resultado en el péndulo (leído el 24 dic 2026, 14:21; 50 de 50 corridas en cada brazo, 0 fallos)

Desde las 10 peores mezclas, corridas enteras:

| brazo | examen | sobre el AOS sin estado (AP) | red al final |
|---|---|---|---|
| seguir con la mezcla mala | 2.8 s | | 102 neuronas, 63 conexiones |
| repartir parejo | 16.5 s [11.6, 21.4] | | 395 y 764 |
| AOS sin estado (AP) | 36.9 s [33.4, 39.4] | | 20 y 37 |
| Q-learning dentro de la corrida, con el premio de AP | 36.9 s [33.4, 39.4] | ×1.00 [0.87, 1.14] | 20 y 34 |
| AP con el tamaño en el premio, peso 10 | 34.1 s [32.1, 35.9] | ×0.93 [0.83, 1.04] (97.5 %) | 22 y 36 |
| AP con el tamaño en el premio, peso 100 | 34.3 s [31.9, 36.0] | ×0.93 [0.84, 1.04] (97.5 %) | 23 y 37 |
| Q-learning entrenado antes, premio del robot | 38.6 s [37.3, 39.8] | ×1.05 [0.98, 1.13] | 22 y 53 |

*Que las filas segunda y tercera de los AOS den lo mismo es casualidad:* 36.873 y 36.874 s; semilla por semilla son distintas (0 iguales de 50).

En el péndulo todos protegen y ninguno se distingue del AOS sin estado. Cambiarle el premio no lo mejora, y mirar la red tampoco. *Lectura:* todos terminan en la misma red, unas 20 neuronas y casi todas las conexiones, que es la que este robot necesita (sección 60). Las preguntas de esta sección se deciden en Hopper y Walker2d, donde el AOS sin estado no le gana a repartir parejo; sus corridas están en la cola.

## 58. Varias versiones del AOS con estado, sin que una pase por azar (escrita el 24 dic 2026, 00:19, con 0 corridas de la prueba final de las secciones 56 y 57)

**Por qué.** El autor (23 dic, 23:22) pidió seguir hasta que el AOS con estado lo logre, con los algoritmos clásicos de aprendizaje por refuerzo. Probar versiones en las mismas 10 peores mezclas hasta que una pase engaña: con ocho versiones iguales al AOS sin estado (AP), alguna «lo supera» por azar en Hopper o en Walker2d 24 de cada 100 veces (simulado con la dispersión de las corridas viejas, `logs/trabajo/rl/rev/protocolo/`). Con esta regla son 5, sean cuantas sean las versiones. Para el aprendizaje por refuerzo reemplaza la prohibición de agregar versiones (sección 51) y el tope de la regla 5 del cuaderno.

**Qué es lograrlo.** Una misma receta en los tres robots que, desde las 10 peores mezclas:

1. *protege:* rinde más que la mezcla mala en los tres (donde se cumpla la puerta de la sección 35);
2. *hace algo que AP no hace:* rinde más que AP en Hopper, en Walker2d o en los dos, y se dice en cuál;
3. *no se hunde:* en ningún robot queda entero bajo AP ni bajo repartir parejo (95 %).

El 1 y el 2 piden el intervalo de 97.5 % (t de los 10 logaritmos).

**Se elige en el taller, nunca en las 10 peores.** El taller son las 15 mezclas de `azar100_<robot>_peores25.txt` que no quedaron entre las 10, con 2 semillas nuevas cada una (3001 a 3030, las mismas para todas las versiones), media corrida y sin decisiones al azar. En cada robot se toma el promedio de los 30 exámenes como fracción de su nivel de referencia (36.4 s, 12.6 m y 10.8 m); la nota de una versión es la del peor de los tres robots. Gana la nota más alta; si dos quedan a menos de 0.03, la que aprende menos números. Entran Q-learning, SARSA, PPO y toda versión nueva (`analysis/rl_aos.py`, función `taller`).

**Cuántas.** No hay tope de versiones sino de fecha: el 2 de enero a las 18:00. Se cuentan y se informan todas, aunque se corten. (*Agregado el 24 dic, 17:50:* también `aprendeq`, del 23 de diciembre, que aprendía dentro de la corrida con un premio por el tamaño de la red; sección 62, «Antecedente».) Antes de partir se anota qué cambia y por qué, igual en los tres robots. Una versión nueva puede aprender de los episodios que ya corrieron.

**Se confirma una sola vez.** La primera versión del Q-learning se prueba en las 10 peores como dice la sección 56. La que se escribe en la tesis, sea la primera o la ganadora del taller, se confirma con 10 semillas nuevas por mezcla (las 6 a 15 de cada una, sección 35), junto a AP y a repartir parejo; la mezcla mala, con las 5 que ya tiene. Corre salga lo que salga en el taller y se lee sólo con esas corridas. «Por mirar el estado» pide superar también a su gemelo, corrido igual. *SARSA y PPO corren también en las 10 peores, como ya decía la sección 56, porque el autor quiere verlos al lado:* son descriptivos, no sirven para elegir ni para decir que se logró.

**Cuándo se para.** Cuando una lo logra en la confirmación, o en la fecha tope: esa noche parte la confirmación de la ganadora. Después no hay más versiones con estas 10 mezclas: seguir pide otras 10 mezclas malas, semillas nuevas y decir que es una segunda ronda.

**Qué se escribe.** Siempre, la tabla de todas las versiones: qué cambió, su nota en cada robot y las corridas previas sumadas.

- *Se logra:* «un solo método que protege en los tres robots y en X rinde más que el AOS sin estado»; si en X no supera a repartir parejo, «ahí repartir parejo hace lo mismo».
- *No se logra:* «con N versiones de tres algoritmos clásicos y M medias corridas previas por robot, el AOS con estado no superó al AOS sin estado en Hopper ni en Walker2d; si hay ventaja, es menor que b %» (tope del intervalo de la confirmación). Si falló otro punto, se nombra cuál.

**Con qué se alcanza a ver.** Con 10 semillas por mezcla, una mejora de 20 % sobre AP se ve en 95, 73 y 90 de cada 100 ensayos (péndulo, Hopper y Walker2d); una de 10 % casi nunca se separa en Hopper. En el péndulo AP ya rinde lo que Optuna, así que ahí sólo se pide no hundirse.

### 58.1 Precisiones a las secciones 56 y 57 (misma hora, 0 corridas de la prueba final)

1. *Nivel.* Los intervalos de 95 % de la sección 56 se informan igual, pero «sirve donde el AOS sin estado no» pide 97.5 %. «Supera a repartir parejo» con 5 semillas pide 99 %, lo mismo que se le pide a AP en la sección 35.
2. *Puerta y palabra.* Vale la puerta de la sección 35 (la mezcla mala rinde a lo más 0.80 de repartir parejo) y se dice «protege», no «rescata»: la política cambia la mezcla mala por otra en la generación 75 de 7500, así que mide empezar casi de nuevo.
3. *El gemelo ya entrenado es una mezcla fija:* siempre el mismo operador con la mitad de los hijos, elegido entre once con 260 medias corridas. Si Q-learning no lo supera se escribe «basta con una mezcla fija elegida para ese robot», y no que bastaba con cambiar el premio (corrige el punto 4 de la sección 56).
4. *En el cuadro de la sección 57 deciden las comparaciones de a dos:* la señal, gemelo contra AP; el estado, Q-learning contra su gemelo. Los promedios del cuadro y el punto 3 se informan con su intervalo y no deciden: el Q-learning que aprende dentro de la corrida difiere de AP en más cosas que el estado.
5. *«Al AOS le faltaba una señal del robot»* pide que, en Hopper y en Walker2d, el gemelo supere también a repartir parejo. Si sólo supera a AP: «ahí el premio de AP perjudica; repartir parejo, sin mirar nada, hace lo mismo».

### 58.2 Segunda versión: Q-learning de 10 pasos (escrita el 24 dic 2026, 01:05, con 0 corridas de la prueba final y 0 del taller)

**Qué salió de la primera.** En el péndulo, su primera tanda (40 episodios, 30 % de decisiones al azar) rinde 17.8 ± 2.1 s contra 15.8 ± 1.3 de decidir todo al azar, y 33 de las 40 redes terminan en el tope de neuronas. Su gemelo sin estado, que eligió «agregar neurona» siempre, rinde 5.0 ± 0.7 (32 de 40 episodios). Se detuvo ahí en los tres robots (00:59) y queda como versión 1 de la tabla de la sección 58.

**Por qué.** Premiaba lo que sube el robot en el mismo tramo de la decisión. Con las 100 corridas al azar del péndulo se puede medir qué queda *h* tramos después de usar un operador un solo tramo (`analysis/rl_pasos.py efecto idp`, `results/rl_efecto.csv`; segundos, error 0.2 a 0.4):

| operador | 1 tramo | 2 | 5 | 10 |
|---|---|---|---|---|
| agregar neurona | +0.8 | +0.2 | +0.6 | +0.7 |
| agregar conexión | +0.7 | +1.1 | +1.0 | +1.4 |
| borrar neurona | −0.9 | −0.8 | −0.5 | −0.1 |
| borrar conexión | −0.9 | −0.9 | −1.2 | −1.2 |

«Agregar neurona» gana en el momento y casi todo se pierde en el tramo siguiente. Eligiendo con una mitad de esas corridas y midiendo en la otra, mirar un tramo deja +0.6 s por decisión y mirar de 2 a 20 deja entre +1.1 y +1.3: el plazo exacto da lo mismo mientras no sea uno.

**Qué cambia, igual en los tres robots** (`analysis/rl_pasos.py`; se llama `qn`):

1. *Premio:* lo que sube el robot en los 10 tramos siguientes (descuento 0.95), menos lo que se espera por el nivel que ya tenía. Diez es el plazo que ya usaba la predicción registrada (`analysis/rl_brujula.py`), no se eligió mirando qué rinde más.
2. *Comparación (corregido el 24 dic, 11:52, con 0 corridas de la prueba final y del taller leídas):* a cada decisión se le resta lo que avanzaban las corridas al azar (tanda 0) desde ese mismo nivel y en ese mismo tramo. La primera redacción comparaba cada decisión sólo con las de su tanda; con eso una tabla no puede enterarse de que ella misma termina mal, y en el NEAT de juguete no ganaba nada con sus propias tandas. Con la corrección, en 8 entrenamientos de juguete: 9.5 contra 8.5 de la primera versión (el gemelo sin estado, 10.0: en ese juguete mirar la red no hace falta).
3. *Punto de partida:* cada casilla empieza en lo aprendido sin mirar la red (peso de 200 decisiones) y se aparta si sus datos lo piden. Antes empezaba en cero y ganaba lo poco probado.
4. *Casillas:* los cortes de conexiones pasan de 0.4 y 1.5 a 0.5 y 0.9 veces las iniciales, que es donde el robot empieza a perder en las cien mezclas; el de 1.5 no separaba nada.

No cambian el estado, las 11 acciones ni el gasto: 260 medias corridas por robot. En el péndulo la tanda 1 la gastó la primera versión y no se usa: quedan 220 (100 al azar y las tandas 2 a 4). La tanda 2 del péndulo se decidió con la tabla de la primera redacción; se usa igual, porque Q-learning aprende de decisiones tomadas por otra tabla.

**Va a las 10 peores en lugar de la primera** (sección 56, semillas 1 a 5 de cada mezcla); lo demás de la sección 58 sigue igual, incluida la confirmación con semillas nuevas. Si en un robot la tabla final pide el mismo operador en las casillas que se visitan, su gemelo es la misma política: no se corre y se escribe que ahí no hizo falta mirar la red.

**Qué se espera.** En el péndulo la tabla pide «agregar conexión» en todas las casillas y las cinco mezclas al azar más parecidas a eso dan 36.7 ± 3.5 s: un empate con AP (36.9) y con Optuna (36.0), no una ventaja.

*Adelanto:* las tandas 2 a 4 terminan de madrugada. Mientras tanto se corren la prueba final y el taller del péndulo con lo que la tabla pide hoy (agregar conexión en las nueve casillas). Esas corridas no se leen hasta que termine el entrenamiento y valen sólo si la tabla final pide lo mismo en todas las casillas, porque entonces son las mismas corridas; si no, se descartan y se corre la tabla final. Vale igual para los otros robots.

*PPO:* en el taller y en la prueba final toma la acción más probable y no sortea (la sección 58 pide decidir sin azar y el programa sorteaba).

### 58.3 Lectura del Q-learning de 10 pasos en el péndulo (24 dic 2026, 13:24; 50 de 50 corridas de la prueba y 30 de 30 del taller, 0 fallos)

**El adelanto vale:** la tabla final, con 220 episodios, pide «agregar conexión» en las nueve casillas, lo mismo que pedía el adelanto. Tandas: 15.8 ± 1.3 s decidiendo al azar (59 de cada 100 fracasan), 33.6 ± 1.4, 33.4 ± 1.0 y 37.0 ± 0.9.

Desde las 10 peores mezclas, corridas enteras, 5 semillas por mezcla:

| brazo | segundos en pie | bajo la mitad de Optuna |
|---|---|---|
| seguir con la mezcla mala | 2.8 [2.5, 3.3] | 50 de 50 |
| repartir parejo | 16.5 [11.6, 21.4] | 28 de 50 |
| NEAT con las tasas estándar | 25.4 | 10 de 40 |
| Optuna | 36.0 | 0 de 40 |
| AOS sin estado (AP) | 36.9 [33.4, 39.4] | 2 de 50 |
| AOS con estado (Q-learning tabular) | 38.6 [37.3, 39.8] | 0 de 50 |

Con la regla de las secciones 56 y 58.1:

1. *¿Protege?* Sí: ×13.8 [12.0, 15.9] sobre la mezcla mala, arriba en las 10 mezclas.
2. *¿Hace algo que el AOS sin estado no hace?* No se distinguen: ×1.05 [0.98, 1.13]. Era lo esperado, porque ahí AP ya rinde lo que Optuna.
3. *¿Más que repartir parejo?* Sí, también con 99 %: ×2.60 [1.83, 3.69] (95 %).
4. *¿Es por mirar la red?* No: la tabla pide lo mismo en todas las casillas, así que es una mezcla fija elegida para este robot. Su gemelo sería la misma política y no se corre.

*Taller* (sección 58): 36.7 ± 1.1 s en las otras 15 mezclas malas, 1.01 veces el nivel de referencia. *Los brazos `ql`, `premio10` y `premio100` del péndulo no se han leído:* esperan a que `ql` termine (sección 57).

*Descriptivo, sin regla previa:* AP llega ahí borrando neuronas (termina con 20 neuronas y 37 conexiones) y el Q-learning, agregando conexiones (22 y 53). Las dos corridas en que AP fracasa (m056, semilla 1031, y m097, semilla 1062) terminan con 530 neuronas: ahí no alcanzó a frenar el crecimiento. Son dos casos, no se saca nada más.

### 58.4 Hopper: la tabla final, anotada antes de abrir su prueba (24 dic 2026, 23:29, con 0 de 50 corridas de la prueba terminadas)

*Entrenamiento* (medias corridas, metros en 100 episodios nuevos): 11.1 ± 0.4 decidiendo al azar; 13.1 ± 0.4, 11.6 ± 0.6, 11.7 ± 0.6 y 13.8 ± 0.4 en las cuatro tandas aprendidas. A media corrida repartir parejo da 12.6 ± 0.6 y Optuna 11.5 (34.3). Es entrenamiento, no una prueba: las tandas suben y bajan más que su error, y 260 episodios es todo lo que hay.

*La tabla final,* con 260 episodios: `data/politica/rl/qn_hopper.txt`, md5 `39c91d0d0c0f4c75ad6041e33052dbf1`. Pide borrar neurona en siete casillas y cambiar el signo de una conexión en las dos de «más de 0.9 veces las conexiones» con hasta 3 veces las neuronas (decía «de una neurona»; corregido el 25 dic, 23:21: el operador `flip_polarity` cambia el de una conexión). En las tres primeras tandas pedía cambiar el signo casi en todas; borrar neurona entró en la cuarta, en la casilla más visitada, y ahí saltó de 11.7 a 13.8. *En el péndulo la tabla pide otra cosa,* agregar conexión en las nueve (58.3). El AOS sin estado (AP), en cambio, ordena los operadores casi igual en los tres robots (57 y 60). Es descriptivo: falta la de Walker2d.

*Qué son esas casillas en la práctica.* La red de Hopper parte sin neuronas ocultas y con la máscara (`--op-mask`) borrar neurona sólo se sortea cuando hay alguna. O sea, la tabla dice «que no queden neuronas ocultas, y lo demás casi parejo». Una mezcla fija que borre mucho podría hacer lo mismo; si la prueba sale bien, ese rival se corre antes de escribir que hace falta un estado.

*La prueba,* `P10rlqn_hopper`: 50 corridas enteras desde las 10 peores mezclas, en xi desde las 23:28. Se lee una sola vez, con las 50, con la regla de esta sección. Sus rivales de la sección 35 corrieron en mullo: la semilla es la misma y el procesador no, así que la comparación va por mezcla y se dice al lado.

*Lo que espero* (escrito ahora): 14.3 m, entre 13.0 y 15.3. Protege de la mezcla mala, 0.99. Le gana al AOS sin estado (AP, 12.3 m), 0.6. Le gana a repartir parejo (13.4 m) con 99 %, 0.1. Queda entero bajo alguno de los dos, 0.03.

### 58.5 Lectura del Q-learning tabular en Hopper (25 dic 2026, 16:07; 50 de 50 corridas, 0 fallos)

Corridas enteras desde las 10 peores mezclas, metros en 100 episodios nuevos. Las 50 llevan los parámetros de la regla y la tabla de la 58.4.

| brazo | metros | bajo la mitad de Optuna |
|---|---|---|
| seguir con la mezcla mala | 6.0 [4.3, 7.9] | 29 de 50 |
| repartir parejo | 13.4 [12.0, 14.5] | 2 de 50 |
| AOS sin estado (AP) | 12.3 [11.0, 13.3] | 3 de 50 |
| **AOS con estado (Q-learning tabular)** | **13.3 [12.6, 14.0]** | **0 de 50** |
| mezcla de Optuna | 13.5 | |

1. *Protege:* sí, ×2.42 [1.62, 3.61] sobre la mezcla mala (97.5 %), arriba en 10 de 10.
2. *Contra el AOS sin estado (AP):* ×1.08 [1.00, 1.17] con 95 %; con el 97.5 % que pide la regla, [0.99, 1.18]. No pasa. Se escribe «queda arriba, pero no con la seguridad que pedimos».
3. *Contra repartir parejo:* ×1.00 [0.90, 1.11]. No se puede decir que rinda más ni menos.
4. *Mirar la red:* pidió borrar neurona en 68 de cada 100 decisiones y cambiar el signo en 32, según las conexiones. No se sabe si hizo falta mirarla: faltan su gemelo y una mezcla fija que borre mucho.

*Al lado:* los rivales corrieron en mullo y este brazo en xi (en Hopper, xi / mullo ×0.98 [0.92, 1.04]); el Q-learning usó antes 260 medias corridas de este robot. *Predicción (58.4):* esperaba 14.3 m y dio 13.3, dentro del rango escrito (13.0 a 15.3). La ventaja contra AP no llegó a lo pedido (le daba 0.6). Salida completa: `neat-snn/logs/trabajo/lectura_hopper/salida/`.

### 58.6 Walker2d: la tabla final, anotada antes de abrir su prueba (27 dic 2026, 01:18, con 18 de 50 corridas de la prueba terminadas y ningún examen abierto)

*Entrenamiento* (medias corridas, metros en 100 episodios nuevos): 9.3 ± 0.3 decidiendo al azar; 11.5 ± 0.5, 12.3 ± 0.6, 11.2 ± 0.5 y 10.6 ± 0.6 en las cuatro tandas aprendidas. El nivel sano a media corrida es 10.8. Las tandas aprendidas quedan sobre la de decidir al azar, pero no siguen subiendo de una a otra.

*La tabla final,* con 260 episodios: `data/politica/rl/qn_walker.txt` en xi, md5 `fb814a2b9f73ed8fb2e8331cb8efcdf4`. Pide cambiar el signo de una conexión en las nueve casillas. O sea, en Walker2d, igual que en el péndulo (agregar conexión en las nueve), lo aprendido equivale a una mezcla fija elegida para el robot: el estado no cambia la decisión, su gemelo sin estado es la misma política y no se corre (58.2). Sólo en Hopper la tabla pide operadores distintos según la red.

*La prueba,* `P10rlqn_walker`: 50 corridas enteras desde las 10 peores mezclas, en xi desde el 26 dic, 14:08. Se lee una sola vez, con las 50. Los rivales corrieron en mullo.

*Lo que espero* (escrito ahora): 11.7 m, entre 10.3 y 13.2. Protege de la mezcla mala (8.0 m) con 97.5 %, 0.9. Le gana al AOS sin estado (AP, 10.4 m) con 97.5 %, 0.3. Le gana a repartir parejo (11.7 m) con 99 %, 0.05.

### 58.7 Lectura del Q-learning tabular en Walker2d (27 dic 2026, 13:54; 50 de 50 corridas, 0 fallos)

Corridas enteras desde las 10 peores mezclas, metros en 100 episodios nuevos. Las 50 llevan los parámetros de la regla y la tabla de la 58.6.

| brazo | metros | bajo la mitad de repartir parejo |
|---|---|---|
| seguir con la mezcla mala | 8.0 [6.5, 9.5] | 15 de 50 |
| repartir parejo (es la mezcla que eligió Optuna aquí) | 11.7 [10.4, 13.0] | 3 de 50 |
| AOS sin estado (AP) | 10.4 [9.2, 11.5] | 8 de 50 |
| **AOS con estado (Q-learning tabular)** | **12.8 [11.3, 14.1]** | **4 de 50** |

1. *Protege:* sí, ×1.63 [1.26, 2.12] sobre la mezcla mala (97.5 %), arriba en 10 de 10.
2. *Contra el AOS sin estado (AP):* rinde más, ×1.23 [1.13, 1.34] con 97.5 %, arriba en 10 de 10.
3. *Contra repartir parejo:* ×1.09 [0.95, 1.25]. No se puede decir que rinda más ni menos.
4. *Mirar la red:* no hizo falta; pidió cambiar el signo en todas las decisiones. Es una mezcla fija elegida para este robot (58.2).

*Los tres robots juntos.* Sobre la mezcla mala, con 97.5 %: péndulo ×13.82 [11.71, 16.30], Hopper ×2.42 [1.62, 3.61], Walker2d ×1.63 [1.26, 2.12]. Se puede escribir, como primera lectura, «un solo método que protege de 10 de las peores mezclas en los tres robots». «Se logra» sólo lo dice la confirmación con semillas nuevas.

*Segunda medida, promedio durante la corrida (regla 62.7):* 9.4 m contra 7.8 de AP, ×1.23 [1.06, 1.42] con 97.5 %. Pasa: en Walker2d, con el AOS con estado el robot sube antes. En el péndulo no pasó (62.10) y lo de Hopper se vio sin regla previa. No cuenta para decir que se logró, y no se escribe «aprende más rápido»: su tabla ya viene aprendida.

*Al lado:* el AOS sin estado (AP) también queda sobre la mezcla mala en los tres; la receta es una, pero las tablas son tres, con 260 medias corridas de entrenamiento cada una (en el péndulo la tabla final usa 220) (Optuna usa 90); los rivales corrieron en mullo y este brazo en xi (xi / mullo ×0.99 [0.92, 1.06]). *Predicción (58.6):* esperaba 11.7 m y dio 12.8, dentro del rango escrito; a la ventaja contra AP le daba 0.3 y se cumplió. Salida: `neat-snn/logs/trabajo/espera_25dic/lectores/walker_rlqn/salida/`.

## 59. Rescate a mitad de corrida: ¿el AOS con estado salva una red que ya se dañó? (escrita el 24 dic 2026, 13:42, con 0 corridas de la prueba y 0 del entrenamiento; corregida a las 14:00, antes de leer ningún episodio)

*Qué se corrigió a las 14:00.* Un crítico rehízo el entrenamiento y la prueba con programas propios (`logs/trabajo/rl/rescate/critica/informe.md`) y otro programa repitió la receta en un simulador corregido con las ramas reales (`rescate/corregido/informe.md`). La receta queda igual. Cambian cuatro cosas: la prueba corre siempre, sin la condición «aprendió algo»; el gemelo es el más fuerte que sale de los mismos episodios; se agrega una lectura de los tres robots juntos; y las diferencias que se alcanzan a ver quedan escritas como son, más grandes de lo que decía aquí.

**Por qué.** En las secciones 35 y 56 la política entra en la generación 75 y mide empezar casi de nuevo. Aquí la red ya está dañada: inflada (hasta 26 veces las neuronas) o pelada (casi sin conexiones), y lo que conviene depende de eso. En las ramas de H6, a los 10 tramos, podar menos agregar da +1.9 s y −1.4 s en el péndulo, +0.8 y −6.0 m en Hopper, +1.9 y −5.6 m en Walker2d (inflada y pelada). Es la situación más favorable para un AOS con estado.

**Qué se corre.** Las 60 poblaciones de la generación 3750 que guardó el filtro: las 10 peores mezclas por las semillas 801 a 806. Cada una sigue 3750 generaciones con cada brazo, y todos los brazos de una población usan la misma semilla nueva (7001 a 7096; {sde=} dice de qué población parte). La semilla es nueva porque el examen usa los episodios de su semilla, y los del filtro sirvieron para elegir las 10 mezclas. *Ninguna de estas poblaciones ni sus mezclas se usa para entrenar ni para elegir versiones.* Partir de ellas no favorece a ningún brazo: en la 3750 están igual que corridas nuevas de las mismas mezclas (diferencia de nivel −0.0 s [−0.2, +0.2], +0.7 m [−0.4, +1.7] y −0.3 m [−1.3, +0.7]; `sesgo.py`).

**Cómo se entrena el AOS con estado** (`analysis/rl_rescate.py`; la cuenta, en `analysis/rl_receta.py`). *Q-learning tabular, la misma receta en los tres robots:*

- *Episodio:* una población dañada de la generación 3750 que sigue hasta la 7500, con una decisión cada 75 generaciones, o sea 50. Parte de una de las 60 poblaciones que peor estaban en la 3750 entre las otras 90 mezclas (semillas 801 a 806); ninguna es de las 10 peores. Se eligen por nivel y no por tamaño porque las que sólo tenían la red deformada estaban sanas en Hopper y Walker2d (13.6 y 9.8 m de mediana, contra 3.7 y 4.0 de las poblaciones de la prueba); las elegidas quedan en 2.0 s, 6.8 m y 3.7 m, y las de la prueba, en 1.4, 3.7 y 4.0. Infladas: 31, 29 y 26 de 60 (en la prueba, 25, 38 y 43).
- *Estado:* red inflada (más de 1.25 veces las neuronas iniciales y más de 0.9 veces las conexiones) o no inflada.
- *Acción:* un operador, que recibe 60 de cada 100 hijos; los otros diez, 4 cada uno.
- *Premio:* cuánto sube el robot en los 10 tramos siguientes, menos lo que subían las corridas al azar desde ese nivel y en ese tramo, más lo que la tabla espera desde ahí. Sin descuento. El plazo, el descuento y las zonas quedan fijos: de otras 20 variantes ninguna le gana en los dos simuladores.
- *Se explora por corrida y no por decisión.* En la tanda 0 (100 corridas) cada una lleva una tabla sorteada, un operador por zona, y no la suelta; en cada zona los 11 operadores salen el mismo número de veces, unas 9. En las cuatro siguientes, de 40, cada una lleva la tabla que sale de sortear de nuevo los episodios ya corridos. No hay decisiones sueltas al azar.
- *Política final:* el voto de 100 de esas tablas. *Gemelo:* aprende de los mismos episodios, sin mirar la red, y reparte los hijos según el valor de cada operador (proporcional a exp(2·Q/desvío), con el mismo mínimo de 4 de cada 100). Por voto se queda casi con un solo operador y es más débil.
- *Revisión de la tabla, sin cambiarla.* En un robot de mentira esta cuenta se deja engañar: pide «agregar neurona» a la red que no está inflada para después ganar puntos desinflándola. En los simuladores eso no baja el resultado. Si la tabla final lo pide, se escribe al lado cuánto rindieron de punta a punta las corridas que lo llevaban (`directo`, en `ppo_comun.py`).
- *Gasto:* 260 medias corridas por robot; la tanda 0 es la misma para Q-learning, SARSA y PPO. Semillas 4001 a 4760.

*Por qué otra receta.* La de la sección 58.2 no podía aprender esto: una red inflada necesita unos 15 tramos seguidos para repararse y ahí cada decisión al azar dura uno. De los 171 episodios del péndulo que llegaron inflados a la mitad, 168 terminaron inflados, así que la tabla no vio casi ninguna red reparada. En el simulador corregido, con la cuenta del crítico, la receta nueva rescata hasta 34.9 s, 12.7 m y 11.9 m; la vieja, 20.2, 10.7 y 11.3; el gemelo, 27.2, 11.3 y 12.2; la mezcla que repara, 35.0, 11.6 y 11.5; repartir parejo, 6.9, 10.2 y 11.0. *Aviso de las corridas viejas de verdad:* con la red inflada, agregar conexiones sin tocar las neuronas rindió tanto o más que borrar neuronas (30.3 contra 17.2 s, 9.5 contra 9.8 m, 8.1 contra 6.5 m). La tabla podría pedir lo mismo en las dos zonas, y entonces sería una mezcla fija.

**Brazos.** (1) Seguir con la mezcla mala. (2) Repartir parejo. (3) La mezcla de Optuna, sólo en el péndulo (en Walker2d es repartir parejo; en Hopper no le gana: 11.5 contra 12.6 m a media corrida). (4) *Mezcla fija que repara* (sección 47): agrega conexiones y borra neuronas siempre, sin mirar ni aprender nada. No es un método propuesto, es el rival más difícil: en las ramas de H6 del péndulo es la única mezcla fija que no se hunde con ninguno de los dos daños (inflada 23.4 ± 4.6 s, contra 21.1 ± 3.8 de repartir parejo; pelada 20.2 ± 3.6, contra 3.1 ± 0.2). (5) AOS sin estado (AP). (6) AOS con estado: Q-learning tabular, con la receta que quede anotada aquí. (7) Su gemelo, entrenado igual pero sin mirar la red. (8) *Optativo, sólo en Hopper, después de las dos vueltas y si la tabla le gana a su gemelo* (en los otros dos casi nunca decide): su propia mezcla promedio, puesta fija (lo que pidió en sus 60 ramas de la primera vuelta; `genera_prueba.py --promedio`): los mismos operadores en la misma proporción, sin mirar la red. SARSA y PPO corren después, al lado. La máscara `--op-mask` (no pedir un operador que no se puede aplicar) va en los brazos 4, 6, 7 y 8 y no en los demás; al AOS sin estado no lo mejoró (H5).

**Orden.** Los brazos 1 a 5 no dependen de ninguna política: parten ya, con «seguir» primero. Con esas 60 corridas se sabe si en el robot hay algo que rescatar (`lee_rescate.py puerta`, que no abre nada más). El programa no escribe ningún otro resultado de los rivales hasta que termine el AOS con estado, para que nadie ajuste el entrenamiento mirándolos.

**Antes de lanzar los brazos 6 y 7.** El archivo de la política queda anotado aquí con su md5, sin decisiones al azar, y la prueba corre siempre. Se informa si en las dos últimas tandas el robot terminó más alto que en los episodios al azar, a igual nivel de partida, pero no decide nada: en el simulador esa condición se cumple también con una zona falsa (92, 64 y 93 de cada 100) y falla en 11 a 21 de cada 100 entrenamientos de Hopper cuya tabla sirve. Si la tabla pide sobre todo el mismo operador en todas sus casillas, el gemelo no se corre.

**Medida.** Manda el examen del mejor campeón *posterior al cambio* (`generalization_post.txt`). El mejor de toda la corrida no sirve para decidir: en las redes peladas de H6, 52 a 85 de cada 100 veces es una red anterior al cambio (en las infladas, 15 a 24), igual para todos los brazos. Se informan al lado, sin decidir, ese campeón, el reelegido con 30 episodios (`--reeval-top` también mira redes anteriores al cambio), la curva final y el tamaño final de la red.

**Cuenta.** Diferencia entre dos brazos dentro de cada población, en segundos o metros; se promedia por mezcla y las 10 mezclas llevan un intervalo t de 97.5 %. No se usan logaritmos como en la sección 35: hay ramas que quedan en 2 o 3 s, y en el péndulo, con el mismo promedio verdadero, los logaritmos «ven» una diferencia hasta en 25 de cada 100 pruebas; las diferencias, en 3 (`potencia.py`). No se lee nada de un robot hasta que está completo, y el lector se niega si hay filas repetidas o una corrida con otra semilla que la que le toca.

**Regla, por robot** (S = seguir con la mala; N = empezar de nuevo: 36.4 s, 12.6 m, 10.8 m):

1. *Puerta:* hay algo que rescatar si S queda en 0.80 de N o menos (29.1 s, 10.1 m, 8.6 m). Se decide una vez, con la primera vuelta. Si no, no se compara nada.
2. *Un brazo rescata* si le gana a S y recupera al menos la mitad de lo perdido, N − S.
3. *«El AOS con estado rescata y el AOS sin estado no»:* el primero cumple 2, el segundo no, y el primero le gana al segundo.
4. *Vale para la tesis* sólo si además le gana a repartir parejo.
5. *«Mirar la red le sirve»:* además le gana a su gemelo, y la tabla pidió al menos dos operadores distintos en las casillas donde estuvo. El gemelo suele pedir un solo operador, así que siempre se agrega que queda sin separar si es por mirarla durante la corrida o por el reparto que así aprendió. El brazo 8 sólo puede quitar ese reparo (si pierde) o la frase entera (si hace lo mismo o más). *«Hace falta mirar la red»:* además le gana a la mezcla que repara.
6. *«Hace lo mismo»* sólo si todo el intervalo cabe en ±10 % de N (3.6 s, 1.3 m, 1.1 m). Si no, «no se puede decir: entre a y b».
7. *Los robots juntos.* En cada robot, la diferencia media de las 10 mezclas y su error se dividen por N. Se promedian los robots que pasaron la puerta (con menos de dos no se hace); el error es la raíz de la suma de los errores al cuadrado, partida por cuántos son; el intervalo es t de 97.5 % con los grados de libertad de Welch. Se hace contra AP, repartir parejo, el gemelo y la que repara. *«Juntando los robots, el AOS con estado rescata más que el AOS sin estado y que repartir parejo»* si los dos intervalos quedan sobre cero; *«juntando los robots, mirar la red le sirve»* si queda sobre cero el del gemelo; «hace lo mismo» si todo el intervalo cabe en ±10 de cada 100 de N. No dice en cuál robot, y eso va siempre al lado. Donde la tabla pidió un solo operador, mirar la red vale cero por construcción y entra con 0 ± 0. Con dos brazos idénticos queda sobre cero 0.6 a 1.2 veces de cada 100.

Todas las condiciones se piden a la vez, así que sumar rivales no aumenta los falsos sí: si todos los brazos rinden igual, la frase de la tesis sale a lo más 1 vez de cada 100 (`acierta.txt`).

**Dos vueltas.** La primera usa las 60 poblaciones de arriba. Si el AOS con estado queda entero por debajo de AP o de repartir parejo, se escribe y ahí termina ese robot. Si no, corre la segunda con 60 poblaciones *nuevas* de las mismas mezclas (semillas 807 a 812, se crean con media corrida de la mezcla mala). **Nada a favor se escribe con una sola vuelta:** se leen las 120 juntas. Se prefieren poblaciones nuevas a repetir las mismas porque repetir no quita el azar de la población, y sólo cuestan 10 % más. *Adelantado el 24 dic, 15:51, antes de leer la primera vuelta:* en el péndulo ya corren las 60 poblaciones nuevas y los rivales de la segunda vuelta, para no perder la tarde. No se abren hasta que la primera diga si toca; si termina en contra, quedan sin usar. *También adelantado (24 dic, 16:24, antes de que exista la política final):* cuando la política del péndulo quede anotada con su md5, el AOS con estado y su gemelo parten a la vez en las dos vueltas (`scripts_rl_vuelta2.sh`). El orden de lectura no cambia: primero la primera.

**Qué se escribe** (`lee_rescate.py` elige la frase):

| resultado | frase |
|---|---|
| cumple 3 y 4 | «el AOS con estado rescata y el AOS sin estado no», y le gana a repartir parejo |
| cumple 3 y no 4 | lo mismo, seguido de «repartir parejo, que no aprende nada, hace lo mismo» (o «rescata más», o «no se puede decir») |
| rescatan los dos | «rescatan los dos», y cuál más si el intervalo lo dice |
| rescata sólo AP | «rescata el AOS sin estado y el AOS con estado no» |
| no rescata ninguno | «no rescata ninguno; el AOS con estado recupera x de cada 100 de lo perdido» |
| no le gana al gemelo | «no se demuestra que mirar la red le sirva»; tabla con un solo operador: «equivale a una mezcla fija elegida para ese robot» |
| le gana al gemelo, y su mezcla promedio puesta fija hace lo mismo o más | «no es por mirar la red: lo que aprendió es un buen reparto» |
| le gana al gemelo y no a la que repara | «mirar la red le sirve, pero no hace falta: basta una mezcla fija escrita a mano por quien ya sabía qué le pasa a la red» |
| los robots juntos | la frase de la regla 7, siempre con «esto no dice en cuál robot» |

La frase de los tres robots sale sólo con los tres resueltos y nombra en cuáles se cumple.

**Lo que va siempre al lado del resultado.** (a) Se entrenó una sola tabla por robot: se escribe «la tabla que se entrenó», no «el método». (b) Costó 260 medias corridas por robot, más un simulador para elegir la receta; Optuna usó 90. (c) Empezar de nuevo cuesta lo mismo que rescatar y da N. (d) Si empata con la mezcla que repara, la frase es «aprende solo lo que un experto escribiría a mano», no «hace falta mirar la red». (e) En Hopper y Walker2d lo esperado sale sólo del simulador: no hay ramas reales de rescate con AP, repartir parejo ni la que repara.

**Versiones (sección 58).** La primera es el Q-learning que quede anotado aquí antes de lanzar. SARSA y PPO van con el mismo entrenamiento, al lado, y no se elige entre los tres mirando la prueba. SARSA cambia una sola cosa: después del plazo espera lo que vale el operador que esa corrida usó de verdad, y no el mejor. El PPO de los libros no alcanza a aprender con 260 corridas; el que se corre usa como crítico la misma tabla de premios del Q-learning, y así se dice. En el simulador el orden es Q-learning, PPO y SARSA en el péndulo (34, 32 y 28 s) y en Hopper (11.9, 11.2 y 10.6 m), y los tres iguales en Walker2d. Si hiciera falta elegir entre versiones, se crean poblaciones nuevas de las otras 15 mezclas malas (semillas 807 a 810), porque las 801 a 806 entran al entrenamiento. La versión número j que se pruebe en estas 60 poblaciones usa un intervalo de 100 − 2.5/j % (`--version j`), a lo más tres, y la tabla de todas las que se intentaron va siempre al lado. Se dice cuántas corridas previas usó cada una (Optuna usó 90 medias corridas) y que cada tabla se entrenó una sola vez: lo que salga vale para esa tabla, y otro entrenamiento podría dar otra.

**La misma tabla desde el inicio.** Cuando una tabla entra a la prueba, corre además en las 10 peores mezclas desde la generación 0 (corridas enteras, semillas 1 a 5 de cada una, como en la sección 56). Dice si una sola política sirve para las dos cosas: proteger desde el comienzo y rescatar a la mitad. Es una versión más de la sección 58: se cuenta en su tabla, se lee con su regla (97.5 %) y, si se va a escribir en la tesis, se confirma con 10 semillas nuevas.

**Empezar de nuevo.** Cuesta las mismas 3750 generaciones y da N; en el péndulo, sin una mezcla afinada, 15.4 ± 2.0 s. «Rescatar vale más» pide que el intervalo quede sobre N, contando el error de N y el de las semillas. *Se dice de entrada:* ni la mejor tabla del simulador le saca una diferencia visible en el péndulo (+1.5 s) ni en Hopper (+0.9 m); sólo podría en Walker2d (+3.4 m). La prueba sirve para saber si mirar la red ayuda, no para recomendar rescatar.

**Con qué se alcanza a ver** (80 de cada 100 pruebas, 97.5 %, azar de las ramas reales y una sola tabla entrenada; `critica/informe.md`, sección 3). Contra repartir parejo hacen falta 5 a 6.5 s, 2.2 a 2.9 m y 1.7 a 2.1 m con una vuelta, y 4 a 5.5 s, 1.9 a 2.7 m y 1.5 a 1.8 m con dos. (Los 3.0 s, 0.9 m y 1.1 m que decía aquí valen sólo si la ventaja es la misma en las diez mezclas, y no lo es.) De cada 100 pruebas, con los niveles de los dos simuladores:

| frase | péndulo, 1 vuelta; 2 vueltas | Hopper | Walker2d |
|---|---|---|---|
| rescata y le gana a repartir parejo | 97 a 99; 97 a 99 | 50 a 67; 55 a 74 | 34 a 35; 42 a 53 |
| mirar la red le sirve (contra este gemelo) | 13 a 59; 19 a 67 | 38 a 46; 48 a 56 | 4 a 10; 7 a 10 |
| le gana a la que repara | 8 a 15; 11 a 24 | 25 a 33; 33 a 42 | 19 a 20; 22 |

Los tres robots juntos: contra el gemelo, el intervalo queda sobre cero en 56 de cada 100 pruebas con una vuelta y en 65 con dos; contra repartir parejo, siempre. **O sea que «no se puede decir» es lo más probable en varias de estas frases, y no significa «no».** En Walker2d mirar la red casi seguro no va a mostrar nada: el simulador le da entre −0.3 y +0.3 m.

**Predicción** (rehecha a la misma hora, con el gemelo más fuerte). Puerta: péndulo 0.99, Hopper 0.95, Walker2d 0.7. El AOS con estado le gana a AP y a repartir parejo: 0.8, 0.4 y 0.25; los tres juntos, 0.75. Mirar la red le sirve: 0.4, 0.35 y 0.05; los tres juntos, 0.45. Hace falta mirar la red: 0.1, 0.1 y 0.05. Rescatar vale más que empezar de nuevo: 0.02, 0.05 y 0.15.

**Lectura por tipo de daño, secundaria** (escrita el 24 dic, 16:28, con los rivales de la primera vuelta terminados y sin abrir, y antes de que exista la política final). La 60.5 da una razón para que mirar la red importe sólo en las infladas: ahí «agregar conexión» une ocultas entre sí, así que primero hay que borrar neuronas, y una mezcla fija que hace las dos cosas a la vez gasta la mitad del trabajo hasta que la red se achica. En las demás, la tabla y la mezcla que repara piden lo mismo. *Cómo:* se separan las 120 poblaciones con la zona «inflada» de la política, medida en la generación 3750 (en el péndulo, 53 infladas); AOS con estado menos cada rival dentro de cada población, promedio por mezcla con las que tengan dos poblaciones o más en ese grupo, intervalo t de 97.5 %. *Frase:* «en las redes infladas, mirar la red hace falta» si el intervalo queda sobre cero contra el gemelo y contra la que repara. Se lee sólo con las dos vueltas, se informa como secundaria y no cambia ninguna frase de la regla. *Alcance:* si de verdad rinde 8 s, 2 m y 1.5 m más en las infladas, la frase sale en 48, 82 y 50 de cada 100 pruebas; si rinde igual, en 0 de 60. *Predicción:* +5 s en las infladas y +1 s en las demás contra la que repara; que salga la frase en el péndulo, 0.25. Programa: `analysis/rescate_dano.py`.

**Lectura del camino, secundaria** (escrita el 24 dic, 16:41, con los rivales de la primera vuelta terminados y sin abrir, y antes de que exista la política final). El examen del final no dice quién llegó antes. Si los dos arreglos no se estorban, una mezcla fija que hace los dos termina llegando también, y lo que puede ganar mirar la red es tiempo. *Medida:* el nivel en los 20 episodios reservados del mejor de cada generación (`test.csv`), promediado sobre las 50 medidas que siguen al cambio. En las ramas H6 del péndulo la diferencia de esa medida entre dos brazos tiene un desvío de 7 s; la del final, de 15. *Cómo:* AOS con estado menos cada rival dentro de cada población, promedio por mezcla, intervalo t de 97.5 %, con las dos vueltas juntas. *Frase:* «mirar la red acelera el rescate» si el intervalo queda sobre cero contra el gemelo y contra la mezcla que repara. Al lado, sin decidir: de cada 100 ramas, cuántas ya pasaron la mitad del nivel sano a las 750, 1500, 2250, 3000 y 3750 generaciones; dice qué pasaría si quedara menos tiempo por correr. *Alcance* (datos inventados): si llega 750 generaciones antes, la frase sale en 90 de cada 100 pruebas; si llega 300 antes, en 10; si llega a la vez, en 0 de 60. *Predicción:* contra la que repara, +2 s, +0.4 m y +0.2 m; que salga la frase, 0.35, 0.25 y 0.1. En H6 la tabla escrita a mano no llegó antes que la que repara (+0.5 ± 2.1 s en las infladas y +1.6 ± 2.5 en las peladas), así que lo más probable es que no salga. Programa: `analysis/rescate_camino.py`.

**Lectura del mecanismo, secundaria** (escrita el 24 dic, 16:47, sin haber abierto la prueba y antes de que exista la política final). *Lo que muestran los episodios de entrenamiento del péndulo* (220, tandas 0 a 3; `logs/trabajo/entradas/mias/reconecta.py`): rescatar es volver a conectar los sensores que se perdieron. De los 186 que partieron sin alguna de las tres señales de la 60.5, los 86 que la recuperaron llegaron a 24.0 s y los 100 que no, a 2.9. Y el operador que lo logra depende de la red:

| red al partir | pide agregar conexión | pide borrar neurona | pide otro |
|---|---|---|---|
| no inflada | recuperan las tres 95 de cada 100; 23.7 s (58) | 20; 7.3 s (5) | 5; 3.7 s (42) |
| inflada | 8; 7.2 s (12) | 68; 16.3 s (38) | 3; 2.6 s (31) |

Es la razón concreta para mirar la red: en una inflada una conexión nueva casi nunca une un sensor con un motor. *En la prueba,* las 120 poblaciones del péndulo parten sin las tres señales (16.5 de las 18 entradas sin ningún motor, en promedio). *Qué se mira:* de cada brazo, cuántas poblaciones terminan con las tres señales en más de la mitad de sus 20 redes, y el examen de las que sí y de las que no; en Hopper y Walker2d, cuántas entradas siguen sin motor. *Predicción, péndulo:* las recuperan 75 o más de cada 100 con el AOS con estado y con la mezcla que repara, entre 20 y 50 repartiendo parejo, menos de 25 con AP y menos de 5 siguiendo igual; el examen pasa de 15 s en las que las recuperan y queda bajo 5 en las que no. Se informa como secundaria, con las dos vueltas, y no cambia ninguna frase de la regla. Programa: `analysis/rescate_sensores.py`.

*Hopper, agregado a las 17:06, con 0 corridas de su prueba.* Terminó su tanda al azar (100 episodios de entrenamiento, con los operadores sorteados) y muestra lo mismo. Las dos entradas de Hopper sin reemplazo ya estaban fijadas de antes, con otras corridas: la altura y la velocidad de avance, en su sentido negativo (60.6, punto 4). De 34 episodios que partieron sin alguna de las dos, los 8 que la recuperaron llegaron a 11.2 m y los 26 que no, a 5.1; bajo 6.3 m quedaron 0 y 62 de cada 100. De las 211 parejas de entradas que se pueden mirar, ésa es la que más separa. La recuperan «agregar conexión» (3 de 3) y «borrar neurona» (3 de 4) cuando la red no está inflada; los otros nueve operadores, 2 de 21; con la red inflada, nadie (0 de 6). *En la prueba,* 33 de las 60 poblaciones de la primera vuelta parten sin alguna de las dos. *Predicción, Hopper:* de cada 100 de esas, la recuperan 60 o más con el AOS con estado y con la mezcla que repara, entre 20 y 50 repartiendo parejo, menos de 30 con AP y menos de 10 siguiendo igual; las que la recuperan pasan de 9 m y las que no quedan bajo 6.5. En Walker2d ninguna entrada carece de reemplazo (cada sensor llega a 12 motores) y las 60 parten con todas; ahí la reconexión no puede explicar nada. El lector ya incluye a Hopper.

**Costo,** en horas-hebra (cuenta del crítico; la anterior era 10 a 60 % mayor), péndulo, Hopper y Walker2d: entrenar el Q-learning, 740, 1700 y 3430; rivales, 640, 1640 y 3250 por vuelta; AOS con estado y gemelo, 300, 850 y 1800; SARSA o PPO, cada uno, 600, 1500 y 3000. La segunda vuelta de todo, con sus poblaciones nuevas, 9400. El plazo lo fijan las cinco tandas en cadena: 4 a 10 horas en el péndulo, 7 a 20 en Hopper y 9 a 27 en Walker2d. Orden: el péndulo primero; SARSA y PPO en Walker2d y la segunda vuelta de Walker2d, al final.

**Verificación independiente y avisos antes de la prueba** (24 dic, 14:26, sin haber leído ningún resultado de la prueba; `logs/trabajo/rl/rescate/verifica_comun/informe.md`). Otro programa, escrito desde cero, repitió Q-learning, SARSA y PPO y da las mismas tablas y las mismas políticas finales (1440 tablas y 9 políticas en un ensayo de punta a punta). La receta no cambia. Lo que se deja dicho ahora:

- *La tabla del péndulo puede pedir lo mismo en las dos zonas* (10 a 21 de cada 100 entrenamientos simulados, casi siempre «agregar conexión»). Entonces no se corre el gemelo y se escribe que equivale a una mezcla fija elegida para ese robot.
- *En Walker2d no se espera ventaja sobre el gemelo* (−0.1 ± 0.1 m), ni en el péndulo sobre la mezcla que repara (−0.5 ± 0.5 s).
- *SARSA debería quedar bajo el Q-learning en el péndulo* (−6.4 ± 1.2 s): aprende el valor de lo que las corridas hicieron, y con la red inflada eso favorece «agregar conexión».
- *Los segundos y metros simulados no se prometen, sólo el orden entre métodos.* En la tanda al azar de verdad del péndulo el robot subió de 1.9 a 4.7 s, y el simulador corregido esperaba 7.4.
- *El 60 % de los hijos es lo que se pide, no siempre lo que se aplica:* con la red en el tope de 512 neuronas «agregar neurona» recibe 14 %, y «borrar neurona» 37 % cuando casi no quedan ocultas. En la prueba pasa lo mismo.
- *Que PPO y Q-learning coincidan no son dos pruebas independientes:* el PPO usa como crítico la tabla de premios del Q-learning.
- *No se vuelve a entrenar después de ver la prueba.* De cada 100 entrenamientos, 8 en Hopper y 10 en Walker2d terminan bajo repartir parejo; en el péndulo, ninguno.

**La política del péndulo, anotada antes de abrir la prueba** (17:14 del 24 dic 2026; escrita por el entrenador a las 17:13:58 en mullo, `logs/rl/rescate_md5.txt`; copia en `data/politica/rescate/` del notebook).
- *AOS con estado* (`rq_idp.txt`, md5 `f0e261910b14774e91efeb076bc84883`): red no inflada, 60 de cada 100 hijos para «agregar conexión»; red inflada, 60 para «borrar neurona»; los demás operadores, 4 cada uno. Las 100 tablas que votan dicen lo mismo.
- *Gemelo que no mira la red* (`rg_idp.txt`, md5 `3b68bc37c1e63030d5a6013ba8daaa82`): siempre 40 para «agregar conexión», 22 para «borrar neurona» y 4 para los demás. Aprendió solo casi la misma mezcla fija que repara, la que estaba escrita a mano (25 y 25).
- *Entrenamiento:* 260 episodios. Al azar 5.2 s; las cuatro tandas aprendidas 16.2, 23.2, 20.5 y 18.9 ± 2.4. A igual punto de partida, las dos últimas terminan 14.6 s más arriba que las al azar [11.1, 18.2]. La tabla pide dos operadores distintos, así que el gemelo se corre.
- *Lo que hace esperar:* que los tres (AOS con estado, gemelo y mezcla que repara) rindan parecido y muy por encima del AOS sin estado, de repartir parejo y de seguir igual. Por las tandas, el AOS con estado quedaría en 18 a 24 s.

**Segundo entrenamiento, declarado ahora.** Para poder decir «el método» y no sólo «la tabla que se entrenó», el Q-learning se entrena otra vez de cero en cada robot, con su propia tanda al azar (semillas 5101 a 5860), cuando termine la primera vuelta y si queda máquina antes del 31 de diciembre. Su tabla corre en las 60 poblaciones nuevas de la segunda vuelta, al lado de la primera. La regla se sigue leyendo con la primera. *«El método rescata»* se escribe en un robot si las dos tablas cumplen el punto 2 y le ganan a repartir parejo en esas 60 poblaciones; si sólo una cumple, «depende del entrenamiento». Se informa la diferencia entre las dos. *Programas (escritos y ensayados el 24 dic, 14:47, con 0 corridas):* `analysis/rl_rescate_vez2.py`, que es el mismo entrenamiento con otras semillas (5101 a 5460), otros sorteos y otras carpetas, y `analysis/lee_segundo.py`.

### 59.1 Péndulo, primera vuelta sola: provisional (leída el 24 dic 2026, 18:32; escrita a las 18:35, con la segunda sin abrir; 420 de 420 corridas, 0 fallos; `results/rescate59_vuelta1.csv`)

*Nada de lo que sale a favor se escribe en la tesis hasta leer las 120 poblaciones juntas.* Examen del mejor campeón posterior al cambio, 60 poblaciones que ya venían dañadas:

| brazo | examen (s) | neuronas y conexiones al final, en veces las iniciales (mediana) |
|---|---|---|
| seguir con la mezcla mala | 1.8 ± 0.2 | 6.4 y 2.4 |
| repartir parejo | 2.2 ± 0.3 | 15.0 y 14.8 |
| AOS sin estado (AP) | 4.3 ± 1.4 | 21.6 y 23.8 |
| pasar a la mezcla de Optuna | 15.7 ± 4.5 | 2.6 y 5.1 |
| **AOS con estado (Q-learning tabular)** | **21.0 ± 3.5** | 1.1 y 1.7 |
| su gemelo, que aprendió sin mirar la red | 25.1 ± 4.1 | 1.1 y 1.3 |
| mezcla fija que repara, escrita a mano | 28.2 ± 3.7 | 1.0 y 1.1 |

Lo que dice el lector con la regla de arriba (intervalos de 97.5 %):
- *A favor.* El AOS con estado rescata y el AOS sin estado no: uno recupera 56 de cada 100 de lo perdido y el otro 7 (+16.7 s [+8.7, +24.8]). Le gana a repartir parejo (+18.8 [+9.5, +28.1]).
- *En contra.* Mirar la red no sirvió y hasta perjudicó: su gemelo rinde más (−4.1 [−8.0, −0.1]). Pierde contra la mezcla fija que repara (−7.1 [−10.9, −3.3]).
- *Al lado.* Contra pasar a la mezcla de Optuna no se puede decir (entre −2.4 y +13.2). Empezar de nuevo con la mejor mezcla da 36.4 s, más que rescatar (−15.4 [−26.8, −3.9]).

*Contra lo predicho.* El AOS con estado (18 a 24) y AP (3 a 6) cayeron donde se esperaba. Se le daba 0.4 a que mirar la red sirviera: no sirvió. *Corrige lo que se dijo en las ramas H6:* ahí, con la red inflada, los métodos que miran la red superaban por 8 s a la mezcla que repara; aquí, con 29 poblaciones infladas (las cuenta así el lector: más de 3 veces las neuronas y más de la mitad de las conexiones; con el corte que usa la tabla son 25), 13.3 s la tabla, 17.5 el gemelo y 20.7 la que repara.

*Qué se lleva la tesis si la segunda vuelta lo confirma:* aprender con refuerzo qué operadores reparan rescata donde el AOS sin estado no puede; a esta tabla no le sirvió saber si la red estaba inflada (corregido a las 21:28). El gemelo también lo aprendió el Q-learning, con los mismos 260 episodios.

*Segundo entrenamiento, puesto en la cola a las 18:40* (con la primera vuelta leída, la segunda sin abrir y 0 episodios del segundo entrenamiento; a las 21:31 todavía no partía, detrás de SARSA y PPO, y a las 21:33 lo adelanté). Es el declarado más arriba, con la misma receta y otras semillas. Se le agrega una cosa: su gemelo también corre en las mismas 60 poblaciones de la segunda vuelta, para saber si «mirar la red no ayuda» se repite con otro entrenamiento. *Cómo se lee:* en cada población, el promedio de las dos tablas menos el de sus dos gemelos; promedio por mezcla, intervalo t de 97.5 %. Entero sobre cero, «ayuda»; entero bajo cero, «perjudica»; dentro de ±3.6 s, «da lo mismo»; si no, «no se puede decir». La regla del «método» no cambia. Programas: `analysis/rl_rescate_vez2.py` y `analysis/lee_segundo.py`.

### 59.2 Péndulo, las dos vueltas juntas: resultado definitivo (leído una sola vez el 24 dic 2026, 19:06; 840 de 840 corridas, 0 fallos; `results/rescate59.csv`; escrito a las 19:09 y rehecho a las 21:34 con el porqué; los números no cambian y el texto de antes está en `logs/reglas/metodologia-aos_20261224_2123.md`, en mullo)

**La frase que manda la regla:** *en el péndulo el AOS con estado (Q-learning tabular) rescata y el AOS sin estado (AP) no, y le gana a repartir parejo.* Se cumplen los puntos 3 y 4. El 5 no: a esta tabla no le sirvió mirar la red.

120 poblaciones ya dañadas, 12 por mezcla. Examen del mejor campeón posterior al cambio, ± error estándar. Columnas 3 y 4, de cada 100; las tres señales son las de la 60.5, y 18.2 s es la mitad del nivel sano. Nivel al final: últimas 750 generaciones, episodios reservados.

| cómo sigue | examen (s) | recuperan las tres señales | llegan a 18.2 s en el examen | nivel al final (s) |
|---|---|---|---|---|
| seguir con la mezcla mala | 1.8 ± 0.2 | 0 | 0 | 1.3 |
| repartir parejo | 2.2 ± 0.2 | 0 | 0 | 1.7 |
| AOS sin estado (AP) | 4.0 ± 1.2 | 7 | 5 | 3.2 |
| pasar a la mezcla de Optuna | 15.2 ± 4.2 | 51 | 42 | 12.2 |
| **AOS con estado (Q-learning tabular), «la tabla»** | **20.5 ± 3.4** | 78 | 57 | 16.5 |
| su gemelo, que aprendió sin mirar la red | 24.9 ± 3.9 | 81 | 72 | 19.9 |
| mezcla fija que repara, escrita a mano | 27.3 ± 3.7 | 90 | 78 | 18.0 |

*Corrección:* la columna «terminan sobre 18.2 s» (tabla 52, gemelo 68, la que repara 72) contaba las que llegaron ahí alguna vez en los episodios reservados. Terminan ahí 48, 61 y 53.

**La tabla contra las demás** (97.5 %). AOS sin estado (AP): +16.5 s [+8.6, +24.3]; recupera 54 de cada 100 de lo perdido, y AP, 7. Repartir parejo: +18.3 [+9.3, +27.3]. Gemelo: −4.4 [−8.5, −0.3]. La que repara: −6.8 [−10.4, −3.2]. Optuna: entre −2.2 y +12.8, no se puede decir. Empezar de nuevo con la mejor mezcla (36.4 s): −15.9 [−25.3, −6.6].

**El mecanismo se cumple** (lectura escrita antes de abrir la prueba). A las 120 les faltaba alguna de las tres señales. Las 368 ramas que terminan con las tres rinden 28.2 s; las otras 472, 2.4. *Fallado:* se esperaba que repartiendo parejo las recuperaran 20 a 50 de cada 100, y fue 0.

**Por qué pierde contra su gemelo** (descripción, sin regla previa; 95 %)
- *Es débil.* Al 97.5 %, sin cualquiera de cinco de las diez mezclas ya no se separa de cero.
- *No es cuánto pide de cada operador* (medido). En promedio, la tabla da 42 de cada 100 hijos a agregar conexión y 22 a borrar neurona; el gemelo, 40 y 22.
- *No reconecta tarde; se atrasa después* (medido). En las 67 no infladas reconectan casi a la vez (−32 generaciones [−149, +85]), pero la tabla pasa de 18.2 s 557 más tarde [+252, +861].
- *Lo más probable, sin probar: las señales le quedan débiles más tiempo.* Ya reconectada, da 53 de cada 100 hijos a agregar conexión y 32 a cambiar pesos y neuronas; el gemelo, 32 y 41. Su señal más débil tarda 1244 generaciones en llegar a los motores con la mitad del peso de una corrida sana; la del gemelo, 725. (La mitad se eligió mirando los datos.)
- *Pesan poco o no se sabe.* En las 53 infladas (antes decía 52) el cruce le devuelve 74 de cada 100 neuronas que borra, y ahí están a lo más 1.5 de los 4.4 s (calculado). Donde venía cambiado el tipo de una neurona de motor parece perder más; no está demostrado.

**Contra la que repara llega tarde** (95 %): pasa de 18.2 s 654 generaciones después [+307, +1001], y en las últimas 750 ya no se distinguen (−1.5 s [−5.3, +2.3]). Después de la 7500 no se midió.

**Se puede decir.** «Una tabla que aprendió con refuerzo qué operadores reparan la red rescata corridas que el AOS sin estado no.» «A esta tabla no le sirvió mirar si la red estaba inflada.»

**No se puede decir** que mirar la red perjudique o no haga falta (es una tabla con una sola pregunta, contra un gemelo), que el método rescate (se entrenó una vez, con 260 medias corridas; el segundo entrenamiento está en la cola de mullo; lo adelanté a las 21:33) ni que convenga más que empezar de nuevo.

### 59.3 La misma tabla puesta desde el inicio, péndulo (leída una sola vez el 24 dic 2026, 20:55; escrita a las 20:55; 50 de 50 corridas, 0 fallos; `results/peores10_mullo.csv`)

Regla: «La misma tabla desde el inicio» (más arriba), con el intervalo de 97.5 % de la sección 58. Desde las 10 peores mezclas, corridas enteras, 5 semillas por mezcla:

| brazo | segundos en pie | bajo la mitad de Optuna (18.0) | peor corrida |
|---|---|---|---|
| seguir con la mezcla mala | 2.8 | 50 de 50 | 1.4 |
| repartir parejo | 16.5 | 28 de 50 | 2.5 |
| AOS sin estado (AP) | 36.9 | 2 de 50 | 2.3 |
| Q-learning de 10 pasos (58.3) | 38.6 | 0 de 50 | 28.9 |
| **la tabla del rescate, desde el inicio** | **38.7 [36.8, 40.4]** | 0 de 50 | 22.4 |

- *Protege:* ×13.8 [11.9, 16.2] sobre la mezcla mala, arriba en las 10. Contra repartir parejo ×2.60 [1.72, 3.93].
- *Contra AP* no se distingue (×1.05 [0.95, 1.17]) y *contra el Q-learning de 10 pasos* tampoco (×1.00 [0.94, 1.07]). Mientras la red está sana las dos tablas piden lo mismo, «agregar conexión», y la red termina con 22 neuronas. La predicción (36 a 40 s, sin diferencia con ninguno de los dos, cuaderno, 20:54) se cumple.
- *Versiones de la sección 58 leídas en las 10 peores del péndulo:* el Q-learning de 10 pasos (segunda versión) y ésta (tercera). La primera se detuvo en su primera tanda y no llegó a la prueba. `ql`, que aprende dentro de la corrida, está en la 57.1.

**Los tres momentos juntos** (péndulo; cada fila es otra prueba, con otras corridas y su propia regla; entre paréntesis, cuántas quedan bajo 18.0 s de cada 100):

| cuándo se pone | seguir igual | repartir parejo | AOS sin estado (AP) | AOS con estado (la misma tabla) | mezcla fija que repara, escrita a mano |
|---|---|---|---|---|---|
| desde el inicio, 10 peores mezclas (59.3) | 2.8 (100) | 16.5 (56) | 36.9 (4) | 38.7 (0) | *por correr* |
| a mitad de corrida, red dañada (59.2) | 1.8 (100) | 2.2 (100) | 4.0 (95) | 20.5 (43) | 27.3 (23) |
| al final de una corrida normal, red llena (63.1) | 15.7 (63) | 25.3 (28) | 20.0 (48) | 29.8 (18) | 31.6 (13) |

*Frase que se puede escribir:* «en el péndulo, el AOS sin estado sirve si está desde el comienzo; una vez que la red se dañó ayuda poco. La misma tabla aprendida por refuerzo sirve en los tres momentos.» En la segunda fila AP gana +2.3 s [+0.0, +4.5] sobre seguir igual y en la tercera +4.3 [+2.3, +6.3], pero ahí queda 5.3 s bajo repartir parejo. *Va siempre al lado:* es un robot; la tabla se entrenó una vez, con 260 medias corridas; y la mezcla fija escrita a mano para reparar hace lo mismo o más en las dos filas en que se corrió. La tercera fila espera su segunda semilla.

**Lo que se agrega** (escrito antes de lanzar, 0 corridas): (a) `reparar` desde el inicio en las 10 peores del péndulo (`P10rep_idp`, 50 corridas, las mismas semillas), para completar la tabla. Regla: la misma, 97.5 %. Si no se distingue de la tabla del rescate, se escribe «una sola mezcla fija, escrita por quien ya sabe qué le pasa a la red, también sirve en los tres momentos», y lo que aporta el aprendizaje es llegar ahí sin que nadie la escriba; si queda debajo, que la tabla es la única de las cinco que sirve en los tres. *Predicción:* 35 a 39 s, sin diferencia (0.8). (b) El taller de la sección 58 con esta tabla (`TALLERrq_idp`, 30 medias corridas, las otras 15 mezclas malas), porque si se escribe en la tesis «la misma tabla sirve en los tres momentos» la que hay que confirmar con semillas nuevas es ésta, y entre versiones se elige en el taller y no aquí. *Predicción:* 35 a 38 s.

## 60. ¿Por qué una mala mezcla hunde al péndulo y daña bastante menos a los otros dos? Predicción para la prueba de tamaño de Hopper y Walker2d (escrita el 24 dic 2026, 14:16, con 0 de sus 360 corridas terminadas)

**De dónde sale.** De 5863 redes finales guardadas (recursos limitados, 7500 generaciones, los tres robots; `logs/trabajo/entradas/`, programas `grafo.py`, `quien.py` y `cero.py`). *Es una mirada a corridas viejas, sin regla previa: sirve para proponer, no para afirmar.* Se vieron tres cosas.

1. *Cuántos sensores necesita cada robot.* Redes con 4 neuronas ocultas o menos; examen medio según qué parte de los sensores le llega directo a cada motor (neurona de salida), con una conexión encendida y con peso (*tabla corregida el 24 dic, 15:11; ver la 60.4*):

| parte de los sensores | 0–0.1 | 0.1–0.2 | 0.2–0.3 | 0.3–0.4 | 0.4–0.5 | 0.5–0.6 | 0.6–0.7 | 0.7–0.8 | 0.8–0.9 | 0.9–1 |
|---|---|---|---|---|---|---|---|---|---|---|
| Péndulo (s) | 2.5 | 3.4 | 9.2 | 16.7 | 23.8 | 30.3 | 35.4 | 36.4 | 37.1 | 37.4 |
| Hopper (m) | 9.1 | 12.2 | 11.7 | 12.9 | 12.1 | 12.5 | 13.4 | 12.7 | 12.3 | 12.8 |
| Walker2d (m) | 7.5 | 11.3 | 12.5 | 12.3 | 12.3 | 11.7 | 11.1 | 10.2 | 10.5 | 10.5 |

   Con 20 redes, las corridas del péndulo llegan a su mejor nivel cuando a cada motor le llegan cerca de seis de cada diez sensores; las de Hopper y Walker2d, con uno a tres. Es lo que la búsqueda encuentra, no lo que la tarea pide (60.5, puntos 1, 9 y 10). Dentro de un mismo brazo, 0.1 más va con +2.4 s [+1.8, +3.0] en el péndulo; en Hopper no se nota (−0.1 m [−0.3, +0.1]) y en Walker2d sólo bajo 0.2 (+2.3 m [+1.4, +3.2], 5 brazos). De las 5863 redes, unas 3500 son independientes y comparables; con ésas sale lo mismo.
2. *Sin neuronas ocultas la búsqueda llega igual de alto en los tres; la red que las tiene sí las usa.* (Al sacarle 1 a 4, el péndulo conserva 0.64 [0.48, 0.80], Hopper 0.95 [0.88, 1.01] y Walker2d 0.96 [0.89, 1.01]; 25 redes por robot.) Con los motores igual de conectados (0.6 a 0.95 de los sensores en el péndulo y Hopper, 0.3 a 0.6 en Walker2d), sin ninguna oculta se llega a 36.3 s, 12.8 m y 12.2 m; con 1 a 4, a 37.2, 12.4 y 12.0; con más de 32 se baja a 21.2 s, 8.8 m y 10.1 m.
3. *Una explicación más corta se probó y no alcanza:* «entradas por neurona» (conexiones / (ocultas + motores)) da la misma curva en los tres robots, sube hasta unas 8 y se aplana. Pero mezcla las dos cosas de arriba: con las mismas entradas por motor, las ocultas de más siguen bajando el nivel.

**Qué explicaría.** Repartir parejo deja a cada motor con un quinto a un tercio de los sensores (0.32, 0.21 y 0.34): poco para el péndulo y suficiente para Hopper y Walker2d. El AOS sin estado (AP) hace lo mismo en los tres, conservar la red del comienzo con pocas neuronas (0.83, 0.70 y 0.57 de los sensores), y eso le gana a repartir parejo sólo en el péndulo. Contra la mezcla mala el AOS sin estado (AP) ayuda en los tres: 36.9 contra 2.8 s, 12.3 contra 6.0 m y 10.4 contra 8.0 m. Como la red con que se parte ya alcanza, lo más que puede hacer un AOS, sin estado o con estado, es evitar que se estropee o repararla. Y repararla pide justo operadores de estructura: borrar neurona y agregar conexión.

**Cómo se comprueba.** Con la prueba de tamaño (sección 40), que está corriendo en xi para Hopper y Walker2d: misma mezcla debajo y sólo cambia la red que se pide. Del péndulo ya está leída. Se usa además de las lecturas de la sección 40, que no cambian.

**Regla,** con los tres robots completos, examen, 20 semillas por brazo, cada brazo partido por el promedio de `normal` del mismo robot:

1. *Principal: «el péndulo no aguanta perder conexiones y Hopper y Walker2d sí».* La fracción que conserva un cuarto de las conexiones (`c025`; en el péndulo dio 0.46). Se cumple si en los dos robots esa fracción supera a la del péndulo con el intervalo de 97.5 % (semillas sorteadas de nuevo, 10 000 veces) y además su piso queda sobre 0.75. Si supera a la del péndulo y no llega a 0.75: «aguantan más, pero también lo pagan».
2. *¿Y a quedarse con una red sorteada?* Lo mismo con `q025` y `q050` (péndulo 0.06 y 0.21). Si al robot le sobran sensores, da casi igual cuáles queden: se espera que ahí `q050` conserve 0.8 o más.
3. *«Las neuronas de más dañan aunque lleven sus conexiones».* `n4c4` en Hopper y `n2c2` en Walker2d, contra `normal`, intervalo de 97.5 %. Se cumple en el robot si queda entero bajo 1.
4. *¿Qué explicación acierta más?* Error medio, en metros, de cada columna de la tabla de abajo en los seis brazos con el tamaño cuidado. Se dice cuál acierta más sólo si la diferencia de error pasa de 0.7 m.

| brazo | entradas por neurona | Hopper: por entradas; por neuronas; por conexiones; las dos cosas | entradas por neurona | Walker2d: ídem |
|---|---|---|---|---|
| `normal` | 15.0 | 12.3; 12.0; 12.0; 12.3 | 24.6 | 11.1; 11.2; 10.7; 11.0 |
| `c050` | 11.0 | 12.3; 12.2; 11.8; 12.4 | 17.0 | 11.8; 11.2; 11.9; 11.9 |
| `c025` | 5.5 | 11.4; 12.2; 10.8; 12.0 | 8.5 | 11.8; 11.2; 11.6; 12.1 |
| `c012` | 2.6 | 9.4; 12.2; 9.7; 11.0 | 4.1 | 10.6; 11.2; 9.0; 10.1 |
| `n4` | 1.5 | 8.2; 8.8; 12.0; 9.0 | 2.7 | 9.5; 9.6; 10.7; 10.1 |
| `n4c4` / `n2c2` | 5.9 | 11.6; 8.8; 7.9; 8.6 | 14.1 | 11.9; 11.0; 9.2; 10.1 |

**Predicción.** La 1 se cumple: 0.75 (se espera que un cuarto de las conexiones conserve 0.95 en Hopper y 1.0 en Walker2d). La 2, `q050` con 0.8 o más: 0.65 y 0.6. La 3: 0.75 en Hopper y 0.35 en Walker2d. Acierta más «las dos cosas»: 0.5. Que en Walker2d la mitad de las conexiones rinda más que la red normal (lectura 6 de la sección 40): 0.35.

**Qué se escribe.** Si pasan la 1 y la 3: «con un cuarto de las conexiones la búsqueda todavía encuentra una buena red en Hopper y Walker2d, y en el péndulo no; por eso en el péndulo una mala mezcla cuesta mucho más». (*Cambiada el 24 dic, antes de abrir ninguna corrida de la prueba; la cuenta, los cortes y la predicción no cambian. Si la 1 se cumple, eso es lo que quiere decir «no aguanta perder conexiones»: cortarle conexiones a una red ya hecha hunde a los tres.*). Si la 1 no pasa, la explicación se bota y se dice. En los dos casos va al lado que vale para este controlador, este presupuesto y tres robots, y que quien cuidó el tamaño fue un controlador que no es el método de la tesis.

### 60.1 Réplica con las cien mezclas al azar (regla escrita el 24 dic 2026, 14:20, antes de abrir estas redes)

Las redes finales del filtro de las cien mezclas (sección 34; medias corridas, semillas 801 a 806, tres robots) no entraron en la tabla de arriba. Sus exámenes ya se conocen, pero nadie ha mirado a cuántos sensores está conectado cada motor.

*Cuenta.* Redes con 4 neuronas ocultas útiles o menos. Examen medio de las que le conectan a cada motor entre 0.2 y 0.5 de los sensores (donde deja a la red repartir parejo), partido por el de las que le conectan 0.7 o más. Cada mezcla pesa lo mismo; intervalo sorteando mezclas, 10 000 veces.

*Se sostiene* si en el péndulo la razón es 0.6 o menos, con el techo del intervalo de 95 % bajo 0.75; en Hopper y en Walker2d es 0.85 o más, con el piso sobre 0.75; y en cada uno supera a la del péndulo con el intervalo de 97.5 %. Si falla en un robot, se dice cuál y la frase de arriba no se usa con él. *Predicción:* 0.4, 0.95 y 1.05; que se sostenga entero, 0.7.

*Resultado (24 dic, 14:20; `replica_az100.py`, 900 redes).* **Se sostiene en el péndulo y en Walker2d; en Hopper no.**

| | 0.2 a 0.5 de los sensores | 0.7 o más | razón |
|---|---|---|---|
| Péndulo | 8.2 s (26 mezclas) | 28.8 s (33) | 0.28 [0.19, 0.39] |
| Hopper | 9.7 m (16) | 13.4 m (36) | 0.73 [0.56, 0.88] |
| Walker2d | 9.5 m (13) | 9.7 m (41) | 0.98 [0.82, 1.15] |

*Error de conteo, corregido el 24 dic, 15:11.* La regla dice «sensores» y el programa contaba todo lo que entra al motor. Contando sólo sensores, con la misma regla: péndulo 0.36 [0.26, 0.46], Hopper 0.81 [0.65, 0.97], Walker2d 0.96 [0.80, 1.13]; contra el péndulo, +0.46 [+0.23, +0.66] y +0.61 [+0.38, +0.82] (97.5 %). **El veredicto no cambia: se sostiene en el péndulo y en Walker2d; en Hopper no.** *Frase que queda:* «cuando la red evoluciona con 2 a 5 de cada 10 sensores en cada motor, el péndulo conserva 0.36 [0.26, 0.46] de lo que rinde bien conectado, Hopper 0.81 [0.65, 0.97] y Walker2d 0.96 [0.80, 1.13]». La frase «a Hopper le basta con un cuarto de los sensores» vale en las corridas enteras viejas y no se confirmó en éstas, que son medias corridas. Las ocultas de más dañan en los tres también aquí, con los motores bien conectados (sin ninguna y con más de 32): 30.1 y 13.9 s, 12.8 y 10.4 m, 9.6 y 7.5 m. La predicción de arriba para la prueba de tamaño no se cambia.

### 60.2 Qué red deja cada método desde las 10 peores mezclas (descripción, sin regla previa; 24 dic 2026, 14:35)

Redes finales de la sección 35 (corridas enteras, 50 por brazo y robot, semillas 1001 a 1150), que tampoco estaban en la tabla de arriba. Mediana de los sensores que le llegan a cada motor; entre paréntesis, corridas de cada 100 con más de 32 neuronas ocultas útiles (*tabla corregida el 24 dic, 15:11: antes contaba todo lo que entra al motor*).

| | mezcla mala | repartir parejo | AOS sin estado (AP) | Q-learning |
|---|---|---|---|---|
| Péndulo | 17 % (10): 2.8 s | 32 % (12): 16.5 s | 81 % (8): 36.9 s | 86 % (0): 38.6 s |
| Hopper | 16 % (32): 6.0 m | 20 % (10): 13.4 m | 79 % (14): 12.3 m | falta |
| Walker2d | 47 % (62): 8.0 m | 36 % (0): 11.7 m | 54 % (28): 10.4 m | falta |

Repartir parejo deja a cada motor con un quinto a un tercio de los sensores en los tres robots, y sólo al péndulo le cuesta caro: en Hopper 49 de sus 50 corridas terminan con menos de la mitad y promedian 13.4 m. En Walker2d las mezclas malas fallan por las neuronas de más, no por falta de sensores. El AOS sin estado (AP) conserva más que la mezcla mala y que repartir parejo en los tres (81, 79 y 54 %). En el péndulo el AOS con estado (Q-learning) conserva más: 86.

### 60.3 Dos evidencias más, de corridas de noviembre (descripción, sin regla previa; 24 dic 2026, 14:49)

*Quitar sensores de verdad.* El piloto P0P (sección 10) corrió los cuatro robots sin los sensores de velocidad, con el controlador congelado y todo lo demás igual. Es un experimento, no una mirada a redes ya hechas, y no se hizo pensando en esta explicación. Examen a la ganancia congelada, NEAT con las tasas estándar, 150 redes por 150 generaciones, mullo (`analysis/fig_sin_sensores.py`, `results/figs_azar100/sin_sensores.png`):

| | todos los sensores (20 corridas) | sin velocidades (10) | conserva |
|---|---|---|---|
| Doble péndulo | 27.9 s | 1.0 s | 0.04 [0.03, 0.04] |
| Hopper | 10.9 m | 6.5 m | 0.60 [0.49, 0.72] |
| Walker2d | 9.5 m | 11.0 m | 1.15 [1.00, 1.36] |
| Ant | 47.1 m | 47.8 m | 1.02 [0.90, 1.13] |

El orden es el mismo de la 60.1 (0.36, 0.81 y 0.96, contando sólo sensores). *Límites:* quita siempre los mismos sensores, no unos cualquiera, y son 150 generaciones. Quitar las velocidades saca cuatro de las seis entradas que en el péndulo no tienen reemplazo (60.5): esta prueba dice *cuáles* le hacen falta, no cuántos. (*Corregido el 24 dic, 15:44: decía que con esa parte de los sensores elegida al azar rendiría unos 30 s. Eso vale para la parte de las conexiones; con entre la mitad y dos tercios de sus entradas conectadas rinde 15.3 s.*) *El autor decidió el 19 de noviembre que esas corridas no se reportan como resultado,* porque la máscara no es de la librería; si van a la tesis como explicación, lo decide el autor.

*El Ant, que no entró en la explicación, se porta como Hopper y Walker2d* (`logs/trabajo/entradas/grafo_ant.py`). En las 90 corridas de Optuna con 20 redes (3750 generaciones), con 4 neuronas ocultas útiles o menos: 59 m con hasta 0.4 de los sensores en cada motor (14 corridas) y 54 con 0.8 o más (17). Con más de 32 ocultas útiles, 43 m, contra 57 y 58 con menos. En las 97 corridas de 7500 generaciones: 61, 65 y 58 m con 0 a 4, 5 a 32 y más de 32 ocultas; ahí sólo 4 redes tienen menos de 0.2 de los sensores y rinden 49.

*Qué agrega.* Sin velocidades el péndulo no aprende (conserva 0.04), Hopper conserva 0.60 [0.49, 0.72] y Walker2d y el Ant no lo notan (1.15 y 1.02). Es lo que se espera si una red que *evoluciona* con pocas conexiones se hunde en el péndulo y casi no lo nota en los que caminan. (*Corregido a las 15:44: decía «cortar conexiones», y en el momento de cortarlas los tres robots pierden casi lo mismo; ver 60.5.*) Falta la prueba de causa (sección 40 en Hopper y Walker2d, leída con la regla de arriba).

### 60.4 Lo que corrigió la primera revisión (24 dic 2026, 15:11)

Otro programa, escrito desde cero (`logs/trabajo/entradas/replica/informe.md`), rehízo las cuentas de 60 a 60.3. *Errores míos, ya corregidos arriba con un tercer programa que da los mismos números que el suyo (`sensores.py` y `corrige.py`):*

1. «Sensores por motor» contaba todo lo que entra al motor: sensores, ocultas, otros motores y él mismo. Decía 93, 97 y 81 % para el AOS sin estado (AP) desde la mezcla pareja y son 83, 70 y 57; 46, 27 y 46 % para repartir parejo y son 32, 21 y 34.
2. La tabla de la sección 60 no mostraba su última casilla (más de 1), que en Hopper era la más poblada.
3. El 6.3 m de Walker2d con la red completa venía de un AOS sin estado que no funciona (UCB, que deja sin operador a la mayoría de los hijos); sin él son 10.5. No se puede decir que la red completa rinda menos en Walker2d.

*Lo que agregó:*

- **En el péndulo importa cuáles sensores.** Con la misma cantidad, que la velocidad angular de la primera barra llegue a los dos motores vale +10.9 [+7.1, +14.6], +6.8 [+2.5, +10.9] y +11.7 s [+5.2, +17.9] en tres conjuntos de corridas distintos.
- **El AOS sin estado (AP) conserva la red del comienzo; no repara una dañada.** Puesto sobre poblaciones ya dañadas del péndulo deja 0.08 de los sensores en la pelada (3.8 s) y 502 ocultas en la inflada (13.5 s).
- **Dónde gana AP se puede anticipar por lo que le falta a la red** (sensores bajo lo necesario o más de 32 ocultas): si le falta algo, gana en 39 de 43 partidas; si no, en 2 de 10. *Al lado:* los cortes se pusieron mirando estas mismas corridas, la red explica cerca de la mitad de lo ganado y, sin las 10 peores ni el péndulo, la regla se debilita (3 de 7 contra 2 de 8).
- **El mismo operador hace cosas distintas según la red.** «Agregar conexión» sortea entre todas las parejas libres. De cada 100 conexiones nuevas, unen un sensor con un motor: sin ocultas 100, 80 y 73 (péndulo, Hopper, Walker2d); con 11 a 32 ocultas 3, 7 y 13; con más de 100, ninguna. Por eso en una red inflada hay que botar neuronas primero y agregar conexiones después: es una razón concreta para que la elección dependa del estado, y un premio por hijo no la ve.
- *Su predicción para la prueba de tamaño* (fracción de `normal`): `c050` 0.94 y 1.14, `c025` 1.01 y 1.17, `c012` 1.09 y 1.09 en Hopper y Walker2d. Difiere de la de la sección 60 en `c012`, que allá se espera más bajo.

*Al lado, siempre:* son corridas hechas para otra cosa, con muchas comparaciones y sin regla previa.

### 60.5 Segunda revisión: una parte de lo que separa al péndulo es que cada sensor llega a sólo dos motores (24 dic 2026, 15:44)

Otro programa dañó a mano 16 redes sanas de cada robot y las volvió a examinar sin dejarlas evolucionar (`logs/trabajo/entradas/golpe/informe.md`; 9422 exámenes en xi, 0 fallas, reglas escritas antes). Lo principal lo rehíce con mi propio lector de redes (`logs/trabajo/entradas/mias/hilos_mio.py` y `tam_idp.py`) y da lo mismo.

1. *En el momento, los tres robots son igual de frágiles.* Al apagar 10 % de las conexiones de sensor a motor queda 0.19, 0.25 y 0.26 del examen (péndulo, Hopper, Walker2d); con la mitad, 0.02 a 0.03. A Hopper y Walker2d no les sobran conexiones en cada red: la evolución los reacomoda.
2. *Al péndulo no se le pueden quitar seis de sus 18 entradas:* el seno del segundo ángulo y la velocidad de giro de las dos barras, en sus dos sentidos. Apagar una deja 0.01 a 0.06. Con regla escrita antes, en las cien mezclas y las 10 peores: con 9 a 15 entradas conectadas, 5.3 s sin alguna de las seis y 19.4 s con todas (razón 0.27 [0.20, 0.35]).
3. *La cuenta que explica por qué las pierde.* Cada sensor llega a 2 motores en el péndulo, a 6 en Hopper y a 12 en Walker2d. Si queda una parte *f* de esas conexiones, un sensor queda sin ninguna con probabilidad (1 − *f*) elevado al número de motores. Desde las 10 peores mezclas (50 redes por casilla), medido y, entre paréntesis, la cuenta:

| sensores sin conexión a ningún motor | mezcla mala | repartir parejo | AOS sin estado (AP) |
|---|---|---|---|
| Péndulo (2 motores) | 65 % (64): 2.8 s | 45 % (46): 16.5 s | 7 % (8): 36.9 s |
| Hopper (6) | 42 % (40): 6.0 m | 29 % (29): 13.4 m | 1 % (2): 12.3 m |
| Walker2d (12) | 13 % (13): 8.0 m | 2 % (1): 11.7 m | 0 % (0): 10.4 m |

4. *En el péndulo, una red pelada y una con cuatro veces las neuronas y las mismas conexiones fallan por lo mismo: pierden señales. Una red llena que conserva sus señales falla menos y por otra cosa, las neuronas de más:* 28.6 s [24.0, 32.7] contra 37.1 en la prueba de tamaño (`n4c4`, 13 corridas con las tres señales, y `normal`, 20) y 28.7 [25.6, 31.5] contra 36.0 en las corridas de la sección 35 (48 y 221). En su prueba de tamaño (40.1), pedir 0.12 veces las conexiones deja al 73 % de los sensores sin motor (3.2 s) y pedir 4 veces las neuronas con las mismas conexiones, al 76 % (3.0 s). La red normal pierde 14 % (37.1 s).
5. *Agregar una neurona no es inofensivo.* Una sola, tal como la pone el programa, deja 0.65, 0.87 y 0.95 del examen; tres, 0.37, 0.67 y 0.81. Hay una forma que no cuesta nada ni con treinta: no apagar la conexión vieja y darle peso de salida 1 (0.99, 0.99 y 0.97).
6. *El daño inmediato no distingue robots.* El orden es el mismo en los tres (mover pesos, borrar conexión, agregar neurona). Un premio que mira al hijo recién nacido ve lo mismo en los tres: es otra forma de ver por qué el AOS sin estado hace lo mismo en todos.
7. *En las cien mezclas* (sección 34; mirada, sin regla previa; `mias/az100_perdidos.py` y `curva_perdidos.py`). Cuántos sensores pierde una mezcla explica 46 de cada 100 partes de lo que la separa de las otras en el péndulo, 34 en Hopper y nada en Walker2d, prediciendo siempre mezclas que no vio. Con dos semillas por mezcla, lo que no es azar llega a unas 70 en el péndulo y 39 en Hopper: ahí es casi todo. En Hopper la parte de conexiones directas que queda explica menos (16): lo que importa son los sensores. Pierden 4 o más de cada 10 sensores 118 de 300 corridas del péndulo, 64 de 300 de Hopper y 13 de 300 de Walker2d.
8. *Son dos cosas a la vez.* El péndulo pierde más sensores y además los necesita más: con más de 6 de cada 10 perdidos conserva 0.14 a 0.16 de lo que rinde sin perder ninguno; Hopper, 0.42 a 0.54.
9. *A tres de cada cuatro corridas del péndulo que fracasan les falta una de tres señales, y de las que pierden una fracasan 90 a 98 de cada 100* (24 dic, 16:43; `entradas/mias/falla_y_senal.py`, y antes otro programa con otro lector, `entradas/literatura/comprobaciones/tres_senales.py`). Son las del punto 2: el ángulo entre las dos barras y las dos velocidades de giro. En las cien mezclas fracasan 221 de 380 redes (menos de 18.2 s): a 75 de cada 100 les falta alguna; de las que no fracasan, a 2. Sin alguna dan 4.9 s y con las tres 26.3. Desde las 10 peores mezclas, 78 y 2 de cada 100; 5.0 y 31.2 s. Con el mismo número de conexiones (15 a 19 de 36) la diferencia sigue: +17 s [+12, +24] en las cien mezclas. Por método, redes que conservan las tres: mezcla mala 10 %, repartir parejo 56, NEAT estándar 90, AOS sin estado (AP) 96, Q-learning y Optuna 100. Figura `results/figs_azar100/tres_sensores.png`. *Al lado:* la versión de tres señales se eligió después de mirar (con cuatro no pasó en las 10 peores); una regla lineal con esas tres señales y la velocidad del carro aguanta los 50 s en 100 de 100 comienzos, y sin cualquiera de las tres se cae.
10. *Por eso «6 de cada 10 sensores» (60.4) no es lo que pide la tarea:* es la parte con que la *selección* alcanza a conservar las tres. Dejando 6 de cada 10 conexiones al azar, las tres siguen enteras (sus dos sentidos llegan a un motor, como en el punto 9) en sólo 36 de cada 100 redes, y hacen falta 9 de cada 10 para llegar a 94; las redes que evolucionaron con 5 a 6 de cada 10 las conservan en 93 de 102. Y «Hopper y Walker2d aguantan perder conexiones» hay que escribirlo entero: la *evolución* encuentra otra red que no las usa; una red ya hecha se cae en los tres (punto 1).

*Al lado, siempre.* Perder alguna de las seis explica cerca de un tercio de lo que le falta a repartir parejo en el péndulo (con las seis conectadas da 22 a 23 s, no 36). Los puntos 3 y 4 son cuentas sobre corridas ya hechas, sin regla previa. Falta la prueba de causa (sección 61). Poner seis motores cambia dos cosas a la vez: cuántas conexiones tiene cada sensor y el tamaño de la red (108 conexiones en vez de 36). Por eso va con «ningún sensor suelto», que cambia sólo lo primero.

### 60.6 Tercera predicción para la prueba de tamaño de Hopper y Walker2d (escrita el 24 dic 2026, 15:44, con 3 de sus 360 corridas terminadas y ninguna abierta)

Se agrega a las lecturas de la 60; no reemplaza a ninguna. Un sensor «se perdió» si no tiene ninguna conexión encendida y con peso a un motor.

1. *La cuenta.* En los brazos `c050`, `c025`, `c012`, `q050`, `q025` y `q012` de los dos robots, los sensores perdidos son (1 − *f*) elevado a los motores, con un error medio de 5 puntos o menos. Espero 0.9. Con las *f* que tuvo el péndulo: Hopper 3, 18 y 40 % (`c`), 2, 19 y 53 % (`q`); Walker2d 0, 3 y 16 %, 0, 4 y 28 %.
2. *El orden.* En `c012`, la parte del examen de `normal` que se conserva es mayor en Hopper que en el péndulo (0.09) y mayor en Walker2d que en Hopper, cada diferencia con el intervalo de 97.5 % sobre 0. Espero la primera con 0.95 y la segunda con 0.45.
3. *¿Sensores o conexiones?* Se usan dos curvas del péndulo, una por sensores perdidos y otra por conexiones directas que quedan (rectas entre sus brazos `normal`, `c050`, `c025` y `c012`), para anticipar lo que conservan los brazos `c` de Hopper y Walker2d. Se dice «lo que importa son los sensores que se pierden» si la primera se equivoca al menos 0.15 menos en promedio. Espero 0.85.
4. *Hopper también tiene sensores sin reemplazo* (altura y velocidad de avance, en su sentido negativo; 60.5 y la revisión). Juntando `c012`, `q025` y `q012`: las redes que perdieron alguno de los dos rinden 0.75 o menos que las que los conservan, con el techo del intervalo de 95 % bajo 0.95. Espero 0.6.

*Cómo se lee* (24 dic, 16:23, con 4 de las 360 terminadas y ninguna abierta): `analysis/tamano_hilos.py`, exportar en xi y leer aquí; se niega si falta una corrida. En el péndulo repite los números ya leídos. Con datos inventados en que el examen depende sólo de cuántas conexiones quedan, el punto 3 no se cumple nunca (0 de 16) y el 2 casi nunca (1 de 32), pero el 4 se cumple en 3 de 16, porque las redes que pierden esos sensores también tienen menos conexiones. Por eso el 4 se escribe sólo si además, dentro de al menos dos de los tres brazos, las redes sin alguno de los dos rinden menos que las que los tienen; si no, «puede ser la cantidad de conexiones y no esos dos sensores».

### 60.7 Con qué red termina la corrida va junto con quién gana en el péndulo y en Walker2d; en Hopper no alcanza (17:13 del 24 dic 2026; descripción, con una comprobación escrita antes de medir y predicciones para lo que falta)

**Tres clases,** medidas en la población final, con definiciones que ya existían: *le falta un sensor* (más de la mitad de sus redes sin alguna de las entradas sin reemplazo: péndulo 4, 5 y 12 a 15; Hopper 1 y 11; Walker2d ninguna), *llena* (los tiene y pasa de 32 neuronas ocultas) y *sana* (los tiene y no pasa de 32).

| 10 peores mezclas y líneas de referencia, corridas enteras | le falta un sensor | llena | sana |
|---|---|---|---|
| péndulo: examen (fracasan, de cada 100) | 10.5 s (77) | 28.7 (15) | 36.1 (1) |
| Hopper | 6.1 m (59) | 10.7 (12) | 12.9 (6) |
| Walker2d | nunca pasa | 8.3 m (31) | 11.4 (6) |

| de cada 100 corridas, cuántas terminan sanas; examen | mezcla mala | repartir parejo | NEAT estándar | AOS sin estado (AP) | AOS con estado (Q-learning) | Optuna |
|---|---|---|---|---|---|---|
| péndulo | 0; 2.8 s | 0; 16.5 | 0; 25.4 | 90; 36.9 | 100; 38.6 | 100; 36.0 |
| Hopper | 0; 6.0 m | 60; 13.4 | 0; 10.8 | 74; 12.3 | falta | 100; 13.5 |
| Walker2d | 10; 8.0 m | 94; 11.7 | falta | 60; 10.4 | falta | es repartir parejo |

- *Por qué el AOS sin estado (AP) le gana a repartir parejo sólo en el péndulo:* repartir parejo ya deja sanas 60 de cada 100 redes en Hopper y 94 en Walker2d; en el péndulo, ninguna. *En Hopper esto no basta:* aun entre las corridas que terminan sanas, el AOS sin estado (AP) rinde 1.5 m menos que repartir parejo [−2.8, −0.3] (37 y 30 corridas). Y en Walker2d el AOS sin estado llena de ocultas 40 de cada 100.
- *En las cien mezclas* (200 medias corridas por robot): péndulo 8.7, 21.5 y 31.8 s; Hopper 8.2, 11.5 y 13.0 m; Walker2d 7.6 y 9.4 m. De las que fracasan no tienen ninguno de los dos daños 2 de 103, 1 de 13 y 20 de 51: en Walker2d falta explicar cerca de la mitad.
- *En el rescate* (datos de entrenamiento, sección 59) pasa lo mismo, en el péndulo y en Hopper.

**El mismo orden en 2669 corridas de noviembre con población 20** (la búsqueda de 37 AOS sin estado, `F1P20`, y la fase 2, `F2P20`; lo que se esperaba quedó escrito en el cuaderno a las 17:11, antes de medir). *Corregido el 25 dic, 23:59: el título decía «campañas que no se usaron para armarlo» y no es así.* Las 2669 están entre las 5863 redes de la sección 60, de donde salió el corte de 32 neuronas ocultas. El orden de las clases se predijo antes de medirlo, pero no es una comprobación con corridas aparte.
- *El orden de las clases se cumple en las seis:* péndulo 13.3 < 26.4 < 30.7 y 12.2 < 32.6 < 36.1 s; Hopper 7.5 < 8.6 < 11.0 y 7.0 < 9.5 < 13.2 m; Walker2d 9.4 < 9.9 y 10.0 < 11.8 m.
- *Entre brazos, la parte de redes sanas y el examen.* Se esperaba una correlación de +0.6 en el péndulo y +0.4 en los otros. En `F2P20` se cumple: +0.81, +0.74 y +0.58. En `F1P20` **no se cumple**: +0.38, +0.24 y +0.09, por las cuatro variantes UCB, que terminan sanas y rinden 1 a 5 porque muchos de sus hijos nacen sin mutar (defecto anotado el 22 dic). Sin ellas, +0.84, +0.64 y +0.55; esto último se miró después. Las corridas que terminan con la red sana rinden más en promedio, pero eso no basta (las cuatro UCB terminan sanas y rinden 1 a 5) ni hace falta siempre: en el péndulo las llenas promedian 26 a 33 s.

**Con la red sana, casi da lo mismo con qué método se eligieron los operadores, salvo dos casos** (17:17; mirado sin regla previa, con corridas que ya estaban). La tabla deja fuera a las cuatro variantes UCB; con ellas, entre las sanas, son 9.6 s, 2.4 m y 2.8 m. Y el AOS sin estado (AP) rinde menos que repartir parejo también entre las sanas: en Hopper −1.5 m [−2.8, −0.3] desde las 10 peores y −1.3 [−2.9, +0.5] en `F1P20`; en Walker2d −1.0 [−2.8, +0.8] y −2.6 [−4.5, −0.6]. Desvío entre métodos, descontado el azar de las semillas:

| | todas las corridas | sólo las que terminan sanas | azar entre semillas |
|---|---|---|---|
| péndulo (84 métodos de noviembre) | 9.4 s [8.1, 10.5] | 1.7 [−0.6, 3.0] | 4.8 |
| Hopper (84) | 1.8 m [1.3, 2.2] | 0.5 [−0.4, 0.8] | 3.1 |
| Walker2d (75) | 1.6 m [1.3, 1.9] | 1.2 [0.9, 1.5] | 3.4 |

En las cien mezclas pasa lo mismo: entre las que terminan sanas, el desvío entre mezclas no se distingue de cero en ningún robot. *Lectura:* en el péndulo y en Hopper lo que un AOS puede ganar es dejar la red sana, y después de eso no queda casi nada que elegir; por eso ninguno pasa de lo que da la mejor mezcla fija. En Walker2d queda algo más (1.2 m entre métodos) que todavía no tiene explicación. *Pista sin confirmar:* entre las sanas de noviembre, las que más usaron «cambiar el signo de una conexión» rinden más en Hopper (de 12.0 a 13.5 m por cuartos) y en Walker2d (de 10.0 a unos 12), y es lo que pide el Q-learning entrenado desde el inicio en esos dos robots; pero en las ramas controladas, con la misma población y ese operador al triple o a un tercio, no se ve (−1.1 ± 1.0 y +0.4 ± 0.7 m). Lo dirá `P10rlqn`.

**Predicciones para lo que falta** (0 corridas leídas): en Walker2d, NEAT estándar termina llena en 90 o más de cada 100 corridas y rinde menos que la mejor mezcla fija (`P10ref_walker`). El Q-learning desde el inicio (`P10rlqn`) y AP con el tamaño dentro del premio (`P10premio`) terminan sanas en Walker2d más que las 60 de AP, y rinden 11 a 12 m y no más: el techo lo pone repartir parejo. Una red sana rinde más que una que no lo es en las dos pruebas del rescate y en la de tamaño de xi.

**Alcance.** Va junto con, no prueba causa: una red que no aprende también puede quedar dañada porque nada la protege. La causa la deciden la prueba de tamaño (sección 40) y la de motores y sensores (sección 61). Los sensores sin reemplazo del péndulo salieron de redes anteriores (octubre y noviembre) y pasaron una regla escrita antes de abrir las de las cien mezclas y las 10 peores (`logs/trabajo/entradas/golpe/regla3.md`: 5.3 s sin alguno contra 19.4 con todos); esta frase decía lo contrario hasta el 25 dic, 23:59. El corte de 32 salió del péndulo, y contar tres señales en vez de cuatro se decidió mirando también estas corridas. Figuras: `results/figs_azar100/redes_sanas.png` y `redes_sanas_viejas.png` (`analysis/fig_redes_sanas.py`; datos en `results/red_final_*.csv`).


## 61. ¿El péndulo se hunde porque cada sensor cuelga de sólo dos neuronas de motor? Dos pruebas de causa (escrita el 24 dic 2026, 18:34, con 0 de sus 600 corridas lanzadas)

**Pregunta.** Con las cien mezclas (sección 34) se hunden 103 de 200 corridas del péndulo: dan menos de 18.2 s, la mitad de los 36.4 de Optuna. La 60.5 propone por qué: cada sensor cuelga de dos neuronas de motor; al borrar conexiones se queda sin ninguna, y seis de las 18 entradas no tienen reemplazo. Falta saber si perderlas hunde a la red, o si es al revés: la red que no aprende las pierde porque nada las protege.

**Lo que ya se ve en esas 200 corridas** (mirado sin regla previa). *«Le falta alguna»* quiere decir siempre lo mismo: en la generación 750, a 10 o más de sus 20 redes les falta conexión directa, encendida y con peso, en alguna de las seis.
- A 89 corridas les falta alguna y se hunden 77; de las otras 111, 26. Con la misma mezcla pasa igual: en 31 mezclas le falta a una semilla y a la otra no, y se hunden 21 contra 8.
- Con un número parecido de conexiones, que falte alguna suma 40 hundidas de cada 100 (intervalo de 95 %, 23 a 57).
- De las 100 que terminan bajo 18.2 s en los episodios reservados, 98 nunca habían pasado de ahí: más que hundirse, no despegan.
- No alcanza para todo: a 21 de las 103 no les faltó ninguna, ni en la 750 ni al final. Terminan infladas (339 neuronas ocultas de mediana, contra 2 en las que no se hunden).

**Los dos cambios** (binario R15; apagados, los mismos números que R14).
- *A, más neuronas de motor* (`--motor-copias 3` o `6`). Cada una existe tres veces (6 en total) o seis (12) y la orden es el promedio de las copias. La red parte con 108 o 216 conexiones, no con 36.
- *B, ningún sensor suelto* (`--sensor-atado`). Las dos neuronas de siempre, pero ningún operador ni cruce puede quitarle a un sensor su última conexión directa encendida. Su peso sí puede llegar a 0.
- *Ninguno lo evita del todo.* Sin robot les falta alguna a 73 de cada 100 corridas sin cambio, a 19 con A de 6, a 5 con A de 12 y a 20 con B.

**Corridas: 600.** Péndulo, media corrida, todo como en la sección 34, con puntos de control cada 375 generaciones (`data/ciclo/MOTORES_idp.txt` y `MOTORESref_idp.txt`).

| cambio | mezclas | semillas | corridas |
|---|---|---|---|
| A de 6 | las cien | 801 y 802 | 200 |
| A de 12 | las cien | 801 en las impares, 802 en las pares | 100 |
| B | las cien | 801 y 802 | 200 |
| A de 6 | repartir parejo | 801 a 840 | 40 |
| A de 6 | Optuna; AOS sin estado (AP) desde repartir parejo | 801 a 820 | 40 |
| ninguno | AOS sin estado (AP) desde repartir parejo | 801 a 820 | 20 |

Sin cambio ya están las cien mezclas (801 y 802), repartir parejo y Optuna (801 a 840). Se lee una sola vez, con todas terminadas (`analysis/motores.py`, que se niega si falta una); mientras corren sólo se cuenta cuántas van. La que se corte se relanza igual. Al probar el programa se vieron unas pocas corridas cortas, con otras semillas: no entran.

**Antes de leer se comprueba.**
- R15 apagado repite exactas cuatro corridas del filtro, y en B ninguna red guardada tiene un sensor sin conexión directa encendida. Si algo de esto falla, no se lee y se arregla el programa.
- Con A de 6 y con B, las corridas a las que les falta alguna bajan de 45 a 25 de cada 100 o menos. El cambio que no lo cumpla no cuenta para los sensores.

**Regla.** Cada mezcla se compara consigo misma, con y sin el cambio; el intervalo sale de sortear mezclas. A junta sus 300 corridas.
1. *«Baja»*, para A y para B por separado: el intervalo de 97.5 % de la diferencia queda entero bajo 0. Hoy se hunden 52 de cada 100; con 42 o menos en A y 41 o menos en B se cumple casi siempre.
2. *«Es la causa principal»*: además, en los dos cambios se hunden menos de la mitad que hoy (77 de 300 o menos en A y 51 de 200 o menos en B).
3. *«Más neuronas ayudan también por otra cosa»*: A se hunde menos que B, con el intervalo de 95 % bajo 0, y a B no le falta alguna en más de 5 corridas de cada 100 más que a A. Que A baje y B no, solo, no basta: puede pasar hasta 1 de cada 5 veces aunque todo sea por los sensores.
4. *AOS sin estado (AP)*: «con seis neuronas hace menos falta» si se cumplen las dos: su ventaja sobre repartir parejo (hoy cerca de ×2.4) baja, y repartir parejo rinde más que hoy. Cada una con su intervalo de 95 %, sorteando semillas. Si sólo baja la ventaja, se escribe eso: que baja, pero no porque repartir parejo mejore.
5. *Umbral*: en A se repite el punto 1 usando para sus 300 corridas la mitad de lo que dé Optuna con 6 neuronas. Si cambia la respuesta, se escribe «depende del umbral».

**Qué espero.** Si todo pasa por los sensores, de cada 100 se hunden 41 con A de 6, 38 con A de 12 y 35 a 39 con B. Las 10 peores mezclas se siguen hundiendo con A de 6 (unas 8 de cada 10): borran tanto que pierden los sensores igual. Probabilidades: baja A, 0.70; baja B, 0.65; causa principal, menos de 0.05; punto 3, 0.15; punto 4, 0.55.

**Qué se escribe.**
- *Bajan las dos:* «perder sensores es parte de la causa», con cuántas dejan de hundirse de cada 100. Con el punto 2, «la causa principal». Con el 3 se agrega «y más neuronas de motor ayudan también por otra cosa».
- *Baja A y B no:* con el 3, «con más neuronas de motor se hunde menos, por algo más que conservar los sensores; que perderlos hunda no queda probado». Sin él, «se hunde menos, y no se sabe si es por los sensores».
- *Baja B y A no:* «perder sensores es parte de la causa, según B; con más neuronas de motor no se notó». No sirve para explicar a Hopper ni a Walker2d.
- *No baja ninguna:* «perder sensores acompaña al hundimiento; no hay prueba de que lo cause». La 60.5 queda como descripción y sale del guion de la tesis.
- *Si un cambio no pasó la comprobación,* los puntos 2 y 3 no se usan y de ese cambio sólo se dice si se hunde menos, «y no se sabe por qué». Sin A, la frase sale sólo de B («según B»). Sin B, lo más que se escribe es «se hunde menos, y no se sabe si es por los sensores». Sin ninguno, «la prueba no sirvió para esta pregunta».

**Siempre al lado.**
- *A cambia varias cosas a la vez:* más conexiones por sensor, red más grande y orden promediada. Aquí no se separan.
- *B también:* obliga a guardar 18 conexiones y cambia la mezcla que se aplica de verdad. En la peor (m092), borrar conexión baja de 50 a 30 de cada 100 cambios.
- *Los dos dejan más conexiones:* la prueba no separa del todo perder sensores de quedarse con muy pocas conexiones.
- *La suerte de la semilla no entra en el intervalo:* A puede salir «baja» de 3 a 8 de cada 100 veces sin hacer nada. B, 1 o 2, porque parte de las mismas redes que hoy. Por eso ninguna frase dice que perder sensores sea causa sin que baje B.
- *No es toda la diferencia entre robots:* bajo la mitad de la mejor referencia de cada uno quedan 13 de 200 corridas en Hopper y 51 de 200 en Walker2d, que tiene 12 neuronas de motor y sólo 4 % de sensores sueltos.
- *Es media corrida:* la pérdida puede llegar más tarde en vez de no llegar. Se muestra cuántas van bajo 18.2 s en cada punto de control, y cuántas dejan de hundirse por cada 10 a las que deja de faltarles alguna (si es por los sensores, unas 4).
- *Es para explicar:* no es el controlador de la tesis ni cambia el fenotipo congelado.

**Un segundo daño que esta prueba también toca, anotado antes de leer (24 dic 2026, 20:14; 0 de las 600 corridas terminadas).** Las redes nacen con las neuronas de motor de un mismo tipo (RS, disparo regular) y el operador «cambiar el tipo» las puede volver de otro. Lo encontró un agente mío en las cien mezclas; lo repetí con una regla escrita antes (`neat-snn/logs/trabajo/motores_tipo/regla.md`) en 4361 corridas viejas del péndulo con el controlador de la tesis, ninguna de las cien.

| péndulo, red final | 150 redes | 20 redes |
|---|---|---|
| las dos neuronas de motor de fábrica | 32.8 s (1995 corridas) | 29.6 s (1758) |
| una cambiada | 24.6 s (125) | 22.6 s (372) |
| las dos cambiadas | 16.5 s (10) | 14.0 s (101) |

- *Dentro de un mismo brazo y a igual tamaño de red,* tener las dos cambiadas va con −8.7 s [−12.0, −5.6] y −7.4 s [−9.1, −5.8].
- *En los otros robots no se repite parejo:* Hopper −1.2 m [−2.0, −0.4] con 20 redes y +0.4 [−0.4, +1.2] con 150; Walker2d +0.9 [−0.3, +2.0] y −0.8 [−1.6, +0.1]. Lo que se había visto a favor en Walker2d (+3.4 m) no se sostiene.
- *Qué tiene que ver con esta prueba:* con A cada neurona de motor es una de tres o de seis, así que cambiar una pesa menos. B no protege el tipo. Entonces A puede ayudar por esto además de por los sensores, que es el punto 3 de la regla.
- *Lectura secundaria, no cambia la regla ni las frases:* cuántas se hunden según falte o no un sensor y según haya o no un motor cambiado. *Predicción:* en B, entre las corridas a las que no les falta ningún sensor, se hunden más las que tienen algún motor cambiado (0.8).
- *Es una relación, no una causa probada:* una red que ya iba mal también conserva cualquier cambio, porque nada lo castiga.

*Puesta aquí y mandada a la cola el 24 dic 2026, 18:43,* con 0 de las 600 corridas empezadas. La escribió, programó y revisó un trabajo de cuatro agentes; el último encontró siete fallas en la regla y en el lector, todas corregidas antes de lanzar, y tres límites del diseño que quedan declarados arriba.

## 62. Cambiarle la señal al AOS: premiar una red sana (escrita el 24 dic 2026, 17:26, y corregida a las 17:33; las dos veces con la prueba de la sección 59 sin abrir y 0 corridas de lo que sigue)

**Por qué.** El autor (23 dic): el AOS sin estado hace lo mismo en los tres robots porque no recibe una señal que le sirva; ¿qué se le puede cambiar? Lo medido el 24 da una respuesta concreta. (1) El premio de siempre, «el hijo rinde más que su padre», no distingue a los operadores: en redes peladas del péndulo aciertan 25 a 28 de cada 100 hijos con cualquiera de los que importan, y AP vuelve a conectar los sensores en 10 de cada 100 poblaciones (rama H6). (2) Lo que más pesa en el resultado es con qué red termina la corrida: que no le falte un sensor y que no se llene de neuronas (60.7). (3) Eso se lee en la red misma, sin simular nada y sin ruido, justo antes y justo después de aplicar el operador.

*Qué se corrigió después de la primera versión.* La primera versión sólo le sumaba la señal nueva al premio de siempre. Una revisión independiente de la 60.7 mostró que ese premio, además, estorba en dos robots: aun entre las corridas que terminan con la red sana, AP rinde menos que repartir parejo en Hopper (12.9 contra 14.4 m) y en Walker2d (10.9 contra 11.9); en el péndulo no (38.2 s). Por eso el brazo principal pasa a usar *sólo* la señal nueva, y con la red sana reparte parejo entre los operadores que no la dañan.

*Antecedente, agregado a las 17:50 (sección 59 sin abrir).* No es la primera vez que un Q-learning tabular aprende aquí dentro de la corrida con un premio sacado de la red. El 23 de diciembre corrió en el péndulo `aprendeq` (40 medias corridas; piloto de la sección 53): premio por acercar la red a su tamaño pedido. Rindió 31.2 s [28.7, 33.5], igual que el controlador `aprende` (+0.7 [−2.2, +3.3]) y menos que una mezcla corregida a mano (−4.3 [−7.5, −1.3]). Se cuenta como una versión más en la tabla de la sección 58. *Lo que cambia ahora:* cuenta los sensores que quedaron sueltos, no sólo el tamaño, y con la red sana reparte parejo en lugar de volver a la mezcla con que partió. *Lo que no cambia:* el premio persigue lo mismo que aquel controlador, que la red no se salga de su tamaño; el autor descartó el controlador. El algoritmo es Q-learning tabular de los libros, y eso se dice junto con lo anterior.

**La señal nueva.** *Daño de una red* = sensores que ya no llegan a ningún motor + neuronas que sobran (las que pasan de 1.25 veces las iniciales, el mismo corte del estado de la sección 59). *Premio de un operador* = lo que baja el daño de la red de ese hijo al aplicarlo; si sube, es negativo. No dice qué operador usar: eso lo aprende. No usa nada del robot, no necesita corridas previas y lleva los mismos números en los tres. Es de la familia del *premio guía* (reward shaping; Ng, Harada y Russell, 1999).

**Tres brazos.**

| brazo | qué es | premio | mira el estado |
|---|---|---|---|
| `qsana` (principal) | **AOS con estado:** Q-learning tabular que aprende dentro de la misma corrida. Una tabla de 4 filas y 11 columnas; las filas son dos preguntas: ¿hay algún sensor suelto?, ¿sobran neuronas? Los hijos se reparten por softmax: a igual valor, igual parte | sólo la señal nueva | sí |
| `bsana` | su gemelo: la misma tabla con una sola fila | sólo la señal nueva | no |
| `apsana` | AP, el AOS sin estado de la tesis, sin tocarle nada más | el de siempre + la señal nueva | no |

*Números de la tabla:* se fijan una sola vez en NEAT sin robot (puntaje al azar), entre ocho combinaciones declaradas: paso de aprendizaje 0.1 o 0.02, temperatura 0.2 o 0.1, descuento 0.9 o 0. Gana la que deje sanas más redes en el robot que salga peor; a menos de 5 puntos de la mejor se prefiere 0.1, 0.2 y 0.9, que son los del Q-learning de la sección 57 y el reparto más suave. (Con descuento 0.9 y sólo cuatro filas la tabla podría aprender a llenar la red para después cobrar por vaciarla; por eso se prueba también 0.)

**Lo que queda por fijar antes de lanzar, sin mirar la prueba de la sección 59:** si «llega a un motor» se cuenta por conexión directa o por cualquier camino (lo deciden las redes viejas: la definición que mejor separa los exámenes) y que los brazos mantengan y reparen la red en NEAT sin robot. Si ahí no lo logran, no se lanza y se escribe.

**Prueba A, proteger desde el inicio.** Las 10 peores mezclas de cada robot, 5 semillas de cada una, corridas enteras, las mismas semillas de las secciones 35 y 57. Unidad, la mezcla; promedio de los 10 logaritmos; intervalo t de 97.5 %.

**Prueba B, rescatar a mitad de corrida.** Las 120 poblaciones de cada robot de la sección 59, con sus mismas semillas; examen del mejor campeón posterior al cambio; diferencia dentro de cada población, promedio por mezcla, intervalo t de 99 %, porque por esas poblaciones ya pasan otras versiones. En dos vueltas, como en la 59: nada a favor con una sola.

**Prueba C, otras malas configuraciones** (agregada a las 17:35, con la sección 59 sin abrir). Las dos de la sección 39: sin operadores que borren, como el NEAT de 2002, y red inicial rala, con una sola entrada conectada. Los tres brazos, semillas 1371 a 1380, medias corridas. Primero el péndulo, cuyos rivales ya corrieron en xi (repartir parejo 24.9 y 2.1 s; AP 6.3 y 11.6; las tasas de NEAT 2002, 13.1 y 2.6; no tocar la estructura, 34.7 y 0.6); después Hopper y Walker2d, con repartir parejo, AP y las tasas de NEAT 2002 al lado.

**Prueba D, Ant** (misma hora): el robot que no se usó para diseñar la señal. Sólo si `qsana` pasa la regla 1. 20 redes, 7500 generaciones, semillas 701 a 710, cada una en la máquina donde corrieron sus rivales (sección 33).

**Regla.** Decide `qsana`; los otros dos brazos explican.
1. *«Aguanta en los tres robots»* (prueba A; pide más que «no se hunde», que en toda la tesis es quedar en la mitad de la referencia o más): en cada robot, el intervalo de `qsana` sobre la mejor referencia (péndulo 36.0 s, Hopper 13.5 m, Walker2d la mejor de sus líneas de `P10ref_walker`) queda entero sobre 0.80. Al lado va lo que dan AP, repartir parejo y NEAT con las tasas estándar con la misma cuenta.
2. *«Le gana al AOS sin estado de hoy»* (prueba A): `qsana` entero sobre AP; por robot, y los tres juntos como en la regla 7 de la sección 59. Igual contra repartir parejo y contra NEAT estándar.
3. *«Rescata»* (prueba B): punto 2 de la regla de la 59 (le gana a seguir igual y recupera al menos la mitad de lo perdido) y además le gana a AP.
4. *«Hace falta mirar el estado»*: `qsana` entero sobre `bsana` en alguna de las dos pruebas. *«No hace falta: bastaba la señal»*: el intervalo cabe en ±10 % en las dos. Si no, «no se puede decir».
5. *«Al AOS sin estado de la tesis le faltaba la señal»*: `apsana` entero sobre AP en la prueba B. *«El premio de siempre estorba»*: `bsana` entero sobre `apsana` en la prueba A.
6. *«No hacen falta corridas previas»*: `qsana` contra el Q-learning entrenado de la sección 59 (260 medias corridas por robot) cabe en ±10 % de N, o queda arriba.
7. *El mecanismo,* siempre: qué parte de las redes finales termina sana (60.7) y cuántas poblaciones recuperan los sensores sin reemplazo, brazo por brazo. Si el examen sube y la red no termina más sana, la explicación está mal y se dice.
8. *«Un solo método no se hunde en ninguna de las cuatro situaciones»* (10 peores mezclas, red ya dañada, sin operadores que borren, red inicial rala): el promedio de `qsana` queda en la mitad de la referencia o más en todas las casillas que se corran, y se dice cuáles son. *«Es el único»* sólo si AP, repartir parejo y las tasas de NEAT caen bajo la mitad en alguna.
9. *Ant:* «también aguanta en el robot que no se usó para diseñarla» si el intervalo de `qsana` sobre repartir parejo, sorteando las 10 semillas, queda entero sobre 0.80.
10. Cada robot se lee cuando está completo.

**Predicciones** (antes de abrir nada). Prueba A: `qsana` 34 a 38 s, 13 a 14.5 m y 11.3 a 12.3 m; `bsana`, lo mismo ±5 %; `apsana` 36 a 39 s, 12.3 a 13.3 m y 10.5 a 11.5 m. Aguanta en los tres: `qsana` 0.7, `apsana` 0.6. Le gana a AP en los tres juntos: 0.45; en el péndulo solo, 0.05. Prueba B: `qsana` 18 a 24 s (contra 3 a 6 de AP), 9 a 12 m y 9 a 11.5 m; rescata: 0.85, 0.5 y 0.4. Mirar el estado: empate en los tres, 0.75, porque las 20 redes de la población se dañan juntas y un AOS con memoria corta alcanza a darse cuenta. Prueba C, péndulo: `qsana` 28 a 36 s sin operadores que borren y 20 a 30 s con la red rala; no se hunde en ninguna de las cuatro situaciones del péndulo, 0.75. Prueba D: igual que repartir parejo, y aguanta, 0.8.

**Al lado del resultado, siempre.** (a) La señal se diseñó después de ver por qué fallan las redes en estos tres robots, así que en ellos no es una prueba a ciegas. Por eso, si pasa la regla 1, se prueba tal cual en Ant, que no se usó para nada de esto. (b) Una tabla o una mezcla fija escrita por quien ya sabe qué le pasa a la red y qué hace cada operador puede empatar; lo que se gana es no tener que saberlo. (c) En una tarea que necesite muchas neuronas ocultas el corte de 1.25 podría estorbar; en las 41 tareas revisadas casi nunca hacen falta. (d) No se espera que le gane a la mejor mezcla fija: con la red sana casi da lo mismo el método (60.7). (e) `qsana` usa la mezcla de partida sólo en la primera generación: en la prueba A las diez mezclas malas le aportan sobre todo semillas distintas, y lo que se mide es si sus propias reglas bastan. (f) El antecedente `aprendeq` y lo que rindió.

**Costo,** en horas-hebra: prueba A, unas 2900; prueba B, unas 8900 con las dos vueltas; prueba C, unas 100 en el péndulo y 1500 en los otros dos, con sus rivales; prueba D, unas 600. Orden: prueba B y prueba C en el péndulo, prueba A en los tres, y lo demás detrás. Cuenta como tres versiones más en la tabla de la sección 58, declaradas antes del 28 de diciembre.

### 62.1 Lo que se corre de verdad (escrita el 24 dic 2026, 22:38, con 0 corridas de la sección 62, y con la 59 del péndulo y la 63 entera ya leídas)

**Por qué hay otra versión.** Antes de lanzar se revisó el programa (binario R16, aprobado a las 20:28), la señal con redes viejas y con NEAT sin robot, la literatura y este mismo texto (`logs/trabajo/sana/`). Lo de arriba se deja como estaba, con sus predicciones; donde choquen, vale esto. El programa que escribe las corridas, las exporta y las lee es `analysis/sana.py` (md5 `ac2fb02c40ba74e5a5eb21ba62e1706b`). Pasó 76 casos inventados con respuesta conocida y, en xi, 28 corridas cortas y 22 pruebas del exportador. Las 17 precisiones de su cabecera son parte de la regla. Copia de todo: `logs/trabajo/sana/final/`.

*Qué se había visto al escribirla.* La 59 del péndulo se leyó a las 19:06; la primera semilla de la 63, a las 20:36, y su mezcla fija que borra tanto como la tabla, a las 21:12. La segunda semilla de la 63 se leyó a las 22:22 (63.2): las predicciones de E estaban redactadas sin haberla visto y no se cambiaron. Ningún número de ellas eligió la señal ni los números de la tabla. Sí sirvieron para calcular qué diferencias se alcanzan a ver, para ponerle la máscara al AOS sin estado (AP), para agregar el brazo `fijac` y para ampliar la prueba E. NEAT sin robot partió de 20 de las 60 poblaciones de la primera vuelta de cada robot (semillas 801 y 802), con puntaje al azar: se miró sólo la red. Las pruebas con robot usaron 13 poblaciones del péndulo y 4 de Hopper, todas de otras mezclas. Por eso va siempre al lado la cuenta con la segunda vuelta sola.

**Dónde corre, y qué cambia por eso.** Toda la sección 62 corre en xi. La 59 del péndulo, la 63 y las 10 peores mezclas corrieron en mullo, que desde hoy no se usa. Las dos máquinas tienen procesadores distintos: la misma semilla puede terminar distinta, y lo que no debería cambiar es el promedio. Para no confundir el método con la máquina:

- *En B del péndulo (las dos vueltas) y en E (las dos semillas) corre también `seguir`,* que es seguir con la mezcla que traía la corrida, con las poblaciones, semillas y opciones de la 59 y la 63. La pregunta 1 («¿rescata?»), la puerta y S se leen contra ese, el de la misma máquina.
- *El `seguir` de mullo va al lado y sólo sirve de comprobación:* la misma corrida en xi menos en mullo, promedio por mezcla (por población en E), 99 %. Si el intervalo no incluye el cero, los brazos de mullo no se comparan con los de xi. Las preguntas 1 a 5 siguen en pie, porque usan sólo corridas de xi.
- *En A del péndulo corre `ap35`,* el AOS sin estado (AP) de la sección 35 repetido con sus mismas mezclas, semillas y opciones. Si su razón con el de mullo no incluye ×1 (97.5 %), las frases 1 y 2 de A no se escriben hasta repetir en xi la referencia que usan.
- *La confirmación de A corre entera en xi,* con su propio AP, `apc` y repartir parejo.

*Siguen siendo de mullo, y se dice al lado del resultado:* N, el nivel de empezar de nuevo (36.4 s, 12.6 m y 10.8 m); en A, la mezcla mala, repartir parejo, el AOS sin estado (AP) de hoy y las líneas de Optuna y de NEAT; en B del péndulo y en E, los brazos de la 59 y de la 63. *De xi son* los rivales de C en el péndulo (sección 39) y los de B en Hopper y Walker2d (su 59, que falta). *De las dos:* las líneas de referencia de Walker2d en A (`P10ref_walker`, 80 corridas) empezaron en mullo, van entre la generación 452 y la 6587, y hay que terminarlas en xi.

**Lo que se revisó antes de lanzar.**

1. *Sensor suelto* es el que no tiene ninguna conexión directa, encendida y con peso, a una neurona de motor. En 1778 redes viejas del péndulo, las 121 en que un sensor sin reemplazo llega sólo por neuronas ocultas rinden 10.8 s: cerca de las que lo perdieron (5.1) y lejos de las que conservan la conexión directa (26.1). En Hopper hay 8 redes así y no alcanzan para decidir; ahí manda la regla escrita antes de medir, que era «directo».
2. *La trampa del cruce.* Cuando la red está llena y ya no sirve, las 20 se caen igual y casi todos los padres empatan en puntaje: 95, 83 y 86 de cada 100 cruces en las poblaciones así de las 10 peores mezclas (26, 31 y 10 de las 60 de péndulo, Hopper y Walker2d). En un empate nuestro cruce le da al hijo los genes sobrantes de los dos, así que la neurona que se le borró a uno vuelve por el otro: el premio cobra en cada hijo y la red no se achica. Con robot, el Q-learning con la señal nueva no vació ninguna de 8 poblaciones llenas del péndulo en 623 a 1361 generaciones. Con la regla del código original de NEAT, que en un empate le da los de la red más chica (sección 38), vació las 8 en 530 a 787. El AOS sin estado (AP) de hoy con esa misma regla, ninguna. La revisión del programa lo repitió con otras semillas en 8 poblaciones, 3 de ellas las mismas, y en 900 generaciones vaciaron 0, 7 y 0. En Hopper vació 2 de 4 sin la regla y las 4 con ella. O sea, en el péndulo hacen falta las dos cosas; en Hopper la regla ayuda. ***Aquí la regla de empates del NEAT original es una prueba. Si entra a la tesis lo decide José.***
3. *Números de la tabla:* paso 0.1, temperatura 0.1, descuento 0.2, iguales en los tres robots. Los dos primeros ganan en NEAT sin robot con las dos reglas de empate. El descuento 0.9 queda fuera porque deja menos redes sanas (desde el inicio 56, 62 y 80 de cada 100, contra 77, 69 y 84 con 0) y porque desde 0.51 puede convenir llenar la red para cobrar después por vaciarla. Con 0, 0.2 y 0.5 da casi lo mismo (al rescatar quedan sanas 77, 70 y 71; 74, 71 y 75; 73, 73 y 71). Se usa 0.2, el de Zuo y Xue (2024), para conservar el término del estado que sigue. *Se nota muy poco:* contra 0, a lo más 1 de cada 100 hijos recibe otro operador. Se escribe «Q-learning tabular con descuento 0.2, que se porta casi como un bandido contextual»; no se escribe que planifica ni que mira a futuro. Ese valor no estaba entre los ocho declarados arriba; se declara ahora, antes de correr.
4. *De qué familia es la señal.* No es premio guía, como decía arriba: lo que prometen Ng, Harada y Russell (1999) vale cuando la guía se suma a otro premio, y aquí es el único. Es la forma que se usa con restricciones: el premio es cuánto baja la violación (Zuo y Xue, 2024; Ming y otros, 2024). Hay que citar además a NeatapticTS, una biblioteca de NEAT que premia al operador si la red quedó más grande, y a Igel y Kreutz (2003), un AOS sin estado que en una de sus tareas termina podando, porque el tamaño está en el fitness. No encontramos un trabajo que use qué sensores quedaron sueltos como estado o como premio.
5. *Dos arreglos del programa, iguales en los seis brazos que se comparan:* la regla de empates del NEAT original (`--tie-rule chica`) y la máscara (`--op-mask`), con la que a cada hijo se le sortea sólo entre los operadores que se le pueden aplicar. Así, entre esos brazos sólo cambia quién elige el operador y con qué señal. El AOS sin estado (AP) de la tesis no lleva la máscara, y por eso, en las 10 peores mezclas, cerca de 39, 27 y 17 de cada 100 hijos le nacen sin operador; alguien podría decir que su falla era ésa.

**Brazos.** Todos con el binario R16 (md5 `b83f9edd…`, comprobado también en xi).

| brazo | quién elige el operador | señal | mira el estado | qué pregunta contesta |
|---|---|---|---|---|
| `qsana` (decide) | **AOS con estado:** Q-learning tabular que aprende dentro de la corrida | nueva | sí | todas |
| `bsana` | su gemelo: la misma tabla con una sola fila | nueva | sólo en el premio | ¿sirve separar la tabla por estado? |
| `apsana` | AOS sin estado (AP) | la de siempre más la nueva | sólo en el premio | ¿le faltaba la señal al AOS sin estado? |
| `apc` | AOS sin estado (AP) | la de siempre | no | ¿bastaba con los dos arreglos? |
| `parejoc` | nadie: repartir parejo, que es `qsana` con la señal en cero | ninguna | no | ¿bastaba con olvidar la mezcla mala? |
| `fijac` | nadie: mezcla fija escrita a mano que borra tanto como la tabla (borrar neurona 0.55, agregar conexión 0.15, agregar neurona y borrar conexión 0.005, lo demás parejo) | ninguna | no | ¿hace falta una tabla que aprenda? |
| `qsanav`, sólo en B del péndulo | como `qsana`, con nuestro cruce de siempre | nueva | sí | ¿hace falta la regla de empates? |
| `atada`, sólo en A | la mezcla mala con dos prohibiciones: no soltar el último cable de un sensor (`--sensor-atado`) y no pasar de 1.25 veces las neuronas (`--max-hidden` 5, 7 y 11); lleva la regla de empates y no la máscara | ninguna | no | ¿basta con prohibir? |
| `seguir`, en B del péndulo, en la segunda vuelta de B de Hopper y Walker2d, y en E | nadie: la mezcla que traía la corrida, con nuestro cruce | ninguna | no | ¿hay de qué rescatar?; en el péndulo, ¿cambia algo la máquina? |
| `ap35`, sólo en A del péndulo | AOS sin estado (AP) de la sección 35, igual | la de siempre | no | ¿cambia algo la máquina? |

*Corregido a las 23:10, con 0 corridas de la sección 62:* la fila de `seguir` decía «sólo en B del péndulo y en E». También corre en la segunda vuelta de B de Hopper y Walker2d, como ya decían la tabla de pruebas y el programa: ahí las poblaciones son otras, y la 59 las usa para entrenar pero nunca las siguió con la mezcla que traían.

«Los seis» son los seis primeros. No corren `ssana` (con descuento 0.2, SARSA cambia el operador de a lo más 0.3 de cada 100 hijos) ni `reparac` (`fijac` es el mismo rival, más difícil).

*Aparte, `apm`:* el AOS sin estado (AP) de la 59 con la máscara y nada más, en las 120 poblaciones del péndulo. No es de esta sección. Comprueba la frase de la 59 «el AOS sin estado no rescata», y su resultado se escribe allá.

**Pruebas.**

| prueba | de dónde parte | brazos | corridas |
|---|---|---|---|
| A, proteger | desde cero, las 10 peores mezclas × 5 semillas, las mismas de las secciones 35 y 57, corridas enteras, los tres robots | `qsana`, `bsana`, `apsana`, `apc`, `atada`; en el péndulo, también `ap35` | 250 por robot; 300 en el péndulo |
| Taller (sección 58), para elegir versión | desde cero, las otras 15 mezclas malas × 2 semillas (3001 a 3030), medias corridas, los tres robots | `qsana` | 30 por robot |
| Confirmación de A (sección 58) | desde cero, las 10 peores mezclas × 10 semillas que nadie ha usado (las 6 a 15), corridas enteras, los tres robots | la versión que gane el taller, el AOS sin estado (AP) de hoy y repartir parejo; si gana `qsana`, también `apc` en Hopper y Walker2d | 300 en el péndulo; 400 y 400 |
| B, rescatar, péndulo | las 120 poblaciones dañadas de la 59, con sus mismas semillas, en dos vueltas | los seis, `qsanav`, `apm` y `seguir` | 540 y 540 |
| B, rescatar, Hopper y Walker2d | primera vuelta, las 60 poblaciones de la 59; segunda, 60 poblaciones dañadas de *otras* mezclas (31 y 37), que ya existen porque la 59 las juntó para entrenar; en Hopper, 58: fuera las dos que ya se usaron con robot (m024, semillas 801 y 806) | los seis; en la segunda, también «seguir» | 360 por robot, y 406 y 420 |
| C, otras malas configuraciones | sin operadores que borren, y red inicial rala; medias corridas; semillas 1371 a 1380 y 1531 a 1540, que la sección 39 guardó para ampliarla | `qsana`, `apsana`, `apc`, `parejoc`, `fijac` (sin los operadores que falten) | 200 en el péndulo; después los otros dos |
| D, Ant | igual que arriba, sólo si A pasa el punto 1 en los tres robots | `qsana` | 10 |
| E, el NEAT de siempre | las 40 poblaciones de la sección 63, dos semillas de cada una (8001 a 8040 y 8041 a 8080) | los seis y `seguir` | 560 |

*B se lanza en Hopper y en Walker2d sólo si, al leer la 59 de ese robot, repartir parejo no rescata.* Si rescata, ahí no queda nada que demostrar sobre la señal, y la frase es ésa: «basta con olvidar la mezcla mala». La segunda vuelta de esos dos se decide ahora, sin leer la primera; sólo se corta si en la primera `qsana` queda entero bajo `apc` o bajo `parejoc`. Los brazos de la 59 y la 63 llevan el cruce de siempre y, en el péndulo, corrieron en mullo: van al lado y no deciden.

**Cuatro palabras, siempre las mismas.** *Gana* o *pierde:* el intervalo queda entero de un lado (99 % en B, C y E; 97.5 % en A). *Da lo mismo:* ni gana ni pierde, y el intervalo de 95 % cabe en ±10 % (de N en B y E; de la razón en A). *No se puede decir:* todo lo demás, y se escribe el intervalo. Si gana y además cabe en ±10 %, se escribe «gana, por menos de 10 %». La unidad es la mezcla; en E, la población (promedio de sus dos semillas); en C y D, la semilla.

*Tres palabras más, para las medidas de la red.* «Llega» es alguna vez. «Termina», en las últimas 375 generaciones. «Recupera los sensores» o «las señales», en más de la mitad de las 20 redes de la población final; la clase de red (sana, llena, sin sensor) es también la de esa población.

**Regla de las pruebas B y E.** Diferencia dentro de cada población, intervalo t. S es seguir igual y N, empezar de nuevo. S, N, la puerta y «rescata» son los de la 59: le gana a seguir igual y recupera al menos la mitad de lo perdido. Nada a favor con una sola vuelta ni con una sola semilla de E. En B del péndulo y en E, «seguir» es el de xi, con las dos vueltas y las dos semillas.

| pregunta | gana | da lo mismo | pierde | no se puede decir |
|---|---|---|---|---|
| **1. ¿Rescata?** `qsana` contra seguir igual | «el AOS con estado rescata, sin entrenarlo antes»; si recupera menos de la mitad, «mejora, pero no rescata» | «no rescata» | «empeora» | «no se demostró que rescate» |
| **2. ¿Es por la señal?** `qsana` contra `apc` y contra `parejoc`. Sólo si rescata | a los dos: «y es por la señal» | «pero, sin la señal, X hace lo mismo» | «pero, sin la señal, X rinde más» | «pero no se demostró que sea por la señal: no se separa de X» |
| **3. ¿Le faltaba la señal al AOS sin estado?** `apsana` contra `apc` | «le faltaba la señal: con ella rescata»; si no rescata, «la señal le ayuda y no le alcanza»; si `apc` ya rescataba, «la señal lo mejora» | «la señal no le cambia nada» | «la señal le hace mal» | «no se demostró que le faltara la señal» |
| **4a. ¿Sirve separar la tabla por estado?** `qsana` contra `bsana`. Sólo si alguno de los dos rescata | «separar la tabla por estado sirve» | «con un premio que ya mira la red, separar la tabla por estado no agrega nada» | «separar la tabla por estado perjudica» | «no se puede decir» |
| **4b. Con la misma señal, ¿quién la aprovecha mejor?** `qsana` contra `apsana`. Sólo si alguno rescata | «el AOS con estado rinde más que el AOS sin estado» | «el AOS con estado y el AOS sin estado hacen lo mismo» | «el AOS con estado rinde menos que el AOS sin estado» | «no se puede decir» |
| **5. ¿Hace falta una tabla que aprenda?** `qsana` contra `fijac`. Sólo si alguno rescata | «rinde más que una mezcla fija escrita a mano» | «llega solo a lo mismo que una mezcla fija escrita por quien ya sabe» | «una mezcla fija escrita a mano rinde más» | «no se puede decir» |

- *En la 2, si las dos comparaciones dan distinto,* manda la menos favorable (pierde, da lo mismo, no se puede decir, gana) y se nombra a X.
- *«Los dos arreglos del programa ya rescatan, sin señal nueva»* va delante de todo si `apc` o `parejoc` rescatan. Si además `qsana` les gana: «y con la señal rinde más».
- *Si `bsana`, `apsana` o `fijac` también rescatan,* la frase 1 lo dice en la misma oración.
- *«Hacen falta las dos cosas, la señal y la regla de empates»* (B del péndulo): `qsana` gana a `apc`, a `parejoc` y a `qsanav`, y ninguno de los tres rescata. Si alguno rescata: «las dos ayudan».
- *La 4a compara filas, no el mirar:* `qsana` y `bsana` cobran las dos por lo que ven en la red. No se escribe «no hace falta mirar el estado».
- *«Hace falta mirar la red»* pide ganar en la 4a y en la 5 y, además, ganarle a una mezcla fija con la dosis promedio que usó `qsana`, `promedioc`, que se corre sólo si salen las dos (120 medias corridas, misma máscara y regla de empates). Si `qsana` le gana: «en el péndulo hace falta mirar la red». Si no: «separar la tabla por estado sirve; no se demostró que sea por mirar la red y no por el reparto». Lo esperable en la 5 es un empate o perder: sin robot, `fijac` deja la red tan sana como la tabla en los tres robots, y con robot esa mezcla, con nuestro cruce, rindió 32.8 s contra 29.8 de la tabla entrenada antes (63.1).
- *Si `qsana` pierde contra `fijac`,* lo primero que se mira es cuántos hijos mueven los pesos: se esperan 3 a 8 de cada 100 con `qsana` y 12 o 13 con `fijac`.
- *Los tres robots juntos* (regla 7 de la 59; con dos, si B corre en dos): las preguntas 2, 4a y 4b. Por robot, «da lo mismo» casi no se alcanza a demostrar.
- *Cada frase nombra en qué robots vale.* Si en uno gana y en otro no: «en el péndulo sí; en Hopper no se demostró».
- *E no cambia ninguna frase de la 63.*

**Regla de la prueba A.** Razón entre brazos, promedio de los 10 logaritmos, intervalo t. *Varios robots juntos:* promedio de sus promedios; error, la raíz de la suma de sus errores al cuadrado, partida por cuántos son; grados de libertad de Welch.

1. *«Aguanta en k de los tres robots, y son éstos»:* igual que arriba, `qsana` sobre la mejor referencia queda entero sobre 0.80. Al lado, la misma cuenta para AP, `apc`, `apsana` y repartir parejo. *«Es el único que aguanta en los tres»* sólo si ninguno de ellos aguanta en los tres. La referencia de Walker2d (`P10ref_walker`) se escribe antes de abrir A.
2. *«En Hopper y Walker2d protege más que el AOS sin estado»:* los dos robots juntos, `qsana` gana al AP de hoy y gana a `apc`. Tienen que ser los dos: desde cero la máscara no ayuda a AP (H5: ×0.85, ×0.91 y ×0.96), así que `apc` solo podría ser un rival más blando. En la misma oración va repartir parejo; si `qsana` da lo mismo que él: «ahí el AOS con estado no cuesta nada, y el AOS sin estado de hoy sí». El péndulo no entra, y se decide ahora: ahí AP ya rinde lo que Optuna (36.9 y 36.0 s) y no queda qué ganar; sólo se pide que `qsana` no pierda contra él, como en la sección 58. Los tres juntos, cada robot y NEAT estándar van al lado.
3. *El estado:* preguntas 4a y 4b con los tres robots juntos. Si A y B dicen cosas distintas, se escriben las dos.
4. *Prohibir:* `qsana` contra `atada`, los tres robots juntos: «aprender protege más que prohibir», «para proteger basta con prohibir», «prohibir protege más que aprender» o «no se puede decir».
5. *Nada de esto se escribe a favor en la tesis sin repetirlo* (sección 58). La versión que se confirma se elige en el taller, nunca en las 10 peores: `qsana` corre ahí y se compara con las demás versiones. La que gane se confirma una sola vez, con 10 semillas nuevas por mezcla, y se lee sólo con esas corridas: los tres puntos de la 58, robot por robot, y la frase 2 de aquí, que necesita también `apc`. Si gana otra, lo que `qsana` dé en A se escribe como visto una vez y sin confirmar. Para escribir que separar la tabla por estado sirve, `bsana` también se repite.

De A no sale que haga falta aprender. Una mezcla fija también protege: en el péndulo, la que le da la mitad de los hijos a agregar conexión llega a 38.6 s desde las mismas 10 mezclas (58.3). Va al lado.

**Pruebas C y D,** con los puntos 8 y 9 de arriba. *«Es el único que no se hunde»* pide que `apc`, `parejoc` y también `fijac` caigan bajo la mitad en alguna situación. Si `fijac` no cae, se escribe: «una sola mezcla fija, escrita a mano y con la máscara, tampoco se hunde». *La pregunta 5 se lee también en C,* cada situación por su lado. Sin operadores que borren es el único lugar del diseño donde esa mezcla no puede parar sola: sin robot deja 38 a 42 neuronas ocultas, contra 7 a 12 de la tabla. Por eso C lleva 20 semillas. En el péndulo ya se sabe que quien conoce el problema puede escribir una mezcla fija para cada uno (32.4 y 31.0 s; sección 39.1): lo que C puede mostrar es que al AOS con estado no hay que decírselo.

**Qué es principal.** Dos frases: la 2 de B en el péndulo y la 2 de A. Si todos los brazos fueran iguales, alguna de las dos saldría a favor en a lo más 1.8 de cada 100 pruebas. Todo lo demás es secundario y se escribe con esa palabra: son muchas comparaciones, y alguna saldría por azar hasta en 29 de cada 100. E es secundaria aunque sea el caso que más importa, porque se amplió después de leer la 63.1. *Versiones:* por las poblaciones de la 59 ya pasan tres (Q-learning, SARSA y PPO), que era el tope. `qsana` es la cuarta y se declara la excepción: con 99 % para ella, si las cuatro fueran iguales a sus rivales, algún sí falso saldría en a lo más 2.8 de cada 100.

**Qué se alcanza a ver** en 80 de cada 100 pruebas. B, péndulo: 12 a 15 s entre un brazo que rescata y uno que no (se espera cerca de 20) y 5.3 a 6.3 s entre dos que rescatan. B, con la segunda vuelta de otras mezclas: 1.6 a 1.8 m en Hopper y 1.1 en Walker2d. E: 4.3 a 6 s. C: 8 a 11 s sin operadores que borren y 13 a 16 con la red inicial rala. A: razones de ×1.12 a ×1.24 por robot, ×1.13 con Hopper y Walker2d juntos y ×1.10 con los tres. *«Da lo mismo», cuando de verdad da lo mismo,* se demuestra en 22 a 44 de cada 100 pruebas en B del péndulo, hasta en 68 en E y en 2 a 17 en A de un robot; con los tres robots juntos, en 93 (B) y 74 (A). Por eso muchas veces va a salir «no se puede decir», que no quiere decir «no».

**El mecanismo, siempre.** De cada brazo: cuántas redes terminan sanas *con la definición de la 60.7* (no le falta un sensor sin reemplazo y no pasa de 32 ocultas; la definición de la señal no sirve de prueba, porque es lo que se premia), cuántas poblaciones recuperan los sensores sin reemplazo, cuántas siguen llenas, cuántas generaciones tarda la mitad de la población en quedar sana, cuántos cruces empatan, cuántas ocultas pierde por tramo y qué operadores reciben de verdad los hijos, en cada casilla y en promedio. Si el examen sube y la red no queda más sana, la explicación está mal y se dice. Si la red queda sana y el examen no sube, falta algo que la señal no ve, y también se dice. *Al lado, sin frase propia:* qué parte de lo perdido recupera, con su intervalo; la segunda vuelta sola; mezcla por mezcla, con m056 y m058 del péndulo aparte (unas 500 ocultas; en la 59 casi nadie las rescató); y, en el péndulo, por separado según si los motores venían de fábrica o cambiados, las 67 poblaciones que no venían infladas (un grupo que no se elige por cómo terminó) y en qué generación la señal más débil pasa de la mitad de su fuerza sana. También el nivel al final en los episodios reservados, con las últimas 375 generaciones y con las últimas 750 (como en la 59.2), y cuántos cruces empatan hasta que la red se vacía. Llegar tarde y rendir menos son cosas distintas, y el examen no las separa.

**Predicciones nuevas** (con la 59 leída). B, péndulo: `qsana`, `bsana` y `ssana` 27 a 33 s; `apsana` 22 a 30; `apc` 4 a 9; `parejoc` 2 a 5; `reparac` 28 a 33; `qsanav` 16 a 24. Rescata, 0.9; la señal era lo que le faltaba al AOS sin estado, 0.85; era nuestro cruce, 0.05; mirar el estado le sirve, 0.05; rinde más que lo escrito a mano, 0.05. Hopper: `qsana` 10 a 12.5 m; rescata, 0.55. Walker2d: 9 a 11.5 m; rescata, 0.4. A: `apc` igual que AP, dentro de 5 %; `atada` 30 a 36 s, 11.5 a 13.5 m y 10 a 12 m; aguanta en los tres, 0.7; protege más que el AOS sin estado, los tres juntos, 0.45; para proteger basta con prohibir, 0.4. E: `qsana` 26 a 32 s.

*Agregado, sin tocar lo anterior.* Se escribieron a las 19:39, antes de leer la 63 y para AP sin máscara. En B la máscara cambia poco: en una red llena todos los operadores se pueden aplicar, y aunque AP rescatara a todas las demás tan bien como la mezcla que repara, llegaría a 19.5 s, la mitad justa de lo perdido. En A, en cambio, `apc` puede quedar más de 5 % bajo AP. «Era nuestro cruce» se evalúa con la frase de los dos arreglos, y «lo escrito a mano», contra `fijac`. Las de `ssana` y `reparac` no se evalúan. Las que faltaban van aquí.

*Predicciones que faltaban (escritas a las 22:38, antes de correr nada; las cifras son lo que esperamos, no lo que se pide).*

| qué | se espera | probabilidad |
|---|---|---|
| B y E, la máquina: `seguir` en xi menos en mullo | 0 ± 0.3 s en B (los dos cerca de 1.8 s); 0 ± 3 s en E (cerca de 15.7) | que el intervalo incluya el cero en las dos, 0.96 |
| A, la máquina: `ap35` sobre el AP de mullo | ×0.92 a ×1.08 | que incluya ×1, 0.97 |
| B, péndulo: `fijac` | 28 a 33 s | rescata, 0.95 |
| B, péndulo: `qsana` menos `fijac` | −1.5 s | entera bajo cero, 0.15; sobre cero, 0.02 |
| B, péndulo: `qsana` menos `apsana` | +4 s (0 a +8) | entera sobre cero, 0.3; bajo cero, 0.02 |
| B, péndulo: `apc`, ahora con máscara | 4 a 10 s | rescata, 0.02 |
| B, péndulo: `apm` | 3 a 8 s | rescata, 0.01: la frase de la 59 «el AOS sin estado no rescata» sigue en pie |
| B, péndulo: `qsana` en las 22 poblaciones más llenas (440 ocultas o más), donde empatan 88 de cada 100 cruces | vacía 17 a 22; la tabla de la 59 no vació ninguna | 0.75 |
| B, péndulo, las 67 que no venían infladas: cuándo la señal más débil de `qsana` llega a la mitad de su fuerza sana | 400 a 900 generaciones (la tabla de la 59 tardó 1244; su gemelo, 725; la que repara, 414) | 0.65. **Si `qsana` reparte como se calculó (15 o 16 de cada 100 hijos a agregar conexión con la red ya sana) y tarda más de 1100, la explicación de las señales débiles está mal** |
| B, segunda vuelta con otras mezclas, Hopper y Walker2d | `qsana` 10.5 a 12.5 m y 9.5 a 11.5 m; `seguir` más alto que en la primera, porque son poblaciones menos dañadas: 7.5 a 9.5 m y 7.5 a 9 m | dice lo mismo que la primera vuelta sobre si rescata, 0.7 |
| B, los tres robots juntos: «es por la señal» | gana por el péndulo; en Hopper y Walker2d `parejoc` queda cerca de `qsana` | juntos, 0.85; por robot, 0.25 en Hopper y 0.15 en Walker2d |
| A, Hopper y Walker2d juntos: `qsana` contra AP de hoy y contra `apc` (frase principal) | ×1.10 contra cada uno | gana a los dos, 0.4; pierde con alguno, 0.02 |
| A, Hopper y Walker2d juntos: `qsana` contra repartir parejo | ×1.00 (×0.94 a ×1.06) | gana, 0.05; pierde, 0.07; da lo mismo, 0.3 |
| C, sin operadores que borren (péndulo) | `qsana` 28 a 35 s; `fijac` 26 a 33; `parejoc` 21 a 29; `apsana` 14 a 28; `apc` 5 a 12 | `qsana` no se hunde, 0.9; le gana a `fijac`, 0.1 |
| C, red inicial rala (péndulo) | `fijac` 25 a 32 s; `qsana` 23 a 31; `apsana` 17 a 28; `apc` 8 a 16; `parejoc` 2 a 6 | `qsana` no se hunde, 0.85; le gana a `fijac`, 0.03 |
| C, «es el único que no se hunde» | no: la mezcla escrita a mano tampoco | 0.05 |
| E: cada brazo | `fijac` 30 a 35 s; `qsana` 26 a 32; `bsana` 25 a 32; `parejoc` 22 a 29; `apsana` 21 a 29; `apc` 17 a 24; `seguir` 13 a 19 | `qsana` rescata, 0.75 |
| E: «y es por la señal» | `qsana` queda 3 o 4 s sobre `parejoc`, y con 40 poblaciones no siempre se alcanza a ver | 0.35 |
| E: `qsana` menos `fijac` | −3 s | entera bajo cero, 0.25; sobre cero, 0.01 |
| E: la regla de empates | ayuda poco, porque hasta vaciar la red empatan 39 de cada 100 cruces: `fijac` a menos de 3 s de lo que dio con nuestro cruce en las mismas corridas (32.8 en la primera semilla, la única que se conocía al predecir) | 0.75 |
| Taller, nota de `qsana` | 0.80 a 0.97 en su peor robot, que será Hopper o Walker2d | 0.75 |
| Confirmación, si gana `qsana`: «se logra» (los tres puntos de la 58) | | 0.3 |

Lo que más nos desmentiría: que `apc` o `parejoc` rescaten en el péndulo (entonces bastaban los dos arreglos del programa), que `qsana` quede bajo repartir parejo en Hopper y Walker2d, o que la red quede sana y el examen no suba.

**Al lado del resultado, además de lo de arriba.** (g) La señal supone que todos los sensores sirven; en una tarea con sensores de más podría estorbar (Whiteson y otros, 2005). (h) Premia un paso intermedio, la red sana, y no que el robot ande: por eso el mecanismo se informa siempre. (i) AP corta los premios en 0, así que para `apsana` dañar poco y dañar mucho cuestan lo mismo, y el peso 1 a 1 con que se suma la señal lo elegimos nosotros. Además, sin robot y desde cero, la máscara le quita redes sanas en Hopper (82 contra 93 de cada 100): si en A gana el AOS con estado en la 4b, eso va al lado. Entre `bsana` y `apsana` cambian el método y el premio a la vez, así que la frase «el premio de siempre estorba» (punto 5 de arriba) no se usa. (j) Mientras las 20 redes están en la misma casilla, `qsana` y `bsana` son la misma corrida, y cuando cambian de casilla el gemelo vuelve a aprender en 2 a 4 generaciones: lo esperable es que empaten. (k) La tabla que aprende es casi la misma en los tres robots. Se escribe «se acomoda a cómo está la red», no «se acomoda a cada robot». (l) La señal ve dos daños. En 82 de las 120 poblaciones del péndulo venía además cambiado el tipo de una neurona de motor, que no ve; ahí pareció perder más la tabla de la 59, y no está probado. (m) B del péndulo es una comprobación: ya se sabía que rescatar es volver a conectar tres sensores, y la señal premia justo eso. Lo que puede salir mal, y por eso enseña, es A en Hopper y Walker2d, C, E y Ant.

**La objeción más dura, y qué se contesta.** *Objeción:* el premio ya trae la respuesta. Vieron que al péndulo lo hunden los sensores sueltos y las neuronas de más, y premian justo eso. Con ese premio la tabla sólo puede aprender «si sobra, borra; si falta, conecta»: se puede escribir antes de correr y es la misma en los tres robots. *Respuesta:* La meta sí la escribimos nosotros: una conexión directa por sensor y a lo más 25 % de neuronas de más, con los mismos números en los tres robots y después de mirar corridas de esos robots. Lo que el método aprende solo, dentro de la corrida y sin entrenarlo antes, es qué operador acerca la red a esa meta, también cuando la lista de operadores es otra (prueba C). Por eso se compara con una mezcla fija escrita a mano por quien ya lo sabe y con una regla que sólo prohíbe, se prueba en robots que no se usaron para diseñarla (Ant y los de la sección 64) y se mide con el examen del robot, que no entra en el premio.

**Orden y costo,** en horas-hebra de xi. Hay 256 hebras para nosotros: una hora de xi entero son 256, y un día, 6144. *Cada hebra de xi es 1.8 a 2 veces más lenta que una de mullo,* medido a las 22:36 en ramas de rescate con las mismas poblaciones en las dos máquinas (31 del péndulo, ×1.82; 36 de Walker2d, ×1.96) y con las corridas de la sección 40 que ya están en xi. Una corrida entera cuesta ahí unas 7, 24 y 40 horas-hebra en péndulo, Hopper y Walker2d; una rama de rescate del péndulo, 1.2 si la red no se recupera y cerca de 2 si se recupera. Son estimaciones: pueden errar en un 30 %, y en la B de Walker2d más.

| orden | prueba | corridas | horas-hebra | horas de xi entero |
|---|---|---|---|---|
| 1 | B del péndulo, dos vueltas | 1080 | 1700 | 7 |
| 2 | E, dos semillas | 560 | 1200 | 5 |
| 3 | C del péndulo | 200 | 400 | 2 |
| 4 | taller, los tres robots | 90 | 1000 | 4 |
| 5 | A, los tres robots: `qsana`, `apc`, `apsana` (y `ap35`) | 500 | 11 000 | 43 |
| 5, después | A: `atada`, y al final `bsana` | 150 y 150 | 3600 y 3600 | 14 y 14 |
| 6 | confirmación de A | 1100 | 28 000 | 109 |
| 7 | B de Hopper y de Walker2d, cada uno sólo si en su 59 repartir parejo no rescata; primera vuelta y segunda | 766 y 780 | 9000 y 20 000 | 35 y 78 |

Lo del péndulo (filas 1 a 3) son unas 13 horas de xi entero y trae una de las dos frases principales. Todo, sin la B de Hopper ni Walker2d, son unas 50 000 horas-hebra, ocho días; con las dos, cerca de 80 000, trece días. **Eso no cabe antes del cierre de los datos (6 de enero) junto con lo demás que espera en la cola.** Si falta máquina, en A se corta primero `bsana` y después `atada`, y la B de Hopper y de Walker2d queda para el final. Qué se corta lo decide José, y se anota aquí antes de abrir lo que se corta. Sin la confirmación nada de A se escribe a favor (regla 5 de A). Al final quedan C de los otros dos robots y Ant.

*Antes hace falta:* para leer A en Walker2d, terminar sus líneas de referencia (`P10ref_walker`, unas 2500 horas-hebra más); para lanzar la B de Hopper y de Walker2d, la 59 de ese robot leída y su tabla entrenada anotada con el md5. Las pruebas cuentan como versiones nuevas en la tabla de la sección 58, que acepta versiones hasta el 2 de enero a las 18:00. *Queda sin usar* el punto 6 de arriba (contra la tabla entrenada antes): la diferencia se informa y no lleva frase, porque esa tabla corrió con el cruce de siempre y en otra máquina.

**La A corre por etapas, y el orden cambia (agregado el 24 dic 2026, 23:17, con 0 corridas de la sección 62).** Todo junto no cabe antes del 6 de enero, y además xi es más lento de lo que se calculó: sus dos nodos están en modo de ahorro, a 1.5 GHz, y en corridas largas de Hopper cada hebra rinde unas 3.4 veces menos que en mullo. Por eso las corridas se ordenan para que la primera respuesta llegue antes. Ninguna frase se hace más fácil de escribir.

- *Primera etapa de la A:* sólo `qsana` en los tres robots (150 corridas) y `ap35` en el péndulo (50). Se lee una vez, con las líneas de referencia de Walker2d ya terminadas (`python3 analysis/sana.py leer A1`). Contesta el punto 1, «aguanta en k de los tres robots». La razón contra el AOS sin estado (AP) de hoy y contra repartir parejo se informa sin frase.
- *Segunda etapa:* `apc` y `apsana` en los tres robots (300 corridas). Corre si en la primera `qsana` aguanta en al menos dos robots, o si en Hopper y Walker2d juntos su promedio queda sobre el del AOS sin estado (AP) de hoy. Si no pasa ninguna de las dos cosas, se para y se escribe «en A no se logró». La frase 2, que es la principal, y las preguntas 3 y 4b se leen sólo con la segunda etapa completa. Mirar antes sólo puede parar la prueba, así que no agrega síes falsos.
- *La confirmación, en dos mitades:* primero las semillas 6 a 10 de cada mezcla y después las 11 a 15. Se lee una sola vez, el 5 de enero o cuando estén las dos, con las mitades que estén completas en los tres robots, y se dice cuántas son.
- *Orden nuevo:* B del péndulo (dos vueltas); primera etapa de la A; líneas de referencia de Walker2d; E y C del péndulo; taller; segunda etapa de la A; confirmación; y al final `atada`, `bsana`, la B de Hopper y Walker2d, la C de esos dos y Ant. La tabla de arriba vale para los costos, que pueden quedarse cortos.

### 62.2 Lectura de la prueba B en el péndulo (25 dic 2026, 16:28; 1080 de 1080 corridas, 0 fallos)

120 poblaciones dañadas de las 10 peores mezclas, media corrida más. Segundos en 100 episodios nuevos (± error estándar por mezcla) y corridas que terminan con la red sana.

| brazo | segundos | sanas, de cada 100 |
|---|---|---|
| seguir con la mezcla mala | 1.7 ± 0.2 | 0 |
| repartir parejo, sin la señal (`parejoc`) | 2.6 ± 0.3 | 2 |
| AOS sin estado (AP) de hoy, con máscara (`apm`) | 3.9 ± 1.3 | 6 |
| AOS sin estado (AP), sin la señal (`apc`) | 5.6 ± 1.3 | 14 |
| AOS sin estado (AP), señal nueva (`apsana`) | 28.8 ± 1.5 | 100 |
| Q-learning, señal nueva, nuestro cruce (`qsanav`) | 24.4 ± 4.0 | 78 |
| gemelo, la tabla con una sola fila (`bsana`) | 30.9 ± 1.1 | 100 |
| **AOS con estado (Q-learning), señal nueva (`qsana`)** | **31.0 ± 0.9** | **100** |
| mezcla fija escrita a mano (`fijac`) | 33.1 ± 0.9 | 99 |
| empezar de nuevo (cota de arriba) | 36.4 ± 0.8 | |

Al lado, de la 59 y en mullo: Q-learning entrenado antes, 20.5; pasar a la mezcla de Optuna, 15.2.

1. *Frase principal (1 y 2):* en el péndulo, el AOS con estado rescata, sin entrenarlo antes (también rescatan su gemelo, el AOS sin estado (AP) con la misma señal y una mezcla fija escrita a mano), y es por la señal: +25.3 s [+20.9, +29.8] sobre AP sin ella y +28.3 [+26.1, +30.6] sobre repartir parejo (99 %).
2. *Pregunta 3:* al AOS sin estado le faltaba la señal; con ella rescata: +23.1 s [+16.9, +29.4].
3. *Pregunta 4a:* separar la tabla por estado no agrega nada: +0.0 s [−3.6, +3.7]. *4b:* contra AP con la misma señal no se puede decir, +2.2 [−0.8, +5.3]. *5:* contra la mezcla escrita a mano no se puede decir, −2.2 [−4.9, +0.6].
4. *Regla de empates:* no se demostró que haga falta. Al Q-learning le pone +6.5 s [−6.8, +19.9]; con nuestro cruce quedan sin sanar 22 de cada 100 corridas.
5. *Máquina:* seguir igual da 1.7 s en xi y 1.8 en mullo. *La segunda vuelta sola* dice lo mismo.
6. *Una explicación estaba mal:* se esperaba que la señal más débil pasara de la mitad de su fuerza en 400 a 900 generaciones; tarda 1125.

Es un robot. Salida completa: `neat-snn/logs/trabajo/sana/lectura_B_idp.txt`.

### 62.3 Enmienda: no siguen las pruebas a mitad de corrida, y `apsana` y `apc` corren sin esperar (25 dic 2026, 17:11)

**Qué decidió el autor,** el 25 de diciembre cerca de las 17:00: «no me interesa casos rebuscados a mitad de corrida». La pregunta que queda es si el AOS con estado (Q-learning tabular) y el AOS sin estado recuperan las 10 peores mezclas cuando están puestos desde la primera generación, en los tres robots.

**Se retira lo que faltaba de los rescates a mitad de corrida:**
- la sección 59 en Hopper y Walker2d (lo que quedaba del entrenamiento y las dos pruebas);
- la prueba B de la 62.1 en esos dos robots;
- el segundo entrenamiento del péndulo;
- la prueba E de la 62.1, que seguía a la sección 63, y la sección 65 (lo mismo en Hopper y Walker2d), que estaba en borrador.

Ninguna de esas pruebas tenía corridas. *De los entrenamientos sí se habían visto números, y hay que decirlo:* rescatando en Hopper, 7.9 m al azar y 8.4, 8.2 y 9.2 m en las tres primeras tandas, contra 12.6 de una corrida sana a ese plazo; en Walker2d, 6.5 m al azar y 7.1 en la primera, contra 10.8. O sea, hasta ahí el Q-learning entrenado antes no rescataba bien en esos dos robots. Lo leído en el péndulo (59, 62.2 y 63) queda como está y vale sólo para ese robot.

**La segunda etapa de la prueba A (`apsana` y `apc`, 300 corridas) corre sin esperar la lectura de la primera.** Se decidió con 0 de las 200 corridas de la primera etapa terminadas y ningún examen de la prueba A abierto. El motivo: el autor también quiere saber si el AOS sin estado mejora al cambiarle el premio. *La regla de lectura no cambia.* Primero se lee la primera etapa, una sola vez y con las líneas de referencia de Walker2d terminadas. Si no pasa, se escribe lo que la regla manda aunque la segunda ya esté corrida, y lo que dé la segunda se informa al lado, sin frase.

**Orden nuevo en xi,** de primero a último: el Q-learning entrenado antes en Walker2d, hasta su prueba en las 10 peores mezclas (sección 58); `qsana` en Walker2d, en Hopper y en el péndulo (ahí también `ap35`); `apsana` en los tres; las líneas de referencia de Walker2d; `apc` en los tres; los talleres. El taller de `qsana`, la prueba C y la confirmación, que parten de cero, siguen en pie y van después.

### 62.4 La confirmación entra a la cola (25 dic 2026, 19:17, con 0 corridas de la confirmación y ningún examen de la prueba A abierto)

**Qué aprobó el autor,** el 25 de diciembre a las 19:14: repetir en xi la prueba de las 10 peores mezclas con 10 semillas nuevas por mezcla (las 6 a 15 de cada una), en los tres robots. Es la confirmación que ya pedía la sección 58; su regla no cambia y se lee una sola vez, con esas corridas y ninguna más.

**Orden.** Va detrás de lo que ya estaba en la cola y en dos mitades: semillas 6 a 10 en los tres robots y después 11 a 15. *Parten ya* el AOS sin estado (AP) de hoy y repartir parejo, 100 corridas de cada uno por robot, porque hacen falta gane la versión que gane. *La versión del AOS con estado* se elige en el taller, como dice la sección 58: el Q-learning entrenado antes contra `qsana`. El taller de `qsana` (90 medias corridas) entró hoy, antes de `apc`. Los brazos `qsana` y `apc` de la confirmación quedan al final de la cola: corren antes sólo si `qsana` gana, y si gana la otra no se leen como confirmación.

**Qué se alcanza a ver** (cálculo de un revisor aparte, remuestreando las 50 corridas por casilla que ya existen): si el AOS con estado rinde 1.0 m más que AP en Hopper y 1.3 m más en Walker2d, con 5 semillas por mezcla se vería cerca de 1 de cada 3 veces y con 10, cerca de 2 de cada 3. Puede ser cierto y no salir. En ese caso se escribe el intervalo y «no se puede decir».

**Qué no se agrega.** El mismo revisor pidió dos mezclas fijas más como rivales: repartir parejo con la máscara y la regla de empates, y repartir parejo sin los operadores de neuronas. Quedan anotadas y sin lanzar: la pregunta del autor es si el AOS recupera una mezcla mala, y no si supera a la mejor mezcla fija. Al lado del resultado va igual que en Hopper y Walker2d repartir parejo llega a lo mismo.

### 62.5 ¿Mejora el AOS sin estado (AP) si se le cambia el premio? Cómo se va a contestar (escrita el 25 dic 2026, 21:20, con 0 de las 150 corridas de `apsana` empezadas, 1 de las 150 de `qsana` terminada y ningún examen de la prueba A abierto)

**Por qué hace falta.** Es una de las dos preguntas del autor (62.3), y otro revisor notó dos huecos. Uno: si el Q-learning con el premio nuevo no pasa la primera etapa, lo de `apsana` se informaba «sin frase», aunque esa pregunta no depende de él. Dos: la confirmación (62.4) no lo incluye, y nada de la prueba A se escribe a favor sin repetirlo. Así, si el AOS sin estado mejoraba, no había forma de decirlo.

**Qué cambia.**

1. *La pregunta se lee aparte,* pase o no `qsana` su primera etapa. Se lee una sola vez, cuando estén completas en los tres robots las 50 corridas de `apsana` y las 50 de `apc`, con las líneas de referencia de Walker2d terminadas.
2. *Dos comparaciones, con la cuenta de la prueba A* (razón, promedio de los 10 logaritmos, intervalo t de 97.5 %). Contra el AOS sin estado (AP) de la tesis: ¿rinde más que lo que hay? Contra `apc`, que lleva los mismos arreglos del programa y el premio de siempre: ¿es por el premio? Manda la cuenta de Hopper y Walker2d juntos, como en el punto 2 de la regla de A. En el péndulo AP ya rinde lo que Optuna, así que ahí sólo se pide que no pierda.
3. *La confirmación se lanza sólo si vale la pena el gasto:* si en Hopper y Walker2d juntos `apsana` rinde al menos 1.05 veces lo de AP y en ningún robot queda entero bajo él (95 %). Ese 1.05 decide si se gasta; no es una prueba de nada. Son 300 corridas, `apsana` con las semillas 6 a 15 de cada mezcla en los tres robots, al lado de AP y de repartir parejo, que ya están en la cola con esas semillas. Cuesta cerca de 8400 horas-hebra, un día y medio de xi. Si no alcanza antes del 6 de enero, corre lo que quepa en este orden: Walker2d, Hopper, péndulo.

| qué sale | qué se escribe |
|---|---|
| no llega a 1.05, o queda bajo AP en un robot | «Con un premio que también mira la red, el AOS sin estado (AP) no mejora desde las 10 peores mezclas», con el intervalo y con el tope: «si hay ventaja, es menor que b %» |
| llega, y en la confirmación gana | «El AOS sin estado (AP) mejora si su premio mira también lo que el operador le hace a la red», y en qué robots. «Es por el premio» sólo si también gana a `apc` con las semillas nuevas |
| llega, y en la confirmación no gana | «Se vio una vez y no se repitió», con los dos intervalos |
| llega, y no hay tiempo de confirmar | «Se vio una vez; falta repetirlo» |

*Siempre al lado:* cuánto da repartir parejo en ese robot; que el premio nuevo se diseñó después de ver cómo fallan estos mismos robots (62.1), y que `apsana` cambia tres cosas respecto del AP de la tesis, no sólo el premio.

*Cuántas frases principales hay.* Con ésta son tres. Ninguna se escribe a favor con la primera mirada, así que el riesgo de una frase falsa es el de la confirmación, que se lee una vez por frase y al 97.5 %.

### 62.6 La confirmación se lee también con Hopper y Walker2d juntos (escrita el 25 dic 2026, 23:20, con 0 corridas de la confirmación empezadas y ningún examen de la prueba A abierto)

**Por qué hace falta.** La sección 58 pide que el AOS con estado (Q-learning tabular) rinda más que el AOS sin estado (AP) «en Hopper, en Walker2d o en los dos», y cuenta cada robot por separado. Si hay una ventaja pareja, cada robot solo la muestra pocas veces: con la que supone la 62.4 (1.0 m en Hopper y 1.3 m en Walker2d), 26 y 48 de cada 100, y alguno de los dos, 61. Juntar los dos robots pasa de 10 a 20 mezclas malas sin gastar una corrida más.

**Qué se agrega.** Una tercera cuenta: los dos robots juntos, con la fórmula que ya usan el punto 2 de la prueba A y la 62.5 (promedio de los logaritmos de cada robot, después el de los dos robots, intervalo de 97.5 %). El punto 2 de «Qué es lograrlo» se cumple si gana en Hopper, en Walker2d o en los dos juntos. No cambia nada más: hay que proteger de la mezcla mala en los tres robots, no hundirse en ninguno, y se lee una sola vez con las semillas 6 a 15.

De cada 100 veces que se repitiera la prueba, en cuántas se diría que rinde más que AP (40 000 sorteos de las corridas de AP que ya hay; `neat-snn/logs/trabajo/confirma_juntos/juntos.py`):

| ventaja verdadera, Hopper y Walker2d | con la regla de la 58 | agregando los dos juntos |
|---|---|---|
| ninguna | 1.7 | 2.4 |
| 0.5 y 0.65 m | 21 | 29 |
| 1.0 y 1.3 m | 61 | 75 |
| 1.5 y 1.5 m | 80 | 90 |
| 1.0 m sólo en Hopper | 27 | 30 |
| 1.3 m sólo en Walker2d | 48 | 52 |

La primera fila son los aciertos falsos: siguen bajo los 5 de cada 100 que acepta la sección 58.

**Qué se escribe si gana sólo la cuenta de los dos juntos:** «en Hopper y Walker2d juntos el AOS con estado rinde más que el AOS sin estado (AP); no se puede decir en cuál de los dos», con el intervalo de cada robot al lado. Si gana en un robot, lo que ya decía la 58. Si no gana en ninguna de las tres cuentas, el tope del intervalo de cada robot y el de los dos juntos.

*Aclaración a la 62.4:* su «cerca de 2 de cada 3» no es de cada robot. Es de la cuenta de los dos juntos (68 de cada 100) y casi lo mismo da pedir que gane en alguno de los dos (61).

### 62.7 Segunda medida: cuánto rinde durante la corrida, y no sólo al final (escrita el 26 dic 2026, 00:04, con 0 corridas de la prueba del Q-learning en Walker2d, 0 de la confirmación y ningún examen de la prueba A abierto)

**De dónde sale.** Al dibujar la curva de aprendizaje desde las 10 peores mezclas en Hopper se vio, *sin regla previa*, que el AOS con estado (Q-learning tabular entrenado antes) va adelante del AOS sin estado (AP) desde el comienzo. Promedio de toda la corrida: mezcla mala 4.1 m, AP 10.0, repartir parejo 11.1, **Q-learning 12.0**. Q-learning contra AP, ×1.20 [1.07, 1.35] (97.5 %; +2.0 m [+0.7, +3.2]); en el primer cuarto, 8.7 contra 6.1 m. AP termina en 12.5 m y el Q-learning pasa por ahí cerca de la generación 3200 de 7500 [1700, 6300]. Contra repartir parejo no se separa: ×1.08 [0.99, 1.19]. En Hopper esto es una descripción; para poder afirmarlo hace falta que se repita donde todavía no se ha mirado.

**La medida.** `probe_gen_best` de `test.csv`: el nivel de la mejor red de la generación en 20 episodios que no se usan para elegir. Se toma en las generaciones 375, 750, …, 7500 y se promedian los 20 valores de cada corrida. Lo demás, igual que en la sección 58: mezcla por mezcla, las 5 primeras semillas, razón entre los dos métodos e intervalo de 97.5 %.

**Dónde se lee,** una vez en cada parte y siempre después del examen final, que sigue siendo la medida principal:
1. *Walker2d, Q-learning entrenado antes* (`P10rlqn_walker`) contra AP.
2. *Péndulo, Q-learning entrenado antes* contra AP: sus curvas están sólo en mullo y no se han mirado. Se leen cuando el autor deje copiarlas.
3. *Prueba A y confirmación:* cada brazo contra AP, por robot y, en la confirmación, también Hopper y Walker2d juntos, como en la 62.6.

**Qué se puede escribir.** Si el intervalo de 97.5 % queda entero sobre 1: «durante la corrida el AOS con estado rinde más que el AOS sin estado (AP)», con los metros o segundos y lo que pasó en el examen final. Si no, el tope del intervalo. *No cuenta para «Qué es lograrlo»* de la sección 58: ganar sólo aquí es llegar antes, no llegar más lejos. Al lado, siempre: el Q-learning entrenado antes gastó 220 a 260 medias corridas previas en ese robot, y repartir parejo, que no gasta ninguna, va cerca.

**Cuánto se alcanza a ver** (40 000 sorteos de las corridas de AP; `neat-snn/logs/trabajo/rapidez/regla.py`). Con 5 semillas en Walker2d: 24 de cada 100 veces si la ventaja es de 1 m, 69 si es de 2 y 83 si es de 2.5. En la confirmación, con 1.5 m en los dos robots, 55 en Hopper, 77 en Walker2d y 96 en alguno o en los dos juntos; sin ventaja, 2.4.

**Se espera.** Walker2d: pasa, ×1.25 (cerca de 9.8 m contra 7.8 de AP), 0.75. Péndulo: pasa, ×1.15 (32 s contra 27.7), 0.7. En la confirmación la ventaja baja algo respecto de lo visto en Hopper, que se eligió por mirar.

### 62.8 Dos casos que la regla no decía, y con qué se lee la 62.7 (escrita el 26 dic 2026, 00:24, con 0 corridas de la prueba del Q-learning en Walker2d, 0 de la confirmación y ningún examen de la prueba A abierto)

Los encontró la revisión de los programas de lectura (`neat-snn/logs/trabajo/espera_25dic/lectores/revisado/REVISION.md`).

1. **Si la ventaja sobre el AOS sin estado (AP) sale sólo en la cuenta de Hopper y Walker2d juntos (62.6),** la comparación con repartir parejo se escribe también con los dos robots juntos: la razón y su intervalo de 97.5 %, y al lado la de cada robot. No se escribe «en Hopper» ni «en Walker2d».
2. **Si el promedio de una mezcla es cero o negativo,** el logaritmo no existe. Se pone 0.1 (segundo o metro) en su lugar en todos los métodos por igual, y se dice cuántas mezclas y de qué método fueron. El programa se detiene y avisa antes de mostrar nada. Hasta hoy el promedio más bajo es 2.0 s, 2.4 m y 5.2 m.
3. **La segunda medida (62.7)** se lee después del examen final, trayendo `test.csv` de las 50 corridas a `neat-snn/logs/trabajo/p10_xi/<robot>/`, con `python3 evoviz/tools/tesis/extrae_curvas.py` y luego `python3 evoviz/tools/tesis/banco.py curva.<robot>`; la línea que decide es `curva.<robot>.rlqn_ap.regla`.

### 62.9 Lo que la regla no decía, decidido antes de leer (escrita el 26 dic 2026, 05:45, y corregida a las 08:24, con 0 corridas leídas de la prueba del Q-learning en Walker2d, de la confirmación y de la prueba A)

Son los puntos de la sección 13 de `neat-snn/logs/trabajo/espera_25dic/lectores/COMO_LEER.md`, con sus números. No cambia preguntas ni agrega brazos. Si dos secciones chocan, vale la que más pide para lo que nos conviene escribir; si caben dos frases, la menos favorable. «Al 97.5 %» quiere decir que ese intervalo queda entero de un lado de ×1.

**Q-learning entrenado antes, en Walker2d** (56 y 58)

- *1.* «Protege» pide 97.5 % (58), también en la frase de los tres robots (56), que es una primera lectura. Sólo al 95 %: «queda arriba, pero no con la seguridad que pedimos». Si queda bajo AP o bajo repartir parejo (95 %), eso va primero y la de los tres robots no se escribe.
- *2.* «Sirve donde el AOS sin estado no» no se escribe: AP también protege en los tres. Va «en Walker2d rinde más que el AOS sin estado (AP)», al 97.5 %.
- *3.* Cuentan las casillas con 1 de cada 100 decisiones o más. Si la tabla pide ahí operadores distintos: «no se sabe si hizo falta mirar la red: falta su gemelo» y, si pide borrar, una mezcla fija que borre lo mismo (58.4). Si pide uno solo: «ahí no hizo falta» (58.2).
- *4.* Valen los acuerdos con que se leyó Hopper (`regla.py abierto`, letras a hasta e).
- *5.* En texto y frases va «10 de las peores mezclas» (53); «las 10 peores» queda para títulos, tablas y archivos.

**Prueba A** (62.1)

- *6.* La referencia de Walker2d es la más alta entre sus dos líneas y repartir parejo, que ahí es la mezcla de Optuna (53.2). Si manda repartir parejo, «aguanta» pide pasar contra él, mezcla por mezcla, y contra la mejor línea.
- *7.* En la frase 2 manda la menos favorable de las dos comparaciones, como en B.
- *8.* Si `ap35` y el AP de mullo no coinciden (97.5 %), no se escribe nada que compare las dos máquinas: ni las frases 1 y 2, ni si la etapa pasa, ni la 62.5, que por eso se lee después de A1. Quedan `qsana`, `apsana` y `apc` entre sí, sin frase; lo ya leído lleva el aviso. La confirmación contesta contra AP y repartir parejo; para «protege» hay que repetir en xi la mezcla mala. La de `apsana` corre sólo si el autor lo pide.
- *9 y 15.* En la frase 2, la 62.5 y las confirmaciones, «pierde» es quedar bajo AP al 95 % en cualquier robot (58); en la del Q-learning, también bajo repartir parejo. Entonces no va la frase a favor, y la oración empieza por ahí.
- *10.* Se espera a los tres robots y se lee una vez. Lo que falte el 6 de enero queda pendiente.

**¿Mejora el AOS sin estado (AP) con otro premio?** (62.5)

- *11.* No llega a ×1.05, pero queda arriba al 97.5 %: «no mejora lo que se pedía (5 %)», con el intervalo y el tope. Abajo al 97.5 %: «rinde menos». Si en un robot pierde (9), no se confirma aunque llegue.
- *12.* Llega, pero el intervalo incluye ×1: «quedó arriba, pero puede ser azar; falta repetirlo». Si la confirmación no gana: «la primera vez podía ser azar, y al repetirlo tampoco se demostró», con los dos intervalos.
- *13 y 14.* El tope sale de Hopper y Walker2d juntos (97.5 %), con el de cada robot al lado. Un robot se nombra sólo si pasa solo; si ninguno: «no se puede decir en cuál».
- *16.* Su confirmación se lee completa o al cierre (26). Deciden Hopper y Walker2d juntos, con las mitades enteras en los dos; si no hay ninguna, van números sin frase. Si falta el péndulo, la frase nombra los otros dos y dice que en él falta repetirlo.
- *17.* «Es por el premio» pide ganarle a `apc` con las semillas nuevas, Hopper y Walker2d juntos (200 corridas; se leen gane quien gane). Si no, la frase a favor nombra los tres cambios: premio, máscara y regla de empates.

**El taller y la confirmación** (58 y 62.4)

- *18 y 19.* Al taller entran `qsana` (aprende 44 números, casillas por operadores) y el entrenado antes (99). SARSA y PPO, que la 58 también pedía, se cortaron el 24 de diciembre: es una desviación, y van en la tabla de versiones.
- *20.* Si el 2 de enero a las 18:00 a una le faltan corridas del taller, se confirma la otra y se dice por qué. Si les faltan a las dos, `qsana`, la que aprende menos números (58).
- *21.* La confirmación se lee siempre. Si es de `qsana` y la primera etapa de A no pasó, no va la frase 2 y se dice que A no se logró. Si al cierre `apc` no está entero, se lee sin él y tampoco va. Si se logra sin ganarle a `apc`, o sin él: «la ventaja puede venir de los dos arreglos y no del estado».
- *22 y 23.* «Ahí repartir parejo hace lo mismo» pide que el intervalo de 95 % quepa en ±10 %; si no, «ahí no se demostró que rinda más». «Rinde más que repartir parejo» pide 99 %: en A, con 10 semillas y con dos robots juntos.
- *25.* N cuenta toda versión con aprendizaje por refuerzo entrenada o corrida en algún robot, también las cortadas, sin los gemelos. M suma las medias corridas previas de todas, por robot; al lado, las de la confirmada. No se escribe «tres algoritmos clásicos»: a la prueba llegó sólo el Q-learning.
- *26.* Las dos confirmaciones cierran el 5 de enero a las 18:00, sin agregar nada después. Con una sola mitad vale la misma regla y se dice «con 5 semillas nuevas por mezcla». Sin ninguna, queda la primera lectura con «falta repetirlo».
- *27.* «Aguanta en k» va en la confirmación como dato secundario. La 4b no se repite: queda «vista una vez».

Los puntos 5 bis, 10 bis, 24 y 24 bis están en las 62.6 a 62.8. *Quedan para el autor:* qué va primero en xi (29); la prueba C (30), y los rivales del punto 3. *La regla de empates (28) ya está decidida:* ver 62.10.

### 62.10 La regla de empates entra, y la curva del péndulo (26 dic 2026, 11:46; con 0 corridas leídas de la prueba del Q-learning en Walker2d, de la confirmación y de la prueba A)

1. **Decisión del autor:** la tesis puede usar la regla de empates del NEAT original (`--tie-rule chica`) en las versiones con el premio nuevo (`qsana`, `apsana`, `apc`). Se declara que las demás corridas usan la otra. Así `qsana` puede ser la versión que se confirme.
2. **Curva del Q-learning entrenado antes en el péndulo (62.7, parte 2),** copiada de mullo con permiso del autor, 50 de 50 corridas, leída una vez: 31.0 s de promedio durante la corrida contra 27.7 de AP, ×1.13 [0.96, 1.33] (97.5 %), arriba en 8 de 10 mezclas. **No pasa la regla:** no se puede decir que en el péndulo rinda más durante la corrida; si hay ventaja, es a lo más de 33 %. Se esperaba que pasara, con ×1.15 y 0.7. Contra repartir parejo (7.7 s), ×4.75 [2.88, 7.82].

## 63. Rescatar al NEAT de siempre (péndulo; escrita el 24 dic 2026, 17:50, con la prueba de la sección 59 sin abrir y 0 corridas de lo que sigue)

**La pregunta.** Una corrida normal de NEAT, con las tasas estándar, se queda pegada porque la red se llena de neuronas. ¿La arregla el AOS con estado con la tabla que ya aprendió? La propuso el control independiente de la sección 60 (`logs/trabajo/entradas/control/informe.md`, sección 6). Vale la pena por dos razones. Es el caso que le importa a quien usa NEAT: no una mezcla sorteada ni una red dañada a propósito, sino la corrida que todos hacen. Y es el caso más favorable para mirar la red: ahí hay que borrar neuronas primero y agregar conexiones después, así que si mirar la red no se nota en éste, no se va a notar en otro del péndulo.

**Poblaciones.** Las 40 corridas del péndulo con las tasas estándar, ya terminadas (`AR_P10ref_idp_idp`, brazo `estandar`, semillas 851 a 890, generación 7500, 20 redes cada una). Las 40 terminan con la red llena: 360 neuronas ocultas (301 a 436) y 36 veces las conexiones iniciales; 35 conservan las tres señales de la 60.5. *Con ninguna se entrenó nada, y ninguna versión las ha usado.* Se diferencian de las de la sección 59 en que aquéllas parten todas sin las tres señales.

**Cómo.** Cada población sigue 1875 generaciones más, un cuarto de corrida, 25 decisiones. Todos los brazos de una población llevan la misma semilla nueva (8001 a 8040).

| brazo | qué es |
|---|---|
| seguir | las tasas estándar, como venía |
| AOS sin estado (AP) | el de la tesis, partiendo de las tasas estándar |
| repartir parejo | 1/11 a cada operador |
| mezcla que repara | la escrita a mano de la sección 59: 25 de cada 100 a «borrar neurona» y 25 a «agregar conexión» |
| gemelo | `rg_idp.txt`, el que aprendió sin mirar la red |
| **AOS con estado** | `rq_idp.txt`, la tabla del Q-learning de la sección 59, md5 `f0e261910b14774e91efeb076bc84883`, sin volver a entrenar |

`--op-mask` va en los mismos brazos que en la sección 59 (los tres últimos).

**Medida y cuenta.** Examen del mejor campeón posterior al cambio (100 episodios nuevos); diferencia dentro de cada población, en segundos; intervalo t de 97.5 % con las 40 poblaciones. Con el desvío de las ramas viejas (10 a 16 s) se ve una diferencia de 5 a 8 s en 80 de cada 100 pruebas.

**Regla.**
1. *«El AOS con estado rescata al NEAT de siempre»* si queda entero sobre cero contra seguir, contra el AOS sin estado (AP) y contra repartir parejo.
2. *«Hace falta mirar la red»* si además queda entero sobre cero contra la mezcla que repara y contra el gemelo. Si la 1 se cumple y la 2 queda en duda (ningún intervalo entero bajo cero), corre una sola vez más, con las semillas 8041 a 8080 y sólo esos tres brazos; se promedian las dos semillas de cada población y el intervalo pasa a 98.75 %.
3. *«Hace lo mismo»* sólo si todo el intervalo cabe en ±3.6 s (10 % de 36.4).
4. *Si no cumple la 1:* se escribe el intervalo y «no se demostró que el AOS con estado rescate al NEAT de siempre», y se cierra. *Si cumple la 1 y no la 2:* «rescata, y no se demostró que haga falta mirar la red ni en el caso más favorable», y no se busca más eso en el péndulo.
5. *El mecanismo,* siempre: neuronas ocultas y sensores sueltos de la población final de cada brazo, y a cuántas generaciones del cambio bajan de 32 ocultas. Si el examen sube y la red no se vacía, la explicación está mal y se dice.

**No se lanza** si en la sección 59 la tabla queda entera bajo el AOS sin estado (AP) o bajo repartir parejo.

**Los brazos de la sección 62** (`qsana` y `bsana`, Q-learning que aprende dentro de la corrida con la señal de la red) entran aquí con las mismas poblaciones y semillas si esa sección se lanza. Se leen con los puntos 3 y 4 de su regla, con intervalo de 99 %, y no cambian ninguna frase de ésta.

**Un brazo más, agregado antes de abrir la prueba (24 dic 2026, 20:11; 234 de las 240 ramas terminadas y ninguna leída).** *Una mezcla fija que borra tanto como la tabla:* 55 de cada 100 a «borrar neurona», 15 a «agregar conexión», 0.5 a «agregar neurona» y a «borrar conexión», y lo demás parejo, con la misma máscara. Mismas 40 poblaciones y semillas (`data/ciclo/SIEMPREf_idp.txt`, 40 ramas, unas 100 horas-hebra).
- *Por qué.* Al revisar por qué la tabla no le gana a las mezclas fijas en la sección 59 (`logs/trabajo/rescate59/porque/donde/informe.md`) apareció que la regla 2 compara dos cosas a la vez. Con la red llena la tabla pide borrar 60 de cada 100 veces; la mezcla que repara, 25, y el gemelo, 22. Si la tabla les gana puede ser porque mira la red o sólo porque borra más. Además, la mezcla fija deja de borrar sola cuando la red ya está vacía, porque la máscara no la deja pedir lo que no se puede hacer.
- *Qué cambia.* Para escribir «hace falta mirar la red» la tabla tiene que quedar entera sobre cero también contra este brazo. Si les gana a los otros dos y a éste no, la frase es: «lo que sirve es borrar más neuronas cuando la red está llena, y no hace falta mirarla».
- *Qué no cambia.* La regla 1, la 3, la 4 y la 5. No esperan a este brazo: se leen cuando estén las 240 ramas, y el brazo nuevo se lee aparte cuando esté completo. Si la regla 2 pide la segunda semilla, corre con los cuatro.
- *Predicción.* Este brazo, 24 a 31 s, igual o mejor que la tabla; que la tabla lo supere entero, 0.1.

**Hopper.** Sus 40 corridas con las tasas estándar también están guardadas (355 ocultas). Sólo si el péndulo cumple la 1 y la tabla de Hopper también pide borrar neurona en la red inflada.

**Predicción.** AOS con estado 26 a 32 s; mezcla que repara, 20 a 27; gemelo, 18 a 26; repartir parejo, 16 a 24; AP, 10 a 18; seguir, 7 a 10. Que supere a AP, 0.85; a repartir parejo, 0.7; a la que repara, 0.35. (En una cuenta sin robot, la red baja de 32 ocultas en 8 tramos con la tabla, 18 con la que repara, 24 con el gemelo y nunca repartiendo parejo.)

**Al lado del resultado, siempre.** (a) El campeón que esas corridas ya tenían da 25.4 s, porque es anterior a que la red se llenara: rescatar vale sólo si lo pasa, y se informa cuántas de las 40 lo pasan. (b) Empezar de nuevo con una mezcla sana da 36.4 s en media corrida. (c) La tabla costó 260 medias corridas de entrenamiento.

**Costo.** 240 ramas, unas 600 horas-hebra; la segunda semilla, 300 más; `qsana` y `bsana`, unas 100 cada uno.

### 63.1 Primera semilla (leída una sola vez el 24 dic 2026, 20:36; escrita a las 20:37; 240 de 240 ramas, 0 fallos; `results/siempre.csv`, md5 `814139ed8d7e6c26cbc3e6f5dab9516b`)

**Por la regla 1: «El AOS con estado rescata al NEAT de siempre».** Cada corrida sigue un cuarto más; 40 por fila; examen en segundos de 50, ± error estándar.

| cómo sigue | examen | supera a la mejor red que ya tenía | ocultas al final (mediana) | baja de 32 ocultas |
|---|---|---|---|---|
| seguir con las tasas estándar | 15.7 ± 2.0 | 4 de 40 | 456 | ninguna |
| AOS sin estado (AP) | 20.0 ± 2.0 | 10 | 370 | ninguna |
| gemelo, sin mirar la red | 24.0 ± 2.0 | 19 | 69 | 9 (a las 1798 generaciones) |
| repartir parejo | 25.3 ± 2.0 | 18 | 371 | ninguna |
| **AOS con estado (Q-learning)** | **29.8 ± 1.6** | **26** | **1** | **38 (a las 856)** |
| mezcla que repara, escrita a mano | 31.6 ± 1.7 | 27 | 0 | 38 (a las 1529) |

- *Regla 1, se cumple* (97.5 %): contra seguir, +14.1 s [+9.6, +18.5]; contra el AOS sin estado (AP), +9.8 [+6.1, +13.5]; contra repartir parejo, +4.5 [+0.6, +8.5].
- *Regla 2, en duda:* contra el gemelo, +5.8 s [+1.9, +9.8]; contra la mezcla que repara, −1.8 [−5.8, +2.1]. Como pide la regla, corren otra vez, con las semillas 8041 a 8080, esos brazos y la mezcla fija que borra tanto como la tabla (`SIEMPREb_idp.txt`, 160 ramas, en la cola desde las 20:37). La primera semilla de esa mezcla fija se lee aparte cuando esté completa.
- *El mecanismo calza.* La tabla vacía la red en 38 de 40 corridas y en la mitad del tiempo que la mezcla que repara. El AOS sin estado (AP) y repartir parejo no la vacían nunca.
- *Es la primera vez que mirar la red da una diferencia a favor.* Todavía no se puede decir que sea por mirarla: el gemelo, además, borra bastante menos.

**Al lado.** (a) La mejor red que esas corridas ya tenían, de antes de llenarse, da 25.4 s. La tabla la supera en 26 de 40 y por +4.4 s en promedio (95 %, [+1.0, +7.8]); seguir igual, en 4. (b) Empezar de nuevo con una mezcla sana da 36.4 s en media corrida. (c) La tabla costó 260 medias corridas de entrenamiento. (d) *Sin regla previa:* el AOS sin estado (AP) queda bajo repartir parejo (−5.3 s [−7.5, −3.1]): aquí el premio de siempre estorba.

**Contra lo que se predijo.** Acertadas: tabla 26 a 32 y gemelo 18 a 26. Falladas, todas por abajo: seguir (se esperaban 7 a 10), AP (10 a 18), repartir parejo (16 a 24) y la mezcla que repara (20 a 27). El agente del mecanismo había escrito que la tabla vaciaría la red antes que la mezcla que repara y perdería contra ella por menos de 6.8 s: se cumplen las dos.

**El brazo que borra lo mismo que la tabla** (agregado a las 20:11, antes de abrir la prueba; leído aparte y una sola vez el 24 dic 2026, 21:12; escrito a las 21:13; 40 de 40 ramas, 0 fallos; `results/siempre.csv`, md5 `018288086309d25a1d88678f3c59f0cb`). La mezcla fija con 55 de cada 100 a «borrar neurona», la máscara y nada que mire la red da **32.8 ± 1.2 s**: supera a la mejor red que ya tenía en 29 de 40, deja 0 ocultas y vacía las 40, a las 842 generaciones.

- *La tabla contra este brazo:* −3.0 s [−7.4, +1.3] (97.5 %). No le gana, así que «hace falta mirar la red» no se puede escribir con esta semilla. La frase que corresponde si la segunda lo confirma es la del punto 4 de la regla: «rescata, y no se demostró que haga falta mirar la red ni en el caso más favorable». (Corregido a las 21:28. Aquí decía otra, «lo que sirve es borrar más neuronas…, y no hace falta mirarla», que la regla reserva para cuando la tabla le gana al gemelo y a la que repara; a la que repara no le gana.)
- *De dónde salía la ventaja sobre el gemelo:* de la dosis. Este brazo y la tabla vacían la red igual de rápido (842 y 856 generaciones); el gemelo borra menos, tarda 1798 y sólo la vacía en 9 de 40. Este brazo le gana al gemelo por +8.8 s [+4.2, +13.4] sin mirar nada.
- *La máscara ayuda a que la mezcla fija pare sola.* Con `--op-mask` a cada hijo se le sortea sólo entre los operadores que se le pueden aplicar, y cuando no queda ninguna oculta «borrar neurona» deja de salir. Sin máscara también dejaría de borrar, porque el programa sortea hasta tres veces; cambiaría que 17 a 34 de cada 100 hijos nacerían sin operador (calculado). Nadie corrió este brazo sin ella (corregido a las 21:28).
- *Predicción:* 24 a 31 s, igual o mejor que la tabla. Acertada la comparación; el nivel queda 1.8 s arriba del rango.
- *Contra los demás, sin regla previa* (97.5 %): AP +12.8 [+8.6, +17.0]; repartir parejo +7.5 [+3.1, +12.0]; la escrita a mano +1.2 [−3.0, +5.4]; la mejor red que ya tenía +7.4 [+2.7, +12.2].

Esto corrige el último punto de la lista de más arriba («es la primera vez que mirar la red da una diferencia a favor»): la diferencia está, y se explica por cuánto borra cada uno.

**Predicción para la segunda semilla** (escrita el 24 dic 2026 a las 21:28; `SIEMPREb` va en 91 de 160 y no se ha abierto). Promedio de las dos semillas, intervalo de 98.75 %:

| la tabla menos… | se espera (90 de cada 100 veces) | entera sobre cero | entera bajo cero |
|---|---|---|---|
| su gemelo | +5.7 s (+3.9 a +7.6) | 0.95 | 0 |
| la escrita a mano para reparar | −1.9 s (−3.7 a 0) | menos de 0.01 | 0.1 |
| la mezcla fija que borra lo mismo | −3.0 s (−4.9 a −1.1) | menos de 0.01 | 0.25 |

Motivo: arreglar una corrida llena va junto con vaciarla. Las tres formas de seguir que la vacían dan 29.8 a 32.8 s y las cuatro que no, 15.7 a 25.3. La mezcla fija sola, en la segunda semilla: 32.5 s (29 a 36), y vacía la red en 38 o más de las 40. Desmiente la explicación que la tabla quede entera sobre la mezcla que repara o sobre la fija, o que no le gane a su gemelo.

*Una pista del mecanismo, medida en la primera semilla después de predecir y sin revisar por otro agente:* con la red ya vacía la tabla le sigue dando 45 de cada 100 hijos a «agregar conexión» y 33 a los pesos y las neuronas; la escrita a mano, 20 y 61; la que borra lo mismo, 5 y 78. A la tabla le falta una casilla para la red sana: sigue reparando cuando ya no hay nada que reparar. El Q-learning de la sección 62 sí la tiene.

**Lo que cuesta correr cada red** (descriptivo, sin regla previa; 24 dic 2026, 21:23; `scripts_costo_red.sh siempre`, `analysis/costo_lee.py`). Operaciones de sinapsis por segundo del campeón, en 5 episodios nuevos; mediana de 40 redes y, entre corchetes, cuántas veces lo de la tabla (95 %):

| red | neuronas | conexiones | operaciones de sinapsis por segundo |
|---|---|---|---|
| mezcla fija que borra lo mismo | 20 | 33 | 1 300 (×0.6 [0.4, 0.8]) |
| **AOS con estado (Q-learning)** | 22 | 66 | **2 600** |
| mezcla fija escrita a mano | 51 | 92 | 2 900 (×1.1 [0.8, 1.5]) |
| la red que ya tenía | 140 | 431 | 11 900 (×4.0 [3.3, 5.0]) |
| AOS sin estado (AP) | 374 | 905 | 18 200 (×6.4 [5.1, 8.1]) |
| seguir igual | 416 | 1412 | 41 200 (×13.2 [10.7, 16.3]) |

En un chip neuromórfico eso es lo que se paga. La red arreglada aguanta más y trabaja 13 veces menos que si la corrida hubiera seguido igual. *Ojo:* esos 5 episodios son los mismos para todas las redes y en el péndulo salieron difíciles (cada brazo saca ahí entre 0.6 y 0.75 de su examen); por eso el nivel se lee siempre del examen. Repetido con 100 episodios nuevos, el examen de 80 de estas redes da 30.7 y 28.1 s contra 32.8 y 29.8: calza, dentro de lo que mueve sortear cien episodios. *Figura:* `results/figs_azar100/costo.png` (`analysis/fig_costo.py`).

*Figura:* `results/figs_azar100/siempre.png` (`analysis/fig_siempre.py`).

### 63.2 Segunda semilla (leída una sola vez el 24 dic 2026, 22:22; escrita a las 22:23; 160 de 160 ramas, 0 fallos; `results/siempre.csv`, md5 `fe66a2c9bf84091aa4b4edb5f4d1f596`)

**Por la regla 4: «El AOS con estado rescata al NEAT de siempre, y no se demostró que haga falta mirar la red ni en el caso más favorable».** Eso no se busca más en el péndulo. Las mismas 40 corridas, con otro azar (semillas 8041 a 8080); examen en segundos de 50, ± error estándar.

| cómo sigue | primera semilla | segunda semilla | promedio | vacía la red en la segunda |
|---|---|---|---|---|
| **AOS con estado (Q-learning)** | 29.8 ± 1.6 | **32.6 ± 1.2** | 31.2 | 37 de 40, a las 859 generaciones |
| mezcla fija que borra lo mismo | 32.8 ± 1.2 | 35.5 ± 1.0 | 34.2 | 40, a las 833 |
| mezcla que repara, escrita a mano | 31.6 ± 1.7 | 28.3 ± 1.8 | 30.0 | 37, a las 1495 |
| gemelo, sin mirar la red | 24.0 ± 2.0 | 25.4 ± 1.9 | 24.7 | 11, a las 1750 |

- *La tabla contra cada uno* (promedio de las dos semillas, 98.75 %): su gemelo, +6.5 s [+2.8, +10.2]; la que repara, +1.2 [−1.8, +4.2]; la que borra lo mismo, −3.0 [−6.5, +0.6]. Contra esta última el intervalo de 95 % queda entero bajo cero ([−5.7, −0.2]): lo más probable es que la mezcla fija rinda algo más.
- *Lo que se repite.* El Q-learning vuelve a arreglar esas corridas: 32.6 s, y en 29 de las 40 supera a la mejor red que ya tenían (25.4 s en promedio).
- *Por qué,* igual que en la primera: arreglar la corrida va junto con vaciar la red, y para vaciarla basta borrar bastante. Los tres brazos que la vacían en 37 o más de las 40 dan 28.3 a 35.5 s; el gemelo, que la vacía en 11, da 25.4.
- *Contra lo que se predijo* (63.1, escrito sin abrirla): acertadas la ventaja sobre el gemelo (+3.9 a +7.6), la diferencia con la que borra lo mismo (−4.9 a −1.1) y el nivel de ésta (29 a 36 s, 40 de 40 vacías). Fallada la que repara: se esperaba igual o mejor que la tabla (−3.7 a 0) y salió 1.2 s abajo. No pasó nada de lo que desmentía la explicación.
- *Cuánto pesa el azar.* La mezcla que repara cambió 3.3 s entre una semilla y otra con las mismas 40 poblaciones. Con una sola semilla, una diferencia de menos de 5 s no se puede leer.

*Lo que falta para que mirar la red pueda servir:* la tabla no tiene casilla para la red sana y le sigue dando casi la mitad de los hijos a «agregar conexión» cuando ya no hay nada que arreglar (63.1). El Q-learning de la sección 62 sí la tiene, y corre sobre estas mismas 40 corridas en su prueba E.

## 64. ¿A qué robots les cuesta caro elegir mal los operadores? (escrita el 24 dic 2026 y puesta aquí a las 20:27, con 0 corridas de la prueba y 0 de la calibración de los robots nuevos)

**Pregunta.** Con una mezcla de operadores cualquiera, el doble péndulo pierde 60 de cada 100 puntos de su nivel; Walker2d, 23; Hopper, 11. ¿Es una casualidad del péndulo o les pasa a otros robots? ¿Se puede anticipar a cuáles, sin correr nada? ¿Ayuda ahí el AOS sin estado (AP)? ¿Y el AOS con estado (Q-learning)?

**Por qué.** La 60.5 da una razón: cada sensor cuelga de unas pocas neuronas de motor, y con pocas es fácil que quede suelto. Si es así, basta contarlas. Pero esa razón se armó mirando esos tres robots. Falta probarla en otros, con lo esperado escrito antes.

**Robots.** Seis de librería, sin tocar. Los cinco primeros deciden: son los baratos con 2 o 4 neuronas de motor (cada motor usa dos, una por sentido). Pusher es el contraste.

| robot | entradas | neuronas de motor | sensores sueltos sin robot, de 100 | según contar, ¿le cuesta caro? | puntos que apostamos que pierde | ¿tarda en aprenderse? |
|---|---|---|---|---|---|---|
| carro con barra (dm_control, *swingup*) | 10 | 2 | 61 | sí | 20 | no |
| InvertedPendulum (Gymnasium) | 8 | 2 | 61 | sí | 5 | no |
| punto (dm_control, *point mass easy*) | 8 | 4 | 47 | sí | 15 | en el límite |
| brazo (dm_control, *reacher easy*) | 12 | 4 | 44 | sí | 35 | sí, apenas |
| Reacher (Gymnasium) | 20 | 4 | 38 | sí | 30 | no |
| **Pusher** (Gymnasium) | 38 | 14 | 11 | no | 20 | no |

*Segunda tanda, si queda máquina:* Swimmer (4 neuronas de motor; según contar, sí; apuesta, 15; tarda), HalfCheetah (12; no; 20; no tarda) y la red que no cambia en los tres robots conocidos. Agrega filas a la tabla y no cambia ninguna frase. *Fuera:* la copa con bola, porque quieta ya gana 23 de 200 episodios; los demás de 8 neuronas de motor o más, porque son caros y no deciden; y `pendulum` y `acrobot` de dm_control, porque habría que portarlos.

**Qué se corre.** Media corrida: 3750 generaciones, 20 redes, 2 especies, con la calibración de la sección 50. Las mezclas son las 40 primeras de las cien sorteadas (sección 34).

| brazo | qué es | corridas por robot | semillas |
|---|---|---|---|
| la red que no cambia | cada mezcla sin los cinco operadores que cambian la red: agregar conexión, agregar neurona, prender o apagar una conexión, borrar conexión y borrar neurona | 40 | 9100 + número de la mezcla |
| una mezcla cualquiera | la misma mezcla, completa | 40 | las mismas |
| AOS sin estado (AP) | el de la tesis, partiendo de cada mezcla | 40 | las mismas |
| AOS con estado (Q-learning) | el brazo `qsana` de la sección 62, partiendo de cada mezcla; se agrega cuando esté listo y no cambia la regla | 40 | las mismas |
| repartir parejo; tasas estándar de NEAT | para comparar | 20 y 20 | 9141 a 9160 |

**Medida.** *Nivel final:* el mejor de la población en 20 episodios reservados, promedio de la generación 2625 a la 3750. *Escala:* 0 es el robot sin evolucionar (lo más alto entre el robot quieto y las redes de la generación 0); 100 es la red que no cambia. Una mezcla *pierde* los puntos que le faltan para 100. El AOS sin estado (AP) y el AOS con estado (Q-learning) *evitan* los puntos que suben sobre esa misma mezcla. El examen del campeón va al lado: no puede decidir, porque en una tarea fácil el mejor campeón aparece antes del daño.

**Regla** (en `analysis/robots_nuevos.py`, que aplica la regla y escribe la frase).
1. *Quién entra.* El robot que pasa la calibración (NEAT estándar aprende: su examen queda 2 desvíos sobre el robot sin evolucionar) y en el que la red que no cambia queda 2 desvíos sobre el 0. Se decide sin mirar ninguna mezcla. **Perder poco no saca a nadie.** Si de los cinco quedan menos de cuatro, no se lee hasta correr Swimmer, que pasa a decidir. Si Pusher no entra, la frase va sin contraste.
2. *Le cuesta caro:* pierde 30 puntos o más, con el intervalo de 99 % entero sobre 0. El 30 queda entre Walker2d (23) y el doble péndulo (60). De 20 a 40 se anota «al límite». No es lo mismo que «hundirse», que en la tesis es quedar bajo la mitad: eso va al lado.
3. *¿A cuántos?* Se cuenta en los cinco. Eso da la frase.
4. *Tarda en aprenderse:* en su curva de entrenamiento, la red que no cambia pasa la mitad de su nivel después de la generación en que, sin robot, ya se soltó el 10 % de los sensores (InvertedPendulum 14, carro 16, punto 112, brazo 183, Reacher 328). Un robot que se aprende antes no pone a prueba la explicación.
5. *¿Ayuda el AOS sin estado (AP)? ¿Y el AOS con estado (Q-learning)?* Cada uno se mira en el promedio de los cinco robots, sin elegir ninguno. *Evita parte del daño:* queda sobre la mezcla con que partió. *Ahí vale la pena:* además queda sobre repartir parejo y sobre las tasas estándar. Intervalos de 97.5 %, porque es la misma pregunta dos veces.
6. *AOS con estado (Q-learning) contra AOS sin estado (AP):* mezcla por mezcla, intervalo de 95 %. «Rinde más» o «rinde menos» si queda entero de un lado de 0; «hace lo mismo» sólo si cabe en ±10 puntos; si no, «no se distingue».
7. *¿Qué mezclas son malas?* En cada robot, correlación de rangos entre el nivel de cada mezcla y la parte de la corrida que su red pasa sana en NEAT sin robot. «Sí» si el promedio de los seis queda sobre 0 con el intervalo de 95 %, sorteando las mismas mezclas en todos. En los tres conocidos da 0.54, 0.45 y 0.39.
8. *Se lee una vez,* con todos los robots lanzados completos y después de leer la sección 61. El AOS con estado (Q-learning) y la segunda tanda se agregan después, completos, sin cambiar lo ya escrito.

**Qué se escribe.**

| ¿a cuántos de los cinco les cuesta caro? | frase |
|---|---|
| a 3 o más | «Lo del doble péndulo no es una casualidad: a N de 5 robots nuevos con 2 o 4 neuronas de motor también les cuesta caro elegir mal los operadores.» Si a Pusher no: «Contar neuronas de motor lo anticipó en N + 1 de 6 robots.» Si a Pusher también: «contar neuronas de motor no dice a quién le pasa.» |
| a 1 o 2 | «Elegir mal los operadores les cuesta caro a N de 5 robots nuevos con 2 o 4 neuronas de motor (cuáles); a los otros, no. Contar neuronas de motor no basta para anticiparlo.» Si son justo los que tardan: «Les pasa justo a los que tardan en aprenderse: es una pista nueva, no una prueba.» |
| a ninguno | «En 5 robots nuevos con 2 o 4 neuronas de motor, elegir mal los operadores cuesta poco: X de cada 100 puntos.» Si tres o más tardan: «Lo del doble péndulo es la excepción.» Si no: «No alcanza para decir que el doble péndulo sea la excepción: N de 5 se aprenden antes de que se les suelten los sensores.» |

| el AOS sin estado (AP); igual para el AOS con estado (Q-learning) | frase |
|---|---|
| queda sobre la mezcla con que partió | «evita parte del daño: X de los Y puntos que se pierden en promedio, sin tener que saber de antemano que conviene no tocar la red.» Si también supera a repartir parejo y a las tasas estándar: «ahí vale la pena». Si no: «no se ve que supere a (cuál): frente a eso no se puede decir que valga la pena» |
| no se separa de ella | «no se ve que evite el daño» |
| queda bajo ella | «rinde menos que la mezcla con que partió» |
| queda sobre ella, pero en promedio no se pierde nada | «rinde X puntos más que la mezcla con que partió, pero en promedio no había daño que evitar» |

*Qué mezclas:* «Sin correr el robot se puede anticipar en parte qué mezclas son malas», o «La cuenta sin robot no sirvió para anticipar qué mezclas son malas». *Si en un robot una mezcla cualquiera rinde más que la red que no cambia* (99 %): «En (cuál), cambiar la red ayuda».

| junto con la sección 61 | si ahí perder sensores es parte de la causa | si ahí no queda probado |
|---|---|---|
| aquí, a 3 o más | «con pocas neuronas de motor es fácil perder sensores, y eso hunde a la red» | «les pasa a varios robots con pocas neuronas de motor; no sabemos si es por los sensores» |
| aquí, a 1 o 2 | «en el doble péndulo perder sensores es parte de la causa; otros robots con pocas neuronas de motor aguantan» | «les pasa a algunos robots con pocas neuronas de motor y a otros no; no sabemos por qué» |
| aquí, a ninguno | la misma de arriba | «el doble péndulo es la excepción, y la causa no está probada»; si menos de tres tardan, «sólo se ha visto en el doble péndulo, y la causa no está probada» |

**Qué espero.** Contar neuronas de motor dice que les cuesta caro a los cinco y a Pusher no. *Creo que no va a salir así:* varios se aprenden enseguida, antes de perder sensores. Con las apuestas de la tabla y datos inventados, de cada 100 pruebas sale «a 1 o 2» en 88, «a ninguno» en 8 y «a 3 o más» en 4. Probabilidades: 3 o más, 0.10; 1 o 2, 0.70; ninguno, 0.20. Que se pueda anticipar qué mezclas son malas, 0.80. Que el AOS sin estado (AP) evite parte del daño, 0.60; que ahí valga la pena, 0.30. Que el AOS con estado (Q-learning) haga lo mismo que él, 0.60.

**Qué tan fina es la prueba** (datos inventados, con una dispersión parecida a la de los tres conocidos). Un robot que de verdad pierde 50 puntos se cuenta como caro siempre; uno que pierde 40, 92 de cada 100 veces; 30, 54; 23, 20; 17, 3; 10, nunca. Con las apuestas de la tabla, si el AOS sin estado (AP) deja la pérdida en 10 puntos, se nota 81 de cada 100 veces; si la deja en 16, sólo 17. Falsos sí, de cada 100: «evita parte del daño», 2; «ahí vale la pena», 1; «qué mezclas», 3.

**Siempre al lado.**
- *Tener pocas neuronas de motor, ser un robot chico y equilibrar algo van juntos.* Esto dice si contar sirve para anticipar, no que las neuronas de motor sean la causa. La causa la ve la sección 61.
- *La red que no cambia es también el rival más simple.* Quien ya sabe que no conviene tocar la red no necesita el AOS sin estado (AP) ni el AOS con estado (Q-learning). Además recibe más cambios de pesos y de neurona: 1.7 veces los de la mezcla completa, en la mezcla del medio.
- *Los tres conocidos están medidos con otra vara.* Sus 60, 23 y 11 puntos son contra su mejor referencia (Optuna en el doble péndulo, repartir parejo en los otros dos) y no contra la red que no cambia. Con la segunda tanda quedan en la misma escala.
- *Todo es con 20 redes y media corrida.* En el péndulo, con 150 redes y las mismas evaluaciones, el problema casi desaparece.
- *El brazo y Reacher se parecen:* los dos son un brazo de dos barras que busca una meta. En el punto cada motor mueve un solo eje, y un sensor les sirve a dos de las cuatro neuronas.
- *No son del todo nuevos.* Los seis, o una versión de ellos, ya se corrieron en noviembre con otro controlador y sin probar mezclas al azar. En InvertedPendulum y el brazo se probó además un AOS sin estado (la variante MW): ganancia chica en uno, empate en el otro. De ahí se sabe que varios se aprenden pronto, y con eso a la vista se eligieron la medida y las apuestas.
- *La calibración no es idéntica a la de los robots de la tesis* (sección 50): el campeón se elige con 30 episodios, la primera vuelta usa los 10 mejores de 30 corridas y los empates van hacia la ganancia 28.
- *Por qué estos robots y no toda la librería.* La sección 50 prometía todas las tareas MuJoCo de Gymnasium para comparar métodos; no llegó a correr y ésta la reemplaza. Aquí la pregunta es otra y sólo pide robots con pocas neuronas de motor y uno de contraste. La 51 dice que no se agregan robots para salvar un resultado: por eso todo está escrito antes y se informa salga lo que salga.
- *El AOS con estado (Q-learning)* usa la mezcla de partida sólo en la primera generación: sus 40 corridas son casi 40 semillas de lo mismo. Lleva además la regla de empates del NEAT original; cuánto pone cada cosa lo dice la sección 62.
- *Otra explicación, que aquí no se prueba:* el azar del puntaje. Si una red buena saca a ratos un puntaje malo, NEAT la pierde.

**Antecedentes.** Sipper y otros (2018): en muchos problemas sirven muchas configuraciones de un algoritmo evolutivo. Pushak y Hoos (2018): ajustar parámetros suele ser más fácil de lo que se cree. Adkins, Bowling y White (2024): cómo medir cuánto depende un algoritmo de afinarlo en cada entorno. De los tres se leyó sólo el resumen. Kohl (2009) mide una propiedad de la tarea para decir dónde rinde mal NEAT y deja el anticiparlo como trabajo futuro (9.3.1). No encontramos un trabajo que ya conteste esta pregunta; no es una revisión completa.

**Costo,** en horas-hebra (una hora de mullo entero son 560).

| | carro | InvertedPendulum | punto | brazo | Reacher | Pusher | los seis |
|---|---|---|---|---|---|---|---|
| calibrar (160 corridas) | 57 | 94 | 20 | 24 | 7 | 35 | 237 |
| las 160 corridas de la prueba | 286 | 400 | 93 | 106 | 29 | 134 | 1048 |

Son 1285, o sea 2.3 horas de mullo entero. El AOS con estado (Q-learning) suma 262. La segunda tanda cuesta 1469 (Swimmer), 1445 (HalfCheetah) y 1116 (la red que no cambia en los tres conocidos, semilla 801).

*De dónde sale cada número:* `logs/trabajo/robots/`. Lo que pierden los conocidos, `diseno/conocidos.txt`; sensores sueltos, `sin_robot/prediccion.csv` (md5 8aa1dab6…); la cuenta por mezcla, `data/prediccion/robots_sin_robot.csv` (md5 9b1b597f…); apuestas, `diseno/seccion64_borrador.md`; generaciones del 10 %, `critica_cuenta/mi_cuando.txt`; costos y puntaje del robot quieto, `recetas/`; qué tan fina es, `final/fineza.txt` y `python3 analysis/robots_nuevos.py ensayo`. Los comandos, `final/lanzar.md`.

*La hizo un trabajo de seis agentes: tres prepararon la cuenta sin robot, las recetas y el diseño; dos la atacaron y uno la cerró (`logs/trabajo/robots/`). Puesta aquí el 24 dic 2026, 20:27, con 0 corridas de la calibración y 0 de la prueba.*
