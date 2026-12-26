---
id: preg_diez_peores
tipo: pregunta
orden: 5
titulo: ¿No elegiste las 10 peores mezclas para que se notara la diferencia?
corto: Por qué las 10 peores
respuesta: Sí, y está dicho: la pregunta es cuánto protege un método cuando la mezcla es mala. Las 10 peores salieron de cien sorteadas y se corrieron de nuevo con otras semillas. En el doble péndulo caer en una mala no es raro: fracasan {{cien.idp.fracasan}} mezclas.
estado: listo
figura: cien_mezclas
seccion: 34, 34.1, 34.4, 35
etiquetas: 10 peores, cien mezclas, sesgo, elección
relacionados: cien_mezclas, diez_peores, mezclas, preg_semillas, preg_de_nuevo, diez_peores_lista
a_mano: 10, 6
---
## Si preguntan más
- Elegir las peores las hace ver peores de lo que son, porque una parte es mala suerte. Por eso ninguna corrida de la elección entra en la comparación. Al elegirlas daban {{def.idp.filtro}}, {{def.hopper.filtro}} y {{def.walker.filtro}} a media corrida. Con semillas nuevas y la corrida entera dan {{p10.idp.mala}}, {{p10.hopper.mala}} y {{p10.walker.mala}}.
- La forma de elegirlas y la regla para comparar se escribieron antes de correrlas.
- El artículo de NEAT, de {{ref.stanley2002}}, dice que aguanta cambios moderados en sus tasas. Las mezclas de este sorteo son cambios grandes, y aquí hay pocas redes y muchas generaciones.
- En Hopper y en Walker2d ninguna de las cien fracasa en promedio. Ahí las 10 peores son un caso más raro, y eso también se dice.
- Las cien promedian {{def.idp.cien.media}}, {{def.hopper.cien.media}} y {{def.walker.cien.media}} a media corrida, y las mejores llegan a {{def.idp.cien.max}}, {{def.hopper.cien.max}} y {{def.walker.cien.max}}.

## No se puede escribir
- Que los métodos mejoran cualquier mezcla. Se probó con 10 de cien.
- Que son las 10 peores con certeza. Se eligieron con 6 semillas a media corrida, y puede haber otras igual de malas.
- Que son igual de malas en los tres robots. Siguiendo con ellas fracasan {{p10.idp.mala.fracasos}} corridas en el doble péndulo, {{p10.hopper.mala.fracasos}} en Hopper y {{p10.walker.mala.fracasos}} en Walker2d.
