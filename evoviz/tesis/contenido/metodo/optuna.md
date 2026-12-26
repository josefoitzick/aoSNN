---
id: optuna
tipo: figura
orden: 70
titulo: ¿Cómo se buscó la mejor mezcla fija?
corto: La búsqueda de Optuna
respuesta: Probando 30 mezclas por robot. Con 20 redes, y repetida con semillas nuevas, la elegida da {{trial.repetida.limitados.idp.optuna}} en el doble péndulo contra {{trial.repetida.limitados.idp.uniforme}} de la uniforme. En Hopper no se distinguen, y en Walker2d la elegida fue la uniforme.
estado: listo
figura: optuna
tabla: optuna
grafico: optuna
corridas: 3 por trial, 90 por robot; al repetir, 40 medias corridas con 20 redes y 20 corridas enteras con 150
seccion: 8, 15, 34
datos: results/optuna20_idp.csv, results/optuna20_hopper.csv, results/optuna20_walker.csv, results/optuna2_idp.csv, results/optuna2_hopper.csv, results/optuna2_walker.csv, results/azar100_examenes.csv, results/examenes_xi.csv
etiquetas: Optuna, trial, mezcla afinada, uniforme, tasas estándar, TPE, búsqueda
relacionados: mezclas, amplios_limitados, metodos_parametros, preg_optuna, costo
ver: casilla 2 0 2 idp | Ver al doble péndulo con la mezcla de Optuna
a_mano: 0, 0.01, 1, 3, 4, 11, 20, 21, 28, 30, 40, 95, 150
---
## Pie
La búsqueda de Optuna con recursos limitados. Arriba, las 30 mezclas de cada robot en el orden en que se probaron. A cada prueba se le dice trial, y su punto es el promedio de 3 medias corridas. La línea azul sigue a la mejor hasta ese momento y la cortada marca el nivel de la uniforme. La franja dice de dónde salieron las mezclas: al azar, salvo las 4 primeras, que venían fijadas, o propuestas por Optuna con lo que ya había visto. Abajo, la elegida y la uniforme repetidas en 40 medias corridas nuevas, con su intervalo de 95 %. La búsqueda con 150 redes está en la tabla.

## Qué muestra
Optuna, de {{ref.akiba2019}}, es un programa que busca buenos ajustes a fuerza de probarlos. Aquí busca los 11 porcentajes de una mezcla. Primero prueba mezclas sorteadas, y cuando ha visto suficientes propone otras parecidas a las que rindieron.

Con 20 redes se nota cuándo empieza a proponer. En el doble péndulo las mezclas sorteadas promedian {{trial.limitados.idp.azar}} y las que propuso después, {{trial.limitados.idp.guiados}}. En Hopper pasan de {{trial.limitados.hopper.azar|v}} a {{trial.limitados.hopper.guiados}} y en Walker2d, de {{trial.limitados.walker.azar|v}} a {{trial.limitados.walker.guiados}}. Aun así, en Walker2d ninguna alcanzó a la uniforme.

El mejor de 30 trials siempre parece mejor de lo que es, porque una parte de su ventaja es suerte. Repetida con semillas nuevas, la elegida baja a {{trial.repetida.limitados.idp.optuna}} en el doble péndulo y a {{trial.repetida.limitados.hopper.optuna}} en Hopper, donde ya no se distingue de la uniforme.

## Cómo se hizo
Cada trial corrió con 3 semillas que ningún otro usó, media corrida, y su valor es el promedio de los 3 exámenes. Son {{trial.corridas|v}} medias corridas por robot. Las tasas estándar fueron siempre el primer trial y la uniforme, el segundo. Con 20 redes se fijaron otras dos: una cargada a los pesos y otra a la forma de la red.

Las demás mezclas salen de repartir 11 números, sorteados entre 0.01 y 1 en escala logarítmica. Después propone el método TPE, que trae Optuna.

Con 150 redes corrían 21 trials a la vez, y el método no propone nada antes de tener 20 resultados. Al pedir el último todavía no los tenía. Salvo las dos que venían fijadas, todas las mezclas se sortearon, y como el sorteo parte de la misma semilla, son las mismas en los tres robots.

## Se puede escribir
- Optuna probó 30 mezclas por robot, cada una en 3 medias corridas. Con recursos limitados eligió una mezcla propia en el doble péndulo y otra en Hopper; en Walker2d la mejor de las 30 fue la uniforme.
- Repetida en 40 medias corridas nuevas, la mezcla de Optuna da {{trial.repetida.limitados.idp.optuna}} {{trial.repetida.limitados.idp.optuna|ic}} en el doble péndulo, contra {{trial.repetida.limitados.idp.uniforme}} {{trial.repetida.limitados.idp.uniforme|ic}} de la uniforme. En Hopper no se distinguen: {{trial.repetida.limitados.hopper.optuna}} {{trial.repetida.limitados.hopper.optuna|ic}} contra {{trial.repetida.limitados.hopper.uniforme}} {{trial.repetida.limitados.hopper.uniforme|ic}}.
- El valor con que una mezcla gana la búsqueda está inflado, porque se eligió por ser el más alto. Al repetirla, la del doble péndulo bajó de {{trial.limitados.idp.mejor}} a {{trial.repetida.limitados.idp.optuna}} y la de Hopper, de {{trial.limitados.hopper.mejor}} a {{trial.repetida.limitados.hopper.optuna}}.
- Con recursos amplios la mezcla de Optuna supera a la uniforme en el doble péndulo, {{trial.repetida.amplios.idp.razon}} {{trial.repetida.amplios.idp.razon|ic}}. En Hopper y en Walker2d no se distinguen: {{trial.repetida.amplios.hopper.razon}} {{trial.repetida.amplios.hopper.razon|ic}} y {{trial.repetida.amplios.walker.razon}} {{trial.repetida.amplios.walker.razon|ic}}.
- Cada búsqueda costó {{trial.corridas|v}} medias corridas por robot, y hay que repetirla en cada robot nuevo.

## No se puede escribir
- Que es la mejor mezcla posible. Es la mejor de 30, con 3 corridas cada una.
- Que con 150 redes Optuna afinó la mezcla. Eligió la mejor de 30, y 28 eran sorteadas.
- Que en Walker2d Optuna mejora a la uniforme con 20 redes. La eligió a ella.
- El nivel del mejor trial como nivel de la mezcla. El que se cita es el repetido con semillas nuevas.

## Ojo
- La mezcla de Hopper con 20 redes salió en el trial {{trial.limitados.hopper.numero}}, todavía entre las sorteadas. Ninguna de las que Optuna propuso después la superó.
- La comisión puede preguntar si con más trials no se llegaría más alto. Es posible, y costaría más: 30 trials ya son {{trial.corridas|v}} medias corridas por robot, y el AOS sin estado (AP) no pide ninguna antes de empezar.
- La repetición con 20 redes es de medias corridas. En las comparaciones de los capítulos siguientes las corridas son enteras y los niveles, algo distintos.
- En los archivos los trials se numeran desde 0. Aquí, desde 1.
