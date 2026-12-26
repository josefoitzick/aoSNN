---
id: amplios_limitados
tipo: figura
orden: 30
titulo: ¿Cuándo importa la mezcla?
corto: Con 150 redes y con 20
respuesta: Con pocas redes y corridas largas. En el doble péndulo la uniforme y la de Optuna dan {{amplim.amplios.idp.uniforme|v}} y {{amplim.amplios.idp.optuna}} con 150 redes, y {{amplim.limitados.idp.uniforme|v}} y {{amplim.limitados.idp.optuna}} con 20.
estado: listo
figura: amplios_limitados
tabla: amplios_limitados
grafico: poblacion
corridas: 20 por mezcla con nombre y 10 por mezcla sorteada; 150 redes × 1000 generaciones y 20 redes × 7500
seccion: 12, 13, 15, 17, 43.0
datos: evoviz/tesis/datos/mezcla_recursos.csv, results/horizonte.csv
etiquetas: recursos amplios, recursos limitados, población, generaciones, Optuna, tasas estándar
relacionados: cien_mezclas, recursos, optuna, tamano_causa, se_estanca, preg_veinte_redes
ver: carpeta mullo/F1P20_idp mjidp ref_uniforme,ref_optuna20 | Ver al doble péndulo con la uniforme y con la de Optuna
a_mano: 3, 7.5, 10, 20, 30, 95, 100, 150, 1000, 7500, 150 000
---
## Pie
Nivel al final de la corrida con el mismo gasto, 150 000 redes examinadas, repartido de dos maneras: 150 redes durante 1000 generaciones y 20 redes durante 7500. Con nombre, tres mezclas que se usarían de verdad: las tasas estándar de NEAT, la uniforme, que reparte parejo, y la de Optuna, que se busca probando mezclas, aparte para cada caso. Son 20 corridas cada una y la raya vertical es el intervalo de 95 %. Las líneas finas son cinco mezclas sorteadas, con 10 corridas cada una. En Walker2d con 20 redes la mezcla de Optuna es la uniforme.

## Qué muestra
A la izquierda, muchas redes durante pocas generaciones; a la derecha, pocas redes durante muchas. Las dos formas examinan la misma cantidad de redes.

Con 150 redes, las tres mezclas que se usarían quedan casi juntas: en el doble péndulo van de {{amplim.amplios.idp.uniforme|v}} a {{amplim.amplios.idp.optuna}}. Con 20 redes se abren: de {{amplim.limitados.idp.uniforme|v}} a {{amplim.limitados.idp.optuna}}. Las mezclas sorteadas también se separan más.

En Hopper y en Walker2d también se abren, pero menos. Ahí la que cae con 20 redes es la de las tasas estándar, a {{amplim.limitados.hopper.estandar}} y a {{amplim.limitados.walker.estandar}}. La uniforme queda en {{amplim.limitados.hopper.uniforme}} y {{amplim.limitados.walker.uniforme}}. En Hopper no se distingue de la de Optuna y en Walker2d es la misma mezcla.

## Cómo se hizo
Cada mezcla se dejó fija toda la corrida. La de Optuna se afinó por separado para cada robot y para cada reparto, con 30 trials. Un trial prueba una mezcla con 3 semillas, a media corrida. En Walker2d con 20 redes el mejor trial fue la mezcla uniforme.

Las cinco mezclas sorteadas son las mismas en los dos lados y en los tres robots. No son de las cien. El nivel es el promedio de 100 episodios nuevos de la mejor red, y cada razón compara corridas con las mismas semillas en la misma máquina.

## Se puede escribir
- Con recursos amplios (150 redes, 1000 generaciones) afinar la mezcla cambia poco. En el doble péndulo la de Optuna da {{amplim.amplios.idp.optuna}} y la uniforme {{amplim.amplios.idp.uniforme}}, {{amplim.amplios.idp.optuna_uniforme}} {{amplim.amplios.idp.optuna_uniforme|ic}}. En Hopper y en Walker2d no se distinguen: {{amplim.amplios.hopper.optuna_uniforme}} {{amplim.amplios.hopper.optuna_uniforme|ic}} y {{amplim.amplios.walker.optuna_uniforme}} {{amplim.amplios.walker.optuna_uniforme|ic}}.
- Con recursos limitados (20 redes, 7500 generaciones) la mezcla decide el resultado del doble péndulo: la de Optuna da {{amplim.limitados.idp.optuna}} y la uniforme {{amplim.limitados.idp.uniforme}}, {{amplim.limitados.idp.optuna_uniforme}} {{amplim.limitados.idp.optuna_uniforme|ic}}.
- Con recursos limitados, la de Optuna supera a las tasas estándar de NEAT en los tres robots. En el doble péndulo da {{amplim.limitados.idp.optuna}} contra {{amplim.limitados.idp.estandar}}, {{amplim.limitados.idp.optuna_estandar}} {{amplim.limitados.idp.optuna_estandar|ic}}. En Hopper, {{amplim.limitados.hopper.optuna}} contra {{amplim.limitados.hopper.estandar}}, {{amplim.limitados.hopper.optuna_estandar}} {{amplim.limitados.hopper.optuna_estandar|ic}}. En Walker2d, {{amplim.limitados.walker.optuna}} contra {{amplim.limitados.walker.estandar}}, {{amplim.limitados.walker.optuna_estandar}} {{amplim.limitados.walker.optuna_estandar|ic}}.
- Las mismas cinco mezclas sorteadas dan en el doble péndulo entre {{amplim.amplios.idp.azar.peor|v}} y {{amplim.amplios.idp.azar.mejor}} con 150 redes, y entre {{amplim.limitados.idp.azar.peor|v}} y {{amplim.limitados.idp.azar.mejor}} con 20.

## No se puede escribir
- Que con 150 redes la mezcla da lo mismo. Una mala también daña: una elegida por mala deja al doble péndulo en {{amplim.mala.idp}}, y dos de las cinco sorteadas, en {{amplim.amplios.idp.azar4|v}} y {{amplim.amplios.idp.azar1}}.
- Que con recursos limitados afinar conviene en los tres robots. En Hopper la de Optuna no se distingue de la uniforme ({{amplim.limitados.hopper.optuna_uniforme}} {{amplim.limitados.hopper.optuna_uniforme|ic}}) y en Walker2d es la uniforme.
- Que la culpa es de tener pocas redes, ni que es de la corrida larga. Entre un lado y el otro cambian las dos cosas a la vez.

## Ojo
- Hay una prueba que ayuda a separarlas, sólo en el doble péndulo: 150 redes durante 7500 generaciones, 7.5 veces más gasto, con las tasas estándar y 10 corridas. La red se llena igual que con 20 redes, hasta {{amplim.150x7500.neuronas}} las neuronas iniciales. El nivel, medido durante la corrida y no en el examen final, no se hunde, pero deja de subir: {{amplim.150x7500.corta}} en la generación 1000 y {{amplim.150x7500.larga}} en la 7500.
- En esa misma prueba, si el programa de «La prueba de tamaño» mantiene la red en su tamaño inicial, el nivel sube de {{amplim.150x7500.cuidada.corta|v}} a {{amplim.150x7500.cuidada.larga}}. Al final la diferencia es {{amplim.150x7500.cuidada_estandar.larga}} {{amplim.150x7500.cuidada_estandar.larga|ic}}. O sea que la corrida larga llena la red, y eso también cuesta con 150 redes.
- La uniforme del doble péndulo con 20 redes cambia mucho de una tanda a otra: en otra máquina y con otras semillas dio {{amplim.limitados.idp.uniforme.ranokau}}. En las dos tandas queda lejos de la de Optuna.
- Las tasas estándar con 150 redes se corrieron en otra máquina y con otras semillas que las otras dos mezclas. Por eso ahí no se da una razón.
