---
id: familias
tipo: diagrama
orden: 40
titulo: ¿En qué se distinguen un AOS sin estado y un AOS con estado?
corto: Las dos familias
respuesta: En lo que miran para decidir. El AOS sin estado mira cómo salieron los hijos de cada operador y lleva una sola lista de notas. El AOS con estado mira además cómo está la red, y lleva una lista para cada situación.
estado: listo
figura: familias
tabla:
grafico:
seccion: 11, 14, 19, 56, 57.1, 58
datos: results/rango_hijo.csv, data/politica/rl/qn_hopper.txt, src/selector.cpp, docs/notes/todo-lo-probado.md, data/politica/rl/qn_walker.txt
etiquetas: AOS sin estado, AOS con estado, AP, Q-learning, notas, métodos probados, MW, UCB, árboles
relacionados: idea, ap, qlearning, ap_premio, busqueda37, antes_q, preg_mira_red, preg_versiones
ver:
a_mano: 23, 37, 75, 500
---
## Pie
AOS sin estado y AOS con estado, tal como los usa la tesis. A la izquierda, cada punto es un hijo: arriba de la raya salió mejor que su padre, y abajo, peor. La franja es la nota promedio de cada operador en Hopper, medida con la mezcla uniforme. A la derecha, la tabla que aprendió el AOS con estado en Hopper, con una fila por situación de la red y una columna por operador. Más color es mejor nota, y la casilla con un punto es la del operador elegido. Los hijos y las redes son dibujos; las notas son datos.

## Qué muestra
Las dos familias trabajan igual: le ponen una nota a cada operador y le dan más hijos al que tiene la mejor. Se distinguen en lo que miran para poner la nota.

Un AOS sin estado mira el pasado reciente. Si los hijos de un operador mejoran a sus padres más que los de otros operadores, su nota sube. Hay una sola nota por operador, así que en un momento dado elige lo mismo para una red casi sin conexiones que para una llena de neuronas.

Un AOS con estado mira además en qué situación está la red. Guarda una lista de notas para cada situación, y puede pedir borrar neuronas cuando sobran y otra cosa cuando no. A cambio tiene mucho más que aprender: en esta tesis, una nota por operador en cada una de nueve situaciones.

## Cómo se hizo
Las notas de la izquierda son el lugar promedio de los hijos de cada operador dentro de su generación, ordenados por cuánto mejoraron a su padre. Es lo que premia AP. Se midieron en la primera mitad de nueve corridas de Hopper con la mezcla uniforme. Ahí la más alta es la de corriente base, {{marco.nota.i_offset}}, apenas sobre la de borrar neurona, {{marco.nota.del_node}}. Cuando es AP quien reparte, lo que más pide es borrar neurona.

La tabla de la derecha es la que se usa en las pruebas. Cada fila va de su nota más baja a la más alta.

El AOS sin estado de la tesis se eligió comparando 37 variantes de nueve métodos, los que nombra la figura. En total, hasta el 23 de diciembre se probaron {{def.versiones.sin}} versiones sin estado y {{def.versiones.con}} con estado.

## Se puede escribir
- Un AOS sin estado reparte los hijos según el resultado reciente de cada operador. Un AOS con estado usa además la situación en que está la búsqueda. Aquí esa situación es el tamaño de la red: cuántas neuronas y cuántas conexiones tiene.
- El AOS sin estado de la tesis es AP, la regla de {{ref.thierens2005}}. Salió de comparar 37 variantes de nueve métodos. El AOS con estado es un Q-learning tabular.
- El AOS sin estado aprende dentro de la misma corrida. El AOS con estado aprende antes, con {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos.

## No se puede escribir
- Que todo AOS con estado se entrena antes. Hay métodos publicados que aprenden durante la corrida. Aquí se entrena antes porque el avance del robot cambia mucho por azar. Con lo que sube en 75 generaciones, distinguir al mejor operador del peor pide al menos {{apsenal.idp.corridas}} enteras en el doble péndulo y {{apsenal.hopper.corridas|v}} en Hopper.
- Que mirar la red hace rendir más. En el doble péndulo y en Walker2d la tabla pide el mismo operador en todas las situaciones. En ninguno de los dos hizo falta mirar la red. En Hopper no se sabe.
- Que los métodos que no se eligieron son malos. Se probaron con pocas configuraciones cada uno, en estos robots.

## Ojo
- La tabla de Hopper va aquí como ejemplo. Lo que pide no es firme: borrar neurona entró con la última tanda del entrenamiento.
- La figura compara dos métodos concretos. Otros AOS con estado miran otras cosas, como en qué etapa va la búsqueda o qué tan bueno es el padre.
- La versión anterior del AOS con estado, con árboles, pedía más de 500 corridas previas por robot. Se dejó por cara y por difícil de explicar.
- SARSA y PPO, otros dos métodos de aprendizaje por refuerzo, corrieron una tanda de entrenamiento en el doble péndulo y no llegaron a la prueba.
