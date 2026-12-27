---
id: curvas_p10
tipo: figura
orden: 57
titulo: ¿Con qué método sube antes el robot?
corto: Curvas de aprendizaje
respuesta: En Hopper y en Walker2d, con el AOS con estado (Q-learning tabular). Durante la corrida va en promedio en {{curva.hopper.rlqn}} y {{curva.walker.rlqn}}, contra {{curva.hopper.ap}} y {{curva.walker.ap}} del AOS sin estado (AP). En Walker2d la regla estaba escrita antes de mirar; en Hopper, no. En el doble péndulo no se puede decir.
estado: listo
figura: curvas_p10
tabla: curvas_p10
grafico:
corridas: 50 por línea (10 mezclas × 5 semillas); 20 redes × 7500 generaciones
seccion: 62.7
datos: evoviz/tesis/datos/curvas_p10.csv
etiquetas: curva de aprendizaje, velocidad, Q-learning, AP
relacionados: peores10, peores10_detalle, regla_p10, q_esquema, confirmacion
ver:
a_mano: 10, 5, 20, 7500, 375, 95, 97.5, 50, 100, 75, 26
---
## Pie
Nivel de la mejor red de cada generación, en 20 episodios que no se usan para elegir, cuando se parte de las 10 peores mezclas. La uniforme no parte de ellas: está de referencia. Cada línea es el promedio de 50 corridas y junta tres mediciones seguidas; las franjas del AOS sin estado y del AOS con estado son su intervalo de 95 %. En los tres robots, el punto marca dónde el AOS con estado (Q-learning tabular) alcanza el nivel con que termina el AOS sin estado (AP).

## Qué muestra
El examen final dice hasta dónde llega cada método. Esta figura dice cuánto se demora.

En Hopper el AOS con estado va adelante desde el comienzo: {{curva.hopper.rlqn.comienzo}} en el primer cuarto de la corrida, contra {{curva.hopper.ap.comienzo}} del AOS sin estado. En el promedio de la corrida va más arriba en {{curva.hopper.rlqn_ap.mezclas}} mezclas. Cerca de la generación {{curva.hopper.rlqn.alcanza}} ya tiene el nivel con que el AOS sin estado termina. Ese punto es poco preciso: su intervalo de 95 % es {{curva.hopper.rlqn.alcanza|ic}}.

La explicación más simple es que parte sabiendo. Su tabla ya viene aprendida de otras corridas y cambia la mezcla mala en la generación 75. El AOS sin estado tiene que descubrir qué operador pedir dentro de la misma corrida.

En el doble péndulo el AOS con estado va en promedio en {{curva.idp.rlqn}} y el AOS sin estado, en {{curva.idp.ap}}. Queda arriba en {{curva.idp.rlqn_ap.mezclas}} mezclas, pero la diferencia puede ser azar.

En el doble péndulo el AOS sin estado termina en {{curva.idp.ap.final}} y la mezcla uniforme, en {{curva.idp.uniforme.final}}.

En Walker2d el AOS sin estado va siempre un poco detrás de la uniforme. En el primer cuarto de la corrida el AOS con estado da {{curva.walker.rlqn.comienzo}} y el AOS sin estado, {{curva.walker.ap.comienzo}}. En el promedio de la corrida el AOS con estado queda más arriba en {{curva.walker.rlqn_ap.mezclas}} mezclas. Cerca de la generación {{curva.walker.rlqn.alcanza}} {{curva.walker.rlqn.alcanza|ic}} ya tiene el nivel con que el AOS sin estado termina.

## Cómo se hizo
Cada 375 generaciones se toma la mejor red del momento y se prueba en 20 episodios aparte. Son 20 mediciones por corrida, y el número de cada método es su promedio.

La comparación va mezcla por mezcla, con las mismas 5 semillas del examen final.

## Se puede escribir
- En Hopper, desde las 10 peores mezclas, el AOS con estado (Q-learning tabular) rinde durante la corrida {{curva.hopper.rlqn}} en promedio y el AOS sin estado (AP), {{curva.hopper.ap}}: {{curva.hopper.rlqn_ap}} {{curva.hopper.rlqn_ap.regla|ic}}, con 97.5 % de confianza. Hay que agregar que se vio al mirar las curvas y que se va a repetir con semillas nuevas.
- En Hopper, el AOS con estado alcanza el nivel final del AOS sin estado cerca de la generación {{curva.hopper.rlqn.alcanza}} {{curva.hopper.rlqn.alcanza|ic}} de 7500.
- En Walker2d, durante la corrida el AOS con estado (Q-learning tabular) rinde más que el AOS sin estado (AP): {{curva.walker.rlqn}} contra {{curva.walker.ap}} en promedio, {{curva.walker.rlqn_ap}} {{curva.walker.rlqn_ap.regla|ic}} con 97.5 %. La regla se escribió antes de mirar. En el examen final son {{p10.walker.rlqn}} contra {{p10.walker.ap}}. Hay que agregar que su tabla costó {{gasto.walker.rlqn}} y que repartir parejo, que no pide ninguna, va en {{curva.walker.uniforme}}.
- En Hopper el AOS sin estado sube más lento que la mezcla uniforme: {{curva.hopper.ap}} contra {{curva.hopper.uniforme}} en promedio durante la corrida ({{curva.hopper.ap_uniforme}} {{curva.hopper.ap_uniforme|ic}}).
- En el doble péndulo no se puede decir que el AOS con estado rinda más durante la corrida que el AOS sin estado (AP): {{curva.idp.rlqn}} contra {{curva.idp.ap}} en promedio, {{curva.idp.rlqn_ap}} {{curva.idp.rlqn_ap.regla|ic}} con 97.5 %. La regla se escribió antes de mirar.

## No se puede escribir
- Que el AOS con estado aprende más rápido. En la prueba no aprende: consulta una tabla que ya viene hecha, y que costó {{gasto.hopper.rlqn}} del mismo robot.
- Que pasa en los tres robots. En el doble péndulo no se puede decir.
- Que le gana a la mezcla uniforme, que no necesita corridas previas: {{curva.hopper.rlqn_uniforme}} {{curva.hopper.rlqn_uniforme.regla|ic}} en Hopper y {{curva.walker.rlqn_uniforme}} {{curva.walker.rlqn_uniforme.regla|ic}} en Walker2d, con 97.5 %.
- Que llega más lejos. Eso lo dice el examen final, y ahí la diferencia con el AOS sin estado pasa la regla sólo en Walker2d, una vez.

## Ojo
- Esta medida no cuenta para decir que el AOS con estado lo logró. Eso lo decide el examen final.
- En Hopper no había una regla escrita antes de mirar. La de los otros dos robots y la de la repetición con semillas nuevas se escribieron el 26 de diciembre, antes de mirar esas curvas.
- El último punto de la curva no es el examen final. El examen es de la red elegida, que puede ser de una generación anterior, en 100 episodios. Por eso en el doble péndulo la uniforme termina la curva en {{curva.idp.uniforme.final}} y su examen da {{p10.idp.uniforme}}.
- Las curvas del AOS con estado en el doble péndulo corrieron en mullo. Las de Hopper y las de Walker2d corrieron en xi, y las de los otros métodos, en mullo.
