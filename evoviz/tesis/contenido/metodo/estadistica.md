---
id: estadistica
tipo: texto
orden: 90
titulo: ¿Cómo se decide si una diferencia es de verdad?
corto: Semillas, intervalos y reglas
respuesta: Con las mismas semillas para los métodos que se comparan, un intervalo que cuenta el azar de las mezclas y el de las semillas, y una regla escrita antes de mirar.
estado: listo
tabla: estadistica
seccion: 34, 35, 35.1, 58, 58.5, 62.4, 62.6, 62.7
datos: analysis/peores10.py, analysis/azar100_lectura.py
etiquetas: semilla, intervalo, remuestreo, regla, confirmación, razón, t de Student, pareado
relacionados: medida, optuna, peores10, confirmacion, preg_semillas, preg_diez_peores
a_mano: 1, 2, 2.26, 2.69, 3, 3.25, 5, 6, 7, 9, 10, 20, 22, 24, 29, 40, 95, 97.5, 99, 100
---
## Pie
Cómo se compara un método con otro, paso a paso. En la tabla, con qué semillas se hizo cada cosa: las que sirvieron para elegir no se usan para medir.

## Qué muestra
Dos corridas iguales en todo dan resultados distintos si cambia la semilla, que es el número del que sale todo el azar. Por eso un método se corre muchas veces y se informa con un intervalo.

Cuatro reglas ordenan la tesis:

- Los métodos se comparan con las mismas semillas y en el mismo servidor. Con la misma semilla parten de las mismas redes y enfrentan los mismos episodios.
- Lo que se cuenta son mezclas, no corridas. Un método que gana en una sola mezcla mala no gana.
- La regla que dice cuándo un método supera a otro se escribe antes de ver los resultados.
- Lo que se elige con unas semillas se mide con otras.

## Cómo se hizo
El nivel de un método en las 10 peores mezclas lleva un intervalo de 95 %. Se calcula volviendo a sortear mezclas y, dentro de cada mezcla, sus corridas. Si se sortearan sólo las corridas aparecerían diferencias falsas entre 10 y 29 de cada 100 veces.

Para comparar dos métodos se calcula cuántas veces rinde uno lo que el otro en cada mezcla. Son 10 razones. Se promedian sus logaritmos y el intervalo sale de la t de Student con esos 10 valores. Una diferencia en segundos o en metros sale de la misma cuenta, con restas. La que decide es la razón.

Un método supera a otro si todo el intervalo queda sobre 1. Se exige un intervalo de 99 % cuando el rival es la mezcla uniforme, y de 97.5 % cuando el AOS con estado se compara con la mezcla mala o con el AOS sin estado, porque son varias comparaciones a la vez. Si el intervalo incluye el 1, se escribe la diferencia con su intervalo y que no se puede decir.

En las cien mezclas hay sólo 2 corridas por mezcla, y parte de lo que separa a una de otra es suerte. Para contar cuántas fracasan, el promedio de cada una se acerca antes al de todas, tanto más cuanto más pese el azar.

La regla de las 10 peores mezclas y sus predicciones se escribieron el 22 de diciembre, antes de que terminara la primera corrida de las cien mezclas. La del AOS con estado (Q-learning tabular) se agregó el 24, antes de abrir su prueba. Están en la metodología, con fecha y hora.

## Se puede escribir
- Los métodos que parten de una misma mezcla mala llevan las mismas semillas, y la regla de cada comparación principal se escribió antes de ver sus resultados.
- Los intervalos cuentan dos azares: qué mezclas salieron entre las 10 peores y con qué semilla se corrió cada una.
- La regla se puso a prueba con corridas viejas. Si un método rinde igual que la mezcla uniforme, dice que la supera en 2 o 3 de cada 100 casos. Una ventaja de 20 % la encuentra en 9 de cada 10 en Hopper y en Walker2d, y en 6 o 7 de cada 10 en el doble péndulo. Eso cuenta las 10 semillas que se agregan cuando las primeras 5 no alcanzan.
- Lo que se eligió mirando resultados se volvió a medir con semillas nuevas. El mejor trial de Optuna en Hopper había dado {{trial.limitados.hopper.mejor}}; repetido con 40 corridas nuevas da {{trial.repetida.limitados.hopper.optuna}}.

## No se puede escribir
- Que dos métodos rinden lo mismo porque el intervalo incluye el 1. Sólo quiere decir que con esas corridas no se distinguen.
- Que todo lo que muestra la tesis tenía una regla previa. Varias figuras que explican el porqué se hicieron con corridas viejas, y cada una lo dice.

## Ojo
- En Hopper y en Walker2d el AOS con estado se corrió en un servidor (xi) y sus rivales en otro (mullo). Es una excepción a la primera regla y hay que declararla. Hay 10 pruebas de Hopper y 9 de Walker2d que se hicieron en los dos. El del AOS con estado da {{lim.maquina.hopper|vic}} veces lo que da el otro en Hopper y {{lim.maquina.walker|vic}} en Walker2d.
- La mezcla de Optuna y las tasas estándar, que en las figuras son líneas de referencia, se corrieron con otras 40 semillas.
- Con 5 semillas por mezcla es fácil no ver una ventaja que existe. Por eso la comparación se repite con otras 10, y se lee en Hopper, en Walker2d y en los dos juntos. Si el AOS con estado rindiera {{conf.hopper.supuesta}} más que el AOS sin estado en Hopper y {{conf.walker.supuesta}} más en Walker2d, se vería en {{conf.regla.se_ve.10}} repeticiones. Si no hubiera ventaja, la regla diría que sí en {{conf.regla.nada}}. Está pendiente.
- Un mismo método aparece con números distintos según la prueba. En el doble péndulo la mezcla uniforme da {{examen.limitados.idp.examen}} en las corridas con que se eligió el AOS sin estado, {{p10.idp.uniforme}} con las semillas de las 10 peores mezclas y {{cien.idp.uniforme}} a media corrida. Cada método se compara sólo con los de su misma prueba.
- Las 10 peores mezclas se eligieron con 6 corridas cada una. Las elegidas parecen peores de lo que son, así que esas corridas no se usan en la comparación.

## LaTeX
1. La razón en cada mezcla. Se promedian las corridas de los métodos A y B que parten de la mezcla mala m, y se toma el logaritmo.
$$ \ell_m = \ln\dfrac{\bar{x}_{A,m}}{\bar{x}_{B,m}} \qquad m = 1, \ldots, 10 $$
2. El intervalo. El promedio de los 10 valores, más y menos t veces su desvío dividido por la raíz de 10. Con 9 grados de libertad, t vale 2.26 si el intervalo es de 95 %, 2.69 si es de 97.5 % y 3.25 si es de 99 %.
$$ \bar{\ell} \pm t\,\dfrac{s_{\ell}}{\sqrt{10}} $$
3. De vuelta a veces. Se deshace el logaritmo del promedio y de los dos extremos. Queda cuántas veces rinde A lo que B.
$$ \dfrac{A}{B} = e^{\,\bar{\ell}} $$
4. Descontar la suerte en las cien mezclas. El promedio de cada una se acerca al de todas. Cuánto, lo dicen la varianza entre mezclas y la varianza entre semillas, con n corridas por mezcla.
$$ \hat{x}_m = \bar{x} + B\,(\bar{x}_m - \bar{x}) \qquad B = \sqrt{\dfrac{\sigma^2_{\mathrm{mezcla}}}{\sigma^2_{\mathrm{mezcla}} + \sigma^2_{\mathrm{semilla}}/n}} $$
