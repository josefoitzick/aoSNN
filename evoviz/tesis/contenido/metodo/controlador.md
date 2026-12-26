---
id: controlador
tipo: diagrama
orden: 20
titulo: ¿Cómo controla al robot una red de neuronas de pulsos?
corto: De sensor a motor
respuesta: Cada sensor le da corriente a dos neuronas, los disparos pasan por la red, y la diferencia entre dos neuronas de salida es la orden de cada motor.
estado: listo
figura: controlador
tabla:
grafico:
seccion: fenotipo 2, 3 y 12
datos: src/controller.cpp, src/fast_net.cpp, fenotipo_congelado.sh, evoviz/tesis/datos/senales.json
etiquetas: codificador, lector, pulsos, disparos, neurona, Izhikevich, ganancia, tasa, controlador
relacionados: robots, controlador_parametros, controlador_grilla, neurona, sinapsis
ver: carpeta mullo/F1P20_idp mjidp ref_optuna20 | Ver las redes de ese grupo
a_mano: 1, 15, 28, 40, 57, 200
---
## Pie
De sensor a motor. A la izquierda, los pasos del controlador. A la derecha, sus señales durante el primer segundo de un episodio del doble péndulo, con una red ya evolucionada de {{ctrl.campeon.neuronas}}. Se sigue a uno de los {{robot.idp.sensores}}. En azul, su parte positiva y la neurona que empuja el carro hacia la derecha; en ocre, la negativa y la que empuja hacia la izquierda.

## Qué muestra
El robot entrega números y pide números, pero la red sólo trabaja con disparos. Hacen falta dos traducciones: el codificador pasa de números a disparos y el lector, de disparos a números.

En el ejemplo, la barra de abajo se inclina hacia un lado y dispara la neurona azul. Cuando cruza el centro, dispara la ocre. Mientras más inclinada está, más disparos hay.

A la salida ocurre al revés. Dos neuronas compiten por el mismo motor, y el carro se mueve hacia el lado de la que viene disparando más.

## Cómo se hizo
Cada sensor se lleva a una escala común: se le resta su promedio y se divide por dos desvíos. Los dos se midieron antes, en redes que ya controlaban bien a ese robot. Lo que se sale de la escala se corta.

La corriente de entrada es ese valor por una ganancia. Es lo único que se buscó robot por robot.

La red se simula milisegundo a milisegundo. Cada disparo les llega a las neuronas siguientes como una corriente que se apaga en unos milisegundos. La red no se reinicia entre una decisión y la siguiente, así que recuerda lo que acaba de pasar.

El codificador y el lector se eligieron entre 15 pares, con NEAT sin selección adaptativa y antes de cualquier prueba de operadores. Quedó el par con mejor resultado en el conjunto de los robots.

## Se puede escribir
- El controlador es el mismo en los tres robots. Cambian la ganancia de entrada ({{robot.idp.ganancia}}, {{robot.hopper.ganancia}} y {{robot.walker.ganancia}}), la escala de los sensores y cada cuánto decide, que lo fija la librería: {{robot.idp.decide}} en el doble péndulo y {{robot.hopper.decide}} en Hopper y en Walker2d.
- NEAT decide qué neuronas y qué conexiones tiene la red, sus pesos y la dinámica de cada neurona. El codificador y el lector no evolucionan.
- La red es recurrente y conserva su estado entre una decisión y la siguiente.
- La red del ejemplo sostiene el doble péndulo {{ctrl.campeon.examen}} en promedio, con {{ctrl.campeon.neuronas}} y {{ctrl.campeon.conexiones}}.

## No se puede escribir
- Que las neuronas de pulsos controlan mejor que las neuronas comunes. No se midió.
- Que la red imita a un cerebro. El modelo de neurona reproduce formas de disparo de neuronas reales, pero la red se arma para controlar un robot.

## Ojo
- El mundo espera a la red: la orden sale de los milisegundos que la red simuló con la última lectura y se aplica sin retraso. En un robot de verdad habría que contar ese tiempo.
- La red del ejemplo es una de las mejores que se obtuvieron, no una típica.

## LaTeX
1. El sensor, en una escala común. Al valor del sensor se le resta su promedio m y se divide por dos desvíos d. Lo que se sale de la escala se corta.
$$ z_i = \min\left(1,\ \max\left(-1,\ \dfrac{x_i - m_i}{2\,d_i}\right)\right) $$
2. La corriente de sus dos neuronas. Se suma en cada milisegundo, hasta la próxima lectura. G es la ganancia del robot: 28, 40 o 57.
$$ I_i^{+} = G\,\max(z_i,\ 0) $$
$$ I_i^{-} = G\,\max(-z_i,\ 0) $$
3. El lector. Suma los disparos de cada neurona de salida y los olvida de a poco. La tasa llega a 1 con 200 disparos por segundo sostenidos.
$$ y_k \leftarrow y_k\,e^{-1/50} + s_k $$
$$ r_k = \min\left(1,\ \dfrac{y_k}{10}\right) $$
4. La orden del motor. La tasa de una de sus neuronas menos la de la otra.
$$ a_m = r_m^{+} - r_m^{-} $$
