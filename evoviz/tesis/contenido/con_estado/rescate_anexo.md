---
id: rescate_anexo
tipo: figura
orden: 100
titulo: ¿Arregla una red que ya se dañó?
corto: Anexo: a mitad de corrida
respuesta: En el doble péndulo, sí. Desde {{rescate.poblaciones|v}} redes dañadas llega a {{rescate.rota.rlqn}}, y el AOS sin estado (AP) con su premio de siempre, a {{rescate.rota.ap}}. Pero una mezcla fija escrita a mano llega a {{rescate.rota.mano}}, y no se demostró que mirar la red haga falta.
estado: listo
figura: rescate_anexo
tabla: rescate_anexo
corridas: 120 redes dañadas que siguen media corrida (pruebas 1 y 2) y 40 corridas normales que siguen un cuarto de corrida (prueba 3); sólo doble péndulo
seccion: 59.2, 62.2, 62.3, 63.1, 63.2
datos: results/rescate59.csv, results/sana_B_idp.csv, results/siempre.csv
etiquetas: anexo, a mitad de corrida, red dañada, red llena, Q-learning, AP
relacionados: peores10, q_premio_nuevo, tres_sensores, preg_de_nuevo
a_mano: 1, 2, 3, 120, 40, 95, 97.5, 10, 20, 7500, 3750, 1875, 360
---
## Pie
Cuánto aguanta en pie el doble péndulo cuando se cambia la forma de elegir operador a mitad de camino. En 1 y 2, 120 redes dañadas por las 10 peores mezclas, que siguen media corrida más. En 1 la tabla del AOS con estado se entrenó antes; en 2 aprende en la misma corrida, con el premio que mira la red. En 3, 40 corridas normales que se llenaron de neuronas y siguen un cuarto de corrida más. La raya fina es el intervalo de 95 %. La línea cortada es empezar de nuevo con la mezcla de Optuna, a media corrida. Donde no hay barra, no se corrió.

## Qué muestra
Estas pruebas no son parte del hilo de la tesis. Contestan otra pregunta: qué pasa si el método entra cuando la red ya está dañada.

Con su premio de siempre, el AOS sin estado (AP) casi no la repara: {{rescate.rota.ap}}, contra {{rescate.rota.mala}} si se sigue igual. El AOS con estado sí, {{rescate.rota.rlqn}}. Una mezcla fija escrita a mano para reparar también lo logra.

Al AOS sin estado le faltaba una señal. Con el premio que mira la red del hijo llega a {{rescate.nuevo.aps}}. El AOS con estado, con ese mismo premio, da {{rescate.nuevo.rlqn}}; esa diferencia puede ser azar.

En las corridas normales que se llenaron de neuronas pasa algo parecido. El AOS con estado las lleva a {{rescate.normal.rlqn}} y AP, a {{rescate.normal.ap}}. Una mezcla fija que borra tanto como la tabla llega a {{rescate.normal.borra}}.

## Cómo se hizo
Las redes dañadas son poblaciones de 20 redes, tomadas en la generación 3750 de corridas con las 10 peores mezclas. Cada una sigue de todas las formas, con la misma semilla.

En las pruebas 1 y 3 la tabla se entrenó antes, con {{rescate.entrena}} que parten de otras poblaciones dañadas.

Las corridas normales usan las tasas estándar de NEAT y al llegar a la generación 7500 tenían unas 360 neuronas ocultas. Siguen 1875 generaciones más. La mejor red que ya habían encontrado daba {{rescate.normal.antes}}.

## Se puede escribir
- En el doble péndulo, con la red ya dañada, el AOS con estado rinde {{rescate.rota.rlqn_ap}} más que el AOS sin estado (AP) con su premio de siempre {{rescate.rota.rlqn_ap|ic}}.
- Una mezcla fija escrita a mano también repara. En la prueba 1 queda arriba del AOS con estado ({{rescate.rota.mano}} contra {{rescate.rota.rlqn}}); en las otras dos no se distinguen.
- Con un premio que mira la red del hijo, el AOS sin estado también repara: {{rescate.nuevo.aps}}, contra {{rescate.nuevo.ap}} con el de siempre.
- En ninguna de las tres pruebas se demostró que hiciera falta mirar la red.

## No se puede escribir
- Que repara en Hopper o en Walker2d. El entrenamiento se detuvo antes de llegar a la prueba, y hasta ahí mejoraba poco.
- Que conviene reparar. Empezar de nuevo con la mezcla de Optuna da {{qent.idp.optuna}} a media corrida.
- Que lo logra porque mira la red. En la prueba 1 la misma tabla sin mirarla rinde más ({{rescate.rota.gemelo}}). En la 3 rinde menos, pero ahí basta con borrar mucho.

## Ojo
- La tabla de las pruebas 1 y 3 se entrenó una sola vez. De otro entrenamiento podría salir otra tabla; el segundo se canceló.
- La línea de empezar de nuevo gasta lo mismo que las pruebas 1 y 2 y el doble que la 3.
- Las diferencias entre dos métodos llevan un intervalo de 97.5 %; las barras, de 95 %.
- En la prueba 3, seguir igual, repartir parejo y el AOS sin estado (AP) corrieron con una semilla. Los otros cuatro son el promedio de dos.
- La prueba 2 corrió en otro computador, y todos menos «seguir igual» llevan dos arreglos del programa. Por eso AP no da ahí lo mismo que en la 1.
- Reparar aquí es, casi siempre, volver a conectar tres sensores que la red había perdido, o vaciarla de neuronas.
