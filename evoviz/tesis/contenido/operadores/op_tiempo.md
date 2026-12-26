---
id: op_tiempo
tipo: figura
orden: 30
titulo: ¿Cambia la mezcla del AOS sin estado durante la corrida?
corto: La mezcla en el tiempo
respuesta: En promedio, poco: desde el comienzo pide sobre todo borrar neurona. Dentro de cada corrida depende del robot. De una anotación a la siguiente, 150 generaciones después, el operador más pedido ya es otro en {{opt.idp.cambia|v}} de cada 100 casos en el doble péndulo, en {{opt.hopper.cambia|v}} en Hopper y en {{opt.walker.cambia|v}} en Walker2d.
estado: listo
figura: op_tiempo
tabla: op_tiempo
grafico: aprende
corridas: 10 por robot con el AOS sin estado, 20 redes × 7500 generaciones
seccion: 14, 26, 27.1
datos: evoviz/tesis/datos/op_tiempo.csv
etiquetas: operadores, mezcla, AP, tiempo, borrar neurona, uniforme
relacionados: op_reparto, op_del_node, ap, ap_operadores, ap_premio
ver: carpeta mullo/F1P20_walker mjwalker_h0 ref_uniforme,ap_ranklin_b08 | Ver las corridas de Walker2d
a_mano: 100, 150, 750, 1000, 7500, 1500, 10, 20, 50
---
## Pie
De cada 100 hijos, cuántos pide el AOS sin estado (AP) con cada operador a lo largo de la corrida. Es el promedio de 10 corridas por robot, de 20 redes y 7500 generaciones, que parten de la mezcla uniforme. El número es lo que pide de borrar neurona en toda la corrida. A la izquierda, la mezcla uniforme, que es fija y pide siempre lo mismo. Abajo, una fila por corrida, anotada cada 150 generaciones: el color dice cuál es el operador más pedido en ese momento.

## Qué muestra
Arriba está el promedio. El AOS sin estado parte de repartir parejo, y en la generación 150 borrar neurona ya es lo más pedido en {{opt.idp.pronto|v}}, {{opt.hopper.pronto|v}} y {{opt.walker.pronto|v}} de las 10 corridas del doble péndulo, Hopper y Walker2d. Después, en promedio, su parte casi no se mueve.

Abajo está cada corrida. En cada momento este método concentra cerca de {{ap.pmax|v}} de cada 100 hijos en un solo operador. En el doble péndulo casi siempre es borrar neurona: {{opt.idp.del_node|v}} de cada 100 anotaciones. En Hopper lo es en {{opt.hopper.del_node|v}} y en Walker2d, sólo en {{opt.walker.del_node|v}}. Ahí el favorito cambia seguido: en una misma corrida llegan a serlo {{opt.walker.distintos|v}} operadores en promedio.

Una mezcla fija no hace nada de esto. Pide lo mismo de la primera a la última generación.

## Cómo se hizo
Cada corrida anota su mezcla cada 150 generaciones, 50 veces en total. Arriba se promedian las 10 corridas en tramos de 750 generaciones. Abajo va cada anotación, con las corridas ordenadas de la que más pide borrar neurona a la que menos.

En cada generación el método compara los premios recientes de los operadores. Al mejor lo acerca a {{ap.pmax|v}} de cada 100 hijos y a los otros diez los baja hacia {{ap.pmin|v}}.

## Se puede escribir
- El AOS sin estado (AP) llega pronto a su reparto. En la generación 150, borrar neurona ya es lo más pedido en {{opt.idp.pronto|v}}, {{opt.hopper.pronto|v}} y {{opt.walker.pronto|v}} de las 10 corridas del doble péndulo, Hopper y Walker2d.
- En promedio, lo que pide de borrar neurona casi no cambia. En las primeras 1500 generaciones es {{opt.idp.principio|v}}, {{opt.hopper.principio|v}} y {{opt.walker.principio|v}} de cada 100 hijos en el doble péndulo, Hopper y Walker2d; en las últimas 1500, {{opt.idp.final|v}}, {{opt.hopper.final|v}} y {{opt.walker.final|v}}.
- Dentro de una corrida, el operador más pedido cambia poco en el doble péndulo y mucho en Walker2d. De una anotación a la siguiente, 150 generaciones después, es otro en {{opt.idp.cambia|v}}, {{opt.hopper.cambia|v}} y {{opt.walker.cambia|v}} de cada 100 casos en el doble péndulo, Hopper y Walker2d.
- En Walker2d también cambia de una corrida a otra. Borrar neurona es lo más pedido entre {{opt.walker.menos|v}} y {{opt.walker.mas|v}} de cada 100 anotaciones, según la corrida.

## No se puede escribir
- Que el AOS sin estado encuentra lo que conviene en cada etapa. Que el favorito cambie no dice que el robot gane con eso. Cuando se probó cambiar la mezcla a mitad de corrida, no hubo evidencia de que convenga.
- Que la red pierde una neurona cada vez que se pide. En el doble péndulo la pierden {{opf.recibe.idp.del_node|v}} de cada 100 hijos, porque casi nunca hay una que borrar.
- Que así se comporta cualquier AOS sin estado, o este mismo con recursos amplios, que son 150 redes y 1000 generaciones. Ahí la mezcla se anota cada 20 generaciones, y aun así el operador más pedido ya es otro en {{opt.amplios.hopper.cambia|v}} y {{opt.amplios.walker.cambia|v}} de cada 100 casos en Hopper y Walker2d. Borrar neurona se queda con {{opt.amplios.hopper.del_node|v}} y {{opt.amplios.walker.del_node|v}} de cada 100 hijos. En el doble péndulo sigue siendo lo más pedido, con {{opt.amplios.idp.del_node|v}}.

## Ojo
- El promedio esconde a las corridas. En Walker2d ninguna se parece al promedio: cada una carga un solo operador a la vez, y al juntarlas el reparto se ve parejo.
- Aquí todas las corridas parten de la mezcla uniforme. No son las de las 10 peores mezclas.
- Con 20 redes, un operador recibe pocos hijos por generación. Un cambio de favorito puede ser suerte y no una señal del robot.
- Entre dos anotaciones pasan 150 generaciones. Si el favorito cambió y volvió en ese tiempo, aquí no se ve.
