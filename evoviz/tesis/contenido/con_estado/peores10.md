---
id: peores10
tipo: figura
orden: 40
titulo: ¿Qué método recupera las 10 peores mezclas?
corto: Las 10 peores mezclas
respuesta: El AOS con estado (Q-learning tabular) sube de {{p10.idp.mala}} a {{p10.idp.rlqn}} en el doble péndulo, de {{p10.hopper.mala}} a {{p10.hopper.rlqn}} en Hopper y de {{p10.walker.mala}} a {{p10.walker.rlqn}} en Walker2d. El AOS sin estado (AP) también sale de la mala mezcla en los tres, pero en Walker2d queda más abajo: {{p10.walker.ap}}. Ahí no se demostró que el AOS con estado rinda más que repartir parejo.
estado: en_curso
llega: 29 de diciembre (las tasas estándar en Walker2d)
figura: peores10
tabla: peores10
grafico:
corridas: 50 por barra (10 mezclas × 5 semillas) y 40 en las dos líneas de referencia; 20 redes × 7500 generaciones
seccion: 35.2, 35.3, 58.3, 58.5, 58.7
datos: results/peores10_mullo.csv, results/peores10_xi_hopper.csv, results/peores10_xi_walker.csv
etiquetas: Q-learning, AP, Optuna, mezcla mala, cota
relacionados: diez_peores, peores10_detalle, regla_p10, curvas_p10, ap_peores10, costo
ver:
a_mano: 3, 10, 95, 97.5, 99, 50, 100, 5, 20, 7500, 40, 29
---
## Pie
Nivel al final de la corrida cuando se parte de las 10 peores mezclas de operadores. Cada barra es el promedio de 50 corridas (40 en NEAT con las tasas estándar y en Optuna) y la raya fina, su intervalo de 95 %. La cota inferior es seguir con la mezcla mala y la superior, la mezcla afinada con Optuna; las rayas cortadas las llevan hasta el AOS sin estado y el AOS con estado. En Walker2d la mezcla de Optuna es la uniforme y falta NEAT con las tasas estándar.

## Qué muestra
Se sortearon cien mezclas de operadores y se eligieron las 10 peores de cada robot. La mezcla mala, el AOS sin estado y el AOS con estado parten de esas 10. Las otras tres no parten de ninguna y sirven de referencia: la uniforme, que usa los once operadores por igual; las tasas estándar de NEAT, y la mezcla afinada con Optuna.

Seguir con la mezcla mala deja al doble péndulo en pie {{p10.idp.mala}}; a Hopper, caminando {{p10.hopper.mala}}, y a Walker2d, {{p10.walker.mala}}. El AOS con estado llega a {{p10.idp.rlqn}}, {{p10.hopper.rlqn}} y {{p10.walker.rlqn}}; la mezcla afinada con Optuna, a {{p10.idp.optuna}}, {{p10.hopper.optuna}} y {{p10.walker.optuna}}. En los dos primeros no fracasa ninguna corrida del AOS con estado, o sea, ninguna queda bajo la mitad de lo que da Optuna. En Walker2d fracasan {{p10.walker.rlqn.fracasos}}; con la mezcla mala, {{p10.walker.mala.fracasos|v}}.

El AOS sin estado también sale de la mezcla mala en los tres robots: {{p10.idp.ap}}, {{p10.hopper.ap}} y {{p10.walker.ap}}. En Hopper y en Walker2d queda un poco más abajo que la mezcla de Optuna.

## Cómo se hizo
Cada una de las 10 mezclas se corrió con 5 semillas nuevas, distintas de las que sirvieron para elegirlas. Todos los métodos usan los mismos recursos: 20 redes durante 7500 generaciones.

El nivel es el promedio de 100 episodios nuevos de la mejor red de cada corrida. El intervalo sortea mezclas y, dentro de cada mezcla, semillas.

## Se puede escribir
- Partiendo de 10 de las peores mezclas, el AOS con estado llega a {{p10.idp.rlqn}} {{p10.idp.rlqn|ic}} en el doble péndulo, a {{p10.hopper.rlqn}} {{p10.hopper.rlqn|ic}} en Hopper y a {{p10.walker.rlqn}} {{p10.walker.rlqn|ic}} en Walker2d. La mezcla mala, a {{p10.idp.mala}}, {{p10.hopper.mala}} y {{p10.walker.mala}}.
- Del AOS con estado fracasan {{p10.idp.rlqn.fracasos}} corridas en el doble péndulo, {{p10.hopper.rlqn.fracasos|v}} en Hopper y {{p10.walker.rlqn.fracasos|v}} en Walker2d. De la mezcla mala, {{p10.idp.mala.fracasos|v}}, {{p10.hopper.mala.fracasos|v}} y {{p10.walker.mala.fracasos|v}}.
- En Walker2d, en la primera prueba, el AOS con estado rinde más que el AOS sin estado (AP): {{p10.walker.rlqn_ap}} {{p10.walker.rlqn_ap.regla|ic}}. Ahí no se demostró que rinda más que repartir parejo. En el doble péndulo ({{p10.idp.rlqn_ap}} {{p10.idp.rlqn_ap.regla|ic}}) y en Hopper ({{p10.hopper.rlqn_ap}} {{p10.hopper.rlqn_ap.regla|ic}}) no se puede decir cuál rinde más. El intervalo es de 97.5 %, porque se hacen varias comparaciones.
- El AOS sin estado supera a la mezcla mala en los tres robots: {{p10.idp.ap}}, {{p10.hopper.ap}} y {{p10.walker.ap}} contra {{p10.idp.mala}}, {{p10.hopper.mala}} y {{p10.walker.mala}}.

## No se puede escribir
- Que el AOS con estado rinde más que el AOS sin estado en los tres robots. Se vio en Walker2d, una sola vez. En el doble péndulo y en Hopper todavía puede ser azar. Se repite con semillas nuevas, cerca del 3 de enero.
- Que en Hopper o en Walker2d supera a la mezcla uniforme: {{regla.hopper.uniforme}} {{regla.hopper.uniforme|ic}} y {{regla.walker.uniforme}} {{regla.walker.uniforme|ic}}, con el 99 % que pide la regla. Tampoco que supera a la de Optuna, que en Walker2d es la misma uniforme.
- Que gana por mirar la red. En el doble péndulo y en Walker2d su tabla pide el mismo operador en todas las casillas, así que en los dos equivale a una mezcla fija elegida para cada robot.
- Nada sobre NEAT con las tasas estándar en Walker2d hasta el 29 de diciembre.

## Ojo
- La tabla del AOS con estado se aprende antes, en el mismo robot. Gasta {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos; Optuna, {{gasto.optuna|v}}; el AOS sin estado, ninguna.
- En Hopper y en Walker2d sus corridas se hicieron en xi y las de sus rivales en mullo. Hay que decirlo. Donde se repitió lo mismo en las dos máquinas, xi da {{lim.maquina.hopper|v}} {{lim.maquina.hopper|ic}} veces lo que da mullo en Hopper, y {{lim.maquina.walker|v}} {{lim.maquina.walker|ic}} en Walker2d.
- La cota superior es la mejor mezcla fija que encontró Optuna, no un límite. Una barra puede pasarla, como en el doble péndulo y en Walker2d.
- Los métodos están puestos desde el comienzo. Esto mide si protegen de partir mal, no si arreglan una red que ya se dañó.
