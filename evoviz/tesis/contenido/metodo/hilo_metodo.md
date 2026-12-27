---
id: hilo_metodo
tipo: texto
orden: 1
titulo: Cómo se cuenta este capítulo
corto: El hilo del capítulo
respuesta: Primero los robots y el controlador, después cómo se mide, qué hace NEAT y qué métodos se comparan, y al final cómo se decide si una diferencia es de verdad.
estado: borrador
figura:
tabla:
grafico:
corridas:
seccion:
datos:
etiquetas: hilo, guion, capítulo, método
relacionados: robots, controlador, controlador_parametros, controlador_grilla, medida, corrida, neat_parametros, recursos, mezclas, optuna, metodos_parametros, estadistica, reproducir, campanas
ver:
a_mano: 11, 15, 23, 28, 100, 150
---
## El orden
- Se trabaja con tres robots de una librería pública, de menos a más complejo: {{robot.idp.sensores}} y {{robot.idp.motores}} en el doble péndulo, {{robot.hopper.sensores|v}} y {{robot.hopper.motores|v}} en Hopper, {{robot.walker.sensores|v}} y {{robot.walker.motores|v}} en Walker2d (diagrama: Los tres robots).
- Los controla una red de neuronas de pulsos. Cada sensor le da corriente a dos neuronas y cada motor obedece a la diferencia entre otras dos (diagrama: De sensor a motor).
- El controlador es el mismo en los tres. Sólo cambian lo que fija cada robot, la escala de sus sensores y una ganancia: {{robot.idp.ganancia}}, {{robot.hopper.ganancia}} y {{robot.walker.ganancia}} (tabla: Parámetros del controlador).
- Se eligió antes de las comparaciones, entre 15 formas de conectar la red con el robot. La elegida llega en promedio a {{grilla.puntaje.current.trace50}} de lo mejor de cada robot y la segunda, a {{grilla.puntaje.current.count}} (figura: La elección del controlador).
- El nivel de una corrida es un examen de 100 episodios nuevos. El puntaje con que se elige la red no sirve para eso, porque está inflado: en el doble péndulo, con la mezcla uniforme, {{examen.limitados.idp.elegir}} contra {{examen.limitados.idp.examen}}. Aquí se define también qué es fracasar, una cota y una red sana, que se usan en todo lo que sigue (diagrama: Cómo se mide).
- NEAT es el mismo para todos los métodos, con los mismos pasos (tabla: Una corrida, paso a paso) y los mismos números (tabla: Parámetros de NEAT). Cada hijo recibe a lo más un cambio, y lo único que un método decide es cuál.
- El mismo gasto, {{rec.evaluaciones|v}} evaluaciones, se reparte de dos formas. Con {{rec.amplios.redes|v}} redes nacen {{rec.amplios.hijos}} por generación. Con {{rec.limitados.redes|v}} redes son {{rec.limitados.hijos|v}}, y hay que repartirlos entre 11 operadores (figura: Amplios y limitados).
- Las referencias son mezclas fijas: las tasas estándar, la uniforme y una mezcla buscada para cada robot. También lo son las cien que se sortean para el capítulo siguiente (tabla: Las mezclas fijas).
- Esa última la buscó Optuna con {{trial.corridas|v}} medias corridas por robot. Con recursos limitados, y repetida con semillas nuevas, da {{trial.repetida.limitados.idp.optuna}} en el doble péndulo contra {{trial.repetida.limitados.idp.uniforme}} de la uniforme. En Hopper no se distinguen, y en Walker2d eligió a la propia uniforme (figura: La búsqueda de Optuna).
- Los dos métodos que cambian la mezcla son el AOS sin estado (AP), que no pide corridas previas, y el AOS con estado (Q-learning tabular), que aprende antes una tabla en cada robot (tabla: Parámetros de los métodos).
- Los métodos se comparan con las mismas semillas y con una regla escrita antes. Los intervalos cuentan el azar de las mezclas y el de las semillas (texto: Semillas, intervalos y reglas, con sus fórmulas).
- Una corrida se repite con una sola orden (texto: Repetir una corrida).
- Cierra con el tamaño del trabajo, {{camp.tabla.cuantas}}. El total de corridas es el que ya dio la introducción, {{recor.total}} (tabla: Las campañas).

## Cómo empieza
Para saber si un método de selección de operadores sirve, hay que dejar quieto todo lo demás. Los métodos de esta tesis se prueban en los mismos tres robots, con el mismo controlador y la misma evolución, y se miden con el mismo examen. Lo único que cambia de uno a otro es con qué operador nace cada hijo.

Este capítulo dice cómo quedó fija cada una de esas cosas. El controlador se eligió antes, con NEAT de tasas fijas, y no se volvió a tocar.

## Cómo termina
Con los robots, el controlador, los recursos y el examen fijos, falta la primera pregunta: si importa cuánto se usa cada operador. Si cualquier mezcla llegara al mismo nivel, no habría nada que adaptar. El capítulo siguiente sortea cien mezclas y las prueba en los tres robots.

## Qué hay que declarar aquí
- La regla de empates del cruce no es la del NEAT original (Parámetros de NEAT).
- Con 150 redes Optuna no llegó a proponer ninguna mezcla. Probó dos fijadas de antes y 28 sorteadas, las mismas en los tres robots (La búsqueda de Optuna).
- En Hopper y en Walker2d el AOS con estado se corrió en un servidor y sus rivales en otro (Semillas, intervalos y reglas).
- En octubre y noviembre se compararon métodos en otras tareas y con otro controlador. Esas corridas sirvieron para decidir qué estudiar y no entran en las comparaciones (Las campañas).
- El código con que se corrió desde la tarde del 23 de diciembre todavía no está guardado con un nombre de versión (Repetir una corrida).
