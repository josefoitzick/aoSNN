---
id: preg_por_que_ap
tipo: pregunta
orden: 12
titulo: ¿Por qué AP y no otro AOS sin estado?
corto: Por qué AP
respuesta: Porque desde cinco mezclas al azar llegó a mezclas parecidas. Con ellas termina, en el doble péndulo, entre {{def.idp.azar.ap.min|v}} y {{def.idp.azar.ap.max}}. MW, el que se usó hasta noviembre, termina entre {{def.idp.azar.mw.min|v}} y {{def.idp.azar.mw.max}}: multiplica la mezcla de partida, y si era mala le cuesta alejarse.
estado: listo
figura: por_que_ap
seccion: 11, 14, 26
etiquetas: AP, MW, 37 variantes, elección
relacionados: por_que_ap, busqueda37, ap, familias
a_mano: 37, 10
---
## Si preguntan más
- En los tres robots, el peor caso de AP desde esas cinco mezclas da {{ancla.lim.ap.peor}} de lo que da la de Optuna. El de MW, {{ancla.lim.mw.peor}}.
- Se probaron 37 variantes de nueve métodos, partiendo de repartir parejo. AP quedó entre las tres primeras con los dos repartos de recursos, y ninguna le saca una diferencia segura.
- AP no es nuestro: es de {{ref.thierens2005}}, y {{ref.kohl2009}} ya lo había usado en NEAT. Aquí se le cambió el premio: los hijos de una generación se ordenan por cuánto mejoraron a su padre, y el premio es el lugar que le toca a cada uno. También se ajustaron sus parámetros.

## No se puede escribir
- Que AP es el mejor AOS sin estado que existe. Se probaron nueve métodos, con 10 semillas por variante.
- Que se eligió antes de mirar. El cambio de MW a AP se decidió viendo los datos de MW, y por eso se corrió de nuevo toda esa parte con AP.
- Que rinde más que repartir parejo en general. Eso pasa sólo en el doble péndulo.

## Ojo
- En el informe hay que citar también los otros ocho métodos. Sus artículos están en la figura «Las 37 variantes» y en la lista de referencias.
