---
id: robots
tipo: diagrama
orden: 10
titulo: ¿En qué robots se prueba?
corto: Los tres robots
respuesta: En tres robots de Gymnasium, de menos a más complejo: un doble péndulo que hay que sostener en pie y dos cuerpos que tienen que avanzar sin caerse.
estado: listo
figura: robots
tabla: robots
grafico:
seccion: fenotipo 1 y 12
datos: src/mujoco_idp.cpp, src/mujoco_hopper.cpp, src/mujoco_walker.cpp, evoviz/tesis/datos/posturas.json
etiquetas: doble péndulo, Hopper, Walker2d, MuJoCo, Gymnasium, sensores, motores
relacionados: controlador, controlador_parametros, medida
ver: explicar hopper 1 | Ver cómo aprenden
a_mano: 12, 14
---
## Pie
Los tres robots, a la misma escala y vistos de lado. En azul, lo que mueve el controlador: el carro del doble péndulo y las articulaciones de Hopper y Walker2d. El punto rojo no puede bajar de la línea roja: si baja, el episodio termina. Las posturas de Hopper y Walker2d son de redes ya evolucionadas; en gris, el mismo robot un instante antes.

## Qué muestra
El doble péndulo es un problema de equilibrio. El controlador empuja el carro para que las dos barras, unidas por bisagras libres, no se caigan. Con órdenes al azar se caen en medio segundo.

Hopper y Walker2d son problemas de avance. Hopper salta en una pierna; Walker2d camina o corre con dos. El puntaje crece con la distancia, así que el robot tiene que moverse rápido y no caerse.

Los tres se diferencian en el tamaño del problema: de {{robot.idp.sensores}} y {{robot.idp.motores}} a {{robot.walker.sensores}} y {{robot.walker.motores}}.

## Cómo se hizo
Son tareas de Gymnasium, la librería pública de {{ref.towers2024}}, y corren en el simulador MuJoCo, de {{ref.todorov2012}}. No se cambió nada de los cuerpos ni de los sensores: el controlador recibe todo lo que la librería entrega.

El único ajuste es una opción de la propia librería: en Hopper y en Walker2d se quitó el premio por seguir en pie. Con ese premio la evolución aprende a quedarse quieta.

Los tres entornos se escribieron de nuevo en C++ y se compararon con los originales. Los episodios salen idénticos: 12 en el doble péndulo, 14 en Hopper y 14 en Walker2d.

## Se puede escribir
- Se usaron tres robots de una librería pública, con la observación completa. Van de {{robot.idp.sensores}} y {{robot.idp.motores}} a {{robot.walker.sensores}} y {{robot.walker.motores}}.
- En el doble péndulo el resultado se informa en segundos en pie, de {{robot.idp.dura}} posibles. En Hopper y en Walker2d, en metros recorridos en {{robot.hopper.dura}} como máximo.
- Se entrena sin el premio por seguir en pie, igual que en {{ref.mania2018}}.

## No se puede escribir
- Que los puntajes se comparan directamente con los que publican otros trabajos. Falta sumarles el premio por seguir en pie, y casi todos entrenan con otros recursos.
- Que las conclusiones valen para cualquier robot. Son tres, y los tres se mueven en un plano.

## Ojo
- El doble péndulo es el robot donde más pesa la mezcla de operadores. Conviene decir los resultados robot por robot y no como un promedio.
- Los metros salen del puntaje, que descuenta un costo chico por el esfuerzo de los motores. La distancia real es algo mayor.
