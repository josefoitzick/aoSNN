---
id: regla_p10
tipo: tabla
orden: 55
titulo: ¿Recupera el AOS con estado las 10 peores mezclas?
corto: Lo que dice la regla
respuesta: En los tres robots, sí: rinde {{regla.idp.mala|v}}, {{regla.hopper.mala|v}} y {{regla.walker.mala|v}} veces lo que la mezcla mala. En Walker2d, en esta primera prueba, también rinde más que el AOS sin estado (AP). Ahí no se demostró que rinda más que repartir parejo. Que rinda más que AP no se puede decir en los otros dos.
estado: listo
tabla: regla_p10
corridas: 50 por método y robot (10 mezclas × 5 semillas); 20 redes × 7500 generaciones
seccion: 56, 58, 58.1, 58.3, 58.5, 58.7
datos: results/peores10_mullo.csv, results/peores10_xi_hopper.csv, results/peores10_xi_walker.csv
etiquetas: regla escrita antes, Q-learning, AP, uniforme, confianza, 10 peores
relacionados: peores10, peores10_detalle, confirmacion, estadistica, objetivos
a_mano: 1, 5, 10, 50, 95, 97.5, 99, 100
---
## Pie
Lo que pedía la regla, escrita antes de mirar, y lo que salió. Cada fila es una pregunta sobre el AOS con estado (Q-learning tabular) cuando parte de las 10 peores mezclas. Primero va la diferencia, en segundos en pie o en metros. Entre paréntesis, cuántas veces rinde lo del otro, con su intervalo. «No se puede decir» es que el intervalo incluye el 1 y el de 95 % no cabe en ±10 %. «Queda arriba, pero no con la seguridad que pedimos» es que sólo el de 95 % queda entero sobre 1. Cada método tiene 50 corridas por robot.

## Qué muestra
Antes de leer la prueba se escribió qué había que ver para decir que el AOS con estado lo logró:
- rendir más que la mezcla mala en los tres robots;
- rendir más que el AOS sin estado (AP) en Hopper o en Walker2d;
- no quedar claramente abajo de AP ni de repartir parejo en ninguno.

Lo primero y lo tercero se cumplen en los tres robots. Lo segundo se ve en Walker2d, donde queda {{p10d.walker.rlqn_ap}} arriba de AP. En Hopper queda {{p10d.hopper.rlqn_ap}} arriba, pero con la confianza que pide la regla eso todavía puede ser azar.

Contra repartir parejo rinde más en el doble péndulo. En Hopper no se puede decir cuál de los dos rinde más, y en Walker2d no se demostró que rinda más.

## Cómo se hizo
Se compara mezcla por mezcla. El promedio de las 5 corridas de un método se divide por el del otro, y salen 10 razones. Se informa su promedio geométrico, que no calza justo con dividir los dos niveles de la figura. El intervalo es el de la t de Student, sobre los logaritmos.

Un intervalo de 95 % falla 5 de cada 100 veces, y aquí se hacen varias comparaciones. Por eso se piden 97.5 % contra la mezcla mala y contra AP, y 99 % para decir que supera a repartir parejo.

## Se puede escribir
- En la primera prueba, puesto desde el comienzo, el AOS con estado (Q-learning tabular) protege de una mala mezcla en los tres robots. Rinde {{regla.idp.mala|v}} veces {{regla.idp.mala|ic}}, {{regla.hopper.mala|v}} veces {{regla.hopper.mala|ic}} y {{regla.walker.mala|v}} veces {{regla.walker.mala|ic}} lo que la mezcla mala, con 97.5 % de confianza.
- Como primera lectura: es un solo método que protege de 10 de las peores mezclas en los tres robots, y en ninguno queda claramente abajo del AOS sin estado (AP) ni de repartir parejo. Las reglas son las mismas; la tabla se aprende en cada robot.
- En el doble péndulo rinde más que repartir parejo: {{regla.idp.uniforme|v}} veces {{regla.idp.uniforme|ic}}, con 99 %.
- En Walker2d, en la primera prueba, el AOS con estado rinde más que el AOS sin estado (AP): {{regla.walker.ap|v}} veces {{regla.walker.ap|ic}}, con 97.5 %. Ahí no se demostró que rinda más que repartir parejo: {{regla.walker.uniforme|v}} veces {{regla.walker.uniforme|ic}}, con 99 %.

## No se puede escribir
- Que lo logró. Falta la repetición con semillas nuevas, y lo de Walker2d frente a AP se vio una sola vez.
- Que en el doble péndulo o en Hopper rinde lo mismo que AP. Se informa la diferencia: {{p10d.idp.rlqn_ap}} {{p10d.idp.rlqn_ap|ic}} en el doble péndulo y {{p10d.hopper.rlqn_ap}} {{p10d.hopper.rlqn_ap|ic}} en Hopper.

## Ojo
- Se dice «protege» y no «rescata». El método está puesto desde la primera generación, así que no arregla una red dañada.
- Es la primera mirada. La que decide es la repetición, con 10 semillas nuevas por mezcla.
- Hay una diferencia de trato con el AOS sin estado (AP). El AOS con estado sortea sólo entre los operadores que ese hijo puede recibir, y AP, entre todos. Por eso, partiendo de la mezcla uniforme, en Walker2d {{op.walker.ap.ninguno|v}} de cada 100 hijos de AP nacen sin ningún cambio. Se probó corregirlo y no rindió más: {{def.h5.walker|vic}} veces lo de antes.
- En el doble péndulo AP ya rinde lo que Optuna. Por eso la regla no pide superarlo ahí.
