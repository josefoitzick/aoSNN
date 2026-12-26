---
id: op_toggle
tipo: operador
orden: 64
titulo: Apagar o prender conexión
corto: Apagar o prender conexión
respuesta: Apaga una conexión sin borrarla, o prende una que estaba apagada. En las cien mezclas su efecto en el nivel no se distingue de cero en ningún robot: {{opef.idp.toggle}} en el doble péndulo, {{opef.hopper.toggle}} en Hopper y {{opef.walker.toggle}} en Walker2d por cada 10 de cada 100 hijos más.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_toggle
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 26, 27.1, 34.4, 58.3, 58.4, 60.5
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, evoviz/tesis/datos/op_golpe.csv, evoviz/tesis/datos/op_golpe_tamano.csv, results/examenes_xi.csv
etiquetas: operador, toggle, conexiones, apagar, prender, gen apagado
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, op_del_conn, op_add_node, tres_sensores, sensores_perdidos
a_mano: 10, 100, 95, 16, 1, 50, 2
---
## Pie
Apagar o prender conexión: apaga una conexión sin borrarla, o prende una apagada. A la izquierda, la red de ejemplo antes y después. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Elige una conexión al azar y la cambia de estado: la prendida se apaga y la apagada se prende. El peso y el signo se guardan, así que el cambio se puede deshacer.

Una conexión apagada no transmite, pero sigue en la red y pasa a los hijos. Las hay también porque agregar una neurona apaga la conexión que parte en dos.

Es el único operador que vuelve a prender una conexión; fuera de él, sólo puede hacerlo un cruce. Se puede aplicar a cualquier red que tenga conexiones.

## Qué muestra
Cuánto cuesta apagar una sola conexión va junto con cuántas tiene la red. Una red ya entrenada conserva {{opf.golpe.idp.toggle}} de su examen en el doble péndulo, {{opf.golpe.hopper.toggle}} en Hopper y {{opf.golpe.walker.toggle}} en Walker2d. Las del doble péndulo son las más chicas: tienen unas {{opf.golpe.idp.conexiones|v}} conexiones prendidas (la mediana), contra {{opf.golpe.hopper.conexiones|v}} en Hopper y {{opf.golpe.walker.conexiones|v}} en Walker2d.

En Hopper se ve lo mismo sin cambiar de robot: {{opf.golpe.hopper.chicas|n}} redes chicas, de {{opf.golpe.hopper.chicas.desde|v}} a {{opf.golpe.hopper.chicas.hasta|v}} conexiones, conservan {{opf.golpe.hopper.chicas}}, y {{opf.golpe.hopper.grandes|n}} grandes, de {{opf.golpe.hopper.grandes.desde|v}} a {{opf.golpe.hopper.grandes.hasta|v}}, conservan {{opf.golpe.hopper.grandes}}.

Ningún método lo carga. NEAT estándar lo pide para {{op.idp.estandar.toggle|v}} de cada 100 hijos, y el AOS sin estado (AP), para {{op.idp.ap.toggle|v}}, {{op.hopper.ap.toggle|v}} y {{op.walker.ap.toggle|v}} en el doble péndulo, Hopper y Walker2d.

En las cien mezclas, pedirlo más no va junto con un nivel distinto. En el doble péndulo se probó además pedirlo tres veces más, y tampoco hubo diferencia: {{opf.solo.idp.toggle.sube.razon|vic}} veces la mezcla de Optuna.

## Se puede escribir
- Una red ya entrenada a la que se le apaga una conexión, sin dejarla evolucionar, conserva {{opf.golpe.idp.toggle|vic}} % de su examen en el doble péndulo, {{opf.golpe.hopper.toggle|vic}} % en Hopper y {{opf.golpe.walker.toggle|vic}} % en Walker2d (16 redes por robot).
- En las cien mezclas no se distingue un efecto de apagar o prender conexiones en el nivel: {{opef.idp.toggle|vic}} s en el doble péndulo, {{opef.hopper.toggle|vic}} m en Hopper y {{opef.walker.toggle|vic}} m en Walker2d por cada 10 de cada 100 hijos más.

## No se puede escribir
- Que el doble péndulo lo aguanta menos por ser el doble péndulo. Sus redes son más chicas, y con las redes chicas de Hopper la diferencia no se separa del azar.
- Que apagar es lo mismo que borrar. Una conexión apagada puede volver con su peso; una borrada, no.
- Que a Hopper y a Walker2d les sobran conexiones. Una sola se nota poco. Pero si a la red se le quita 1 de cada 10 entre los sensores y los motores, conserva {{opf.golpe.idp.corta_10}} de su examen en el doble péndulo, {{opf.golpe.hopper.corta_10}} en Hopper y {{opf.golpe.walker.corta_10}} en Walker2d.

## Ojo
- Son 16 redes por grupo, o menos. Que además influya el robot no queda descartado.
- En esta tesis el tamaño de la red cuenta también las conexiones apagadas. Apagar no achica la red; borrar, sí.
