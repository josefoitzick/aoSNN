---
id: neat_parametros
tipo: tabla
orden: 40
titulo: ¿Qué ajustes de NEAT quedaron fijos?
corto: Parámetros de NEAT
respuesta: Todos menos uno. La población, las especies, el cruce y el tamaño de cada cambio son iguales para todos los métodos; lo único que un método decide es qué operador recibe cada hijo.
estado: listo
tabla: neat_parametros
grafico:
seccion: 12, 38, 38.1
datos: include/neat/config.hpp, src/population.cpp, src/genome.cpp, src/operators.cpp, fenotipo_congelado.sh, scripts_ciclo.sh
etiquetas: NEAT, especies, cruce, población, elitismo, distancia, pesos, mutación
relacionados: neat, corrida, op_mapa, recursos, mezclas, controlador_parametros
ver:
a_mano: 3, 10, 11, 15, 20, 100, 150
---
## Pie
Los ajustes de NEAT que no cambian de un método a otro. Lo único que un método decide es con cuál de los 11 operadores nace cada hijo.

## Qué muestra
Aquí están los números de cada paso; el orden en que ocurren está en Una corrida, paso a paso. Una especie es un grupo de redes parecidas, y mientras mejor es su puntaje promedio, más hijos recibe.

Cada hijo recibe a lo más un cambio, hecho por uno de los 11 operadores. Así se sabe qué operador lo hizo, que es lo que un método de selección necesita para aprender.

Los números de esta tabla no se afinaron para ningún método ni para ningún robot.

## Cómo se hizo
Los valores se leyeron del programa y se compararon con lo que anotó una corrida de cada clase. La proporción de cruces, los pesos de la distancia, el límite de partida entre especies y las {{neat.estanca}} sin mejorar son los de {{ref.stanley2002}}.

Las especies se apartan de ese artículo en dos cosas. La distancia entre redes también cuenta las neuronas de distinto tipo, porque aquí no son todas iguales. Y el límite entre especies se corre solo, para que haya unas 15 redes por especie con recursos amplios y unas 10 con limitados.

## Se puede escribir
- Cada hijo recibe a lo más un cambio, hecho por uno de los 11 operadores. Los métodos que se comparan sólo deciden cuál.
- Todos los métodos usan el mismo NEAT: {{rec.limitados.redes|v}} o {{rec.amplios.redes|v}} redes según los recursos, cruce para {{neat.cruce|v}} de cada 100 hijos y el {{neat.padres}} mejor de cada especie como padres posibles.
- La red parte sin neuronas ocultas y con todas las entradas unidas a todas las salidas. La evolución agrega y quita neuronas y conexiones desde ahí.

## No se puede escribir
- Que es el NEAT original sin cambios. Aquí cada hijo recibe a lo más un cambio, hay operadores que borran, y otros cambian la dinámica de una neurona.
- Que estos ajustes son los mejores. Se dejaron los habituales, iguales para todos.

## Ojo
- Si los dos padres empatan en puntaje, aquí el hijo hereda lo que tiene cada uno. El código original de NEAT hereda sólo lo de la red más chica. Hay que declararlo. Se probó la regla original en el doble péndulo con la mezcla uniforme: la red termina con {{cuentat.empates.neuronas}} en vez de {{cuentat.empates.nuestra|v}}, y el nivel no se distingue, {{cuentat.empates.razon}} {{cuentat.empates.razon|ic}}.
- El cruce se pide para {{neat.cruce|v}} de cada 100 hijos, pero ocurre en cerca de la mitad, con 20 redes y con 150. Una especie de 10 redes tiene 3 padres posibles, y cuando sale dos veces el mismo el hijo parte como su copia. Con especies más chicas pasa más seguido.
- Con el AOS sin estado (AP) algunos hijos nacen sin ningún cambio. Partiendo de la mezcla uniforme son {{op.idp.ap.ninguno|v}} de cada 100 en el doble péndulo, {{op.hopper.ap.ninguno|v}} en Hopper y {{op.walker.ap.ninguno|v}} en Walker2d. Le toca borrar una neurona oculta cuando ya no queda ninguna, y tras 3 intentos el hijo pasa como está.
