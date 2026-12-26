---
id: ap_coincidencia
tipo: figura
orden: 65
titulo: ¿Es una coincidencia que AP ayude en el doble péndulo?
corto: La coincidencia del doble péndulo
respuesta: Por lo que se ve, sí. AP pide sobre todo borrar neurona en los tres robots, y sólo en el doble péndulo la red se llena casi siempre si se reparte parejo. Si ahí no puede borrar, fracasa en {{sirve.sinborrar.ap.fracasos}} medias corridas.
estado: listo
figura: ap_coincidencia
tabla: ap_coincidencia
corridas: 50 por robot y método (10 peores mezclas × 5 semillas), de 20 redes × 7500 generaciones; en las dos pruebas del doble péndulo, 10 medias corridas por casilla
seccion: 14, 16.3, 35.2, 35.3, 39.1, 60.7
datos: results/red_final_peores10.csv, results/peores10_mullo.csv, results/malconf.csv, evoviz/tesis/datos/ap_corrida.csv, evoviz/tesis/datos/op_sin_uno.csv
etiquetas: AP, coincidencia, doble péndulo, borrar neurona, red llena, premio, sospecha
relacionados: ap_premio, ap_operadores, ap_peores10, op_del_node, tamano_causa, donde_sirve, preg_pendulo, preg_ap_aprende
a_mano: 10, 16, 32, 50, 100
---
## Pie
Neuronas ocultas al final de la corrida y lo que rinde su mejor red. Cada punto es una corrida entera: 50 por robot con la mezcla uniforme (gris) y 50 con el AOS sin estado, AP (naranjo), que parte de una de las 10 peores mezclas. En la zona sombreada la red está llena: pasa de 32 neuronas ocultas. El eje de abajo está comprimido hacia la derecha. Al pie de cada panel, cuántas corridas terminan con la red llena y cuánto rinden en promedio.

## Qué muestra
AP pide sobre todo borrar neurona. Su premio favorece los cambios que menos estropean al hijo, y ése es uno de ellos. No mira si a la red le sobran neuronas: lo pide en los tres robots, haga falta o no.

En el doble péndulo le viene bien, porque ahí las neuronas que se acumulan hacen daño: si a la mezcla uniforme se le quita agregar neurona, pasa de {{opf.sin.ninguno}} a {{opf.sin.add_node}}. Repartiendo parejo, la red termina llena en {{ap10.idp.uniforme.llenas}} corridas; con AP, en {{ap10.idp.ap.llenas}}, y las demás quedan casi sin neuronas ocultas, como partieron. En Hopper los dos métodos llenan la red más o menos lo mismo. En Walker2d repartir parejo casi nunca la llena y AP sí, en {{ap10.walker.ap.llenas}}. En ninguno de esos dos robots AP rinde más.

La prueba más directa se hizo en el doble péndulo. Se le quitaron a NEAT los operadores que borran. Repartir parejo da {{sirve.sinborrar.uniforme}} a media corrida y AP, {{sirve.sinborrar.ap}}. También se hizo partir la red casi sin conexiones, de modo que había que agregarlas. AP siguió gastando hijos en borrar neurona, terminó con {{apcoin.rala.ap.conexiones}} de las conexiones de una red completa y dio {{sirve.rala.ap}}.

## Cómo se hizo
Las neuronas ocultas son el promedio de la población final. Las corridas son las mismas de «AP en las 10 peores mezclas».

Las dos pruebas parten de la mezcla uniforme, con 10 semillas cada una, y no se hicieron en los otros robots. Como son medias corridas, fracasa la que no llega a la mitad de lo que da la mezcla de Optuna a esa altura.

## Se puede escribir
- Partiendo de la mezcla uniforme, lo que más pide el AOS sin estado (AP) en el total de la corrida es borrar neurona: en {{apcoin.idp.primero}} corridas en el doble péndulo, {{apcoin.hopper.primero}} en Hopper y {{apcoin.walker.primero}} en Walker2d.
- Repartir parejo llena la red en {{ap10.idp.uniforme.llenas}} corridas en el doble péndulo, {{ap10.hopper.uniforme.llenas}} en Hopper y {{ap10.walker.uniforme.llenas}} en Walker2d, y AP sólo rinde más en el primero.
- En el doble péndulo AP necesita poder borrar. Sin esos operadores, su diferencia con repartir parejo es de {{apcoin.sinborrar.ap_uniforme}} {{apcoin.sinborrar.ap_uniforme|ic}} a media corrida, y fracasa en {{sirve.sinborrar.ap.fracasos}}.
- Por eso su ayuda en ese robot se lee como una coincidencia: lo que su premio favorece le conviene justo a ese robot. No es que AP lo haya aprendido.

## No se puede escribir
- Que AP descubrió que el doble péndulo necesita una red chica. Su premio no mira el tamaño de la red.
- Que basta con limitar las neuronas. Con un tope de 16 neuronas ocultas la mezcla uniforme da {{tamcausa.tope}}, lejos de los {{p10.idp.ap}} de AP. AP además conserva las conexiones: casi no pide borrarlas.
- Que en Hopper y en Walker2d AP no ayuda por la misma razón. En Hopper, aun entre las corridas que terminan con la red sana, AP da {{redfin.hopper.ap.entre_sanas}} y repartir parejo, {{redfin.hopper.uniforme.entre_sanas}}.

## Ojo
- En Walker2d AP llena más redes que repartir parejo aunque también pida borrar neurona, porque no lo pide igual en todas las corridas. De las 10 que parten de la uniforme, en {{apcoin.walker.harto|v}} lo pide para {{apcoin.walker.harto.pide}} hijos o más, y la red termina con {{apcoin.walker.harto.ocultas}} o menos. En las otras {{apcoin.walker.poco|v}} lo pide para {{apcoin.walker.poco.pide|v}} o menos, y termina con {{apcoin.walker.poco.ocultas|v}} o más.
- En «Lo que AP pide y lo que sirve», lo que más sube al doble péndulo es agregar conexión, no borrar neurona. Una lectura posible, sin probar: agregar repone las conexiones que otras mezclas borran, y AP casi no las borra ({{op.idp.ap.del_conn|v}} de cada 100 hijos).
- Borrar neuronas no ayuda por sí solo: quitarle ese operador a la uniforme también la sube, de {{opf.sin.ninguno}} a {{opf.sin.del_node}}. Lo que le sirve al doble péndulo es que la red quede como partió, con cada sensor conectado a todos los motores. No tocar la estructura da entre {{lim.quieta.desde|v}} y {{lim.quieta.hasta}} a media corrida.
- Sin operadores que borren la red se llena con los dos métodos, así que el tamaño no explica todo lo que AP pierde ahí. AP además concentra los hijos en pocos operadores.
- Las dos pruebas son de un solo robot y de 10 semillas. La parte de los tres robots es una descripción: compara corridas ya hechas, sin regla previa.
