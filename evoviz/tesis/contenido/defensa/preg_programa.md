---
id: preg_programa
tipo: pregunta
orden: 14.7
titulo: ¿Qué parte del programa se hizo para esta tesis?
corto: Qué se programó aquí
respuesta: El NEAT con sus 11 operadores, los métodos que los eligen, la versión en C++ de los tres robots y los programas que leen las corridas. Las neuronas de pulsos se simulan con el programa de un colega, al que se le cambió poco. MuJoCo, Gymnasium y Optuna son públicos.
estado: listo
seccion: 41
datos: snn-simulator, neat-snn/src, neat-snn/analysis, docs/notes/neat-snn-layer-status.md
etiquetas: programa, autoría, simulador, colega, licencia
relacionados: reproducir, neurona, controlador, robots, preg_neat, preg_mal_hecho
a_mano: 3, 11, 23
---
## Si preguntan más
- Al simulador del colega se le agregó un peso para cada conexión y la manera de cambiar la corriente base y los tiempos de cada neurona. Es lo que los operadores necesitan mover.
- Desde el 23 de diciembre la red se calcula con una versión más rápida, hecha aquí. Da los mismos números que el simulador, hasta el último decimal.
- El NEAT no se tomó de una librería. Se escribió siguiendo a {{ref.stanley2002}}, y en qué se aparta está declarado (tabla: Parámetros de NEAT).

## No se puede escribir
- Que el simulador de neuronas se hizo para esta tesis.

## Ojo
- En el informe hay que nombrar al autor del simulador. La app no trae su nombre.
- Ese simulador tiene licencia GPL 3. Si se publica el código de la tesis, tiene que llevar la misma.
- El programa se escribió con un asistente de inteligencia artificial. Hay que ver qué pide declarar la universidad.
