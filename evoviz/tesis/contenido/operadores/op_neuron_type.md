---
id: op_neuron_type
tipo: operador
orden: 68
titulo: Cambiar tipo de neurona
corto: Cambiar tipo de neurona
respuesta: Cambia el patrón con que dispara una neurona. En las cien mezclas baja el nivel en el doble péndulo, {{opef.idp.neuron_type}} por cada 10 de cada 100 hijos más, y en Hopper lo sube un poco, {{opef.hopper.neuron_type}}. Los dos intervalos quedan cerca del cero.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_neuron_type
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 16.3, 26, 34.4, 58.3, 58.4, 61
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, evoviz/tesis/datos/op_motor_tipo.csv, evoviz/tesis/datos/op_sin_uno.csv
etiquetas: operador, neuron_type, dinámica, Izhikevich, tipo de neurona, ráfagas, neurona de motor
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, neurona, op_i_offset, op_tau, controlador
a_mano: 10, 100, 95, 20, 2, 50
---
## Pie
Cambiar tipo de neurona: cambia el patrón con que dispara una neurona. A la izquierda, la respuesta de una neurona a la misma corriente, antes y después del cambio, calculada con sus ecuaciones. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Elige una neurona oculta o de motor y la pasa a otro de los seis tipos: disparo regular, disparo rápido, ráfaga inicial, ráfagas seguidas, umbral bajo y resonador. Los cinco que puede tomar tienen la misma probabilidad.

Los tipos son del modelo de {{ref.izhikevich2003}}. Con la misma corriente, cada uno dispara con otro ritmo. El dibujo muestra una neurona de disparo regular que pasa a ráfagas seguidas.

Las neuronas de motor parten con disparo regular; las ocultas nacen con un tipo al azar. Siempre se puede aplicar.

## Qué muestra
En el doble péndulo sólo hay dos neuronas de motor, y de ellas sale todo lo que hace el robot. En las corridas de 20 redes, las redes finales en que las dos siguen con su tipo inicial aguantan {{opf.motor.20.0}} en promedio. Con una cambiada, {{opf.motor.20.1}}; con las dos, {{opf.motor.20.2}}.

En Hopper y en Walker2d eso no se repite de forma pareja. En las cien mezclas, el efecto del operador también cambia de lado: baja en el doble péndulo y sube un poco en Hopper.

A un hijo recién nacido lo estropea seguido. Pierden más de un quinto de su puntaje {{oph.idp.neuron_type.pierde|v}}, {{oph.hopper.neuron_type.pierde|v}} y {{oph.walker.neuron_type.pierde|v}} de cada 100, y el AOS sin estado (AP) lo pide poco: {{op.idp.ap.neuron_type|v}}, {{op.hopper.ap.neuron_type|v}} y {{op.walker.ap.neuron_type|v}} de cada 100 hijos en el doble péndulo, Hopper y Walker2d.

## Se puede escribir
- En el doble péndulo, las redes finales que conservan el tipo inicial de sus dos neuronas de motor aguantan {{opf.motor.20.0|v}} s en promedio; con una cambiada, {{opf.motor.20.1|v}}, y con las dos, {{opf.motor.20.2|v}} ({{opf.motor.20.0|n}}, {{opf.motor.20.1|n}} y {{opf.motor.20.2|n}} corridas de 20 redes).
- En las cien mezclas, pedir más este operador va junto con un nivel más bajo en el doble péndulo, {{opef.idp.neuron_type|vic}} s, y más alto en Hopper, {{opef.hopper.neuron_type|vic}} m.

## No se puede escribir
- Que cambiar una neurona de motor causa esa baja. Es una relación entre corridas ya hechas. Sacar el operador de la mezcla uniforme dio {{opf.sin.neuron_type}} contra {{opf.sin.ninguno}}, {{opf.sin.neuron_type.razon|vic}} veces: no alcanza para afirmarlo.
- Que conviene un solo tipo de neurona. No se midió.

## Ojo
- Son 2 de {{opef.todos|v}} intervalos, y quedan pegados al cero. Mirando tantos, alguno sale así por azar.
