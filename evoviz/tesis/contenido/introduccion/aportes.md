---
id: aportes
tipo: texto
orden: 30
titulo: ¿Qué aporta la tesis y qué ya se sabía?
corto: Aportes
respuesta: Aporta una medida: cuánto daña partir de una mala mezcla de operadores en tres robots, y cuánto de ese daño evitan un AOS sin estado y un AOS con estado. Los métodos ya existían y se citan.
estado: en_curso
llega: 3 de enero (la confirmación del AOS con estado)
seccion: 34, 35, 40.1, 58, 62.4
datos: docs/guion-tesis.md, docs/notes/trabajos-relacionados-tamano.md, docs/notes/literatura-sensores-y-operadores.md, docs/notes/literatura-rescate.md, results/peores10_xi_walker.csv
etiquetas: aporte, contribución, novedad, literatura, qué es propio, qué ya se sabía
relacionados: pregunta, relacionados, cien_mezclas, ap_peores10, peores10, tamano_causa, cuenta_tamano, limites, preg_aporte, preg_nuevo
a_mano: 10, 30, 1996, 2012, 2025
---
## Lo que aporta
- Una medida de cuánto importa la mezcla. Las mismas cien mezclas al azar se prueban en tres robots. En el doble péndulo fracasan {{cien.idp.fracasan}}; en Hopper y en Walker2d ninguna, a media corrida y una vez descontada la suerte.
- Una comparación que parte de lo peor de ese sorteo. Desde las 10 peores mezclas, el AOS sin estado (AP) da en cada robot al menos el {{def.ap.peor}} de lo que da la mezcla de Optuna, sin corridas previas. El AOS con estado (Q-learning tabular), en una primera prueba, da al menos el {{sirve.peor.rlqn}}, pero hay que entrenarlo antes en cada robot. Repartir parejo baja al {{def.uniforme.peor}} en el doble péndulo. En los otros dos robots, repartir parejo da en promedio algo más que AP, y esa diferencia puede ser azar.
- Una causa, en un robot. En el doble péndulo, con la misma mezcla de partida, una red que se mantiene en su tamaño da {{tamcausa.normal}}, y una que se mantiene con cuatro veces las neuronas, {{tamcausa.n4}}. El tamaño lo mantuvo un programa aparte, que no es un método de la tesis.
- Una cuenta del tamaño. Si la mezcla agrega más neuronas de las que borra, se puede calcular antes de correr cuántas tendrá la red. En {{cuentat.corridas}} de {{cuentat.tareas}} tareas, con redes que parten con 30 conexiones o más, lo medido es {{cuentat.mediana|v}} veces la cuenta.
- Un límite. En Hopper la mezcla uniforme da {{p10.hopper.uniforme}} y la de Optuna, {{p10.hopper.optuna}}. En Walker2d Optuna no encontró una mejor que la uniforme. Ahí parece quedar poco que ganar eligiendo operadores. En la primera prueba de Walker2d el AOS con estado llegó más arriba que eso, a {{p10.walker.rlqn}}. La diferencia todavía puede ser azar, y falta ver si se repite.
- Un montaje que otro puede repetir: tres robots de una librería pública sin cambios en su física, un mismo controlador, y la regla de cada comparación final escrita antes de leerla.

## Lo que ya se sabía
- Un AOS sin estado dentro de NEAT: {{ref.kohl2009}}. En redes que cambian de forma: {{ref.igel2003}}.
- Que repartir parejo muchas veces rinde parecido a los métodos que aprenden: {{ref.fialho2010}}.
- Que afinar antes muchas veces le gana a ajustar durante la corrida, aunque no siempre: {{ref.francesca2011}}.
- Aprendizaje por refuerzo que mira la red y decide su cambio: {{ref.chen2019}}. Que entrenar antes suele costar más que afinar: {{ref.adriaensen2022}}.
- Elegir operadores según el tamaño: {{ref.kennedy1999}}, y en NEAT, {{ref.green2004}}. Que el tamaño depende de cuánto se agrega y cuánto se borra: {{ref.hadjiivanov2016}}.
- Tasas que cambian durante la corrida: {{ref.behjat2019}} en NEAT y {{ref.howard2014}} en redes de pulsos.
- NEAT con neuronas de pulsos en tareas de control más simples: {{ref.loyola2026}}.

## Lo más cercano
- {{ref.niehaus2001}} comparan métodos que ajustan la mezcla con mezclas sorteadas, y en promedio les ganan. Allí la mezcla sorteada es el rival; aquí es el punto de partida.
- {{ref.handoko2014}} agregan un operador muy distinto de los demás. Tres AOS sin estado, AP entre ellos, empeoran, y su aprendizaje por refuerzo aguanta. Se parece a la tercera pregunta de esta tesis; allí lo que cambia es la lista de operadores y aquí, la mezcla de partida.
- {{ref.buzdalova2014}} agregan a propósito un operador que hace daño, y su Q-learning se demora apenas más. No lo comparan con un AOS sin estado.
- {{ref.jovanovic2026}} usan un Q-learning con tabla cuyo resultado cambia poco de una configuración a otra. Ninguna de esas configuraciones es mala a propósito.

## Se puede escribir
- No encontramos otro trabajo que parta de las peores mezclas de un sorteo y mida desde ahí un AOS sin estado y un AOS con estado. Lo más cercano es {{ref.niehaus2001}}, que usan mezclas sorteadas como rival.
- Tampoco encontramos uno que junte NEAT, neuronas de pulsos y robots de MuJoCo.
- Los métodos no son nuevos. El AOS sin estado sigue la regla de {{ref.thierens2005}} y el AOS con estado es un Q-learning, de {{ref.watkins1992}}. Lo propio es la prueba a la que se someten.

## No se puede escribir
- «Por primera vez», «nadie lo ha hecho» ni «no existe otro trabajo». Se escribe «no encontramos».
- Que es el primer AOS sin estado en NEAT, ni el primer aprendizaje por refuerzo que elige los cambios de una red.
- Que elegir operadores según el tamaño de la red es una idea propia.
- Que ya no hace falta afinar. En Hopper y en Walker2d el AOS sin estado queda en promedio algo más de un metro abajo de la mezcla de Optuna. Puede ser azar, pero tampoco se puede descartar.
- Que el AOS con estado rinde más que el AOS sin estado, como un resultado final. En Walker2d se vio una vez, y lo decide la confirmación.

## Ojo
- Antes de imprimir «no encontramos» falta leer a Tuson y Ross (1996), que al parecer miden cuánto importan las probabilidades con que parten los operadores.
- Faltan enteras dos revisiones, vistas sólo en su resumen: la de Silva, Dignum y Vanneschi (2012), sobre cómo se controla el tamaño en programación genética, y la de Pei y otros (2025), sobre selección adaptativa de operadores.
- La comisión puede decir que nadie parte de una mezcla pésima. Es cierto, pero el daño no es sólo de las pésimas: con las tasas estándar de NEAT el doble péndulo da {{p10.idp.estandar}}, contra {{p10.idp.optuna}} de la mezcla afinada.
- AP no pide corridas previas en un robot nuevo, pero su versión se eligió una vez, entre {{b37.variantes}} variantes probadas en estos mismos tres robots.
- La cuenta del tamaño se encontró mirando corridas ya hechas, sin una regla escrita antes.
