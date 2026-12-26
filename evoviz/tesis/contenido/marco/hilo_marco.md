---
id: hilo_marco
tipo: texto
orden: 1
titulo: Cómo se cuenta este capítulo
corto: El hilo del capítulo
respuesta: Las piezas, en el orden en que se necesitan. Primero NEAT y sus operadores, después la neurona de pulsos, luego los dos métodos que reparten los operadores y al final lo que ya habían hecho otros.
estado: borrador
figura:
tabla:
grafico:
corridas:
seccion: 11, 20, 36.1, 56, 58.2
datos:
etiquetas: hilo, guion, capítulo, marco teórico
relacionados: neat, op_mapa, neurona, sinapsis, familias, ap, qlearning, relacionados
ver:
a_mano: 11, 20, 24, 100
---
## El orden
- NEAT guarda cada red como una lista de conexiones numeradas. Con esos números cruza dos redes de forma distinta y junta en especies las que se parecen (diagrama: NEAT).
- Lo que cambia a un hijo es un operador, y aquí hay {{marco.ops|v}}. El NEAT original tiene tres: cambiar pesos, agregar conexión y agregar neurona. Aquí se suman otros, entre ellos los que borran (diagrama: Los 11 operadores).
- Las redes son de neuronas de pulsos. Con la misma corriente, los {{neu.tipos}} que puede usar la tesis dan entre {{neu.regular_spiking.disparos|v}} y {{neu.fast_spiking.disparos}} en {{neu.ms}} (diagrama: La neurona de Izhikevich).
- Una neurona le pasa a otra golpes de corriente. Cada disparo deja una corriente del tamaño del peso, que se apaga sola: a los 20 ms queda {{sinap.exc.queda}} si la conexión excita y {{sinap.inh.queda}} si frena (diagrama: La sinapsis).
- Repartir los operadores durante la corrida es un problema conocido, y hay dos familias de métodos. Los AOS sin estado miran cómo salieron los hijos de cada operador. Los AOS con estado miran además cómo va la búsqueda (diagrama: Las dos familias).
- El AOS sin estado de la tesis es AP. Lleva una nota por operador y le da al de mejor nota hasta {{ap.pmax|v}} de cada 100 hijos (fórmula: AP, el AOS sin estado).
- El AOS con estado es un Q-learning tabular. Lleva una nota por operador en cada una de {{marco.q.casillas|v}} situaciones de la red, y la aprende antes, en otras corridas (fórmula: Q-learning, el AOS con estado).
- Cierra con lo que hicieron otros. Ya había un AOS sin estado dentro de NEAT, Q-learning para elegir operadores y reglas que miran el tamaño. No encontramos un trabajo que parta de las peores mezclas de un sorteo (tabla: Trabajos relacionados).

## Cómo empieza
Esta tesis junta tres piezas. La primera es NEAT, una forma de evolucionar redes que parte de redes simples y las va cambiando de a poco. La segunda es la neurona de pulsos, que no entrega un número: dispara o se queda callada. La tercera es la selección adaptativa de operadores (AOS), que decide durante la corrida qué clase de cambio recibe cada hijo. Este capítulo explica las tres, con lo justo para seguir el resto.

## Cómo termina
Con estas piezas ya se puede armar el experimento. El capítulo siguiente dice en qué robots se prueba, con qué controlador y con qué reglas se compara un método con otro.

## Ojo
- Este capítulo explica y no compara. Cuánto rinde cada método va en los capítulos de resultados.
- Conviene decir en la primera sección en qué se aparta este NEAT del original: hay operadores que borran, cada hijo recibe a lo más un cambio y los empates se resuelven de otra manera. Es una pregunta segura de la comisión.
- La sinapsis es de corriente. Los textos del proyecto anteriores al 24 de diciembre decían «de conductancia», por error, y no hay que copiarlos.
