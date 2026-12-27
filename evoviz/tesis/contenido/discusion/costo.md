---
id: costo
tipo: figura
orden: 20
titulo: ¿Cuánto cuesta cada método y a qué nivel llega?
corto: Cuánto cuesta cada método
respuesta: El AOS sin estado (AP) no gasta corridas antes y llega a {{p10.idp.ap}}, {{p10.hopper.ap}} y {{p10.walker.ap}}. Optuna gasta {{gasto.optuna|v}} medias corridas por robot, y el AOS con estado, {{gasto.idp.rlqn|v}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos.
estado: en_curso
llega: 29 de diciembre (las tasas estándar en Walker2d)
figura: costo
tabla: costo
corridas: arriba, 50 por barra y 40 en NEAT estándar y Optuna; abajo, la red final de 50 corridas por barra y de 20 en NEAT estándar y Optuna
seccion: 35.2, 35.3, 58.2, 58.3, 58.5
datos: results/peores10_mullo.csv, results/peores10_xi_hopper.csv, results/costo_red/peores10.csv, results/costo_red/peores10_xi.csv, results/costo_red/corridas_viejas.csv, results/peores10_xi_walker.csv
etiquetas: costo, corridas previas, afinar, Optuna, sinapsis, red liviana
relacionados: peores10, q_entrenamiento, optuna, redes_finales, preg_costo
ver: carpeta mullo/F1P20_hopper mjhopper_h0 ref_defecto,ref_optuna20 | Ver en Hopper las redes de NEAT estándar y de Optuna
a_mano: 10, 50, 40, 20, 95, 5, 30, 3, 37
---
## Pie
Lo que cuesta cada método. Arriba, las medias corridas que gasta por robot antes de empezar y el nivel al que llega partiendo de las 10 peores mezclas. Cada barra es el promedio de 50 corridas (40 en NEAT con las tasas estándar y en Optuna), con su intervalo de 95 %; la raya cortada es el nivel de Optuna. Abajo, cuánto trabaja la red que entrega cada uno: operaciones de sinapsis por segundo de robot, mediana de 50 redes finales (20 en NEAT estándar y en Optuna). En Walker2d la mezcla que encontró Optuna es la uniforme, y las dos barras son la misma.

## Qué muestra
Un método cuesta en dos momentos. Antes de empezar, por las corridas que hay que gastar para afinarlo o entrenarlo. Y después, por lo que trabaja la red que entrega cada vez que mueve al robot.

Gastar corridas antes no asegura llegar más alto. En el doble péndulo el AOS sin estado llega a {{p10.idp.ap}} sin ninguna, y la mezcla de Optuna, a {{p10.idp.optuna}} después de {{gasto.optuna|v}}. En Hopper y en Walker2d basta con repartir parejo, que tampoco gasta. En Walker2d, incluso, eso fue lo que encontró Optuna.

NEAT con las tasas estándar tampoco gasta antes, pero entrega redes llenas de neuronas. Hacen {{carga.idp.veces|v}}, {{carga.hopper.veces|v}} y {{carga.walker.veces|v}} veces el trabajo de las del AOS sin estado. En el doble péndulo, además, rinden menos: {{p10.idp.estandar}}.

## Cómo se hizo
El gasto previo de Optuna son 30 mezclas, cada una probada con 3 semillas a media corrida. El del AOS con estado son las medias corridas con que se entrenó su tabla en ese mismo robot.

El trabajo se midió haciendo correr cada red final en 5 episodios nuevos. Cada disparo de una neurona cuenta una vez por cada conexión que sale de ella, y el total se divide por los segundos que duró el robot. Es la medida que {{ref.yik2025}} llaman operaciones de sinapsis. Ellos la dan por cada vez que la red decide, y aquí va por segundo.

## Se puede escribir
- El AOS sin estado (AP) no necesita corridas previas. Optuna gastó {{gasto.optuna}} por robot, y el AOS con estado, {{gasto.idp.rlqn|v}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos.
- Sin gasto previo y partiendo de una mezcla mala, el AOS sin estado llega a {{p10.idp.ap}} en el doble péndulo; la mezcla de Optuna da {{p10.idp.optuna}}.
- Las redes que deja NEAT con las tasas estándar hacen {{carga.idp.estandar|v}}, {{carga.hopper.estandar|v}} y {{carga.walker.estandar|v}} mil operaciones de sinapsis por segundo. Las del AOS sin estado, {{carga.idp.ap|v}}, {{carga.hopper.ap|v}} y {{carga.walker.ap|v}} mil.
- Las del AOS con estado hacen {{carga.idp.rlqn|v}} mil en el doble péndulo, {{carga.hopper.rlqn|v}} mil en Hopper y {{carga.walker.rlqn|v}} mil en Walker2d. En los tres robots es más que las de repartir parejo, que hacen {{carga.idp.uniforme|v}}, {{carga.hopper.uniforme|v}} y {{carga.walker.uniforme|v}} mil.

## No se puede escribir
- Que el AOS con estado ahorra corridas. Gasta más que Optuna y todavía no se sabe si llega más alto.
- Que las redes livianas gastan menos energía. Se contaron operaciones, no se midió un chip. La cuenta tampoco incluye lo que cuesta actualizar cada neurona.
- Que la red más liviana es la mejor. La mezcla mala deja las más livianas del doble péndulo ({{carga.idp.mala|v}} mil), porque les borró casi todas las conexiones. Por eso no está en la parte de abajo.
- Que NEAT con las tasas estándar rinde menos que el AOS sin estado en Hopper. Da {{p10.hopper.estandar}} contra {{p10.hopper.ap}}, y con estas corridas todavía puede ser azar.

## Ojo
- El AOS sin estado no se entrena, pero alguien eligió su configuración: salió de una búsqueda de 37 variantes en estos mismos robots. El AOS con estado viene después de otras {{nofun.variantes.con|v}} versiones. Ese gasto no está en la figura.
- La red del AOS sin estado no es siempre la más liviana. En Hopper trabaja más que la de repartir parejo, {{carga.hopper.ap|v}} contra {{carga.hopper.uniforme|v}} mil operaciones por segundo, y en Walker2d también, {{carga.walker.ap|v}} contra {{carga.walker.uniforme|v}} mil.
- Las redes de NEAT estándar y de Optuna de la parte de abajo son de noviembre: 20 corridas con las mismas mezclas y los mismos recursos.
- En la literatura pasa lo mismo: aprender antes una regla suele costar más que afinar, según {{ref.adriaensen2022}}.
