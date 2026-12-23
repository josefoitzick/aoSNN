# Cuaderno de investigación: rescate de mezclas malas, AOS con estado y configuraciones útiles (desde el 22 dic 2026)

Pedido del autor (22 dic 2026, después de la reunión): avanzar solo, monitorear y revisar. Orden: (1) las peores mezclas al azar;
(2) el AOS con estado; (3) en paralelo, buscar qué configuración haría útil a un AOS en Hopper o Walker2d, o mostrar que no existe.

Cómo se usa este cuaderno: cada prueba se anota en la tabla de abajo **antes** de lanzarla, con su regla. Las reglas largas van en
`docs/metodologia-aos.md` (sección 34 en adelante). Todo lo que se prueba queda aquí, salga bien o mal, para poder decir en la tesis
cuántas cosas se probaron.

## Reglas del ciclo

1. Nada se da por bueno con las semillas con que se eligió: elegir con unas, confirmar con otras nuevas (al menos 20).
2. Una hipótesis por prueba, con su control en la misma máquina y las mismas semillas.
3. Los tres robots reciben los mismos operadores y las mismas opciones. Nada ajustado a mano por robot.
4. Se compara siempre contra la uniforme (1/11) y contra la mejor mezcla fija conocida, no sólo contra la peor.
5. **Cuándo se deja de buscar** (reescrita el 22 dic, 22:00, antes de que partiera ninguna de las cuatro). Quedan a lo más cuatro pruebas, con una comparación
   principal cada una: el AOS con estado partiendo de la uniforme en Hopper (sección 35, quinto brazo), la variante MW con recursos amplios en Walker2d (H7), el cambio temprano
   de mezcla (H8) y la red inicial rala (H2). *Pasa* la que dé 10 % o más sobre la uniforme, con semillas nuevas y el intervalo de 98.75 % entero sobre 1. *Se
   cierra* la que tenga el tope del intervalo de 95 % bajo 10 %, o no llegue al corte de su primera etapa. No pasar con 10 semillas no cierra nada: así decía la
   regla anterior, y contaba como fracasos pruebas que no podían ver un 10 %. Tope: 800 corridas enteras o el 10 de enero de 2027, lo que ocurra primero (propuesta mía;
   el autor puede cambiarla). Una idea nueva sólo entra si reemplaza a una de las cuatro que no haya partido. *23 dic, 01:43: la red inicial rala
   (H2) sale sin haber partido y entra la sección 39, que pregunta otra cosa: si el AOS con estado protege de otras malas configuraciones. 23 dic, 11:51: H7 sale sin haber partido (la variante MW ya no es el AOS sin estado de la tesis, y le daba 0.07 de pasar) y entra H6b, que repite H6 con más mezclas de origen. 23 dic, 12:37: el quinto brazo de Hopper (0 corridas) cede su lugar a la sección 43.1, corrida larga con población normal en Hopper y Walker2d, que se lanza sólo si en el péndulo la ventaja crece con las generaciones; si no, el quinto brazo se corre como estaba.*
6. Semillas usadas hasta hoy: 101–120, 201–260, 301–310, 401–420, 501–510, 521–530, 601–620, 701–740, 801–806 (filtro), 801–840
   (referencias del filtro), 841–850 (sonda y H6), 851–890 (reservadas para las líneas del gráfico de las 10 peores), 891–900 (reservadas para
   ampliar H6), 901–910 (H1, H2 y H4), 911–930 (reservadas para confirmar H1, H2 o H4), 931–970 (H7), 1001–1150 (las 10 peores,
   15 por mezcla, y el quinto brazo de Hopper), 1151–1250 (reservadas para repetir ese brazo), 1251–1280 (H7, etapa 2), 1281–1320 (reservadas para decidir H2),
   1321–1360 (reservadas para H1 y H4), 1361–1370 (piloto del regulador de tamaño, 23 dic), 1371–1380 (sección 39; 1531–1540 para ampliarla), 1381–1390 (secciones 43 y 43.1), 1391–1395 (calibración de la sección 46), 1401–1420 (sección 40; 1501–1520 para confirmar), 1421–1440 (sección 49), 1541–1550 (sección 39.2), 1551–1560 (sección 36.2). Las tablas sorteadas de la sección 37 (1401–1481) se retiraron sin partir. Las 821–835, que antes estaban reservadas para las 10 peores, quedaron libres.

7. **Commits y push los hace sólo el autor**, en las tres máquinas. El ciclo cambia archivos en la carpeta local y copia scripts a los clusters
   con `scp`; no hace `git commit`, `git push` ni `git pull`. Al avisar, decir «cambié archivos en tu carpeta», no «subí al repositorio».

## Parte 1. Las 100 mezclas al azar (sección 34 de la metodología)

| fecha | qué | estado |
|---|---|---|
| 22 dic 19:01 | xi: Hopper, vuelta 1, 2 semillas × 100 mezclas a media corrida (1328262), más referencias con 40 semillas (1328266). El coordinador 1328263 elige las 25 peores, lanza 4 semillas más y elige las 10 | corriendo; vuelta 1 hacia el miércoles 23 en la noche |
| 22 dic 21:06 | mullo: Walker2d, lo mismo, en la cola (`14za` a `14zg`, `scripts_azar100_cola.sh`). Estaba en xi (1328264 y 1328265, cancelados con 0 corridas empezadas); una corrida de Walker2d tarda allí 10.7 h y aquí 4.5 | corriendo desde las 22:38; las 10 peores hacia el miércoles 23 en la tarde |
| 22 dic 22:41 | mullo: doble péndulo, lo mismo, con el visto bueno del autor (`14y5a` a `14y5g`), y la semilla 802 de Hopper (`14y5d2`, 102 corridas; se copia a xi con `scripts_azar100_sync.sh`, que cancela allá los índices que todavía no parten) | el péndulo va primero en la cola desde las 22:57; sus 10 peores hacia el miércoles 23 en la mañana |

## Parte 2. AOS con estado

Lo ya probado y su resultado está en las secciones 18 a 32 de la metodología. Evidencia nueva del 22 dic en
`neat-snn/logs/diseno_aos_estado_22dic/` (sólo en el notebook). Resumen: el estado dice a dónde llega la corrida, pero no qué operador
conviene; el crédito inmediato ordena mal a largo plazo. Diseño de Q-learning tabular: listo (`res_diseno-q.json`); el de PPO y la crítica de los
dos: en curso.

**Lo que ya se puede decir con corridas viejas (corregido el 22 dic, 20:55).** Dos de las cinco mezclas al azar de noviembre son malas (la 1 y la
3). Desde ellas, recursos limitados, corrida entera:

| | mezcla mala fija | uniforme | AOS sin estado (AP) | AOS con estado (crítico) | mezcla de Optuna |
|---|---|---|---|---|---|
| Doble péndulo (s de 50) | 8.5 | 14.7 | 34.4 | 36.5 | 36.8 |
| Hopper (m) | 8.8 | 12.4 | 12.5 | 14.3 | 13.3 |
| Walker2d (m) | 8.5 | 13.3 | 9.3 | 12.8 | la uniforme |

La primera versión de esta tabla no traía la uniforme al lado y decía que el AOS con estado rescata mejor que el AOS sin estado (×1.15 en Hopper
y ×1.37 en Walker2d). Es cierto, pero **en Hopper y Walker2d olvidar la mezcla mala y repartir parejo rescata casi lo mismo**: AOS con estado /
uniforme ×1.16 [1.06, 1.27] y ×0.96 [0.83, 1.09]; con las cuatro variantes del crítico, ×1.11 [1.03, 1.21] y ×0.86 [0.78, 0.95]. **Corrección, 22:00:** ese ×1.16 usa sólo
las dos partidas en que salió mejor. Con las cinco es ×1.10 [1.02, 1.21] en Hopper y ×0.97 [0.88, 1.08] en Walker2d, y contra las uniformes de sus mismas semillas, ×1.01 [0.94, 1.08] y
×1.07 [0.91, 1.29]. O sea: en Hopper puede haber una ventaja chica, o ninguna. Lo mide el quinto brazo de la sección 35. Donde los dos AOS hacen algo que la
uniforme no hace es en el péndulo: más del doble. Números recalculados desde `datos_tesis/indice.csv`.

**Contra NEAT estándar los dos AOS sí ganan (22 dic, 22:07, corridas viejas; `logs/diseno_aos_estado_22dic/estandar/`).** Las tasas con que partió la tesis (60 % a los pesos)
rinden 24.7 s, 10.1 m y 8.8 m con recursos limitados. El AOS con estado, desde cinco partidas distintas, rinde 46, 35 y 48 % más; el AOS sin estado (AP), 41, 16 y 19 % más. Y
en la medida de la tesis, el peor de los tres robots como fracción de Optuna: AOS con estado 0.95 [0.87, 0.99]; AOS sin estado 0.79 [0.71, 0.86]; NEAT estándar 0.65; uniforme
0.39. Ninguna de las diez mezclas fijas probadas en los tres robots pasa de 0.81. Es decir: en cada robot por separado hay una mezcla fija igual de buena, pero no es la misma, y
encontrarla es lo que hace Optuna (45 corridas por robot) o el AOS con estado (más de 500). Por eso importa la curva de costo del crítico (regla de las 22:00) y hacer que el AOS sin
estado, que no pide corridas previas, deje de perder en Walker2d (se lee en H6). Se confirma con semillas nuevas: la mezcla estándar entra como línea base en la sección 35.

La mezcla que recomienda el crítico es casi la uniforme (entre 6 y 16 % por operador) y casi no cambia con el estado: mirar la población mueve 6.7 % de
la mezcla en el péndulo, 6.4 en Hopper y 5.5 en Walker2d (`critico.csv`, sin las decisiones vacías del último 20 % de la corrida). El péndulo, donde
este AOS más ayuda, no usa el estado más que los otros dos: por eso no se corre ahí el crítico contra su gemelo sin estado.

**Diseños nuevos de AOS con estado y su revisión** (evidencia: `res_diseno-q.json`, `res_diseno-ppo.json`, `res_revisor.json`):

- *PPO:* no va al cluster. No pasó su propia prueba en el simulador hecho con las corridas viejas (entre −0.7 y +0.5 m contra la mejor mezcla sin
  estado; pedía +1.0), pide unas 150 corridas por robot y Optuna gastó 45. Se informa sólo como ejercicio de simulador.
- *Q-learning tabular («tabla de rescate», filas según el tamaño de la red):* sólo si H6 muestra que una red inflada y una pelada piden mezclas
  distintas. Si no, la tabla elige siempre la misma mezcla y es otra forma de afinar. Aviso para su diseño: pocas conexiones no significa red
  dañada (la aleatoria 5 termina con 24 conexiones en Hopper y rinde 13.9 m).
- *Lo primero:* comparar, desde las 10 peores mezclas, los métodos que ya existen, con la uniforme como rival. Es la **sección 35 de la
  metodología**, escrita el 22 dic a las 20:55 con 0 corridas del filtro terminadas. Falta el visto bueno del autor para sumar el péndulo.

### Por qué tiene sentido mirar el tamaño de la red: la evolución no lo nota (corridas viejas, 23 dic 2026, 00:57)

Tres medidas sobre corridas viejas con recursos limitados. Programas y datos en `neat-snn/logs/diseno_aos_estado_23dic/talla/`; figura `neat-snn/results/figs_azar100/por_que_mirar_tamano.png` (`analysis/fig_deriva_tamano.py`).

1. **La red crece lo que manda la mezcla.** En 1020 corridas con mezcla fija, si agregar neurona tiene entre 0.02 y 0.05 más de probabilidad que borrar, la red gana 0.055, 0.045 y 0.044 neuronas por generación (péndulo, Hopper y
   Walker2d); las mutaciones solas, sin ninguna selección, darían 0.041, 0.042 y 0.040. Con 0.05 a 0.10 más: 0.103, 0.070 y 0.053 contra 0.100, 0.064 y 0.067. La selección casi no frena ni empuja.
2. **Dentro de una generación, el tamaño no se relaciona con el fitness** (410 corridas): correlación de 0.04 o menos en los tres robots, con redes chicas o grandes. En las 169 corridas infladas (300 neuronas en promedio) las 20 redes
   difieren en menos de una neurona. El daño es parejo para las 20, y por eso ni la selección ni el crédito de un AOS sin estado lo pueden ver: los dos comparan redes de la misma generación.
3. **Lo que sí lo ve es comparar con el tamaño inicial**, que es lo que hace el AOS con estado simple.

4. **Que el tamaño hace daño se ve también dentro de una misma mezcla** (01:03; corrige lo anotado el 22 a las 19:30, que miraba sólo la red del campeón final). Comparando corridas con la misma mezcla, cada vez que la red dobla sus neuronas
   (promedio de la población en la corrida) el examen baja 0.29 de Optuna en Hopper [0.16, 0.41], 0.13 en el péndulo [0.06, 0.19] y 0.15 en Walker2d [0.00, 0.31]. Y el tamaño va antes: a igual mezcla, generación y nivel, la red más
   grande avanza menos en las 750 generaciones siguientes en los tres robots (intervalos de 90 % que no incluyen 0), mientras que un nivel bajo casi no anuncia que la red vaya a crecer.
5. **Importa la forma, no sólo el tamaño.** Separando neuronas y conexiones, dentro de la misma mezcla: más neuronas es malo (péndulo −0.74 por duplicación, Hopper −0.79), más conexiones es bueno (+0.49 y +0.84) y quedarse con la mitad de
   las conexiones es malo (−0.34 y −0.22). En Walker2d ninguna de las tres se distingue de 0.
6. **La mezcla actúa casi sólo a través de la forma de la red.** Con tres números por corrida (duplicaciones de neuronas, duplicaciones de conexiones y mitades de conexiones, promediadas en el tiempo) una recta predice el nivel de mezclas
   que no vio. En las 30 mezclas de Optuna a media corrida explica 0.70 (péndulo), 0.57 (Hopper) y 0.42 (Walker2d) de la varianza, y lo más que se podría explicar, por el azar de las semillas, es 0.89, 0.58 y 0.45. Las tasas de agregar
   y borrar, sin mirar la red, explican 0.41, 0.33 y 0.13.
7. **AP no pierde por la forma.** Por su red debería llegar a 0.94 de Optuna en Hopper y 0.87 en Walker2d, y llega a 0.85 y 0.76. En los hechos AP reparte casi parejo y sólo recorta `perturb_w` a un tercio. En esos dos robots, a igual
   forma, rinden más los brazos que usan más los operadores de cambio grande (`perturb_w`, `flip`, `neuron_type`) y menos los que usan más `i_offset`: justo al revés de lo que premia el crédito inmediato. O sea, a los AOS sin
   estado les fallan dos cosas distintas: no ven la forma, y su premio favorece los cambios chicos.
8. **Si la red conserva su forma, la mezcla deja de importar** (01:06). El punto de partida de la recta, o sea una red que no cambia de forma, da 0.99 de Optuna en Hopper [0.92, 1.07], 1.00 en el péndulo [0.94, 1.05] y 0.93 en Walker2d
   [0.82, 1.01] a corrida entera. A media corrida, con las 30 mezclas de Optuna, las que conservan la forma y las que no: péndulo 0.90 contra 0.50 (fracasan 9 y 55 de cada 100), Hopper 0.88 contra 0.65 (17 y 34), Walker2d 0.79 contra 0.57 (7 y 38).
   A corrida entera se mantiene en el péndulo (0.99 contra 0.55), se achica en Hopper (0.96 contra 0.89) y desaparece en Walker2d (0.84 contra 0.84): hay que decirlo.
9. **La forma buena es la misma en los tres robots:** hasta 1.1 veces las neuronas iniciales y entre 0.67 y 1.5 veces las conexiones. De ahí salen los cortes de la tabla de la sección 37.
10. **Por qué el tope de neuronas no arregló a la uniforme en noviembre** (01:36, corridas viejas del péndulo). Con un tope de 16 neuronas ocultas la uniforme dio 16.6 s, casi lo mismo que sin tope (13.9), y entonces concluí que el tamaño era un
    síntoma. Mirando las dos medidas se ve otra cosa: con el tope las neuronas quedan en 1.4 veces, pero las conexiones caen a 0.5–0.7. La mezcla «defecto» con el mismo tope termina en 1.8 veces las neuronas y 3 veces las conexiones, y rinde 31.5 s.
    Las que conservan las dos cosas rinden 34.1 (sin agregar neurona), 36.0 (pesos), 36.4 (sin operadores de neuronas) y 37.7 s (Optuna). O sea: poner un tope no basta, hay que cuidar neuronas y conexiones a la vez.
11. **Por qué mirar la forma y no el resultado.** El fitness es el efecto y la forma es la causa. El efecto de una mezcla mala se nota miles de generaciones después (las islas de noviembre no vieron nada en ventanas de 100), así que ningún AOS puede
    aprenderlo a tiempo dentro de la misma corrida. La causa, en cambio, se ve de inmediato y sin ruido.
12. **La forma depende de la mezcla y de cuántas generaciones pasan, no de cuántas redes hay** (02:28; corridas viejas con 20 y con 150 redes, misma mezcla, generación 1000). Neuronas, en veces las iniciales, con 20 y con 150 redes: 10.19 y 10.06 en el
    péndulo, 7.54 y 7.35 en Hopper, 4.96 y 4.96 en Walker2d; las conexiones coinciden igual de bien (1.91 y 1.91; 0.91 y 0.90). Es lo que dice la teoría neutral de Kimura (1968): el ritmo de los cambios que la selección no ve es la tasa de mutación, sin importar el tamaño de
    la población. Consecuencia para la tesis: lo que separa a «recursos amplios» de «limitados» son las 1000 contra 7500 generaciones, no las 150 contra 20 redes. También explica por qué en las campañas largas de noviembre la brecha del AOS crecía con las
    generaciones y por qué «ganaba podando».
13. **La recta «forma → nivel» aprendida con 20 redes predice mezclas con 150 redes:** correlación 0.95, 0.72 y 0.57 (péndulo, Hopper, Walker2d; 11 mezclas cada uno) y, con las 30 mezclas de Optuna a 500 generaciones, 0.82, 0.56 y 0.41. Las mezclas malas con recursos amplios
    son justo las que quedan fuera de forma (péndulo: 0.35, 0.43 y 0.48 veces las conexiones → 0.33, 0.59 y 0.59 de Optuna; Hopper: 2.9 veces las neuronas → 0.69).
14. **Con pocas conexiones la evolución se detiene.** Metros o segundos ganados en 750 generaciones, a igual generación y nivel. Hopper: con menos de 0.1 veces las conexiones, −0.02 (88 de cada 100 tramos sin avanzar); 0.1 a 0.2, +0.37; 0.2 a 0.4, +0.53; 0.4 a 0.67, +0.67;
    1 a 1.5, +0.74. Walker2d: menos de 0.1, +0.13 (94 de cada 100 sin avanzar); 0.2 a 1, +0.63 a +0.72; 1 a 1.5, +0.50. Péndulo: 0.1 a 0.4, −0.3; 0.67 a 1, +0.85; 1 a 1.5, +1.38. Las mezclas que podan parten más rápido y después se congelan (la aleatoria 1 en
    Walker2d lleva 9.7 m en la generación 1500, contra 6.9 de la uniforme, y no se mueve más desde la 2250).
15. **La uniforme también se queda sin conexiones, más despacio.** En Walker2d baja casi en línea recta hasta 0.43 veces en la generación 7500; llegaría a 0.1 cerca de la 12,400. En Hopper se estanca en 0.34. De ahí sale la prueba de corridas más largas (por escribir).
16. **Lo mejor puede estar en el medio, no en la red inicial** (evidencia débil, son pocas mezclas). Nivel a media corrida de las mezclas que no inflan neuronas, según las conexiones que conservan. Walker2d: 0.50 a 0.76, 11.0 m (7 mezclas); 0.76 a 0.93, 10.7; cerca de 1, 9.4; 1.11 a
    1.41, 8.3. Hopper: 0.50 a 0.76, 12.7 m (3 mezclas); 1.11 a 1.41, 11.1 (11 mezclas).

    Programas de los puntos 12 a 16: `neat-snn/logs/diseno_aos_estado_23dic/amplios/`.

17. **La cuenta que explica el tamaño de la red** (23 dic, 03:18; corridas viejas, no decide nada). *Neuronas ocultas = (probabilidad de agregar una neurona − probabilidad de borrarla) × generaciones.* Con las 6062 corridas viejas de mezcla fija de
    mullo (20 tareas, 370 mezclas): en redes de 30 conexiones iniciales o más, 229 combinaciones de mezcla y tarea (2132 corridas, 14 tareas, de 20 a 150 redes), lo medido es 0.99 veces lo que dice la cuenta (mediana; 80 de cada 100 entre 0.80 y 1.35;
    correlación 0.97). Con las tasas estándar: Hopper 1.15, Walker2d 1.21, Ant 1.24, LunarLander 0.87, HalfCheetah 1.18, Pusher 1.11, Reacher 0.80. *Corregido el 11:51, tras rehacer la cuenta otro programa desde las corridas crudas (0.99; 233 combinaciones, 2233 corridas):* vale **cuando se agrega claramente más de lo que se borra** (0.01 o más de diferencia, que es el corte de la tabla). Si las dos probabilidades son parecidas la cuenta no sirve, y ése es el caso de la uniforme: la cuenta da 0 y termina con 333
    neuronas ocultas de promedio en el péndulo, 205 en Hopper con bono y 15 a 33 en Hopper, Walker2d y Ant, porque en los empates del cruce el hijo junta los genes de los dos padres. En *ball in cup* también se sale (3 a 5 veces, muchos empates). Para decir si la red va a terminar inflada, la cuenta acierta en 90 de las cien mezclas del péndulo; las otras 10 se inflan sin que lo diga. En el péndulo, además, lo que más separa
    a las mezclas no son las neuronas sino las conexiones: el nivel se relaciona +0.69 con las conexiones que se agregan menos las que se borran y −0.30 con la misma resta de neuronas. Las
    mezclas que borran lo mismo o más de lo que agregan quedan con 2 neuronas ocultas (mediana). Figura `neat-snn/results/figs_azar100/ley_tamano.png` (`analysis/fig_ley_tamano.py`, datos `results/ley_tamano.csv` y `results/ley_tamano_sin_tarea.csv`).
18. **En las redes chicas frenan las especies, no la tarea.** Con menos de 30 conexiones iniciales y episodios nuevos en cada generación la red crece sólo 0.20 veces lo que dice la cuenta (péndulos simples, CartPole). Lo mismo sale sin tarea, con el puntaje sorteado al azar: 0.12 a
    0.15 con 8 a 16 conexiones, 0.40 con 20, 0.64 con 36, 0.84 con 132, 0.90 con 408 (16 semillas cada una). Con una sola especie la cuenta se cumple en los nueve tamaños probados (0.99 a 1.10). Un gen de más pesa mucho en la distancia entre especies cuando la red es chica, y casi
    nada cuando es grande: mientras más complejo el robot, menos freno tiene NEAT.
19. **Pasa igual en neat-python 2.0**, la biblioteca de NEAT más usada (puntaje al azar, 150 redes, 300 generaciones, tasas 0.05 − 0.01 y 0.03 − 0): 0.95 ± 0.04 veces la cuenta con 16 conexiones, 0.98 ± 0.06 con 132 y 1.03 ± 0.14 con 408. No es un defecto de nuestro programa. Con las tasas de
    su ejemplo (0.2 y 0.2 para neuronas, 0.5 y 0.5 para conexiones) la red pierde sus conexiones: de 18 a 8 y de 138 a 81.
20. **Contradice lo que supone el artículo original.** Stanley y Miikkulainen (2002), sección 3.4: «New structure is introduced incrementally as structural mutations occur, and only those structures survive that are found to be useful through fitness evaluations. In other words, the
    structural elaborations that occur in NEAT are always justified» (leído en el PDF del autor). Sus corridas duraban 24 a 33 generaciones en promedio (XOR 32; doble péndulo con velocidades 24, Tabla 1; sin velocidades 33,184 evaluaciones con 1000 redes, Tabla 2), con 0.03 de
    agregar neurona: la cuenta da una neurona oculta o menos, y no se nota. Con 7500 generaciones y 0.04 da 300. Ojo al citarlo: en su artículo las redes sí quedaron chicas (2.35 ocultas en XOR, 0 a 4 en el doble péndulo) y con corridas tan cortas esa estructura sí la puso la selección; lo que no
    se sostiene es extenderlo a corridas largas.
21. **Dentro de una misma mezcla no hay señal de que tener más o menos conexiones cambie lo que falta por mejorar** (pendientes por semilla: péndulo −0.31 [−1.36, 0.80], Hopper +0.79 [−0.79, 2.54], Walker2d −1.03 [−2.63, 0.90]), salvo cuando casi no quedan (0.03 a 0.27 veces: después de la
    generación 2500 no mejoran). Programa `logs/diseno_aos_estado_23dic/amplios/entre_semillas.py`.

22. **Una por una casi no importan, pero juntas la red ya depende de ellas** (03:22; 60 campeones viejos con las tasas estándar, 20 redes, 7500 generaciones; se saca una neurona oculta al azar y se repiten los mismos 10 episodios, 15 neuronas por red). Sacar una cambia el nivel, en promedio, −0.3 %
    [−3.9, +3.4] en Hopper, −3.6 % [−8.3, +1.0] en el péndulo y −3.1 % [−5.8, −0.3] en Walker2d; entre 15 y 25 de cada 100 no hacen absolutamente nada (el robot se mueve idéntico), y en las redes que infló la uniforme en el péndulo son 81 de cada 100. Pero sin la mitad de ellas queda el 25 a 44 % del nivel, y sin
    ninguna el 18 a 30 %. Consecuencia: podar la red al final no arregla nada; hay que cuidar el tamaño mientras evoluciona. Programa `logs/diseno_aos_estado_23dic/lesion/`.

23. **Relectura de octubre y noviembre: el AOS sin estado ganó más donde la red del NEAT fijo se había inflado** (03:28; exploratorio, son datos ya vistos). Son 33 comparaciones viejas de 20 a 40 pares entre las tasas estándar y la variante MW (péndulos, CartPole, LunarLander, Walker2d, HalfCheetah, Reacher). Se cuenta cuántas veces le gana una
    corrida del AOS sin estado a una de NEAT fijo (0.5 = empate). En el examen: 0.54 [0.47, 0.60] cuando la red de NEAT fijo quedó bajo 3 veces la inicial (12 comparaciones) y 0.62 [0.54, 0.70] cuando creció más (12). Con el mejor de la generación: 0.56 [0.49, 0.63] y 0.65 [0.58, 0.71]. Dentro de una misma campaña la ventaja crece a medida que
    la red se infla en 18 de 22. Con episodios nuevos, cada vez que gana lo hace con una red más chica (2.7 contra 13.1 veces en `X_mjidp_p_w100_5k`). No lo explica todo: con episodios fijos ganó con redes más grandes, y en tres campañas achicó la red sin ganar nada (reacher, el péndulo que decide cada 20 ms y el doble péndulo de NEAT 2002 a 5000 generaciones). Además,
    más generaciones y más tamaño van juntos, así que no se pueden separar. Datos y programa: `logs/diseno_aos_estado_23dic/historia/`.

    **Trampa encontrada al hacer esto:** la línea «operators» de `config.txt` trae siempre las tasas por defecto, aunque la corrida haya usado `--probs`. Las tasas de verdad están en `ops.csv` (columna `prob`). Un primer cálculo mío leía `config.txt`, mezclaba mezclas y daba 0.85; el de
    arriba lee `ops.csv`. Los análisis anteriores de este cuaderno toman la mezcla de los archivos de tasas o de `ops.csv` y no cambian.

24. **La misma relectura, midiendo cuánto le cambió el tamaño a la red** (05:31; exploratorio, sin corridas nuevas). Son 37 comparaciones con 150 redes entre las tasas estándar y la variante MW del AOS sin estado, 20 a 40 pares cada una. El tamaño es: conexiones con el AOS sin estado / conexiones sin él. La ventaja: de cada 100 pares, cuántos gana el
    AOS sin estado (50 = empate; mejor de cada generación, último 10 % de la corrida).
    - *Con episodios nuevos en cada generación* (22 comparaciones, 12 tareas): gana donde deja la red más chica. Correlación de rangos −0.72 (p < 0.001) y −0.66 contando cada tarea una vez (p = 0.018). Doble péndulo sin velocidades: la deja en 0.11 veces y gana 81; doble péndulo: 0.48 y gana 72. Donde no le cambia el tamaño, empata o pierde: Walker2d sin velocidades
      0.99 y gana 31, HalfCheetah 1.02 y gana 42.
    - *Con los mismos episodios toda la corrida* (15 comparaciones, 10 tareas) el signo se da vuelta: +0.60 (p = 0.017) y +0.80 por tarea (p = 0.005). Gana donde deja la red más grande. Son las campañas en que los dos lados memorizaban los episodios (nota del 2 de noviembre), y una red más grande memoriza más.
    - *Qué dice para la tesis:* lo que ganaba el AOS sin estado en octubre y noviembre no era «elegir mejor el operador en cada momento», era cambiarle el tamaño a la red. Por eso no servía en Hopper ni Walker2d, donde no lo cambiaba.
    - *Lo que hay que declarar:* la separación por tipo de episodios la hice después de ver la tabla (el motivo estaba escrito desde el 2 de noviembre), y son correlaciones entre tareas, no una prueba de causa. La prueba de causa es la sección 40. Programa `analysis/meta_tamano.py`, figura `results/figs_azar100/meta_tamano.png`.

25. **En Ant, que no se usó para nada de esto, el tamaño de la red se calcula sin correr el robot** (06:06). A las 03:43 se corrió NEAT con el puntaje al azar y el tamaño de red de Ant, 3 semillas por mezcla y sin ajustar ningún número (el archivo tiene esa hora; no lo había anotado aquí antes de mirar). Contra las redes de verdad a media corrida, 10 mezclas y
    100 corridas distintas de mullo y xi (decía 105: cinco de la uniforme estaban contadas dos veces): correlación 0.996 en neuronas y 0.998 en conexiones, error típico de 6 %, el mayor 22 % (la estándar: 205 neuronas calculadas, 250 medidas). La aleatoria 1 deja a Ant con 46 de sus 864 conexiones (calculado, 42); la aleatoria 3 choca con el tope de 512 ocultas, igual que en el cálculo.
    - *Qué dice:* el robot casi no participa en decidir el tamaño de su red. Lo decide la mezcla.
    - *Qué predice para el AOS con estado en Ant:* debería servir desde las aleatorias 1 y 3, algo desde la 2, y no cambiar nada desde las otras cuatro partidas, que conservan la red. Es la prueba limpia (sección 44 de la metodología).
    - *Lo que hay que declarar:* de las corridas viejas de Ant ya se había visto el crecimiento con las tasas estándar (punto 17). Figura `results/figs_azar100/ant_tamano.png` (`analysis/fig_ant_tamano.py`).

26. **Lo que gana un AOS, con o sin estado, depende de cuánto le arregla el tamaño a la red** (07:01; exploratorio: corridas viejas de la tabla de la tesis, recursos limitados, sin corridas nuevas). Se toman los tres AOS que corrieron desde las mismas partidas (AP, la variante MW y el AOS con estado de árboles) y se comparan dos números: lo que ganó sobre su mezcla fija, y lo
    que debería ganar si sólo contara el tamaño de la red a media corrida, con la recta que ya estaba congelada para las 100 mezclas.
    - *Se parecen:* 63 casos en los tres robots, correlación 0.79 [0.69, 0.89]. Por método: árboles 0.85, variante MW 0.88, AP 0.74. Por robot: péndulo 0.82, Hopper 0.71, Walker2d 0.59.
    - *Si le arregla el tamaño, gana* en 29 de 36 casos, 0.34 de Optuna en promedio. *Si no se lo arregla, no gana:* 11 de 27, −0.04.
    - *Entre dos AOS que parten de la misma mezcla*, en la misma máquina, gana el que deja la red más cerca de su tamaño: 15 de 17 pares cuando la diferencia es clara; correlación 0.75 [0.49, 0.89] en los 29.
    - *El de árboles había aprendido solo a cuidar el tamaño.* Con más de 500 corridas previas por robot, termina con 1.0 a 1.2 veces las neuronas iniciales en 13 de sus 14 partidas (la mezcla fija aleatoria 3 termina con 12 a 27 veces). La que falta es el péndulo desde la aleatoria 3, 1.6 veces. Las conexiones no las cuida: 0.3 a 0.5 veces en Hopper y 0.6 a 0.8 en Walker2d. El AOS con estado simple hace eso mismo con una regla de una frase.
    - *Lo que hay que declarar:* la recta salió de mezclas fijas viejas, entre ellas las de estas partidas, y una mezcla mala siempre tiene más que ganar (el nivel de partida solo predice la ganancia mejor que el tamaño: −0.87). Por eso la evidencia que se muestra primero es la comparación entre dos AOS desde la misma partida. A igual nivel de partida la correlación baja a 0.52 (péndulo 0.64, Hopper 0.54, Walker2d 0.31). La comparación entre dos AOS no tiene ese problema. En Walker2d la relación es débil: ahí AP arregla la red y pierde igual, por lo
      del punto 7. Programa `analysis/gana_tamano.py`, datos `results/gana_tamano/`, figura `results/figs_azar100/gana_tamano.png`.
27. **Cuidar el tamaño también deja controladores mucho más livianos** (07:29; exploratorio: campeones de corridas viejas, recursos limitados, sin corridas nuevas). En una red de pulsos el costo no es sólo cuántas neuronas tiene, sino cuántas sinapsis se activan: cada impulso llega a todas las conexiones que salen de su neurona. Es lo que se cuenta para saber cuánto gastaría la red en un chip neuromórfico: la medida «synaptic operations» de NeuroBench (Yik y otros, arXiv 2304.04640, leído: «based on neuron activations and the associated fanout synapses»); ellos la dan por decisión, aquí va por segundo. Se repitió a cada campeón en 5 episodios nuevos (`analysis/costo_red.cpp`, `analysis/fig_costo.py`, datos en `neat-snn/results/costo_red/`, figura `neat-snn/results/figs_azar100/costo_red.png`).

    | robot | NEAT estándar | AOS sin estado (AP) desde la uniforme | AOS con estado (árboles) desde la uniforme | NEAT estándar / AOS con estado |
    |---|---|---|---|---|
    | péndulo doble | 24.7 s, 135 neuronas, 12.1 mil por segundo | 36.2 s, 20 neuronas, 1.1 mil | 35.6 s, 22 neuronas, 1.0 mil | 12 veces menos sinapsis activadas [8, 15] |
    | Hopper | 10.1 m, 238 neuronas, 42.8 mil | 11.2 m, 28 neuronas, 10.2 mil | 13.5 m, 32 neuronas, 5.3 mil | 8 veces menos [6, 12] |
    | Walker2d | 8.8 m, 281 neuronas, 79.3 mil | 10.4 m, 46 neuronas, 35.7 mil | 13.2 m, 48 neuronas, 32.5 mil | 2.4 veces menos [2.2, 3.2] |

    Rinde más y trabaja menos, en los tres robots. Dos advertencias. La mezcla uniforme deja en Hopper y Walker2d redes todavía más livianas (3.5 y 18.2 mil), porque pierde conexiones, y ahí rinde casi lo mismo; en el péndulo se hunde. Y son eventos, no energía: nuestras neuronas de Izhikevich no son las de los chips que hay, así que no se convierten a joules. Con el AOS con estado simple se mide en la sección 42 (lectura 7), con 40 semillas.

28. **Las 20 redes de una población crecen juntas, y por eso la selección no puede quedarse con las chicas** (07:49; exploratorio: 3469 corridas viejas y del filtro del péndulo, 585 de ellas con recursos amplios, sin leer exámenes nuevos). Hasta aquí era una explicación; ahora está medido, con el tamaño y el padre de cada hijo (`lineage.csv`; `analysis/quien_mueve.py`).

    | | péndulo doble | Hopper | Walker2d |
    |---|---|---|---|
    | corridas viejas, recursos limitados | 892 | 886 | 801 |
    | cuánto difieren en neuronas las redes de una misma población | ±2 % | ±2 % | ±1 % |
    | relación entre tamaño y puntaje dentro de la población | 0.00 | −0.01 | 0.00 |
    | relación entre lo que crece la red y lo que ponen los operadores y el cruce | 0.89 | 0.92 | 0.96 |
    | NEAT estándar: neuronas entre la más chica y la más grande de las 20 | 2 | 1 | 2 |
    | NEAT estándar: neuronas al terminar (5 semillas) | 378 | 391 | 407 |

    La figura es `results/figs_azar100/crecen_juntas.png`: con NEAT estándar las redes crecen en línea recta, casi igual en los tres robots, y la franja que va de la más chica a la más grande no se alcanza a ver. *Selección con qué elegir no hay.*

    La cuenta es la ecuación de Price, de libro: el cambio del tamaño medio en cada generación es la suma exacta de lo que pone la selección (cuánto más grandes son los padres que el promedio) y lo que ponen los operadores y el cruce (cuánto más grande es el hijo que su padre). La parte de la selección no es cero: suma como un tercio de la otra. Pero es la misma que sale con el puntaje al azar, sin robot (péndulo, 30 mezclas del filtro: 43 neuronas de mediana con el robot y 34 sin él), y el tamaño final también (correlación 0.97 entre mezclas). Es reparto de hijos, no rendimiento. *Pendiente (revisión de las 11:45):* guardar en `results/quien_mueve/` el cálculo sin robot de esas 30 mezclas; con NEAT estándar la selección pone unas 71 a 84 de las 360 neuronas que crece la red, o sea que participa, pero sin mirar el puntaje.

    *Con recursos amplios* (población 150, 1000 generaciones; 585 corridas) la red alcanza a crecer 2, 5 y 8 neuronas de mediana. Por eso ahí la mezcla importaba tan poco y ningún AOS se despegaba de la uniforme: no hay corrida suficiente para que el tamaño se vaya.

29. **En los tres robots, las mezclas que llenan la red de neuronas dejan de mejorar** (12:41; descripción con corridas viejas de la fase 1, 20 redes, 20 semillas por línea, el mejor de cada generación en 20 episodios nuevos; `analysis/fig_se_estanca.py`, figura `results/figs_azar100/se_estanca.png`, datos `results/se_estanca.csv`).

    | de la generación 3750 a la 7500 | péndulo doble | Hopper | Walker2d |
    |---|---|---|---|
    | NEAT con las tasas estándar | 11.9 → 9.6 s; 375 neuronas | 8.1 → 8.3 m; 375 | 6.2 → 6.5 m; 407 |
    | uniforme | 6.9 → 9.2 s; 406 | 12.7 → 13.6 m; 31 | 9.2 → 11.2 m; 55 |
    | cargada a los pesos | 30.3 → 32.5 s; 22 | 10.2 → 11.6 m; 32 | 7.1 → 8.4 m; 57 |

    En Walker2d las tres van iguales hasta la generación 750. Después NEAT estándar se queda en 6.2 m y la uniforme sigue subiendo hasta el final: estándar / uniforme pasa de 0.99 [0.72, 1.35] a 0.58 [0.44, 0.71]. En Hopper, de 0.75 a 0.61. *Es la figura que mejor muestra el problema en Hopper y Walker2d,* y la razón de la sección 43.1.
    *Lo que hay que decir al lado:* conservar el tamaño no basta. La uniforme y la cargada a los pesos lo conservan las dos en esos robots, y entre ellas hay 2 a 3 m. Por eso el AOS con estado simple puesto sobre las tasas estándar, que cambia la mezcla lo menos posible, debería quedar cerca de la cargada a los pesos y no de la uniforme.

Es el argumento de por qué hace falta un estado, y se puede explicar en una frase: *el tamaño le hace daño a toda la población a la vez, y lo que le pasa a todos por igual no se nota comparando a unos con otros*. Falta que las corridas
nuevas muestren que corregirlo sirve (piloto y secciones 36 y 37).

**De paso, por qué la uniforme se infla sólo en el péndulo** (pregunta abierta desde el 22 de noviembre). Agregar y borrar neurona tienen ahí la misma probabilidad, y las mutaciones no la hacen crecer. La hacen crecer los cruces entre dos
padres con el mismo fitness exacto, porque nuestro programa le pasa al hijo los genes sobrantes de los dos. En el péndulo los empates suben de 9 % de los cruces a 50 %; en Hopper son 4 a 6 %, en Walker2d y Ant 1 a 3 %. Es una bola de
nieve: neurona sin efecto, mismo fitness, empate, el hijo junta lo de los dos, más neuronas sin efecto. **El código original de NEAT hace lo contrario** (en un empate se queda con la red más chica). Si eso explica el mal rendimiento de la
uniforme en el péndulo se prueba aparte: sección 38 de la metodología.

## Parte 3. ¿Qué configuración haría útil a un AOS en Hopper y Walker2d?

Punto de partida, medido: con el portafolio clásico de 11 operadores la uniforme queda casi al nivel de la mejor mezcla fija, y cambiar
de mezcla a mitad de corrida desde poblaciones sanas da a lo más 0–6 %. Un AOS sólo puede ganar si (a) los operadores disponibles son
muy distintos en utilidad, de modo que repartir parejo desperdicie, o (b) el operador útil cambia durante la corrida, y además (c) eso se
nota en lo que el AOS observa.

| id | hipótesis | por qué podría funcionar | cómo se prueba primero (barato) | estado |
|---|---|---|---|---|
| H0 | sonda de operadores: medir, en poblaciones guardadas de cada etapa, qué hace cada operador y cada tamaño de paso | dice de entrada si hay algo que elegir; no depende de ningún AOS | hijos de cada operador evaluados contra su padre en los mismos episodios | leída en los tres robots (22 dic, 21:18): nada que elegir después del arranque |
| H1 | faltan tamaños de paso en los pesos: hoy sólo existen «un peso» y «el 90 % de los pesos con paso 2» | en estrategias evolutivas el paso útil baja durante la corrida: es el caso clásico en que adaptar gana | corridas hasta g3750: un solo paso (2, 1 o 0.5) contra cuatro pasos a la vez, con la uniforme, una mezcla fija y dos versiones de AP | retirada de la cola el 22 dic, 22:00, sin partir (`data/ciclo/retiradas/`): con 10 semillas no decidía. Vuelve sólo si queda lugar, con 40 semillas y un robot |
| H2 | red inicial con pocas conexiones (opción habitual de NEAT) en vez de todas las entradas conectadas a todas las salidas | al principio haría falta agregar conexiones y después ajustar pesos: la utilidad cambia por etapa y se nota de inmediato | uniforme, mezcla fija cargada a agregar conexiones y AP, con red inicial rala, hasta g3750 | retirada de la cola el 23 dic, 01:43, sin partir: la reemplaza la sección 39 de la metodología, que usa la misma red rala con el AOS con estado encima y en los tres robots |
| H3 | número de operadores por hijo (hoy exactamente uno) | muchos cambios al principio, pocos al final | H0 con 1, 2, 4 y 8 operadores por hijo | descartada con la sonda (22 dic, 21:00), sin corridas; no cuenta entre las tres de la regla 5 |
| H4 | portafolio grande con operadores buenos y malos | la uniforme se diluye al agregar operadores; el AOS puede ignorar los que no sirven | corridas hasta g3750 con los 37 operadores del menú: uniforme y dos versiones de AP | retirada de la cola el 22 dic, 22:00, sin partir; igual que H1 |
| H5 | el defecto de AP (pide borrar neuronas cuando no hay) le quita parte de sus hijos | 16 % de los hijos en Walker2d y 27 % en Hopper nacen sin operador | AP con y sin la corrección, semillas pareadas | programado (`--op-mask`), regla escrita, en la cola de mullo; el péndulo se lee primero |
| H6 | poblaciones dañadas de formas distintas piden mezclas distintas | es donde el estado podría servir de verdad | ramas desde poblaciones sanas, infladas y peladas (g1875) con cuatro mezclas fijas y con el AOS sin estado | regla escrita (`data/ciclo/H6_*.txt`), en la cola de mullo |
| H7 | recursos amplios: la variante MW del AOS sin estado le gana a la uniforme en Walker2d (+1.46 m, 40 semillas viejas) | con 150 redes el crédito es menos ruidoso | las dos otra vez con semillas nuevas; su mezcla promedio fija, sólo si la ventaja se repite | rehecha el 22 dic, 22:00 (`data/ciclo/H7_nuevas.txt`), en la cola de mullo |
| H8 | conviene una mezcla para partir y otra para seguir (antes de g1500) | las ramas de la fase 2 partieron en g1875: es lo único que no miraron | gratis, con las curvas de las 100 mezclas | regla escrita (22 dic, 22:00); se lee al terminar el filtro |

**Techo medido con corridas viejas (22 dic, 20:40; evidencia: `config/res_datos-techo.json`).** Nada de esto usa corridas nuevas.

- *Elegir bien el operador* vale 1.1 a 1.2 veces en eficiencia: +0.1 a +0.25 m en Hopper y +0.3 a +0.7 en Walker2d. *Elegirlo según el estado* agrega
  entre −0.07 y 0 m. Para ganar +1.9 m en Hopper o +5.3 en Walker2d haría falta una búsqueda 4 veces más eficiente.
- *Cuánto cambian los AOS la mezcla:* respecto de la uniforme, AP cambia el operador de 10 a 12 de cada 100 hijos, la variante MW de 15 a 17, el crítico
  de 5 a 9, Optuna de 24 a 51. Además AP deja sin operador a 29 de cada 100 hijos en Hopper, 16 en Walker2d y 44 en el péndulo (el defecto de H5). Aviso
  para H5: entre las 27 variantes viejas del péndulo, las que tienen más hijos sin operador rinden más (+0.71); corregir el defecto podría bajarle el resultado ahí.
- *Palancas más grandes que cualquier AOS en Hopper:* 150 redes en vez de 20, +1.8 m [0.9, 2.7]; elegir al campeón con 30 episodios nuevos, +1.0 m
  [0.6, 1.6]. En Walker2d, 0 y +0.3. Cerca de 70 % de la diferencia entre corridas de una misma mezcla es suerte.

**Sonda de operadores (22 dic, 21:18; los tres robots completos).** Regla escrita a las 19:20.

- *Pregunta 1, ¿hay algo que elegir?* No. Desde g75, el mejor operador elegido con la mitad de las semillas no avanza 1.5 veces lo de la uniforme, con un
  avance positivo y el intervalo sobre 1, en ninguna de las 7 etapas de ninguno de los tres robots (en g1875: Hopper 0.59 contra 0.52 m; Walker2d 0.06
  contra 0.07). Sólo en la población inicial de Hopper ganan los cambios grandes (0.12 contra 0.05 m, ×2.60 [1.44, 7.30]). Es lo que ya advertía el aviso
  de potencia: la sonda no descarta diferencias chicas, y la uniforme misma avanza cerca de 0 en Walker2d entre g750 y g1500.
- *Pregunta 2, ¿cambia con la etapa?* No concluye en ninguno (péndulo y Hopper ×1.05 [−1.4, 4.1] y ×0.54 [−1.7, 1.6]; Walker2d ×−0.85 [−11.4, 8.8]).
  *Pregunta 3, ¿cambia entre robots?* Tampoco.
- *Pregunta 4, ¿el crédito de AP ordena los operadores como el avance?* A medias: correlación de rangos de +0.03 a +0.80 según la etapa y el robot; con los 11
  clásicos en las etapas tardías, +0.08 (péndulo), +0.57 (Hopper) y +0.39 (Walker2d).
- *H3:* aplicar 4 u 8 operadores por hijo avanza menos que aplicar uno. Hopper −0.16 [−0.27, −0.05] y −0.16 [−0.30, −0.02] m por generación; Walker2d
  −0.09 [−0.22, +0.01] y −0.16 [−0.27, −0.08]. Con 2 da igual. Se descarta sin corridas.
- *El operador clásico de pesos* (90 % de los pesos, paso 2) es de los que menos avanzan desde g75 en Hopper (−0.24 [−0.36, −0.11]) y en Walker2d (−0.22
  [−0.31, −0.12]); con paso 1 pasa lo mismo en Walker2d (−0.22) y con 0.5 y 0.25 queda igual que la uniforme. Ojo: eso no dice que sobre. Ver abajo.
- *Control del paso, descartado sin correrlo.* El paso con que 20 de cada 100 hijos superan a su padre cambia menos de 2 veces entre g75 y g1875 en los dos
  robots: Hopper de 1.1 a 1.4 (×1.3) y Walker2d de 0.9 a 1.7 (×1.9, cerca del límite y sin tendencia). Es la regla escrita a las 20:30. Péndulo, ×2.0.

**Literatura de neuroevolución y bibliotecas de NEAT (22 dic, 21:18; evidencia: `config/res_lit-neuro.json`).** No aparece ninguna opción estándar con la que
sea probable que un AOS le gane a una buena mezcla fija en estos dos robots. Lo que sirve:

- *Por qué el AOS sin estado (AP) pierde en Walker2d, la mejor pista hasta ahora.* El cambio grande de pesos daña casi siempre, y por eso AP lo lleva
  de 9 % al mínimo (2 % de los sorteos) antes de g150 y ahí se queda. Pero recortarlo a 3 % con una mezcla fija, desde el inicio, cuesta 3.3 m (9.5 contra 12.8, ×0.74 [0.59, 0.91], 20 semillas de xi;
  comprobado aquí en `results/examenes_xi.csv`), y hacerlo desde la mitad no cuesta nada (×0.96 [0.88, 1.05]). Es una de seis variantes miradas.
- *Esa pista no lo explica todo.* En las curvas viejas de Walker2d, AP parte atrás de la uniforme (−0.4 m en mullo y −1.1 en xi en g375), en mullo la alcanza
  hacia g2600, pero en xi la distancia sigue creciendo hasta el final (−1.0 m en g1875, −3.4 en g7500). 10 pares por máquina.
- *Un arreglo publicado:* repartir parejo el primer quinto de la corrida y recién después adaptar (SNAP-NEAT, Kohl 2009). Serviría para que AP deje de
  perder en Walker2d, no para que gane. Se lee gratis en H6 (regla abajo).
- *La uniforme empata en casi todas partes.* Otros grupos informan lo mismo en robots: repartir parejo queda «muy cerca» del método que elige.

## Reglas escritas antes de leer

### ¿Hay alguna mezcla que sirva en los tres robots? 22 dic 2026, 23:22 (con 2 corridas del filtro terminadas y ninguna leída)

Motivo: en cada robot por separado siempre hay una mezcla fija tan buena como un AOS. Lo que todavía puede hacer un AOS y no una mezcla fija es servir en todos los robots sin volver a afinar. Las
mismas 100 mezclas corren en los tres, así que se puede contar, sin correr nada más (`analysis/azar100_comun.py`; media corrida, semillas 801–802).

1. *¿Cuántas llegan al 80 % de la mejor referencia en los tres robots a la vez?* La referencia de cada robot es la mejor entre la uniforme y la de Optuna, con 40 semillas. El número sale descontando el
   ruido de las semillas; contar las medias corregidas se queda corto cuando los robots se parecen (9 en vez de 12, simulado), y ese error favorecería a la tesis. «Casi ninguna sirve» si el tope del
   intervalo de 95 % es 10 de 100 o menos; «muchas sirven» si el piso es 25 o más; entre medio se escribe el número.
2. *¿Cuánto rinde la mejor mezcla común que se puede encontrar así?* Las 5 de mejor «peor robot» según una semilla, medidas con la otra, en los dos sentidos. Es la rival de un AOS de una sola configuración:
   gasta 300 medias corridas. Con corridas viejas, la mejor de diez mezclas fijas llega a 0.81 de Optuna en su peor robot; el AOS con estado (un crítico por robot), a 0.95; el AOS sin estado, a 0.79.
3. *¿Lo que conviene en un robot conviene en otro?* Correlación de rangos entre robots, tal cual y descontado el ruido.

Predicción: 4 de 100 sirven en los tres [1, 9]; la mejor común, 0.75; parecido entre Hopper y Walker2d +0.4 y entre el péndulo y Walker2d cerca de 0. Si salen muchas, el mensaje «ninguna mezcla fija sirve en
todos» se retira de la tesis.

### El AOS sin estado parte lento en Hopper (22 dic 2026, 23:22; corridas viejas, no es una regla)

Curvas de las corridas de la fase 1 en mullo (partida uniforme; nivel del mejor hasta el momento, 20 episodios reservados; uniforme n 20, AP n 10):

| generación | 375 | 750 | 1875 | 3750 | 7500 |
|---|---|---|---|---|---|
| Hopper: uniforme / AP (m) | 5.5 / 3.9 | 8.2 / 5.5 | 10.9 / 8.7 | 12.8 / 10.1 | 13.0 / 10.4 |
| Walker2d: uniforme / AP (m) | 3.2 / 2.8 | 4.8 / 4.8 | 7.9 / 7.3 | 9.6 / 9.6 | 12.7 / 11.4 |
| Doble péndulo: uniforme / AP (s) | 7.9 / 6.6 | 11.0 / 21.2 | 14.0 / 31.4 | 14.1 / 38.2 | 14.9 / 38.5 |

En Hopper la distancia se abre al principio y después se mantiene; en Walker2d aparece al final (en xi, desde el principio). El promedio de lo que AP reparte es casi parejo, salvo `perturb_w` (3 a 7 % en vez de 9) y,
en el péndulo, `del_node` (14 a 17 %): dentro de cada corrida va por ráfagas, un operador a la vez con 80 % de los hijos. Es una razón más para mirar la rama «sana» de H6 (AP desde g1875).

### Piloto: un AOS con estado que mira sólo el tamaño de la red. 23 dic 2026, 00:14 (con 0 corridas del piloto; sin leer nada del filtro)

*De dónde sale.* Se juntaron todas las mezclas fijas viejas con 3 o más corridas (43 en el péndulo, 38 en Hopper y 38 en Walker2d; nivel a media corrida). Una cosa se repite en los tres robots: importa cuántas
neuronas se agregan por cada una que se borra.

| agregar / borrar neurona | Doble péndulo | Hopper | Walker2d | neuronas ocultas a media corrida |
|---|---|---|---|---|
| entre 0.45 y 0.75 | 31.8 s | 11.3 m | 9.1 m | 0 a 2 |
| entre 1.2 y 1.6 | 21.1 s | 10.3 m | 9.6 m | 23 a 99 |
| más de 4 | 11.8 s | 4.7 m | 5.2 m | 220 a 510 |

Con la uniforme se agrega lo mismo que se borra. En Hopper y Walker2d la red se queda en su tamaño, pero en el péndulo se infla (18 veces las neuronas iniciales) y rinde 14 s de 50. Los métodos que ahí rinden 32 a 37 s
(AP, la variante MW y el AOS con estado) terminan todos con 1.0 a 1.1 veces las neuronas iniciales. De las 100 mezclas sorteadas, 25 agregan más de 3 neuronas por cada una que borran y 24 borran más de 3 conexiones
por cada una que agregan.

*La idea, en una frase.* Un termostato: si la red creció, se inclina hacia borrar; si se quedó sin conexiones, hacia agregar; si está en su tamaño, no toca nada. Es la búsqueda por fases de Green (2004, la trae
SharpNEAT) hecha con las probabilidades de los operadores. No pide corridas previas ni ajuste por robot.

*Regla del método* (`data/politica/tamano.txt`, se corre con `--policy`, sin cambiar el programa). Cada 75 generaciones se compara el tamaño medio de la población con el del inicio. Más de 5 % de neuronas nuevas:
agregar neurona a la mitad y borrar neurona al doble. Menos de 2/3 de las conexiones: agregar conexión al doble y borrar a la mitad; más de 3/2, al revés. El resto de la mezcla no se toca. Con `--op-mask`, para que no se
pida borrar neuronas cuando no hay.

*Gemela sin estado («equilibrada»):* la misma mezcla corregida una sola vez, al partir: del total que la mezcla da a agregar y borrar neurona, un tercio agrega y dos tercios borran; las conexiones, mitad y mitad. Si
rinde igual, no hace falta mirar nada y así se escribe.

*Piloto* (`data/ciclo/PILa_idp.txt` y `PILb.txt`; semillas 1361–1370, media corrida, en mullo): desde la uniforme y desde las aleatorias 1, 3 y 4 en el péndulo; desde la uniforme y las aleatorias 1 y 3 en Hopper y
Walker2d. 200 medias corridas. Se compara con los niveles viejos en g3750 de esas mismas partidas. Es exploratorio, no confirma nada:

- *Sigue* si, en al menos dos robots, desde las mezclas malas sube el nivel 20 % o más sobre la mezcla fija, y desde la uniforme no pierde más de 10 % en Hopper ni Walker2d y en el péndulo sube 50 % o más.
- *Se queda la gemela* si las dos rinden igual (diferencia menor de 10 % en los tres robots).
- Si sigue, la prueba de verdad son las 100 mezclas del profesor con y sin el método (sección 36 de la metodología, por escribir) y un brazo más en las 10 peores.

*Dos límites del piloto, anotados sin leerlo (23 dic, 00:23).* (1) La gemela corre sin `--op-mask` y el termostato con él: parte de la diferencia puede venir de ahí; en la sección 36 los dos lo llevan. (2) El termostato cuenta
todas las conexiones, también las apagadas, así que no ve a una mezcla que las apaga. `toggle` las prende y las apaga con la misma probabilidad y no puede bajar de la mitad encendida, pero en las corridas viejas las mezclas
con más `toggle` rinden menos en los tres robots (correlación de rangos −0.19, −0.24 y −0.36). *Revisado (00:24):* en los campeones finales de 42 mezclas fijas viejas las
conexiones encendidas son entre 80 y 100 % en 41, así que lo que no se ve es poco y el termostato queda como está.

*Predicción.* Péndulo: de 14 a 28 s desde la uniforme, y de 3 a 6 s a unos 20 a 25 desde las aleatorias 1 y 4. Hopper y Walker2d: cerca de la uniforme desde las tres partidas. Gemela: parecida desde la uniforme y peor
desde la aleatoria 1.

*Tercer brazo, agregado el 23 dic, 01:21 (0 de sus 100 corridas terminadas).* **`tabla`**: la misma idea, sin memoria (`data/politica/mano/`, `analysis/tabla_politica.py`, `data/ciclo/PILc_idp.txt` y `PILc.txt`, mismas semillas y partidas). Según la red
de ese momento decide cuánto se agrega por cada cosa que se borra: neuronas en su tamaño, 1 por 1; crecidas, 1 por 3; conexiones pocas, 3 por 1; normales, 1 por 1; muchas, 1 por 3.

- *Por qué.* Revisando el mecanismo del termostato en cuatro corridas (semilla 1361, una por partida) se vio que sus correcciones se acumulan: desde la aleatoria 3, borrar neurona se queda en 57 % de la mezcla toda la corrida y la red, clavada sin
  neuronas ocultas. Al imprimir esas cuatro corridas también salió el nivel que llevaban (7452, 6472, 4946 y 2451 puntos desde la uniforme, la 1, la 3 y la 4). No es el examen, y la regla de arriba ya estaba escrita y no cambia.
- *Cómo se elige.* Cada brazo se mide como fracción de la mejor referencia, y manda su peor robot. Si `tabla` queda a menos de 0.05 del mejor, se queda `tabla`: no tiene memoria, se explica en una frase y es la misma clase de tabla que se aprende en la
  sección 37. Si la gemela sin estado queda a menos de 0.05 del mejor en los tres robots, se escribe que para prevenir no hace falta mirar el estado.
- *Predicción.* Las dos con estado parecidas en el péndulo (25 a 30 s desde las malas); la tabla algo mejor que el termostato en Hopper y Walker2d.

*Cuarto brazo, agregado el 23 dic, 01:28 (0 de sus 100 corridas).* **`rescate`**: la tabla de rescate («Un rescate necesita saber parar», más abajo) puesta desde el inicio, con la mezcla propia de cada partida (`data/ciclo/PILd_idp.txt` y `PILd.txt`). Si queda a menos de 0.05 de `tabla` en su peor robot, se
prefiere `rescate`, porque entonces una sola tabla sirve para prevenir y para rescatar.

### ¿Las mezclas malas son las que sacan a la red de su tamaño? 23 dic 2026, 00:16 (filtro corriendo, ningún examen leído; el tamaño de las redes de las corridas que iban sí se había mirado)

En las corridas viejas, las mezclas cuya red conserva su tamaño rinden 31.0 s, 11.1 m y 9.1 m a media corrida; las demás, 11.7 s, 8.0 m y 7.2 m. De las 8 peores de cada robot, todas terminan con la red fuera de su
tamaño. Las 100 mezclas permiten comprobarlo con mezclas sorteadas (`analysis/azar100_tamano.py`; semillas 801–802).

- *Fuera de su tamaño:* más de 1.5 veces las neuronas iniciales, menos de la mitad de las conexiones o más del doble, al terminar la media corrida.
- *Predicción 1:* de las 10 peores de cada robot, 8 o más terminan fuera de su tamaño.
- *Predicción 2:* las que lo conservan rinden al menos 2 veces más en el péndulo, 1.25 en Hopper y 1.15 en Walker2d (se informa el intervalo remuestreando mezclas).
- *Predicción 3, sin correr nada:* mientras más neuronas agrega la mezcla por cada una que borra, peor el examen, en los tres robots (correlación de rangos bajo 0).
- *Predicción 4, el aviso es temprano* (agregada a las 00:27, sin leer nada del filtro). En 1020 corridas viejas con mezcla fija, mirar el tamaño de la red en la generación 750 (10 % de la corrida) ya separa: de las que están
  en su tamaño terminan mal 5, 9 y 9 de cada 100 (péndulo, Hopper, Walker2d); de las que no, 58, 28 y 30. Y en la generación 375 el tamaño avisa tanto como el nivel que lleva la corrida (0.79, 0.76 y 0.74 de acierto, contra 0.69,
  0.75 y 0.72; 0.5 es adivinar). Con las mezclas sorteadas se cumple si las que están fuera de su tamaño en g750 terminan mal 3 veces más en el péndulo y 2 veces más en los otros dos, con el intervalo de la diferencia sobre 0.
  Tamaño: los umbrales del termostato. Mala: examen bajo la mitad de la mejor referencia.
- *Para qué sirve:* si se cumplen 1 y 2, queda dicho en una frase qué hace mala a una mezcla, y por qué mirar el tamaño de la red (el estado) permite arreglarla sin conocerla.
- *Qué no dice:* que el tamaño sea la causa. Eso lo prueba el piloto de arriba, que cambia el tamaño y mide el examen.

### ¿Se puede saber qué mezclas son malas sin correr el robot? 23 dic 2026, 04:04 (filtro corriendo, ningún examen leído; las 25 y las 10 peores del péndulo todavía no se eligen)

**La idea.** Si lo que hace mala a una mezcla es lo que le hace a la red, y a la red le pasa casi lo mismo con robot que sin él, entonces se puede decir de antemano cuáles van a salir malas. El procedimiento completo no usa ninguna corrida del filtro: (1) cada mezcla corre en un NEAT donde el puntaje es un número al azar
(3750 generaciones, tarda segundos); (2) se mide la forma que toma la red; (3) la recta congelada a la 01:03 la convierte en nivel. En las 55 mezclas viejas, esta predicción se correlaciona con el examen real +0.91 (péndulo, 21), +0.82 (Hopper, 17) y +0.75 (Walker2d, 17). Ahí la recta ya había visto esos niveles; aquí no ha visto nada.

**Predicción para el péndulo** (`data/prediccion/azar100_sin_robot_idp_0403.json`, md5 a965a315). *Las 10 peores, de peor a mejor:* m056, m024, m092, m004, m011, m096, m083, m058, m034, m097. *Hasta la 25:* m091, m001, m086, m050, m067, m007, m059, m060, m095, m005, m049, m032, m055, m069, m029. *Las 5 mejores:* m041, m028, m013, m080, m014.
La mitad de las cien debería quedar bajo 0.28 de la referencia (10.3 s; decía 9.5), y una de cada diez sobre 0.88. *Lo que salió:* la mitad quedó bajo 0.48 (17.7 s) y 18 de cien sobre 0.88. O sea, la predicción sirve para ordenar y elegir mezclas, no para anunciar cuántos segundos darán: anuncia 4.4 s de menos en promedio.

**Predicción para Hopper y Walker2d** (04:07; las tres juntas en `data/prediccion/azar100_sin_robot.json`, md5 0bd53ad0; 31 corridas de Hopper listas en xi y ninguna leída).

- *Hopper, las 10 peores:* m016, m055, m049, m069, m047, m025, m056, m048, m072, m035. *Hasta la 25:* m090, m024, m043, m026, m031, m006, m029, m092, m009, m027, m001, m060, m044, m083, m034. *Las 5 mejores:* m030, m002, m052, m046, m081. Nueve de las diez peores son redes infladas entre 16 y 19 veces.
- *Walker2d, las 10 peores:* m055, m016, m049, m069, m047, m048, m056, m092, m025, m090. *Hasta la 25:* m035, m072, m001, m097, m031, m026, m043, m006, m014, m083, m024, m087, m009, m029, m044. *Las 5 mejores:* m094, m030, m046, m081, m002.

Las peores de Hopper y Walker2d son casi las mismas (ocho de diez en común, por la red inflada) y casi ninguna está entre las peores del péndulo (una y dos), donde también cuenta quedarse sin conexiones. O sea, la predicción dice que qué mezcla es mala depende del robot, aunque la red haga lo mismo en los tres.

**Regla** (`analysis/azar100_sin_robot.py leer`). Pasa en un robot si explica más de la mitad de lo que separa a las mezclas sin contar el azar de las semillas (piso del intervalo de 95 %). Se informa también cuántas de las 10 peores oficiales están entre las 10 y las 25 predichas. *Detalle fijado ahora:* 21 de las 100 predicciones del péndulo dan bajo 0; como un
examen no puede ser negativo, para la correlación se cortan en 0 (en las mezclas viejas cortar no cambia nada: +0.905 contra +0.909). El orden de las peores usa el valor sin cortar. La predicción que usa la forma real de la red (`azar100_tamano.py`) queda como estaba, sin cortar.

**Probabilidades.** Que pase: péndulo 0.75, Hopper 0.4, Walker2d 0.3. De las 10 peores oficiales, entre las 25 predichas: 7, 6 y 5.

**Elegir la mezcla sin correr el robot. 23 dic, 06:41** (Hopper y Walker2d sin leer; el péndulo ya leído, así que ahí es exploratorio). La misma predicción sirve al revés: en vez de decir cuáles salen malas, decir cuál usar. En el péndulo, las 10 mezclas mejor puestas promedian 31.8 s, ninguna corrida suya queda bajo 17 s y la primera da 33.1; las cien
promedian 18.4 y Optuna 36.4 (con sus 40 semillas; decía 38.1, que eran dos), con 90 medias corridas gastadas. «Sin correr el robot» quiere decir sin correrlo con esas mezclas: la recta que pasa de forma a nivel se ajustó con 90 medias corridas viejas del mismo robot. El programa sin robot tarda dos minutos en un notebook.

*Regla para Hopper y Walker2d* (misma predicción congelada a las 04:07, `azar100_sin_robot.py leer`). (a) «Sirve para elegir» si el promedio de las 10 mejor puestas supera al de las cien con el intervalo de 95 % sobre 0 (se remuestrean mezclas). (b) «Llega» si queda en 0.90 o más de la mejor referencia a media corrida (Optuna o uniforme, 40 semillas). Probabilidades: (a)
0.85 y 0.8; (b) 0.75 y 0.7. *Qué no se dice:* que sea mejor que Optuna; en el péndulo queda en 0.87.

### ¿La forma de la red explica qué mezclas son malas? 23 dic 2026, 01:03 (filtro corriendo; ningún examen leído)

**Pregunta.** En corridas viejas, la forma de la red predice el nivel de una mezcla casi hasta donde el azar lo permite (arriba, punto 6). ¿Vale para las 100 del profesor?

**Cómo.** Tres rectas ajustadas con las 30 mezclas de Optuna a media corrida y congeladas ahora, en fracción de Optuna. *Neuronas* y *conexiones de más* son cuántas veces se dobló la red respecto del inicio; *conexiones de menos*, cuántas
veces quedó a la mitad; todo promediado en la corrida.

- Péndulo: 0.86 − 0.498 neuronas + 0.289 conexiones de más − 0.250 conexiones de menos
- Hopper: 0.94 − 0.104 − 0.133 − 0.080
- Walker2d: 0.79 − 0.060 − 0.233 − 0.076

Se compara lo que dice la recta con el examen promedio de cada mezcla (semillas 801 y 802). Como dos semillas traen mucho azar, se mide qué parte de la diferencia entre mezclas que *no* es azar explica la recta (correlación al cuadrado
sobre la fiabilidad del promedio). IC remuestreando mezclas. `analysis/azar100_tamano.py leer`.

**Regla.** «La mezcla actúa a través de la forma de la red» en un robot si el piso del intervalo de 95 % queda sobre 50 %. En general, sólo si pasa en los tres.

**Predicciones.** Péndulo 75 %, Hopper 90 % y Walker2d 85 %. Pasa en los tres con probabilidad 0.5: en Walker2d el intervalo será ancho. Y para las tablas sorteadas (sección 37), la recta dice qué respuestas deberían salir: borrar neuronas
cuando la red creció, agregar conexiones cuando quedan pocas, y en la casilla de muchas conexiones no tocar, porque el péndulo pide una cosa y Walker2d la contraria.

### Una red dañada, ¿desperdicia hijos? 23 dic 2026, 01:58 (0 sondas en poblaciones dañadas)

**Pregunta.** Sabemos que perder la forma hace daño, pero no por qué. Idea: en una red fuera de forma muchos cambios caen en partes que no hacen nada, y el hijo se comporta igual que su padre. La búsqueda gasta evaluaciones y no prueba nada.

*Lo que la motivó (gratis, sonda del 22 de diciembre, poblaciones de la uniforme).* De cada 100 hijos, se comportan exactamente igual que el padre: en Walker2d 10, en Hopper 19 a 24, y en el péndulo 9 al partir y 46 en la generación 1875, a medida que la red pasa de 36 a
20 conexiones. Ahí los que superan al padre bajan de 38 a 15.

*Cómo.* La misma sonda en las poblaciones dañadas de H6: las de la aleatoria 1 (red pelada) y la 3 (inflada), generaciones 375, 1125 y 1875, semillas 841–850, tres robots. Los 11 operadores de siempre, 60 hijos por operador, 8 episodios para padre e hijos. 180 sondas, menos
de una hora con 40 hebras. No evoluciona nada. `MEZ="alea1 alea3" scripts_sonda_operadores.sh`; lectura `analysis/sonda_forma.py`.

*Regla.*

1. *Principal:* hijos idénticos al padre en los 8 episodios, red dañada menos uniforme de la misma semilla y generación, promediando los tres robots y los dos daños. «Una red dañada desperdicia hijos» si el intervalo de 95 % queda sobre 0. También por separado, pelada e
   inflada: si una no pasa, la frase se dice sólo de la otra.
2. *A igual nivel, ¿cuesta más mejorar?* Hijos que superan al padre, con una recta que descuenta el nivel de la población (una población mala mejora más fácil). «Cuesta más» si el intervalo queda bajo 0.

*Predicciones.* Pelada: 60, 60 y 50 de cada 100 hijos iguales (péndulo, Hopper, Walker2d). Inflada: 45, 30 y 15. Pasa la pelada con probabilidad 0.85 y la inflada con 0.5. Si la inflada no pasa, la explicación que queda es otra: el operador que mueve el 90 % de los pesos
rompe más mientras más conexiones hay (se informa cuánto conserva el hijo).

*Para qué sirve.* Es el eslabón que falta en la explicación: la mezcla cambia la forma, la forma decide cuántos hijos prueban algo de verdad, y eso decide a dónde llega la corrida.

**Resultado (leído el 23 dic, 03:58; 180 de 180 sondas, 0 fallos): la red inflada desperdicia hijos; la pelada no, pero le cuesta más mejorar.** De cada 100 hijos, promedio de las generaciones 375, 1125 y 1875:

| | iguales al padre: uniforme | pelada | inflada | superan al padre: uniforme | pelada | inflada |
|---|---|---|---|---|---|---|
| Doble péndulo | 34 | 43 | 55 | 19 | 13 | 18 |
| Hopper | 21 | 20 | 39 | 31 | 19 | 24 |
| Walker2d | 10 | 10 | 23 | 36 | 32 | 34 |

1. *Principal, pareado por semilla:* red dañada menos uniforme, +10 hijos desperdiciados de cada 100 [+8, +12]: pasa. Por separado, la inflada +17 [+15, +20] (péndulo +21, Hopper +18, Walker2d +12, los tres con su intervalo sobre 0) y la pelada +3 [0, +6], que no pasa. La frase se dice sólo de la inflada.
2. *A igual nivel de la población,* la red dañada tiene 5 hijos menos de cada 100 que superan a su padre [3, 6]. Aquí manda la pelada: −10 [−13, −7] en el péndulo y −9 [−13, −6] en Hopper; en Walker2d −2 [−4, 0].

*Lectura.* Son dos daños distintos. En una red inflada los cambios caen en partes que no hacen nada y la búsqueda gasta evaluaciones sin probar nada nuevo. En una red pelada los hijos sí se comportan distinto, pero casi ninguno mejora: queda poco con qué trabajar. Las predicciones acertaron en la dirección de la
inflada (dije 45, 30 y 15; salió 55, 39 y 23) y fallaron en la pelada (dije 60, 60 y 50; salió 43, 20 y 10).

*Lo que no calza y hay que seguir:* en Walker2d la red pelada de estas poblaciones (0.4 veces las conexiones) va **mejor** que la uniforme a esa altura, 7.2 contra 5.4 m. Es otra señal de que ahí conviene una red con menos conexiones que la inicial (puntos 16 y 20 de arriba).

### ¿Qué tienen en común las mezclas malas? 22 dic 2026, 21:18 (con 0 corridas del filtro terminadas)

En las 100 mezclas la parte de cada operador se sorteó, así que su relación con el examen se puede leer como efecto y no como coincidencia.

- *Medida:* correlación de rangos entre la parte de cada operador y el examen medio de la vuelta 1 (2 semillas), por robot; intervalo remuestreando mezclas
  (`analysis/azar100_operadores.py`).
- *Tres predicciones.* Cada una se cumple si el intervalo de 95 % queda entero del lado previsto: (1) más `perturb_w`, mejor, en Walker2d (recortarlo desde el
  inicio costó 3.3 m; en las 30 trials de Optuna, +0.63); (2) más `flip_polarity`, mejor, en Hopper (Optuna, +0.49); (3) más `add_node`, peor, en los dos.
- *El resto* (18 pares de operador y robot) se informa con intervalo de 99.7 % y no decide nada.
- *Cuánto ve la regla* (`--simular`, con la dispersión ya medida): si un operador explica 15 % de las diferencias entre mezclas, la predicción se cumple en 76 de
  cada 100 ensayos en Hopper y 61 en Walker2d; si explica 30 %, en 96 y 81; si no explica nada, en 3.
- *Para qué sirve:* si (1) se cumple, queda dicho con mezclas sorteadas por qué el AOS sin estado (AP) pierde en Walker2d: le quita los hijos al operador que más
  conviene ahí. Si sale al revés, esa explicación se retira.

### ¿Cambia al principio de la corrida lo que conviene? (H8), 22 dic 2026, 22:00 (con 0 corridas del filtro terminadas)

Motivo: es el único hueco que queda de las ramas de la fase 2, que partieron en g1875. Antes de esa etapa no se ha mirado. En 17 mezclas fijas viejas de Hopper, las
que llevan más `perturb_w` van adelante en g375 (+0.74) y atrás al final (−0.60). Si conviene una mezcla para partir y otra para seguir, ahí tendría algo que ganar
un AOS.

No se corre nada: las 100 mezclas ya guardan su nivel cada 375 generaciones (`analysis/azar100_etapas.py`; semillas 801–802).

1. *¿Cuánto se podría ganar?* Una cota generosa: cuánto llevaría la mejor de 100 mezclas para esa etapa sobre la mejor de 100 para el final, sin contar el ruido,
   por la parte de esa ventaja que llega a g3750, en porcentaje de la uniforme. Se mira en dos ventanas, g375–g750 y g1125–g1500. En un robot queda **cerrado** si en
   las dos el tope del intervalo de 95 % es menor que 10 %.
2. *¿Qué operador cambia?* La relación entre la parte de cada operador y el nivel, al principio menos al final. Predicción: en Hopper `perturb_w` sirve más al principio
   (intervalo de 95 % sobre 0). Los otros 21 pares van con 99.8 %.
3. *Qué se hace.* Sólo si 1 no cierra y 2 marca algún operador se corre un calendario de dos mezclas contra la mejor mezcla fija (no contra la uniforme: ganarle a la
   uniforme diría que la otra mezcla es mejor, no que convenga cambiar). Si no cierra y ningún operador cambia, no hay calendario que probar y se informa la cota.
4. *Cuánto ve* (`--simular`). Si no hay nada que ganar, cierra en 35 de cada 100 ensayos en Hopper y en 18 en Walker2d; si se puede ganar 12 % o más, no cierra nunca. Un
   operador cuya relación pasa de +0.5 a −0.3 se ve en 9 de 10 ensayos; de +0.3 a −0.3, en 6 de 10. Es decir: puede descartar pocas veces, pero no descarta mal.

### ¿Con cuántas corridas previas aprende el AOS con estado? 22 dic 2026, 22:00 (con 0 corridas del filtro terminadas)

Motivo: la objeción del autor. El crítico usó más de 500 corridas previas por robot y Optuna 45. ¿Hacían falta todas?

El mismo modelo se entrenó en mullo con 25, 50, 100, 200 y todas las corridas viejas (10 sorteos de cada tamaño), y cada versión dejó escrito qué nivel espera de las 100
mezclas (`neat-snn/logs/diseno_aos_estado_22dic/costo_critico/prediccion_costo.csv`, md5 159a1fde…, calculado a las 21:48). Lectura: `analysis/azar100_critico.py`, el mismo
programa que lee la regla de las 20:59.

- Se lee sólo en los robots donde el crítico completo «sabe» (regla de las 20:59).
- *Le bastan N corridas* si desde N en adelante su correlación con el examen es 90 % o más de la que logra con todas. Si N es 50 o menos, cuesta lo mismo que Optuna; si no, se
  escribe cuántas pide.
- Al lado va cuánto rinden de verdad las 10 mezclas que preferiría con N corridas, contra la uniforme.
- Lo que ya se ve sin exámenes: con 50 corridas ordena las 100 mezclas parecido a como las ordena con todas sólo a medias en Hopper y en el péndulo (correlación 0.51 y 0.52), y
  casi nada en Walker2d (0.22).

### ¿Aprende el AOS con estado con lo mismo que gasta Optuna? 22 dic 2026, 22:20 (con 0 corridas del filtro terminadas)

Motivo: el crítico iguala a Optuna en los tres robots, pero le costó más de diez veces más. Si aprende con el mismo gasto, la objeción se cae; si no, queda dicho cuánto cuesta.
Las 100 mezclas son justo los datos que harían falta: mezclas sorteadas, a media corrida. Optuna gastó por robot 90 medias corridas (30 trials de 3 semillas).

*Primero, sin correr nada* (`analysis/azar100_barato.py medir`, en mullo; semillas 801–802):

- El mismo crítico de 4 variables se entrena con 80 mezclas, una semilla de cada una, y prevé el nivel de las 20 que no vio; se repite hasta pasar por todas. **Aprende** si la
  correlación de rangos con el examen es 0.3 o más con el intervalo de 95 % sobre 0; **no aprende** si el tope queda bajo 0.3. Es la misma regla de las 20:59, con el crítico de siempre al lado.
- Con los mismos datos se comparan otras tres formas de aprender: la misma sin árboles (lineal), una **tabla de Q-learning** (6 estados por 8 mezclas tipo) y un modelo que sólo mira la mezcla,
  sin estado. Se informan. Si el que no mira el estado ordena igual o mejor que el crítico, se escribe que para saber qué mezcla es mala el estado no hace falta.

*Después, sólo en el robot donde aprenda:* se entrena con las 90 mezclas que no son las 10 peores, semilla 801 (el gasto exacto de Optuna), y entra como un brazo más en las 10 peores, con las
semillas de los otros brazos (5 por mezcla; 10 más sólo si no concluye). «Le basta el gasto de Optuna» si barato / crítico de siempre tiene el intervalo de 95 % entero sobre 0.90; «necesita más» si
queda entero bajo 1. Decide sólo hasta el 30 % de la corrida, porque después no tiene datos.

Ensayo con las 30 mezclas del Optuna viejo (24 medias corridas de entrenamiento; no cuenta): crítico +0.15 y +0.26 (Hopper y Walker2d), lineal +0.28 y +0.19, tabla +0.06 y +0.11, sólo la mezcla
+0.36 y +0.36. Predicción para las 100: crítico entre 0.3 y 0.45, tabla bajo 0.2, y el que sólo mira la mezcla igual o mejor que el crítico. El programa lee bien un crítico entrenado así (diferencia 0 con
el modelo original en 6 decisiones).

### ¿AP deja de perder si parte después del primer cuarto? 22 dic 2026, 21:18 (con 0 ramas de H6 terminadas)

Las ramas «sanas» de H6 ya son eso: la uniforme hasta g1875 y, desde ahí, AP o seguir con la uniforme (semillas 841–850, Hopper y Walker2d, hasta g3750).

- *Se informa* AP / uniforme en Walker2d con su intervalo. Con 10 pares y un cuarto de corrida **no decide**: sólo dice si vale la pena probarlo a corrida entera.
- *Vale la pena* si en Walker2d queda en 0.95 o más y en Hopper no baja de 0.90. Si en Walker2d queda en 0.85 o menos, el daño de AP no es del inicio y la
  idea se descarta.
- *Indicio a favor, de las ramas viejas (22 dic, 22:14):* en Walker2d, pasar en g1875 de la uniforme a la mezcla final de la variante MW, fija, no cuesta nada (11.8 contra 12.1 m, ×0.98 [0.87,
  1.11], 10 pares), y usarla desde el inicio sí. *Para qué importa:* AP es el único de los dos AOS que no pide corridas previas, y su peor robot es Walker2d (0.79 a 0.81 de Optuna). Si
  deja de perder ahí, sería un método sin gasto previo que sirve en los tres robots. Si pasa la regla de arriba, se corre entero en los tres (parejo hasta g1500, un quinto de la corrida como en
  SNAP-NEAT, y después AP), con semillas nuevas. No cuenta entre las cuatro pruebas de la regla 5: no busca ganarle a la uniforme, sino no perder.

### ¿Sabe el AOS con estado qué mezclas son malas? 22 dic 2026, 20:59 (con 0 corridas del filtro terminadas)

El crítico predice el avance a partir del estado y de la mezcla. Con eso se calculó, sin correr nada, a qué nivel llevaría cada una de las 100 mezclas a
media corrida (`neat-snn/logs/diseno_aos_estado_22dic/prediccion_azar100/prediccion.csv`; el evaluador da lo mismo que el programa en 1890 decisiones ya
registradas). Es una prueba limpia: ninguna de las 100 estaba en sus datos.

- *Medida:* correlación de rangos entre lo previsto y el examen medio de las dos semillas de la vuelta 1. Con dos semillas el ruido no deja pasar de 0.7.
- *Regla:* «sabe» si es 0.3 o más con el intervalo de 95 % sobre 0; «no sabe» si el tope del intervalo queda bajo 0.3; entre medio no concluye.
- *Además se informan:* cuántas de las 25 peores previstas están entre las 25 peores medidas (por azar serían 6) y cuántas mezclas quedan bajo la
  uniforme. El crítico espera 87 de 100 en Hopper y 85 en Walker2d: la uniforme sería de las mejores 15 y repartir al azar casi siempre saldría peor.
- *Comparación barata:* el desequilibrio entre agregar y borrar, sin modelo. En las mezclas viejas ordena peor (0.29 y 0.50, contra 0.79 y 0.75 del
  crítico, que además se entrenó con ellas).
- *Para qué sirve:* si no sabe distinguirlas, su rescate no viene de reconocer la mezcla mala sino de llevar siempre a la misma mezcla buena.
- *En el péndulo* sólo vale el orden: a las dos mezclas desastrosas de noviembre (3 y 5 s) les da 21 y 19 s.

### Sonda de operadores (H0, H1, H3), 22 dic 2026, 19:20

Qué se hace: 10 corridas con la uniforme (semillas 841–850) guardan su población cada 25 generaciones. En nueve etapas (g0, 25, 75, 150,
375, 750, 1125, 1500 y 1875) y en los tres robots, cada uno de los 38 operadores del menú (`neat-snn/data/sonda/menu_sonda.txt`: los 11
clásicos y variantes de tamaño de paso, de cantidad y de varios operadores por hijo) se aplica a los mismos 60 padres, sorteados como en
la reproducción real. Padres e hijos se evalúan en los mismos 8 episodios nuevos. Lanzadores: `scripts_sonda_poblaciones.sh` y
`scripts_sonda_operadores.sh`; lectura: `analysis/sonda_operadores.py`.

Medida principal, el **avance por generación** de un operador: se toman 10 hijos suyos más el mejor padre, se elige al de mejor promedio en
4 episodios (como hace la evolución) y se mide cuánto mejor es que el mejor padre en los otros 4 episodios. Así no cuenta la suerte.
Se compara con el avance de una generación mezclada (los 11 clásicos a 1/11). Unidades: metros o segundos.

1. *¿Hay algo que elegir?* Sí, si el mejor operador, elegido con la mitad de las semillas y medido en la otra mitad, avanza al menos 1.5
   veces lo que avanza la mezcla uniforme clásica en Hopper y en Walker2d, en la mayoría de las etapas desde g75.
2. *¿Cambia con la etapa?* Sí, si en las etapas tardías (g1125 en adelante) el mejor operador tardío avanza al menos 1.25 veces lo que
   avanza el mejor operador temprano (g25–150), con el intervalo entero sobre 1.
3. *¿Cambia entre robots?* La misma comparación, con el mejor operador de otro robot.

4. *¿Lo ve el AOS?* (secundaria) Correlación de rangos, entre operadores, del avance con el crédito que usa AP (el lugar del hijo según su
   mejora sobre el padre). Si es baja, falta una señal mejor y no sólo un mejor portafolio.

Qué se hace con cada resultado: si 1 y 2 se cumplen, un AOS tiene un papel y se prueba un portafolio con varios pasos (uniforme, mejor
fija y AOS). Si sólo se cumple 1, alcanza con un portafolio o una mezcla mejor y el AOS a lo más ahorra el afinado. Si 1 no se cumple, se
descartan H1, H3 y H4. Límite conocido: esto mide el efecto inmediato, y el efecto a largo plazo de agregar neuronas es distinto; por eso
la sonda sólo filtra ideas y la decisión se toma con corridas enteras.

**Aviso de potencia, 22 dic 19:34, con sólo las etapas g0 y g25 leídas.** La medida principal no alcanza a ver el avance normal: una corrida
va de 1 a 12 m en 7500 generaciones, unos 0.0015 m por generación, y el error típico por operador y etapa es de 0.006 m en Hopper (0.03 en
Walker2d). El progreso viene de mejoras raras que 60 hijos por operador no muestran. Por eso la sonda queda como descripción de cuánto daña y
cuántas veces mejora cada operador, y **H1 se decide con corridas directas** (abajo). Las preguntas 1 a 3 se informan igual, tal como quedaron
escritas, aunque lo esperable es que no concluyan.

### Cambios a H1, H2 y H4, 22 dic 2026, 20:30 (ninguna había partido)

La revisión de literatura y de corridas viejas (`neat-snn/logs/diseno_aos_estado_22dic/config/res_lit-condiciones.json`) mostró dos errores de
diseño en las reglas de más abajo. Donde se contradigan, vale esta sección.

- **El horizonte era muy corto.** Con 14 mezclas fijas ya corridas, el orden que tienen en g1875 predice mal el final en Hopper (correlación de
  rangos 0.26) y el que tienen en g3750 lo predice bien (0.91); en Walker2d, 0.64 y 0.89. La mezcla que va primera en Hopper en g375 termina
  13.ª de 14. Las tres pruebas se leen ahora en **g3750**, igual que el filtro de las 100 mezclas.
- **H1 no probaba el control del paso.** El crédito de AP (el lugar del hijo) prefiere siempre el cambio más chico: en una simulación con los datos
  de la sonda deja los pasos grandes en el mínimo y da 80 a 88 % de los hijos a un solo cambio chico. Entra el mismo AP con crédito por valor
  extremo, que premia el mejor salto y no el promedio.

Además: semillas nuevas 901–910 (las 841–850 son las de la sonda, de donde salieron las ideas); sólo Hopper y Walker2d (en el péndulo el AOS sin
estado ya ayuda y la pregunta es por los robots); un control común a las tres, la uniforme clásica hasta g3750, que va con H4; en H1 entra la
uniforme con paso 1 y salen la prueba A/A y el paso 0.25. Orden en la cola: H4, H2, H1.

Reglas, con esos cambios:

- **Medida principal:** el examen de siempre (el mejor campeón histórico, 100 episodios nuevos). Secundaria: el examen del campeón elegido con 30
  episodios nuevos entre los 10 mejores de la última población y el histórico. En corridas viejas esa elección sube Hopper de 12.9 a 14.2 m y baja
  el desvío entre semillas de 2.8 a 1.9 con la uniforme, pero no lo baja con AP ni cambia Walker2d: por eso no pasa a ser la principal.
- **H1.** *¿El paso clásico estaba mal elegido?* La uniforme con paso 1 o 0.5 contra el control. *¿Sirve un AOS cuando hay varios pasos?* AP, con
  cualquiera de los dos créditos, contra la uniforme de cuatro pasos, con el intervalo entero sobre 1, y además no debe quedar bajo la uniforme
  de un solo paso ni bajo el control.
- **H2.** Las mismas tres preguntas de su sección, leídas en g3750 y sólo en Hopper y Walker2d.
- **H4.** Las mismas dos preguntas de su sección. Si pasa, en la confirmación entra otro rival: la uniforme de los operadores que AP terminó usando
  más. Si AP no le gana, lo útil fue elegir el portafolio antes y no adaptarse durante la corrida.
- Son varias comparaciones a la vez: lo que pase aquí es sólo un candidato, y cuenta si se repite a corrida entera con las semillas 911–930.
- **Control del paso, sin corridas nuevas.** Con la sonda se calcula, en cada etapa, el paso con el que 20 de cada 100 hijos superan a su padre
  (`analysis/paso_quinto.py`). Hasta ahora casi no baja: Hopper 1.3, 1.4 y 1.1 en g75, g150 y g375; Walker2d 1.4, 1.6 y 2.5. Si entre g75 y
  g1875 cambia menos de 2 veces en los dos robots, un control automático del paso no tiene qué controlar y se descarta sin correrlo. Si cambia
  4 veces o más en alguno, se programa. Entre medio, se informa y no se programa.

Predicción, escrita antes: la revisión estima en 0.07 la probabilidad de que H1 o H4 hagan que un AOS supere en 10 % a la uniforme de siempre, y
en 0.75 la de que ninguna configuración lo logre en estos dos robots.

### Tamaños de paso en los pesos (H1), 22 dic 2026, 19:40 (retirada a las 22:00 sin partir)

Motivo, de la sonda en g25: mover el 90 % de los pesos con desviación 2 (el operador clásico) baja el fitness del hijo 40 % en Hopper y 47 % en
Walker2d y mejora al padre en 2 y 12 de cada 100 hijos; con desviación 0.25 lo cambia 1 a 2 % y mejora en 29 y 42 de cada 100. El portafolio
clásico no tiene nada entre «un peso» y ese salto.

Qué se hace (`data/ciclo/H1_pasos.txt`, portafolios en `data/portafolios/`): hasta g1875, semillas 841–850, tres robots, mullo. Brazos: los 11
operadores con el paso de siempre (prueba A/A contra el control ya corrido), con desviación 0.5 y con 0.25; un portafolio de 14 operadores con
cuatro pasos (2, 1, 0.5 y 0.25), con la uniforme, con una mezcla fija cargada a los pesos y con AP corregido.

1. *¿El paso clásico estaba mal elegido?* Sí, si la uniforme con desviación 0.5 o 0.25 supera al control con el intervalo entero sobre 1 en
   Hopper o en Walker2d, sin quedar bajo el control en el otro. Eso no es un resultado del AOS: es un portafolio mejor, y obligaría a decir
   que las conclusiones de la tesis valen para el portafolio clásico.
2. *¿Sirve un AOS cuando hay varios pasos?* Sí, si AP / uniforme, con el portafolio de cuatro pasos, queda entero sobre 1 en Hopper o en
   Walker2d, y además AP no queda bajo la mejor uniforme de un solo paso.
3. *¿Hay algo que elegir?* La mezcla cargada a los pesos contra la uniforme de cuatro pasos, con el intervalo sin incluir 1 en cualquier sentido.

Si 1 o 2 se cumplen, se repite a corrida entera con 20 semillas nuevas, junto al control. La prueba A/A dice cuánto se mueve una razón sin
que haya diferencia: ninguna razón de ese tamaño se toma como hallazgo.

### AOS sin estado (AP) con el defecto corregido (H5), 22 dic 2026, 19:30

Qué se hace: AP igual al de la fase 1 más `--op-mask`: un operador que nadie pudo recibir en la generación anterior no se persigue ni se
sortea. Diez semillas (701–710), tres robots, corrida entera, en mullo, pareado con las corridas que ya existen allí de AP sin corregir y
de la uniforme (`F1P20`). Archivo: `neat-snn/data/ciclo/H5_mascara.txt`.

1. *¿La corrección funciona?* Los hijos sin operador deben bajar de 16–38 % a menos de 2 % en los tres robots (sin contar las copias de la
   élite). Si no, hay un error de programa y la prueba no se lee.
2. *¿Se adopta?* Sí, salvo que en algún robot AP corregido / AP sin corregir quede con el intervalo entero bajo 1. Es la corrección de un
   defecto, así que la carga de la prueba está en mostrar que daña. El AP adoptado es el rival del AOS con estado en la sección 35.
3. *¿Cambia lo dicho de la fase 1?* Sólo si la razón contra AP sin corregir queda entera sobre 1 en Hopper o en Walker2d; en ese caso se
   repite con 20 semillas nuevas antes de escribirlo. Con 10 semillas sólo se ven diferencias de 30 % o más: un empate no dice que el
   defecto no importe, dice que no importa tanto como eso.

### Red inicial con pocas conexiones (H2), 22 dic 2026, 19:35 (diseño reemplazado a las 22:00)

Qué se hace: dos redes iniciales ralas (una entrada conectada a todas las salidas, y cada par con probabilidad 0.25) con tres brazos: la
uniforme, una mezcla fija cargada a agregar conexiones (0.40) y AP corregido partiendo de la uniforme. Hasta g1875 (un cuarto de corrida),
semillas 841–850, tres robots, en mullo. Control: la uniforme con la red inicial de siempre, que ya está corrida (poblaciones de la sonda).

1. *¿Sirve la red rala?* La mejor de las dos, con la uniforme, no debe quedar más de 10 % bajo el control en Hopper ni en Walker2d. Si queda
   peor en los dos, H2 se descarta: no se elige una configuración mala para que el AOS se luzca.
2. *¿Importa la mezcla?* Uniforme contra cargada a conexiones: razón de 1.2 o más, en cualquier sentido, con el intervalo sin incluir 1.
3. *¿El AOS sin estado lo aprovecha?* AP / uniforme, con la misma red inicial, con el intervalo entero sobre 1.

Pasa si se cumplen 1 y 3 en el mismo robot de locomoción; entonces se repite a corrida entera con 20 semillas nuevas. Con 10 semillas sólo se
ven diferencias de 25 a 30 %.

### ¿Puede servir el estado en un rescate? (H6), 22 dic 2026, 19:45 (lanzada a las 19:46)

Motivo: un AOS con estado sólo puede ganarle a uno sin estado si la mezcla que conviene depende de algo que se ve en la población. En
poblaciones sanas no depende (ramas de la fase 2: 0 a 6 %). Falta mirarlo donde más debería notarse: poblaciones dañadas de formas opuestas.

Qué se hace (`data/ciclo/H6_sana.txt`, `H6_inflada.txt`, `H6_pelada.txt`): poblaciones de la generación 1875 que llegaron ahí con la uniforme
(red sana), con la aleatoria 3 (inflada) y con la aleatoria 1 (pelada), semillas 841–850, Hopper y Walker2d, en mullo. Desde cada una, 1875
generaciones más con cuatro mezclas fijas, las mismas para los tres tipos: uniforme; podar (la mitad de los hijos borra conexiones o neuronas);
crecer (la mitad agrega); ajustar (casi nada estructural). Quinto brazo: el AOS sin estado (AP corregido, partiendo de la uniforme). El péndulo
queda para después, sólo si aquí sale algo. Medida: examen del mejor campeón encontrado después del cambio. Lectura: `analysis/h6_estado.py`.

0. Control: en la generación 1875 la inflada debe tener más neuronas que la sana y la pelada menos conexiones. Si en un robot no es así, ese
   robot no se lee.
1. *¿La mezcla que conviene depende del daño?* Contraste decidido de antemano: (podar − crecer) en la inflada menos (podar − crecer) en la
   pelada, en metros. Sí, si el intervalo queda entero sobre 0 en Hopper o en Walker2d. Se mira dos veces: con 10 semillas sólo cuenta el
   intervalo de 99 %; si no decide, se agregan 10 semillas (891–900) y se lee con el de 95 %. No se agrega si el tope del intervalo de 95 %
   ya queda bajo 1 m.
2. *¿Cuánto vale el estado?* Mejor mezcla de cada tipo menos la mejor mezcla única para los tres, eligiendo con la mitad de las semillas y
   midiendo en la otra. Importa si vale 0.5 m o más por red.
3. *¿El rescate necesita un AOS?* AP / uniforme en la inflada y en la pelada. Si AP no supera a la uniforme, «volver a la uniforme» ya es el
   rescate y lo que gane cualquier AOS debe medirse contra eso.

Potencia, simulada antes de lanzar (`--simular`; desvío de 2.5 m entre ramas de una misma población): con 10 semillas se ve una ventaja de 3 m
por tipo de red en 9 de 10 casos; con 20 semillas, una de 2 m en 95 de 100 y una de 1.5 m en 3 de 4. Una ventaja menor que 1 m no se vería.

Predicciones del simulador del diseño de PPO, calculadas a las 19:55, antes de que existiera ninguna rama. Si el estado no importa: contraste de
+0.8 m en Hopper (0.4 a 1.2) y +0.7 en Walker2d (0.2 a 1.3), y valor del estado 0 en los dos. Si importa: +3.9 (0.8 a 6.7) y +6.4 m (2.3 a 10.0), y
valor 0 en Hopper y 1.0 en Walker2d. Es decir, un contraste cercano a 0.8 m puede salir sin que el estado importe (con 20 semillas daría un «sí» falso
17 a 18 % de las veces): por eso hacen falta las preguntas 1 y 2 a la vez.

Qué se hace con el resultado: si 1 y 2 se cumplen, el AOS con estado se diseña con el tamaño de la red como estado (la «tabla de rescate» de
Q-learning). Si 1 no se cumple con 20 semillas, el tamaño de la red se descarta como estado para el rescate, con esa cota, y la comparación
de las 10 peores mezclas se hace entre AOS sin estado, volver a la uniforme y, a lo más, un AOS con estado como prueba, no como apuesta.

**El péndulo entra ahora, 22 dic, 22:58 (0 poblaciones del péndulo corridas).** Motivo: el autor pide mirar primero el péndulo, que es donde la mezcla más cambia
el resultado, y quiere un AOS con estado que se entienda. Si ni ahí conviene una mezcla distinta según la red, el tamaño de la red no sirve de estado. Mismas
poblaciones (uniforme, aleatoria 3 y aleatoria 1 hasta g1875, semillas 841–850), mismas ramas hasta g3750 y misma lectura (preguntas 1 a 3, en segundos; el umbral de 0.5 m
pasa a 2 s). Un brazo más, sólo aquí: la mezcla de Optuna, porque la uniforme es mala en el péndulo.

4. *¿Le gana el estado a la mejor mezcla fija?* Mejor de las cinco mezclas en cada tipo de red menos la de Optuna en los tres, eligiendo con la mitad de las semillas y
   midiendo en la otra. Si el intervalo de 95 % queda sobre 0, un AOS con estado puede superar a Optuna en un rescate, y ésa es la comparación que se arma después. Si no,
   lo que rescata es volver a una buena mezcla, no mirar la red.

Predicción mía, antes de correr: en la pelada gana Optuna o crecer (hay que reponer conexiones); en la inflada, podar o ajustar; en la sana, Optuna. Contraste de +4 s o más.

**Qué se escribe según lo que salga (fijado el 22 dic, 20:55, con 0 ramas terminadas).** Contraste = pregunta 1; valor = pregunta 2.

- Contraste sí y valor de 0.5 m o más: «una red inflada y una pelada piden mezclas distintas». Son sólo dos mezclas de origen, así que se repite con
  al menos tres por tipo de daño, sacadas de las 100, antes de entrenar la tabla.
- Contraste sí y valor menor que 0.5 m: «la misma mezcla es casi la mejor en los tres casos; conocer el estado vale menos de X m».
- Contraste no y valor de 0.5 m o más: no concluye; se informan los dos números y no se entrena la tabla.
- Los dos no: «en estas dos formas de daño, conocer el estado vale menos de X m». Nunca «el estado no sirve».

### ¿Podar ayuda a una red inflada y daña a una pelada, vengan de la mezcla que vengan? (H6b), 23 dic 2026, 11:51 (0 corridas; del filtro de Hopper y Walker2d no se ha leído ningún examen)

**Por qué.** H6 usó una sola mezcla de origen por tipo de red y, en Hopper y Walker2d, le falta la uniforme al lado. Con eso se sabe que la ventaja de podar cambia, pero no qué conviene hacer, ni si pasa con otras redes infladas y otras peladas.

**Diseño** (`analysis/h6b.py`, `data/ciclo/H6b_<robot>.txt`). Hopper y Walker2d. Parten de las poblaciones que dejó el filtro de las cien mezclas en la generación 3750, semillas 801 y 802. *Inflada:* más de 3 veces las neuronas iniciales y al menos un tercio de las conexiones, en las dos semillas. *Pelada:* menos de un tercio de las conexiones y a lo más 3 veces las neuronas. Se sortean 10 mezclas de cada tipo (semilla 20261223) mirando sólo
tamaños; si de un tipo hay menos de 6, no se corre en ese robot. Cada población sigue 1875 generaciones con tres mezclas, las de H6: uniforme, podar y crecer. 240 cuartos de corrida. Examen del mejor campeón posterior al cambio.

**Lectura.** La unidad es la mezcla de origen (promedio de sus dos semillas), por robot, 95 %, t de Student.

1. *¿Se repite H6?* (podar − crecer) en la inflada menos lo mismo en la pelada, sobre 0.
2. *¿Podar ayuda a una inflada?* podar − uniforme sobre 0.
3. *¿Podar daña a una pelada?* podar − uniforme bajo 0.
4. *¿Agregar ayuda a una pelada?* crecer − uniforme sobre 0.

«La mezcla que conviene depende de cómo está la red» se escribe, en un robot, sólo si pasa 2 y además 3 o 4. Al lado va lo mismo con la curva reservada, promedio de las últimas 750 generaciones.

**Predicciones** (Hopper / Walker2d). Contraste +2 / +3.5 m, que pase 0.7 / 0.85. Lectura 2: 0.35 / 0.6. Lectura 3: 0.5 / 0.45. Lectura 4: 0.15 / 0.15. *Costo:* unas 1000 horas-hebra, dos horas de mullo. Va con los otros brazos de H6.

### Un rescate necesita saber parar: AOS con estado sobre las poblaciones dañadas de H6. 23 dic 2026, 01:25 (0 corridas de este brazo; ningún examen de H6 leído)

**Qué se vio, mirando sólo tamaños** (medianas de las ramas de H6 ya corridas). Las mezclas fijas arreglan la red, pero se pasan de largo:

| Hopper (en forma: 28 a 42 neuronas, 88 a 198 conexiones) | al partir, g1875 | g2250 | g3000 | al final, g3745 |
|---|---|---|---|---|
| red inflada, mezcla que poda | 378 neuronas, 789 conexiones | 293, 503 | 145, 156 | **28, 10** (quedó pelada) |
| red pelada, mezcla que agrega | 31 neuronas, 10 conexiones | 126, 278 | 288, 749 | **455, 1237** (quedó inflada) |

En Walker2d pasa lo mismo. ~~Una mezcla fija no puede parar, porque no sabe cómo está la red. Ahí un estado no es un adorno: hace falta.~~ *Corregido el 23 dic, 02:28: es cierto de podar y de crecer, no de toda mezcla fija.
Ver «La red inicial es una esquina», más abajo.*

**El método, en una frase:** *si la red está dañada, la mitad de los hijos la repara; si está en forma, sigue la mezcla de siempre*. Tabla escrita a mano (`data/politica/rescate/uniforme.txt`, `analysis/tabla_politica.py rescate`), igual en los tres robots:

| Forma de la red | Qué hace la mitad de los hijos |
|---|---|
| inflada: más de 1.5 veces las neuronas iniciales | borra neuronas |
| pelada: menos de 2/3 de las conexiones iniciales | agrega conexiones |
| sobrecargada: más de 1.5 veces las conexiones | borra conexiones |
| en forma | nada especial: la uniforme (1 a 3 entre agregar y borrar neurona si pasó de 1.05) |

Decide cada 75 generaciones, sin memoria, sin corridas previas.

**Qué se corre** (`data/ciclo/rescate/H6_inflada.txt`, `H6_pelada.txt`, `H6_sana.txt`): las mismas poblaciones de H6 en la generación 1875 (semillas 841–850), hasta g3750, en los tres robots. Brazos nuevos: `rescate` e `igual` (no hacer nada: sigue la mezcla mala).
Se comparan con los que H6 ya tiene: uniforme, podar, crecer, ajustar, AOS sin estado y, en el péndulo, Optuna.

**Lectura** (`analysis/h6_estado.py --rescate`). Examen del mejor campeón encontrado después del cambio, en fracción del nivel sano, promediando las dos redes dañadas.

1. *Principal, los tres robots juntos:* `rescate` menos la mejor mezcla fija para las dos redes, elegida con la mitad de las semillas y medida en la otra. «Mirar la red rescata más que cualquier mezcla fija» si el intervalo de 95 % queda sobre 0. Se mira una sola vez, con los
   tres robots completos; por robot es informativo.
2. *Mecanismo:* de cada 100 corridas, cuántas terminan con la red en forma. Se espera 80 o más con `rescate` y 30 o menos con cada mezcla fija.
3. *Contra el AOS sin estado, contra Optuna (péndulo) y contra no hacer nada:* diferencia con su intervalo.
4. *No dañar:* en la red sana, `rescate` no baja de 0.90 de la uniforme.

**Qué se ve** (datos inventados, desvío de 0.30 por corrida): el intervalo mide ±0.10 del nivel sano con los tres robots y ±0.17 con uno. Una ventaja de 0.05 no se vería.

**Predicciones.** En forma al final: `rescate` 90 de cada 100; podar y crecer, 10 o menos. Ventaja sobre la mejor fija: +0.08. Probabilidad de que el principal pase: 0.45. El rival más serio es *ajustar*: si la red inflada camina igual cuando sólo se afinan los pesos, reparar no
paga. En la pelada, crecer pasa por el tamaño bueno muy al principio y su mejor campeón puede salir de ahí, aunque después se infle.

**Qué se hace después.** Si pasa: el rescate grande, a media carrera, con las poblaciones que dejó el filtro de las 100 mezclas (g3750, semillas 803–806 de las 25 peores, que no son sólo dos mezclas), contra Optuna, AOS sin estado y uniforme, y con la tabla aprendida. Si no pasa pero 2
sí: «la red se arregla y el nivel no vuelve», y el rescate se abandona. Si no pasa ninguna, se revisa la tabla una sola vez.

### La red inicial es una esquina: el rival sin estado que faltaba. 23 dic 2026, 02:28 (0 corridas de estos brazos; piloto, H6 y filtro sin leer)

**Qué se encontró.** La red inicial no es un tamaño cualquiera: tiene cero neuronas ocultas y casi todas las conexiones posibles (36 de 38 en el péndulo, 132 de 162 en Hopper, 408 de 540 en Walker2d). Es una esquina. Una mezcla **fija** que borra más neuronas de las que agrega, y agrega más
conexiones de las que borra, empuja siempre hacia esa esquina y ahí se detiene sola, porque no queda nada que borrar ni que agregar. Repara una red dañada y para, sin mirar nada. (Lo encontró la revisión del diseño de la tabla.)

**Qué cambia.** Es el rival más simple del AOS con estado y tiene que estar al lado en cada prueba. Si rinde igual, se escribe así: «no hace falta mirar la red, basta con que la mezcla empuje hacia la red inicial». Lo que una mezcla fija no puede hacer es sostener una forma **intermedia**: sólo la
esquina la detiene. Si hay algo que ganar mirando la red, está ahí, y el punto 16 de arriba dice dónde buscarlo (Walker2d, quizás Hopper).

**Brazos nuevos** (`analysis/tabla_politica.py rival`):

- `cuidar`: la mezcla propia de cada partida, corregida una sola vez: agrega 3 conexiones por cada una que borra y borra 3 neuronas por cada una que agrega. El resto no se toca.
- `reparar`: la acción más fuerte de la tabla de rescate, siempre. Un cuarto de los hijos agrega una conexión, otro cuarto borra una neurona. No depende de la partida.

**Dónde corren.** Piloto (`data/ciclo/PILe_idp.txt`, `PILe.txt`; mismas semillas 1361–1370 y partidas), redes dañadas de H6 (`data/ciclo/reparar/`; mismas poblaciones) y sección 39 (`fija`).

**Reglas que cambian, sin haber leído nada:**

- *Piloto.* El lado sin estado es el mejor de `equilibrada`, `cuidar` y `reparar` (el de mejor peor robot). Si queda a menos de 0.05 del mejor brazo con estado en los tres robots, se escribe que para prevenir no hace falta mirar el estado. La gemela que va a `data/politica/elegida.txt` es ésa.
- *Rescate de H6.* `reparar` entra entre las mezclas fijas. El principal queda igual: `rescate` menos la mejor mezcla fija, elegida con la mitad de las semillas y medida en la otra.
- *Sección 39.* Se agrega «AOS con estado menos `fija`»: si el intervalo queda sobre 0, «hace falta mirar la red»; si la diferencia es menor que 0.05, «basta una mezcla fija que empuje hacia la red inicial».

**Predicciones.** Que `rescate` le gane a `reparar` en H6: 0.15. Que en el piloto el mejor brazo con estado le saque 0.05 o más a la mejor sin estado: péndulo 0.15, Hopper 0.25, Walker2d 0.4 (ahí la esquina deja la red con 1.2 a 1.3 veces las conexiones, y el punto 16 dice que rinde más con 0.5 a 0.9).

### Un AOS con estado que aprende solo qué le hace cada operador a la red. 23 dic 2026, 02:46 (0 corridas en robots; piloto, H6 y filtro sin leer)

**La idea, en tres frases.** El AOS mira cuántas neuronas y conexiones tiene la red media de la población, en veces la red inicial. Aprende, mirando a los hijos apenas nacen, cuántas neuronas y conexiones pone o quita cada operador. Si la red se sale de su zona, la mitad de los hijos recibe el operador que
más la devuelve y la otra mitad sigue la mezcla de siempre, sin los operadores que la alejan.

**Por qué es distinto de todo lo probado.** Los once métodos sin estado, `qmix`, el crítico y las islas usaban el fitness como premio: llega con ruido, tarde, y no distingue un daño que les pasa a las 20 redes por igual. Aquí el premio es la forma de la red. No cuesta evaluaciones, no tiene ruido y se sabe en
el acto. Se reparten el trabajo: *la selección cuida el fitness; el AOS cuida lo que la selección no puede ver*. Y a diferencia de las tablas escritas a mano (termostato, tabla, rescate), nadie le dice qué hace cada operador: lo descubre.

**El método** (`--selector forma --op-mask`, binario `build/neat_snn_R3`; nada que ajustar por robot):

- *Estado:* neuronas y conexiones medias, en veces la red inicial completa. *Zona buena:* hasta 1.1 veces las neuronas y entre 0.8 y 1.5 veces las conexiones.
- *Tabla que aprende:* operador → neuronas y conexiones que pone (promedio de los hijos). Los que no se han visto se prueban primero cuando la red se sale.
- *Decisión:* la que está arriba. Dentro de la zona no toca nada.

El 0.8 sale de corridas viejas (`logs/diseno_aos_estado_23dic/amplios/zona.py`; mezclas fijas que no inflan neuronas, nivel a media corrida según las conexiones que quedan): péndulo, 31.4 s entre 0.67 y 0.8, 34.5 entre 0.8 y 0.95 y 36.7 cerca de 1; Hopper, 13.0, 12.0 y 11.1 m; Walker2d, 10.2, 11.1 y 9.6 m, y
sólo 8.0 [6.9, 8.7] entre 1.1 y 1.5, que es donde deja a la red una mezcla que empuja a la esquina. O sea, 0.8 a 0.95 es el mejor compromiso para los tres, y es una forma intermedia.

**Probado antes en un NEAT sin robot** (el fitness es un número al azar; la corrida completa tarda segundos): desde las aleatorias 1 y 3, la uniforme, sin operadores que borren y con red inicial rala, en los tres tamaños de red, con el mismo comando. La red queda en su zona en 14 de 15 casos (en el otro, péndulo sin
operadores que borren, se frena en 1.25 y 1.64 veces, porque no tiene con qué volver). La tabla que aprende es la correcta: agregar neurona, +1 neurona y +2 conexiones; borrar neurona, −1 y entre −2 y −8; agregar y borrar conexión, +1 y −1; los demás, nada. También se probó como Q-learning tabular de un paso
(6 estados × 11 operadores): hace casi lo mismo, pero necesita seguir probando operadores malos para no quedarse con un error, y eso hace crecer la red cuando no hay cómo borrar (1.8 y 2.3 veces). Por eso va la tabla de efectos.

**Dónde corre:**

1. *Piloto*, brazo `aprende` (`data/ciclo/PILf_idp.txt`, `PILf.txt`; mismas semillas y partidas; 100 medias corridas).
2. *Redes dañadas de H6*, brazo `aprende` (`data/ciclo/aprende/`; mismas poblaciones; 60 cuartos de corrida).
3. *Sección 39:* pasa a ser el «AOS con estado» de las dos configuraciones, con el mismo comando y sin adaptarle nada (antes era la tabla de rescate, que había que escribir distinta en cada caso).

**Reglas:**

- *Piloto.* Si `aprende` queda a menos de 0.05 del mejor brazo con estado en su peor robot, se queda `aprende`, porque es el único que no trae escrito qué hace cada operador. Ese es el AOS con estado que va a las cien mezclas (sección 36) y a las 10 peores (sección 35).
- *Precisado a las 02:58, sin leer ninguna corrida: el AOS con estado simple de la tesis es `aprende`.* Los escritos a mano (termostato, tabla, rescate) quedan sólo como comparación, para no elegir el mejor de cuatro mirando los resultados. Si `aprende` no pasa la regla del piloto («sigue», 00:14) y
  alguno de los otros sí, entra ese otro y se dice. Si ninguno pasa, el AOS con estado simple no sigue.
- *H6.* Hay ahora dos brazos con estado, `rescate` y `aprende`. Cada uno se compara con la mejor mezcla fija con intervalo de 97.5 %.
- Si una mezcla fija que empuja a la esquina rinde lo mismo, se escribe: «si uno sabe qué hace cada operador, basta corregir la mezcla a mano; el AOS con estado lo hace solo».

**Predicciones.** Que se quede `aprende`: 0.65. Que la mejor mezcla fija quede a menos de 0.05 en los tres robots: 0.5; si alguna separación aparece, en Walker2d.

### El rival más simple: no tocar la estructura. 23 dic 2026, 03:45 (piloto, H6, H5 y filtro sin leer; leído hasta aquí: sólo la uniforme de la sección 38)

**De dónde sale.** De una revisión crítica del diseño (evidencia en `logs/diseno_aos_estado_23dic/revision/`). Faltaba el rival más simple de todos: la misma mezcla, **sin los cinco operadores que cambian la estructura** (agregar y borrar conexión, agregar y borrar neurona, encender y apagar). La red se
queda para siempre como partió. No mira nada y nadie tiene que calcular nada.

En las corridas viejas, las mezclas fijas que dejan la red con su forma inicial llegan a 0.96 de la referencia en el péndulo, 1.00 en Hopper y 0.88 en Walker2d, y fracasan 5 veces de 180. O sea: si se gana sólo por no dejar que la red cambie, un jurado va a preguntar para qué el AOS. Hay una razón para no
quedarse con eso: en Stanley y Miikkulainen 2002 (tabla 3), NEAT con topología fija necesitó 30,239 evaluaciones contra 3,600 y falló 80 de cada 100 veces, porque partía de la red mínima. Congelar sirve sólo si la red inicial ya es buena. Eso es lo que separa los dos casos de la sección 39.

**Brazos nuevos** (0 corridas al escribir esto):

- `congelar`, en el piloto (`data/ciclo/PILg_idp.txt`, `PILg.txt`; 100 medias corridas) y en la sección 39 (`MALCONF.txt`, dos brazos más).
- `aprendeq`, en el piloto (`PILh_idp.txt`, `PILh.txt`; 100 medias corridas): el mismo AOS con estado, aprendiendo con **Q-learning tabular** de un paso en vez de la tabla de efectos. Contesta la pregunta del autor sobre el Q-learning.

**Qué cambia en las reglas:**

1. *Piloto.* Decide sólo dos cosas: si `aprende` cumple «sigue» (00:14) y cuál es su gemela sin estado en la sección 36, o sea, la de mejor peor robot entre `cuidar`, `reparar` y `congelar`. No decide si hace falta el estado: con 10 semillas el intervalo es de ±0.05 en el péndulo y ±0.10 en los otros dos, y
   aunque no hubiera ninguna diferencia, una de cada tres veces saldría «agrega algo» en algún robot. Si `congelar` llega a 0.90 o más en su peor robot, la tesis no puede decir que hay que mirar la red sin ganarle en la sección 36. Si queda bajo 0.80 en algún robot, ahí la red necesita crecer.
2. *Las 10 peores.* `aprende` entra en los tres robots pase lo que pase en el piloto, y se informa aunque salga mal.
3. *Q-learning.* Si `aprendeq` y `aprende` no se distinguen, se escribe «el Q-learning tabular hace lo mismo» y queda la tabla de efectos, que es más fácil de explicar. Si `aprendeq` gana con su intervalo sobre 0 en algún robot y no pierde en ninguno, se conversa con el autor antes de cambiar nada. No se abren PPO ni
   redes.
4. *Fuera de la cola, sin empezar:* las tablas sorteadas (243 corridas) y los brazos escritos a mano en Hopper y Walker2d (termostato, tabla, rescate; 320 corridas, 13 de ellas pausadas en su primera hora). En el péndulo ya corrieron y se informan como registro.

**Predicciones.** Que `congelar` llegue a 0.90 en su peor robot: 0.3; que quede bajo 0.80 en alguno: 0.35, y sería Walker2d. Que la gemela sea `congelar`: 0.45, `cuidar`: 0.35, `reparar`: 0.2. Que `aprendeq` no se distinga de `aprende`: 0.8. Que `aprende` le saque 0.05 o más, con su intervalo sobre 0, a la
mejor gemela en algún robot en la sección 36: 0.10 a 0.15.

**Lo que hay que decir de `aprende` en la tesis, sin que lo pregunten:**

- Su zona (hasta 1.1 veces las neuronas, 0.8 a 1.5 veces las conexiones) salió de corridas viejas de estos mismos tres robots. No pide corridas previas para usarse, pero para diseñarlo sí las hubo. Las pruebas limpias son las cien mezclas y Ant.
- El 0.8 no está respaldado en Walker2d: en las corridas viejas, entre 0.8 y 1.5 veces las conexiones rinde 1.3 m menos [0.3, 2.3] que entre 0.15 y 0.8. No se mueve con datos del piloto.
- 1.1 veces las neuronas son a lo más 2, 3 y 5 neuronas ocultas (péndulo, Hopper, Walker2d). Alguien va a decir que eso apaga el crecimiento de NEAT, y con estos tres robots es cierto: hasta ahora no hay evidencia de que crecer ayude.
- Supone que la red inicial es más o menos del tamaño que hace falta.

**Lo que no se puede decir:** que el AOS sin estado es un seguro. En Hopper y Walker2d fracasa 22 veces de 150 y la uniforme 2 de 80; todo lo que protege es en el péndulo. Y la forma de la red explica por qué fallan las mezclas fijas, no por qué AP pierde en esos dos robots (con la red conservada, AP contra la
uniforme es ×2.56 en el péndulo, ×1.00 en Hopper y ×0.83 [0.72, 0.94] en Walker2d).

### Lectura del piloto en el péndulo y segunda versión del AOS con estado simple. 23 dic 2026, 05:16 (0 corridas en robots de la segunda versión)

**Leído hasta aquí:** el piloto del péndulo (04:50), la primera vuelta del filtro en el péndulo (05:08), la sección 38 y la sonda en poblaciones dañadas. Hopper y Walker2d del piloto no han corrido; H5, H6 y los filtros de Hopper y Walker2d, sin leer.

**Piloto del péndulo** (10 semillas por casilla, media corrida, segundos; el nivel sano es 34.0):

| desde | mezcla fija (corridas viejas) | `aprende` | `congelar` | `cuidar` | `reparar` | `aprendeq` |
|---|---|---|---|---|---|---|
| uniforme | 13.7 | 34.0 | 35.9 | 35.8 | 35.9 | 27.8 (n 4) |
| aleatoria 1 | 3.4 | 30.4 | 35.4 | 36.3 | (la misma) | 36.3 (n 5) |
| aleatoria 3 | 7.3 | 24.5 | 31.6 | 34.3 | (la misma) | 22.0 |
| aleatoria 4 | 5.7 | 33.2 | 35.8 | 35.6 | (la misma) | 33.6 (n 9) |

`aprende` rescata (×2.4 desde la uniforme y ×6 desde las malas), pero queda en 0.90 del nivel sano y las mezclas corregidas a mano en 1.02 a 1.05: les pierde por 0.12 a 0.16, con los intervalos bajo 0. Parte de la causa puede estar en la red: `aprende` se detiene en el borde de su zona (0.8 veces las conexiones) y vive peleando con la mezcla
mala (corregido el 23 dic, 10:41: en promedio las corridas que terminan entre 0.75 y 0.90 veces rinden casi igual que las que terminan entre 0.95 y 1.10; sólo desde la aleatoria 1 se nota). En las 319 corridas del piloto, perder conexiones cuesta 0.52 del nivel por cada vez que quedan a la mitad [0.37, 0.62], y cambiar mucho la estructura sin perder tamaño no cuesta nada.

**La segunda versión, `mantiene`, en una frase:** *en cada generación usa la mezcla más parecida a la tuya que lleva la red al tamaño pedido.*

- Mira lo mismo que la primera (cuántas neuronas y conexiones tiene la red media) y aprende igual, mirando a los hijos, qué le hace cada operador. Cambia sólo la decisión.
- Se le pide un tamaño: 1.1 veces las neuronas iniciales y 1.0 veces las conexiones, igual en los tres robots. Cada generación corrige un quinto de lo que falta, y a lo más la mitad de los hijos cambia de operador.
- «La más parecida» tiene fórmula exacta: probabilidad ∝ la de la mezcla propia × exp(x · neuronas que pone el operador + y · conexiones que pone). Es la misma fórmula de la variante MW del AOS sin estado, con el tamaño de la red en el lugar del fitness. Los números x e y se calculan, no se ajustan.
- Desaparecen los umbrales de la zona (0.8 y 1.5), que era lo que un jurado más iba a preguntar.
- Opción `--selector forma --forma-modo mantiene --op-mask`; binario `build/neat_snn_R6` (= R5 más este modo; con los modos anteriores, idéntico bit a bit).

*Sin robot* (3750 generaciones; desde las cinco aleatorias, la uniforme, las tasas estándar, red inicial rala y sin operadores que borren): Hopper y Walker2d quedan en 1.10 y 1.00 veces, con menos de 1 de cada 100 generaciones fuera de ±10 % en las conexiones, y la red rala se completa sola. En el péndulo queda algo arriba: 1.11 a 1.16 y 1.02 a
1.09 veces, porque ahí los empates del cruce suman genes en cada generación. Con un paso de 0.1 el exceso era mayor (hasta 1.21 y 1.15), y por eso el paso es 0.2. Se fijó mirando sólo tamaños, sin robot.

**Reglas, escritas antes de correrla:**

1. *Piloto* (`data/ciclo/PILm_idp.txt` y `PILm.txt`, mismas semillas y partidas que los otros brazos). `mantiene` pasa a ser el AOS con estado simple de las secciones 36, 39 y 40 si en su peor robot queda 0.05 o más por encima de `aprende` y en ningún robot queda más de 0.05 por debajo. Si no, sigue `aprende` y `mantiene` se
   informa como variante.
2. *Las 10 peores mezclas* (sección 35). Entran las dos versiones, en los tres robots y con las mismas semillas, pase lo que pase en el piloto. Los AOS son cuatro y los intervalos que deciden pasan de 98.3 a 98.75 %.
3. *El péndulo del piloto ya no prueba nada sobre `mantiene`*, porque se diseñó mirándolo. Lo que cuenta son las secciones 35 y 36, con otras semillas y otras mezclas, y Hopper y Walker2d.
4. *No habrá tercera versión* antes de leer las secciones 35 y 36. Si aparece un defecto del programa se corrige y se dice.
5. La condición sobre `congelar` sigue: queda en 1.02 en el péndulo, así que si en Hopper y Walker2d llega a 0.90, la tesis no puede decir que haga falta mirar la red sin ganarle en la sección 36.

**Predicciones.** `mantiene` en el péndulo, 1.0 del nivel sano; que supere a `aprende` ahí por 0.05 o más, 0.85. En Hopper y Walker2d, a menos de 0.05 de `aprende`, 0.65. Que se adopte, 0.55. Que le gane por 0.05 a la mejor mezcla corregida a mano en algún robot, 0.07.

### H7 rehecha: MW contra la uniforme con semillas nuevas, 22 dic 2026, 22:00 (ninguna corrida había partido; **retirada sin partir el 23 dic, 11:51**)

La sección de más abajo queda sin efecto en su diseño. Correr el gemelo en las 40 semillas viejas inclinaba las dos preguntas hacia el «sí»: en esas semillas MW salió alto (por eso se
eligió) y la uniforme bajo (12.7 m; con las 70 uniformes que hay es 13.2 y la ventaja baja a ×1.075). Además, entre las 27 variantes de AOS sin estado que hay en ese robot la dispersión
es la que da el azar. Hacen falta semillas nuevas para todos los brazos.

- *Etapa 1:* uniforme y MW, Walker2d, 150 redes, 1000 generaciones, semillas 931–960, mullo, binario F1s. Se cierra si MW / uniforme es menor que 1.05.
- *Etapa 2:* 40 semillas más por brazo (961–970 y 1251–1280) y el gemelo (la mezcla promedio de MW, fija) en las 70. Pasa si MW / uniforme es 1.10 o más con el intervalo de 98.75 %
  sobre 1 **y** MW / gemelo queda entero sobre 1 (95 %). Si sólo se cumple lo primero, lo útil es la mezcla y no adaptarse.
- Predicción: +0.7 m (×1.05); 0.07 de probabilidad de que pase.

### H2 rehecha: primero, si la red rala le hace daño a la uniforme, 22 dic 2026, 22:00 (ninguna corrida había partido)

`data/ciclo/H2_filtro.txt`: la uniforme con la red de siempre y con las dos redes ralas, Walker2d y Hopper, hasta g3750, semillas 901–910. Sólo sirve para elegir la densidad.

- Si en Walker2d ninguna de las dos llega a 0.90 del control, H2 se descarta: no se elige una configuración peor para que un AOS se luzca.
- Si alguna llega, la decisión va en Walker2d con la mejor de las dos y 40 semillas nuevas por brazo (1281–1320): uniforme y AP, cada uno con la red de siempre y con la rala. Pasa si AP con
  la red rala supera por 10 % o más a la uniforme rala y a la uniforme de siempre, con el intervalo de 98.75 % sobre 1.

### Ventaja de MW con recursos amplios en Walker2d (H7), 22 dic 2026, 20:55 (diseño reemplazado)

Motivo: en todas las corridas viejas hay un solo caso, con 40 semillas, en que un AOS sin estado supera a la uniforme en un robot que camina: la
variante MW (la que se dejó el 1 de diciembre) en Walker2d con recursos amplios. 14.2 contra 12.7 m, +1.46 [0.42, 2.55], arriba en 23 de 40. Sin la
tanda con que se eligió la variante, +1.83 [0.60, 3.11] (30 semillas). En Hopper, −0.51 [−1.20, 0.17]. AP, el AOS sin estado consolidado, empata en
los dos. Es uno de cuatro casos mirados (dos robots por dos presupuestos), así que puede ser suerte. Y su mezcla casi no cambia durante la corrida: es la
uniforme con `perturb_w` recortado de 9 a 3 %.

Qué se hace: esa mezcla promedio, fija (el «gemelo»), en las mismas 40 semillas y máquinas en que ya corrieron MW y la uniforme: mullo 501–510 y
521–530, xi 101–120. Binario F1s, el mismo de esas corridas.

1. *¿Aporta adaptarse?* Sí, si MW − gemelo, pareado por semilla, tiene el intervalo de 95 % entero sobre 0. Entonces se repite con 40 semillas nuevas
   (931–970) y tres brazos (uniforme, gemelo y MW), también en Hopper.
2. *¿Es la mezcla?* Si 1 no se cumple y gemelo − uniforme queda entero sobre 0, la ventaja es la mezcla y no adaptarse. H7 se cierra como AOS.
3. Si no se cumple ninguna, se informan los dos intervalos y se cierra, salvo que MW − gemelo sea de 1 m o más: ahí se repite con las semillas nuevas.

Con 40 pares el intervalo es de ±1.1 m. Predicción: el gemelo queda a menos de 0.7 m de MW (probabilidad 0.75).

### Portafolio grande (H4), 22 dic 2026, 19:50 (puesta en la cola a las 19:52; retirada a las 22:00 sin partir)

Motivo, de la sonda en g0 a g150: en la población inicial avanzan los cambios grandes (en Hopper, mover todos los pesos con paso 4 o borrar el
20 % de las conexiones, 0.16 m por generación contra 0.04 de la mezcla uniforme) y desde g75 en Walker2d esos mismos son los peores, y los
cambios chicos los mejores. En el portafolio clásico, 10 de los 11 operadores son cambios chicos de utilidad parecida: repartir parejo casi no
desperdicia hijos, y eso explicaría por qué la uniforme es tan difícil de superar. Con muchos operadores, unos buenos al principio y otros
después, repartir parejo sí desperdicia y elegir debería pagar.

Qué se hace (`data/ciclo/H4_grande.txt`): el menú completo de la sonda como portafolio (37 operadores, los mismos para los tres robots, sin
elegirlos por lo que salió en la sonda), hasta g1875, semillas 841–850, tres robots, en mullo. Brazos: uniforme sobre los 37, AP corregido
(principal) y AP con crédito por valor extremo (exploratorio). Control: la uniforme con los 11 clásicos, ya corrida.

1. *¿Elegir paga?* Sí, si AP / uniforme, los dos con 37 operadores, queda entero sobre 1 en Hopper o en Walker2d.
2. *¿Sirve de verdad?* Además, en ese robot, AP con 37 no debe quedar bajo la uniforme con los 11 clásicos (razón de 1 o más). Si queda bajo, el
   AOS sólo repara un portafolio peor que el de siempre, y eso no es un resultado útil.

Pasa si se cumplen 1 y 2 en el mismo robot; entonces se repite a corrida entera con 20 semillas nuevas y es el lugar donde probar el AOS con
estado (el operador útil cambia con la etapa). Si 1 no se cumple, elegir no paga ni con un portafolio hecho para que pague.

**Ampliación de la sonda, decidida 22 dic 19:50 después de ver g0 a g150.** Cuesta poco (73 s por sonda), así que se repite con 300 hijos nuevos
por operador en g75, g375, g1125 y g1875, Hopper y Walker2d. Se lee aparte, sólo con esos datos y con las mismas preguntas 1 a 3.

**Ampliación leída, 22 dic 22:25** (80 sondas: 10 poblaciones por etapa y robot, 300 hijos por operador, 0 fallos). Mismo resultado que la primera:
- **Pregunta 1, no.** El operador elegido con la mitad de las poblaciones no supera a la uniforme en la otra mitad. Walker2d, avance por generación en g75, g375, g1125 y g1875:
  0.06, 0.31, 0.02 y −0.31 m contra 0.07, 0.28, −0.01 y −0.05 de la uniforme (en g375, ×1.11 [0.87, 1.95]). Hopper: ×0.99 [0.45, 1.67] en g375 y ×1.01 [0.04, 1.95] en g1125.
- **Pregunta 2, no.** Mejor operador tardío contra mejor temprano, medidos tarde: Hopper ×0.95 [0.31, 1.48]; en Walker2d el avance tardío es casi 0 y la razón no se puede leer.
- **Por hijo** (medida limpia de la crítica: cuánto gana en 4 episodios el hijo que en los otros 4 pareció ganar por más de 20 %; en % del nivel). El cambio grande de pesos supera a la uniforme
  sólo entre g75 y g375: +0.39 [0.05, 0.73] en Walker2d y +0.20 [0.06, 0.35] en Hopper; desde g1125 ya no (−0.28 [−0.83, 0.18] y 0.00 [−0.26, 0.24]). Los pasos chicos empatan con la
  uniforme en todas las etapas. Es la misma pista de H8 y se decide con las 100 mezclas, no con esto.
- **El cruce sin mutación** gana en los dos robots (+0.47 [0.20, 0.85] y +0.30 [0.09, 0.56]), pero en Hopper gana cuando el padre es de los de la mitad (lugares 6 a 10, +1.14) y no cuando es el mejor
  (−0.44 [−1.56, 0.30]): el hijo se acerca a una pareja mejor, no crea algo mejor que lo que ya había. En Walker2d ningún grupo de padres se separa. No se sigue.

### ¿A cuántas pruebas de afinado equivale un AOS? 23 dic 2026, 00:40 (filtro corriendo, ninguna corrida leída; no pide corridas nuevas)

**Pregunta.** La alternativa a un AOS es afinar: probar mezclas y quedarse con la mejor. ¿Cuántas habría que probar para llegar a donde llega el AOS partiendo de una mezcla al azar, sin probar ninguna?

**Cómo.** Con las corridas del filtro. Se sortean *k* de las 100 mezclas, cada una con una media corrida; se elige la de mejor examen y se mide en la otra semilla, para que el número no traiga el premio de haber sido la mejor
(se elige con la 801 y se mide con la 802, y al revés). El valor esperado sale exacto, sin simular sorteos. La *k* en que esa curva alcanza el promedio del AOS sobre las 100 mezclas (sección 36) es su equivalencia. IC remuestreando
mezclas, las mismas para la curva y para el AOS. Optuna va como punto en 90 medias corridas, que fue lo que gastó. Programa: `analysis/azar100_afinar.py`; figura `results/figs_azar100/afinar.png`.

**Regla.** «Ahorra afinado» en un robot si el piso del intervalo de 95 % queda sobre 2 (más que probar dos mezclas y quedarse con la mejor). Se dice en general sólo si pasa en los tres. El número que se cita es el piso, no el centro,
porque el techo casi siempre será «más de 50»: con una corrida por mezcla, el azar entre semillas de Hopper y Walker2d es mayor que la diferencia entre mezclas y elegir así sirve de poco. Vale para el AOS sin estado y para el AOS con
estado simple; el AOS con estado de árboles no entra, porque usó más de 500 corridas previas.

**Predicciones.** AOS sin estado: 3 a 5 mezclas en el péndulo y 1 a 3 en los otros dos (no pasa). AOS con estado simple: 5 / 8 / 8, con piso sobre 2 en los tres robots con probabilidad 0.35. Uniforme: 1 en el péndulo y más de 10 en los
otros dos; hay que mostrarla al lado, porque en Hopper y Walker2d repartir parejo ya ahorra el afinado sin ningún AOS.

### Trabajos más cercanos a «mirar el tamaño de la red para elegir operadores» (literatura, 23 dic 2026, 00:38)

Para la sección de trabajo relacionado. Leídos en el texto, salvo donde se indica.

| trabajo | qué adapta | con qué señal | en qué se diferencia de lo nuestro |
|---|---|---|---|
| Green 2004, «Phased Searching» (SharpNEAT; página web, sin revisión de pares) | alterna una fase que agranda (sin borrar) y otra que poda (sin agregar ni cruzar) | complejidad media de la población contra un tope fijo, y si el fitness está estancado | es el antecedente directo del termostato. El tope es absoluto y a mano, apaga los operadores en vez de corregir la mezcla, y su evidencia son 3 corridas por condición |
| Behjat et al. 2022, AGENT (IEEE Trans. AI, doi 10.1109/TAI.2022.3214181), NEAT con mutaciones que agregan y que quitan | la **cantidad** de mutación: todas las tasas se multiplican por el mismo factor | si la mejora del promedio de la población se queda atrás de la del mejor | no elige **qué** operador usar: borrar va siempre al 80 % de agregar. La complejidad sólo la mide para mostrarla. 10 corridas en Acrobot, Mountain Car y Lunar Lander; la prueba sin controladores son 5 corridas de 30 generaciones en Acrobot |
| Dignum y Poli 2008; Silva, Dignum y Vanneschi 2012 (programación genética; leídos por resumen) | qué hijos se aceptan según su largo | distribución de tamaños de la población | filtra hijos, no cambia las tasas de los operadores |
| Kee 2001; Pettinger y Everson 2002; Karimi 2024 (AOS con estado y tabla) | qué operador usar, con una tabla | diversidad, mejora, fase de la búsqueda | ninguno trabaja con redes que crecen ni usa el tamaño del individuo como estado |

*El tamaño como equilibrio entre poner y quitar, y no como algo que la selección elige* (23 dic, 03:01; leídos por resumen salvo el tercero). Sirve para la introducción de la tesis: lo que encontramos en NEAT ya se discute en genomas de verdad.

| trabajo | qué dice | cómo nos sirve |
|---|---|---|
| Petrov 2002, «Mutational equilibrium model of genome size evolution» (Theoretical Population Biology, doi 10.1006/tpbi.2002.1605) | el tamaño del genoma no lo mantiene la selección: crece o se achica hasta que lo que se pierde por borrados iguala a lo que se gana por inserciones | es exactamente lo que vemos con agregar y borrar neurona. En la forma de su abstract, el equilibrio lo ponen las tasas |
| Fischer, Bernard, Beslon y Knibbe 2014, «A model for genome size evolution» (Bulletin of Mathematical Biology, doi 10.1007/s11538-014-9997-8) | sin selección, el tamaño tiene una dinámica propia, y se achica aunque ganar y perder parezcan simétricos | la uniforme, que agrega y borra por igual, también pierde conexiones |
| Bedau, Snyder y Packard 1998, «A classification of long-term evolutionary dynamics» (Artificial Life VI; leído) | la «sombra neutral»: la misma simulación, pero con toda la selección al azar, para saber qué se debe a la adaptación y qué a la maquinaria | nuestro NEAT sin robot es una sombra neutral. Es un método conocido y se cita como tal |

*¿Se infla NEAT?* (23 dic, 03:45). Es la discusión más cercana a la nuestra y hay que citarla.

| trabajo | qué dice | cómo nos sirve |
|---|---|---|
| Trujillo, Muñoz, Naredo y Martínez 2014, «NEAT, There's No Bloat» (EuroGP 2014, doi 10.1007/978-3-662-44303-3_15; sin abrir todavía) | NEAT, como está hecho, no se infla | nuestros datos dicen que sí, si corre miles de generaciones o se le dan operadores estructurales |
| Trujillo, Muñoz, Galván-López y Silva 2016, «neat Genetic Programming» (Information Sciences 333, 21–43) | NEAT puede correr sin inflarse, «but only if configured appropriately» | es la frase que nuestra cuenta convierte en número: qué configuración la infla y cuánto |

En programación genética la teoría aceptada es la contraria a lo que vemos: ahí la búsqueda por fitness **causa** el crecimiento, y buscar sin fitness puede evitarlo. En nuestro NEAT la red crece igual con y sin tarea.

Green (2004) agrega un detalle que también vemos: borrar pesa menos que agregar, porque el cruce repone lo borrado desde otros individuos.

**Corregido el 23 dic en la mañana.** Aquí decía que no encontré un AOS cuyo estado sea el tamaño de la red. No se sostiene: Kennedy y Giraud-Carrier (1999) eligen el operador según el tamaño de cada programa, y Green (2004) según el tamaño medio de la población. La revisión completa, con lo que se puede y lo que no se puede afirmar, está en `docs/notes/trabajos-relacionados-tamano.md`, y manda sobre esta sección. Sus reglas corren como rivales en la sección 49.

## Registro

- **22 dic 19:10.** Se abre el cuaderno. Lectura del código: `perturb_w` cambia el 90 % de los pesos con desviación 2 (los pesos van de
  0 a 20); en Walker2d son unos 367 pesos a la vez, un salto de alrededor de un tercio del vector de pesos. `reassign_w` cambia uno solo.
  No existe un paso intermedio en el portafolio clásico.
- **22 dic 19:30. Las mezclas malas dañan de dos formas opuestas** (690 corridas enteras con mezcla fija, población 20, datos locales).
  Unas dejan la red casi sin conexiones (aleatoria 1 en Hopper: 14 de las 132 iniciales) y otras la inflan (aleatoria 3: 512 neuronas
  ocultas y casi 1000 conexiones). Hopper por conexiones finales: hasta 10, 7.5 m; de 20 a 320, 12.6 a 13.1 m; más de 640, 9.8 m.
  Walker2d: hasta 80, 9.5 m; de 160 a 240, 13.0 m; más de 640, 8.5 m. Entre mezclas, el tamaño final explica la mitad o más de la
  diferencia de nivel (R² 0.52 con 24 mezclas en Hopper, 0.68 con 22 en Walker2d). **Dentro de una misma mezcla no se relacionan**
  (correlación 0.02 y 0.07): el tamaño es una marca de la mezcla, no una prueba de que cambiar el tamaño mejore la corrida. Lectura para
  H6: si el estado sirve en estos robots, lo esperable es que sea para distinguir entre red vacía y red inflada.
- **22 dic 19:30. Binario de trabajo** (código en una copia aparte, aún no en el repositorio): `--opprobe` (sonda), `--portfolio <archivo>`,
  `--init-conn` (red inicial rala), `--op-mask` (corrige el defecto de AP), más `--adopt` y `--policy`. Modos antiguos idénticos bit a bit en los
  tres robots (20 comprobaciones en cada uno, notebook); en mullo se está repitiendo. Reanudación idéntica en las cuatro opciones nuevas.
  Copia durable del código: `neat-snn/logs/diseno_aos_estado_22dic/codigo/r1/`.
- **22 dic 19:58. Cola de mullo** (`scripts_mullo_cola.py`, tmux `COLA`; avance: `python3 scripts_mullo_cola.py --ver`): poblaciones de H6, resto de
  la sonda, ramas de H6 (primero las cuatro celdas que deciden), H5 en Hopper y Walker2d, H1, H4, H2 y H5 en el péndulo. Respeta el tope de 250
  hebras y deja a Ant las suyas. En xi, además del filtro: binario nuevo compilado aparte (`~/aoSNN_r1src`, `build/neat_snn_R1`), validación
  en la cola (1328312 a 1328314).
- **22 dic 20:35 a 20:55. Revisiones leídas y sección 35 escrita** (las 10 peores contra los dos AOS, con la uniforme como rival; 0 corridas del filtro
  terminadas). Programa de lectura y lanzador probados con corridas de humo en los tres robots. H7 lanzada a las 20:50 (mullo y xi). El péndulo de H5 pasa
  adelante en la cola, porque ahí es donde corregir el defecto podría cambiar lo dicho del AOS sin estado.
- **22 dic 21:00. Sonda leída en Hopper y péndulo, H3 descartada, predicción del crítico guardada.** `analysis/paso_quinto.py` tenía un error de borde
  (se caía si el último valor era justo 20 de cada 100); corregido, no cambia ningún número anterior.
- **22 dic 21:00. mullo tiene sólo corridas nuestras:** 240 hebras ocupadas de 576. El tope de 250 lo pidió el autor para un colega; subirlo es decisión suya.
- **22 dic 21:10. Walker2d del filtro pasa a mullo.** Una misma corrida termina en mullo entre 2.3 y 2.6 veces más rápido que en xi con las mismas 2 hebras
  (550 corridas viejas de xi y 2669 de mullo, los tres robots). Con eso las dos listas de 10 peores salen el mismo día y no con dos de diferencia. En la cola de mullo,
  H5 pasa delante del filtro, porque decide qué versión de AP entra en la sección 35; H4, H2, H1 y H7 quedan detrás.
- **22 dic 21:10. La comparación de las 10 peores parte sola** al terminar el filtro de cada robot, si existe `data/ciclo/permiso_P10.txt` en esa máquina.
  Probado en el notebook de punta a punta con resultados inventados (582 tareas, 3 % de fallos simulados, todo se repuso).
- **22 dic 21:05. xi:** las tres validaciones cortas del binario R1 pasan delante de nuestras otras tandas. Un trabajo ajeno de 64 núcleos y 20 minutos espera
  desde el 20 de diciembre porque nuestras corridas llenan los dos nodos; entra solo cuando termine la reserva, el 24 a las 00:00. Avisado al autor.
- **22 dic 21:20. Sonda completa en los tres robots y revisión de literatura leída.** El control automático del paso se descarta con la regla escrita. Pista nueva de por
  qué AP pierde en Walker2d (recorta el cambio grande de pesos desde el inicio); se contrasta gratis con las 100 mezclas y con H6, reglas escritas antes. La revisión
  propone brazos nuevos para H1 y H4 (un menú corto fijo como rival); se deciden cuando termine la crítica del mismo flujo. Ninguna de las dos ha partido.
- **22 dic 21:21. Ant, último paso que faltaba:** las 10 corridas de xi con la mezcla de Optuna (semillas 701–705, trabajo 1328321) quedan en cola para el 24 de diciembre a las
  00:05, cuatro a la vez y con baja prioridad, para no quitarle lugar a las 100 mezclas. Las de mullo (706–710) terminaron.
- **22 dic 21:28. Binario R1 `VALIDADO` en xi en los tres robots** (igual bit a bit al de siempre en los modos viejos; reanudación idéntica). Para escribir
  `permiso_P10.txt` falta sólo leer H5.
- **22 dic 22:00. Crítica independiente de todo lo del día, leída y comprobada** (`config/res_critica.json`). Su probabilidad de que algún AOS, sin estado o con estado, supere en 10 % a la
  uniforme en Hopper o Walker2d es 0.25. Cambios que se aceptan: (1) el ×1.16 del AOS con estado en Hopper era la lectura más favorable; corregido aquí, en la sección 35 y en
  `CLAUDE.md`; (2) quinto brazo en Hopper, el AOS con estado partiendo de la uniforme; (3) H7 con semillas nuevas; (4) H1 y H4 fuera de la cola y H2 en dos pasos: con 10 semillas, un
  10 % real se ve 1 de cada 6 veces; (5) H8, el cambio temprano de mezcla, que se lee gratis; (6) la regla 5, porque «no pasar» no es lo mismo que «cerrado».
- **22 dic 22:00. Reglas de H8 y de la curva de costo escritas con 0 corridas del filtro terminadas** (comprobado en las dos máquinas a las 21:58). Programas nuevos: `analysis/azar100_etapas.py` y
  `analysis/azar100_critico.py`, probados con datos inventados.
- **22 dic 22:13. NEAT con las tasas estándar entra como línea base de la sección 35** (40 semillas por robot, sin brazos nuevos de AOS). Regla escrita y programa probado con datos inventados,
  con 0 corridas del filtro terminadas. `peores10.py` copiado a xi y mullo. La medida del peor robot sólo se puede repetir con semillas nuevas si entra el péndulo.
- **22 dic 22:20. Regla del AOS con estado «barato»** (entrenado con el gasto de Optuna) escrita antes de leer el filtro; programas `analysis/azar100_barato.py` y `peores10.py prueba <robot> --barato`,
  probados. `azar100_etapas.py --exportar` guarda además el número de especies, que ese modelo necesita.
- **22 dic 22:25. Sonda de 300 hijos completa y leída en Hopper y Walker2d:** elegir operador no paga en ninguna etapa; queda viva sólo la pista del arranque (H8).
- **22 dic 22:32 a 22:41. El autor autoriza usar mullo cuando esté vacío y sumar el péndulo.** El tope de hebras pasa a ser automático (`scripts_mullo_tope.py`: hasta 560 si nadie más usa la
  máquina; si alguien entra, baja solo y pone en pausa lo que sobra, nunca bajo 250). Entran el filtro del péndulo y la semilla 802 de Hopper, que en xi habría partido recién el miércoles.
- **22 dic 22:46 y 22:51. Cambio de rumbo del AOS con estado, pedido por el autor.** El crítico de árboles le parece «demasiado rebuscado». Quiere un AOS con estado «con sentido» y ya no exige que
  gaste menos que Optuna. Orden: (1) las 10 peores mezclas, sobre todo en el péndulo; (2) el AOS con estado simple; (3) buscar libremente una forma en que el AOS sea el protagonista de la tesis.
  Dos planes en estudio, todavía sin regla ni corridas: **plan T**, una tabla que se lee (filas: cómo está la red; columnas: qué grupo de operadores se refuerza) aprendida con un método de libro, con
  un gemelo sin estado al lado; **plan B**, los mismos métodos en todas las tareas MuJoCo de Gymnasium salvo los humanoides, para ver si alguna mezcla fija sirve en todas o sólo el AOS.
- **22 dic 22:57. El péndulo pasa al primer lugar de la cola de mullo**, con sus ramas de H6 (regla agregada a las 22:58 con 0 poblaciones corridas).
- **22 dic 23:05. La comparación de las 10 peores se parte en dos lanzamientos** (sección 35, mismas semillas y mismos brazos): lo que no usa el AOS sin estado parte apenas estén elegidas las 10; las
  corridas del AOS sin estado esperan a que se lea H5, que decide su versión. Comprobado: las dos partes juntas dan exactamente las mismas tareas que el lanzamiento único.
- **22 dic 23:10. Cuatro estudios en paralelo sobre los planes T y B** (datos viejos, diseño de la tabla, protagonista y literatura) y un revisor adversario al final. Ninguna corrida nueva se lanza por
  ellos hasta escribir su regla.
- **22 dic 23:25. Preparado mientras corren los filtros, sin lanzar nada:** (a) `scripts_bateria.sh` y `analysis/bateria.py`, la fase 0 de las otras cinco tareas de Gymnasium en la cola de mullo, probado
  entero con corridas de juguete (plan B; se lanza sólo si la crítica lo aprueba y con su regla escrita); (b) `analysis/azar100_aos.py`, las 100 mezclas con un AOS encima (plan C, 600 medias corridas);
  (c) `analysis/azar100_comun.py`, la pregunta gratis de las mezclas que sirven en los tres robots, con su regla a las 23:22; (d) el gráfico de antes y después con las corridas viejas
  (`results/figs_azar100/antes_despues_borrador.png`). Filtro a esta hora: 2 corridas de Hopper listas en xi, ninguna en mullo; no se leyó ninguna.
- **22 dic 23:30. El péndulo parte ya, sin esperar turno.** La cola de mullo ahora adelanta lo de más prioridad y el tope automático pone en pausa lo de menos (las 121 corridas de Walker2d del
  filtro que iban por la generación 1000 quedan en memoria y siguen después; no pierden nada ni cambian de resultado). Orden nuevo: ramas de H6 y H5 que ya corrían, filtro del péndulo y su segunda
  vuelta (`14y5a`, `14y5c`), ramas de H6 del péndulo (`14y5d1`), semilla 802 de Hopper (`14y5d2`), referencias del péndulo (`14y5d3`), comparación de las 10 peores del péndulo (`14y5e`) y al
  final Walker2d (`14za`). El péndulo tendría sus 10 peores hacia las 04:00 y no a las 08:00; Walker2d se corre unas horas, pero el final de todo no cambia, porque la máquina sigue llena igual.
- **23 dic 00:06. Tres de los cuatro estudios, leídos; sus números principales, recalculados.** (a) *¿Ayuda el estado?* En 5592 corridas viejas, elegir la columna según la fila no gana nada sobre usar siempre la misma: péndulo
  −0.6 s [−2.1, +0.6], Hopper +0.10 m [−0.32, +0.49], Walker2d 0.00 [−0.29, +0.44]. El tamaño de la red dice cuánto cuesta equivocarse, no qué columna es la mejor. (b) *Protagonista:* contar cuántas corridas fracasan
  (metodología, 35.1) y mostrar que elegir la mezcla a ciegas es una lotería. (c) *Literatura:* la línea base citable es la mezcla de NEAT 2002; la nuestra no es «la estándar». Aviso: el primer estudio miró, a las
  23:40, el nivel de las ramas de H6 a medio camino (no el examen). La regla de H6 no cambió después de eso.
- **23 dic 00:06. Regla de «cuántas corridas fracasan» escrita y controles en cola** (`14zt` a `14zv`, 240 corridas: «cargada a los pesos» y NEAT 2002, semillas 851–890).
- **23 dic 00:12. Por qué falla el AOS sin estado en Hopper y Walker2d** (80 y 70 corridas viejas de AP): no es por dañar la red, es porque parte lento. En la generación 750 ya caminaba más de 5 m el 65 % de las corridas
  con la uniforme y el 15 % con AP (Hopper); en Walker2d, 25 y 11 %. AP baja el cambio grande de pesos a 2 a 4 % desde el inicio y pone 30 a 60 % en borrar neuronas que no existen. Con el mismo nivel en g1500, en
  Hopper termina igual que la uniforme (+0.5 m [−0.6, +1.6]) y en Walker2d más abajo (−2.1 m [−3.2, −0.8]). Partir tarde arreglaría Hopper, no Walker2d. Las ramas sanas de H6 en Hopper y Walker2d pasan adelante
  en la cola (`14y5d1h`, `14y5d1w`).
- **23 dic 00:15. Piloto del regulador de tamaño en la cola** (`14y5b`, péndulo, 80 medias corridas; `14y5cz`, Hopper y Walker2d, 120), detrás del filtro del péndulo y de su segunda vuelta. Por dos minutos el piloto quedó
  delante del filtro por un error de nombre mío; las corridas del filtro quedaron en pausa y siguieron, sin perder nada.
- **23 dic 00:23. Sección 36 escrita** (las cien mezclas con un AOS encima; la uniforme con el AOS con estado simple contra Optuna y NEAT; y ese método como quinto brazo de las 10 peores), sin leer el filtro ni el piloto.
  Programas listos y probados con datos inventados: `analysis/azar100_aos.py` (`ap`, `tamano`, `equilibrada`, `comparar`) y `analysis/peores10.py prueba <robot> --tamano` y `--tamano-uniforme`.
- **23 dic 00:27. El tamaño avisa temprano** (corridas viejas): predicción 4 agregada arriba y a `analysis/azar100_tamano.py`.
- **23 dic 00:28. Cambio de orden en la cola de mullo.** La semilla 802 de Hopper (`14y5d2`) y la comparación del péndulo pasan delante de las ramas de H6 que quedaban (`14y5d1*` se llaman ahora `14y6a` a `14y6d`): lo primero
  son las 10 peores de los tres robots. Nada se perdió.
- **23 dic 00:34. Tablas sorteadas en la cola** (`14y5z_TABLAS`, 243 medias corridas, metodología 37): el AOS con estado aprende su propia tabla, y las mismas corridas dicen si hace falta mirar el estado y qué saca Q-learning
  tabular. Va detrás de la comparación del péndulo y delante de lo que queda de H6 y del filtro de Walker2d, que se atrasa unas 3 horas. No depende del piloto: si el termostato escrito a mano falla en Hopper o Walker2d, aquí se
  ve si alguna otra respuesta al tamaño sirve. `scripts_ciclo.sh` tiene una opción nueva, `# ocultas: N`.
- **23 dic 00:38. Trabajo relacionado con el estado «tamaño de la red»** anotado arriba (Green 2004, AGENT 2022, control de tamaño en programación genética). El antecedente directo es Green 2004; AGENT, el más parecido
  por título, cambia cuánta mutación hay y no cuál operador.
- **23 dic 00:43. Listo para leer, sin haber leído nada nuevo:** (a) `analysis/azar100_afinar.py`, a cuántas pruebas de afinado equivale un AOS (regla arriba, 00:40); (b) `peores10.py leer` y `fracasos.py leer` aceptan el AOS con estado
  simple como tercer AOS (intervalo de 98.3 %; el otro pasa a llamarse «AOS con estado (árboles)»); (c) la figura de la tabla aprendida. Todo probado con datos inventados.
- **23 dic 00:57. Empates en el cruce (sección 38 de la metodología), regla escrita con 0 corridas.** Binario `build/neat_snn_R2` = R1 más la opción `--tie-rule chica`; código en `~/aoSNN_r2src` de mullo (no borrar mientras corra).
  `data/ciclo/EMPATES_uni.txt` (20 corridas) y `data/ciclo/EMPATES_malas.txt` (20).
- **23 dic 01:03. La forma de la red explica casi todo lo que separa a una mezcla de otra** (corridas viejas; puntos 4 a 7 de «Por qué tiene sentido mirar el tamaño»). Predicción congelada para las 100 mezclas, regla arriba.
  En la cola: `14y5a9_EMPATES_uni` y `14y5a9_EMPATES_malas` (40 corridas enteras del péndulo; pausaron 27 del piloto).
- **23 dic 01:21. El AOS con estado simple cambia de forma: ahora es una tabla sin memoria.** Defecto encontrado en el termostato: sus correcciones se acumulan y no se deshacen. La sección 37 (tablas sorteadas) se rehízo antes de que
  partiera ninguna de sus 243 corridas, y el piloto suma un tercer brazo con la tabla escrita a mano (100 corridas). Comprobado en mullo: con la red crecida la mezcla da 0.103 a agregar neurona y 0.308 a borrar, y al volver a su tamaño regresa a 0.205
  y 0.205. En los ensayos con datos inventados, quedarse con la respuesta de mejor promedio saca tablas iguales o mejores que exigir un intervalo sobre 0 (`logs/diseno_aos_estado_23dic/regla_tabla/`), y así quedó la regla.
- **23 dic 01:20. Orden nuevo en la cola de mullo**, según lo que pidió el autor (primero las 10 peores): filtro y segunda vuelta del péndulo, H6 en el péndulo (barata: 180 cuartos de corrida), semilla 802 de Hopper, comparación del péndulo, filtro de
  Walker2d, tablas sorteadas (`14zd5`), lo que queda de H6 en Hopper y Walker2d, piloto en esos dos robots y comparación de Walker2d. Antes Walker2d esperaba detrás de H6 y de las tablas, y es la cadena más larga.
- **23 dic 01:26. Brazo de rescate en la cola** (130 cuartos de corrida; regla arriba, «Un rescate necesita saber parar»): péndulo `14y5d1z`, Hopper `14y9h`, Walker2d `14y9w`, y la red sana de esos dos en `14zd5h2` y `14zd5w2`. Para poder leerlo, las ramas de H6
  que faltaban en Hopper y Walker2d (uniforme, ajustar y AOS sin estado en las redes dañadas) suben a `14y9h2` y `14y9w2`, detrás de la comparación del péndulo y delante del filtro de Walker2d (lo atrasa unas dos horas y media).
- **23 dic 01:30. Los programas de las secciones 35 y 36 ya no dependen de cuál AOS con estado simple gane.** Se elige una vez en `data/politica/elegida.txt` (`rescate`, `termostato` o `tabla <cinco cifras>`, y su gemela sin estado), y de ahí lo toman `azar100_aos.py prueba simple|gemela` y
  `peores10.py prueba <robot> --simple|--simple-uniforme` (antes `tamano`). Lo demás de `peores10.py` da exactamente los mismos archivos que antes (13 comparados). Copiados a mullo y xi.
- **23 dic 01:30. Tamaños del piloto a medio camino, péndulo (medianas; sin leer niveles ni exámenes).** Neuronas y conexiones, en veces las iniciales, entre g2625 y g3745: gemela sin estado («equilibrada»), 1.0 a 1.3 y **0.3 a 0.5**; termostato, 1.0 y **1.0 a 1.15**; tabla con dosis
  relativa, 1.0 a 1.2 y **0.5 a 0.8**. O sea: emparejar la mezcla una vez no mantiene la forma de la red, y la dosis relativa de la tabla se queda corta con las conexiones. La tabla de rescate, con dosis fuerte, recién parte. Programa: `/tmp/tallas.py` de mullo, copiado en
  `neat-snn/logs/diseno_aos_estado_23dic/tallas.py`.
- **23 dic 01:43. Otras malas configuraciones (sección 39 de la metodología), regla escrita con 0 corridas.** Idea: la uniforme anda bien sólo porque nuestra lista de operadores está balanceada. Con los operadores del NEAT original (ninguno borra) o partiendo
  de una red rala (FS-NEAT), debería fallar por la misma razón que las mezclas malas, y el mismo AOS con estado debería protegerla. `data/ciclo/MALCONF.txt` (240 medias corridas), `data/portafolios/sin_borrar.txt`, `data/politica/malconf/`, lectura
  `analysis/malconf.py`. Reemplaza a H2, que no había partido. Si resulta, la frase de la tesis deja de ser «rescata mezclas malas» y pasa a ser «con un AOS que mira la forma de la red, NEAT deja de depender de cómo se lo configure».
- **23 dic 01:43. El rescate grande a mitad de corrida queda en espera.** La idea era tomar las corridas del filtro que van mal en g3750 y continuarlas con cada método. Pero hay una alternativa más simple que cualquiera propondría: botar la corrida y partir de nuevo con
  una mezcla buena, que con la mitad que queda ya llega al nivel sano. Para mostrar que hace falta un estado basta el brazo de rescate de H6. Se retoma sólo si ese brazo pasa y además deja la corrida sobre ese nivel.
- **23 dic 01:56. Mecanismo de la sección 39 comprobado en mullo antes de encolarla** (una semilla, 600 generaciones; sólo tamaños). Red rala: el AOS con estado lleva a Hopper de 6 a 104 conexiones (la completa tiene 132) y ahí deja de crecer; al péndulo, de 2 a 38 en la generación
  150, y después oscila entre 17 y 48 (la completa tiene 36). Sin operadores que borren: la red crece hasta la primera decisión (generación 75) y se detiene, en 27 neuronas y 66 conexiones en el péndulo (parte con 20 y 36) y en 33 y 201 en Hopper (28 y 132). Se
  encola al leer H5, porque el brazo del AOS sin estado lleva la corrección si H5 la adopta. Lectura del piloto lista: `analysis/piloto_lectura.py` (`exportar` en mullo, `viejas` y `leer` en el notebook).
- **23 dic 01:58. Sonda en poblaciones dañadas en la cola** (`14y5d1y`, 180 sondas; regla arriba, «Una red dañada, ¿desperdicia hijos?»). Es barata y daría el porqué de que la forma importe. `scripts_sonda_operadores.sh` tiene una opción nueva, `MEZ`.
- **23 dic 02:31. El rival sin estado en la cola** (sección «La red inicial es una esquina»): `14y5b4_PILe_idp` (50), `14zd6b_PILe` (80), y `reparar` en las redes dañadas de H6, `14y5d1zz`, `14y9h3` y `14y9w3` (60 cuartos de corrida).
- **23 dic 02:45. NEAT sin robot.** Se agregó un entorno donde el puntaje es un número al azar (`neutro_<observaciones>_<salidas>`, `src/env_neutro.cpp`): una corrida completa tarda segundos y sirve para saber qué forma le da una mezcla a la red cuando nadie la guía. Contra las 55
  mezclas ya corridas en robots, las redes quedan casi iguales: en la generación 1000 se explica el 97 % de las diferencias en neuronas y el 78 % en conexiones; en la 3750, el 92 y el 74 % (correlaciones 0.96 y 0.93). Donde se apartan es en las redes más peladas: con robot quedan más conexiones
  que sin él, o sea, ahí la selección sí defiende las últimas. **El tamaño de la red lo decide la mezcla, no el robot.** Programas y datos en `logs/diseno_aos_estado_23dic/neutro/`.
- **23 dic 02:53. El AOS con estado que aprende solo, en la cola** (sección de las 02:46): `14y5b5_PILf_idp` (40), `14zd6c_PILf` (60) y en las redes dañadas de H6 `14y5d1zzz`, `14y9h4` y `14y9w4` (60 cuartos de corrida). Binario `build/neat_snn_R3`, comprobado en los tres robots: los modos viejos
  salen idénticos a R1, y el nuevo da lo mismo entero que cortado y reanudado. Fuentes en `~/aoSNN_r3src` de mullo (no borrar mientras corra). Sin robot y desde las 100 mezclas al azar, mantiene la red en su zona el 91 % de las generaciones en el péndulo, el 99 % en Hopper y el 100 % en Walker2d; lo más
  que se sale es a 1.3 veces las neuronas, en el péndulo, con mezclas que casi no traen con qué borrar.
- **23 dic 02:56. Sección 39 enmendada antes de lanzar** (el AOS con estado que aprende solo, con el mismo comando siempre, y el rival sin estado) y preferencia agregada en la 36. `scripts_ciclo.sh` acepta «# binario:» en la cabecera. Lectores `piloto_lectura.py`, `h6_estado.py --rescate` y `malconf.py` puestos al
  día y probados con datos inventados.
- **23 dic 02:58. Orden de la cola en Walker2d y Hopper**: primero el piloto del AOS que aprende solo (`14zd5a_PILf`), después el rival sin estado (`14zd5b_PILe`), la red sana de H6 (`14zd5h*`, `14zd5w*`), el resto del piloto (`14zd6` a `14zd8`) y al final las tablas sorteadas (`14zd9_TABLAS`). Sólo cambié
  nombres de archivos que no habían partido. **El AOS con estado simple de la tesis queda elegido desde ahora, antes de leer nada: `aprende`**; termostato, tabla y rescate son comparación.
- **23 dic 03:00. Descuido, anotado para que conste:** al revisar que el piloto corriera bien vi la columna de puntaje de entrenamiento de tres corridas sin terminar (semilla 1361, péndulo). No la usé para decidir nada; la elección de las 02:58 ya estaba hecha. Desde ahí, en las corridas que
  están andando sólo se miran tamaños.
- **23 dic 03:03 a 03:28. La cuenta del tamaño y por qué se cumple** (puntos 17 a 23 de «Por qué tiene sentido mirar el tamaño de la red»): neuronas ocultas = (probabilidad de agregar − probabilidad de borrar) × generaciones; en redes chicas la frenan las especies, no la tarea; en neat-python sale lo mismo;
  borrar neuronas al final no arregla la red; y en las campañas de octubre y noviembre el AOS sin estado sacó más ventaja donde la red de NEAT estándar se infló más. Nada de esto usa exámenes nuevos. Datos: `results/ley_tamano.csv`, `results/ley_tamano_sin_tarea.csv`; figura
  `results/figs_azar100/ley_tamano.png`; evidencia en `logs/diseno_aos_estado_23dic/{neutro,amplios,lesion,historia}/`.
- **23 dic 03:24. Tamaños del piloto en el péndulo** (medianas desde la generación 300, neuronas y conexiones en veces las iniciales; sin leer niveles): `aprende` 1.09 a 1.15 y 0.82 a 1.14, o sea, se queda en el borde de su zona, como está diseñado; `reparar` 1.00 y 1.06; `cuidar` 1.04 y 1.08 a 1.13.
- **23 dic 03:34. Empates en el cruce, leída (sección 38.1 de la metodología): no explican lo mal que rinde la uniforme en el péndulo.** Con la regla del código original, 14.9 s; con la nuestra, 14.1 (razón 1.05 [0.69, 1.66], 20 semillas). El péndulo no se repite. De paso sale una prueba limpia de que lo que
  importa es la forma de la red: la regla original evita que se infle (25 neuronas en vez de 406) pero la deja con 13 conexiones de 36, y el nivel es el mismo. Dos deformaciones contrarias, igual de malas, como decía la recta congelada.
- **23 dic 03:45. Revisión crítica del diseño del AOS con estado simple**, aplicada antes de leer el piloto, H6, H5 y el filtro (sección «El rival más simple: no tocar la estructura»; metodología 35, 36, 37 y 39). En la cola de mullo: `14y5b6_PILg_idp` (40), `14y5b7_PILh_idp` (40), `14zd5c_PILg` (60) y `14zd5d_PILh` (60).
  Fuera de la cola, en `logs/cola/retiradas/`: `14zd6_PILc`, `14zd7_PILb`, `14zd8_PILd` y `14zd9_TABLAS`. Las ramas de H6 que faltaban en Hopper y Walker2d (`14zd5r*`) quedan detrás del piloto, y así el filtro de Walker2d pasa adelante. Miradas tempranas que hay que declarar en la tesis: niveles parciales de
  H6 (22 dic, 23:40, un agente de diseño), cuatro niveles del piloto (01:21) y tres puntajes de entrenamiento (03:00).
- **23 dic 03:58. Sonda en poblaciones dañadas, leída** (180 sondas; resultado bajo su regla): la red inflada desperdicia 17 hijos más de cada 100 que la uniforme [15, 20]; la pelada no desperdicia más, pero a igual nivel le cuesta más mejorar en el péndulo y en Hopper.
- **23 dic 04:01. Sección 40 de la metodología, «Tamaño a pedido», escrita con 0 corridas**: el AOS con estado mantiene la red del tamaño que se le pida (0.12, 0.25 y 0.5 veces las conexiones; 2 y 4 veces las neuronas). Sirve para probar si el tamaño es la *causa* del nivel, porque la mezcla de debajo es siempre la misma, y le da al AOS un uso que una mezcla fija
  no tiene. `data/ciclo/PEDIDO.txt` (150 medias corridas), lectura `analysis/pedido.py`, binario R4 (`--forma-n-lo`, `--forma-hijo`), fuentes en `~/aoSNN_r4src` de mullo (no borrar mientras corra). Sin robot, con los mismos argumentos que antes, R4 = R3 bit a bit (6 modos) y la corrida cortada y reanudada es idéntica (3 casos).
- **23 dic 04:04. Predicción sin robot de las 100 mezclas del péndulo, registrada** antes de que el filtro elija las 25 peores (sección de arriba). Las de Hopper y Walker2d, apenas terminen sus dos últimas corridas sin robot.
- **23 dic 04:07. Predicción sin robot de Hopper y Walker2d, registrada** (sección de arriba).
- **23 dic 04:08. Cuántas mezclas fijas pueden mantener un tamaño pedido, sin robot: ninguna.** De las cien mezclas al azar, 0 mantienen la red a menos de 15 % de alguno de los cinco tamaños de la sección 40 durante el 80 % del tiempo, en ninguno de los tres robots. El AOS con estado, partiendo de las mismas cien: 100 de 100 en Hopper y en Walker2d con 0.12, 0.25 y 0.5 veces
  las conexiones; en el péndulo 100, 74 y 47, porque ahí lo pedido son 18, 9 y 4 conexiones y una sola ya se sale del 15 %. Datos en `logs/diseno_aos_estado_23dic/neutro/pedido/`.
- **23 dic 04:16. Tamaño a pedido sin robot, 2 veces las neuronas:** el AOS con estado (primera versión) lo mantiene desde las cien mezclas; con 4 veces, corrida terminada a las 04:53. Datos en `logs/diseno_aos_estado_23dic/neutro/pedido/`.
- **23 dic 04:30. Motor rápido (binario R5), mismos números bit a bit** (metodología, sección 41). La cola de mullo lo usa en todo, y Ant desde las 04:46. El péndulo pasa a costar minutos.
- **23 dic 04:50. Piloto del péndulo leído** antes de que corran Hopper y Walker2d (sección de las 05:16): `aprende` llega a 0.90 del nivel sano y las mezclas corregidas a mano a 1.02–1.05. De ahí sale la segunda versión, `mantiene`. Hay que decirlo en la tesis: se diseñó mirando ese piloto.
- **23 dic 05:07. Hopper pasa completo a mullo** (sección 34 de la metodología). La semilla 801 de xi se deja terminar como repetición independiente y no entra en ninguna elección. En xi se cancelaron el coordinador, las referencias y la semilla 802, todo nuestro. Los tres robots siguen solos con `scripts_azar100_cola.sh`.
- **23 dic 05:07. Orden de la cola de mullo:** péndulo (segunda vuelta, piloto de `mantiene` y comparación de las 10 peores), filtro de Hopper (802 y 801), referencias, segunda vuelta de Hopper (`14y7`), filtro de Walker2d (`14za`), pilotos en Hopper y Walker2d (`14zd5`), las 10 peores de Hopper (`14zd6`) y de Walker2d (`14ze`), tamaño a pedido (`14zr`), resto de
  H6 (`14zs5`), controles (`14zt` a `14zv`) y H7.
- **23 dic 05:08. Primera vuelta del filtro del péndulo, leída con las reglas escritas** (200 medias corridas, 0 fallos). Las cien mezclas promedian 18.4 s, la mediana es 17.7, la peor 2.0 y la mejor 39.3; las 25 que siguen promedian 3.6 s.
  - *La forma de la red explica casi todo.* La recta congelada con corridas viejas predice el examen de las cien con correlación +0.85 [0.79, 0.89]; de lo que separa a las mezclas sin contar el azar (70 %), explica todo [86, 100]. Pasa (se pedía más de 50 %). Ajustada de nuevo con las cien mezclas da casi los mismos números:
    0.84, −0.48, +0.31 y −0.24, contra 0.86, −0.50, +0.29 y −0.25 de la congelada.
  - *Se predice sin correr el robot.* La predicción registrada a las 04:04 (NEAT con puntaje al azar más la recta) da correlación +0.80 [0.71, 0.87] y explica 91 % de lo no azaroso [71, 100]. Pasa. Restar las probabilidades de agregar y borrar neurona, sin simular nada, sólo da +0.30; conexiones, +0.69.
  - *Fuera de su tamaño terminan 69 de las cien*, con 12.9 s contra 30.6 de las que lo conservan (×2.37 [1.98, 2.89]). De las 10 peores de esta vuelta, las 10. Pasa (se pedían 8).
  - *Aviso temprano.* En la generación 750, de cada 100 corridas con la red fuera de su tamaño terminan mal 62, y 8 si está en su tamaño (+54 [41, 66]). Pasa.
  - *Exploratorio.* Crecer no es malo por sí solo: hay mezclas que llevan la red a 6 o 7 veces las neuronas con 16 a 24 veces las conexiones y rinden 33 a 38 s. Lo que daña es agregar neuronas sin agregar conexiones, o perderlas. Figuras: `results/figs_azar100/prediccion_sin_robot.png` y `tamano.png`.
- **23 dic 05:16. Piloto de `mantiene` en el péndulo, en la cola** (`14y5b8_PILm_idp`, 40 medias corridas, binario R6). En la comparación de las 10 peores entran las dos versiones del AOS con estado simple, en los tres robots.
- **23 dic 05:24. En la comparación de las 10 peores van cuatro AOS** (AOS sin estado, AOS con estado de árboles y las dos versiones del simple), y por eso el intervalo pasa a 98.75 % en lo que se compara con NEAT estándar. Precisión escrita en la sección 35 con 0 corridas de la comparación.
- **23 dic 05:32. Más hebras a las nueve corridas más lentas** de la segunda vuelta del péndulo (redes de 530 neuronas): 10 en vez de 2, desde su punto de control. El resultado no depende de las hebras (comprobado con 2, 5 y 10).
- **23 dic 05:34. Binario R6 validado en los tres robots** (`results/motor_rapido/prueba_R6_*.log`) y piloto de `mantiene` en Hopper y Walker2d en la cola (`14zd5a2_PILm`, 60 medias corridas).
- **23 dic 05:37. Secciones 42 y 43 de la metodología, escritas con 0 corridas:** NEAT tal como se usa, con y sin AOS; y si lo que infla la red es la población chica o la corrida larga. Precisiones a las secciones 36, 39 y 40: el péndulo corre primero, con las dos versiones; en Hopper y Walker2d, sólo la elegida con el piloto.
- **23 dic 05:44. Las cien mezclas con el AOS con estado encima, en el péndulo, en la cola** (`14y5ai_CIEN_simple` y `14y5aj_CIEN_mantiene`, 400 medias corridas; esperan a que termine el piloto de `mantiene` y van detrás de la comparación de las 10 peores).
- **23 dic 05:44. Ant en mullo:** terminó la sesión original del camino 2; las 21 corridas que quedan siguen con el motor rápido (`ANT_R5`).
- **23 dic 05:52. xi cambia de trabajo.** Se cancelaron las 58 corridas de la semilla 801 de Hopper que quedaban ahí (eran una repetición que no entra en nada; 43 terminaron y las demás se pueden seguir desde su punto de control). A 10 s por generación les faltaban 4 a 10 horas. En su lugar xi corre dos pruebas que se leen solas, en una máquina y con
  todos sus brazos: `MALCONF` en el péndulo (sección 39) y `HORIZONTE` (sección 43), con el binario R6 compilado ahí y su batería.
- **23 dic 05:53. Orden nuevo de la cola de mullo:** segunda vuelta del péndulo; las 10 peores del péndulo; las cien mezclas con el AOS con estado (`CIEN`); NEAT estándar con y sin el AOS con estado (`USUAL`); filtro de Hopper; filtro de Walker2d; segundas vueltas; NEAT 2002, tamaño a pedido y referencias; pilotos en Hopper y Walker2d; las 10 peores de Hopper y de
  Walker2d; resto de H6. Medido con la máquina llena, media corrida cuesta 2 horas-hebra en el péndulo, 7.5 en Hopper y 9.5 en Walker2d; en total quedan unas 24 000, algo más de dos días de mullo.
- **23 dic 05:54. Cota inferior de los gráficos, medida:** examen de la mejor de las 20 redes iniciales, 40 semillas: 0.7 s en el péndulo, 0.7 m en Hopper y 0.2 m en Walker2d.
- **23 dic 06:06. El tamaño de la red de Ant, calculado sin correr el robot, calza con el de verdad** (punto 25). Sección 44 de la metodología, escrita con 0 corridas: el AOS con estado simple en Ant, que no se usó para diseñarlo.
- **23 dic 06:06. Las cinco baterías de los binarios R5 y R6 en xi, aprobadas** en los tres robots (`results/motor_rapido/xi_*.log`).
- **23 dic 06:08. Cambio de orden en mullo:** los pilotos de las dos versiones del AOS con estado en Hopper y Walker2d pasan delante del filtro de Walker2d (`14y8a`, `14y8b`; no habían partido). De ellos depende qué versión corre en cuatro secciones, y cuestan unas dos horas.
- **23 dic 06:14. Las 10 peores mezclas del péndulo, elegidas por el programa** (6 semillas a media corrida, 0 fallos): m092 m007 m056 m086 m097 m001 m024 m058 m034 m050. Promedian 2.6 s (Optuna 36.4, red sin evolucionar 0.7). Gráfico con las dos cotas: `results/figs_azar100/cien_mezclas.png`.
  - *Predicción sin robot:* de las 10, 6 estaban entre las 10 predichas y las 10 entre las 25 predichas. Restar las probabilidades de borrar y agregar conexión también las ubica bien (7 y 9); las de neurona, no (0 y 0).
  - *Qué tienen en común:* borran conexiones el 28 % de las veces y agregan el 3 % (promedio de las cien: 9 y 9). En la generación 375 ya les quedan entre 0.14 y 0.70 de sus conexiones, 0.35 en promedio. Después, cuatro siguen peladas (0.11 a 0.28 veces las conexiones), tres se inflan sin control (14 a 27 veces las neuronas) y tres quedan entre medio.
  - *Terminan fuera de su tamaño las 10.* Las reglas de la forma pasan igual que en la primera vuelta.
  - La comparación con los AOS partió sola a las 06:13 (`P10`, `P10sim`, `P10sim2`, `P10ref`; 330 corridas enteras). El AOS sin estado espera la lectura de H5.
- **23 dic 06:16. Dos archivos de la cola cambian de nombre** para que la comparación de las 10 peores no los deje en pausa cuando les faltaban pocas corridas: `14y4z_PILm_idp` (antes `14y5b8`) y `14y4y_H6_inflada_idp` (antes `14y5d1`). También se cerraron dos corridas de humo mías que habían quedado vivas desde las 03:38.
- **23 dic 06:34. H5 leída (30 de 30, 0 fallos).** AP con el defecto corregido / AP de siempre, 10 semillas pareadas: péndulo ×0.85 [0.67, 1.00], Hopper ×0.91 [0.65, 1.30], Walker2d ×0.96 [0.72, 1.26].
  1. La corrección funciona: los hijos con operador suben de 10.6, 12.5 y 16.3 por generación a 18.7, 18.6 y 18.7.
  2. *No se adopta.* El programa de lectura, escrito antes, marca el péndulo con el intervalo entero bajo 1. Queda en el filo: con un millón de remuestreos el tope es 1.0006. Se deja como está por dos razones que no dependen de ese decimal: el AP de siempre es el de toda la fase 1, y es el rival más duro en los tres robots.
  3. De la fase 1 no cambia nada. Para quien pregunte por el defecto: AP dejaba sin operador a 13 a 44 de cada 100 hijos, y arreglarlo no lo mejora en ningún robot.
  El AOS sin estado entró a la comparación de las 10 peores del péndulo a las 06:35 (`14y5ae2_P10ap_idp`, 50 corridas), y también partieron o quedaron en cola sus brazos de las secciones 39 (xi, 1328482) y 42 (`14y5al_USUALa_idp`).
- **23 dic 06:34. Segunda versión del AOS con estado simple en el péndulo (piloto, 40 de 40, 0 fallos).** Examen desde la uniforme y las aleatorias 1, 3 y 4: 35.3, 36.4, 32.3 y 34.3 s (la mezcla fija de siempre, a media corrida: 13.7, 3.4, 7.3 y 5.7). Promedio 1.02 del nivel sano, lo que se había predicho (1.0); la primera versión, 0.90
  (diferencia +0.12 [0.04, 0.23]). Fracasa 1 corrida de 40, desde la aleatoria 3. La red termina con 1.1 veces las neuronas y 1.0 las conexiones en las cuatro partidas. *Las mezclas fijas corregidas hacen lo mismo en este robot:* sin estructura 1.02, `cuidar` 1.04, `reparar` 1.05. La regla de adopción espera a Hopper y Walker2d. *Agregado a las 11:59:* esas fracciones son de los 34.0 s que se usaban entonces; con los 36.4 s definitivos (Optuna, 40 semillas) bajan todas 7 %: `aprende` 0.84, `mantiene` y sin estructura 0.95, `cuidar` 0.97, `reparar` 0.98. Las diferencias entre brazos no cambian de signo ni de decisión.
  La variante con Q-learning tabular, completa: 0.92, igual que la primera versión (−0.02 [−0.09, +0.05]).
- **23 dic 06:39. ¿Y si el tamaño se cuida al elegir padres? (sección 45 de la metodología, 0 corridas en robots).** Es el rival que pediría cualquier lector: castigar el tamaño en el fitness. Sin robot, un castigo moderado casi no hace nada, porque las 20 redes de una población son casi del mismo tamaño (desvío de media neurona y una a dos conexiones, medido en 200
  medias corridas del filtro y 24 grupos de corridas viejas). Uno que manda sobre el fitness (λ = 100) sí lo cuida, 98 a 100 % del tiempo. *Corrige lo que yo iba a escribir a las 06:29, «sólo los operadores pueden cuidar el tamaño»: es falso; la selección también puede, si el tamaño pasa por delante del fitness.* Falta saber cuánto cuesta con el robot:
  80 medias corridas del péndulo en la cola (`14y5ah_TALLA_idp`), con las partidas y semillas del piloto y el binario R7 (R6 más la opción `--talla`; batería del péndulo aprobada).
- **23 dic 06:41. Elegir la mezcla sin correr el robot** (arriba, en la parte de la predicción): en el péndulo, las 10 mejor puestas promedian 31.8 s contra 18.4 de las cien. Regla escrita para Hopper y Walker2d, que no se han leído.
- **23 dic 06:51. Sección 38 cerrada:** en las aleatorias 1 y 3 la regla de empates del código original tampoco cambia nada (0.90 [0.59, 1.30] y 1.16 [0.58, 2.54]).
- **23 dic 06:53. ¿Es cosa de las neuronas de pulsos? (sección 46, 0 corridas).** Binario R8: R7 más la opción `--neuronas tasa`, la misma red con neuronas que entregan una tasa en vez de pulsos. En el notebook, con la opción apagada da lo mismo que R7. En la cola, la calibración de la ganancia (`14y5ah_TASAcal`, 60 corridas cortas), detrás de la comparación de las 10 peores.
- **23 dic 07:01. Lo que gana un AOS depende de cuánto le arregla el tamaño a la red** (punto 26 de «Por qué tiene sentido mirar el tamaño de la red»; corridas viejas).
- **23 dic 07:02. H6, preguntas 1 y 4: ~~la mezcla que conviene depende de cómo está la red~~ la ventaja de podar sobre agregar es mayor en la red inflada que en la pelada** (título corregido a las 11:51; ver «Corrección» al final de esta entrada). Poblaciones de la generación 1875 dañadas de dos formas, 1875 generaciones más, 10 semillas, 0 fallos.

  | robot | red inflada: podar − crecer | red pelada: podar − crecer | contraste | intervalo de 99 % |
  |---|---|---|---|---|
  | Hopper | +1.7 m (8.4 contra 6.7) | −1.1 m (7.1 contra 8.2) | **+2.8 m** | [+0.4, +5.4] |
  | Walker2d | +3.8 m (10.9 contra 7.1) | −0.6 m (9.1 contra 9.7) | **+4.4 m** | [+1.5, +7.3] |
  | Péndulo | +4.3 s (18.5 contra 14.2) | −0.1 s (2.1 contra 2.2) | +4.4 s | [−1.0, +11.3] |

  1. *Pregunta 1, sí:* pedía el intervalo de 99 % sobre 0 en Hopper o en Walker2d, y pasa en los dos. ~~Se escribe: «una red inflada y una pelada piden mezclas distintas».~~ Es la primera vez que en esos dos robots la ventaja de un operador sobre otro cambia con algo que se puede ver durante la corrida. Son sólo dos mezclas de origen: falta repetirlo con más.
  2. *En el péndulo no decide* con 10 semillas. Como manda la regla, se agregan 10 (891–900) y se lee con el de 95 %. Entre las cuatro mezclas de H6 conocer el estado no vale nada ahí (−0.7 s [−1.6, +0.3]): la uniforme es casi la mejor en los tres tipos de red.
  3. *Pregunta 4, sí:* con la mezcla de Optuna entre las opciones, elegir según la red vale 2.8 s por red [0.2, 4.2] más que usar Optuna siempre. Todo viene de la red inflada: ahí volver a Optuna da 11.9 s y la uniforme 21.5 (9 de 10 semillas; +9.6 s [4.1, 15.6]). En la sana y en la pelada Optuna es la mejor (26.3 y 22.4 s; la uniforme, 12.2 y 2.3).
     La regla escrita dice qué sigue: «un AOS con estado puede superar a Optuna en un rescate, y ésa es la comparación que se arma después».
  4. *Pregunta 3, péndulo:* el AOS sin estado (AP) no rescata en 1875 generaciones: 13.5 s en la inflada (la uniforme, 21.5) y 3.8 en la pelada (Optuna, 22.4).
  5. *Falta en Hopper y Walker2d* el valor del estado (pregunta 2) y la prueba de rescate, o sea, si un AOS con estado aprovecha esto mejor que la mejor mezcla fija. Sus brazos pasan delante del filtro de Walker2d.

  **Corrección (11:51).** Un segundo programa rehízo H6 desde las corridas crudas: los números salen iguales, pero la frase decía de más.
  - *La regla de las 20:55 pedía dos cosas* para escribir «piden mezclas distintas»: el contraste y que conocer el estado valga 0.5 m o más. Lo segundo no está medido en Hopper ni Walker2d (faltan las corridas de la uniforme, que están en la cola), y en el péndulo es cercano a 0. **Lo que se puede decir: podar ayuda a una red inflada y deja de ayudar a una pelada; la ventaja de podar sobre agregar es 2.8 m mayor en Hopper y 4.4 m mayor en Walker2d con la red inflada.**
  - *Red por red* (podar menos agregar, 95 %): inflada +1.7 m [−0.3, +3.7], +3.8 [+1.4, +6.2] y +6.4 s [+3.0, +9.8] (Hopper, Walker2d, péndulo); pelada −1.1 [−2.3, +0.1], −0.6 [−1.9, +0.7] y 0.0 [−0.3, +0.3]. En la pelada agregar no gana en ningún robot, y tampoco la repara: la infla.
  - *El intervalo de 99 % por remuestreo con 10 semillas es más angosto de lo que dice.* Con la t pareada, Hopper [+0.1, +5.5] y Walker2d [−0.3, +9.1]: claro al 95 %, en el borde al 99 %. La prueba exacta de signos da p 0.016 y 0.020.
  - *El examen es del mejor campeón encontrado después del cambio,* no del nivel al que llega la población. Con la curva reservada (g3000 a g3750) el contraste es +6.1 m [+3.1, +9.2] y +8.6 m [+5.8, +11.3], y +1.6 s [−2.1, +5.2] en el péndulo.
  - *Es una sola mezcla de origen por tipo de red.* Se repite con 10 de cada tipo en H6b (más arriba, en las reglas).
  *Mirada anticipada que hay que declarar:* a las 06:40 le pedí la ayuda a este programa y, como no la tiene, imprimió los promedios de la tabla (Hopper y Walker2d completos, el péndulo con 59 de las 60 corridas de la red inflada). Entre esa hora y las 07:02 no cambié ninguna regla ni lancé nada que dependiera de ellos. La parte del rescate (`--rescate`) no se ha mirado.
- **23 dic 07:05. Un brazo más en el rescate de H6, antes de mirar ninguno:** `mantiene`, la segunda versión del AOS con estado simple (`data/ciclo/mantiene/H6_{inflada,pelada}.txt`, 60 corridas, 0 al escribir esto). Con tres brazos con estado, el intervalo de cada uno contra la mejor mezcla fija pasa de 97.5 a 98.3 %. El resto de la regla no cambia, y se mira una
  sola vez, con los tres robots completos.
- **23 dic 07:09. Rescate a mitad de la carrera (sección 47 de la metodología, 0 corridas), en la cola del péndulo** (`14y5d4_RESCATE_idp`, 350 medias corridas). Es lo que pide la regla de H6 después de la pregunta 4. Parte de lo que dejaron las 25 peores mezclas en la generación 3750 (mirando sólo tamaños: 72 de sus 100 redes infladas, 26 peladas) y prueba siete cosas: seguir igual, repartir parejo, cambiar a la
  mezcla de Optuna, cambiar a una fija que empuja hacia la red inicial, poner el AOS sin estado, poner el AOS con estado simple, y cambiar a Optuna con el AOS con estado encima. Al lado va el rescate más simple de todos: empezar de nuevo con lo que queda. En Hopper y Walker2d corre sólo si la lectura del rescate de H6 da señal.
- **23 dic 07:09. Binario R8 `VALIDADO` en mullo** contra R7 en los tres robots (`results/motor_rapido/prueba_R8.log`): con neuronas de pulsos da los mismos números bit a bit. La sección 46 puede correr.
- **23 dic 07:09. Sección 48 escrita (0 corridas): la tabla de la tesis con el AOS con estado simple y con AP**, en las mismas semillas y la misma máquina que el de árboles, los dos caminos y los tres robots (580 corridas enteras). Espera la regla de adopción y va después de las 10 peores.
- **23 dic 07:29. Dos cosas nuevas mientras termina el péndulo.** (1) *El rival publicado ya está programado* (`--forma-modo fases`, binario R9; metodología, sección 49): la búsqueda por fases de Green (2004). Sin robot poda hasta el hueso: deja entre 0 y la mitad de las conexiones, porque sólo para de borrar cuando ya no queda qué borrar. (2) *Punto 27:* las redes del AOS con estado de árboles activan 12, 8 y 2.4 veces menos sinapsis por segundo que las de NEAT con las tasas estándar, y rinden más. Es un argumento propio de las redes de pulsos, y no depende de ganarle a Optuna. Se agrega como lectura 7 de la sección 42, antes de leer ninguna corrida de esa sección. (3) *Cola de mullo reordenada a las 07:17:* tras las 10 peores del péndulo van el filtro de Hopper y el de Walker2d, que son lo primero que pidió el autor.
- **23 dic 07:49. Literatura comprobada, rivales más fuertes y el mecanismo medido.** (1) *Literatura:* las piezas de nuestro AOS con estado simple ya existían por separado (Kennedy y Giraud-Carrier 1999, Green 2004, James y Tucker 2004, Maturana y Saubion 2008); lo nuestro es juntarlas para el tamaño de la red en NEAT y medir por qué hace falta. Lo que se puede y lo que no se puede afirmar está en `docs/notes/trabajos-relacionados-tamano.md`. (2) *Rivales:* la sección 49 se amplió antes de correr nada: la regla que SharpNEAT trae hoy, la de Kennedy red por red, la de Green, y nuestro método sin aprender (`data/ciclo/RIVAL_idp.txt`, 160 medias corridas, binario R10). (3) *Punto 28:* dentro de una población las redes difieren en ±1 a 2 % y su tamaño no se relaciona con el puntaje. R9 quedó `VALIDADO` y no se usa; R10 lo reemplaza.
- **23 dic 08:03. Péndulo: la cuenta del tamaño ordena las cien mezclas mejor que el AOS con estado de árboles, y tres cosas más.** (1) *¿Sabe el de árboles qué mezclas son malas?* (regla del 22 dic, 20:59) Sí en el péndulo: correlación de rangos +0.59 [0.45, 0.70]. Le bastan 100 corridas previas para el 90 % de eso, más que las 45 de Optuna. (2) *Al lado* (comparación exploratoria; las dos predicciones estaban guardadas
  antes de correr): la cuenta del tamaño, sin correr el robot, llega a +0.81; diferencia +0.22 [0.10, 0.35]. Sus 10 mezclas preferidas rinden casi lo mismo (31.8 contra 32.2 s). Las dos se apoyan en corridas viejas del péndulo: el de árboles en 602, la cuenta en la recta que pasa de forma a nivel. (3) *Qué operador hace mala a una mezcla* (`azar100_operadores.py`): borrar conexión −0.55, agregar conexión +0.49, agregar
  neurona −0.32; los otros ocho no se separan de 0. Son justo los que mueven el tamaño. (4) *Cola de mullo:* a las 08:02 adelanté, en el péndulo, las cien mezclas con la segunda versión del AOS con estado simple encima (`14y5c2`) y las referencias de 40 semillas (`14y5c3`). El filtro de Hopper parte cerca de una hora y media después. Es el gráfico más directo de la tesis y convenía tenerlo hoy.
- **23 dic 08:03. Sección 50 escrita (0 corridas): la suite MuJoCo de Gymnasium sin los humanoides,** con 40 semillas en cinco tareas y 20 en Ant. Con la mitad, un efecto grande en dos tareas y nada en las otras se habría detectado sólo 57 de cada 100 veces. **R10 `VALIDADO` en mullo** (96 comprobaciones, 0 fallas). Los archivos y el lector de la sección 48 también están listos (`TABLAap_*`, `TABLAes_*`, `analysis/tabla_tesis.py`). Los rivales y la suite no se lanzan hasta que vuelva la revisión del código.
- **23 dic 08:17. Costo de la suite y estado.** Medido en mullo con 2 hebras y la máquina llena: con 20 redes, 0.8 s por generación en InvertedPendulum, 4.0 en Swimmer, 3 a 5 en HalfCheetah, 0.1 en Reacher y 0.3 en Pusher. La calibración de esas cinco tareas cuesta unas 800 horas-hebra (hora y media de mullo) y la comparación unas 6400 (once horas), más unas 4000 de Ant. HORIZONTE (xi): 11 de 30 corriendo, 4 a 11 horas por corrida, dentro de su límite de 16. Punto 28: la
  comparación con el puntaje al azar quedó con sus 90 corridas y dice lo mismo que con las primeras.
- **23 dic 09:51. H6 en el péndulo con sus 20 semillas: también pasa.** Con las 10 semillas nuevas (891–900) el contraste es **+6.4 s [+3.4, +9.6]** (con 20 decide el intervalo de 95 %; el de 99 % es [+2.6, +10.5]). Así que en los tres robots la ventaja de podar sobre agregar depende de cómo está la red (corregido; decía «la mezcla que conviene»).
  *Lo que hay que decir al lado:* en el péndulo todo sale de la red inflada (podar 14.7 s, agregar 8.3). En la pelada las dos quedan en 2.0 s: con 10 conexiones y 1875 generaciones por delante ninguna de las dos la recupera (Optuna sí, 22.4 s). Y conocer el estado sigue sin valer nada entre esas cuatro mezclas (−0.7 s [−1.6, +0.4]), porque la uniforme es casi la mejor siempre.
  `analysis/h6_estado.py` calcula ahora el contraste con todas las semillas de podar y agregar (antes usaba sólo las 10 que tienen las cuatro mezclas).
- **23 dic 09:51. Una carrera entre archivos en la cola de mullo, corregida antes de que hiciera daño.** Los pasos que eligen las 25 y las 10 peores esperaban a que existieran 200 (o 100) `best_genome.txt`, que se escribe unos segundos antes que el examen. Con una corrida en pausa justo ahí, el paso falla tres veces en un minuto y la cola lo abandona. Ahora esperan a `generalization.txt`
  (`scripts_azar100_cola.sh` y las dos esperas ya puestas, Hopper y Walker2d). En el péndulo no pasó: `azar100_elegir.py` se niega a elegir si falta un examen. Lo encontró la revisión del código de la sección 50, que se cortó a las 09:26 al reiniciarse el notebook y se relanzó a las 09:52.
- **23 dic 10:01. Las cien mezclas con el AOS con estado simple encima, péndulo** (`14y5c2_CIEN_mantiene_idp`, 200 de 200 medias corridas, 0 fallos; segunda versión, `mantiene`). La sección 36 se lee con los tres robots; hasta entonces el péndulo se puede mostrar solo, diciendo que falta el resto.

  | 100 mezclas, semillas 801 y 802 | mezcla fija | con el AOS con estado simple |
  |---|---|---|
  | promedio | 18.4 s | **32.6 s** (×1.77 [1.57, 2.03]) |
  | corridas que fracasan (bajo la mitad de Optuna, 18.2 s) | 103 de 200 | **12 de 200** (−45.5 de cada 100 [−54, −36.5]) |
  | desvío entre mezclas, sin el azar de las semillas | 10.1 s | 3.0 s (queda 29 % [0, 50]) |
  | mezclas que suben | | 84 de 100 |

  1. *No se puede decir «casi da lo mismo con qué mezcla se parta».* La regla pedía que el tope del intervalo quedara bajo 50 % y queda en 51. Se dice «la mezcla de partida pesa mucho menos».
  2. *¿Le hace daño a las mezclas buenas?* No se ve. Para no elegir las buenas con las mismas corridas, se agrupan de 20 en 20 por la predicción sin robot, que no mira el resultado: 5.8 → 34.4, 10.0 → 32.8, 17.9 → 31.1, 26.7 → 32.1 y 31.4 → 32.6 s. En el grupo mejor, +1.2 s [−1.1, +3.5]. Las 20 que se predicen peores terminan tan arriba como las 20 mejores.
  3. *Las 12 corridas que siguen fracasando tienen la red en su tamaño:* desde la generación 375 pasan el 99 % del tiempo (mediana; la peor, 94 %) entre 18 y 25 neuronas y entre 29 y 45 conexiones, igual que las otras 188. O sea, no fallan por el tamaño. Lo que queda del efecto de la mezcla se relaciona con cambiar poco los pesos (+0.26 con las dos tasas de pesos juntas) y mucho el tipo de neurona (−0.32). Es exploratorio: once operadores mirados después de ver el resultado.
  4. *Falta para cerrar la sección:* la primera versión, el AOS sin estado y la gemela sobre las mismas cien mezclas, y Hopper y Walker2d.
  5. *Agregado a las 11:51, con los cálculos rehechos por otro programa:* bajan 16 mezclas, y por azar se verían bajar 17 [11, 24] aunque no dañara a ninguna. La conclusión no depende del corte: bajo 40, 50, 60, 80 y 90 % de Optuna quedan 48, 51.5, 55, 65.5 y 76 de cada 100 con la mezcla fija, y 3.5, 6, 8, 21.5 y 43 con el AOS con estado simple. Por semilla la razón es ×1.66 y ×1.91. Las 31 mezclas que solas conservan su tamaño ganan 1.6 s [−0.5, +3.8]; las 69 que lo pierden,
     19.9 [17.3, 22.4]. La relación con cambiar poco los pesos no aguanta la corrección por mirar once operadores; la del tipo de neurona sí. Y el método se escribió después de leer la primera vuelta del filtro del péndulo, además del piloto: hay que declararlo.
- **23 dic 10:08. Las 10 peores mezclas del péndulo, contra los AOS: lo primero que pidió el autor, leído** (sección 35.2 de la metodología; 378 de 380 corridas enteras con semillas nuevas, 0 fallos; faltan 2 del AOS sin estado). Segundos en pie: la mezcla mala 2.8, la uniforme 16.5, NEAT con las tasas estándar 25.4, AOS con estado (árboles) 34.4, AOS con estado simple 35.8
  (`mantiene`; la primera versión, 32.3), AOS sin estado 36.8, mezcla de Optuna 36.0. Los tres AOS con estado superan a la uniforme (99 %), y el de árboles y `mantiene` superan a NEAT estándar partiendo de las peores mezclas que salieron. **Lo que hay que decir al lado: en el péndulo el AOS sin estado y el simple no se distinguen** (`mantiene` / AP ×0.97 [0.87, 1.08]).
  Lo que falta para separar a los dos es Hopper y Walker2d, donde AP cayó en noviembre. Gráfico con las dos cotas: `results/figs_azar100/peores10_simple.png`.
- **23 dic 10:11. Página para el autor** con las cien mezclas, las 10 peores, por qué una mezcla sale mala y H6: https://claude.ai/artifact/MfXcxyBvbgsdhH41ACbzQ7 (privada; se arma con `neat-snn/logs/trabajo/pagina/construye.py`; se actualiza cuando terminen Hopper y Walker2d). Con las 39 semillas de Optuna a media corrida que ya están (36.3 s) las corridas que fracasan quedan en 51 y 6 de cada 100.
- **23 dic 10:53. Revisión de lo que faltaba lanzar, y binario R11.** Cuatro revisores y cuatro verificadores independientes miraron los rivales publicados, la suite, el código nuevo y el diseño, antes de gastar cómputo. Todo lo que encontraron quedó corregido con 0 corridas hechas:
  1. *Los rivales publicados iban debilitados por ajustes nuestros.* La regla de Kennedy y Giraud-Carrier usaba la zona de nuestra primera versión; ahora pide el mismo tamaño que nuestro método y sin robot lo cumple en 99 a 100 de cada 100 generaciones. La de SharpNEAT era una adaptación con el techo en el tamaño pedido; se reescribió tal como está en su código, con el techo en 2 veces las conexiones iniciales. Van directo a la sección 42, en los tres robots (`data/ciclo/USUALr.txt`), y en el péndulo desde mezclas malas (`RIVAL_idp.txt`, 440 corridas).
  2. *La suite habría salido mal en mullo:* con el idioma en español, `awk` y `sort` leen «-7.61» como «-7». Los guiones llevan ahora `LC_ALL=C`. Además el campeón se elige con 30 episodios nuevos (en InvertedPendulum la primera red que toca el tope queda para siempre) y la calibración usa los 10 mejores de 30.
  3. *Las lecturas miran primero si dos cosas dan lo mismo* (intervalo entero dentro del margen) y sólo después quién gana: secciones 40, 42, 47 y 49.
  4. *Una corrida cortada justo al final ya no pasa por terminada:* la cola y el lanzador piden el examen con contenido.
  5. R11 = R10 más la regla de SharpNEAT fiel y la opción `--init-exacta`; los modos anteriores dan lo mismo bit a bit (30 de 30 pruebas en cada robot, `results/motor_rapido/prueba_R11.log`). Instalado en mullo.
- **23 dic 10:53. Orden nuevo de la cola de mullo, para tener antes las 10 peores de Hopper y Walker2d.** (a) Con más hebras una corrida va más rápido casi sin desperdicio (Hopper, población real, máquina llena: 4 hebras, 1.8 veces lo que con 2; 6 hebras, 2.5). El resultado no depende de eso. Las corridas más atrasadas del filtro de Hopper siguen con 4 o 6 (`scripts_mullo_acelera.py`, que las corta justo después de un punto de control) y la segunda vuelta irá con 5. (b) Al terminar cada filtro parten juntos los brazos que deciden la sección 35 (mezcla mala, uniforme, AP, árboles y `mantiene`; 250 corridas, caben a la vez); la primera versión, el quinto brazo de Hopper y las líneas del gráfico van en una segunda tanda. (c) Orden: vuelta 2 de Hopper (`14y7c`), vuelta 1 y 2 de Walker2d (`14y7d`, `14y7wc`), 10 peores de Hopper (`14y7we*`), 10 peores de Walker2d (`14y7wj*`), referencias a media corrida (`14y7x`, `14y7y`), calibración de la suite (`14y7z*`), pilotos (`14y8a` a `14y8bb`), sección 42 del péndulo (`14y8bc` a `14y8be`), segundas tandas (`14y8c*`, `14y8d*`) y el resto (`14y9*`, `14z*`). Estimado, si nadie más ocupa mullo: 10 peores de Hopper esta noche y de Walker2d mañana 24 cerca de mediodía.
- **23 dic 11:04. Dos lecturas del péndulo que no pedían corridas nuevas.** (1) *¿A cuántas pruebas de afinado equivale el AOS con estado simple?* (regla del 23 dic, 00:40; `analysis/azar100_afinar.py`). Partiendo de cualquiera de las cien mezclas llega a 32.6 s a media corrida. Probar mezclas al azar, una corrida cada una, y quedarse con la mejor da 18.4 s con una, 22.8 con dos, 26.6 con cinco,
  27.9 con diez, 28.1 con veinte y 25.8 [20.0, 35.3] con cincuenta. O sea, equivale a más de 50 mezclas, con piso en 13: **«ahorra afinado» en el péndulo** (el corte era un piso sobre 2). *Corregido a las 11:51: eso vale para quien elige una mezcla y la vuelve a correr.* Quien guarda la mejor red de sus corridas iguala con 4 corridas al azar [3, 5]: 18.4, 26.1, 30.3 y 32.7 s con 1, 2, 3 y 4. La frase que queda es «una corrida con el AOS con estado simple da una red como la mejor de 4 corridas con mezclas al azar». A igual gasto sigue ganando: 39.0 contra 32.7 s con 4 corridas, 41.1 contra 37.4 con 10. Se dice en general sólo si pasa en los tres robots. La uniforme equivale a una sola mezcla al azar [1.0, 1.3], y Optuna (90 medias corridas) a más de 50. *Por qué la curva no sube más:* con una corrida por mezcla se termina eligiendo a la que
  tuvo suerte. (2) *¿Cambia durante la corrida lo que conviene?* (H8, regla del 22 dic, 22:00; `analysis/azar100_etapas.py`, ahora con `--exportar idp` para no tocar los otros dos robots). Las mezclas que van adelante en g375–g750 son casi las mismas que al final (+0.82 [0.62, 1.00]) y en g1125–g1500, más todavía (+0.94 [0.83, 1.00]). Cambiar de mezcla ahí daría a lo más +10 % de la uniforme [−4, +31], es decir 1.6 s.
  El único operador que cambia de papel es borrar conexión: al principio hace menos daño (−0.31) que al final (−0.55), que es lo esperable si el daño se acumula a medida que la red se queda sin conexiones. La regla dejaría probar un calendario con ese operador; no se corre en el péndulo, porque la pregunta era para Hopper y Walker2d y lo que se puede ganar es muy poco.
- **23 dic 11:12. Las 10 peores mezclas del péndulo, completas** (380 de 380 corridas enteras, 0 fallos; sección 35.2). El AOS sin estado queda en 36.9 s [33.3, 39.4]: ×2.47 de la uniforme (99 % [1.44, 4.24], supera), ×1.02 de Optuna y ×1.45 de NEAT con las tasas estándar (98.75 % [1.19, 1.82], supera). El resto no cambia. De cada 100 corridas quedan bajo la mitad de Optuna: 100 con la mezcla mala, 56 con la uniforme, 25 con las
  tasas estándar, 4 con el AOS sin estado, 2 con cada AOS con estado (10 con la primera versión del simple) y 0 con Optuna. *Lo que tienen en común los que rescatan es el tamaño:* la red parte con 20 neuronas; con los cuatro AOS y con Optuna termina en 20 a 23 (mediana), y con la uniforme y las tasas estándar en unas 390. Página del autor actualizada, con el ahorro de afinado agregado.
- **23 dic 11:19. Primera situación en que el AOS con estado gana con claridad y el AOS sin estado se hunde (péndulo, sección 39, 140 de 140 corridas).** Se prueban dos malas configuraciones sacadas de la literatura, partiendo parejo, a media corrida y con 10 semillas. *Sin operadores que borren* (como en el NEAT original): AOS sin estado 6.3 s, AOS con estado simple 35.0 (37.2 la primera versión), uniforme 24.9, tasas de NEAT 2002 13.1, no tocar la estructura 34.7. *Con la red inicial casi sin conexiones:* 11.6, 27.9 (27.1), 2.1, 2.6 y 0.6. La
  diferencia entre los dos AOS es +0.79 [0.60, 0.95] y +0.45 [0.09, 0.76] del nivel sano (97.5 %); con la primera versión, +0.85 y +0.43.
  - *Qué explica.* En la configuración normal el AOS sin estado rescata en el péndulo porque su premio favorece borrar neuronas, y eso le deja la red chica sin buscarlo (punto 26). Si no puede borrar, la infla más que nadie (451 neuronas); si la red necesita crecer, la deja con la mitad de las conexiones. El AOS con estado usa el mismo comando en los tres casos y corrige lo que haga falta.
  - *Para la tesis:* «no tocar la estructura», que empataba con el AOS con estado en las mezclas malas, da 0.6 s con la red rala. O sea, de los métodos que no necesitan saber cuál es el problema, el AOS con estado es el único que hasta ahora no se hunde en ninguna de las tres situaciones. Queda escrito como lectura 8, antes de correr Hopper y Walker2d.
  - *Lo que hay que decir al lado:* es un robot; con la red rala recupera 0.77 y no el 0.85 que se pedía; y una mezcla fija armada a mano para cada problema rinde igual (32.4 y 31.0 s).
  - *Cola de mullo.* La misma prueba entra en Hopper y Walker2d (`14y7wd_MALCONF` y `14y7wda_MALCONFa`, 280 medias corridas, con las dos versiones del AOS con estado) justo después de los filtros y antes de las 10 peores de Hopper; cuesta unas cinco horas de mullo y las 10 peores siguen quedando para la madrugada y la tarde del 24. Los pilotos de Hopper y Walker2d (`14y7wk` a `14y7wn`, antes `14y8a` a `14y8bb`) pasan delante de las referencias.
- **23 dic 11:59. Los cálculos del péndulo y de H6, rehechos desde cero por seis programas independientes, y lo que se corrigió.** Cada revisor escribió su propio lector desde las corridas crudas, sin mirar los nuestros: las 10 peores, las cien mezclas, H6, la cuenta del tamaño, el algoritmo, y uno que leyó todo como un jurado. *Todos los números salen iguales.* Varias frases decían de más:
  1. *H6.* Decía «la mezcla que conviene depende del estado». Lo medido es que la ventaja de podar sobre agregar cambia; por separado, podar ayuda a la red inflada y en la pelada no se ve ventaja de ninguna. Falta la uniforme en Hopper y Walker2d. Queda «podar ayuda a una red inflada y deja de ayudar a una pelada», y H6b para el resto.
  2. *La cuenta del tamaño* sólo vale si lo que se agrega y lo que se borra difieren en 0.01 o más. La uniforme, que da 0, termina con 333 neuronas ocultas en el péndulo y 205 en Hopper con bono: cuando dos padres empatan, el hijo junta los genes de los dos.
  3. *«Ahorra 13 mezclas»* valía sólo para quien elige una mezcla y la vuelve a correr. Queda «como la mejor de 4 corridas».
  4. *«Rescata»* no: los AOS van puestos desde la primera generación. Es «protege». El rescate a mitad de camino es la sección 47.
  5. *Que el tamaño sea la causa* no está probado en ninguna prueba terminada. Por eso la parte del péndulo de la sección 40 pasa delante.
  6. *Con 150 redes en vez de 20 y las mismas evaluaciones, el péndulo casi no tiene este problema* (tasas estándar 36.3 contra 22.8 s; uniforme 35.6 contra 18.8). Se dice «pocas redes y corrida larga».
- **23 dic 11:59. Escrito antes de leer Hopper y Walker2d:** qué dirá la tesis en cada caso y en qué orden (metodología, sección 51); el algoritmo exacto de `mantiene` (36.1); la pregunta de si le quita algo a una mezcla que ya era buena (36.2); y 39.2, con otros tres AOS sin estado y las reglas publicadas. Copia con fecha y md5 en mullo, `logs/reglas/`. En la cola, detrás de las 10 peores de Hopper y Walker2d y de los pilotos: `14y7wo_MALOTROS` (200), `14y7wp_BUENAopt_idp` (40), `14y7wp_BUENAseis_idp` (120) y `14y7wq_TAMANO` (180, péndulo). H7 se retiró sin partir.
- **23 dic 11:59. Un robot se lee sólo completo.** `logs/trabajo/cierre_robot.sh` descarta al traer los datos los robots cuya primera vuelta no está entera, porque dos revisores vieron de casualidad cuatro exámenes sueltos del filtro de Hopper en un archivo compartido. `azar100_lectura.py` dice ahora cuántas de las cien mezclas llegan al 80 % de la de Optuna (péndulo: 20 [8, 32], descontado el azar de las semillas).
- **23 dic 12:27. Hopper: primera vuelta de las cien mezclas, completa (200 de 200) y leída a las 12:18 con las reglas escritas** (metodología, 34.1). La mezcla importa bastante menos que en el péndulo: promedio 11.8 m, de 3.9 a 15.7, y el desvío entre mezclas (1.6 m) es menor que entre semillas (2.8). Las que deforman la red caminan 10.9 m y las que la conservan 13.2 (×1.21 [1.13, 1.30]).
  1. *Dos predicciones no pasan su regla.* La forma de la red explica 50 % [23, 100] de lo que no es azar, y la calculada sin robot 75 % [43, 100]; se pedía un piso sobre 50. En el péndulo eran 100 [86, 100] y 91 [71, 100].
  2. *Elegir sin robot sirve, pero poco:* las 10 mejor puestas dan +1.2 m [+0.1, +2.2] sobre el promedio de las cien. En el péndulo eran +13.4 s.
  3. *H8 en Hopper:* las mezclas van en el mismo orden al principio y al final (+0.73 [0.41, 1.00]) y ningún operador cambia de papel, así que no hay calendario que probar. Cambiar de mezcla daría a lo más +3.7 % del nivel de la uniforme [−3.7, +12.0].
  4. *El AOS con estado de árboles* no logra decir qué mezclas son malas en Hopper: +0.29 [0.10, 0.46].
  5. *Exploratorio, sin regla:* 4 de las 10 peores (por azar, 1) y 14 de las 25 peores (por azar, 6) son las mismas en el péndulo y en Hopper; correlación de rangos +0.41 [0.22, 0.57]. Se lee en serio con los tres robots.
  6. *Las 25 peores que siguen en Hopper:* m092 m083 m097 m056 m069 m001 m044 m095 m024 m058 m050 m004 m008 m025 m047 m009 m029 m087 m096 m030 m034 m051 m067 m035 m006.
- **23 dic 12:27. Cola de mullo.** (a) La segunda vuelta de Hopper corre entera a la vez (100 corridas, 5 hebras) y va más rápido de lo calculado. (b) Las referencias de 40 semillas pasan adelante, con 6 hebras: las de Hopper justo después de esa vuelta (`14y7ca`) y la de Walker2d justo después de la suya (`14y7wca`). Sin ellas no se puede decir si cualquier mezcla sirve, que es lo que preguntó el profesor. Atrasan lo demás unas dos horas. (c) H6b de Hopper sorteada mirando sólo el tamaño de las redes (38 mezclas infladas y 13 peladas para elegir; 10 y 10) y encolada: `14y9mb_H6b_hopper`, 120 corridas.
- **23 dic 12:37. Una situación nueva que podría darle un papel al AOS con estado en Hopper y Walker2d, escrita antes de leer nada:** población normal (150 redes) y corrida larga (metodología, 43.1). Con 150 redes y 1000 generaciones la mezcla casi no importa en esos robots, pero a las 1000 Walker2d todavía sube, y seguir evolucionando con las tasas estándar infla la red. Se lanza sólo si en
  el péndulo (`HORIZONTE`, en xi, va por la mitad) la ventaja crece con las generaciones. Lleva a la uniforme al lado, porque en esos dos robots podría bastar. Costo: 18 horas de mullo entero.
- **23 dic 12:41. Figura nueva: en los tres robots, las mezclas que llenan la red de neuronas dejan de mejorar** (punto 29; corridas viejas). En Walker2d NEAT estándar se queda en 6 m desde la generación 2500, mientras la uniforme sigue subiendo hasta 11. De ahí sale una predicción más fina para la sección 42, escrita sin haber leído ninguna de sus corridas.
- **23 dic 12:51. Prueba nueva, escrita antes de leer nada que la afecte: «sin afinar nada»** (metodología, 42.1). Repartir parejo le gana a las tasas estándar en Hopper (12.8 contra 10.1 m) y Walker2d (12.5 contra 8.8), y pierde en el péndulo (14.1 contra 24.7 s) porque ahí infla la red. Con el AOS con estado simple encima debería ganar en los tres sin elegir ni una tasa. Es la razón por la que se inventaron los AOS, y es una situación en que el AOS con estado hace falta de verdad: es lo que evita que esa receta se caiga en el péndulo. Lo que hay que decir al lado es que en Hopper y Walker2d la mejora la pone el reparto parejo.
  1. *Archivos:* `data/ciclo/PAREJO.txt` (360 corridas; mismas semillas de la sección 42) y `analysis/parejo.py`, probado con datos inventados. Se lanza después de la regla de adopción, detrás de la sección 42.
  2. *También en la suite* (sección 50): dos brazos más, repartir parejo solo y con el AOS con estado encima, y una lectura principal más. Por eso las dos principales pasan a intervalo de 97.5 %.
  3. *En la sección 51* entra como titular 2 bis, con probabilidad 0.6.
- **23 dic 12:56. Figura y bloque nuevo en la página: cómo trabaja el AOS con estado simple** (`analysis/fig_como_trabaja.py`, `results/figs_azar100/como_trabaja.png`, datos `results/como_trabaja.csv`). Son dos de las 10 peores mezclas del péndulo, solas y con el método encima, 5 semillas cada una. La m024 agrega 3 neuronas por cada una que borra: sola llega a unas 500 neuronas y aguanta 2.5 s; con el AOS con estado simple se queda en 22 y aguanta 36.3. La m034 borra 28 conexiones por cada una que agrega: sola baja de 36 a unas 5 conexiones y aguanta 4.0 s; con el método se queda en 36 y aguanta 38.0. El comando es el mismo. Lo que más cambia en las dos es cuántos hijos agregan conexión (3 y 0.7 de cada 100 pasan a 17 y 12) y cuántos la borran (26 y 20 bajan a 10 y 6).
- **23 dic 12:56. `HORIZONTE` en xi va más lento de lo calculado.** Con 150 redes, NEAT estándar tarda 7 a 9 segundos por generación y la red sigue creciendo, así que esas corridas no caben en las 16 horas que tenían. Quedó en la cola un trabajo por corrida que la retoma sola desde su último punto de control cuando se corte (1328550 a 1328562); las 11 que no han partido tienen ahora 2 días. La lectura que decide la sección 43.1 queda para el 24 en la noche o el 25.
- **23 dic 12:57. Figura «¿quién se hunde?» lista para llenarse** (`analysis/fig_hunde.py`, `results/figs_azar100/quien_se_hunde.png`): cinco métodos en tres malas situaciones y tres robots, con la misma cuenta de la lectura 8 de la sección 39. Hoy sólo está el péndulo: cada uno de los otros cuatro cae bajo la mitad del nivel sano en alguna situación, y el AOS con estado simple queda en 99, 96 y 77 %. Las casillas de Hopper y Walker2d se llenan solas al traer `MALCONF` y las 10 peores. `malconf.py` ahora se puede importar sin que corra nada.
