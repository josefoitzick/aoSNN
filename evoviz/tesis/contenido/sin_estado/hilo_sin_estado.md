---
id: hilo_sin_estado
tipo: texto
orden: 1
titulo: Cómo se cuenta este capítulo
corto: El hilo del capítulo
respuesta: Primero cuál AOS sin estado se eligió, después cuánto ayuda y al final por qué no ayuda más.
estado: borrador
figura:
tabla:
grafico:
corridas:
seccion: 11, 14, 26, 34.4, 35.2, 35.3, 39.1, 57.1, 60.7, 62.5
datos:
etiquetas: hilo, guion, capítulo, AOS sin estado, AP
relacionados: ap, busqueda37, por_que_ap, tabla_casos, ap_peores10, ap_operadores, ap_premio, ap_coincidencia, ap_senal, ap_mejorar
ver:
a_mano: 10, 15, 29, 32, 37, 100
---
## El orden
- Un AOS sin estado reparte los operadores según cómo salen los hijos de cada uno, sin mirar cómo está la red. El de la tesis es AP (fórmula: AP, el AOS sin estado).
- Se compararon {{b37.variantes}} variantes de {{b37.metodos|v}} métodos con repartir parejo. Con recursos amplios ninguna rinde más con seguridad. Con recursos limitados lo superan {{b37.lim.idp.sobre|v}} en el doble péndulo. En Hopper y en Walker2d no lo supera ninguna, y {{b37.lim.hopper.bajo|v}} y {{b37.lim.walker.bajo|v}} rinden menos (figura: Las 37 variantes).
- Se eligió AP porque desde cinco mezclas muy distintas llega a una parecida. En su peor caso da {{ancla.lim.ap.peor}} de lo que da la mezcla de Optuna; MW, la variante que se usaba antes, {{ancla.lim.mw.peor}} (figura: Elección de AP).
- Contra dejar la mezcla fija ayuda sobre todo en el doble péndulo. Con recursos limitados rinde más desde {{casos.lim.idp.suben}} partidas en ese robot, desde {{casos.lim.hopper.suben}} en Hopper y desde ninguna en Walker2d (tabla: AP contra la mezcla fija).
- Desde las 10 peores mezclas supera a la mezcla mala en los tres robots, sin corridas previas para afinarla. En el peor de los tres da {{ap10.ap.peor_robot}} de lo que da la mezcla de Optuna (figura: AP en las 10 peores mezclas).
- Contra repartir parejo sólo rinde más en el doble péndulo, {{ap10.idp.ap_uniforme}} más. En Hopper y en Walker2d la diferencia es de {{ap10.hopper.ap_uniforme}} y {{ap10.walker.ap_uniforme}}, y todavía puede ser azar (la misma figura).
- Con recursos limitados, desde cinco mezclas al azar termina pidiendo sobre todo borrar neurona: para {{apfin.idp.del_node|v}}, {{apfin.hopper.del_node|v}} y {{apfin.walker.del_node|v}} de cada 100 hijos (figura: A qué mezcla llega AP).
- Eso no es lo que más sube al doble péndulo ni a Walker2d; en Hopper sí está entre lo que más sube. Su premio favorece a los operadores que menos estropean al hijo. Es la sospecha principal, no una causa probada (figura: Lo que AP pide y lo que sirve).
- Por eso su ayuda en el doble péndulo parece una coincidencia. Repartiendo parejo, la red de ese robot termina llena, con más de 32 neuronas ocultas, en {{ap10.idp.uniforme.llenas}} corridas, y borrar neuronas lo evita. Si se le quitan los operadores que borran, AP da {{opf.borran.ap}} a media corrida, y repartir parejo, {{opf.borran.uni}} (figura: La coincidencia del doble péndulo).
- Premiar directamente lo que sube el robot pide más corridas de las que hay. Para distinguir el mejor operador del peor harían falta al menos {{apsenal.idp.corridas|v}}, {{apsenal.hopper.corridas|v}} y {{apsenal.walker.corridas}}; AP tiene una (figura: Lo que cuesta aprender).
- Se probaron siete cambios, de a uno, y ninguno hizo rendir más con seguridad. Falta leer el que cambia el premio de fondo, desde el 29 de diciembre (figura: Qué se probó para mejorar AP).

## Cómo empieza
Elegir la mezcla antes de correr tiene dos problemas. No se sabe si es buena, y averiguarlo cuesta: Optuna gastó {{gasto.optuna}} por robot.

Un AOS sin estado parte de cualquier mezcla y la cambia durante la misma corrida. Después de cada generación mira cómo salieron los hijos de cada operador y le da más hijos al que viene mejor. No necesita corridas previas para afinar la mezcla. Tampoco mira cómo está la red, y eso importa al final del capítulo.

Aquí se cuenta cuál se eligió, cuánto ayuda cuando la mezcla de partida es mala y qué le falta.

## Cómo termina
AP saca a la corrida de una mezcla mala en los tres robots, sin corridas previas para afinarla. Pero termina pidiendo algo parecido en todos, y sólo en el doble péndulo rinde más que repartir parejo. Eso parece una coincidencia y no algo que AP haya aprendido de ese robot: su premio lo lleva a borrar neuronas, y el doble péndulo es el que más sufre cuando sobran. AP reparte según cómo salieron los últimos hijos y no mira cómo quedó la red, que es lo que una mala mezcla deforma.

El capítulo siguiente prueba un AOS con estado. Ése sí mira la red, y a cambio se entrena antes, en otras corridas del mismo robot.

## Ojo
- Lo de la coincidencia conviene decirlo junto con las 10 peores mezclas, no dejarlo para el final.
- La comisión puede preguntar para qué sirve un AOS sin estado si en Hopper y en Walker2d basta con repartir parejo. La respuesta es que eso no se sabe antes de correr. En el peor de los tres robots, repartir parejo da {{ap10.uniforme.peor_robot}} de lo que da la mezcla de Optuna, y AP, {{ap10.ap.peor_robot}}.
- La comisión puede preguntar si de verdad no pide corridas previas. En un robot nuevo no las pide, pero su versión se eligió una vez, entre {{b37.variantes}} variantes probadas en estos mismos tres robots.
- AP tiene dos «peores casos» y no son lo mismo. {{ancla.lim.ap.peor}} es el peor de 15 casos sueltos, una mezcla en un robot. {{ap10.ap.peor_robot}} es el promedio de las 10 peores mezclas en el robot donde peor le va.
- En Walker2d, AP menos repartir parejo sale con tres números. Partiendo de la uniforme es {{b37.lim.walker.ap_uniforme}} {{b37.lim.walker.ap_uniforme|ic}} en una máquina y {{casos.lim.walker.uniforme.mas}} {{casos.lim.walker.uniforme.mas|ic}} en otra; desde las 10 peores, {{ap10.walker.ap_uniforme}} {{ap10.walker.ap_uniforme|ic}}. Los tres apuntan para el mismo lado. El que se cita es el último, el de la prueba principal.
