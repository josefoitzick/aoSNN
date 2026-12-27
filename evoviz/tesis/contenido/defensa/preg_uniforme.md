---
id: preg_uniforme
tipo: pregunta
orden: 4
titulo: ¿Por qué no repartir parejo entre los operadores y listo?
corto: Por qué no repartir parejo
respuesta: En Hopper y en Walker2d alcanza: da {{p10.hopper.uniforme}} y {{p10.walker.uniforme}}, y ningún método lo supera con seguridad. En el doble péndulo no: da {{p10.idp.uniforme}} y fracasan {{p10.idp.uniforme.fracasos}} corridas. Con el AOS sin estado (AP) son {{p10.idp.ap}} y fracasan {{p10.idp.ap.fracasos}}.
estado: listo
figura: ap_peores10
seccion: 35.2, 35.3, 60.7, 62.7
etiquetas: uniforme, repartir parejo, AP
relacionados: donde_sirve, ap_peores10, curvas_p10, redes_finales, preg_pendulo, preg_aporte
a_mano: 20, 150
---
## Si preguntan más
- Antes de correr no se sabe en cuál de los dos casos se está. Ésa es la razón para no confiarse.
- Contra repartir parejo, AP da {{def.idp.ap_uniforme}} más en el doble péndulo {{def.idp.ap_uniforme|ic}}. En Hopper la diferencia es de {{def.hopper.ap_uniforme}} {{def.hopper.ap_uniforme|ic}} y en Walker2d, de {{def.walker.ap_uniforme}} {{def.walker.ap_uniforme|ic}}: esas dos todavía pueden ser azar.
- Entre el AOS con estado y repartir parejo la diferencia es de {{p10d.hopper.rlqn_uniforme}} {{p10d.hopper.rlqn_uniforme|ic}} en Hopper y de {{p10d.walker.rlqn_uniforme}} {{p10d.walker.rlqn_uniforme|ic}} en Walker2d. Las dos pueden ser azar.
- En Hopper AP también llega más tarde: durante la corrida va en promedio en {{curva.hopper.ap}}, y repartir parejo, en {{curva.hopper.uniforme}}. Se vio al mirar las curvas, sin una regla escrita antes.
- Donde falla, la red termina estropeada: repartiendo parejo en el doble péndulo queda sana en {{def.idp.uniforme.sanas.de}} corridas, y con AP, en {{def.idp.ap.sanas.de}}.
- Con 150 redes en vez de 20, repartir parejo queda mucho más cerca en el doble péndulo: da {{def.idp.amplios.uniforme}}, y la mezcla de Optuna, {{def.idp.amplios.optuna}}.

## No se puede escribir
- Que el AOS sin estado es mejor, así, sin decir en qué robot.
- Que la mezcla uniforme protege o rescata. Es un nivel de referencia: no parte de la mezcla mala.

## Ojo
- Hay otro rival muy simple y hay que nombrarlo: no tocar la estructura de la red. En el doble péndulo da entre {{lim.quieta.desde|v}} y {{lim.quieta.hasta}} a media corrida, si la red parte con todas sus conexiones. Si parte casi sin ninguna, da {{sirve.rala.quieta}}.
