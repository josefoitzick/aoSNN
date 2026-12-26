---
id: conclusiones
tipo: texto
orden: 10
titulo: ¿Qué concluye la tesis?
corto: Conclusiones
respuesta: La mezcla importa mucho en el doble péndulo y mucho menos en Hopper y en Walker2d. Desde las 10 peores, el AOS sin estado (AP) llega a {{p10.idp.ap}}, {{p10.hopper.ap}} y {{p10.walker.ap}}, y el AOS con estado (Q-learning tabular), a {{p10.idp.rlqn}} y {{p10.hopper.rlqn}}; falta Walker2d. Que mirar la red agregue algo no está demostrado.
estado: borrador
seccion: 17, 26, 34.1, 34.2, 34.4, 35.2, 35.3, 40.1, 58.3, 58.5, 62.4, 62.7
datos: results/azar100_examenes.csv, results/peores10_mullo.csv, results/peores10_xi_hopper.csv, evoviz/tesis/datos/ap_walker.csv, docs/guion-tesis.md
etiquetas: conclusiones, respuestas, mezcla, AP, Q-learning
relacionados: pregunta, objetivos, cien_mezclas, forma_red, tamano_causa, ap_peores10, peores10, regla_p10, curvas_p10, q_tabla, donde_sirve, cota, limites, confirmacion, futuro, preg_aporte
a_mano: 3, 10, 20, 26, 27, 29, 75, 97.5, 100, 150
---
## La importancia de la mezcla
La primera pregunta era cuánto importa la mezcla. Depende del robot. Se sortearon cien mezclas y se corrieron en los tres, con 20 redes por población y a media corrida. En el doble péndulo, {{cien.idp.fracasan}} no llegan a la mitad de lo que da la mezcla de Optuna, una vez descontada la suerte de cada corrida. En Hopper y en Walker2d no le pasa a ninguna.

Las 10 peores mezclas de cada robot dejan la red deformada: llena de neuronas o casi sin conexiones. En el doble péndulo el tamaño es una causa. Se vio con un programa aparte, que mantiene la red en el tamaño que se le pide y parte siempre de la misma mezcla. Con el tamaño normal el robot aguanta {{tamcausa.normal}}, y con cuatro veces las neuronas, {{tamcausa.n4}}. En los otros dos robots sólo se sabe que la mala mezcla y la red deformada van juntas.

Importa sobre todo cuando se examinan pocas redes por generación. En el doble péndulo, con 20 redes, la mezcla de Optuna rinde {{amplim.limitados.idp.optuna_uniforme|v}} veces lo que da repartir parejo entre los operadores. Con 150 redes y las mismas evaluaciones, {{amplim.amplios.idp.optuna_uniforme|v}} veces.

## Un AOS sin estado, sin afinar nada
La segunda era si un AOS sin estado llega al nivel de una buena mezcla sin que nadie la afine. En el doble péndulo, sí. Partiendo de las 10 peores mezclas, el AOS sin estado (AP) da {{p10.idp.ap}} sin una sola corrida previa. La mezcla de Optuna, que costó {{gasto.optuna}}, da {{p10.idp.optuna}}. NEAT con sus tasas estándar da {{p10.idp.estandar}}, y repartir parejo, {{p10.idp.uniforme}}.

Ese acierto parece una coincidencia. El AOS sin estado pide sobre todo borrar neurona en los tres robots, haga falta o no, y al doble péndulo le conviene (figura: La coincidencia del doble péndulo).

En Hopper y en Walker2d sale de la mezcla mala, pero no llega tan arriba. Pasa de {{p10.hopper.mala|v}} a {{p10.hopper.ap}} y de {{p10.walker.mala|v}} a {{p10.walker.ap}}. En Hopper, repartir parejo da {{p10.hopper.uniforme}} y la mezcla de Optuna, {{p10.hopper.optuna}}. En Walker2d las dos son la misma mezcla, y da {{p10.walker.uniforme}}. En los dos queda más abajo que repartir parejo, y esa diferencia todavía puede ser azar. En Walker2d hay otra cuenta, desde seis mezclas distintas y sin regla escrita antes, en que la diferencia es clara: {{casos.walker.seis}} {{casos.walker.seis|ic}}.

Mirando los tres robots juntos, sirve cuando no se sabe si la mezcla es buena. Desde las 10 peores, el AOS sin estado da en su peor robot el {{sirve.peor.ap}} de lo que da la mezcla de Optuna. Repartir parejo da el {{sirve.peor.uniforme}}, y seguir con la mezcla mala, el {{sirve.peor.mala}}.

## Un AOS con estado desde las 10 peores mezclas
La tercera era si agrega algo mirar cómo está la red cuando la mezcla de partida es mala. El AOS con estado recupera las 10 peores mezclas en los dos robots leídos. El doble péndulo pasa de {{p10.idp.mala|v}} a {{p10.idp.rlqn}} y Hopper, de {{p10.hopper.mala|v}} a {{p10.hopper.rlqn}}, y no fracasa ninguna de sus 100 corridas. Falta Walker2d. El método es un Q-learning tabular: una tabla que se aprende antes, con otras corridas del mismo robot. Cada 75 generaciones mira cuántas neuronas y conexiones tiene la red, y elige qué operador recibe la mitad de los hijos.

Que rinda más que el AOS sin estado no está demostrado. Queda arriba, {{dif.idp.rlqn_ap|vic}} segundos y {{dif.hopper.rlqn_ap|vic}} metros, pero los dos intervalos, de 97.5 %, incluyen el cero. En Hopper además sube antes: va en promedio en {{curva.hopper.rlqn}} durante la corrida, contra {{curva.hopper.ap}} del AOS sin estado. Eso se vio al mirar las curvas, sin una regla escrita antes, y subir antes no es llegar más lejos.

Tampoco se vio que mirar la red hiciera falta. En el doble péndulo la tabla pide siempre agregar conexión, esté como esté la red, y eso equivale a una mezcla fija elegida para ese robot. En Hopper alterna entre borrar neurona e invertir el signo de una conexión, y no se sabe si alternar ayuda. Antes de empezar gasta {{gasto.idp.rlqn|v}} y {{gasto.hopper.rlqn}}, contra {{gasto.optuna|v}} de Optuna.

## Lo que queda de las tres respuestas
Elegir los operadores durante la corrida protege del peor caso: partir de una mala mezcla sin saberlo. No se demostró que lleve al robot más lejos que una buena mezcla fija. En Hopper y en Walker2d, elegir siempre el mejor operador sumaría de {{cota.hopper.operador.desde|v}} a {{cota.walker.operador.hasta}} a repartir parejo, según una estimación con corridas anteriores.

## Lo que falta para cerrarlas
- El AOS con estado en Walker2d, 27 de diciembre; ahí mismo, NEAT con las tasas estándar, el 29.
- El AOS sin estado y el AOS con estado con un premio nuevo, que mira si el operador le arregló o le dañó la red al hijo: desde el 29 de diciembre.
- La repetición con 10 semillas nuevas por mezcla, en los tres robots: cerca del 3 de enero. Puede decir si el AOS con estado rinde más que el AOS sin estado. Antes hay que elegir cuál de los dos Q-learning se repite, el que se entrena antes o el del premio nuevo.

## Se puede escribir
- Cuánto importa la mezcla de operadores depende del robot. De cien mezclas sorteadas, en el doble péndulo fracasan {{cien.idp.fracasan|v}}. En Hopper y en Walker2d no fracasa ninguna, una vez descontada la suerte de cada corrida.
- Partiendo de las 10 peores mezclas, un AOS sin estado (AP) llega a {{p10.idp.ap}} en el doble péndulo sin corridas previas. La mezcla que encontró Optuna da {{p10.idp.optuna}}.
- Puesto desde el comienzo, un AOS con estado (Q-learning tabular) protege de las 10 peores mezclas en el doble péndulo y en Hopper. Llega a {{p10.idp.rlqn}} y a {{p10.hopper.rlqn}}; la mezcla mala, a {{p10.idp.mala}} y a {{p10.hopper.mala}}. Su tabla costó antes {{gasto.idp.rlqn|v}} y {{gasto.hopper.rlqn}}.
- Con lo medido hasta ahora no se puede decir que mirar la red agregue algo.

## No se puede escribir
- Que el AOS con estado recupera las 10 peores mezclas en los tres robots, mientras falte Walker2d.
- Que mirar la red no sirve. No se demostró que sirva, y tampoco lo contrario.
- Que el AOS sin estado llega en los tres robots al nivel de una buena mezcla. En Hopper y en Walker2d queda más abajo en promedio.
- Que el AOS con estado supera a la mezcla de Optuna. En el doble péndulo queda {{dif.idp.rlqn_optuna}} más arriba, pero esa comparación no tenía regla escrita antes.
- Que el AOS con estado aprende más rápido. Su tabla ya viene aprendida. Que con él el robot sube antes se lee con regla en Walker2d y en la repetición.
- Que el AOS sin estado aprende lo que pide cada robot. Pide casi lo mismo en los tres.
- Que la mezcla no importa en Walker2d. Ahí la suerte de cada corrida pesa más que la mezcla, y no se puede contar cuántas sirven.

## Ojo
- Es un borrador, con lo leído hasta el 26 de diciembre. Las conclusiones las decide el autor con su profesor.
- La primera respuesta no depende de lo que está corriendo. La segunda puede cambiar con el premio nuevo, y la repetición también lleva al AOS sin estado. La tercera depende de esa repetición y de Walker2d.
- Si la repetición muestra una ventaja del AOS con estado, falta igual saber si viene de mirar la red. Para eso hay que compararlo con la misma tabla sin mirarla.
- La comisión puede preguntar si esto vale fuera de estos tres robots. No se sabe, y va en los límites.
