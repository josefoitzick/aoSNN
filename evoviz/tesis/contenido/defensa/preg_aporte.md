---
id: preg_aporte
tipo: pregunta
orden: 1
titulo: Si no le gana a Optuna, ¿cuál es el aporte?
corto: Cuál es el aporte
respuesta: Saber cuándo sirve cambiar la mezcla durante la corrida y cuándo no. Partiendo de 10 de las peores mezclas, el AOS sin estado (AP) da en cada robot al menos el {{def.ap.peor}} de lo que da la mezcla de Optuna, sin gastar una sola corrida antes. Repartir parejo tampoco gasta, pero en el doble péndulo se queda en el {{def.uniforme.peor}}.
estado: listo
figura: peores10
seccion: 35.2, 35.3, 40.1
etiquetas: aporte, Optuna, AP, contribución
relacionados: aportes, donde_sirve, peores10, preg_optuna, preg_uniforme
a_mano: 10, 20, 150
---
## Si preguntan más
- AP llega a {{p10.idp.ap}} en el doble péndulo, {{p10.hopper.ap}} en Hopper y {{p10.walker.ap}} en Walker2d. La mezcla de Optuna da {{p10.idp.optuna}}, {{p10.hopper.optuna}} y {{p10.walker.optuna}}; en Walker2d es repartir parejo.
- El AOS con estado (Q-learning tabular), en una primera prueba, da en cada robot al menos el {{sirve.peor.rlqn}} de lo que da la mezcla de Optuna, pero hay que entrenarlo antes.
- También se explica el daño. Las mezclas malas dejan la red deformada: llena de neuronas o casi sin conexiones. En el doble péndulo se comprobó que esa forma es una de las causas. En Hopper y en Walker2d sólo se sabe que van juntas.
- Y se marca un límite. En Hopper repartir parejo queda al nivel de la mezcla de Optuna, y en Walker2d Optuna no encontró una mejor. Ahí parece quedar poco que ganar eligiendo operadores. En Walker2d el AOS con estado quedó más arriba, a {{p10.walker.rlqn}}, y esa diferencia todavía puede ser azar.
- Con eso se puede recomendar algo a quien use NEAT (tabla: Qué conviene usar). Con 150 redes casi basta repartir parejo. Con 20, y sin saber si la mezcla es buena, conviene un AOS sin estado (AP).

## No se puede escribir
- Que algún método supera a Optuna. En el doble péndulo el AOS con estado queda más arriba, pero esa comparación no tenía una regla escrita antes. En Walker2d la mezcla de Optuna es repartir parejo, y no se demostró que el AOS con estado la supere.
- Que el AOS sin estado reemplaza el afinado. En Hopper y en Walker2d su promedio queda más de un metro abajo.
- Que protege de cualquier mala configuración. Protege de una mala mezcla.
