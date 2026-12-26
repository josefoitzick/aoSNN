---
id: busqueda37
tipo: figura
orden: 10
titulo: ¿Algún AOS sin estado supera a repartir parejo?
corto: Las 37 variantes
respuesta: Con recursos amplios, ninguna de las {{b37.variantes}} variantes lo supera con seguridad. Con recursos limitados lo superan {{b37.lim.idp.sobre|v}} en el doble péndulo. En Hopper y en Walker2d no lo supera ninguna, y {{b37.lim.hopper.bajo|v}} y {{b37.lim.walker.bajo|v}} rinden menos.
estado: listo
figura: busqueda37
tabla: busqueda37
grafico: metodos
corridas: 10 por variante, robot y reparto de recursos; en la mezcla uniforme, 10 con recursos amplios y 20 con limitados
seccion: 11, 14
datos: evoviz/tesis/datos/ap_busqueda37.csv, results/f1b_mullo.csv, results/f1p20_mullo.csv
etiquetas: búsqueda, AP, MW, PM, UCB, uniforme, recursos amplios, recursos limitados
relacionados: por_que_ap, tabla_casos, amplios_limitados, familias, campanas
ver: carpeta mullo/F1P20_idp mjidp ref_uniforme,ap_ranklin_b08 | Ver las redes del doble péndulo, con la uniforme y con AP
a_mano: 37, 10, 95, 100, 150, 1000, 20, 7500
---
## Pie
Nivel de {{b37.variantes}} variantes de AOS sin estado, de nueve métodos, que parten de la mezcla uniforme. Cada punto es una variante, el promedio de 10 corridas. La raya gris es la mezcla uniforme (repartir parejo), el nivel que hay que superar. En naranjo fuerte van las que rinden más que ella con 95 % de confianza; en naranjo apagado, las que no se distinguen, y huecas, las que rinden menos. Los números las cuentan a cada lado de la raya. El anillo marca a AP, la versión de la tesis. La raya azul cortada es la mezcla de Optuna, la cota de arriba; con recursos limitados, en Walker2d es la misma uniforme.

## Qué muestra
Un AOS sin estado va cambiando la mezcla según cómo salen los hijos. Aquí se le pide lo mínimo: rendir más que repartir parejo entre los once operadores, que es no elegir nada.

Con recursos amplios ninguna variante lo logra, en ningún robot. Repartir parejo ya da {{b37.amp.idp.uniforme}}, {{b37.amp.hopper.uniforme}} y {{b37.amp.walker.uniforme}}, cerca de la mezcla de Optuna, y queda poco que ganar.

Con recursos limitados, repartir parejo cae a {{b37.lim.idp.uniforme}} en el doble péndulo. Ahí lo superan {{b37.lim.idp.sobre}}, y AP llega a {{b37.lim.idp.ap}}, cerca de Optuna. En Hopper y en Walker2d repartir parejo ya está a la altura de Optuna. Ninguna variante lo supera con seguridad, y {{b37.lim.hopper.bajo}} en Hopper y {{b37.lim.walker.bajo}} en Walker2d rinden menos.

## Cómo se hizo
Se corrieron nueve métodos. AP es de {{ref.thierens2005}}, y PM, de {{ref.goldberg1990}}. UCB usa la fórmula de {{ref.auer2002}}, y MW, la de {{ref.arora2012}}. FRRMAB es de {{ref.li2014}}; AUC-MAB y F-AUC-MAB, de {{ref.fialho2010auc}}; DYTS, de {{ref.sun2020}}, y RecPM, de {{ref.sharma2018}}.

Dos no son iguales a su artículo. UCB cuenta sólo los últimos hijos, y MW calcula cada generación desde la mezcla de partida, sin acumular los cambios.

De cada uno se probaron entre una y ocho variantes, que cambian el premio, cuánto recuerdan o qué tan rápido se mueven. Todas parten de la mezcla uniforme.

Recursos amplios son 150 redes durante 1000 generaciones; limitados, 20 redes durante 7500. Las evaluaciones son las mismas. El nivel es el de 100 episodios nuevos de la mejor red de cada corrida.

Una variante supera a la uniforme si el intervalo de la diferencia, semilla por semilla, queda entero sobre cero (95 %, distribución t); rinde menos si queda entero bajo cero. Con recursos limitados, la raya de la uniforme promedia 20 corridas, y la diferencia usa las 10 que comparten semilla con las variantes.

## Se puede escribir
- Con recursos amplios, ninguna de las {{b37.variantes}} variantes de AOS sin estado supera con seguridad a la mezcla uniforme en ninguno de los tres robots.
- Con recursos limitados, {{b37.lim.idp.sobre}} variantes superan a la mezcla uniforme en el doble péndulo. En Hopper y en Walker2d no lo hace ninguna con seguridad, y {{b37.lim.hopper.bajo|v}} y {{b37.lim.walker.bajo|v}} rinden menos que ella.
- En el doble péndulo con recursos limitados, AP rinde {{b37.lim.idp.ap_uniforme}} {{b37.lim.idp.ap_uniforme|ic}} más que la mezcla uniforme. En Hopper la diferencia es de {{b37.lim.hopper.ap_uniforme}} {{b37.lim.hopper.ap_uniforme|ic}} y en Walker2d, de {{b37.lim.walker.ap_uniforme}} {{b37.lim.walker.ap_uniforme|ic}}: las dos incluyen el cero.
- Entre las {{b37.variantes}}, AP queda en el lugar {{b37.amp.puesto_ap}} con recursos amplios y en el {{b37.lim.puesto_ap}} con limitados, en el promedio de los tres robots.

## No se puede escribir
- Que AP es la mejor de todas. Las primeras quedan muy juntas, y con 10 semillas no se distinguen.
- Que en Hopper y en Walker2d ningún AOS sin estado puede ayudar. Con recursos limitados, el intervalo de una diferencia mide cerca de {{b37.lim.hopper.margen}} hacia cada lado en Hopper y {{b37.lim.walker.margen}} en Walker2d: una ganancia de dos metros podría no verse.
- Que UCB es un mal método. Sus {{b37.ucb.variantes}} variantes insisten en operadores que no se pueden aplicar: de cada 100 hijos, entre {{b37.ucb.sin_desde}} y {{b37.ucb.sin_hasta}} nacen sin ningún cambio.

## Ojo
- Elegir la primera entre {{b37.variantes}} con 10 semillas premia también a la suerte. La que quedó primera con recursos limitados fue una de MW; en Walker2d, con semillas nuevas, dio {{def.elegida.despues.mw}} contra {{def.elegida.despues.uniforme}} de repartir parejo.
- En cada panel hay {{b37.variantes}} comparaciones sin corregir. Por puro azar se espera cerca de una marca a cada lado.
- Los conteos dependen de la cuenta. En la figura se comparan diferencias. Con razones, en el doble péndulo lo superan {{b37.lim.idp.sobre_razon}}, y en Hopper y Walker2d rinden menos {{b37.lim.hopper.bajo_razon|v}} y {{b37.lim.walker.bajo_razon|v}}. Con recursos amplios, una sola variante del doble péndulo queda apenas sobre la uniforme. La conclusión no cambia.
- La raya de Optuna con recursos amplios viene de otras 10 semillas y de otra máquina. Con 20 semillas da {{def.idp.amplios.optuna}}, {{def.hopper.amplios.optuna}} y {{def.walker.amplios.optuna}}. Todo lo demás se corrió junto.
