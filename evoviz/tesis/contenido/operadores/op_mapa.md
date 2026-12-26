---
id: op_mapa
tipo: diagrama
orden: 10
titulo: ¿Qué es un operador?
corto: Los 11 operadores
respuesta: Un cambio que recibe la red de un hijo cuando nace. Hay 11, en cinco grupos: pesos, conexiones, neuronas, signo y dinámica. Cada hijo recibe a lo más uno.
estado: listo
figura: op_mapa
tabla: op_mapa
seccion: 30
datos: src/operators.cpp, src/population.cpp, include/neat/config.hpp, snn-simulator/src/core/neuron.cpp
etiquetas: operadores, mutación, mezcla, NEAT, pesos, conexiones, neuronas, signo, dinámica
relacionados: op_reparto, op_efecto, op_hijo, neat, neurona, mezclas
a_mano: 11, 100, 0
---
## Pie
Los 11 operadores, cada uno con la misma red de ejemplo antes y después. A la izquierda de cada red están los sensores y a la derecha, los motores. En color, lo que el operador toca. El grosor de una conexión es su peso; la punta indica que excita y la barra, que frena. La flecha de dos puntas marca a los que también hacen el cambio contrario. En la dinámica se ve una neurona en el tiempo: en los dos primeros, su potencial, con un pico por disparo; en el último, la corriente que dejan tres pulsos. Esos trazos se calcularon con las ecuaciones de la neurona. El cambio de grosor de los pesos está exagerado para que se vea.

## Qué muestra
NEAT mejora la red de un robot de a poco. En cada generación elige padres, y sus hijos nacen con un cambio en la red. Ese cambio es un operador. Si le sirve al robot, es más probable que ese hijo deje descendencia.

Los 11 son los mismos en los tres robots y en todos los métodos. Dos cambian pesos. Tres agregan, borran o apagan una conexión. Dos agregan o borran una neurona. Uno hace que una conexión que excitaba pase a frenar, o al revés. Los tres últimos cambian cómo responde una neurona.

La tesis trata de cuánto se usa cada uno. Ese reparto se llama mezcla: de cada 100 hijos, cuántos se piden con cada operador. Una mezcla fija se decide antes de partir. El AOS sin estado y el AOS con estado la cambian durante la corrida.

## Cómo se hizo
El programa sortea un operador por hijo, con las probabilidades de la mezcla. Si el que sale no se puede aplicar a esa red, sortea otro. Tras {{opc.max_operator_tries|v}} intentos, el hijo queda sin cambio. Antes del operador puede haber un cruce: con {{opc.crossover_prob}} de probabilidad, el hijo mezcla los genes de dos padres, si hay un segundo padre en su especie.

Cada conexión guarda un peso, de 0 a {{opc.w_max|v}}, y aparte un signo: excita o frena. La red inicial une cada sensor con cada motor y no tiene neuronas ocultas. La tabla trae el tamaño de cada cambio, leído del programa.

En el NEAT original, de {{ref.stanley2002}}, hay una mutación de pesos y dos de estructura, agregar conexión y agregar neurona, cada una con su propia probabilidad. Aquí las once compiten por cada hijo, y así se sabe qué operador le tocó a cada uno.

## Se puede escribir
- Se usan 11 operadores de mutación, iguales para los tres robots y para todos los métodos: dos de pesos, tres de conexiones, dos de neuronas, uno de signo y tres de la dinámica de la neurona.
- Cada hijo recibe a lo más un operador, y el programa anota cuál. Eso permite premiar a cada operador por lo que rinden los hijos que lo recibieron.
- El NEAT original, de {{ref.stanley2002}}, cambia pesos, agrega conexiones y agrega neuronas. Aquí se suman operadores que borran, que apagan una conexión, que le cambian el signo o que cambian la neurona de pulsos.

## No se puede escribir
- Que estas redes salieron de una corrida. Es un ejemplo dibujado para que se vea cada cambio.
- Que borrar neuronas o conexiones es una idea de esta tesis. Ya estaba en trabajos anteriores a NEAT, como el de {{ref.angeline1994}}.
- Que los 11 hacen falta. No se probó sacarlos uno por uno en los tres robots.

## Ojo
- Pedir un operador no es recibirlo. Borrar neurona, por ejemplo, no se puede si la red no tiene neuronas ocultas.
- Los que tocan una conexión también pueden caer en una apagada. Entonces el cambio queda guardado en la red, pero el hijo se comporta igual que su padre.
- Perturbar pesos suena a un ajuste fino y no lo es: mueve casi todos los pesos a la vez.
- Si preguntan por qué estos 11: son los cambios que admiten una conexión y una neurona de este controlador. Se probó juntarlos en seis operadores más grandes, rindió menos y se dejó.
