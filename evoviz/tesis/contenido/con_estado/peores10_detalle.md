---
id: peores10_detalle
tipo: figura
orden: 50
titulo: ¿Mejoran todas las mezclas malas o sólo el promedio?
corto: Las 10 peores, una por una
respuesta: Todas, en los dos robots leídos. Con el AOS con estado las 10 terminan entre {{p10d.idp.rlqn.desde|v}} y {{p10d.idp.rlqn.hasta}} en el doble péndulo y entre {{p10d.hopper.rlqn.desde|v}} y {{p10d.hopper.rlqn.hasta}} en Hopper, y no fracasa ninguna de sus 50 corridas por robot.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: peores10_detalle
tabla: peores10_detalle
corridas: 5 por punto (10 mezclas por robot), 50 por método; 40 en la línea de Optuna; 20 redes × 7500 generaciones
seccion: 35, 35.2, 35.3, 58.3, 58.5
datos: results/peores10_mullo.csv, results/peores10_xi_hopper.csv
etiquetas: Q-learning, AP, mezcla mala, uniforme, fracasar, 10 peores
relacionados: peores10, regla_p10, ap_peores10, diez_peores, confirmacion, preg_con_sin
a_mano: 10, 5, 50, 100, 97.5
---
## Pie
Cada fila es una de las 10 peores mezclas de ese robot, con la peor arriba. El punto gris es lo que rinde si se deja fija; el naranjo, si el AOS sin estado (AP) la cambia; el verde, si la cambia el AOS con estado (Q-learning tabular). Cada punto es el promedio de 5 corridas enteras. La línea cortada es la mezcla de Optuna, que en Walker2d es la uniforme. Abajo, cuántas de las 50 corridas de cada método fracasan, o sea, no llegan a la mitad de lo que da Optuna. En Walker2d falta el AOS con estado.

## Qué muestra
Las 10 mezclas suben, en los dos robots. En el doble péndulo la mezcla mala deja al robot en pie entre {{p10d.idp.mala.desde|v}} y {{p10d.idp.mala.hasta}}; con el AOS con estado, entre {{p10d.idp.rlqn.desde|v}} y {{p10d.idp.rlqn.hasta}}. En Hopper van de {{p10d.hopper.mala.desde|v}} a {{p10d.hopper.mala.hasta}} con la mezcla mala, y de {{p10d.hopper.rlqn.desde|v}} a {{p10d.hopper.rlqn.hasta}} con el AOS con estado.

Casi no importa de cuál se parta: las 10 terminan cerca unas de otras. Es lo que se espera, porque el método suelta la mezcla mala en la primera decisión.

El AOS sin estado (AP) también sube las 10 en esos dos robots. Entre los dos no hay un patrón claro: el AOS con estado queda más arriba en {{p10d.idp.rlqn.sobre_ap}} mezclas en el doble péndulo y en {{p10d.hopper.rlqn.sobre_ap}} en Hopper, y eso puede salir por azar.

## Cómo se hizo
Las 10 mezclas se eligieron a media corrida entre cien sorteadas. Después cada una se corrió entera con 5 semillas nuevas, las mismas para todos los métodos.

El nivel es el promedio de 100 episodios nuevos de la mejor red de cada corrida. La mezcla uniforme no parte de la mezcla mala: son otras 50 corridas y está de referencia.

## Se puede escribir
- Partiendo de las 10 peores mezclas, el AOS con estado mejora {{p10d.idp.rlqn.suben}} en el doble péndulo y {{p10d.hopper.rlqn.suben}} en Hopper.
- Con la mezcla mala fracasan {{p10.idp.mala.fracasos}} corridas en el doble péndulo y {{p10.hopper.mala.fracasos}} en Hopper. Con el AOS con estado, ninguna.
- El AOS con estado da {{p10d.idp.rlqn_mala}} más que la mezcla mala en el doble péndulo {{p10d.idp.rlqn_mala|ic}} y {{p10d.hopper.rlqn_mala}} más en Hopper {{p10d.hopper.rlqn_mala|ic}}.
- Contra repartir parejo da {{p10d.idp.rlqn_uniforme}} más en el doble péndulo {{p10d.idp.rlqn_uniforme|ic}}. En Hopper no se puede decir que rinda más ni menos: {{p10d.hopper.rlqn_uniforme}} {{p10d.hopper.rlqn_uniforme|ic}}.

## No se puede escribir
- Que rinde más que el AOS sin estado (AP). La diferencia es de {{p10d.idp.rlqn_ap}} {{p10d.idp.rlqn_ap|ic}} en el doble péndulo y de {{p10d.hopper.rlqn_ap}} {{p10d.hopper.rlqn_ap|ic}} en Hopper. Con el 97.5 % que pide la regla, los dos intervalos incluyen el cero.
- Que fracasa menos que AP. Ninguna corrida contra {{p10.idp.ap.fracasos|v}} y {{p10.hopper.ap.fracasos|v}} de 50 también puede ser azar.
- Que rescata una red dañada. Está puesto desde el comienzo: mide si protege de partir mal.

## Ojo
- Son números de la primera prueba. Se repite con 10 semillas nuevas por mezcla, y hasta entonces no se afirma nada a favor del AOS con estado frente al AOS sin estado.
- El AOS con estado gastó antes {{gasto.idp.rlqn}} del mismo robot en el doble péndulo y {{gasto.hopper.rlqn|v}} en Hopper. El AOS sin estado, ninguna.
- En Hopper el AOS con estado corrió en un servidor (xi) y los demás métodos en otro (mullo). Hay que decirlo. Donde se repitió lo mismo en las dos máquinas, xi da {{lim.maquina.hopper|v}} veces lo que da mullo {{lim.maquina.hopper|ic}}.
- Las mezclas se eligieron por malas, para que el efecto se viera. Puede haber otras igual de malas que no se corrieron.
