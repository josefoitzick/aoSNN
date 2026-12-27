---
id: futuro
tipo: texto
orden: 20
titulo: ¿Qué vendría después?
corto: Trabajo futuro
respuesta: Primero, probar los métodos en robots que no se usaron para elegirlos. Después, lograr que el robot no se caiga. En Hopper y en Walker2d eso sumaría a lo más {{cota.hopper.sin_caer|v}} y {{cota.walker.sin_caer}}; elegir siempre el mejor operador, según una estimación, de {{cota.hopper.operador.desde|v}} a {{cota.walker.operador.hasta}}.
estado: borrador
seccion: 39.1, 40.1, 46, 58.5, 61, 64
datos: docs/metodologia-aos.md, docs/notes/autoresearch-aos.md, evoviz/tesis/datos/cierre_examenes.csv, results/malconf.csv, evoviz/tesis/datos/ap_busqueda37.csv
etiquetas: trabajo futuro, otros robots, causa, caídas, neuronas corrientes, chip
relacionados: conclusiones, limites, cota, donde_sirve, sensores_perdidos, tamano_causa, costo, no_funciono, preg_otros_robots, preg_pulsos
a_mano: 3, 4, 20, 24, 30, 150
---
## Para saber hasta dónde vale
- Otros robots. Los tres de la tesis sirvieron también para elegir los métodos, y sólo en uno la mezcla importa mucho. Hay una prueba escrita con seis robots de librería que la tesis no usó, para contar a cuántos les cuesta caro elegir mal los operadores.
- Si mirar la red sirve. Al AOS con estado le faltan dos rivales en Hopper: la misma tabla sin mirar la red, y una mezcla fija que borre muchas neuronas. Además, la tabla se entrenó una sola vez por robot. Entrenarla varias veces diría si siempre aprende lo mismo.
- Las situaciones en que el AOS sin estado fracasa. Con él, el doble péndulo aguanta {{sirve.sinborrar.ap}} si no hay operadores que borren y {{sirve.rala.ap}} si la red parte casi sin conexiones. Un programa que mantiene la red en un tamaño pedido da ahí {{sirve.sinborrar.tamano|v}} y {{sirve.rala.tamano}}, así que mirar el tamaño puede servir. El AOS con estado de la tesis no se ha probado en esas dos.
- Por qué el doble péndulo es más frágil. Cada sensor llega ahí a {{senper.idp.motores|v}} neuronas de motor; en Hopper, a {{senper.hopper.motores|v}}, y en Walker2d, a {{senper.walker.motores|v}}. Con pocos caminos es más fácil que un sensor quede suelto. Para saber si ésa es la causa hay que darle más neuronas de motor y ver si deja de fracasar.
- El tamaño de la red en Hopper y en Walker2d. En el doble péndulo se probó que es una causa. En los otros dos la prueba se detuvo sin terminar. Sin ella no se sabe si la red deformada daña o sólo acompaña a la mala mezcla.
- Neuronas corrientes. Todo se midió con neuronas de pulsos. Repetirlo con neuronas corrientes diría si lo que pasa es de NEAT o de las redes de pulsos.

## Para llegar más lejos
- Que el robot no se caiga. En Hopper es lo que más pesa: si nunca se cayera, el promedio subiría a lo más {{cota.hopper.sin_caer}}. En Walker2d subiría a lo más {{cota.walker.sin_caer}}, y andar siempre rápido pesa parecido. Un camino es examinar a las redes con empujones, para que queden las que saben recuperarse.
- Examinar más redes, o examinarlas mejor. Con 150 redes en vez de 20 y las mismas evaluaciones, el promedio de los métodos sube {{cota.idp.redes}}, {{cota.hopper.redes|v}} y {{cota.walker.redes}}. No a todos por igual: en el doble péndulo, repartir parejo sube {{cota.idp.redes.uniforme}} y el AOS sin estado, {{cota.idp.redes.ap}}. Elegir la red final con 30 episodios en vez de 4 da de {{cota.hopper.eleccion.desde|v}} a {{cota.hopper.eleccion.hasta}} más en Hopper.
- Darle al método otra decisión. Una candidata es cuántos episodios se gastan en cada red, con más para las que van adelante. En Hopper y en Walker2d, según la estimación de la tesis, elegir el operador tiene poco espacio. En la primera prueba de Walker2d el AOS con estado quedó más arriba que eso. Puede ser azar, y hay que ver si se repite.

## Para usarlo fuera de la simulación
- Medir el gasto de la red en un chip hecho para neuronas de pulsos. Las redes de NEAT con las tasas estándar hacen {{carga.idp.veces|v}}, {{carga.hopper.veces|v}} y {{carga.walker.veces|v}} veces las operaciones de sinapsis de las del AOS sin estado. Son operaciones contadas en un computador; la energía no se ha medido.

## Lo que no conviene seguir buscando
- Más cosas que mirar de la red o de la búsqueda. Se revisaron {{nofun.estado.variables}} y ninguna cambia de forma confiable qué operador conviene.
- Más variantes conocidas de AOS sin estado. De {{b37.variantes}}, con 20 redes, ninguna supera con claridad a repartir parejo en Hopper ni en Walker2d.

## No se puede escribir
- Que en otros robots o con neuronas corrientes va a pasar lo mismo. La comparación de la tesis se hizo en estos tres robots y con neuronas de pulsos.
- Que el AOS con estado va a servir donde el AOS sin estado fracasa. Es una pregunta, y no hay ninguna corrida que la conteste.
- Que evitar las caídas sumaría justo eso. Es una cuenta que supone que cada red anda siempre como en su mejor episodio. A su velocidad de siempre sumaría {{cota.hopper.sin_caer.prudente|v}} y {{cota.walker.sin_caer.prudente}}.

## Ojo
- El orden es una propuesta: va primero lo que más podría cambiar las conclusiones.
- La prueba de los robots nuevos y la de las neuronas de motor ya tienen su regla escrita, y todavía ningún resultado leído. Salieron de la cola el 24 de diciembre, para dejarle las máquinas al AOS con estado.
- La repetición con semillas nuevas no va aquí. Se hace antes de cerrar la tesis, cerca del 3 de enero.
- Examinar con empujones y repartir los episodios son ideas, sin ninguna corrida que las apoye.
- El programa que mantiene el tamaño no es un método de la tesis. En esas dos situaciones también rinde bien una mezcla fija hecha a la medida, pero para armarla hay que saber qué está mal.
