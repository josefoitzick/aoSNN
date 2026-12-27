---
id: limites
tipo: texto
orden: 50
titulo: ¿Qué límites tiene la tesis?
corto: Límites
respuesta: El más serio es que la ventaja grande está en un solo robot, el doble péndulo. En Hopper repartir parejo da {{p10.hopper.uniforme}} y la mezcla de Optuna, {{p10.hopper.optuna|v}}; en Walker2d la mezcla de Optuna es repartir parejo. Ahí parece quedar poco espacio para ganar eligiendo operadores.
estado: en_curso
llega: cerca del 3 de enero (la repetición con semillas nuevas)
seccion: 17, 26, 35.2, 35.3, 36, 39.1, 40.1, 58.3, 58.5, 62.4, 62.6
datos: results/peores10_mullo.csv, results/peores10_xi_hopper.csv, results/malconf.csv, results/piloto.csv, evoviz/tesis/datos/cierre_situaciones.csv, evoviz/tesis/datos/ap_walker.csv, evoviz/tesis/datos/q_alcance.csv, docs/notes/todo-lo-probado.md, results/peores10_xi_walker.csv
etiquetas: límites, alcance, azar, semillas, costo, servidores
relacionados: peores10, ap_peores10, confirmacion, tamano_causa, donde_sirve, costo, amplios_limitados, cota, no_funciono, preg_uniforme, preg_semillas, preg_otros_robots
a_mano: 10, 20, 97.5, 100, 150
---
## Cómo leerlos
Van del más serio al menos serio. Los cuatro primeros cambian lo que se puede afirmar. Los cinco siguientes dicen dónde vale. Los tres últimos hay que mencionarlos al lado del número que tocan.

## Los que cambian lo que se puede afirmar
- La ventaja grande está en un solo robot. En el doble péndulo el AOS sin estado (AP) da {{dif.idp.ap_uniforme|vic}} segundos más que repartir parejo. En Hopper y en Walker2d la diferencia es de {{dif.hopper.ap_uniforme|vic}} y {{dif.walker.ap_uniforme|vic}} metros, y todavía puede ser azar.
- Que el AOS con estado rinde más que el AOS sin estado se vio en un solo robot, y una sola vez: en Walker2d, {{dif.walker.rlqn_ap|vic}} metros. Ahí no se demostró que rinda más que repartir parejo. En los otros dos queda arriba del AOS sin estado, {{dif.idp.rlqn_ap|vic}} segundos en el doble péndulo y {{dif.hopper.rlqn_ap|vic}} metros en Hopper, pero esos dos intervalos de 97.5 % incluyen el cero. Es una tabla por robot, entrenada una sola vez.
- Los métodos se eligieron mirando estos mismos tres robots. Antes del AOS con estado de la tesis se probaron {{nofun.variantes.sin|v}} variantes de AOS sin estado y {{nofun.variantes.con|v}} de AOS con estado. Las semillas de la comparación son nuevas, pero los robots no.
- Que el tamaño de la red sea una causa está probado sólo en el doble péndulo. Ahí un programa aparte, que no es un método de la tesis, mantuvo la red en el tamaño que se le pedía. Con el tamaño normal el robot aguanta {{tamcausa.normal}}, y con cuatro veces las neuronas, {{tamcausa.n4}}. En los otros dos robots la prueba se detuvo sin terminar, y sólo se sabe que las mezclas malas y las redes deformadas van juntas.

## Los que dicen dónde vale
- La comparación principal parte de las 10 peores de cien mezclas. Dice cuánto protege cada método en el peor caso, y no cuánto ganaría alguien que parte de una mezcla corriente.
- El AOS sin estado protege de una mala mezcla, no de cualquier mala configuración. En el doble péndulo fracasan {{sirve.sinborrar.ap.fracasos}} medias corridas si no hay operadores que borren, y {{sirve.rala.ap.fracasos}} si la red parte casi sin conexiones. El AOS con estado no se ha probado ahí.
- El doble péndulo tiene una salida más simple. Si la red parte con todas sus conexiones y nadie toca su estructura, da entre {{lim.quieta.desde|v}} y {{lim.quieta.hasta}} a media corrida. La mezcla de Optuna, también a media corrida, da {{cien.idp.optuna}}.
- El AOS con estado gasta corridas antes de empezar: {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos. Optuna gasta {{gasto.optuna|v}} por robot, y el AOS sin estado, ninguna.
- El problema es sobre todo de quien puede examinar pocas redes por generación. Con 150 redes y las mismas evaluaciones, en el doble péndulo repartir parejo da {{sirve.amplios.idp.uniforme}} y la mezcla de Optuna, {{sirve.amplios.idp.optuna}}. Una mezcla al azar todavía puede salir mal: la peor de cinco da {{amplim.amplios.idp.azar.peor}}.

## Los que van al lado de un número
- En Hopper y en Walker2d el AOS con estado corrió en un servidor y sus rivales en otro. Donde se repitió lo mismo en los dos, uno da {{lim.maquina.hopper|vic}} veces lo que da el otro en Hopper y {{lim.maquina.walker|vic}} en Walker2d.
- Todo es simulación, con tres robots que se mueven en un plano. Y queda por debajo de lo publicado con otros métodos: lo más alto con 20 redes es {{cota.idp.mejor.20}}, {{cota.hopper.mejor.20|v}} y {{cota.walker.mejor.20}}, contra al menos {{cota.idp.salimans}}, {{cota.hopper.cma|v}} y {{cota.walker.snes}}.
- Elegir operadores según el tamaño de la red no es una idea nueva. Está en {{ref.kennedy1999}}, y en NEAT, en {{ref.green2004}}.

## Se puede escribir
- La diferencia grande entre métodos aparece sobre todo en el doble péndulo. En Hopper, repartir parejo entre los operadores da {{p10.hopper.uniforme}} y la mezcla que encontró Optuna, {{p10.hopper.optuna}}. En Walker2d Optuna no encontró una mezcla mejor que repartir parejo, y el AOS con estado llegó a {{p10.walker.rlqn}} contra {{p10.walker.uniforme}}. Esa diferencia todavía puede ser azar.
- Los métodos se eligieron y se midieron en los mismos tres robots, con semillas distintas para cada cosa. La tesis no dice qué pasaría en un cuarto.
- El AOS sin estado protege de una mala mezcla de operadores. No protege si faltan los operadores que borran ni si la red parte casi sin conexiones: en el doble péndulo da {{sirve.sinborrar.ap}} y {{sirve.rala.ap}} a media corrida.

## No se puede escribir
- Que el AOS sin estado rinde menos que repartir parejo en Hopper y en Walker2d. Desde las 10 peores mezclas queda más abajo, y con estas corridas todavía puede ser azar.
- Que en Walker2d da lo mismo usarlo. Desde otras seis mezclas, la diferencia con repartir parejo es de {{casos.walker.seis}} {{casos.walker.seis|ic}}. Esa cuenta no tenía regla escrita antes y junta dos servidores.
- Que con más semillas se verá que el AOS con estado rinde más. Si la ventaja fuera de {{conf.hopper.supuesta}} en Hopper y de {{conf.walker.supuesta}} en Walker2d, la repetición la vería {{conf.regla.se_ve.10|v}} de cada 100 veces, contando cada robot y los dos juntos. Por separado, {{conf.hopper.se_ve.10|v}} en Hopper y {{conf.walker.se_ve.10|v}} en Walker2d.
- Que estos límites no tocan las conclusiones. Los cuatro primeros las tocan.

## Ojo
- El orden es un juicio, no un resultado. Conviene decidirlo con el profesor.
- La comisión va a partir por el primero: si repartir parejo basta en dos de tres robots, para qué sirve un AOS sin estado. La respuesta es que antes de correr no se sabe en cuál de los dos casos se está.
- El segundo puede cambiar con la repetición de enero. Si ahí se demuestra una ventaja, cambia también la tercera respuesta de las conclusiones.
