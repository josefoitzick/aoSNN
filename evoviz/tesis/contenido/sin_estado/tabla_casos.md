---
id: tabla_casos
tipo: tabla
orden: 30
titulo: ¿Desde qué mezclas conviene usar AP?
corto: AP contra la mezcla fija
respuesta: Con recursos limitados, en el doble péndulo mejora desde {{casos.lim.idp.suben}} partidas. En Hopper, desde {{casos.lim.hopper.suben}}; en Walker2d, desde ninguna, y si parte de la uniforme rinde menos.
estado: listo
tabla: tabla_casos
grafico: rescate
corridas: 10 por casilla, con las mismas semillas para la mezcla fija y para AP
seccion: 17, 26
datos: evoviz/tesis/datos/ap_casos.csv, evoviz/numeros/tabla.json
etiquetas: AP, mezcla fija, uniforme, Optuna, mezcla al azar, recursos amplios, recursos limitados
relacionados: por_que_ap, ap_peores10, amplios_limitados, mezclas, donde_sirve
ver: carpeta xi/F1N_idp mjidp a1__ap | Ver las redes del doble péndulo que entrega AP desde una mezcla al azar
a_mano: 10, 95
---
## Pie
Nivel al final de la corrida con la mezcla fija y con el AOS sin estado (AP) que parte de ella. Las partidas son la mezcla uniforme, la de Optuna y cinco mezclas al azar. Cada casilla es el promedio de 10 corridas. El asterisco marca las diferencias que no incluyen el cero (95 %, semilla por semilla).

## Qué muestra
Sirve para contestar una pregunta concreta: si alguien iba a correr con cierta mezcla, ¿le conviene dejar que AP la cambie?

En el doble péndulo con recursos limitados, casi siempre. Con la mezcla fija el resultado va de {{casos.lim.idp.fija_desde}} a {{casos.lim.idp.fija_hasta}} según la partida. Con AP va de {{casos.lim.idp.ap_desde}} a {{casos.lim.idp.ap_hasta}}: la partida casi deja de importar. Sólo no gana desde la mezcla de Optuna, que ya era buena.

En los otros dos robots hay menos que arreglar. En Hopper mejora desde las dos peores mezclas al azar. En Walker2d no mejora con seguridad desde ninguna, y si parte de la uniforme rinde menos que ella.

Con recursos amplios la partida pesa menos, y AP mejora sólo {{casos.amp.suben}} casillas.

## Cómo se hizo
Las cinco mezclas al azar son las mismas en los tres robots y con los dos repartos de recursos. La de Optuna es una por robot y por reparto. AP parte de esa mezcla y la cambia desde la primera generación.

Las dos corridas que se comparan usan la misma semilla, la misma máquina y el mismo programa. La diferencia se calcula semilla por semilla; en la fila de las cinco juntas, mezcla por mezcla.

## Se puede escribir
- Con recursos limitados, desde cinco mezclas al azar AP sube el promedio del doble péndulo de {{casos.lim.idp.cinco.fija}} a {{casos.lim.idp.cinco.ap}}, {{casos.lim.idp.cinco.mas}} {{casos.lim.idp.cinco.mas|ic}} más.
- En Hopper el promedio de esas cinco pasa de {{casos.lim.hopper.cinco.fija}} a {{casos.lim.hopper.cinco.ap}}, y en Walker2d, de {{casos.lim.walker.cinco.fija}} a {{casos.lim.walker.cinco.ap}}. Ninguna de las dos diferencias se distingue de cero.
- En Walker2d, si se parte de la mezcla uniforme, AP rinde menos que dejarla fija: {{casos.lim.walker.uniforme.ap}} contra {{casos.lim.walker.uniforme.fija}}, una diferencia de {{casos.lim.walker.uniforme.mas}} {{casos.lim.walker.uniforme.mas|ic}}.
- Con recursos amplios, AP mejora {{casos.amp.suben}} casillas y no empeora con seguridad ninguna.

## No se puede escribir
- Que AP mejora cualquier mezcla. Con recursos limitados mejora {{casos.lim.suben}} casillas, y {{casos.lim.idp.suben|v}} de ésas son del doble péndulo.
- Que donde no hay asterisco da lo mismo. Con recursos limitados, el intervalo de una casilla mide cerca de {{casos.lim.hopper.margen}} hacia cada lado en Hopper y {{casos.lim.walker.margen}} en Walker2d: una diferencia de dos metros puede no verse.

## Ojo
- Son {{casos.lim.suben|n}} casillas con recursos limitados y {{casos.amp.suben|n}} con amplios, sin corregir por mirar tantas. En cada grupo se espera cerca de una marca por puro azar.
- Lo de Walker2d no depende de una sola casilla. Al juntar todas las corridas, AP desde seis mezclas da {{casos.walker.seis}} {{casos.walker.seis|ic}} respecto de repartir parejo. Esa cuenta no tenía regla escrita antes y mezcla dos máquinas.
- La mezcla uniforme del doble péndulo cambia mucho de una tanda a otra: aquí da {{casos.lim.idp.uniforme.fija}}, en la búsqueda de variantes {{b37.lim.idp.uniforme}} y en las 10 peores {{p10.idp.uniforme}}. Cada número se compara sólo con los de su misma tanda.
