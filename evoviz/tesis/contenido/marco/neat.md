---
id: neat
tipo: diagrama
orden: 10
titulo: ¿Cómo evoluciona NEAT una red?
corto: NEAT
respuesta: Guarda cada red como una lista de conexiones, cada una con su número. Cada hijo recibe a lo más un cambio. El número permite cruzar dos redes de forma distinta y juntar en especies las que se parecen.
estado: listo
figura: neat
tabla:
grafico:
seccion: 20, 36.1, 38, 38.1
datos: src/population.cpp, src/operators.cpp, include/neat/config.hpp
etiquetas: NEAT, genoma, gen, número de innovación, cruce, especies, conexión apagada, red inicial
relacionados: idea, op_mapa, neat_parametros, cuenta_tamano, reproducir
ver:
a_mano: 20, 100, 7500
---
## Pie
Las cuatro ideas de NEAT, con una red de ejemplo. Arriba, la red y su lista de conexiones, antes y después de que un operador le agregue una neurona. El borde cortado es una conexión apagada. Al medio, dos padres alineados por el número de innovación y el hijo que sale de ellos. Abajo, tres especies.

## Qué muestra
NEAT evoluciona a la vez la forma de la red y sus pesos. Para eso guarda cada red como una lista. Cada renglón es una conexión: qué neuronas une, con qué peso y con qué número.

Ese número es la idea central. Una conexión lo recibe la primera vez que aparece en la corrida y no lo pierde más. Si dos redes tienen una conexión con el mismo número, es la misma conexión. Así se pueden cruzar dos redes de forma distinta sin adivinar qué parte de una corresponde a cuál de la otra.

Los números también dicen cuánto se parecen dos redes. Las parecidas forman una especie, y los padres se eligen dentro de cada una. Una red que acaba de cambiar suele rendir menos al principio, y en su especie tiene unas generaciones para mejorar.

## Cómo se hizo
El dibujo sigue al programa de la tesis, que está hecho según {{ref.stanley2002}}. La red de partida tiene todas las entradas unidas a todas las salidas, y ninguna neurona oculta.

En cada generación tiene hijos el {{neat.padres}} mejor de cada especie, y las especies con mejor promedio tienen más. A {{neat.cruce|v}} de cada 100 hijos se les buscan dos padres. El hijo lleva las conexiones que tienen los dos, cada una con el peso de uno de ellos al azar, y las que sólo tiene el mejor. Si uno la tenía apagada, sigue apagada en {{neat.apagada|v}} de cada 100 casos. Después recibe un solo cambio, hecho por uno de los {{marco.ops}}.

El número se reparte con una diferencia chica. Aquí la misma conexión lleva el mismo número en toda la corrida. En el artículo eso se cumple sólo si aparece dos veces en la misma generación.

## Se puede escribir
- NEAT, de {{ref.stanley2002}}, evoluciona la forma de la red y sus pesos al mismo tiempo. Parte de redes sin neuronas ocultas y las va cambiando de a poco.
- El número de innovación identifica a cada conexión durante toda la corrida. Con él se alinean dos redes para cruzarlas y se mide cuánto se parecen.
- Las especies le dan tiempo a un cambio nuevo, porque cada red compite primero con las que se le parecen.

## No se puede escribir
- Que es el NEAT original sin cambios. En el artículo la estructura sólo crece y cada clase de cambio tiene su propia probabilidad. Aquí también hay operadores que borran, y cada hijo recibe a lo más un cambio.
- Que las tasas del artículo sirven para cualquier corrida. Allí las redes evolucionan pocas generaciones; aquí, hasta 7500.

## Ojo
- Con 20 redes las especies protegen poco: la mitad dura una sola generación. Además, si una especie tiene un solo padre posible no hay con quién cruzarlo, y cerca de la mitad de los hijos nace de un solo padre.
- Cuando los dos padres empatan, este programa le deja al hijo lo que tiene cada uno. El código original de NEAT deja sólo lo del más chico. Hay que declararlo; la prueba con la otra regla está en Parámetros de NEAT.
- El artículo dice que NEAT aguanta cambios moderados en sus tasas. La comisión puede preguntar por qué aquí la mezcla importa tanto: son cambios mucho más grandes, en corridas mucho más largas y con pocas redes.
