---
id: no_funciono
tipo: tabla
orden: 40
titulo: ¿Qué se probó y no funcionó?
corto: Lo que no funcionó
respuesta: Antes del Q-learning de la tesis se probaron {{nofun.variantes.sin|v}} variantes de AOS sin estado y {{nofun.variantes.con|v}} de AOS con estado. Ninguna mostró una ventaja clara sobre repartir parejo en los tres robots a la vez.
estado: listo
tabla: no_funciono
grafico: ramas
seccion: 9, 11, 14, 19.2, 23.1, 27.1, 29, 30.3, 35.3, 57.1
datos: docs/notes/todo-lo-probado.md, results/todo_lo_probado.csv, results/peores10_mullo.csv, results/f2_confirma_xi.csv, evoviz/tesis/datos/cierre_probado.csv
etiquetas: resultados negativos, variantes, premio, operadores, cambio de mezcla, árboles
relacionados: busqueda37, ap_mejorar, antes_q, op_mapa, limites, preg_versiones, preg_octubre
a_mano: 10, 20, 23, 29, 95, 150, 500
---
## Pie
Lo que se probó y no funcionó, ordenado por la pregunta que quería contestar. Son corridas con 20 redes, salvo donde dice 150. «Con claridad» quiere decir que el intervalo de 95 % queda entero de un lado.

## Qué muestra
Cada fila es una idea razonable que se descartó con corridas. Las cuatro primeras buscaron una forma mejor de elegir los operadores: otro método, otro premio, mirar cómo va la corrida, aprender antes. Contra repartir parejo, casi todo lo que se gana está en el doble péndulo.

Las dos siguientes buscaron una situación en que hiciera falta cambiar la mezcla durante la corrida. No apareció. Dos cambios mejoran, y no se distinguen de usar esa misma mezcla desde el principio. Y cuando la tarea se da vuelta a mitad de camino, ninguna otra mezcla pasa a ser mejor con claridad.

Las tres últimas miraron los operadores y lo que el método puede ver. Un grupo nuevo de operadores rindió menos. Agregar uno de paso más chico no cambió nada claro. Y de las {{nofun.estado.variables}} que se miraron, ninguna cambia de forma confiable qué operador conviene.

## Cómo se hizo
Hay un inventario con {{nofun.filas}}, cada una con qué se comparó, cuántas semillas, el resultado con su intervalo y de dónde sale. Lo armaron varias revisiones por separado y otras comprobaron cada fila contra las corridas.

De ahí se eligió para la tabla lo que contesta una pregunta de la tesis. Los números se volvieron a sacar de las corridas.

## Se puede escribir
- Antes de llegar al Q-learning de la tesis se probaron {{nofun.variantes.sin|v}} variantes de AOS sin estado y {{nofun.variantes.con|v}} de AOS con estado. La tesis entera suma {{recor.total}}.
- De {{b37.variantes}} variantes conocidas de AOS sin estado, con 20 redes superan a repartir parejo {{b37.lim.idp.sobre|v}} en el doble péndulo y ninguna en Hopper ni en Walker2d.
- Los {{nofun.cambios|n}} cambios de mezcla a mitad de corrida que más prometían se repitieron con 20 semillas nuevas. Mejoraron {{nofun.cambios}}, y en los dos la misma mezcla puesta desde el inicio rindió parecido.
- Al invertir el motor o el sentido de la marcha a mitad de corrida, {{nofun.sentido}} cambios de mezcla mejoraron con claridad.
- Ponerle el tamaño de la red al premio del AOS sin estado no lo mejoró en el doble péndulo: {{nofun.premio.poco|v}} y {{nofun.premio.mucho}}, contra {{p10.idp.ap}} con el premio de siempre.

## No se puede escribir
- Que cambiar la mezcla durante la corrida no sirve nunca. Se probaron {{nofun.cambios|n}} cambios, uno solo por corrida.
- Que cambiarle el premio al AOS sin estado no sirve. Hay otro premio en prueba, que mira lo que el operador le hizo a la red del hijo. Se lee desde el 29 de diciembre.
- Que nada mejor es posible. Con 10 o 20 semillas sólo se ve una diferencia grande.
- Que PPO y SARSA no funcionan. Se empezaron y no se terminaron.

## Ojo
- Contar cuántas cosas se probaron es obligatorio. El método final se eligió después de mirar todas éstas en los mismos tres robots, y por eso se repite con semillas nuevas.
- El conteo llega al 23 de diciembre. Después corrieron {{def.versiones.sin.despues}} variantes más de AOS sin estado y {{def.versiones.con.despues}} de AOS con estado, que incluyen el Q-learning de la tesis.
- Los dos cambios que mejoraron pueden ser suerte. Al mirar {{nofun.cambios|n}} se espera que cerca de uno salga así por azar.
- La versión con árboles es una versión anterior del AOS con estado. En el doble péndulo dio {{nofun.arboles.idp}}, cerca de los {{p10.idp.optuna}} de Optuna. Se dejó porque pedía más de 500 corridas previas por robot y costaba explicarla.
- También funcionó en el doble péndulo un programa que mantiene la red en su tamaño inicial. Se dejó al decidir que el AOS con estado fuera aprendizaje por refuerzo clásico. En la tesis sirve sólo para medir (figura: La prueba de tamaño).
- El paso más chico de los pesos se probó con 150 redes, en corridas cortas y con mezclas fijas. No se probó con 20.
- Repartir parejo da aquí {{nofun.once.idp}} en el doble péndulo; en la comparación desde las 10 peores mezclas, {{p10.idp.uniforme}}. Son corridas con otras semillas.
