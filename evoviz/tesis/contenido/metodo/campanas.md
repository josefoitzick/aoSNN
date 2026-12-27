---
id: campanas
tipo: tabla
orden: 110
titulo: ¿Qué se corrió en toda la tesis?
corto: Las campañas
respuesta: {{camp.tabla}} en {{camp.tabla.cuantas}}, de octubre a diciembre. Una de cada tres sirvió para elegir el controlador.
estado: en_curso
llega: 3 de enero, más o menos (faltan las tasas estándar en Walker2d, el premio nuevo y la confirmación)
tabla: campanas
grafico:
seccion: 8, 11, 12, 14, 15, 17, 25, 28, 30, 31, 34, 35, 39, 40, 58
datos: evoviz/tesis/datos/campanas.csv, datos_tesis/indice.csv, results/escalera_examenes.csv, results/azar100_examenes.csv, results/peores10_mullo.csv, results/peores10_xi_hopper.csv, results/tamano.csv, results/malconf.csv, results/peores10_xi_walker.csv
etiquetas: campañas, corridas, datos, servidores, octubre, noviembre, diciembre
relacionados: recorrido, reproducir, no_funciono, controlador_grilla
ver:
a_mano: 10, 22, 37, 150, 2154
---
## Pie
Las campañas grandes, en el orden en que se hicieron. Para cada una, la pregunta que contestó, cuántas corridas llevó y dónde quedaron los datos.

## Qué muestra
Cada campaña contestó una pregunta, y casi siempre su respuesta decidió la siguiente.

Primero se buscó en qué tareas se nota elegir bien el operador. Después se fijó el controlador, y con él los robots y la forma de medir. Todo lo que se compara en los capítulos que siguen se corrió con ese controlador.

Desde el 22 de diciembre la pregunta es otra: cuánto daño hace una mezcla mala y qué método llega a un buen nivel partiendo de ahí.

## Cómo se hizo
Las corridas se hicieron en tres servidores. Las terminadas hasta el 22 de diciembre en dos de ellos se copiaron a una carpeta, con un índice de {{camp.indice|v}} filas, una por corrida. El tamaño de la población se probó en el tercero, y de ahí sólo está el examen. Antes, en octubre, hubo 2154 corridas en un computador personal, con otras tareas. No se cuentan aquí.

La tabla junta las campañas que decidieron algo. Quedan fuera otras {{camp.fuera}} del índice: el piloto del controlador, una primera búsqueda de Optuna que se rehízo y pruebas más chicas. Tampoco están varias pruebas posteriores al 22 de diciembre, como las que empiezan a mitad de una corrida.

En el informe conviene citar un solo total, el del recorrido: {{recor.total}}. Es mayor que el de esta tabla porque cuenta todo el índice y también las de octubre.

## Se puede escribir
- Las {{camp.tabla.cuantas}} suman {{camp.tabla}}, de octubre a diciembre. Elegir el controlador tomó {{camp.control|v}}, {{camp.control.parte}} del total.
- El AOS sin estado se eligió con {{camp.busqueda}}: 37 variantes y sus referencias, con recursos amplios y con limitados.
- Las cien mezclas al azar tomaron {{camp.cien}} y la comparación de las 10 peores, {{camp.peores|v}} hasta ahora.

## No se puede escribir
- Que son todas las corridas que se hicieron. Faltan esas {{camp.fuera|v}}, las de octubre en el computador personal, algunas de diciembre, las que se detuvieron y las que siguen corriendo.
- Que todas apoyan los resultados finales. Muchas son de ideas que se descartaron, y eso también se cuenta.

## Ojo
- No todas duran lo mismo. Hay corridas de 150 generaciones, medias corridas y corridas enteras, así que sumar corridas no es sumar cómputo.
- De lo que se corrió después del 22 de diciembre este computador sólo tiene el examen. Las redes y las curvas están en los servidores.
- La cuenta de las 10 peores crece cuando se traen corridas nuevas.
- Elegir el controlador aparece con tres números. La búsqueda son {{grilla.corridas}}; con la repetición de tres ganancias, {{camp.control}}, y con el piloto, {{recor.controlador}}. En el informe basta el primero.
