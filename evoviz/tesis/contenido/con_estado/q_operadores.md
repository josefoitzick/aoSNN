---
id: q_operadores
tipo: figura
orden: 60
titulo: ¿Qué pide según cómo está la red?
corto: Qué pide durante la corrida
respuesta: En el doble péndulo, siempre agregar conexión; en Walker2d, siempre invertir signo. En Hopper pide borrar neurona en {{qtab.hopper.usa.del_node|v}} de cada 100 decisiones e invertir signo en {{qtab.hopper.usa.flip_polarity|v}}, según cuántas conexiones le quedan a la red.
estado: listo
figura: q_operadores
corridas: 40 medias corridas del final del entrenamiento en el doble péndulo y 50 corridas enteras por robot, desde 10 de las peores mezclas, en Hopper y en Walker2d
seccion: 58.3, 58.5, 58.6, 58.7, 60.7
datos: evoviz/tesis/datos/q_visitas.csv, data/politica/rl/qn_idp.txt, data/politica/rl/qn_hopper.txt, results/red_final_peores10_xi.csv, data/politica/rl/qn_walker.txt
etiquetas: Q-learning, tabla, casilla, agregar conexión, borrar neurona, invertir signo
relacionados: q_tabla, q_esquema, op_reparto, redes_finales, preg_mira_red
a_mano: 100, 40, 50, 10, 32
---
## Pie
Por qué situaciones pasa la red mientras el AOS con estado la va cambiando, y qué operador pide en cada una. El tamaño del círculo es la parte de la corrida que la red pasa ahí; el color, el operador. Abajo, lo que pide sumando toda la corrida. En el doble péndulo son 40 medias corridas, las últimas del entrenamiento; en Hopper y en Walker2d, las 50 corridas enteras que parten de 10 de las peores mezclas.

## Qué muestra
Con el AOS con estado la red pasa la mayor parte de la corrida con las neuronas del comienzo. En el doble péndulo conserva además casi todas sus conexiones, o suma otras: así está en {{qtab.idp.pasa.2|v}} de cada 100 decisiones. En otras {{qtab.idp.pasa.5|v}} creció, sin pasar del triple de neuronas.

En Hopper, en {{qtab.hopper.pasa.1|v}} de cada 100 decisiones tiene además algo menos de conexiones que al comenzar. En {{qtab.hopper.pasa.2|v}} las conserva casi todas, y en otras {{qtab.hopper.pasa.5|v}} creció.

Esa diferencia decide qué se pide en Hopper. Si la red perdió algunas conexiones, borrar neurona. Si las conserva casi todas, invertir el signo de una.

En el doble péndulo y en Walker2d no hay nada que decidir: pide lo mismo esté como esté la red.

En Walker2d la red crece más seguido: en {{qtab.walker.crece|v}} de cada 100 decisiones tiene al menos un cuarto más de neuronas que al comenzar.

## Cómo se hizo
Cada {{qreg.cada}} el programa anota en qué casilla está la red y qué operador pide. La figura cuenta esas anotaciones.

Pedir un operador es darle {{qreg.parte|v}} de cada 100 hijos. Los otros diez reciben {{qreg.resto|v}} cada uno.

## Se puede escribir
- En Hopper el AOS con estado pide borrar neurona en {{qtab.hopper.usa.del_node}} de sus decisiones e invertir el signo de una conexión en {{qtab.hopper.usa.flip_polarity}}. Lo que cambia la respuesta es, sobre todo, cuántas conexiones tiene la red.
- En el doble péndulo pide siempre agregar conexión y en Walker2d, siempre invertir signo.
- Las 50 corridas de Hopper terminan con la red sana: ni llena de neuronas ni sin los sensores que no tienen reemplazo. La red que entregan tiene {{redfin.hopper.rlqn.neuronas}} y {{redfin.hopper.rlqn.conexiones}} (medianas).
- En Walker2d terminan con la red sana {{redfin.walker.rlqn.sana|v}} de cada 100 corridas del AOS con estado, y la red que entregan tiene {{redfin.walker.rlqn.neuronas}} y {{redfin.walker.rlqn.conexiones}} (medianas).
- Desde 10 de las peores mezclas, ninguna de sus corridas del doble péndulo ni de Hopper entrega una red llena de neuronas, con más de 32 ocultas. En Walker2d son {{p10d.walker.rlqn.llenas}}; con el AOS sin estado (AP), {{p10d.walker.ap.llenas|v}}.

## No se puede escribir
- Que cambiar de operador según la red le sirve en Hopper. Falta compararlo con la misma tabla sin mirar la red y con una mezcla fija que borre tanto como ella.
- Que la red se mantiene chica gracias a que el método la mira. En el doble péndulo pide siempre lo mismo y la red también queda chica.

## Ojo
- Por dónde pasa la red es en parte obra de la propia tabla. Una corrida con otro método pasa por otras casillas.
- Pedir no es recibir. Si la red no tiene neuronas ocultas no hay ninguna que borrar, y esos hijos se reparten entre los demás operadores.
- Los tres paneles no salen de la misma prueba. En el doble péndulo es la última tanda del entrenamiento, con {{qreg.sortea.4}} de las decisiones al azar, porque falta traer los registros de su prueba.
