---
id: peores10
tipo: figura
orden: 40
titulo: ¿Qué método recupera las 10 peores mezclas?
corto: Las 10 peores mezclas
respuesta: El AOS con estado (Q-learning tabular) sube de {{p10.idp.mala}} a {{p10.idp.rlqn}} en el doble péndulo y de {{p10.hopper.mala}} a {{p10.hopper.rlqn}} en Hopper. El AOS sin estado (AP) también sale de la mala mezcla, en los tres robots.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: peores10
tabla: peores10
grafico:
corridas: 50 por barra (10 mezclas × 5 semillas) y 40 en las dos líneas de referencia; 20 redes × 7500 generaciones
seccion: 35.2, 35.3, 58.3, 58.5
datos: results/peores10_mullo.csv, results/peores10_xi_hopper.csv
etiquetas: Q-learning, AP, Optuna, mezcla mala, cota
relacionados: diez_peores, peores10_detalle, regla_p10, curvas_p10, ap_peores10, costo
ver:
a_mano: 3, 10, 95, 97.5, 99, 50, 100, 5, 20, 7500, 40, 27
---
## Pie
Nivel al final de la corrida cuando se parte de las 10 peores mezclas de operadores. Cada barra es el promedio de 50 corridas (40 en NEAT con las tasas estándar y en Optuna) y la raya fina, su intervalo de 95 %. La cota inferior es seguir con la mezcla mala y la superior, la mezcla afinada con Optuna; las rayas cortadas las llevan hasta el AOS sin estado y el AOS con estado. En Walker2d la mezcla de Optuna es la uniforme y faltan dos métodos.

## Qué muestra
Se sortearon cien mezclas de operadores y se eligieron las 10 peores de cada robot. La mezcla mala, el AOS sin estado y el AOS con estado parten de esas 10. Las otras tres no parten de ninguna y sirven de referencia: la uniforme, que usa los once operadores por igual; las tasas estándar de NEAT, y la mezcla afinada con Optuna.

Seguir con la mezcla mala deja al doble péndulo en pie {{p10.idp.mala}} y a Hopper caminando {{p10.hopper.mala}}. El AOS con estado llega a {{p10.idp.rlqn}} y a {{p10.hopper.rlqn}}; la mezcla afinada con Optuna, a {{p10.idp.optuna}} y a {{p10.hopper.optuna}}. En esos dos robots no fracasa ninguna de sus corridas, o sea, ninguna queda bajo la mitad de lo que da Optuna.

El AOS sin estado también sale de la mezcla mala en los tres robots: {{p10.idp.ap}}, {{p10.hopper.ap}} y {{p10.walker.ap}}. En Hopper y en Walker2d queda un poco más abajo que la mezcla de Optuna.

## Cómo se hizo
Cada una de las 10 mezclas se corrió con 5 semillas nuevas, distintas de las que sirvieron para elegirlas. Todos los métodos usan los mismos recursos: 20 redes durante 7500 generaciones.

El nivel es el promedio de 100 episodios nuevos de la mejor red de cada corrida. El intervalo sortea mezclas y, dentro de cada mezcla, semillas.

## Se puede escribir
- Partiendo de las 10 peores mezclas, el AOS con estado llega a {{p10.idp.rlqn}} {{p10.idp.rlqn|ic}} en el doble péndulo y a {{p10.hopper.rlqn}} {{p10.hopper.rlqn|ic}} en Hopper; la mezcla mala, a {{p10.idp.mala}} y a {{p10.hopper.mala}}.
- En esos dos robots no fracasa ninguna de las corridas del AOS con estado: {{p10.idp.rlqn.fracasos}} y {{p10.hopper.rlqn.fracasos}}. Con la mezcla mala fracasan {{p10.idp.mala.fracasos}} y {{p10.hopper.mala.fracasos}}.
- Entre el AOS con estado y el AOS sin estado todavía no se puede decir cuál rinde más. El primero da {{p10.idp.rlqn_ap}} {{p10.idp.rlqn_ap.regla|ic}} lo del segundo en el doble péndulo y {{p10.hopper.rlqn_ap}} {{p10.hopper.rlqn_ap.regla|ic}} en Hopper. El intervalo es de 97.5 %, porque se hacen varias comparaciones.
- El AOS sin estado supera a la mezcla mala en los tres robots: {{p10.idp.ap}}, {{p10.hopper.ap}} y {{p10.walker.ap}} contra {{p10.idp.mala}}, {{p10.hopper.mala}} y {{p10.walker.mala}}.

## No se puede escribir
- Que el AOS con estado termina más arriba que el AOS sin estado. En Hopper queda un poco arriba, pero todavía puede ser azar. Se repite con semillas nuevas, cerca del 3 de enero.
- Que en Hopper supera a la mezcla uniforme, {{regla.hopper.uniforme}} {{regla.hopper.uniforme|ic}} con el 99 % que pide la regla, o a la de Optuna.
- Que gana por mirar la red. En el doble péndulo su tabla pide el mismo operador en todas las casillas, así que ahí equivale a una mezcla fija bien elegida.
- Nada sobre Walker2d con el AOS con estado hasta el 27 de diciembre.

## Ojo
- La tabla del AOS con estado se aprende antes, en el mismo robot. Gasta {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en Hopper; Optuna, {{gasto.optuna|v}}; el AOS sin estado, ninguna.
- En Hopper sus corridas se hicieron en xi y las de sus rivales en mullo. Hay que decirlo. Donde se repitió lo mismo en las dos máquinas, xi da {{lim.maquina.hopper|v}} veces lo que da mullo {{lim.maquina.hopper|ic}}.
- La cota superior es la mejor mezcla fija que encontró Optuna, no un límite. Una barra puede pasarla, como en el doble péndulo.
- Los métodos están puestos desde el comienzo. Esto mide si protegen de partir mal, no si arreglan una red que ya se dañó.
