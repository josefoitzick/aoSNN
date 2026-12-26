---
id: ap_peores10
tipo: figura
orden: 40
titulo: ¿Saca AP a la corrida de una mezcla mala?
corto: AP en las 10 peores mezclas
respuesta: Sí, en los tres robots: de {{p10.idp.mala}} a {{p10.idp.ap}}, de {{p10.hopper.mala}} a {{p10.hopper.ap}} y de {{p10.walker.mala}} a {{p10.walker.ap}}. Pero sólo en el doble péndulo rinde más que repartir parejo.
estado: listo
figura: ap_peores10
tabla: ap_peores10
corridas: 5 por punto (10 mezclas por robot); 50 en la mezcla uniforme y 40 en la de Optuna; 20 redes × 7500 generaciones
seccion: 35, 35.2, 35.3, 62.7
datos: results/peores10_mullo.csv, evoviz/tesis/datos/curvas_p10.csv
etiquetas: AP, mezcla mala, uniforme, Optuna, cota, 10 peores
relacionados: peores10, diez_peores, tabla_casos, ap_coincidencia, curvas_p10, donde_sirve, preg_pendulo
a_mano: 10, 5, 20, 7500, 95
---
## Pie
Cada fila es una de las 10 peores mezclas de ese robot. El punto gris es lo que rinde si se deja fija, la cota de abajo; el naranjo, lo que rinde el AOS sin estado (AP) cuando parte de ella. Cada punto es el promedio de 5 corridas. Abajo, el promedio de las 10 mezclas. La raya gris es la mezcla uniforme y la azul cortada, la de Optuna, la cota de arriba. En Walker2d son la misma.

## Qué muestra
Se sortearon cien mezclas, las mismas para los tres robots, y en cada uno se tomaron las 10 peores. La pregunta es qué pasa si a uno le toca partir de una de ellas y deja que AP la cambie.

AP mejora {{ap10.idp.mejoran}} mezclas en el doble péndulo, {{ap10.hopper.mejoran}} en Hopper y {{ap10.walker.mejoran}} en Walker2d. En el doble péndulo todas terminan entre {{ap10.idp.ap_desde}} y {{ap10.idp.ap_hasta}}, alrededor de Optuna, y sin corridas previas para afinar la mezcla.

Contra repartir parejo el resultado es otro. En el doble péndulo AP da {{ap10.idp.ap_uniforme}} más. En Hopper y en Walker2d da algo menos, {{ap10.hopper.ap_uniforme}} y {{ap10.walker.ap_uniforme}}, y esas dos diferencias todavía pueden ser azar. Ahí repartir parejo ya está a la altura de Optuna: casi no queda espacio para ganar.

## Cómo se hizo
Cada mezcla se corrió con 5 semillas nuevas, distintas de las que sirvieron para elegirla. AP parte de ella y la cambia desde la primera generación. Todos los métodos de la figura corrieron en la misma máquina, con 20 redes y 7500 generaciones.

Las diferencias se calculan mezcla por mezcla, con la distribución t (10 mezclas, 95 %). Una corrida fracasa si no llega a la mitad de lo que da la mezcla de Optuna en ese robot.

## Se puede escribir
- Partiendo de las 10 peores mezclas, el AOS sin estado (AP) supera a la mezcla mala en los tres robots: {{ap10.idp.ap_mala}} {{ap10.idp.ap_mala|ic}} más en el doble péndulo, {{ap10.hopper.ap_mala}} {{ap10.hopper.ap_mala|ic}} en Hopper y {{ap10.walker.ap_mala}} {{ap10.walker.ap_mala|ic}} en Walker2d.
- En el peor de los tres robots AP da {{sirve.peor.ap}} {{sirve.peor.ap|ic}} de lo que da la mezcla de Optuna; repartir parejo, {{sirve.peor.uniforme}} {{sirve.peor.uniforme|ic}}.
- Con AP fracasan {{p10.idp.ap.fracasos}}, {{p10.hopper.ap.fracasos}} y {{p10.walker.ap.fracasos}} corridas en el doble péndulo, Hopper y Walker2d. Con la mezcla mala, {{p10.idp.mala.fracasos}}, {{p10.hopper.mala.fracasos}} y {{p10.walker.mala.fracasos}}.
- AP no pide corridas previas en un robot nuevo. Optuna gastó {{gasto.optuna}} por robot.

## No se puede escribir
- Que AP rinde más que repartir parejo, sin decir en qué robot. Contra la uniforme da {{ap10.idp.ap_uniforme}} {{ap10.idp.ap_uniforme|ic}}, {{ap10.hopper.ap_uniforme}} {{ap10.hopper.ap_uniforme|ic}} y {{ap10.walker.ap_uniforme}} {{ap10.walker.ap_uniforme|ic}}.
- Que en Hopper y en Walker2d rinde menos que repartir parejo. Su promedio es menor, pero el intervalo incluye el cero.
- Que arregla una red dañada. Está puesto desde la primera generación: se mide si protege de partir mal.

## Ojo
- Que ayude en el doble péndulo y no en los otros dos parece una coincidencia (figura: La coincidencia del doble péndulo).
- La figura mira el final. Durante la corrida, en Hopper, AP va detrás de repartir parejo: {{curva.hopper.ap|v}} contra {{curva.hopper.uniforme}} en promedio, {{curva.hopper.ap_uniforme}} {{curva.hopper.ap_uniforme|ic}}. Se vio mirando las curvas, sin regla previa (figura: Curvas de aprendizaje).
- Las 10 mezclas se eligieron por malas, para que el efecto se viera. Lo que pasa desde una mezcla cualquiera está en la tabla de AP contra la mezcla fija.
- En Walker2d la mezcla mala no es tan mala: da {{p10.walker.mala}} y fracasan {{p10.walker.mala.fracasos}}. Hay menos que ganar que en los otros dos.
- La versión de AP se eligió una sola vez, entre {{b37.variantes}} variantes probadas en estos mismos tres robots, con otras semillas.
- AP protege de una mala mezcla, no de cualquier mala configuración. En el doble péndulo, sin los operadores que borran, fracasan {{opf.borran.ap.fracasan}} medias corridas.
- Ante la comisión conviene mostrar las dos comparaciones juntas. Contra la mezcla mala gana en los tres; contra repartir parejo, en uno.
