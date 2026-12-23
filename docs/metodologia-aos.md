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
| de cada 100 corridas, terminan mal: fuera de su tamaño en g750 / en su tamaño | 62 / 6 | 16 / 1 |
| la forma de la red, con la recta congelada, explica de lo que no es azar | 100 % [86, 100]: pasa | 50 % [23, 100]: **no pasa** |
| la forma calculada sin correr el robot explica | 91 % [71, 100]: pasa | 75 % [43, 100]: **no pasa** |
| las 10 mejor puestas sin robot, menos el promedio de las cien | +13.4 s [+10.7, +16.2] | +1.2 m [+0.1, +2.2] |
| operadores que se relacionan con el nivel | borrar conexión −0.55, agregar conexión +0.49, agregar neurona −0.32 | borrar conexión −0.31 (99.7 %: [−0.59, +0.01]) y agregar neurona −0.22 [−0.39, −0.03] |
| ¿sabe el AOS con estado (árboles) qué mezclas son malas? | sí, +0.59 [0.45, 0.70] | no concluye, +0.29 [0.10, 0.46] |

1. *En Hopper la mezcla importa bastante menos.* Entre dos mezclas al azar hay menos distancia que entre dos semillas de la misma mezcla. En el péndulo son parecidas, y las dos son grandes.
2. *La relación con el tamaño de la red se repite, más débil.* Las mezclas que deforman la red caminan 10.9 m y las que la conservan 13.2, y salirse de tamaño temprano anuncia un mal final. Pero dos predicciones no llegan a su mínimo (piso sobre 50 %): con dos semillas por mezcla, sólo 39 % de lo que separa a las mezclas de Hopper no es azar, y así no se puede afirmar cuánto explica la forma.
3. *Falta para responder «¿cualquier mezcla sirve?» en Hopper:* las 40 semillas de la uniforme y de la de Optuna, que corren a continuación. Con las 2 que hay (10.7 y 14.5 m) la cuenta no sirve: llegarían al 80 % de Optuna 66 de 100, con intervalo [15, 94].
4. *El nivel de referencia viejo de Hopper a media corrida (11.6 m) está bajo:* el promedio de las cien mezclas al azar ya es 11.8. Se reemplaza por el de esas 40 semillas en todas las secciones que lo usan (36, 39 y 42), igual que se hizo en el péndulo.
5. *Exploratorio, sin regla, hecho después de ver el punto 2* (`analysis/azar100_forma_cv.py`): si la recta se ajusta con las mismas cien mezclas, prediciendo siempre las que no vio, los tres números de la forma explican 95 % [31, 100] en Hopper y 100 % [80, 100] en el péndulo, y agregar cuánto lleva la mezcla de cada operador no mejora nada (+4 y −9 puntos). O sea, en Hopper los datos son
   compatibles con que todo pase por la forma de la red, pero con dos semillas por mezcla no alcanzan para afirmarlo. La prueba de verdad es la intervención: fijar la forma y ver si la mezcla deja de importar (secciones 36 y 40).

## 35. Rescate: las 10 peores mezclas contra los dos AOS (escrita el 22 dic 2026, 20:55, con 0 corridas del filtro terminadas)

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

## 36. Las cien mezclas con un AOS encima (escrita el 23 dic 2026, 00:23, con 0 corridas de esta sección y sin leer ni el filtro ni el piloto)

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
| sin tocar la estructura | +0.07 [−0.06, 0.18] / +0.01 [−0.19, 0.16]: basta con no tocarla | +0.73 [0.48, 0.94] / +0.75 [0.56, 0.92]: ahí no basta |
| mezcla fija hecha para el problema | +0.13 [−0.02, 0.32] / +0.07 [−0.14, 0.28] | −0.11 [−0.46, 0.24] / −0.08 [−0.34, 0.23] |

- *Es la primera vez que los dos AOS se separan con claridad en el péndulo.* El AOS sin estado queda debajo en las 10 semillas sin operadores que borren, y en 8 de 10 con la red rala.
- *Por qué falla el AOS sin estado.* Con la lista completa de operadores, su premio favorece borrar neuronas, y eso le deja la red chica sin que lo busque. Sin operadores que borren no tiene cómo: la red termina en 451 neuronas y 1370 conexiones, y además deja `perturb_w` en 2 %. La uniforme infla la red igual (437 neuronas) y rinde 24.9 s, así que no todo es tamaño: ahí el AOS sin estado empeora a la mezcla de la que
  parte. Con la red rala hace lo contrario de lo que hace falta: gasta 23 % en borrar neurona y la red se queda con la mitad de las conexiones.
- *Qué hace el AOS con estado.* Sin que se le diga cuál es el problema, en un caso deja de agregar (0 % en los dos operadores que agregan) y en el otro agrega conexiones hasta completar la red (36 conexiones es la inicial normal; termina con 32 a 35).
- *Con la red rala no recupera todo:* 0.74 y 0.77 del nivel normal, bajo el 0.85 que se pedía.
- *Lo que hay que decir al lado:* quien ya sabe cuál es el problema puede armar una mezcla fija para él, y rinde lo mismo. Lo que el AOS con estado ahorra es saberlo. Y sin operadores que borren también basta con no tocar la estructura.
- *Predicciones.* Acertó en quién gana; subestimó cuánto daña la red rala a la uniforme (0.4 previsto, 0.06 medido) y a las tasas de NEAT 2002 (0.7 y 0.07).
- Es un robot. No decide hasta tener los tres.
- *Precisión del 23 dic, 11:33.* Los intervalos de arriba salen de remuestrear 10 semillas, que los deja algo angostos. Con la t de Student todas las conclusiones se mantienen menos una: sin operadores que borren, `mantiene` contra la uniforme
  queda en [−0.03, 0.58], o sea que con esta versión y un solo robot «protege» no está del todo decidido ahí (con `aprende` sí, [0.07, 0.61]). La sección 39.2 lo repite con semillas nuevas en la otra máquina. Desde ahora, en cada robot por separado se usa la t.

### 39.2 ¿Es cosa de AP, o de cualquier AOS sin estado? ¿Y las reglas publicadas que miran el tamaño? (escrita el 23 dic 2026, 11:34, con 0 corridas; la tabla sin robot, 11:43)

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
| `c050`, `c025`, `c012` | 0.5, 0.25 y 0.12 | 1.1 | AOS con estado |
| `q050`, `q025`, `q012` | 0.5, 0.25 y 0.12, sorteadas al partir | 1 | nadie: la mezcla no trae los operadores que cambian la estructura (cómo parten, abajo) |
| `n4` | 1 | 4 | AOS con estado |
| `n4c4` (péndulo y Hopper), `n2c2` (Walker2d) | 4 (2 en Walker2d) | 4 (2 en Walker2d) | AOS con estado |

*Cómo parten los brazos `q`* (corregido a las 10:36, con 0 corridas). Cada una de las 20 redes sortea exactamente la cantidad pedida de conexiones (`--init-exacta`), y el hijo de dos padres empatados hereda la estructura de uno solo (`--tie-rule chica`, como el NEAT original). Así la red tiene siempre el tamaño pedido, y el rival conserva su ventaja: la selección puede quedarse con el mejor de 20 sorteos. Con el sorteo por par y nuestro cruce, el péndulo se iba de 0.5 a entre 0.44 y 0.97 veces las conexiones, porque dos padres empatados suman sus genes.

*Lectura* (`analysis/tamano.py`), por robot, examen en fracción de la mezcla de Optuna a corrida entera (en Walker2d, de la uniforme; las 40 semillas de la sección 35), pareado por semilla, con t de Student. Cuando una regla tiene un margen de ±0.10, primero se mira si el intervalo cabe entero en él («en la práctica dan lo mismo») y sólo si no cabe se pregunta de qué lado queda.

1. *¿Obedece?* Igual que arriba: mediana de 80 % o más de las generaciones a menos de 15 % de lo pedido, casilla por casilla. En el péndulo se espera que `c012` no obedezca (sin robot queda en 0.18).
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

## 42. NEAT tal como se usa, con y sin AOS (escrita el 23 dic 2026, 05:37, con 0 corridas de los brazos nuevos)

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

### 43.1 Lo mismo en Hopper y Walker2d, sólo si en el péndulo se cumple (escrita el 23 dic 2026, 12:37, con 0 corridas; la prueba del péndulo va a la mitad y no se ha leído ningún puntaje suyo)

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

*Dos brazos más, agregados el 23 dic, 12:51, con 0 corridas de esta sección:* `uniforme` y `uni_estado` (repartir parejo, solo y con el AOS con estado simple encima; sección 42.1). Son 240 corridas más. Agregan la **lectura 1 bis**, tan principal como la 1: `uni_estado` contra NEAT estándar, con la misma cuenta. Como ahora son dos, las dos usan intervalo de 97.5 %. Si pasa: «sin afinar nada, también en tareas que no se usaron para
diseñarlo». Al lado va siempre `uni_estado` contra `uniforme`, con 95 %, que dice cuánto pone el AOS. Predicción: probabilidad de mejora 0.62 contra NEAT estándar, que pase 0.75; contra `uniforme`, 0.53.

**Predicciones.** Probabilidad de mejora contra NEAT estándar: InvertedPendulum 0.5, Swimmer 0.6, HalfCheetah 0.75, Reacher 0.5, Pusher 0.5 y Ant 0.7; promedio 0.61. Que pase la lectura 1: 0.8. Que no pierda en ninguna tarea: 0.7. Que contra `congelar` no se distinga: 0.7.

**Orden.** La calibración entra a la cola de mullo detrás de los bloques del péndulo. La comparación parte cuando se sepa qué versión del AOS con estado queda. No cuenta para el tope de pruebas en Hopper y Walker2d (regla 5 del cuaderno), porque no corre en ellos.

## 51. Qué va a decir la tesis según lo que salga en Hopper y Walker2d (escrita el 23 dic 2026, 11:58)

**Por qué.** El péndulo ya se leyó (secciones 35.2, 36 y 39.1) y ahí casi todo salió como se esperaba. Faltan Hopper y Walker2d, donde la mezcla importa menos. Con tantas pruebas en curso siempre va a haber alguna que salga bien, y sería fácil elegirla después como si hubiera sido la pregunta. Por eso queda escrito ahora qué se dice en cada caso y en qué orden.

*Leído a esta hora:* las secciones 35, 36 (sólo `mantiene`) y 39 en el péndulo, y el contraste de H6 en los tres robots. *Sin leer:* las secciones 34, 35, 36, 39, 40 y 42 en Hopper y Walker2d, y las secciones 39.2, 40 y 42 en el péndulo. Dos de los revisores de hoy vieron cuatro exámenes sueltos del filtro de Hopper; no se usaron para nada de lo que sigue.

**Salga lo que salga, la tesis dice esto:**

1. En el péndulo doble la mezcla importa mucho. Las cien al azar van de 2.0 a 39.3 s y, descontado el azar de las semillas, sólo 20 de 100 [8, 32] llegan al 80 % de lo que da la de Optuna.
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

*Agregado el 23 dic, 12:51* (leído lo mismo que en el párrafo anterior): entra un titular más, el **2 bis**, entre el 2 y el 3: *sin afinar nada* (sección 42.1), con la frase y las condiciones que están ahí. Probabilidad, 0.6. Si se cumplen el 2 y el 2 bis, manda el 2.

**Lo que no se va a hacer después de leer:** agregar entornos, medidas, márgenes o versiones del AOS con estado para salvar un resultado; sacar un robot del promedio; sumar semillas fuera de las segundas etapas que ya están escritas (secciones 35, 39 y 40). Si algo no concluye, se escribe el intervalo. Los datos se cierran el 6 de enero.

**Predicciones.** La puerta se cumple en Hopper, 0.9, y en Walker2d, 0.85. El AOS con estado simple supera a la uniforme desde las 10 peores en Hopper, 0.10, y en Walker2d, 0.05. El AOS sin estado queda debajo de la uniforme en Hopper, 0.3, y en Walker2d, 0.6. Titular 1, 0.85: con «en los tres robots», 0.1; nombrando el péndulo y otro robot, 0.25; sólo «en el péndulo doble», 0.5. Titular 2, 0.45. Titular 3, 0.6. Que no quede más que el 4, 0.05.
