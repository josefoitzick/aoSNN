---
id: hilo_discusion
tipo: texto
orden: 1
titulo: Cómo se cuenta este capítulo
corto: El hilo del capítulo
respuesta: Primero hasta dónde se llega y qué falta, después cuánto cuesta cada método y cuál conviene en cada situación, y al final lo que no funcionó y los límites.
estado: borrador
seccion: 26, 35.2, 35.3, 39.1, 58.3, 58.5
etiquetas: hilo, guion, capítulo, discusión
relacionados: cota, costo, donde_sirve, no_funciono, limites
a_mano: 10, 20, 150, 3, 29
---
## El orden
- Se parte por el resultado. Con 20 redes, lo más alto es {{cota.idp.mejor.20}}, {{cota.hopper.mejor.20|v}} y {{cota.walker.mejor.20}}. En el doble péndulo y en Hopper es más o menos el nivel de una buena mezcla fija; en Walker2d, algo más, y eso todavía puede ser azar. En los tres queda por debajo de lo publicado con otros métodos (figura: Hasta dónde se llega).
- En Hopper y en Walker2d, poco de esa distancia parece estar en los operadores. Elegir siempre el mejor sumaría, según una estimación, de {{cota.hopper.operador.desde|v}} a {{cota.walker.operador.hasta}}. Que el robot no se cayera, a lo más {{cota.hopper.sin_caer|v}} y {{cota.walker.sin_caer}} (la misma figura).
- Llegar ahí cuesta distinto según el método. El AOS sin estado no gasta corridas antes. Optuna gasta {{gasto.optuna}} por robot, y el AOS con estado, {{gasto.idp.rlqn|v}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos (figura: Cuánto cuesta cada método).
- También cuesta hacer trabajar la red que se entrega. Las de NEAT con las tasas estándar hacen {{carga.idp.veces|v}}, {{carga.hopper.veces|v}} y {{carga.walker.veces|v}} veces las operaciones de sinapsis de las del AOS sin estado (la misma figura).
- Con eso se puede recomendar. Con 150 redes casi basta repartir parejo. Con 20, y sin saber si la mezcla es buena, conviene un AOS sin estado: desde las 10 peores mezclas da, en su peor robot, el {{sirve.peor.ap}} de lo que da la mezcla de Optuna (tabla: Qué conviene usar).
- La recomendación tiene un límite. Si faltan los operadores que borran, o si la red parte casi sin conexiones, con el AOS sin estado fracasan {{sirve.sinborrar.ap.fracasos}} y {{sirve.rala.ap.fracasos}} medias corridas del doble péndulo (la misma tabla).
- Detrás hay muchas ideas que no sirvieron: {{nofun.variantes.sin|v}} variantes de AOS sin estado y {{nofun.variantes.con|v}} de AOS con estado, antes del Q-learning de la tesis (tabla: Lo que no funcionó).
- Cierran los límites, del más serio al menos serio. El primero es que la ventaja grande está en un solo robot (texto: Límites).

## Cómo empieza
Los capítulos anteriores midieron cuánto importa la mezcla de operadores y qué pasa cuando un método la cambia durante la corrida. Partiendo de las 10 peores mezclas, el doble péndulo llega al nivel de la mezcla que encontró Optuna: {{p10.idp.ap}} con el AOS sin estado y {{p10.idp.rlqn}} con el AOS con estado, contra {{p10.idp.optuna}}. En Hopper y en Walker2d no se demostró una ventaja sobre la opción más simple, que es repartir parejo.

Este capítulo mira esos resultados desde afuera. Dice cuánto falta para lo que logran otros métodos, cuánto cuesta cada uno y en qué situación conviene usarlo.

## Cómo termina
Un AOS sin estado es un buen seguro para quien no sabe si su mezcla es buena, y eso es lo que se puede defender hoy. Con ese alcance se contestan, una por una, las tres preguntas del comienzo.

## Ojo
- El 29 de diciembre llega NEAT con las tasas estándar en Walker2d, que completa la figura del costo. Cerca del 3 de enero llega la repetición con semillas nuevas, y ésa puede cambiar la recomendación.
- Lo que no funcionó va en el cuerpo del capítulo y no en un anexo, porque sostiene uno de los límites: los métodos se eligieron después de mirar todo eso en los mismos tres robots.
