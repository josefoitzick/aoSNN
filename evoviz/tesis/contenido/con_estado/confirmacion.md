---
id: confirmacion
tipo: figura
orden: 80
titulo: ¿Se repite con semillas nuevas?
corto: La confirmación
respuesta: Se sabrá cerca del 3 de enero, con {{conf.semillas}} nuevas por mezcla. Si el AOS con estado rinde de verdad {{conf.hopper.supuesta}} más que el AOS sin estado (AP) en Hopper y {{conf.walker.supuesta}} más en Walker2d, se vería {{conf.regla.se_ve.10|v}} de cada 100 veces. Si no hay ventaja, la regla diría que sí {{conf.regla.nada|v}} de cada 100.
estado: en_curso
llega: Cerca del 3 de enero
figura: confirmacion
tabla: confirmacion
corridas: 100 por método y robot (10 mezclas × 10 semillas nuevas), 900 en total; 20 redes × 7500 generaciones
seccion: 58, 62.4, 62.6, 62.7, 62.8
datos: evoviz/tesis/datos/q_alcance.csv
etiquetas: confirmación, semillas nuevas, regla escrita antes, Q-learning, AP
relacionados: peores10, regla_p10, curvas_p10, estadistica, antes_q, preg_con_sin, preg_versiones
a_mano: 3, 10, 80, 100, 97.5, 6, 15, 20, 5, 25, 26
---
## Pie
Qué se repite y qué se alcanza a ver. A la izquierda, cada punto es una corrida: las cinco semillas por mezcla que ya se leyeron y las diez nuevas. A la derecha, una simulación con las corridas que ya existen. Si el AOS con estado rindiera de verdad más que el AOS sin estado (AP), dice en cuántas de cada 100 repeticiones se vería, según el tamaño de esa ventaja. El punto marca la que se vería en 80 de cada 100.

## Qué muestra
En la primera prueba el AOS con estado rindió más que el AOS sin estado (AP) en Walker2d. Ahí no se demostró que rinda más que repartir parejo. En los otros dos robots no se puede decir que rinda más que AP. Pero se probaron muchas versiones del AOS con estado, y mientras más se prueban, más fácil es que una quede arriba por suerte. Por eso se repite con semillas que nadie ha visto y se lee una sola vez.

Con diez semillas por mezcla se ve bien una ventaja grande. En un robot solo, una de 20 % saldría en {{conf.idp.veinte}} repeticiones en el doble péndulo, {{conf.hopper.veinte}} en Hopper y {{conf.walker.veinte}} en Walker2d. Una de 5 % pasaría de largo la mayoría de las veces: saldría en {{conf.idp.cinco|v}}, {{conf.hopper.cinco|v}} y {{conf.walker.cinco|v}}.

## Cómo se hizo
Se corren las 10 peores mezclas de cada robot con las semillas 6 a 15 de cada una, en corridas enteras. Van tres métodos: el AOS con estado, el AOS sin estado (AP) y repartir parejo. Son {{conf.total}}. Las de los dos últimos ya están en la cola. La mezcla mala entra con las cinco semillas que ya tiene.

La versión del AOS con estado que se confirma se elige aparte, en otras 15 mezclas malas a media corrida. Nunca mirando estas 10.

Para darlo por logrado tiene que cumplir todo esto:
- rendir más que la mezcla mala en los tres robots;
- rendir más que AP en Hopper, en Walker2d o en los dos juntos;
- no quedar claramente bajo AP ni bajo repartir parejo en ninguno.

Las dos primeras piden un intervalo de 97.5 %.

Hay una segunda medida: cuánto rinde cada método durante la corrida, y no sólo al final. Se lee después del examen final y no cuenta para darlo por logrado. Sirve para decir si con el AOS con estado el robot sube antes, como se vio en Hopper y en Walker2d.

## Se puede escribir
- La regla, las semillas y las frases de cierre quedaron escritas antes de correr.
- Si se logra: «un solo método que protege en los tres robots y en X rinde más que el AOS sin estado». Si en X no supera a repartir parejo, se agrega: «ahí repartir parejo hace lo mismo».
- Si gana sólo en la cuenta de los dos juntos: «en Hopper y Walker2d juntos el AOS con estado rinde más que el AOS sin estado (AP); no se puede decir en cuál de los dos». La comparación con repartir parejo también se escribe entonces con los dos juntos.
- Si no se logra: «con N versiones de tres algoritmos clásicos y M medias corridas previas por robot, el AOS con estado no superó al AOS sin estado en Hopper ni en Walker2d; si hay ventaja, es menor que b %». El b sale del intervalo.

## No se puede escribir
- Antes de leerla, que el AOS con estado supera al AOS sin estado, como resultado final. Lo de Walker2d se cuenta como algo visto una vez.
- Si no sale, que los dos rinden igual. Se informa la diferencia con su intervalo.
- Que protege en los tres robots, como algo ya confirmado. En la primera prueba lo hizo en los tres, una vez en cada uno.

## Ojo
- Esas {{conf.regla.se_ve.10|v}} veces cuentan las tres formas de ganar: en Hopper, en Walker2d o en los dos juntos. En Hopper solo, la misma ventaja se vería en {{conf.hopper.se_ve.10}}, y en Walker2d solo, en {{conf.walker.se_ve.10}}.
- Esa cuenta se agregó a la regla el 25 de diciembre y la segunda medida, el 26, antes de que empezaran estas corridas.
- En el doble péndulo AP ya rinde lo que Optuna. Ahí sólo se le pide no quedar abajo.
- Son 10 mezclas elegidas por malas. Lo que salga vale para una mala partida y no para cualquier mezcla.
