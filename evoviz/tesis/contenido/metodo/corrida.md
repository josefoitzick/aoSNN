---
id: corrida
tipo: tabla
orden: 38
titulo: ¿Qué pasa en una corrida, paso a paso?
corto: Una corrida, paso a paso
respuesta: Siempre lo mismo. Nacen los hijos, cada uno recibe un operador, se prueban todas las redes y se vuelven a agrupar en especies. Los métodos se diferencian en una sola cosa, la mezcla con que se sortea el operador.
estado: listo
tabla: corrida
grafico:
seccion: 14, 26, 56, 58.2
datos: src/population.cpp, include/neat/config.hpp, fenotipo_congelado.sh, scripts_ciclo.sh
etiquetas: algoritmo, pseudocódigo, generación, especies, cruce, operador, premio, examen, NEAT
relacionados: idea, neat, ap, qlearning, neat_parametros, medida, metodos_parametros
ver:
a_mano: 6, 1000, 7500
---
## Pie
El algoritmo de una corrida, en el orden en que lo hace el programa. Los 6 pasos del medio se repiten en cada generación, 1000 veces con recursos amplios y 7500 con limitados.

## Qué muestra
Todos los métodos corren el mismo programa. La mezcla se usa en un solo paso, cuando un hijo recibe su operador.

Una mezcla fija no cambia nunca. El AOS sin estado (AP) la mueve en cada generación, después de ver cómo salieron los hijos. El AOS con estado (Q-learning tabular) no mira a los hijos: cada {{metq.cada}} mide las redes y la lee de su tabla.

## Cómo se hizo
Los pasos se copiaron del programa, y los números son los de sus ajustes. El detalle del premio está en la fórmula de AP y el de la tabla, en la de Q-learning.

## Se puede escribir
- Todos los métodos hacen los mismos pasos. Lo único que cambia de uno a otro es la mezcla con que se sortea el operador de cada hijo.
- Una red se elige con {{neat.episodios}} y se mide con {{neat.examen}} que no se usaron para elegirla.

## No se puede escribir
- Que el AOS con estado va aprendiendo en esos pasos. Su tabla se aprendió antes y en la corrida sólo se lee.

## Ojo
- La mejor red de una especie pasa sin cambios, pero se vuelve a probar en episodios nuevos. Por eso su puntaje sube y baja de una generación a otra.
