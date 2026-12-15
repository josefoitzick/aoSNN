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
Nota: con 2 especies de 10–15 individuos nace de un cruce ~49 % de los hijos (58 % con 150): se informa.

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

- Regla 1 (pasa): peor celda contra el caso 2 = 0.90 (Walker a3); el de 11 variables 0.79, el sin estado 0.25. Se cumple.
- Regla 2 (reemplaza al de 11): no, por una celda (péndulo a5, IC entero bajo 1). Queda como ablación: con 4 variables de estado
  el crítico rinde lo mismo que con 11 en 13 de 14 celdas. Las 7 variables quitadas no aportaban ni estorbaban.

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
