---
id: op_hijo
tipo: figura
orden: 50
titulo: ¿Qué le pasa a un hijo recién nacido con cada operador?
corto: El hijo recién nacido
respuesta: Con ningún operador mejora más de la mitad de los hijos. El que más daña es perturbar pesos: pierden más de un quinto de su puntaje {{oph.idp.perturb_w.pierde|v}}, {{oph.hopper.perturb_w.pierde|v}} y {{oph.walker.perturb_w.pierde|v}} de cada 100 hijos en el doble péndulo, Hopper y Walker2d.
estado: listo
figura: op_hijo
tabla: op_hijo
corridas: unos 4200 hijos por operador y robot, de 10 poblaciones por robot
seccion: 56, 60.5
datos: evoviz/tesis/datos/op_hijo.csv, docs/notes/autoresearch-aos.md
etiquetas: operadores, hijo, padre, premio, AP, perturbar pesos, borrar neurona
relacionados: op_efecto, op_perturb_w, op_del_node, ap_premio, ap_senal
a_mano: 100, 8, 10, 7, 75, 1875, 11, 20, 841, 850, 1.5
---
## Pie
De cada 100 hijos que reciben un solo operador, cuántos rinden más que su padre, igual, un poco menos o pierden más de un quinto de su puntaje. Padre e hijo se miden en los mismos 8 episodios. Son unos {{oph.hijos|v}} hijos por operador y robot, de 10 poblaciones por robot, en 7 momentos entre la generación 75 y la 1875. Llevan número sólo las dos puntas, si llegan a 11; los demás están en la tabla.

## Qué muestra
Es lo que se ve justo después del cambio, antes de que la evolución siga con esa red. La mayoría de los cambios no ayuda de inmediato: con ningún operador mejora más de la mitad de los hijos.

Perturbar pesos es el que más daña: mueve casi todos los pesos a la vez. Los que menos dañan son la corriente base, borrar neurona y agregar conexión. En el doble péndulo, {{oph.idp.del_node.igual|v}} de cada 100 hijos que pierden una neurona rinden exactamente lo mismo que su padre: esa neurona no influía en lo que hacía el robot.

Los operadores que más dañan son casi los mismos en los tres robots: la correlación de rangos entre un robot y otro va de {{oph.parecido.pierde.menos}} a {{oph.parecido.pierde.mas}}. Con el premio del AOS sin estado (AP) pasa algo parecido: va de {{oph.parecido.premio.menos}} a {{oph.parecido.premio.mas}}. Un método que aprende sólo de los hijos recién nacidos recibe entonces una señal parecida en los tres.

## Cómo se hizo
Las poblaciones evolucionaron con la mezcla uniforme: 20 redes, semillas 841 a 850. En cada uno de los 7 momentos se sortearon {{oph.padres|v}} padres, como lo hace NEAT, y cada operador le hizo un hijo a cada uno, sin cruce. Los padres son los mismos para todos los operadores. Padre e hijo corren los mismos 8 episodios, así que la diferencia no viene de haber tenido otros comienzos.

Si a un padre no se le podía aplicar un operador, ese hijo no se cuenta. Pasa casi sólo con borrar neurona, cuando la red no tiene ocultas: de ése hay {{oph.idp.del_node.hijos|v}}, {{oph.hopper.del_node.hijos|v}} y {{oph.walker.del_node.hijos|v}} hijos en el doble péndulo, Hopper y Walker2d.

## Se puede escribir
- Ningún operador mejora a más de la mitad de los hijos. El que más llega es la corriente base en Walker2d, con {{oph.walker.i_offset.mejor|v}} de cada 100.
- Perturbar pesos es el que más daña a un hijo recién nacido en los tres robots. Borrar neurona está entre los que menos: pierden más de un quinto {{oph.idp.del_node.pierde|v}}, {{oph.hopper.del_node.pierde|v}} y {{oph.walker.del_node.pierde|v}} de cada 100 hijos.
- El premio del AOS sin estado (AP) ordena a los operadores casi al revés de cuántos hijos estropean. La correlación de rangos es {{appremio.idp.rompe}} en el doble péndulo, {{appremio.hopper.rompe}} en Hopper y {{appremio.walker.rompe}} en Walker2d.

## No se puede escribir
- Que el operador que menos daña es el que más le sirve al robot. Perturbar pesos es el que más daña y, aun así, recortarlo a un tercio en Walker2d bajó el nivel de {{opf.solo.walker.base}} a {{opf.solo.walker.perturb_w.baja}}.
- Que un hijo mejor es una red mejor. Con un cambio casi neutro, el azar deja a unos arriba y a otros abajo: con la corriente base, en Walker2d mejoran {{oph.walker.i_offset.mejor|v}} y empeoran {{oph.walker.i_offset.peor|v}}.
- Que hay un operador que conviene en cada momento. La misma prueba buscó uno que, desde la generación 75, hiciera avanzar a la población 1.5 veces lo que avanza al repartir parejo, y no lo encontró. Las diferencias más chicas no las puede ver.

## Ojo
- Es el efecto inmediato. No dice qué pasa con la descendencia de ese hijo.
- Las poblaciones vienen de la mezcla uniforme. Con otra mezcla las redes serían otras, y los números también.
- Un hijo sale igual cuando el cambio cae en algo que no influye: una conexión apagada, o una neurona que no llega a ningún motor.
