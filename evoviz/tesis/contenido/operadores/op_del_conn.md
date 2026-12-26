---
id: op_del_conn
tipo: operador
orden: 63
titulo: Borrar conexión
corto: Borrar conexión
respuesta: Quita una conexión. En las cien mezclas es lo que más baja el nivel en el doble péndulo, {{opef.idp.del_conn}}, y en Hopper, {{opef.hopper.del_conn}}, por cada 10 de cada 100 hijos más. En promedio, las 10 peores de cada robot lo piden más del doble que las otras 90.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_del_conn
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 26, 27.1, 34.1, 34.2, 34.4, 58.3, 58.4
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, results/diez_peores.csv, results/examenes_xi.csv
etiquetas: operador, del_conn, conexiones, podar, borrar, mezcla mala, diez peores
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, op_add_conn, op_toggle, diez_peores, sensores_perdidos, forma_red
a_mano: 10, 100, 90, 95, 50, 2
---
## Pie
Borrar conexión: quita una conexión. A la izquierda, la red de ejemplo antes y después. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Elige una conexión al azar, prendida o apagada, y la saca de la red con su peso y su signo. Si más tarde se vuelven a unir esas dos neuronas, la conexión nace con otro peso.

No se puede si a la red le queda una sola.

El NEAT original, de {{ref.stanley2002}}, sólo agrega. Borrar conexiones ya se hacía en trabajos anteriores, como el de {{ref.angeline1994}}.

## Qué muestra
En el doble péndulo y en Hopper es lo que más tienen en común las mezclas malas. En promedio, las 10 peores lo piden para {{opf.diez.idp.del_conn|v}} y {{opf.diez.hopper.del_conn|v}} de cada 100 hijos; las otras 90, para {{opf.diez.idp.del_conn.otras|v}} y {{opf.diez.hopper.del_conn.otras|v}}. En Walker2d hay dos maneras de salir mal: de sus 10 peores, {{opf.cargan.walker|v}} piden borrar conexión más del doble que la uniforme, y otras {{opf.agregan.walker|v}} piden agregar neurona más del doble.

A la mayoría de los hijos, perder una conexión no los arruina: pierden más de un quinto de su puntaje {{oph.idp.del_conn.pierde|v}}, {{oph.hopper.del_conn.pierde|v}} y {{oph.walker.del_conn.pierde|v}} de cada 100 en el doble péndulo, Hopper y Walker2d. El daño se junta con las generaciones. Si se borra más de lo que se agrega, los sensores se van quedando sin conexión con los motores.

En Walker2d el efecto no se distingue de cero. Ahí cada sensor parte unido a doce neuronas de motor, y cuesta más que las pierda a todas.

## Se puede escribir
- En promedio, las 10 peores mezclas piden borrar conexión más del doble que las otras 90: {{opf.diez.idp.del_conn|v}} contra {{opf.diez.idp.del_conn.otras|v}} de cada 100 hijos en el doble péndulo, {{opf.diez.hopper.del_conn|v}} contra {{opf.diez.hopper.del_conn.otras|v}} en Hopper y {{opf.diez.walker.del_conn|v}} contra {{opf.diez.walker.del_conn.otras|v}} en Walker2d.
- Por cada 10 de cada 100 hijos más para borrar conexión, el nivel cambia {{opef.idp.del_conn|vic}} s en el doble péndulo y {{opef.hopper.del_conn|vic}} m en Hopper, según las cien mezclas al azar.

## No se puede escribir
- Que baja el nivel en los tres robots. En Walker2d el intervalo incluye el cero: {{opef.walker.del_conn|vic}} m.
- Que nunca hay que borrar conexiones. Las mezclas de Optuna lo piden, para {{op.idp.optuna.del_conn|v}} de cada 100 hijos en el doble péndulo y {{op.hopper.optuna.del_conn|v}} en Hopper, aunque piden agregar conexión más del doble.

## Ojo
- Las 10 peores salen de las mismas cien mezclas con que se calcula el efecto. No son dos pruebas independientes.
- No todas las mezclas malas borran mucho. De las 10 peores, piden borrar conexión más del doble que la uniforme {{opf.cargan.idp|v}} en el doble péndulo, {{opf.cargan.hopper|v}} en Hopper y {{opf.cargan.walker|v}} en Walker2d. De las otras 90 lo hacen {{opf.cargan.idp.otras|v}}, {{opf.cargan.hopper.otras|v}} y {{opf.cargan.walker.otras|v}}.
- En Walker2d se probó pedirlo tres veces menos desde el comienzo, y el nivel no subió: {{opf.solo.walker.del_conn.baja.razon|vic}} veces la mezcla uniforme.
