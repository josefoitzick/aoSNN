---
id: q_tabla
tipo: figura
orden: 20
titulo: ¿Qué aprendió la tabla?
corto: La tabla que aprendió
respuesta: En el doble péndulo pide agregar conexión en las {{qtab.idp.pide.add_conn|v}} casillas y en Walker2d, invertir signo en las {{qtab.walker.pide.flip_polarity|v}}: ahí mirar la red no cambia nada. En Hopper pide borrar neurona en {{qtab.hopper.pide.del_node|v}} e invertir signo en {{qtab.hopper.pide.flip_polarity|v}}, según cómo está la red.
estado: listo
figura: q_tabla
corridas: 220 medias corridas de entrenamiento en el doble péndulo y 260 en cada uno de los otros dos; 49 decisiones por media corrida
seccion: 34.4, 56, 58.2, 58.3, 58.4, 58.5, 58.6, 58.7
datos: data/politica/rl/qn_idp.txt, data/politica/rl/qn_hopper.txt, evoviz/tesis/datos/q_apoyo.csv, data/politica/rl/qn_walker.txt
etiquetas: Q-learning, tabla, casilla, agregar conexión, borrar neurona, invertir signo
relacionados: q_esquema, q_entrenamiento, q_operadores, op_efecto, op_add_conn, op_del_node, op_flip_polarity
a_mano: 100, 10
---
## Pie
Qué operador pide el AOS con estado en cada situación de la red, al terminar su entrenamiento. Las filas dicen cuántas neuronas tiene la red y las columnas, cuántas conexiones, siempre comparadas con las del comienzo. El número es cuántas decisiones del entrenamiento se tomaron en esa casilla; mientras más tenue el color, menos fueron. Con raya cortada, las casillas por las que nunca pasó. La tabla se hizo con {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos.

## Qué muestra
En el doble péndulo la respuesta es la misma en todas las casillas: agregar conexión. El método encontró una mezcla fija que le sirve a ese robot, y para usarla no hace falta mirar la red.

En Hopper hay dos respuestas. Si la red conserva casi todas sus conexiones y no pasa del triple de neuronas, la tabla pide invertir el signo de una conexión. En las demás casillas pide borrar neurona. Esa respuesta se armó recién al final del entrenamiento y es débil.

La red de Hopper parte sin neuronas ocultas, y borrar neurona sólo se sortea cuando hay alguna. En la práctica, entonces, ahí la tabla dice que no se junten neuronas y que lo demás se reparta casi parejo.

En Walker2d la respuesta también es una sola: invertir signo. Como en el doble péndulo, es una mezcla fija elegida para ese robot.

## Cómo se hizo
Cada {{qreg.cada}} se elige un operador y se anota en qué casilla estaba la red. Al final, cada casilla se queda con el operador que más hizo subir al robot en las {{qreg.plazo}} siguientes. Son {{qtab.idp.decisiones}} en el doble péndulo, {{qtab.hopper.decisiones|v}} en Hopper y {{qtab.walker.decisiones|v}} en Walker2d.

Una casilla con pocas decisiones se apoya en lo aprendido con las nueve juntas. Las que no tienen ninguna repiten eso mismo.

Las tablas de Hopper y de Walker2d quedaron anotadas antes de abrir sus pruebas.

## Se puede escribir
- En el doble péndulo el AOS con estado aprendió a pedir agregar conexión en todas las casillas. Equivale a una mezcla fija elegida para ese robot, y no le hizo falta mirar la red.
- En Hopper su tabla pide borrar neurona o invertir el signo de una conexión, según cuántas conexiones y neuronas tiene la red.
- En Walker2d el AOS con estado aprendió a pedir invertir signo en todas las casillas. Equivale a una mezcla fija elegida para ese robot.
- Con las mismas reglas, lo que pide en el doble péndulo no aparece en Hopper ni en Walker2d. El AOS sin estado (AP), en cambio, pide más que nada borrar neurona en los tres robots.

## No se puede escribir
- Que en Hopper aprendió qué operador conviene. Su respuesta cambió al final del entrenamiento, y al usarla no se puede decir que rinda más que repartir parejo: {{p10d.hopper.rlqn_uniforme}} {{p10d.hopper.rlqn_uniforme|ic}}.
- Que en Walker2d aprendió qué operador conviene. No se ha revisado qué tan firme es su tabla, y al usarla no se puede decir que rinda más que repartir parejo: {{p10d.walker.rlqn_uniforme}} {{p10d.walker.rlqn_uniforme|ic}}.
- Que mirar la red ayuda. En el doble péndulo y en Walker2d no hizo falta. En Hopper faltan dos rivales: la misma tabla sin mirar la red, y una mezcla fija que borre tanto como ella.
- Que nueve casillas del doble péndulo lo confirman por separado. Hay {{qtab.idp.vacias|v}} sin ninguna decisión, y todas parten de lo aprendido en conjunto.

## Ojo
- En Hopper las tres primeras tablas pedían invertir signo en casi todas las casillas. Borrar neurona aparece en la cuarta, en una sola, y llega a {{qtab.hopper.pide.del_node|v}} en la definitiva. Con otras corridas podría salir otra cosa.
- ¿Tiene sentido lo que pide? Calza con otra cuenta, hecha con las cien mezclas. Agregar conexión es lo que más sube al doble péndulo, {{opef.idp.add_conn}} por cada 10 hijos más, de cada 100. Borrar neurona e invertir signo están entre lo que más sube a Hopper, aunque poco: {{opef.hopper.del_node}} cada uno. En Walker2d, invertir signo es lo que más sube: {{opef.walker.flip_polarity}}. Se miró después y no es una prueba.
- En Walker2d la tabla ya pedía invertir signo con las primeras 100 medias corridas. La definitiva pide lo mismo. No se ha revisado si con otras corridas saldría la misma.
