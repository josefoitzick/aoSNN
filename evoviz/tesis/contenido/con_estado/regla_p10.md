---
id: regla_p10
tipo: tabla
orden: 55
titulo: ¿Recupera el AOS con estado las 10 peores mezclas?
corto: Lo que dice la regla
respuesta: En los dos robots leídos, sí: rinde {{regla.idp.mala|v}} y {{regla.hopper.mala|v}} veces lo que la mezcla mala. Que rinda más que el AOS sin estado (AP) todavía no se puede decir en ninguno. Falta Walker2d.
estado: en_curso
llega: 27 de diciembre (Walker2d)
tabla: regla_p10
corridas: 50 por método y robot (10 mezclas × 5 semillas); 20 redes × 7500 generaciones
seccion: 56, 58, 58.1, 58.3, 58.5
datos: results/peores10_mullo.csv, results/peores10_xi_hopper.csv
etiquetas: regla escrita antes, Q-learning, AP, uniforme, confianza, 10 peores
relacionados: peores10, peores10_detalle, confirmacion, estadistica, objetivos
a_mano: 1, 5, 10, 50, 95, 97.5, 99, 100
---
## Pie
Lo que pedía la regla, escrita antes de mirar, y lo que salió. Cada fila es una pregunta sobre el AOS con estado (Q-learning tabular) cuando parte de las 10 peores mezclas. Primero va la diferencia, en segundos en pie o en metros. Entre paréntesis, cuántas veces rinde lo del otro, con su intervalo. «No se puede decir» es que el intervalo incluye el 1. Cada método tiene 50 corridas por robot.

## Qué muestra
Antes de leer la prueba se escribió qué había que ver para decir que el AOS con estado lo logró:
- rendir más que la mezcla mala en los tres robots;
- rendir más que el AOS sin estado (AP) en Hopper o en Walker2d;
- no quedar claramente abajo de AP ni de repartir parejo en ninguno.

Lo primero y lo tercero se cumplen en los dos robots leídos. Lo segundo todavía no: en Hopper queda {{p10d.hopper.rlqn_ap}} arriba de AP, pero con la confianza que pide la regla eso todavía puede ser azar.

Contra repartir parejo rinde más en el doble péndulo. En Hopper no se puede decir cuál de los dos rinde más.

## Cómo se hizo
Se compara mezcla por mezcla. El promedio de las 5 corridas de un método se divide por el del otro, y salen 10 razones. Se informa su promedio geométrico, que no calza justo con dividir los dos niveles de la figura. El intervalo es el de la t de Student, sobre los logaritmos.

Un intervalo de 95 % falla 5 de cada 100 veces, y aquí se hacen varias comparaciones. Por eso se piden 97.5 % contra la mezcla mala y contra AP, y 99 % para decir que supera a repartir parejo.

## Se puede escribir
- Puesto desde el comienzo, el AOS con estado (Q-learning tabular) protege de una mala mezcla en el doble péndulo y en Hopper. Rinde {{regla.idp.mala|v}} veces {{regla.idp.mala|ic}} y {{regla.hopper.mala|v}} veces {{regla.hopper.mala|ic}} lo que la mezcla mala, con 97.5 % de confianza.
- En el doble péndulo rinde más que repartir parejo: {{regla.idp.uniforme|v}} veces {{regla.idp.uniforme|ic}}, con 99 %.
- En ninguno de esos dos robots queda claramente abajo del AOS sin estado (AP) ni de repartir parejo.

## No se puede escribir
- Que lo logró. Faltan Walker2d y la repetición con semillas nuevas, y en ningún robot supera todavía a AP con la confianza que se pidió.
- Que rinde lo mismo que AP. Se informa la diferencia: {{p10d.idp.rlqn_ap}} {{p10d.idp.rlqn_ap|ic}} en el doble péndulo y {{p10d.hopper.rlqn_ap}} {{p10d.hopper.rlqn_ap|ic}} en Hopper.

## Ojo
- Se dice «protege» y no «rescata». El método está puesto desde la primera generación, así que no arregla una red dañada.
- Es la primera mirada. La que decide es la repetición, con 10 semillas nuevas por mezcla.
- En el doble péndulo AP ya rinde lo que Optuna. Por eso la regla no pide superarlo ahí.
