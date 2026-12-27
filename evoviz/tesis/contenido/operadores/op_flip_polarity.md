---
id: op_flip_polarity
tipo: operador
orden: 67
titulo: Invertir signo
corto: Invertir signo
respuesta: Hace que una conexión que excitaba frene, o al revés. En las cien mezclas es lo que más sube el nivel en Walker2d, {{opef.walker.flip_polarity}} por cada 10 de cada 100 hijos más, y en Hopper también sube, {{opef.hopper.flip_polarity}}. Con otra medida, fijada antes de ver los datos, ninguno de los dos se distingue de cero.
estado: listo
figura: op_flip_polarity
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 26, 27.1, 34.1, 34.4, 58.3, 58.4, 60.7
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, results/examenes_xi.csv, results/azar100_examenes.csv
etiquetas: operador, flip_polarity, signo, excitar, frenar, inhibición, Walker2d
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, ap_premio, sinapsis, q_operadores, optuna
a_mano: 10, 100, 95, 1, 50, 2
---
## Pie
Invertir signo: una conexión que excitaba pasa a frenar, o al revés. A la izquierda, la red de ejemplo antes y después. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo y en Walker2d el AOS con estado pide siempre la misma mezcla. En Walker2d la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Elige una conexión al azar y le cambia el signo. Si empujaba a la otra neurona a disparar, ahora la frena, y al revés. El peso no cambia.

Cambia también cuánto dura su efecto, porque cada neurona tiene una constante de tiempo para lo que la excita y otra para lo que la frena.

El signo es de la conexión y no de la neurona: una misma neurona puede excitar a unas y frenar a otras. Se puede aplicar a cualquier red que tenga conexiones.

## Qué muestra
En las cien mezclas, las que más lo piden tienden a llegar más lejos en Walker2d y en Hopper. En el doble péndulo el efecto no se distingue de cero.

El AOS sin estado (AP) lo pide menos que la mezcla uniforme: para {{op.idp.ap.flip_polarity|v}}, {{op.hopper.ap.flip_polarity|v}} y {{op.walker.ap.flip_polarity|v}} de cada 100 hijos, contra {{op.idp.uniforme.flip_polarity|v}}. Su premio mira al hijo recién nacido, y éste es de los cambios que más lo estropean. Pierden más de un quinto de su puntaje {{oph.idp.flip_polarity.pierde|v}}, {{oph.hopper.flip_polarity.pierde|v}} y {{oph.walker.flip_polarity.pierde|v}} de cada 100 en el doble péndulo, Hopper y Walker2d.

Otros sí lo cargan. La mezcla de Optuna lo pide para {{op.idp.optuna.flip_polarity|v}} de cada 100 hijos en el doble péndulo y {{op.hopper.optuna.flip_polarity|v}} en Hopper. El AOS con estado (Q-learning tabular), para {{op.hopper.rlqn.flip_polarity|v}} en Hopper y {{op.walker.rlqn.flip_polarity|v}} en Walker2d.

## Se puede escribir
- En las cien mezclas al azar, las que más piden invertir signo tienden a llegar más lejos en Walker2d: {{opef.walker.flip_polarity|vic}} m por cada 10 de cada 100 hijos más. En Hopper, {{opef.hopper.flip_polarity|vic}} m.
- El AOS sin estado (AP) pide invertir signo para {{op.idp.ap.flip_polarity|v}}, {{op.hopper.ap.flip_polarity|v}} y {{op.walker.ap.flip_polarity|v}} de cada 100 hijos en el doble péndulo, Hopper y Walker2d. La mezcla de Optuna, para {{op.idp.optuna.flip_polarity|v}} en el doble péndulo y {{op.hopper.optuna.flip_polarity|v}} en Hopper.

## No se puede escribir
- Que pedirlo más hace que Walker2d camine más. Cuando se cambió sólo esta tasa, al triple, el nivel pasó de {{opf.solo.walker.base}} a {{opf.solo.walker.flip_polarity.sube}}: {{opf.solo.walker.flip_polarity.sube.razon|vic}} veces, sin separarse del azar.
- Que Optuna lo carga porque sirve. Eligió las once tasas juntas, y no se probó cada una.

## Ojo
- El resultado es más débil de lo que parece. Antes de ver ningún dato se había fijado otra medida: si las mezclas que más lo piden son las que más rinden (correlación de rangos, de −1 a 1). Con ésa no se distingue de cero en Hopper, donde se había predicho que subiría, {{opra.hopper.flip_polarity|vic}}, ni en Walker2d, {{opra.walker.flip_polarity|vic}}.
- Si preguntan por la biología: en el cerebro, una neurona por lo general excita o frena a todas las que alcanza. Aquí no se pidió eso.
- Pedirlo tres veces más recién desde un cuarto de la corrida tampoco mostró diferencia en Walker2d: {{opf.solo.walker.flip_polarity.sube.cuarto.razon|vic}} veces la mezcla uniforme.
