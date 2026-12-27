---
id: preg_optuna
tipo: pregunta
orden: 3
titulo: ¿Por qué no basta con afinar la mezcla con Optuna?
corto: Por qué no basta Optuna
respuesta: Muchas veces basta. Con {{gasto.optuna}} por robot encuentra una mezcla que da {{p10.idp.optuna}} y {{p10.hopper.optuna}}, y en Walker2d no encontró nada mejor que repartir parejo. El AOS sin estado (AP) llega a {{p10.idp.ap}}, {{p10.hopper.ap}} y {{p10.walker.ap}} sin ese gasto y partiendo de una mezcla mala.
estado: listo
figura: costo
seccion: 15, 35.2, 35.3
etiquetas: Optuna, afinar, costo, trial
relacionados: optuna, costo, preg_aporte, preg_costo
a_mano: 30, 3
---
## Si preguntan más
- Esas {{gasto.optuna|v}} medias corridas son 30 trials de 3 semillas, y se pagan de nuevo en cada robot.
- Con 3 semillas por trial, el ganador depende en parte de la suerte: con otras semillas cambiaría cerca de la mitad de las veces, o más.
- Si hay tiempo para afinar, Optuna es la opción más simple. El AOS sin estado sirve cuando no se puede pagar ese gasto y no se sabe si la mezcla es buena.

## No se puede escribir
- Que Optuna da la mejor mezcla posible. Son 30 trials con pocas semillas.
- Que el AOS sin estado reemplaza el afinado. En Hopper y en Walker2d su promedio queda más de un metro abajo.
- Que el AOS con estado ahorra corridas: antes de empezar gasta {{gasto.idp.rlqn|v}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos.
