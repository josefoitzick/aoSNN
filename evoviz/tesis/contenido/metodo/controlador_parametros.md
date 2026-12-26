---
id: controlador_parametros
tipo: tabla
orden: 25
titulo: ¿Con qué números quedó fijado el controlador?
corto: Parámetros del controlador
respuesta: Con los mismos en los tres robots, salvo la escala de los sensores, lo que fija la librería y la ganancia de entrada: {{robot.idp.ganancia}} en el doble péndulo, {{robot.hopper.ganancia}} en Hopper y {{robot.walker.ganancia}} en Walker2d.
estado: listo
tabla: controlador_parametros
grafico: controlador
seccion: fenotipo 2 y 12
datos: fenotipo_congelado.sh, src/controller.cpp, data/obsnorm/mjidp_v2.txt, data/obsnorm/mjhopper_h0_v2.txt, data/obsnorm/mjwalker_h0_v2.txt
etiquetas: ganancia, lector, codificador, sensores, motores, escala, calibración, conexiones
relacionados: controlador, controlador_grilla, robots, neat_parametros
ver:
a_mano: 2, 10, 13, 30, 200
---
## Pie
Parámetros del controlador en cada robot. Quedaron fijos antes de las comparaciones y son iguales para todos los métodos. Lo único que se buscó robot por robot es la ganancia de entrada.

## Qué muestra
El controlador traduce dos veces: de los sensores a corrientes que entran a la red, y de los disparos de la red a órdenes para los motores. Aquí están los números con que lo hace.

Casi todo es igual en los tres robots. Lo que cambia viene del robot: cuántos sensores y motores tiene, cada cuánto pide una orden y en qué escala se mueve cada sensor. La ganancia dice cuánta corriente entra a la red por cada sensor, y es lo único que se buscó robot por robot.

La red parte con todas sus neuronas de entrada unidas a todas las de salida: {{robot.idp.conexiones|v}} conexiones en el doble péndulo, {{robot.hopper.conexiones|v}} en Hopper y {{robot.walker.conexiones|v}} en Walker2d. Las neuronas ocultas las agrega la evolución.

## Cómo se hizo
Los valores están en un archivo del repositorio que leen todas las corridas. No han cambiado desde que se cerró esta etapa, el 13 de noviembre.

La escala de los sensores se midió con los 10 mejores campeones de cada robot, 30 episodios cada uno. De ahí salen el promedio y el desvío de cada sensor. El controlador resta el promedio y divide por dos desvíos.

Esos campeones salieron de NEAT con las tasas estándar, así que la escala no se ajustó mirando a ningún método de selección de operadores.

## Se puede escribir
- El controlador es el mismo en los tres robots y para todos los métodos. Sólo la ganancia de entrada se buscó en cada robot: {{robot.idp.ganancia}}, {{robot.hopper.ganancia}} y {{robot.walker.ganancia}}.
- Cada sensor alimenta a dos neuronas de entrada, una para sus valores positivos y otra para los negativos, y cada motor escucha a dos neuronas de salida.
- La red parte sin neuronas ocultas y con todas las entradas unidas a todas las salidas: {{robot.idp.conexiones|v}}, {{robot.hopper.conexiones|v}} y {{robot.walker.conexiones}}.

## No se puede escribir
- Que son los mejores números posibles. Son los mejores entre los que se probaron, y al final las tres ganancias que se compararon en cada robot no se distinguen.
- Que la red inicial ya sabe controlar. Sus pesos son al azar.

## Ojo
- La caída de las corrientes que aparece en la tabla es sólo el valor con que parte cada neurona. Después la cambia un operador, entre {{neat.tau.min|v}} y {{neat.tau.max}}.
- El tope del lector, 200 disparos por segundo, es el mismo en los tres robots. En los archivos de las corridas aparece otro número, max_spikes, que vale 10 en el doble péndulo y 2 en los otros: lo usa una lectura que se descartó y aquí no hace nada.
- La ganancia de Hopper y la de Walker2d son las mayores de las tres que se compararon al final. Una más alta podría rendir algo más. La regla decía no seguir buscando, y quedó anotado.
