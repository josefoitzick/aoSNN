---
id: q_esquema
tipo: diagrama
orden: 10
titulo: ¿Cómo decide el AOS con estado?
corto: Cómo decide el Q-learning
respuesta: Cada {{qreg.cada}} mira cuántas neuronas y conexiones tiene la red, busca esa situación en una tabla y le da {{qreg.parte|v}} de cada 100 hijos al operador que sale ahí. Los otros diez reciben {{qreg.resto|v}} cada uno.
estado: listo
figura: q_esquema
seccion: 34.4, 56, 58.2
datos: analysis/rl_pasos.py, analysis/rl_aos.py
etiquetas: Q-learning, tabla, casilla, estado, premio, tramo
relacionados: qlearning, q_tabla, q_entrenamiento, q_operadores, ap, ap_senal
a_mano: 100, 1, 3, 4, 5, 20, 50
---
## Pie
Cómo decide el AOS con estado (Q-learning tabular). Los pasos 1 a 3 se repiten durante toda la corrida: mirar la red, buscar su casilla en la tabla y repartir los hijos. Los pasos 4 y 5 se hacen sólo en el entrenamiento, que va antes y usa otras corridas del mismo robot. El ejemplo es una casilla de la tabla de Hopper. Es un esquema: la red dibujada no es de una corrida.

## Qué muestra
El método es una tabla de nueve casillas. Cada casilla es una situación de la red: cuántas neuronas y cuántas conexiones tiene, comparadas con las del comienzo. Adentro está el operador que se pide cuando la red está así.

Hay tres diferencias con el AOS sin estado (AP). Mira cómo está la red antes de repartir. Aprende de cuánto sube el robot, mientras que AP compara entre sí a los hijos de una generación. Y se entrena antes, con otras corridas; AP aprende en la misma.

La tabla se aprende probando. Se pide un operador, se espera y se mira cuánto subió el robot. Si subió más que en las corridas que deciden al azar, ese operador gana valor en esa casilla. En la prueba la tabla ya no cambia.

## Cómo se hizo
Lo que mira es el promedio de las 20 redes de la población en las últimas 50 generaciones. Las neuronas se cortan en {{qreg.n1|v}} y {{qreg.n2|v}} veces las iniciales; las conexiones, en {{qreg.c1|v}} y {{qreg.c2|v}} veces. De ahí salen las nueve casillas.

El premio de una decisión es lo que sube el robot en las {{qreg.plazo}} siguientes, que son {{qreg.tramos}}. A eso se le resta lo que subían las corridas al azar desde ese mismo nivel. Lo más lejano pesa un poco menos, {{qreg.descuento|v}} por tramo, y al final se suma lo que vale la casilla en que quedó la red.

Cada casilla parte de lo aprendido con las nueve juntas, como si ya tuviera {{qreg.peso}}. Así una casilla con pocas visitas no decide por una casualidad.

Las reglas son iguales en los tres robots. La tabla se entrena en cada uno.

## Se puede escribir
- El AOS con estado decide cada {{qreg.cada}} con una tabla de nueve casillas, según cuántas neuronas y conexiones tiene la red comparadas con las del comienzo.
- El operador elegido recibe {{qreg.parte|v}} de cada 100 hijos y los otros diez, {{qreg.resto|v}} cada uno. Ninguno deja de usarse.
- La tabla se aprende antes, con medias corridas del mismo robot, y no cambia durante la prueba.
- El premio mira {{qreg.plazo}} hacia adelante, porque el efecto de un operador tarda en verse. En el doble péndulo, al terminar el tramo, agregar neurona y agregar conexión suben casi lo mismo ({{qefecto.add_node.1|v}} y {{qefecto.add_conn.1}}). Un tramo más tarde, de agregar conexión quedan {{qefecto.add_conn.2}} {{qefecto.add_conn.2|ic}} y de agregar neurona, {{qefecto.add_node.2}} {{qefecto.add_node.2|ic}}.

## No se puede escribir
- Que aprende durante la corrida que se informa. Aprende antes; en la prueba sólo consulta la tabla.
- Que la tabla de un robot sirve en otro. No se probó.
- Que por mirar la red rinde más que el AOS sin estado (AP). Cambian tres cosas a la vez, y mirar la red es sólo una.
- Que arregla una red dañada. Está puesto desde el comienzo y deja la mezcla mala en la primera decisión, a las {{qreg.cada}}.

## Ojo
- ¿Por qué se entrena antes? Porque de un tramo a otro el robot sube y baja solo, más de lo que cambia al usar un operador u otro. Una sola corrida no alcanza para verlo: para separar al mejor operador del peor harían falta al menos {{apsenal.idp.corridas}} en el doble péndulo y {{apsenal.hopper.corridas|v}} en Hopper.
- ¿Por qué el premio mira tan lejos? La primera versión contaba sólo lo que subía el robot en el mismo tramo, y la mayoría de sus redes terminó llena de neuronas. El plazo exacto importa poco, mientras sea más de un tramo.
- Los cortes de la tabla se eligieron mirando corridas viejas de estos mismos robots.
- ¿Por qué neuronas y conexiones? Porque las mezclas malas casi siempre terminan con la red deformada. Elegir operadores según el tamaño de la red tampoco es una idea nueva: ya lo hacían {{ref.kennedy1999}} y {{ref.green2004}}.
