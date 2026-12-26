---
id: preg_con_sin
tipo: pregunta
orden: 6
titulo: ¿Rinde más el AOS con estado que el AOS sin estado?
corto: Con estado contra sin estado
respuesta: Todavía no se puede decir. En la primera prueba queda {{def.idp.rlqn_ap}} más arriba en el doble péndulo y {{def.hopper.rlqn_ap}} en Hopper, pero los dos intervalos incluyen el cero: puede ser azar. Falta Walker2d, y falta repetirlo con semillas nuevas, que es lo que decide.
estado: en_curso
llega: Cerca del 3 de enero (la repetición)
figura: peores10_detalle
seccion: 35.3, 58.3, 58.5, 62.4, 62.6, 62.7
etiquetas: Q-learning, AP, comparación, confirmación
relacionados: peores10, curvas_p10, peores10_detalle, confirmacion, preg_semillas, preg_costo
a_mano: 97.5, 27, 10, 100
---
## Si preguntan más
- Los intervalos son de 97.5 %, como pide la regla: {{def.idp.rlqn_ap|ic}} segundos en el doble péndulo y {{def.hopper.rlqn_ap|ic}} metros en Hopper. Para decir que rinde más, el intervalo tiene que quedar entero sobre cero.
- Mezcla por mezcla, que es lo que muestra la figura, el AOS con estado queda más arriba en {{p10d.idp.rlqn.sobre_ap}} en el doble péndulo y en {{p10d.hopper.rlqn.sobre_ap}} en Hopper. Eso también puede salir por azar.
- Los dos salen de la mezcla mala. Eso sí se puede decir. Con el AOS con estado fracasan {{p10.idp.rlqn.fracasos}} corridas en el doble péndulo y {{p10.hopper.rlqn.fracasos}} en Hopper. Con el AOS sin estado, {{p10.idp.ap.fracasos}} y {{p10.hopper.ap.fracasos}}.
- La repetición lleva 10 semillas nuevas por mezcla. Si la ventaja de verdad fuera de {{conf.hopper.supuesta}} en Hopper y de {{conf.walker.supuesta}} en Walker2d, se vería {{conf.regla.se_ve.10|v}} de cada 100 veces en uno de los dos robots o en la cuenta de ambos juntos. Sólo en Hopper, {{conf.hopper.se_ve.10|v}}. Si no sale, se escribe el intervalo y que no se puede decir.
- Lo que sí se vio en Hopper es que con el AOS con estado el robot sube antes: durante la corrida va en promedio en {{curva.hopper.rlqn}}, contra {{curva.hopper.ap}}. Se notó al mirar las curvas, sin una regla escrita, y se está repitiendo en Walker2d.

## No se puede escribir
- Que es mejor, ni que tiende a ser mejor.
- Que rinden lo mismo.
- Nada sobre Walker2d hasta el 27 de diciembre.

## Ojo
- El AOS con estado gasta corridas antes: {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en Hopper. El AOS sin estado, ninguna.
- En Hopper el AOS con estado corrió en un servidor y el AOS sin estado en otro. Donde se repitió lo mismo en los dos, uno da {{lim.maquina.hopper|vic}} veces lo que da el otro.
- Hay una diferencia de trato: el AOS con estado sortea sólo entre los operadores que se pueden aplicar, y el AOS sin estado, entre todos. Corregirlo no lo hizo rendir más.
