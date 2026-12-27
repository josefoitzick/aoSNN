---
id: ap_senal
tipo: figura
orden: 70
titulo: ¿Por qué cuesta aprender dentro de una sola corrida?
corto: Lo que cuesta aprender
respuesta: Porque el azar tapa la diferencia. Distinguir el mejor operador del peor, por lo que sube el robot, pide al menos {{apsenal.idp.corridas|v}}, {{apsenal.hopper.corridas|v}} y {{apsenal.walker.corridas}} enteras. AP tiene una.
estado: listo
figura: ap_senal
tabla: ap_senal
corridas: 300, 300 y 200 medias corridas en lo que cambia por azar (doble péndulo, Hopper y Walker2d); 200 por robot en lo que separa a los operadores; otras 100 por robot, con decisiones al azar, en la correlación
seccion: 34.4, 58.2
datos: results/senales.csv, results/que_empuja.csv, results/rango_hijo.csv, results/rl_decisiones.csv.gz
etiquetas: AP, señal, ruido, premio, avance del robot
relacionados: ap_premio, q_entrenamiento, qlearning, costo, op_efecto
a_mano: 75, 80, 95, 100, 750
---
## Pie
Arriba, cuánto cambia por azar el nivel del robot en 75 generaciones y cuánto separa, en ese mismo tramo, al mejor operador del peor. Abajo, una cuenta con esos dos números: cuántas corridas enteras harían falta para distinguirlos 80 de cada 100 veces, con 95 % de confianza. El cuadro naranjo es la única que tiene el AOS sin estado (AP).

## Qué muestra
La forma más directa de saber qué operador conviene es usarlo un rato y mirar si el robot sube. El problema es que el robot sube y baja solo.

En el doble péndulo el nivel se mueve por azar {{apsenal.idp.azar}} de un tramo a otro. Lo que separa al mejor operador del peor es {{apsenal.idp.separa}}. En Hopper y en Walker2d pasa algo parecido: {{apsenal.hopper.azar}} contra {{apsenal.hopper.separa}}, y {{apsenal.walker.azar}} contra {{apsenal.walker.separa}}. Hay que repetir muchas veces para que el promedio lo muestre.

De ahí salen dos caminos. AP usa una señal más rápida, el lugar que logra cada hijo entre sus hermanos. Con ella el primero y el último se distinguen en {{apsenal.idp.generaciones|v}}, {{apsenal.hopper.generaciones|v}} y {{apsenal.walker.generaciones}}, pero esa señal mide otra cosa. El AOS con estado de la tesis sí mira lo que sube el robot, y por eso junta antes muchas corridas: {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos.

## Cómo se hizo
Lo que cambia por azar es el desvío del avance en tramos de 75 generaciones, en las corridas de las cien mezclas. Lo que separa a los operadores sale de las mismas mezclas: la distancia entre el que más sube y el que menos, repartida entre los tramos, si el elegido recibe la mitad de los hijos.

Con esos dos números se calcula cuántos tramos por operador hacen falta para verlo 80 de cada 100 veces, con 95 % de confianza. Son once operadores y 100 tramos por corrida entera.

## Se puede escribir
- En 75 generaciones el nivel cambia por azar {{apsenal.idp.azar}}, {{apsenal.hopper.azar}} y {{apsenal.walker.azar}}. El mejor operador y el peor se separan en {{apsenal.idp.separa}}, {{apsenal.hopper.separa}} y {{apsenal.walker.separa}}.
- Para distinguirlos por lo que sube el robot harían falta al menos {{apsenal.idp.corridas|v}}, {{apsenal.hopper.corridas|v}} y {{apsenal.walker.corridas}} enteras; un AOS sin estado dispone de una.
- Con el premio de AP el primero y el último se distinguen en unas {{apsenal.idp.generaciones}} o menos, porque se mide hijo por hijo. Ese premio no dice cuánto sube el robot.
- Lo que sube el robot en las 750 generaciones siguientes apunta mejor a la mezcla que conviene. Su correlación con el nivel de las cien mezclas es de {{appremio.idp.avance}} {{appremio.idp.avance|ic}} en el doble péndulo, {{appremio.hopper.avance}} {{appremio.hopper.avance|ic}} en Hopper y {{appremio.walker.avance}} {{appremio.walker.avance|ic}} en Walker2d, y sólo la primera deja fuera el cero. La del premio de AP es de {{appremio.idp.orienta}}, {{appremio.hopper.orienta}} y {{appremio.walker.orienta}}.

## No se puede escribir
- Que es imposible aprender dentro de una corrida. La cuenta vale para esta señal y para tramos de 75 generaciones.
- Que con {{apsenal.idp.corridas}} alcanza. Es un mínimo: el mejor operador y el peor se eligieron después de ver los datos, y eso agranda la distancia entre ellos.
- Que ésta es la razón de que AP no rinda más. Explica por qué usa otra señal, no qué pasaría si usara ésta.

## Ojo
- La cuenta no tenía regla escrita antes: es una descripción hecha con corridas viejas.
- Supone que lo que separa a los operadores se acumula parejo durante la corrida. Si algún operador rinde mucho más al principio, ahí se vería antes.
- No es la cuenta de cuántas corridas necesita el Q-learning. Él no tiene que distinguir los once operadores, sino encontrar uno que sirva, y su premio junta lo que el robot sube en diez tramos, no en uno.
