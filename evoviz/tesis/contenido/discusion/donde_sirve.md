---
id: donde_sirve
tipo: tabla
orden: 30
titulo: ¿Qué conviene usar en cada situación?
corto: Qué conviene usar
respuesta: Con 150 redes casi basta repartir parejo. Con 20, y sin saber si la mezcla es buena, conviene un AOS sin estado (AP): desde las 10 peores mezclas da, en su peor robot, el {{sirve.peor.ap}} de lo que da la de Optuna. Si lo que está mal es otra cosa, AP no alcanza.
estado: listo
tabla: donde_sirve
seccion: 9, 17, 26, 35.2, 35.3, 39.1, 58.3, 58.5
datos: evoviz/tesis/datos/cierre_situaciones.csv, evoviz/tesis/datos/ap_walker.csv, results/peores10_mullo.csv, results/malconf.csv, results/peores10_xi_hopper.csv, results/peores10_xi_walker.csv
etiquetas: recomendación, recursos amplios, recursos limitados, mala configuración, AP, uniforme
relacionados: amplios_limitados, tabla_casos, peores10, ap_peores10, mezcla_comun, preg_uniforme, preg_otros_robots
ver: carpeta mullo/F1P20_idp mjidp ref_uniforme,ap_ranklin_b08 | Ver al doble péndulo repartiendo parejo y con AP
a_mano: 10, 20, 50, 80, 150, 2002
---
## Pie
Qué método conviene según la situación, y la medida que lo apoya. Los niveles son segundos en pie en el doble péndulo y metros en Hopper y en Walker2d. Las cinco primeras filas son corridas enteras, de 10 a 50 por número; las dos últimas, medias corridas con 10 semillas, sólo en el doble péndulo.

## Qué muestra
Ningún método es el mejor en todas las situaciones. Lo primero es cuántas redes se pueden examinar en cada generación. Con 150, repartir parejo entre los operadores ya da casi todo lo que se puede sacar de la mezcla.

Con 20 redes la respuesta depende del robot. En Hopper y en Walker2d también basta con repartir parejo. En el doble péndulo no: ahí un AOS sin estado llega al nivel de la mezcla de Optuna sin haber gastado nada antes. Como de antemano no se sabe en cuál de los dos casos se está, el AOS sin estado es la opción prudente. Desde las 10 peores mezclas, en el robot en que queda más lejos de Optuna da el {{sirve.peor.ap}} de lo que da esa mezcla. Repartir parejo, en el suyo, da el {{sirve.peor.uniforme}}.

Las dos últimas filas son un aviso. El AOS sin estado protege de una mala mezcla, no de cualquier mala decisión al configurar NEAT. Si no hay operadores que borren, o si la red parte casi sin conexiones, la mayoría de sus corridas fracasa. Eso se probó sólo en el doble péndulo.

## Cómo se hizo
En las filas de 150 redes y de la mezcla afinada, los métodos que se comparan corrieron con las mismas semillas y en la misma máquina. Las de la mala mezcla son la comparación desde las 10 peores mezclas.

Las dos malas configuraciones se tomaron de la literatura. El NEAT original, el de {{ref.stanley2002}}, no tiene operadores que borren. Y hay variantes de NEAT, como la de {{ref.whiteson2005}}, en que la red parte con una sola entrada conectada para que crezca desde ahí. La mezcla fija de la última fila agrega tres conexiones por cada una que borra, y borra tres neuronas por cada una que agrega.

## Se puede escribir
- Con 150 redes por generación, repartir parejo da {{sirve.amplios.idp.uniforme}}, {{sirve.amplios.hopper.uniforme|v}} y {{sirve.amplios.walker.uniforme}}; la mezcla de Optuna, {{sirve.amplios.idp.optuna}}, {{sirve.amplios.hopper.optuna|v}} y {{sirve.amplios.walker.optuna}}.
- Desde las 10 peores mezclas, el AOS sin estado (AP) da en el peor de los tres robots el {{sirve.peor.ap}} {{sirve.peor.ap|ic}} de lo que da la mezcla de Optuna. Repartir parejo da el {{sirve.peor.uniforme}} {{sirve.peor.uniforme|ic}}, y seguir con la mezcla mala, el {{sirve.peor.mala}}.
- El AOS sin estado no protege de cualquier mala configuración. En el doble péndulo fracasan {{sirve.sinborrar.ap.fracasos}} medias corridas si no hay operadores que borren y {{sirve.rala.ap.fracasos}} si la red parte casi sin conexiones.
- Si la mezcla ya está afinada, poner encima el AOS sin estado no mostró ninguna mejora clara. En Walker2d, donde la mezcla de Optuna es repartir parejo, la diferencia es de {{sirve.buena.walker.mas}} {{sirve.buena.walker.mas|ic}}.

## No se puede escribir
- Que conviene el AOS con estado. En Walker2d rindió más que el AOS sin estado, {{dif.walker.rlqn_ap|vic}} metros, pero se vio una sola vez. Ahí no se demostró que rinda más que repartir parejo. En los otros dos también queda arriba del AOS sin estado, {{dif.idp.rlqn_ap|vic}} segundos en el doble péndulo y {{dif.hopper.rlqn_ap|vic}} metros en Hopper, pero todavía puede ser azar. Y gasta corridas antes.
- Que el AOS con estado sirve cuando está mal otra cosa que la mezcla. En las dos últimas situaciones no se ha probado.
- Que sin operadores que borren siempre conviene no tocar la estructura. Se vio en un solo robot, con la red inicial completa.

## Ojo
- El {{sirve.peor.ap}} vale desde las 10 peores mezclas. En Walker2d, desde la uniforme y otras cinco sorteadas, el AOS sin estado da el {{sirve.otras.walker}} de lo que da repartir parejo, que ahí es la mezcla de Optuna. Esa cuenta no tenía regla escrita antes y junta dos servidores.
- La baja de Walker2d de la segunda fila también junta los dos servidores. La tabla «AP contra la mezcla fija» usa uno solo, y ahí es de {{casos.lim.walker.uniforme.mas}}.
- Con 150 redes la mezcla de Optuna rinde algo más que repartir parejo en el doble péndulo: {{amplim.amplios.idp.optuna_uniforme|vic}} veces. Si ya se afinó, conviene usarla.
- Hay otra salida que cuesta poco. Se sortean 20 mezclas, cada una corre una vez en los tres robots y queda la mejor. Son {{comun.veinte.busqueda}}, y en su peor robot esa mezcla fija da en promedio el {{comun.veinte.walker}} de la mejor referencia, a media corrida. No es segura: llega al 80 % en los tres robots sólo en {{comun.veinte.acierta}} intentos.
- En el doble péndulo también basta con no tocar la estructura, si la red parte con todas sus conexiones. Da entre {{lim.quieta.desde|v}} y {{lim.quieta.hasta}} a media corrida. Es un rival muy simple y hay que nombrarlo. Deja de servir si la red parte casi vacía: {{sirve.rala.quieta}}.
- Las dos últimas recomendaciones piden saber de antemano qué está mal. Con las tasas del artículo de NEAT de 2002, que se eligieron para una red que sólo crece, esas situaciones dan {{sirve.sinborrar.neat2002|v}} y {{sirve.rala.neat2002}}.
- Un programa que mantiene la red en un tamaño pedido da {{sirve.sinborrar.tamano|v}} y {{sirve.rala.tamano}} en esas dos situaciones, sin que nadie le diga qué está mal. No es un método de la tesis (tabla: Lo que no funcionó).
- Las filas no se comparan entre sí: cambian las semillas y la máquina, y las dos últimas son medias corridas.
