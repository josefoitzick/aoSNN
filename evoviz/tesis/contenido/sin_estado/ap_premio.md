---
id: ap_premio
tipo: figura
orden: 60
titulo: ¿AP pide lo que de verdad le sirve al robot?
corto: Lo que AP pide y lo que sirve
respuesta: En el doble péndulo y en Walker2d, no. Pide sobre todo borrar neurona, y lo que más los sube lo pide para {{appremio.idp.add_conn.pide|v}} y {{appremio.walker.flip_polarity.pide|v}} de cada 100 hijos. En Hopper, borrar neurona sí está entre lo que más sube.
estado: listo
figura: ap_premio
tabla: ap_premio
corridas: 10 por robot en lo que pide AP; 200 medias corridas por robot (cien mezclas × 2 semillas) en lo que sube
seccion: 19, 26, 34.4, 57
datos: results/que_empuja.csv, evoviz/tesis/datos/ap_premio.csv, evoviz/tesis/datos/ap_pide.csv, data/prediccion/brujula_puntaje.csv, results/azar100_examenes.csv
etiquetas: AP, premio, borrar neurona, agregar conexión, invertir signo, sospecha
relacionados: ap, ap_operadores, ap_coincidencia, op_efecto, op_hijo, ap_senal, ap_mejorar, q_premio_nuevo
a_mano: 10, 100, 3750, 75, 1875, 60, 4200, 33, 95, 29
---
## Pie
A la izquierda, para cuántos de cada 100 hijos pide cada operador el AOS sin estado (AP) cuando parte de la mezcla uniforme; es el promedio de 10 corridas. A la derecha, cuánto sube el nivel del robot, entre las cien mezclas al azar, si ese operador recibe 10 de cada 100 hijos más. La raya es el intervalo de 95 %. En cada robot van el operador que más pide AP y el que más sube; en Hopper son el mismo. Los puntos chicos son los demás operadores, sin su intervalo.

## Qué muestra
AP reparte los hijos según un premio. Si ese premio midiera lo que hace subir al robot, la barra larga y el punto de más a la derecha serían del mismo operador.

En el doble péndulo no lo son. AP pide borrar neurona para {{appremio.idp.del_node.pide|v}} de cada 100 hijos, y agregar conexión, lo que más sube, para {{appremio.idp.add_conn.pide|v}}. En Walker2d pasa algo parecido con invertir signo. En Hopper sí coinciden, aunque ahí hay cuatro operadores que suben casi lo mismo.

El premio mira otra cosa. A cada hijo le da un lugar entre los de su generación, según cuánto cambió respecto de su padre. De cada 100 hijos, {{appremio.idp.peor}}, {{appremio.hopper.peor}} y {{appremio.walker.peor}} salen peores que su padre en los tres robots, así que a uno que casi no cambió le toca un buen lugar. Arriba quedan los operadores que menos estropean, y borrar neurona es uno de los tres primeros. Ese orden es casi el mismo en los tres robots.

## Cómo se hizo
Lo que pide sale de 10 corridas por robot, hasta la generación 3750, porque las cien mezclas se corrieron a media corrida.

Lo que sube es una recta ajustada a las cien mezclas: cuánto cambia el nivel si un operador recibe 10 de cada 100 hijos más y los otros diez ceden esos hijos por partes iguales.

El premio se midió aparte, en 10 corridas por robot con la mezcla uniforme. En siete momentos, entre las generaciones 75 y 1875, se aplicaron los once operadores a los mismos 60 padres, y se examinó a padre e hijo en los mismos episodios. Son unos 4200 hijos por operador y robot. Se cuenta como estropeado al hijo que pierde más de un quinto de lo que daba su padre. El premio de una mezcla es el promedio del de sus operadores, según cuántos hijos recibe cada uno.

## Se puede escribir
- El AOS sin estado (AP) pide borrar neurona para {{appremio.idp.del_node.pide}} de los hijos en el doble péndulo, {{appremio.hopper.del_node.pide}} en Hopper y {{appremio.walker.del_node.pide}} en Walker2d. En las cien mezclas, darle 10 de cada 100 hijos más va junto con {{appremio.idp.del_node.sube}} {{appremio.idp.del_node.sube|ic}}, {{appremio.hopper.del_node.sube}} {{appremio.hopper.del_node.sube|ic}} y {{appremio.walker.del_node.sube}} {{appremio.walker.del_node.sube|ic}} más. Sólo en Hopper el intervalo queda sobre cero.
- Lo que más sube al doble péndulo es agregar conexión ({{appremio.idp.add_conn.sube}} {{appremio.idp.add_conn.sube|ic}}), y a Walker2d, invertir signo ({{appremio.walker.flip_polarity.sube}} {{appremio.walker.flip_polarity.sube|ic}}). AP los pide para {{appremio.idp.add_conn.pide|v}} y {{appremio.walker.flip_polarity.pide|v}} de cada 100 hijos.
- El premio de AP ordena los operadores casi al revés de cuántos hijos estropea cada uno: la correlación es de {{appremio.idp.rompe}}, {{appremio.hopper.rompe}} y {{appremio.walker.rompe}}. Entre dos robots el orden es casi el mismo, con una correlación de {{appremio.robots_desde}} o más.
- Ese premio dice poco de qué mezcla rinde más. Entre las cien mezclas, la correlación entre su premio y su nivel es de {{appremio.idp.orienta}} {{appremio.idp.orienta|ic}} en el doble péndulo, {{appremio.hopper.orienta}} {{appremio.hopper.orienta|ic}} en Hopper y {{appremio.walker.orienta}} {{appremio.walker.orienta|ic}} en Walker2d, donde apunta más bien al revés.
- La sospecha principal de por qué AP no rinde más es su premio.

## No se puede escribir
- Que el premio es la causa. La prueba con otro premio se lee desde el 29 de diciembre.
- Que en Hopper AP elige mal. Ahí pide de lo que más sube y aun así no rinde más que repartir parejo: el premio no basta como explicación.
- Que agregar conexión sube {{appremio.idp.add_conn.sube}} a cualquier corrida. Se vio al comparar mezclas; no se probó operador por operador.
- Que borrar neurona daña. En ninguno de los tres robots se ve que baje el nivel.

## Ojo
- La recta vale para mezclas como las cien. Ninguna le da a borrar neurona más de {{appremio.del_node.tope|v}} de cada 100 hijos, así que no dice qué pasa con los {{appremio.idp.del_node.pide|v}} que pide AP en el doble péndulo.
- Son 33 comparaciones, once operadores en tres robots, y no se corrigió por mirar tantas.
- En el doble péndulo el premio no deja mal a agregar conexión: queda en el lugar {{appremio.idp.add_conn.puesto}} de los once. Pero AP le da casi todo a uno solo. En Walker2d, invertir signo sí queda casi al final, en el lugar {{appremio.walker.flip_polarity.puesto}}.
- El premio solo no explica que el elegido sea borrar neurona, porque el más alto en promedio es el de corriente base. AP premia además a los operadores de los antepasados, y ese premio casi siempre les baja la nota. La misma versión sin esa pieza reparte entre los dos: borrar neurona, {{appremio.idp.sin_antepasados.del_node|v}}, y corriente base, {{appremio.idp.sin_antepasados.i_offset|v}} de cada 100 hijos en el doble péndulo.
- Pedir no es recibir. En el doble péndulo {{op.idp.ap.ninguno|v}} de cada 100 hijos de AP nacen sin ningún cambio. Pasa cuando le toca borrar una neurona y la red no tiene ninguna. De los que sí reciben un operador, a {{aprecibe.idp.del_node|v}} de cada 100 les toca borrar neurona.
