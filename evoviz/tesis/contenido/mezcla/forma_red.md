---
id: forma_red
tipo: figura
orden: 50
titulo: ¿Cómo termina la red con una mezcla mala?
corto: Cómo queda la red
respuesta: Deformada: pierde conexiones o gana demasiadas neuronas. En el doble péndulo las mezclas que conservan la red dan {{formared.idp.conserva}} y las otras, {{formared.idp.fuera}}. En Hopper y en Walker2d la diferencia es mucho menor.
estado: listo
figura: forma_red
tabla: forma_red
grafico:
corridas: 2 por mezcla y robot (600 medias corridas); 20 redes × 3750 generaciones
seccion: 34.1, 34.2, 34.4
datos: results/azar100_tamano.csv, results/azar100_examenes.csv
etiquetas: tamaño de la red, neuronas, conexiones, red deformada
relacionados: diez_peores, cuenta_tamano, tamano_causa, tres_sensores, redes_finales
ver:
a_mano: 1.5, 2, 10, 11, 20, 30, 32, 50
---
## Pie
Nivel de las cien mezclas según cómo dejaron la red, comparada con la inicial. Cada punto es una mezcla, promedio de 2 medias corridas; los puntos grandes son las 10 peores de ese robot. La raya vertical y su número son el promedio del grupo. Una mezcla conserva la red si termina con hasta 1.5 veces sus neuronas y entre la mitad y el doble de sus conexiones. En Hopper y en Walker2d falta un punto, el de una mezcla que ganó conexiones.

## Qué muestra
Con 11 operadores que agregan, borran y cambian, la red puede terminar muy distinta de como partió. Las mezclas malas casi siempre la dejan deformada: con menos de la mitad de sus conexiones o con muchas más neuronas.

En el doble péndulo casi toda la diferencia entre mezclas va junto con eso. Las que conservan la red dan {{formared.idp.conserva}} y las que la deforman, {{formared.idp.fuera}}. Las 10 peores están todas en el segundo grupo.

En Hopper y en Walker2d también rinden más las que la conservan, y sus 10 peores también la deforman. Pero la distancia es de un par de metros, y varias de las que ganaron neuronas caminan tanto como las otras.

## Cómo se hizo
En cada corrida se mira la última generación: cuántas neuronas y conexiones tienen en promedio las 20 redes, en veces las de la red inicial. Se cuentan todas las neuronas, también las de entrada y las de motor. De las 2 corridas de cada mezcla se toma el promedio.

Los límites se escribieron antes de leer las corridas. Si a una red le pasan las dos cosas, se cuenta entre las que perdieron conexiones.

Para saber cuánto explica la forma se resumió en tres números: cuánto crecieron las neuronas, cuánto crecieron las conexiones y cuántas se perdieron. La recta que los une con el nivel se ajustó con 30 mezclas viejas y quedó fija antes de leer las cien.

## Se puede escribir
- En el doble péndulo las mezclas que conservan la red dan {{formared.idp.conserva}} y las que la deforman, {{formared.idp.fuera}}: {{formared.idp.razon}} {{formared.idp.razon|ic}}.
- En Hopper y en Walker2d también rinden más las que la conservan, aunque por menos: {{formared.hopper.conserva}} contra {{formared.hopper.fuera}}, {{formared.hopper.razon}} {{formared.hopper.razon|ic}}, y {{formared.walker.conserva}} contra {{formared.walker.fuera}}, {{formared.walker.razon}} {{formared.walker.razon|ic}}.
- En el doble péndulo la forma de la red explica casi todo lo que separa a las cien mezclas y no es azar: {{formared.idp.explica}} {{formared.idp.explica|ic}}, con una recta que quedó fija antes de leerlas.
- Las 10 peores mezclas de cada robot terminan todas con la red deformada. En el doble péndulo {{formared.idp.peores.crecida|v}} ganaron neuronas; en Hopper, {{formared.hopper.peores.crecida|v}}, y en Walker2d, {{formared.walker.peores.crecida|v}}. Las demás perdieron conexiones.

## No se puede escribir
- Que en Hopper o en Walker2d una mezcla falla porque deforma la red. Las dos cosas van juntas, y la prueba de causa sólo se terminó en el doble péndulo. En Hopper la forma explica {{formared.hopper.explica}} {{formared.hopper.explica|ic}} y la regla pedía que el intervalo entero pasara de 50 %; en Walker2d casi todo lo que separa a las mezclas es azar.
- Que conservar la red basta para rendir bien. En Hopper y en Walker2d hay mezclas que la conservan y quedan abajo.

## Ojo
- Deformada no es lo mismo que llena. Deformada se mide en veces la red inicial, como aquí. Llena, desde «Las redes, dibujadas» y en el capítulo del AOS sin estado, es pasar de 32 neuronas ocultas.
- En Hopper las 10 peores mezclas borran en promedio muchas más conexiones que la uniforme y, sin embargo, {{formared.hopper.peores.crecida|v}} terminan con neuronas de más. Pasan las dos cosas a la vez: la red se llena de neuronas con pocas conexiones cada una, {{formared.hopper.peores.por_neurona|v}} contra {{formared.hopper.por_neurona|v}} al partir. En Walker2d son {{formared.walker.peores.por_neurona|v}} contra {{formared.walker.por_neurona|v}}.
- Deformar la red no condena siempre. Llegan al promedio de las que la conservan {{formared.idp.salvadas}} en el doble péndulo, {{formared.hopper.salvadas}} en Hopper y {{formared.walker.salvadas}} en Walker2d.
- El nivel es el de la mejor red de la corrida, que puede ser de una generación temprana, y el tamaño es el de la población al final.
- Los grupos no son del mismo tamaño: conservan la red {{formared.idp.conserva.mezclas|v}}, {{formared.hopper.conserva.mezclas|v}} y {{formared.walker.conserva.mezclas|v}} mezclas de las cien.
