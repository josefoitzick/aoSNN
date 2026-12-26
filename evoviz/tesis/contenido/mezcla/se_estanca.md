---
id: se_estanca
tipo: figura
orden: 120
titulo: ¿Qué le pasa a NEAT estándar en una corrida larga?
corto: NEAT estándar se estanca
respuesta: Se llena de neuronas y en la segunda mitad deja de mejorar. Va de {{estanca.idp.estandar.mitad|v}} a {{estanca.idp.estandar.fin}} en el doble péndulo, de {{estanca.hopper.estandar.mitad|v}} a {{estanca.hopper.estandar.fin}} en Hopper y de {{estanca.walker.estandar.mitad|v}} a {{estanca.walker.estandar.fin}} en Walker2d.
estado: listo
figura: se_estanca
tabla: se_estanca
grafico: inflan
corridas: 20 por línea; 20 redes × 7500 generaciones
seccion: 14
datos: evoviz/tesis/datos/estanca.csv, evoviz/tesis/datos/estanca_entrega.csv
etiquetas: tasas estándar, red llena, neuronas, curva de aprendizaje, uniforme
relacionados: crecen_juntas, cuenta_tamano, tamano_causa, amplios_limitados, mezclas
ver: carpeta mullo/F1P20_walker mjwalker_h0 ref_defecto,ref_pesos,ref_uniforme | Ver las redes de esas tres mezclas
a_mano: 5, 10, 20, 60, 100, 375
---
## Pie
Arriba, el nivel durante la corrida con tres mezclas fijas: las tasas estándar de NEAT, una cargada a los pesos y la uniforme. Abajo, las neuronas por red. Cada línea resume 20 corridas: promedio en el nivel y mediana en las neuronas. El nivel es el de la mejor red de cada generación, en 20 episodios que la evolución no usa, y cada punto promedia tres mediciones seguidas. Los números son los de NEAT estándar a mitad de la corrida y al final.

## Qué muestra
Con las tasas estándar la red no deja de crecer. Parte con {{robot.idp.neuronas|v}}, {{robot.hopper.neuronas|v}} y {{robot.walker.neuronas|v}} neuronas en el doble péndulo, Hopper y Walker2d, y termina con {{estanca.idp.estandar.neuronas|v}}, {{estanca.hopper.estandar.neuronas|v}} y {{estanca.walker.estandar.neuronas|v}}. En la segunda mitad de la corrida, en cambio, el nivel casi no cambia en Hopper y en Walker2d, y en el doble péndulo baja en promedio.

La mezcla cargada a los pesos sirve para comparar. Las dos dan a los pesos 60 de cada 100 hijos. La estándar pide agregar 5 neuronas por cada una que pide borrar. La otra pide agregar tantas como borrar: su red se queda chica y sigue mejorando en Hopper y en Walker2d.

Que la red no se llene no basta. En esos dos robots la uniforme tampoco la llena en la corrida típica, y llega bastante más lejos que la cargada a los pesos: {{estanca.hopper.uniforme.fin}} contra {{estanca.hopper.pesos.fin}} en Hopper y {{estanca.walker.uniforme.fin}} contra {{estanca.walker.pesos.fin}} en Walker2d.

## Cómo se hizo
Son corridas de noviembre, las mezclas fijas que acompañaron a la búsqueda del AOS sin estado. Cada 375 generaciones se toma la mejor red de la población y se examina en 20 episodios nuevos.

El nivel a mitad de la corrida y el del final son promedios de tres mediciones seguidas. El cambio entre los dos se calcula corrida por corrida.

## Se puede escribir
- Con las tasas estándar de NEAT no se ve que el nivel mejore en la segunda mitad de la corrida. Cambia {{estanca.idp.estandar.cambio}} {{estanca.idp.estandar.cambio|ic}} en el doble péndulo, {{estanca.hopper.estandar.cambio}} {{estanca.hopper.estandar.cambio|ic}} en Hopper y {{estanca.walker.estandar.cambio}} {{estanca.walker.estandar.cambio|ic}} en Walker2d. La red termina con {{estanca.idp.estandar.neuronas|v}}, {{estanca.hopper.estandar.neuronas|v}} y {{estanca.walker.estandar.neuronas|v}} neuronas.
- En ese mismo tramo, una mezcla cargada a los pesos que no llena la red sube {{estanca.hopper.pesos.cambio}} {{estanca.hopper.pesos.cambio|ic}} en Hopper y {{estanca.walker.pesos.cambio}} {{estanca.walker.pesos.cambio|ic}} en Walker2d.
- En Walker2d las tres mezclas van parejas al comienzo. Al final NEAT estándar llega a {{estanca.walker.estandar.fin}} y la uniforme, a {{estanca.walker.uniforme.fin}}.

## No se puede escribir
- Que se estanca porque se llena. Las dos cosas van juntas. Que el tamaño es una causa se probó aparte y sólo en el doble péndulo (figura: La prueba de tamaño).
- Que en el doble péndulo NEAT estándar empeora en la segunda mitad. Baja en promedio, pero el intervalo incluye el cero.
- Que toda mezcla que llena la red deja de mejorar. En el doble péndulo la uniforme también se llena, hasta {{estanca.idp.uniforme.neuronas|v}} neuronas, y sube de {{estanca.idp.uniforme.mitad|v}} a {{estanca.idp.uniforme.fin}}.

## Ojo
- Es una descripción de corridas viejas, sin regla previa.
- Esto no es el examen de la tesis. Aquí se mide la mejor red de cada generación; el examen mide la mejor de toda la corrida, que puede ser de mucho antes. En el examen, estas mismas corridas dan {{estanca.idp.estandar.examen}}, {{estanca.hopper.estandar.examen}} y {{estanca.walker.estandar.examen}}. En el doble péndulo, {{estanca.idp.estandar.temprano}} corridas entregan una red de la primera mitad.
- En estas corridas la uniforme deja la red casi del mismo tamaño en Hopper y en Walker2d. En las de las 10 peores mezclas, que son otras, la llenó en {{ap10.hopper.uniforme.llenas}} en Hopper y en {{ap10.walker.uniforme.llenas}} en Walker2d. No se sabe por qué en Hopper cambia tanto de una tanda a otra.
- En el doble péndulo la uniforme llena la red casi siempre, aunque agrega y borra neuronas por igual. Lo que la llena son los cruces entre padres empatados, en que el hijo se queda con lo de los dos (figura: La cuenta del tamaño).
