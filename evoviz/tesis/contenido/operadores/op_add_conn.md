---
id: op_add_conn
tipo: operador
orden: 62
titulo: Agregar conexión
corto: Agregar conexión
respuesta: Une dos neuronas que no estaban unidas. En las cien mezclas es lo que más sube el nivel en el doble péndulo, {{opef.idp.add_conn}} por cada 10 de cada 100 hijos más. En Hopper el efecto queda en el borde y en Walker2d no se distingue de cero.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_add_conn
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 26, 27.1, 34.4, 58.3, 58.4, 60.4
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, evoviz/tesis/datos/op_une.csv, results/examenes_xi.csv
etiquetas: operador, add_conn, conexiones, estructura, sensores, Q-learning
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, op_del_conn, op_toggle, sensores_perdidos, q_operadores, diez_peores
a_mano: 10, 100, 95, 0, 11, 32, 50, 2
---
## Pie
Agregar conexión: une dos neuronas que no estaban unidas. A la izquierda, la red de ejemplo antes y después. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Elige al azar un par de neuronas que no estén unidas en ese sentido y pone una conexión de la primera a la segunda. Puede salir de cualquiera y llegar a una oculta o a una de motor, nunca a un sensor ni a la misma neurona. Se permite cerrar un ciclo.

La conexión nace prendida, con un peso al azar entre 0 y {{opc.w_init_max|v}}. Con {{opc.p_excitatory}} de probabilidad excita; si no, frena.

No se puede si ya no quedan pares sin unir. Una conexión apagada cuenta como puesta: para que vuelva a transmitir hay que prenderla.

## Qué muestra
En el doble péndulo, las mezclas que más lo piden son las que más tienden a aguantar en pie. En ese robot cada sensor parte unido sólo a dos neuronas de motor, y perder conexiones puede dejar a la red sin una señal que necesita.

Los métodos no coinciden. En el doble péndulo, el AOS con estado (Q-learning tabular) lo elige en todas sus decisiones y le da {{op.idp.rlqn.add_conn|v}} de cada 100 hijos. La mezcla de Optuna le da {{op.idp.optuna.add_conn|v}}, y el AOS sin estado (AP), {{op.idp.ap.add_conn|v}}.

Lo que une depende de cómo está la red. En una red típica sin neuronas ocultas, {{opf.une.idp.sin|v}}, {{opf.une.hopper.sin|v}} y {{opf.une.walker.sin|v}} de cada 100 conexiones nuevas irían de un sensor a un motor en el doble péndulo, Hopper y Walker2d. Con 11 a 32 ocultas serían {{opf.une.idp.pocas|v}}, {{opf.une.hopper.pocas|v}} y {{opf.une.walker.pocas|v}}. Con más de 100, casi ninguna.

## Se puede escribir
- En las cien mezclas al azar, las que más piden agregar conexión tienden a aguantar más en el doble péndulo: {{opef.idp.add_conn|vic}} s por cada 10 de cada 100 hijos más. Es el operador que más sube ahí.
- En el doble péndulo, el AOS con estado (Q-learning tabular) pide agregar conexión para {{op.idp.rlqn.add_conn|v}} de cada 100 hijos; el AOS sin estado (AP), para {{op.idp.ap.add_conn|v}}.
- Mientras más neuronas ocultas tiene la red, menos veces une un sensor con un motor. En una red típica del doble péndulo lo harían {{opf.une.idp.sin|v}} de cada 100 conexiones nuevas si no hay ocultas, y {{opf.une.idp.pocas|v}} si hay entre 11 y 32.

## No se puede escribir
- Que le conviene a cualquier robot. En Hopper el intervalo toca el cero, {{opef.hopper.add_conn|vic}} m, y en Walker2d lo incluye, {{opef.walker.add_conn|vic}} m.
- Que por esto el AOS con estado rinde más que el AOS sin estado. Esa comparación espera la confirmación con semillas nuevas.

## Ojo
- En Hopper se probó pedirlo tres veces menos desde el comienzo, y el nivel no bajó: {{opf.solo.hopper.add_conn.baja.razon|vic}} veces la mezcla de Optuna.
- Cuántas unirían un sensor con un motor se contó en redes finales de corridas ya hechas, mirando qué pares les quedaban sin unir; el número es la mediana entre redes. En una red llena es casi cero porque hay muchos más pares para elegir, y la mayoría pasa por una oculta.
