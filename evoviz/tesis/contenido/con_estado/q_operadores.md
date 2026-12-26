---
id: q_operadores
tipo: figura
orden: 60
titulo: ¿Qué pide según cómo está la red?
corto: Qué pide durante la corrida
respuesta: En el doble péndulo, siempre agregar conexión. En Hopper pide borrar neurona en {{qtab.hopper.usa.del_node|v}} de cada 100 decisiones e invertir signo en {{qtab.hopper.usa.flip_polarity|v}}, según cuántas conexiones le quedan a la red.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: q_operadores
corridas: 40 medias corridas del final del entrenamiento en el doble péndulo y 50 corridas enteras desde las 10 peores mezclas en Hopper
seccion: 58.3, 58.5, 60.7
datos: evoviz/tesis/datos/q_visitas.csv, data/politica/rl/qn_idp.txt, data/politica/rl/qn_hopper.txt, results/red_final_peores10_xi.csv
etiquetas: Q-learning, tabla, casilla, agregar conexión, borrar neurona, invertir signo
relacionados: q_tabla, q_esquema, op_reparto, redes_finales, preg_mira_red
a_mano: 100, 40, 50, 10, 32
---
## Pie
Por qué situaciones pasa la red mientras el AOS con estado la va cambiando, y qué operador pide en cada una. El tamaño del círculo es la parte de la corrida que la red pasa ahí; el color, el operador. Abajo, lo que pide sumando toda la corrida. En el doble péndulo son 40 medias corridas, las últimas del entrenamiento; en Hopper, las 50 corridas enteras que parten de las 10 peores mezclas. Walker2d está pendiente.

## Qué muestra
Con el AOS con estado la red pasa la mayor parte de la corrida con las neuronas del comienzo. En el doble péndulo conserva además casi todas sus conexiones, o suma otras: así está en {{qtab.idp.pasa.2|v}} de cada 100 decisiones. En otras {{qtab.idp.pasa.5|v}} creció, sin pasar del triple de neuronas.

En Hopper, en {{qtab.hopper.pasa.1|v}} de cada 100 decisiones tiene además algo menos de conexiones que al comenzar. En {{qtab.hopper.pasa.2|v}} las conserva casi todas, y en otras {{qtab.hopper.pasa.5|v}} creció.

Esa diferencia decide qué se pide en Hopper. Si la red perdió algunas conexiones, borrar neurona. Si las conserva casi todas, invertir el signo de una.

En el doble péndulo no hay nada que decidir: pide lo mismo esté como esté la red.

## Cómo se hizo
Cada {{qreg.cada}} el programa anota en qué casilla está la red y qué operador pide. La figura cuenta esas anotaciones.

Pedir un operador es darle {{qreg.parte|v}} de cada 100 hijos. Los otros diez reciben {{qreg.resto|v}} cada uno.

## Se puede escribir
- En Hopper el AOS con estado pide borrar neurona en {{qtab.hopper.usa.del_node}} de sus decisiones e invertir el signo de una conexión en {{qtab.hopper.usa.flip_polarity}}. Lo que cambia la respuesta es, sobre todo, cuántas conexiones tiene la red.
- En el doble péndulo pide siempre agregar conexión.
- Las 50 corridas de Hopper terminan con la red sana: ni llena de neuronas ni sin los sensores que no tienen reemplazo. La red que entregan tiene {{redfin.hopper.rlqn.neuronas}} y {{redfin.hopper.rlqn.conexiones}} (medianas).
- Desde las 10 peores mezclas, ninguna de sus corridas entrega una red llena de neuronas, con más de 32 ocultas: {{p10d.idp.rlqn.llenas}} en el doble péndulo y {{p10d.hopper.rlqn.llenas}} en Hopper.

## No se puede escribir
- Que cambiar de operador según la red le sirve en Hopper. Falta compararlo con la misma tabla sin mirar la red y con una mezcla fija que borre tanto como ella.
- Que la red se mantiene chica gracias a que el método la mira. En el doble péndulo pide siempre lo mismo y la red también queda chica.

## Ojo
- Por dónde pasa la red es en parte obra de la propia tabla. Una corrida con otro método pasa por otras casillas.
- Pedir no es recibir. Si la red no tiene neuronas ocultas no hay ninguna que borrar, y esos hijos se reparten entre los demás operadores.
- Los dos paneles no salen de la misma prueba. En el doble péndulo es la última tanda del entrenamiento, con {{qreg.sortea.4}} de las decisiones al azar, porque falta traer los registros de su prueba.
