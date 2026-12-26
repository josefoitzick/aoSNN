---
id: tres_sensores
tipo: figura
orden: 100
titulo: ¿Qué le falta a la red que fracasa en el doble péndulo?
corto: Tres señales sin reemplazo
respuesta: A {{tresen.fracasan.parte|v}} de cada 100 redes que fracasan les falta alguna de tres señales, casi siempre la velocidad con que gira la barra de abajo. Sin una de ellas la red aguanta {{tresen.sin}}; con las tres, {{tresen.con}}.
estado: listo
figura: tres_sensores
tabla: tres_sensores
grafico:
corridas: 200 redes, 2 por cada una de las cien mezclas al azar; 20 redes × 3750 generaciones (media corrida)
seccion: 34, 60.5, 61
datos: results/tres_sensores.csv, evoviz/tesis/datos/senales_perdidas.csv, evoviz/tesis/datos/apagar_entradas.csv
etiquetas: sensores, señales, doble péndulo, mezcla mala, entradas
relacionados: cien_mezclas, sensores_perdidos, redes_finales, tamano_causa, peores10
ver:
a_mano: 2, 3, 4, 9, 10, 15, 18, 100, 200
---
## Pie
Izquierda: las tres señales del doble péndulo que ningún otro sensor reemplaza. Bajo cada una se dice en cuántas falta, de las {{tresen.sin.redes|v}} redes que perdieron alguna; varias perdieron más de una. Derecha: segundos en pie de 200 redes, 2 por cada una de las cien mezclas al azar, a media corrida. Cada punto es una red y la raya gruesa, el promedio del grupo. En rojo, las que fracasan: no llegan a la mitad de lo que da la mezcla de Optuna.

## Qué muestra
Para no caerse, el doble péndulo necesita saber cómo está doblado y hacia dónde se mueve. Eso se lo dicen tres señales: el ángulo entre las dos barras y la velocidad con que gira cada una. Ningún otro de sus 9 sensores las reemplaza.

Una mezcla que borra demasiadas conexiones puede dejar alguna de esas señales sin conexión directa con el motor. Cuando eso pasa, la red aguanta {{tresen.sin}} en promedio y fracasan todas: {{tresen.sin.fracasos}}. Las que conservan las tres aguantan {{tresen.con}}.

La que falta es casi siempre la misma, la velocidad con que gira la barra de abajo: {{tresen.pierden.abajo}}. El ángulo falta en {{tresen.pierden.angulo|v}} y el giro de la barra de arriba, en {{tresen.pierden.arriba|v}}.

No es la única forma de fracasar. De las redes que conservan las tres señales fracasan {{tresen.con.fracasos}}. De esas que fracasan, {{tresen.con.llenas|v}} están llenas de neuronas.

## Cómo se hizo
Primero se buscó qué señales no tienen reemplazo. A {{tresen.apagar.redes}} que funcionaban se les apagó una entrada a la vez y se las volvió a examinar, sin dejarlas evolucionar. Sin una de esas tres, la red se queda en promedio con {{tresen.apagar.tres}} de su nivel o menos. Sin cualquiera de las otras, con {{tresen.apagar.otras}} o más.

Con eso se escribió una regla y se probó en redes que no se usaron para escribirla: las de las cien mezclas y las de las 10 peores. Se toman las que tienen pocas neuronas ocultas en uso, 4 o menos, y de 9 a 15 entradas que llegan al motor por algún camino. Entre ellas, perder alguna de las tres señales tenía que costar al menos la mitad del nivel. Costó más: {{tresen.antes.sin}} contra {{tresen.antes.con}}, que es {{tresen.antes.razon}} {{tresen.antes.razon|ic}} de lo que dan las tres.

Después se miró la red que entregó cada corrida. Una señal entra a la red por dos neuronas, una por sentido. Se cuenta como conservada si las dos tienen al menos una conexión directa, encendida y con peso, a una neurona de motor.

## Se puede escribir
- Entre las cien mezclas al azar, les falta al menos una de tres señales a {{tresen.fracasan.falta}} redes que fracasan y a {{tresen.llegan.falta}} de las que no fracasan.
- Con las tres señales conectadas, la red del doble péndulo aguanta {{tresen.con}} {{tresen.con|ic}}; sin alguna, {{tresen.sin}} {{tresen.sin|ic}}.
- Desde las 10 peores mezclas conservan las tres señales {{tresen.mala.conservan}} redes si se sigue con la mezcla mala, {{tresen.uniforme.conservan}} con la uniforme, {{tresen.ap.conservan}} con el AOS sin estado (AP) y {{tresen.rlqn.conservan}} con el AOS con estado (Q-learning tabular).
- Con la mezcla uniforme, las redes que conservan las tres señales aguantan {{tresen.uniforme.con}} y todas juntas, {{p10.idp.uniforme}}. Perder señales da cuenta de cerca de un tercio ({{tresen.explica}}) de lo que le falta para llegar al nivel de Optuna, {{p10.idp.optuna}}.

## No se puede escribir
- Que perder una señal es la causa de que esas corridas fracasen. A una red ya hecha, quitársela la hunde. En la evolución puede ser al revés: si la red no mejora, nada cuida que la señal se quede. La prueba que lo decidía quedó escrita y no se corrió.
- Que con las tres señales basta. De las redes que las conservan fracasan {{tresen.con.fracasos}}. Y si se parte de una de las 10 peores mezclas, las pocas que las conservan ({{tresen.mala.conservan}}) aguantan apenas {{tresen.mala.con}}.
- Que pasa lo mismo en los otros robots. En Hopper se vieron dos sensores parecidos, la altura y la velocidad de avance. En Walker2d, ninguno.

## Ojo
- ¿No será que la red que perdió una señal perdió muchas otras cosas? En parte. Pero entre las redes con 3 a 9 entradas sueltas de 18, las que conservan las tres señales aguantan {{tresen.mismas.con}} y las que no, {{tresen.mismas.sin}}.
- Las señales salieron de otras redes y la regla se escribió antes de mirar éstas. La forma de contar de la figura, en cambio, se eligió después de mirar. Una versión con cuatro señales, que sumaba la velocidad del carro, no se cumplió en las 10 peores mezclas.
- La figura usa las mismas 2 semillas para las cien mezclas. Si se toman las {{tresen.todas.redes|v}} redes medidas, que incluyen más corridas de las peores mezclas, les falta una señal a {{tresen.todas.fracasan.parte|v}} de cada 100 que fracasan y a {{tresen.todas.llegan.parte|v}} de cada 100 que no. Con esas redes, sin alguna de las tres aguantan {{tresen.todas.sin}} y con las tres, {{tresen.todas.con}}.
- La velocidad de la barra de arriba se mide respecto de la de abajo, tal como la entrega la librería.
- El número del AOS con estado es de la primera prueba. La confirmación con semillas nuevas se espera cerca del 3 de enero.
