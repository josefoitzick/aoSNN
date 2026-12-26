---
id: op_efecto
tipo: figura
orden: 40
titulo: ¿Qué operadores suben o bajan el nivel del robot?
corto: Efecto de cada operador
respuesta: En las cien mezclas al azar, agregar neurona es el único que baja el nivel en los tres robots: {{opef.idp.add_node}} en el doble péndulo, {{opef.hopper.add_node}} en Hopper y {{opef.walker.add_node}} en Walker2d por cada 10 de cada 100 hijos más. En el doble péndulo, lo que más sube es agregar conexión, {{opef.idp.add_conn}}.
estado: listo
figura: op_efecto
tabla: op_efecto
corridas: 200 medias corridas por robot, cien mezclas con 2 semillas cada una; 20 redes × 3750 generaciones
seccion: 34.4, 27.1, 16.3
datos: results/que_empuja.csv, results/azar100_examenes.csv, data/rates/azar100.txt
etiquetas: operadores, cien mezclas, efecto, agregar neurona, agregar conexión, borrar conexión, invertir signo
relacionados: cien_mezclas, diez_peores, forma_red, op_add_node, op_add_conn, op_flip_polarity, ap_premio
a_mano: 95, 100, 10, 2, 4000, 0.05, 20, 4, 1
---
## Pie
Cuánto cambia el nivel de cada robot cuando una mezcla le da a un operador 10 de cada 100 hijos más y los otros diez los ceden por igual. Se calcula con las cien mezclas al azar, 2 medias corridas por mezcla. La línea es el intervalo de 95 %, sorteando mezclas; el punto lleno marca a los que dejan fuera el cero. Es una relación entre las cien mezclas, no una prueba de cada operador por separado.

## Qué muestra
Cada fila contesta una pregunta: entre las cien mezclas, ¿rinden más o menos las que usan más ese operador? Sólo agregar neurona queda claramente del mismo lado en los tres robots, y es el lado malo.

Lo demás depende del robot. En el doble péndulo, agregar conexión es lo que más sube y borrar conexión, lo que más baja ({{opef.idp.del_conn}}). En Walker2d lo que más sube es invertir signo ({{opef.walker.flip_polarity}}). En Hopper suben un poco invertir signo, borrar neurona y cambiar el tipo de neurona, y borrar conexión es lo que más baja, {{opef.hopper.del_conn}}.

De los {{opef.todos|v}} efectos, {{opef.firmes|v}} dejan fuera el cero. En Walker2d son sólo dos: ahí la mezcla pesa menos que la suerte de la semilla.

## Cómo se hizo
Las cien mezclas se sortearon, así que nadie eligió cuánto recibe cada operador. Una regresión lineal relaciona el nivel de cada mezcla, promedio de sus 2 semillas, con lo que le da a cada uno de los once. Lleva una penalización chica (0.05), porque las once partes suman siempre 100.

El efecto de un operador es lo que cambia ese nivel al darle 10 de cada 100 hijos más y quitarles lo mismo, repartido, a los otros diez. El intervalo sale de repetir la cuenta con 4000 sorteos de las cien mezclas.

## Se puede escribir
- En las cien mezclas al azar, lo único que se repite en los tres robots es que agregar neuronas baja el nivel: {{opef.idp.add_node|vic}} s en el doble péndulo, {{opef.hopper.add_node|vic}} m en Hopper y {{opef.walker.add_node|vic}} m en Walker2d por cada 10 de cada 100 hijos más.
- Lo que más sube el nivel es agregar conexión en el doble péndulo, {{opef.idp.add_conn|vic}} s, e invertir signo en Walker2d, {{opef.walker.flip_polarity|vic}} m. El AOS sin estado (AP) los pide menos que la mezcla uniforme: {{opef.idp.add_conn.ap|v}} y {{opef.walker.flip_polarity.ap|v}} de cada 100 hijos en la misma media corrida, contra {{op.walker.uniforme.flip_polarity|v}}.
- Lo que más pide el AOS sin estado (AP) es borrar neurona. En Hopper sube el nivel, {{opef.hopper.del_node|vic}} m. En el doble péndulo queda en el borde, {{opef.idp.del_node|vic}} s, y en Walker2d no se distingue de cero, {{opef.walker.del_node|vic}} m.

## No se puede escribir
- Que cada operador causa ese cambio. En cada mezcla cambian los once a la vez, y aquí no se probó ninguno por separado.
- Que borrar conexión baja el nivel en los tres. En Walker2d su intervalo incluye el cero: {{opef.walker.del_conn|vic}} m.
- Cuánto rendiría una mezcla con casi todo en un operador. La cuenta es una recta, y sólo 4 de las cien mezclas le dan la mitad de los hijos o más a uno solo.
- Que esto vale con corridas enteras o con recursos amplios. Son medias corridas de 20 redes.

## Ojo
- Son {{opef.todos|v}} intervalos. Aunque ningún operador hiciera nada, 1 o 2 dejarían fuera el cero por azar. Los que quedan pegados al borde, como cambiar tipo de neurona o borrar neurona en el doble péndulo, pueden cambiar de lado con otro sorteo y no se toman por seguros.
- Esta cuenta no tenía regla escrita antes. La medida que se fijó antes de ver resultados era otra: si las mezclas que más piden un operador son las que más rinden (correlación de rangos, de −1 a 1). Había tres predicciones y se cumplió una: más agregar neurona, peor, con {{opra.hopper.add_node|vic}} en Hopper y {{opra.walker.add_node|vic}} en Walker2d.
- Las otras dos no se cumplieron: más perturbar pesos, mejor, en Walker2d ({{opra.walker.perturb_w|vic}}), y más invertir signo, mejor, en Hopper ({{opra.hopper.flip_polarity|vic}}). Con esa medida, invertir signo tampoco se distingue de cero en Walker2d, {{opra.walker.flip_polarity|vic}}. Lo que se dice de ese operador es más débil de lo que muestra la figura.
- Hay pocas pruebas de un operador solo. En el doble péndulo, sacarle agregar neurona a la mezcla uniforme la llevó de {{opf.sin.ninguno}} a {{opf.sin.add_node}}, con 10 semillas cada una. Con otras semillas la uniforme da {{def.idp.limitados.uniforme}} y {{p10.idp.uniforme}}: ahí la suerte pesa mucho. Aparte se cambió una sola tasa, al triple o a un tercio, en {{opf.solo.todas|v}} variantes: en {{opf.solo.firmes|v}} la diferencia deja fuera el azar. Están en la ficha de cada operador.
