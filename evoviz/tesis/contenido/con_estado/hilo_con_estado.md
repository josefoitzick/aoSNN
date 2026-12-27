---
id: hilo_con_estado
tipo: texto
orden: 1
titulo: Cómo se cuenta este capítulo
corto: El hilo del capítulo
respuesta: Qué es un AOS con estado, qué aprendió, si saca a la corrida de una mala mezcla y qué falta para decir que mirar la red sirve.
estado: borrador
etiquetas: hilo, capítulo 6, AOS con estado, Q-learning
relacionados: q_esquema, q_tabla, q_entrenamiento, peores10, peores10_detalle, regla_p10, curvas_p10, q_operadores, q_premio_nuevo, confirmacion, antes_q, rescate_anexo
a_mano: 10, 50, 3
---
## El orden
- El AOS con estado mira cómo está la red antes de repartir los hijos. Es una tabla que se consulta cada {{qreg.cada}}. Diagrama: Cómo decide el Q-learning.
- La tabla que aprendió cambia de un robot a otro. En el doble péndulo pide siempre agregar conexión; en Hopper, borrar neurona o invertir signo; en Walker2d, siempre invertir signo. Figura: La tabla que aprendió.
- Esa tabla se hizo con {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos; Optuna gasta {{gasto.optuna|v}}. En el doble péndulo lo aprendido es firme; en Hopper, débil, y en Walker2d no se ha revisado. Figura: El entrenamiento.
- Desde 10 de las peores mezclas llega a {{p10.idp.rlqn}}, {{p10.hopper.rlqn}} y {{p10.walker.rlqn}}. La mezcla mala da {{p10.idp.mala}}, {{p10.hopper.mala}} y {{p10.walker.mala}}. Figura: Las 10 peores mezclas. Es la principal del capítulo.
- Mejoran todas: en los tres robots suben las 10 mezclas. De sus 50 corridas por robot fracasan {{p10.idp.rlqn.fracasos|v}}, {{p10.hopper.rlqn.fracasos|v}} y {{p10.walker.rlqn.fracasos|v}}. Al AOS sin estado (AP) le fracasan {{p10.idp.ap.fracasos|v}}, {{p10.hopper.ap.fracasos|v}} y {{p10.walker.ap.fracasos|v}}. Figura: Las 10 peores, una por una.
- Qué se puede afirmar con eso. En una primera lectura, protege de una mala mezcla en los tres robots. Contra repartir parejo rinde más en el doble péndulo; en Hopper no se puede decir, y en Walker2d no se demostró que rinda más. Rinde más que el AOS sin estado (AP) en Walker2d, en la primera prueba; en los otros dos no se puede decir. Tabla: Lo que dice la regla.
- Además, con él el robot sube antes en Hopper y en Walker2d: durante la corrida va en promedio en {{curva.hopper.rlqn}} y {{curva.walker.rlqn}}, contra {{curva.hopper.ap}} y {{curva.walker.ap}} de AP. En Hopper se vio al mirar las curvas; en Walker2d la regla ya estaba escrita. Subir antes no es llegar más lejos. Figura: Curvas de aprendizaje.
- ¿Hizo falta mirar la red? En el doble péndulo y en Walker2d, no: pide siempre lo mismo. En Hopper no se sabe. Figura: Qué pide durante la corrida.
- Falta leer otra versión, que aprende dentro de la corrida con un premio que mira la red del hijo. Ese premio se le suma también al AOS sin estado (AP), para ver si mejora. Diagrama: El premio nuevo.
- Falta repetir la prueba con 10 semillas nuevas por mezcla, cerca del 3 de enero. Ahí se decide si rinde más que el AOS sin estado (AP) en Hopper, en Walker2d o en los dos juntos. Figura: La confirmación.
- Antes se probaron {{def.versiones.con}} versiones de AOS con estado, y ninguna quedó. Tabla: Lo que se probó antes.
- Las pruebas a mitad de corrida van en un anexo. Figura: Anexo: a mitad de corrida.

## Cómo empieza
El AOS sin estado del capítulo anterior reparte los hijos según qué operadores han dado buenos resultados hace poco, pero no sabe cómo está la red. Y las mezclas malas casi siempre dejan la red deformada: llena de neuronas o casi sin conexiones. Este capítulo prueba qué pasa si el método puede mirarla. El AOS con estado de esta tesis es una tabla. Según cuántas neuronas y cuántas conexiones tiene la red, dice a qué operador darle la mitad de los hijos. La tabla se aprende antes, con Q-learning, en otras corridas del mismo robot.

## Cómo termina
En los tres robots los dos métodos salen de la mala mezcla y quedan cerca de una buena mezcla fija. Queda por ver cuánto cuesta cada uno, cuándo conviene usarlos y qué tan lejos está ese nivel de lo que logran otros métodos. De eso trata el capítulo siguiente.

## Ojo
- Lo más débil del capítulo es que el método mira la red y en el doble péndulo y en Walker2d no lo necesitó. Conviene decirlo al mostrar la tabla y no dejarlo para el final.
- En Hopper faltan dos rivales: la misma tabla sin mirar la red, y una mezcla fija que borre tanto como ella. Mientras falten, el capítulo cuenta qué hizo el método, no que mirar la red ayude.
