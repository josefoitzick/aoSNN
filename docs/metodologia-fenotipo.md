# Metodología de la fase 0: selección del fenotipo (preregistro v2, 2026-11-09)

Documento de referencia para el paper. Fija **antes de los datos de la grilla P0** qué se compara, cómo se decide y qué se reporta.
Sustituye a la regla del 8 nov (`docs/notes/phase1-phenotype-protocol.md`), que queda como historial.

## 1. Dos capas que no se cruzan

- **Fenotipo** (cómo la SNN lee los sensores y produce la acción): se elige una sola vez, con NEAT clásico y sus tasas de operadores
  por defecto. Es esta fase.
- **Búsqueda** (tasas fijas, uniformes, afinadas, o adaptativas = AOS): es la variable experimental de la tesis; se compara después,
  con el fenotipo congelado e idéntico para todos los brazos. El fenotipo nunca se afina mirando al AOS.

## 2. Fijado por diseño (sin búsqueda)

| elemento | valor | justificación |
|---|---|---|
| robots | InvertedDoublePendulum, Hopper, Walker2d, Ant (Gymnasium v5, MuJoCo 3.17; puertos validados bit a bit) | complejidad creciente del cuerpo |
| observación | la completa de la librería (9, 11, 17, 27 variables; Ant sin fuerzas de contacto, argumento del constructor) | comparabilidad con la literatura |
| recompensa de entrenamiento | la de la librería con `healthy_reward = 0` en Hopper, Walker2d y Ant (argumento del constructor) | evita el atractor de "quedarse de pie"; al reportar se da también el retorno estándar con bono |
| ventana de la SNN | periodo de control de la librería: 8 ms (Hopper, Walker2d), 50 ms (péndulo, Ant); 1 ms de red por 1 ms de mundo | fidelidad temporal; no es un hiperparámetro nuestro |
| recursos de búsqueda | población 150, 4 episodios nuevos por generación, 150 generaciones, techo 512 ocultas, 11 operadores | iguales en los 4 robots |
| normalización de entrada | z = (x − media)/(2·sd) por variable, recorte a ±1; receta única de calibración (§4) | igual en los 4 robots |

## 3. Candidatas

- **Codificador** (3): `current` (corriente proporcional retenida en la ventana, 2 neuronas por variable), `poisson` (pulsos con
  probabilidad |z|·g/100 por ms, ruido congelado por episodio), `population` (5 neuronas por variable, campos gaussianos, σ 0.5).
- **Lector** (5): `count` (pulsos / 200 Hz·ventana), `trace20` y `trace50` (integrador con fuga, τ fijo de 20 y 50 ms), `membrane`
  (voltaje medio), `latency` (tiempo al primer pulso). El piloto mostró que la traza depende de τ; se incluyen dos constantes físicas
  fijas en vez de afinar τ por robot.
- **Parámetro libre de cada candidata: la ganancia de entrada g**, 10 niveles en escala ×√2 (5 … 113), los mismos en los 4 robots.
  Es lo único que puede diferir entre robots en la configuración final (equivale a la escala de los sensores).

Una candidata es un par (codificador, lector): 15 en total. El resultado de la fase es **un par único para los 4 robots** más una
ganancia por robot.

## 4. Normalización: una receta para los cuatro

1. **Piloto** (7–9 nov, 2492 corridas, calibraciones provisionales de origen desigual: campañas viejas en péndulo y Ant, sonda corta
   en Hopper y Walker2d). Con él, Walker2d no caminaba: su calibración venía de campeones parados.
2. **Calibración v1** (`scripts_xi_recal.sh`), idéntica en los 4 robots: los 10 campeones de mayor examen entre todas las corridas
   del piloto de ese robot; 30 episodios nuevos por campeón; media y sd por variable sobre la observación cruda.
3. **Grilla P0** con v1 (este documento).
4. **Verificación de punto fijo** al cerrar P0: se recalcula con los 10 mejores campeones de la configuración elegida; si alguna sd
   cambia más de 25 %, se recalibra una vez (los 4 robots) y se repite sólo la configuración elegida. Máximo una iteración.

Ninguna cifra del piloto se reporta como resultado. Del piloto se usaron cuatro cosas, todas declaradas: la calibración v1, la escalera
de ganancia (se extendió hacia abajo porque el óptimo de Ant caía en el borde inferior, y se quitó 160), el lector `trace50`, y la
eliminación de dos codificadores en la instancia cara (§5).

## 5. Diseño de carrera (racing)

Las candidatas se evalúan en instancias de costo creciente (péndulo < Hopper < Walker2d ≪ Ant: Ant cuesta ~10× las otras tres juntas),
en dos rondas de 10 semillas (1–10 y 11–20). Dentro de cada ronda las tareas se ordenan con la semilla por fuera: todas las celdas
reciben la semilla k antes que la k+1, de modo que la grilla está balanceada en cualquier corte.

- **E1, antes de la instancia cara.** Un codificador no corre en Ant si, en los tres robots baratos, su mejor celda (cualquier lector
  y ganancia) queda por debajo de la mejor celda del codificador líder **y** en al menos uno queda bajo el 50 %. Con el piloto la
  cumplen `poisson` y `population` (péndulo: 3 s y 2 s contra 34 s; Hopper 8.2 y 5.7 m contra 11.3 m; Walker2d por debajo).
  **Verificación**: se vuelve a evaluar con la ronda A de P0; si un codificador deja de cumplirla, corre en Ant completo.
  **Confirmación**: los eliminados corren en Ant una rebanada reducida (lector `count`, 3 ganancias, 10 semillas) para reportar el número.
- **E2, entre rondas en Ant.** Una candidata no recibe la ronda B en Ant si tras la ronda A su puntaje agregado (§6) es menor que la
  mitad del de la líder. En los robots baratos todas reciben las dos rondas.

No hay eliminación de lectores antes de Ant: el piloto mostró que su orden cambia con el robot.

## 6. Medida y regla de decisión

- **Medida primaria por corrida**: examen del campeón (100 episodios nuevos al final de la corrida, las mismas condiciones iniciales
  para todas las candidatas). Secundaria: curva reservada (20 episodios cada 50 generaciones).
- **Por celda**: media del examen sobre las semillas. **Por candidata y robot**: su mejor ganancia.
- **Agregación**: puntaje = examen / mejor candidata de ese robot; promedio de los 4 robots. **Gana el par de mayor promedio.**
- **Empate**: si los dos primeros difieren menos de 3 %, o sus intervalos bootstrap (remuestreo de semillas, 95 %) se solapan, se
  desempata con una corrida de confirmación de ambos (40 semillas nuevas); si persiste, gana el mecanismo más simple
  (`current` sobre los otros; `count` sobre los otros).
- **Borde**: si la mejor ganancia del par ganador cae en un extremo de la escalera en algún robot, se añaden dos niveles por ese
  lado en ese robot antes de congelar.
- **Robustez**: se reporta también el rango medio entre robots; si contradice al promedio normalizado, se dice.

Herramienta: `python3 neat-snn/analysis/grid_table.py` (cuadro completo y tabla de decisión).

## 7. Confirmación y reporte

- La grilla sólo **selecciona**. Las cifras del paper salen de corridas nuevas con el fenotipo congelado: **40 semillas disjuntas de
  las de selección (101–140)**, al presupuesto final de generaciones, todos los brazos de una comparación en la misma máquina y con
  el mismo binario congelado (xi y mullo no son bit a bit idénticos).
- Estadística: mediana e IQM con intervalo bootstrap, Mann-Whitney, A12 de Vargha-Delaney, brecha en unidades del robot (m, s);
  corrección de Holm sobre los 4 robots.
- Además del fitness de entrenamiento se reporta el **retorno estándar de la librería** (con bono de salud) de los campeones, para
  comparar con valores publicados.
- Texto principal: configuración elegida y curvas de respuesta a la ganancia por robot. Suplemento: cuadro completo, incluidas las
  celdas que fallan y la rebanada de confirmación de los codificadores eliminados.

## 8. Reproducibilidad

Binario congelado por campaña (`build/neat_snn_P0`) y `runs_cluster/P0_PROVENANCE.txt` (commit, md5 del binario y de los 4 archivos
de calibración, flags). Corridas deterministas dado (semilla, binario, máquina); episodios de entrenamiento y de examen derivados de
la semilla de la corrida, no de la candidata (números aleatorios comunes). Puntos de control cada 50 generaciones; relanzar = reanudar.

## 9. Amenazas a la validez (para el paper)

1. Selección con 20 semillas y 150 generaciones; el orden de las candidatas podría cambiar con más presupuesto. Mitigación: confirmación
   a presupuesto final y desempate con 40 semillas.
2. Elegir la mejor de 10 ganancias sesga al alza la celda elegida; por eso las cifras reportadas usan semillas nuevas.
3. Codificadores `poisson` y `population` en una sola configuración cada uno (sin afinar N, σ ni tasa máxima), y en Ant sólo en
   rebanada reducida.
4. El fenotipo se elige con las tasas por defecto de NEAT: sesgo, si existe, a favor del brazo clásico y en contra del AOS.
5. La calibración usa campeones de un piloto con calibraciones provisionales; mitigado por la verificación de punto fijo.
6. `healthy_reward = 0` cambia el objetivo respecto de la tarea estándar; se reporta también el retorno estándar.

## 10. Operación

```
cd ~/aoSNN/neat-snn && bash scripts_xi_p0.sh                 # cancela, recalibra los 4, aparta el piloto, ronda A + ronda B baratos
python3 analysis/grid_table.py                               # cuadro y decisión (--min-n 5)
bash scripts_xi_p0.sh round ant 11 20                        # ronda B de Ant, tras aplicar E2
bash scripts_xi_p0.sh round antconf 1 10                     # rebanada de confirmación de los codificadores eliminados
bash scripts_xi_p0.sh resume                                 # reanudar todo lo pendiente
```

## 11. Desviaciones del preregistro (se reportan en el paper)

Registradas antes de ver los datos que afectan.

**D1 (2026-11-10): la ronda B de Ant corre en mullo, no en xi.** Motivo: la ronda B de Ant era el camino crítico de la fase 0
(~3 días en xi, lanzada recién el viernes 13) y mullo tenía 300 hebras libres. Semillas 1–10 de las 50 celdas de Ant en xi,
semillas 11–20 de las mismas 50 celdas en mullo. Las dos máquinas no dan trayectorias idénticas con la misma semilla
(`docs/cluster.md`), por lo que la máquina se trata como **bloque**: el diseño queda balanceado (toda celda recibe 10 + 10) y no
introduce sesgo entre candidatas. Mismo código (commit `608fa1e`; la procedencia de xi registra `f56b3be`, que sólo añade un
CSV), mismos flags, misma calibración v1 (`data/obsnorm/mjant_h0.txt`, md5 `ce7a0b75…`, verificado por el lanzador). El binario
difiere (otra máquina y compilación): `runs_cluster/P0_PROVENANCE_mullo.txt`. Lanzador: `neat-snn/scripts_mullo_p0_ant.sh`.
En el análisis: reportar el cuadro de Ant también por bloque (semillas 1–10 y 11–20) y comprobar que el orden de las candidatas
no cambia entre bloques.

**D2 (2026-11-10): la ronda B de Ant se da a las 50 celdas, sin aplicar antes la regla E2.** E2 era una regla de ahorro
(no dar la ronda B a candidatas con puntaje agregado menor que la mitad del de la líder). Se omite porque al lanzar la ronda A
de Ant aún no terminaba; la desviación es conservadora: ninguna candidata se descarta antes de tiempo y la decisión final usa
más datos, no menos. E1 (codificadores en Ant) no cambia: sigue la rebanada de confirmación `antconf`.

**D3 (2026-11-11): las semillas 16–20 de Walker2d corren en mullo.** Motivo: la ronda B de Walker era lo último en terminar en xi.
Semillas 1–15 de las 150 celdas de Walker en xi, 16–20 de las mismas 150 celdas en mullo (`neat-snn/scripts_mullo_p0_cheap.sh
walker 16 20`; mismo código `608fa1e`, mismos flags, misma calibración v1, md5 verificado por el lanzador). Balanceado entre celdas:
máquina = bloque, como en D1. En xi se cancelan las tareas pendientes de esas semillas; **si alguna (celda, semilla) llega a existir
en las dos máquinas, vale la de xi y la de mullo se descarta** (regla fijada antes de ver esos datos). En el análisis: cuadro de
Walker también por bloque.

**Nota (2026-11-11): la rebanada de confirmación `antconf` (Poisson y poblacional en Ant, lector count, ganancias 7/10/14,
semillas 1–10) corre en mullo.** Se compara contra las celdas `current`+count de Ant de las mismas ganancias; como esas semillas
1–10 de `current` son de xi, la comparación cruza máquinas: reportarla también contra el bloque de mullo (semillas 11–20).

**D4 (2026-11-11): las semillas 11–15 de Walker2d con codificador Poisson y poblacional corren en mullo.** Motivo: al cancelar en xi
las tareas pendientes de las semillas 16–20 (D3) se cancelaron enteros los dos arrays de Walker que aún no habían empezado
(`poisson` y `population`, semillas 11–20); `current` no se vio afectado. Además xi quedó con la mitad de sus núcleos reservados
(nodos xicpu03 y xigpu02), y lo que queda se dedica a la ronda A de Ant. Resultado para Walker: `current` semillas 1–15 en xi y
16–20 en mullo; `poisson` y `population` semillas 1–10 en xi y 11–20 en mullo. **Esto deja, en las semillas 11–15, la comparación
entre codificadores cruzada con la máquina.** Mitigación fijada de antemano: la regla E1 (descarte de codificadores) se evalúa y se
reporta también sólo con el bloque de semillas 1–10, que es íntegramente de xi para los tres codificadores; si el veredicto de E1
difiere entre ese bloque y el total, manda el bloque de xi. La elección de lector y de ganancia usa sólo `current` y no depende de D4.

**D5 (2026-11-13, escrita antes de lanzar): la repetición con la calibración v2 incluye las dos ganancias vecinas.** La verificación de
punto fijo (§4.4) falló en los 4 robots, así que se recalibró una vez (v2: 10 campeones de mayor examen de la celda elegida de cada
robot, `data/obsnorm/<env>_v2.txt`) y se repite la configuración elegida (`current` + `trace50`), 20 semillas, todo en mullo. El
preregistro pedía repetir sólo la ganancia elegida; se añaden la ganancia anterior y la siguiente de la escalera (péndulo 28/40/57,
Hopper 20/28/40, Walker 28/40/57, Ant 10/14/20) porque la v2 cambia la escala de las entradas (en Walker la sd de 10 de 17 variables
cambia entre −80 % y +40 %) y la mejor ganancia puede correrse un escalón. **Regla fijada de antemano: la ganancia final de cada robot
es la de mayor examen medio entre las tres con la calibración v2** (el mismo criterio del §6, restringido a la vecindad); si la mejor
cae en el extremo de las tres, se anota y NO se sigue buscando (máximo una iteración). Codificador y lector no se reabren. Los números
de referencia de la fase 0 son los de esta repetición. Lanzador: `neat-snn/scripts_mullo_p0_v2.sh` (carpetas `P0v2_*`).

## 12. Resultado y configuración congelada (2026-11-13)

**Decisión de la grilla** (10 060 corridas; `analysis/p0_decision.py` sobre `results/p0_runs_xi.csv` y `results/p0_runs_mullo.csv`):
codificador `current` + lector `trace50`, puntaje 0.966 (IC 95 % [0.93, 1.00]); segunda `current` + count 0.637 (diferencia pareada
[+0.28, +0.38]): sin empate. E1 se cumple con todos los datos y con el bloque de xi solo (D4). Ningún óptimo en el borde de la escalera.

**Verificación de punto fijo**: falló en los 4 robots (variables con cambio de sd > 25 %: péndulo 3, Hopper 2, Walker 10, Ant 6) →
calibración v2 y repetición de la configuración elegida con las tres ganancias vecinas (D5), 240 corridas en mullo, 0 fallos
(`results/p0v2_runs_mullo.csv`; exportar con `analysis/p0_export.py mullo --prefix P0v2`).

Examen (100 episodios nuevos; media de 20 semillas, IC 95 % por remuestreo de semillas):

| robot | ganancia | examen | IC 95 % | cv | mín–máx | elegida |
|---|---|---|---|---|---|---|
| péndulo | 28 | 27.9 s | [24.6, 31.1] | 0.27 | 13.5–36.5 | **sí** |
| péndulo | 40 | 27.7 s | [24.2, 30.9] | 0.28 | 12.8–37.4 | |
| péndulo | 57 | 23.4 s | [17.2, 29.1] | 0.59 | 3.8–43.2 | |
| Hopper | 20 | 9.6 m | [8.3, 10.9] | 0.31 | 2.5–13.7 | |
| Hopper | 28 | 10.2 m | [8.9, 11.3] | 0.27 | 4.2–14.3 | |
| Hopper | 40 | 10.9 m | [9.6, 12.1] | 0.27 | 2.1–15.0 | **sí** (extremo) |
| Walker2d | 28 | 8.3 m | [7.3, 9.2] | 0.28 | 3.1–11.9 | |
| Walker2d | 40 | 8.8 m | [7.5, 10.1] | 0.34 | 3.1–14.7 | |
| Walker2d | 57 | 9.5 m | [8.2, 10.7] | 0.31 | 2.4–13.3 | **sí** (extremo) |
| Ant | 10 | 44.6 m | [40.7, 48.6] | 0.21 | 26.5–65.6 | |
| Ant | 14 | 47.1 m | [43.9, 49.8] | 0.15 | 24.2–58.7 | **sí** |
| Ant | 20 | 46.7 m | [43.9, 49.3] | 0.14 | 34.5–57.1 | |

Lectura honesta:
- **Dentro de cada robot las tres ganancias no se distinguen estadísticamente** (diferencia pareada de la elegida con sus vecinas:
  todos los IC 95 % incluyen el cero). La ganancia se elige por la regla escrita en D5 (mayor examen medio), no porque sea
  significativamente mejor; el fenotipo es poco sensible a un escalón de ganancia en esta vecindad.
- **En Hopper y Walker2d la elegida es la más alta de las tres.** Según D5 se anota y no se sigue buscando.
- **La calibración v2 no mejoró a la v1 salvo en el péndulo** (a igual ganancia, v1 → v2: péndulo 24.0 → 27.7 s; Hopper 12.1 → 10.2 m;
  Walker2d 9.4 → 8.8 m; Ant 49.0 → 47.1 m). Las cifras v1 mezclan xi y mullo y las v2 son sólo de mullo; las diferencias de Walker2d y
  Ant están dentro del IC, la de Hopper queda en el límite. Los números de referencia son los de v2 (D5), que es la calibración
  consistente con la configuración elegida; no se itera más (máximo una iteración, §4.4).
- Con v2 el costo del lector único desaparece en el péndulo (27.9 s frente a 27.8 s del lector de membrana con v1).

**Configuración congelada** (`neat-snn/fenotipo_congelado.sh`; función `fenotipo <robot>` devuelve los flags):

| robot | entorno | ventana | ganancia | calibración |
|---|---|---|---|---|
| péndulo doble | `mjidp` | 50 ms | 28 | `data/obsnorm/mjidp_v2.txt` |
| Hopper | `mjhopper_h0` | 8 ms | 40 | `data/obsnorm/mjhopper_h0_v2.txt` |
| Walker2d | `mjwalker_h0` | 8 ms | 57 | `data/obsnorm/mjwalker_h0_v2.txt` |
| Ant | `mjant_h0` | 50 ms | 14 | `data/obsnorm/mjant_h0_v2.txt` |

Común: codificador de corriente, lector de traza τ 50 ms, normalización k = 2, observación completa, techo de 512 ocultas, población 150,
4 episodios nuevos por generación, examen de 100 episodios. Código de la grilla: commit `608fa1e`. **Fase 0 cerrada.** Las fases
siguientes usan semillas 101–140, todos los brazos en la misma máquina y `--keep-checkpoints`.
