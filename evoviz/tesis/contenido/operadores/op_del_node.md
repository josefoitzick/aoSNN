---
id: op_del_node
tipo: operador
orden: 66
titulo: Borrar neurona
corto: Borrar neurona
respuesta: Quita una neurona oculta con todas sus conexiones. Es lo que más pide el AOS sin estado (AP): {{op.idp.ap.del_node|v}}, {{op.hopper.ap.del_node|v}} y {{op.walker.ap.del_node|v}} de cada 100 hijos en el doble péndulo, Hopper y Walker2d. En las cien mezclas, sólo en Hopper se distingue un efecto en el nivel: {{opef.hopper.del_node}} por cada 10 de cada 100 hijos más.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_del_node
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 16.3, 26, 27.1, 34.4, 39.1, 58.3, 58.4
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, evoviz/tesis/datos/op_sin_uno.csv, results/malconf.csv, results/examenes_xi.csv
etiquetas: operador, del_node, neuronas ocultas, podar, borrar, AP, pedir no es recibir
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, op_add_node, ap_operadores, ap_premio, op_tiempo, donde_sirve
ver: carpeta mullo/F1P20_idp mjidp ref_uniforme,ap_ranklin_b08 | Ver las corridas del doble péndulo
a_mano: 100, 10, 95, 3750, 20, 50, 2
---
## Pie
Borrar neurona: quita una neurona oculta con todas sus conexiones. A la izquierda, la red de ejemplo antes y después. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Elige una neurona oculta al azar y la saca con todas sus conexiones, las que entran y las que salen. No pone nada en su lugar. Si por ahí pasaba el único camino de un sensor a los motores, ese camino se pierde.

No se puede si la red no tiene neuronas ocultas. Entonces se sortea otro operador, y tras {{opc.max_operator_tries|v}} intentos el hijo nace sin cambio.

No está en el NEAT original, de {{ref.stanley2002}}, que sólo agrega.

## Qué muestra
Es el favorito del AOS sin estado (AP) en los tres robots. Su premio compara al hijo con su padre, y borrar una neurona es de lo que menos estropea: en el doble péndulo, {{oph.idp.del_node.igual|v}} de cada 100 hijos rinden exactamente lo mismo que su padre.

Pedir no es recibir. En el doble péndulo lo pide para {{op.idp.ap.del_node|v}} de cada 100 hijos y lo reciben {{opf.recibe.idp.del_node|v}}, porque casi nunca queda una neurona que borrar. En Hopper lo reciben {{opf.recibe.hopper.del_node|v}} y en Walker2d, {{opf.recibe.walker.del_node|v}}.

Aun así, en el doble péndulo ese método necesita poder borrar. Sin los dos operadores que borran, a media corrida, llega a {{opf.borran.ap}} y fracasan {{opf.borran.ap.fracasan}} corridas. La mezcla uniforme, en el mismo caso, da {{opf.borran.uni}}.

## Se puede escribir
- El AOS sin estado (AP) pide sobre todo borrar neurona en los tres robots: {{op.idp.ap.del_node|v}} de cada 100 hijos en el doble péndulo, {{op.hopper.ap.del_node|v}} en Hopper y {{op.walker.ap.del_node|v}} en Walker2d. Lo reciben {{opf.recibe.idp.del_node|v}}, {{opf.recibe.hopper.del_node|v}} y {{opf.recibe.walker.del_node|v}}.
- Sin operadores que borren, a media corrida, el AOS sin estado (AP) llega a {{opf.borran.ap|vic}} s en el doble péndulo y la mezcla uniforme, a {{opf.borran.uni|vic}} s.
- En las cien mezclas, borrar neurona sube el nivel en Hopper, {{opef.hopper.del_node|vic}} m por cada 10 de cada 100 hijos más. En el doble péndulo queda en el borde, {{opef.idp.del_node|vic}} s, y en Walker2d no se distingue de cero, {{opef.walker.del_node|vic}} m.

## No se puede escribir
- Que el AOS sin estado (AP) aprendió que el robot necesita una red chica. Su premio no mira el tamaño.
- Que el AOS con estado (Q-learning tabular) aprendió en Hopper qué operador conviene. Que pida borrar neurona para {{op.hopper.rlqn.del_node|v}} de cada 100 hijos no lo demuestra.

## Ojo
- En otras partes se lee que lo pide para {{opef.hopper.del_node.ap|v}} de cada 100 hijos en Hopper y {{opef.walker.del_node.ap|v}} en Walker2d. Ahí se cuenta hasta la generación 3750; aquí, la corrida entera.
- Por qué el AOS sin estado (AP) se queda justo con éste no está explicado del todo. El premio promedio de agregar conexión y el de corriente base son parecidos o más altos.
- En Hopper, pedirlo tres veces más desde el comienzo dio {{opf.solo.hopper.del_node.sube}} contra {{opf.solo.hopper.base}}, {{opf.solo.hopper.del_node.sube.razon|vic}} veces la mezcla de Optuna. Es una de {{opf.solo.todas|v}} pruebas parecidas, con 20 semillas.
- En el doble péndulo, sacarlo de la mezcla uniforme también subió el nivel, de {{opf.sin.ninguno}} a {{opf.sin.del_node}}. Una lectura posible, sin probar: agregar una neurona apaga la conexión directa y, si después se borra esa neurona, el sensor queda sin camino.
