---
id: preg_mira_red
tipo: pregunta
orden: 7
titulo: ¿El AOS con estado mira de verdad la red?
corto: Si mira la red
respuesta: La mira: cada 75 generaciones cuenta sus neuronas y conexiones y busca en una tabla qué operador pedir. En el doble péndulo y en Walker2d no le hizo falta, porque la tabla pide siempre lo mismo: agregar conexión en el primero e invertir signo en el segundo. En Hopper alterna entre borrar neurona e invertir signo según cómo está la red, y no se sabe si eso ayuda.
estado: listo
figura: q_tabla
seccion: 56, 58.3, 58.4, 58.5
etiquetas: Q-learning, tabla, estado, neuronas, conexiones
relacionados: q_esquema, q_tabla, q_operadores, op_reparto, preg_con_sin
a_mano: 75, 100, 16
---
## Si preguntan más
- Mira el tamaño porque es lo que una mala mezcla deforma: la red termina llena de neuronas o casi sin conexiones. El premio de un AOS sin estado no lo ve.
- En Hopper pide borrar neurona en {{op.hopper.rlqn.primero|v}} de cada 100 decisiones e invertir signo en las demás. Lo que más pesa es cuántas conexiones tiene la red.
- La tabla de Hopper no es firme. Borrar neurona entró recién con la última tanda del entrenamiento; antes pedía invertir signo casi siempre. La de Walker2d no se ha revisado. Y cada tabla se entrenó una sola vez: otro entrenamiento podría dar otra.
- Para saber si mirar ayuda faltan dos rivales en Hopper: la misma tabla sin mirar la red, y una mezcla fija que borre lo mismo.
- Antes se revisaron 16 medidas de la red y de la búsqueda en corridas viejas. Ninguna cambia de forma confiable qué operador conviene.

## No se puede escribir
- Que gana porque mira la red.
- Que en Hopper o en Walker2d aprendió qué operador conviene.
- Que en el doble péndulo o en Walker2d adapta la mezcla: ahí equivale a una mezcla fija, elegida para ese robot.
