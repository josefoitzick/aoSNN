---
id: ap_operadores
tipo: figura
orden: 50
titulo: ¿A qué mezcla llega AP?
corto: A qué mezcla llega AP
respuesta: Con recursos limitados, a una parecida desde cinco partidas distintas. En los tres robots lo que más pide es borrar neurona, para {{apfin.idp.del_node|v}}, {{apfin.hopper.del_node|v}} y {{apfin.walker.del_node|v}} de cada 100 hijos.
estado: listo
figura: ap_operadores
tabla: ap_operadores
grafico: aprende
corridas: 10 por columna; 20 redes × 7500 generaciones
seccion: 17, 26
datos: evoviz/tesis/datos/ap_partidas.csv, evoviz/tesis/datos/ap_recibe.csv, data/rates/aleatoria_1.txt
etiquetas: AP, operadores, borrar neurona, partida, mezcla al azar
relacionados: por_que_ap, op_reparto, op_tiempo, ap_premio, op_del_node
ver: carpeta xi/F1N_walker mjwalker_h0 a1__ap,a3__ap | Ver qué pide AP en Walker2d desde dos mezclas al azar
a_mano: 100, 10, 5000, 0.5, 2, 0
---
## Pie
A la izquierda, cinco mezclas de operadores sorteadas, una por columna. A la derecha, la mezcla que pide el AOS sin estado (AP) en el último tercio de la corrida cuando parte de cada una, en el mismo orden y con recursos limitados. Cada número dice cuántos de cada 100 hijos se piden con ese operador; mientras mayor es, más fuerte el color. Promedio de 10 corridas por columna.

## Qué muestra
Las cinco partidas no se parecen. Una pide sobre todo borrar conexión, otra agregar neurona, otra reasignar un peso.

AP llega desde todas a algo parecido: borrar neurona arriba y los demás operadores bastante más abajo. En el doble péndulo le da entre {{apfin.idp.desde|v}} y {{apfin.idp.hasta|v}} de cada 100 hijos; en Hopper, entre {{apfin.hopper.desde|v}} y {{apfin.hopper.hasta|v}}, y en Walker2d, entre {{apfin.walker.desde|v}} y {{apfin.walker.hasta|v}}.

Eso se puede leer de dos maneras. La buena es que una mala partida se olvida. La que preocupa es que pide algo parecido en los tres robots, y en las cien mezclas lo que más sube a cada uno no es lo mismo.

## Cómo se hizo
Las cinco mezclas se sortearon una vez, con un mínimo de 0.5 % por operador, y se usaron en los tres robots. En la figura ese mínimo se ve como 0, redondeado. La corrida anota su mezcla cada cierto número de generaciones; aquí se promedia lo anotado desde la generación 5000.

## Se puede escribir
- Con recursos limitados, desde cinco mezclas al azar, el AOS sin estado (AP) termina pidiendo sobre todo borrar neurona: {{apfin.idp.del_node}} de los hijos en el doble péndulo, {{apfin.hopper.del_node}} en Hopper y {{apfin.walker.del_node}} en Walker2d. Las mezclas de partida le daban entre {{apfin.parte_desde|v}} y {{apfin.parte_hasta}}.
- El operador que le sigue recibe, en promedio, {{apfin.idp.segundo}}, {{apfin.hopper.segundo}} y {{apfin.walker.segundo}} de los hijos.
- Perturbar pesos, que recibe {{tasa.estandar.perturb_w}} de los hijos con las tasas estándar de NEAT, queda en {{apfin.idp.perturb_w}} en los tres robots: el mínimo que AP permite.

## No se puede escribir
- Que AP termina siempre así. Con recursos amplios le pide a borrar neurona {{apfin.amp.idp.del_node|v}} de cada 100 hijos en el doble péndulo, pero {{apfin.amp.hopper.del_node|v}} en Hopper y {{apfin.amp.walker.del_node|v}} en Walker2d: ahí queda cerca de repartir parejo.
- Que AP descubre qué necesita cada robot. Llega a una mezcla parecida en los tres.
- Que borrar neurona es lo que más conviene. Es lo que AP más pide; lo que sirve se mide aparte, en «Lo que AP pide y lo que sirve».
- Que {{apfin.idp.del_node|v}} de cada 100 hijos del doble péndulo pierden una neurona. Eso es lo que se pide; si no hay neuronas que borrar, el hijo puede nacer sin ningún cambio.

## Ojo
- Pedir no es recibir. Cuando AP parte de la uniforme, de cada 100 hijos que sí reciben un operador, sólo a {{aprecibe.idp.del_node|v}}, {{aprecibe.hopper.del_node|v}} y {{aprecibe.walker.del_node|v}} les toca borrar neurona: muchas veces la red no tiene ninguna que borrar.
- El mínimo de cada operador es {{ap.pmin}}, y el máximo del preferido, {{ap.pmax}}. Un operador que marca 2 está en el piso.
- En Walker2d la preferencia es más débil. Partiendo de la uniforme, borrar neurona es lo más pedido en {{op.walker.ap.primero}} de las generaciones, contra {{op.idp.ap.primero}} en el doble péndulo.
- Los números no son los mismos que en el reparto de operadores ({{op.idp.ap.del_node|v}}, {{op.hopper.ap.del_node|v}} y {{op.walker.ap.del_node|v}}). Allá se parte de la uniforme y se promedia la corrida entera.
