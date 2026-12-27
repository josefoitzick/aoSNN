---
id: recorrido
tipo: figura
orden: 40
titulo: ¿Cómo se llegó hasta aquí, etapa por etapa?
corto: El recorrido
respuesta: En ocho etapas y {{recor.total}}, de octubre a enero. Un tercio se fue en fijar el controlador. La prueba final, partir de las 10 peores mezclas, es de diciembre y sigue corriendo.
estado: en_curso
llega: 3 de enero (la confirmación)
figura: recorrido
tabla:
grafico:
corridas: todas las terminadas, contadas una por una; de 100 a 7500 generaciones cada una
seccion: 11, 12, 14, 15, 17, 19, 23, 25, 26, 34, 35, 58
datos: evoviz/tesis/datos/recorrido_corridas.csv, datos_tesis/indice.csv, results/best_ever_by_run.csv, results/todo_lo_probado.csv, results/azar100_examenes.csv, results/peores10_mullo.csv, results/peores10_xi_hopper.csv, results/peores10_xi_walker.csv
etiquetas: línea de tiempo, etapas, corridas, octubre, noviembre, diciembre, enero, cronología
relacionados: campanas, controlador_grilla, amplios_limitados, busqueda37, antes_q, cien_mezclas, peores10, preg_octubre
ver:
a_mano: 6, 10, 20, 22, 150, 7500, 27
---
## Pie
Las ocho etapas de la tesis. Cada barra va del primer al último día de la etapa, y bajo el nombre está cuántas corridas costó. En naranjo, las etapas del AOS sin estado; en verde, las del AOS con estado; en gris, las demás. El tramo cortado es lo que falta, hasta que se cierren los datos, el 6 de enero. Las corridas de la última etapa están contadas hasta el 27 de diciembre.

## Qué muestra
Tres resultados cambiaron el rumbo. El primero fue una mala noticia: las mejoras de octubre desaparecían en episodios nuevos, porque las redes habían memorizado los episodios con que evolucionaban. Desde entonces cada generación usa episodios nuevos.

El segundo llegó en noviembre. Con 150 redes por generación, las mezclas que se usarían de verdad quedan casi juntas, así que había poco que elegir. Por eso se agregó una condición más dura, con 20 redes y más generaciones.

El tercero es la idea de diciembre: sortear cien mezclas y partir de las 10 peores de cada robot. Así se mide cuánto protege un método cuando se parte mal, que es la pregunta de la tesis.

## Cómo se hizo
Hasta el 22 de diciembre las corridas se contaron en el índice de los datos, que tiene una fila por corrida terminada. Se sumaron {{recor.octubre}} de octubre, que están en otra lista, y las de diciembre, contadas en sus archivos de exámenes.

Las fechas salen del registro de todo lo probado y de los apuntes de cada día. Algunas etapas se superponen porque corrían en máquinas distintas.

## Se puede escribir
- La tesis se hizo entre octubre y enero, en ocho etapas que suman {{recor.total}}. Fijar el controlador tomó {{recor.controlador|v}}, un tercio de todas.
- Las mejoras medidas en octubre no se usan. Las redes memorizaban los episodios con que evolucionaban, y en episodios nuevos la ventaja desaparecía.
- Las dos formas de repartir el gasto, 150 redes por mil generaciones o 20 redes por 7500, se decidieron en noviembre, después de ver que con 150 redes las mezclas usuales casi no se separan.

## No se puede escribir
- Que las ocho etapas estaban planeadas desde el comienzo. Partir de las 10 peores mezclas se decidió en diciembre, con los resultados anteriores ya a la vista.
- Que {{recor.total}} apoyan las conclusiones. La mayoría sirvió para decidir el paso siguiente, o es de ideas que se descartaron.
- Que la última etapa terminó. Faltan NEAT con las tasas estándar en Walker2d, el premio nuevo y repetir la comparación con semillas nuevas.

## Ojo
- Contar corridas no es contar cómputo. Las del controlador son el {{recor.controlador.parte}} de todas, pero duraban poco: hicieron cerca del {{recor.controlador.computo}} de las evaluaciones que hay en el índice.
- {{recor.ant}} son de Ant, un cuarto robot que no entró en la tesis. No se borraron de la cuenta. Las últimas terminaron el 22 de diciembre, después del final de su barra.
- Quedan fuera al menos {{recor.sueltas}} de pruebas sueltas de diciembre: pilotos, la prueba de tamaño, otras malas configuraciones y redes dañadas a mitad de corrida. Tampoco están las de las primeras versiones del Q-learning.
- La tabla de campañas da totales más bajos porque junta sólo las que decidieron algo.
