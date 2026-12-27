---
id: preg_lejos
tipo: pregunta
orden: 21
titulo: ¿Por qué queda tan lejos de lo publicado?
corto: La distancia a lo publicado
respuesta: En Hopper y en Walker2d, poca de esa distancia parece estar en los operadores: se estima que elegir siempre el mejor sumaría de {{def.operador.desde|v}} a {{def.operador.hasta}}. Lo publicado con estrategias evolutivas llega a {{def.pub.hopper.max}} en Hopper y a {{def.pub.walker.es}} en Walker2d. Con 20 redes, lo mejor de la comparación principal es {{p10.hopper.optuna}} y {{p10.walker.rlqn}}.
estado: listo
figura: cota
seccion: 17, 26, 27, 35.3
etiquetas: cota, publicado, estrategias evolutivas, límites
relacionados: cota, limites, futuro, preg_pulsos
a_mano: 20, 150, 50, 600
---
## Si preguntan más
- Los {{def.pub.walker.es}} de Walker2d son de un solo método, OpenAI-ES. Los otros tres dan de {{def.pub.walker.min|v}} a {{def.pub.walker.max}}. Los comparan {{ref.pagliuca2020}}.
- En el doble péndulo lo publicado llega al menos a {{def.pub.idp}}, de {{ref.salimans2017}}, y lo mejor de la comparación principal, a {{cota.idp.mejor.20}}.
- Con 150 redes en vez de 20 se llega algo más arriba: {{cota.idp.mejor.150}} en el doble péndulo, {{cota.hopper.mejor.150}} en Hopper y {{cota.walker.mejor.150}} en Walker2d.
- En Hopper lo que más pesa es que el robot se cae antes del final: sin caerse sumaría de {{cota.hopper.sin_caer.prudente|v}} a {{cota.hopper.sin_caer}}. En Walker2d no caerse y andar siempre rápido pesan parecido: de {{cota.walker.sin_caer.prudente|v}} a {{cota.walker.sin_caer}} lo primero y {{cota.walker.rapido}} lo segundo.
- La comparación no es pareja. Sus redes no son de pulsos, y su Walker2d es una versión anterior, con otro roce en los pies.

## No se puede escribir
- Que es por usar menos simulación. Ellos usan hasta 50 millones de pasos y aquí, hasta 600.
- Que con mejores operadores se llegaría.
- Que la culpa es de las neuronas de pulsos. No se midió.

## Ojo
- Lo que sumaría elegir siempre el mejor operador es una estimación, no un tope. La mejor de cinco mezclas sorteadas ya dio {{cota.fija.mas}} {{cota.fija.mas|ic}} más que repartir parejo en Hopper y Walker2d. Al ser la mejor de cinco, parte de eso es suerte. En Walker2d el AOS con estado también la pasó en la primera prueba: queda {{dif.walker.rlqn_uniforme|vic}} metros sobre repartir parejo, y todavía puede ser azar.
