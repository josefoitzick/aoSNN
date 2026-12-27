# De dónde sale cada número del guion

Acompaña a `docs/guion-tesis.md`. Se armó el 25 de diciembre de 2026 con archivos del notebook y los dos artículos que se citan, y otro programa lo recalculó por separado. No se abrió ningún resultado de los que se leen una sola vez.

**M** es `docs/metodologia-aos.md` y el número que sigue es la sección. **Cuaderno** es `docs/notes/autoresearch-aos.md`. Los CSV están en `neat-snn/results/`.

Cómo se comprobó cada número:

- **recalculado:** lo volví a sacar hoy del CSV y calza con la sección.
- **leído:** está en la sección, no lo recalculé.
- **artículo:** lo comprobé en el texto del artículo.
- **cuenta:** es una cuenta simple, escrita al lado.

Puntaje a unidades: péndulo, puntaje / 187 = segundos (9350 = 50 s); Hopper y Walker2d, puntaje / 125 = metros. Las diferencias se calculan antes de redondear: por eso 38.6 menos 36.9 aparece como 1.8.

## Paso 1. ¿Importa la mezcla?

| Número en el guion | De dónde sale | Comprobado |
|---|---|---|
| peor, promedio y mejor: 2.0, 18.4 y 39.3 s; 3.9, 11.8 y 15.7 m; 3.2, 8.7 y 15.7 m | M 34.1 y 34.4; `azar100_examenes.csv`, semillas 801 y 802 | recalculado |
| repartir parejo 15.4 s, 12.6 y 10.8 m; Optuna 36.4 s y 11.5 m | M 34.3 y 34.4; el mismo CSV, 40 semillas | recalculado |
| cambia entre mezclas 10.1 s, 1.6 y 0.9 m; entre semillas 9.4 s, 2.8 y 3.5 m | M 34.4 | recalculado |
| fracasan 51, 0 y 0 de 100 | M 34.4, descontado el azar entre semillas | leído |
| llegan al 80 % de Optuna: Hopper 91 [81, 100], péndulo 20 [8, 33] | M 34.3 | leído |

## Paso 2. ¿Qué arruina a una mezcla?

| Número en el guion | De dónde sale | Comprobado |
|---|---|---|
| conservan la forma 30.6 s, 13.2 y 9.6 m; la deforman 12.9 s, 10.9 y 8.0 m | M 34.1 (péndulo y Hopper) y 34.4 (Walker2d) | leído |
| sólo agregar neuronas baja el nivel en los tres | M 34.4, punto 4; `que_empuja.csv`: −4.6 s [−6.2, −2.8], −0.6 m [−1.1, −0.1] y −1.3 m [−1.8, −0.8] por cada 10 puntos más | leído |
| 37.1, 17.0 y 3.0 s según el tamaño | M 40.1, 20 corridas por tamaño | leído |
| 67 de cada 100 y ninguna, tres señales | `evoviz/tesis/datos/senales_perdidas.csv`: 200 redes, las mismas 2 semillas para las cien mezclas (69 de 103 que fracasan; 0 de 97 que no). La M 60.5 usa 380, con más corridas de las peores mezclas: 75 y 2 de cada 100 | recalculado |
| 2, 6 y 12 neuronas de motor por sensor | M 60.5, punto 3; calza con las conexiones iniciales, 18 × 2, 22 × 6 y 34 × 12 | leído y cuenta |

## Pasos 3 y 4. Desde las 10 peores mezclas

Corridas enteras, 5 semillas por mezcla (50 por casilla) y 40 en las líneas de Optuna y de las tasas estándar.

| Número en el guion | De dónde sale | Comprobado |
|---|---|---|
| péndulo: 2.8, 16.5, 25.4, 36.0, 36.9 y 38.6 s | M 35.2 y 58.3; `peores10_mullo.csv` (`fija`, `uniforme`, `estandar`, `optuna`, `ap`, `rlqn`) | recalculado |
| Hopper: 6.0, 13.4, 10.8, 13.5 y 12.3 m | M 35.3; `peores10_mullo.csv` | recalculado |
| Hopper, Q-learning: 13.3 m | M 58.5; `peores10_xi_hopper.csv` | recalculado |
| Walker2d: 8.0, 11.7 y 10.4 m | `peores10_mullo.csv`; M 60.5 y 60.7 | recalculado |
| AP menos repartir parejo: +20.3 s, −1.1 y −1.3 m | cuenta por mezcla: +20.35 s [+13.85, +26.85], −1.07 m [−2.32, +0.17], −1.32 m [−2.87, +0.23] | recalculado |
| AP desde otras seis mezclas, Walker2d: −2.9 m | `datos_tesis/indice.csv`: AP desde repartir parejo y cinco al azar (F1N y F1P20, 70 corridas), 10.4 m; repartir parejo (40), 13.3 m; −2.85 [−3.99, −1.68]; con otro sorteo, [−4.03, −1.66] | recalculado |
| el premio favorece al que menos hijos estropea; mismo orden en los tres | cuaderno, 23 dic, 22:18: −0.96, −0.98 y −0.98 con cuántos hijos rompe; 0.86 a 0.95 entre robots | leído |
| pide borrar neurona 75, 60 y 29 de cada 100; agregar conexión 3; cambiar signo 6 | `que_empuja.csv`; cuaderno, 23 dic, 23:20; 10 corridas por robot, desde repartir parejo, hasta la generación 3750 | leído |
| en Hopper borrar neurona es de lo que más sube | `que_empuja.csv`: borrar neurona +0.49 m [+0.15, +0.78], cambiar signo +0.48 [+0.19, +0.77], agregar conexión +0.47 [0.00, +0.91] | leído |
| terminan llenas: 10 y 96; 26 y 30; 40 y 6 de cada 100 | `red_final_peores10.csv`, ocultas en promedio de la población final, más de 32; M 60.7. Contando sólo la red que se entrega sale lo mismo, salvo repartir parejo en Walker2d, 8 | recalculado |
| AP no se hunde en ningún robot; repartir parejo sí, en el péndulo | M 35.3, en el peor de los tres robots y como parte de lo que da Optuna: AP 0.89 [0.79, 0.95] (Walker2d) y repartir parejo 0.46 [0.34, 0.59] (péndulo) | leído |
| con la red sana, AP 1.5 m bajo repartir parejo en Hopper | M 60.7: −1.5 m [−2.8, −0.3], 37 y 30 corridas, mirado sin regla previa | leído |
| 34.1 y 34.3 s con el tamaño en el premio | M 57.1; `peores10_mullo.csv` (`premio10`, `premio100`) | recalculado |
| cada 75 generaciones, la mitad de los hijos, premio a 750 generaciones | M 56, 58 y 58.2 | leído |
| al menos 18, 61 y 25 corridas | `senales.csv`; `analysis/fig_senales.py`. Es con lo que sube el robot en 75 generaciones, no en 750, y es un mínimo | recalculado |
| mejora las 10 mezclas en el péndulo y en Hopper | `peores10_mullo.csv` y `peores10_xi_hopper.csv`, promedio por mezcla | recalculado |
| fracasan 0, 5 y 79 de 100 | M 58.3 y 58.5: Q-learning 0 y 0; AP 2 y 3; mezcla mala 50 y 29 | recalculado |
| Q-learning menos AP: +1.8 s y +1.0 m | +1.75 s [−1.34, +4.85] y +0.96 m [−0.13, +2.05], con el 97.5 % que pide la regla | recalculado |
| Q-learning menos repartir parejo: +22.1 s y −0.1 m | +22.10 s [+16.89, +27.31] y −0.11 m [−1.50, +1.27], 95 % | recalculado |
| qué pide la tabla | M 58.3 (agregar conexión, 9 de 9 casillas), 58.4 y 58.5 (borrar neurona 68 y cambiar signo 32 de cada 100 decisiones) | leído |

## Paso 5. Cota superior

| Número en el guion | De dónde sale | Comprobado |
|---|---|---|
| péndulo 48.7 s | Salimans y otros (2017, arXiv 1703.03864), tabla 3: 9104.07 puntos / 187. Es el puntaje de otro método, que la estrategia evolutiva alcanzó: por eso «al menos» | artículo |
| Hopper 16.7 a 18.3 m; Walker2d 15.9 a 18.0 y 32.7 m | Pagliuca, Milano y Nolfi (2020, arXiv 1912.05239), tabla 1, 20 réplicas: (puntaje − 1000) / 125. Supone que el robot no se cae, así que es un mínimo | artículo |
| 0.1 a 0.25 m y 0.3 a 0.7 m por elegir siempre el mejor operador | cuaderno, 25 dic, 19:05, punto 1 | leído |
| caídas 13 s, 3.3 y 4.1 m; ir siempre rápido, 1.8 y 2.8 m | `evoviz/tesis/datos/cierre_examenes.csv` (el cuaderno decía 3 m en Walker2d) | recalculado |
| 150 redes en vez de 20: 10 s, 3.1 y 2.9 m | `f1b_mullo.csv` menos `f1p20_mullo.csv`. Es el promedio de 39 métodos y no vale igual para todos: en el péndulo, repartir parejo sube 22.1 s y AP, 1.1 s [−3.2, +5.4] | recalculado |
| red final con 30 episodios: 0.6 a 1.1 m en Hopper | columna `reeval`: Q-learning 13.3 a 14.4, Optuna 13.5 a 14.4, repartir parejo 13.4 a 14.0, AP 12.3 a 13.2 | recalculado |

## Paso 6. Fechas

Son estimaciones de `CLAUDE.md` (25 dic, 17:12 y 19:05) y de M 62.3 y 62.4. El tope para versiones nuevas es el 2 de enero a las 18:00 (M 58) y los datos se cierran el 6 (M 51). La primera etapa del premio nuevo se lee recién con las líneas de Walker2d, el 29.

## Lo que hay que decir siempre

| Número en el guion | De dónde sale | Comprobado |
|---|---|---|
| no tocar la estructura, 32 a 36 s | cuaderno, 23 dic, 05:16, tabla del piloto: 35.9, 35.4, 31.6 y 35.8 s; 10 semillas por partida | leído |
| 260 y 90 medias corridas | M 58.3 (220 en el péndulo), 58.4 (260 en Hopper) y 59 (Optuna, 30 trials × 3 semillas) | leído |
| 3 de cada 4 veces | M 62.6, si la ventaja real es 1.0 m en Hopper y 1.3 m en Walker2d: 75 de 100 contando Hopper, Walker2d y los dos juntos; 61 con sólo los dos robots por separado; 26 y 48 cada uno | recalculado |
| 2.6 s sobre Optuna | +2.61 s, 95 % [+0.62, +4.63], 99 % [−0.06, +5.23] (remuestreando, [+0.4, +4.8]). Igual no se afirma: no había regla; eligiendo la red con 30 episodios, +1.91 [−0.19, +4.02] | recalculado |
| el Q-learning en xi, sus rivales en mullo | M 58.5; en Hopper, xi / mullo 0.98 [0.92, 1.04] | leído |
| el premio nuevo se diseñó mirando estos robots | M 62, «Al lado del resultado, siempre», punto (a) | leído |
| 50 y 600 millones de pasos | Pagliuca, tabla 4: 5 × 10⁷; Salimans, tabla 3: 5.4 × 10⁶ en el péndulo. Nosotros, 20 × 7500 × 4 × 1000 | artículo y cuenta |
| 35.8 y 39.5 s con 150 redes | `datos_tesis/indice.csv`, F0_casos_idp, `caso1` y `caso2v2`, semillas 101 a 120 | recalculado |
| 71 y 19 variantes; 37 en la búsqueda grande | `docs/notes/todo-lo-probado.md`; M 11 y 14 | leído |

## Anexo a mitad de corrida

| Fila del guion | De dónde sale | Comprobado |
|---|---|---|
| 120 redes dañadas: 1.8, 2.2, 4.0, 20.5 y 27.3 s | M 59.2; `rescate59.csv` | recalculado |
| las mismas, con el premio nuevo: 1.7, 2.6, 28.8, 31.0 y 33.1 s | M 62.2; `sana_B_idp.csv`; son las mismas 120 redes y semillas. Ahí el Q-learning no se entrena antes | recalculado |
| 40 corridas normales: 15.7, 25.3, 20.0, 29.8 y 31.6 s | M 63.1; `siempre.csv`, primera semilla en las cinco | recalculado |
| las mismas, promedio de dos semillas: 31.2 y 30.0 s | M 63.2; sólo el Q-learning y la mezcla escrita a mano tienen dos | recalculado |
| empezar de nuevo, 36.4 s | M 59.2 y 62.2; `sano_media_corrida.txt` | leído |
| en Hopper y Walker2d el entrenamiento no iba bien | M 62.3 | leído |

## Lo que hay que saber antes de citar

1. **M 51 dice que en el péndulo ningún método, ni el AOS sin estado ni el AOS con estado, supera a la mezcla de Optuna.** Con el Q-learning ya no calza tal cual: queda 2.6 s arriba con 95 % de confianza y no con 99 %, y nadie había escrito una regla para esa comparación. El guion no afirma que la supere.
2. **El premio de AP es la sospecha principal, no una causa probada.** En el péndulo y en Walker2d casi no pide lo que más sube. En Hopper sí pide algo que sube, y el Q-learning pide sobre todo lo mismo (borrar neurona). La prueba es AP con el premio nuevo contra su control sin él; está en la cola.
3. **La comparación de AP desde otras seis mezclas** no tenía regla previa y junta corridas de xi y de mullo.
4. **Repartir parejo en el péndulo** sale con dos intervalos: [11.6, 21.8] en M 35.2 y [11.6, 21.4] en M 57.1 y 58.3. El promedio es el mismo, 16.5 s.
5. **El 48.7 s no es de Pagliuca** sino de Salimans. El cuaderno los nombra juntos.
6. **El Walker2d de Pagliuca es una versión anterior,** en las cuatro estrategias y no sólo en la de 32.7 m. La diferencia es la fricción de un pie, según `informe_completo.json`; en el artículo no aparece.
7. **M 58.4 dice «cambiar el signo de una neurona».** El operador cambia el de una conexión (`src/operators.cpp`, `flip_polarity`).
8. **`que_empuja.png` dice «hijos que le da»** y lo que muestra es lo que AP pide. En ese mismo tramo borrar neurona llega a 14, 9 y 9 de cada 100 hijos que reciben un operador, porque muchas veces no hay ninguna que borrar; agregar conexión llega a 8 en el péndulo, y cambiar el signo, a 8 en Walker2d (`logs/trabajo/mecanismo/mezcla_ap.csv`). Por eso el guion escribe «pide» y no «recibe».
9. **No tocar la estructura** alcanza con 20 redes a media corrida. Con 150 redes y 7500 generaciones queda en 34.2 s, y el controlador descartado, en 39.8 (M 43.0).
10. **El tamaño a pedido** (37.1, 17.0 y 3.0 s) lo mantuvo ese mismo controlador. Ahí es un instrumento de medida y no el método de la tesis.
11. **Entró al guion al revisarlo** la prueba de otras malas configuraciones (sin operadores que borren y con la red inicial rala; M 39.1). Ahí AP cae a 6.3 y 11.6 s, pero el AOS con estado que se midió es el descartado.

## Figuras que habría que rehacer antes de usarlas

| Figura | Qué le falta |
|---|---|
| `cien_mezclas.png` | es del 23 de diciembre. En el péndulo y en Hopper promedia 6 semillas en las 25 peores, y en Walker2d sólo 2: por eso la peor de Hopper sale en 3.0 m y en la tabla del guion, con 2 semillas para todas, en 3.9. No marca las 10 peores de Walker2d. La red sin evolucionar de Walker2d sale en 0.2 m y en `CLAUDE.md` es 0.3 |
| `redes_sanas.png` | el Q-learning de Hopper sale como pendiente y ya se leyó |
| `tamano.png` | muestra las neuronas y no las conexiones |
| `que_empuja.png` | el título del punto 8 |
| `peores10_tres.png` | con el Q-learning en los tres robots (27 dic). En Walker2d la cota de arriba (13.8 m) es de noviembre y no se compara con el 11.7 de repartir parejo: con esas mismas 40 semillas repartir parejo da 13.0 m, y la diferencia es de +0.8 m [−0.7, +2.3] (`datos_tesis/indice.csv`). Las líneas nuevas llegan el 29 |

## Agregados al revisarlo

| Número | Fuente | Comprobado |
|---|---|---|
| AP menos repartir parejo: [13.8, 26.8], [−2.3, +0.2] y [−2.9, +0.2] | `peores10_mullo.csv`: promedio por mezcla, t con 10 mezclas, 95 % | recalculado |
| Q-learning menos AP: [−1.3, +4.8] y [−0.1, +2.1] | lo mismo, con el 97.5 % de la regla; Hopper, `peores10_xi_hopper.csv` | recalculado |
| Q-learning menos repartir parejo: [16.9, 27.3] y [−1.5, +1.3] | lo mismo, 95 % | recalculado |
| 89 % y 46 % de lo de Optuna | M 35.3; el 89 es Walker2d | recalculado |
| fracasan 2 y 3; 28 y 2; 50 y 29 de 50 | M 58.3 y 58.5 | recalculado |
| 6.3 s (9 de 10) y 11.6 s (8 de 10) | M 39.1; `malconf.csv` | recalculado |
| 5.6 s | M 62.2; `sana_B_idp.csv`, brazo `apc` | recalculado |
| cerca de un tercio | M 60.5; `tres_sensores.csv` | recalculado |
| todo lo de Walker2d con el Q-learning, agregado el 27 de diciembre | `peores10_xi_walker.csv`; `python3 evoviz/tools/tesis/banco.py p10.walker regla.walker p10d.walker curva.walker qtab.walker`. Lo escribió `llegada_walker/textos.py` | recalculado |

## Cuánto entrenamiento necesitó el Q-learning (25 de diciembre, dos cuentas por separado)

- *Doble péndulo:* bastaban unas 100 medias corridas. Con 90, la casilla principal ya pide lo mismo en 85 de cada 100 sorteos, y otras 40 corridas que la tabla no usó también piden agregar conexión.
- *Hopper:* no se sabe cuántas hacían falta. Lo aprendido es débil: no se distingue si conviene más cambiar el signo o borrar neurona. Lo firme es que deja atrás la mezcla mala y queda al nivel de repartir parejo.
- *Walker2d:* pedía cambiar el signo desde las 100 primeras. La tabla final pide invertir signo en las nueve casillas. No se ha revisado qué tan firme es.
- *Costo:* 260 medias corridas por robot (en el péndulo la tabla final usó 220) contra 90 de Optuna (30 trials de 3 semillas). Con otras semillas, el trial ganador de Optuna cambiaría cerca de la mitad de las veces, o más.
- *No escribir:* «en Hopper hicieron falta 220 corridas», «coincide 81 % contra 9 % por azar», «nueve de nueve casillas lo confirman», «en Hopper bastaba decidir al azar», ni «en Hopper aprendió qué operador conviene».
