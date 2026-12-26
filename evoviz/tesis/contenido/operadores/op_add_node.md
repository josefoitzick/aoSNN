---
id: op_add_node
tipo: operador
orden: 65
titulo: Agregar neurona
corto: Agregar neurona
respuesta: Pone una neurona oculta en medio de una conexión. En las cien mezclas es el único que baja el nivel en los tres robots: {{opef.idp.add_node}} en el doble péndulo, {{opef.hopper.add_node}} en Hopper y {{opef.walker.add_node}} en Walker2d por cada 10 de cada 100 hijos más.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_add_node
grafico: culpable
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 16.3, 26, 27.1, 34.1, 34.4, 58.3, 58.4, 60.5
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, evoviz/tesis/datos/op_sin_uno.csv, evoviz/tesis/datos/op_golpe.csv, results/diez_peores.csv, results/examenes_xi.csv
etiquetas: operador, add_node, neuronas ocultas, estructura, tamaño de la red, red llena
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, op_del_node, cuenta_tamano, forma_red, tamano_causa, diez_peores
ver: carpeta mullo/H20_nodos_idp mjidp sin_addnodo | Ver las corridas sin agregar neurona
a_mano: 10, 100, 95, 5, 1, 20, 90, 50, 2
---
## Pie
Agregar neurona: pone una neurona oculta en medio de una conexión, que se apaga. A la izquierda, la red de ejemplo antes y después. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Elige al azar una conexión prendida, la apaga y pone en su lugar una neurona oculta con dos conexiones. La que entra excita, con peso {{opc.add_node_in_weight|v}}. La que sale hereda el peso y el signo de la vieja.

La neurona nace con uno de los seis tipos, al azar, y sin corriente base. Sus constantes de tiempo parten en 5 ms para lo que la excita y 10 ms para lo que la frena.

Es una de las dos mutaciones de estructura del NEAT original, de {{ref.stanley2002}}. Allá la conexión que entra lleva peso 1, para alterar poco la red. Aquí lleva {{opc.add_node_in_weight|v}}: con peso 1, una neurona de disparo regular no llega a disparar.

No se puede si no hay conexiones prendidas o si la red ya tiene {{opc.max_hidden|v}} ocultas.

## Qué muestra
Es el único de los once que baja el nivel en los tres robots. Para Hopper y Walker2d eso estaba predicho antes de ver ningún resultado, con otra medida, y se cumplió.

Una sola neurona de más se nota poco en una red entrenada de Walker2d, que conserva {{opf.golpe.walker.add_node}} de su examen. En Hopper conserva {{opf.golpe.hopper.add_node}} y en el doble péndulo, cuyas redes son las más chicas, {{opf.golpe.idp.add_node}}. Pero se juntan: si se agregan más de las que se borran, la red crece durante toda la corrida.

En el doble péndulo se probó sacarlo de la mezcla uniforme. Los otros diez se repartieron sus hijos, y el nivel pasó de {{opf.sin.ninguno}} a {{opf.sin.add_node}}. Sin él, la red no llega a tener ninguna neurona oculta.

## Se puede escribir
- En las cien mezclas al azar, agregar neurona es el único operador que baja el nivel en los tres robots: {{opef.idp.add_node|vic}} s en el doble péndulo, {{opef.hopper.add_node|vic}} m en Hopper y {{opef.walker.add_node|vic}} m en Walker2d por cada 10 de cada 100 hijos más.
- En el doble péndulo, la mezcla uniforme sin agregar neurona rinde {{opf.sin.add_node.razon|vic}} veces lo que rinde completa (10 semillas).
- Las mezclas de Optuna casi no lo piden: {{op.idp.optuna.add_node|v}} de cada 100 hijos en el doble péndulo y menos de 1 en Hopper.

## No se puede escribir
- Que agregar una neurona siempre daña. De cada 100 hijos recién nacidos con este cambio, mejoran {{oph.idp.add_node.mejor|v}}, {{oph.hopper.add_node.mejor|v}} y {{oph.walker.add_node.mejor|v}} en el doble péndulo, Hopper y Walker2d.
- Que es el único culpable. En la misma prueba, sacar borrar neurona también subió el nivel, a {{opf.sin.del_node}}. El nivel va junto con cómo queda la red entera, y eso depende de los once.
- Que esto vale con recursos amplios. El efecto se midió con 20 redes.

## Ojo
- En el doble péndulo, pedirlo al triple partiendo de la mezcla de Optuna no mostró diferencia: {{opf.solo.idp.add_node.sube.razon|vic}} veces. Esa mezcla lo pide para {{op.idp.optuna.add_node|v}} de cada 100 hijos, y el triple sigue siendo poco.
- Entre las 10 peores mezclas sólo se carga en Walker2d: {{opf.diez.walker.add_node|v}} de cada 100 hijos, contra {{opf.diez.walker.add_node.otras|v}} en las otras 90.
