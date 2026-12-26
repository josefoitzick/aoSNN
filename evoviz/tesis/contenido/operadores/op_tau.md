---
id: op_tau
tipo: operador
orden: 70
titulo: Constante de tiempo
corto: Constante de tiempo
respuesta: Cambia cuánto dura el efecto de cada pulso que recibe una neurona. En el doble péndulo es lo que más pide la mezcla de Optuna, {{op.idp.optuna.tau|v}} de cada 100 hijos, pero en las cien mezclas su efecto no se distingue de cero en ningún robot.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_tau
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 26, 27.1, 34.4, 58.3, 58.4
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, results/examenes_xi.csv
etiquetas: operador, tau, dinámica, constante de tiempo, sinapsis, memoria, Optuna
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, sinapsis, op_i_offset, op_neuron_type, optuna
a_mano: 100, 10, 95, 5, 0.5, 2, 20, 50
---
## Pie
Constante de tiempo: cambia cuánto dura el efecto de cada pulso que recibe una neurona. A la izquierda, la corriente que dejan tres pulsos en una neurona, antes y después del cambio. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Cada pulso que llega a una neurona deja una corriente que se apaga de a poco. La constante de tiempo dice cuánto demora: pasado ese tiempo queda algo más de un tercio.

Cada neurona tiene dos: una para lo que la excita, que parte en 5 ms, y otra para lo que la frena, que parte en 10 ms. El operador elige una neurona oculta o de motor y una de las dos, y la multiplica por un factor al azar, casi siempre entre 0.5 y 2. Queda entre {{opc.tau_min|v}} y {{opc.tau_max}}.

Con una constante larga los pulsos se suman y la neurona recuerda más. Con una corta responde sólo a lo último que le llegó. Siempre se puede aplicar.

## Qué muestra
La mezcla de Optuna del doble péndulo lo pide más que a ningún otro. Eso invita a pensar que ahí conviene. Pero cuando se pidió tres veces menos, desde el comienzo, el nivel no cambió de forma distinguible: {{opf.solo.idp.tau.baja.razon|vic}} veces.

En las cien mezclas tampoco se ve un efecto en ninguno de los tres robots, y los demás métodos lo piden poco.

En el doble péndulo, {{oph.idp.tau.igual|v}} de cada 100 hijos rinden exactamente lo mismo que su padre. Pasa, por ejemplo, si cambia la constante de lo que frena en una neurona a la que nadie frena.

## Se puede escribir
- En el doble péndulo, la mezcla de Optuna pide cambiar la constante de tiempo para {{op.idp.optuna.tau|v}} de cada 100 hijos, más que ningún otro operador. Bajar esa tasa a un tercio no mostró diferencia: {{opf.solo.idp.tau.baja.razon|vic}} veces el nivel (20 semillas).
- En las cien mezclas no se distingue un efecto de la constante de tiempo en el nivel: {{opef.idp.tau|vic}} s en el doble péndulo, {{opef.hopper.tau|vic}} m en Hopper y {{opef.walker.tau|vic}} m en Walker2d por cada 10 de cada 100 hijos más.

## No se puede escribir
- Que una tasa alta en la mezcla de Optuna prueba que el operador sirve. Optuna busca las once tasas juntas, y este caso muestra que una se puede mover sin que el nivel cambie de forma distinguible.
- Que estas redes necesitan más memoria, o menos. No se midió con qué constantes terminan.

## Ojo
- Pedirlo tres veces menos desde la mitad de la corrida dio un poco más en el doble péndulo: {{opf.solo.idp.tau.baja.mitad.razon|vic}} veces la mezcla de Optuna. Es una de varias pruebas parecidas, y la diferencia es chica.
- La constante es de la neurona que recibe el pulso y no de cada conexión. Todo lo que excita a una neurona se apaga con la misma.
