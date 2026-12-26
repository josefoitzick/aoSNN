---
id: medida
tipo: diagrama
orden: 35
titulo: ¿Cómo se mide una red?
corto: Cómo se mide
respuesta: Con {{neat.examen}} nuevos al terminar la corrida. El promedio de ese examen es el nivel que se informa, en segundos o en metros.
estado: listo
figura: medida
tabla: medida
grafico:
corridas: una red del doble péndulo, con la mezcla uniforme y recursos limitados; en la tabla, 20 corridas por robot
seccion: fenotipo 6
datos: evoviz/tesis/datos/examen_ejemplo.json, evoviz/tesis/datos/elegido.csv, src/population.cpp
etiquetas: examen, episodio, puntaje, nivel, segundos, metros, campeón, generalización, fracasar, cota, red sana, red llena, red deformada, curva
relacionados: robots, estadistica, recursos, preg_duracion
ver: carpeta mullo/F1P20_idp mjidp ref_uniforme | Ver las redes de ese grupo
a_mano: 1.5, 4, 5, 10, 20, 30, 32, 50, 100, 125, 187, 375
---
## Pie
Cómo se mide una corrida. Arriba, los tres pasos. Abajo, un caso de verdad en el doble péndulo: los 4 episodios con que se eligió a una red y los 100 de su examen. Aguantó completos los 4 primeros, pero en episodios nuevos promedia {{examen.ejemplo.examen}}.

## Qué muestra
Un episodio es un intento. El robot parte de una posición algo distinta cada vez y la red lo controla hasta que se cae o se acaba el tiempo: {{robot.idp.dura}} en el doble péndulo y {{robot.hopper.dura}} en Hopper y en Walker2d.

Mientras evoluciona, cada red se prueba en 4 episodios. Son pocos, y entre {{rec.evaluaciones|v}} pruebas siempre hay una red con suerte. Por eso el puntaje con que se elige a la mejor no sirve para decir qué tan buena es.

Al terminar, esa red da un examen de 100 episodios nuevos. En el ejemplo baja de {{examen.ejemplo.elegir}} a {{examen.ejemplo.examen}}. El promedio esconde episodios muy distintos: {{examen.ejemplo.completos}} llegan al final y {{examen.ejemplo.pronto}} terminan antes de 5 segundos.

## Cómo se hizo
En una generación todas las redes enfrentan los mismos 4 episodios, y en la siguiente son otros. El campeón de la corrida es la red con el mejor puntaje de todas las generaciones.

El puntaje es el de la librería. En el doble péndulo casi todo viene de seguir en pie: cada segundo suma 187 puntos. En Hopper y en Walker2d se suma la velocidad hacia adelante, menos un costo chico por el esfuerzo, y 125 puntos equivalen a un metro. Con esa cuenta el nivel se dice en segundos y en metros.

Las curvas a lo largo de la corrida salen de otra medida. Cada 375 generaciones con recursos limitados, y cada 50 con amplios, la mejor red del momento se prueba en 20 episodios reservados, siempre los mismos.

## Palabras que se usan después
- Una corrida fracasa si no llega a la mitad de lo que da la mezcla de Optuna en ese robot.
- Una cota es una línea para comparar, no un límite. En la comparación principal, abajo va seguir con la mezcla mala y arriba, la mezcla de Optuna.
- Cuánto rinde un método durante la corrida es el promedio de las 20 mediciones de la curva. Dice con cuál el robot sube antes, no con cuál llega más lejos. Eso lo decide el examen.
- Una red llena tiene más de 32 neuronas ocultas. Una red sana no está llena y conserva los sensores que no tienen reemplazo; cuáles son en cada robot se midió apagándolos. Al decir cómo termina una corrida se mira la población entera.
- Una red deformada termina con más de 1.5 veces sus neuronas, con menos de la mitad de sus conexiones o con más del doble.

## Se puede escribir
- El nivel de una corrida es el promedio de 100 episodios nuevos de la red que sacó el mejor puntaje de toda la corrida.
- El puntaje con que se elige está inflado. Con la mezcla uniforme y recursos limitados, las redes elegidas promedian {{examen.limitados.idp.elegir}} en sus 4 episodios y {{examen.limitados.idp.examen}} en el examen en el doble péndulo; {{examen.limitados.hopper.elegir}} y {{examen.limitados.hopper.examen}} en Hopper; {{examen.limitados.walker.elegir}} y {{examen.limitados.walker.examen}} en Walker2d.

## No se puede escribir
- Que la red del ejemplo se sostiene {{examen.ejemplo.elegir}}. Lo hizo en los 4 episodios con que se eligió y en {{examen.ejemplo.completos}} de los nuevos.
- Que el examen es de la mejor red que hubo en la corrida. Es de la que sacó más puntaje en 4 episodios, y pudo existir otra mejor con menos suerte.

## Ojo
- Los metros dependen de dos cosas a la vez: cuánto dura el robot sin caerse y qué tan rápido va. Un nivel bajo puede venir de cualquiera de las dos.
- Algunas pruebas vuelven a elegir al final, con 30 episodios nuevos entre las 10 mejores redes. Ese nivel sale algo más alto, se guarda aparte y no decide nada.
- En los archivos el nivel está en puntos. Hay que dividirlo por 187 o por 125 antes de compararlo con las figuras.
