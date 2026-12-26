---
id: op_i_offset
tipo: operador
orden: 69
titulo: Corriente base
corto: Corriente base
respuesta: Cambia la corriente fija que recibe una neurona. Es de los que menos estropean a un hijo: pierden más de un quinto de su puntaje {{oph.idp.i_offset.pierde|v}}, {{oph.hopper.i_offset.pierde|v}} y {{oph.walker.i_offset.pierde|v}} de cada 100 en el doble péndulo, Hopper y Walker2d. En las cien mezclas su efecto en el nivel no se distingue de cero en ningún robot.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_i_offset
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 26, 27.1, 34.4, 58.3, 58.4
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, results/examenes_xi.csv
etiquetas: operador, i_offset, dinámica, corriente, sesgo, bias
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, neurona, op_neuron_type, op_tau, ap_premio
a_mano: 100, 10, 95, 0, 1, 1.5, 50, 2
---
## Pie
Corriente base: cambia la corriente fija que recibe una neurona. A la izquierda, una neurona que recibe siempre la misma entrada, sin corriente base y con 1.5: antes no dispara y después sí. Se calculó con sus ecuaciones. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Cada neurona oculta o de motor recibe una corriente fija, además de lo que le llega por sus conexiones. El operador elige una neurona y le suma a esa corriente un número al azar, de promedio cero y desvío {{opc.i_offset_sigma|v}}. Queda entre {{opc.i_offset_min|v}} y {{opc.i_offset_max|v}}, y parte en 0.

Con más corriente la neurona está más cerca de disparar, y si es bastante dispara sola. Con corriente negativa cuesta más hacerla disparar. Cumple el papel del sesgo (bias) de una red común.

Siempre se puede aplicar.

## Qué muestra
Es un cambio chico, y al hijo le va mejor casi tan seguido como peor: {{oph.idp.i_offset.mejor|v}} contra {{oph.idp.i_offset.peor|v}} de cada 100 en el doble péndulo, {{oph.hopper.i_offset.mejor|v}} contra {{oph.hopper.i_offset.peor|v}} en Hopper y {{oph.walker.i_offset.mejor|v}} contra {{oph.walker.i_offset.peor|v}} en Walker2d.

Eso no lo hace más útil. En las cien mezclas, las que lo piden más no llegan más lejos de forma distinguible.

El AOS sin estado (AP) lo pide para {{op.idp.ap.i_offset|v}}, {{op.hopper.ap.i_offset|v}} y {{op.walker.ap.i_offset|v}} de cada 100 hijos en el doble péndulo, Hopper y Walker2d. La mezcla de Optuna lo carga en Hopper, con {{op.hopper.optuna.i_offset|v}}.

## Se puede escribir
- La corriente base es de los cambios que menos dañan a un hijo: pierden más de un quinto de su puntaje {{oph.idp.i_offset.pierde|v}}, {{oph.hopper.i_offset.pierde|v}} y {{oph.walker.i_offset.pierde|v}} de cada 100 en el doble péndulo, Hopper y Walker2d. Al perturbar pesos son {{oph.idp.perturb_w.pierde|v}}, {{oph.hopper.perturb_w.pierde|v}} y {{oph.walker.perturb_w.pierde|v}}.
- En las cien mezclas no se distingue un efecto de la corriente base en el nivel: {{opef.idp.i_offset|vic}} s en el doble péndulo, {{opef.hopper.i_offset|vic}} m en Hopper y {{opef.walker.i_offset|vic}} m en Walker2d por cada 10 de cada 100 hijos más.

## No se puede escribir
- Que conviene pedirlo mucho porque estropea poco. Que un hijo salga sano no dice que la corrida llegue más lejos.
- Que en Hopper conviene pedirlo menos. A un tercio dio {{opf.solo.hopper.i_offset.baja}} contra {{opf.solo.hopper.base}}, pero es una de {{opf.solo.todas|v}} pruebas y el intervalo casi toca el 1: {{opf.solo.hopper.i_offset.baja.razon|vic}} veces la mezcla de Optuna.

## Ojo
- Una neurona de motor con mucha corriente base dispara aunque no le llegue ningún sensor. Por eso una red casi vacía también puede mover al robot.
