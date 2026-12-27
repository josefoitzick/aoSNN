---
id: q_entrenamiento
tipo: figura
orden: 30
titulo: ¿Mejora mientras se entrena?
corto: El entrenamiento
respuesta: En el doble péndulo, sí y pronto: de {{qent.idp.azar}} decidiendo al azar a {{qent.idp.t1}} con la primera tabla. En Hopper no está claro: las tandas que obedecen la tabla dan entre {{qent.hopper.t2|v}} y {{qent.hopper.ultima}}, y repartir parejo, sin entrenar nada, da {{qent.hopper.uniforme}}. En Walker2d, sí: decidir al azar da {{qent.walker.azar}}, y obedecer la tabla, {{qent.walker.obedece}} en promedio.
estado: listo
figura: q_entrenamiento
tabla: q_entrenamiento
corridas: 100 medias corridas decidiendo al azar y 40 en cada tanda que obedece la tabla; 40 en la uniforme y en la de Optuna
seccion: 34, 34.3, 34.4, 58.2, 58.3, 58.4, 58.6, 58.7
datos: evoviz/tesis/datos/q_tandas.csv, results/azar100_examenes.csv
etiquetas: Q-learning, entrenamiento, tandas, costo, Optuna, uniforme
relacionados: q_tabla, q_esquema, ap_senal, peores10, costo, optuna
a_mano: 100, 40, 90, 95, 260, 10
---
## Pie
Cuánto rinde el robot mientras se entrena la tabla del AOS con estado, en medias corridas. El eje las cuenta en el orden en que se gastaron. En las 100 primeras, en gris, el operador se elige al azar. Después vienen tandas de 40, en verde: obedecen la tabla hecha hasta ahí, aunque todavía sortean una parte de sus decisiones. La raya gruesa es el promedio de cada tanda y la vertical, su intervalo de 95 %. Las líneas cortadas son la mezcla uniforme y la de Optuna, también a media corrida. En el doble péndulo, 40 corridas las gastó una versión anterior del método.

## Qué muestra
En el doble péndulo el salto viene con la primera tabla. Decidir al azar da {{qent.idp.azar}} y obedecer esa tabla, {{qent.idp.t1}}. Después sube poco y termina en {{qent.idp.ultima}}, cerca de lo que da Optuna a media corrida ({{qent.idp.optuna}}).

En Hopper las cuatro tandas van a saltos: {{qent.hopper.t1|v}}, {{qent.hopper.t2|v}}, {{qent.hopper.t3|v}} y {{qent.hopper.t4}}. En promedio dan {{qent.hopper.obedece}}. Repartir parejo, sin entrenar nada, da {{qent.hopper.uniforme}}.

En Walker2d decidir al azar da {{qent.walker.azar}} y las cuatro tandas, {{qent.walker.t1|v}}, {{qent.walker.t2|v}}, {{qent.walker.t3|v}} y {{qent.walker.t4}}. En promedio dan {{qent.walker.obedece}}. Repartir parejo da {{qent.walker.uniforme}}.

## Cómo se hizo
Cada media corrida parte de una mezcla al azar que no está entre las cien de la prueba. En las 100 primeras se sortea un operador cada {{qreg.cada}}, y con lo que pasó se hace la primera tabla.

Cada tanda obedece la tabla hecha con todo lo anterior. Una parte de sus decisiones se sigue sorteando, para probar otras cosas: {{qreg.sortea.1|v}}, {{qreg.sortea.2|v}}, {{qreg.sortea.3|v}} y {{qreg.sortea.4|v}} de cada 100 en las cuatro tandas. La tabla definitiva las usa todas; no se elige la mejor.

En el doble péndulo la primera de esas tandas la gastó una versión anterior, que dio {{antesq.corto}}. Esas 40 corridas ayudaron a hacer la primera tabla y no entran en la definitiva.

El nivel es el examen de 100 episodios nuevos al terminar cada media corrida.

## Se puede escribir
- En el doble péndulo el AOS con estado aprendió un operador que sirve, agregar conexión. Con sólo las 100 corridas al azar la tabla ya pedía eso.
- En el doble péndulo las tandas que obedecen la tabla dan {{qent.idp.obedece_azar}} más que decidir al azar {{qent.idp.obedece_azar|ic}}. En Walker2d, {{qent.walker.obedece_azar}} más {{qent.walker.obedece_azar|ic}}.
- La tabla definitiva se hizo con {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos. Optuna gastó {{gasto.optuna|v}} en cada robot.

## No se puede escribir
- Estos niveles como resultado del método. Son a media corrida, con decisiones al azar y desde otras mezclas. El resultado está en las 10 peores mezclas.
- Que en Hopper entrenar sirvió. Las tandas dan {{qent.hopper.obedece_azar}} más que decidir al azar, pero el intervalo incluye el cero: {{qent.hopper.obedece_azar|ic}}. La última queda más arriba y pudo ser suerte.
- Que en Hopper aprendió qué operador conviene, o cuántas corridas le hacían falta. Con {{gasto.hopper.rlqn|v}} todavía no se sabe si conviene más invertir signo o borrar neurona.

## Ojo
- Doble péndulo: lo aprendido es firme. Si se sortean de nuevo las corridas al azar, con 90 la casilla en que la red pasa más tiempo ya pide lo mismo que la tabla definitiva en {{qent.idp.firme.90}} sorteos. Habrían bastado unas 100.
- Hopper: lo aprendido es débil. Que la tabla definitiva pida borrar neurona sale sobre todo de la última tanda.
- Walker2d: no se ha revisado qué tan firme es lo aprendido. Con las primeras 100 corridas ya pedía invertir signo, y la tabla definitiva pide lo mismo en todas las casillas.
- Las 40 corridas de una tanda comparten la tabla. Por eso, al compararlas con decidir al azar, cada tanda cuenta como un solo dato.
- Entre todo, en el doble péndulo se gastaron 260 medias corridas, 40 más de las que usa su tabla.
- La mezcla de Optuna tampoco es segura. Con otras semillas, la mezcla ganadora cambiaría cerca de la mitad de las veces, o más.
- La uniforme y la de Optuna son otras corridas, con otras semillas. Sirven de referencia y no son parte del entrenamiento.
