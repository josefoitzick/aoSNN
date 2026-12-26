Un término por bloque: «## término», su definición en una o dos frases y, si ayuda, una línea «elementos:» con los elementos que lo explican.
El orden alfabético lo pone el programa. Lo que va antes del primer término, como esto, no sale en ninguna parte.

## Operador
Un cambio que puede recibir una red cuando nace: mover un peso, agregar una neurona, borrar una conexión. En esta tesis hay 11 y cada hijo recibe a lo más uno.
elementos: op_mapa, op_reparto

## Mezcla
Cuántos de cada 100 hijos se piden con cada operador. Si no cambia en toda la corrida se llama mezcla fija. Pedir no siempre es recibir: a veces el operador no se puede aplicar a esa red.
elementos: mezclas, op_reparto

## Mezcla de partida
La mezcla con que empieza una corrida. Una mezcla fija la conserva hasta el final; el AOS sin estado y el AOS con estado la van cambiando.
elementos: tabla_casos, ap_peores10

## Mezcla uniforme
Repartir parejo: a cada uno de los 11 operadores se le piden los mismos hijos, cerca de 9 de cada 100. Es un nivel de referencia, porque no pide saber nada del robot.
elementos: mezclas, peores10

## Las 10 peores mezclas
De las cien mezclas sorteadas, las 10 que menos rinden en cada robot. Se eligieron a media corrida y se corrieron de nuevo, enteras y con otras semillas.
elementos: diez_peores, cien_mezclas, peores10

## Mezcla de Optuna
La mezcla fija que encontró Optuna para cada robot. En Walker2d, con recursos limitados, es la uniforme.
elementos: optuna, mezclas

## Tasas estándar
La mezcla fija con que se usa NEAT en esta tesis sin afinarla: 60 de cada 100 hijos van a los operadores que cambian pesos. No hay una sola mezcla estándar de NEAT, así que en el informe hay que decir cuál es ésta.
elementos: mezclas, se_estanca

## AOS sin estado
Un método que cambia la mezcla durante la corrida según qué operadores han dado buenos hijos hace poco. No mira cómo está la red. El de esta tesis es AP.
elementos: ap, familias

## AOS con estado
Un método que elige el operador mirando cómo está la red: cuántas neuronas y cuántas conexiones tiene, comparada con la del comienzo. El de esta tesis es Q-learning tabular. Se entrena antes, con corridas del mismo robot.
elementos: qlearning, q_tabla, familias

## AP
El AOS sin estado de la tesis; el nombre viene del inglés «adaptive pursuit». Al operador que viene dando mejores hijos le da hasta {{ap.pmax|v}} de cada 100, y a los demás les deja un mínimo para seguir probándolos.
elementos: ap, por_que_ap

## MW
Otro AOS sin estado, el que se usó hasta noviembre. Ajusta la mezcla multiplicando la de partida, y por eso le cuesta alejarse de una mala.
elementos: por_que_ap, busqueda37

## Q-learning tabular
Una forma de aprendizaje por refuerzo: aprender a decidir probando y mirando qué pasa después. Guarda en una tabla cuánto conviene cada operador según cómo está la red.
elementos: qlearning, q_tabla, q_esquema

## SARSA y PPO
Otros dos métodos de aprendizaje por refuerzo. Cada uno corrió una tanda de entrenamiento y no llegó a la prueba de las 10 peores mezclas.
elementos: antes_q, familias

## Tramo
Las 75 generaciones que pasan entre una decisión del AOS con estado y la siguiente. Una corrida entera tiene 100.
elementos: q_esquema

## Premio
El número con que un método aprende si un operador sirvió. El de AP es el lugar del hijo entre los de su generación, según cuánto mejoró a su padre. El del Q-learning es cuánto subió el robot en las 750 generaciones siguientes.
elementos: ap_premio, qlearning, q_premio_nuevo

## NEAT
Un método que evoluciona redes de neuronas. Cambia sus pesos y también su forma: agrega y conecta neuronas de a poco.
elementos: neat, idea

## Genoma
La lista de neuronas y conexiones que describe a una red. Es lo que se cruza y lo que cambian los operadores.
elementos: neat

## Número de innovación
El número que recibe una conexión la primera vez que aparece. Sirve para alinear dos redes distintas cuando se cruzan.
elementos: neat

## Cruce
Armar un hijo con los genes de dos padres. Es aparte de los operadores: primero se cruza y después el hijo recibe un cambio.
elementos: neat, neat_parametros

## Especie
Un grupo de redes parecidas dentro de la población. Compiten sobre todo entre ellas, para que una forma nueva tenga tiempo de mejorar.
elementos: neat, neat_parametros

## Población
Las redes que viven al mismo tiempo: 20 con recursos limitados y 150 con recursos amplios.
elementos: recursos

## Generación
Una vuelta de la evolución: se mide a todas las redes, se eligen padres y nacen los hijos.
elementos: corrida, idea

## Evaluación
Medir una red una vez para darle su puntaje. Durante la evolución, son 4 episodios nuevos por red en cada generación.
elementos: medida, recursos

## Corrida
Una evolución completa, desde la red inicial hasta la red final. Con recursos limitados son 7500 generaciones; media corrida son 3750.
elementos: corrida, recursos

## Semilla
El número que fija el azar de una corrida. Repetir con otra semilla muestra cuánto del resultado es suerte.
elementos: estadistica

## Recursos limitados
Poblaciones de 20 redes durante 7500 generaciones. Es la misma cantidad de evaluaciones que 150 redes durante 1000 generaciones, que se llama recursos amplios.
elementos: recursos, amplios_limitados

## Recursos amplios
Poblaciones de 150 redes durante 1000 generaciones. Con ellos, repartir parejo y la mezcla de Optuna quedan cerca en los tres robots.
elementos: recursos, amplios_limitados

## Puntaje
Lo que gana una red en un episodio según las reglas de la librería. Para leerlo se pasa a segundos en pie o a metros recorridos.
elementos: medida

## Red final
La que entrega una corrida: la de mejor puntaje entre todas las que aparecieron. Es la que se examina.
elementos: medida, redes_finales

## Episodio
Un intento del robot, desde que parte hasta que se cae o se acaba el tiempo. Dura a lo más 50 segundos en el doble péndulo y 8 en Hopper y en Walker2d.
elementos: robots, medida

## Examen
Cómo se mide la red que deja una corrida: 100 episodios nuevos, que no se usaron para elegirla. Lo que se informa es el promedio.
elementos: medida

## Neurona oculta
Una neurona que no recibe sensores ni mueve motores. La red inicial no tiene ninguna: aparecen cuando un operador las agrega.
elementos: op_add_node, forma_red

## Neurona de motor
Una neurona de salida. Cada motor tiene dos, una por cada sentido, y manda la que viene disparando más.
elementos: controlador, sensores_perdidos

## Sensor
Una medida del robot que entra a la red, como un ángulo o una velocidad, por dos neuronas: una para sus valores positivos y otra para los negativos. Está suelto si no le queda ninguna conexión directa a un motor.
elementos: robots, controlador, sensores_perdidos

## Red llena
Una red con más de 32 neuronas ocultas.
elementos: redes_finales, forma_red, se_estanca

## Red deformada
Una red que termina muy distinta de como partió: con más de 1.5 veces sus neuronas, o con menos de la mitad o más del doble de sus conexiones.
elementos: forma_red, tamano_causa

## Red sana
Una red que conserva las señales que necesita y no pasa de 32 neuronas ocultas.
elementos: tres_sensores, redes_finales

## Fracasar
Una corrida fracasa si no llega a la mitad de lo que da la mezcla de Optuna en ese robot.
elementos: peores10, peores10_detalle

## Neurona de pulsos
Una neurona que acumula corriente. Su voltaje sube y, al llegar a cierto nivel, la neurona dispara y vuelve a partir. Se comunica con disparos y no con un número continuo.
elementos: neurona, controlador

## Modelo de Izhikevich
Dos ecuaciones simples que imitan la forma en que dispara una neurona. Cambiando cuatro números se obtienen distintos tipos de neurona; aquí se usan seis.
elementos: neurona, op_neuron_type

## Sinapsis
La unión entre dos neuronas. Cada disparo deja en la que recibe una corriente que se apaga en unos milisegundos.
elementos: sinapsis

## Constante de tiempo
Cuánto demora en apagarse la corriente que deja un disparo. Aquí va de 1 a 50 milisegundos, y un operador la cambia.
elementos: sinapsis, op_tau

## Corriente base
Una corriente fija que recibe una neurona aunque ninguna otra le dispare. La vuelve más fácil o más difícil de activar.
elementos: neurona, op_i_offset

## Signo de una conexión
Dice si la conexión empuja a la neurona que recibe a disparar o la frena. El operador «invertir signo» la pasa de una cosa a la otra.
elementos: op_flip_polarity

## Controlador
Todo lo que hay entre los sensores y los motores: cómo entran las medidas, cuánto rato corre la red y cómo salen las órdenes. Es el mismo para todos los métodos.
elementos: controlador, controlador_parametros

## Codificador y lector
El codificador convierte la medida de un sensor en corriente para la red. El lector convierte los disparos de las neuronas de motor en una orden.
elementos: controlador, controlador_grilla

## Ganancia
Cuánta corriente entra a la red por lo que mide un sensor. Se eligió una para cada robot antes de comparar métodos.
elementos: controlador_parametros, controlador_grilla

## Doble péndulo
Un carro que se mueve sobre un riel y tiene que mantener en pie dos barras unidas por una articulación. Se mide en segundos sin caer.
elementos: robots

## Hopper
Un robot de una sola pierna que avanza a saltos. Se mide en metros recorridos.
elementos: robots

## Walker2d
Un robot de dos piernas que camina en un plano: no puede caerse hacia los lados. Se mide en metros recorridos.
elementos: robots

## MuJoCo y Gymnasium
MuJoCo es el programa que calcula la física de los robots. Gymnasium es la librería que define las tareas: qué mide cada robot, cómo se le da puntaje y cuándo termina.
elementos: robots

## Optuna
Un programa que busca buenos valores probando muchos y aprendiendo de los que ya probó. Aquí buscó la mezcla fija de cada robot.
elementos: optuna, costo

## Trial
Cada intento de Optuna: una mezcla que se corre y se mide. Aquí fueron 30 por robot, con 3 semillas cada uno.
elementos: optuna

## Intervalo de 95 %
El rango en que cabe el valor verdadero, con 95 % de confianza. Si el de una diferencia incluye el cero, la diferencia todavía puede ser azar.
elementos: estadistica

## Regla escrita antes
Lo que tiene que salir para poder afirmar algo, anotado antes de mirar los resultados. Evita acomodar la pregunta a la respuesta.
elementos: estadistica, confirmacion

## Cota
Una línea que sirve de comparación. Desde las 10 peores mezclas, la cota inferior es seguir con la mezcla mala y la superior, la mezcla de Optuna. Aparte está lo que logran otros métodos publicados.
elementos: peores10, cota

## Nivel
Lo que rinde una red en el examen, en segundos o en metros. El nivel de un método es el promedio de sus corridas.
elementos: medida, estadistica

## Nivel de referencia
Lo que da una mezcla fija conocida, para saber si otro número es alto o bajo. Se usan tres: la uniforme, las tasas estándar y la de Optuna.
elementos: mezclas, peores10

## Red inicial
La red con que parte toda corrida: cada sensor unido a cada motor y ninguna neurona oculta. Los tamaños se dicen en veces los de esa red.
elementos: neat_parametros, forma_red

## Peso
Cuánta corriente deja un disparo al pasar por una conexión. Va de 0 a {{neat.peso.max|v}}; si empuja o frena lo dice aparte el signo.
elementos: op_perturb_w, op_reassign_w, sinapsis

## Conexión apagada
Una conexión que sigue en la lista de la red, pero no transmite. Se puede volver a prender.
elementos: op_toggle, op_add_node

## Regla de empates
Qué genes hereda un hijo cuando sus dos padres tienen el mismo puntaje. Aquí recibe los de los dos; con el programa original de NEAT, sólo los del más chico.
elementos: preg_neat, neat_parametros, cuenta_tamano

## Tipo de neurona
Cómo dispara una neurona cuando le llega corriente: de forma pareja, en ráfagas, cada vez más lento. Aquí hay seis tipos, y un operador cambia uno por otro.
elementos: op_neuron_type, neurona

## Casilla
Una de las {{marco.q.casillas|v}} situaciones que distingue la tabla del Q-learning. Salen de cruzar cuántas neuronas y cuántas conexiones tiene la red: tres niveles de cada una.
elementos: q_esquema, q_tabla

## Tanda
Un grupo de corridas que se hacen con las mismas reglas. El Q-learning se entrena por tandas: con lo que deja una se rehace la tabla antes de la siguiente.
elementos: q_entrenamiento, qlearning

## Confirmación
Repetir la comparación de las 10 peores mezclas con semillas nuevas. Sirve para saber si una ventaja de la primera vez era suerte.
elementos: confirmacion, preg_con_sin

## Estrategias evolutivas
Métodos que evolucionan sólo los pesos, en una red cuya forma no cambia. De ahí salen los niveles publicados con que se compara la tesis.
elementos: cota, preg_lejos

## Operaciones de sinapsis
Cuántos disparos pasan por las conexiones de una red en un segundo. Mide lo que cuesta hacerla funcionar.
elementos: costo

## Correlación
Un número de −1 a 1 que dice si dos cosas suben juntas. Cerca de 1 van juntas, cerca de 0 no tienen relación y cerca de −1 una baja cuando la otra sube. La correlación de rangos compara sólo el orden.
elementos: op_hijo, op_efecto, ap_premio

## Mediana
El valor del medio: la mitad de los casos queda por debajo y la otra mitad, por encima.
elementos: estadistica

## Desvío
Cuánto se apartan del promedio unos valores. En los operadores es el tamaño típico de un cambio al azar: cerca de dos de cada tres cambios son menores.
elementos: op_perturb_w, op_i_offset

## Premio por seguir en pie
Puntos que la librería da en cada paso en que el robot no se ha caído. En Hopper y en Walker2d se quitó, porque con él la red aprende a quedarse quieta.
elementos: robots, preg_robots

## Nota
Cuánto conviene un operador, según los premios que lleva. AP guarda una por operador, el promedio de los últimos. El Q-learning guarda una por operador en cada situación de la red.
elementos: ap, familias, q_tabla

## Antepasados
El padre de una red, el padre de su padre, y así. AP también premia, cada vez menos, a los operadores que crearon a los {{ap.linaje|v}} más cercanos.
elementos: ap, ap_mejorar

## Estructura de la red
Qué neuronas y qué conexiones tiene, sin contar los pesos. «No tocar la estructura» es una mezcla fija que deja fuera a los cinco operadores que agregan, borran, encienden o apagan algo.
elementos: op_mapa, donde_sirve

## Servidor
Cada uno de los computadores grandes en que se hicieron las corridas. Los dos más usados se llaman xi y mullo. La misma semilla no da corridas idénticas en los dos, así que conviene comparar dentro de uno solo.
elementos: reproducir, estadistica

## PM, UCB, FRRMAB y otros
Los demás AOS sin estado que se probaron. PM reparte los hijos en proporción a la nota de cada operador. UCB, FRRMAB, AUC-MAB y F-AUC-MAB eligen al de mejor nota, con un margen a favor de los poco usados. DYTS sortea según cuántas veces el hijo superó a su padre. RecPM es un PM que suma a la nota parte de la que tienen los operadores que pueden venir después.
elementos: busqueda37, familias
